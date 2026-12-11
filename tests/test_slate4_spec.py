"""Slate 4 (cards H038 to H041 and the put model): tests written blind, from the rules only, by an independent tester.

Written from the four cards (research/hypotheses/H038-spy-profit-and-loss-exits.md,
H039-treasury-carry-positive-slope.md, H040-trend-guarded-put-writing-model.md and
H041-equal-risk-stack-of-the-week.md, as registered 2026-12-11), research/drafts/slate-4/SPEC.md (the names,
signatures and mechanical choices the cards leave to the code), research/CONVENTIONS.md, and the lab's shared
machinery (qlab/strategies/base.py, qlab/data/panel.py, qlab/backtest/leak.py, qlab/backtest/engine.py,
qlab/cal.py), with tests/test_slate3_spec.py as the model for style and for building panels by hand.

NOT read: the code under test (qlab/strategies/slate4.py, qlab/research/putmodel.py), the builder's tests
(tests/test_slate4_build.py), and anything under research/reports/, research/memory/ or var/. So the code and these
tests check each other: a misreading on either side shows up here as a disagreement, settled from the card (SPEC
l.3-5: where the SPEC and a card disagree, the card wins).

Every test names the lines it checks: "H038 l.88-92" means lines 88 to 92 of the card file as registered;
"SPEC l.23-25" means lines of research/drafts/slate-4/SPEC.md (80 lines on 2026-12-11).

Each rule is pinned from several sides:
  - hand-built price paths whose purchases, sales, pauses and monthly or per-cycle decisions are worked out in the
    comments and checked segment by segment (night[s] runs from the close of s-1 to the open of s; day[s] from the
    open of s to its close);
  - the card's rule written again as plain code (an "oracle"), tied to the hand-worked paths, then compared with the
    class on random synthetic panels with missing values;
  - every declared neighbour's settings, and the calendar edge cases (expiries moved by Good Friday and Juneteenth);
  - the put model against an independent Black-Scholes (closed form and numerical integration), put-call parity,
    the SPEC's account steps worked by hand, and causality;
  - the look-ahead test (qlab/backtest/leak.py) on every class, at the lab's random dates and at chosen sessions.

Synthetic data only: no test reads a price file, runs a strategy on real prices, or reports a return (SPEC l.78-80).
"""
from __future__ import annotations

import importlib
import importlib.util
import math

import numpy as np
import pandas as pd
import pytest

from qlab import cal
from qlab.backtest import leak
from qlab.data.panel import Panel

CAL = cal.sessions("1990-01-02", "2027-06-30")
CALSET = frozenset(CAL)


# ================================================================================ helpers
def _incubator():
    """qlab.strategies.incubator, with slate 4 imported so that its classes are registered (SPEC l.7)."""
    inc = importlib.import_module("qlab.strategies.incubator")
    if importlib.util.find_spec("qlab.strategies.slate4") is not None:
        importlib.import_module("qlab.strategies.slate4")
    return inc


def make(name: str, **params):
    """A rule built the way the runner builds it: incubator.make(name, params) (SPEC l.9)."""
    return _incubator().make(name, params)


def putmodel():
    return importlib.import_module("qlab.research.putmodel")


def rng(seed: int) -> np.random.Generator:
    return np.random.default_rng(seed)


def d(text) -> pd.Timestamp:
    return pd.Timestamp(text)


def sessions_from(start, n: int) -> pd.DatetimeIndex:
    """The first n exchange sessions on or after `start`."""
    i = CAL.searchsorted(pd.Timestamp(start), side="left")
    out = CAL[i:i + n]
    assert len(out) == n
    return out


def at(sess: pd.DatetimeIndex, day) -> int:
    """Position of the session `day` in `sess` (it must be one of them)."""
    return int(sess.get_loc(pd.Timestamp(day)))


def third_friday(year: int, month: int) -> pd.Timestamp:
    first = pd.Timestamp(year=year, month=month, day=1)
    return first + pd.Timedelta(days=(4 - first.weekday()) % 7 + 14)


def standard_expiry(year: int, month: int) -> pd.Timestamp:
    """H040 A5 (l.93-95), SPEC l.26-27 and l.44-45: the third Friday, or the last session before it when the exchange
    is shut that Friday. Written from the weekday count and the exchange calendar (not from cal.opex_days)."""
    f = third_friday(year, month)
    return f if f in CALSET else CAL[CAL.searchsorted(f, side="left") - 1]


def expiries_between(start, end) -> list[pd.Timestamp]:
    lo, hi = pd.Timestamp(start), pd.Timestamp(end)
    out = [standard_expiry(m.year, m.month) for m in pd.period_range(lo, hi, freq="M")]
    return [e for e in out if lo <= e <= hi]


def month_end_flags(sess: pd.DatetimeIndex) -> np.ndarray:
    """True on the last exchange session of a calendar month, judged on the full calendar, so that a panel that stops
    in mid-month has no month-end in that month (SPEC l.24-25)."""
    nxt = CAL[CAL.searchsorted(sess, side="right")]
    return np.asarray(sess.month != nxt.month)


def make_panel(sess, closes: dict, opens: dict | None = None, factor: dict | None = None,
               highs: dict | None = None, lows: dict | None = None) -> Panel:
    """A Panel laid out as qlab/data/panel.py builds one: o, h, l, c are total-return (adjusted) prices; raw_o and raw_c
    are the adjusted ones divided by factor = adj_close / close (CONVENTIONS, Data); v volume; aux VIX and RF.
    Opens default to the previous close (carried over a missing one), so a stretch at one level has no gaps; highs
    and lows to the larger and smaller of open and close."""
    sess = pd.DatetimeIndex(sess)
    cols = list(closes)

    def frame(src: dict | None, base: pd.DataFrame) -> pd.DataFrame:
        out = base.copy()
        for k, v in (src or {}).items():
            out[k] = np.asarray(v, dtype=float)
        return out

    c = pd.DataFrame({k: np.asarray(v, dtype=float) for k, v in closes.items()}, index=sess, columns=cols)
    o0 = c.ffill().shift(1)
    o0.iloc[0] = c.iloc[0]
    o = frame(opens, o0)
    f = frame(factor, pd.DataFrame(1.0, index=sess, columns=cols))
    hi = frame(highs, pd.DataFrame(np.fmax(o.to_numpy(), c.to_numpy()), index=sess, columns=cols))
    lo = frame(lows, pd.DataFrame(np.fmin(o.to_numpy(), c.to_numpy()), index=sess, columns=cols))
    v = pd.DataFrame(np.where(np.isnan(c.to_numpy()), np.nan, 1.0e6), index=sess, columns=cols)
    fields = {"o": o, "h": hi, "l": lo, "c": c, "v": v, "raw_o": o / f, "raw_c": c / f}
    aux = {"VIX": pd.Series(18.0, index=sess), "RF": pd.Series(0.02, index=sess)}
    return Panel(sess, fields, aux)


def blank_closes(panel: Panel, sym: str, positions) -> Panel:
    """A copy whose closing data of `sym` (c, raw_c, h, l, v) is missing at the listed positions."""
    p = panel.copy()
    for f in ("c", "raw_c", "h", "l", "v"):
        j = p.fields[f].columns.get_loc(sym)
        for i in positions:
            p.fields[f].iloc[int(i), j] = np.nan
    return p


def check_frames(out, panel: Panel, symbols, label: str = "") -> tuple[pd.DataFrame, pd.DataFrame]:
    """SPEC l.9-11 (base.py): (night, day) DataFrames indexed by panel.sessions with one column per symbol, in the
    class's order; weights are numbers >= 0 summing to at most 1."""
    assert isinstance(out, tuple) and len(out) == 2, f"{label}: weights() must return (night, day)"
    wn, wd = out
    for part, w in (("night", wn), ("day", wd)):
        assert isinstance(w, pd.DataFrame), f"{label}: {part} is not a DataFrame"
        assert w.index.equals(panel.sessions), f"{label}: {part} is not indexed by the panel's sessions"
        assert list(w.columns) == list(symbols), f"{label}: {part} columns {list(w.columns)}, want {list(symbols)}"
        v = w.to_numpy(dtype=float)
        assert np.isfinite(v).all(), f"{label}: {part} weights that are not numbers"
        assert (v >= -1e-12).all() and (v.sum(axis=1) <= 1.0 + 1e-9).all(), f"{label}: {part} weights outside 0..1"
    return wn, wd


def same(got, want, label: str, sess=None, atol: float = 1e-12) -> None:
    """Equal element by element (a missing value equals nothing); the first differences are listed."""
    g, w = np.asarray(got, dtype=float), np.asarray(want, dtype=float)
    assert g.shape == w.shape, f"{label}: shape {g.shape}, want {w.shape}"
    bad = ~np.isclose(g, w, rtol=0.0, atol=atol)
    if bad.any():
        idx = np.flatnonzero(bad)[:8]
        where = [(int(i), str(sess[i].date()) if sess is not None else "", float(g[i]), float(w[i])) for i in idx]
        raise AssertionError(f"{label}: {int(bad.sum())} differences (position, date, got, want), first: {where}")


def strict_weights(target) -> tuple[np.ndarray, np.ndarray]:
    """SPEC l.11-13 (CONVENTIONS, Segments; H038 l.105-107): the target decided after the close of t is the day weight
    of t+1 and the night weight of t+2; nothing is held before the first decision (a missing target holds 0)."""
    t = np.nan_to_num(np.asarray(target, dtype=float), nan=0.0)
    night, day = np.zeros(len(t)), np.zeros(len(t))
    day[1:] = t[:-1]
    night[2:] = t[:-2]
    return night, day


def check_strict(out, panel: Panel, sym: str, target, label: str, zero_cols=()) -> None:
    """The weights in `sym` are the strict-timing image of `target`; the listed data-only columns hold 0 throughout."""
    wn, wd = out
    want_n, want_d = strict_weights(target)
    same(wn[sym], want_n, f"{label}: night weight of {sym}", panel.sessions)
    same(wd[sym], want_d, f"{label}: day weight of {sym}", panel.sessions)
    for z in zero_cols:
        assert not wn[z].to_numpy(float).any() and not wd[z].to_numpy(float).any(), f"{label}: weight in data-only {z}"


def ones_at(T: int, spans) -> np.ndarray:
    """1 on the listed positions; a span (a, b) means a .. b inclusive."""
    out = np.zeros(T)
    for s in spans:
        if isinstance(s, tuple):
            out[s[0]:s[1] + 1] = 1.0
        else:
            out[s] = 1.0
    return out


def target_with_pauses(T: int, zero_blocks, first: int = 0) -> np.ndarray:
    """1 from the first decision on, 0 inside each (a, b) block (inclusive)."""
    out = np.zeros(T)
    out[first:] = 1.0
    for a, b in zero_blocks:
        out[a:b + 1] = 0.0
    return out


