"""Truth tests for the intraday engine: cases where the right answer is known in advance.

Expected values are written out by hand from research/CONVENTIONS-INTRADAY.md (version 1.3), or
come from a slow copy of the specification written with plain loops (`_reference`). Synthetic
data only, except two tests at the end that check the loader's bookkeeping on stored minute bars
(shapes, prices in the right slots, the split factor; no trading rule is ever computed on real
data here).
"""
from __future__ import annotations

import math
import time

import numpy as np
import pandas as pd
import pytest

from qlab import cal, config
from qlab.backtest import stats
from qlab.backtest.metrics import max_drawdown
from qlab.data import minute as minute_store
from qlab.data import sources, store
from qlab.intraday import leak, metrics, twins
from qlab.intraday.base import IntradayStrategy
from qlab.intraday.costs import IntradayCostModel
from qlab.intraday.engine import IntradayResult, run_intraday
from qlab.intraday.panel import MinutePanel, build_minute_panel

from .synth_minute import bars_panel, random_minute_panel

BP = 1e-4
NAN = float("nan")
TRADE_COLUMNS = ["day", "symbol", "entry_minute", "exit_minute", "minutes", "weight", "gross", "ret"]


def _w(values) -> np.ndarray:
    """Weights for one symbol from a list of minutes (one day) or a list of days."""
    arr = np.array(values, dtype=float)
    if arr.ndim == 1:
        arr = arr[None, :]
    return arr[:, :, None]


def _side(price: float, tick=0.01, floor_bps=0.15, extra_bps=0.35) -> float:
    """Section 5, for one symbol on one day."""
    return max(floor_bps * BP, 0.5 * tick / price) + extra_bps * BP


# =====================================================================================
# The specification again, with plain loops. Slow; for small panels only.
# =====================================================================================
def _reference(W: np.ndarray, panel: MinutePanel, costs: IntradayCostModel) -> dict:
    D, M, N = panel.o.shape
    o, c = panel.o, panel.c
    table = costs.half_spread_table or {}
    out = {k: [] for k in ("net", "gross", "cost", "exposure", "turnover")}
    trades, zeroed = [], 0
    for d in range(D):
        nd = int(panel.n_minutes[d])
        last = nd - 1
        F = np.full((nd, N), np.nan)
        L = np.full(N, np.nan)
        side = np.full((nd, N), np.nan)                   # cost per side in each minute of the day
        year = panel.days[d].year
        for i, sym in enumerate(panel.symbols):
            traded = [m for m in range(nd) if not np.isnan(o[d, m, i])]
            so_far = np.nan                              # px: the last traded price so far today
            for m in range(nd):
                if not np.isnan(o[d, m, i]):
                    F[m, i] = o[d, m, i]                  # the minute has a trade: its open
                elif not np.isnan(so_far):
                    F[m, i] = so_far                      # otherwise the last traded price before m
                else:
                    later = [k for k in traded if k > m]  # no trade yet today: the order waits
                    if later:
                        F[m, i] = o[d, later[0], i]
                if not np.isnan(c[d, m, i]):
                    so_far = c[d, m, i]
            L[i] = so_far
            measured = table.get(sym) or {}
            if measured:                                  # the nearest year in the table, the earlier one on a tie
                nearest = min(measured, key=lambda y: (abs(int(y) - year), int(y)))
                for m in range(nd):
                    half = measured[nearest]["open" if m < costs.open_minutes else "rest"] * BP
                    side[m, i] = costs.multiplier * (max(costs.floor_bps * BP, half) + costs.extra_bps * BP)
            elif traded:                                  # half a cent on the open of the day's first bar with a trade
                half = 0.5 * costs.tick / o[d, traded[0], i]
                side[:, i] = costs.multiplier * (max(costs.floor_bps * BP, half) + costs.extra_bps * BP)
        w = W[d, :nd].copy()
        r = np.zeros((nd, N))
        for m in range(nd):
            for i in range(N):
                buy, sell = F[m, i], (F[m + 1, i] if m < last else L[i])
                if np.isnan(buy) or np.isnan(sell):
                    if w[m, i] != 0:
                        zeroed += 1
                        w[m, i] = 0.0
                else:
                    r[m, i] = sell / buy - 1.0
        net = gross = 1.0
        cost_total = traded_value = held = 0.0
        for m in range(nd):
            g = sum(w[m, i] * r[m, i] for i in range(N))
            cost = 0.0
            for i in range(N):
                change = abs(w[m, i] - (w[m - 1, i] if m > 0 else 0.0))
                if change:
                    cost += change * side[m, i]
                    traded_value += change
                if m == last and w[m, i]:
                    cost += w[m, i] * side[last, i]        # the closing sale, charged in the last minute at its rate
                    traded_value += w[m, i]
            net *= 1.0 + g - cost
            gross *= 1.0 + g
            cost_total += cost
            held += w[m].sum()
        out["net"].append(net - 1.0)
        out["gross"].append(gross - 1.0)
        out["cost"].append(cost_total)
        out["exposure"].append(held / nd)
        out["turnover"].append(traded_value)
        for i, sym in enumerate(panel.symbols):
            m = 0
            while m < nd:
                if w[m, i] != 0:
                    a = m
                    while m + 1 < nd and w[m + 1, i] != 0:
                        m += 1
                    growth = 1.0
                    for k in range(a, m + 1):
                        growth *= 1.0 + r[k, i]
                    sold_at = side[m + 1, i] if m < last else side[last, i]
                    trades.append((d, a, i, sym, m, m - a + 1, float(np.mean(w[a:m + 1, i])), growth - 1.0,
                                   growth - 1.0 - side[a, i] - sold_at))
                m += 1
    trades.sort(key=lambda t: t[:3])                       # by day, entry minute, symbol position
    out["trades"] = trades
    out["zeroed"] = zeroed
    return out


def _assert_matches_reference(W, panel, costs):
    res = run_intraday(W, panel, costs)
    ref = _reference(np.asarray(W, dtype=float), panel, costs)
    kw = dict(rtol=1e-11, atol=1e-14)
    np.testing.assert_allclose(res.daily_excess.to_numpy(), ref["net"], **kw)
    np.testing.assert_allclose(res.daily_gross_excess.to_numpy(), ref["gross"], **kw)
    np.testing.assert_allclose(res.daily_cost.to_numpy(), ref["cost"], **kw)
    np.testing.assert_allclose(res.exposure.to_numpy(), ref["exposure"], **kw)
    np.testing.assert_allclose(res.turnover.to_numpy(), ref["turnover"], **kw)
    assert res.zeroed_weights == ref["zeroed"]
    tr = res.trades
    assert list(tr.columns) == TRADE_COLUMNS
    assert len(tr) == len(ref["trades"])
    if len(tr):
        assert [panel.days.get_loc(day) for day in tr["day"]] == [t[0] for t in ref["trades"]]
        assert tr["entry_minute"].tolist() == [t[1] for t in ref["trades"]]
        assert tr["symbol"].tolist() == [t[3] for t in ref["trades"]]
        assert tr["exit_minute"].tolist() == [t[4] for t in ref["trades"]]
        assert tr["minutes"].tolist() == [t[5] for t in ref["trades"]]
        np.testing.assert_allclose(tr["weight"].to_numpy(), [t[6] for t in ref["trades"]], **kw)
        np.testing.assert_allclose(tr["gross"].to_numpy(), [t[7] for t in ref["trades"]], **kw)
        np.testing.assert_allclose(tr["ret"].to_numpy(), [t[8] for t in ref["trades"]], **kw)
    return res


