"""The builder's tests for slate 4 (cards H038 to H041): qlab/strategies/slate4.py and qlab/research/putmodel.py.

Synthetic data only: hand-worked positions for each class and its declared neighbours, a slow loop copy of H038
written from the card's segment description, Black-Scholes against a hand value, the put-writing account on a tiny
history worked by hand, expiry sessions across a Friday holiday, missing values, and the look-ahead test (passing on
every class, and catching a planted look-ahead version). Synthetic data proves the software, never the market.
PAPER research only.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from qlab import cal
from qlab.backtest import leak
from qlab.research import putmodel as pm
from qlab.strategies import incubator as inc
from qlab.strategies import slate4  # noqa: F401  (registers the classes)
from qlab.strategies.slate4 import (FixedRiskStack, ProfitLossExits, TreasuryCarrySlope,
                                    TrendGuardedPutWrite)

from .synth import panel_from_prices, random_panel

NAN = float("nan")


def _ts(s):
    return pd.Timestamp(s)


# =====================================================================================================================
# H038 profit_loss_exits
# =====================================================================================================================
def _h038_path():
    sess = cal.sessions("2021-03-01", "2021-04-30")[:14]
    closes = [100, 102, 111, 111, 111, 111, 94, 94, 94, 94, 94, 94, 94, 94]
    opens = [100.0] * 14
    return panel_from_prices(sess, {"SPY": opens}, {"SPY": [float(x) for x in closes]})


def test_h038_hand_targets_and_weights():
    p = _h038_path()
    st = inc.make("profit_loss_exits", {"pause_sessions": 3})
    assert st.symbols == ["SPY"]
    tgt = st.targets(p).to_numpy()
    # buy at the open of session 1; +11% at the close of 2 sells at the open of 3 (pause session 1); pause sessions
    # 3, 4, 5; buy again at the open of 6 (price paid 100); -6% at the close of 6 sells at the open of 7; and so on
    assert list(tgt) == [1, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1]
    wn, wd = st.weights(p)
    assert list(wd["SPY"]) == [0, 1, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0]
    assert list(wn["SPY"]) == [0, 0, 1, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0]   # the night before a sale is still held
    assert wn["SPY"].index.equals(p.sessions)


def test_h038_declared_neighbours():
    p = _h038_path()
    # one-week style short pause (1 here): out only for pause session 1, buy again at the next open
    t1 = inc.make("profit_loss_exits", {"pause_sessions": 1}).targets(p).to_numpy()
    assert list(t1[:9]) == [1, 1, 0, 1, 0, 1, 0, 1, 0]
    # twice as wide: neither the +11% nor the -6% reaches 20% / 10%
    t2 = inc.make("profit_loss_exits", {"take_profit": 0.20, "stop_loss": 0.10, "pause_sessions": 3}).targets(p)
    assert (t2 == 1.0).all()
    # half as wide: a -3% close stops it (the baseline holds it); then pause 3 sessions
    closes = [100, 97, 97, 97, 97, 97, 97, 97]
    sess = cal.sessions("2021-03-01", "2021-04-30")[:8]
    q = panel_from_prices(sess, {"SPY": [100.0] * 8}, {"SPY": [float(x) for x in closes]})
    half = inc.make("profit_loss_exits", {"take_profit": 0.05, "stop_loss": 0.025, "pause_sessions": 3}).targets(q)
    base = inc.make("profit_loss_exits", {"pause_sessions": 3}).targets(q)
    assert list(half) == [1, 0, 0, 0, 1, 0, 0, 0]
    assert (base == 1.0).all()
    # one-quarter pause is just a bigger number
    t63 = inc.make("profit_loss_exits", {"pause_sessions": 63}).targets(p)
    assert list(t63) == [1, 1] + [0] * 12


def test_h038_price_paid_is_the_buying_sessions_open():
    # bought at the open of session 1 at 100; the card's gain is measured from that open, not from the prior close
    sess = cal.sessions("2021-03-01", "2021-04-30")[:6]
    opens = [90.0, 100.0, 100, 100, 100, 100]
    closes = [90.0, 105.0, 104, 104, 104, 104]       # 105 / 100 = +5%: no exit (it would be +16.7% from 90)
    p = panel_from_prices(sess, {"SPY": opens}, {"SPY": closes})
    assert (inc.make("profit_loss_exits", {}).targets(p) == 1.0).all()


def _ref_h038(o, c, tp, sl, pause):
    """A slow copy straight from the card's segment text: buy at open b, sold at open s; out for pause sessions."""
    n = len(c)
    day = np.zeros(n)
    night = np.zeros(n)
    b = 1
    while b < n:
        paid = o[b]
        s = None
        for t in range(b, n):
            g = c[t] / paid - 1.0
            if g >= tp or g <= -sl:
                s = t + 1
                break
        end_day = (s - 1) if s is not None else n - 1
        day[b:end_day + 1] = 1.0
        for t in range(b + 1, (s if s is not None else n - 1) + 1):
            if t < n:
                night[t] = 1.0
        if s is None:
            break
        b = s + pause
    return night, day