def lookahead_problems(rule, panel: Panel, positions, seed: int = 11) -> list[str]:
    """The lab's look-ahead rule (qlab/backtest/leak.py) tried at chosen sessions, not only at a dozen random ones:
    corrupting (scrambling, then blanking) everything from session pos on must leave every weight up to and including
    pos unchanged; for a strict rule, also corrupting the closing data of pos-1 must leave night[pos] unchanged."""
    gen = rng(seed)
    wn0, wd0 = rule.weights(panel)
    strict = not getattr(rule, "near_close_proxy", False)
    problems: list[str] = []
    for pos in positions:
        when = panel.sessions[pos].date()
        for blank in (False, True):
            how = "blank" if blank else "scramble"
            p1 = leak._scramble(panel, pos, strict_night=False, rng=gen, blank=blank)
            wn1, wd1 = rule.weights(p1)
            if not (leak._same(wn0.iloc[:pos + 1], wn1.iloc[:pos + 1])
                    and leak._same(wd0.iloc[:pos + 1], wd1.iloc[:pos + 1])):
                problems.append(f"weights up to {when} change when data from {when} on is corrupted ({how})")
            if strict:
                p2 = leak._scramble(panel, pos, strict_night=True, rng=gen, blank=blank)
                wn2, _ = rule.weights(p2)
                if not leak._same(wn0.iloc[pos:pos + 1], wn2.iloc[pos:pos + 1]):
                    problems.append(f"night weight of {when} uses the close before it ({how})")
        if len(problems) >= 6:
            break
    return problems


def near(T: int, idx, width: int = 2) -> list[int]:
    """The positions within `width` of the listed ones, inside the panel (position 0 excluded)."""
    out = set()
    for i in idx:
        for k in range(-width, width + 1):
            if 1 <= int(i) + k < T:
                out.add(int(i) + k)
    return sorted(out)


def changes(target) -> list[int]:
    t = np.nan_to_num(np.asarray(target, dtype=float), nan=0.0)
    return [int(i) for i in np.flatnonzero(np.diff(t) != 0) + 1]


def check_lookahead(rule, panel: Panel, positions, label: str) -> None:
    assert not getattr(rule, "near_close_proxy", False), f"{label}: strict timing, no near-close stand-in"
    problems = lookahead_problems(rule, panel, positions)
    assert problems == [], f"{label}: {problems}"
    res = leak.check(rule, panel)
    assert res["ok"], f"{label}: {res['failures']}"


# =================================================================================== H038
# profit_loss_exits: hold SPY; after a +10% gain or a -5% loss from the price paid, sell at the next open, stay in
# T-bills for 21 sessions, then buy again.
H038 = {"symbol": "SPY", "take_profit": 0.10, "stop_loss": 0.05, "pause_sessions": 21}       # H038 l.9-13, SPEC l.17
H038_SETTINGS = {
    "baseline": {},
    "twice as wide": {"take_profit": 0.20, "stop_loss": 0.10},                                 # l.20-23, l.120
    "half as wide": {"take_profit": 0.05, "stop_loss": 0.025},                                 # l.24-27, l.121
    "one-week pause": {"pause_sessions": 5},                                                   # l.28-30, l.122
    "one-quarter pause": {"pause_sessions": 63},                                               # l.31-33, l.123
}


def h038(setting: str) -> dict:
    return {**H038, **H038_SETTINGS[setting]}


def h038_targets(o, c, take_profit=0.10, stop_loss=0.05, pause_sessions=21, **_) -> np.ndarray:
    """H038 rules 1-4 (l.85-97) as plain code: the decision after each close (1 = hold SPY, 0 = T-bills); NaN before
    the symbol's first close, where no decision is made.
      1. the first decision, after the close of the symbol's first session, buys at the next open (l.85-87);
      2. while held, after every close (the buying session's included) gain = close / price paid - 1, the price paid
         being the adjusted open of the buying session; at or above take_profit, or at or below -stop_loss: sell at the
         next open (l.88-92); a missing close gives no order (l.134);
      3. the sale's session is pause session 1; the decisions after the closes of s-1 .. s+P-2 are 0 and after the
         close of s+P-1 it is 1: bought again at the open of s+P (l.93-96, l.105-107), whatever the prices."""
    o, c = np.asarray(o, dtype=float), np.asarray(c, dtype=float)
    T = len(c)
    out = np.full(T, np.nan)
    valid = np.flatnonzero(~np.isnan(c))
    if not len(valid):
        return out
    f = int(valid[0])
    out[f] = 1.0
    holding, buying, paid, sale = False, True, np.nan, -1
    for t in range(f + 1, T):
        if buying:
            holding, buying, paid = True, False, o[t]
        if holding:
            gain = c[t] / paid - 1.0
            if gain >= take_profit or gain <= -stop_loss:
                out[t], holding, sale = 0.0, False, t + 1
            else:
                out[t] = 1.0
        elif t == sale + pause_sessions - 1:
            out[t], buying = 1.0, True
        else:
            out[t] = 0.0
    return out


def targets_of(rule, panel: Panel) -> np.ndarray:
    """SPEC l.17: `.targets(panel)` is the 1/0 decision after each close, one per session."""
    t = rule.targets(panel)
    if isinstance(t, pd.DataFrame):
        assert t.shape[1] == 1, f"targets has columns {list(t.columns)}"
        t = t.iloc[:, 0]
    if isinstance(t, pd.Series):
        assert t.index.equals(panel.sessions), "targets are not indexed by the panel's sessions"
    out = np.asarray(t, dtype=float).reshape(-1)
    assert len(out) == len(panel.sessions)
    return out


def spy_arrays(panel: Panel, sym: str = "SPY") -> tuple[np.ndarray, np.ndarray]:
    return panel.fields["o"][sym].to_numpy(float), panel.fields["c"][sym].to_numpy(float)


def h038_hand_panel() -> Panel:
    """The hand path of the first H038 test, on the 140 sessions from 2019-01-02 (positions 0 .. 139)."""
    n = 140
    c = np.full(n, np.nan)
    c[0:2] = 80.0
    c[2:10] = [81.0, 84.0, 87.9, 79.0, 76.1, 82.0, 85.0, 86.0]
    c[10] = 88.0
    c[11] = 88.0
    c[12:31] = np.where(np.arange(19) % 2 == 0, 130.0, 40.0)
    c[31] = 80.0
    c[32:40] = [80.0, 79.0, 77.0, 76.5, 83.0, 87.0, 85.0, 78.0]
    c[40] = 76.0
    c[41:61] = np.where(np.arange(20) % 2 == 0, 200.0, 20.0)
    c[61] = 100.0
    c[62] = 94.0
    c[63:83] = np.where(np.arange(20) % 2 == 0, 70.0, 150.0)
    c[83] = 50.0
    c[84:] = 50.0 + 2.0 * np.sin(0.7 * np.arange(n - 84))
    c[100], c[105], c[120] = 48.0, 51.5, 49.0
    o = np.r_[c[0], c[:-1]]
    o[100] = 46.0
    hi, lo = np.fmax(o, c), np.fmin(o, c)
    hi[110], lo[115] = 60.0, 40.0
    factor = np.where(np.arange(n) < 120, 0.92, 1.0)
    return make_panel(sessions_from("2019-01-02", n), {"SPY": c}, opens={"SPY": o}, factor={"SPY": factor},
                      highs={"SPY": hi}, lows={"SPY": lo})


H038_HAND_ZEROS = [(10, 30), (40, 60), (62, 82)]


def test_h038_first_purchase_exits_pause_and_rebuy_on_a_hand_path():
    # H038 l.85-87 (start), l.88-92 (while held), l.93-96 (pause), l.99-107 (segments), l.82-83 (adjusted prices).
    # Positions from 2019-01-02; the price paid is the adjusted open of the buying session.
    #   The decision after close 0 buys at the open of 1 (price paid 80). Closes 1-9 stay inside the bracket (87.9 is
    #   +9.875%, 76.1 is -4.875%). Close 10 is 88: exactly +10%, which counts ("at or above"): sold at the open of 11
    #   = pause session 1. Pause sessions 11-31 (closes swing between 130 and 40: the pause never reads prices), so
    #   the decisions after closes 10-30 are 0 and after 31 it is 1: bought at the open of 32 (paid 80).
    #   Close 40 is 76: exactly -5%, which counts ("at or below"): sold at the open of 41, bought again at 62.
    #   The open of 62 is the price paid (100) and that buying session's own close is 94 (-6%): sold at the open of 63
    #   (l.88, "the buying session included"); bought again at the open of 84 (paid 50).
    #   From 84 on the closes stay between 48 and 52. Only closes are judged: the open of 100 gaps to 46 (-8%), the
    #   high of 110 is 60 (+20%) and the low of 115 is 40 (-20%), and none fires. Adjusted prices only: the raw prices
    #   before 120 are the adjusted ones / 0.92 (a dividend at 120), so on raw prices the close of 120 (49) would be a
    #   9.8% loss from the raw price paid (54.35), and the raw close of 105 (55.98) a 12% gain over the adjusted price
    #   paid. Neither may fire.
    # Segments (l.99-103): a holding bought at the open of b and sold at the open of s holds day[b] .. day[s-1] and
    # night[b+1] .. night[s]; the pause holds nothing in day[s] .. day[s+20] and night[s+1] .. night[s+21].
    p = h038_hand_panel()
    T = len(p.sessions)
    want = target_with_pauses(T, H038_HAND_ZEROS)
    same(h038_targets(*spy_arrays(p), **H038), want, "the plain code against the comment")
    rule = make("profit_loss_exits", **H038)
    same(targets_of(rule, p), want, "H038 hand path: decisions after each close", p.sessions)
    wn, wd = check_frames(rule.weights(p), p, ["SPY"], "H038 hand path")
    days = ones_at(T, [(1, 10), (32, 40), 62, (84, T - 1)])
    nights = ones_at(T, [(2, 11), (33, 41), 63, (85, T - 1)])
    same(wd["SPY"], days, "H038 hand path: day weights", p.sessions)
    same(wn["SPY"], nights, "H038 hand path: night weights", p.sessions)
    assert (wn["SPY"].iloc[:2] == 0).all() and wd["SPY"].iloc[0] == 0      # SPEC l.12-13: nothing before the first


def test_h038_a_gain_just_inside_the_bracket_does_not_sell():
    # H038 l.90: the bracket is inclusive at +10% and -5% (tested above) and nothing fires inside it. Paid 80: closes
    # of 87.99 (+9.99%) and 76.01 (-4.99%) keep holding to the end; 88 and 76 (above) sell.
    n = 40
    c = np.full(n, 80.0)
    c[5], c[9], c[20], c[30] = 87.99, 76.01, 87.99, 76.01
    p = make_panel(sessions_from("2019-01-02", n), {"SPY": c})
    out = make("profit_loss_exits", **H038).weights(p)
    check_strict(out, p, "SPY", np.ones(n), "H038 inside the bracket")


def h038_stair_panel() -> Panel:
    """Flat levels: 100 to 14, 106 from the close of 15, 110.5 from 30, 104.5 from 60, 89.5 from 100 (180 sessions).
    Each jump happens at a close; the next open is at the new level."""
    n = 180
    c = np.empty(n)
    c[0:15], c[15:30], c[30:60], c[60:100], c[100:] = 100.0, 106.0, 110.5, 104.5, 89.5
    return make_panel(sessions_from("2019-01-02", n), {"SPY": c})


H038_STAIR_ZEROS = {
    "baseline": [(30, 50), (60, 80), (100, 120)],
    "twice as wide": [(100, 120)],
    "half as wide": [(15, 35), (60, 80), (100, 120)],
    "one-week pause": [(30, 34), (60, 64), (100, 104)],
    "one-quarter pause": [(30, 92), (100, 162)],
}


