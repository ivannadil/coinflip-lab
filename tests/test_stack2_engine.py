"""Builder B's tests of the long-short engine of card H043 (qlab/stocks/ls_engine.py): R8's accounting by hand (a long,
a short, a dividend, a split night, a halt, a stopped stock that fails while shorted, the bill charge, the borrow fee,
G4's scaling), the cost formula of conventions 1.4, R9's trades, the checks on the weights' timing, and the speed.
Made-up prices only (tests/_ls_support.py). PAPER research only.

Every expected number below is written out from the card's words (R1's rfn, R8's charges, R9's endings), not taken from
the engine.
"""
from __future__ import annotations

import json
import time

import numpy as np
import pandas as pd
import pytest

from qlab.research import stock_runner
from qlab.stocks import engine as stock_engine
from qlab.stocks import ls_engine
from qlab.stocks.ls_engine import LSCosts, run_ls
from qlab.stocks.metrics import summarize

from ._ls_support import refresh, tiny

BP = 1e-4


def weights(data, held: dict, start: int):
    """night and day weights from {key: [(first session, last session, weight)]}: held over day[a] .. day[b] and the
    nights between (night[t] carries day[t-1]); zero before day[start]."""
    D, K = len(data.sessions), len(data.keys)
    day = np.zeros((D, K))
    for key, runs in held.items():
        k = data.keys.index(key)
        for a, b, w in runs:
            day[a:b + 1, k] = w
    day[:start] = 0.0
    night = np.zeros((D, K))
    night[start + 1:] = day[start:-1]
    return night, day


def rfn(data, t: int) -> float:
    """R1: rf(t-1) x (calendar days from t-1 to t) / 360."""
    c = (data.sessions[t] - data.sessions[t - 1]).days
    return float(data.rf[t - 1]) * c / 360.0


def cdays(data, t: int) -> int:
    return (data.sessions[t] - data.sessions[t - 1]).days


def one_bp_table(*keys, bp=1.0) -> LSCosts:
    return LSCosts(half_spread_table={k: {"rest": {"2021": bp}, "open": {"2021": 50.0}} for k in keys})


# ====================================================================================================== R8 by hand
def test_a_long_by_hand():
    data = tiny(8, keys=("AAA",), rf=0.02)
    data.O[:, 0] = [100, 100, 101, 102, 101, 103, 104, 104]
    data.C[:, 0] = [100, 100.5, 101.5, 101, 102, 103.5, 104.5, 105]
    refresh(data)
    night, day = weights(data, {"AAA": [(2, 7, 0.5)]}, start=2)
    costs = one_bp_table("AAA")                          # 1.35 bp a side: max(0.15, 1.0) + 0.35 (the open's 50 bp unused)
    res = run_ls(night, day, data, costs, start=2, end=7)
    side = 1.35 * BP
    want = []
    for t in range(2, 8):
        n_ex = 0.0 if t == 2 else 0.5 * (data.O[t, 0] / data.C[t - 1, 0] - 1.0 - rfn(data, t))
        d_ex = 0.5 * (data.C[t, 0] / data.O[t, 0] - 1.0) - (0.5 * side if t == 2 else 0.0)
        want.append((1 + n_ex) * (1 + d_ex) - 1)
    assert np.allclose(res.daily_excess.to_numpy(), want, rtol=0, atol=1e-15)
    assert res.trading_cost.iloc[0] == pytest.approx(0.5 * side, abs=1e-18)          # entry at the first open
    assert (res.trading_cost.iloc[1:] == 0).all()                                    # no exit cost at the end (R8.8)
    assert (res.borrow_fee == 0).all() and (res.bill_charge == 0).all()
    assert list(res.days) == list(data.sessions[2:8])
    assert res.n_trades == 1 and res.trades["side"].tolist() == ["long"]
    assert np.allclose(res.long_exposure.iloc[1:], 0.5) and res.long_exposure.iloc[0] == 0.25   # the first night is flat
    assert (res.short_exposure == 0).all()