@pytest.mark.parametrize("params", [
    {}, {"take_profit": 0.20, "stop_loss": 0.10}, {"take_profit": 0.05, "stop_loss": 0.025},
    {"pause_sessions": 5}, {"pause_sessions": 63}, {"take_profit": 0.02, "stop_loss": 0.01, "pause_sessions": 1}])
def test_h038_matches_slow_copy_on_random_walk(params):
    p = random_panel("2000-01-03", "2004-12-31", symbols=("SPY",), seed=3, vol=0.012)
    st = inc.make("profit_loss_exits", params)
    wn, wd = st.weights(p)
    o, c = p.fields["o"]["SPY"].to_numpy(), p.fields["c"]["SPY"].to_numpy()
    rn, rd = _ref_h038(o, c, st.params["take_profit"], st.params["stop_loss"], st.params["pause_sessions"])
    assert np.array_equal(wd["SPY"].to_numpy(), rd)
    assert np.array_equal(wn["SPY"].to_numpy(), rn)
    assert wd["SPY"].sum() > 100            # it does trade


def test_h038_missing_close_changes_nothing_and_params_validated():
    p = _h038_path()
    p.fields["c"].loc[p.sessions[4], "SPY"] = NAN
    t = inc.make("profit_loss_exits", {"pause_sessions": 3}).targets(p)
    assert list(t) == [1, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1]
    for bad in ({"take_profit": 0}, {"stop_loss": -0.1}, {"pause_sessions": 0}, {"pause_sessions": 2.5}):
        with pytest.raises(ValueError):
            inc.make("profit_loss_exits", bad)
    with pytest.raises(ValueError):
        inc.make("profit_loss_exits", {"nonsense": 1})


# =====================================================================================================================
# H039 treasury_carry_slope
# =====================================================================================================================
def _carry_panel():
    sess = cal.sessions("2021-01-04", "2021-04-30")
    spread = pd.Series(0.3, index=sess)
    spread[_ts("2021-01-28")] = -0.1          # the session before Jan's last session (Jan 29): read, so off
    spread[_ts("2021-01-29")] = 5.0           # the decision session's own value must NOT be used
    spread[_ts("2021-02-25")] = 0.7           # read at Feb's last session (Feb 26): above 0, 0.5, not above 1.0
    spread[_ts("2021-02-26")] = -3.0
    spread[_ts("2021-03-30")] = 1.2           # read at Mar 31: above 1.0
    spread[_ts("2021-03-31")] = NAN
    spread[_ts("2021-04-28")] = NAN           # Apr 29 is the last session; Apr 28 missing -> filled forward (1.2)
    px = {"IEF": [100.0] * len(sess), "TLT": [100.0] * len(sess), "T10Y3M": spread.to_numpy()}
    return panel_from_prices(sess, px, px)


def _on_days(wd, sym="IEF"):
    return list(wd.index[wd[sym] > 0].strftime("%m-%d"))


def test_h039_hand_baseline():
    p = _carry_panel()
    st = inc.make("treasury_carry_slope", {})
    assert st.symbols == ["IEF", "T10Y3M"]
    wn, wd = st.weights(p)
    assert (wn["T10Y3M"] == 0).all() and (wd["T10Y3M"] == 0).all()
    # Jan 29 reads -0.1 -> off for Feb; Feb 26 reads 0.7 -> on for March; Mar 31 reads 1.2 -> on for April;
    # Apr 29 reads (filled forward) 1.2 -> on from Apr 30 (the next session)
    days = _on_days(wd)
    assert days[0] == "03-01" and days[-1] == "04-30"
    assert "02-26" not in days and "03-31" in days and "04-01" in days
    nights = _on_days(wn)
    assert nights[0] == "03-02"                 # night[first session of March] belongs to the January decision: off
    assert "04-01" in nights                    # night[first session of April] is held (the sale/continue is at the open)
    assert (wn.sum(axis=1) <= 1).all() and (wd.sum(axis=1) <= 1).all()


def test_h039_off_then_on_segments_exact():
    p = _carry_panel()
    wn, wd = inc.make("treasury_carry_slope", {}).weights(p)
    s = p.sessions
    i = {d: k for k, d in enumerate(s.strftime("%m-%d"))}
    # off in February (Jan 29 reads -0.1)
    assert wd["IEF"].iloc[i["02-01"]:i["03-01"]].sum() == 0 and wn["IEF"].iloc[i["02-01"]:i["03-02"]].sum() == 0
    # on: day Mar 1 .. day Mar 31 and night Mar 2 .. night Apr 1 for the Feb decision (a month-long hold)
    assert (wd["IEF"].iloc[i["03-01"]:i["03-31"] + 1] == 1).all()
    assert (wn["IEF"].iloc[i["03-02"]:i["04-01"] + 1] == 1).all()