@pytest.mark.parametrize("setting", list(H038_SETTINGS))
def test_h038_each_neighbour_on_a_staircase(setting):
    # H038 l.18-33 and l.118-123 (each neighbour changes one setting), rules l.85-97. All buy at the open of 1 (paid
    # 100). The decisions that are 0 run from the close that fires to pause session P-1 (P zeros), then 1 again:
    #   baseline (+10%/-5%, 21): +6% at 15 holds; +10.5% at 30 fires: 0 for 30-50, bought at 52 (paid 110.5); 104.5
    #     at 60 is -5.4%: 0 for 60-80, bought at 82 (paid 104.5); 89.5 at 100 is -14.4%: 0 for 100-120, bought at 122.
    #   twice as wide (+20%/-10%): 106, 110.5 and 104.5 are +6%, +10.5% and +4.5% from 100; 89.5 is -10.5%: 0 for
    #     100-120 only.
    #   half as wide (+5%/-2.5%): +6% at 15 fires: 0 for 15-35 (so the jump at 30 is not seen), bought at 37 (paid
    #     110.5); -5.4% at 60: 0 for 60-80; -14.4% at 100: 0 for 100-120.
    #   one-week pause (5): fires at 30, 60 and 100 as the baseline, 5 zeros each, buying at 36, 66 and 106.
    #   one-quarter pause (63): fires at 30, 0 for 30-92, bought at 94 (paid 104.5); -14.4% at 100: 0 for 100-162.
    p = h038_stair_panel()
    T = len(p.sessions)
    want = target_with_pauses(T, H038_STAIR_ZEROS[setting])
    params = h038(setting)
    same(h038_targets(*spy_arrays(p), **params), want, f"the plain code against the comment ({setting})")
    rule = make("profit_loss_exits", **params)
    same(targets_of(rule, p), want, f"H038 {setting}: decisions", p.sessions)
    out = rule.weights(p)
    check_frames(out, p, ["SPY"], f"H038 {setting}")
    check_strict(out, p, "SPY", want, f"H038 {setting}")


def test_h038_missing_closes_change_nothing():
    # H038 l.134 ("Bad or missing data: no order") and l.93-96 ("The pause depends only on the session count, never on
    # prices"). The hand path of the first test with its closing data missing at ten sessions that decide nothing:
    # inside holdings (5, 35, 84 = a buying session, 90, 130) and inside pauses (20, 31 = the decision that buys,
    # 50, 61 = the same, 70). Decisions, purchases (opens of 32, 62, 84) and every weight are as on the full path.
    full = h038_hand_panel()
    p = blank_closes(full, "SPY", [5, 20, 31, 35, 50, 61, 70, 84, 90, 130])
    T = len(p.sessions)
    want = target_with_pauses(T, H038_HAND_ZEROS)
    same(h038_targets(*spy_arrays(p), **H038), want, "the plain code with missing closes")
    rule = make("profit_loss_exits", **H038)
    same(targets_of(rule, p), want, "H038 missing closes: decisions", p.sessions)
    a, b = rule.weights(p), rule.weights(full)
    check_frames(a, p, ["SPY"], "H038 missing closes")
    same(a[0]["SPY"], b[0]["SPY"], "H038 missing closes: night weights", p.sessions)
    same(a[1]["SPY"], b[1]["SPY"], "H038 missing closes: day weights", p.sessions)


def test_h038_a_missing_close_places_no_order_and_the_next_close_decides():
    # H038 l.88-92 and l.134. Flat at 80 (paid 80 at the open of 1). With the close of 10 at 88 (+10%) the decisions
    # after closes 10-30 are 0 and the slot buys again at the open of 32. With the close of 10 missing and 88 at the
    # close of 11: no order after 10; the take-profit is decided after 11, so 0 for 11-31 and bought again at the
    # open of 33.
    n = 60
    c = np.full(n, 80.0)
    c[10:] = 88.0
    full = make_panel(sessions_from("2019-01-02", n), {"SPY": c})
    c2 = c.copy()
    c2[10] = np.nan
    gap = make_panel(sessions_from("2019-01-02", n), {"SPY": c2})
    rule = make("profit_loss_exits", **H038)
    for p, zeros, label in ((full, [(10, 30)], "close of 10 present"), (gap, [(11, 31)], "close of 10 missing")):
        want = target_with_pauses(n, zeros)
        same(h038_targets(*spy_arrays(p), **H038), want, f"the plain code ({label})")
        same(targets_of(rule, p), want, f"H038 {label}: decisions", p.sessions)
        check_strict(rule.weights(p), p, "SPY", want, f"H038 {label}")


def test_h038_the_first_decision_follows_the_symbols_first_close():
    # H038 l.85-87: "The first decision is made after the close of the test's first session (SPY's first ...)" and
    # SPEC l.12-13 ("nothing is held before the first decision"). The panel's first three sessions have no SPY data,
    # so SPY's first session is position 3: the slot buys at the open of 4 (day[4], night[5] on), nothing before.
    n = 40
    c = np.full(n, 80.0)
    c[:3] = np.nan
    o = np.full(n, 80.0)
    o[:3] = np.nan
    p = make_panel(sessions_from("2019-01-02", n), {"SPY": c}, opens={"SPY": o})
    rule = make("profit_loss_exits", **H038)
    out = rule.weights(p)
    check_frames(out, p, ["SPY"], "H038 late start")
    check_strict(out, p, "SPY", target_with_pauses(n, [], first=3), "H038 late start")
    same(targets_of(rule, p)[3:], np.ones(n - 3), "H038 late start: decisions from SPY's first session", p.sessions[3:])


def h038_random(seed: int, n: int = 1000, start: str = "2015-01-02", missing: float = 0.012) -> Panel:
    """A fat-tailed random walk with overnight gaps, raw prices that differ from adjusted ones by a drifting factor,
    and missing closes (never on the first two sessions)."""
    g = rng(seed)
    lr = 0.0003 + 0.012 * g.standard_t(5, size=n) / math.sqrt(5.0 / 3.0)
    lr[0] = 0.0
    c = 100.0 * np.exp(np.cumsum(lr))
    o = np.r_[c[0], c[:-1]] * np.exp(g.normal(0.0, 0.004, n))
    factor = np.linspace(0.75, 1.0, n)
    p = make_panel(sessions_from(start, n), {"SPY": c}, opens={"SPY": o}, factor={"SPY": factor})
    holes = [i for i in range(2, n) if g.uniform() < missing]
    return blank_closes(p, "SPY", holes)


@pytest.mark.parametrize("seed", [1, 2, 3])
@pytest.mark.parametrize("setting", list(H038_SETTINGS))
def test_h038_matches_the_card_on_random_prices(setting, seed):
    # H038 l.85-97 and l.134 as plain code (h038_targets, tied to the hand paths above) against the class, on four
    # years of random prices with gaps, a raw/adjusted factor that drifts, and about 1% missing closes; every setting.
    p = h038_random(seed)
    params = h038(setting)
    want = h038_targets(*spy_arrays(p), **params)
    purchases = int(np.sum(np.diff(want) == 1)) + 1
    assert purchases >= (3 if setting == "twice as wide" else 6), purchases      # the comparison has power
    rule = make("profit_loss_exits", **params)
    same(targets_of(rule, p), want, f"H038 {setting} seed {seed}: decisions", p.sessions)
    out = rule.weights(p)
    check_frames(out, p, ["SPY"], f"H038 {setting} seed {seed}")
    check_strict(out, p, "SPY", want, f"H038 {setting} seed {seed}")


def test_h038_settings_change_the_positions():
    # The random comparison has power across settings: on one path the five settings make different decisions.
    p = h038_random(1)
    seen = {tuple(h038_targets(*spy_arrays(p), **h038(s))) for s in H038_SETTINGS}
    assert len(seen) == len(H038_SETTINGS)


def test_h038_is_strict_and_passes_the_look_ahead_test():
    # H038 l.82 ("every decision is made after a session's close and traded at the next session's opening auction"),
    # SPEC l.11-13. Tried at every purchase and sale and the sessions around them, and at the lab's own random dates.
    p = h038_random(7, n=800)
    T = len(p.sessions)
    for setting in ("baseline", "one-week pause"):
        rule = make("profit_loss_exits", **h038(setting))
        want = h038_targets(*spy_arrays(p), **h038(setting))
        check_lookahead(rule, p, near(T, changes(want)[:12]), f"H038 {setting}")


# =================================================================================== H039
# treasury_carry_slope: hold IEF in the month after a month-end whose spread (read one session earlier) is positive.
H039 = {"fund": "IEF", "spread": "T10Y3M", "threshold": 0.0}            # H039 l.9-12, SPEC l.18
H039_SETTINGS = {
    "baseline": {},
    "TLT": {"fund": "TLT"},                                              # l.19-21, l.93
    "threshold 0.5": {"threshold": 0.5},                                 # l.22-24, l.94
    "threshold 1.0": {"threshold": 1.0},                                 # l.25-27, l.95
}


def h039(setting: str) -> dict:
    return {**H039, **H039_SETTINGS[setting]}


def h039_targets(panel: Panel, fund="IEF", spread="T10Y3M", threshold=0.0) -> np.ndarray:
    """H039 l.73-82 with SPEC l.23-25 as plain code: at each month-end session d the spread, filled forward, is read at
    the session before d; if it is above the threshold the target is 1 from d until the next month-end (exclusive),
    otherwise 0; 0 before the first month-end."""
    sess = panel.sessions
    T = len(sess)
    s = panel.fields["c"][spread].ffill().to_numpy(float)
    me = np.flatnonzero(month_end_flags(sess))
    out = np.zeros(T)
    for k, dpos in enumerate(me):
        end = int(me[k + 1]) if k + 1 < len(me) else T
        v = s[dpos - 1] if dpos >= 1 else np.nan
        out[dpos:end] = 1.0 if v > threshold else 0.0
    return out


def h039_hand_panel() -> Panel:
    """2019, IEF and TLT flat; the spread is -1.0 except on the listed sessions (worked out in the next test)."""
    sess = cal.sessions("2019-01-02", "2019-12-31")
    s = pd.Series(-1.0, index=sess)
    for day, v in [("2019-01-30", 0.3), ("2019-02-28", 2.0), ("2019-03-27", 0.7), ("2019-03-28", np.nan),
                   ("2019-04-29", 0.0), ("2019-05-30", 1.0), ("2019-06-27", 1.2), ("2019-07-26", 0.4),
                   ("2019-07-29", np.nan), ("2019-07-30", np.nan), ("2019-07-31", -3.0), ("2019-09-26", -0.2),
                   ("2019-09-27", np.nan), ("2019-09-30", 2.0)]:
        s[d(day)] = v
    flat = np.full(len(sess), 100.0)
    return make_panel(sess, {"IEF": flat, "TLT": flat * 1.2, "T10Y3M": s.to_numpy()})


def months_held(sess: pd.DatetimeIndex, months) -> tuple[np.ndarray, np.ndarray]:
    """H039 l.79-82: a month M that is on holds day[first session of M] through day[last session of M] and every night
    after the first, through night[first session of M+1]. (One calendar year, so month numbers are unique.)"""
    T = len(sess)
    night, day = np.zeros(T), np.zeros(T)
    for m in months:
        idx = np.flatnonzero(np.asarray(sess.month == m))
        day[idx] = 1.0
        night[idx[1:]] = 1.0
        if idx[-1] + 1 < T:
            night[idx[-1] + 1] = 1.0
    return night, day