def test_a_short_earns_no_interest_and_pays_the_borrow_fee():
    data = tiny(8, keys=("AAA",), rf=0.05)
    data.O[:, 0] = [100, 99, 98, 99, 97, 96, 97, 95]
    data.C[:, 0] = [100, 98.5, 99, 98, 96.5, 96.2, 96, 95.5]
    refresh(data)
    night, day = weights(data, {"AAA": [(1, 7, -0.4)]}, start=1)
    res = run_ls(night, day, data, LSCosts(), start=1, end=7)
    for i, t in enumerate(range(1, 8)):
        if t == 1:
            continue
        r_n = data.O[t, 0] / data.C[t - 1, 0] - 1.0
        borrow = 0.01 * cdays(data, t) / 360.0 * 0.4
        bill = rfn(data, t) * 0.4
        assert res.borrow_fee.iloc[i] == pytest.approx(borrow, abs=1e-18)
        assert res.bill_charge.iloc[i] == pytest.approx(bill, abs=1e-18)
        # net, the short's night is -0.4 x night return: no cash credit, less the borrow fee (R8.3)
        r_d = data.C[t, 0] / data.O[t, 0] - 1.0
        assert res.daily_excess.iloc[i] == pytest.approx((1 - 0.4 * r_n - borrow) * (1 - 0.4 * r_d) - 1, abs=1e-15)
        assert res.daily_gross_excess.iloc[i] == pytest.approx(
            (1 - 0.4 * (r_n - rfn(data, t))) * (1 - 0.4 * r_d) - 1, abs=1e-15)
    weekend = list(data.sessions).index(pd.Timestamp("2021-01-11"))      # Friday to Monday: three calendar days
    assert res.bill_charge.loc["2021-01-11"] == pytest.approx(0.4 * 0.05 * 3 / 360, abs=1e-18)
    assert res.borrow_fee.loc["2021-01-11"] == pytest.approx(0.4 * 0.01 * 3 / 360, abs=1e-18)
    assert cdays(data, weekend) == 3
    assert np.allclose(res.short_exposure.iloc[1:], 0.4) and res.trades["side"].tolist() == ["short"]


def test_a_dividend_is_paid_by_the_short_through_the_total_return_night():
    data = tiny(6, keys=("AAA",), rf=0.0)
    data.C[2, 0] = 100.0
    data.dividend[3, 0] = 2.0
    data.O[3:, 0] = 98.0                      # the price falls by the dividend: the total-return night is 0
    data.C[3:, 0] = 98.0
    refresh(data)
    assert data.night[3, 0] == pytest.approx(0.0, abs=1e-15)
    night, day = weights(data, {"AAA": [(1, 5, -0.5)]}, start=1)
    res = run_ls(night, day, data, LSCosts(), start=1, end=5)
    borrow = 0.01 * cdays(data, 3) / 360.0 * 0.5
    assert res.daily_excess.iloc[2] == pytest.approx(-borrow, abs=1e-15)   # not the +1% a price-only night would give
    night, day = weights(data, {"AAA": [(1, 5, 0.5)]}, start=1)
    assert run_ls(night, day, data, LSCosts(), start=1, end=5).daily_excess.iloc[2] == pytest.approx(0.0, abs=1e-15)


def test_a_split_night_is_on_one_share_basis():
    data = tiny(6, keys=("AAA",), rf=0.0)
    data.split[3, 0] = 2.0
    data.O[3:, 0] = 51.0
    data.C[3:, 0] = 51.0
    refresh(data)
    night, day = weights(data, {"AAA": [(1, 5, 0.5)]}, start=1)
    res = run_ls(night, day, data, LSCosts(), start=1, end=5)
    assert res.daily_excess.iloc[2] == pytest.approx(0.5 * 0.02, abs=1e-15)            # 51 / (100 / 2) - 1 = 2%
    night, day = weights(data, {"AAA": [(1, 5, -0.5)]}, start=1)
    assert run_ls(night, day, data, LSCosts(), start=1, end=5).daily_excess.iloc[2] == pytest.approx(
        -0.5 * 0.02 - 0.01 * cdays(data, 3) / 360 * 0.5, abs=1e-15)