def test_h039_neighbours():
    p = _carry_panel()
    st_tlt = inc.make("treasury_carry_slope", {"fund": "TLT"})
    assert st_tlt.symbols == ["TLT", "T10Y3M"]
    assert _on_days(st_tlt.weights(p)[1], "TLT") == _on_days(inc.make("treasury_carry_slope", {}).weights(p)[1])
    d05 = _on_days(inc.make("treasury_carry_slope", {"threshold": 0.5}).weights(p)[1])
    d10 = _on_days(inc.make("treasury_carry_slope", {"threshold": 1.0}).weights(p)[1])
    assert d05[0] == "03-01"                    # 0.7 > 0.5
    assert d10[0] == "04-01"                    # 0.7 is not above 1.0; 1.2 is: on from April
    assert "03-15" not in d10


def test_h039_missing_spread_is_off_and_validation():
    p = _carry_panel()
    p.fields["c"].loc[:, "T10Y3M"] = NAN
    wn, wd = inc.make("treasury_carry_slope", {}).weights(p)
    assert wd.to_numpy().sum() == 0 and wn.to_numpy().sum() == 0
    with pytest.raises(ValueError):
        inc.make("treasury_carry_slope", {"threshold": float("nan")})
    with pytest.raises(ValueError):
        inc.make("treasury_carry_slope", {"bogus": 1})


# =====================================================================================================================
# H040 trend_guarded_put_write
# =====================================================================================================================
def _trend_panel(vals_by_month, start="2018-12-03", roll_close_override=None):
    """SPY constant within each calendar month at vals_by_month[k]; the put series is a flat 1."""
    sess = cal.sessions(start, "2019-12-31")
    months = sess.to_period("M")
    uniq = list(months.unique())
    spy = np.array([vals_by_month[uniq.index(m)] for m in months], dtype=float)
    ser = np.ones(len(sess))
    return panel_from_prices(sess, {"PUTMODEL_ATM": ser, "SPY": spy}, {"PUTMODEL_ATM": ser, "SPY": spy})


def test_h040_hand_decisions_with_good_friday_roll():
    # months: Dec18 .. Dec19 (13 months). With months=2 the decision at roll r reads c[r-1] (this month's value)
    # against the mean of the last two month-ends before it (the previous two months' values).
    vals = [10, 11, 12, 13, 9, 9, 12, 13, 14, 13, 12, 13, 14]
    p = _trend_panel(vals)
    st = inc.make("trend_guarded_put_write", {"months": 2})
    assert st.symbols == ["PUTMODEL_ATM", "SPY"]
    tgt = st.targets(p)
    rolls = pm.expiry_sessions(p.sessions)
    assert _ts("2019-04-18") in rolls and _ts("2019-04-19") not in rolls        # Good Friday is the third Friday
    # month k >= 2 (Feb 2019 = index 2): on iff vals[k] > mean(vals[k-1], vals[k-2]).
    # Dec 2018's roll is Dec 21 and Jan 2019's is Jan 18: neither has two month-ends before it -> off
    expect_by_month = {}
    for k in range(13):
        expect_by_month[k] = 1.0 if (k >= 3 and vals[k] > (vals[k - 1] + vals[k - 2]) / 2) else 0.0
    # Dec18 (k0): month-ends before Dec 21: none; Jan19 (k1): Dec 31 only; Feb19 (k2): Dec 31, Jan 31 -> two exist:
    # c[p]=vals[2]=12 > mean(10,11) -> on
    expect_by_month[2] = 1.0
    for k in range(1, 13):
        r = [d for d in rolls if d.to_period("M") == p.sessions[0].to_period("M") + k]
        assert len(r) == 1
        j = p.sessions.get_loc(r[0])
        nxt = p.sessions.get_loc(rolls[list(rolls).index(r[0]) + 1]) if r[0] != rolls[-1] else len(p.sessions)
        assert (tgt.iloc[j:nxt] == expect_by_month[k]).all(), (k, r[0])
    assert (tgt.iloc[:p.sessions.get_loc(rolls[0])] == 0).all()
    # the weights: strict timing, series only, signal column never held
    wn, wd = st.weights(p)
    assert (wd["SPY"] == 0).all() and (wn["SPY"] == 0).all()
    assert np.array_equal(wd["PUTMODEL_ATM"].to_numpy()[1:], tgt.to_numpy()[:-1])
    assert np.array_equal(wn["PUTMODEL_ATM"].to_numpy()[2:], tgt.to_numpy()[:-2])
    # first on cycle: roll Feb 15 2019 -> day weights from the next session
    feb_roll = _ts("2019-02-15")
    j = p.sessions.get_loc(feb_roll)
    assert wd["PUTMODEL_ATM"].iloc[j] == 0 and wd["PUTMODEL_ATM"].iloc[j + 1] == 1