H039_HAND_MONTHS = {"baseline": [2, 4, 6, 7, 8], "TLT": [2, 4, 6, 7, 8], "threshold 0.5": [4, 6, 7],
                    "threshold 1.0": [7]}


@pytest.mark.parametrize("setting", list(H039_SETTINGS))
def test_h039_month_end_decisions_on_the_previous_sessions_spread(setting):
    # H039 l.73-76 (one-session publication lag; missing values filled forward), l.77-78 (strictly above the
    # threshold), l.79-82 (holding in segments), SPEC l.23-25. Month-end decision sessions of 2019 and the spread read
    # at the session before each:
    #   Jan 31: Jan 30 = 0.3 (Jan 31's own value is -1)            -> on for 0; off for 0.5 and 1.0
    #   Feb 28: Feb 27 = -1 (Feb 28's own value is +2)             -> off
    #   Mar 29: Mar 28 missing, filled from Mar 27 = 0.7            -> on for 0 and 0.5; off for 1.0
    #   Apr 30: Apr 29 = 0.0 exactly                                -> off ("above" is strict)
    #   May 31: May 30 = 1.0 exactly                                -> on for 0 and 0.5; off for 1.0
    #   Jun 28: Jun 27 = 1.2                                        -> on for all
    #   Jul 31: Jul 29 and 30 missing, filled from Jul 26 = 0.4 (Jul 31's own value is -3)  -> on for 0; off otherwise
    #   Sep 30: Sep 27 missing, filled from Sep 26 = -0.2 (Sep 30's own value is +2)        -> off
    #   all others: -1                                              -> off
    # So the fund is held in Feb, Apr, Jun, Jul and Aug (threshold 0, IEF or TLT), in Apr, Jun and Jul (0.5) and in
    # Jul only (1.0); nothing in January, before the first decision. The spread column holds 0 throughout (SPEC l.18).
    p = h039_hand_panel()
    params = h039(setting)
    fund = params["fund"]
    want_n, want_d = months_held(p.sessions, H039_HAND_MONTHS[setting])
    tn, td = strict_weights(h039_targets(p, **params))
    same(tn, want_n, "the plain code against the comment (nights)")
    same(td, want_d, "the plain code against the comment (days)")
    rule = make("treasury_carry_slope", **params)
    wn, wd = check_frames(rule.weights(p), p, [fund, "T10Y3M"], f"H039 {setting}")
    same(wn[fund], want_n, f"H039 {setting}: night weights", p.sessions)
    same(wd[fund], want_d, f"H039 {setting}: day weights", p.sessions)
    assert not wn["T10Y3M"].to_numpy(float).any() and not wd["T10Y3M"].to_numpy(float).any()


def h039_random(seed: int, start: str = "2015-01-02", end: str = "2018-12-31", missing: float = 0.04) -> Panel:
    """A slow spread (AR(1) around 0.5, standard deviation about 0.5) with missing values, and two funds."""
    sess = cal.sessions(start, end)
    n = len(sess)
    g = rng(seed)
    x = np.empty(n)
    x[0] = 0.5
    for i in range(1, n):
        x[i] = 0.5 + 0.97 * (x[i - 1] - 0.5) + g.normal(0.0, 0.12)
    x[g.uniform(size=n) < missing] = np.nan
    ief = 100.0 * np.exp(np.cumsum(g.normal(0.0, 0.004, n)))
    tlt = 100.0 * np.exp(np.cumsum(g.normal(0.0, 0.009, n)))
    return make_panel(sess, {"IEF": ief, "TLT": tlt, "T10Y3M": x})


@pytest.mark.parametrize("seed", [4, 5])
@pytest.mark.parametrize("setting", list(H039_SETTINGS))
def test_h039_matches_the_card_on_random_spreads(setting, seed):
    # H039 l.73-82 and SPEC l.23-25 as plain code (h039_targets, tied to the hand year above) against the class on four
    # years of a random spread with missing values; every setting.
    p = h039_random(seed)
    params = h039(setting)
    want = h039_targets(p, **params)
    on = int(np.sum(np.diff(want) == 1))
    assert on >= 2 and 0 < want.mean() < 1, (on, want.mean())                    # the comparison has power
    rule = make("treasury_carry_slope", **params)
    out = rule.weights(p)
    check_frames(out, p, [params["fund"], "T10Y3M"], f"H039 {setting} seed {seed}")
    check_strict(out, p, params["fund"], want, f"H039 {setting} seed {seed}", zero_cols=["T10Y3M"])


def test_h039_is_strict_and_passes_the_look_ahead_test():
    # H039 l.79 ("strict timing, as H022"), SPEC l.11-13: tried around every month-end and at the lab's random dates.
    p = h039_random(6)
    T = len(p.sessions)
    me = np.flatnonzero(month_end_flags(p.sessions))
    for setting in ("baseline", "threshold 0.5"):
        rule = make("treasury_carry_slope", **h039(setting))
        check_lookahead(rule, p, near(T, me[::3], width=2), f"H039 {setting}")


# =================================================================================== H040
# trend_guarded_put_write: hold the modelled put-write series for a whole monthly cycle when SPY, on the session
# before the roll, closes above the mean of its last `months` month-end closes.
H040 = {"series": "PUTMODEL_ATM", "signal": "SPY", "months": 10}       # H040 l.9-12, SPEC l.19
H040_SETTINGS = {
    "baseline": {},
    "8-month average": {"months": 8},                                    # l.19-21, l.134
    "12-month average": {"months": 12},                                  # l.22-24, l.134
    "strike 5% below": {"series": "PUTMODEL_OTM5"},                      # l.25-27, l.134-135
    "put spread": {"series": "PUTMODEL_SPREAD10"},                       # l.28-30, l.134-135
}
SERIES = ("PUTMODEL_ATM", "PUTMODEL_OTM5", "PUTMODEL_SPREAD10")


def h040(setting: str) -> dict:
    return {**H040, **H040_SETTINGS[setting]}


def h040_targets(panel: Panel, series="PUTMODEL_ATM", signal="SPY", months=10) -> np.ndarray:
    """H040 l.117-124 with SPEC l.26-32 as plain code. Roll sessions r = the standard monthly expiries among the
    panel's sessions. For the cycle starting at r: e = the session before r; on if SPY's adjusted close at e is
    strictly above the mean of its adjusted closes on the last `months` month-end sessions up to and including e; off
    if fewer month-ends exist or any of those values is missing. The target is that decision from r to the session
    before the next roll; 0 before the first roll."""
    sess = panel.sessions
    T = len(sess)
    c = panel.fields["c"][signal].to_numpy(float)
    me = np.flatnonzero(month_end_flags(sess))
    rolls = [at(sess, e) for e in expiries_between(sess[0], sess[-1])]
    out = np.zeros(T)
    for k, r in enumerate(rolls):
        end = rolls[k + 1] if k + 1 < len(rolls) else T
        on = 0.0
        if r >= 1:
            e = r - 1
            m = me[me <= e][-months:]
            if len(m) == months:
                vals, x = c[m], c[e]
                if not np.isnan(vals).any() and not np.isnan(x) and x > vals.mean():
                    on = 1.0
        out[r:end] = on
    return out


def series_columns(n: int, seed: int) -> dict:
    g = rng(seed)
    return {s: np.exp(np.cumsum(g.normal(0.0003, 0.004, n))) for s in SERIES}


def h040_panel(sess: pd.DatetimeIndex, spy_close: np.ndarray, spy_factor=None, seed: int = 0) -> Panel:
    closes = {**series_columns(len(sess), seed), "SPY": spy_close}
    return make_panel(sess, closes, factor=None if spy_factor is None else {"SPY": spy_factor})


H040_HOLIDAYS = [
    # (the third Friday, a holiday; the roll; panel start, end; first and last day held; first and last night held)
    ("2014-04-18", "2014-04-17", "2013-01-02", "2014-07-31", "2014-04-21", "2014-05-16", "2014-04-22", "2014-05-19"),
    ("2022-04-15", "2022-04-14", "2021-01-04", "2022-07-29", "2022-04-18", "2022-05-20", "2022-04-19", "2022-05-23"),
    ("2026-06-19", "2026-06-18", "2025-03-03", "2026-09-30", "2026-06-22", "2026-07-17", "2026-06-23", "2026-07-20"),
]


def holiday_panel(roll: str, start: str, end: str) -> Panel:
    """SPY's adjusted close is 100 on every session except 101 on the session before `roll`, and 99 on the roll, the
    session before that one and the session after the roll. Raw closes are the adjusted ones / 0.95 before the first
    session of the month six months before the roll's month, so on raw prices the session before the roll is below
    the mean of the month-ends (4 of the last 10, 2 of the last 8 and 6 of the last 12 month-ends at 105.26)."""
    sess = cal.sessions(start, end)
    r = at(sess, roll)
    c = np.full(len(sess), 100.0)
    c[r - 1] = 101.0
    c[r - 2] = c[r] = c[r + 1] = 99.0
    cut = (pd.Period(d(roll), freq="M") - 6).start_time
    factor = np.where(sess < cut, 0.95, 1.0)
    return h040_panel(sess, c, factor)


@pytest.mark.parametrize("holiday, roll, start, end, day0, day1, night0, night1", H040_HOLIDAYS,
                         ids=["Good Friday 2014", "Good Friday 2022", "Juneteenth 2026"])
def test_h040_a_holiday_friday_moves_the_roll_and_the_decision_one_session_earlier(holiday, roll, start, end, day0,
                                                                                   day1, night0, night1):
    # H040 A5 (l.93-95: "the third Friday, or the session before it when that Friday is not a session"), Decision
    # l.117-120 ("after the close of the session before each roll session", adjusted closes, strictly above the mean),
    # Holding l.121-124, SPEC l.26-32. Each third Friday here is an exchange holiday, so the roll is the Thursday and
    # the decision reads Wednesday's close: 101 against a mean of 100 (every month-end close is 100) -> on. A class
    # that read the roll's own close (99), the session before that (99), the following Monday (99), raw closes, or a
    # roll other than the Thursday would be off. Every other cycle compares 100 with 100: off (not strictly above).
    # On for the whole cycle: day[r+1] (the Monday after the holiday) through day[r'] (the next roll) and the nights
    # from night[r+2] through night[r'+1] (strict timing: the target of the session before r' is night[r'+1]).
    assert not cal.is_session(holiday) and d(holiday) == third_friday(d(holiday).year, d(holiday).month)
    assert standard_expiry(d(holiday).year, d(holiday).month) == d(roll)
    p = holiday_panel(roll, start, end)
    sess, T = p.sessions, len(p.sessions)
    nxt = expiries_between(d(roll) + pd.Timedelta(days=1), end)[0]
    want = ones_at(T, [(at(sess, roll), at(sess, nxt) - 1)])
    same(h040_targets(p, **H040), want, "the plain code against the comment")
    days = ones_at(T, [(at(sess, day0), at(sess, day1))])
    nights = ones_at(T, [(at(sess, night0), at(sess, night1))])
    rule = make("trend_guarded_put_write", **H040)
    wn, wd = check_frames(rule.weights(p), p, ["PUTMODEL_ATM", "SPY"], f"H040 {holiday}")
    same(wd["PUTMODEL_ATM"], days, f"H040 {holiday}: day weights", sess)
    same(wn["PUTMODEL_ATM"], nights, f"H040 {holiday}: night weights", sess)
    assert not wn["SPY"].to_numpy(float).any() and not wd["SPY"].to_numpy(float).any()      # SPEC l.19