def test_a_halt_carries_the_weight_and_bridges_the_night_after_it():
    data = tiny(8, keys=("AAA", "BBB"), rf=0.03)
    data.C[3, 0] = 100.0
    data.has_bar[4, 0] = False                # no daily bar on session 4
    data.dividend[4, 0] = 1.0                 # an ex-date on the halt day (its record survives the missing bar)
    data.O[5, 0] = 104.0
    data.C[5, 0] = 103.0
    refresh(data)
    night, day = weights(data, {"AAA": [(2, 7, 0.5)]}, start=2)
    res = run_ls(night, day, data, LSCosts(), start=2, end=7)
    i4, i5 = 2, 3
    assert res.daily_excess.iloc[i4] == pytest.approx(0.5 * (0.0 - rfn(data, 4)), abs=1e-15)   # return 0, carried
    bridged = 104.0 / (100.0 - 1.0) - 1.0                     # from the last close, the dividend on the new basis
    assert res.daily_excess.iloc[i5] == pytest.approx(
        (1 + 0.5 * (bridged - rfn(data, 5))) * (1 + 0.5 * (103.0 / 104.0 - 1)) - 1, abs=1e-15)
    assert ls_engine.market(data).bridged >= 1
    # nothing can be traded in a key on a day without its daily bar
    night2, day2 = night.copy(), day.copy()
    day2[4, 0] = 0.3
    night2[5, 0] = 0.3
    with pytest.raises(ValueError, match="no daily bar"):
        run_ls(night2, day2, data, LSCosts(), start=2, end=7)


def _stopping(fail: bool):
    data = tiny(40, keys=("AAA", "BBB"), rf=0.01)
    L = 30
    data.O[:, 1] = 100.0
    data.C[:, 1] = 100.0
    data.O[L, 1], data.C[L, 1] = (45.0, 40.0) if fail else (92.0, 90.0)
    data.has_bar[L + 1:, 1] = False           # no daily bar on the nine sessions after L
    refresh(data)
    return data, L


def test_a_shorted_stock_that_fails_is_covered_at_zero_and_gains_its_whole_value():
    data, L = _stopping(fail=True)
    mk = ls_engine.market(data)
    assert mk.stops == [(L, 1, "failed")]                   # 40 < half of the close 20 sessions earlier (100)
    night, day = weights(data, {"BBB": [(25, L, -0.3)]}, start=25)
    night[L + 1:, 1] = 0.0                                  # the holding ends at the close of its last day with a bar
    costs = one_bp_table("AAA", "BBB", bp=2.0)
    res = run_ls(night, day, data, costs, start=25, end=39)
    i = L - 25
    r_n = 45.0 / 100.0 - 1.0
    borrow = 0.01 * cdays(data, L) / 360 * 0.3
    # day[L]: -0.3 x (40/45 - 1) as usual, then worth zero at the close: +0.3 x (1 + 40/45 - 1): +0.3 in all
    assert res.daily_excess.iloc[i] == pytest.approx((1 - 0.3 * r_n - borrow) * (1 + 0.3) - 1, abs=1e-15)
    assert res.daily_gross_excess.iloc[i] == pytest.approx((1 - 0.3 * (r_n - rfn(data, L))) * 1.3 - 1, abs=1e-15)
    # the ending is a cover at that close, charged at that close's rate (2.35 bp)
    assert res.trading_cost.iloc[i + 1] == pytest.approx(0.3 * 2.35 * BP, abs=1e-18)
    assert res.daily_excess.iloc[i + 1] == pytest.approx(-0.3 * 2.35 * BP, abs=1e-15)
    assert (res.daily_excess.iloc[i + 2:] == 0).all()
    assert res.stopped == [{"day": data.sessions[L], "key": "BBB", "kind": "failed", "weight": -0.3}]
    t = res.trades
    assert len(t) == 1 and t.loc[0, "ended_by"] == "failed" and t.loc[0, "side"] == "short"
    assert t.loc[0, "exit_day"] == data.sessions[L] and t.loc[0, "exit_at"] == "close"
    # a long in the same stock loses its whole value
    night, day = weights(data, {"BBB": [(25, L, 0.3)]}, start=25)
    night[L + 1:, 1] = 0.0
    long = run_ls(night, day, data, costs, start=25, end=39)
    assert long.daily_excess.iloc[i] == pytest.approx((1 + 0.3 * (r_n - rfn(data, L))) * (1 - 0.3) - 1, abs=1e-15)