def _random_weights(panel: MinutePanel, seed: int, hold: float = 0.5, block: int = 3) -> np.ndarray:
    """Valid random weights: blocks of holdings of random size, some resized without closing."""
    rng = np.random.default_rng(seed)
    D, M, N = panel.o.shape
    n_blocks = -(-M // block)
    on = np.repeat(rng.random((D, n_blocks, N)) < hold, block, axis=1)[:, :M]
    size = np.repeat(rng.random((D, -(-M // 2), N)), 2, axis=1)[:, :M]
    W = np.where(on, size, 0.0)
    total = W.sum(axis=2, keepdims=True)
    W = np.where(total > 1.0, W / np.where(total > 0, total, 1.0), W)
    W[np.arange(M)[None, :] >= panel.n_minutes[:, None]] = 0.0
    return W


# =====================================================================================
# 1. Exactness: hand-computed days
# =====================================================================================
def test_hand_computed_day_follows_the_specification_to_the_letter():
    p = bars_panel(o=[100, 101, 102, 103, 104], c=[100.5, 101.5, 102.5, 103.5, 104.5])
    res = run_intraday(_w([0, 1, 1, 0, 0.5]), p)
    assert isinstance(res, IntradayResult)
    s = _side(100.0)
    assert s == pytest.approx(0.85 * BP, rel=1e-12)             # half a cent on $100 is 0.5 bp, plus 0.35
    # buy at the open of minute 1 (101), sell at the open of minute 3 (103); buy half at 104, closing sale at 104.5
    g = [0.0, 102 / 101 - 1, 103 / 102 - 1, 0.0, 0.5 * (104.5 / 104 - 1)]
    cost = [0.0, 1.0 * s, 0.0, 1.0 * s, 0.5 * s + 0.5 * s]      # last minute: buy 0.5, and the closing sale of 0.5
    net = 1.0
    gross = 1.0
    for g_m, c_m in zip(g, cost):
        net *= 1.0 + g_m - c_m
        gross *= 1.0 + g_m
    assert res.daily_excess.iloc[0] == pytest.approx(net - 1.0, rel=1e-12)
    assert res.daily_gross_excess.iloc[0] == pytest.approx(gross - 1.0, rel=1e-12)
    assert res.daily_cost.iloc[0] == pytest.approx(3.0 * s, rel=1e-12)
    assert res.turnover.iloc[0] == pytest.approx(3.0)          # 1 in, 1 out, 0.5 in, 0.5 closing sale
    assert res.exposure.iloc[0] == pytest.approx(2.5 / 5)
    assert res.zeroed_weights == 0
    assert list(res.daily_excess.index) == list(p.days) and res.symbols == ["AAA"]

    tr = res.trades
    assert list(tr.columns) == TRADE_COLUMNS and len(tr) == 2
    first, second = tr.iloc[0], tr.iloc[1]
    assert (first["day"], first["symbol"]) == (p.days[0], "AAA")
    assert (first["entry_minute"], first["exit_minute"], first["minutes"]) == (1, 2, 2)
    assert first["weight"] == 1.0
    assert first["gross"] == pytest.approx(103 / 101 - 1, rel=1e-12)
    assert first["ret"] == pytest.approx(103 / 101 - 1 - 2 * s, rel=1e-12)
    assert (second["entry_minute"], second["exit_minute"], second["minutes"]) == (4, 4, 1)
    assert second["weight"] == 0.5
    assert second["gross"] == pytest.approx(104.5 / 104 - 1, rel=1e-12)
    assert second["ret"] == pytest.approx(104.5 / 104 - 1 - 2 * s, rel=1e-12)
    # $10,000 through the day, to the cent
    assert round(10_000 * (1 + float(res.daily_excess.iloc[0])), 2) == round(10_000 * net, 2)


def test_closing_sale_is_at_the_last_traded_price_and_charged_in_the_last_minute():
    # the last two minutes have no trade: the session's last traded price is the 10.25 close of minute 2
    p = bars_panel(o=[10, 10.1, 10.2, NAN, NAN], c=[10.05, 10.15, 10.25, NAN, NAN])
    np.testing.assert_array_equal(p.px()[0, :, 0], [10.05, 10.15, 10.25, 10.25, 10.25])
    np.testing.assert_array_equal(p.fill_open()[0, :, 0], [10, 10.1, 10.2, 10.25, 10.25])
    assert p.last_price()[0, 0] == 10.25
    res = run_intraday(_w([0, 0, 1, 1, 1]), p)
    s = _side(10.0)
    assert s == pytest.approx(5.35 * BP, rel=1e-12)             # half a cent on $10 is 5 bp
    r2 = 10.25 / 10.2 - 1                                       # minutes 3 and 4 earn nothing: no trade moved the price
    expected = (1 + r2 - s) * (1 + 0.0) * (1 + 0.0 - s) - 1     # entry cost in minute 2, the closing sale's in minute 4
    assert res.daily_excess.iloc[0] == pytest.approx(expected, rel=1e-12)
    # charging the sale in the last minute is not the same number as charging it with the entry
    assert abs(expected - ((1 + r2 - 2 * s) - 1)) > 1e-9
    assert res.daily_cost.iloc[0] == pytest.approx(2 * s, rel=1e-12)
    assert res.turnover.iloc[0] == pytest.approx(2.0)
    assert res.exposure.iloc[0] == pytest.approx(3 / 5)
    tr = res.trades.iloc[0]
    assert (tr["entry_minute"], tr["exit_minute"], tr["minutes"], tr["weight"]) == (2, 4, 3, 1.0)
    assert tr["gross"] == pytest.approx(10.25 / 10.2 - 1, rel=1e-12)
    assert tr["ret"] == pytest.approx(10.25 / 10.2 - 1 - 2 * s, rel=1e-12)


def test_day_return_is_the_product_over_minutes_not_the_sum():
    p = bars_panel(o=[100, 110, 121, 133.1], c=[110, 121, 133.1, 146.41])      # +10% every minute
    res = run_intraday(_w([1, 1, 1, 1]), p, IntradayCostModel(tick=0.0, extra_bps=0.0, floor_bps=0.0))
    assert res.daily_excess.iloc[0] == pytest.approx(1.1 ** 4 - 1, rel=1e-12)
    assert res.daily_excess.iloc[0] != pytest.approx(0.4, rel=1e-3)
    assert res.daily_cost.iloc[0] == 0.0
    s = 10 * BP
    res = run_intraday(_w([1, 1, 1, 1]), p, IntradayCostModel(tick=0.0, extra_bps=10.0, floor_bps=0.0))
    assert res.daily_excess.iloc[0] == pytest.approx((1.1 - s) * 1.1 * 1.1 * (1.1 - s) - 1, rel=1e-12)
    assert res.daily_gross_excess.iloc[0] == pytest.approx(1.1 ** 4 - 1, rel=1e-12)
    assert res.daily_cost.iloc[0] == pytest.approx(2 * s, rel=1e-12)


def test_cost_per_side_comes_from_the_days_first_traded_price():
    # cheap symbol: the cent matters. First trade of the day is at 5.00, even though it ends at 6
    p = bars_panel(o=[[5.0, 5.5, 6.0], [400.0, 400.0, 400.0]], c=[[5.5, 6.0, 6.0], [400.0, 400.0, 400.0]])
    side = IntradayCostModel().side_cost(p)
    assert side.shape == (2, 3, 1)                              # one rate per day, minute and symbol
    np.testing.assert_allclose(side[0, :, 0], 0.5 * 0.01 / 5.0 + 0.35 * BP, rtol=1e-12)      # 10 bp + 0.35 bp, all day
    np.testing.assert_allclose(side[1, :, 0], 0.15 * BP + 0.35 * BP, rtol=1e-12)             # $400: the floor applies
    res = run_intraday(_w([[0, 1, 0], [0, 1, 0]]), p)                                  # in at minute 1, out at minute 2
    assert res.daily_cost.iloc[0] == pytest.approx(2 * (10.35 * BP), rel=1e-12)       # priced off 5.00, not 5.50
    assert res.daily_cost.iloc[1] == pytest.approx(2 * (0.5 * BP), rel=1e-12)
    assert res.daily_excess.iloc[0] == pytest.approx((1 + 6.0 / 5.5 - 1 - 10.35 * BP) * (1 - 10.35 * BP) - 1, rel=1e-12)
    assert res.daily_excess.iloc[1] == pytest.approx((1 - 0.5 * BP) * (1 - 0.5 * BP) - 1, rel=1e-12)
    assert res.trades["ret"].tolist() == pytest.approx([6.0 / 5.5 - 1 - 2 * 10.35 * BP, -2 * 0.5 * BP], rel=1e-12)


def test_trades_are_runs_within_one_day_and_nothing_is_held_overnight():
    # held from the first minute of day 1 to the last minute of day 2: two trades, and the gap 102 -> 110 is not earned
    p = bars_panel(o=[[100, 101], [110, 111]], c=[[100.5, 102], [110.5, 112]])
    res = run_intraday(_w([[1, 1], [1, 1]]), p)
    s1, s2 = _side(100.0), _side(110.0)
    d1 = (1 + 101 / 100 - 1 - s1) * (1 + 102 / 101 - 1 - s1) - 1
    d2 = (1 + 111 / 110 - 1 - s2) * (1 + 112 / 111 - 1 - s2) - 1
    np.testing.assert_allclose(res.daily_excess.to_numpy(), [d1, d2], rtol=1e-12)
    np.testing.assert_allclose(res.turnover.to_numpy(), [2.0, 2.0])
    np.testing.assert_allclose(res.exposure.to_numpy(), [1.0, 1.0])
    tr = res.trades
    assert len(tr) == 2
    assert tr["day"].tolist() == list(p.days)
    assert tr["entry_minute"].tolist() == [0, 0] and tr["exit_minute"].tolist() == [1, 1]
    np.testing.assert_allclose(tr["gross"], [102 / 100 - 1, 112 / 110 - 1], rtol=1e-12)
    np.testing.assert_allclose(tr["ret"], [102 / 100 - 1 - 2 * s1, 112 / 110 - 1 - 2 * s2], rtol=1e-12)
    total = (1 + d1) * (1 + d2) - 1
    assert total < 112 / 100 - 1 - 0.07                        # nowhere near buy-and-hold: the night is not held


def test_two_symbols_and_a_holding_that_changes_size_is_one_trade():
    o = np.array([[[100, 20], [102, 20.2], [101, 20.1], [103, 20.4]]], dtype=float)
    c = np.array([[[101, 20.1], [101.5, 20.15], [102, 20.3], [104, 20.5]]], dtype=float)
    p = bars_panel(o, c, symbols=["AAA", "BBB"])
    W = np.array([[[0.5, 0.5], [0.25, 0.5], [0.25, 0.0], [0.0, 0.75]]])
    res = run_intraday(W, p)
    sa, sb = _side(100.0), _side(20.0)
    assert sb == pytest.approx(2.85 * BP, rel=1e-12)
    ra = [102 / 100 - 1, 101 / 102 - 1, 103 / 101 - 1, 104 / 103 - 1]
    rb = [20.2 / 20 - 1, 20.1 / 20.2 - 1, 20.4 / 20.1 - 1, 20.5 / 20.4 - 1]
    g = [0.5 * ra[0] + 0.5 * rb[0], 0.25 * ra[1] + 0.5 * rb[1], 0.25 * ra[2], 0.75 * rb[3]]
    cost = [0.5 * sa + 0.5 * sb, 0.25 * sa, 0.5 * sb, 0.25 * sa + 0.75 * sb + 0.75 * sb]
    net = np.prod([1 + a - b for a, b in zip(g, cost)]) - 1
    assert res.daily_excess.iloc[0] == pytest.approx(net, rel=1e-12)
    assert res.daily_gross_excess.iloc[0] == pytest.approx(np.prod([1 + a for a in g]) - 1, rel=1e-12)
    assert res.daily_cost.iloc[0] == pytest.approx(sum(cost), rel=1e-12)
    assert res.turnover.iloc[0] == pytest.approx(3.5)
    assert res.exposure.iloc[0] == pytest.approx((1.0 + 0.75 + 0.25 + 0.75) / 4)
    tr = res.trades
    assert tr["symbol"].tolist() == ["AAA", "BBB", "BBB"]      # by day, entry minute, then symbol
    assert tr["entry_minute"].tolist() == [0, 0, 3] and tr["exit_minute"].tolist() == [2, 1, 3]
    assert tr["minutes"].tolist() == [3, 2, 1]
    np.testing.assert_allclose(tr["weight"], [(0.5 + 0.25 + 0.25) / 3, 0.5, 0.75], rtol=1e-12)
    np.testing.assert_allclose(tr["gross"], [103 / 100 - 1, 20.1 / 20 - 1, 20.5 / 20.4 - 1], rtol=1e-12)
    np.testing.assert_allclose(tr["ret"], [103 / 100 - 1 - 2 * sa, 20.1 / 20 - 1 - 2 * sb, 20.5 / 20.4 - 1 - 2 * sb],
                               rtol=1e-12)
    assert tr["weight"].iloc[1] == 0.5 and tr["weight"].iloc[2] == 0.75       # a constant weight comes back exactly


def test_doing_nothing_scores_exactly_zero():
    p = random_minute_panel(n_days=6, n_slots=12, seed=3)
    res = run_intraday(np.zeros(p.o.shape), p)
    for series in (res.daily_excess, res.daily_gross_excess, res.daily_cost, res.exposure, res.turnover):
        assert (series == 0.0).all() and len(series) == 6
    assert res.trades.empty and list(res.trades.columns) == TRADE_COLUMNS and res.zeroed_weights == 0
    s = metrics.summarize(res)
    assert s["mean_excess_annual"] == 0.0 and s["trades"] == 0 and s["sharpe"] == 0.0
    assert math.isnan(s["win_rate"]) and math.isnan(s["share_positive_years"]) and s["n_years_active"] == 0


def test_bad_weights_are_refused():
    p = bars_panel(o=[[1, 1, 1, 1], [1, 1, NAN, NAN]], c=[[1, 1, 1, 1], [1, 1, NAN, NAN]], n_minutes=[4, 2])
    good = _w([[0, 1, 1, 0], [1, 1, 0, 0]])
    run_intraday(good, p)
    for bad_value in (-0.1, -1e-9, -2e-12, 1.5, 1.0 + 1e-8, NAN, float("inf"), -float("inf")):
        bad = good.copy()
        bad[0, 1, 0] = bad_value
        with pytest.raises(ValueError):
            run_intraday(bad, p)
    ok = good.copy()
    ok[0, 1, 0] = 1.0 + 5e-10                                    # inside the 1e-9 tolerance
    run_intraday(ok, p)
    for wrong_shape in (good[:, :, 0], good[:1], good[:, :3], np.concatenate([good, good], axis=2), good.ravel()):
        with pytest.raises(ValueError):
            run_intraday(wrong_shape, p)
    late = good.copy()
    late[1, 2, 0] = 0.5                                          # day 2 has only 2 minutes
    with pytest.raises(ValueError):
        run_intraday(late, p)
    two = bars_panel(np.ones((1, 3, 2)), np.ones((1, 3, 2)))
    with pytest.raises(ValueError):
        run_intraday(np.full((1, 3, 2), 0.6), two)               # 0.6 + 0.6 > 1
    run_intraday(np.full((1, 3, 2), 0.5), two)


def test_rounding_noise_below_zero_counts_as_zero_and_the_input_is_never_changed():
    p = random_minute_panel(n_days=3, n_slots=6, symbols=("AAA", "BBB"), seed=2, never_trades=[(1, 1)],
                            early_close={2: 4})
    clean = np.zeros(p.o.shape)
    clean[:, 1:4, 0] = 0.5
    clean[1, 2:4, 1] = 0.25                                      # asked for where BBB never trades: dropped
    noisy = clean.copy()
    noisy[0, 0, 0] = -1e-12                                      # the edge of the tolerance
    noisy[0, 5, 1] = -3e-13
    noisy[2, 5, 0] = -1e-13                                      # beyond day 3's four minutes: still "zero" there
    before = noisy.copy()
    a, b = run_intraday(clean, p), run_intraday(noisy, p)
    np.testing.assert_array_equal(noisy, before)                 # neither clipped nor zeroed in the caller's array
    for name in ("daily_excess", "daily_gross_excess", "daily_cost", "exposure", "turnover"):
        assert getattr(a, name).equals(getattr(b, name))
    assert a.zeroed_weights == b.zeroed_weights == 2 and len(a.trades) == len(b.trades) == 3
    read_only = clean.copy()
    read_only.setflags(write=False)
    assert run_intraday(read_only, p).daily_excess.equals(a.daily_excess)


# =====================================================================================
# 2. Missing data
# =====================================================================================
def test_minutes_with_no_trade_carry_the_last_price_forward():
    p = bars_panel(o=[100, NAN, NAN, 103, NAN], c=[100.5, NAN, NAN, 103.5, NAN])
    np.testing.assert_array_equal(p.px()[0, :, 0], [100.5, 100.5, 100.5, 103.5, 103.5])
    np.testing.assert_array_equal(p.fill_open()[0, :, 0], [100, 100.5, 100.5, 103, 103.5])
    assert p.last_price()[0, 0] == 103.5
    assert p.v[0, :, 0].tolist() == [100, 0, 0, 100, 0]
    s = _side(100.0)
    # bought in a minute with no trade, at the last traded price 100.5; sold at the open of minute 3
    res = run_intraday(_w([0, 1, 1, 0, 0]), p)
    assert res.daily_excess.iloc[0] == pytest.approx((1 + 0.0 - s) * (1 + 103 / 100.5 - 1) * (1 - s) - 1, rel=1e-12)
    assert res.trades["gross"].iloc[0] == pytest.approx(103 / 100.5 - 1, rel=1e-12)
    # held through everything: 100 -> 100.5 -> 100.5 -> 103 -> 103.5 -> closing sale at 103.5
    res = run_intraday(_w([1, 1, 1, 1, 1]), p)
    expected = (1 + 100.5 / 100 - 1 - s) * 1.0 * (103 / 100.5) * (103.5 / 103) * (1 + 0.0 - s) - 1
    assert res.daily_excess.iloc[0] == pytest.approx(expected, rel=1e-12)
    assert res.daily_gross_excess.iloc[0] == pytest.approx(103.5 / 100 - 1, rel=1e-12)
    assert res.zeroed_weights == 0


def test_late_first_trade_the_order_waits_for_the_first_open():
    p = bars_panel(o=[NAN, NAN, 50, 51, 52], c=[NAN, NAN, 50.5, 51.5, 52.5])
    px = p.px()[0, :, 0]
    assert np.isnan(px[:2]).all() and px[2:].tolist() == [50.5, 51.5, 52.5]
    np.testing.assert_array_equal(p.fill_open()[0, :, 0], [50, 50, 50, 51, 52])      # the order waits for minute 2
    s = _side(50.0)
    assert s == pytest.approx(1.35 * BP, rel=1e-12)             # the day's first traded price is 50
    res = run_intraday(_w([1, 1, 1, 0, 0]), p)                   # sent at 09:30, filled at 50, sold at the open of minute 3
    assert res.zeroed_weights == 0
    assert res.daily_excess.iloc[0] == pytest.approx((1 - s) * 1.0 * (1 + 51 / 50 - 1) * (1 - s) - 1, rel=1e-12)
    assert res.daily_gross_excess.iloc[0] == pytest.approx(0.02, rel=1e-12)
    assert res.exposure.iloc[0] == pytest.approx(3 / 5)
    tr = res.trades.iloc[0]
    assert (tr["entry_minute"], tr["exit_minute"], tr["minutes"]) == (0, 2, 3)
    assert tr["gross"] == pytest.approx(0.02, rel=1e-12) and tr["ret"] == pytest.approx(0.02 - 2 * s, rel=1e-12)


def test_symbol_that_never_trades_on_a_day_is_dropped_and_counted():
    o = np.array([[[100, NAN], [101, NAN], [102, NAN]],
                  [[100, 20], [101, 21], [102, 22]]], dtype=float)
    c = np.array([[[101, NAN], [102, NAN], [103, NAN]],
                  [[101, 21], [102, 22], [103, 23]]], dtype=float)
    p = bars_panel(o, c, symbols=["AAA", "BBB"])
    assert np.isnan(p.fill_open()[0, :, 1]).all() and np.isnan(p.px()[0, :, 1]).all()
    assert np.isnan(p.last_price()[0, 1]) and p.last_price()[1, 1] == 23
    side = IntradayCostModel().side_cost(p)
    assert (side[0, :, 1] == 0.0).all() and (side[[0, 1, 1], :, [0, 0, 1]] > 0).all()      # zero on a day with no trade
    W = np.zeros((2, 3, 2))
    W[:, :, 0] = 0.5
    W[:, :2, 1] = 0.5                                            # BBB wanted in minutes 0 and 1 of both days
    res = run_intraday(W, p)
    assert res.zeroed_weights == 2                               # the two BBB weights of day 1
    only_a = np.zeros((1, 3, 1))
    only_a[:, :, 0] = 0.5
    alone = run_intraday(only_a, bars_panel(o[:1, :, :1], c[:1, :, :1]))
    assert res.daily_excess.iloc[0] == pytest.approx(alone.daily_excess.iloc[0], rel=1e-12)     # no cost, no return from BBB
    assert res.turnover.iloc[0] == pytest.approx(1.0) and res.exposure.iloc[0] == pytest.approx(0.5)
    assert np.isfinite(res.daily_excess).all() and np.isfinite(res.daily_cost).all()
    sa, sb = _side(100.0), _side(20.0)
    day2 = ((1 + 0.5 * 0.01 + 0.5 * 0.05 - 0.5 * sa - 0.5 * sb)
            * (1 + 0.5 * (102 / 101 - 1) + 0.5 * (22 / 21 - 1))
            * (1 + 0.5 * (103 / 102 - 1) - 0.5 * sb - 0.5 * sa) - 1)       # BBB sold at the open of minute 2
    assert res.daily_excess.iloc[1] == pytest.approx(day2, rel=1e-12)
    assert res.trades["symbol"].tolist() == ["AAA", "AAA", "BBB"]
    assert res.trades["day"].tolist() == [p.days[0], p.days[1], p.days[1]]
    # the same for a symbol with a measured half-spread: zero on the day it does not trade, its own rate on the other
    measured = IntradayCostModel(half_spread_table={"BBB": {2024: {"open": 3.0, "rest": 3.0}}})
    assert (measured.side_cost(p)[0, :, 1] == 0.0).all()
    np.testing.assert_allclose(measured.side_cost(p)[1, :, 1], 3.35 * BP, rtol=1e-12)
    assert run_intraday(W, p, measured).zeroed_weights == 2


def test_early_close_day_ends_at_its_own_last_minute():
    # three days of four slots; the middle one closes after two minutes
    o = [[10, 11, 12, 13], [20, 21, NAN, NAN], [30, 31, 32, 33]]
    c = [[11, 12, 13, 14], [21, 22, NAN, NAN], [31, 32, 33, 34]]
    p = bars_panel(o, c, n_minutes=[4, 2, 4])
    assert p.n_minutes.tolist() == [4, 2, 4]
    assert p.last_price()[:, 0].tolist() == [14, 22, 34]
    assert np.isnan(p.px()[1, 2:, 0]).all() and np.isnan(p.fill_open()[1, 2:, 0]).all()
    W = _w([[1, 1, 1, 1], [1, 1, 0, 0], [0, 0, 1, 1]])
    res = run_intraday(W, p)
    s = _side(20.0)
    short_day = (1 + 21 / 20 - 1 - s) * (1 + 22 / 21 - 1 - s) - 1          # entry in minute 0, closing sale in minute 1
    assert res.daily_excess.iloc[1] == pytest.approx(short_day, rel=1e-12)
    assert res.turnover.iloc[1] == pytest.approx(2.0)           # one buy and the closing sale: nothing counted twice
    assert res.exposure.iloc[1] == pytest.approx(1.0)           # the mean over the day's own two minutes
    assert res.daily_cost.iloc[1] == pytest.approx(2 * s, rel=1e-12)
    assert res.trades["exit_minute"].tolist() == [3, 1, 3] and res.trades["minutes"].tolist() == [4, 2, 2]
    assert res.trades["gross"].iloc[1] == pytest.approx(22 / 20 - 1, rel=1e-12)
    bad = W.copy()
    bad[1, 2, 0] = 1.0
    with pytest.raises(ValueError):
        run_intraday(bad, p)
    _assert_matches_reference(W, p, IntradayCostModel())


def test_data_beyond_the_session_is_ignored_even_if_it_is_passed_in():
    # after-hours bars on an early close must not become the closing price or a waiting order's fill
    o = np.array([[10.0, NAN, 77.0, 78.0]])
    c = np.array([[10.5, NAN, 77.5, 78.5]])
    given_o = o[:, :, None].copy()
    p = MinutePanel(pd.DatetimeIndex(["2024-03-04"]), ["AAA"], given_o, given_o, given_o, c[:, :, None],
                    np.full((1, 4, 1), 9.0), [2], vw=given_o)
    assert np.isnan(p.o[0, 2:, 0]).all() and np.isnan(p.c[0, 2:, 0]).all() and (p.v[0, 2:, 0] == 0).all()
    assert np.isnan(p.vw[0, 2:, 0]).all() and p.vw[0, 0, 0] == 10.0
    assert given_o[0, 2, 0] == 77.0                              # the caller's array is not touched
    assert p.last_price()[0, 0] == 10.5
    np.testing.assert_array_equal(p.fill_open()[0, :2, 0], [10.0, 10.5])
    res = run_intraday(_w([1, 1, 0, 0]), p)
    assert res.daily_gross_excess.iloc[0] == pytest.approx(10.5 / 10 - 1, rel=1e-12)


@pytest.mark.parametrize("seed", range(8))
def test_engine_matches_the_slow_reference_on_messy_panels(seed):
    rng = np.random.default_rng(100 + seed)
    n_symbols = 1 + seed % 3
    p = random_minute_panel(
        n_days=6, n_slots=14, symbols=[f"S{i}" for i in range(n_symbols)], seed=seed, vol=4e-3,
        missing=[0.0, 0.3, 0.6][seed % 3], late_first={(1, 0): 5, (4, n_symbols - 1): 13},
        never_trades=[(2, 0)] if seed % 2 else [(2, n_symbols - 1), (5, 0)],
        early_close={3: 6, 5: 1} if seed % 4 else {0: 9}, start_price=[100.0, 8.0, 900.0][seed % 3])
    costs = [IntradayCostModel(), IntradayCostModel().scaled(2.0),
             IntradayCostModel(tick=0.02, extra_bps=1.0, floor_bps=2.0, open_minutes=4,       # a measured symbol
                               half_spread_table={"S0": {2009: {"open": 9.0, "rest": 1.0}, 2012: {"open": 5.0, "rest": 4.0}}})
             ][seed % 3]
    for k in range(3):
        W = _random_weights(p, seed=int(rng.integers(1 << 30)), hold=[0.3, 0.6, 0.95][k], block=[1, 3, 5][k])
        _assert_matches_reference(W, p, costs)
    full = np.where(np.arange(14)[None, :, None] < p.n_minutes[:, None, None], 1.0 / n_symbols, 0.0)
    res = _assert_matches_reference(np.broadcast_to(full, p.o.shape).copy(), p, costs)
    assert res.zeroed_weights > 0                                # the never-traded days were asked for and dropped


# =====================================================================================
# The panel and the cost model
# =====================================================================================
def test_panel_constructor_defaults_and_refusals():
    days = pd.DatetimeIndex(["2024-03-04", "2024-03-05"])
    grid = np.ones((2, 3, 1))
    p = MinutePanel(days, ["AAA"], grid, grid, grid, grid, grid, [3, 3])
    assert p.vw.shape == (2, 3, 1) and np.isnan(p.vw).all()                      # the defaults of section 2
    assert p.overnight.shape == p.day_return.shape == (2, 1) and np.isnan(p.overnight).all() and np.isnan(p.day_return).all()
    assert p.split_factor.shape == (2, 1) and (p.split_factor == 1.0).all()
    assert p.aux == {} and p.known == {}
    assert p.n_minutes.dtype.kind == "i"
    assert all(a.dtype == np.float64 for a in (p.o, p.h, p.l, p.c, p.vw, p.v, p.overnight, p.day_return, p.split_factor))
    assert isinstance(p.days, pd.DatetimeIndex) and p.symbols == ["AAA"]
    ints = np.ones((2, 3, 1), dtype=int)
    assert MinutePanel(days, ["AAA"], ints, ints, ints, ints, ints, np.array([3.0, 2.0])).o.dtype == np.float64
    with pytest.raises(ValueError):
        MinutePanel(days, ["AAA"], grid, grid, grid, grid, grid, [3, 4])                 # more minutes than slots
    with pytest.raises(ValueError):
        MinutePanel(days, ["AAA"], grid, grid, grid, grid, grid, [3, 0])
    with pytest.raises(ValueError):
        MinutePanel(days, ["AAA"], grid, grid, grid, grid, grid, [3])
    with pytest.raises(ValueError):
        MinutePanel(days, ["AAA"], grid, grid, grid, grid[:, :2], grid, [3, 3])          # fields of different sizes
    with pytest.raises(ValueError):
        MinutePanel(days, ["AAA"], grid, grid, grid, grid, grid, [3, 3], vw=grid[:, :2])
    with pytest.raises(ValueError):
        MinutePanel(days, ["AAA"], grid, grid, grid, None, grid, [3, 3])                  # only vw may be left out
    with pytest.raises(ValueError):
        MinutePanel(days, ["AAA", "BBB"], grid, grid, grid, grid, grid, [3, 3])
    with pytest.raises(ValueError):
        MinutePanel(days[::-1], ["AAA"], grid, grid, grid, grid, grid, [3, 3])           # days must increase
    with pytest.raises(ValueError):
        MinutePanel(days.tz_localize("America/New_York"), ["AAA"], grid, grid, grid, grid, grid, [3, 3])
    for field in ("overnight", "day_return", "split_factor"):
        with pytest.raises(ValueError):
            MinutePanel(days, ["AAA"], grid, grid, grid, grid, grid, [3, 3], **{field: np.zeros((3, 1))})
    three = pd.DatetimeIndex(["2024-03-04", "2024-03-05", "2024-03-06"])
    vix, fomc = pd.Series([15.0, 16.0, 17.0], index=three), pd.Series([0, 1, 0], index=three)
    q = MinutePanel(days, ["AAA"], grid, grid, grid, grid, grid, [3, 3], grid * 2, [[0.01], [0.02]], [[0.03], [0.04]],
                    [[2.0], [1.0]], {"VIX": vix}, {"fomc": fomc})                         # the order of section 2
    assert (q.vw == 2.0).all() and q.overnight.tolist() == [[0.01], [0.02]] and q.day_return.tolist() == [[0.03], [0.04]]
    assert q.split_factor.tolist() == [[2.0], [1.0]]
    assert q.aux["VIX"].index.equals(days) and q.aux["VIX"].tolist() == [15.0, 16.0]
    assert q.known["fomc"].index.equals(days) and q.known["fomc"].tolist() == [0, 1]
    assert MinutePanel(days, ["AAA"], grid, grid, grid, grid, grid, [3, 3], known={"cpi": [1, 0]}).known["cpi"].tolist() == [1, 0]


def test_panel_copy_truncate_and_slice_days_are_independent():
    p = random_minute_panel(n_days=5, n_slots=8, symbols=("AAA", "BBB"), seed=2, early_close={4: 3})
    p.split_factor[:2] = 2.0
    q = p.copy()
    for name in ("o", "h", "l", "c", "vw", "v", "overnight", "day_return", "split_factor"):
        np.testing.assert_array_equal(getattr(q, name), getattr(p, name))
        getattr(q, name)[:] = -7.0
        assert not (getattr(p, name) == -7.0).any(), name
    q.aux["VIX"].iloc[:] = 0.0
    q.known["early_close"].iloc[:] = 9
    q.n_minutes[:] = 1
    assert (p.aux["VIX"] > 0).all() and p.known["early_close"].tolist() == [0, 0, 0, 0, 1]
    assert p.n_minutes.tolist() == [8, 8, 8, 8, 3] and list(q.aux) == ["VIX"] and list(q.known) == ["early_close"]
    t = p.truncate_days(3)
    assert len(t.days) == 3 and t.days.equals(p.days[:3]) and t.symbols == p.symbols
    assert t.o.shape == t.vw.shape == (3, 8, 2) and t.overnight.shape == t.day_return.shape == (3, 2)
    assert len(t.aux["VIX"]) == 3 and len(t.known["early_close"]) == 3
    np.testing.assert_array_equal(t.c, p.c[:3])
    np.testing.assert_array_equal(t.split_factor, p.split_factor[:3])
    np.testing.assert_array_equal(t.px(), p.px()[:3])
    np.testing.assert_array_equal(t.fill_open(), p.fill_open()[:3])
    t.c[:] = -5.0
    assert (p.c[~np.isnan(p.c)] > 0).all()
    assert len(p.truncate_days(0).days) == 0 and len(p.truncate_days(99).days) == 5
    with pytest.raises(ValueError):
        p.truncate_days(-1)
    # slice_days(a, b): sessions a to b-1
    s = p.slice_days(2, 5)
    assert s.days.equals(p.days[2:5]) and s.n_minutes.tolist() == [8, 8, 3] and s.symbols == p.symbols
    for name in ("o", "h", "l", "c", "vw", "v", "overnight", "day_return", "split_factor"):
        np.testing.assert_array_equal(getattr(s, name), getattr(p, name)[2:5])
    assert s.aux["VIX"].equals(p.aux["VIX"].iloc[2:5]) and s.known["early_close"].tolist() == [0, 0, 1]
    np.testing.assert_array_equal(s.px(), p.px()[2:5])
    np.testing.assert_array_equal(s.first_trade_minute(), p.first_trade_minute()[2:5])
    s.o[:] = -1.0
    s.overnight[:] = 5.0
    assert (p.o[~np.isnan(p.o)] > 0).all() and (p.overnight != 5.0).all()
    assert len(p.slice_days(3, 3).days) == 0 and len(p.slice_days(4, 2).days) == 0      # nothing, not an error
    assert p.slice_days(-3, 2).days.equals(p.days[:2]) and p.slice_days(3, 99).days.equals(p.days[3:])


def test_first_trade_minute():
    o = np.array([[[10.0, NAN], [10.0, NAN], [10.0, 20.0], [10.0, 20.0]],
                  [[NAN, NAN], [NAN, 5.0], [NAN, NAN], [3.0, 5.0]],
                  [[NAN, 1.0], [NAN, 1.0], [7.0, NAN], [7.0, 1.0]]])
    p = bars_panel(o, o, symbols=["AAA", "BBB"], n_minutes=[4, 4, 2])
    first = p.first_trade_minute()
    assert first.shape == (3, 2) and first.dtype.kind == "i"
    assert first.tolist() == [[0, 2], [3, 1], [-1, 0]]            # day 3 has two minutes: AAA's 7.0 is after its close


@pytest.mark.parametrize("seed", range(4))
def test_px_fill_open_and_last_price_follow_their_definitions(seed):
    p = random_minute_panel(n_days=5, n_slots=12, symbols=("AAA", "BBB"), seed=seed, missing=0.5,
                            late_first={(0, 0): 4}, never_trades=[(1, 1)], early_close={2: 7})
    px, fill, last = p.px(), p.fill_open(), p.last_price()
    assert px.shape == fill.shape == p.o.shape and last.shape == (5, 2)
    for d in range(5):
        nd = int(p.n_minutes[d])
        for i in range(2):
            traded = [m for m in range(nd) if not np.isnan(p.o[d, m, i])]
            for m in range(12):
                if m >= nd or not traded:
                    assert np.isnan(px[d, m, i]) and np.isnan(fill[d, m, i])
                    continue
                before = [k for k in traded if k < m]
                upto = [k for k in traded if k <= m]
                if upto:
                    assert px[d, m, i] == p.c[d, upto[-1], i]
                else:
                    assert np.isnan(px[d, m, i])
                if m in traded:
                    assert fill[d, m, i] == p.o[d, m, i]
                elif before:
                    assert fill[d, m, i] == p.c[d, before[-1], i] == px[d, m - 1, i]
                else:
                    assert fill[d, m, i] == p.o[d, traded[0], i]
            if traded:
                assert last[d, i] == p.c[d, traded[-1], i] == px[d, nd - 1, i]
            else:
                assert np.isnan(last[d, i])
    assert np.isnan(fill[1, :, 1]).all()


def test_cost_model_one_cent_rule_and_scaling():
    m = IntradayCostModel()
    assert (m.tick, m.extra_bps, m.floor_bps, m.multiplier, m.half_spread_table, m.open_minutes) == (
        0.01, 0.35, 0.15, 1.0, None, 15)
    assert IntradayCostModel(0.02, 1.0, 2.0, 3.0, {"A": {}}, 5).open_minutes == 5         # the order of section 5
    o = np.array([[[700.0, 10.0, 33.0]] * 2, [[25.0, 2.0, 33.0]] * 2])
    p = bars_panel(o, o, symbols=["SPY", "LOW", "MID"])
    side = m.side_cost(p)
    assert side.shape == (2, 2, 3)
    expected = np.array([[0.15 + 0.35, 5.0 + 0.35, 0.5 * 0.01 / 33.0 / BP + 0.35],          # $700: the floor
                         [2.0 + 0.35, 25.0 + 0.35, 0.5 * 0.01 / 33.0 / BP + 0.35]]) * BP
    np.testing.assert_allclose(side, np.repeat(expected[:, None, :], 2, axis=1), rtol=1e-12)      # the same all day
    np.testing.assert_allclose(m.scaled(2.0).side_cost(p), 2.0 * side, rtol=1e-12)
    np.testing.assert_allclose(IntradayCostModel(multiplier=3.0).side_cost(p), 3.0 * side, rtol=1e-12)
    assert m.multiplier == 1.0 and m.scaled(2.0).scaled(1.5).multiplier == 3.0
    np.testing.assert_allclose(IntradayCostModel(tick=0.02, extra_bps=1.0, floor_bps=2.0).side_cost(p)[0, 0],
                               np.array([2.0 + 1.0, 10.0 + 1.0, 0.5 * 0.02 / 33.0 / BP + 1.0]) * BP, rtol=1e-12)
    # the price is the open of the day's first bar with a trade, and slots beyond the session cost nothing
    q = bars_panel(o=[[NAN, 20.0, 25.0, 25.0], [50.0, 50.0, NAN, NAN]], c=[[NAN, 25.0, 25.0, 25.0], [50.0, 40.0, NAN, NAN]],
                   n_minutes=[4, 2])
    side = m.side_cost(q)
    np.testing.assert_allclose(side[0, :, 0], 2.85 * BP, rtol=1e-12)          # half a cent on $20, not on $25
    np.testing.assert_allclose(side[1, :, 0], [1.35 * BP, 1.35 * BP, 0.0, 0.0], rtol=1e-12)
    # doubling the cost model doubles every cost the engine charges
    r = random_minute_panel(n_days=4, n_slots=10, seed=1)
    W = _random_weights(r, seed=5)
    a, b = run_intraday(W, r, m), run_intraday(W, r, m.scaled(2.0))
    np.testing.assert_allclose(b.daily_cost, 2.0 * a.daily_cost, rtol=1e-12)
    np.testing.assert_allclose(b.daily_gross_excess, a.daily_gross_excess, rtol=1e-12)
    np.testing.assert_allclose(b.trades["gross"] - b.trades["ret"], 2.0 * (a.trades["gross"] - a.trades["ret"]), rtol=1e-9)
    assert run_intraday(W, r).daily_excess.equals(a.daily_excess)       # costs=None means the default model


def test_cost_model_measured_half_spreads_by_year_and_time_of_day():
    days = pd.DatetimeIndex(["2019-06-03", "2020-06-01", "2021-06-01", "2023-06-01", "2026-06-01"])
    o = np.full((5, 20, 2), 100.0)
    p = bars_panel(o, o, symbols=["AAA", "BBB"], days=days, n_minutes=[20, 20, 20, 20, 18])
    table = {"AAA": {2020: {"open": 3.0, "rest": 1.0}, 2024: {"open": 0.6, "rest": 0.05}}}
    m = IntradayCostModel(half_spread_table=table)
    side = m.side_cost(p)
    assert side.shape == (5, 20, 2)
    np.testing.assert_allclose(side[:, :, 1][:4], 0.85 * BP, rtol=1e-12)       # BBB is not in the table: the cent rule
    for d, (at_open, rest) in enumerate([(3.0, 1.0),            # 2019: before the table starts, the nearest year is 2020
                                         (3.0, 1.0),            # 2020: its own
                                         (3.0, 1.0),            # 2021: 2020 is nearer than 2024
                                         (0.6, 0.15),           # 2023: 2024; its 0.05 is under the 0.15 floor
                                         (0.6, 0.15)]):         # 2026: 2024
        n = int(p.n_minutes[d])
        np.testing.assert_allclose(side[d, :15, 0], (at_open + 0.35) * BP, rtol=1e-12)     # minutes 0 to 14
        np.testing.assert_allclose(side[d, 15:n, 0], (rest + 0.35) * BP, rtol=1e-12)       # later minutes
    assert (side[4, 18:, :] == 0.0).all()                        # beyond the last day's 18 minutes
    # 2022 is as far from 2020 as from 2024: the earlier year is used
    tie = bars_panel(o[:1], o[:1], symbols=["AAA", "BBB"], days=pd.DatetimeIndex(["2022-06-01"]))
    np.testing.assert_allclose(m.side_cost(tie)[0, [0, 19], 0], [3.35 * BP, 1.35 * BP], rtol=1e-12)
    # open_minutes, the multiplier and the copy made by scaled()
    early = IntradayCostModel(half_spread_table=table, open_minutes=2, multiplier=2.0, extra_bps=1.0)
    np.testing.assert_allclose(early.side_cost(p)[1, :4, 0], np.array([4.0, 4.0, 2.0, 2.0]) * 2 * BP, rtol=1e-12)
    doubled = m.scaled(2.0)
    np.testing.assert_allclose(doubled.side_cost(p), 2.0 * side, rtol=1e-12)
    doubled.half_spread_table["AAA"][2020]["open"] = 99.0        # a copy: the original is not changed
    assert table["AAA"][2020]["open"] == 3.0 and m.half_spread_table["AAA"][2020]["open"] == 3.0
    # years given as text and pairs given as (open, rest) are read the same way
    loose = IntradayCostModel(half_spread_table={"AAA": {"2020": (3.0, 1.0), "2024": (0.6, 0.05)}})
    np.testing.assert_allclose(loose.side_cost(p), side, rtol=1e-12)

    # the engine charges each trade at its own minute's rate, and the closing sale at the last minute's
    W = np.zeros(p.o.shape)
    W[1, 2:17, 0] = 1.0                                          # bought in the first 15 minutes, sold after them
    W[2, 16:, 0] = 0.5                                           # bought late, held to the close
    W[3, 0:3, 0] = 1.0                                           # in and out inside the opening minutes
    res = run_intraday(W, p, m)
    np.testing.assert_allclose(res.daily_cost.to_numpy(), [0.0, (3.35 + 1.35) * BP, 0.5 * (1.35 + 1.35) * BP,
                                                           (0.95 + 0.95) * BP, 0.0], rtol=1e-12)
    np.testing.assert_allclose(res.daily_excess.to_numpy(), [0.0, (1 - 3.35 * BP) * (1 - 1.35 * BP) - 1,
                                                             (1 - 0.5 * 1.35 * BP) ** 2 - 1, (1 - 0.95 * BP) ** 2 - 1, 0.0],
                               rtol=1e-12, atol=1e-18)
    # a trade's ret: one entry at the entry minute's rate, one exit at the rate of the minute it was sold in
    np.testing.assert_allclose(res.trades["ret"].to_numpy(), [-(3.35 + 1.35) * BP, -(1.35 + 1.35) * BP, -(0.95 + 0.95) * BP],
                               rtol=1e-12)
    edge = np.zeros(p.o.shape)
    edge[1, 10:15, 0] = 1.0                                      # last minute held is 14; sold at the start of minute 15
    np.testing.assert_allclose(run_intraday(edge, p, m).trades["ret"].to_numpy(), [-(3.35 + 1.35) * BP], rtol=1e-12)
    _assert_matches_reference(W, p, m)
    _assert_matches_reference(W, p, early)


def test_cost_model_measured_reads_the_spread_file(tmp_path, monkeypatch):
    from qlab.intraday import costs as costs_mod
    monkeypatch.setattr(costs_mod.config, "REFERENCE", tmp_path)
    with pytest.raises(FileNotFoundError) as missing:
        IntradayCostModel.measured()
    assert "qlab minute spreads" in str(missing.value)
    # the layout written by qlab.data.quotes.summarise(): years are text in JSON
    stored = {"note": "...", "moments_new_york": ["09:31", "10:30", "13:00", "15:30"], "symbols": {
        "SPY": {"half_spread_bps": {"2016": 0.25, "2017": 0.24, "2019": 0.2},
                "half_spread_bps_at_open": {"2016": 0.6, "2019": 0.5}, "windows": 96},
        "TLT": {"half_spread_bps": {"2020": 0.4}, "half_spread_bps_at_open": {}, "windows": 3}}}
    import json
    (tmp_path / "half_spread_bps.json").write_text(json.dumps(stored))
    m = IntradayCostModel.measured()
    assert isinstance(m, IntradayCostModel) and (m.tick, m.extra_bps, m.floor_bps, m.multiplier, m.open_minutes) == (
        0.01, 0.35, 0.15, 1.0, 15)
    assert m.half_spread_table == {
        "SPY": {2016: {"open": 0.6, "rest": 0.25},
                2017: {"open": 0.6, "rest": 0.24},              # no 09:31 sample in 2017: the nearest year that has one
                2019: {"open": 0.5, "rest": 0.2}},
        "TLT": {2020: {"open": 0.4, "rest": 0.4}}}              # never sampled at the open: the all-day value
    days = pd.DatetimeIndex(["2016-03-01", "2018-03-01", "2021-03-01"])
    o = np.full((3, 16, 2), 250.0)
    side = m.side_cost(bars_panel(o, o, symbols=["SPY", "QQQ"], days=days))
    np.testing.assert_allclose(side[:, 0, 0], [0.95 * BP, 0.95 * BP, 0.85 * BP], rtol=1e-12)     # 2018 ties: 2017 is used
    np.testing.assert_allclose(side[:, 15, 0], [0.60 * BP, 0.59 * BP, 0.55 * BP], rtol=1e-12)
    np.testing.assert_allclose(side[:, :, 1], (0.2 + 0.35) * BP, rtol=1e-12)                      # QQQ: half a cent on $250
    assert IntradayCostModel.measured(tmp_path / "half_spread_bps.json").half_spread_table == m.half_spread_table


MEASURED_SPREADS = config.REFERENCE / "half_spread_bps.json"


@pytest.mark.skipif(not MEASURED_SPREADS.exists(), reason="no measured spreads on this machine yet")
def test_cost_model_measured_loads_the_real_spread_file():
    """The half-spreads measured from quotes (reference data, not a trading result)."""
    m = IntradayCostModel.measured()
    table = m.half_spread_table
    assert isinstance(table, dict) and "SPY" in table and len(table) >= 1
    for symbol, by_year in table.items():
        assert set(range(2016, 2027)) <= set(by_year), f"{symbol} has no value for some year from 2016 to 2026"
        for year, pair in by_year.items():
            assert isinstance(year, int) and set(pair) == {"open", "rest"}
            assert 0.0 < pair["open"] < 100.0 and 0.0 < pair["rest"] < 100.0, (symbol, year, pair)
    spy = table["SPY"][2026]
    assert 0.05 <= spy["open"] <= 1.0 and 0.05 <= spy["rest"] <= 1.0          # basis points
    # and the model uses them: SPY at $700 in 2026, minute 0 and minute 20
    days = pd.DatetimeIndex(["2026-06-01"])
    o = np.full((1, 30, 1), 700.0)
    side = m.side_cost(bars_panel(o, o, symbols=["SPY"], days=days))
    assert side[0, 0, 0] == pytest.approx((max(0.15, spy["open"]) + 0.35) * BP, rel=1e-12)
    assert side[0, 20, 0] == pytest.approx((max(0.15, spy["rest"]) + 0.35) * BP, rel=1e-12)


def test_base_strategy_rejects_unknown_parameters():
    class Rule(IntradayStrategy):
        name = "rule"
        defaults = {"symbol": "AAA", "lookback": 5}

        @property
        def symbols(self):
            return [self.params["symbol"]]

        def weights(self, panel):
            return self._zeros(panel)

    rule = Rule(lookback=9)
    assert rule.params == {"symbol": "AAA", "lookback": 9} and rule.symbols == ["AAA"]
    assert rule.describe() == {"name": "rule", "version": "1", "params": {"symbol": "AAA", "lookback": 9},
                               "symbols": ["AAA"]}
    with pytest.raises(ValueError):
        Rule(lokback=9)
    p = random_minute_panel(n_days=2, n_slots=5)
    assert rule.weights(p).shape == (2, 5, 1) and rule.null_weights(p, np.random.default_rng(0)) is None
    with pytest.raises(NotImplementedError):
        IntradayStrategy().weights(p)
    with pytest.raises(NotImplementedError):
        IntradayStrategy().symbols


# =====================================================================================
# 3. The look-ahead test
# =====================================================================================
def _inside(panel: MinutePanel) -> np.ndarray:
    return np.arange(panel.o.shape[1])[None, :] < panel.n_minutes[:, None]


class _OneSymbol(IntradayStrategy):
    symbols = ["AAA"]

    def _finish(self, panel, held) -> np.ndarray:
        """Days x minutes of True/False -> weights, with nothing held beyond the session."""
        W = self._zeros(panel)
        W[:, :, 0] = np.where(_inside(panel), held, False)
        return W


# ---- cheats: each uses something it could not have known
class _CheatThisMinutesClose(_OneSymbol):
    """Holds during a minute when that same minute closes above its open."""
    name = "cheat_this_minute"

    def weights(self, panel):
        return self._finish(panel, panel.c[:, :, 0] > panel.o[:, :, 0])


class _CheatPxThisMinute(_OneSymbol):
    """px() at minute m already contains minute m's close."""
    name = "cheat_px"

    def weights(self, panel):
        px = panel.px()[:, :, 0]
        held = np.zeros(px.shape, dtype=bool)
        held[:, 1:] = px[:, 1:] > px[:, :-1]
        return self._finish(panel, held)


def _day_ends(panel) -> tuple[np.ndarray, np.ndarray]:
    """(first traded open, last traded price) of each day for the first symbol, from o and px().
    (A rule cannot ask the panel for first_trade_minute(): it finds the first bar itself.)"""
    rows = np.arange(len(panel.days))
    first = panel.o[rows, np.argmax(~np.isnan(panel.o[:, :, 0]), axis=1), 0]        # NaN on a day with no bar
    return first, panel.px()[rows, panel.n_minutes - 1, 0]


class _CheatTomorrow(_OneSymbol):
    """Holds all of today when tomorrow closes above tomorrow's open."""
    name = "cheat_tomorrow"

    def weights(self, panel):
        first, close = _day_ends(panel)
        tomorrow_up = np.r_[(close > first)[1:], False]
        return self._finish(panel, np.repeat(tomorrow_up[:, None], panel.o.shape[1], axis=1))


class _CheatGapInTheFirstMinute(_OneSymbol):
    """Holds during the first minute when the night's gap is up: overnight[d] is not known before the open."""
    name = "cheat_gap_at_open"
    defaults = {"all_day": False}

    def weights(self, panel):
        held = np.zeros(panel.o.shape[:2], dtype=bool)
        gap_up = panel.overnight[:, 0] > 0
        if self.params["all_day"]:
            held[gap_up, :] = True
        else:
            held[gap_up, 0] = True
        return self._finish(panel, held)


class _CheatTodaysVix(_OneSymbol):
    """Holds all day when today's VIX close is above yesterday's: aux of day d is not known until day d ends."""
    name = "cheat_same_day_aux"
    defaults = {"from_minute": 0}

    def weights(self, panel):
        vix = panel.aux["VIX"].to_numpy(dtype=float)
        rising = np.r_[False, vix[1:] > vix[:-1]]
        held = np.zeros(panel.o.shape[:2], dtype=bool)
        held[rising, self.params["from_minute"]:] = True
        return self._finish(panel, held)


class _CheatOwnBarAtOneMinute(_OneSymbol):
    """An off-by-one in one place: the entry at minute k reads minute k's own bar, and only fires
    when that bar barely moves. Scrambling rarely produces such a bar, so only a point at a real
    entry shows it."""
    name = "cheat_one_minute"
    defaults = {"minute": 7}

    def weights(self, panel):
        k = self.params["minute"]
        quiet = np.abs(panel.c[:, k, 0] / panel.o[:, k, 0] - 1.0) < 2e-4
        held = np.zeros(panel.o.shape[:2], dtype=bool)
        held[quiet, k:k + 3] = True
        return self._finish(panel, held)


class _CheatWholeSampleMean(_OneSymbol):
    """Compares the previous bar with the average close of the whole sample, future included."""
    name = "cheat_full_sample"

    def weights(self, panel):
        c = panel.c[:, :, 0]
        rel = c / _day_ends(panel)[0][:, None]                 # each day on its own scale
        held = np.zeros(c.shape, dtype=bool)
        seen = ~np.isnan(rel)
        held[:, 1:] = rel[:, :-1] > np.where(seen, rel, 0.0).sum() / max(int(seen.sum()), 1)
        return self._finish(panel, held)


class _CheatLastMinutePeek(_OneSymbol):
    """Holds during the last minute when the session's final price is above the price before that minute."""
    name = "cheat_last_minute"

    def weights(self, panel):
        held = np.zeros(panel.o.shape[:2], dtype=bool)
        rows, last = np.arange(len(panel.days)), panel.n_minutes - 1
        px = panel.px()[:, :, 0]
        held[rows, last] = px[rows, last] > px[rows, np.maximum(last - 1, 0)]
        return self._finish(panel, held)


class _CheatReadsTheFillPrice(_OneSymbol):
    """Holds from minute 1 when the engine's own fill price for minute 0 is above yesterday's close. Before
    the day's first trade that price comes from the future. The rules view refuses to give it."""
    name = "cheat_fill_open"
    defaults = {"helper": "fill_open"}

    def weights(self, panel):
        held = np.zeros(panel.o.shape[:2], dtype=bool)
        if self.params["helper"] == "fill_open":
            held[panel.fill_open()[:, 0, 0] > 100.0, 1:] = True
        else:
            held[np.r_[False, panel.last_price()[:-1, 0] > 100.0], 1:] = True
        return self._finish(panel, held)


# ---- honest rules: each uses only what section 3 allows
class _HonestPreviousBar(_OneSymbol):
    """Holds during minute m when minute m-1 closed above its open."""
    name = "honest_previous_bar"

    def weights(self, panel):
        up = panel.c[:, :, 0] > panel.o[:, :, 0]
        held = np.zeros(up.shape, dtype=bool)
        held[:, 1:] = up[:, :-1]
        return self._finish(panel, held)


class _HonestPxMomentum(_OneSymbol):
    """Holds during minute m when the last traded price at m-1 is above the mean of the day's closes up to m-1."""
    name = "honest_px"

    def weights(self, panel):
        px = panel.px()[:, :, 0]
        seen = np.where(np.isnan(px), 0.0, px)
        count = np.cumsum(~np.isnan(px), axis=1)
        mean_so_far = np.cumsum(seen, axis=1) / np.where(count > 0, count, 1)
        held = np.zeros(px.shape, dtype=bool)
        held[:, 1:] = px[:, :-1] > mean_so_far[:, :-1]
        return self._finish(panel, held)


class _HonestGapAfterTheFirstTrade(_OneSymbol):
    """Follows the night's gap from the minute after the symbol's first trade of the day, when the
    open is public. It finds that minute from the bars it has already seen."""
    name = "honest_gap"

    def weights(self, panel):
        traded = ~np.isnan(panel.o[:, :, 0])
        seen_a_trade = np.zeros(traded.shape, dtype=bool)
        seen_a_trade[:, 1:] = np.cumsum(traded, axis=1)[:, :-1] > 0     # some minute before this one traded
        return self._finish(panel, seen_a_trade & (panel.overnight[:, 0] > 0)[:, None])


class _CheatGapFromMinuteOne(_OneSymbol):
    """Follows the night's gap from minute 1 whether or not the symbol has traded yet. Fine when the
    first trade is at 09:30; a look-ahead on a day when it comes later."""
    name = "cheat_gap_before_first_trade"

    def weights(self, panel):
        held = np.zeros(panel.o.shape[:2], dtype=bool)
        held[panel.overnight[:, 0] > 0, 1:] = True
        return self._finish(panel, held)


class _HonestYesterdaysVix(_OneSymbol):
    """Holds all day, from the first minute, when yesterday's VIX close was below the one before."""
    name = "honest_aux"

    def weights(self, panel):
        vix = panel.aux["VIX"].to_numpy(dtype=float)
        calm = np.zeros(len(vix), dtype=bool)
        calm[2:] = vix[1:-1] < vix[:-2]
        return self._finish(panel, np.repeat(calm[:, None], panel.o.shape[1], axis=1))


class _HonestYesterdayUp(_OneSymbol):
    """Holds the first ten minutes when yesterday closed above its first trade, yesterday's gap was down
    and yesterday's close-to-close return was negative. It reads px() and o, never the engine's helpers."""
    name = "honest_yesterday"

    def weights(self, panel):
        first, close = _day_ends(panel)
        up = (close > first) & (panel.overnight[:, 0] < 0) & (panel.day_return[:, 0] < 0.01)
        held = np.zeros(panel.o.shape[:2], dtype=bool)
        held[np.r_[False, up[:-1]], :10] = True
        return self._finish(panel, held)


class _HonestCalendar(_OneSymbol):
    """Holds minutes 2 to 5, but not on an early-close day and not on the day before one: `known` is
    public in advance, today's and tomorrow's alike. Sizes by yesterday's volume against the day before,
    both put on one share basis with split_factor (a raw volume divided by its own day's factor)."""
    name = "honest_calendar"

    def weights(self, panel):
        early = panel.known["early_close"].to_numpy() > 0
        shares = np.nansum(panel.v[:, :, 0], axis=1) / panel.split_factor[:, 0]
        busy = np.zeros(len(shares), dtype=bool)
        busy[2:] = shares[1:-1] > 0.9 * shares[:-2]
        held = np.zeros(panel.o.shape[:2], dtype=bool)
        held[~early & ~np.r_[early[1:], False] & busy, 2:6] = True
        return self._finish(panel, held)


class _HonestRelativeVolume(_OneSymbol):
    """From minute 6, holds when today's volume in minutes 0 to 4 is above yesterday's in the same minutes.
    Yesterday's raw volume is put on today's share basis with split_factor[d] / split_factor[d-1]: today's
    factor is known today, because it counts only the splits so far."""
    name = "honest_relative_volume"

    def weights(self, panel):
        opening = np.nansum(panel.v[:, :5, 0], axis=1)
        factor = panel.split_factor[:, 0]
        busy = np.zeros(len(opening), dtype=bool)
        busy[1:] = opening[1:] > opening[:-1] * factor[1:] / factor[:-1]
        held = np.zeros(panel.o.shape[:2], dtype=bool)
        held[busy, 6:12] = True
        return self._finish(panel, held)


class _CheatTodaysDayReturn(_OneSymbol):
    """Holds from minute 3 on days whose own close-to-close return is positive."""
    name = "cheat_day_return"

    def weights(self, panel):
        held = np.zeros(panel.o.shape[:2], dtype=bool)
        held[panel.day_return[:, 0] > 0, 3:] = True
        return self._finish(panel, held)


class _CheatTomorrowsSplit(_OneSymbol):
    """Holds all day when tomorrow's split factor differs from today's: it knows a split is coming."""
    name = "cheat_split"

    def weights(self, panel):
        factor = panel.split_factor[:, 0]
        coming = np.r_[factor[1:] != factor[:-1], False]
        return self._finish(panel, np.repeat(coming[:, None], panel.o.shape[1], axis=1))


class _CheatThisMinutesVw(_OneSymbol):
    """Holds during a minute whose own average price is above its open."""
    name = "cheat_vw"

    def weights(self, panel):
        return self._finish(panel, panel.vw[:, :, 0] > panel.o[:, :, 0])


class _HonestClock(_OneSymbol):
    """Holds minutes 3 to 8 every day: no data at all."""
    name = "honest_clock"

    def weights(self, panel):
        held = np.zeros(panel.o.shape[:2], dtype=bool)
        held[:, 3:9] = True
        return self._finish(panel, held)


class _HonestCoinFlip(_OneSymbol):
    """Random blocks from its own seed: no data at all."""
    name = "honest_coin"
    defaults = {"seed": 0, "block": 5, "share": 0.3}

    def weights(self, panel):
        rng = np.random.default_rng(self.params["seed"])
        D, M = panel.o.shape[:2]
        block = self.params["block"]
        on = np.repeat(rng.random((D, -(-M // block))) < self.params["share"], block, axis=1)[:, :M]
        return self._finish(panel, on)


class _HonestPreviousBarInTheBand(_OneSymbol):
    """The honest version of _CheatOwnBarAtOneMinute: it reads minute k-1 and enters at minute k."""
    name = "honest_one_minute"
    defaults = {"minute": 7}

    def weights(self, panel):
        k = self.params["minute"]
        quiet = np.abs(panel.c[:, k - 1, 0] / panel.o[:, k - 1, 0] - 1.0) < 2e-4
        held = np.zeros(panel.o.shape[:2], dtype=bool)
        held[quiet, k:k + 3] = True
        return self._finish(panel, held)


CHEATS = [_CheatThisMinutesClose(), _CheatPxThisMinute(), _CheatTomorrow(), _CheatGapInTheFirstMinute(),
          _CheatGapInTheFirstMinute(all_day=True), _CheatTodaysVix(), _CheatTodaysVix(from_minute=20),
          _CheatOwnBarAtOneMinute(), _CheatWholeSampleMean(), _CheatLastMinutePeek(), _CheatTodaysDayReturn(),
          _CheatTomorrowsSplit(), _CheatThisMinutesVw()]
HONEST = [_HonestPreviousBar(), _HonestPxMomentum(), _HonestGapAfterTheFirstTrade(), _HonestYesterdaysVix(),
          _HonestYesterdayUp(), _HonestClock(), _HonestCoinFlip(), _HonestCoinFlip(seed=4, block=1, share=0.6),
          _HonestPreviousBarInTheBand(), _HonestCalendar(), _HonestRelativeVolume()]


def _leak_panel(seed: int = 1, **kw) -> MinutePanel:
    """Sixty days of thirty minutes, two of them early closes, with a 2-for-1 split taking effect on day 30
    (the factor counts the splits so far: 1.0 before that day, 2.0 from it)."""
    p = random_minute_panel(n_days=60, n_slots=30, seed=seed, vol=4e-4, early_close={11: 16, 40: 16}, **kw)
    p.split_factor[30:] = 2.0
    return p


RANDOM_POINTS_ONLY = dict(deep_days=0, idle_days=0, max_change_points=0)     # the twelve random points and the last minute


@pytest.mark.parametrize("cheat", CHEATS, ids=lambda s: f"{s.name}{s.params or ''}")
def test_planted_lookahead_is_caught(cheat):
    for panel_seed in (1, 2):
        p = _leak_panel(panel_seed, missing=0.1 if panel_seed == 2 else 0.0)
        assert cheat.weights(p).any(), "the cheat never holds anything on this panel: the test would prove nothing"
        for seed in (5, 6, 7):
            out = leak.check(cheat, p, seed=seed, **RANDOM_POINTS_ONLY)      # the random points alone already see these
            assert out["ok"] is False and out["failures"], (cheat.name, panel_seed, seed)
            assert out["points_tested"] == 13 and out["change_points_tested"] == 0 and out["change_points_total"] > 0
        out = leak.check(cheat, p)                               # and the default call
        assert out["ok"] is False and out["points_tested"] > 13
        assert out["change_points_tested"] == out["change_points_total"] > 0


@pytest.mark.parametrize("honest", HONEST, ids=lambda s: f"{s.name}{s.params or ''}")
def test_honest_rules_pass_the_lookahead_test(honest):
    for panel_seed in (1, 2):
        p = _leak_panel(panel_seed, missing=0.1 if panel_seed == 2 else 0.0)
        W = honest.weights(p)
        assert W.any()
        run_intraday(W, p)                                       # and they are valid weights
        changes = int(((np.diff(W, axis=1, prepend=0.0) != 0).any(axis=2) & _inside(p)).sum())
        for seed, n_points in ((5, 12), (6, 12), (7, 30), (8, 1), (9, 2)):
            out = leak.check(honest, p, n_points=n_points, seed=seed, **RANDOM_POINTS_ONLY)
            assert out == {"ok": True, "failures": [], "points_tested": n_points + 1, "change_points_total": changes,
                           "change_points_tested": 0}, (honest.name, out["failures"][:2])
        for seed in (5, 6):
            out = leak.check(honest, p, seed=seed)               # and whole days, and every change of weight
            assert out["ok"] is True and out["failures"] == [], (honest.name, out["failures"][:2])
            assert out["change_points_total"] == out["change_points_tested"] == changes
            assert 13 + 62 <= out["points_tested"] <= 13 + 90 + 60 + changes      # three busy days, two idle ones


def test_honest_rules_do_not_change_when_the_future_is_cut_off():
    """An independent check of the same property: weights for the first k days are the same
    whether or not the later days exist."""
    p = _leak_panel(3)
    for rule in HONEST:
        full = rule.weights(p)
        for k in (1, 17, 59):
            np.testing.assert_array_equal(rule.weights(p.truncate_days(k)), full[:k])
    cheat = _CheatTomorrow()                                     # the same check sees a rule that reads tomorrow
    assert any(not np.array_equal(cheat.weights(p.truncate_days(k)), cheat.weights(p)[:k]) for k in (10, 20, 30, 40, 50))


def test_lookahead_test_reports_what_it_did():
    p = _leak_panel(1)
    out = leak.check(_CheatGapInTheFirstMinute(), p, **RANDOM_POINTS_ONLY)
    assert set(out) == {"ok", "failures", "points_tested", "change_points_total", "change_points_tested"}
    assert out["points_tested"] == 13
    assert all(isinstance(f, str) for f in out["failures"]) and any("minute 0" in f for f in out["failures"])
    clock = _HonestClock()                                       # in at minute 3, out at minute 9, every day: 120 changes
    assert leak.check(clock, p, n_points=5, **RANDOM_POINTS_ONLY)["points_tested"] == 6
    # the order is n_points, deep_days, idle_days, max_change_points, seed
    assert leak.check(clock, p, 5, 2, 1, 40, 9) == leak.check(clock, p, n_points=5, deep_days=2, idle_days=1,
                                                               max_change_points=40, seed=9)
    out = leak.check(clock, p, 5, 0, 0, 40, 9)
    assert out == {"ok": True, "failures": [], "points_tested": 6 + 40, "change_points_total": 120, "change_points_tested": 40}
    out = leak.check(clock, p, 5, 0, 0, 3000, 9)                 # under the cap: every one of them
    assert (out["points_tested"], out["change_points_total"], out["change_points_tested"]) == (6 + 120, 120, 120)
    out = leak.check(clock, p, 5, 2, 0, 3000, 9)                 # a change point on a whole day is one point, not two
    assert out["points_tested"] == 6 + 120 + 2 * 30 - 2 * 2 and out["change_points_tested"] == 120
    assert leak.check(clock, p, 5, 2, 2, 3000, 9)["points_tested"] == out["points_tested"]     # it trades every day: no idle day
    assert leak.check(clock, p, seed=3) == leak.check(clock, p, seed=3)
    with pytest.raises(ValueError):
        leak.check(clock, p, n_points=0)
    before = p.copy()
    leak.check(_CheatThisMinutesClose(), p)                      # the caller's panel is never altered
    leak.check(_HonestPxMomentum(), p)
    for name in ("o", "h", "l", "c", "vw", "v", "overnight", "day_return", "split_factor", "n_minutes"):
        np.testing.assert_array_equal(getattr(p, name), getattr(before, name))
        assert getattr(p, name).flags.writeable                  # nor left read-only
    assert p.aux["VIX"].equals(before.aux["VIX"]) and p.known["early_close"].equals(before.known["early_close"])

    class Brittle(_OneSymbol):
        """Fine on full data, crashes when the rest of the day is missing: it could not run live."""
        name = "brittle"

        def weights(self, panel):
            if np.isnan(panel.c[-1, 0, 0]):
                raise RuntimeError("no data for today")
            return self._zeros(panel)

    out = leak.check(Brittle(), p)
    assert out["ok"] is False and any("RuntimeError" in f for f in out["failures"])

    class WrongShape(_OneSymbol):
        name = "wrong_shape"

        def weights(self, panel):
            return np.zeros(panel.o.shape[:2])

    assert leak.check(WrongShape(), p)["ok"] is False
    empty = leak.check(clock, p.truncate_days(0))                 # nothing to test is not a pass
    assert empty["ok"] is False and empty["points_tested"] == 0 and empty["failures"]


def test_rules_are_handed_the_view_without_the_engines_helpers():
    p = _leak_panel(1)
    view = p.for_rules()
    assert isinstance(view, MinutePanel) and view.for_rules() is view
    for helper in (view.fill_open, view.last_price):
        with pytest.raises(RuntimeError) as refused:
            helper()
        assert "belongs to the engine" in str(refused.value)
    # the same data, not a copy, and it cannot be written to
    for name in ("o", "h", "l", "c", "vw", "v", "overnight", "day_return", "split_factor", "n_minutes"):
        assert np.shares_memory(getattr(view, name), getattr(p, name)) and not getattr(view, name).flags.writeable
        with pytest.raises(ValueError):
            getattr(view, name)[0] = 0
        assert getattr(p, name).flags.writeable
    assert view.days.equals(p.days) and view.symbols == p.symbols and list(view.aux) == ["VIX"] and list(view.known) == ["early_close"]
    np.testing.assert_array_equal(view.px(), p.px())
    with pytest.raises(RuntimeError) as refused:                 # it would tell a rule when the open will come
        view.first_trade_minute()
    assert "belongs to the engine" in str(refused.value)
    # every copy of the view is still the view
    for piece in (view.copy(), view.truncate_days(7), view.slice_days(3, 9)):
        assert piece.for_rules() is piece
        for helper in (piece.fill_open, piece.last_price, piece.first_trade_minute):
            with pytest.raises(RuntimeError):
                helper()
    assert view.slice_days(3, 9).days.equals(p.days[3:9])
    p.fill_open(), p.last_price(), p.copy().fill_open(), p.slice_days(1, 4).last_price()      # the full panel still answers
    assert p.first_trade_minute().shape == (60, 1) and p.copy().first_trade_minute().shape == (60, 1)

    # an honest rule gives the same weights on the view as on the panel
    for rule in HONEST:
        np.testing.assert_array_equal(rule.weights(view), rule.weights(p))
    # a rule that reads the engine's helpers cannot be run by the look-ahead test at all
    for helper in ("fill_open", "last_price"):
        cheat = _CheatReadsTheFillPrice(helper=helper)
        assert cheat.weights(p).any()                            # on the full panel it would work, and look ahead
        with pytest.raises(RuntimeError):
            cheat.weights(view)
        with pytest.raises(RuntimeError):
            leak.check(cheat, p)
    # nor one that writes into its panel
    class Scribbler(_OneSymbol):
        """Fills the gaps of the panel it was handed, in place: the engine would then see changed prices."""
        name = "scribbler"

        def weights(self, panel):
            panel.c[np.isnan(panel.c)] = 0.0
            return _HonestClock().weights(panel)

    gappy = _leak_panel(2, missing=0.1)
    with pytest.raises(ValueError, match="read-only"):
        leak.check(Scribbler(), gappy)
    assert np.isnan(gappy.c).any()                               # and the caller's panel was not scribbled on
    # the engine wants the full panel
    with pytest.raises(ValueError):
        run_intraday(np.zeros(p.o.shape), view)
    # a custom twin is handed the view too
    seen = []

    def twin(panel, rng):
        seen.append(panel)
        return _hold(panel, 0, 4)

    twins.twin_test(_hold(p, 5, 9), p, None, "custom", n=3, null_weights=twin)
    assert len(seen) == 3 and all(x.for_rules() is x for x in seen)
    with pytest.raises(RuntimeError):
        seen[0].fill_open()


def test_the_corruption_touches_exactly_what_section_3_lists():
    p = random_minute_panel(n_days=6, n_slots=10, symbols=("AAA", "BBB"), seed=4, early_close={4: 6},
                            late_first={(3, 1): 4}, never_trades=[(2, 0)])
    p.split_factor[:3] = [[4.0, 1.0], [2.0, 3.0], [2.0, 3.0]]
    p.known["fomc"] = pd.Series([0, 1, 0, 0, 1, 0], index=p.days)
    first = p.first_trade_minute()
    assert first.tolist() == [[0, 0], [0, 0], [-1, 0], [0, 4], [0, 0], [0, 0]]
    assert leak.MODES == ("scramble", "blank", "thin")
    rng = np.random.default_rng(0)

    def untouched(a, b):
        np.testing.assert_array_equal(a, b)

    def spoiled(now, was, mode, blank_value=NAN):
        """Every value that was there has changed: blanked, or multiplied by something other than 1."""
        real = ~np.isnan(was) & (was != 0)
        if mode == "blank" and np.isnan(blank_value):
            assert np.isnan(now).all()
        elif mode == "blank":
            assert (now == blank_value).all()
        else:
            assert (now[real] != was[real]).all() and np.isnan(now[np.isnan(was)]).all()

    for d, m in ((3, 4), (3, 5), (3, 0), (2, 3), (0, 0), (5, 9), (4, 5)):
        for mode in leak.MODES:
            q = leak._corrupt(p, d, m, first, rng, mode)
            for name in ("o", "h", "l", "c", "vw", "v"):
                a, b = getattr(p, name), getattr(q, name)
                untouched(b[:d], a[:d])                          # earlier days
                untouched(b[d, :m], a[d, :m])                    # today before minute m
                later, was = np.concatenate([b[d, m:], b[d + 1:].reshape(-1, 2)]), np.concatenate([a[d, m:], a[d + 1:].reshape(-1, 2)])
                if mode == "thin":                               # each minute: blanked for every symbol, or multiplied
                    gone = (later == 0).all(axis=1) if name == "v" else np.isnan(later).all(axis=1)
                    had = (was != 0).any(axis=1) if name == "v" else ~np.isnan(was).all(axis=1)
                    spoiled(later[~gone], was[~gone], "scramble")
                    if had.sum() >= 20:
                        assert 0.2 < gone[had].mean() < 0.8      # about half of the minutes that had a bar
                else:
                    spoiled(later, was, mode, 0.0 if name == "v" else NAN)
            if mode == "thin":                                   # the same minutes are gone in every field and symbol
                gone = np.isnan(q.c[d:]).all(axis=2)
                gone[0, :m] = False
                for name in ("o", "h", "l", "vw"):
                    assert (np.isnan(getattr(q, name)[d:])[gone]).all() and (q.v[d:][gone] == 0).all()
                still = ~np.isnan(p.c[d:]) & ~gone[:, :, None]
                assert not np.isnan(q.c[d:][still]).any() and (q.v[d:][still] > 0).all()
            # overnight: later days, and today for each symbol whose first trade is at minute m or later (or never comes)
            daily = "blank" if mode == "blank" else "scramble"   # thinning multiplies the daily fields
            untouched(q.overnight[:d], p.overnight[:d])
            spoiled(q.overnight[d + 1:], p.overnight[d + 1:], daily)
            for i in range(2):
                if first[d, i] < 0 or first[d, i] >= m:
                    spoiled(q.overnight[d, i:i + 1], p.overnight[d, i:i + 1], daily)
                else:
                    assert q.overnight[d, i] == p.overnight[d, i]
            if mode != "blank":                                  # a return keeps its size but changes sign
                assert (np.sign(q.overnight[d + 1:]) == -np.sign(p.overnight[d + 1:])).all()
                assert (np.sign(q.day_return[d:]) == -np.sign(p.day_return[d:])).all()
            untouched(q.day_return[:d], p.day_return[:d])        # today's close-to-close return is not known today
            spoiled(q.day_return[d:], p.day_return[d:], daily)
            untouched(q.split_factor[:d + 1], p.split_factor[:d + 1])        # split_factor: later days only
            spoiled(q.split_factor[d + 1:], p.split_factor[d + 1:], daily, 1.0)
            untouched(q.aux["VIX"].to_numpy()[:d], p.aux["VIX"].to_numpy()[:d])
            spoiled(q.aux["VIX"].to_numpy()[d:], p.aux["VIX"].to_numpy()[d:], daily)
            for name in p.known:                                 # known is never corrupted
                assert q.known[name].equals(p.known[name])
            assert q.n_minutes.tolist() == p.n_minutes.tolist() and q.days.equals(p.days)
    # day 3: BBB first trades at minute 4. At minute 4 its gap is still unknown; at minute 5 it is known
    assert leak._corrupt(p, 3, 4, first, rng, "blank").overnight[3].tolist()[0] == p.overnight[3, 0]
    assert np.isnan(leak._corrupt(p, 3, 4, first, rng, "blank").overnight[3, 1])
    assert leak._corrupt(p, 3, 5, first, rng, "blank").overnight[3].tolist() == p.overnight[3].tolist()
    assert np.isnan(leak._corrupt(p, 3, 0, first, rng, "blank").overnight[3]).all()
    assert np.isnan(leak._corrupt(p, 2, 9, first, rng, "blank").overnight[2, 0])             # AAA never trades on day 2
    # thinning on a big stretch: half the minutes go, all symbols together
    wide = random_minute_panel(n_days=3, n_slots=390, symbols=("AAA", "BBB", "CCC"), seed=1)
    q = leak._corrupt(wide, 0, 0, wide.first_trade_minute(), np.random.default_rng(1), "thin")
    gone = np.isnan(q.c)
    assert (gone.all(axis=2) | ~gone.any(axis=2)).all() and 0.45 < gone.mean() < 0.55


def test_lookahead_points_cover_the_first_minute_and_the_decisions():
    p = _leak_panel(1)
    rule = _CheatOwnBarAtOneMinute()
    W = rule.weights(p)
    for seed in range(20):
        points = leak._pick_points(W, p, 12, np.random.default_rng(seed))
        assert len(points) == 12
        assert all(0 <= d < 60 and 0 <= m < p.n_minutes[d] for d, m in points)
        assert sum(m == 0 for _, m in points) >= 4 and (59, 0) in points          # the first minute, and the live case
        assert sum(m == 7 and W[d, 7, 0] > 0 for d, m in points) >= 1             # at least one real entry
    gap = _CheatGapInTheFirstMinute().weights(p)
    for seed in range(10):
        points = leak._pick_points(gap, p, 12, np.random.default_rng(seed))
        assert sum(m == 0 and gap[d, 0, 0] > 0 for d, m in points) >= 1           # a day when it holds at the open
        assert sum(m == 0 and gap[d, 0, 0] == 0 for d, m in points) >= 2          # and days when it stays out
    always_in = np.zeros(p.o.shape)
    always_in[:, :16, 0] = 1.0                                   # in at every open: there is no day it is out
    points = leak._pick_points(always_in, p, 12, np.random.default_rng(0))
    assert sum(m == 0 for _, m in points) >= 4 and len(points) == 12
    flat = np.zeros(p.o.shape)
    assert len(leak._pick_points(flat, p, 12, np.random.default_rng(0))) == 12
    tiny = random_minute_panel(n_days=1, n_slots=3, seed=0)
    assert len(leak._pick_points(np.ones(tiny.o.shape), tiny, 12, np.random.default_rng(0))) == 12
    assert leak.check(_HonestClock(), tiny, **RANDOM_POINTS_ONLY)["points_tested"] == 13
    assert leak.check(_HonestClock(), tiny)["points_tested"] == 13 + 3            # one whole day of three minutes


def test_the_night_gap_is_known_only_after_the_symbols_first_trade():
    """overnight[d, i] may be used from the minute after symbol i's first trade of day d, and not before."""
    on_time = _leak_panel(1)
    late = _leak_panel(1, late_first={(d, 0): 5 for d in range(60)})           # every day: no trade before minute 5
    assert (on_time.first_trade_minute() == 0).all() and (late.first_trade_minute() == 5).all()
    from_minute_one, after_the_trade = _CheatGapFromMinuteOne(), _HonestGapAfterTheFirstTrade()
    for seed in range(8):
        assert leak.check(from_minute_one, on_time, seed=seed)["ok"] is True       # the open printed at 09:30
        out = leak.check(from_minute_one, late, seed=seed)
        assert out["ok"] is False and out["failures"], seed
        assert leak.check(from_minute_one, late, seed=seed, **RANDOM_POINTS_ONLY)["ok"] is False
        assert leak.check(after_the_trade, late, seed=seed)["ok"] is True
        assert leak.check(_CheatGapInTheFirstMinute(), late, seed=seed)["ok"] is False
    W = after_the_trade.weights(late)
    assert not W[:, :6].any() and W[:, 6:].any()                 # nothing until the minute after the first trade
    # two symbols, one of them late: only the late one's gap is still unknown at minute 3
    two = random_minute_panel(n_days=40, n_slots=20, symbols=("AAA", "BBB"), seed=3, late_first={(d, 1): 8 for d in range(40)})

    class GapOf(IntradayStrategy):
        """Holds the first symbol from minute 3 when the gap of symbol `reads` was up."""
        name = "gap_of"
        defaults = {"reads": 0}
        symbols = ["AAA", "BBB"]

        def weights(self, panel):
            W = self._zeros(panel)
            W[panel.overnight[:, self.params["reads"]] > 0, 3:, 0] = 0.5
            W[~_inside(panel)] = 0.0
            return W

    for seed in range(5):
        assert leak.check(GapOf(reads=0), two, seed=seed)["ok"] is True          # AAA traded at 09:30
        assert leak.check(GapOf(reads=1), two, seed=seed)["ok"] is False         # BBB has not traded by minute 3


def test_a_rule_that_stays_out_from_the_open_because_of_later_bars_is_caught():
    """On one day the first trade comes at minute 5. The rule stays out all that day, from minute 0: it
    knows at 09:30 that the open will be late. That day has no change of weight to try, and it is not a
    day on which the rule holds something, so only a first-minute point on a day the rule is out shows it."""
    p = _leak_panel(1, late_first={(23, 0): 5})

    class StaysOut(_OneSymbol):
        name = "stays_out"
        defaults = {"honest": False}

        def weights(self, panel):
            bar = ~np.isnan(panel.c[:, :, 0])
            if self.params["honest"]:                            # from minute 1, when minute 0 had a bar
                held = np.repeat(bar[:, :1], bar.shape[1], axis=1)
                held[:, 0] = False
            else:                                                # from minute 0, unless the first bar of the day is late
                held = np.repeat((np.argmax(bar, axis=1) == 0)[:, None], bar.shape[1], axis=1)
            return self._finish(panel, held)

    W = StaysOut().weights(p)
    assert not W[23].any() and W[22, 0, 0] == 1.0 and W.any(axis=(1, 2)).sum() == 59
    for seed in range(10):
        out = leak.check(StaysOut(), p, seed=seed)
        assert out["ok"] is False and out["failures"], seed
        assert leak.check(StaysOut(), p, seed=seed, **RANDOM_POINTS_ONLY)["ok"] is False
        assert leak.check(StaysOut(honest=True), p, seed=seed)["ok"] is True
    # multiplying or blanking cannot make an open look late on the days it trades: with those two alone, every
    # failure is on the day it sat out. (Thinning can, by removing the first bar, and shows it on other days too.)
    original = leak.MODES
    try:
        leak.MODES = ("scramble", "blank")
        for seed in range(5):
            out = leak.check(StaysOut(), p, seed=seed)
            assert out["ok"] is False and all(f" from {p.days[23].date()} minute " in f for f in out["failures"])
    finally:
        leak.MODES = original
    assert any(f" from {p.days[23].date()} minute " not in f for f in leak.check(StaysOut(), p)["failures"])


class _Scheduled(_OneSymbol):
    """Re-decides at each listed minute from the bar of the minute before, and holds until the next one.
    yes_or_no: holds everything when that bar closed up, else nothing. Otherwise the size moves with the
    bar (any change in the bar changes it). With `peek_at`, the decision at that minute reads its own
    bar instead: one off-by-one among several honest decisions."""
    name = "scheduled"
    defaults = {"minutes": (4, 11, 19, 25), "peek_at": None, "yes_or_no": True}

    def weights(self, panel):
        move = panel.c[:, :, 0] / panel.o[:, :, 0] - 1.0
        if self.params["yes_or_no"]:
            size = (move > 0).astype(float)
        else:
            size = np.nan_to_num(0.5 + 0.4 * np.tanh(500.0 * move), nan=0.0)      # 0.1 to 0.9, and 0 with no bar
        W = self._zeros(panel)
        minutes = list(self.params["minutes"])
        for start, end in zip(minutes, minutes[1:] + [move.shape[1]]):
            read = start if start == self.params["peek_at"] else start - 1
            W[:, start:end, 0] = size[:, read][:, None]
        W[~_inside(panel)] = 0.0
        return W


def test_every_decision_minute_is_tried_by_the_random_points_when_there_are_few():
    """A buy at 6, a buy at 21 and a sale at 21: four decision points go round them in turn, so the
    peeking one is tried by the random points alone, whatever the seed."""
    p = _leak_panel(1)
    two = _Scheduled(minutes=(6, 21))
    W = two.weights(p)
    for seed in range(25):
        points = leak._pick_points(W, p, 12, np.random.default_rng(seed))
        assert len(points) == 12 and {6, 21} <= {m for _, m in points}
        for peek_at in (6, 21):
            cheat = _Scheduled(minutes=(6, 21), peek_at=peek_at)
            assert leak.check(cheat, p, seed=seed, **RANDOM_POINTS_ONLY)["ok"] is False
        assert leak.check(two, p, seed=seed, **RANDOM_POINTS_ONLY)["ok"] is True


def test_every_change_of_weight_is_tried_so_one_peeking_decision_among_many_is_caught():
    """Twelve random points cannot promise to land on one decision out of fourteen, and three whole days
    mostly miss a yes-or-no decision that peeks. Trying every point at which the rule's weight changes does
    not miss: a rule that looks ahead at one decision is caught, whatever the seed."""
    p = _leak_panel(1).truncate_days(24)
    minutes = tuple(range(2, 30, 2))                             # fourteen decisions a day
    every = tuple(range(1, 30))                                  # and a rule that re-decides every minute
    for schedule, peeks, seeds in ((minutes, (2, 14, 28), (0, 1, 2)), (every, (1, 17, 29), (0,))):
        for seed in seeds:
            for yes_or_no in (False, True):
                honest = _Scheduled(minutes=schedule, yes_or_no=yes_or_no)
                out = leak.check(honest, p, seed=seed)
                assert out["ok"] is True and out["change_points_tested"] == out["change_points_total"] > 100
                for peek_at in peeks:
                    cheat = _Scheduled(minutes=schedule, yes_or_no=yes_or_no, peek_at=peek_at)
                    assert leak.check(cheat, p, seed=seed)["ok"] is False, (seed, yes_or_no, peek_at)
                    assert leak.check(cheat, p, seed=seed, deep_days=0)["ok"] is False      # the change points alone
    # the random points alone, and the whole days alone, do miss such rules: that is why the change points exist
    p = _leak_panel(1)
    cheats = [_Scheduled(minutes=minutes, peek_at=k) for k in (2, 14, 28)]
    caught = [not leak.check(c, p, seed=seed, **RANDOM_POINTS_ONLY)["ok"] for c in cheats for seed in range(10)]
    assert 3 < sum(caught) < 27
    caught = [not leak.check(c, p, seed=seed, max_change_points=0)["ok"] for c in cheats for seed in range(10)]
    assert sum(caught) >= 24                                     # three whole days: about 98 in 100 for a yes-or-no rule


def test_a_peek_on_one_rare_day_is_caught():
    """The rule trades every day at the same minute and is honest on 59 days of 60. On the one flagged day
    the same decision reads its own bar. Only that day, at that minute, can show it."""
    p = _leak_panel(1)
    p.known["rare"] = pd.Series((np.arange(60) == 37).astype(int), index=p.days)

    class OnceADay(_OneSymbol):
        name = "once_a_day"
        defaults = {"peeks": False}

        def weights(self, panel):
            move = panel.c[:, :, 0] / panel.o[:, :, 0] - 1.0
            size = np.nan_to_num(0.5 + 0.4 * np.tanh(500.0 * move), nan=0.0)
            W = self._zeros(panel)
            W[:, 10:, 0] = size[:, 9][:, None]                   # decided at minute 10 from the bar of minute 9
            if self.params["peeks"]:
                rare = panel.known["rare"].to_numpy() == 1
                W[rare, 10:, 0] = size[rare, 10][:, None]        # on the rare day: from the bar of minute 10 itself
            W[~_inside(panel)] = 0.0
            return W

    for seed in range(8):
        assert leak.check(OnceADay(), p, seed=seed)["ok"] is True
        out = leak.check(OnceADay(peeks=True), p, seed=seed)
        assert out["ok"] is False and out["change_points_total"] == out["change_points_tested"] == 60
        assert all(str(p.days[37].date()) in f and "minute 10" in f for f in out["failures"])
    missed = [leak.check(OnceADay(peeks=True), p, seed=seed, max_change_points=0)["ok"] for seed in range(8)]
    assert sum(missed) >= 4                                      # twelve points and three whole days mostly miss it


class _LongMemory(_OneSymbol):
    """Holds nothing in the first `needs` sessions of whatever panel it is given; after that it re-decides
    at minutes 3 and 8 from the bar before (at `peek_at` from the same minute's bar). `seen` collects the
    length of every panel it is shown."""
    name = "long_memory"
    defaults = {"needs": 100, "peek_at": None, "refuses": False}
    seen: list = []

    def weights(self, panel):
        self.seen.append(len(panel.days))
        if len(panel.days) < self.params["needs"] and self.params["refuses"]:
            raise RuntimeError("not enough history")
        W = _Scheduled(minutes=(3, 8), yes_or_no=False, peek_at=self.params["peek_at"]).weights(panel)
        W[:self.params["needs"]] = 0.0
        return W


def test_a_rule_that_needs_a_long_history_is_tried_on_a_longer_panel():
    """A short panel is used only when the rule gives the same weights for the day on it. A rule that needs
    more than 80 sessions does not, so its points are tried on a longer panel."""
    p = random_minute_panel(n_days=130, n_slots=12, seed=6, early_close={110: 7})
    seen = _LongMemory.seen
    honest = _LongMemory()
    assert honest.weights(p)[100:].any() and not honest.weights(p)[:100].any()
    seen.clear()
    out = leak.check(honest, p, n_points=3, deep_days=0, idle_days=0, seed=2)
    # two decisions a day on thirty days; the early close on day 110 ends before the second
    assert out == {"ok": True, "failures": [], "points_tested": 4 + 59, "change_points_total": 59, "change_points_tested": 59}
    lengths = seen[1 + 3 * 4:]                                   # after the rule's own weights and the four random points
    for d in range(100, 130):                                    # each day: once on the short panel (the rule is empty
        points = 1 if d == 110 else 2                            # there), then on the panel from the first session (the
        short = min(d + 2, 130) - (d - 80)                       # day has fewer than 400 sessions before it): once
        long = min(d + 2, 130)                                   # clean, and three times for each of its points
        day, lengths = lengths[:2 + 3 * points], lengths[2 + 3 * points:]
        assert day == [short] + [long] * (1 + 3 * points), (d, day)
    assert lengths == []
    for peek_at in (3, 8):                                       # and a peek is caught there, whatever the seed
        for seed in range(6):
            out = leak.check(_LongMemory(peek_at=peek_at), p, seed=seed)
            assert out["ok"] is False and out["change_points_tested"] == 59
    # a rule with a short memory stays on the short panel: one call clean, three per point, never a longer panel
    seen.clear()
    out = leak.check(_LongMemory(needs=0), p, n_points=3, deep_days=0, idle_days=0, seed=2)
    assert out["ok"] is True and out["change_points_total"] == 259 and max(seen[13:]) == 82
    assert len(seen[13:]) == 130 + 3 * 259
    # a rule that fails on a short panel instead of holding nothing does not pass, and none of its days is tried
    out = leak.check(_LongMemory(refuses=True), p, n_points=3, seed=2)
    assert out["ok"] is False and all("RuntimeError" in f for f in out["failures"])
    assert out["points_tested"] == 4 and out["change_points_tested"] == 0 and out["change_points_total"] == 59


def test_a_400_session_panel_is_tried_before_the_whole_history():
    """80 sessions before the day, then 400, then all of them: each under the same check, that the rule's
    weights for the day are the same as on the full panel."""
    p = random_minute_panel(n_days=700, n_slots=10, seed=8)
    seen = _LongMemory.seen
    for needs, steps in ((100, {650: [82, 402]}),                 # a 100-session memory: the 400-session panel will do
                         (450, {650: [82, 402, 652]}),            # a 450-session memory: only the whole history will
                         (0, {650: [82]})):                       # no memory: the short panel
        rule = _LongMemory(needs=needs)
        W0 = rule.weights(p)
        for d, expected in steps.items():
            seen.clear()
            failures, done = leak._walk_days(rule, p, W0, {d: {3, 8}}, np.random.default_rng(0))
            assert failures == [] and done == {d}
            assert seen == expected + [expected[-1]] * (3 * 2), (needs, seen)     # then every corruption on the panel that passed
    # a day with fewer than 400 sessions before it goes from the short panel straight to the whole history
    rule = _LongMemory(needs=100)
    W0 = rule.weights(p)
    seen.clear()
    leak._walk_days(rule, p, W0, {300: {3}}, np.random.default_rng(0))
    assert seen == [82, 302] + [302] * 3
    seen.clear()
    leak._walk_days(_LongMemory(needs=0), p, W0, {40: {3}}, np.random.default_rng(0))       # near the start: one panel
    assert seen == [42] * 4
    # the whole test on such a rule: honest passes, a peek is caught on the 400-session panels
    seen.clear()
    out = leak.check(_LongMemory(needs=100), p, n_points=3, deep_days=1, idle_days=1, max_change_points=40, seed=1)
    assert out["ok"] is True and out["change_points_tested"] == 40 and max(seen[13:]) <= 402
    assert leak.check(_LongMemory(needs=100, peek_at=8), p, max_change_points=200, seed=1)["ok"] is False


def test_points_of_a_day_are_tried_together_on_views_of_one_working_copy():
    p = random_minute_panel(n_days=200, n_slots=12, seed=5, early_close={150: 7})
    seen = []

    class Watched(_OneSymbol):
        """Holds minutes 3 to 5 on the days it is told to, and remembers every panel it is shown."""
        name = "watched"
        held_days = pd.DatetimeIndex([])

        def weights(self, panel):
            seen.append((len(panel.days), panel.days[0], panel.days[-1], panel))
            W = self._zeros(panel)
            W[panel.days.isin(self.held_days), 3:6, 0] = 1.0
            return W

    rule = Watched()
    rule.held_days = p.days[[100, 150, 199]]
    out = leak.check(rule, p, n_points=3, deep_days=3, idle_days=0, seed=1)      # its three days whole
    assert out == {"ok": True, "failures": [], "points_tested": 4 + 12 + 7 + 12, "change_points_total": 6,
                   "change_points_tested": 6}                    # (their change points are among those minutes)
    full = [x for x in seen if x[0] == 200]
    short = [x for x in seen if x[0] != 200]
    assert len(full) == 1 + 3 * 4                                # the rule's own weights, then three passes per point
    # each short panel: the day, the 80 sessions before it and the one after (none after the panel's last day)
    assert {(n, first, last) for n, first, last, _ in short} == {(82, p.days[20], p.days[101]),
                                                                  (82, p.days[70], p.days[151]),
                                                                  (81, p.days[119], p.days[199])}
    assert len(short) == 3 * 1 + 3 * (12 + 7 + 12)               # once clean, then three passes over every minute
    assert len({id(x[3]) for x in seen}) == len(seen)            # a different panel object every time
    assert all(x[3].for_rules() is x[3] and not x[3].o.flags.writeable for x in seen)        # always the rules view
    # without whole days: the change points alone, in (minute 3) and out (minute 6) on each of the three days
    seen.clear()
    out = leak.check(rule, p, n_points=3, deep_days=0, idle_days=0, seed=1)
    assert (out["points_tested"], out["change_points_tested"]) == (4 + 6, 6)
    assert len([x for x in seen if x[0] != 200]) == 3 * 1 + 3 * 6
    # whole days on which it holds nothing: two of the 197, twelve minutes each (none of them is day 150)
    out = leak.check(rule, p, n_points=3, deep_days=0, idle_days=2, seed=1)
    assert out["points_tested"] == 4 + 6 + 2 * 12 and out["ok"] is True
    # more whole days than days it trades: each such day once. A rule that never trades: days from the whole panel
    assert leak.check(rule, p, n_points=3, deep_days=10, idle_days=0, seed=1)["points_tested"] == 4 + 31
    rule.held_days = pd.DatetimeIndex([])
    out = leak.check(rule, p, n_points=3, deep_days=2, idle_days=0, seed=1)
    assert out["points_tested"] in (4 + 24, 4 + 19) and out["change_points_total"] == 0
    assert leak.check(rule, p, n_points=3, deep_days=0, idle_days=0, seed=1)["points_tested"] == 4
    assert leak.check(rule, p, n_points=3, deep_days=0, idle_days=3, seed=1)["points_tested"] in (4 + 36, 4 + 31)
    rule.held_days = p.days                                      # in the market every day: there is no idle day to draw
    assert leak.check(rule, p, n_points=3, deep_days=0, idle_days=5, max_change_points=0, seed=1)["points_tested"] == 4
    # near the start of the panel there are fewer than 80 sessions before the day
    rule.held_days = p.days[[5]]
    seen.clear()
    assert leak.check(rule, p, n_points=3, deep_days=1, idle_days=0, seed=1)["ok"] is True
    assert {x[0] for x in seen} == {200, 7}

    # the walk itself: the listed minutes of a day, from the latest to the earliest
    peeks = _Scheduled(minutes=tuple(range(1, 12)), yes_or_no=False, peek_at=9)
    W0 = peeks.weights(p)
    failures, done = leak._walk_days(peeks, p, W0, {100: {11, 10, 9, 4}, 150: {2, 6}}, np.random.default_rng(0))
    assert done == {100, 150} and len(failures) == 3             # minute 9 of day 100, in all three passes; nothing else
    assert all(str(p.days[100].date()) in f and "minute 9" in f for f in failures)
    assert [f.split()[0] for f in failures] == ["scramble", "blank", "thin"]
    assert leak._walk_days(_HonestPxMomentum(), p, _HonestPxMomentum().weights(p), {150: set(range(7))},
                           np.random.default_rng(0)) == ([], {150})
    assert leak._walk_days(peeks, p, W0, {}, np.random.default_rng(0)) == ([], set())

    class Remembers(_OneSymbol):
        """Keeps its answer for a panel object it has seen before, so a changed panel would get a stale
        answer: the test hands it a new panel object for every corruption, and its look-ahead still shows."""
        name = "remembers"

        def __init__(self, **params):
            super().__init__(**params)
            self.cache = {}

        def weights(self, panel):
            if id(panel) not in self.cache:
                self.cache[id(panel)] = (panel, peeks.weights(panel))
            return self.cache[id(panel)][1]

    assert leak.check(Remembers(), p, max_change_points=50)["ok"] is False


def test_a_rule_that_stays_out_because_of_a_later_bar_is_caught():
    """The rule would enter at minute 6 every day and hold to the close, but stays out on days when the bar
    of minute 15 falls. Its honest twin reads the bar of minute 5 instead."""
    p = _leak_panel(1)

    class StaysOutOnABadDay(_OneSymbol):
        name = "stays_out_on_a_bad_day"
        defaults = {"reads": 15, "bad": "falls"}                 # reads 15: a later bar. reads 5: the bar before the entry

        def weights(self, panel):
            k = self.params["reads"]
            if self.params["bad"] == "falls":
                bad = panel.c[:, k, 0] < panel.o[:, k, 0]
            else:                                                # "flat": the bar closes exactly where it opened
                bad = panel.c[:, k, 0] == panel.o[:, k, 0]
            held = np.zeros(panel.o.shape[:2], dtype=bool)
            held[~bad, 6:] = True
            return self._finish(panel, held)

    cheat, honest = StaysOutOnABadDay(), StaysOutOnABadDay(reads=5)
    W = cheat.weights(p)
    idle = ~W.any(axis=(1, 2))
    assert 15 < idle.sum() < 45 and (W[~idle][:, 6:16, 0] == 1.0).all()
    for seed in range(12):
        out = leak.check(cheat, p, seed=seed)
        assert out["ok"] is False and out["failures"], seed
        assert leak.check(honest, p, seed=seed)["ok"] is True

    # Why whole days are also drawn from the days a rule sits out. This one stays out when the later bar is
    # flat. No corruption can make a bar flat, so on the days it trades nothing shows; on a day it sat out,
    # with the later bar gone or changed, it gets in. Only a point on such a day, between the would-be entry
    # and the bar it read, can show it.
    flat_days = [7, 19, 33, 48, 55]
    p.c[flat_days, 15, 0] = p.o[flat_days, 15, 0]
    cheat, honest = StaysOutOnABadDay(bad="flat"), StaysOutOnABadDay(bad="flat", reads=5)
    assert np.nonzero(~cheat.weights(p).any(axis=(1, 2)))[0].tolist() == flat_days
    sat_out = {str(day.date()) for day in p.days[flat_days]}
    for seed in range(12):
        out = leak.check(cheat, p, seed=seed)
        assert out["ok"] is False and out["failures"], seed
        for failure in out["failures"]:                          # each one on a day it sat out, from minute 6 to minute 15
            day, minute = failure.split(" from ")[1].split(":")[0].split(" minute ")
            assert day in sat_out and 6 <= int(minute) <= 15, failure
        assert leak.check(honest, p, seed=seed)["ok"] is True
    passed = [leak.check(cheat, p, seed=seed, idle_days=0)["ok"] for seed in range(12)]
    assert sum(passed) >= 7                                      # without the idle days it mostly gets through


def test_thinning_catches_a_rule_that_reads_whether_bars_are_about_to_be_missing():
    """At minute 10 the rule asks whether any trade occurs in minutes 10 to 14, and holds from minute 10 if
    so. Its code looks for the first bar from minute 10 on, and when there is none at all it gets position 0:
    an all-missing stretch counts as "yes". Multiplying prices removes no bar, and blanking removes them all
    (which the code reads as "yes"), so neither changes its answer. Thinning removes about half of the later
    bars: when minutes 10 to 14 all go and a later one stays, the answer turns to "no"."""
    p = random_minute_panel(n_days=400, n_slots=20, seed=7)

    class AnyTradeSoon(_OneSymbol):
        name = "any_trade_soon"
        defaults = {"honest": False}

        def weights(self, panel):
            bar = ~np.isnan(panel.c[:, :, 0])
            if self.params["honest"]:                            # the same question about minutes 5 to 9, already over
                yes = bar[:, 5:10].any(axis=1)
            else:
                yes = np.argmax(bar[:, 10:], axis=1) < 5         # 0 when there is no bar at all: the code's "yes"
            held = np.zeros(bar.shape, dtype=bool)
            held[yes, 10:] = True
            return self._finish(panel, held)

    cheat, honest = AnyTradeSoon(), AnyTradeSoon(honest=True)
    assert cheat.weights(p)[:, 10:].all() and honest.weights(p)[:, 10:].all()       # every minute trades: always "yes"
    for seed in range(5):
        out = leak.check(cheat, p, seed=seed)
        assert out["ok"] is False and out["failures"], seed
        assert all(f.startswith("thin ") for f in out["failures"])      # only thinning shows it
        assert leak.check(honest, p, seed=seed)["ok"] is True
    # with the first two corruptions alone it passes
    original = leak.MODES
    try:
        leak.MODES = ("scramble", "blank")
        assert all(leak.check(cheat, p, seed=seed)["ok"] is True for seed in range(5))
    finally:
        leak.MODES = original
    assert leak.check(cheat, p)["ok"] is False


# =====================================================================================
# 4. A planted edge is found; noise is not
# =====================================================================================
def _hold(panel: MinutePanel, first: int, last: int, days=None) -> np.ndarray:
    W = np.zeros(panel.o.shape)
    W[slice(None) if days is None else days, first:last + 1, 0] = 1.0
    return W


def test_planted_edge_without_noise_is_measured_exactly():
    bonus = np.zeros(60)
    bonus[20:30] = 0.5 * BP                                      # half a basis point in each of ten minutes
    p = random_minute_panel(n_days=30, n_slots=60, vol=0.0, overnight_vol=0.0, bonus=bonus, seed=0)
    costs = IntradayCostModel(tick=0.0, extra_bps=0.4, floor_bps=0.1)       # 0.5 bp a side whatever the price
    s, b = 0.5 * BP, 0.5 * BP
    res = run_intraday(_hold(p, 20, 29), p, costs)
    # entry cost in minute 20, nine more minutes of bonus, and the sale at the start of minute 30 charged there
    expected = (1 + b - s) * (1 + b) ** 9 * (1 - s) - 1
    np.testing.assert_allclose(res.daily_excess.to_numpy(), expected, rtol=1e-9)
    np.testing.assert_allclose(res.daily_gross_excess.to_numpy(), (1 + b) ** 10 - 1, rtol=1e-9)
    np.testing.assert_allclose(res.daily_cost.to_numpy(), 2 * s, rtol=1e-12)
    # held to the close instead: the last minute carries both its return and the closing sale's cost
    bonus_late = np.zeros(60)
    bonus_late[50:] = b
    q = random_minute_panel(n_days=30, n_slots=60, vol=0.0, overnight_vol=0.0, bonus=bonus_late, seed=0)
    res = run_intraday(_hold(q, 50, 59), q, costs)
    np.testing.assert_allclose(res.daily_excess.to_numpy(), (1 + b - s) * (1 + b) ** 8 * (1 + b - s) - 1, rtol=1e-9)
    # one minute off and the edge is gone: the holding earns nine of the ten planted minutes
    res = run_intraday(_hold(p, 21, 30), p, costs)
    np.testing.assert_allclose(res.daily_gross_excess.to_numpy(), (1 + b) ** 9 - 1, rtol=1e-9)


def test_planted_edge_is_found_and_beats_its_time_shift_twins():
    D, M, vol = 500, 390, 2e-4
    bonus = np.zeros(M)
    bonus[100:130] = 0.5 * BP                                    # 15 bp a day planted in minutes 100 to 129
    p = random_minute_panel(n_days=D, n_slots=M, vol=vol, bonus=bonus, seed=11)
    W = _hold(p, 100, 129)
    res = run_intraday(W, p)
    planted = (1 + 0.5 * BP) ** 30 - 1
    daily_sd = vol * math.sqrt(30)
    se = daily_sd / math.sqrt(D)
    cost = float(res.daily_cost.mean())
    assert cost == pytest.approx(2 * float(IntradayCostModel().side_cost(p).mean()), rel=1e-12)
    assert 1.2 * BP < cost < 2.4 * BP                            # two sides at about 0.85 bp near $100
    assert abs(res.daily_gross_excess.mean() - planted) < 4 * se
    assert abs(res.daily_excess.mean() - (planted - cost)) < 4 * se
    assert res.daily_excess.std() == pytest.approx(daily_sd, rel=0.15)
    s = metrics.summarize(res)
    assert s["t_hac"] > 5 and s["trades"] == D and s["avg_minutes_held"] == 30.0
    assert s["exposure"] == pytest.approx(30 / 390)
    tw = twins.twin_test(W, p, None, "time_shift", n=300)
    assert tw["applicable"] is True and tw["p_value"] == pytest.approx(1 / 301) and tw["percentile"] == 100.0
    assert tw["actual_annual"] == pytest.approx(res.daily_excess.mean() * 252, rel=1e-9)
    assert tw["twin_mean_annual"] < tw["twin_p95_annual"] < tw["actual_annual"]
    # this rule does the same thing every day, so every day-shuffle twin is the rule itself: that twin cannot
    # test it, and says so
    same = twins.twin_test(W, p, None, "day_shuffle", n=50)
    assert same["applicable"] is False and math.isnan(same["p_value"]) and math.isnan(same["percentile"])
    assert same["n_twins"] == 20 and same["actual_annual"] == tw["actual_annual"]
    # holding a window with no planted return finds nothing
    res_other = run_intraday(_hold(p, 200, 229), p)
    assert abs(res_other.daily_gross_excess.mean()) < 4 * se
    assert twins.twin_test(_hold(p, 200, 229), p, None, "time_shift", n=200)["p_value"] > 0.05


def test_planted_edge_on_chosen_days_beats_its_day_shuffle_twins():
    D, M, vol = 400, 60, 2e-4
    rng = np.random.default_rng(8)
    good_day = rng.random(D) < 0.3
    bonus = np.zeros((D, M))
    bonus[good_day, 10:40] = 0.5 * BP
    p = random_minute_panel(n_days=D, n_slots=M, vol=vol, bonus=bonus, seed=12)
    W = _hold(p, 10, 39, days=good_day)                          # holds exactly the planted days and minutes
    res = run_intraday(W, p)
    planted = (1 + 0.5 * BP) ** 30 - 1
    held = res.daily_gross_excess[good_day]
    assert abs(held.mean() - planted) < 4 * vol * math.sqrt(30) / math.sqrt(good_day.sum())
    assert (res.daily_excess[~good_day] == 0.0).all()
    assert twins.twin_test(W, p, None, "day_shuffle", n=300)["p_value"] < 0.02
    assert metrics.summarize(res)["trades"] == int(good_day.sum())


def test_random_rule_on_a_driftless_walk_earns_minus_its_costs():
    D, M, vol = 500, 390, 2e-4
    p = random_minute_panel(n_days=D, n_slots=M, vol=vol, seed=21)
    rng = np.random.default_rng(5)
    W = np.zeros(p.o.shape)
    starts = rng.integers(0, M - 60, size=D)
    for d, a in enumerate(starts):                               # one random hour a day
        W[d, a:a + 60, 0] = 1.0
    res = run_intraday(W, p)
    se = vol * math.sqrt(60) / math.sqrt(D)
    cost = float(res.daily_cost.mean())
    assert 1.2 * BP < cost < 2.4 * BP
    assert abs(res.daily_gross_excess.mean()) < 4 * se
    assert abs(res.daily_excess.mean() - (-cost)) < 4 * se
    doubled = run_intraday(W, p, IntradayCostModel().scaled(2.0))
    assert doubled.daily_excess.mean() == pytest.approx(res.daily_excess.mean() - cost, abs=1e-7)
    s = metrics.summarize(res)
    assert abs(stats.hac_tstat(res.daily_gross_excess.to_numpy())) < 4 and s["t_hac"] < 2
    assert s["trades"] == D and s["trades_per_day"] == 1.0
    assert s["cost_annual"] == pytest.approx(cost * 252, rel=1e-12)
    assert twins.twin_test(W, p, None, "time_shift", n=200)["p_value"] > 0.02


def test_noise_rarely_beats_its_twins():
    """With no edge in the data, twin p-values should be roughly uniform."""
    p = random_minute_panel(n_days=250, n_slots=60, vol=3e-4, seed=31)
    hits = {"time_shift": 0, "day_shuffle": 0}
    n = 40
    for k in range(n):
        rule = _HonestCoinFlip(seed=200 + k, block=3 + k % 5, share=0.15 + 0.1 * (k % 4))
        W = rule.weights(p)
        for kind in hits:
            hits[kind] += twins.twin_test(W, p, None, kind, n=99, seed=k)["p_value"] <= 0.05
    assert hits["time_shift"] / n <= 0.175 and hits["day_shuffle"] / n <= 0.175      # expected about 5%


# =====================================================================================
# The twins
# =====================================================================================
def test_day_shuffle_deals_patterns_among_sessions_of_the_same_year_and_length():
    p = random_minute_panel(n_days=300, n_slots=12, start="2010-06-01", seed=6,
                            early_close={5: 7, 100: 7, 299: 7})            # sessions from June 2010 into August 2011
    W = _random_weights(p, seed=3)
    before = W.copy()
    T = twins.day_shuffle(W, p, np.random.default_rng(1))
    assert T.shape == W.shape and not np.array_equal(T, W)
    np.testing.assert_array_equal(W, before)                     # the rule's own weights are not touched
    run_intraday(T, p)                                           # still valid weights
    years, lengths = p.days.year.to_numpy(), p.n_minutes
    assert len(np.unique(years)) == 2 and (years[[5, 100]] == 2010).all() and years[299] == 2011
    key = lambda block: sorted(tuple(day.ravel()) for day in block)          # noqa: E731
    for year in np.unique(years):
        for length in (7, 12):
            mine = (years == year) & (lengths == length)
            assert key(T[mine]) == key(W[mine])                  # the same patterns, on that year's sessions of that length
    np.testing.assert_array_equal(T[299], W[299])                # the only short session of 2011 has nowhere to go
    full = lengths == 12
    assert ((T != W).any(axis=(1, 2)))[full].mean() > 0.9
    # the two short sessions of 2010 are dealt between themselves: over many twins both ways turn up
    swapped = [np.array_equal(twins.day_shuffle(W, p, np.random.default_rng(k))[5], W[100]) for k in range(30)]
    assert 5 < sum(swapped) < 25
    for k in range(30):
        twin = twins.day_shuffle(W, p, np.random.default_rng(k))
        assert key(twin[[5, 100]]) == key(W[[5, 100]]) and not twin[5, 7:].any() and not twin[100, 7:].any()
    # exposure by time of day, the number of trades and the weights are the same
    np.testing.assert_allclose(T.sum(axis=0), W.sum(axis=0), rtol=1e-12)
    a, b = run_intraday(W, p), run_intraday(T, p)
    assert len(a.trades) == len(b.trades)
    assert sorted(a.trades["weight"].round(12)) == sorted(b.trades["weight"].round(12))
    assert a.turnover.sum() == pytest.approx(b.turnover.sum(), rel=1e-12)
    # one seed, one twin
    np.testing.assert_array_equal(T, twins.day_shuffle(W, p, np.random.default_rng(1)))


def test_time_shift_rotates_each_day_within_its_own_session():
    p = random_minute_panel(n_days=40, n_slots=12, seed=7, early_close={3: 5, 20: 1})
    W = _random_weights(p, seed=4)
    T = twins.time_shift(W, p, np.random.default_rng(2))
    assert T.shape == W.shape
    run_intraday(T, p)
    shifts = []
    for d in range(40):
        nd = int(p.n_minutes[d])
        assert (T[d, nd:] == 0).all()
        matches = [k for k in range(nd) if np.array_equal(T[d, :nd], np.roll(W[d, :nd], k, axis=0))]
        assert matches, f"day {d} is not a rotation of its own pattern"
        shifts.append(matches[0])
    assert len(set(shifts)) > 5                                  # a different shift each day
    np.testing.assert_allclose(T.sum(axis=(1, 2)), W.sum(axis=(1, 2)), rtol=1e-12)        # the same holdings each day
    np.testing.assert_array_equal(T, twins.time_shift(W, p, np.random.default_rng(2)))
    # every shift from 0 to n-1 turns up, about equally often
    one = np.zeros((6000, 6, 1))
    one[:, 0, 0] = 1.0
    wide = MinutePanel(pd.date_range("2000-01-03", periods=6000, freq="D"), ["AAA"], *([np.ones((6000, 6, 1))] * 5),
                       np.full(6000, 6))
    landed = twins.time_shift(one, wide, np.random.default_rng(3))[:, :, 0].argmax(axis=1)
    counts = np.bincount(landed, minlength=6)
    assert (counts > 850).all() and (counts < 1150).all()


def test_twin_test_is_the_public_pieces_put_together():
    p = random_minute_panel(n_days=80, n_slots=20, symbols=("AAA", "BBB"), seed=9, missing=0.2,
                            never_trades=[(4, 1), (30, 0)], early_close={10: 9})
    W = _random_weights(p, seed=8, hold=0.4)
    costs = IntradayCostModel(extra_bps=0.5)
    actual = run_intraday(W, p, costs).daily_excess.to_numpy().mean()
    for kind, make in (("time_shift", twins.time_shift), ("day_shuffle", twins.day_shuffle)):
        out = twins.twin_test(W, p, costs, kind, n=25, seed=3)
        rng = np.random.default_rng(3)
        null = np.array([run_intraday(make(W, p, rng), p, costs).daily_excess.to_numpy().mean() for _ in range(25)])
        assert set(out) == {"kind", "applicable", "actual_annual", "twin_mean_annual", "twin_p95_annual", "p_value",
                            "percentile", "n_twins"}
        assert out["kind"] == kind and out["applicable"] is True and out["n_twins"] == 25
        assert out["actual_annual"] == pytest.approx(actual * 252, rel=1e-12)
        assert out["twin_mean_annual"] == pytest.approx(null.mean() * 252, rel=1e-9)
        assert out["twin_p95_annual"] == pytest.approx(np.percentile(null, 95) * 252, rel=1e-9)
        assert out["p_value"] == pytest.approx((1 + (null >= actual).sum()) / 26)
        assert out["percentile"] == pytest.approx((null < actual).mean() * 100)


def test_twin_test_custom_kind_never_trading_and_refusals():
    p = random_minute_panel(n_days=30, n_slots=20, seed=10, bonus=np.r_[np.full(5, 3 * BP), np.zeros(15)])
    W = _hold(p, 0, 4)                                           # holds the planted first five minutes
    calls = []

    def same_rule(panel, rng):
        calls.append(1)
        return W

    out = twins.twin_test(W, p, None, "custom", n=60, null_weights=same_rule)      # the first 20 twins are the rule itself
    assert out["applicable"] is False and math.isnan(out["p_value"]) and math.isnan(out["percentile"])
    assert len(calls) == 20 and out["n_twins"] == 20 and out["kind"] == "custom"
    calls.clear()
    out = twins.twin_test(W, p, None, "custom", n=7, null_weights=same_rule)       # with fewer than 20 twins: all of them
    assert out["applicable"] is False and math.isnan(out["p_value"]) and len(calls) == 7 and out["n_twins"] == 7
    turn = iter(range(1000))
    nineteen_then_nothing = lambda panel, rng: W if next(turn) < 19 else np.zeros(panel.o.shape)      # noqa: E731
    out = twins.twin_test(W, p, None, "custom", n=60, null_weights=nineteen_then_nothing)     # the twentieth differs
    assert out["applicable"] is True and out["n_twins"] == 60 and out["p_value"] == pytest.approx(20 / 61)
    turn = iter(range(1000))
    six_then_nothing = lambda panel, rng: W if next(turn) < 6 else np.zeros(panel.o.shape)            # noqa: E731
    out = twins.twin_test(W, p, None, "custom", n=7, null_weights=six_then_nothing)           # six ties and one twin below
    assert out["applicable"] is True and out["p_value"] == pytest.approx(7 / 8) and out["percentile"] == pytest.approx(100 / 7)
    out = twins.twin_test(W, p, None, "custom", n=9, null_weights=lambda panel, rng: np.zeros(panel.o.shape))
    assert out["p_value"] == pytest.approx(1 / 10) and out["twin_mean_annual"] == 0.0 and out["percentile"] == 100.0
    late = lambda panel, rng: _hold(panel, 10, 14)               # noqa: E731 - the same holding where nothing is planted
    assert twins.twin_test(W, p, None, "custom", n=9, null_weights=late)["p_value"] == pytest.approx(1 / 10)

    flat = twins.twin_test(np.zeros(p.o.shape), p, None, "time_shift")
    assert flat["applicable"] is False and math.isnan(flat["p_value"]) and flat["kind"] == "time_shift"
    assert set(flat) == set(out)
    # a rule whose only weights fall where the symbol never trades never trades either
    dead = random_minute_panel(n_days=3, n_slots=6, seed=1, never_trades=[(1, 0)])
    only_dead = np.zeros(dead.o.shape)
    only_dead[1, 2:4, 0] = 1.0
    assert twins.twin_test(only_dead, dead, None, "day_shuffle")["applicable"] is False

    with pytest.raises(ValueError):
        twins.twin_test(W, p, None, "coin")
    with pytest.raises(ValueError):
        twins.twin_test(W, p, None, "custom")                    # no null_weights given
    with pytest.raises(ValueError):
        twins.twin_test(W, p, None, "custom", n=3, null_weights=lambda panel, rng: None)
    with pytest.raises(ValueError):
        twins.twin_test(W, p, None, "custom", n=3, null_weights=lambda panel, rng: np.full(panel.o.shape, 2.0))
    with pytest.raises(ValueError):
        twins.twin_test(-W, p, None, "time_shift")
    with pytest.raises(ValueError):
        twins.twin_test(W, p, None, "time_shift", n=0)


# =====================================================================================
# Summary numbers
# =====================================================================================
def test_summarize_matches_the_daily_definitions():
    p = random_minute_panel(n_days=700, n_slots=20, start="2012-01-03", seed=13, vol=8e-4, drift=2e-5)
    W = _HonestCoinFlip(seed=3, block=4, share=0.4).weights(p)
    res = run_intraday(W, p)
    s = metrics.summarize(res)
    for key in ("sessions", "years", "first", "last", "mean_excess_annual", "gross_mean_excess_annual", "cost_annual",
                "vol_annual", "sharpe", "t_hac", "max_drawdown", "longest_underwater_sessions", "by_year",
                "share_positive_years", "n_years_active", "top_year_share_of_pnl", "exposure", "turnover_annual",
                "trades", "trades_per_day", "win_rate", "avg_win", "avg_loss", "expectancy_per_trade", "median_trade",
                "avg_minutes_held"):
        assert key in s, key
    x = res.daily_excess.to_numpy()
    assert s["sessions"] == 700 and s["years"] == round(700 / 252, 2) == 2.78       # rounded as in the daily summary
    assert s["first"] == str(p.days[0].date()) and s["last"] == str(p.days[-1].date())
    assert s["mean_excess_annual"] == pytest.approx(x.mean() * 252, rel=1e-12)
    assert s["gross_mean_excess_annual"] == pytest.approx(res.daily_gross_excess.to_numpy().mean() * 252, rel=1e-12)
    assert s["cost_annual"] == pytest.approx(res.daily_cost.to_numpy().mean() * 252, rel=1e-12)
    assert s["vol_annual"] == pytest.approx(x.std(ddof=1) * math.sqrt(252), rel=1e-12)
    assert s["sharpe"] == pytest.approx(x.mean() / x.std(ddof=1) * math.sqrt(252), rel=1e-12) == stats.sharpe(x)
    assert s["t_hac"] == stats.hac_tstat(x)
    lags = int(math.floor(4 * (700 / 100) ** (2 / 9)))
    d = x - x.mean()
    var = d @ d / 700 + sum(2 * (1 - k / (lags + 1)) * (d[k:] @ d[:-k]) / 700 for k in range(1, lags + 1))
    assert lags == 6 and s["t_hac"] == pytest.approx(x.mean() / math.sqrt(var / 700), rel=1e-12)
    assert (s["max_drawdown"], s["longest_underwater_sessions"]) == max_drawdown(res.daily_excess)
    equity = np.cumprod(1 + x)
    assert s["max_drawdown"] == pytest.approx((1 - equity / np.maximum.accumulate(equity)).max(), rel=1e-12)
    years = p.days.year.to_numpy()
    by_year = {int(y): float(np.prod(1 + x[years == y]) - 1) for y in np.unique(years)}
    assert set(s["by_year"]) == set(by_year) and len(by_year) == 3
    for y, value in by_year.items():
        assert s["by_year"][y] == round(value, 5)                # five places, as in the daily summary
    daily_style = res.daily_excess.groupby(res.daily_excess.index.year).apply(lambda r: float((1.0 + r).prod() - 1.0))
    assert s["by_year"] == {int(k): round(float(v), 5) for k, v in daily_style.items()}
    assert s["n_years_active"] == 3
    assert s["share_positive_years"] == pytest.approx(np.mean([v > 0 for v in by_year.values()]))
    total = sum(by_year.values())
    if total > 0:
        assert s["top_year_share_of_pnl"] == pytest.approx(max(by_year.values()) / total, rel=1e-12)
    else:
        assert math.isnan(s["top_year_share_of_pnl"])
    assert s["exposure"] == pytest.approx(res.exposure.to_numpy().mean(), rel=1e-12)
    assert s["exposure"] == pytest.approx(W.mean(), rel=1e-9)   # every session here has the same length
    assert s["turnover_annual"] == pytest.approx(res.turnover.to_numpy().mean() * 252, rel=1e-12)
    ret = res.trades["ret"].to_numpy()
    assert s["trades"] == len(ret) > 500 and s["trades_per_day"] == pytest.approx(len(ret) / 700)
    assert s["win_rate"] == pytest.approx((ret > 0).mean())
    assert s["avg_win"] == pytest.approx(ret[ret > 0].mean(), rel=1e-12)
    assert s["avg_loss"] == pytest.approx(ret[ret <= 0].mean(), rel=1e-12)
    assert s["expectancy_per_trade"] == pytest.approx(ret.mean(), rel=1e-12)
    assert s["median_trade"] == pytest.approx(np.median(ret), rel=1e-12)
    assert s["avg_minutes_held"] == pytest.approx(res.trades["minutes"].to_numpy().mean(), rel=1e-12)
    assert metrics.summarize(run_intraday(W[:0], p.truncate_days(0))) == {"sessions": 0}


def test_years_with_no_position_do_not_count_as_active():
    p = random_minute_panel(n_days=600, n_slots=8, start="2012-01-03", seed=14)
    W = np.zeros(p.o.shape)
    W[p.days.year == 2013, 2:5, 0] = 1.0                         # trades in one of three calendar years
    s = metrics.summarize(run_intraday(W, p))
    assert s["n_years_active"] == 1 and s["by_year"][2012] == 0.0 and s["by_year"][2014] == 0.0
    assert s["share_positive_years"] in (0.0, 1.0)
    assert s["trades"] == int((p.days.year == 2013).sum()) and s["avg_minutes_held"] == 3.0


# =====================================================================================
# 5. Speed
# =====================================================================================
def test_speed_on_eleven_years_of_one_symbol():
    p = random_minute_panel(n_days=2750, n_slots=390, start="2010-01-04", seed=1)
    rule = _HonestCoinFlip(seed=2, block=15, share=0.3)
    W = rule.weights(p)
    run_intraday(W, p)                                           # warm up
    best = min(_timed(lambda: run_intraday(W, p)) for _ in range(3))
    assert best < 1.0, f"run_intraday took {best:.2f} s on 2,750 days x 390 minutes"
    res = run_intraday(W, p)
    assert len(res.daily_excess) == 2750 and len(res.trades) > 10_000
    t0 = time.perf_counter()
    out = twins.twin_test(W, p, None, "time_shift", n=40)
    per_twin = (time.perf_counter() - t0) / 40
    assert out["applicable"] and per_twin < 0.05, f"{per_twin * 1000:.0f} ms per twin: 500 twins would take too long"


def _timed(fn) -> float:
    t0 = time.perf_counter()
    fn()
    return time.perf_counter() - t0


def test_speed_of_the_lookahead_test_on_a_rule_that_decides_every_minute():
    p = random_minute_panel(n_days=500, n_slots=390, start="2010-01-04", seed=3)
    rule = _Scheduled(minutes=tuple(range(1, 390)), yes_or_no=False)     # a new size every minute, from the bar before
    t0 = time.perf_counter()
    out = leak.check(rule, p)
    seconds = time.perf_counter() - t0
    assert out["ok"] is True and out["failures"] == []
    assert out["change_points_total"] == 500 * 389 and out["change_points_tested"] == 3000       # capped, and it says so
    assert 13 + 3000 <= out["points_tested"] <= 13 + 3 * 390 + 3000
    assert seconds < 60, f"the look-ahead test took {seconds:.1f} s on 500 days x 390 minutes"


# =====================================================================================
# 6. The loader
# =====================================================================================
def _write_minute_files(folder, symbol: str, rows: list[tuple[str, float]]) -> None:
    """A synthetic minute cache in the stored layout: <folder>/<SYMBOL>/<YYYY>.csv.gz with columns
    t,o,h,l,c,v,n,vw, where t is the start of the minute in UTC. rows are (UTC time, price)."""
    frame = pd.DataFrame({"t": [t for t, _ in rows], "o": [x for _, x in rows], "h": [x + 0.5 for _, x in rows],
                          "l": [x - 0.5 for _, x in rows], "c": [x + 0.25 for _, x in rows],
                          "v": [int(x * 10) for _, x in rows], "n": 7, "vw": [x + 0.1 for _, x in rows]})
    (folder / symbol).mkdir(parents=True, exist_ok=True)
    for year, part in frame.groupby(frame["t"].str[:4]):
        part.to_csv(folder / symbol / f"{year}.csv.gz", index=False, compression="gzip")


def test_build_minute_panel_from_a_synthetic_cache(tmp_path, monkeypatch):
    """The whole path from stored files to the panel, on made-up files: no real data."""
    _write_minute_files(tmp_path, "AAA", [
        ("2025-12-31T14:30:00Z", 200.0),                         # a winter day (New York is UTC-5): 09:30
        ("2026-01-05T14:30:00Z", 201.0), ("2026-01-05T14:31:00Z", 202.0),       # 09:30, 09:31, then no trade at 09:32,
        ("2026-01-05T14:33:00Z", 203.0), ("2026-01-05T20:59:00Z", 204.0),       # 09:33 and 15:59
        ("2026-01-05T21:00:00Z", 999.0),                         # the 16:00 bar with the closing print: not on the grid
        ("2026-07-02T13:30:00Z", 100.0), ("2026-07-02T19:59:00Z", 101.0),       # a summer day (UTC-4): 09:30 and 15:59
        ("2026-07-02T20:00:00Z", 998.0),                         # 16:00 in summer
        ("2026-11-26T15:00:00Z", 997.0),                         # Thanksgiving: not a session
        ("2026-11-27T14:30:00Z", 110.0), ("2026-11-27T17:59:00Z", 111.0),       # the early close: 09:30 and 12:59
        ("2026-11-27T18:00:00Z", 996.0), ("2026-11-27T18:05:00Z", 995.0),       # 13:00 and after: after hours
    ])
    _write_minute_files(tmp_path, "BBB", [("2026-01-05T14:35:00Z", 50.0), ("2026-01-05T17:00:00Z", 51.0)])     # first trade at 09:35
    monkeypatch.setattr(minute_store, "MINUTE_DIR", tmp_path)

    # the daily store: AAA with a 2-for-1 split taking effect on 2026-07-02 (prices there are split-adjusted,
    # as Yahoo gives them) and two older splits that must not count, VIX, and nothing for BBB
    daily_days = cal.sessions("2025-12-01", "2026-11-27")
    close = 100.0 + 0.1 * np.arange(len(daily_days))
    aaa = pd.DataFrame({"open": close - 0.3, "high": close + 1.0, "low": close - 1.0, "close": close, "adj_close": close,
                        "volume": 1_000_000.0, "dividend": 0.0, "split": 0.0}, index=daily_days)
    aaa.loc[pd.Timestamp("2026-07-02"), "split"] = 2.0
    aaa.loc[pd.Timestamp("2025-12-15"), "split"] = 5.0           # before the panel's first session: not on the panel
    aaa.loc[pd.Timestamp("2025-12-31"), "split"] = 3.0           # on the first session itself: nothing before it to convert
    vix = pd.DataFrame({"open": 20.0, "high": 21.0, "low": 19.0, "close": 15.0 + 0.01 * np.arange(len(daily_days))},
                       index=daily_days)

    def fake_daily(name):
        if name in ("AAA", "VIX"):
            return {"AAA": aaa, "VIX": vix}[name].copy()
        raise sources.DataError(f"{name} is not cached; run `qlab data refresh`")

    monkeypatch.setattr(store, "load", fake_daily)

    p = build_minute_panel(["AAA", "BBB"])
    days = cal.sessions("2025-12-31", "2026-11-27")              # from the first to the last stored day
    assert p.days.equals(days) and p.days.tz is None and p.symbols == ["AAA", "BBB"]
    assert pd.Timestamp("2026-11-26") not in p.days
    D = len(days)
    at = {str(day.date()): k for k, day in enumerate(days)}
    for arr in (p.o, p.h, p.l, p.c, p.vw, p.v):
        assert arr.shape == (D, 390, 2) and arr.dtype == np.float64
    assert p.n_minutes.tolist() == [390] * (D - 1) + [210]       # only the day after Thanksgiving closes early

    aaa_o = p.o[:, :, 0]
    assert aaa_o[at["2025-12-31"], 0] == 200.0
    winter = at["2026-01-05"]
    assert aaa_o[winter, [0, 1, 3, 389]].tolist() == [201.0, 202.0, 203.0, 204.0]
    assert np.isnan(aaa_o[winter, 2]) and p.v[winter, 2, 0] == 0.0 and np.isnan(p.vw[winter, 2, 0])      # the missing minute
    assert (p.h[winter, 1, 0], p.l[winter, 1, 0], p.c[winter, 1, 0], p.vw[winter, 1, 0], p.v[winter, 1, 0]) == (
        202.5, 201.5, 202.25, 202.1, 2020.0)
    summer = at["2026-07-02"]
    assert aaa_o[summer, [0, 389]].tolist() == [100.0, 101.0]    # daylight time: 13:30 UTC is 09:30 in New York
    last = at["2026-11-27"]
    assert aaa_o[last, [0, 209]].tolist() == [110.0, 111.0] and np.isnan(aaa_o[last, 210:]).all()
    assert int(np.isfinite(aaa_o).sum()) == 9                    # 1 + 4 + 2 + 2 bars kept; five dropped
    for arr in (p.o, p.h, p.l, p.c, p.vw):
        assert not (np.nan_to_num(arr) > 900).any()              # no closing print, holiday or after-hours bar
        assert (np.isfinite(arr) == np.isfinite(p.o)).all()
    assert (p.v[np.isnan(p.o)] == 0).all() and (p.v[np.isfinite(p.o)] > 0).all()

    # the late first trade, and the days BBB does not trade at all
    first = p.first_trade_minute()
    assert first[winter].tolist() == [0, 5] and first[summer].tolist() == [0, -1] and (first[:, 1] >= 0).sum() == 1
    assert (p.o[winter, 5, 1], p.o[winter, 150, 1]) == (50.0, 51.0) and int(np.isfinite(p.o[:, :, 1]).sum()) == 2
    assert p.fill_open()[winter, 0, 1] == 50.0 and np.isnan(p.fill_open()[summer, :, 1]).all()
    assert p.last_price()[winter].tolist() == [204.25, 51.25]

    # the split factor counts the splits so far: 1.0 from the panel's first session, 2.0 from the day the
    # 2-for-1 split takes effect; 1.0 where nothing is known
    assert (p.split_factor[:summer, 0] == 1.0).all() and (p.split_factor[summer:, 0] == 2.0).all()
    assert (p.split_factor[:, 1] == 1.0).all() and summer > 100
    # section 2's conversions. A raw price of day a on day b's basis: x split_factor[a] / split_factor[b];
    # a raw volume: x split_factor[b] / split_factor[a]
    a, b = winter, summer
    assert p.c[a, 389, 0] * p.split_factor[a, 0] / p.split_factor[b, 0] == 204.25 / 2      # $204.25 a share is $102.125 after the split
    assert p.v[a, 389, 0] * p.split_factor[b, 0] / p.split_factor[a, 0] == 2040.0 * 2      # 2,040 old shares are 4,080 new ones
    assert p.c[b, 389, 0] * p.split_factor[b, 0] / p.split_factor[a, 0] == 101.25 * 2      # and back the other way
    # overnight and day_return: the daily store's total-return returns, on the minute panel's days
    k = daily_days.get_indexer(days)
    np.testing.assert_allclose(p.overnight[:, 0], (close[k] - 0.3) / close[k - 1] - 1.0, rtol=1e-12)
    np.testing.assert_allclose(p.day_return[:, 0], close[k] / close[k - 1] - 1.0, rtol=1e-12)
    assert np.isnan(p.overnight[:, 1]).all() and np.isnan(p.day_return[:, 1]).all()
    # the raw price halves across the split, the night return does not: yesterday's close on today's scale
    # comes from overnight, as section 2 says
    assert p.o[summer, 0, 0] / (1.0 + p.overnight[summer, 0]) == pytest.approx(100.0 / ((close[k[summer]] - 0.3) / close[k[summer] - 1]))
    assert abs(p.overnight[summer, 0]) < 0.01
    assert list(p.aux) == ["VIX"] and p.aux["VIX"].index.equals(days)
    np.testing.assert_allclose(p.aux["VIX"].to_numpy(), vix["close"].to_numpy()[k], rtol=1e-12)

    # calendar facts known in advance, as 0/1
    from qlab.strategies.incubator import load_fomc_dates, load_macro_dates
    assert list(p.known)[:4] == ["early_close", "fomc", "cpi", "empsit"]          # the four old names, unchanged
    assert list(p.known)[4:] == ["ex_dividend_or_split_" + s for s in p.symbols]   # version 1.5 adds one flag per symbol
    for name, series in p.known.items():
        assert series.index.equals(days), name
        if not name.startswith("ex_dividend_or_split_"):
            assert set(series.unique()) <= {0, 1}, name
        else:                                                                       # 0 or 1, and NaN where nothing is known
            assert set(series.dropna().unique()) <= {0, 1}, name
    assert p.known["early_close"].tolist() == [0] * (D - 1) + [1]
    assert p.known["fomc"].to_numpy().astype(bool).tolist() == days.isin(load_fomc_dates()).tolist()
    assert p.known["cpi"].to_numpy().astype(bool).tolist() == days.isin(load_macro_dates(("CPI",))).tolist()
    assert p.known["empsit"].to_numpy().astype(bool).tolist() == days.isin(load_macro_dates(("EMPSIT",))).tolist()
    assert 6 <= p.known["fomc"].sum() <= 9 and 8 <= p.known["cpi"].sum() <= 12 and 8 <= p.known["empsit"].sum() <= 12

    # a window: sessions from the first to the last stored day inside it
    q = build_minute_panel(["AAA"], start="2026-07-01", end="2026-11-20")
    assert q.days.equals(cal.sessions("2026-07-02", "2026-07-02")) and q.o.shape == (1, 390, 1)
    np.testing.assert_array_equal(q.o[0], p.o[summer, :, :1])
    assert q.split_factor.tolist() == [[1.0]] and q.overnight[0, 0] == p.overnight[summer, 0]      # it starts at 1.0 again
    # nothing stored for a symbol, or nothing in the window, is an error and not an empty panel
    with pytest.raises(FileNotFoundError):
        build_minute_panel(["CCC"])
    with pytest.raises(FileNotFoundError):
        build_minute_panel(["BBB"], start="2027-01-01")
    with pytest.raises(ValueError):
        build_minute_panel(["BBB"], start="2026-03-01", end="2026-03-31")
    # the engine runs on what was built (made-up prices): in at the 201 open, out at the start of minute 4,
    # which has no trade, so at the last trade before it: the 203.25 close of minute 3
    W = np.zeros((D, 390, 2))
    W[winter, 0:4, 0] = 1.0
    res = run_intraday(W, p)
    assert res.daily_gross_excess.iloc[winter] == pytest.approx(203.25 / 201.0 - 1, rel=1e-12) and res.zeroed_weights == 0


SPY_FOLDER = config.CACHE / "minute" / "SPY"
XLE_FOLDER = config.CACHE / "minute" / "XLE"


@pytest.mark.skipif(not (SPY_FOLDER.exists() and any(SPY_FOLDER.glob("*.csv.gz"))),
                    reason="no stored SPY minute bars on this machine")
def test_build_minute_panel_on_stored_spy_bars():
    """Loader bookkeeping on real stored data. Read-only, and no trading rule is computed."""
    stored = minute_store.load("SPY")
    t0 = time.perf_counter()
    p = build_minute_panel(["SPY"])
    seconds = time.perf_counter() - t0
    print(f"\nbuild_minute_panel(['SPY']): {len(p.days)} sessions in {seconds:.2f} s")
    assert seconds < 60

    local = stored.index.tz_localize(None)
    first, last = local.min().normalize(), local.max().normalize()
    assert p.days.equals(cal.sessions(first, last)) and p.days.tz is None and p.symbols == ["SPY"]
    D = len(p.days)
    for arr in (p.o, p.h, p.l, p.c, p.vw, p.v):
        assert arr.shape == (D, 390, 1) and arr.dtype == np.float64
    assert p.n_minutes.shape == (D,) and set(np.unique(p.n_minutes).tolist()) <= {390, 210}
    assert p.overnight.shape == p.day_return.shape == p.split_factor.shape == (D, 1)
    assert list(p.aux) == ["VIX"] and p.aux["VIX"].index.equals(p.days)

    early = np.array([cal.is_early_close(day) for day in p.days])
    assert (p.n_minutes[early] == 210).all() and (p.n_minutes[~early] == 390).all()
    traded = np.isfinite(p.o[:, :, 0])
    per_day = traded.sum(axis=1)
    assert (per_day <= p.n_minutes).all()
    assert np.median(per_day[~early]) == 390                     # a normal day has 390 minutes with prices
    black_friday = pd.Timestamp("2026-11-27")
    if black_friday in p.days:
        d = p.days.get_loc(black_friday)
        assert p.n_minutes[d] == 210 and per_day[d] == 210       # 09:30 to 12:59
        assert np.isnan(p.o[d, 210:, 0]).all() and (p.v[d, 210:, 0] == 0).all()
        assert p.n_minutes[d - 1] == 390 and per_day[d - 1] == 390 and not early[d - 1]

    # the five price fields are present together, volume is zero exactly where there is no bar
    for arr in (p.h, p.l, p.c, p.vw):
        assert (np.isfinite(arr[:, :, 0]) == traded).all()
    assert (p.v[:, :, 0][~traded] == 0).all() and (p.v[:, :, 0][traded] > 0).all()
    assert (p.l[:, :, 0][traded] <= p.o[:, :, 0][traded]).all() and (p.o[:, :, 0][traded] <= p.h[:, :, 0][traded]).all()
    assert (p.l[:, :, 0][traded] <= p.vw[:, :, 0][traded] + 1e-6).all() and (p.vw[:, :, 0][traded] <= p.h[:, :, 0][traded] + 1e-6).all()

    # every stored bar inside a session's hours is on the grid, in its own slot, and nothing else is
    minute_of_day = local.hour * 60 + local.minute - 570
    d_of_bar = p.days.get_indexer(local.normalize())
    keep = (d_of_bar >= 0) & (minute_of_day >= 0) & (minute_of_day < p.n_minutes[np.maximum(d_of_bar, 0)])
    assert int(keep.sum()) == int(traded.sum())
    for name in ("o", "h", "l", "c", "vw", "v"):
        np.testing.assert_array_equal(getattr(p, name)[d_of_bar[keep], minute_of_day[keep], 0],
                                      stored[name].to_numpy(dtype=float)[keep])
    assert int((~keep).sum()) >= D - 5                           # the 16:00 closing prints were left out

    # the helpers agree with the bars wherever a bar exists
    px, fill, last_px = p.px(), p.fill_open(), p.last_price()
    np.testing.assert_array_equal(fill[:, :, 0][traded], p.o[:, :, 0][traded])
    np.testing.assert_array_equal(px[:, :, 0][traded], p.c[:, :, 0][traded])
    inside = np.arange(390)[None, :] < p.n_minutes[:, None]
    assert np.isfinite(px[:, :, 0][inside & (np.cumsum(traded, axis=1) > 0)]).all()
    assert np.isnan(px[:, :, 0][~inside]).all() and np.isnan(fill[:, :, 0][~inside]).all()
    assert np.isfinite(fill[:, :, 0][inside]).all() and np.isfinite(last_px).all()       # SPY trades every session
    rows = np.arange(D)
    np.testing.assert_array_equal(last_px[:, 0], px[rows, p.n_minutes - 1, 0])
    first_minute = p.first_trade_minute()
    assert first_minute.shape == (D, 1) and (first_minute >= 0).all() and np.median(first_minute) == 0

    # overnight and day_return are the daily store's total-return returns for the same sessions; SPY never split
    from qlab.data.panel import build_panel
    daily = build_panel(["SPY"])
    # version 1.4: the daily panel's definition, computed from open, close and dividend directly; it agrees
    # with the ratio of rounded adjusted closes to about one part in a million
    from qlab.data import store
    from qlab.intraday.panel import exact_daily_returns
    night, whole = exact_daily_returns(store.load("SPY"))
    np.testing.assert_array_equal(p.overnight[:, 0], night.reindex(p.days).to_numpy())
    np.testing.assert_array_equal(p.day_return[:, 0], whole.reindex(p.days).to_numpy())
    np.testing.assert_allclose(p.overnight[:, 0], daily.r_night()["SPY"].reindex(p.days).to_numpy(), rtol=0, atol=2e-6)
    np.testing.assert_allclose(p.day_return[:, 0], daily.r_cc()["SPY"].reindex(p.days).to_numpy(), rtol=0, atol=2e-6)
    assert np.isnan(p.overnight[:, 0]).tolist() == np.isnan(daily.r_night()["SPY"].reindex(p.days).to_numpy()).tolist()
    assert np.isfinite(p.overnight[:, 0]).mean() > 0.99 and np.isfinite(p.day_return[:, 0]).mean() > 0.99
    assert (p.split_factor == 1.0).all()

    # calendar facts: 0/1, the early closes match the session lengths, and the counts are those of a real calendar
    assert list(p.known)[:4] == ["early_close", "fomc", "cpi", "empsit"]          # the four old names, unchanged
    assert list(p.known)[4:] == ["ex_dividend_or_split_" + s for s in p.symbols]   # version 1.5 adds one flag per symbol
    for series in p.known.values():
        assert series.index.equals(p.days) and set(series.unique()) <= {0, 1}
    assert (p.known["early_close"].to_numpy() == early).all()
    years = (p.days[-1] - p.days[0]).days / 365.25
    assert 7.5 * years < p.known["fomc"].sum() < 8.5 * years and 11 * years < p.known["cpi"].sum() < 12.5 * years
    assert 11 * years < p.known["empsit"].sum() < 12.5 * years

    # a window is the same panel, cut
    q = build_minute_panel(["SPY"], start="2024-01-01", end="2024-03-28")
    assert q.days.equals(cal.sessions("2024-01-02", "2024-03-28"))
    lo = p.days.get_loc(q.days[0])
    for name in ("c", "vw", "overnight", "day_return", "split_factor"):
        np.testing.assert_array_equal(getattr(q, name), getattr(p, name)[lo:lo + len(q.days)])
    assert q.known["fomc"].equals(p.known["fomc"].iloc[lo:lo + len(q.days)])


@pytest.mark.skipif(not (XLE_FOLDER.exists() and any(XLE_FOLDER.glob("2025*")) and any(XLE_FOLDER.glob("2026*"))),
                    reason="no stored XLE minute bars for 2025 and 2026 on this machine")
def test_split_factor_on_a_stored_fund_that_split():
    """XLE split 2-for-1 on 2025-12-05 in the daily file. Loader bookkeeping only: the factor counts the
    splits so far, so it is 1.0 for every day before the split and 2.0 from the split day."""
    split = store.load("XLE")["split"]
    split = split[(split > 0) & (split.index >= "2025-11-01") & (split.index <= "2025-12-31")]
    if len(split) != 1:
        pytest.skip("the daily file no longer shows exactly one XLE split in late 2025")
    p = build_minute_panel(["XLE"], start="2025-11-03", end="2026-01-30")
    on = p.days.get_loc(split.index[0])
    ratio = float(split.iloc[0])
    assert (p.split_factor[:on, 0] == 1.0).all() and (p.split_factor[on:, 0] == ratio).all() and 0 < on < len(p.days) - 1
    # the raw first price falls by about the split ratio on the split day, and the night return does not show it
    first_price = p.o[on, p.first_trade_minute()[on, 0], 0]
    close_before = p.px()[on - 1, p.n_minutes[on - 1] - 1, 0]
    assert first_price / close_before - 1.0 == pytest.approx(1.0 / ratio - 1.0, abs=0.05) and abs(p.overnight[on, 0]) < 0.05
    # section 2's conversion puts the two on one basis: the day before's close times split_factor[a] / split_factor[b]
    on_new_basis = close_before * p.split_factor[on - 1, 0] / p.split_factor[on, 0]
    assert first_price / on_new_basis - 1.0 == pytest.approx(p.overnight[on, 0], abs=0.01)
    # a window that starts after the split starts at 1.0 again
    assert (build_minute_panel(["XLE"], start="2026-01-05", end="2026-01-30").split_factor == 1.0).all()


def test_exact_daily_returns_use_open_close_and_dividend_directly():
    """Version 1.4: overnight and day_return from the daily file's prices, with the dividend
    taken off the previous close on an ex-dividend day, and NaN across a missing session."""
    from qlab.intraday.panel import exact_daily_returns
    days = pd.DatetimeIndex(["2024-03-04", "2024-03-05", "2024-03-06", "2024-03-07", "2024-03-08"])
    frame = pd.DataFrame({"open": [100.0, 101.0, 99.5, 103.0, 104.0], "close": [100.5, 100.0, 102.0, 103.5, 104.5],
                          "dividend": [0.0, 0.0, 0.5, np.nan, 0.0]}, index=days).drop(days[3])
    night, whole = exact_daily_returns(frame)
    assert list(night.index) == list(days)                              # the missing session is put back, as NaN
    assert night.iloc[1] == 101.0 / 100.5 - 1.0 and whole.iloc[1] == 100.0 / 100.5 - 1.0
    assert night.iloc[2] == 99.5 / (100.0 - 0.5) - 1.0 and whole.iloc[2] == 102.0 / (100.0 - 0.5) - 1.0
    assert np.isnan(night.iloc[0]) and np.isnan(night.iloc[3]) and np.isnan(night.iloc[4])   # nothing across a gap
    # with no dividend, today's open over (1 + night) gives yesterday's close back
    assert abs(101.0 / (1.0 + night.iloc[1]) - 100.5) < 1e-12