def mean_panel() -> Panel:
    """2020-01-02 to 2021-09-30. SPY's month-end closes: 70 from Jan to Jul 2020, 80 in Aug and Sep 2020, 110 from Oct
    2020 on; every other close is 50, except 105 on 2021-06-17 (the session before the June 2021 roll, 2021-06-18)."""
    sess = cal.sessions("2020-01-02", "2021-09-30")
    me = month_end_flags(sess)
    c = np.full(len(sess), 50.0)
    for i in np.flatnonzero(me):
        x = sess[i]
        c[i] = 70.0 if x < d("2020-08-01") else (80.0 if x < d("2020-10-01") else 110.0)
    c[at(sess, "2021-06-17")] = 105.0
    return h040_panel(sess, c)


@pytest.mark.parametrize("setting, on", [("baseline", True), ("8-month average", False), ("12-month average", True)])
def test_h040_the_mean_of_the_last_months_month_end_closes(setting, on):
    # H040 l.117-120 and SPEC l.28-30, neighbours l.19-24. For the cycle from 2021-06-18 the decision reads 105 at
    # 2021-06-17 against the month-ends up to it:
    #   last 8  (Oct 2020 - May 2021): all 110                     -> mean 110   -> off
    #   last 10 (Aug 2020 - May 2021): 2 x 80 + 8 x 110 = 1040     -> mean 104   -> on
    #   last 12 (Jun 2020 - May 2021): 2 x 70 + 2 x 80 + 8 x 110   -> mean 98.33 -> on
    # Every other cycle reads 50 at the session before its roll: off. On: the target is 1 from 2021-06-18 to
    # 2021-07-15 (the July roll is 2021-07-16).
    p = mean_panel()
    sess, T = p.sessions, len(p.sessions)
    want = ones_at(T, [(at(sess, "2021-06-18"), at(sess, "2021-07-15"))]) if on else np.zeros(T)
    params = h040(setting)
    same(h040_targets(p, **params), want, "the plain code against the comment")
    rule = make("trend_guarded_put_write", **params)
    out = rule.weights(p)
    check_frames(out, p, ["PUTMODEL_ATM", "SPY"], f"H040 {setting}")
    check_strict(out, p, "PUTMODEL_ATM", want, f"H040 {setting}", zero_cols=["SPY"])


@pytest.mark.parametrize("setting, first_on", [("baseline", "2022-01-21"), ("8-month average", "2021-11-19"),
                                               ("12-month average", "2022-03-18")])
def test_h040_fewer_month_ends_than_months_is_off(setting, first_on):
    # H040 l.119 ("fewer than `months` month-ends: off"), SPEC l.30. The panel starts 2021-03-01; SPY closes at 100
    # except 101 on the session before every roll, so every cycle with enough history is on. Month-ends before the
    # decision of each roll: 0 for March 2021, 1 for April, ..., 8 for November 2021 (2021-11-19), 10 for January
    # 2022 (2022-01-21), 12 for March 2022 (2022-03-18). The first cycle on is the first with `months` month-ends.
    sess = cal.sessions("2021-03-01", "2022-06-30")
    rolls = expiries_between(sess[0], sess[-1])
    c = np.full(len(sess), 100.0)
    for r in rolls:
        c[at(sess, r) - 1] = 101.0
    p = h040_panel(sess, c)
    T = len(sess)
    want = ones_at(T, [(at(sess, first_on), T - 1)])
    params = h040(setting)
    same(h040_targets(p, **params), want, "the plain code against the comment")
    out = make("trend_guarded_put_write", **params).weights(p)
    check_frames(out, p, ["PUTMODEL_ATM", "SPY"], f"H040 {setting} short history")
    check_strict(out, p, "PUTMODEL_ATM", want, f"H040 {setting} short history", zero_cols=["SPY"])


@pytest.mark.parametrize("case", ["close before the roll missing", "a month-end close missing"])
def test_h040_a_missing_value_is_off(case):
    # SPEC l.30: "off if ... a value is missing". The baseline cycle from 2021-06-18 of the mean test (on: 105 > 104).
    #   - the close of 2021-06-17 is missing (and the close of 06-16 is 105, so a class that carried the last close
    #     forward would be on);
    #   - the month-end close of 2020-10-30 is missing (carried forward from 10-29 it would be 50, mean 98; left out,
    #     the mean of nine would be 103.3: on either way).
    p = mean_panel()
    sess = p.sessions
    if case == "close before the roll missing":
        p.fields["c"].loc[d("2021-06-16"), "SPY"] = 105.0
        p.fields["raw_c"].loc[d("2021-06-16"), "SPY"] = 105.0
        p = blank_closes(p, "SPY", [at(sess, "2021-06-17")])
    else:
        p = blank_closes(p, "SPY", [at(sess, "2020-10-30")])
    want = np.zeros(len(sess))
    same(h040_targets(p, **H040), want, "the plain code against the comment")
    out = make("trend_guarded_put_write", **H040).weights(p)
    check_frames(out, p, ["PUTMODEL_ATM", "SPY"], f"H040 {case}")
    check_strict(out, p, "PUTMODEL_ATM", want, f"H040 {case}", zero_cols=["SPY"])


@pytest.mark.parametrize("setting", ["strike 5% below", "put spread"])
def test_h040_the_series_neighbours_hold_their_own_series_and_never_read_it(setting):
    # H040 l.25-30 and l.134-135 (the guard unchanged, the series named), l.125 ("the put series is never used to
    # decide"). The Good Friday 2022 panel: the weight moves to the named series; scrambling every series' prices
    # changes nothing.
    params = h040(setting)
    p = holiday_panel("2022-04-14", "2021-01-04", "2022-07-29")
    sess = p.sessions
    T = len(sess)
    want = ones_at(T, [(at(sess, "2022-04-14"), at(sess, "2022-05-19"))])
    rule = make("trend_guarded_put_write", **params)
    out = rule.weights(p)
    check_frames(out, p, [params["series"], "SPY"], f"H040 {setting}")
    check_strict(out, p, params["series"], want, f"H040 {setting}", zero_cols=["SPY"])
    q = p.copy()
    g = rng(9)
    for f in ("o", "h", "l", "c", "raw_o", "raw_c"):
        for s in SERIES:
            q.fields[f][s] = q.fields[f][s].to_numpy() * g.uniform(0.5, 1.5, T)
    out2 = rule.weights(q)
    same(out2[0][params["series"]], out[0][params["series"]], f"H040 {setting}: nights read the series", sess)
    same(out2[1][params["series"]], out[1][params["series"]], f"H040 {setting}: days read the series", sess)


def h040_random(seed: int, start: str = "2009-01-02", end: str = "2016-12-30", missing: float = 0.015) -> Panel:
    """SPY in trending regimes of 60 to 200 sessions (so it crosses its averages often), raw closes off the adjusted
    ones by a drifting factor, missing closes; three random put series."""
    sess = cal.sessions(start, end)
    n = len(sess)
    g = rng(seed)
    drift = np.empty(n)
    i = 0
    while i < n:
        k = int(g.integers(60, 200))
        drift[i:i + k] = g.choice([0.0015, -0.0015, 0.0004])
        i += k
    lr = drift + g.normal(0.0, 0.01, n)
    lr[0] = 0.0
    spy = 100.0 * np.exp(np.cumsum(lr))
    p = h040_panel(sess, spy, np.linspace(0.7, 1.0, n), seed=seed + 100)
    holes = [j for j in range(1, n) if g.uniform() < missing]
    return blank_closes(p, "SPY", holes)


@pytest.mark.parametrize("seed", [7, 8])
@pytest.mark.parametrize("setting", list(H040_SETTINGS))
def test_h040_matches_the_card_on_random_prices(setting, seed):
    # H040 l.117-125 and SPEC l.26-32 as plain code (h040_targets, tied to the hand cases above) against the class on
    # eight years of trending random prices with missing closes; every setting.
    p = h040_random(seed)
    params = h040(setting)
    want = h040_targets(p, **params)
    rolls = [at(p.sessions, e) for e in expiries_between(p.sessions[0], p.sessions[-1])]
    on = int(sum(want[r] for r in rolls))
    assert on >= 15 and len(rolls) - on >= 15, (on, len(rolls))                  # the comparison has power
    rule = make("trend_guarded_put_write", **params)
    out = rule.weights(p)
    check_frames(out, p, [params["series"], "SPY"], f"H040 {setting} seed {seed}")
    check_strict(out, p, params["series"], want, f"H040 {setting} seed {seed}", zero_cols=["SPY"])


def test_h040_is_strict_and_passes_the_look_ahead_test():
    # H040 l.117-118 ("the decision never uses the roll session's own close"), A9 l.104-106, SPEC l.11-13 and l.27-28:
    # tried around every third roll and at the lab's random dates.
    p = h040_random(9, start="2012-01-03", end="2015-12-31")
    T = len(p.sessions)
    rolls = [at(p.sessions, e) for e in expiries_between(p.sessions[0], p.sessions[-1])]
    for setting in ("baseline", "8-month average"):
        rule = make("trend_guarded_put_write", **h040(setting))
        check_lookahead(rule, p, near(T, rolls[::3], width=2), f"H040 {setting}")


# =================================================================================== H041
# fixed_risk_stack: shares = (1 / vol) normalised; weights = sum of share x each component's weights, fund by fund.
H041_COMPONENTS = [                                                      # H041 l.9-22, SPEC l.20
    {"label": "H038 SPY profit and loss exits", "strategy": "profit_loss_exits",
     "params": {"symbol": "SPY", "take_profit": 0.10, "stop_loss": 0.05, "pause_sessions": 21}, "vol": 0.15},
    {"label": "H039 Treasury carry", "strategy": "treasury_carry_slope",
     "params": {"fund": "IEF", "spread": "T10Y3M", "threshold": 0.0}, "vol": 0.065},
    {"label": "H040 trend-guarded put-writing (model)", "strategy": "trend_guarded_put_write",
     "params": {"series": "PUTMODEL_ATM", "signal": "SPY", "months": 10}, "vol": 0.10},
]
H041_EQUAL = [{**c, "vol": 1.0} for c in H041_COMPONENTS]                # l.30-45: equal capital
H041_SYMBOLS = ["SPY", "IEF", "T10Y3M", "PUTMODEL_ATM"]


