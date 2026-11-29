"""Truth tests for the intraday conventions (research/CONVENTIONS-INTRADAY.md, version 1.2).

Written from that page alone, without reading the engine, so that the tests and the
code are two independent readings of the same text. Every expected number is worked
out by hand from the prices written in the test. The panels are tiny and made up:
sessions of 2 to 40 minutes unless a test needs the real 390 or 210. Synthetic prices
prove the software, never the market. Everything here is paper trading.
"""
from __future__ import annotations

import gzip
import math

import numpy as np
import pandas as pd
import pytest

from qlab import cal
from qlab.backtest import stats
from qlab.intraday import leak, metrics, twins
from qlab.intraday.base import IntradayStrategy
from qlab.intraday.costs import IntradayCostModel
from qlab.intraday.engine import run_intraday
from qlab.intraday.panel import MinutePanel

SLOTS = 390          # minute slots in every panel array (section 2)
NAN = float("nan")
BP = 1e-4            # one basis point
# Cost per side without a measured table (section 5): max(0.15 bp floor, half a cent over the open of the
# day's first bar) + 0.35 bp, the same in every minute of the day.
S100 = 0.85 * BP     # first price $100: half a cent is 0.50 bp, so 0.50 + 0.35
S50 = 1.35 * BP      # first price $50:  half a cent is 1.00 bp, so 1.00 + 0.35


# ---------------------------------------------------------------- helpers for hand-made panels
def _sessions(n: int) -> pd.DatetimeIndex:
    """The first n NYSE sessions from Monday 2024-03-04 (19 full sessions, no early close)."""
    days = cal.sessions("2024-03-04", "2024-03-28")[:n]
    assert len(days) == n
    return days


def _panel(days, bars, n_minutes, volume=1000.0, vw=False, **fields) -> MinutePanel:
    """A hand-made panel.

    bars is {symbol: [session 0, session 1, ...]}; a session is a list with one entry per
    minute from minute 0:
        None            no trade in that minute (prices NaN, volume 0)
        p               trades at p only (o = h = l = c = p)
        (o, c)          a bar that opens at o and closes at c
        (o, h, l, c)    a full bar
    Minutes after the end of the list, and every slot at or beyond n_minutes[d], have no trade.
    vw=True gives every bar a volume-weighted price halfway between its open and its close. Other
    keyword arguments (overnight, day_return, split_factor, aux, known) go to the panel as they are;
    whatever is not given is left to the constructor's defaults.
    """
    symbols = list(bars)
    D, N = len(days), len(symbols)
    o = np.full((D, SLOTS, N), np.nan)
    h, l, c = o.copy(), o.copy(), o.copy()
    v = np.zeros((D, SLOTS, N))
    for i, sym in enumerate(symbols):
        assert len(bars[sym]) == D, "one list of bars per session"
        for d, day in enumerate(bars[sym]):
            assert len(day) <= n_minutes[d], "a bar beyond the session's last minute"
            for m, bar in enumerate(day):
                if bar is None:
                    continue
                if isinstance(bar, tuple) and len(bar) == 4:
                    o[d, m, i], h[d, m, i], l[d, m, i], c[d, m, i] = bar
                elif isinstance(bar, tuple):
                    o[d, m, i], c[d, m, i] = bar
                    h[d, m, i], l[d, m, i] = max(bar), min(bar)
                else:
                    o[d, m, i] = h[d, m, i] = l[d, m, i] = c[d, m, i] = bar
                v[d, m, i] = volume
    extra = {name: value for name, value in fields.items() if value is not None}
    if vw:
        extra["vw"] = (o + c) / 2.0
    return MinutePanel(days, symbols, o, h, l, c, v, np.asarray(n_minutes, dtype=int), **extra)


def _single(day_bars, symbol="AAA") -> MinutePanel:
    """One symbol; each session is exactly as long as its list of bars."""
    return _panel(_sessions(len(day_bars)), {symbol: day_bars}, [len(b) for b in day_bars])


def _weights(panel, rows) -> np.ndarray:
    """rows is {symbol: [weights of session 0 from minute 0, weights of session 1, ...]}; zero elsewhere."""
    symbols = list(panel.symbols)
    W = np.zeros((len(panel.days), SLOTS, len(symbols)))
    for sym, per_day in rows.items():
        for d, ws in enumerate(per_day):
            W[d, :len(ws), symbols.index(sym)] = ws
    return W


def _free() -> IntradayCostModel:
    """A cost model that charges nothing, to look at fills and returns on their own."""
    return IntradayCostModel(tick=0.0, extra_bps=0.0, floor_bps=0.0)


def _close(actual, expected, tol=1e-12):
    a, b = np.asarray(actual, dtype=float), np.asarray(expected, dtype=float)
    assert a.shape == b.shape, (a.shape, b.shape)
    np.testing.assert_allclose(a, b, rtol=0.0, atol=tol)


def _trades(res) -> pd.DataFrame:
    """The trade table in a fixed order (the page does not promise one)."""
    t = res.trades.copy()
    t["day"] = pd.to_datetime(t["day"])
    return t.sort_values(["day", "symbol", "entry_minute"]).reset_index(drop=True)


# ---------------------------------------------------------------- section 2: the panel helpers
def _three_day_panel(**fields) -> MinutePanel:
    """Two symbols over sessions of 5, 4 and 5 minutes, with every kind of gap."""
    days = cal.sessions("2024-03-04", "2024-03-06")
    bars = {
        "AAA": [[(100, 101), (101.5, 102), None, (104, 103), (105, 106)],   # a missing middle minute
                [None, None, None, None],                                    # never trades that day
                [None, None, (20, 21), (22, 21.5), (21, 23)]],               # the first trade comes in minute 2
        "BBB": [[(50, 50.5), (51, 50.8), None, None, None],                  # trades, then nothing to the end
                [None, None, None, (30, 31)],                                # only the last minute trades
                [None, (10, 11), None, (12, 13), None]],                     # gaps at the start, middle and end
    }
    return _panel(days, bars, [5, 4, 5], **fields)


def _three_day_panel_with_every_field() -> MinutePanel:
    days = cal.sessions("2024-03-04", "2024-03-06")
    return _three_day_panel(
        vw=True,
        overnight=np.array([[0.010, -0.020], [0.000, 0.003], [NAN, 0.004]]),
        day_return=np.array([[0.020, -0.010], [0.010, 0.000], [-0.030, 0.005]]),
        split_factor=np.array([[1.0, 1.0], [1.0, 1.0], [2.0, 1.0]]),         # AAA splits 2-for-1 on the third day
        aux={"VIX": pd.Series([15.0, 16.0, 17.0], index=days)},
        known={"fomc": pd.Series([0.0, 1.0, 0.0], index=days)})


def test_px_is_the_last_trade_so_far_today_and_stops_at_the_days_edges():
    px = _three_day_panel().px()
    assert px.shape == (3, SLOTS, 2)
    np.testing.assert_array_equal(px[0, :5, 0], [101, 102, 102, 103, 106])       # minute 2 carries 102 forward
    np.testing.assert_array_equal(px[1, :5, 0], [NAN] * 5)                       # no trade: not yesterday's 106
    np.testing.assert_array_equal(px[2, :5, 0], [NAN, NAN, 21, 21.5, 23])        # nothing before the first trade
    np.testing.assert_array_equal(px[0, :5, 1], [50.5, 50.8, 50.8, 50.8, 50.8])
    np.testing.assert_array_equal(px[1, :5, 1], [NAN, NAN, NAN, 31, NAN])        # slot 4 is beyond a 4-minute day
    np.testing.assert_array_equal(px[2, :5, 1], [NAN, 11, 11, 13, 13])
    for d, n in enumerate([5, 4, 5]):
        assert np.isnan(px[d, n:, :]).all(), "the last price must not be carried past the session's last minute"


def test_fill_open_is_this_minutes_open_else_the_last_trade_else_the_first_later_open():
    F = _three_day_panel().fill_open()
    assert F.shape == (3, SLOTS, 2)
    np.testing.assert_array_equal(F[0, :5, 0], [100, 101.5, 102, 104, 105])      # minute 2: last trade, 102
    np.testing.assert_array_equal(F[1, :5, 0], [NAN] * 5)                        # never trades: not tomorrow's 20
    np.testing.assert_array_equal(F[2, :5, 0], [20, 20, 20, 22, 21])             # early orders wait for the 20 open
    np.testing.assert_array_equal(F[0, :5, 1], [50, 51, 50.8, 50.8, 50.8])
    np.testing.assert_array_equal(F[1, :5, 1], [30, 30, 30, 30, NAN])            # all wait for the one bar's open
    np.testing.assert_array_equal(F[2, :5, 1], [10, 10, 11, 12, 13])             # wait, open, last, open, last
    for d, n in enumerate([5, 4, 5]):
        assert np.isnan(F[d, n:, :]).all(), "no fill price beyond the session's last minute"


def test_last_price_is_px_at_each_sessions_own_last_minute():
    L = _three_day_panel().last_price()
    assert L.shape == (3, 2)
    np.testing.assert_array_equal(L, [[106, 50.8], [NAN, 31], [23, 13]])


def test_first_trade_minute_is_the_days_first_bar_or_minus_one():
    first = np.asarray(_three_day_panel().first_trade_minute())
    assert first.shape == (3, 2) and np.issubdtype(first.dtype, np.integer)
    np.testing.assert_array_equal(first, [[0, 0], [-1, 3], [2, 1]])              # AAA has no trade on the second day


def test_helpers_fill_nothing_into_the_observed_fields_and_missing_extras_get_their_defaults():
    p = _three_day_panel()
    p.px(), p.fill_open(), p.last_price(), p.first_trade_minute()
    assert np.isnan(p.o[0, 2, 0]) and np.isnan(p.h[0, 2, 0]) and np.isnan(p.l[0, 2, 0]) and np.isnan(p.c[0, 2, 0])
    assert p.v[0, 2, 0] == 0.0 and p.c[0, 1, 0] == 102.0 and p.c[0, 3, 0] == 103.0
    assert np.isnan(p.c[2, :2, 0]).all() and np.isnan(p.o[1, :, 0]).all()
    assert list(p.symbols) == ["AAA", "BBB"] and list(p.n_minutes) == [5, 4, 5] and len(p.days) == 3
    assert p.vw.shape == (3, SLOTS, 2) and np.isnan(p.vw).all()                  # missing vw: all NaN
    assert p.overnight.shape == (3, 2) and np.isnan(p.overnight).all()           # missing overnight: all NaN
    assert p.day_return.shape == (3, 2) and np.isnan(p.day_return).all()         # missing day_return: all NaN
    assert p.split_factor.shape == (3, 2) and (p.split_factor == 1.0).all()      # no split known: all ones
    assert p.aux == {} and p.known == {}                                         # missing aux and known: empty


def test_the_panel_keeps_the_fields_it_is_given():
    p = _three_day_panel_with_every_field()
    assert p.vw[0, 0, 0] == 100.5 and p.vw[0, 3, 0] == 103.5 and np.isnan(p.vw[0, 2, 0])     # halfway open to close
    np.testing.assert_array_equal(p.overnight, [[0.010, -0.020], [0.000, 0.003], [NAN, 0.004]])
    np.testing.assert_array_equal(p.day_return, [[0.020, -0.010], [0.010, 0.000], [-0.030, 0.005]])
    np.testing.assert_array_equal(p.split_factor, [[1.0, 1.0], [1.0, 1.0], [2.0, 1.0]])
    assert list(p.aux["VIX"]) == [15.0, 16.0, 17.0] and list(p.known["fomc"]) == [0.0, 1.0, 0.0]
    assert list(p.known["fomc"].index) == list(p.days)


def test_split_factor_puts_prices_and_volumes_of_two_days_on_one_share_basis():
    # A 2-for-1 split takes effect on the second day: 100 a share becomes 50, and each old share is two.
    p = _panel(_sessions(2), {"AAA": [[100.0, 100.0], [50.5, 50.5]]}, [2, 2], split_factor=np.array([[1.0], [2.0]]))
    p.v[0, :2, 0], p.v[1, :2, 0] = 1000.0, 2100.0
    factor = p.split_factor                                  # splits so far: 1.0 before the split, 2.0 from it on
    # a raw volume of day a on day b's share basis: multiply by factor[b] / factor[a]
    assert p.v[0, 0, 0] * factor[1, 0] / factor[0, 0] == 2000.0      # so today's 2,100 shares are 5% more, not 110% more
    assert p.v[1, 0, 0] * factor[0, 0] / factor[1, 0] == 1050.0      # the same comparison in yesterday's shares
    # a raw price of day a on day b's share basis: multiply by factor[a] / factor[b]
    assert p.c[0, 1, 0] * factor[0, 0] / factor[1, 0] == 50.0        # so today's 50.5 is 1% up, not 49.5% down
    assert p.c[1, 0, 0] * factor[1, 0] / factor[0, 0] == 101.0
    # the factor goes through copies and slices untouched
    np.testing.assert_array_equal(p.copy().split_factor, [[1.0], [2.0]])
    np.testing.assert_array_equal(p.slice_days(1, 2).split_factor, [[2.0]])


def test_for_rules_shows_the_same_data_but_refuses_the_engines_two_helpers():
    p = _three_day_panel_with_every_field()
    view = p.for_rules()
    with pytest.raises(RuntimeError):
        view.fill_open()
    with pytest.raises(RuntimeError):
        view.last_price()
    assert list(view.days) == list(p.days) and list(view.symbols) == ["AAA", "BBB"]
    assert list(view.n_minutes) == [5, 4, 5]
    for name in ("o", "h", "l", "c", "vw", "v", "overnight", "day_return", "split_factor"):
        np.testing.assert_array_equal(getattr(view, name), getattr(p, name))
    assert list(view.aux["VIX"]) == [15.0, 16.0, 17.0] and list(view.known["fomc"]) == [0.0, 1.0, 0.0]
    np.testing.assert_array_equal(view.px(), p.px())         # what a rule may read still works on the view
    # ... and the engine's own panel still has its helpers
    np.testing.assert_array_equal(p.fill_open()[0, :5, 0], [100, 101.5, 102, 104, 105])
    np.testing.assert_array_equal(p.last_price(), [[106, 50.8], [NAN, 31], [23, 13]])


def test_copy_is_independent_of_the_panel_it_was_made_from():
    days = cal.sessions("2024-03-04", "2024-03-06")
    p = _three_day_panel_with_every_field()
    q = p.copy()
    q.o[0, 0, 0] = q.c[0, 0, 0] = q.vw[0, 0, 0] = 999.0                          # spoil the copy ...
    q.v[0, 0, 0] = 7.0
    q.overnight[0, 0] = q.day_return[0, 0] = 0.5
    q.split_factor[2, 0] = 9.0
    q.aux["VIX"] = q.aux["VIX"] * 2.0
    q.aux["NEW"] = pd.Series([1.0, 2.0, 3.0], index=days)
    q.known["fomc"] = q.known["fomc"] * 0.0
    q.known["NEW"] = pd.Series([1.0, 1.0, 1.0], index=days)
    assert p.o[0, 0, 0] == 100.0 and p.c[0, 0, 0] == 101.0 and p.vw[0, 0, 0] == 100.5     # ... the original is intact
    assert p.v[0, 0, 0] == 1000.0
    assert p.overnight[0, 0] == 0.010 and p.day_return[0, 0] == 0.020 and p.split_factor[2, 0] == 2.0
    assert list(p.aux) == ["VIX"] and list(p.aux["VIX"]) == [15.0, 16.0, 17.0]
    assert list(p.known) == ["fomc"] and list(p.known["fomc"]) == [0.0, 1.0, 0.0]


def test_slice_days_and_truncate_days_cut_every_field():
    p = _three_day_panel_with_every_field()
    days = p.days
    s = p.slice_days(1, 3)                                                       # sessions 1 and 2 (not 3)
    assert list(s.days) == list(days[1:3]) and list(s.symbols) == ["AAA", "BBB"]
    assert list(s.n_minutes) == [4, 5]
    for name in ("o", "h", "l", "c", "vw", "v"):
        assert getattr(s, name).shape == (2, SLOTS, 2)
        np.testing.assert_array_equal(getattr(s, name), getattr(p, name)[1:3])
    np.testing.assert_array_equal(s.overnight, [[0.000, 0.003], [NAN, 0.004]])
    np.testing.assert_array_equal(s.day_return, [[0.010, 0.000], [-0.030, 0.005]])
    np.testing.assert_array_equal(s.split_factor, [[1.0, 1.0], [2.0, 1.0]])
    assert list(s.aux["VIX"]) == [16.0, 17.0] and list(s.aux["VIX"].index) == list(days[1:3])
    assert list(s.known["fomc"]) == [1.0, 0.0] and list(s.known["fomc"].index) == list(days[1:3])
    np.testing.assert_array_equal(s.px(), p.px()[1:3])
    np.testing.assert_array_equal(s.fill_open(), p.fill_open()[1:3])
    np.testing.assert_array_equal(s.last_price(), [[NAN, 31], [23, 13]])
    np.testing.assert_array_equal(s.first_trade_minute(), [[-1, 3], [2, 1]])

    one = p.slice_days(1, 2)                                                     # a single session
    assert list(one.days) == [days[1]] and list(one.n_minutes) == [4] and one.c.shape == (1, SLOTS, 2)

    t = p.truncate_days(2)                                                       # the first two sessions
    assert list(t.days) == list(days[:2]) and list(t.n_minutes) == [5, 4]
    assert t.o.shape == t.h.shape == t.l.shape == t.c.shape == t.vw.shape == t.v.shape == (2, SLOTS, 2)
    np.testing.assert_array_equal(t.overnight, [[0.010, -0.020], [0.000, 0.003]])
    np.testing.assert_array_equal(t.day_return, [[0.020, -0.010], [0.010, 0.000]])
    np.testing.assert_array_equal(t.split_factor, [[1.0, 1.0], [1.0, 1.0]])
    assert list(t.aux["VIX"]) == [15.0, 16.0] and list(t.aux["VIX"].index) == list(days[:2])
    assert list(t.known["fomc"]) == [0.0, 1.0] and list(t.known["fomc"].index) == list(days[:2])
    np.testing.assert_array_equal(t.px(), p.px()[:2])
    np.testing.assert_array_equal(t.fill_open(), p.fill_open()[:2])
    np.testing.assert_array_equal(t.last_price(), p.last_price()[:2])
    assert len(p.days) == 3 and p.o.shape == (3, SLOTS, 2)                       # the original keeps all three


