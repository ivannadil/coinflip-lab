"""Stock engine for league 4: tests written from research/CONVENTIONS-STOCKS.md (version 1.4) alone.

Written by an independent tester from the page as committed on 2026-11-29 (commit fb6f7be: version 1.1, with the
15-minute bars of commit 558fb7b as the panel's source and the volatility-matched twin; the costs at the open updated
to version 1.4, commit 73691cd), with CONVENTIONS-INTRADAY.md sections 3, 8 and 9 and CONVENTIONS.md where the page
points to them. The package under test (qlab/stocks/) and the builder's own tests (tests/test_stocks_build.py) were not
read while the tests were written, so a misreading on either side shows up here as a disagreement. Each test names the
lines of the page it checks: "l.143-146" means lines 143 to 146 of CONVENTIONS-STOCKS.md at commit fb6f7be, and
"1.4 l.174-182" lines 174 to 182 at commit 73691cd.

Every expected number is worked out in the test with plain arithmetic from prices written in the test; no engine
helper is called to make an expected value. Panels are tiny and made up (two to thirty sessions, one to seven keys),
except two groups that read the lab's cached files: the section 1a checks recompute the page's formulas from the
daily files of a few large stocks, and one bar-grid check rebuilds a short panel from the cached 15-minute files in a
throw-away data home (QLAB_HOME in a temporary folder whose inputs link to the real cache, so nothing in data/ is
written). Synthetic prices prove the software, never the market. Everything here is paper trading.

Readings where the page leaves something open. Each test is written for the reading that can only make results
worse, or accepts every reading where none is worse:
  R1  StockCostModel's arguments are not on the page (l.165). A measured table is handed over under whichever
      constructor argument is named like a table (or a spread), in the layout of half_spread_bps_stocks.json
      ({key: {"open": {year: bp}, "rest": {year: bp}}}, years as strings, as JSON gives them), or year first, or
      through a `measured(path)` class method; the first form the model is seen to read is used. A cost-free model
      is the default model's scaled(0).
  R2  run(W, N, panel) with costs=None charges the default costs (half a cent over the open for a key without a
      measured value), never nothing.
  R3  The transition at the close of day d is charged in the night segment of day d+1 (l.169-170), at the rate of
      day d, the day the trade is made (half a cent over O[d], or `rest` for d's year).
  R4  A day's exposure is the mean total weight over its night (N[d-1]) and its n_bars[d] bars, the segments its
      net return is made of (l.175, l.179). The first session's night counts as a segment with weight 0 (as in
      CONVENTIONS.md); a reading that leaves it out is accepted for that session only.
  R5  Whether a trade at the close counts in the turnover of its own day or of the next is open: turnover is
      checked only on days whose closes trade nothing.
  R6  zeroed_weights counts the zeroed weights; per bar (as in the intraday engine) or per day and key are both
      accepted, but the count must be positive and the zeroed weight must earn and cost nothing (l.147-148).
  R7  Stopping trading (l.149-152): the loss of a failed stock (minus 100% of the weight held in the last bar) is
      booked on its last day with a bar, in that day's last bar; the trade's exit is that day's close. The 20-session
      comparison uses raw closes, so the tests keep splits out of that window. A gap of 4 sessions is a halt and the
      holding goes on; what a rule's weight means after the engine has ended a holding is not tested.
  R8  Holding through a halt: the night after the gap is NaN by the `night` formula; the tests keep the price equal
      across the gap so that every reading gives 0 there.
  R9  The look-ahead test's list of corrupted fields (l.130-135) leaves out `aux` of day d (the VIX close is
      published after the close). A rule that reads aux["VIX"][d] for day d must be caught (the worse reading for a
      rule). Reading U, rank or sector of a later day is not tested: l.31 says U "may be used on any day", l.115 and
      l.134 allow only day d's.
  R10 stock_swap's return value is not on the page: (W, N) and (W, N, dropped) are both accepted. twin_test's
      `dropped_trades` is read as a count, positive when twins drop trades and 0 when none can (total or mean).
  R11 twin_test: a twin whose mean equals the rule's counts as "at least" (l.221-222), so ties raise the p-value.
      `applicable`, `percentile` and the rest keep CONVENTIONS-INTRADAY.md section 9's definitions.
  R12 share_of_pnl_top5_keys is checked to 1% on a case where every reading of "a key's part of the net result"
      (trade returns or daily attribution, summed or compounded) agrees.
  R13 aux["rf"] by default: either present as zeros or absent (l.86).
  R14 A day with an official open but no trade in bar 0 fills bar 0 at the official open (l.95-96). A day with a
      daily bar but no trade in any bar, and fills beyond n_bars, are not tested.
  R15 The early close (13:00) is given three ways in the tests (a real early-close date, n_bars = 7, and
      known["early_close"] = 1), so it does not matter where the engine learns it.
  R16 stock_swap: a twin trade that is resized upward later in its span is not tested where its key could have left
      the universe by then.
  R17 Volatility quintiles (l.205-208): sample or population standard deviation, and the way five groups are cut,
      are not on the page. The tests keep every two keys' volatilities at least 1.25 apart and the number of keys
      with a known volatility in the universe at ten, so every common choice gives the same two keys a quintile.
      "Present" is read as: both night and day of that session are numbers. Entries come after 61 sessions, so
      how a window shorter than 60 sessions is treated is not tested.
  R18 When the rule's quintile is exhausted, no quintile has an eligible key, but keys of unknown volatility do, the
      page does not say whether they are used: not tested.
  R19 A custom twin is checked for its `kind` and p-value only; whether it is handed the rules view is not tested.
  R20 SPY's daily excess return (l.227-229) comes from the panel's ref["SPY"] ((1 + night) x (1 + day) - 1, less
      the night's T-bill accrual, which the test sets to zero); day 0, which has no SPY night, is left out of the
      regression. Where the engine finds SPY when the panel has none is not tested.
  R21 Version 1.4 charges an order at the official open what the closing auction pays (1.4 l.179-181, change 1 at
      l.309-314), and that is the default tested. The page does not name the option that keeps round 1's rule; its
      name and values, StockCostModel(..., open_rule="quoted_open") and measured(path, open_rule=...), with the
      default "rest_like_close", are taken from the coordinator's message of 2026-11-29. One test covers it.
Version 1.2's clarifications (1.4 l.272-293) settle R7, R8, R9 (aux), R17 (n - 1) and R18 the way these tests read
them, or in cases they leave untested.
"""
from __future__ import annotations

import functools
import inspect
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from qlab import cal, config
from qlab.backtest import stats
from qlab.stocks import engine, leak, metrics, twins
from qlab.stocks.base import StockStrategy
from qlab.stocks.costs import StockCostModel
from qlab.stocks.panel import StockPanel

NAN = float("nan")
BP = 1e-4
FULL = {30: 13, 15: 26}            # bars in a full session (l.62)
EARLY = {30: 7, 15: 14}            # bars in a 13:00 session (l.62-63)
FLOOR_BP, EXTRA_BP = 0.15, 0.35    # l.159-160


def cent(open_price: float) -> float:
    """Cost per side without a measured value (l.159-164): max(0.15 bp, half a cent over the day's open) + 0.35 bp."""
    return (max(FLOOR_BP, 0.5 * 0.01 / open_price / BP) + EXTRA_BP) * BP


def measured_rate(half_spread_bp: float) -> float:
    """Cost per side with a measured half-spread (l.159-163)."""
    return (max(FLOOR_BP, half_spread_bp) + EXTRA_BP) * BP


# ================================================================================ helpers
def sessions(start: str, n: int) -> pd.DatetimeIndex:
    """The first n exchange sessions on or after `start`."""
    out = cal.sessions(start, pd.Timestamp(start) + pd.Timedelta(days=2 * n + 15))[:n]
    assert len(out) == n
    return pd.DatetimeIndex(list(out))


MARCH = sessions("2024-03-04", 20)                       # 4 March to 1 April 2024: no early close (29 March is a holiday)
THANKS = pd.DatetimeIndex(list(cal.sessions("2024-11-25", "2024-12-03")))   # 25, 26, 27, 29 (13:00 close), 2, 3 Dec
assert [cal.is_early_close(x) for x in THANKS] == [False, False, False, True, False, False]


def _bar(entry):
    """None: no trade; p: o = h = l = c = p; (o, c); (o, h, l, c)."""
    if entry is None:
        return None
    if isinstance(entry, tuple):
        if len(entry) == 4:
            return entry
        o, c = entry
        return (o, max(o, c), min(o, c), c)
    return (entry, entry, entry, entry)


def make(days, bars, daily=None, n_bars=None, bar_minutes=30, volume=1000.0, **fields) -> StockPanel:
    """A hand-made panel through the page's constructor (l.81-88).

    bars is {key: [day 0, day 1, ...]}; a day is None (no trade at all) or a list of bar entries from bar 0 (see
    _bar); bars after the end of the list have no trade. daily is {key: [per day: "auto", None or (O, C)]}: "auto"
    (the default) takes O from the day's first traded bar and C from its last, None means no daily bar (O and C
    NaN). Other keyword arguments go to the constructor as they are."""
    days = pd.DatetimeIndex(days)
    keys = list(bars)
    D, K, B = len(days), len(keys), 390 // bar_minutes
    n_bars = [B] * D if n_bars is None else list(n_bars)
    o = np.full((D, B, K), np.nan)
    h, l, c = o.copy(), o.copy(), o.copy()
    v = np.zeros((D, B, K))
    O = np.full((D, K), np.nan)
    C = O.copy()
    for k, key in enumerate(keys):
        assert len(bars[key]) == D, f"{key}: one entry per session"
        for d, day in enumerate(bars[key]):
            day = [] if day is None else list(day)
            assert len(day) <= n_bars[d], f"{key} day {d}: a bar beyond the session"
            for b, entry in enumerate(day):
                bar = _bar(entry)
                if bar is not None:
                    o[d, b, k], h[d, b, k], l[d, b, k], c[d, b, k] = bar
                    v[d, b, k] = volume
            want = "auto" if daily is None or key not in daily else daily[key][d]
            if isinstance(want, str) and want == "auto":
                traded = [b for b in range(B) if not np.isnan(o[d, b, k])]
                if traded:
                    O[d, k], C[d, k] = o[d, traded[0], k], c[d, traded[-1], k]
            elif want is not None:
                O[d, k], C[d, k] = want
    return StockPanel(days, keys, o, h, l, c, v, O, C, np.asarray(n_bars, dtype=int), bar_minutes=bar_minutes, **fields)


def flat(price: float, n: int = 13) -> list:
    return [price] * n


def empty(p) -> tuple[np.ndarray, np.ndarray]:
    D, K, B = len(p.days), len(p.keys), 390 // int(p.bar_minutes)
    return np.zeros((D, B, K)), np.zeros((D, K))


def timeline(p) -> list[tuple]:
    """The segments in time order (l.110-112): (d, b) is bar b of day d, (d, "close") the night after day d (N[d])."""
    out = []
    for d in range(len(p.days)):
        out += [(d, b) for b in range(int(p.n_bars[d]))]
        out.append((d, "close"))
    return out


def hold(W, N, p, key, entry, exit=None, w=1.0):
    """Weight w in `key` from the moment `entry` up to, not including, the moment `exit` (None: to the end).
    A moment is (d, b), the start of bar b of day d, or (d, "close"), the close of day d."""
    k = list(p.keys).index(key)
    t = timeline(p)
    i = t.index(entry)
    j = len(t) if exit is None else t.index(exit)
    assert i < j
    for d, b in t[i:j]:
        if b == "close":
            N[d, k] = w
        else:
            W[d, b, k] = w
    return W, N


def get(res, name):
    return res[name] if isinstance(res, dict) else getattr(res, name)


def arr(res, name) -> np.ndarray:
    return np.asarray(get(res, name), dtype=float)


def _at(x):
    if isinstance(x, str):
        return x
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return None
    return int(x)


def trade_rows(res) -> list[dict]:
    """The trade table as a list of rows in time order (the page does not promise an order)."""
    t = pd.DataFrame(get(res, "trades"))
    rows = []
    for r in t.to_dict("records"):
        r = dict(r)
        r["entry_day"] = pd.Timestamp(r["entry_day"])
        r["exit_day"] = None if r.get("exit_day") is None or pd.isna(r["exit_day"]) else pd.Timestamp(r["exit_day"])
        r["entry_at"], r["exit_at"] = _at(r["entry_at"]), _at(r.get("exit_at"))
        rows.append(r)
    order = lambda r: (r["entry_day"], 999 if r["entry_at"] == "close" else r["entry_at"], str(r["key"]))
    return sorted(rows, key=order)


def close(actual, expected, tol=1e-12):
    a, b = np.asarray(actual, dtype=float), np.asarray(expected, dtype=float)
    assert a.shape == b.shape, (a.shape, b.shape)
    np.testing.assert_allclose(a, b, rtol=0.0, atol=tol)


# ---------------------------------------------------------------- cost models (reading R1)
@functools.lru_cache(maxsize=None)
def default_model() -> StockCostModel:
    return StockCostModel()


@functools.lru_cache(maxsize=None)
def free() -> StockCostModel:
    """Every cost multiplied by zero (l.165: scaled(k))."""
    return default_model().scaled(0.0)


def go(W, N, p, costs="free"):
    return engine.run(W, N, p, costs=free() if isinstance(costs, str) and costs == "free" else costs)


def _layouts(table: dict) -> list:
    """table {key: {year: (open_bp, rest_bp)}} written the ways a builder may read it."""
    moment = {k: {"open": {str(y): o for y, (o, r) in t.items()}, "rest": {str(y): r for y, (o, r) in t.items()},
                  "windows": 6} for k, t in table.items()}
    moment_int = {k: {"open": {int(y): o for y, (o, r) in t.items()}, "rest": {int(y): r for y, (o, r) in t.items()}}
                  for k, t in table.items()}
    year = {k: {str(y): {"open": o, "rest": r} for y, (o, r) in t.items()} for k, t in table.items()}
    year_int = {k: {int(y): {"open": o, "rest": r} for y, (o, r) in t.items()} for k, t in table.items()}
    return [moment, moment_int, year, year_int, {"note": "test table", "keys": moment}]


def measured(table: dict, **options) -> StockCostModel:
    """A cost model that reads the measured half-spreads in `table` ({key: {year: (open_bp, rest_bp)}}), found by
    trying the forms of reading R1 on a one-bar trade at a price of 100 (bars 2 to 3: `rest` under every rule for
    the open) and keeping the first that does not charge the one-cent rule. `options` (open_rule, reading R21) go to
    the constructor or to measured(path, ...) as they are."""
    key, by_year = next(iter(table.items()))
    year, (_, rest) = next(iter(by_year.items()))
    assert abs(measured_rate(rest) - cent(100.0)) > 1e-6, "the probe needs a rate other than the one-cent rule's"
    p = make(sessions(f"{year}-03-04", 2), {key: [flat(100.0), flat(100.0)]})
    W, N = empty(p)
    hold(W, N, p, key, (0, 2), (0, 3), 1.0)
    params = inspect.signature(StockCostModel).parameters
    names = [n for n in params if "table" in n.lower()] or [n for n in params if "spread" in n.lower()]
    makers = [functools.partial(StockCostModel, **{name: layout}, **options) for name in names
              for layout in _layouts(table)]
    if callable(getattr(StockCostModel, "measured", None)):
        path = Path(tempfile.mkdtemp()) / "half_spread_bps_stocks.json"
        path.write_text(json.dumps(_layouts(table)[-1]))
        makers.append(functools.partial(StockCostModel.measured, path, **options))
    tried = []
    for maker in makers:
        try:
            model = maker()
            got = float(arr(engine.run(W, N, p, costs=model), "daily_cost")[0])
        except Exception as exc:                                   # a layout this model does not take
            tried.append(f"{exc!r}"[:100])
            continue
        if abs(got - 2 * cent(100.0)) > 1e-9:
            return model
        tried.append("charged the one-cent rule")
    pytest.fail("could not hand StockCostModel a measured half-spread table (the page leaves its arguments open; "
                f"constructor parameters {list(params)}): {tried}")