def test_a_quiet_stop_ends_at_the_close_without_a_loss_and_a_held_stop_must_end():
    data, L = _stopping(fail=False)
    assert ls_engine.market(data).stops == [(L, 1, "stopped_trading")]
    night, day = weights(data, {"BBB": [(25, L, -0.3)]}, start=25)
    night[L + 1:, 1] = 0.0
    res = run_ls(night, day, data, LSCosts(), start=25, end=39)
    i = L - 25
    r_n, r_d = 92.0 / 100.0 - 1, 90.0 / 92.0 - 1
    assert res.daily_excess.iloc[i] == pytest.approx(
        (1 - 0.3 * r_n - 0.01 * cdays(data, L) / 360 * 0.3) * (1 - 0.3 * r_d) - 1, abs=1e-15)
    assert res.trades.loc[0, "ended_by"] == "stopped_trading"
    night, day = weights(data, {"BBB": [(25, L, -0.3)]}, start=25)          # carried into the stop: refused
    with pytest.raises(ValueError, match="not ended"):
        run_ls(night, day, data, LSCosts(), start=25, end=39)


def test_g4_doubles_trading_and_borrow_but_never_the_bill_charge():
    data = tiny(10, keys=("AAA", "BBB"), rf=0.04)
    rng = np.random.default_rng(1)
    data.O[1:] *= 1 + rng.normal(0, 0.01, (9, 2))
    data.C[1:] = data.O[1:] * (1 + rng.normal(0, 0.01, (9, 2)))
    refresh(data)
    night, day = weights(data, {"AAA": [(1, 4, 0.4), (5, 9, -0.2)], "BBB": [(1, 9, -0.5)]}, start=1)
    base = one_bp_table("AAA", "BBB", bp=3.0)
    g4 = base.scaled(2.0)
    assert (g4.trading_multiplier, g4.borrow_multiplier, g4.bill_charge) == (2.0, 2.0, 1.0)
    a = run_ls(night, day, data, base, 1, 9)
    b = run_ls(night, day, data, g4, 1, 9)
    assert np.allclose(b.trading_cost, 2 * a.trading_cost, rtol=0, atol=1e-18) and (a.trading_cost > 0).any()
    assert np.allclose(b.borrow_fee, 2 * a.borrow_fee, rtol=0, atol=1e-18) and (a.borrow_fee.iloc[1:] > 0).all()
    assert np.array_equal(b.bill_charge, a.bill_charge) and (a.bill_charge.iloc[1:] > 0).all()
    assert np.array_equal(b.daily_gross_excess, a.daily_gross_excess)
    assert (b.daily_excess < a.daily_excess).all()
    assert base.scaled(2).scaled(1.5).trading_multiplier == 3.0 and base.trading_multiplier == 1.0


def test_trades_are_runs_of_one_sign():
    data = tiny(10, keys=("AAA", "BBB"))
    night, day = weights(data, {"AAA": [(1, 2, 0.2), (3, 4, 0.3), (5, 6, -0.2), (7, 9, 0.1)]}, start=1)
    res = run_ls(night, day, data, LSCosts(), 1, 9)
    assert res.n_trades == 3
    t = res.trades
    assert t["side"].tolist() == ["long", "short", "long"] and t["key"].tolist() == ["AAA"] * 3
    assert t["entry_day"].tolist() == [data.sessions[1], data.sessions[5], data.sessions[7]]
    assert t["ended_by"].tolist() == ["rule", "rule", "end_of_window"]
    assert t.loc[0, "exit_day"] == data.sessions[5] and t.loc[0, "exit_at"] == "open"
    # float dust is no position
    night2, day2 = night.copy(), day.copy()
    day2[1:, 1] = 1e-13
    night2[2:, 1] = 1e-13
    assert run_ls(night2, day2, data, LSCosts(), 1, 9).n_trades == 3