# ---------------------------------------------------------------- section 4: fills, returns, the closing sale
def test_bought_in_minute_1_and_held_to_the_end_earns_the_last_price_over_the_fill():
    # minute:        0        1            2            3          4
    p = _single([[100, (100.5, 101), (101.5, 102), (102.5, 103), (104, 106)]])
    W = _weights(p, {"AAA": [[0, 1, 1, 1, 1]]})
    free = run_intraday(W, p, _free())
    _close(free.daily_gross_excess, [106 / 100.5 - 1])       # in at the 100.5 open, out at the last trade, 106
    _close(free.daily_excess, [106 / 100.5 - 1])             # nothing charged, so net equals gross
    res = run_intraday(W, p)                                 # default costs; the day's first price is 100
    net = (101.5 / 100.5 - S100) * (102.5 / 101.5) * (104 / 102.5) * (106 / 104 - S100) - 1
    _close(res.daily_excess, [net])                          # entry cost in minute 1, sale cost in minute 4
    _close(res.daily_gross_excess, [106 / 100.5 - 1])
    _close(res.daily_cost, [2 * S100])
    _close(res.turnover, [2.0])                              # bought 100% once, sold 100% at the close
    _close(res.exposure, [4 / 5])                            # invested for 4 of the day's 5 minutes
    assert res.zeroed_weights == 0


def test_bought_and_sold_inside_the_day_earns_the_exit_fill_over_the_entry_fill():
    # minute:        0        1            2            3            4           5
    p = _single([[100, (100.5, 101), (101.5, 102), (102.5, 103), (104, 103), (102, 101)]])
    W = _weights(p, {"AAA": [[0, 0, 1, 1, 0, 0]]})           # in at the open of minute 2, out at the open of minute 4
    free = run_intraday(W, p, _free())
    _close(free.daily_excess, [104 / 101.5 - 1])             # the fall to 101 after the exit does not matter
    res = run_intraday(W, p)
    net = (102.5 / 101.5 - S100) * (104 / 102.5) * (1 - S100) - 1    # entry cost in minute 2, exit cost in minute 4
    _close(res.daily_excess, [net])
    _close(res.daily_gross_excess, [104 / 101.5 - 1])
    _close(res.daily_cost, [2 * S100])
    _close(res.turnover, [2.0])
    _close(res.exposure, [2 / 6])
    t = _trades(res)
    assert len(t) == 1
    assert (int(t.entry_minute[0]), int(t.exit_minute[0]), int(t.minutes[0])) == (2, 3, 2)
    _close(t["gross"], [104 / 101.5 - 1])
    _close(t["ret"], [104 / 101.5 - 1 - 2 * S100])


def test_an_order_in_a_minute_with_no_trade_fills_at_the_last_trade():
    # minute:          0            1         2        3           4
    p = _single([[(100, 101), (101.5, 102), None, (104, 103), (105, 106)]])
    # bought at the start of minute 2 (no trade there, the last trade was 102), sold at the open of minute 4
    res = run_intraday(_weights(p, {"AAA": [[0, 0, 1, 1, 0]]}), p, _free())
    _close(res.daily_excess, [105 / 102 - 1])
    # held from minute 1 through the gap to the close: in at 101.5, out at the last trade, 106
    res = run_intraday(_weights(p, {"AAA": [[0, 1, 1, 1, 1]]}), p, _free())
    _close(res.daily_excess, [106 / 101.5 - 1])
    # held for minute 0 only: in at the first open (100), out at the open of minute 1 (101.5)
    res = run_intraday(_weights(p, {"AAA": [[1, 0, 0, 0, 0]]}), p, _free())
    _close(res.daily_excess, [101.5 / 100 - 1])
    assert res.zeroed_weights == 0


def test_an_order_sent_before_the_days_first_trade_waits_for_the_first_open():
    p = _single([[None, None, (20, 21), (22, 21.5), (21, 23)]])      # no trade in minutes 0 and 1
    res = run_intraday(_weights(p, {"AAA": [[1, 1, 1, 1, 1]]}), p, _free())
    _close(res.daily_excess, [23 / 20 - 1])                  # filled at the 20 open (not the 21 close), sold at 23
    assert res.zeroed_weights == 0                           # a waiting order is not a missing price
    res = run_intraday(_weights(p, {"AAA": [[1, 1, 1, 0, 0]]}), p, _free())
    _close(res.daily_excess, [22 / 20 - 1])                  # out at the open of minute 3

    # trades early, then nothing: bought at the 51 open, sold at the close at the last trade, 50.8
    p = _single([[(50, 50.5), (51, 50.8), None, None, None]])
    res = run_intraday(_weights(p, {"AAA": [[0, 1, 1, 1, 1]]}), p, _free())
    _close(res.daily_excess, [50.8 / 51 - 1])
    # bought in a quiet minute after the last trade: in at 50.8, out at 50.8
    res = run_intraday(_weights(p, {"AAA": [[0, 0, 0, 1, 1]]}), p, _free())
    _close(res.daily_excess, [0.0])

    # the only bar of the day is the last minute: the order waits for its open (30) and is sold at its close (31)
    p = _single([[None, None, None, (30, 31)]])
    res = run_intraday(_weights(p, {"AAA": [[1, 1, 1, 1]]}), p, _free())
    _close(res.daily_excess, [31 / 30 - 1])


def test_a_quiet_last_minute_is_still_held_and_sold_at_the_last_trade():
    p = _single([[50, (51, 50.8), None, None, None]])        # the day's last trade is in minute 1
    res = run_intraday(_weights(p, {"AAA": [[0, 1, 1, 1, 1]]}), p)
    # in at the 51 open; nothing trades after that, so every later fill and the closing sale are at 50.8
    _close(res.daily_excess, [(50.8 / 51 - S50) * (1 - S50) - 1])
    _close(res.daily_cost, [2 * S50])
    _close(res.turnover, [2.0])
    _close(res.exposure, [4 / 5])
    assert res.zeroed_weights == 0                           # a quiet minute is not a missing price
    t = _trades(res)
    assert (int(t.entry_minute[0]), int(t.exit_minute[0]), int(t.minutes[0])) == (1, 4, 4)
    _close(t["gross"], [50.8 / 51 - 1])


def test_two_symbols_with_different_weights_by_hand():
    days = _sessions(1)
    bars = {"AAA": [[100, (100, 101), (102, 101.5), (101, 103)]],    # fills 100, 100, 102, 101; last trade 103
            "BBB": [[50, (50, 50.5), (49, 49.5), (50, 49)]]}         # fills 50, 50, 49, 50;   last trade 49
    p = _panel(days, bars, [4])
    W = _weights(p, {"AAA": [[0, 0.6, 0.6, 0.6]], "BBB": [[0, 0.3, 0.3, 0]]})
    g1 = 0.6 * (102 / 100 - 1) + 0.3 * (49 / 50 - 1)         # +2% and -2%:        0.012 - 0.006
    g2 = 0.6 * (101 / 102 - 1) + 0.3 * (50 / 49 - 1)
    g3 = 0.6 * (103 / 101 - 1)                               # BBB was sold at the start of minute 3
    c1 = 0.6 * S100 + 0.3 * S50                              # both bought in minute 1
    c3 = 0.3 * S50 + 0.6 * S100                              # BBB sold, and AAA's closing sale, in minute 3
    res = run_intraday(W, p)
    _close(res.daily_gross_excess, [(1 + g1) * (1 + g2) * (1 + g3) - 1])
    _close(res.daily_excess, [(1 + g1 - c1) * (1 + g2) * (1 + g3 - c3) - 1])
    _close(res.daily_cost, [0.000183])                       # 2 x (0.6 x 0.85 bp + 0.3 x 1.35 bp)
    _close(res.turnover, [1.8])                              # 0.6 + 0.3 in, 0.3 + 0.6 out
    _close(res.exposure, [(0 + 0.9 + 0.9 + 0.6) / 4])
    t = _trades(res)
    assert list(t["symbol"]) == ["AAA", "BBB"]
    assert list(t["entry_minute"]) == [1, 1] and list(t["exit_minute"]) == [3, 2] and list(t["minutes"]) == [3, 2]
    _close(t["weight"], [0.6, 0.3])
    _close(t["gross"], [103 / 100 - 1, 50 / 50 - 1])         # each symbol's own return over its run
    _close(t["ret"], [0.03 - 2 * S100, 0.0 - 2 * S50])


def test_switching_from_one_symbol_to_another_pays_for_both_trades():
    days = _sessions(1)
    bars = {"AAA": [[100, 102, 102]],                        # fills 100, 102, 102
            "BBB": [[50, 50, (50, 51)]]}                     # fills 50, 50, 50; last trade 51
    p = _panel(days, bars, [3])
    W = _weights(p, {"AAA": [[1, 0, 0]], "BBB": [[0, 1, 1]]})
    res = run_intraday(W, p)
    # minute 0: buy AAA, +2%. minute 1: sell AAA and buy BBB, flat. minute 2: BBB +2%, then the closing sale.
    net = (1.02 - S100) * (1 - S100 - S50) * (1.02 - S50) - 1
    _close(res.daily_excess, [net])
    _close(res.daily_cost, [2 * S100 + 2 * S50])
    _close(res.turnover, [4.0])
    _close(res.exposure, [1.0])


def test_a_weight_is_held_constant_and_minute_returns_compound():
    p = _single([[100, 100, 110, 99]])                       # +10% during minute 1, -10% during minute 2
    res = run_intraday(_weights(p, {"AAA": [[0, 0.5, 0.5, 0]]}), p, _free())
    # half the capital each minute: (1 + 0.05) x (1 - 0.05) - 1. Drift is ignored (section 4), so it is
    # not half of the symbol's -1%, and it is not the sum (zero) either.
    _close(res.daily_excess, [1.05 * 0.95 - 1])
    t = _trades(res)
    _close(t["gross"], [99 / 100 - 1])                       # the trade row carries the symbol's own -1%
    _close(t["weight"], [0.5])


def _aaa_idle_on_day_two() -> MinutePanel:
    bars = {"AAA": [[100, 100, 100, 100], [None, None, None, None]],            # AAA has no trade on day two
            "BBB": [[50, 50, 50, 50], [50, (50, 50.5), (51, 51.5), (52, 53)]]}  # BBB fills 50, 50, 51, 52; last 53
    return _panel(_sessions(2), bars, [4, 4])


def test_a_symbol_with_no_trade_today_does_not_spoil_the_day_for_the_others():
    p = _aaa_idle_on_day_two()
    W = _weights(p, {"BBB": [[0, 0, 0, 0], [0, 1, 1, 1]]})   # AAA is never held
    res = run_intraday(W, p)
    net = (51 / 50 - S50) * (52 / 51) * (53 / 52 - S50) - 1
    _close(res.daily_excess, [0.0, net])                     # finite: AAA's missing price must not leak in as NaN
    _close(res.daily_gross_excess, [0.0, 53 / 50 - 1])
    _close(res.daily_cost, [0.0, 2 * S50])
    assert res.zeroed_weights == 0


def test_a_weight_where_the_symbol_never_trades_that_day_is_treated_as_zero_and_counted():
    p = _aaa_idle_on_day_two()
    W = _weights(p, {"AAA": [[0, 0, 0, 0], [0.5, 0.5, 0.5, 0]],      # three weights with no price behind them
                     "BBB": [[0, 0, 0, 0], [0, 0.5, 0.5, 0.5]]})
    res = run_intraday(W, p)
    assert res.zeroed_weights == 3
    # only BBB counts: half the capital, in at 50, out at 53, half of 1.35 bp each way
    net = (1 + 0.5 * (51 / 50 - 1) - 0.5 * S50) * (1 + 0.5 * (52 / 51 - 1)) * (1 + 0.5 * (53 / 52 - 1) - 0.5 * S50) - 1
    _close(res.daily_excess, [0.0, net])
    _close(res.daily_cost, [0.0, 2 * 0.5 * S50])             # nothing is charged for the dropped weights


def test_a_dropped_weight_is_also_zero_for_exposure_turnover_and_trades():
    p = _aaa_idle_on_day_two()
    W = _weights(p, {"AAA": [[0, 0, 0, 0], [0.5, 0.5, 0.5, 0]],
                     "BBB": [[0, 0, 0, 0], [0, 0.5, 0.5, 0.5]]})
    res = run_intraday(W, p)
    _close(res.exposure, [0.0, (0 + 0.5 + 0.5 + 0.5) / 4])
    _close(res.turnover, [0.0, 1.0])
    assert list(_trades(res)["symbol"]) == ["BBB"]


def test_run_intraday_leaves_the_weights_it_was_given_alone():
    p = _aaa_idle_on_day_two()
    W = _weights(p, {"AAA": [[0, 0, 0, 0], [0.5, 0.5, 0.5, 0]],
                     "BBB": [[0, 0, 0, 0], [0, 0.5, 0.5, 0.5]]})
    before = W.copy()
    run_intraday(W, p)
    np.testing.assert_array_equal(W, before)                 # "treated as 0", not overwritten in the caller's array


def test_the_last_minute_is_each_sessions_own_last_minute_on_real_session_lengths():
    days = cal.sessions("2024-11-27", "2024-11-29")          # Wednesday, then the Friday that closes at 13:00
    assert [cal.is_early_close(d) for d in days] == [False, True]
    full = [100.0] + [None] * 387 + [101.0, (102, 103)]      # trades in minutes 0, 388 and 389
    half = [50.0] + [None] * 208 + [(51, 52)]                # trades in minutes 0 and 209
    p = _panel(days, {"AAA": [full, half]}, [390, 210])
    W = np.zeros((2, SLOTS, 1))
    W[0, 389, 0] = 1.0                                       # bought at the 102 open of the last minute, sold at 103
    W[1, 208:210, 0] = 1.0                                   # bought at 50 (last trade so far), 51 open, sold at 52
    res = run_intraday(W, p)
    _close(res.daily_gross_excess, [103 / 102 - 1, 52 / 50 - 1])
    _close(res.daily_excess, [103 / 102 - 1 - 2 * S100, (51 / 50 - S50) * (52 / 51 - S50) - 1])
    _close(res.turnover, [2.0, 2.0])
    _close(res.exposure, [1 / 390, 2 / 210])
    t = _trades(res)
    assert list(t["entry_minute"]) == [389, 208] and list(t["exit_minute"]) == [389, 209]
    assert list(t["minutes"]) == [1, 2]
    bad = W.copy()
    bad[1, 210, 0] = 0.5                                     # minute 210 does not exist on the early close
    with pytest.raises(ValueError):
        run_intraday(bad, p)


def test_holding_the_last_minute_of_a_full_session_and_the_first_of_the_next_is_two_trades():
    days = cal.sessions("2024-03-04", "2024-03-05")
    day_one = [100.0] + [None] * 388 + [(100.0, 102.0)]      # the last minute opens at 100 and closes at 102
    day_two = [50.0, 51.0]                                   # opens at 50; minute 1 opens at 51
    p = _panel(days, {"AAA": [day_one, day_two]}, [390, 390])
    W = np.zeros((2, SLOTS, 1))
    W[0, 389, 0] = W[1, 0, 0] = 1.0                          # neighbours if the two days are laid end to end
    res = run_intraday(W, p)
    # day one: in at 100, sold at the 102 last trade, both costs in the last minute.
    # day two: a fresh entry at the 50 open (W[d, -1] = 0), out at the 51 open of minute 1.
    _close(res.daily_excess, [102 / 100 - 1 - 2 * S100, (51 / 50 - S50) * (1 - S50) - 1])
    _close(res.daily_cost, [2 * S100, 2 * S50])
    _close(res.turnover, [2.0, 2.0])
    t = _trades(res)
    assert len(t) == 2 and list(t["day"]) == list(days)
    assert list(t["entry_minute"]) == [389, 0] and list(t["exit_minute"]) == [389, 0] and list(t["minutes"]) == [1, 1]
    _close(t["gross"], [102 / 100 - 1, 51 / 50 - 1])
    _close(t["ret"], [0.02 - 2 * S100, 0.02 - 2 * S50])


# ---------------------------------------------------------------- section 5: costs
def _day_side(model, panel) -> np.ndarray:
    """The cost per side when it is the same all day (no measured table). Checks the D x 390 x N layout:
    one rate through the whole session, zero beyond its last minute. Returns the D x N rates."""
    side = np.asarray(model.side_cost(panel), dtype=float)
    assert side.shape == (len(panel.days), SLOTS, len(panel.symbols)), side.shape
    for d, n in enumerate(panel.n_minutes):
        assert (side[d, n:, :] == 0.0).all(), "zero beyond the session's last minute"
        _close(side[d, :n, :], np.repeat(side[d, :1, :], n, axis=0))
    return side[:, 0, :]


def test_cost_per_side_by_hand_above_the_floor_and_where_the_floor_binds():
    prices = [20, 50, 100, 250, 400, 1000, 5000]
    p = _panel(_sessions(1), {f"P{x}": [[x, x, x]] for x in prices}, [3])
    side = _day_side(IntradayCostModel(), p)
    #   half a cent over the price, in bp:      2.5    1.0    0.5    0.2    0.125   0.05    0.01
    #   the larger of that and the 0.15 floor:  2.5    1.0    0.5    0.2    0.15    0.15    0.15
    #   plus 0.35 (SEC fee and slippage):       2.85   1.35   0.85   0.55   0.50    0.50    0.50
    _close(side, [[2.85 * BP, 1.35 * BP, 0.85 * BP, 0.55 * BP, 0.50 * BP, 0.50 * BP, 0.50 * BP]])


def test_cost_per_side_uses_each_days_own_first_traded_price():
    # day one opens at 100 and trades at 125 afterwards; day two has no trade until minute 1, at 50, then 40
    p = _single([[100, 125, 125, 125], [None, 50, 40, 40]])
    _close(_day_side(IntradayCostModel(), p), [[0.85 * BP], [1.35 * BP]])        # minute 0 of day two included


def test_the_first_traded_price_is_the_open_of_the_first_bar_that_has_a_trade():
    p = _single([[None, (20, 25), 25, 25]])
    # half a cent on the $20 first trade is 2.5 bp (on the $25 close it would be 2.0)
    _close(_day_side(IntradayCostModel(), p), [[2.85 * BP]])


def test_each_cost_parameter_enters_the_formula_as_written():
    p = _single([[100, 100, 100]])
    _close(_day_side(IntradayCostModel(tick=0.02), p), [[1.35 * BP]])            # a two-cent spread: 1.00 + 0.35
    _close(_day_side(IntradayCostModel(extra_bps=1.0), p), [[1.50 * BP]])        # 0.50 + 1.00
    _close(_day_side(IntradayCostModel(floor_bps=0.6), p), [[0.95 * BP]])        # the 0.60 floor beats 0.50; + 0.35
    _close(_day_side(IntradayCostModel(multiplier=3.0), p), [[2.55 * BP]])       # 3 x 0.85
    _close(_day_side(_free(), p), [[0.0]])