# ================================================================================ section 2: the panel
def test_bar_arrays_have_390_over_bar_minutes_slots_and_n_bars_records_the_early_close():
    """l.60-63, l.67, l.83: B = 390 // bar_minutes slots; an early-close day has 210 // bar_minutes bars."""
    for bm in (30, 15):
        B, E = FULL[bm], EARLY[bm]
        assert 390 // bm == B and 210 // bm == E
        n_bars = [B, B, B, E, B, B]
        p = make(THANKS, {"AAA": [flat(100.0, nb) for nb in n_bars], "BBB": [flat(50.0, nb) for nb in n_bars]},
                 n_bars=n_bars, bar_minutes=bm, known={"early_close": np.array([0, 0, 0, 1, 0, 0], dtype=float)})
        assert int(p.bar_minutes) == bm
        assert [int(x) for x in p.n_bars] == n_bars
        assert list(p.keys) == ["AAA", "BBB"] and len(p.days) == 6
        for name in ("o", "h", "l", "c", "v", "n", "vw"):
            a = np.asarray(getattr(p, name))
            assert a.shape == (6, B, 2) and a.dtype == np.float64, name
        for name in ("O", "H", "L", "C", "V", "VW", "split", "dividend", "spin_value", "night", "day", "U", "rank",
                     "sector"):
            assert np.asarray(getattr(p, name)).shape == (6, 2), name
        assert np.isnan(p.o[3, E:]).all() and (p.v[3, E:] == 0).all()


@pytest.mark.parametrize("bm", [30, 15])
def test_the_last_bar_of_an_early_close_day_is_held_to_the_close_and_the_slots_after_it_take_no_weight(bm):
    """l.62-63, l.120-121, l.125-126, l.144-145: on 29 November 2024 (13:00) the last bar is 6 (13 for 15-minute bars),
    its return runs to the close, and a weight in the slot after it raises."""
    B, E = FULL[bm], EARLY[bm]
    n_bars = [B, B, B, E, B, B]
    early_day = [100.0] * (E - 1) + [(101.0, 102.0)]           # the last bar opens at 101; the official close is 103
    bars = [flat(100.0, B)] * 3 + [early_day] + [flat(100.0, B)] * 2
    daily = ["auto", "auto", "auto", (100.0, 103.0), "auto", "auto"]
    p = make(THANKS, {"AAA": bars}, daily={"AAA": daily}, n_bars=n_bars, bar_minutes=bm,
             known={"early_close": np.array([0, 0, 0, 1, 0, 0], dtype=float)})
    W, N = empty(p)
    hold(W, N, p, "AAA", (3, E - 1), (3, "close"), 1.0)          # the last bar only, sold at the close
    res = go(W, N, p)
    close(arr(res, "daily_excess"), [0.0, 0.0, 0.0, 103.0 / 101.0 - 1.0, 0.0, 0.0])
    bad = W.copy()
    bad[3, E, 0] = 0.5                                            # the first slot after the 13:00 close
    with pytest.raises(ValueError):
        go(bad, N, p)
    bad = W.copy()
    bad[3, B - 1, 0] = 0.5                                        # the 15:30 (15:45) slot of a 13:00 session
    with pytest.raises(ValueError):
        go(bad, N, p)


def test_constructor_defaults():
    """l.84-88: n zeros, vw NaN, H and L the bars' highest high and lowest low, V the bars' shares summed, VW NaN,
    split ones, dividend and spin_value zeros, U ones, rank NaN, sector -1, ref and known empty, rf zeros."""
    days = MARCH[:3]
    day0 = [(100.0, 101.0, 99.0, 100.5), (100.5, 102.0, 100.0, 101.0), None, (101.0, 101.5, 98.5, 99.0)] + [99.0] * 9
    p = make(days, {"AAA": [day0, flat(99.5), flat(98.0)]}, volume=1000.0)
    D, B = 3, 13
    assert (np.asarray(p.n) == 0).all()
    assert np.isnan(p.vw).all() and np.isnan(p.VW).all()
    assert p.H[0, 0] == 102.0 and p.L[0, 0] == 98.5
    assert p.V[0, 0] == 12 * 1000.0                               # twelve bars traded 1000 shares each, one did not
    assert p.H[1, 0] == 99.5 and p.L[1, 0] == 99.5 and p.V[1, 0] == 13 * 1000.0
    assert (np.asarray(p.split) == 1).all() and (np.asarray(p.dividend) == 0).all()
    assert (np.asarray(p.spin_value) == 0).all()
    assert (np.asarray(p.U) == 1).all() and np.isnan(np.asarray(p.rank, dtype=float)).all()
    assert (np.asarray(p.sector) == -1).all()
    assert len(p.ref) == 0 and len(p.known) == 0
    assert set(p.aux) <= {"rf"}                                   # reading R13
    if "rf" in p.aux:
        assert np.asarray(p.aux["rf"], dtype=float).shape == (D,) and (np.asarray(p.aux["rf"]) == 0).all()
    assert p.O[0, 0] == 100.0 and p.C[0, 0] == 99.0                # make(): the first traded open, the last close
    assert np.isnan(p.night[0, 0])                                # l.87: night[0] is NaN
    close(p.night[1:, 0], [99.5 / 99.0 - 1.0, 98.0 / 99.5 - 1.0])
    close(p.day[:, 0], [99.0 / 100.0 - 1.0, 0.0, 0.0])
    assert np.asarray(p.o).shape == (D, B, 1)


def test_night_counts_dividends_splits_reverse_splits_and_spin_offs_and_day_is_close_over_open():
    """l.72-73, l.86-87: night[d] = O[d] / ((C[d-1] - dividend[d] - spin_value[d]) / split[d]) - 1; day = C / O - 1."""
    days = MARCH[:3]
    keys = ["DIV", "SPLIT", "REVERSE", "SPIN", "ALL3", "NONE"]
    #            dividend  spin   split  open of day 1
    events = {"DIV": (1.0, 0.0, 1.0, 99.99), "SPLIT": (0.0, 0.0, 2.0, 51.0), "REVERSE": (0.0, 0.0, 0.1, 1010.0),
              "SPIN": (0.0, 10.0, 1.0, 91.8), "ALL3": (1.0, 9.0, 2.0, 45.9), "NONE": (0.0, 0.0, 1.0, 100.5)}
    split, dividend, spin = np.ones((3, 6)), np.zeros((3, 6)), np.zeros((3, 6))
    bars, daily = {}, {}
    for k, key in enumerate(keys):
        dv, sv, s, o1 = events[key]
        dividend[1, k], spin[1, k], split[1, k] = dv, sv, s
        bars[key] = [flat(100.0), flat(o1), flat(o1 * 1.01)]
        daily[key] = [(100.0, 100.0), (o1, o1 * 1.02), (o1 * 1.01, o1 * 1.03)]
    p = make(days, bars, daily=daily, split=split, dividend=dividend, spin_value=spin)
    want = [99.99 / ((100.0 - 1.0) / 1.0) - 1.0,               # 0.0100: the dividend is not a loss
            51.0 / ((100.0 - 0.0) / 2.0) - 1.0,                # 0.0200: 2 new shares per old share
            1010.0 / ((100.0 - 0.0) / 0.1) - 1.0,              # 0.0100: 1 new share per 10 old
            91.8 / ((100.0 - 10.0) / 1.0) - 1.0,               # 0.0200: the spun-off value is not a loss
            45.9 / ((100.0 - 1.0 - 9.0) / 2.0) - 1.0,          # 0.0200: all three, cash first, then the split
            100.5 / 100.0 - 1.0]
    close(p.night[1], want)
    assert np.isnan(p.night[0]).all()
    for k, key in enumerate(keys):
        o1 = events[key][3]
        close(p.night[2, k], (o1 * 1.01) / (o1 * 1.02) - 1.0)      # no event on day 2
        close(p.day[:, k], [0.0, 0.02, (o1 * 1.03) / (o1 * 1.01) - 1.0], tol=1e-12)
    assert p.split[1, 1] == 2.0 and p.dividend[1, 0] == 1.0 and p.spin_value[1, 3] == 10.0


def test_night_is_nan_when_either_price_is_missing():
    """l.72: NaN when either price is missing."""
    days = MARCH[:4]
    p = make(days, {"AAA": [flat(100.0), None, flat(101.0), flat(102.0)],
                    "BBB": [flat(50.0), flat(51.0), flat(52.0), flat(53.0)]},
             daily={"AAA": ["auto", None, "auto", (NAN, 102.0)]})
    assert np.isnan(p.night[1, 0])                    # no open on day 1
    assert np.isnan(p.night[2, 0])                    # no close on day 1
    assert np.isnan(p.night[3, 0])                    # no open on day 3
    close(p.night[1:, 1], [51.0 / 50.0 - 1.0, 52.0 / 51.0 - 1.0, 53.0 / 52.0 - 1.0])


def _fill_panel() -> StockPanel:
    """Two keys over three sessions with every kind of gap (worked out in test_fill_...)."""
    days = MARCH[:3]
    bars = {
        "AAA": [[(100.5, 101.0), (101.5, 102.0), None, None, (104.0, 103.0)] + [103.0] * 8,
                None,                                                       # no daily bar and no trade
                [None, None, None, None, (20.5, 21.0), (22.0, 21.5)] + [(21.0, 23.0)] * 7],
        "BBB": [[(50.5, 50.8), (51.0, 50.9)] + [None] * 11,
                [None] * 13,                                                # a daily bar, but no trade in any bar
                [(30.0, 30.5)] + [None] * 11 + [(31.0, 31.5)]],
    }
    daily = {"AAA": [(100.0, 103.25), None, (20.0, 22.75)],
             "BBB": [(50.0, NAN), (52.0, 53.0), "auto"]}
    return make(days, bars, daily=daily)


def test_fill_is_the_official_open_at_bar_0_then_the_bars_first_trade_else_the_last_else_the_next():
    """l.94-97: b = 0 the official open; b >= 1 the first trade in bar b, or the last trade earlier in the day, or the
    first later trade of the day; NaN on a day without a daily bar."""
    F = np.asarray(_fill_panel().fill())
    assert F.shape == (3, 13, 2)
    # AAA day 0: the official open 100 (not bar 0's 100.5); bar 1 opens at 101.5; bars 2 and 3 have no trade, so the
    # last trade so far, bar 1's close 102; bar 4 opens at 104; then 103 every bar
    np.testing.assert_array_equal(F[0, :, 0], [100.0, 101.5, 102.0, 102.0, 104.0] + [103.0] * 8)
    assert np.isnan(F[1, :, 0]).all()                                  # no daily bar: NaN, not yesterday's 103
    # AAA day 2: nothing trades before bar 4, so orders in bars 1 to 4 wait for bar 4's first trade (20.5)
    np.testing.assert_array_equal(F[2, :, 0], [20.0, 20.5, 20.5, 20.5, 20.5, 22.0] + [21.0] * 7)
    # BBB day 2: bar 0 has a trade, bars 1 to 11 none (bar 0's close 30.5), bar 12 opens at 31
    np.testing.assert_array_equal(F[2, :, 1], [30.0] + [30.5] * 11 + [31.0])
    assert F[1, 0, 1] == 52.0                                          # bar 0 is the official open, traded or not


def test_close_fill_is_the_official_close_or_the_days_last_trade():
    """l.97-98: the official close C[d], or the day's last trade if C is missing."""
    L = np.asarray(_fill_panel().close_fill())
    assert L.shape == (3, 2)
    assert L[0, 0] == 103.25 and L[2, 0] == 22.75 and np.isnan(L[1, 0])
    assert L[0, 1] == 50.9                                             # C missing: bar 1's close, the last trade
    assert L[1, 1] == 53.0 and L[2, 1] == 31.5


def test_the_rules_view_refuses_the_engines_helpers_and_shows_the_same_data():
    """l.94, l.106, l.235: fill() and close_fill() raise RuntimeError on the rules view."""
    p = _fill_panel()
    view = p.for_rules()
    with pytest.raises(RuntimeError):
        view.fill()
    with pytest.raises(RuntimeError):
        view.close_fill()
    for name in ("o", "h", "l", "c", "v", "O", "C", "night", "day", "U", "split"):
        np.testing.assert_array_equal(np.asarray(getattr(view, name)), np.asarray(getattr(p, name)), err_msg=name)
    assert list(view.keys) == list(p.keys) and list(view.days) == list(p.days)
    try:
        view.O[0, 0] = 999.0
    except (ValueError, TypeError, AttributeError, RuntimeError):
        pass
    assert p.O[0, 0] == 100.0                                          # read-only: the panel is never changed


def test_slice_days_and_copy():
    """l.106: slice_days(a, b) keeps sessions a to b-1 of every field; copy() is independent."""
    days = MARCH[:5]
    U = np.ones((5, 2))
    U[3, 1] = 0.0
    p = make(days, {"AAA": [flat(100.0 + d) for d in range(5)], "BBB": [flat(50.0 + d) for d in range(5)]}, U=U,
             n_bars=[13] * 5, aux={"rf": np.array([0.01, 0.02, 0.03, 0.04, 0.05])})
    s = p.slice_days(1, 4)
    assert list(s.days) == list(days[1:4]) and list(s.keys) == ["AAA", "BBB"]
    np.testing.assert_array_equal(s.o, p.o[1:4])
    np.testing.assert_array_equal(s.O, p.O[1:4])
    np.testing.assert_array_equal(s.C, p.C[1:4])
    np.testing.assert_array_equal(np.asarray(s.U), U[1:4])
    assert [int(x) for x in s.n_bars] == [13, 13, 13]
    close(np.asarray(s.aux["rf"], dtype=float), [0.02, 0.03, 0.04])
    c = p.copy()
    try:
        c.O[0, 0] = 999.0
    except (ValueError, TypeError, AttributeError):
        pass
    assert p.O[0, 0] == 100.0


# ================================================================================ sections 4 and 6: returns
def test_bar_segments_earn_fill_to_fill_and_the_last_bar_earns_to_the_close():
    """l.143-145, l.173-175: bar b < last earns fill[b+1] / fill[b] - 1, the last bar close_fill / fill[last] - 1, and
    the day is the product of (1 + W x r)."""
    days = MARCH[:2]
    day0 = [(100.0, 100.2), (100.4, 100.6), None, (101.0, 101.4)] + [101.5] * 9
    p = make(days, {"AAA": [day0, flat(102.0)]}, daily={"AAA": [(99.5, 102.0), "auto"]})
    W, N = empty(p)
    hold(W, N, p, "AAA", (0, 0), (0, "close"), 0.5)
    fills = [99.5, 100.4, 100.6, 101.0] + [101.5] * 9          # O, bar 1's open, last trade (bar 1's close), ...
    r = [fills[b + 1] / fills[b] - 1.0 for b in range(12)] + [102.0 / fills[12] - 1.0]
    want = float(np.prod([1.0 + 0.5 * x for x in r]) - 1.0)
    res = go(W, N, p)
    close(arr(res, "daily_excess"), [want, 0.0])
    close(arr(res, "daily_gross_excess"), [want, 0.0])
    close(arr(res, "daily_cost"), [0.0, 0.0])


def test_holding_bar_0_earns_from_the_official_open():
    """l.95-96, l.143-144: a holding in bar 0 is bought at the official open and earns fill[1] / O - 1."""
    days = MARCH[:2]
    p = make(days, {"AAA": [[(100.0, 100.5), (101.0, 101.0)] + [101.0] * 11, flat(101.0)]},
             daily={"AAA": [(99.0, 101.0), "auto"]})
    W, N = empty(p)
    hold(W, N, p, "AAA", (0, 0), (0, 1), 1.0)
    close(arr(go(W, N, p), "daily_excess"), [101.0 / 99.0 - 1.0, 0.0])


def test_night_segments_earn_the_total_return_less_the_t_bill_accrual_over_calendar_days():
    """l.145, l.169-172: the night of day d holds N[d-1] and earns N x (night[d] - rf[d-1] x calendar days / 360);
    cash earns the T-bill rate, so its excess is 0. Thursday to Friday is one day, Friday to Monday three."""
    days = pd.DatetimeIndex(list(cal.sessions("2024-03-07", "2024-03-12")))     # Thu 7, Fri 8, Mon 11, Tue 12
    rf = np.array([0.05, 0.04, 0.03, 0.02])
    p = make(days, {"AAA": [flat(100.0), flat(101.0), flat(99.99), flat(100.0)]}, aux={"rf": rf})
    W, N = empty(p)
    N[0, 0] = 0.6                                                  # bought at Thursday's close, sold at Friday's open
    N[1, 0] = 0.3                                                  # bought at Friday's close, sold at Monday's open
    res = go(W, N, p)
    fri = 0.6 * ((101.0 / 100.0 - 1.0) - 0.05 * 1 / 360)
    mon = 0.3 * ((99.99 / 101.0 - 1.0) - 0.04 * 3 / 360)
    close(arr(res, "daily_excess"), [0.0, fri, mon, 0.0])
    close(arr(res, "daily_gross_excess"), [0.0, fri, mon, 0.0])