def test_h041_shares_are_one_over_vol_normalised():
    # H041 l.90-94 ("proportional to 1 / its declared volatility ... Shares: H038 20.8%, H039 48.0%, H040 31.2%"):
    # 1/0.15 = 6.667, 1/0.065 = 15.385, 1/0.10 = 10, total 32.051 -> 0.208, 0.480, 0.312. The equal-capital neighbour
    # (l.30-45, l.105-106) gives a third each. SPEC l.20: `.shares` is {label: share}; the symbols are the union of the
    # components' symbols in component order (SPY, then IEF and T10Y3M, then PUTMODEL_ATM; H040's SPY is already
    # listed). The defaults are the card's baseline (SPEC l.15).
    labels = [c["label"] for c in H041_COMPONENTS]
    for build, label in ((lambda: make("fixed_risk_stack", components=H041_COMPONENTS), "the card's components"),
                         (lambda: make("fixed_risk_stack"), "defaults")):
        rule = build()
        shares = dict(rule.shares)
        assert list(shares) == labels, (label, list(shares))
        for lab, want in zip(labels, (0.208, 0.480, 0.312)):
            assert shares[lab] == pytest.approx(want, abs=1e-12), (label, lab, shares[lab])
        assert sum(shares.values()) == pytest.approx(1.0, abs=1e-12)
        assert list(rule.symbols) == H041_SYMBOLS, (label, rule.symbols)
        assert not getattr(rule, "near_close_proxy", False)
    eq = make("fixed_risk_stack", components=H041_EQUAL)
    assert all(v == pytest.approx(1.0 / 3.0, abs=1e-12) for v in dict(eq.shares).values())
    odd = make("fixed_risk_stack", components=[{**H041_COMPONENTS[0], "vol": 0.1}, {**H041_COMPONENTS[1], "vol": 0.3}])
    assert list(dict(odd.shares).values()) == pytest.approx([0.75, 0.25], abs=1e-12)
    assert list(odd.symbols) == ["SPY", "IEF", "T10Y3M"]


def stand_in_panel() -> Panel:
    """2019-01-02 to 2019-06-28. AAA: 100 to position 29, 106 from the close of 30 on; BBB flat; SPR (a spread): -1
    except +0.3 on 2019-01-30."""
    sess = cal.sessions("2019-01-02", "2019-06-28")
    n = len(sess)
    aaa = np.full(n, 100.0)
    aaa[30:] = 106.0
    spr = np.full(n, -1.0)
    spr[at(sess, "2019-01-30")] = 0.3
    return make_panel(sess, {"AAA": aaa, "BBB": np.full(n, 100.0), "SPR": spr})


STAND_INS = [
    {"label": "x", "strategy": "profit_loss_exits", "params": {"symbol": "AAA"}, "vol": 0.2},
    {"label": "y", "strategy": "profit_loss_exits",
     "params": {"symbol": "AAA", "take_profit": 0.05, "stop_loss": 0.025, "pause_sessions": 5}, "vol": 0.4},
    {"label": "z", "strategy": "treasury_carry_slope", "params": {"fund": "BBB", "spread": "SPR"}, "vol": 0.4},
]


def test_h041_a_stack_of_stand_ins_worked_by_hand():
    # H041 l.95-97 ("the stack's weight in each fund at each segment = the sum over components of share x the
    # component's weight"), SPEC l.20 and l.33 ("adds share x each component's night and day weights, fund by fund").
    # Shares 1/0.2 : 1/0.4 : 1/0.4 = 5 : 2.5 : 2.5 -> 0.5, 0.25, 0.25. Each stand-in's weights from its card:
    #   x (H038 baseline on AAA): AAA never gains 10% (+6% at most): bought at the open of 1 and held: day[1..],
    #     night[2..];
    #   y (H038 half as wide with a 5-session pause, on AAA): +6% at the close of 30 sells: decisions 30-34 are 0,
    #     bought again at the open of 36 (paid 106, then flat): day 1 except 31-35, night 1 except 32-36 (and 0, 1);
    #   z (H039 on BBB with spread SPR): only the January decision (SPR 0.3 on Jan 30) is on: February held,
    #     day[Feb 1 .. Feb 28] and night[Feb 4 .. Mar 1].
    # Stack: AAA = 0.5 x (x) + 0.25 x (y); BBB = 0.25 x (z); SPR = 0 throughout. Columns AAA, BBB, SPR.
    p = stand_in_panel()
    sess, T = p.sessions, len(p.sessions)
    xn, xd = strict_weights(np.ones(T))
    yn, yd = strict_weights(target_with_pauses(T, [(30, 34)]))
    zn, zd = months_held(sess, [2])
    rule = make("fixed_risk_stack", components=STAND_INS)
    assert dict(rule.shares) == pytest.approx({"x": 0.5, "y": 0.25, "z": 0.25}, abs=1e-12)
    assert list(rule.symbols) == ["AAA", "BBB", "SPR"]
    wn, wd = check_frames(rule.weights(p), p, ["AAA", "BBB", "SPR"], "H041 stand-ins")
    same(wn["AAA"], 0.5 * xn + 0.25 * yn, "H041 stand-ins: night AAA", sess)
    same(wd["AAA"], 0.5 * xd + 0.25 * yd, "H041 stand-ins: day AAA", sess)
    same(wn["BBB"], 0.25 * zn, "H041 stand-ins: night BBB", sess)
    same(wd["BBB"], 0.25 * zd, "H041 stand-ins: day BBB", sess)
    assert not wn["SPR"].to_numpy(float).any() and not wd["SPR"].to_numpy(float).any()


def stack_panel(seed: int, start: str = "2012-01-03", end: str = "2016-12-30") -> Panel:
    """SPY in trending regimes, IEF a random walk, T10Y3M a slow spread around 0.5, PUTMODEL_ATM a random walk, with a
    few missing closes in SPY and missing spread values."""
    sess = cal.sessions(start, end)
    n = len(sess)
    g = rng(seed)
    drift = np.empty(n)
    i = 0
    while i < n:
        k = int(g.integers(60, 200))
        drift[i:i + k] = g.choice([0.0015, -0.0015, 0.0004])
        i += k
    lr = drift + g.normal(0.0, 0.01, n)
    lr[0] = 0.0
    spy = 100.0 * np.exp(np.cumsum(lr))
    x = np.empty(n)
    x[0] = 0.5
    for j in range(1, n):
        x[j] = 0.5 + 0.97 * (x[j - 1] - 0.5) + g.normal(0.0, 0.12)
    x[g.uniform(size=n) < 0.03] = np.nan
    p = make_panel(sess, {"SPY": spy, "IEF": 100.0 * np.exp(np.cumsum(g.normal(0.0, 0.004, n))), "T10Y3M": x,
                          "PUTMODEL_ATM": np.exp(np.cumsum(g.normal(0.0003, 0.004, n)))},
                   factor={"SPY": np.linspace(0.75, 1.0, n)})
    return blank_closes(p, "SPY", [j for j in range(2, n) if g.uniform() < 0.01])


@pytest.mark.parametrize("which", ["equal risk", "equal capital"])
def test_h041_the_stack_is_the_share_weighted_sum_of_its_components(which):
    # H041 l.87-89 (each component's baseline rule on the stack's own panel), l.95-97, SPEC l.20 and l.33, on five
    # years of random data: the stack's weights equal sum of share x each component's weights (each component built
    # through incubator.make, SPEC l.9), fund by fund; the spread column holds 0; the components really move.
    comps = H041_COMPONENTS if which == "equal risk" else H041_EQUAL
    p = stack_panel(3)
    inv = np.array([1.0 / c["vol"] for c in comps])
    shares = inv / inv.sum()
    want_n = pd.DataFrame(0.0, index=p.sessions, columns=H041_SYMBOLS)
    want_d = want_n.copy()
    for share, comp in zip(shares, comps):
        n_, d_ = make(comp["strategy"], **comp["params"]).weights(p)
        assert 0.0 < d_.to_numpy(float).sum(axis=1).mean() < 1.0, comp["label"]      # neither always in nor out
        for col in n_.columns:
            want_n[col] += share * n_[col].to_numpy(float)
            want_d[col] += share * d_[col].to_numpy(float)
    rule = make("fixed_risk_stack", components=comps)
    wn, wd = check_frames(rule.weights(p), p, H041_SYMBOLS, f"H041 {which}")
    for col in H041_SYMBOLS:
        same(wn[col], want_n[col], f"H041 {which}: night {col}", p.sessions)
        same(wd[col], want_d[col], f"H041 {which}: day {col}", p.sessions)
    assert not wn["T10Y3M"].to_numpy(float).any() and not wd["T10Y3M"].to_numpy(float).any()


@pytest.mark.parametrize("case", ["no components", "one component", "a zero vol", "a negative vol"])
def test_h041_refuses_a_stack_of_fewer_than_two_or_a_vol_that_is_not_positive(case):
    # H041 l.90-91 (shares proportional to 1 / a declared volatility: a volatility that is not positive has no
    # meaning) and the brief for this suite: a stack of fewer than two components, or a vol <= 0, is refused
    # (ValueError, the lab's error for bad settings, SPEC l.11), when it is built or at the latest when it is used.
    comps = {
        "no components": [],
        "one component": STAND_INS[:1],
        "a zero vol": [{**STAND_INS[0], "vol": 0.0}, STAND_INS[2]],
        "a negative vol": [STAND_INS[0], {**STAND_INS[2], "vol": -0.1}],
    }[case]
    p = stand_in_panel()
    with pytest.raises(ValueError):
        rule = make("fixed_risk_stack", components=comps)
        dict(rule.shares)
        rule.weights(p)


def test_h041_is_strict_and_passes_the_look_ahead_test():
    # H041 l.87-89 and SPEC l.11-13: a sum of strict rules is strict. Tried around the components' changes and at the
    # lab's random dates, for both share sets.
    p = stack_panel(5, start="2013-01-02", end="2015-12-31")
    T = len(p.sessions)
    for comps, label in ((H041_COMPONENTS, "equal risk"), (H041_EQUAL, "equal capital")):
        rule = make("fixed_risk_stack", components=comps)
        _, wd = rule.weights(p)
        moves = np.flatnonzero(np.abs(np.diff(wd.to_numpy(float), axis=0)).sum(axis=1) > 0) + 1
        check_lookahead(rule, p, near(T, moves[::4][:15], width=1), f"H041 {label}")


# =================================================================================== headers
CARDS = [
    # (card, strategy, baseline params, symbols, {neighbour: symbols})
    ("H038", "profit_loss_exits", H038, ["SPY"], {k: ["SPY"] for k in H038_SETTINGS}),
    ("H039", "treasury_carry_slope", H039, ["IEF", "T10Y3M"],
     {"TLT": ["TLT", "T10Y3M"], "threshold 0.5": ["IEF", "T10Y3M"], "threshold 1.0": ["IEF", "T10Y3M"]}),
    ("H040", "trend_guarded_put_write", H040, ["PUTMODEL_ATM", "SPY"],
     {"8-month average": ["PUTMODEL_ATM", "SPY"], "12-month average": ["PUTMODEL_ATM", "SPY"],
      "strike 5% below": ["PUTMODEL_OTM5", "SPY"], "put spread": ["PUTMODEL_SPREAD10", "SPY"]}),
    ("H041", "fixed_risk_stack", {"components": H041_COMPONENTS}, H041_SYMBOLS, {"equal capital": H041_SYMBOLS}),
]
NEIGHBOURS = {"H038": H038_SETTINGS, "H039": H039_SETTINGS, "H040": H040_SETTINGS,
              "H041": {"equal capital": {"components": H041_EQUAL}}}