def test_h040_decision_never_reads_the_roll_sessions_own_close():
    vals = [10, 11, 12, 13, 9, 9, 12, 13, 14, 13, 12, 13, 14]
    p = _trend_panel(vals)
    base = inc.make("trend_guarded_put_write", {"months": 2}).targets(p)
    q = p.copy()
    for r in pm.expiry_sessions(q.sessions):
        q.fields["c"].loc[r, "SPY"] = 1e6          # an absurd close on every roll session itself
    assert inc.make("trend_guarded_put_write", {"months": 2}).targets(q).equals(base)


def test_h040_neighbours_and_missing_values():
    vals = [10, 11, 12, 13, 9, 9, 12, 13, 14, 13, 12, 13, 14]
    p = _trend_panel(vals)
    # fewer than `months` month-ends -> off: the 12th month-end (Nov 29 2019) exists only before the Dec 20 roll
    t12 = inc.make("trend_guarded_put_write", {"months": 12}).targets(p)
    assert (t12.loc[:"2019-12-19"] == 0).all() and (t12.loc["2019-12-20":] == 1).all()   # 14 > mean of the 12 values
    t8 = inc.make("trend_guarded_put_write", {"months": 8}).targets(p)
    assert (t8.loc[:"2019-07-18"] == 0).all()            # the 8th month-end is Jul 31 2019, so no cycle can be on before the Aug roll
    # neighbours 3 and 4 only change the series name
    for ser in ("PUTMODEL_OTM5", "PUTMODEL_SPREAD10"):
        q = p.copy()
        q.fields["c"] = q.fields["c"].rename(columns={"PUTMODEL_ATM": ser})
        q.fields["o"] = q.fields["o"].rename(columns={"PUTMODEL_ATM": ser})
        st = inc.make("trend_guarded_put_write", {"series": ser, "months": 2})
        assert st.symbols == [ser, "SPY"]
        wn, wd = st.weights(q)
        assert np.array_equal(wd[ser].to_numpy(),
                              inc.make("trend_guarded_put_write", {"months": 2}).weights(p)[1]["PUTMODEL_ATM"].to_numpy())
    # a missing month-end close inside the window, or a missing close the day before a roll -> off for that cycle
    q = p.copy()
    q.fields["c"].loc[_ts("2019-01-31"), "SPY"] = NAN
    t = inc.make("trend_guarded_put_write", {"months": 2}).targets(q)
    assert (t.loc["2019-02-15":"2019-03-14"] == 0).all()        # Feb and Mar windows include Jan 31
    q = p.copy()
    q.fields["c"].loc[_ts("2019-09-19"), "SPY"] = NAN           # the session before the Sep 20 roll
    t = inc.make("trend_guarded_put_write", {"months": 2}).targets(q)
    assert (t.loc["2019-09-20":"2019-10-17"] == 0).all()
    for bad in ({"months": 0}, {"months": 2.5}, {"junk": 1}):
        with pytest.raises(ValueError):
            inc.make("trend_guarded_put_write", bad)


# =====================================================================================================================
# H041 fixed_risk_stack
# =====================================================================================================================
H041_COMPONENTS = [
    {"label": "H038", "strategy": "profit_loss_exits", "params": {"symbol": "SPY"}, "vol": 0.15},
    {"label": "H039", "strategy": "treasury_carry_slope", "params": {"fund": "IEF", "spread": "T10Y3M"}, "vol": 0.065},
    {"label": "H040", "strategy": "trend_guarded_put_write", "params": {"series": "PUTMODEL_ATM", "signal": "SPY"},
     "vol": 0.10},
]


def _stack_panel(seed=1):
    p = random_panel("2002-01-02", "2009-12-31", symbols=("SPY", "IEF", "T10Y3M", "PUTMODEL_ATM"), seed=seed, vol=0.012)
    k = np.arange(len(p.sessions))
    wave = 1.0 + 1.5 * np.sin(k / 180.0)
    for f in ("o", "c", "h", "l", "raw_o", "raw_c"):
        p.fields[f]["T10Y3M"] = wave
    return p