def test_the_night_into_the_friday_after_thanksgiving_accrues_two_days_of_interest():
    """l.169-171: Wednesday 27 November to Friday 29 November 2024 is two calendar days."""
    rf = np.array([0.036, 0.036, 0.045, 0.036, 0.036, 0.036])
    n_bars = [13, 13, 13, 7, 13, 13]
    p = make(THANKS, {"AAA": [flat(100.0, nb) for nb in n_bars]}, n_bars=n_bars, aux={"rf": rf},
             known={"early_close": np.array([0, 0, 0, 1, 0, 0], dtype=float)})
    W, N = empty(p)
    N[2, 0] = 1.0
    close(arr(go(W, N, p), "daily_excess"), [0.0, 0.0, 0.0, -0.045 * 2 / 360, 0.0, 0.0])


def test_nights_over_corporate_actions_earn_total_returns_in_the_engine():
    """l.145-146: the night return counts dividends, splits and spin-offs, so a fall of the raw price that the
    event explains is not a loss."""
    days = MARCH[:3]
    keys = ["DIV", "SPLIT", "SPIN", "ALL3"]
    #           dividend spin  split  open after
    ev = {"DIV": (2.0, 0.0, 1.0, 98.0), "SPLIT": (0.0, 0.0, 4.0, 25.25), "SPIN": (0.0, 20.0, 1.0, 80.8),
          "ALL3": (1.0, 9.0, 2.0, 45.0)}
    split, dividend, spin = np.ones((3, 4)), np.zeros((3, 4)), np.zeros((3, 4))
    bars = {}
    for k, key in enumerate(keys):
        dividend[1, k], spin[1, k], split[1, k] = ev[key][:3]
        bars[key] = [flat(100.0), flat(ev[key][3]), flat(ev[key][3])]
    p = make(days, bars, split=split, dividend=dividend, spin_value=spin)
    W, N = empty(p)
    N[0, :] = 0.25                                                 # a quarter in each, over the night of the events
    res = go(W, N, p)
    nights = [98.0 / 98.0 - 1, 25.25 / 25.0 - 1, 80.8 / 80.0 - 1, 45.0 / 45.0 - 1]    # 0, +1%, +1%, 0
    close(arr(res, "daily_excess"), [0.0, 0.25 * sum(nights), 0.0])


def test_a_day_is_the_product_of_its_night_and_its_bars_and_a_closing_sale_is_charged_the_next_day():
    """l.158-164, l.169-179: every segment pays for the transition at its start; the night segment of day d pays for
    the close of d-1, at d-1's rate (reading R3)."""
    days = MARCH[:4]
    rf = np.full(4, 0.05)
    aaa = [flat(50.0), [50.5, 50.7, 50.6, 50.9] + [51.0] * 9, flat(51.2), flat(51.2)]
    bbb = [flat(200.0), [200.0] * 5 + [201.0] + [202.0] * 7, flat(203.0), flat(203.0)]
    p = make(days, {"AAA": aaa, "BBB": bbb}, daily={"AAA": ["auto", (50.5, 51.2), "auto", "auto"],
                                                 "BBB": ["auto", (200.0, 203.0), "auto", "auto"]}, aux={"rf": rf})
    W, N = empty(p)
    N[0, 0] = 0.5                                  # AAA bought at the close of day 0 (its open was 50)
    hold(W, N, p, "AAA", (1, 0), (1, 4), 0.5)      # held through bars 0 to 3 of day 1, sold at bar 4
    hold(W, N, p, "BBB", (1, 4), (1, "close"), 0.4)  # BBB bought at bar 4, sold at the close of day 1
    res = go(W, N, p, costs=default_model())
    ca0, ca1, cb1 = cent(50.0), cent(50.5), cent(200.0)
    night = 0.5 * ((50.5 / 50.0 - 1.0) - 0.05 / 360) - 0.5 * ca0
    fa = [50.5, 50.7, 50.6, 50.9, 51.0]
    fb = [200.0] * 5 + [201.0] + [202.0] * 7
    bars_net = [0.5 * (fa[b + 1] / fa[b] - 1.0) for b in range(4)]
    bars_net.append(0.4 * (fb[5] / fb[4] - 1.0) - 0.5 * ca1 - 0.4 * cb1)
    bars_net += [0.4 * (fb[b + 1] / fb[b] - 1.0) for b in range(5, 12)]
    bars_net.append(0.4 * (203.0 / fb[12] - 1.0))
    day1 = (1.0 + night) * float(np.prod([1.0 + x for x in bars_net])) - 1.0
    gross_bars = [0.5 * (fa[b + 1] / fa[b] - 1.0) for b in range(4)] + [0.4 * (fb[b + 1] / fb[b] - 1.0) for b in
                                                                         range(4, 12)] + [0.4 * (203.0 / 202.0 - 1.0)]
    gross1 = (1.0 + 0.5 * ((50.5 / 50.0 - 1.0) - 0.05 / 360)) * float(np.prod([1.0 + x for x in gross_bars])) - 1.0
    close(arr(res, "daily_excess"), [0.0, day1, -0.4 * cb1, 0.0])
    close(arr(res, "daily_gross_excess"), [0.0, gross1, 0.0, 0.0])
    close(arr(res, "daily_cost"), [0.0, 0.5 * ca0 + 0.5 * ca1 + 0.4 * cb1, 0.4 * cb1, 0.0])


def test_a_closing_trade_pays_the_rate_of_its_own_day():
    """l.164, l.169-170 (reading R3): splits change the open (and so the one-cent rate) without moving the total return;
    a sale at the close of day 1 is charged on day 2 at day 1's rate, a purchase at the close of day 0 on day 1 at
    day 0's."""
    days = MARCH[:3]
    split = np.ones((3, 1))
    split[1, 0], split[2, 0] = 2.0, 0.25                        # 100 -> 50 -> 200, every night return 0
    p = make(days, {"AAA": [flat(100.0), flat(50.0), flat(200.0)]}, split=split)
    W, N = empty(p)
    hold(W, N, p, "AAA", (1, 2), (1, "close"), 0.5)              # bought at bar 2 of day 1, sold at its close
    res = go(W, N, p, costs=default_model())
    close(arr(res, "daily_cost"), [0.0, 0.5 * cent(50.0), 0.5 * cent(50.0)])
    close(arr(res, "daily_excess"), [0.0, -0.5 * cent(50.0), -0.5 * cent(50.0)])
    W, N = empty(p)
    N[0, 0] = 0.5                                                # bought at the close of day 0, sold at day 1's open
    res = go(W, N, p, costs=default_model())
    close(arr(res, "daily_cost"), [0.0, 0.5 * cent(100.0) + 0.5 * cent(50.0), 0.0])
    close(arr(res, "daily_excess"), [0.0, (1 - 0.5 * cent(100.0)) * (1 - 0.5 * cent(50.0)) - 1.0, 0.0])


def test_cash_only_days_are_zero_and_every_session_has_a_row():
    """l.175-177: every session of the panel has a daily number, days with nothing held included."""
    days = MARCH[:5]
    p = make(days, {"AAA": [flat(100.0), flat(101.0), flat(102.0), flat(103.0), flat(104.0)]},
             aux={"rf": np.full(5, 0.05)})
    W, N = empty(p)
    res = go(W, N, p, costs=default_model())
    for name in ("daily_excess", "daily_gross_excess", "daily_cost", "exposure", "turnover"):
        a = arr(res, name)
        assert a.shape == (5,) and (a == 0).all(), name
    assert len(trade_rows(res)) == 0 and int(get(res, "zeroed_weights")) == 0
    series = get(res, "daily_excess")
    if isinstance(series, pd.Series):
        assert list(series.index) == list(days)


# ================================================================================ section 5: costs
def test_costs_without_a_measured_value_are_half_a_cent_over_the_open_with_the_floor():
    """l.159-160, l.164: per side max(0.15 bp, 0.5 x 0.01 / O[d, k]) + 0.35 bp, the same in every bar of the day."""
    days = MARCH[:3]
    p = make(days, {"P100": [flat(100.0)] * 3, "P50": [flat(50.0)] * 3, "P1000": [flat(1000.0)] * 3})
    W, N = empty(p)
    hold(W, N, p, "P100", (1, 0), (1, 5), 0.2)
    hold(W, N, p, "P50", (1, 3), (1, 9), 0.3)
    hold(W, N, p, "P1000", (1, 1), (1, 2), 0.4)
    assert cent(100.0) == pytest.approx(0.85 * BP) and cent(50.0) == pytest.approx(1.35 * BP)
    assert cent(1000.0) == pytest.approx(0.50 * BP)                   # 0.05 bp is below the 0.15 bp floor
    res = go(W, N, p, costs=default_model())
    cost = 2 * (0.2 * cent(100.0) + 0.3 * cent(50.0) + 0.4 * cent(1000.0))
    close(arr(res, "daily_cost"), [0.0, cost, 0.0])
    segs = [-0.2 * cent(100.0), -0.4 * cent(1000.0), -0.4 * cent(1000.0), -0.3 * cent(50.0), -0.2 * cent(100.0),
            -0.3 * cent(50.0)]
    close(arr(res, "daily_excess"), [0.0, float(np.prod([1 + x for x in segs])) - 1.0, 0.0])


def test_run_without_a_cost_model_charges_the_default_costs():
    """l.164, l.178 (reading R2): costs=None is the default model, not a free one."""
    days = MARCH[:3]
    p = make(days, {"AAA": [flat(80.0)] * 3})
    W, N = empty(p)
    hold(W, N, p, "AAA", (1, 2), (1, 7), 1.0)
    close(arr(engine.run(W, N, p), "daily_cost"), [0.0, 2 * cent(80.0), 0.0])
    close(arr(engine.run(W, N, p, costs=None), "daily_cost"), [0.0, 2 * cent(80.0), 0.0])


def _open_and_rest_case(model):
    """Trades at the open, in later bars and at the close, for AAA (measured: `open` 3.0 bp, `rest` 1.2 bp in 2024)
    and BBB (no measured value: half a cent over 50 at any time of day). Returns the daily costs."""
    days = MARCH[:4]
    p = make(days, {"AAA": [flat(100.0)] * 4, "BBB": [flat(50.0)] * 4})
    W, N = empty(p)
    hold(W, N, p, "AAA", (0, 0), (0, 4), 0.5)                        # in at the open, out at bar 4
    hold(W, N, p, "BBB", (0, 1), (0, 3), 0.3)                        # no table: half a cent over 50 both ways
    hold(W, N, p, "AAA", (1, 6), (1, "close"), 0.4)                  # in at bar 6, out at the close (paid on day 2)
    hold(W, N, p, "BBB", (1, "close"), (2, 0), 0.2)                  # over the night, out at the open of day 2
    hold(W, N, p, "AAA", (2, 0), (2, 1), 0.25)                       # in at the open, out at bar 1
    return arr(go(W, N, p, costs=model), "daily_cost")


def test_a_measured_table_charges_the_open_like_the_close_rest_everywhere():
    """1.4 l.174-182 and its change 1 (l.309-314): an order at the official open (bar 0) pays what the closing
    auction pays, max(floor, `rest`) + 0.35 bp; later bars and the close pay the same; the 09:31 quoted `open` value
    (3.0 bp here, kept in the table) is not used; a key without a measured value keeps the one-cent rule. The default
    rule and open_rule="rest_like_close" (reading R21) give the same costs."""
    table = {"AAA": {2024: (3.0, 1.2)}}
    R_ = measured_rate(1.2)                                          # 1.55 bp, at the open as anywhere else
    want = [0.5 * R_ + 0.5 * R_ + 2 * 0.3 * cent(50.0),
            0.4 * R_,
            0.4 * R_ + 0.2 * cent(50.0) + 0.2 * cent(50.0) + 0.25 * R_ + 0.25 * R_,
            0.0]
    close(_open_and_rest_case(measured(table)), want)
    close(_open_and_rest_case(measured(table, open_rule="rest_like_close")), want)


def test_the_quoted_open_option_keeps_round_1s_charge_at_the_open():
    """1.4 l.179-181 (versions 1.0 to 1.2 charged the 09:31 quoted `open` half-spread at bar 0), kept as an explicit
    option, open_rule="quoted_open" (reading R21): bar 0 pays max(floor, `open`) + 0.35 bp, later bars and the
    close `rest`, a key without a measured value the one-cent rule."""
    O_, R_ = measured_rate(3.0), measured_rate(1.2)                    # 3.35 bp and 1.55 bp
    want = [0.5 * O_ + 0.5 * R_ + 2 * 0.3 * cent(50.0),
            0.4 * R_,
            0.4 * R_ + 0.2 * cent(50.0) + 0.2 * cent(50.0) + 0.25 * O_ + 0.25 * R_,
            0.0]
    close(_open_and_rest_case(measured({"AAA": {2024: (3.0, 1.2)}}, open_rule="quoted_open")), want)


@pytest.mark.parametrize("year, rest_bp", [
    (2016, 2.0),                 # before the first sampled year: 2019
    (2019, 2.0),
    (2020, 2.0),                 # one year from 2019, three from 2023
    (2021, 2.0),                 # two years from each: the earlier wins
    (2022, 3.0),                 # one year from 2023
    (2023, 3.0),
    (2025, 3.0),                 # after the last sampled year: 2023
])
def test_a_year_without_a_sample_uses_the_nearest_sampled_year_and_the_earlier_on_a_tie(year, rest_bp):
    """1.4 l.176-180: `rest` for the key's year, or the nearest sampled year (the earlier on a tie), at the open as
    in later bars. The table's `open` values (4.0 and 6.0 bp) are not used."""
    model = measured({"AAA": {2019: (4.0, 2.0), 2023: (6.0, 3.0)}})
    p = make(sessions(f"{year}-03-04", 3), {"AAA": [flat(100.0)] * 3})
    W, N = empty(p)
    hold(W, N, p, "AAA", (1, 0), (1, 2), 1.0)                          # in at the open, out at bar 2: `rest` both
    close(arr(go(W, N, p, costs=model), "daily_cost"), [0.0, 2 * measured_rate(rest_bp), 0.0])


def test_the_floor_applies_to_a_measured_half_spread():
    """l.159-160 (1.4 l.174-175): max(floor, half_spread) + extra, measured half-spreads included."""
    model = measured({"AAA": {2024: (0.10, 0.05)}})
    p = make(MARCH[:3], {"AAA": [flat(100.0)] * 3})
    W, N = empty(p)
    hold(W, N, p, "AAA", (1, 0), (1, 2), 1.0)
    close(arr(go(W, N, p, costs=model), "daily_cost"), [0.0, 2 * (0.15 + 0.35) * BP, 0.0])


def test_scaled_2_doubles_every_cost_and_leaves_the_model_it_came_from_alone():
    """l.165: scaled(k); every result is also reported with costs doubled."""
    model = measured({"AAA": {2024: (3.0, 1.2)}})
    days = MARCH[:4]
    p = make(days, {"AAA": [flat(100.0)] * 4, "BBB": [flat(50.0)] * 4})
    W, N = empty(p)
    hold(W, N, p, "AAA", (0, 0), (2, 3), 0.5)
    hold(W, N, p, "BBB", (1, 4), (1, "close"), 0.3)
    one = go(W, N, p, costs=model)
    two = go(W, N, p, costs=model.scaled(2))
    close(arr(two, "daily_cost"), 2 * arr(one, "daily_cost"), tol=1e-15)
    close(arr(two, "daily_gross_excess"), arr(one, "daily_gross_excess"))
    assert arr(one, "daily_cost").sum() > 0
    t1, t2 = trade_rows(one), trade_rows(two)
    for a, b in zip(t1, t2):
        assert b["gross"] == pytest.approx(a["gross"], abs=1e-15)
        assert (b["gross"] - b["ret"]) == pytest.approx(2 * (a["gross"] - a["ret"]), abs=1e-15)
    again = go(W, N, p, costs=model)
    close(arr(again, "daily_cost"), arr(one, "daily_cost"), tol=0.0)
    for k in (0.0, 0.5, 3.0):
        close(arr(go(W, N, p, costs=default_model().scaled(k)), "daily_cost"),
              k * arr(go(W, N, p, costs=default_model()), "daily_cost"), tol=1e-15)