def test_the_trade_table_compounds_by_side():
    data = tiny(6, keys=("AAA",), rf=0.0)
    data.O[:, 0] = [100, 100, 102, 101, 103, 103]
    data.C[:, 0] = [100, 101, 101, 102, 103, 104]
    refresh(data)
    night, day = weights(data, {"AAA": [(1, 5, -0.5)]}, start=1)
    t = run_ls(night, day, data, LSCosts(), 1, 5).trades
    r = []
    for s in range(1, 6):
        if s > 1:
            r.append(data.O[s, 0] / data.C[s - 1, 0] - 1)
        r.append(data.C[s, 0] / data.O[s, 0] - 1)
    assert t.loc[0, "gross"] == pytest.approx(np.prod([1 - x for x in r]) - 1, abs=1e-14)
    assert t.loc[0, "segments"] == 9 and t.loc[0, "nights"] == 4 and t.loc[0, "weight"] == pytest.approx(-0.5)


# ====================================================================================================== A3: the parts
def test_the_per_session_components_add_up_to_the_daily_net_return():
    from ._ls_support import StubStack, make_data
    data = make_data(n_keys=24, seed=2, halts=10)            # shorts, halts, a failed stock and a quiet stop
    st = StubStack(sleeves=["SP06", "SP11", "SP19", "N2"])
    dec = st.decisions(data)
    s = st.score_start(data)
    nw, dw = st.held_weights(data, dec, start=s)
    res = run_ls(nw, dw, data, one_bp_table(*data.keys, bp=2.0), s, len(data.sessions) - 1)
    c = res.components
    n = len(res.days)
    for name in ("night_gross", "day_gross", "rf_night", "trading_cost_night", "trading_cost_day", "trading_cost",
                 "borrow_fee", "bill_charge", "long_exposure", "short_exposure", "gross_exposure"):
        a = getattr(c, name)
        assert isinstance(a, np.ndarray) and a.shape == (n,) and np.isfinite(a).all(), name
    night = c.night_gross - c.trading_cost_night - c.borrow_fee - c.bill_charge
    day = c.day_gross - c.trading_cost_day
    assert np.allclose((1 + night) * (1 + day) - 1, res.daily_excess.to_numpy(), rtol=0, atol=1e-15)
    assert np.allclose(c.daily_net, res.daily_excess.to_numpy(), rtol=0, atol=1e-15)
    assert np.allclose((1 + c.night_gross) * (1 + c.day_gross) - 1, res.daily_gross_excess.to_numpy(), rtol=0,
                       atol=1e-15)
    assert np.array_equal(c.trading_cost, c.trading_cost_night + c.trading_cost_day)
    assert np.allclose(c.trading_cost, res.trading_cost.to_numpy(), rtol=0, atol=1e-18)
    assert np.array_equal(c.borrow_fee, res.borrow_fee.to_numpy())
    assert np.array_equal(c.bill_charge, res.bill_charge.to_numpy())
    assert np.allclose(c.gross_exposure, c.long_exposure + c.short_exposure) and (c.short_exposure > 0).any()
    assert np.array_equal(c.rf_night[1:], ls_engine.market(data).rfn[s + 1:])
    assert (c.trading_cost_night > 0).sum() == len(res.stopped) >= 1         # only stopped stocks' endings
    assert any(x["kind"] == "failed" for x in res.stopped)
    half = res.slice("2018-01-01", "2019-06-30").components
    assert len(half.days) == len(res.slice("2018-01-01", "2019-06-30").days) > 300
    assert np.allclose(half.daily_net, res.slice("2018-01-01", "2019-06-30").daily_excess.to_numpy(), rtol=0,
                       atol=1e-15)
    c.night_gross[:] = 0.0                                    # the arrays are copies: the result is unchanged
    assert np.allclose(res.components.daily_net, res.daily_excess.to_numpy(), rtol=0, atol=1e-15)