def test_h041_shares_and_sum_of_components():
    st = inc.make("fixed_risk_stack", {"components": H041_COMPONENTS})
    assert st.symbols == ["SPY", "IEF", "T10Y3M", "PUTMODEL_ATM"]
    assert abs(st.shares["H038"] - 0.208) < 5e-4 and abs(st.shares["H039"] - 0.480) < 5e-4
    assert abs(st.shares["H040"] - 0.312) < 5e-4 and abs(sum(st.shares.values()) - 1) < 1e-12
    p = _stack_panel()
    wn, wd = st.weights(p)
    parts = [inc.make(c["strategy"], c["params"]) for c in H041_COMPONENTS]
    exp_n = pd.DataFrame(0.0, index=p.sessions, columns=st.symbols)
    exp_d = exp_n.copy()
    for c, part in zip(H041_COMPONENTS, parts):
        n, d = part.weights(p)
        for s in part.symbols:
            exp_n[s] += st.shares[c["label"]] * n[s]
            exp_d[s] += st.shares[c["label"]] * d[s]
    assert np.allclose(wn.to_numpy(), exp_n.to_numpy()) and np.allclose(wd.to_numpy(), exp_d.to_numpy())
    assert (wn.sum(axis=1) <= 1 + 1e-9).all() and (wd.sum(axis=1) <= 1 + 1e-9).all()
    assert (wn >= 0).all().all() and (wd >= 0).all().all()
    assert (wd["T10Y3M"] == 0).all()
    assert wd["SPY"].max() <= st.shares["H038"] + 1e-12     # H040's signal column never adds weight to SPY


def test_h041_equal_capital_neighbour_and_validation():
    comps = [dict(c, vol=1.0) for c in H041_COMPONENTS]
    st = inc.make("fixed_risk_stack", {"components": comps})
    assert all(abs(v - 1 / 3) < 1e-12 for v in st.shares.values())
    with pytest.raises(ValueError):
        inc.make("fixed_risk_stack", {"components": comps[:1]})
    with pytest.raises(ValueError):
        inc.make("fixed_risk_stack", {"components": [dict(comps[0], vol=0), comps[1]]})
    with pytest.raises(ValueError):
        inc.make("fixed_risk_stack", {"components": [dict(comps[0], strategy="fixed_risk_stack"), comps[1]]})
    with pytest.raises(KeyError):
        inc.make("fixed_risk_stack", {"components": [dict(comps[0], strategy="nope"), comps[1]]})
    with pytest.raises(ValueError):
        inc.make("fixed_risk_stack", {"components": comps, "extra": 1})


def test_slate4_registered():
    for name in ("profit_loss_exits", "treasury_carry_slope", "trend_guarded_put_write", "fixed_risk_stack"):
        assert name in inc.REGISTRY
    assert {c.name for c in slate4.SLATE4} == {"profit_loss_exits", "treasury_carry_slope", "trend_guarded_put_write",
                                               "fixed_risk_stack"}


# =====================================================================================================================
# the look-ahead test
# =====================================================================================================================
class _Planted:
    """Mixin: the decision reads tomorrow's value (a planted look-ahead)."""

    def targets(self, panel):
        sym = self.symbols[-1] if isinstance(self, TrendGuardedPutWrite) else self.symbols[0]
        if isinstance(self, TreasuryCarrySlope):
            sym = self.params["spread"]
        c = panel.fields["c"][sym]
        return (c.shift(-1) > c).astype(float)


class PlantedExits(_Planted, ProfitLossExits):
    name = "planted_exits"


class PlantedCarry(_Planted, TreasuryCarrySlope):
    name = "planted_carry"


class PlantedTrend(_Planted, TrendGuardedPutWrite):
    name = "planted_trend"


def _leak_panel():
    p = _stack_panel(seed=2)
    return p


@pytest.mark.parametrize("name,params", [
    ("profit_loss_exits", {}), ("profit_loss_exits", {"take_profit": 0.05, "stop_loss": 0.025, "pause_sessions": 5}),
    ("treasury_carry_slope", {}), ("treasury_carry_slope", {"fund": "IEF", "threshold": 1.0}),
    ("trend_guarded_put_write", {}), ("trend_guarded_put_write", {"months": 8}),
    ("fixed_risk_stack", {"components": H041_COMPONENTS}),
])
def test_leak_check_passes(name, params):
    r = leak.check(inc.make(name, params), _leak_panel())
    assert r["ok"], r["failures"]


@pytest.mark.parametrize("cls,params", [
    (PlantedExits, {}), (PlantedCarry, {}), (PlantedTrend, {"months": 3})])
def test_leak_check_catches_planted_lookahead(cls, params):
    r = leak.check(cls(**params), _leak_panel())
    assert not r["ok"] and r["failures"]


def test_leak_check_catches_planted_lookahead_inside_a_stack():
    inc.REGISTRY["planted_exits"] = PlantedExits
    try:
        comps = [dict(H041_COMPONENTS[0], strategy="planted_exits", params={}), H041_COMPONENTS[1]]
        r = leak.check(inc.make("fixed_risk_stack", {"components": comps}), _leak_panel())
        assert not r["ok"]
    finally:
        inc.REGISTRY.pop("planted_exits", None)