def test_scaled_multiplies_every_cost_and_leaves_the_original_alone():
    p = _panel(_sessions(1), {"P100": [[100, 100]], "P400": [[400, 400]], "P1000": [[1000, 1000]]}, [2])
    base = IntradayCostModel()
    double = base.scaled(2)
    _close(_day_side(double, p), [[1.70 * BP, 1.00 * BP, 1.00 * BP]])            # 2 x (0.85, 0.50, 0.50): floor and extra too
    _close(_day_side(base, p), [[0.85 * BP, 0.50 * BP, 0.50 * BP]])              # scaled() returned a copy
    _close(_day_side(double.scaled(1.5), p), [[2.55 * BP, 1.50 * BP, 1.50 * BP]])        # 3 x in all


# A measured half-spread table, in basis points: AAA only, for 2024.
TABLE = {"AAA": {2024: {"open": 3.0, "rest": 1.2}}}
OPENING = 3.35 * BP      # AAA in minutes 0 to 14: 3.00 + 0.35
LATER = 1.55 * BP        # AAA from minute 15:     1.20 + 0.35


def test_a_measured_table_gives_the_open_rate_to_minutes_0_to_14_and_the_rest_rate_after():
    bars = {"AAA": [[100.0] * 20, [100.0] * 16], "BBB": [[100.0] * 20, [50.0] * 16]}
    p = _panel(_sessions(2), bars, [20, 16])                 # March 2024, sessions of 20 and 16 minutes
    side = np.asarray(IntradayCostModel(half_spread_table=TABLE).side_cost(p), dtype=float)
    assert side.shape == (2, SLOTS, 2)
    _close(side[0, :20, 0], [OPENING] * 15 + [LATER] * 5)    # AAA: from the table, whatever its price
    _close(side[1, :16, 0], [OPENING] * 15 + [LATER] * 1)    # minute 14 is still "open", minute 15 is "rest"
    _close(side[0, :20, 1], [0.85 * BP] * 20)                # BBB has no entry: half a cent over $100, all day
    _close(side[1, :16, 1], [1.35 * BP] * 16)                # ... and over $50 the next day
    assert (side[0, 20:, :] == 0.0).all() and (side[1, 16:, :] == 0.0).all()     # zero beyond the last minute


def test_open_minutes_moves_the_boundary_between_the_two_rates():
    p = _single([[100.0] * 6])
    side = np.asarray(IntradayCostModel(half_spread_table=TABLE, open_minutes=2).side_cost(p), dtype=float)
    _close(side[0, :6, 0], [OPENING, OPENING, LATER, LATER, LATER, LATER])
    assert (side[0, 6:, 0] == 0.0).all()


def test_the_floor_applies_to_a_measured_half_spread_too():
    p = _single([[100.0] * 20])
    tight = {"AAA": {2024: {"open": 0.05, "rest": 0.10}}}    # both below the 0.15 floor
    side = np.asarray(IntradayCostModel(half_spread_table=tight).side_cost(p), dtype=float)
    _close(side[0, :20, 0], [0.50 * BP] * 20)                # max(0.15, 0.05) + 0.35 and max(0.15, 0.10) + 0.35
    mixed = {"AAA": {2024: {"open": 0.05, "rest": 0.40}}}    # only the open value is below the floor
    side = np.asarray(IntradayCostModel(half_spread_table=mixed).side_cost(p), dtype=float)
    _close(side[0, :20, 0], [0.50 * BP] * 15 + [0.75 * BP] * 5)


def test_a_symbol_costs_nothing_on_a_day_it_does_not_trade():
    p = _aaa_idle_on_day_two()                               # AAA at $100 has no trade on the second day; BBB is at $50
    _close(_day_side(IntradayCostModel(), p), [[S100, S50], [0.0, S50]])     # a zero, not a missing number
    with_table = np.asarray(IntradayCostModel(half_spread_table=TABLE).side_cost(p), dtype=float)
    _close(with_table[0, :4, 0], [OPENING] * 4)              # the measured symbol on the day it trades
    assert (with_table[1, :, 0] == 0.0).all()                # ... and on the day it does not: zero in every minute
    assert np.isfinite(with_table).all()


def _rates_on(model, start, end):
    """The cost per side of AAA in minute 0 and minute 1 of each session from start to end (open_minutes=1)."""
    days = cal.sessions(start, end)
    p = _panel(days, {"AAA": [[100.0, 100.0] for _ in days]}, [2] * len(days))
    return np.asarray(model.side_cost(p), dtype=float)[:, :2, 0]


def test_a_year_missing_from_the_table_uses_the_nearest_year_that_is_present():
    table = {"AAA": {2021: {"open": 5.0, "rest": 2.0}, 2024: {"open": 3.0, "rest": 1.0}}}
    model = IntradayCostModel(half_spread_table=table, open_minutes=1)
    old, new = [5.35 * BP, 2.35 * BP], [3.35 * BP, 1.35 * BP]
    _close(_rates_on(model, "2021-03-01", "2021-03-01"), [old])      # a year in the table
    _close(_rates_on(model, "2024-03-04", "2024-03-04"), [new])
    _close(_rates_on(model, "2022-03-01", "2022-03-01"), [old])      # 2022: one year from 2021, two from 2024
    _close(_rates_on(model, "2023-03-01", "2023-03-01"), [new])      # 2023: one year from 2024, two from 2021
    _close(_rates_on(model, "2019-03-01", "2019-03-01"), [old])      # before every year in the table
    _close(_rates_on(model, "2025-03-03", "2025-03-03"), [new])      # after every year in the table


def test_year_keys_may_be_strings_and_the_earlier_year_wins_a_tie():
    old, new = [5.35 * BP, 2.35 * BP], [3.35 * BP, 1.35 * BP]
    as_strings = {"AAA": {"2021": {"open": 5.0, "rest": 2.0}, "2024": {"open": 3.0, "rest": 1.0}}}   # as JSON gives them
    model = IntradayCostModel(half_spread_table=as_strings, open_minutes=1)
    _close(_rates_on(model, "2021-03-01", "2021-03-01"), [old])
    _close(_rates_on(model, "2024-03-04", "2024-03-04"), [new])
    _close(_rates_on(model, "2022-03-01", "2022-03-01"), [old])      # nearest year, with string keys too
    _close(_rates_on(model, "2023-03-01", "2023-03-01"), [new])
    _close(_rates_on(model.scaled(2), "2023-03-01", "2023-03-01"), [[6.70 * BP, 2.70 * BP]])
    for keys in ((2021, 2023), ("2021", "2023")):            # 2022 is one year from each: the earlier one wins
        tied = {"AAA": {keys[0]: {"open": 5.0, "rest": 2.0}, keys[1]: {"open": 3.0, "rest": 1.0}}}
        model = IntradayCostModel(half_spread_table=tied, open_minutes=1)
        _close(_rates_on(model, "2022-03-01", "2022-03-01"), [old])
        _close(_rates_on(model, "2023-03-01", "2023-03-01"), [new])


def test_each_day_looks_up_its_own_calendar_year():
    table = {"AAA": {2023: {"open": 5.0, "rest": 2.0}, 2024: {"open": 3.0, "rest": 1.0}}}
    model = IntradayCostModel(half_spread_table=table, open_minutes=1)
    rates = _rates_on(model, "2023-12-28", "2024-01-03")             # Dec 28, Dec 29, Jan 2, Jan 3
    _close(rates, [[5.35 * BP, 2.35 * BP]] * 2 + [[3.35 * BP, 1.35 * BP]] * 2)


def test_scaled_multiplies_measured_rates_and_keeps_the_table_and_the_boundary():
    bars = {"AAA": [[100.0] * 6], "BBB": [[100.0] * 6]}
    p = _panel(_sessions(1), bars, [6])
    double = IntradayCostModel(half_spread_table=TABLE, open_minutes=2).scaled(2)
    side = np.asarray(double.side_cost(p), dtype=float)
    _close(side[0, :6, 0], [2 * OPENING] * 2 + [2 * LATER] * 4)      # 6.70 bp, then 3.10 bp
    _close(side[0, :6, 1], [1.70 * BP] * 6)                          # the one-cent symbol doubles as before
    tight = {"AAA": {2024: {"open": 0.05, "rest": 0.10}}}
    side = np.asarray(IntradayCostModel(half_spread_table=tight).scaled(2).side_cost(p), dtype=float)
    _close(side[0, :6, 0], [1.00 * BP] * 6)                          # 2 x (floor 0.15 + 0.35)


def _thirty_two_minutes() -> MinutePanel:
    """One 32-minute session: 100 up to minute 9, 101 from minute 10, so minute 9 gains 1%."""
    return _single([[100.0] * 10 + [101.0] * 22])


def _hold(panel, first, last, weight=1.0) -> np.ndarray:
    """A weight in AAA from minute `first` to minute `last`, both included."""
    W = np.zeros((len(panel.days), SLOTS, len(panel.symbols)))
    W[0, first:last + 1, 0] = weight
    return W


def test_an_entry_at_minute_5_and_an_exit_at_minute_30_pay_their_own_rates():
    p = _thirty_two_minutes()
    res = run_intraday(_hold(p, 5, 29), p, IntradayCostModel(half_spread_table=TABLE))
    # bought at the start of minute 5 (the "open" rate), +1% in minute 9, sold at the start of minute 30 ("rest")
    _close(res.daily_excess, [(1 - OPENING) * 1.01 * (1 - LATER) - 1])
    _close(res.daily_gross_excess, [0.01])
    _close(res.daily_cost, [OPENING + LATER])
    _close(res.turnover, [2.0])
    t = _trades(res)
    assert (int(t.entry_minute[0]), int(t.exit_minute[0]), int(t.minutes[0])) == (5, 29, 25)
    _close(t["gross"], [0.01])
    _close(t["ret"], [0.01 - OPENING - LATER])               # the entry minute's rate and the rate of minute 30


def test_both_trades_inside_the_opening_minutes_pay_the_open_rate_twice():
    p = _thirty_two_minutes()
    res = run_intraday(_hold(p, 2, 7), p, IntradayCostModel(half_spread_table=TABLE))
    _close(res.daily_excess, [(1 - OPENING) * (1 - OPENING) - 1])    # in at minute 2, out at minute 8, price flat
    _close(res.daily_cost, [2 * OPENING])
    _close(_trades(res)["ret"], [0.0 - 2 * OPENING])


def test_a_sale_at_minute_15_pays_the_rest_rate_although_minute_14_was_the_last_one_held():
    p = _thirty_two_minutes()
    res = run_intraday(_hold(p, 3, 14), p, IntradayCostModel(half_spread_table=TABLE))
    _close(res.daily_excess, [(1 - OPENING) * 1.01 * (1 - LATER) - 1])
    _close(res.daily_cost, [OPENING + LATER])
    t = _trades(res)
    assert (int(t.entry_minute[0]), int(t.exit_minute[0])) == (3, 14)
    _close(t["ret"], [0.01 - OPENING - LATER])               # the rate of minute exit_minute + 1, not of minute 14


def test_the_closing_sale_pays_the_last_minutes_rate():
    p = _thirty_two_minutes()
    res = run_intraday(_hold(p, 5, 31), p, IntradayCostModel(half_spread_table=TABLE))
    _close(res.daily_excess, [(1 - OPENING) * 1.01 * (1 - LATER) - 1])       # sold at the close, in minute 31
    _close(res.daily_cost, [OPENING + LATER])
    t = _trades(res)
    assert (int(t.entry_minute[0]), int(t.exit_minute[0]), int(t.minutes[0])) == (5, 31, 27)
    _close(t["ret"], [0.01 - OPENING - LATER])               # held to the close: the last minute's rate

    short = _single([[100.0, 100.0, (100.0, 102.0), 102.0]])          # a 4-minute session: every minute is "open"
    res = run_intraday(_hold(short, 1, 3), short, IntradayCostModel(half_spread_table=TABLE))
    _close(res.daily_excess, [(1 - OPENING) * 1.02 * (1 - OPENING) - 1])     # entry in minute 1, sale in minute 3
    _close(_trades(res)["ret"], [0.02 - 2 * OPENING])


def test_a_change_of_weight_pays_the_rate_of_its_own_minute():
    p = _thirty_two_minutes()
    W = _hold(p, 5, 29, 0.5)
    W[0, 20:30, 0] = 1.0                                     # half at minute 5, the other half at minute 20, out at 30
    res = run_intraday(W, p, IntradayCostModel(half_spread_table=TABLE))
    net = (1 - 0.5 * OPENING) * (1 + 0.5 * 0.01) * (1 - 0.5 * LATER) * (1 - 1.0 * LATER) - 1
    _close(res.daily_excess, [net])
    _close(res.daily_cost, [0.5 * OPENING + 1.5 * LATER])
    _close(res.turnover, [2.0])
    t = _trades(res)
    assert len(t) == 1
    _close(t["weight"], [(15 * 0.5 + 10 * 1.0) / 25])
    _close(t["ret"], [0.01 - OPENING - LATER])               # per unit of weight; the resizing cost is left out


def test_doubled_measured_costs_go_through_the_engine_and_the_trade_table():
    p = _thirty_two_minutes()
    res = run_intraday(_hold(p, 5, 29), p, IntradayCostModel(half_spread_table=TABLE).scaled(2))
    _close(res.daily_excess, [(1 - 2 * OPENING) * 1.01 * (1 - 2 * LATER) - 1])
    _close(res.daily_cost, [2 * OPENING + 2 * LATER])
    _close(_trades(res)["ret"], [0.01 - 2 * OPENING - 2 * LATER])


def test_two_symbols_one_measured_and_one_on_the_one_cent_rule():
    bars = {"AAA": [[100.0] * 10 + [101.0] * 22], "BBB": [[100.0] * 32]}
    p = _panel(_sessions(1), bars, [32])
    W = np.zeros((1, SLOTS, 2))
    W[0, 5:30, 0] = 0.6                                      # AAA from the table: 3.35 bp in, 1.55 bp out
    W[0, 5:30, 1] = 0.4                                      # BBB at $100, no table entry: 0.85 bp each way
    res = run_intraday(W, p, IntradayCostModel(half_spread_table=TABLE))
    net = (1 - 0.6 * OPENING - 0.4 * S100) * (1 + 0.6 * 0.01) * (1 - 0.6 * LATER - 0.4 * S100) - 1
    _close(res.daily_excess, [net])
    _close(res.daily_cost, [0.6 * (OPENING + LATER) + 0.4 * 2 * S100])
    t = _trades(res)
    assert list(t["symbol"]) == ["AAA", "BBB"]
    _close(t["ret"], [0.01 - OPENING - LATER, 0.0 - 2 * S100])


def test_cost_is_charged_on_entry_on_every_change_of_weight_and_on_exit():
    # minute:        0       1           2           3           4           5
    p = _single([[100, (100, 101), (102, 103), (104, 103), (101, 102), (103, 104)]])
    # fills: 100, 100, 102, 104, 101, 103
    W = _weights(p, {"AAA": [[0, 0.5, 0.5, 0.2, 0, 0]]})
    res = run_intraday(W, p)
    net = ((1 + 0.5 * (102 / 100 - 1) - 0.5 * S100)          # minute 1: buy 50%
           * (1 + 0.5 * (104 / 102 - 1))                     # minute 2: no trade
           * (1 + 0.2 * (101 / 104 - 1) - 0.3 * S100)        # minute 3: cut from 50% to 20%
           * (1 - 0.2 * S100)                                # minute 4: sell the last 20%
           - 1)
    _close(res.daily_excess, [net])
    _close(res.daily_cost, [1.0 * S100])
    _close(res.turnover, [0.5 + 0.3 + 0.2])
    _close(res.exposure, [(0.5 + 0.5 + 0.2) / 6])

    W = _weights(p, {"AAA": [[0.2, 0.5, 0, 0, 0, 0]]})       # adding to a holding costs too
    res = run_intraday(W, p)
    net = (1 - 0.2 * S100) * (1 + 0.5 * (102 / 100 - 1) - 0.3 * S100) * (1 - 0.5 * S100) - 1
    _close(res.daily_excess, [net])
    _close(res.daily_cost, [1.0 * S100])
    _close(res.turnover, [0.2 + 0.3 + 0.5])


def test_the_closing_sale_is_charged_in_the_last_minute():
    p = _single([[100, 100, (100, 110), (121, 110)]])        # fills 100, 100, 100, 121; last trade 110
    res = run_intraday(_weights(p, {"AAA": [[0, 1, 1, 1]]}), p)
    # minute 1: buy, flat. minute 2: +21%. minute 3: back to 110, and the closing sale's cost.
    _close(res.daily_excess, [(1 - S100) * 1.21 * (110 / 121 - S100) - 1])
    _close(res.daily_cost, [2 * S100])
    _close(res.turnover, [2.0])

    p = _single([[100, 100, 100, 100]])
    res = run_intraday(_weights(p, {"AAA": [[0.4, 0.4, 0.4, 0.4]]}), p)      # 40% all day at a flat price
    _close(res.daily_excess, [(1 - 0.4 * S100) * (1 - 0.4 * S100) - 1])      # entry in minute 0, sale in minute 3
    _close(res.daily_cost, [0.8 * S100])
    _close(res.turnover, [0.8])
    _close(res.exposure, [0.4])


def test_a_position_bought_in_the_last_minute_pays_both_sides_there():
    p = _single([[100, 100, 100, (100, 110)]])
    res = run_intraday(_weights(p, {"AAA": [[0, 0, 0, 1]]}), p)
    _close(res.daily_excess, [110 / 100 - 1 - 2 * S100])     # in at the 100 open, sold at the 110 last trade
    _close(res.daily_cost, [2 * S100])
    _close(res.turnover, [2.0])
    _close(res.exposure, [1 / 4])
    t = _trades(res)
    assert (int(t.entry_minute[0]), int(t.exit_minute[0]), int(t.minutes[0])) == (3, 3, 1)


def test_every_day_starts_flat_so_two_full_days_each_pay_an_entry_and_a_closing_sale():
    p = _single([[100, 100, 100], [50, 50, 50]])
    res = run_intraday(_weights(p, {"AAA": [[1, 1, 1], [1, 1, 1]]}), p)
    _close(res.daily_cost, [2 * S100, 2 * S50])              # W[d, -1] = 0: yesterday's holding was sold at the close
    _close(res.turnover, [2.0, 2.0])
    _close(res.exposure, [1.0, 1.0])
    _close(res.daily_excess, [(1 - S100) * (1 - S100) - 1, (1 - S50) * (1 - S50) - 1])