# ====================================================================================================== costs
def test_the_cost_is_conventions_1_4_on_the_rest_half_spread():
    data = tiny(3, keys=("AAA", "BBB", "CCC", "DDD"), price=50.0)
    table = {"AAA": {"rest": {"2019": 2.0, "2023": 4.0}},      # 2021 is as near to both: the earlier, 2019
             "BBB": {"rest": {"2021": 0.1}},                    # under the floor: 0.15
             "CCC": {"open": {"2021": 9.0}, "rest": {"2020": 1.0, "2021": 1.2}}}   # the open's table is not used
    o, c = LSCosts(half_spread_table=table).rates(data)
    want = np.array([2.0 + 0.35, 0.15 + 0.35, 1.2 + 0.35, 0.5 * 0.01 / 50.0 / BP + 0.35]) * BP
    assert np.allclose(o[0], want, rtol=0, atol=1e-18) and np.allclose(c[0], want, rtol=0, atol=1e-18)
    assert LSCosts().open_rule == "rest_like_close" and LSCosts().borrow_fee_annual == 0.01


def test_the_pre_lockbox_costs_use_only_spreads_measured_up_to_2021(tmp_path, monkeypatch):
    path = tmp_path / "spreads.json"
    path.write_text(json.dumps({"keys": {"AAA": {"rest": {"2020": 2.0, "2023": 9.0}},
                                         "BBB": {"rest": {"2024": 7.0}}}}))
    monkeypatch.setattr(stock_runner.stockdata, "SPREAD_SUMMARY", path)
    costs = LSCosts.pre_lockbox(tmp_path / "snap" / stock_runner.SPREADS_SNAPSHOT)
    assert costs.half_spread_table == {"AAA": {"rest": {"2020": 2.0}}}
    data = tiny(2, keys=("AAA", "BBB"), start="2023-03-01", price=25.0)
    o, _ = costs.rates(data)
    assert o[0, 0] == pytest.approx((2.0 + 0.35) * BP)                       # 2020's, never 2023's
    assert o[0, 1] == pytest.approx(0.5 * 0.01 / 25.0 + 0.35 * BP)           # no value up to 2021: half a cent
    assert (tmp_path / "snap" / stock_runner.SPREADS_SNAPSHOT).exists()


# ====================================================================================================== the timing checks
def test_the_weights_must_keep_the_cards_timing():
    data = tiny(8, keys=("AAA", "BBB"))
    night, day = weights(data, {"AAA": [(2, 7, 0.5)]}, start=2)
    bad = night.copy()
    bad[2, 0] = 0.5                                      # held over the window's first night
    with pytest.raises(ValueError, match="first session"):
        run_ls(bad, day, data, LSCosts(), 2, 7)
    bad = night.copy()
    bad[5, 0] = 0.25                                     # a change over a night that is no stopped stock's ending
    with pytest.raises(ValueError, match="only at opening auctions"):
        run_ls(bad, day, data, LSCosts(), 2, 7)
    with pytest.raises(ValueError, match="shape"):
        run_ls(night[:, :1], day, data, LSCosts(), 2, 7)
    nan = day.copy()
    nan[3, 0] = np.nan
    with pytest.raises(ValueError, match="NaN"):
        run_ls(night, nan, data, LSCosts(), 2, 7)
    # dates work as well as indices; weights before the window are not read
    early = day.copy()
    early[0, 1] = 0.7
    res = run_ls(night, early, data, LSCosts(), str(data.sessions[2].date()), data.sessions[7])
    assert res.days[0] == data.sessions[2] and res.days[-1] == data.sessions[7]


def test_the_engine_never_changes_the_data():
    data = tiny(8, keys=("AAA", "BBB"), rf=0.02)
    data.has_bar[4, 1] = False
    refresh(data)
    before = {name: np.array(getattr(data, name), copy=True) for name in ("O", "C", "night", "day", "has_bar", "rf")}
    night, day = weights(data, {"AAA": [(2, 7, 0.5)]}, start=2)
    w = (night.copy(), day.copy())
    run_ls(night, day, data, one_bp_table("AAA"), 2, 7)
    for name, a in before.items():
        x = getattr(data, name)
        assert np.array_equal(a, x, equal_nan=True) and x.flags.writeable
    assert np.array_equal(w[0], night) and np.array_equal(w[1], day) and night.flags.writeable