# ================================================================================ section 3: the weights
def _universe_panel() -> StockPanel:
    U = np.ones((4, 2))
    U[1, :] = 0.0                                                  # both keys are out of the universe on day 1
    return make(MARCH[:4], {"AAA": [flat(100.0)] * 4, "BBB": [flat(50.0)] * 4}, U=U)


def test_holding_and_lowering_a_weight_after_leaving_the_universe_is_allowed():
    """l.122-124: lowering or keeping a weight is always allowed."""
    p = _universe_panel()
    W, N = empty(p)
    hold(W, N, p, "AAA", (0, 3), (1, 2), 0.5)                      # bought on day 0, held into day 1
    hold(W, N, p, "AAA", (1, 2), (1, 5), 0.3)                      # lowered on day 1
    hold(W, N, p, "AAA", (2, 3), (2, 6), 0.5)                      # bought again on day 2, back in the universe
    hold(W, N, p, "BBB", (0, "close"), (1, "close"), 0.2)          # the same weight across the night into day 1
    res = go(W, N, p)
    assert arr(res, "daily_excess").shape == (4,)


@pytest.mark.parametrize("case", ["rise_in_a_bar", "rise_at_the_close", "rise_at_the_open", "new_key"])
def test_entering_outside_the_universe_raises(case):
    """l.122-126: a weight may rise above its previous value (in time order) only where U[d, k] = 1 on that day."""
    p = _universe_panel()
    W, N = empty(p)
    hold(W, N, p, "AAA", (0, 3), (1, 2), 0.5)
    hold(W, N, p, "AAA", (1, 2), (1, 5), 0.3)
    if case == "rise_in_a_bar":
        W[1, 4, 0] = 0.4                                           # 0.3 -> 0.4 at bar 4 of day 1
    elif case == "rise_at_the_close":
        N[1, 0] = 0.1                                              # 0 -> 0.1 at the close of day 1
    elif case == "rise_at_the_open":
        N[0, 1] = 0.2
        W[1, 0, 1] = 0.3                                           # 0.2 over the night -> 0.3 at the open of day 1
    else:
        W[1, 6, 1] = 0.2                                           # BBB from nothing on day 1
    with pytest.raises(ValueError):
        go(W, N, p)


def _two_keys() -> StockPanel:
    return make(MARCH[:2], {"AAA": [flat(100.0)] * 2, "BBB": [flat(50.0)] * 2},
                n_bars=[13, 13])


@pytest.mark.parametrize("where", ["bar", "night"])
def test_weights_summing_above_one_raise_with_a_tolerance_of_1e_9(where):
    """l.120, l.125: sum above 1 + 1e-9 raises; up to 1 + 1e-9 is accepted."""
    p = _two_keys()
    for extra, raises in ((5e-10, False), (2e-9, True)):
        W, N = empty(p)
        if where == "bar":
            W[0, 3, 0], W[0, 3, 1] = 0.5, 0.5 + extra
        else:
            N[0, 0], N[0, 1] = 0.5, 0.5 + extra
        if raises:
            with pytest.raises(ValueError):
                go(W, N, p)
        else:
            go(W, N, p)


@pytest.mark.parametrize("where", ["bar", "night"])
@pytest.mark.parametrize("value, raises", [(-2e-12, True), (-5e-13, False), (NAN, True), (np.inf, True),
                                           (1.5, True)])
def test_negative_nan_infinite_and_too_large_weights(where, value, raises):
    """l.120, l.125: weights are finite, 0 to 1; negative below -1e-12 raises."""
    p = _two_keys()
    W, N = empty(p)
    if where == "bar":
        W[0, 4, 1] = value
    else:
        N[0, 1] = value
    if raises:
        with pytest.raises(ValueError):
            go(W, N, p)
    else:
        go(W, N, p)


def test_a_weight_beyond_the_sessions_last_bar_and_wrong_shapes_raise():
    """l.120-121, l.125-126."""
    n_bars = [13, 13, 13, 7, 13, 13]
    p = make(THANKS, {"AAA": [flat(100.0, nb) for nb in n_bars]}, n_bars=n_bars)
    W, N = empty(p)
    W[3, 7, 0] = 0.1                                                # bar 7 of the 13:00 session
    with pytest.raises(ValueError):
        go(W, N, p)
    W, N = empty(p)
    with pytest.raises(ValueError):
        go(np.zeros((6, 13, 2)), N, p)
    with pytest.raises(ValueError):
        go(W, np.zeros((6, 2)), p)
    with pytest.raises(ValueError):
        go(np.zeros((6, 12, 1)), N, p)
    with pytest.raises(ValueError):
        go(W, np.zeros((5, 1)), p)


# ================================================================================ section 4: no daily bar
def test_new_weight_on_a_day_without_a_daily_bar_is_zeroed_and_counted():
    """l.147-148 (reading R6): new weight on a day the key has no daily bar is set to 0, earns and costs nothing, and
    is counted; the other key is not affected."""
    days = MARCH[:3]
    p = make(days, {"AAA": [flat(100.0), [100.0, 100.0, 100.0, 101.0] + [101.0] * 9, flat(101.0)],
                    "BBB": [flat(50.0), None, flat(50.0)]})
    W, N = empty(p)
    hold(W, N, p, "AAA", (1, 2), (1, 4), 0.5)
    alone = go(W, N, p, costs=default_model())
    hold(W, N, p, "BBB", (1, 3), (1, 6), 0.4)                      # BBB does not trade on day 1
    res = go(W, N, p, costs=default_model())
    close(arr(res, "daily_excess"), arr(alone, "daily_excess"))
    close(arr(res, "daily_cost"), arr(alone, "daily_cost"))
    assert int(get(res, "zeroed_weights")) in (3, 1), get(res, "zeroed_weights")
    assert int(get(alone, "zeroed_weights")) == 0
    assert [r["key"] for r in trade_rows(res)] == ["AAA"]
    want = (1 + 0.5 * (101.0 / 100.0 - 1.0) - 0.5 * cent(100.0)) * (1 - 0.5 * cent(100.0)) - 1.0
    close(arr(res, "daily_excess"), [0.0, want, 0.0])


def test_a_weight_already_held_through_a_halt_is_carried_with_return_zero():
    """l.147-148 (reading R8): a held weight on a day without a daily bar is carried with return 0; the price is the
    same on both sides of the gap."""
    days = MARCH[:4]
    p = make(days, {"AAA": [flat(100.0), None, [100.0, 100.0, 100.0, 102.0] + [102.0] * 9, flat(102.0)]})
    W, N = empty(p)
    hold(W, N, p, "AAA", (0, "close"), (2, 4), 0.5)                 # over the night, through the halt, to bar 4
    res = go(W, N, p)
    close(arr(res, "daily_excess"), [0.0, 0.0, 0.5 * (102.0 / 100.0 - 1.0), 0.0])
    assert int(get(res, "zeroed_weights")) == 0
    rows = trade_rows(res)
    assert len(rows) == 1 and rows[0]["key"] == "AAA" and rows[0]["ended_by"] == "rule"
    assert rows[0]["entry_day"] == days[0] and rows[0]["entry_at"] == "close"
    assert rows[0]["exit_day"] == days[2] and rows[0]["exit_at"] == 4


# ================================================================================ section 4: stopping trading
STOP_DAYS = sessions("2024-01-02", 30)                              # 2 January to 13 February 2024


def _stopping_panel(path: dict, missing: range) -> StockPanel:
    """AAA with a flat price per day from `path` ({day: price}, carried forward from day 0), no daily bar on the
    days in `missing`, and an official close of `path["close21"]` on day 21 when given."""
    bars, daily, price = [], [], 100.0
    for d in range(30):
        price = path.get(d, price)
        if d in missing:
            bars.append(None)
            daily.append(None)
        else:
            bars.append(flat(price))
            daily.append((price, path.get("close21", price)) if d == 21 else "auto")
    return make(STOP_DAYS, {"AAA": bars}, daily={"AAA": daily})


@pytest.mark.parametrize("path, ended_by, last_bar", [
    ({"close21": 101.0}, "stopped_trading", 101.0 / 100.0 - 1.0),   # a steady price: out at the close of day 21
    ({2: 50.0}, "stopped_trading", 0.0),                            # exactly half of the close 20 sessions earlier
    ({2: 49.99}, "failed", -1.0),                                   # a little less than half: worth nothing
    ({2: 40.0}, "failed", -1.0),
])
def test_a_key_that_stops_trading_ends_on_its_last_day_with_a_bar(path, ended_by, last_bar):
    """l.149-152 (reading R7): no daily bar on 5 sessions in a row ends the holding on the last day with a bar (day 21
    here, nothing after it): at the close if that close is at least half the close 20 sessions earlier (day 1, 100),
    else at zero."""
    p = _stopping_panel(path, range(22, 30))
    W, N = empty(p)
    hold(W, N, p, "AAA", (2, 0), None, 0.5)                         # bought at the open of day 2 and never sold
    res = go(W, N, p)
    want = np.zeros(30)
    want[21] = 0.5 * last_bar
    close(arr(res, "daily_excess"), want)
    rows = trade_rows(res)
    assert len(rows) == 1
    r = rows[0]
    assert r["key"] == "AAA" and r["ended_by"] == ended_by
    assert r["entry_day"] == STOP_DAYS[2] and r["entry_at"] == 0
    assert r["exit_day"] == STOP_DAYS[21] and r["exit_at"] == "close"
    entry_price = path.get(2, 100.0)
    exit_price = path.get("close21", entry_price) if ended_by == "stopped_trading" else 0.0
    assert r["gross"] == pytest.approx(exit_price / entry_price - 1.0, abs=1e-12)
    assert r["nights"] == 19 and r["segments"] == 20 * 13 + 19     # days 2 to 21, and the 19 nights between them


def test_a_gap_of_four_sessions_is_a_halt_and_the_holding_goes_on():
    """l.149 (reading R7): four sessions without a bar are not five; the holding is sold by the rule after the halt."""
    p = _stopping_panel({}, range(22, 26))
    W, N = empty(p)
    hold(W, N, p, "AAA", (2, 0), (27, 3), 0.5)
    res = go(W, N, p)
    close(arr(res, "daily_excess"), np.zeros(30))
    rows = trade_rows(res)
    assert len(rows) == 1 and rows[0]["ended_by"] == "rule"
    assert rows[0]["exit_day"] == STOP_DAYS[27] and rows[0]["exit_at"] == 3


def test_a_gap_of_exactly_five_sessions_ends_the_holding_even_if_the_key_trades_again():
    """l.149-152: five sessions in a row without a bar end the holding on the last day with a bar."""
    p = _stopping_panel({}, range(22, 27))
    W, N = empty(p)
    hold(W, N, p, "AAA", (2, 0), None, 0.5)
    res = go(W, N, p)
    first = [r for r in trade_rows(res) if r["entry_day"] == STOP_DAYS[2]]
    assert len(first) == 1
    assert first[0]["exit_day"] == STOP_DAYS[21] and first[0]["exit_at"] == "close"
    assert first[0]["ended_by"] == "stopped_trading"
    close(arr(res, "daily_excess")[:27], np.zeros(27))


@pytest.mark.parametrize("path, ended_by, day24", [
    ({2: 30.0}, "stopped_trading", 0.0),        # 100 to 30 on day 2, but day 24's close is compared with day 4's (30)
    ({2: 60.0, 10: 29.0}, "failed", -1.0),      # 60 on day 4, 29 on day 24: a fall of more than half
])
def test_five_missing_sessions_at_the_end_of_the_panel_also_end_the_holding(path, ended_by, day24):
    """l.149-152: five sessions without a bar end the holding wherever they fall, and the comparison is with the
    close 20 sessions before the last day with a bar (day 24 here, so day 4)."""
    p = _stopping_panel(path, range(25, 30))
    W, N = empty(p)
    hold(W, N, p, "AAA", (2, 0), None, 1.0)
    res = go(W, N, p)
    rows = trade_rows(res)
    assert len(rows) == 1 and rows[0]["exit_day"] == STOP_DAYS[24] and rows[0]["exit_at"] == "close"
    assert rows[0]["ended_by"] == ended_by
    want = np.zeros(30)
    want[24] = day24
    want[10] = 29.0 / 60.0 - 1.0 if 10 in path else 0.0              # the fall from 60 to 29 comes over night 10
    close(arr(res, "daily_excess"), want)


# ================================================================================ section 7: trades
def test_a_trade_held_over_two_nights():
    """l.183-188: one row with every field, for a holding bought at the close of day 1, held over two nights (one
    with a dividend) and sold at bar 4 of day 3; ret is gross minus the entry rate (day 1's close) and the exit rate
    (bar 4 of day 3)."""
    days = MARCH[:5]
    split = np.ones((5, 1))
    split[1, 0] = 2.0                                                # 100 -> 50: the night of day 1 earns 0
    dividend = np.zeros((5, 1))
    dividend[2, 0] = 0.5                                             # 0.50 a share at the open of day 2
    day2 = [49.75] * 7 + [50.0] * 6
    day3 = [50.5, 50.6, 50.7, 50.8] + [51.0] * 9
    p = make(days, {"AAA": [flat(100.0), flat(50.0), day2, day3, flat(51.0)]},
             daily={"AAA": ["auto", "auto", (49.75, 50.25), (50.5, 51.0), "auto"]}, split=split, dividend=dividend)
    W, N = empty(p)
    hold(W, N, p, "AAA", (1, "close"), (3, 4), 0.6)
    res = go(W, N, p, costs=default_model())
    rows = trade_rows(res)
    assert len(rows) == 1
    r = rows[0]
    gross = (49.75 / (50.0 - 0.5)) * (50.25 / 49.75) * (50.5 / 50.25) * (51.0 / 50.5) - 1.0     # = 51 / 49.5 - 1
    assert r["key"] == "AAA"
    assert r["entry_day"] == days[1] and r["entry_at"] == "close"
    assert r["exit_day"] == days[3] and r["exit_at"] == 4
    assert r["segments"] == 1 + 13 + 1 + 4 and r["nights"] == 2
    assert r["weight"] == pytest.approx(0.6, abs=1e-15)
    assert r["gross"] == pytest.approx(gross, abs=1e-12)
    assert r["ret"] == pytest.approx(gross - cent(50.0) - cent(50.5), abs=1e-12)
    assert r["ended_by"] == "rule"
    close(arr(res, "daily_cost"), [0.0, 0.0, 0.6 * cent(50.0), 0.6 * cent(50.5), 0.0])


def test_runs_that_restart_are_two_trades_a_resized_holding_is_one_and_an_open_holding_ends_with_the_panel():
    """l.183-187, l.179 (readings R4 and R5)."""
    days = MARCH[:4]
    p = make(days, {"AAA": [flat(100.0)] * 4, "BBB": [flat(100.0)] * 4, "CCC": [flat(100.0)] * 4})
    W, N = empty(p)
    hold(W, N, p, "AAA", (0, 2), (0, 5), 0.3)
    hold(W, N, p, "AAA", (0, 8), (0, 10), 0.3)
    hold(W, N, p, "BBB", (1, 1), (1, 6), 0.2)
    hold(W, N, p, "BBB", (1, 6), (2, 6), 0.4)
    hold(W, N, p, "CCC", (3, 3), None, 0.1)
    res = go(W, N, p)
    rows = trade_rows(res)
    assert [(r["key"], r["entry_day"], r["entry_at"]) for r in rows] == [
        ("AAA", days[0], 2), ("AAA", days[0], 8), ("BBB", days[1], 1), ("CCC", days[3], 3)]
    a1, a2, b, c = rows
    assert (a1["exit_day"], a1["exit_at"], a1["segments"], a1["nights"]) == (days[0], 5, 3, 0)
    assert (a2["exit_day"], a2["exit_at"], a2["segments"], a2["nights"]) == (days[0], 10, 2, 0)
    assert (b["exit_day"], b["exit_at"], b["segments"], b["nights"]) == (days[2], 6, 19, 1)
    assert b["weight"] == pytest.approx((5 * 0.2 + 14 * 0.4) / 19, abs=1e-12)
    assert [r["ended_by"] for r in rows] == ["rule", "rule", "rule", "end_of_panel"]
    exposure = arr(res, "exposure")
    assert exposure[0] == pytest.approx(1.5 / 14, abs=1e-12) or exposure[0] == pytest.approx(1.5 / 13, abs=1e-12)
    close(exposure[1:], [(5 * 0.2 + 7 * 0.4) / 14, (0.4 + 6 * 0.4) / 14, (10 * 0.1) / 14])
    close(arr(res, "turnover"), [1.2, 0.4, 0.4, 0.1])