def test_doubled_costs_go_through_the_engine_and_the_trade_table():
    p = _single([[100, (100.5, 101), (101.5, 102), (102.5, 103), (104, 103), (102, 101)]])
    W = _weights(p, {"AAA": [[0, 0, 1, 1, 0, 0]]})
    res = run_intraday(W, p, IntradayCostModel().scaled(2))
    _close(res.daily_excess, [(102.5 / 101.5 - 2 * S100) * (104 / 102.5) * (1 - 2 * S100) - 1])
    _close(res.daily_cost, [4 * S100])
    _close(res.daily_gross_excess, [104 / 101.5 - 1])        # gross does not move
    _close(_trades(res)["ret"], [104 / 101.5 - 1 - 4 * S100])


# ---------------------------------------------------------------- section 6: daily results
def test_a_days_return_is_the_product_of_its_minutes_not_the_sum():
    p = _single([[100, 100, 110, 99]])                       # +10% during minute 1, -10% during minute 2
    W = _weights(p, {"AAA": [[0, 1, 1, 0]]})
    free = run_intraday(W, p, _free())
    _close(free.daily_excess, [1.10 * 0.90 - 1])             # -1%: 100 became 99. Adding the minutes would say 0.
    res = run_intraday(W, p)
    _close(res.daily_excess, [(1.10 - S100) * 0.90 * (1 - S100) - 1])
    _close(res.daily_gross_excess, [-0.01])
    _close(res.daily_cost, [2 * S100])                       # the day's total cost is the plain sum of what was paid


def test_days_with_no_trade_count_as_zero_and_every_session_has_a_row():
    p = _single([[100, 101, 102], [100, 110, 121], [100, 99, 98]])
    W = _weights(p, {"AAA": [[0, 0, 0], [1, 1, 1], [0, 0, 0]]})
    res = run_intraday(W, p)
    for series in (res.daily_excess, res.daily_gross_excess, res.daily_cost, res.exposure, res.turnover):
        assert len(series) == 3 and list(series.index) == list(p.days)
    assert list(res.days) == list(p.days) and list(res.symbols) == ["AAA"]
    assert res.daily_excess.iloc[0] == 0.0 and res.daily_excess.iloc[2] == 0.0
    _close(res.daily_gross_excess, [0.0, 0.21, 0.0])         # 100 to 110 to 121, sold at 121
    _close(res.daily_excess, [0.0, (1.1 - S100) * 1.1 * (1 - S100) - 1, 0.0])
    _close(res.daily_cost, [0.0, 2 * S100, 0.0])
    _close(res.exposure, [0.0, 1.0, 0.0])
    _close(res.turnover, [0.0, 2.0, 0.0])


def test_exposure_is_the_mean_over_the_days_own_minutes_and_turnover_includes_the_closing_sale():
    p = _single([[100] * 4, [100] * 6])                      # a 4-minute session, then a 6-minute one
    W = _weights(p, {"AAA": [[0, 1, 1, 1], [0.5, 0.5, 0, 0.25, 0.25, 0.25]]})
    res = run_intraday(W, p)
    _close(res.exposure, [3 / 4, (0.5 + 0.5 + 0.25 * 3) / 6])
    _close(res.turnover, [1 + 1, 0.5 + 0.5 + 0.25 + 0.25])   # day two: buy, sell, buy again, closing sale
    _close(res.daily_cost, [2 * S100, 1.5 * S100])


def test_a_days_result_does_not_depend_on_the_days_after_it():
    rng = np.random.default_rng(42)
    lengths = [6, 4, 5, 6, 3]
    bars = {s: [[(round(float(a), 2), round(float(b), 2)) for a, b in rng.uniform(90, 110, size=(k, 2))]
                for k in lengths] for s in ("AAA", "BBB")}
    p = _panel(_sessions(5), bars, lengths)
    W = np.zeros((5, SLOTS, 2))
    for d, k in enumerate(lengths):
        W[d, :k, :] = rng.uniform(0.0, 0.5, size=(k, 2)) * (rng.random((k, 2)) < 0.7)
    whole = run_intraday(W, p)
    head = run_intraday(W[:3], p.truncate_days(3))
    for name in ("daily_excess", "daily_gross_excess", "daily_cost", "exposure", "turnover"):
        _close(getattr(head, name), np.asarray(getattr(whole, name), dtype=float)[:3])
    assert len(head.trades) == int((pd.to_datetime(whole.trades["day"]) <= p.days[2]).sum())


# ---------------------------------------------------------------- section 6: weights the engine refuses
def _two_by_four():
    p = _panel(_sessions(2), {"AAA": [[100] * 4, [100] * 6], "BBB": [[50] * 4, [50] * 6]}, [4, 6])
    return p, _weights(p, {"AAA": [[0, 0.5, 0.5, 0], [0, 0, 0, 0, 0.5, 0.5]],
                           "BBB": [[0, 0.5, 0, 0], [0, 0, 0, 0, 0.5, 0.5]]})


def test_a_valid_weight_array_is_accepted():
    p, W = _two_by_four()
    res = run_intraday(W, p)                                 # sums to exactly 1 in places: allowed
    assert len(res.daily_excess) == 2


def test_a_weight_below_minus_1e_12_raises():
    p, W = _two_by_four()
    for bad_value in (-0.1, -1e-6, -1e-9, -2e-12):
        bad = W.copy()
        bad[0, 2, 1] = bad_value
        with pytest.raises(ValueError):
            run_intraday(bad, p)


def test_a_weight_that_is_not_a_finite_number_raises():
    p, W = _two_by_four()
    for bad_value in (np.nan, np.inf, -np.inf):
        bad = W.copy()
        bad[0, 2, 0] = bad_value
        with pytest.raises(ValueError):
            run_intraday(bad, p)


def test_a_weight_between_minus_1e_12_and_zero_counts_as_zero_and_the_array_is_left_alone():
    p, W = _two_by_four()
    clean = run_intraday(W, p)
    dusty = W.copy()
    dusty[0, 0, 0] = -5e-13                                  # float dust where the clean array has a zero
    dusty[1, 2, 1] = -1e-15
    dusty[0, 5, 1] = -5e-13                                  # even past the end of the 4-minute day: it is a zero
    before = dusty.copy()
    res = run_intraday(dusty, p)
    np.testing.assert_array_equal(dusty, before)             # "It never changes the array it is given"
    for name in ("daily_excess", "daily_gross_excess", "daily_cost", "exposure", "turnover"):
        np.testing.assert_array_equal(np.asarray(getattr(res, name)), np.asarray(getattr(clean, name)))
    assert len(res.trades) == len(clean.trades) and res.zeroed_weights == clean.zeroed_weights == 0


def test_weights_summing_above_one_raise_with_a_tolerance_of_1e_9():
    p, W = _two_by_four()
    bad = W.copy()
    bad[0, 1, :] = [0.6, 0.5]
    with pytest.raises(ValueError):
        run_intraday(bad, p)
    bad = W.copy()
    bad[0, 2, 0] = 1.5                                       # one symbol alone above 1
    with pytest.raises(ValueError):
        run_intraday(bad, p)
    bad = W.copy()
    bad[0, 1, :] = [0.5, 0.5 + 1e-8]                         # above the tolerance
    with pytest.raises(ValueError):
        run_intraday(bad, p)
    fine = W.copy()
    fine[0, 1, :] = [0.5, 0.5 + 4e-10]                       # inside the tolerance
    run_intraday(fine, p)


def test_a_wrong_shape_raises():
    p, W = _two_by_four()
    for bad in (W[:, :6, :],                                 # only the minutes the sessions have, not 390 slots
                W[:1],                                       # one day short
                W[:, :, :1],                                 # one symbol short
                np.concatenate([W, W[:, :, :1]], axis=2),    # one symbol too many
                W[0],                                        # two-dimensional
                W.reshape(2, SLOTS * 2)):
        with pytest.raises(ValueError):
            run_intraday(bad, p)


def test_a_weight_at_or_beyond_the_sessions_end_raises():
    p, W = _two_by_four()                                    # day two already holds minutes 4 and 5, which exist there
    bad = W.copy()
    bad[0, 4, 0] = 0.5                                       # day one has only minutes 0 to 3
    with pytest.raises(ValueError):
        run_intraday(bad, p)
    bad = W.copy()
    bad[1, 6, 0] = 0.5                                       # exactly at n_minutes
    with pytest.raises(ValueError):
        run_intraday(bad, p)
    bad = W.copy()
    bad[1, 389, 1] = 1e-3                                    # the last slot
    with pytest.raises(ValueError):
        run_intraday(bad, p)


# ---------------------------------------------------------------- section 7: trades
def _five_minutes() -> MinutePanel:
    # minute:          0       1           2           3           4
    return _single([[100, (101, 102), (103, 104), (105, 104), (106, 107)]])   # fills 100, 101, 103, 105, 106; last 107


def test_two_separate_runs_in_one_day_are_two_trades():
    p = _five_minutes()
    t = _trades(run_intraday(_weights(p, {"AAA": [[0.5, 0, 0.5, 0.5, 0]]}), p))
    assert len(t) == 2
    assert list(t["symbol"]) == ["AAA", "AAA"] and all(d == p.days[0] for d in t["day"])
    assert list(t["entry_minute"]) == [0, 2]
    assert list(t["exit_minute"]) == [0, 3]                  # the last minute held, not the minute of the sale
    assert list(t["minutes"]) == [1, 2]
    _close(t["weight"], [0.5, 0.5])
    _close(t["gross"], [101 / 100 - 1, 106 / 103 - 1])       # the symbol's own return, not scaled by the weight
    _close(t["ret"], [101 / 100 - 1 - 2 * S100, 106 / 103 - 1 - 2 * S100])


def test_a_holding_whose_weight_changes_without_reaching_zero_is_one_trade():
    p = _five_minutes()
    t = _trades(run_intraday(_weights(p, {"AAA": [[0, 0.5, 0.5, 0.2, 0]]}), p))
    assert len(t) == 1
    assert (int(t.entry_minute[0]), int(t.exit_minute[0]), int(t.minutes[0])) == (1, 3, 3)
    _close(t["weight"], [(0.5 + 0.5 + 0.2) / 3])             # the mean weight over the run
    _close(t["gross"], [106 / 101 - 1])                      # in at the open of minute 1, out at the open of minute 4
    _close(t["ret"], [106 / 101 - 1 - 2 * S100])             # one entry and one exit, whatever happened in between


def test_a_holding_across_the_close_and_the_next_open_is_two_trades():
    p = _single([[100, (101, 102), (103, 104), (105, 108)],  # fills 100, 101, 103, 105; last trade 108
                 [50, (51, 52), (53, 54), (55, 56)]])        # fills 50, 51, 53, 55;    last trade 56
    W = _weights(p, {"AAA": [[0, 0, 1, 1], [1, 1, 0, 0]]})   # held into the close and again from the next open
    t = _trades(run_intraday(W, p))
    assert len(t) == 2
    assert list(t["day"]) == list(p.days)
    assert list(t["entry_minute"]) == [2, 0] and list(t["exit_minute"]) == [3, 1] and list(t["minutes"]) == [2, 2]
    _close(t["weight"], [1.0, 1.0])
    _close(t["gross"], [108 / 103 - 1, 53 / 50 - 1])         # sold at the close on day one; day two starts afresh
    _close(t["ret"], [108 / 103 - 1 - 2 * S100, 53 / 50 - 1 - 2 * S50])      # each day's own cost per side


def test_no_position_means_no_trades_but_the_table_keeps_its_columns():
    p = _five_minutes()
    res = run_intraday(_weights(p, {"AAA": [[0, 0, 0, 0, 0]]}), p)
    assert len(res.trades) == 0
    assert {"day", "symbol", "entry_minute", "exit_minute", "minutes", "weight", "gross", "ret"} <= set(res.trades.columns)
    assert res.daily_excess.iloc[0] == 0.0 and res.zeroed_weights == 0


# ---------------------------------------------------------------- section 8: summary numbers
# Eighteen sessions across a year end. The whole of a day's move happens during minute 1.
RETURNS = [0.010, 0.0, -0.005, 0.020, 0.0, 0.0, 0.004, -0.002, 0.0,          # 2023-12-18 to 2023-12-29
           -0.010, 0.0, 0.003, -0.020, 0.0, 0.005, 0.0, -0.004, 0.0]         # 2024-01-02 to 2024-01-12
TRADED = [1, 0, 1, 1, 1, 0, 1, 1, 0,                                         # the fifth day is a trade that makes 0
          1, 0, 1, 1, 0, 1, 0, 1, 0]
SUMMARY_KEYS = ["sessions", "years", "first", "last", "mean_excess_annual", "gross_mean_excess_annual",
                "cost_annual", "vol_annual", "sharpe", "t_hac", "max_drawdown", "longest_underwater_sessions",
                "by_year", "share_positive_years", "n_years_active", "top_year_share_of_pnl", "exposure",
                "turnover_annual", "trades", "trades_per_day", "win_rate", "avg_win", "avg_loss",
                "expectancy_per_trade", "median_trade", "avg_minutes_held"]


def _summary_case(costs, traded=TRADED):
    days = cal.sessions("2023-12-18", "2024-01-12")
    assert len(days) == 18 and list(days.year) == [2023] * 9 + [2024] * 9
    bars, rows = [], []
    for d, (r, on) in enumerate(zip(RETURNS, traded)):
        after = 100.0 * (1.0 + r)
        bars.append([100.0, 100.0, after, after])            # fills 100, 100, then 100 x (1 + r)
        if not on:
            rows.append([0, 0, 0, 0])
        elif days[d].year == 2023:
            rows.append([0, 1, 0, 0])                        # 2023: held for minute 1 only
        else:
            rows.append([0, 1, 1, 0])                        # 2024: held for minutes 1 and 2 (minute 2 is flat)
    p = _panel(days, {"AAA": bars}, [4] * 18)
    return run_intraday(_weights(p, {"AAA": rows}), p, costs)


def _by_year(summary) -> dict:
    return {int(k): float(v) for k, v in summary["by_year"].items()}


def test_summary_numbers_on_a_hand_made_daily_series():
    res = _summary_case(_free())
    _close(res.daily_excess, RETURNS)                        # with nothing charged the series is the one above
    s = metrics.summarize(res)
    assert set(SUMMARY_KEYS) <= set(s)
    total, squares, n = 0.001, 0.001095, 18                  # sum and sum of squares of the 18 daily returns
    mean = total / n
    sd = math.sqrt((squares - n * mean ** 2) / (n - 1))      # sample standard deviation
    assert s["sessions"] == 18
    assert s["years"] == 0.07                                # 18 / 252 = 0.0714..., rounded to 2 places
    assert str(s["first"])[:10] == "2023-12-18" and str(s["last"])[:10] == "2024-01-12"
    assert s["mean_excess_annual"] == pytest.approx(mean * 252, rel=1e-9)            # 0.014
    assert s["vol_annual"] == pytest.approx(sd * math.sqrt(252), rel=1e-9)           # about 0.1274
    assert s["sharpe"] == pytest.approx(mean / sd * math.sqrt(252), rel=1e-9)        # about 0.1099
    assert s["trades"] == 11
    assert s["trades_per_day"] == pytest.approx(11 / 18, rel=1e-9)                   # every session counts
    assert s["win_rate"] == pytest.approx(5 / 11, rel=1e-9)                          # the trade that makes 0 is no win
    # 2023: 1.01 x 0.995 x 1.02 x 1.004 x 0.998 - 1 = +0.0270909; 2024: 0.99 x 1.003 x 0.98 x 1.005 x 0.996 - 1
    # = -0.0259358. Both rounded to 5 places, as the daily summary does.
    assert _by_year(s) == {2023: 0.02709, 2024: -0.02594}
    assert s["share_positive_years"] == pytest.approx(0.5)


def test_t_hac_is_the_labs_newey_west_statistic_on_the_same_daily_series():
    res = _summary_case(_free())
    s = metrics.summarize(res)
    expected = stats.hac_tstat(np.array(RETURNS))            # 18 sessions: floor(4 x 0.18^(2/9)) = 2 lags
    assert math.isfinite(expected) and expected == pytest.approx(0.0364713875536, rel=1e-9)
    assert s["t_hac"] == pytest.approx(expected, rel=1e-9)
    assert s["t_hac"] == pytest.approx(stats.hac_tstat(res.daily_excess.to_numpy()), rel=1e-9)
    assert s["sharpe"] == pytest.approx(stats.sharpe(np.array(RETURNS)), rel=1e-9)

    costly = _summary_case(None)                             # and with the default costs, on the net series
    s = metrics.summarize(costly)
    assert s["t_hac"] == pytest.approx(stats.hac_tstat(costly.daily_excess.to_numpy()), rel=1e-9)
    assert s["mean_excess_annual"] == pytest.approx(float(costly.daily_excess.mean()) * 252, rel=1e-9)


def test_summary_names_shared_with_the_daily_summary_keep_its_definitions():
    s = metrics.summarize(_summary_case(_free()))
    y23 = 1.01 * 0.995 * 1.02 * 1.004 * 0.998 - 1
    y24 = 0.99 * 1.003 * 0.98 * 1.005 * 0.996 - 1
    assert s["n_years_active"] == 2
    assert s["top_year_share_of_pnl"] == pytest.approx(y23 / (y23 + y24), rel=1e-6)
    # the high-water mark is set on 2023-12-27; the low is on 2024-01-05, four moves later
    assert s["max_drawdown"] == pytest.approx(1 - 0.998 * 0.99 * 1.003 * 0.98, rel=1e-9)
    assert s["longest_underwater_sessions"] == 11            # 2023-12-28 to the end
    assert s["avg_win"] == pytest.approx((0.010 + 0.020 + 0.004 + 0.003 + 0.005) / 5, rel=1e-9)
    assert s["avg_loss"] == pytest.approx((-0.005 + 0.0 - 0.002 - 0.010 - 0.020 - 0.004) / 6, rel=1e-9)
    assert s["expectancy_per_trade"] == pytest.approx(0.001 / 11, rel=1e-9)
    assert s["median_trade"] == pytest.approx(0.0, abs=1e-12)
    assert s["avg_minutes_held"] == pytest.approx((6 * 1 + 5 * 2) / 11, rel=1e-9)
    assert s["exposure"] == pytest.approx((6 * 1 / 4 + 5 * 2 / 4) / 18, rel=1e-9)    # mean of the daily exposure
    assert s["turnover_annual"] == pytest.approx(11 * 2.0 / 18 * 252, rel=1e-9)      # a buy and a sale per trade
    assert s["gross_mean_excess_annual"] == pytest.approx(0.001 / 18 * 252, rel=1e-9)
    assert s["cost_annual"] == pytest.approx(0.0, abs=1e-15)