@pytest.mark.parametrize("card, name, params, symbols, neighbours", CARDS, ids=[c[0] for c in CARDS])
def test_each_card_builds_from_its_header(card, name, params, symbols, neighbours):
    # Each card's header (`strategy:`, `params:`, `'null': shift`, `neighbors:`) and SPEC l.7-20: built through
    # incubator.make; the defaults are the card's baseline; the symbols as SPEC l.17-20 list them; strict timing (no
    # near-close stand-in); the generic time-shift twin (null_weights returns None, base.py); an unknown setting is a
    # ValueError (SPEC l.11); every declared neighbour builds with its own symbols.
    rule = make(name)
    assert list(rule.symbols) == symbols, (card, rule.symbols)
    if card != "H041":
        for k, v in params.items():
            assert rule.params[k] == v, (card, k, rule.params[k])
    explicit = make(name, **params)
    assert list(explicit.symbols) == symbols
    assert not getattr(rule, "near_close_proxy", False)
    with pytest.raises(ValueError):
        make(name, **{**params, "not_a_setting": 1})
    for label, nb in NEIGHBOURS[card].items():
        if label in neighbours:
            assert list(make(name, **{**params, **nb}).symbols) == neighbours[label], (card, label)
    sess = cal.sessions("2018-01-02", "2019-12-31")
    flat = np.full(len(sess), 100.0)
    p = make_panel(sess, {s: flat for s in ["SPY", "IEF", "TLT", "T10Y3M", *SERIES]})
    assert rule.null_weights(p, rng(0)) is None, card


# =================================================================================== the put model
VIX_TO_ATM, DIV, SKEW, HALF = 1.15, 0.018, {0.0: 1.0, 0.05: 1.18, 0.10: 1.39}, {0.0: 0.036, 0.05: 0.0695, 0.10: 0.143}
SOLD = {"ATM": 0.0, "OTM5": 0.05, "SPREAD10": 0.0}


def norm_cdf(x: float) -> float:
    return 0.5 * math.erfc(-x / math.sqrt(2.0))


def bs_put_mine(S, K, T, r, q, sig) -> float:
    """Black-Scholes for a European put with continuous r and q (written here, independently of the class)."""
    if T <= 0:
        return max(K - S, 0.0)
    v = sig * math.sqrt(T)
    d1 = (math.log(S / K) + (r - q) * T) / v + 0.5 * v
    d2 = d1 - v
    return K * math.exp(-r * T) * norm_cdf(-d2) - S * math.exp(-q * T) * norm_cdf(-d1)


def by_integration(S, K, T, r, q, sig) -> tuple[float, float]:
    """(call, put) as discounted risk-neutral expectations of the payoffs, by numerical integration over the normal
    density (no closed form used)."""
    from scipy.integrate import quad

    mu, v = math.log(S) + (r - q - 0.5 * sig * sig) * T, sig * math.sqrt(T)
    z0 = (math.log(K) - mu) / v
    c0 = -0.5 * math.log(2.0 * math.pi)

    def payoff_density(z: float, sign: float) -> float:     # sign x (S_T - K) x phi(z), the density in the exponent
        return sign * (math.exp(mu + v * z - 0.5 * z * z + c0) - K * math.exp(-0.5 * z * z + c0))

    call = quad(payoff_density, z0, np.inf, args=(1.0,), epsabs=1e-13, epsrel=1e-12, limit=200)[0]
    put = quad(payoff_density, -np.inf, z0, args=(-1.0,), epsabs=1e-13, epsrel=1e-12, limit=200)[0]
    return math.exp(-r * T) * call, math.exp(-r * T) * put


def test_putmodel_constants_are_the_cards():
    # H040 A1 (l.81: VIX / 1.15), A2 (l.83-84: 1.18 at 5% below, 1.39 at 10% below), A3 (l.88: q = 1.8%), A4 (l.90-91:
    # half-spreads 3.6%, 6.95%, 14.3%), with the names of SPEC l.37-39.
    pm = putmodel()
    assert pm.VIX_TO_ATM == 1.15
    assert dict(pm.SKEW) == {0.0: 1.0, 0.05: 1.18, 0.10: 1.39}
    assert pm.DIV_YIELD == 0.018
    assert dict(pm.HALF_SPREAD) == {0.0: 0.036, 0.05: 0.0695, 0.10: 0.143}


def test_bs_put_matches_an_independent_black_scholes_and_put_call_parity():
    # H040 A3 (l.86-88), SPEC l.42-43. (1) Hull's textbook put: S 42, K 40, r 10%, T 0.5, sigma 20%, no dividend:
    # 0.8086. (2) 300 random cases against the closed form written here. (3) Eight cases against numerical
    # integration of the payoff, and put-call parity: put = call - S e^(-qT) + K e^(-rT), the call also by
    # integration.
    pm = putmodel()
    assert pm.bs_put(42.0, 40.0, 0.5, 0.10, 0.0, 0.20) == pytest.approx(0.80860, abs=5e-5)
    g = rng(21)
    for _ in range(300):
        S = float(g.uniform(50, 500))
        K = S * float(g.uniform(0.7, 1.3))
        T, r, q, sig = float(g.uniform(1 / 365, 2.0)), float(g.uniform(0, 0.08)), float(g.uniform(0, 0.04)), \
            float(g.uniform(0.05, 0.9))
        got = pm.bs_put(S, K, T, r, q, sig)
        assert isinstance(got, float)
        assert math.isclose(got, bs_put_mine(S, K, T, r, q, sig), rel_tol=1e-9, abs_tol=1e-10), (S, K, T, r, q, sig)
    for S, K, T, r, q, sig in [(400, 400, 28 / 365, 0.036, 0.018, 0.20), (400, 380, 28 / 365, 0.036, 0.018, 0.236),
                               (400, 360, 28 / 365, 0.036, 0.018, 0.278), (350, 350, 1 / 365, 0.054, 0.018, 0.26),
                               (100, 120, 1.5, 0.0, 0.018, 0.5), (100, 80, 0.25, 0.07, 0.0, 0.12),
                               (2500, 2400, 35 / 365, 0.01, 0.018, 0.35), (60, 66, 3 / 365, 0.02, 0.018, 0.9)]:
        call, put = by_integration(S, K, T, r, q, sig)
        got = pm.bs_put(S, K, T, r, q, sig)
        assert got == pytest.approx(put, rel=1e-7, abs=1e-9), (S, K, T)
        assert got == pytest.approx(call - S * math.exp(-q * T) + K * math.exp(-r * T), rel=1e-7, abs=1e-9), (S, K, T)


def test_bs_put_at_or_after_expiry_is_intrinsic():
    # SPEC l.42-43: "at T <= 0 it returns max(K - S, 0)" (H040 A5: settlement at intrinsic value).
    pm = putmodel()
    assert pm.bs_put(100.0, 110.0, 0.0, 0.03, 0.018, 0.2) == pytest.approx(10.0, abs=1e-12)
    assert pm.bs_put(100.0, 90.0, 0.0, 0.03, 0.018, 0.2) == pytest.approx(0.0, abs=1e-12)
    assert pm.bs_put(350.0, 400.0, -0.01, 0.03, 0.018, 0.2) == pytest.approx(50.0, abs=1e-12)
    assert pm.bs_put(420.0, 400.0, -1 / 365, 0.05, 0.018, 0.9) == pytest.approx(0.0, abs=1e-12)


def test_expiry_sessions_on_known_calendars():
    # H040 A5 (l.93-95) and SPEC l.44-45: the third Friday, or the session before it when that Friday is not a session.
    #   2014: twelve expiries, April's on Thursday 04-17 (Good Friday 04-18);
    #   Juneteenth 2026-06-19 is a third Friday: the expiry is 06-18; Good Friday 2022-04-15: 04-14, even in a list
    #   of sessions that stops on 04-14;
    #   a list of sessions that stops on Thursday 2024-02-15 has no February expiry: the Friday 02-16 is a session
    #   (an ordinary Friday does not stop being the expiry because the data ends the day before);
    #   1993-2026 against the weekday count written here.
    pm = putmodel()
    got = pm.expiry_sessions(cal.sessions("2014-01-01", "2014-12-31"))
    assert [x.strftime("%Y-%m-%d") for x in pd.DatetimeIndex(got)] == [
        "2014-01-17", "2014-02-21", "2014-03-21", "2014-04-17", "2014-05-16", "2014-06-20",
        "2014-07-18", "2014-08-15", "2014-09-19", "2014-10-17", "2014-11-21", "2014-12-19"]
    assert list(pd.DatetimeIndex(pm.expiry_sessions(cal.sessions("2026-06-01", "2026-06-30")))) == [d("2026-06-18")]
    assert list(pd.DatetimeIndex(pm.expiry_sessions(cal.sessions("2022-04-01", "2022-04-14")))) == [d("2022-04-14")]
    assert list(pd.DatetimeIndex(pm.expiry_sessions(cal.sessions("2024-02-01", "2024-02-15")))) == []
    long = cal.sessions("1993-01-29", "2026-12-11")
    assert list(pd.DatetimeIndex(pm.expiry_sessions(long))) == expiries_between(long[0], long[-1])


def account(spy: pd.Series, vix: pd.Series, irx: pd.Series, kind: str, *, sell_at_bid: bool = True,
            buy_at_ask: bool = True, previous_rate: bool = True, basis: float = 360.0, settle: bool = True,
            size_from_cash: bool = True) -> pd.Series:
    """The account of SPEC l.46-51 and l.58-71 (H040 A3-A8) as plain code. The keyword switches build the wrong
    readings that the build tests must be able to tell apart (sale at mid, wing at mid, interest on the day's own
    rate, actual/365, no settlement, n = 1 / K at every sale)."""
    last = max(s.index.max() for s in (spy, vix, irx))
    exps = expiries_between(spy.index[0] - pd.Timedelta(days=40), last + pd.Timedelta(days=70))
    start = next(e for e in exps if e >= spy.index[0])
    sess = CAL[(CAL >= start) & (CAL <= last)]
    S = spy.reindex(sess).ffill().to_numpy(float)
    V = vix.reindex(sess).ffill().to_numpy(float)
    R = (irx.reindex(sess).ffill() / 100.0).clip(lower=0.0).to_numpy(float)
    m = SOLD[kind]
    wing = kind == "SPREAD10"
    expset = set(exps)
    cash, n, K, K2, expiry = 1.0, 0.0, np.nan, np.nan, None
    out = []
    for i, t in enumerate(sess):
        if i:
            rate = R[i - 1] if previous_rate else R[i]
            cash *= 1.0 + rate * (t - sess[i - 1]).days / basis
        sig, sig_w = V[i] / 100.0 / VIX_TO_ATM * SKEW[m], V[i] / 100.0 / VIX_TO_ATM * SKEW[0.10]
        if i == 0 or t in expset:
            if i and settle:
                cash -= n * max(K - S[i], 0.0)
                if wing:
                    cash += n * max(K2 - S[i], 0.0)
            expiry = next(e for e in exps if e > t)
            T = (expiry - t).days / 365.0
            K = S[i] * (1.0 - m)
            n = cash / K if (size_from_cash or i == 0) else 1.0 / K
            cash += n * bs_put_mine(S[i], K, T, R[i], DIV, sig) * ((1.0 - HALF[m]) if sell_at_bid else 1.0)
            if wing:
                K2 = S[i] * 0.90
                cash -= n * bs_put_mine(S[i], K2, T, R[i], DIV, sig_w) * ((1.0 + HALF[0.10]) if buy_at_ask else 1.0)
        T = (expiry - t).days / 365.0
        value = cash - n * bs_put_mine(S[i], K, T, R[i], DIV, sig)
        if wing:
            value += n * bs_put_mine(S[i], K2, T, R[i], DIV, sig_w)
        out.append(1.0 if i == 0 else value)
    return pd.Series(out, index=sess)