# =====================================================================================================================
# putmodel: Black-Scholes, expiry sessions, the account
# =====================================================================================================================
def test_bs_put_hand_values():
    # the textbook case S=K=100, T=1, r=5%, q=0, vol 20%: put 5.5735 (call 10.4506; parity 10.4506 - 100 + 95.1229)
    assert pm.bs_put(100, 100, 1.0, 0.05, 0.0, 0.2) == pytest.approx(5.573526, abs=1e-5)
    # put-call parity with a dividend yield: C - P = S e^{-qT} - K e^{-rT}; call by the same formula via symmetry
    S, K, T, r, q, v = 100.0, 95.0, 0.5, 0.03, 0.018, 0.25
    d1 = (math.log(S / K) + (r - q + v * v / 2) * T) / (v * math.sqrt(T))
    d2 = d1 - v * math.sqrt(T)
    N = lambda x: 0.5 * math.erfc(-x / math.sqrt(2))  # noqa: E731
    call = S * math.exp(-q * T) * N(d1) - K * math.exp(-r * T) * N(d2)
    assert call - pm.bs_put(S, K, T, r, q, v) == pytest.approx(S * math.exp(-q * T) - K * math.exp(-r * T), abs=1e-10)
    # expiry: intrinsic
    assert pm.bs_put(90, 100, 0.0, 0.05, 0.01, 0.2) == 10.0 and pm.bs_put(110, 100, 0.0, 0.05, 0.01, 0.2) == 0.0
    assert pm.bs_put(90, 100, -0.1, 0.05, 0.01, 0.2) == 10.0
    # deep in the money is at least intrinsic discounted; far out of the money is near zero
    assert pm.bs_put(50, 100, 0.25, 0.0, 0.0, 0.2) == pytest.approx(50.0, abs=1e-6)
    assert pm.bs_put(200, 100, 0.25, 0.0, 0.0, 0.2) < 1e-10


def test_constants_are_the_cards():
    assert pm.VIX_TO_ATM == 1.15 and pm.DIV_YIELD == 0.018
    assert pm.SKEW == {0.0: 1.0, 0.05: 1.18, 0.10: 1.39}
    assert pm.HALF_SPREAD == {0.0: 0.036, 0.05: 0.0695, 0.10: 0.143}


def test_expiry_sessions_including_a_friday_holiday():
    s = cal.sessions("2019-01-01", "2019-12-31")
    e = pm.expiry_sessions(s)
    assert len(e) == 12 and e.isin(s).all()
    assert _ts("2019-04-18") in e and _ts("2019-04-19") not in e          # Good Friday 2019 is the third Friday
    assert _ts("2019-01-18") in e and _ts("2019-06-21") in e              # ordinary third Fridays
    assert all(d.weekday() == 4 for d in e if d != _ts("2019-04-18"))
    # a truncated range does not invent an expiry for the month it cuts off
    e2 = pm.expiry_sessions(cal.sessions("2019-03-01", "2019-04-10"))
    assert list(e2) == [_ts("2019-03-15")]
    # 2014: Good Friday April 18 again
    assert _ts("2014-04-17") in pm.expiry_sessions(cal.sessions("2014-01-01", "2014-12-31"))


def _inputs(spy_vals, vix=23.0, irx=0.0, start="2021-01-04"):
    sess = cal.sessions(start, "2021-03-31")
    spy = pd.Series(spy_vals, index=sess) if not np.isscalar(spy_vals) else pd.Series(float(spy_vals), index=sess)
    return spy, pd.Series(vix, index=sess), pd.Series(irx, index=sess)