def test_summary_cost_and_gross_lines_with_the_default_costs():
    res = _summary_case(None)                                # every trade pays 0.85 bp in and 0.85 bp out
    s = metrics.summarize(res)
    net_days = [((1 + r - S100) * (1 - S100) - 1) if on else 0.0 for r, on in zip(RETURNS, TRADED)]
    _close(res.daily_excess, net_days)
    assert s["cost_annual"] == pytest.approx(11 * 2 * S100 / 18 * 252, rel=1e-9)     # mean daily cost x 252
    assert s["gross_mean_excess_annual"] == pytest.approx(0.001 / 18 * 252, rel=1e-9)
    assert s["mean_excess_annual"] == pytest.approx(sum(net_days) / 18 * 252, rel=1e-9)
    assert s["win_rate"] == pytest.approx(5 / 11, rel=1e-9)  # the smallest win, 30 bp, survives 1.7 bp of cost
    assert s["expectancy_per_trade"] == pytest.approx(0.001 / 11 - 2 * S100, rel=1e-9)


def test_a_win_is_a_trade_that_is_positive_after_its_two_sides_of_cost():
    # three one-minute trades: +1 bp, +100 bp and -100 bp before costs; each pays 2 x 0.85 bp
    p = _single([[100, 100, 100.01, 100.01], [100, 100, 101, 101], [100, 100, 99, 99]])
    res = run_intraday(_weights(p, {"AAA": [[0, 1, 0, 0]] * 3}), p)
    rets = [0.0001 - 2 * S100, 0.01 - 2 * S100, -0.01 - 2 * S100]
    _close(_trades(res)["ret"], rets)
    s = metrics.summarize(res)
    assert s["trades"] == 3
    assert s["win_rate"] == pytest.approx(1 / 3)             # the 1 bp gain is a loss once 1.7 bp is paid
    assert s["avg_win"] == pytest.approx(rets[1], rel=1e-9)
    assert s["avg_loss"] == pytest.approx((rets[0] + rets[2]) / 2, rel=1e-9)
    assert s["expectancy_per_trade"] == pytest.approx(sum(rets) / 3, rel=1e-9)
    assert s["median_trade"] == pytest.approx(rets[0], rel=1e-9)


def test_a_year_with_no_result_is_left_out_of_the_share_of_positive_years():
    only_2023 = [on if d < 9 else 0 for d, on in enumerate(TRADED)]
    s = metrics.summarize(_summary_case(_free(), traded=only_2023))
    by_year = _by_year(s)
    assert by_year == {2023: 0.02709, 2024: 0.0}
    assert s["share_positive_years"] == pytest.approx(1.0)   # one active year, and it is positive (not 1 of 2)
    assert s["n_years_active"] == 1
    assert s["trades"] == 6 and s["trades_per_day"] == pytest.approx(6 / 18, rel=1e-9)


def test_summary_of_a_rule_that_never_trades():
    s = metrics.summarize(_summary_case(_free(), traded=[0] * 18))
    assert s["sessions"] == 18 and s["trades"] == 0 and s["trades_per_day"] == 0
    assert s["mean_excess_annual"] == 0.0 and s["n_years_active"] == 0