def test_the_stop_rule_is_the_stock_engines():
    rng = np.random.default_rng(7)
    for _ in range(300):
        has = rng.random(rng.integers(5, 40)) < rng.uniform(0.3, 0.95)
        assert ls_engine.stop_days(has) == stock_engine._stop_days(has)


def test_netting_into_a_key_outside_the_universe_is_counted():
    data = tiny(6, keys=("AAA", "BBB"))
    data.U[3:, 1] = 0
    night, day = weights(data, {"BBB": [(1, 2, -0.2), (3, 5, 0.1)]}, start=1)   # rises at the open of 3, outside U
    assert run_ls(night, day, data, LSCosts(), 1, 5).rises_outside_universe() == 1


def test_the_result_reads_as_a_stock_result():
    from ._ls_support import StubStack, make_data
    data = make_data(n_keys=24, seed=11)
    st = StubStack(sleeves=["SP06", "SP19", "N2"])
    dec = st.decisions(data)
    s = st.score_start(data)
    nw, dw = st.held_weights(data, dec, start=s)
    res = run_ls(nw, dw, data, LSCosts(), s, len(data.sessions) - 1)
    m = summarize(res)
    assert m["trades"] == res.n_trades == len(res.trades) and m["first"] == str(data.sessions[s].date())
    assert m["mean_excess_annual"] == pytest.approx(res.mean * 252)
    half = stock_runner.slice_metrics(res, "2017-01-01", "2018-12-31", nominal=True)
    assert half["from"] == "2017-01-01" and half["sessions"] > 400 and "mean_excess_annual" in half
    sl = res.slice("2017-01-01", "2018-12-31")
    assert sl.n_trades == len(sl.trades) <= res.n_trades and (sl.trades["entry_day"] >= pd.Timestamp("2017-01-01")).all()
    assert np.allclose(res.daily_cost, res.trading_cost + res.borrow_fee + res.bill_charge)
    assert float(res.pnl_by_key.sum()) == pytest.approx(float(res.daily_excess.sum()), abs=0.05)


# ====================================================================================================== speed
def _big(D=1510, K=400, seed=3):
    from ._ls_support import FakeLSData
    rng = np.random.default_rng(seed)
    sessions = pd.bdate_range("2016-01-04", periods=D)
    O = 50 * np.exp(np.cumsum(rng.normal(0, 0.01, (D, K)), axis=0))
    C = O * (1 + rng.normal(0, 0.01, (D, K)))
    has = rng.random((D, K)) > 0.002
    data = FakeLSData(sessions, [f"K{k:03d}" for k in range(K)], O, O, O, C, np.full((D, K), 1e6),
                      np.zeros((D, K)), np.zeros((D, K)), np.ones((D, K)), np.zeros((D, K)), np.zeros((D, K)), has,
                      np.ones((D, K)), np.zeros((D, K)), np.zeros((D, K), dtype=int),
                      {"SPY": {"adj_close": np.full(D, 100.0), "volume": np.ones(D)}}, np.full(D, 0.01), {})
    refresh(data)
    day = np.zeros((D, K))
    target = np.zeros(K)
    for t in range(271, D):
        if t % 21 == 0:
            target = rng.normal(0, 0.004, K)
        day[t] = np.where(has[t], target, day[t - 1])
    mk = ls_engine.market(data)
    for L, k, _ in mk.stops:                  # end holdings carried into a stop, as R9 does
        day[L + 1:, k] = 0.0
    night = np.zeros((D, K))
    night[272:] = day[271:-1]
    for L, k, _ in mk.stops:
        night[L + 1:, k] = 0.0
    return data, night, day


def test_run_ls_is_fast_on_real_sized_arrays():
    data, night, day = _big()
    costs = LSCosts()
    run_ls(night, day, data, costs, 271, 1509)         # builds and keeps the market and the rates
    t0 = time.perf_counter()
    for _ in range(10):
        res = run_ls(night, day, data, costs, 271, 1509)
    per_run = (time.perf_counter() - t0) / 10
    print(f"\nrun_ls on {night.shape[0]} x {night.shape[1]} (window 1,239 sessions): {per_run * 1e3:.1f} ms a run")
    assert per_run < 0.25 and len(res.days) == 1239