def test_account_hand_worked_atm_zero_rate():
    spy, vix, irx = _inputs(100.0)
    spy[_ts("2021-02-19"):] = 95.0                         # falls through the Feb expiry and stays
    v = pm.build_series(spy, vix, irx, "ATM")
    assert v.index[0] == _ts("2021-01-15") and v.index[-1] == _ts("2021-03-31")
    assert v.iloc[0] == 1.0
    sig = 23.0 / 100 / 1.15
    q = 0.018
    # Jan 15: sell n = 1/100 puts struck 100 expiring Feb 19 (35 days) at mid x (1 - 0.036)
    mid0 = pm.bs_put(100, 100, 35 / 365, 0.0, q, sig)
    n0 = 1 / 100
    cash = 1 + n0 * mid0 * (1 - 0.036)
    # Jan 19 (after the MLK holiday): rate 0 so no accrual; marked at 31 days to go
    t = _ts("2021-01-19")
    assert v[t] == pytest.approx(cash - n0 * pm.bs_put(100, 100, 31 / 365, 0.0, q, sig), abs=1e-12)
    # Feb 19: settle at intrinsic 5 per put, then sell new puts struck 95, n = cash / 95, expiring Mar 19 (28 days)
    cash -= n0 * 5.0
    n1 = cash / 95.0
    mid1 = pm.bs_put(95, 95, 28 / 365, 0.0, q, sig)
    cash += n1 * mid1 * (1 - 0.036)
    assert v[_ts("2021-02-19")] == pytest.approx(cash - n1 * mid1, abs=1e-12)
    # Feb 22: marked at 25 days to go
    assert v[_ts("2021-02-22")] == pytest.approx(cash - n1 * pm.bs_put(95, 95, 25 / 365, 0.0, q, sig), abs=1e-12)
    # Mar 19: expires at the money: settles for 0; then a new put expiring Apr 16 (28 days) is sold at 95
    cash -= 0.0
    n2 = cash / 95.0
    mid2 = pm.bs_put(95, 95, 28 / 365, 0.0, q, sig)
    cash += n2 * mid2 * (1 - 0.036)
    assert v[_ts("2021-03-19")] == pytest.approx(cash - n2 * mid2, abs=1e-12)
    assert v.notna().all() and (v > 0).all()


def test_account_cash_accrues_actual_over_360_on_the_previous_rate():
    spy, vix, irx = _inputs(100.0, irx=3.6)
    irx[_ts("2021-01-19"):] = 7.2                         # a change of rate: accrual uses the PREVIOUS session's rate
    v = pm.build_series(spy, vix, irx, "ATM")
    sig = 23.0 / 100 / 1.15
    q = 0.018
    n0 = 1 / 100
    cash = 1 + n0 * pm.bs_put(100, 100, 35 / 365, 0.036, q, sig) * (1 - 0.036)
    # Jan 19: 4 calendar days from Jan 15 at the Jan 15 rate (3.6%); the formula's rate on Jan 19 is 7.2%
    cash *= 1 + 0.036 * 4 / 360
    assert v[_ts("2021-01-19")] == pytest.approx(cash - n0 * pm.bs_put(100, 100, 31 / 365, 0.072, q, sig), abs=1e-12)
    # Jan 20: one day at the Jan 19 rate 7.2%
    cash *= 1 + 0.072 * 1 / 360
    assert v[_ts("2021-01-20")] == pytest.approx(cash - n0 * pm.bs_put(100, 100, 30 / 365, 0.072, q, sig), abs=1e-12)


def test_account_otm5_and_spread10_hand_worked():
    spy, vix, irx = _inputs(100.0)
    spy[_ts("2021-02-19"):] = 80.0                        # a 20% fall through both strikes
    sig = 23.0 / 100 / 1.15
    q = 0.018
    # OTM5: sold put struck 95 at skew 1.18, half spread 6.95%
    v5 = pm.build_series(spy, vix, irx, "OTM5")
    n = 1 / 95.0
    mid = pm.bs_put(100, 95, 35 / 365, 0.0, q, sig * 1.18)
    cash = 1 + n * mid * (1 - 0.0695)
    assert v5.iloc[0] == 1.0
    assert v5[_ts("2021-01-19")] == pytest.approx(cash - n * pm.bs_put(100, 95, 31 / 365, 0.0, q, sig * 1.18), abs=1e-12)
    cash -= n * 15.0                                       # 95 - 80
    n1 = cash / (80 * 0.95)
    mid1 = pm.bs_put(80, 76, 28 / 365, 0.0, q, sig * 1.18)
    cash += n1 * mid1 * (1 - 0.0695)
    assert v5[_ts("2021-02-19")] == pytest.approx(cash - n1 * mid1, abs=1e-12)
    # SPREAD10: sell ATM (3.6%), buy the wing struck 90 at skew 1.39 (14.3% over mid); same n = 1 / K_sold
    vs = pm.build_series(spy, vix, irx, "SPREAD10")
    n = 1 / 100.0
    sold = pm.bs_put(100, 100, 35 / 365, 0.0, q, sig)
    wing = pm.bs_put(100, 90, 35 / 365, 0.0, q, sig * 1.39)
    cash = 1 + n * sold * (1 - 0.036) - n * wing * (1 + 0.143)
    mark = lambda c, nn, S, K, K2, d: (  # noqa: E731
        c - nn * pm.bs_put(S, K, d / 365, 0.0, q, sig) + nn * pm.bs_put(S, K2, d / 365, 0.0, q, sig * 1.39))
    assert vs[_ts("2021-01-19")] == pytest.approx(mark(cash, n, 100, 100, 90, 31), abs=1e-12)
    cash -= n * 20.0                                       # sold put: 100 - 80
    cash += n * 10.0                                       # wing: 90 - 80
    n1 = cash / 80.0
    sold1 = pm.bs_put(80, 80, 28 / 365, 0.0, q, sig)
    wing1 = pm.bs_put(80, 72, 28 / 365, 0.0, q, sig * 1.39)
    cash += n1 * sold1 * (1 - 0.036) - n1 * wing1 * (1 + 0.143)
    assert vs[_ts("2021-02-19")] == pytest.approx(mark(cash, n1, 80, 80, 72, 28), abs=1e-12)
    # the wing makes a loss no worse than the naked put's in the fall
    va = pm.build_series(spy, vix, irx, "ATM")
    assert vs[_ts("2021-02-19")] > va[_ts("2021-02-19")]