# ---------------------------------------------------------------- section 3: the look-ahead test
def _random_minute_panel(n_days=6, minutes=40, seed=0, first_trade=(0, 0), gaps=False, flat=False) -> MinutePanel:
    """Two symbols with random-walk bars near 100 and every daily field a rule may or may not read.
    Sessions of `minutes` minutes (40 keeps the every-minute sweep of the look-ahead test quick), with a
    trade in every minute unless asked otherwise:
        first_trade=(a, b)   no trade in AAA before minute a, nor in BBB before minute b, on any day
        gaps=True            a quarter of the bars missing, AAA silent in the first 3 minutes of every day,
                             BBB silent for the whole of the third day, and one shorter session
        flat=True            every trade at exactly 100
    known["fomc"] flags every third day; known["rare"] flags a single day.
    """
    days = _sessions(n_days) if n_days <= 19 else cal.sessions("2023-06-01", "2024-06-28")[:n_days]
    assert len(days) == n_days
    rng = np.random.default_rng(seed)
    shape = (n_days, SLOTS, 2)
    c = 100.0 * rng.uniform(0.9, 1.1, size=(n_days, 1, 2)) * np.exp(np.cumsum(rng.normal(0.0, 0.0005, size=shape), axis=1))
    o = c * (1.0 + rng.normal(0.0, 0.0002, size=shape))
    h, l = np.maximum(o, c) * 1.0001, np.minimum(o, c) * 0.9999
    if flat:
        o, h, l, c = (np.full(shape, 100.0) for _ in range(4))
    vw = (o + h + l + c) / 4.0
    v = rng.integers(1000, 5000, size=shape).astype(float)
    n_minutes = np.full(n_days, minutes, dtype=int)
    silent = np.zeros(shape, dtype=bool)
    silent[:, :first_trade[0], 0] = True
    silent[:, :first_trade[1], 1] = True
    if gaps:
        n_minutes[4] = minutes - 15
        silent |= rng.random(shape) < 0.25
        silent[:, :3, 0] = True
        silent[2, :, 1] = True
    silent |= np.arange(SLOTS)[None, :, None] >= n_minutes[:, None, None]
    for arr in (o, h, l, c, vw):
        arr[silent] = np.nan
    v[silent] = 0.0
    overnight = rng.normal(0.0, 0.01, size=(n_days, 2))
    day_return = rng.normal(0.0, 0.01, size=(n_days, 2))
    stretch = np.arange(n_days) * 3 // n_days                # the panel in three stretches, with splits between them
    split_factor = np.column_stack([np.array([1.0, 2.0, 4.0])[stretch], np.array([1.0, 1.0, 3.0])[stretch]])
    aux = {"VIX": pd.Series(15.0 + 10.0 * rng.random(n_days), index=days)}
    known = {"fomc": pd.Series((np.arange(n_days) % 3 == 1).astype(float), index=days),
             "rare": pd.Series((np.arange(n_days) == (5 * n_days) // 8).astype(float), index=days)}
    return MinutePanel(days, ["AAA", "BBB"], o, h, l, c, v, n_minutes, vw=vw, overnight=overnight,
                       day_return=day_return, split_factor=split_factor, aux=aux, known=known)


def _to_weight(x, scale=500.0):
    """NaN counts as 0; otherwise a continuous map into [0, 0.4], so any change in x changes the weight."""
    return np.clip(np.nan_to_num(np.asarray(x, dtype=float), nan=0.0) / scale, 0.0, 0.4)


def _inside(W, panel):
    """Zero at and beyond each session's last minute (section 3)."""
    inside = np.arange(SLOTS)[None, :, None] < np.asarray(panel.n_minutes)[:, None, None]
    return np.where(inside, W, 0.0)


def _all_day(day_values):
    """D x N to D x 390 x N: the same weight in every minute of the day."""
    return np.repeat(np.asarray(day_values, dtype=float)[:, None, :], SLOTS, axis=1)


def _daily_weight(panel, field):
    """One weight per day and symbol from a daily field, continuous in it (NaN counts as 0)."""
    if field == "VIX":
        vix = np.nan_to_num(panel.aux["VIX"].to_numpy(dtype=float), nan=0.0)
        return np.repeat(np.clip(vix / 100.0, 0.0, 0.4)[:, None], 2, axis=1)
    x = np.nan_to_num(np.asarray(getattr(panel, field), dtype=float), nan=0.0)
    if field == "split_factor":
        return np.clip(0.1 * x, 0.0, 0.4)                    # factors of 1 to 4
    return np.clip(0.2 + 10.0 * x, 0.0, 0.4)                 # overnight and day_return: a few percent


class _Toy(IntradayStrategy):
    name = "toy"
    defaults: dict = {}
    symbols = ["AAA", "BBB"]


class _MoveSinceTheOpen(_Toy):
    """W[d, m] from the close of minute m-1 over the day's first open: bars 0 to m-1 only."""
    name = "honest_move_since_the_open"

    def weights(self, panel):
        W = np.zeros_like(panel.c)
        W[:, 1:, :] = _to_weight(100.0 * panel.c[:, :-1, :] / panel.o[:, :1, :])
        return _inside(W, panel)


class _RunningMeanOfTodaysBars(_Toy):
    """W[d, m] from the mean of every price field, and the total volume, of minutes 0 to m-1."""
    name = "honest_running_mean"

    def weights(self, panel):
        typical = (panel.o + panel.h + panel.l + panel.c + panel.vw) / 5.0
        seen = ~np.isnan(typical)
        mean_so_far = np.cumsum(np.where(seen, typical, 0.0), axis=1) / np.maximum(np.cumsum(seen, axis=1), 1)
        signal = mean_so_far * (1.0 + np.cumsum(panel.v, axis=1) / 1e7)
        W = np.zeros_like(panel.c)
        W[:, 1:, :] = _to_weight(signal[:, :-1, :], 1000.0)
        return _inside(W, panel)


class _PxOfTheMinuteBefore(_Toy):
    """W[d, m] from the helper px() at m-1: the last trade a rule can have seen."""
    name = "honest_px_of_the_minute_before"

    def weights(self, panel):
        px = panel.px()
        W = np.zeros_like(px)
        W[:, 1:, :] = _to_weight(px[:, :-1, :])
        return _inside(W, panel)


class _YesterdaysNumbers(_Toy):
    """Every minute of day d, minute 0 included, from day d-1: its last traded price (px() at its last
    minute), its overnight return, its day return and its aux value; and from today's own split factor."""
    name = "honest_yesterdays_numbers"

    def weights(self, panel):
        last = panel.px()[np.arange(len(panel.days)), np.asarray(panel.n_minutes) - 1, :]
        vix = panel.aux["VIX"].to_numpy(dtype=float)
        own = last * (1.0 + panel.overnight) * (1.0 + panel.day_return) * (vix[:, None] / 20.0)
        previous = np.full_like(own, np.nan)
        previous[1:] = own[:-1]
        return _inside(_all_day(_to_weight(previous * panel.split_factor, 2400.0)), panel)


class _YesterdaysLastPriceByTheHelper(_Toy):
    """Yesterday's last price is history, but this rule gets it from last_price(), which a rule cannot read."""
    name = "yesterdays_last_price_by_the_helper"

    def weights(self, panel):
        last = panel.last_price()
        previous = np.full_like(last, np.nan)
        previous[1:] = last[:-1]
        return _inside(_all_day(_to_weight(previous)), panel)


class _OvernightAfterEachSymbolsFirstTrade(_Toy):
    """Each symbol on its own overnight return, from the minute after its own first trade of the day
    (worked out from the bars before each minute)."""
    name = "honest_overnight_after_the_first_trade"

    def weights(self, panel):
        traded = (~np.isnan(panel.c)).astype(int)
        traded_before = np.zeros_like(traded)
        traded_before[:, 1:, :] = np.cumsum(traded, axis=1)[:, :-1, :]
        return _inside(np.where(traded_before > 0, _all_day(_daily_weight(panel, "overnight")), 0.0), panel)


class _OvernightInMinuteZero(_Toy):
    """Holds minute 0 on the day's own overnight return: the open is not known before the opening trade."""
    name = "cheat_overnight_in_minute_zero"

    def weights(self, panel):
        W = np.zeros_like(panel.c)
        W[:, 0, :] = _daily_weight(panel, "overnight")
        return W


def _overnight_from(first_minute, of_symbol=None):
    """Holds from `first_minute` to the close on the day's own overnight return: each symbol on its own,
    or (of_symbol given) both symbols on that one symbol's."""
    class _OvernightFrom(_Toy):
        name = f"overnight_from_minute_{first_minute}_of_{'each' if of_symbol is None else of_symbol}"

        def weights(self, panel):
            w = _daily_weight(panel, "overnight")
            if of_symbol is not None:
                w = np.repeat(w[:, [of_symbol]], 2, axis=1)
            W = _all_day(w)
            W[:, :first_minute, :] = 0.0
            return _inside(W, panel)
    return _OvernightFrom()


def _all_day_on(field, lag):
    """Holds all day, minute 0 included, on a daily field (overnight, day_return, split_factor or the aux
    series VIX): the same day's (lag 0), the day before's (lag 1) or the next day's (lag -1)."""
    class _AllDayOn(_Toy):
        name = f"all_day_on_{field}_lag_{lag}"

        def weights(self, panel):
            own = _daily_weight(panel, field)
            used = np.zeros_like(own)
            if lag == 0:
                used = own
            elif lag > 0:
                used[lag:] = own[:-lag]
            else:
                used[:lag] = own[-lag:]
            return _inside(_all_day(used), panel)
    return _AllDayOn()


def _on_known_days(flag_name, days_ahead=0):
    """Holds 30% of AAA all day when the calendar flags that day (days_ahead=0) or the session after it
    (days_ahead=1). The calendar is public in advance."""
    class _OnKnownDays(_Toy):
        name = f"honest_on_{flag_name}_days_ahead_{days_ahead}"

        def weights(self, panel):
            flag = panel.known[flag_name].to_numpy(dtype=float) == 1.0
            if days_ahead:
                flag = np.r_[flag[days_ahead:], np.zeros(days_ahead, dtype=bool)]
            W = np.zeros_like(panel.c)
            W[flag, :, 0] = 0.3
            return _inside(W, panel)
    return _OnKnownDays()


class _TomorrowsFirstPrice(_Toy):
    """All day on the next day's first open."""
    name = "cheat_tomorrows_first_price"

    def weights(self, panel):
        nxt = np.full_like(panel.o[:, 0, :], np.nan)
        nxt[:-1] = panel.o[1:, 0, :]
        return _inside(_all_day(_to_weight(nxt)), panel)


class _TodaysLastPrice(_Toy):
    """All day on last_price(), the engine's end-of-day price, which a rule cannot read."""
    name = "cheat_todays_last_price"

    def weights(self, panel):
        return _inside(_all_day(_to_weight(panel.last_price())), panel)


class _PxOfThisMinute(_Toy):
    """W[d, m] from px() at m, which already holds minute m's own close."""
    name = "cheat_px_of_this_minute"

    def weights(self, panel):
        return _inside(_to_weight(panel.px()), panel)


class _FillPriceOfTheMinuteBefore(_Toy):
    """W[d, m] from fill_open() at m-1, which a rule cannot read: before the day's first trade it is the
    open of a LATER minute (the order waits)."""
    name = "fill_price_of_the_minute_before"

    def weights(self, panel):
        F = panel.fill_open()
        W = np.zeros_like(F)
        W[:, 1:, :] = _to_weight(F[:, :-1, :])
        return _inside(W, panel)


class _TradedThisMinute(_Toy):
    """Holds 30% in every minute that has a trade: it reads whether minute m's own bar exists. Only the
    blanking pass can show this (multiplying a price never makes it missing)."""
    name = "cheat_traded_this_minute"

    def weights(self, panel):
        return _inside(np.where(np.isnan(panel.c), 0.0, 0.3), panel)


class _CarriedPriceOfThisMinute(_Toy):
    """From minute 1 on, W[d, m] from px() at m: the last trade up to and including minute m. When the
    price never moves, blanking minute m changes nothing (the old price is carried forward); only
    multiplying the prices shows that the rule read minute m."""
    name = "cheat_carried_price_of_this_minute"

    def weights(self, panel):
        W = _to_weight(panel.px())
        W[:, 0, :] = 0.0
        return _inside(W, panel)


def _skips_late_openers(how):
    """Holds 30% of each symbol all day, from minute 0, but stays out all day of a symbol whose first trade
    of the day comes after minute 0. At minute 0 nobody knows that yet. `how` is where the rule gets the
    first trade from: "helper" (first_trade_minute(), -1 for a day with no trade) or "bars" (argmax over the
    day's bars, 0 for a day with no bar). "honest" is the allowed version: from minute 1, each symbol that
    has a bar in minute 0."""
    class _SkipsLateOpeners(_Toy):
        name = f"skips_late_openers_by_{how}"

        def weights(self, panel):
            if how == "honest":
                W = _all_day(np.where(np.isnan(panel.c[:, 0, :]), 0.0, 0.3))
                W[:, 0, :] = 0.0
                return _inside(W, panel)
            first = panel.first_trade_minute() if how == "helper" else np.argmax(~np.isnan(panel.c), axis=1)
            return _inside(_all_day(np.where(np.asarray(first) > 0, 0.0, 0.3)), panel)
    return _SkipsLateOpeners()


def _this_minutes(field, scale):
    """A rule whose weight in minute m reads minute m's own bar."""
    class _ThisMinutesBar(_Toy):
        name = f"cheat_this_minutes_{field}"

        def weights(self, panel):
            return _inside(_to_weight(getattr(panel, field), scale), panel)
    return _ThisMinutesBar()


def _one_minute_on_its_own_bar(minute):
    """Flat all day except one minute, which it holds on that minute's own close."""
    class _OneMinute(_Toy):
        name = f"cheat_minute_{minute}_on_its_own_bar"

        def weights(self, panel):
            W = np.zeros_like(panel.c)
            W[:, minute, :] = _to_weight(panel.c[:, minute, :])
            return _inside(W, panel)
    return _OneMinute()


def _late_in_the_day(start, source):
    """Flat until minute `start`, then holds to the close on the NEXT day's first open ("tomorrow") or on
    the day's own aux value ("aux")."""
    class _Late(_Toy):
        name = f"cheat_from_minute_{start}_on_{source}"

        def weights(self, panel):
            if source == "tomorrow":
                nxt = np.full_like(panel.o[:, 0, :], np.nan)
                nxt[:-1] = panel.o[1:, 0, :]
                w = _to_weight(nxt)
            else:
                w = _daily_weight(panel, "VIX")
            W = np.zeros_like(panel.c)
            W[:, start:, :] = w[:, None, :]
            return _inside(W, panel)
    return _Late()


def _scheduled(minutes, peek_at=None):
    """Re-decides at each listed minute and holds until the next one (the last holds to the close).
    Every decision reads the close of the minute before it, except the one at `peek_at`, which reads
    the close of its own minute."""
    minutes = list(minutes)

    class _Scheduled(_Toy):
        name = f"scheduled_{len(minutes)}_decisions" + ("" if peek_at is None else f"_peek_at_{peek_at}")

        def weights(self, panel):
            W = np.zeros_like(panel.c)
            for start, end in zip(minutes, minutes[1:] + [SLOTS]):
                seen = panel.c[:, start, :] if start == peek_at else panel.c[:, start - 1, :]
                W[:, start:end, :] = _to_weight(seen)[:, None, :]
            return _inside(W, panel)
    return _Scheduled()


def _every_minute(peek_at=None, only_symbol=None, warm_up=0, only_on=None):
    """Re-decides every minute from the close of the minute before. At minute `peek_at` (for one symbol
    only, if `only_symbol` is given) it reads that minute's own close instead.
        warm_up=k      holds nothing in the first k sessions of whatever panel it is given: it needs history
        only_on=name   holds only on the days flagged in panel.known[name]"""
    class _EveryMinute(_Toy):
        name = "every_minute" + ("" if peek_at is None else f"_peek_at_{peek_at}") + (
            "" if only_symbol is None else f"_symbol_{only_symbol}") + (
            "" if not warm_up else f"_after_{warm_up}_sessions") + ("" if only_on is None else f"_on_{only_on}_days")

        def weights(self, panel):
            W = np.zeros_like(panel.c)
            W[:, 1:, :] = _to_weight(panel.c[:, :-1, :])
            if peek_at is not None:
                cols = [0, 1] if only_symbol is None else [only_symbol]
                W[:, peek_at, cols] = _to_weight(panel.c[:, peek_at, cols])
            W[:warm_up] = 0.0
            if only_on is not None:
                W[panel.known[only_on].to_numpy(dtype=float) != 1.0] = 0.0
            return _inside(W, panel)
    return _EveryMinute()


SEEDS = (5, 11)                    # 5 is the default seed of the look-ahead test
MANY_SEEDS = (5, 11, 23, 31, 47, 59)       # for leaks that an unlucky draw of days or points would miss


def _check(strategy, panel, seed=5, deep_days=3):
    return leak.check(strategy, panel, n_points=12, deep_days=deep_days, seed=seed)


def _assert_passes(strategy, panel, seeds=SEEDS):
    for seed in seeds:
        out = _check(strategy, panel, seed)
        assert out["ok"], (strategy.name, seed, out["failures"])
        assert list(out["failures"]) == [] and int(out["points_tested"]) >= 1


def _assert_caught(strategy, panel, seeds=SEEDS):
    outs = {seed: _check(strategy, panel, seed) for seed in seeds}
    missed = [seed for seed, out in outs.items() if out["ok"]]
    assert not missed, f"{strategy.name} passed the look-ahead test with seeds {missed} (of {len(seeds)} tried)"
    assert all(len(out["failures"]) >= 1 for out in outs.values())


def _refused(strategy, panel, seeds=SEEDS) -> bool:
    """For a rule that calls fill_open() or last_price(): the look-ahead test hands rules a view on which
    those two raise RuntimeError, so it must either report a failure or let that error out. Never pass."""
    for seed in seeds:
        try:
            out = _check(strategy, panel, seed)
        except RuntimeError:
            continue
        if out["ok"] or len(out["failures"]) < 1:
            return False
    return True


def test_honest_rules_pass_the_look_ahead_test():
    p = _random_minute_panel()
    for strategy in (_MoveSinceTheOpen(), _RunningMeanOfTodaysBars(), _PxOfTheMinuteBefore(), _YesterdaysNumbers()):
        _assert_passes(strategy, p)
    out = leak.check(_MoveSinceTheOpen(), p)                 # the defaults (12 points, 3 deep days, seed 5)
    assert out["ok"] and {"ok", "failures", "points_tested"} <= set(out)


def test_the_look_ahead_test_tries_every_minute_of_three_whole_days():
    p = _random_minute_panel()                               # six sessions of 40 minutes
    rule = _scheduled([10, 30])                              # held from minute 10 every day: two decisions a day
    out = leak.check(rule, p)
    assert out["ok"] and int(out["points_tested"]) >= 3 * 40         # every minute of three whole days, at least
    one = leak.check(rule, p, n_points=12, deep_days=1, max_change_points=3000, seed=5)
    assert one["ok"] and 40 <= int(one["points_tested"]) < int(out["points_tested"])


def test_the_look_ahead_test_reports_how_many_of_the_rules_decisions_it_tried():
    p = _random_minute_panel(n_days=16)                      # sixteen sessions of 40 minutes
    keys = {"ok", "failures", "points_tested", "change_points_total", "change_points_tested"}
    # a change point is a (day, minute) at which the weight differs from the minute before (0 before minute 0)
    for rule, a_day in ((_decides_at_30(), 1),               # in at minute 30, held to the close
                        (_scheduled([5, 20, 33]), 3),        # three decisions a day
                        (_every_minute(), 39),               # every minute from minute 1
                        (_all_day_on("split_factor", lag=0), 1)):    # held all day: the only change is at minute 0
        out = leak.check(rule, p)
        assert keys <= set(out) and out["ok"], (rule.name, out["failures"])
        assert out["change_points_total"] == 16 * a_day, rule.name
        assert out["change_points_tested"] == 16 * a_day, rule.name          # under the cap: every one is tried
    one_day = leak.check(_every_minute(only_on="rare"), p)   # holds on one day only
    assert one_day["ok"] and one_day["change_points_total"] == one_day["change_points_tested"] == 39
    capped = leak.check(_every_minute(), p, n_points=12, deep_days=3, max_change_points=50, seed=5)
    assert capped["ok"] and capped["change_points_total"] == 16 * 39
    assert capped["change_points_tested"] == 50              # more than the cap: that many are drawn, and it says so


def test_a_rule_that_reads_the_current_minutes_own_bar_is_caught():
    p = _random_minute_panel()
    _assert_caught(_this_minutes("c", 500.0), p)             # the minute's own close
    for field, scale in (("o", 500.0), ("h", 500.0), ("l", 500.0), ("vw", 500.0), ("v", 25000.0)):
        _assert_caught(_this_minutes(field, scale), p)       # every other observed field is just as unknown
    _assert_caught(_PxOfThisMinute(), p)                     # px() at m is the close of m in disguise
    assert not leak.check(_this_minutes("c", 500.0), p)["ok"]        # and with the defaults


def test_a_rule_that_calls_the_engines_two_helpers_cannot_pass_the_look_ahead_test():
    p = _random_minute_panel()                               # every symbol trades from minute 0 on every day
    # Here fill_open() at m-1 is only the open of minute m-1, and yesterday's last price is history: corrupting
    # the future changes neither. They are refused all the same, because rules get the for_rules() view.
    assert _refused(_FillPriceOfTheMinuteBefore(), p)
    assert _refused(_YesterdaysLastPriceByTheHelper(), p)
    assert _refused(_TodaysLastPrice(), p)
    assert _refused(_FillPriceOfTheMinuteBefore(), _random_minute_panel(first_trade=(3, 3)))
    _assert_passes(_YesterdaysNumbers(), p)                  # yesterday's last price through px(): fine


def test_a_rule_that_reads_the_next_day_is_caught():
    p = _random_minute_panel()
    _assert_caught(_TomorrowsFirstPrice(), p)
    for field in ("overnight", "day_return", "split_factor", "VIX"):
        _assert_caught(_all_day_on(field, lag=-1), p)


def test_the_days_own_day_return_is_off_limits_that_day_and_free_the_day_after():
    p = _random_minute_panel()
    _assert_caught(_all_day_on("day_return", lag=0), p)      # day d's close-to-close return is not known on day d
    _assert_passes(_all_day_on("day_return", lag=1), p)      # yesterday's is history
    _assert_passes(_all_day_on("overnight", lag=1), p)


def test_the_days_own_aux_value_is_off_limits_that_day_and_free_the_day_after():
    p = _random_minute_panel()
    _assert_caught(_all_day_on("VIX", lag=0), p)             # aux[name][d] is day d's own closing value
    _assert_passes(_all_day_on("VIX", lag=1), p)


def test_the_split_factor_so_far_is_free_on_the_day_and_tomorrows_is_not():
    p = _random_minute_panel()
    _assert_passes(_all_day_on("split_factor", lag=0), p)    # splits so far: a split's date is announced in advance
    _assert_passes(_all_day_on("split_factor", lag=1), p)
    _assert_caught(_all_day_on("split_factor", lag=-1), p)   # tomorrow's factor says whether a split comes tomorrow


def test_the_days_own_overnight_return_is_off_limits_in_minute_0():
    p = _random_minute_panel()
    _assert_caught(_OvernightInMinuteZero(), p)
    _assert_caught(_all_day_on("overnight", lag=0), p)       # all day, so minute 0 too
    assert not leak.check(_OvernightInMinuteZero(), p)["ok"]         # and with the defaults


def test_the_days_own_overnight_return_is_allowed_once_the_symbol_has_traded():
    p = _random_minute_panel()                               # both symbols trade in minute 0
    _assert_passes(_overnight_from(1), p)
    _assert_passes(_OvernightAfterEachSymbolsFirstTrade(), p)


def test_the_overnight_return_waits_for_the_symbols_own_first_trade():
    late = _random_minute_panel(first_trade=(3, 3))          # the first trade of both symbols is at minute 3
    for first_minute in (1, 2, 3):
        _assert_caught(_overnight_from(first_minute), late)  # the open has not printed yet
    for first_minute in (4, 5):
        _assert_passes(_overnight_from(first_minute), late)  # from the minute after the first trade
    _assert_passes(_OvernightAfterEachSymbolsFirstTrade(), late)

    mixed = _random_minute_panel(first_trade=(0, 3))         # AAA trades from minute 0, BBB from minute 3
    _assert_caught(_overnight_from(1), mixed)                # BBB is held on its own overnight too early
    _assert_caught(_overnight_from(1, of_symbol=1), mixed)   # both held on BBB's overnight too early
    _assert_passes(_overnight_from(1, of_symbol=0), mixed)   # both held on AAA's overnight: AAA has opened
    _assert_passes(_overnight_from(4, of_symbol=1), mixed)
    _assert_passes(_OvernightAfterEachSymbolsFirstTrade(), mixed)


def test_the_overnight_return_of_a_symbol_with_no_trade_that_day_is_never_free():
    p = _random_minute_panel()
    for field in (p.o, p.h, p.l, p.c, p.vw):
        field[:, :, 1] = np.nan                              # BBB has an overnight return but no trade, on every day
    p.v[:, :, 1] = 0.0
    assert p.first_trade_minute()[:, 1].tolist() == [-1] * 6
    _assert_caught(_overnight_from(1, of_symbol=1), p)       # "only from the minute after symbol i's first trade"
    _assert_passes(_overnight_from(1, of_symbol=0), p)       # AAA trades from minute 0: its overnight is free
    _assert_passes(_OvernightAfterEachSymbolsFirstTrade(), p)


def test_the_calendar_of_known_days_may_be_read_on_the_day_and_ahead_of_it():
    p = _random_minute_panel()
    _assert_passes(_on_known_days("fomc"), p)                # holds only on days flagged fomc == 1
    _assert_passes(_on_known_days("fomc", days_ahead=1), p)  # the day before: later days are public too
    assert leak.check(_on_known_days("fomc"), p)["ok"]


def test_both_kinds_of_corruption_are_tried():
    # only blanking can show a rule that reads whether this minute has a trade at all
    _assert_caught(_TradedThisMinute(), _random_minute_panel())
    # only multiplying can show a rule that reads this minute's price on a day when the price never moves
    _assert_caught(_CarriedPriceOfThisMinute(), _random_minute_panel(flat=True))


def test_a_rule_that_sits_out_a_day_because_of_what_comes_later_that_day_is_caught():
    """On one day of sixteen both symbols open late (first trade at minute 5). The rule stays out of a
    symbol all day, from minute 0, when its first trade comes after minute 0: it knows at 09:30 that the
    open will be late. On that day it holds nothing, so the day has no weight change to try and no whole
    day is drawn from it. On the other days neither corruption can make the open look late: multiplying
    prices moves no bar, and with every later bar blanked the rule reads "no late open" (-1 from the helper,
    0 from argmax). So a test that follows section 3 to the letter sees it only if a random point lands in
    the first minutes of that one day. The information rule ("the observed bars of day d for minutes 0 to
    m-1 only") has no exception for a decision to stay out."""
    p = _random_minute_panel(n_days=16)
    late = int(np.argmax(p.known["rare"].to_numpy()))
    for field in (p.o, p.h, p.l, p.c, p.vw):
        field[late, :5, :] = np.nan
    p.v[late, :5, :] = 0.0
    assert p.first_trade_minute()[late].tolist() == [5, 5]
    assert not np.asarray(_skips_late_openers("bars").weights(p))[late].any()        # out all day, from minute 0
    assert np.asarray(_skips_late_openers("bars").weights(p))[late - 1, 0].sum() == pytest.approx(0.6)
    _assert_passes(_skips_late_openers("honest"), p)         # from minute 1, on the bar of minute 0: allowed
    _assert_caught(_skips_late_openers("bars"), p, MANY_SEEDS)
    # the same rule through the panel's own helper: caught, or refused if rules may not call the helper
    assert _refused(_skips_late_openers("helper"), p, MANY_SEEDS)


def test_gaps_in_the_data_do_not_trip_honest_rules_or_hide_cheats():
    p = _random_minute_panel(gaps=True)                      # missing bars, late starts, a silent day, a short day
    for strategy in (_MoveSinceTheOpen(), _RunningMeanOfTodaysBars(), _PxOfTheMinuteBefore(), _YesterdaysNumbers(),
                     _OvernightAfterEachSymbolsFirstTrade(), _on_known_days("fomc")):
        _assert_passes(strategy, p)
    for strategy in (_this_minutes("c", 500.0), _PxOfThisMinute(), _OvernightInMinuteZero(), _overnight_from(1),
                     _all_day_on("VIX", lag=0)):
        _assert_caught(strategy, p)                          # AAA is silent until minute 3 at the earliest
    assert _refused(_TodaysLastPrice(), p) and _refused(_FillPriceOfTheMinuteBefore(), p)


def test_the_look_ahead_test_leaves_the_panel_it_was_given_untouched():
    p = _random_minute_panel()
    arrays = ("o", "h", "l", "c", "vw", "v", "overnight", "day_return", "split_factor", "n_minutes")
    before = {name: getattr(p, name).copy() for name in arrays}
    vix, fomc = p.aux["VIX"].copy(), p.known["fomc"].copy()
    leak.check(_this_minutes("c", 500.0), p)                 # one that fails
    leak.check(_MoveSinceTheOpen(), p)                       # one that passes
    for name, saved in before.items():
        np.testing.assert_array_equal(getattr(p, name), saved)       # the corruption happened in a copy
    assert list(p.aux) == ["VIX"] and p.aux["VIX"].equals(vix)
    assert sorted(p.known) == ["fomc", "rare"] and p.known["fomc"].equals(fomc)


def test_a_single_decision_minute_that_reads_its_own_bar_is_caught():
    p = _random_minute_panel(minutes=130)
    _assert_passes(_scheduled([100]), p)                     # decides at minute 100 on the bar of minute 99: allowed
    _assert_caught(_scheduled([100], peek_at=100), p)        # decides at minute 100 on the bar of minute 100
    _assert_caught(_one_minute_on_its_own_bar(45), p)
    assert not leak.check(_scheduled([100], peek_at=100), p)["ok"]   # and with the defaults


def test_a_late_day_holding_that_reads_tomorrow_or_todays_aux_is_caught():
    p = _random_minute_panel(minutes=130)
    _assert_caught(_late_in_the_day(100, "tomorrow"), p)
    _assert_caught(_late_in_the_day(120, "aux"), p)


def test_one_peeking_decision_among_a_few_is_caught():
    """Two, three or four scheduled decisions a day; exactly one of them reads the bar of its own minute,
    the others read the bar before.

    Such a rule can only be shown up at the exact minute of the peeking decision. Random points cannot
    promise to land there; trying every minute of whole days (version 1.1) does, whatever the seed."""
    p = _random_minute_panel(minutes=130)
    for minutes in ([10, 120], [10, 65, 120], [10, 47, 83, 120]):
        _assert_passes(_scheduled(minutes), p, seeds=(5,))   # all decisions honest: must pass
        for peek_at in minutes:
            _assert_caught(_scheduled(minutes, peek_at=peek_at), p)
    assert not leak.check(_scheduled([10, 65, 120], peek_at=10), p)["ok"]    # and with the defaults


def test_one_peeking_decision_out_of_twelve_is_caught():
    """Re-decided every ten minutes, twelve times a day; one decision reads its own minute's bar."""
    p = _random_minute_panel(minutes=130)
    every_ten = list(range(10, 130, 10))                     # 10, 20, ..., 120
    _assert_passes(_scheduled(every_ten), p, seeds=(5,))
    for peek_at in (10, 70, 120):
        _assert_caught(_scheduled(every_ten, peek_at=peek_at), p)
    assert not leak.check(_scheduled(every_ten, peek_at=10), p)["ok"]        # and with the defaults


def test_one_peeking_minute_in_a_rule_that_re_decides_every_minute_is_caught():
    """The hardest case: the weight changes every minute, honestly, except at one minute of the day.
    Nothing short of trying every minute of some day can show it. Full 390-minute sessions here."""
    p = _random_minute_panel(n_days=3, minutes=390)
    _assert_passes(_every_minute(), p, seeds=(5,))
    _assert_caught(_every_minute(peek_at=240), p)
    _assert_caught(_every_minute(peek_at=240, only_symbol=1), p)     # one symbol of the two
    assert not leak.check(_every_minute(peek_at=240), p)["ok"]       # and with the defaults


def test_a_peeking_rule_that_holds_on_few_days_is_still_caught():
    """Sixteen sessions; the rule holds on one of them only (the day flagged "rare") and peeks at one
    minute of it. The whole days that get swept are drawn from the days on which the rule holds
    something, so that one day is swept. Drawn from all sixteen it would mostly be missed."""
    p = _random_minute_panel(n_days=16)
    assert int(p.known["rare"].sum()) == 1
    _assert_passes(_every_minute(only_on="rare"), p)
    _assert_caught(_every_minute(peek_at=24, only_on="rare"), p, MANY_SEEDS)
    assert not leak.check(_every_minute(peek_at=24, only_on="rare"), p)["ok"]


def _decides_at_30(peek_on=None):
    """In at minute 30 every day and held to the close, on the bar of minute 29. On the days flagged in
    panel.known[peek_on] the same decision reads the bar of minute 30 itself."""
    class _DecidesAt30(_Toy):
        name = "decides_at_30" + ("" if peek_on is None else f"_peeks_on_{peek_on}_days")

        def weights(self, panel):
            seen = panel.c[:, 29, :].copy()
            if peek_on is not None:
                flagged = panel.known[peek_on].to_numpy(dtype=float) == 1.0
                seen[flagged] = panel.c[flagged, 30, :]
            W = np.zeros_like(panel.c)
            W[:, 30:, :] = _to_weight(seen)[:, None, :]
            return _inside(W, panel)
    return _DecidesAt30()


def test_a_peek_on_one_day_in_sixteen_at_the_usual_decision_minute_is_still_caught():
    """The rule trades every day and is honest on fifteen days of sixteen. On the one flagged day (think of
    a branch for announcement days) the same decision reads its own minute's bar. Only that day, at that
    minute, can show it; three whole days drawn at random from the sixteen will mostly not include it.
    It is caught because every point at which the rule's weight changes is tried, on every day (one
    decision a day here: sixteen points)."""
    p = _random_minute_panel(n_days=16)
    _assert_passes(_decides_at_30(), p)
    _assert_caught(_decides_at_30(peek_on="fomc"), p)        # one day in three peeks: three whole days find it
    _assert_caught(_decides_at_30(peek_on="rare"), p, MANY_SEEDS)
    assert not leak.check(_decides_at_30(peek_on="rare"), p)["ok"]


def test_a_rule_that_needs_a_long_history_passes_when_it_is_honest():
    p = _random_minute_panel(n_days=104)
    rule = _every_minute(warm_up=100)                        # nothing in its first 100 sessions, then every minute
    assert np.asarray(rule.weights(p))[100:].any() and not np.asarray(rule.weights(p))[:100].any()
    _assert_passes(rule, p, seeds=(5,))
    out = leak.check(rule, p)                                # four days of 39 decisions, all tried
    assert out["change_points_total"] == out["change_points_tested"] == 4 * 39


def test_a_peeking_rule_that_needs_a_long_history_is_still_caught():
    """The same rule, peeking at minute 24. On a short panel (80 sessions of history) it holds nothing, so
    a test that only looked there would try an empty rule. The short panel may be used only when the rule
    gives the same weights on it; otherwise the point is tried with the whole history."""
    p = _random_minute_panel(n_days=104)
    _assert_caught(_every_minute(peek_at=24, warm_up=100), p, (5, 11, 23))
    assert not leak.check(_every_minute(peek_at=24, warm_up=100), p)["ok"]


# ---------------------------------------------------------------- section 9: coin-flip twins
def _calendar_panel() -> MinutePanel:
    """Real session lengths: 25 sessions of 2024 (two close at 13:00) and 6 of 2025. One trade at each open."""
    days = cal.sessions("2024-11-25", "2025-01-10")
    early = [cal.is_early_close(d) for d in days]
    assert [str(d.date()) for d, e in zip(days, early) if e] == ["2024-11-29", "2024-12-24"]
    assert list(days.year).count(2024) == 25 and list(days.year).count(2025) == 6
    n_minutes = [210 if e else 390 for e in early]
    return _panel(days, {s: [[100.0] for _ in days] for s in ("AAA", "BBB")}, n_minutes)


def _one_pattern_per_day(panel) -> np.ndarray:
    """A different, recognisable pattern on every day; full sessions also hold after minute 210."""
    W = np.zeros((len(panel.days), SLOTS, 2))
    for d in range(len(panel.days)):
        W[d, 3 + 5 * d, 0] = (d + 1) / 100.0
        W[d, 215 + 5 * d if panel.n_minutes[d] == 390 else 100 + d, 1] = 0.3 + (d + 1) / 200.0
    return W


def _same_patterns(twin, original, days) -> bool:
    """The same whole-day patterns (every symbol together), dealt out over the same days."""
    return sorted(twin[d].tobytes() for d in days) == sorted(original[d].tobytes() for d in days)


def test_day_shuffle_deals_patterns_among_sessions_of_the_same_year_and_the_same_length():
    p = _calendar_panel()
    W = _one_pattern_per_day(p)
    before = W.copy()
    years, lengths = np.asarray(p.days.year), np.asarray(p.n_minutes)
    groups = {(2024, 390): 23, (2024, 210): 2, (2025, 390): 6}       # sessions in each year and length
    moved = {group: False for group in groups}
    for seed in range(20):
        T = twins.day_shuffle(W, p, np.random.default_rng(seed))
        assert T.shape == W.shape
        np.testing.assert_array_equal(W, before)             # the rule's own weights are not touched
        for (year, length), size in groups.items():
            idx = np.where((years == year) & (lengths == length))[0]
            assert len(idx) == size
            assert _same_patterns(T, W, idx), f"patterns left the {length}-minute sessions of {year}"
            moved[(year, length)] |= any(not np.array_equal(T[d], W[d]) for d in idx)
        run_intraday(T, p)                                   # and the twin is a valid set of weights
    assert all(moved.values()), moved                        # each group is shuffled, the two early closes included


def test_day_shuffle_keeps_made_up_short_sessions_within_their_own_length():
    n_minutes = [6, 4] * 6                                   # twelve sessions of March 2024
    p = _panel(_sessions(12), {"AAA": [[100.0] * n for n in n_minutes]}, n_minutes)
    W = np.zeros((12, SLOTS, 1))
    for d, n in enumerate(n_minutes):
        W[d, n - 1, 0] = (d + 1) / 20.0                      # the last minute of each day, a different weight each day
    long_days, short_days = list(range(0, 12, 2)), list(range(1, 12, 2))
    moved = False
    for seed in range(5):
        T = twins.day_shuffle(W, p, np.random.default_rng(seed))
        assert _same_patterns(T, W, long_days) and _same_patterns(T, W, short_days)
        assert not T[short_days, 4:, :].any()                # no 6-minute pattern landed on a 4-minute day
        run_intraday(T, p)
        moved |= not np.array_equal(T, W)
    assert moved


def test_day_shuffle_is_a_thorough_shuffle_not_a_nudge():
    p = _calendar_panel()
    W = _one_pattern_per_day(p)
    full_2024 = [d for d in range(len(p.days)) if p.n_minutes[d] == 390 and p.days[d].year == 2024]     # 23 sessions
    first, landed_on, left_in_place = W[full_2024[0]].tobytes(), set(), 0
    for seed in range(100):
        T = twins.day_shuffle(W, p, np.random.default_rng(seed))
        landed_on |= {d for d in full_2024 if T[d].tobytes() == first}
        left_in_place += sum(T[d].tobytes() == W[d].tobytes() for d in full_2024)
    # a random permutation of 23 leaves one pattern in place on average, and over 100 twins sends the first
    # pattern to nearly every one of the 23 days (22 or 23 of them, typically)
    assert left_in_place / 100 < 3.0, left_in_place
    assert len(landed_on) >= 18, sorted(landed_on)


def _shift_case(n_minutes):
    p = _panel(_sessions(len(n_minutes)), {s: [[100.0] * n for n in n_minutes] for s in ("AAA", "BBB")}, n_minutes)
    W = np.zeros((len(n_minutes), SLOTS, 2))
    W[:, 0, 0], W[:, 1, 0], W[:, 2, 1] = 0.2, 0.3, 0.4       # AAA in minutes 0 and 1, then BBB in minute 2
    return p, W


def _rotations(original, twin, n):
    """Every k for which moving the first n minutes of `original` k minutes later, around the end, gives `twin`."""
    return [k for k in range(n) if np.array_equal(np.roll(original[:n], k, axis=0), twin[:n])]


def test_time_shift_keeps_each_days_minute_weights_inside_its_own_session():
    n_minutes = [6, 4, 5, 6, 6, 4, 5, 6, 5, 4, 6, 5]
    p, W = _shift_case(n_minutes)
    before = W.copy()
    changed = False
    for seed in range(5):
        T = twins.time_shift(W, p, np.random.default_rng(seed))
        assert T.shape == W.shape
        np.testing.assert_array_equal(W, before)
        for d, n in enumerate(n_minutes):
            assert not T[d, n:, :].any(), "weight beyond the session's last minute"
            # the same multiset of minute weights, the two symbols kept together minute by minute
            assert sorted(map(tuple, T[d, :n, :])) == sorted(map(tuple, W[d, :n, :]))
            assert len(_rotations(W[d], T[d], n)) == 1, "each day's pattern is rotated inside its own length"
        changed |= not np.array_equal(T, W)
        run_intraday(T, p)                                   # a valid set of weights
    assert changed


def test_time_shift_draws_a_different_shift_for_each_day():
    p, W = _shift_case([6] * 12)
    for seed in range(5):
        T = twins.time_shift(W, p, np.random.default_rng(seed))
        shifts = [_rotations(W[d], T[d], 6) for d in range(12)]
        assert all(len(k) == 1 for k in shifts)
        assert len({k[0] for k in shifts}) > 1, "one shift for the whole panel is not a shift per day"


def test_time_shift_draws_evenly_from_zero_to_the_last_minute():
    p, W = _shift_case([6] * 12)
    counts = {k: 0 for k in range(6)}
    for seed in range(50):
        T = twins.time_shift(W, p, np.random.default_rng(seed))
        for d in range(12):
            counts[_rotations(W[d], T[d], 6)[0]] += 1
    # 600 day-shifts, drawn evenly from 0 to 5: each value turns up about 100 times, give or take 10.
    # Far outside 50 to 200 means it is not an even draw (and 0, no shift at all, is one of the six).
    assert all(50 <= counts[k] <= 200 for k in range(6)), counts


def test_time_shift_on_real_session_lengths_never_reaches_past_an_early_close():
    p = _calendar_panel()
    W = np.zeros((len(p.days), SLOTS, 2))
    W[:, 200:210, 0] = 0.5                                   # the ten minutes before 13:00, every day
    for seed in range(3):
        T = twins.time_shift(W, p, np.random.default_rng(seed))
        for d, n in enumerate(p.n_minutes):
            assert not T[d, n:, :].any(), "weight beyond the session's last minute"
            assert len(_rotations(W[d], T[d], int(n))) == 1
        run_intraday(T, p)


def test_twins_draw_only_from_the_generator_they_are_given():
    p = _calendar_panel()
    W = _one_pattern_per_day(p)
    for make in (twins.day_shuffle, twins.time_shift):
        a = make(W, p, np.random.default_rng(7))
        b = make(W, p, np.random.default_rng(7))
        np.testing.assert_array_equal(a, b)                  # same generator state, same twin
        others = [make(W, p, np.random.default_rng(s)) for s in (8, 9, 10)]
        assert any(not np.array_equal(a, x) for x in others)


def _planted_days_case():
    """Thirty full sessions. Minute 2 gains 1% on the fifteen even days and loses 1% on the odd ones.
    The rule holds minute 2 on exactly the even days."""
    days = cal.sessions("2024-03-04", "2024-04-15")
    assert len(days) == 30 and not any(cal.is_early_close(d) for d in days)
    good = np.arange(30) % 2 == 0
    p = _panel(days, {"AAA": [[100.0, 100.0, 100.0, 101.0 if g else 99.0] for g in good]}, [390] * 30)
    W = np.zeros((30, SLOTS, 1))
    W[good, 2, 0] = 1.0
    return p, W


def _planted_minutes_case():
    """Thirty sessions of 6 minutes. On day d the price gains 1% during minute d % 6 and is flat otherwise.
    The rule holds exactly that minute."""
    bars, rows = [], []
    for d in range(30):
        k = d % 6
        bars.append([100.0] * 5 + [(100.0, 101.0)] if k == 5 else [100.0] * (k + 1) + [101.0] * (5 - k))
        rows.append([1.0 if m == k else 0.0 for m in range(6)])
    p = _panel(cal.sessions("2024-03-04", "2024-04-15"), {"AAA": bars}, [6] * 30)
    return p, _weights(p, {"AAA": rows})


def test_twin_test_finds_a_rule_that_picks_the_planted_days():
    p, W = _planted_days_case()
    out = twins.twin_test(W, p, IntradayCostModel(), "day_shuffle", n=99, seed=3)
    assert {"kind", "applicable", "actual_annual", "twin_mean_annual", "twin_p95_annual", "p_value", "percentile",
            "n_twins"} <= set(out)
    assert out["kind"] == "day_shuffle" and out["applicable"] and out["n_twins"] == 99
    # a twin matches the rule only if all fifteen patterns land on the fifteen good days: one chance in
    # 155 million. So no twin counts, and p = (1 + 0) / (1 + 99).
    assert out["p_value"] == pytest.approx(1 / 100)
    assert out["percentile"] == pytest.approx(100.0)         # every twin is strictly below the rule
    won = (1.01 - S100) * (1 - S100) - 1                     # a good day: +1%, less the entry and the exit
    assert out["actual_annual"] == pytest.approx(15 * won / 30 * 252, rel=1e-9)
    assert out["twin_mean_annual"] < out["twin_p95_annual"] < out["actual_annual"]


def test_twin_test_finds_a_rule_that_picks_the_planted_minutes():
    p, W = _planted_minutes_case()
    out = twins.twin_test(W, p, IntradayCostModel(), "time_shift", n=99, seed=3)
    assert out["kind"] == "time_shift" and out["applicable"] and out["n_twins"] == 99
    # a twin matches the rule only if all thirty days draw a shift of zero
    assert out["p_value"] == pytest.approx(1 / 100)
    assert out["percentile"] == pytest.approx(100.0)
    inside = (1.01 - S100) * (1 - S100) - 1                  # 25 days: exit cost in the next minute
    at_close = 0.01 - 2 * S100                               # 5 days hold the last minute: both costs there
    assert out["actual_annual"] == pytest.approx((25 * inside + 5 * at_close) / 30 * 252, rel=1e-9)
    assert out["twin_mean_annual"] < out["twin_p95_annual"] < out["actual_annual"]


def _alike_days_case():
    """Thirty sessions of 6 minutes, all alike: the price gains 1% during minute 2. The rule puts half the
    capital into minute 2 on the fifteen even days. Three twins made by hand:
        mirror   the same on the fifteen odd days: other weights, exactly the same return (a tie)
        better   all the capital into minute 2 on the even days
        worse    never trades
    """
    days = cal.sessions("2024-03-04", "2024-04-15")
    p = _panel(days, {"AAA": [[100.0, 100.0, 100.0, 101.0, 101.0, 101.0] for _ in days]}, [6] * 30)

    def hold(weight, first_day):
        W = np.zeros((30, SLOTS, 1))
        W[first_day::2, 2, 0] = weight
        return W

    return p, hold(0.5, 0), {"mirror": hold(0.5, 1), "better": hold(1.0, 0), "worse": np.zeros((30, SLOTS, 1))}


def _always(weights):
    """A custom twin that is the same weight array every time."""
    return lambda panel, rng: weights.copy()


def test_twin_p_value_percentile_mean_and_p95_by_hand():
    p, W, twin = _alike_days_case()
    costs = IntradayCostModel()
    half = (1 + 0.5 * 0.01 - 0.5 * S100) * (1 - 0.5 * S100) - 1      # a day of the rule: in at minute 2, out at 3
    whole = (1.01 - S100) * (1 - S100) - 1                           # a day of the better twin
    rule_annual = 15 * half / 30 * 252

    out = twins.twin_test(W, p, costs, "custom", n=9, seed=3, null_weights=_always(twin["worse"]))
    assert out["kind"] == "custom" and out["applicable"] and out["n_twins"] == 9
    assert out["actual_annual"] == pytest.approx(rule_annual, rel=1e-9)
    assert out["p_value"] == pytest.approx(1 / 10)           # (1 + 0) / (1 + 9)
    assert out["percentile"] == pytest.approx(100.0)         # all nine twins are strictly below the rule
    assert out["twin_mean_annual"] == pytest.approx(0.0, abs=1e-12) and out["twin_p95_annual"] == pytest.approx(0.0, abs=1e-12)

    out = twins.twin_test(W, p, costs, "custom", n=9, seed=3, null_weights=_always(twin["mirror"]))
    assert out["applicable"]                                 # the twins' weights are not the rule's
    assert out["p_value"] == pytest.approx(1.0)              # a tie is "at least" as good: (1 + 9) / (1 + 9)
    assert out["percentile"] == pytest.approx(0.0)           # ... and it is not "strictly below"
    assert out["twin_mean_annual"] == pytest.approx(rule_annual, rel=1e-9)
    assert out["twin_p95_annual"] == pytest.approx(rule_annual, rel=1e-9)

    calls = []

    def better_mirror_worse_in_turn(panel, rng):
        assert isinstance(rng, np.random.Generator) and len(panel.days) == 30
        calls.append(("better", "mirror", "worse")[len(calls) % 3])
        return twin[calls[-1]].copy()

    out = twins.twin_test(W, p, costs, "custom", n=9, seed=3, null_weights=better_mirror_worse_in_turn)
    assert len(calls) == 9                                   # one call supplies each twin
    assert out["p_value"] == pytest.approx(7 / 10)           # three better and three ties count: (1 + 6) / (1 + 9)
    assert out["percentile"] == pytest.approx(100 * 3 / 9)   # three of the nine are strictly below
    # the nine twins' annual means: three of 15 x whole / 30 x 252, three equal to the rule's, three zeros
    assert out["twin_mean_annual"] == pytest.approx((15 * whole / 30 * 252 + rule_annual + 0.0) / 3, rel=1e-9)
    assert out["twin_p95_annual"] == pytest.approx(15 * whole / 30 * 252, rel=1e-9)  # the top three are all "better"

    calls.clear()

    def one_better_then_worse(panel, rng):
        calls.append("better" if not calls else "worse")
        return twin[calls[-1]].copy()

    out = twins.twin_test(W, p, costs, "custom", n=40, seed=3, null_weights=one_better_then_worse)
    assert out["p_value"] == pytest.approx(2 / 41)           # one twin of forty is at least as good: (1 + 1) / (1 + 40)
    assert out["percentile"] == pytest.approx(100 * 39 / 40)
    assert out["twin_mean_annual"] == pytest.approx(15 * whole / 30 * 252 / 40, rel=1e-9)
    assert out["twin_p95_annual"] == pytest.approx(0.0, abs=1e-12)   # the 95th percentile of 39 zeros and one winner


def test_twin_test_charges_the_rule_and_every_twin_the_costs_it_was_given():
    p, W, twin = _alike_days_case()
    tenfold = IntradayCostModel().scaled(10)
    for costs in (_free(), tenfold):                         # the mirror twin must tie exactly under any costs
        out = twins.twin_test(W, p, costs, "custom", n=9, seed=3, null_weights=_always(twin["mirror"]))
        assert out["p_value"] == pytest.approx(1.0)
        assert out["twin_mean_annual"] == pytest.approx(out["actual_annual"], rel=1e-9)
    out = twins.twin_test(W, p, _free(), "custom", n=9, seed=3, null_weights=_always(twin["mirror"]))
    assert out["actual_annual"] == pytest.approx(15 * 0.005 / 30 * 252, rel=1e-9)    # 0.5% on 15 days of 30
    out = twins.twin_test(W, p, tenfold, "custom", n=9, seed=3, null_weights=_always(twin["mirror"]))
    costly = (1.005 - 5 * S100) * (1 - 5 * S100) - 1         # half the capital at ten times 0.85 bp, each way
    assert out["actual_annual"] == pytest.approx(15 * costly / 30 * 252, rel=1e-9)


def test_twin_test_gives_the_same_answer_for_the_same_seed():
    p, W = _planted_days_case()
    W = W.copy()
    W[1::2, 2, 0] = 0.5                                      # a rule with no skill: twins now land on both sides
    for kind in ("day_shuffle", "time_shift"):
        a = twins.twin_test(W, p, IntradayCostModel(), kind, n=30, seed=3)
        b = twins.twin_test(W, p, IntradayCostModel(), kind, n=30, seed=3)
        assert a["applicable"] and a["p_value"] == b["p_value"] and a["twin_mean_annual"] == b["twin_mean_annual"]
        assert 1 / 31 <= a["p_value"] <= 1.0


def _not_applicable(out) -> bool:
    return (not out["applicable"]) and math.isnan(out["p_value"]) and math.isnan(out["percentile"])


def test_a_rule_that_never_trades_has_no_twin_test():
    p, W = _planted_minutes_case()
    flat = np.zeros_like(W)
    for kind in ("day_shuffle", "time_shift"):
        assert _not_applicable(twins.twin_test(flat, p, IntradayCostModel(), kind, n=25, seed=3))
    assert _not_applicable(twins.twin_test(flat, p, IntradayCostModel(), "custom", n=25, seed=3,
                                           null_weights=_always(W)))


def test_twins_that_all_equal_the_rule_make_the_test_not_applicable():
    p, W, twin = _alike_days_case()
    costs = IntradayCostModel()
    every_day = np.zeros_like(W)
    every_day[:, 2, 0] = 0.5                                 # the same pattern every day: shuffling days changes nothing
    assert _not_applicable(twins.twin_test(every_day, p, costs, "day_shuffle", n=30, seed=3))
    all_day = np.zeros_like(W)
    all_day[::2, :6, 0] = 0.5                                # in the market all day: rotating the day changes nothing
    assert _not_applicable(twins.twin_test(all_day, p, costs, "time_shift", n=30, seed=3))
    assert _not_applicable(twins.twin_test(W, p, costs, "custom", n=30, seed=3, null_weights=_always(W)))
    # the same rules are testable by the other twin
    assert twins.twin_test(every_day, p, costs, "time_shift", n=30, seed=3)["applicable"]
    assert twins.twin_test(all_day, p, costs, "day_shuffle", n=30, seed=3)["applicable"]



def test_only_twenty_equal_twins_in_a_row_make_the_twin_test_not_applicable():
    p, W, twin = _alike_days_case()
    costs = IntradayCostModel()

    def the_rule_itself_then(other, first):
        """A custom twin: the rule's own weights for the first `first` calls, then `other`."""
        calls = []

        def supply(panel, rng):
            calls.append(1)
            return (W if len(calls) <= first else twin[other]).copy()
        return supply

    out = twins.twin_test(W, p, costs, "custom", n=30, seed=3, null_weights=the_rule_itself_then("worse", 19))
    assert out["applicable"]                                 # the twentieth twin differs: not ALL of the first twenty
    assert out["p_value"] == pytest.approx(20 / 31)          # the 19 copies tie, the 11 others are worse: (1 + 19) / 31
    assert out["percentile"] == pytest.approx(100 * 11 / 30)
    out = twins.twin_test(W, p, costs, "custom", n=30, seed=3, null_weights=the_rule_itself_then("mirror", 19))
    assert out["applicable"] and out["p_value"] == pytest.approx(1.0) and out["percentile"] == pytest.approx(0.0)
    out = twins.twin_test(W, p, costs, "custom", n=30, seed=3, null_weights=the_rule_itself_then("worse", 20))
    assert _not_applicable(out)                              # the first twenty all equal the rule

    # with fewer than twenty twins, "the first 20" means all of them
    assert _not_applicable(twins.twin_test(W, p, costs, "custom", n=9, seed=3, null_weights=_always(W)))
    every_day = np.zeros_like(W)
    every_day[:, 2, 0] = 0.5
    assert _not_applicable(twins.twin_test(every_day, p, costs, "day_shuffle", n=9, seed=3))
    out = twins.twin_test(W, p, costs, "custom", n=9, seed=3, null_weights=the_rule_itself_then("worse", 8))
    assert out["applicable"] and out["p_value"] == pytest.approx(9 / 10)     # eight copies tie, the ninth is worse
    assert out["percentile"] == pytest.approx(100 * 1 / 9)


def test_custom_twins_are_handed_the_rules_view_of_the_panel():
    p, W, twin = _alike_days_case()
    refused = []

    def nosy(panel, rng):
        for helper in ("fill_open", "last_price"):
            try:
                getattr(panel, helper)()
                refused.append(False)
            except RuntimeError:
                refused.append(True)
        assert panel.px().shape == (30, SLOTS, 1) and list(panel.symbols) == ["AAA"]     # the rest is there
        return twin["worse"].copy()

    out = twins.twin_test(W, p, IntradayCostModel(), "custom", n=5, seed=3, null_weights=nosy)
    assert len(refused) == 10 and all(refused)               # both helpers raised RuntimeError in every call
    assert out["applicable"] and out["p_value"] == pytest.approx(1 / 6)


def test_twin_test_refuses_a_kind_it_does_not_know():
    p, W = _planted_minutes_case()
    with pytest.raises(ValueError):
        twins.twin_test(W, p, IntradayCostModel(), "day_shufle", n=5, seed=3)       # a typo must not run something
    with pytest.raises(Exception):
        twins.twin_test(W, p, IntradayCostModel(), "custom", n=5, seed=3)           # custom, but nothing to call


# ---------------------------------------------------------------- sections 1 and 2: the panel built from the cache
def _write_minute_cache(folder, symbol, year, rows):
    """A made-up cache file <folder>/<SYMBOL>/<YYYY>.csv.gz with the columns of section 1."""
    (folder / symbol).mkdir(parents=True, exist_ok=True)
    lines = ["t,o,h,l,c,v,n,vw"] + [",".join(str(x) for x in row) for row in rows]
    with gzip.open(folder / symbol / f"{year}.csv.gz", "wt") as f:
        f.write("\n".join(lines) + "\n")


def _print(t, price):
    """A bar with a single trade."""
    return (t, price, price, price, price, 100, 1, price)


def _daily_file(dates, level, rows=None) -> pd.DataFrame:
    """A made-up daily file as qlab.data.store.load returns it: flat at `level`, except for the days in
    `rows` ({date: {column: value}}). No dividends, so adj_close is the close."""
    f = pd.DataFrame({"open": level, "high": level, "low": level, "close": level, "adj_close": level,
                      "volume": 1e6, "dividend": 0.0, "split": 0.0}, index=pd.DatetimeIndex(dates))
    for day, values in (rows or {}).items():
        for column, value in values.items():
            f.loc[pd.Timestamp(day), column] = value
            if column == "close":
                f.loc[pd.Timestamp(day), "adj_close"] = value
    return f


@pytest.fixture
def synthetic_cache(tmp_path, monkeypatch):
    """One made-up symbol, TST, in a temporary minute cache and a made-up daily store. No real data.

    Raw minute prices are near 100 on 2024-01-04; a 2-for-1 split takes effect on 2024-01-05 and halves
    them. The daily file is split-adjusted, as the lab's daily files are, so it is near 50 on both days.
    It is the only split in the daily file."""
    from qlab.data import minute as minute_data
    from qlab.data import store

    rows = [
        # Thursday 2024-01-04, winter time: 09:30 in New York is 14:30 UTC
        _print("2024-01-04T13:30:00Z", 91.0),                # 08:30 New York (it would be 09:30 in summer time)
        _print("2024-01-04T14:29:00Z", 92.0),                # 09:29: before the open
        ("2024-01-04T14:30:00Z", 100.0, 100.5, 99.5, 100.2, 1000, 10, 100.1),    # minute 0
        ("2024-01-04T14:31:00Z", 100.2, 100.4, 100.1, 100.3, 500, 5, 100.25),    # minute 1
        # nothing at 14:32: minute 2 has no trade
        ("2024-01-04T14:33:00Z", 100.4, 100.7, 100.4, 100.6, 300, 3, 100.5),     # minute 3
        ("2024-01-04T20:59:00Z", 101.0, 101.6, 100.9, 101.5, 800, 8, 101.2),     # minute 389: 15:59
        _print("2024-01-04T21:00:00Z", 102.0),               # the 16:00 bar with the closing print: not on the grid
        _print("2024-01-04T21:05:00Z", 103.0),               # after hours
        # Friday 2024-01-05: the split has taken effect
        ("2024-01-05T14:30:00Z", 50.1, 50.3, 50.0, 50.2, 2000, 20, 50.15),       # minute 0
        ("2024-01-05T20:59:00Z", 50.4, 50.6, 50.4, 50.5, 900, 9, 50.45),         # minute 389
        # Tuesday 2024-07-02, summer time: 09:30 in New York is 13:30 UTC
        _print("2024-07-02T13:29:00Z", 59.0),                # 09:29: before the open
        _print("2024-07-02T13:30:00Z", 60.0),                # minute 0
        _print("2024-07-02T14:30:00Z", 61.0),                # minute 60 (it would be minute 0 in winter time)
        _print("2024-07-02T19:59:00Z", 62.0),                # minute 389
        _print("2024-07-02T20:00:00Z", 63.0),                # 16:00: not on the grid
        _print("2024-07-02T20:59:00Z", 64.0),                # 16:59 (it would be minute 389 in winter time)
        # Wednesday 2024-07-03 closes at 13:00 New York, which is 17:00 UTC
        _print("2024-07-03T13:30:00Z", 65.0),                # minute 0
        _print("2024-07-03T16:59:00Z", 66.0),                # minute 209, the last
        _print("2024-07-03T17:00:00Z", 67.0),                # the 13:00 closing print: not on the grid
        _print("2024-07-03T19:59:00Z", 68.0),                # after hours on an early close
        # Friday 2024-11-29 closes at 13:00 New York, which is 18:00 UTC (winter time again)
        _print("2024-11-29T14:30:00Z", 70.0),                # minute 0
        _print("2024-11-29T17:59:00Z", 71.0),                # minute 209, the last
        _print("2024-11-29T18:00:00Z", 72.0),                # the 13:00 closing print: not on the grid
        _print("2024-11-29T20:59:00Z", 73.0),                # after hours on an early close
    ]
    _write_minute_cache(tmp_path, "TST", 2024, rows)
    monkeypatch.setattr(minute_data, "MINUTE_DIR", tmp_path)

    dates = cal.sessions("2023-12-01", "2024-12-31")
    daily = {
        "TST": _daily_file(dates, 50.0, {
            "2024-01-03": {"close": 49.5},
            "2024-01-04": {"open": 50.0, "high": 50.8, "low": 49.75, "close": 50.75},
            "2024-01-05": {"open": 50.1, "high": 50.6, "low": 50.0, "close": 50.5, "split": 2.0},
        }),
        "VIX": _daily_file(dates, 15.0, {"2024-01-04": {"close": 13.0}, "2024-01-05": {"close": 14.0}}),
        "^IRX": _daily_file(dates, 5.0),
    }

    def load(name):
        if name not in daily:
            raise KeyError(f"{name} is not in the made-up daily store")
        return daily[name].copy()

    monkeypatch.setattr(store, "load", load)
    return tmp_path


def _traded_minutes(panel, d):
    return [int(m) for m in np.where(~np.isnan(panel.c[d, :, 0]))[0]]


def test_build_minute_panel_puts_utc_bars_on_the_session_grid_in_winter_time(synthetic_cache):
    from qlab.intraday.panel import build_minute_panel
    p = build_minute_panel(["TST"], "2024-01-04", "2024-01-05")
    assert list(p.days) == list(cal.sessions("2024-01-04", "2024-01-05")) and list(p.symbols) == ["TST"]
    assert list(p.n_minutes) == [390, 390]
    assert p.o.shape == p.h.shape == p.l.shape == p.c.shape == p.vw.shape == p.v.shape == (2, SLOTS, 1)
    # 14:30 UTC is minute 0; the bars before the open, the 16:00 bar and the after-hours bar are not on the grid
    assert _traded_minutes(p, 0) == [0, 1, 3, 389]
    assert (p.o[0, 0, 0], p.h[0, 0, 0], p.l[0, 0, 0], p.c[0, 0, 0]) == (100.0, 100.5, 99.5, 100.2)
    assert p.v[0, 0, 0] == 1000.0 and p.vw[0, 0, 0] == 100.1
    assert p.c[0, 1, 0] == 100.3 and p.vw[0, 1, 0] == 100.25
    for field in (p.o, p.h, p.l, p.c, p.vw):
        assert np.isnan(field[0, 2, 0])                      # the missing minute stays missing
    assert p.v[0, 2, 0] == 0.0
    assert p.o[0, 3, 0] == 100.4 and p.o[0, 389, 0] == 101.0 and p.c[0, 389, 0] == 101.5
    assert p.last_price()[0, 0] == 101.5                     # the last trade of 15:59, not the 16:00 print (102)
    assert p.fill_open()[0, 2, 0] == 100.3                   # an order in the missing minute: the last trade so far
    assert _traded_minutes(p, 1) == [0, 389]
    assert p.o[1, 0, 0] == 50.1 and p.c[1, 389, 0] == 50.5
    np.testing.assert_array_equal(p.first_trade_minute(), [[0], [0]])


def test_build_minute_panel_takes_the_daily_fields_from_the_daily_store(synthetic_cache):
    from qlab.intraday.panel import build_minute_panel
    p = build_minute_panel(["TST"], "2024-01-04", "2024-01-05")
    # night: previous close to this open; day: close to close (total return; no dividend here)
    _close(p.overnight, [[50.0 / 49.5 - 1], [50.1 / 50.75 - 1]])
    _close(p.day_return, [[50.75 / 49.5 - 1], [50.5 / 50.75 - 1]])
    # the 2-for-1 split takes effect on the second day: splits so far are 1.0 before it and 2.0 from it on
    np.testing.assert_array_equal(p.split_factor, [[1.0], [2.0]])
    factor = p.split_factor
    # Thursday's last raw price on Friday's share basis: 101.5 x 1 / 2 = 50.75 ...
    assert p.c[0, 389, 0] * factor[0, 0] / factor[1, 0] == 50.75
    # ... which is also "yesterday's close on today's price scale": 50.1 / (1 + overnight)
    assert p.o[1, 0, 0] / (1 + p.overnight[1, 0]) == pytest.approx(50.75, rel=1e-12)
    # Thursday's first minute traded 1,000 old shares: 2,000 on Friday's share basis
    assert p.v[0, 0, 0] * factor[1, 0] / factor[0, 0] == 2000.0
    assert list(p.aux["VIX"]) == [13.0, 14.0] and list(p.aux["VIX"].index) == list(p.days)
    assert {"early_close", "fomc", "cpi", "empsit"} <= set(p.known)
    for name in ("early_close", "fomc", "cpi", "empsit"):
        assert list(p.known[name].index) == list(p.days) and set(p.known[name]) <= {0.0, 1.0}
    assert list(p.known["early_close"]) == [0.0, 0.0]
    assert list(p.known["empsit"]) == [0.0, 1.0]             # the jobs report came out on Friday 2024-01-05
    assert list(p.known["fomc"]) == [0.0, 0.0] and list(p.known["cpi"]) == [0.0, 0.0]


def test_build_minute_panel_follows_daylight_saving_and_early_closes(synthetic_cache):
    from qlab.intraday.panel import build_minute_panel
    p = build_minute_panel(["TST"], "2024-07-02", "2024-07-03")
    assert list(p.days) == list(cal.sessions("2024-07-02", "2024-07-03"))
    assert list(p.n_minutes) == [390, 210]                   # 2024-07-03 closes at 13:00
    # summer time: 13:30 UTC is minute 0 and 19:59 UTC is minute 389
    assert _traded_minutes(p, 0) == [0, 60, 389]
    assert (p.c[0, 0, 0], p.c[0, 60, 0], p.c[0, 389, 0]) == (60.0, 61.0, 62.0)
    # the early close: 16:59 UTC is minute 209, the last; the 13:00 print and the after-hours bar are dropped
    assert _traded_minutes(p, 1) == [0, 209]
    assert (p.c[1, 0, 0], p.c[1, 209, 0]) == (65.0, 66.0)
    assert np.isnan(p.c[1, 210:, 0]).all() and (p.v[1, 210:, 0] == 0.0).all()
    assert p.last_price()[1, 0] == 66.0
    assert list(p.known["early_close"]) == [0.0, 1.0]
    # No split inside this panel, so the factor is 1.0 throughout: it counts splits from the panel's first
    # session on (January's split, before this panel, is not in it).
    np.testing.assert_array_equal(p.split_factor, [[1.0], [1.0]])

    q = build_minute_panel(["TST"], "2024-11-29", "2024-11-29")      # an early close in winter time
    assert list(q.days) == [pd.Timestamp("2024-11-29")] and list(q.n_minutes) == [210]
    assert _traded_minutes(q, 0) == [0, 209]
    assert (q.c[0, 0, 0], q.c[0, 209, 0]) == (70.0, 71.0)
    assert q.last_price()[0, 0] == 71.0 and list(q.known["early_close"]) == [1.0]


# ---------------------------------------------------------------- section 10: the strategy contract
def test_the_base_class_rejects_an_unknown_parameter():
    with pytest.raises(ValueError):
        IntradayStrategy(surprise=1)

    class _OneKnob(IntradayStrategy):
        name = "one_knob"
        defaults = {"lookback": 5}
        symbols = ["AAA"]

        def weights(self, panel):
            return np.zeros((len(panel.days), SLOTS, 1))

    assert _OneKnob().params == {"lookback": 5}
    assert _OneKnob(lookback=9).params == {"lookback": 9}
    assert _OneKnob().name == "one_knob" and _OneKnob().symbols == ["AAA"]
    with pytest.raises(ValueError):
        _OneKnob(lookbak=9)                                  # a typo must not pass silently
    with pytest.raises(ValueError):
        _OneKnob(lookback=9, extra=1)