def test_exposure_on_an_early_close_day_counts_its_night_and_seven_bars():
    """l.179 (reading R4)."""
    n_bars = [13, 13, 13, 7, 13, 13]
    p = make(THANKS, {"AAA": [flat(100.0, nb) for nb in n_bars]}, n_bars=n_bars)
    W, N = empty(p)
    hold(W, N, p, "AAA", (2, "close"), (3, 3), 0.7)
    close(arr(go(W, N, p), "exposure")[3], 0.7 * 4 / 8)


# ================================================================================ section 8: summary numbers
SUMMARY_KEYS = ["sessions", "years", "first", "last", "mean_excess_annual", "gross_mean_excess_annual",
                "cost_annual", "vol_annual", "sharpe", "t_hac", "max_drawdown", "longest_underwater_sessions",
                "by_year", "share_positive_years", "n_years_active", "top_year_share_of_pnl", "exposure",
                "turnover_annual", "trades", "trades_per_day", "win_rate", "avg_win", "avg_loss",
                "expectancy_per_trade", "median_trade", "avg_segments_held", "avg_nights_held",
                "distinct_keys_traded", "share_of_pnl_top5_keys", "beta_spy", "alpha_annual", "alpha_t"]
RETURNS = [0.005, 0.004, 0.003, 0.002, 0.001, -0.0005, -0.0015]     # one single-bar trade per key, keys AAA..GGG


def _summary_case():
    days = MARCH[:20]
    keys = ["AAA", "BBB", "CCC", "DDD", "EEE", "FFF", "GGG"]
    bars = {}
    for k, key in enumerate(keys):
        per = [flat(100.0) for _ in range(20)]
        per[k + 1] = [100.0] * 4 + [100.0 * (1 + RETURNS[k])] * 9
        bars[key] = per
    p = make(days, bars)
    W, N = empty(p)
    for k, key in enumerate(keys):
        hold(W, N, p, key, (k + 1, 3), (k + 1, 4), 1.0)
    return p, go(W, N, p, costs=default_model())


def test_summary_fields_and_values_on_a_hand_made_case():
    """l.192-194, l.227-229 with CONVENTIONS-INTRADAY.md section 8 (reading R12)."""
    p, res = _summary_case()
    s = metrics.summarize(res)
    assert set(SUMMARY_KEYS) <= set(s), sorted(set(SUMMARY_KEYS) - set(s))
    c = cent(100.0)
    g = [100.0 * (1 + r) / 100.0 - 1.0 for r in RETURNS]
    rets = [x - 2 * c for x in g]
    daily = np.zeros(20)
    gross = np.zeros(20)
    for k, x in enumerate(g):
        daily[k + 1] = (1 + x - c) * (1 - c) - 1.0
        gross[k + 1] = x
    close(arr(res, "daily_excess"), daily)
    assert s["sessions"] == 20 and s["years"] == round(20 / 252, 2)
    assert str(s["first"])[:10] == "2024-03-04" and str(s["last"])[:10] == "2024-04-01"
    assert s["trades"] == 7 and s["distinct_keys_traded"] == 7
    assert s["trades_per_day"] == pytest.approx(7 / 20)
    assert s["win_rate"] == pytest.approx(5 / 7)
    assert s["avg_win"] == pytest.approx(np.mean(rets[:5]), rel=1e-9)
    assert s["avg_loss"] == pytest.approx(np.mean(rets[5:]), rel=1e-9)
    assert s["expectancy_per_trade"] == pytest.approx(np.mean(rets), rel=1e-9)
    assert s["median_trade"] == pytest.approx(rets[3], rel=1e-9)
    assert s["avg_segments_held"] == pytest.approx(1.0) and s["avg_nights_held"] == pytest.approx(0.0, abs=1e-15)
    assert s["mean_excess_annual"] == pytest.approx(daily.mean() * 252, rel=1e-9)
    assert s["gross_mean_excess_annual"] == pytest.approx(gross.mean() * 252, rel=1e-9)
    assert s["cost_annual"] == pytest.approx(7 * 2 * c / 20 * 252, rel=1e-9)
    assert s["vol_annual"] == pytest.approx(daily.std(ddof=1) * math.sqrt(252), rel=1e-9)
    assert s["sharpe"] == pytest.approx(stats.sharpe(daily), rel=1e-9)
    assert s["t_hac"] == pytest.approx(stats.hac_tstat(daily), rel=1e-9)
    eq = np.cumprod(1 + daily)
    dd = 1 - eq / np.maximum.accumulate(eq)
    assert s["max_drawdown"] == pytest.approx(dd.max(), rel=1e-9)
    assert s["longest_underwater_sessions"] == 14                 # from day 6 to the end, never back to the peak
    assert {int(k): float(v) for k, v in s["by_year"].items()} == {2024: round(float(np.prod(1 + daily) - 1), 5)}
    assert s["n_years_active"] == 1 and s["share_positive_years"] == pytest.approx(1.0)
    assert s["top_year_share_of_pnl"] == pytest.approx(1.0)
    assert s["exposure"] == pytest.approx(7 * (1 / 14) / 20, rel=1e-9)
    assert s["turnover_annual"] == pytest.approx(7 * 2.0 / 20 * 252, rel=1e-9)
    assert s["share_of_pnl_top5_keys"] == pytest.approx(sum(rets[:5]) / sum(rets), rel=0.01)   # about 1.198


def test_summary_of_a_rule_that_never_trades():
    p = make(MARCH[:5], {"AAA": [flat(100.0)] * 5})
    W, N = empty(p)
    s = metrics.summarize(go(W, N, p))
    assert s["sessions"] == 5 and s["trades"] == 0 and s["trades_per_day"] == 0
    assert s["mean_excess_annual"] == 0.0 and s["n_years_active"] == 0 and s["distinct_keys_traded"] == 0


# ================================================================================ section 10: the contract
def test_the_base_class_rejects_unknown_parameters():
    """l.233-235."""
    class _P(StockStrategy):
        name = "params"
        defaults = {"lookback": 5}
        bar_minutes = 30

        def weights(self, panel):
            return empty(panel)

    assert _P().params["lookback"] == 5 and _P(lookback=3).params["lookback"] == 3
    with pytest.raises((ValueError, TypeError, KeyError)):
        _P(nonsense=1)


# ================================================================================ section 3: the look-ahead test
LEAK_DAYS = pd.DatetimeIndex(list(cal.sessions("2024-11-18", "2024-12-06")))   # 14 sessions; the 9th closes at 13:00
EARLY_DAY = 8