def calm_inputs() -> tuple[pd.Series, pd.Series, pd.Series]:
    """Sessions 2024-01-16 to 2024-02-21: SPY 400 to the January expiry (01-19), 395 to 02-15, 350 on the February
    expiry (02-16), 352 and 354 after; VIX 23 (so ATM volatility 23 / 100 / 1.15 = 0.20); ^IRX 3.6."""
    sess = cal.sessions("2024-01-16", "2024-02-21")
    spy = pd.Series(395.0, index=sess)
    spy[sess <= d("2024-01-19")] = 400.0
    spy[d("2024-02-16")], spy[d("2024-02-20")], spy[d("2024-02-21")] = 350.0, 352.0, 354.0
    return spy, pd.Series(23.0, index=sess), pd.Series(3.6, index=sess)


@pytest.mark.parametrize("kind", ["ATM", "OTM5", "SPREAD10"])
def test_build_series_worked_by_hand(kind):
    # SPEC l.46-51 and l.58-71 (H040 A3-A9), on calm_inputs. Constants: q 0.018, r 0.036, ATM sigma 0.20 (x 1.18 =
    # 0.236 at 5% below, x 1.39 = 0.278 at 10% below).
    #   2024-01-19, the first expiry on or after SPY's first session (01-16): the series starts here at 1.
    #     It sells n = 1 / K puts at the bid: ATM K = 400, T = 28 / 365 (to 02-16), mid 8.5473, bid x (1 - 0.036);
    #     OTM5 K = 380 at mid x (1 - 0.0695); SPREAD10 also buys n wings at K2 = 360, mid 1.1013, at the ask x 1.143.
    #   2024-01-22: 3 calendar days of interest at 01-19's rate (actual/360: x 1.0003); marked at mid with SPY 395
    #     and 25 days left.
    #   2024-02-15: interest over every gap since 01-19; marked with 1 day left.
    #   2024-02-16, the February expiry: 1 day of interest, then settlement at intrinsic on 350: ATM pays n x 50
    #     (0.125), OTM5 n x 30, SPREAD10 pays n x 50 and receives n x 10 from the wing; then n = cash / K new puts
    #     at K = 350 (332.5 for OTM5; wing 315), 28 days to 03-15, sold at the bid (wing at the ask), and the value is
    #     marked at mid with the new options.
    #   2024-02-20: 4 calendar days of interest (Presidents' Day); SPY 352; 24 days left.
    spy, vix, irx = calm_inputs()
    q, r = 0.018, 0.036
    m = SOLD[kind]
    sig, sig_w = 0.20 * SKEW[m], 0.20 * 1.39
    wing = kind == "SPREAD10"

    def book(S, K, K2, T):              # the account's liability per sold put, at mid
        return bs_put_mine(S, K, T, r, q, sig) - (bs_put_mine(S, K2, T, r, q, sig_w) if wing else 0.0)

    def proceeds(S, K, K2, T):          # cash in per sold put: the put at the bid, less the wing at the ask
        out = bs_put_mine(S, K, T, r, q, sig) * (1.0 - HALF[m])
        return out - (bs_put_mine(S, K2, T, r, q, sig_w) * (1.0 + HALF[0.10]) if wing else 0.0)

    K, K2 = 400.0 * (1 - m), 360.0
    n = 1.0 / K
    cash = 1.0 + n * proceeds(400.0, K, K2, 28 / 365)
    want = {d("2024-01-19"): 1.0}
    want[d("2024-01-22")] = cash * (1 + r * 3 / 360) - n * book(395.0, K, K2, 25 / 365)
    gaps = np.diff(cal.sessions("2024-01-19", "2024-02-15").values).astype("timedelta64[D]").astype(int)
    cash = cash * math.prod(1 + r * g / 360 for g in gaps)
    want[d("2024-02-15")] = cash - n * book(395.0, K, K2, 1 / 365)
    cash = cash * (1 + r / 360) - n * max(K - 350.0, 0.0) + (n * max(K2 - 350.0, 0.0) if wing else 0.0)
    K, K2 = 350.0 * (1 - m), 315.0
    n = cash / K
    cash += n * proceeds(350.0, K, K2, 28 / 365)
    want[d("2024-02-16")] = cash - n * book(350.0, K, K2, 28 / 365)
    want[d("2024-02-20")] = cash * (1 + r * 4 / 360) - n * book(352.0, K, K2, 24 / 365)
    oracle = account(spy, vix, irx, kind)
    got = putmodel().build_series(spy, vix, irx, kind)
    assert isinstance(got, pd.Series)
    assert pd.DatetimeIndex(got.index).equals(cal.sessions("2024-01-19", "2024-02-21")), list(got.index[:3])
    for day, v in want.items():
        assert oracle[day] == pytest.approx(v, rel=0, abs=1e-12), ("the plain code against the hand steps", day)
        assert got[day] == pytest.approx(v, rel=0, abs=1e-10), (kind, str(day.date()), float(got[day]), v)
    same(got.to_numpy(float), oracle.to_numpy(float), f"build_series {kind}: every session", oracle.index, atol=1e-10)


def rough_inputs() -> tuple[pd.Series, pd.Series, pd.Series]:
    """Sessions 2024-01-16 to 2024-04-05, three expiries (01-19, 02-16, 03-15). SPY: 400 to 01-19, a straight line to
    350 on 02-16 (the ATM put and the 10% wing both expire in the money), to 380 on 03-15 (out of the money), 375 at
    the end; its close of 02-07 is missing. VIX: 23, 30 from 02-09, 20 from 03-08; the row of 01-25 is absent. ^IRX:
    3.6, 5.4 from 02-01, missing on 02-13, -0.05 on 02-14 (floored at 0), 5.4 again from 02-15, 4.5 from 03-01."""
    sess = cal.sessions("2024-01-16", "2024-04-05")
    pos = np.arange(len(sess), dtype=float)
    anchors = {d("2024-01-16"): 400.0, d("2024-01-19"): 400.0, d("2024-02-16"): 350.0, d("2024-03-15"): 380.0,
               d("2024-04-05"): 375.0}
    spy = pd.Series(np.interp(pos, [at(sess, k) for k in anchors], list(anchors.values())), index=sess)
    spy[d("2024-02-07")] = np.nan
    vix = pd.Series(23.0, index=sess)
    vix[sess >= d("2024-02-09")] = 30.0
    vix[sess >= d("2024-03-08")] = 20.0
    vix = vix.drop(d("2024-01-25"))
    irx = pd.Series(3.6, index=sess)
    irx[sess >= d("2024-02-01")] = 5.4
    irx[d("2024-02-13")], irx[d("2024-02-14")] = np.nan, -0.05
    irx[sess >= d("2024-03-01")] = 4.5
    return spy, vix, irx


@pytest.mark.parametrize("kind", ["ATM", "OTM5", "SPREAD10"])
def test_build_series_follows_the_spec_account_on_a_rough_history(kind):
    # SPEC l.46-51 and l.58-71 (H040 A3-A8): inputs reindexed to the sessions, SPY and VIX filled forward (A8), the rate
    # = ^IRX / 100 filled forward and floored at 0; the account as written in `account`. Each step the test pins is
    # one the build could get wrong in a way that shows: the plain code with the sale at mid, the wing at mid, interest
    # on the day's own rate, actual/365, no settlement, or n = 1 / K at the second sale differs from the right one.
    spy, vix, irx = rough_inputs()
    want = account(spy, vix, irx, kind)
    assert want.index[0] == d("2024-01-19") and want.index[-1] == d("2024-04-05") and want.iloc[0] == 1.0
    wrong = {"sale at mid": {"sell_at_bid": False}, "interest on the day's own rate": {"previous_rate": False},
             "actual/365": {"basis": 365.0}, "no settlement": {"settle": False}, "n = 1 / K": {"size_from_cash": False}}
    if kind == "SPREAD10":
        wrong["wing at mid"] = {"buy_at_ask": False}
    for label, kw in wrong.items():
        assert (account(spy, vix, irx, kind, **kw) - want).abs().max() > 1e-6, label
    got = putmodel().build_series(spy, vix, irx, kind)
    assert pd.DatetimeIndex(got.index).equals(want.index), (list(got.index[:2]), list(got.index[-2:]))
    same(got.to_numpy(float), want.to_numpy(float), f"build_series {kind}", want.index, atol=1e-10)


@pytest.mark.parametrize("kind", ["ATM", "SPREAD10"])
def test_build_series_is_causal(kind):
    # SPEC l.46-51 ("the daily value of the $1 account"), H040 A9 (l.104-106: a decision made after a close may use the
    # series' close): the value on a session may use inputs up to that session only. (1) Changing every input after
    # session t leaves the values up to t unchanged. (2) Inputs that stop at t give the same values up to t, also on
    # the Thursday before an ordinary expiry Friday (2024-02-15) and on the expiry itself.
    spy, vix, irx = rough_inputs()
    pm = putmodel()
    full = pm.build_series(spy, vix, irx, kind)
    g = rng(31)
    for t in [d("2024-01-31"), d("2024-02-15"), d("2024-02-16"), d("2024-03-14"), d("2024-03-15")]:
        s2, v2, i2 = spy.copy(), vix.copy(), irx.copy()
        s2[s2.index > t] *= g.uniform(0.8, 1.2, int((s2.index > t).sum()))
        v2[v2.index > t] *= g.uniform(0.5, 2.0, int((v2.index > t).sum()))
        i2[i2.index > t] += g.uniform(-2.0, 2.0, int((i2.index > t).sum()))
        changed = pm.build_series(s2, v2, i2, kind)
        keep = full.index[full.index <= t]
        same(changed.reindex(keep).to_numpy(float), full.reindex(keep).to_numpy(float),
             f"{kind}: values up to {t.date()} after a change to later inputs", keep, atol=1e-12)
        cut = pm.build_series(spy[spy.index <= t], vix[vix.index <= t], irx[irx.index <= t], kind)
        assert pd.DatetimeIndex(cut.index).equals(keep), (str(t.date()), list(cut.index[-2:]))
        same(cut.to_numpy(float), full.reindex(keep).to_numpy(float), f"{kind}: inputs stopping at {t.date()}", keep,
             atol=1e-12)


# =================================================================================== look-ahead, every class
@pytest.mark.parametrize("which", ["H038", "H039", "H040", "H041"])
def test_every_class_passes_the_lab_look_ahead_test(which):
    # SPEC l.11-13 and the cards' strict timing (H038 l.82, H039 l.79, H040 l.117-118, H041 l.87-89): the lab's own
    # test (qlab/backtest/leak.py, scramble and blank at its random dates) on synthetic panels, baseline settings.
    if which == "H038":
        p, rule = h038_random(11, n=900), make("profit_loss_exits", **H038)
    elif which == "H039":
        p, rule = h039_random(12), make("treasury_carry_slope", **H039)
    elif which == "H040":
        p, rule = h040_random(13, start="2011-01-03", end="2016-12-30"), make("trend_guarded_put_write", **H040)
    else:
        p, rule = stack_panel(14), make("fixed_risk_stack", components=H041_COMPONENTS)
    res = leak.check(rule, p)
    assert res["ok"], res["failures"]
    assert res["strict"]