def test_account_missing_values_are_carried_and_series_is_causal():
    spy, vix, irx = _inputs(100.0)
    rng = np.random.default_rng(0)
    spy = spy * (1 + rng.normal(0, 0.01, len(spy))).cumprod()
    vix = vix + rng.normal(0, 2, len(vix))
    clean = pm.build_series(spy, vix, irx + 4.0, "ATM")
    holes = spy.copy(), vix.copy(), (irx + 4.0).copy()
    holes[0][_ts("2021-02-03")] = NAN           # a day without an SPY close
    holes[1][_ts("2021-02-04")] = NAN           # a day without a VIX close
    holes[2][_ts("2021-02-05")] = NAN           # a day without a rate
    v = pm.build_series(*holes, "ATM")
    assert v.notna().all() and (v > 0).all() and v.index.equals(clean.index)
    assert clean.loc[:"2021-02-02"].equals(v.loc[:"2021-02-02"])         # nothing before the hole moves
    # a missing SPY close carries the last value of the close, so its mark differs from the clean one only by data
    # (the day's value differs, but no NaN appears and the roll is unaffected)
    # causal: truncating the inputs gives the same history, and changing later inputs changes nothing earlier
    cut = _ts("2021-02-24")
    short = pm.build_series(spy.loc[:cut], vix.loc[:cut], (irx + 4.0).loc[:cut], "ATM")
    assert np.allclose(short.to_numpy(), clean.loc[:cut].to_numpy(), atol=0, rtol=1e-14)
    spy2, vix2 = spy.copy(), vix.copy()
    spy2.loc["2021-02-25":] *= 0.5
    vix2.loc["2021-02-25":] *= 2.0
    alt = pm.build_series(spy2, vix2, irx + 4.0, "ATM")
    assert np.allclose(alt.loc[:cut].to_numpy(), clean.loc[:cut].to_numpy(), atol=0, rtol=1e-14)


def test_build_series_rejects_unknown_kind_and_starts_at_the_first_expiry():
    spy, vix, irx = _inputs(100.0, start="2021-01-04")
    with pytest.raises(ValueError):
        pm.build_series(spy, vix, irx, "PUT5")
    # SPY starting after the January expiry: the first value is on the February expiry
    spy, vix, irx = _inputs(100.0, start="2021-01-20")
    assert pm.build_series(spy, vix, irx, "ATM").index[0] == _ts("2021-02-19")
    # SPY starting exactly on an expiry session: that session is the first
    spy, vix, irx = _inputs(100.0, start="2021-01-15")
    assert pm.build_series(spy, vix, irx, "SPREAD10").index[0] == _ts("2021-01-15")


def test_write_series_layout(tmp_path, monkeypatch):
    from qlab.data import store
    seen = {}

    def fake_write(name, df, source):
        seen[name] = (df, source)
        return {"rows": len(df)}

    monkeypatch.setattr(store, "_write", fake_write)
    sess = cal.sessions("2021-01-04", "2021-03-31")
    fakes = {"SPY": pd.DataFrame({"close": 100.0}, index=sess), "VIX": pd.DataFrame({"close": 23.0}, index=sess),
             "^IRX": pd.DataFrame({"close": 1.0}, index=sess)}
    monkeypatch.setattr(store, "load", lambda name: fakes[name])
    pm.write_series(kinds=("ATM", "SPREAD10"))
    assert set(seen) == {"PUTMODEL_ATM", "PUTMODEL_SPREAD10"}
    df, source = seen["PUTMODEL_ATM"]
    assert list(df.columns) == ["open", "high", "low", "close", "adj_close", "volume", "dividend", "split"]
    assert (df["close"] == df["adj_close"]).all()
    assert df["open"].iloc[0] == df["close"].iloc[0]
    assert np.array_equal(df["open"].to_numpy()[1:], df["close"].to_numpy()[:-1])
    assert (df["high"] >= df[["open", "close"]].max(axis=1) - 1e-15).all()
    assert (df["low"] <= df[["open", "close"]].min(axis=1) + 1e-15).all()
    assert (df[["volume", "dividend", "split"]] == 0).all().all()
    assert "putmodel" in source and "1.15" in source