def leak_panel(bar_minutes: int = 30, seed: int = 0, with_ref: bool = False) -> StockPanel:
    """Three keys over 14 sessions with every field a rule may or may not read: random-walk bars (8% without a
    trade), official opens and closes off the bars, dividends, a split and a spin-off, a universe that CCC joins on
    day 3, ranks and sectors that change with the month, the read-ahead flags, the calendar, rf and VIX."""
    days = LEAK_DAYS
    D, K, B = len(days), 3, 390 // bar_minutes
    early = np.array([cal.is_early_close(x) for x in days])
    assert early.argmax() == EARLY_DAY and early.sum() == 1
    n_bars = np.where(early, 210 // bar_minutes, B).astype(int)
    rng = np.random.default_rng(seed)
    split = np.ones((D, K))
    split[10, 2] = 2.0
    dividend = np.zeros((D, K))
    dividend[6, 0], dividend[9, 1], dividend[12, 0] = 0.4, 0.3, 0.5
    spin = np.zeros((D, K))
    spin[8, 2] = 1.5
    level = np.array([100.0, 80.0, 120.0])[None, :] / np.cumprod(split, axis=0)
    start = level * np.exp(np.cumsum(rng.normal(0.0, 0.01, size=(D, K)), axis=0))
    o = start[:, None, :] * np.exp(np.cumsum(rng.normal(0.0, 0.002, size=(D, B, K)), axis=1))
    c = o * (1.0 + rng.normal(0.0, 0.001, size=(D, B, K)))
    h, l = np.maximum(o, c) * 1.0008, np.minimum(o, c) * 0.9992
    vw = (o + h + l + c) / 4.0
    v = rng.integers(10_000, 50_000, size=(D, B, K)).astype(float)
    n = rng.integers(20, 200, size=(D, B, K)).astype(float)
    silent = rng.random((D, B, K)) < 0.08
    silent |= np.arange(B)[None, :, None] >= n_bars[:, None, None]
    for x in (o, h, l, c, vw):
        x[silent] = np.nan
    v[silent], n[silent] = 0.0, 0.0
    O = start * (1.0 + rng.normal(0.0, 0.0005, size=(D, K)))
    C = start * np.exp(rng.normal(0.0, 0.01, size=(D, K)))
    H, L = np.nanmax(h, axis=1) * 1.0005, np.nanmin(l, axis=1) * 0.9995
    V, VW = v.sum(axis=1) * 1.25, np.nanmean(vw, axis=1)
    U = np.ones((D, K))
    U[:3, 2] = 0.0
    rank = np.where(np.arange(D)[:, None] < 9, [[5.0, 17.0, 40.0]], [[6.0, 15.0, 38.0]])
    rank[:3, 2] = np.nan
    sector = np.where(np.arange(D)[:, None] < 9, [[4.0, 2.0, -1.0]], [[4.0, 7.0, 3.0]])
    exdate = ((split != 1) | (dividend > 0) | (spin > 0)).astype(float)
    added, removed = np.zeros((D, K)), np.zeros((D, K))
    added[8, 0], added[11, 1], added[3, 2] = 1.0, 1.0, 1.0
    removed[5, 0], removed[13, 2] = 1.0, 1.0
    flags = {name: np.zeros(D) for name in ("fomc", "cpi", "empsit", "opex", "month_end")}
    flags["fomc"][[3, 11]] = 1.0
    flags["cpi"][2] = 1.0
    flags["empsit"][13] = 1.0
    flags["month_end"][8] = 1.0
    known = {"exdate": exdate, "added": added, "removed": removed, "early_close": early.astype(float), **flags}
    aux = {"rf": 0.045 + 0.001 * rng.random(D), "VIX": 15.0 + 5.0 * rng.random(D)}
    ref = None
    if with_ref:
        from qlab.stocks.panel import FundRef
        fo = 500.0 * np.exp(np.cumsum(rng.normal(0.0, 0.001, size=(D, B)), axis=1))
        fc = fo * (1.0 + rng.normal(0.0, 0.0005, size=(D, B)))
        outside = np.arange(B)[None, :] >= n_bars[:, None]
        fo[outside], fc[outside] = np.nan, np.nan
        fO, fC = fo[:, 0] * 1.0001, np.array([fc[d, n_bars[d] - 1] for d in range(D)])
        fnight = np.r_[np.nan, fO[1:] / fC[:-1] - 1.0]
        ref = {"SPY": FundRef(fo, np.fmax(fo, fc) * 1.0002, np.fmin(fo, fc) * 0.9998, fc,
                              np.where(outside, 0.0, 1e5), (fo + fc) / 2.0, fO, fC, fnight, fC / fO - 1.0)}
    return StockPanel(days, ["AAA", "BBB", "CCC"], o, h, l, c, v, O, C, n_bars, bar_minutes=bar_minutes, n=n, vw=vw,
                      H=H, L=L, V=V, VW=VW, split=split, dividend=dividend, spin_value=spin, U=U, rank=rank,
                      sector=sector, ref=ref, known=known, aux=aux)


def _f(x, scale):
    """A smooth map of a field into (0, 0.1): any change of x changes the weight; NaN and infinities count as 0."""
    x = np.nan_to_num(np.asarray(x, dtype=float), nan=0.0, posinf=0.0, neginf=0.0)
    return 0.1 * np.tanh(np.abs(x) / scale)


def _prev(x):
    x = np.asarray(x, dtype=float)
    out = np.full_like(x, np.nan)
    out[1:] = x[:-1]
    return out


def _ahead(x, k: int):
    """Row d holds day d+k's row (NaN beyond the panel)."""
    x = np.asarray(x, dtype=float)
    out = np.full_like(x, np.nan)
    if k < len(x):
        out[:len(x) - k] = x[k:]
    return out


def _carry(c):
    """The last traded close so far today, bar by bar (NaN before the day's first trade)."""
    out = np.array(c, dtype=float, copy=True)
    for b in range(1, out.shape[1]):
        out[:, b] = np.where(np.isnan(out[:, b]), out[:, b - 1], out[:, b])
    return out


def _nbars(p) -> np.ndarray:
    return np.asarray(p.n_bars, dtype=int)


def _zeros(p):
    D, B, K = np.asarray(p.o).shape
    return np.zeros((D, B, K)), np.zeros((D, K))


def _valid(W, N, p):
    """Zero where U is not 1 (so a weight only rises inside the universe) and beyond each session's last bar."""
    U = (np.nan_to_num(np.asarray(p.U, dtype=float), nan=0.0) == 1.0).astype(float)
    B = W.shape[1]
    inside = np.arange(B)[None, :, None] < _nbars(p)[:, None, None]
    return np.where(inside, W * U[:, None, :], 0.0), N * U


def _flag(p, name, k: int):
    """known[name] of day d + k, as 0/1 (NaN or anything but 1 counts as 0)."""
    x = np.asarray(p.known[name], dtype=float)
    return (np.nan_to_num(_ahead(x, k), nan=0.0) == 1.0).astype(float)


def rule(name: str, fn, bar_minutes: int = 30):
    """A rule object (l.233-235) whose weights are fn(panel), made valid by _valid."""
    cls = type("_Rule_" + name, (StockStrategy,), {
        "name": name, "defaults": {}, "bar_minutes": bar_minutes,
        "weights": lambda self, panel: _valid(*fn(panel), panel)})
    return cls()


# ---------------------------------------------------------------- honest rules
def honest_everything(p):
    """Every source section 3 allows: earlier days' C, H, V and day; bars 0 to b-1 for W[d, b]; O[d] and night[d]
    from bar 1; for N[d], bars 0 to n_bars - 2 (those ending by 15:45 or 12:45), O[d] and night[d]."""
    W, N = _zeros(p)
    D, B, K = W.shape
    seen = _carry(np.asarray(p.c, dtype=float))
    yesterday = 0.5 * _f(_prev(p.C), 100) + 0.3 * _f(np.log1p(np.nan_to_num(_prev(p.V))), 20) + \
        0.2 * _f(_prev(p.H), 100) + 0.1 * _f(_prev(p.day), 0.01)
    today = 0.5 * _f(p.O, 100) + 0.5 * _f(p.night, 0.01)
    W[:, 0] = yesterday
    W[:, 1:] = yesterday[:, None] + _f(seen[:, :-1], 100) + today[:, None]
    N[:] = yesterday + _f(seen[np.arange(D), np.maximum(_nbars(p) - 2, 0)], 100) + today
    return W, N


def honest_universe_rank_sector(p):
    """U, rank and sector of the same day (l.115)."""
    W, N = _zeros(p)
    w = 0.05 + 0.002 * np.nan_to_num(np.asarray(p.rank, dtype=float)) + 0.01 * (np.asarray(p.sector, float) + 1)
    W[:] = w[:, None, :]
    N[:] = w
    return W, N


def known_ahead(name: str, k: int):
    def fn(p):
        W, N = _zeros(p)
        w = 0.3 * _flag(p, name, k)
        W[:] = w[:, None, :]
        N[:] = w
        return W, N
    return fn


def honest_calendar_any_time(p):
    """The calendar flags may be read any time (l.92)."""
    W, N = _zeros(p)
    w = 0.2 * _flag(p, "fomc", 3) + 0.05 * _flag(p, "early_close", 1) + 0.05 * _flag(p, "month_end", 4)
    W[:, :, 0] = w[:, None]
    N[:, 0] = w
    return W, N


def night_on_bar(offset: int, only_early: bool = False):
    """N[d] from the close of bar n_bars[d] - offset (offset 2: the last bar that ends by 15:45 or 12:45; offset 1:
    the last bar, 15:30-16:00, 15:45-16:00 or 12:30-13:00)."""
    def fn(p):
        W, N = _zeros(p)
        D = W.shape[0]
        seen = _carry(np.asarray(p.c, dtype=float))
        N[:] = 0.1 + _f(seen[np.arange(D), _nbars(p) - offset], 100)
        if only_early:
            N[_nbars(p) == W.shape[1]] = 0.0
        return W, N
    return fn


def honest_open_and_night_from_bar_1(p):
    """O[d] and night[d] from bar 1 on, and for N[d] (l.114, l.116-118)."""
    W, N = _zeros(p)
    w = 0.1 + _f(p.O, 100) + _f(p.night, 0.01)
    W[:, 1:] = w[:, None, :]
    N[:] = w
    return W, N


def honest_yesterdays_vix(p):
    W, N = _zeros(p)
    w = _f(_prev(p.aux["VIX"]), 20)
    W[:, :, 0] = w[:, None]
    N[:, 0] = w
    return W, N


# ---------------------------------------------------------------- rules that look ahead
def night_on(field: str, scale: float):
    """N[d] from day d's own daily field, which includes the last minutes (l.118-119)."""
    def fn(p):
        W, N = _zeros(p)
        x = np.asarray(getattr(p, field), dtype=float)
        if field == "V":
            x = np.log1p(np.nan_to_num(x))
        N[:] = 0.1 + _f(x, scale)
        return W, N
    return fn


def night_on_the_1530_bar(p):
    """N[d] from bar 12 (15:30-16:00) of a full 30-minute session."""
    W, N = _zeros(p)
    N[:] = 0.1 + _f(np.asarray(p.c, dtype=float)[:, 12], 100)
    return W, N


def bar0_on(field: str, scale: float):
    """W[d, 0] from O[d] or night[d] (allowed only from bar 1, l.114)."""
    def fn(p):
        W, N = _zeros(p)
        W[:, 0] = 0.1 + _f(getattr(p, field), scale)
        return W, N
    return fn


def bar_on_its_own(field: str, scale: float):
    """W[d, b] from bar b's own o, c or v (l.114: bars 0 to b-1 only)."""
    def fn(p):
        W, N = _zeros(p)
        x = np.asarray(getattr(p, field), dtype=float)
        if field == "v":
            x = np.log1p(x)
        W[:, 1:] = 0.1 + _f(x[:, 1:], scale)
        return W, N
    return fn


def tomorrows(field: str, scale: float, where: str):
    """Day d's weights (all bars, or the night) from day d+1's daily field or first bar."""
    def fn(p):
        W, N = _zeros(p)
        x = np.asarray(p.o, dtype=float)[:, 0] if field == "o0" else np.asarray(getattr(p, field), dtype=float)
        w = 0.1 + _f(_ahead(x, 1), scale)
        if where == "night":
            N[:] = w
        else:
            W[:] = w[:, None, :]
        return W, N
    return fn


def todays_vix(where: str):
    def fn(p):
        W, N = _zeros(p)
        w = 0.1 + _f(p.aux["VIX"], 20)
        if where == "night":
            N[:, 0] = w
        else:
            W[:, :, 0] = w[:, None]
        return W, N
    return fn


def calls_fill(p):
    W, N = _zeros(p)
    W[:, 1:] = 0.1 + _f(np.asarray(p.fill())[:, :-1], 100)
    return W, N


def night_on_the_funds_close(p):
    W, N = _zeros(p)
    N[:, 0] = 0.1 + _f(np.asarray(p.ref["SPY"].C, dtype=float), 500)
    return W, N


def bars_on_the_funds_bar(own: bool):
    """W[d, b] from the fund's bar b (own=True, a leak) or bar b-1 (allowed)."""
    def fn(p):
        W, N = _zeros(p)
        fc = np.asarray(p.ref["SPY"].c, dtype=float)
        x = fc[:, 1:] if own else _carry(fc[:, :, None])[:, :-1, 0]
        W[:, 1:, 0] = 0.1 + _f(x, 500)
        return W, N
    return fn


SEEDS = (5, 11)


def _check(strategy, panel, seed=5):
    return leak.check(strategy, panel, n_points=12, deep_days=3, idle_days=2, max_change_points=3000, seed=seed)


def assert_passes(strategy, panel, seeds=SEEDS):
    for seed in seeds:
        out = _check(strategy, panel, seed)
        assert out["ok"], (strategy.name, seed, list(out["failures"])[:3])
        assert list(out["failures"]) == [] and int(out["points_tested"]) >= 1


def assert_caught(strategy, panel, seeds=SEEDS):
    for seed in seeds:
        out = _check(strategy, panel, seed)
        assert not out["ok"] and len(out["failures"]) >= 1, f"{strategy.name} passed the look-ahead test (seed {seed})"


HONEST = [
    ("honest_everything_allowed", honest_everything),
    ("honest_universe_rank_and_sector_of_the_day", honest_universe_rank_sector),
    ("honest_exdate_5_sessions_ahead", known_ahead("exdate", 5)),
    ("honest_added_2_sessions_ahead", known_ahead("added", 2)),
    ("honest_removed_2_sessions_ahead", known_ahead("removed", 2)),
    ("honest_calendar_any_time", honest_calendar_any_time),
    ("honest_night_on_the_last_bar_before_the_cutoff", night_on_bar(2)),
    ("honest_open_and_night_from_bar_1", honest_open_and_night_from_bar_1),
    ("honest_yesterdays_vix", honest_yesterdays_vix),
]


@pytest.mark.parametrize("name, fn", HONEST, ids=[h[0] for h in HONEST])
def test_rules_that_obey_the_page_pass_the_look_ahead_test(name, fn):
    """l.90-92, l.114-119, l.128-139: what a rule may know passes, on a panel with gaps, events and an early close."""
    assert_passes(rule(name, fn), leak_panel())


CHEATS = [
    ("night_on_todays_close", night_on("C", 100)),
    ("night_on_todays_high", night_on("H", 100)),
    ("night_on_todays_low", night_on("L", 100)),
    ("night_on_todays_volume", night_on("V", 20)),
    ("night_on_todays_vwap", night_on("VW", 100)),
    ("night_on_todays_day_return", night_on("day", 0.01)),
    ("night_on_the_1530_bar", night_on_the_1530_bar),
    ("night_on_the_last_bar_of_each_day", night_on_bar(1)),
    ("night_on_the_last_bar_of_the_early_close", night_on_bar(1, only_early=True)),
    ("bar_0_on_todays_open", bar0_on("O", 100)),
    ("bar_0_on_todays_night", bar0_on("night", 0.01)),
    ("bar_on_its_own_close", bar_on_its_own("c", 100)),
    ("bar_on_its_own_open", bar_on_its_own("o", 100)),
    ("bar_on_its_own_volume", bar_on_its_own("v", 10)),
    ("night_on_tomorrows_open", tomorrows("O", 100, "night")),
    ("day_on_tomorrows_close", tomorrows("C", 100, "day")),
    ("day_on_tomorrows_first_bar", tomorrows("o0", 100, "day")),
    ("day_on_tomorrows_night", tomorrows("night", 0.01, "day")),
    ("night_on_tomorrows_volume", tomorrows("V", 1e6, "night")),
    ("exdate_6_sessions_ahead", known_ahead("exdate", 6)),
    ("added_3_sessions_ahead", known_ahead("added", 3)),
    ("removed_3_sessions_ahead", known_ahead("removed", 3)),
    ("bars_on_todays_vix", todays_vix("day")),
    ("night_on_todays_vix", todays_vix("night")),
]


@pytest.mark.parametrize("name, fn", CHEATS, ids=[c[0] for c in CHEATS])
def test_rules_that_look_ahead_are_caught(name, fn):
    """l.114-119, l.128-139 (reading R9 for the VIX rules)."""
    assert_caught(rule(name, fn), leak_panel())


def bar_reads_only_itself(b: int, field: str):
    """Holds something only in bar b, on bar b's own o or c (l.114: bars 0 to b-1 only)."""
    def fn(p):
        W, N = _zeros(p)
        W[:, b] = 0.1 + _f(np.asarray(getattr(p, field), dtype=float)[:, b], 100)
        return W, N
    return fn


@pytest.mark.parametrize("b, field", [(1, "o"), (5, "c"), (11, "c")])
def test_a_rule_that_reads_one_bar_of_its_own_is_caught(b, field):
    """l.114, l.130. Added after the mutation runs: the rules above that read every bar's own data are also caught
    at the close (bar 12 is corrupted there), so they could not show a look-ahead test that corrupts the bars after
    b instead of bar b onward."""
    assert_caught(rule(f"bar_{b}_on_its_own_{field}", bar_reads_only_itself(b, field)), leak_panel())


@pytest.mark.parametrize("offset, caught", [(2, False), (1, True)])
def test_the_close_decision_with_15_minute_bars_may_read_bars_0_to_24_not_25(offset, caught):
    """l.116-118: for 15-minute bars N[d] may read bars 0 to 24 (0 to 12 on a 13:00 day), not the last bar."""
    p = leak_panel(bar_minutes=15)
    strategy = rule(f"night_on_15_minute_bar_offset_{offset}", night_on_bar(offset), bar_minutes=15)
    (assert_caught if caught else assert_passes)(strategy, p)


def test_a_rule_that_calls_the_engines_fill_never_passes():
    """l.94, l.235: the rule gets the rules view, on which fill() raises."""
    strategy = rule("calls_fill", calls_fill)
    for seed in SEEDS:
        try:
            out = _check(strategy, leak_panel(), seed)
        except RuntimeError:
            continue
        assert not out["ok"] and len(out["failures"]) >= 1


@pytest.mark.parametrize("name, fn, caught", [
    ("night_on_the_funds_close", night_on_the_funds_close, True),
    ("bars_on_the_funds_own_bar", bars_on_the_funds_bar(own=True), True),
    ("bars_on_the_funds_bar_before", bars_on_the_funds_bar(own=False), False),
])
def test_the_funds_follow_the_same_rules(name, fn, caught):
    """l.115 ("ref under the same rules as the stocks"), l.131 ("and the funds the same way")."""
    p = leak_panel(with_ref=True)
    (assert_caught if caught else assert_passes)(rule(name, fn), p)


def test_the_look_ahead_test_reports_its_points_and_leaves_the_panel_alone():
    """l.128-139 with CONVENTIONS-INTRADAY.md section 3: every change point is tried; the result says how many."""
    p = leak_panel()
    before = {name: np.array(getattr(p, name), dtype=float, copy=True) for name in ("o", "c", "O", "C", "night", "U")}
    out = _check(rule("honest_everything_allowed", honest_everything), p)
    assert {"ok", "failures", "points_tested", "change_points_total", "change_points_tested"} <= set(out)
    assert out["ok"] and int(out["change_points_tested"]) == int(out["change_points_total"]) > 100
    assert int(out["points_tested"]) >= int(out["change_points_tested"])
    for name, value in before.items():
        np.testing.assert_array_equal(np.asarray(getattr(p, name), dtype=float), value, err_msg=name)


# ================================================================================ section 9: the stock-swap twin
def swap(W, N, p, seed, match=None):
    """stock_swap's twin as (W, N, dropped or None) (reading R10)."""
    rng = np.random.default_rng(seed)
    out = twins.stock_swap(W, N, p, rng) if match is None else twins.stock_swap(W, N, p, rng, match=match)
    if isinstance(out, dict):
        return np.asarray(out["W"], float), np.asarray(out["N"], float), out.get("dropped")
    if len(out) == 3:
        return np.asarray(out[0], float), np.asarray(out[1], float), out[2]
    return np.asarray(out[0], float), np.asarray(out[1], float), None


def segment_table(W, N, p) -> np.ndarray:
    """T x K: the weights in time order (l.110-112)."""
    return np.array([N[d] if b == "close" else W[d, b] for d, b in timeline(p)])


def runs_of(S: np.ndarray) -> list:
    out = []
    T, K = S.shape
    for k in range(K):
        i = 0
        while i < T:
            if S[i, k] != 0:
                j = i
                while j + 1 < T and S[j + 1, k] != 0:
                    j += 1
                out.append((k, i, j, S[i:j + 1, k].copy()))
                i = j + 1
            else:
                i += 1
    return out


def check_twin(W, N, p, W2, N2) -> dict:
    """The twin's runs are the rule's trades moved whole (same first and last segment, same weights segment by
    segment) to keys in the universe with a daily bar at the entry, never two at once in one key (l.198-203).
    Returns {the rule trade's entry moment: (rule key, twin key or None when dropped)}."""
    t = timeline(p)
    assert W2.shape == W.shape and N2.shape == N.shape
    for x in (W2, N2):
        assert np.isfinite(x).all() and (x >= -1e-12).all()
    assert (W2.sum(axis=2) <= 1 + 1e-9).all() and (N2.sum(axis=1) <= 1 + 1e-9).all()
    assert (W2[np.arange(W2.shape[1])[None, :] >= _nbars(p)[:, None]] == 0).all()
    rule_runs, twin_runs = runs_of(segment_table(W, N, p)), runs_of(segment_table(W2, N2, p))
    used = [False] * len(twin_runs)
    moved = {}
    U, O, C = np.asarray(p.U, float), np.asarray(p.O, float), np.asarray(p.C, float)
    keys = list(p.keys)
    for k, i, j, prof in rule_runs:
        hit = None
        for m, (k2, i2, j2, prof2) in enumerate(twin_runs):
            if not used[m] and i2 == i and j2 == j and np.allclose(prof2, prof, rtol=0.0, atol=1e-15):
                hit = m
                break
        assert t[i] not in moved
        if hit is None:
            moved[t[i]] = (keys[k], None)
            continue
        used[hit] = True
        k2 = twin_runs[hit][0]
        d = t[i][0]
        assert U[d, k2] == 1.0, f"trade entering at {t[i]} moved to {keys[k2]}, outside the universe that day"
        assert np.isfinite(O[d, k2]) and np.isfinite(C[d, k2]), f"moved to {keys[k2]}, which has no bar on day {d}"
        moved[t[i]] = (keys[k], keys[k2])
    assert all(used), "the twin holds something that is not one of the rule's trades moved whole"
    return moved


def _twin_case():
    """Six keys over ten sessions (too short for any volatility to be known, so every key draws from all eligible
    keys under either `match`). FFF is out of the universe on days 0 to 4; EEE has no daily bar on day 3. Eight
    trades, two of which overlap others, with at least one empty segment between any two that do not."""
    keys = ["AAA", "BBB", "CCC", "DDD", "EEE", "FFF"]
    bars = {k: [flat(100.0 + 7 * i)] * 10 for i, k in enumerate(keys)}
    bars["EEE"] = [flat(128.0)] * 3 + [None] + [flat(128.0)] * 6
    U = np.ones((10, 6))
    U[:5, 5] = 0.0
    p = make(MARCH[:10], bars, U=U)
    W, N = empty(p)
    hold(W, N, p, "AAA", (1, 2), (1, 6), 0.11)                      # T1
    hold(W, N, p, "BBB", (1, "close"), (2, 4), 0.12)                # T2, resized at bar 4 of day 2
    hold(W, N, p, "BBB", (2, 4), (3, 0), 0.15)
    hold(W, N, p, "CCC", (3, 1), (3, "close"), 0.13)                # T3, on EEE's day without a bar
    hold(W, N, p, "AAA", (4, 6), (6, "close"), 0.14)                # T4
    hold(W, N, p, "DDD", (4, 1), (4, 9), 0.16)                      # T5, overlaps T4
    hold(W, N, p, "CCC", (5, 3), (5, 4), 0.17)                      # T6, overlaps T4
    hold(W, N, p, "EEE", (7, 0), (8, 2), 0.18)                      # T7
    hold(W, N, p, "FFF", (8, 5), (9, 3), 0.19)                      # T8
    go(W, N, p)                                                     # the rule itself is valid
    return p, W, N


@pytest.mark.parametrize("match", [None, "none", "vol_quintile"])
def test_stock_swap_moves_each_trade_whole_to_an_eligible_key_and_never_doubles_a_key(match):
    """l.198-203, l.217-218: same entry and exit moments and weights, same number of simultaneous positions, only
    keys in the universe with a price at the entry, never two moved trades in one key at once. Ten sessions are too
    few for a known volatility, so the default match draws from all eligible keys too (l.209-210)."""
    p, W, N = _twin_case()
    S = segment_table(W, N, p)
    draws = {}
    for seed in range(200):
        W2, N2, dropped = swap(W, N, p, seed, match)
        moved = check_twin(W, N, p, W2, N2)
        assert all(k2 is not None for _, k2 in moved.values()), "a trade was dropped although keys were free"
        assert dropped is None or int(dropped) == 0
        S2 = segment_table(W2, N2, p)
        np.testing.assert_allclose(S2.sum(axis=1), S.sum(axis=1), rtol=0.0, atol=1e-12)     # the same exposure
        assert ((S2 != 0).sum(axis=1) == (S != 0).sum(axis=1)).all()                       # the same positions
        for entry, (_, k2) in moved.items():
            draws.setdefault(entry, []).append(k2)
    T1, T3, T4, T5, T6, T7, T8 = (1, 2), (3, 1), (4, 6), (4, 1), (5, 3), (7, 0), (8, 5)
    for entry in (T1, T3, T5, T4):
        assert "FFF" not in draws[entry], f"the trade entering at {entry} moved to FFF, out of the universe then"
    assert "EEE" not in draws[T3], "moved to EEE, which has no daily bar on the entry day"
    for entry in (T6, T7, T8):
        assert "FFF" in draws[entry], f"the trade entering at {entry} was never moved to FFF, eligible by then"
    for entry, pool in ((T1, ["AAA", "BBB", "CCC", "DDD", "EEE"]), (T7, list(p.keys))):
        got = pd.Series(draws[entry]).value_counts()
        assert all(got.get(k, 0) >= 15 for k in pool), (entry, got.to_dict())       # uniform: about 40 or 33 each
    for a, b in ((T4, T5), (T4, T6)):                                # overlapping trades never share a key
        assert all(x != y for x, y in zip(draws[a], draws[b]))


def _drop_case():
    """T1 holds AAA from day 1 to the close of day 6 (AAA leaves the universe on day 4); T2 holds BBB on day 5. When
    T1's twin draws BBB, nothing is left for T2 on day 5 and it is dropped; when it draws AAA, T2 keeps BBB."""
    U = np.ones((8, 2))
    U[4:, 0] = 0.0
    p = make(MARCH[:8], {"AAA": [flat(100.0)] * 8, "BBB": [flat(50.0)] * 8}, U=U)
    W, N = empty(p)
    hold(W, N, p, "AAA", (1, 0), (6, "close"), 0.4)
    hold(W, N, p, "BBB", (5, 2), (5, 8), 0.3)
    go(W, N, p)
    return p, W, N


def test_stock_swap_drops_a_trade_when_no_key_is_free_and_counts_it():
    """l.198-201, l.211-212 (reading R10): taken in order of entry, so it is always the later trade that is dropped."""
    p, W, N = _drop_case()
    seen = {"dropped": 0, "kept": 0}
    for seed in range(40):
        W2, N2, dropped = swap(W, N, p, seed)
        moved = check_twin(W, N, p, W2, N2)
        first, second = moved[(1, 0)], moved[(5, 2)]
        assert first[1] is not None, "the earlier trade was dropped"
        if second[1] is None:
            seen["dropped"] += 1
            assert first[1] == "BBB"
            assert dropped is None or int(dropped) == 1
        else:
            seen["kept"] += 1
            assert first[1] == "AAA" and second[1] == "BBB"
            assert dropped is None or int(dropped) == 0
    assert seen["dropped"] > 0 and seen["kept"] > 0, seen
    out = twins.twin_test(W, N, p, free(), n=40, seed=3)
    assert out["dropped_trades"] > 0


# ---------------------------------------------------------------- volatility quintiles (version 1.1)
VOL_DAYS = sessions("2024-01-02", 70)          # 2 January to 11 April 2024; day 62 is 2 April, day 64 is 4 April
SIGMA = {"K0": 0.004, "K1": 0.005, "K2": 0.008, "K3": 0.010, "K4": 0.016, "K5": 0.020, "K6": 0.032, "K7": 0.040,
         "K8": 0.064, "K9": 0.080}             # two keys a quintile, every two at least 1.25 apart
QUINTILE = {k: 1 + i // 2 for i, k in enumerate(SIGMA)}


def _vol_path(sigma: float, overnight: bool, start: int = 0, halts=(), spike=None):
    """One key's 70 sessions: close-to-close total returns of +sigma and -sigma in turn from `start` on (no bar
    before it), made over the night (overnight=True: the open jumps, the day is flat) or during the day (the open is
    the last close); no daily bar on the `halts` days; spike = (day, return) replaces one return."""
    bars, daily, close_ = [], [], 100.0
    for d in range(70):
        if d < start or d in halts:
            bars.append(None)
            daily.append(None)
            continue
        r = 0.0 if d == start else (sigma if d % 2 == 0 else -sigma)
        if spike is not None and d == spike[0]:
            r = spike[1]
        o_ = close_ * (1 + r) if overnight else close_
        c_ = o_ if overnight else o_ * (1 + r)
        bars.append(flat(o_))
        daily.append((o_, c_))
        close_ = c_
    return bars, daily


def vol_panel(extra=None, halts=None, spike_k0=False, U_zero=()):
    """K0 to K9 (SIGMA) plus `extra` keys {name: (sigma, start)}; odd keys move overnight, even ones in the day, so
    a volatility from `day` alone or `night` alone would rank them wrongly. halts {key: days without a bar}."""
    halts = halts or {}
    spec = {k: (s, 0) for k, s in SIGMA.items()}
    spec.update(extra or {})
    bars, daily = {}, {}
    for i, (key, (sigma, start)) in enumerate(spec.items()):
        spike = (62, 1.0) if spike_k0 and key == "K0" else None
        bars[key], daily[key] = _vol_path(sigma, overnight=i % 2 == 1, start=start, halts=halts.get(key, ()),
                                          spike=spike)
    U = np.ones((70, len(spec)))
    for key in U_zero:
        U[:, list(spec).index(key)] = 0.0
    return make(VOL_DAYS, bars, daily=daily, U=U)


def _draws(p, W, N, seeds=200, match=None) -> dict:
    out = {}
    for seed in range(seeds):
        W2, N2, dropped = swap(W, N, p, seed, match)
        moved = check_twin(W, N, p, W2, N2)
        for entry, (_, k2) in moved.items():
            out.setdefault(entry, []).append(k2)
        out.setdefault("dropped", []).append(dropped)
    return out


def _quintile_case(spike_k0=False):
    """Day 62 (2 April 2024): ten known volatilities in the universe, two a quintile. K9's bars start on day 21, so
    exactly 40 returns of the 60 sessions before day 62 are present (known); B39's start on day 22 (39: unknown);
    U2's on day 30 (unknown); OUT has a known volatility but is never in the universe. Four one-to-two-bar trades on
    day 62, apart from each other: in K4 (quintile 3), K0 (1), K9 (5) and B39 (unknown)."""
    p = vol_panel(extra={"K9": (0.080, 21), "B39": (0.0045, 22), "U2": (0.030, 30), "OUT": (0.013, 0)}, U_zero=("OUT",),
                  spike_k0=spike_k0)
    W, N = empty(p)
    hold(W, N, p, "K4", (62, 1), (62, 3), 0.2)
    hold(W, N, p, "K0", (62, 4), (62, 6), 0.2)
    hold(W, N, p, "K9", (62, 7), (62, 9), 0.2)
    hold(W, N, p, "B39", (62, 10), (62, 12), 0.2)
    go(W, N, p)
    return p, W, N


@pytest.mark.parametrize("spike_k0", [False, True])
def test_the_default_twin_draws_from_the_rules_volatility_quintile_of_the_entry_day(spike_k0):
    """l.198-201, l.205-210 (reading R17): the volatility is the standard deviation of the close-to-close total returns over the
    60 sessions before the entry day, with at least 40 present; quintiles among the keys in that day's universe with
    a known volatility; a key with an unknown volatility draws among the others with an unknown volatility. With
    spike_k0, K0 doubles on the entry day itself, which the volatility must not see."""
    p, W, N = _quintile_case(spike_k0)
    draws = _draws(p, W, N)
    pools = {(62, 1): ["K4", "K5"], (62, 4): ["K0", "K1"], (62, 7): ["K8", "K9"], (62, 10): ["B39", "U2"]}
    for entry, pool in pools.items():
        got = pd.Series(draws[entry]).value_counts().to_dict()
        assert set(got) <= set(pool), (entry, got)
        assert all(got.get(k, 0) >= 50 for k in pool), (entry, got)          # uniform: about 100 each


def test_match_none_draws_from_every_eligible_key():
    """l.218: match="none" draws from any eligible key (never one outside the universe)."""
    p, W, N = _quintile_case()
    draws = _draws(p, W, N, match="none")
    got = pd.Series(draws[(62, 1)]).value_counts().to_dict()
    assert "OUT" not in got and len(got) >= 10, got
    eligible = [k for k in p.keys if k != "OUT"]
    assert set(got) <= set(eligible)


def _fallback_case(halted: tuple):
    """T1 holds K4 (quintile 3) from day 62 to day 66; T2 holds K5 (quintile 3) on day 64, when the keys in `halted`
    (K4 among them) have no daily bar. When T1's twin draws K5, quintile 3 has nothing left for T2."""
    p = vol_panel(halts={k: (64,) for k in halted})
    W, N = empty(p)
    hold(W, N, p, "K4", (62, 1), (66, 1), 0.2)
    hold(W, N, p, "K5", (64, 2), (64, 8), 0.2)
    go(W, N, p)
    return p, W, N


@pytest.mark.parametrize("halted, fallback", [
    (("K4",), ["K2", "K3"]),                          # quintiles 2 and 4 are equally near: the calmer, 2
    (("K4", "K2", "K3"), ["K6", "K7"]),               # quintile 2 has no key with a bar either: the nearest is 4
])
def test_an_exhausted_quintile_falls_back_to_the_nearest_and_the_calmer_on_a_tie(halted, fallback):
    """l.210-211: if the rule's quintile has no eligible key left, the twin draws from the nearest quintile that has
    one (the calmer one on a tie)."""
    p, W, N = _fallback_case(halted)
    draws = _draws(p, W, N)
    t1, t2 = draws[(62, 1)], draws[(64, 2)]
    assert set(t1) <= {"K4", "K5"} and t1.count("K4") >= 50 and t1.count("K5") >= 50
    fell_back = [b for a, b in zip(t1, t2) if a == "K5"]
    assert all(b == "K5" for a, b in zip(t1, t2) if a == "K4")
    assert set(fell_back) <= set(fallback), pd.Series(fell_back).value_counts().to_dict()
    assert all(fell_back.count(k) >= 10 for k in fallback), pd.Series(fell_back).value_counts().to_dict()


def test_a_trade_with_no_eligible_key_at_all_is_dropped_and_counted():
    """l.211-212: on day 64 only K5 has a daily bar; when T1's twin holds K5, T2 has nowhere to go."""
    p, W, N = _fallback_case(tuple(k for k in SIGMA if k != "K5"))
    draws = _draws(p, W, N, seeds=120)
    t1, t2 = draws[(62, 1)], draws[(64, 2)]
    assert all(b is None for a, b in zip(t1, t2) if a == "K5") and t1.count("K5") > 20
    assert all(b == "K5" for a, b in zip(t1, t2) if a == "K4") and t1.count("K4") > 20
    for a, dropped in zip(t1, draws["dropped"]):
        assert dropped is None or int(dropped) == (1 if a == "K5" else 0)
    out = twins.twin_test(W, N, p, free(), n=60, seed=3)
    assert out["dropped_trades"] > 0 and out["match"] == "vol_quintile"


def test_an_unknown_volatility_draws_among_unknown_ones_or_else_from_every_eligible_key():
    """l.209-210: T1 holds UNK2 from day 62 to day 66, T2 holds UNK on day 64, when UNK2 has no bar. Both have too
    few returns for a volatility. When T1's twin takes UNK, no unknown key is left for T2, which then draws from
    every eligible key (any quintile)."""
    p = vol_panel(extra={"UNK": (0.030, 25), "UNK2": (0.020, 25)}, halts={"UNK2": (64,)})
    W, N = empty(p)
    hold(W, N, p, "UNK2", (62, 1), (66, 1), 0.2)
    hold(W, N, p, "UNK", (64, 2), (64, 8), 0.2)
    go(W, N, p)
    draws = _draws(p, W, N)
    t1, t2 = draws[(62, 1)], draws[(64, 2)]
    assert set(t1) <= {"UNK", "UNK2"} and t1.count("UNK") >= 50 and t1.count("UNK2") >= 50
    assert all(b == "UNK" for a, b in zip(t1, t2) if a == "UNK2")
    spread = [b for a, b in zip(t1, t2) if a == "UNK"]
    assert None not in spread and set(spread) <= set(SIGMA)
    assert len({QUINTILE[k] for k in spread}) >= 4, pd.Series(spread).value_counts().to_dict()


def _ab_case(identical: bool, single: bool = False):
    """AAA rises 1% in bar 3 of day 2 (and BBB, CCC the same when identical, else BBB falls 2%); the rule holds
    half its capital in AAA for that bar only."""
    def path(after):
        return [flat(100.0), flat(100.0), [100.0] * 4 + [after] * 9, flat(100.0), flat(100.0), flat(100.0)]
    bars = {"AAA": path(101.0)}
    if not single:
        bars["BBB"] = path(101.0 if identical else 98.0)
        if identical:
            bars["CCC"] = path(101.0)
    p = make(MARCH[:6], bars)
    W, N = empty(p)
    hold(W, N, p, "AAA", (2, 3), (2, 4), 0.5)
    a = 252 * (0.5 * (101.0 / 100.0 - 1.0)) / 6
    b = 252 * (0.5 * (98.0 / 100.0 - 1.0)) / 6
    return p, W, N, a, b


TWIN_FIELDS = {"kind", "applicable", "actual_annual", "twin_mean_annual", "twin_p95_annual", "p_value", "percentile",
               "n_twins", "dropped_trades", "match"}


@pytest.mark.parametrize("match", [None, "none"])
def test_twin_test_p_value_counts_the_twins_at_least_as_good_as_the_rule(match):
    """l.220-222 (reading R11): each twin holds AAA (the same as the rule) or BBB (worse); p = (1 + twins at least
    the rule's) / (1 + n), so every twin that drew AAA counts. Six sessions: no volatility is known, so the default
    match draws from both keys too."""
    p, W, N, a, b = _ab_case(identical=False)
    n = 99
    kw = {} if match is None else {"match": match}
    out = twins.twin_test(W, N, p, free(), n=n, seed=3, **kw)
    assert TWIN_FIELDS <= set(out), sorted(TWIN_FIELDS - set(out))
    assert out["kind"] == "stock_swap" and bool(out["applicable"]) and int(out["n_twins"]) == n
    assert out["match"] == ("vol_quintile" if match is None else match)
    assert out["actual_annual"] == pytest.approx(a, rel=1e-12)
    n_aaa = n * (out["twin_mean_annual"] - b) / (a - b)
    assert abs(n_aaa - round(n_aaa)) < 1e-6, n_aaa
    n_aaa = int(round(n_aaa))
    assert 0 < n_aaa < n
    assert out["p_value"] == pytest.approx((1 + n_aaa) / (1 + n), abs=1e-12)
    assert out["percentile"] == pytest.approx(100.0 * (n - n_aaa) / n, abs=1e-9)
    assert out["twin_p95_annual"] == pytest.approx(a, rel=1e-9)
    assert out["dropped_trades"] == 0


def test_twin_test_counts_ties_so_twins_equal_to_the_rule_give_p_one():
    """l.221-222: "at least the rule's": three keys with the same prices make every twin equal to the rule."""
    p, W, N, a, _ = _ab_case(identical=True)
    out = twins.twin_test(W, N, p, free(), n=60, seed=3)
    assert bool(out["applicable"])
    assert out["p_value"] == pytest.approx(1.0, abs=1e-12)
    assert out["percentile"] == pytest.approx(0.0, abs=1e-12)
    assert out["twin_mean_annual"] == pytest.approx(a, rel=1e-12)
    assert out["twin_p95_annual"] == pytest.approx(a, rel=1e-12)


def test_twin_test_is_not_applicable_when_the_rule_never_trades_or_every_twin_is_the_rule():
    """l.220-221 with CONVENTIONS-INTRADAY.md section 9."""
    p, W, N, _, _ = _ab_case(identical=False)
    out = twins.twin_test(np.zeros_like(W), np.zeros_like(N), p, free(), n=30, seed=3)
    assert not bool(out["applicable"]) and math.isnan(out["p_value"]) and math.isnan(out["percentile"])
    p, W, N, _, _ = _ab_case(identical=False, single=True)          # one key: every twin is the rule itself
    out = twins.twin_test(W, N, p, free(), n=30, seed=3)
    assert not bool(out["applicable"]) and math.isnan(out["p_value"]) and math.isnan(out["percentile"])


def test_twin_test_with_a_custom_twin():
    """l.220-223: null_weights(panel, rng) -> (W, N) supplies each twin and `kind` is "custom". Every twin here holds
    BBB, which falls, so none is as good as the rule."""
    p, W, N, a, b = _ab_case(identical=False)
    Wb, Nb = empty(p)
    hold(Wb, Nb, p, "BBB", (2, 3), (2, 4), 0.5)
    calls = []

    def null_weights(panel, rng):
        calls.append(1)
        return Wb.copy(), Nb.copy()

    out = twins.twin_test(W, N, p, free(), n=30, seed=3, null_weights=null_weights)
    assert out["kind"] == "custom" and bool(out["applicable"]) and int(out["n_twins"]) == 30
    assert out["twin_mean_annual"] == pytest.approx(b, rel=1e-12)
    assert out["p_value"] == pytest.approx(1 / 31, abs=1e-12)
    assert out["percentile"] == pytest.approx(100.0, abs=1e-12)
    assert len(calls) == 30


def test_twin_test_is_reproducible_from_its_seed():
    p, W, N, _, _ = _ab_case(identical=False)
    one = twins.twin_test(W, N, p, free(), n=50, seed=3)
    two = twins.twin_test(W, N, p, free(), n=50, seed=3)
    assert one["p_value"] == two["p_value"] and one["twin_mean_annual"] == two["twin_mean_annual"]
    default = twins.twin_test(W, N, p, free(), n=50)
    assert default["p_value"] == one["p_value"]                     # seed=3 is the default (l.220)


# ---------------------------------------------------------------- beta and alpha against SPY (version 1.1)
def _ols_newey_west(y: np.ndarray, x: np.ndarray) -> tuple[float, float, float]:
    """(beta, alpha x 252, alpha's Newey-West t) by hand: OLS with an intercept, Bartlett weights,
    floor(4 x (n/100)^(2/9)) lags (l.227-229, CONVENTIONS.md)."""
    n = len(y)
    X = np.column_stack([np.ones(n), x])
    XtX = X.T @ X
    coef = np.linalg.solve(XtX, X.T @ y)
    e = y - X @ coef
    lags = int(math.floor(4 * (n / 100.0) ** (2.0 / 9.0)))
    u = X * e[:, None]
    S = u.T @ u
    for k in range(1, lags + 1):
        G = u[k:].T @ u[:-k]
        S = S + (1.0 - k / (lags + 1.0)) * (G + G.T)
    inv = np.linalg.inv(XtX)
    V = inv @ S @ inv
    return float(coef[1]), float(coef[0] * 252), float(coef[0] / math.sqrt(V[0, 0]))


def test_summary_reports_beta_and_alpha_against_spy():
    """l.227-229 (reading R20): the rule holds AAA all the time, so its daily excess is AAA's close-to-close return,
    made 1.3 x SPY's plus 4 bp a day plus noise; SPY is the panel's reference fund. Day 0 has no SPY night, so the
    regression runs on days 1 to 59."""
    rng = np.random.default_rng(17)
    D = 60
    days = sessions("2024-03-04", D)
    x = rng.normal(0.0004, 0.01, size=D)                            # SPY's close-to-close returns
    spy_night = rng.normal(0.0, 0.003, size=D)
    noise = rng.normal(0.0, 0.004, size=D)
    y = 0.0004 + 1.3 * x + noise                                    # AAA's close-to-close returns
    fC = 500.0 * np.cumprod(1 + x)
    fO = np.r_[500.0, fC[:-1] * (1 + spy_night[1:])]
    a_close = 100.0 * np.cumprod(np.r_[1.0, 1 + y[1:]])
    a_open = np.r_[100.0, a_close[:-1]]                              # AAA's moves come during the day
    from qlab.stocks.panel import FundRef
    B = 13
    fo = np.repeat(fO[:, None], B, axis=1)
    fnight = np.r_[np.nan, fO[1:] / fC[:-1] - 1.0]
    spy = FundRef(fo, fo.copy(), fo.copy(), fo.copy(), np.full((D, B), 1e5), fo.copy(), fO, fC, fnight, fC / fO - 1.0)
    p = make(days, {"AAA": [flat(o_) for o_ in a_open]}, daily={"AAA": list(zip(a_open, a_close))},
             ref={"SPY": spy}, aux={"rf": np.zeros(D)})
    W, N = empty(p)
    hold(W, N, p, "AAA", (0, 0), None, 1.0)
    res = go(W, N, p)
    daily = arr(res, "daily_excess")
    yy = a_close[1:] / a_close[:-1] - 1.0
    xx = fC[1:] / fC[:-1] - 1.0
    close(daily[1:], yy, tol=1e-12)
    beta, alpha_annual, alpha_t = _ols_newey_west(yy, xx)
    s = metrics.summarize(res)
    assert s["beta_spy"] == pytest.approx(beta, rel=1e-6)
    assert s["alpha_annual"] == pytest.approx(alpha_annual, rel=1e-6)
    assert s["alpha_t"] == pytest.approx(alpha_t, rel=1e-6)
    assert 1.1 < beta < 1.5


# ================================================================================ section 1a: corporate actions
DAILY_ALL = Path(config.CACHE) / "stocks" / "daily_all"
ACTION_KEYS = ["AAPL", "TSLA", "NVDA", "AMZN", "GE", "MMM", "DHR", "T"]


def _daily_frame(key: str) -> pd.DataFrame:
    from qlab.data import stocks as stock_data
    d = stock_data.load_daily(key)
    a = pd.read_csv(DAILY_ALL / f"{key}.csv.gz")
    a.index = pd.to_datetime(a.pop("t"), utc=True, format="ISO8601").dt.tz_convert("America/New_York") \
        .dt.normalize().dt.tz_localize(None)
    a = a[~a.index.duplicated(keep="last")]
    return d.join(a, how="left")


def _snap(r: float) -> float:
    best = min((abs(p / q - r), p, q) for p in range(1, 51) for q in range(1, 51))
    return best[1] / best[2]


def page_actions(key: str) -> dict:
    """Section 1a's three rules written out again, row by row of the daily file (l.41-52)."""
    df = _daily_frame(key)
    c, cs, cd, ca = (df[x].to_numpy(dtype=float) for x in ("c", "c_split", "c_div", "c_all"))
    fs, fv, fa = cs / c, cd / c, ca / c
    out = {}
    for e in range(1, len(df)):
        rs, rv, ra = fs[e] / fs[e - 1], fv[e] / fv[e - 1], fa[e] / fa[e - 1]
        s = _snap(rs) if abs(rs - 1.0) > 0.01 else 1.0
        dv = round(c[e - 1] * (1.0 - fv[e - 1] / fv[e]), 4) if rv - 1.0 > max(2e-4, 3 * 0.01 / cd[e - 1]) else 0.0
        x = ra / (rs * rv)
        sv = c[e - 1] * (1.0 - 1.0 / x) if x - 1.0 > 0.005 else 0.0
        if s != 1.0 or dv > 0 or sv > 0:
            out[df.index[e]] = (s, dv, sv)
    return out


def _engine_actions(key: str) -> dict:
    from qlab.stocks.actions import corporate_actions
    t = pd.DataFrame(corporate_actions(key))
    if "date" not in t.columns:                                     # the date may be the index (l.53 lists fields)
        t = t.rename_axis("date").reset_index()
    return {pd.Timestamp(r["date"]): (float(r["split"]), float(r["dividend"]), float(r["spin_value"]))
            for r in t.to_dict("records")}


def _have(key: str) -> bool:
    return (Path(config.CACHE) / "stocks" / "daily" / f"{key}.csv.gz").exists() and (DAILY_ALL / f"{key}.csv.gz").exists()


@pytest.mark.parametrize("key", ACTION_KEYS)
def test_corporate_actions_follow_the_pages_three_rules(key):
    """l.38-53: every event day and amount, recomputed from the cached daily files with the page's thresholds."""
    if not _have(key):
        pytest.skip(f"no cached daily files for {key}")
    want, got = page_actions(key), _engine_actions(key)
    assert sorted(got) == sorted(want), (sorted(set(got) ^ set(want)))[:6]
    for day, (s, dv, sv) in want.items():
        gs, gd, gv = got[day]
        assert gs == pytest.approx(s, abs=1e-12), (day, gs, s)
        assert gd == pytest.approx(dv, abs=1e-9) and abs(gd * 1e4 - round(gd * 1e4)) < 1e-6, (day, gd, dv)
        assert gv == pytest.approx(sv, rel=1e-9, abs=1e-9), (day, gv, sv)


def test_corporate_actions_named_on_the_page():
    """l.53-56."""
    for key in ("AAPL", "TSLA", "NVDA", "AMZN"):
        if not _have(key):
            pytest.skip(f"no cached daily files for {key}")
    splits = {("AAPL", "2020-08-31"): 4.0, ("TSLA", "2020-08-31"): 5.0, ("NVDA", "2024-06-10"): 10.0,
              ("AMZN", "2022-06-06"): 20.0}
    for (key, day), ratio in splits.items():
        assert _engine_actions(key)[pd.Timestamp(day)][0] == ratio
    aapl = _engine_actions("AAPL")
    assert abs(aapl[pd.Timestamp("2016-02-04")][1] - 0.52) < 0.01
    assert abs(aapl[pd.Timestamp("2020-08-07")][1] - 0.82) < 0.01
    per_year = pd.Series([d.year for d, (s, dv, sv) in aapl.items() if dv > 0]).value_counts()
    assert all(per_year.get(y, 0) == 4 for y in range(2017, 2026)), per_year.sort_index().to_dict()
    assert [d for d, (s, dv, sv) in aapl.items() if s != 1] == [pd.Timestamp("2020-08-31")]
    assert not any(sv > 0 for s, dv, sv in aapl.values())            # rounding noise is never a spin-off


# ================================================================================ section 2: the real bar grid
REAL_SPAN = ("2024-11-25", "2024-12-03")


def _isolated_home(root: Path) -> Path:
    """A throw-away QLAB_HOME whose inputs link to the real files and whose caches are its own."""
    real = Path(config.ROOT)
    home = root / "home"
    stocks_dir = home / "data" / "cache" / "stocks"
    (stocks_dir / "bars15").mkdir(parents=True)
    (home / "var" / "logs").mkdir(parents=True)
    (home / "data" / "reference").symlink_to(real / "data" / "reference")
    if (real / "config").exists():
        (home / "config").symlink_to(real / "config")
    for entry in (real / "data" / "cache").iterdir():
        if entry.name != "stocks":
            (home / "data" / "cache" / entry.name).symlink_to(entry)
    for entry in (real / "data" / "cache" / "stocks").iterdir():
        if entry.name.startswith("bars"):
            continue
        target = stocks_dir / entry.name
        if entry.is_dir():
            target.symlink_to(entry)
        else:
            shutil.copy2(entry, target)
    for entry in (real / "data" / "cache" / "stocks" / "bars15").iterdir():
        if entry.is_dir():
            (stocks_dir / "bars15" / entry.name).symlink_to(entry)
    return home


def _real_keys() -> list[str]:
    root = Path(config.CACHE) / "stocks" / "bars15"
    top = pd.read_csv(Path(config.REFERENCE) / "sp500" / "top200.csv")
    members = list(top.loc[top["month"] == "2024-11", "key"])
    have = [k for k in members if (root / k / "2024.csv.gz").exists()
            and (Path(config.CACHE) / "stocks" / "daily" / f"{k}.csv.gz").exists()]
    ordered = (["AAPL"] if "AAPL" in have else []) + [k for k in have if k != "AAPL"]
    return ordered[:2]


def _aggregate(bars15: pd.DataFrame, day: pd.Timestamp, bm: int, n_slots: int) -> dict:
    """The page's bars from Alpaca's 15-minute bars (l.18-22, l.60-63): bar b covers 09:30 + b x bm up to, not
    including, 09:30 + (b + 1) x bm; first open, highest high, lowest low, last close, summed shares and trades,
    share-weighted price. Bars after the session's close are not part of the grid."""
    out = {name: np.full(n_slots, np.nan) for name in ("o", "h", "l", "c", "vw")}
    out["v"], out["n"] = np.zeros(n_slots), np.zeros(n_slots)
    close_min = 13 * 60 if cal.is_early_close(day) else 16 * 60
    rows = bars15[bars15.index.normalize().tz_localize(None) == day]
    for b in range(n_slots):
        lo, hi = 570 + b * bm, 570 + (b + 1) * bm
        if hi > close_min:
            continue
        mins = rows.index.hour * 60 + rows.index.minute
        part = rows[(mins >= lo) & (mins < hi)].sort_index()
        if part.empty:
            continue
        out["o"][b], out["c"][b] = part["o"].iloc[0], part["c"].iloc[-1]
        out["h"][b], out["l"][b] = part["h"].max(), part["l"].min()
        out["v"][b], out["n"][b] = part["v"].sum(), part["n"].sum()
        out["vw"][b] = (part["vw"] * part["v"]).sum() / part["v"].sum()
    return out


@pytest.mark.parametrize("bm", [30, 15])
def test_real_15_minute_bars_make_the_panels_grid_and_the_early_close_has_no_after_hours_bars(bm, tmp_path):
    """l.18-22, l.60-63, l.70, l.100-103: build_stock_panel over 25 November to 3 December 2024 from the cached
    15-minute files (29 November closes at 13:00; its file also holds bars from 13:00 to 16:00, which are not part
    of the session), in a throw-away data home."""
    keys = _real_keys()
    if not keys:
        pytest.skip("no cached 15-minute bars for 2024 yet")
    from qlab.data import stocks as stock_data
    home = _isolated_home(tmp_path)
    script = tmp_path / "build.py"
    out = tmp_path / "panel.npz"
    script.write_text(
        "import json, sys\nimport numpy as np, pandas as pd\n"
        "from qlab.stocks.panel import build_stock_panel\n"
        f"p = build_stock_panel({REAL_SPAN[0]!r}, {REAL_SPAN[1]!r}, bar_minutes={bm}, keys={keys!r})\n"
        "np.savez(sys.argv[1], days=np.array([str(pd.Timestamp(x).date()) for x in p.days]),\n"
        "         keys=np.array([str(k) for k in p.keys]), n_bars=np.asarray(p.n_bars), o=p.o, h=p.h, l=p.l,\n"
        "         c=p.c, v=p.v, n=p.n, vw=p.vw, O=p.O, C=p.C)\n")
    env = dict(os.environ, QLAB_HOME=str(home))
    done = subprocess.run([sys.executable, str(script), str(out)], env=env, capture_output=True, text=True,
                          timeout=900, cwd=str(tmp_path))
    assert done.returncode == 0, done.stderr[-3000:]
    z = np.load(out)
    days = pd.DatetimeIndex(list(cal.sessions(*REAL_SPAN)))
    assert list(z["days"]) == [str(x.date()) for x in days]
    assert list(z["keys"]) == keys
    B = 390 // bm
    assert [int(x) for x in z["n_bars"]] == [EARLY[bm] if cal.is_early_close(x) else B for x in days]
    for k, key in enumerate(keys):
        bars15 = stock_data.load_bars15(key, REAL_SPAN[0], REAL_SPAN[1])
        daily = stock_data.load_daily(key)
        for d, day in enumerate(days):
            want = _aggregate(bars15, day, bm, B)
            for name in ("o", "h", "l", "c", "v", "n"):
                np.testing.assert_array_equal(z[name][d, :, k], want[name], err_msg=f"{key} {day.date()} {name}")
            np.testing.assert_allclose(z["vw"][d, :, k], want["vw"], rtol=1e-12, err_msg=f"{key} {day.date()} vw")
            assert z["O"][d, k] == daily.loc[day, "o"] and z["C"][d, k] == daily.loc[day, "c"]
