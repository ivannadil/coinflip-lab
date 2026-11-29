"""Slate 3 (drafts T01 to T08): tests written from the drafts alone, by an independent tester.

Written from research/drafts/slate-3/T01 to T08 (T09 is AWAITING_DATA and has no class), the slate's
README.md with the lead's addendum of 2026-11-29, research/CONVENTIONS.md (the daily engine), the base
classes and engine (qlab/strategies/base.py, qlab/backtest/, qlab/data/panel.py, qlab/cal.py) and the
existing tests (tests/test_slate2_spec.py is the model). The classes under test (qlab/strategies/slate3.py),
the builder's own tests and the slate's RECONCILIATION.md were not read, so a mistake on either side shows up
here as a disagreement. Every test names the draft lines it checks: "T04 l.72-73" means lines 72 to 73 of
T04-tax-date-settlement-window.md as written on 2026-11-29.

Each draft is pinned from several sides:
  - hand-built panels whose holdings are worked out in the comments;
  - the draft's rule written again as plain code (an "oracle"), compared with the class on random synthetic
    panels, with missing values where the draft says what they do;
  - every pre-declared neighbour's settings;
  - calendar edge cases: paydays and tax dates on weekends and holidays, the settlement-cycle changes, the
    VIX settlements of 2019-03-19 and 2024-06-18, the new moons k = 0 and k = 259, early closes;
  - the stated property of each custom coin-flip twin;
  - the look-ahead test (qlab/backtest/leak.py), at chosen sessions and at the lab's own random dates; for
    T08 also a copy of the model fitted on the whole sample, which that test must catch (README l.67-68).

Synthetic prices only: no test reads a price file. The twins of the calendar rules read the lab's calendar
files (data/reference/fomc_dates.csv and macro_release_dates.csv), which hold dates and no prices.

night[s] runs from the close of s-1 to the open of s; day[s] from the open of s to its close.
"""
from __future__ import annotations

import functools
import importlib
import importlib.util
import math
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from qlab import cal, config
from qlab.backtest import leak as daily_leak
from qlab.data.panel import Panel
from qlab.strategies import incubator
from qlab.strategies.base import Strategy

from .synth import panel_from_prices

if importlib.util.find_spec("qlab.strategies.slate3") is not None:      # registers the classes if the
    importlib.import_module("qlab.strategies.slate3")                    # incubator does not import them

REFERENCE = Path(config.REFERENCE)       # the lab's calendar files (dates only), as at import
CAL = cal.sessions("1990-01-02", "2027-06-30")
CALSET = set(CAL)


# ================================================================================ helpers
def rng(seed: int) -> np.random.Generator:
    return np.random.default_rng(seed)


def d(text) -> pd.Timestamp:
    return pd.Timestamp(text)


def daily(name: str, **params):
    """A daily rule, built the way the runner builds it (qlab.research.runner.make_strategy)."""
    return incubator.make(name, params)


def sessions_from(start, n: int) -> pd.DatetimeIndex:
    """The first n exchange sessions on or after `start`."""
    i = CAL.searchsorted(pd.Timestamp(start), side="left")
    out = CAL[i:i + n]
    assert len(out) == n
    return out


def flat(start, end, symbols=("SPY",)) -> Panel:
    """Flat prices on the exchange calendar, for rules that read only the calendar."""
    sess = cal.sessions(start, end)
    prices = {s: np.full(len(sess), 100.0) for s in symbols}
    return panel_from_prices(sess, prices, prices)


def ones_on(panel: Panel, dates) -> pd.Series:
    """1 on the listed sessions and 0 on the others; every listed date must be a session of the panel."""
    idx = pd.DatetimeIndex([pd.Timestamp(x) for x in dates])
    missing = idx.difference(panel.sessions)
    assert len(missing) == 0, f"not sessions of the panel: {list(missing.strftime('%Y-%m-%d'))}"
    out = pd.Series(0.0, index=panel.sessions)
    out.loc[idx] = 1.0
    return out


def col(w: pd.DataFrame, sym: str) -> pd.Series:
    """A symbol's weights; a symbol the frame does not list holds nothing."""
    return w[sym] if sym in w.columns else pd.Series(0.0, index=w.index)


def held(w: pd.DataFrame, sym: str) -> list[str]:
    """Dates of the sessions whose weight in `sym` is not zero."""
    c = col(w, sym).to_numpy(dtype=float)
    return [str(x.date()) for x, v in zip(w.index, c) if v != 0.0]


def _diffs(got: pd.Series, want: pd.Series) -> list:
    g, w = got.to_numpy(dtype=float), want.to_numpy(dtype=float)
    bad = ~np.isclose(g, w, rtol=0.0, atol=1e-12)          # a NaN equals nothing
    return [(str(x.date()), float(a), float(b)) for x, a, b in zip(want.index[bad], g[bad], w[bad])][:8]


def check_frames(out, panel: Panel, label: str = "") -> None:
    """Both frames are indexed by the panel's sessions, list the same columns, and hold 0 to 1 in total."""
    wn, wd = out
    assert wn.index.equals(panel.sessions) and wd.index.equals(panel.sessions), f"{label}: index"
    assert list(wn.columns) == list(wd.columns), f"{label}: night and day columns differ"
    for w in (wn, wd):
        v = w.to_numpy(dtype=float)
        assert np.isfinite(v).all(), f"{label}: weights that are not numbers"
        assert (v >= -1e-12).all() and (v.sum(axis=1) <= 1.0 + 1e-9).all(), f"{label}: weights outside 0..1"


def check_daily(out, panel: Panel, sym: str, nights, days, label: str = "", others_zero: bool = True) -> None:
    """The rule's (night, day) weights in `sym` are 1 exactly on the listed sessions and 0 elsewhere; every
    other column holds nothing."""
    wn, wd = out
    check_frames(out, panel, label)
    want_n = nights if isinstance(nights, pd.Series) else ones_on(panel, nights)
    want_d = days if isinstance(days, pd.Series) else ones_on(panel, days)
    bad_n, bad_d = _diffs(col(wn, sym), want_n), _diffs(col(wd, sym), want_d)
    assert not bad_n and not bad_d, f"{label}: nights differ (date, got, want) {bad_n}; days differ {bad_d}"
    if others_zero:
        for w in (wn, wd):
            rest = [c for c in w.columns if c != sym]
            assert not w[rest].to_numpy(dtype=float).any(), f"{label}: weight in {rest}"


def before(day) -> pd.Timestamp:
    """The last session strictly before the calendar date `day`."""
    return CAL[CAL.searchsorted(pd.Timestamp(day), side="left") - 1]


def after(day) -> pd.Timestamp:
    """The first session strictly after the calendar date `day`."""
    return CAL[CAL.searchsorted(pd.Timestamp(day), side="right")]


def on_or_after(day) -> pd.Timestamp:
    return CAL[CAL.searchsorted(pd.Timestamp(day), side="left")]


def step(s, k: int) -> pd.Timestamp:
    """The session k sessions after s (before it for negative k), on the exchange calendar."""
    return CAL[CAL.get_loc(pd.Timestamp(s)) + k]


def month_sessions(month: pd.Period) -> list[pd.Timestamp]:
    return list(CAL[(CAL >= month.start_time) & (CAL <= month.end_time)])


# ---------------------------------------------------------------------- the lab's calendars
def fomc_days() -> set:
    """T03 l.79-80, T04 l.90-91, T05 l.80-81: scheduled FOMC announcement sessions (`scheduled` 1)."""
    df = pd.read_csv(REFERENCE / "fomc_dates.csv", parse_dates=["date"])
    return set(pd.DatetimeIndex(df.loc[df["scheduled"] != 0, "date"]).normalize())


def release_days() -> set:
    """CPI and Employment Situation release dates whose `scheduled` is not 0 (an empty value is kept)."""
    df = pd.read_csv(REFERENCE / "macro_release_dates.csv", parse_dates=["date"])
    keep = df["report"].isin(["CPI", "EMPSIT"]) & (df["scheduled"].fillna(1) != 0)
    return set(pd.DatetimeIndex(df.loc[keep, "date"]).normalize())


@functools.lru_cache(maxsize=1)
def event_sessions() -> tuple[frozenset, frozenset]:
    """(event sessions, optional ones). An event on a day the exchange is shut (payrolls on Good Friday) is not a
    session; whether a class then also avoids the next session is not settled by the drafts, so that session is
    accepted both in and out of a twin pool."""
    ev = fomc_days() | release_days()
    optional = {after(x) for x in ev if x not in CALSET and x <= CAL[-1]}
    real = frozenset(x for x in ev if x in CALSET)
    return real, frozenset(optional - real)


def opex_set(start, end) -> set:
    return set(cal.opex_days(pd.Timestamp(start) - pd.Timedelta(days=40), pd.Timestamp(end) + pd.Timedelta(days=40)))


# ---------------------------------------------------------------------- daily look-ahead
def daily_lookahead(strategy, panel: Panel, positions=None, seed: int = 11) -> list[str]:
    """The lab's daily look-ahead rule (qlab/backtest/leak.py) tried at every listed session, not only at a dozen
    random ones: corrupting (scrambling, then blanking) everything from session `pos` on must not change any
    weight up to and including `pos`; and for a strict rule, also corrupting the closing data of pos-1 must not
    change night[pos]."""
    gen = rng(seed)
    wn0, wd0 = strategy.weights(panel)
    strict = not getattr(strategy, "near_close_proxy", False)
    problems: list[str] = []
    for pos in (range(1, len(panel.sessions)) if positions is None else positions):
        when = panel.sessions[pos].date()
        for blank in (False, True):
            how = "blank" if blank else "scramble"
            p1 = daily_leak._scramble(panel, pos, strict_night=False, rng=gen, blank=blank)
            wn1, wd1 = strategy.weights(p1)
            if not (daily_leak._same(wn0.iloc[:pos + 1], wn1.iloc[:pos + 1])
                    and daily_leak._same(wd0.iloc[:pos + 1], wd1.iloc[:pos + 1])):
                problems.append(f"weights up to {when} change when data from {when} on is corrupted ({how})")
            if strict:
                p2 = daily_leak._scramble(panel, pos, strict_night=True, rng=gen, blank=blank)
                wn2, _ = strategy.weights(p2)
                if not daily_leak._same(wn0.iloc[pos:pos + 1], wn2.iloc[pos:pos + 1]):
                    problems.append(f"night weight of {when} uses the close before it ({how})")
        if len(problems) >= 6:
            break
    return problems


def near(panel: Panel, idx, width: int = 1) -> list[int]:
    """The session positions within `width` of the listed ones, inside the panel (position 0 excluded)."""
    out = set()
    for i in idx:
        for k in range(-width, width + 1):
            if 1 <= i + k < len(panel.sessions):
                out.add(int(i + k))
    return sorted(out)


# ---------------------------------------------------------------------- daily trades
def segments(wn: pd.DataFrame, wd: pd.DataFrame, sym: str) -> np.ndarray:
    """night[s0], day[s0], night[s1], day[s1], ... in time order."""
    out = np.empty(2 * len(wn))
    out[0::2] = col(wn, sym).to_numpy(dtype=float)
    out[1::2] = col(wd, sym).to_numpy(dtype=float)
    return out


def runs(seq: np.ndarray) -> list[tuple[int, int]]:
    """(first segment, number of segments) of each run of non-zero segments: CONVENTIONS.md, Trades."""
    out, i, n = [], 0, len(seq)
    while i < n:
        if seq[i] != 0:
            j = i
            while j < n and seq[j] != 0:
                j += 1
            out.append((i, j - i))
            i = j
        else:
            i += 1
    return out


def touched(panel: Panel, run) -> list[pd.Timestamp]:
    """The sessions whose night or day segment a run holds."""
    a, n = run
    return list(panel.sessions[a // 2:(a + n - 1) // 2 + 1])


def enough_coverage(seen: set, pool: set, draws_per_twin: int, n_twins: int) -> bool:
    """Every pool member drawn when missing one is all but impossible (below one chance in a million); otherwise
    at least 90% of them. Never anything outside the pool."""
    if not seen <= pool:
        return False
    p = min(1.0, draws_per_twin / max(len(pool), 1))
    if len(pool) * (1.0 - p) ** n_twins < 1e-6:
        return seen == pool
    return len(seen) >= math.ceil(0.9 * len(pool))


def has_matching(trades: list, picks: list, allowed: dict) -> bool:
    """True when each trade can be given its own pick from allowed[trade] and every pick is used (Kuhn's
    augmenting paths): the twin's draws are one per trade, each from that trade's pool."""
    if len(trades) != len(picks):
        return False
    pickset = set(picks)
    owner: dict = {}

    def assign(t, seen) -> bool:
        for u in allowed[t]:
            if u in pickset and u not in seen:
                seen.add(u)
                if u not in owner or assign(owner[u], seen):
                    owner[u] = t
                    return True
        return False

    return all(assign(t, set()) for t in trades)


def monthly_holdings(panel: Panel, decisions: dict, columns: list) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The H022 schedule (T07 l.71-72, T08 l.84-86): a decision taken at the close of month M's last session (a
    weight vector, keyed by that session's position) is held from day[first session of M+1] through
    night[first session of M+2]. So day[t] holds the decision of the last month-end strictly before t, and
    night[t] holds whatever day[t-1] held."""
    sess = panel.sessions
    T = len(sess)
    me = np.flatnonzero(cal.month_positions(sess)["from_end"].to_numpy() == 1)
    wd = np.zeros((T, len(columns)))
    for t in range(T):
        prev = me[me < t]
        if len(prev) and int(prev[-1]) in decisions:
            wd[t] = decisions[int(prev[-1])]
    wn = np.zeros_like(wd)
    wn[1:] = wd[:-1]
    return pd.DataFrame(wn, index=sess, columns=columns), pd.DataFrame(wd, index=sess, columns=columns)


def check_weights(out, want, columns, label: str = "") -> None:
    """Weights equal the wanted frames in every listed column (columns the class does not list hold 0)."""
    for got, exp, part in ((out[0], want[0], "night"), (out[1], want[1], "day")):
        assert got.index.equals(exp.index), label
        g = got.reindex(columns=columns, fill_value=0.0).to_numpy(dtype=float)
        bad = ~np.isclose(g, exp.reindex(columns=columns).to_numpy(float), rtol=0.0, atol=1e-12)
        if bad.any():
            i, j = np.argwhere(bad)[0]
            raise AssertionError(f"{label}: {part} weight of {columns[j]} on {exp.index[i].date()} is {g[i, j]}, "
                                 f"want {exp.iloc[i, j]} (first of {int(bad.sum())} differences)")


# =================================================================================== T01
# risk_control_relevering: SPY's day segment on sessions when a model risk-control fund must re-lever.
T01 = {"symbol": "SPY", "target_vol": 0.10, "cap": 1.25, "windows": [20, 40], "lag": 1, "threshold": 0.05}  # l.9-15
T01_TEN = {**T01, "threshold": 0.10}                                                       # T01 l.21-23
T01_LAG2 = {**T01, "lag": 2}                                                               # T01 l.24-26
B = 0.01           # background daily log return (sign alternating): sigma = sqrt(252) x 0.01 = 0.1587, E = 0.630
A = 0.05           # one large day


def t01_model(panel: Panel, symbol="SPY", target_vol=0.10, cap=1.25, windows=(20, 40), lag=1, **_):
    """T01 l.69-77 as plain code: (sigma, E, F) per session, NaN where undefined.
    l[t] = ln(1 + r[t]) with r the close-to-close return on adjusted closes; sigma_n(t) = sqrt(252/n x sum of
    l[t-k]^2 for k = lag .. lag+n-1), no demeaning, undefined when any of those returns is missing or before the
    panel; sigma = the larger of the windows; E = min(cap, target / sigma); F(t) = E(t) - E(t-1)."""
    c = panel.fields["c"][symbol].to_numpy(dtype=float)
    T = len(c)
    l = np.full(T, np.nan)
    with np.errstate(invalid="ignore", divide="ignore"):
        l[1:] = np.log1p(c[1:] / c[:-1] - 1.0)
    sigma = np.full(T, np.nan)
    for t in range(T):
        best = None
        for n in windows:
            lo, hi = t - lag - n + 1, t - lag + 1
            if lo < 0:
                best = None
                break
            w = l[lo:hi]
            if np.isnan(w).any():
                best = None
                break
            v = math.sqrt(252.0 / n * float(np.sum(w * w)))
            best = v if best is None else max(best, v)
        if best is not None:
            sigma[t] = best
    E = np.full(T, np.nan)
    for t in range(T):
        if not np.isnan(sigma[t]):
            E[t] = cap if sigma[t] == 0 else min(cap, target_vol / sigma[t])
    F = np.full(T, np.nan)
    F[1:] = E[1:] - E[:-1]
    return sigma, E, F


def t01_trades(panel: Panel, params: dict) -> np.ndarray:
    """T01 l.79: the sessions with F(t) >= threshold."""
    _, _, F = t01_model(panel, **params)
    return np.flatnonzero(np.nan_to_num(F, nan=-np.inf) >= params["threshold"])


def t01_panel(logret, start="2019-01-02", missing_close=()) -> Panel:
    """SPY whose log returns ln(c[t] / c[t-1]) are logret[t] (logret[0] is unused); each open is the previous
    close. `missing_close` lists session positions whose close is missing."""
    logret = np.asarray(logret, dtype=float)
    sess = sessions_from(start, len(logret))
    c = 100.0 * np.exp(np.r_[0.0, np.cumsum(logret[1:])])
    o = np.r_[c[0], c[:-1]]
    p = panel_from_prices(sess, {"SPY": o}, {"SPY": c})
    for i in missing_close:
        for f in ("c", "raw_c"):
            p.fields[f].iloc[i, p.fields[f].columns.get_loc("SPY")] = np.nan
    return p


def background(n: int, b: float = B) -> np.ndarray:
    return np.where(np.arange(n) % 2 == 0, b, -b)


def t01_days(panel: Panel, idx) -> list:
    return [panel.sessions[i] for i in idx]


def test_t01_a_large_day_triggers_a_purchase_as_it_leaves_each_window():
    # T01 l.72-77. Background log returns +-0.01: sigma_20 = sigma_40 = sqrt(252) x 0.01 = 0.1587, E = 0.6299.
    # One day of +0.05 at position m. With lag 1 it is in sigma_20(t) for t = m+1 .. m+20 and in sigma_40(t) for
    # t = m+1 .. m+40:
    #   t = m+1 .. m+20:  sigma = sigma_20 = sqrt(12.6 x (19 x 0.0001 + 0.0025)) = 0.2355, E = 0.4247
    #   t = m+21 .. m+40: sigma = sigma_40 = sqrt(6.3 x (39 x 0.0001 + 0.0025)) = 0.2008, E = 0.4980
    #   t >= m+41:        E = 0.6299 again
    # so F(m+1) = -0.205, F(m+21) = +0.0733, F(m+41) = +0.1319 and every other F is about 0.
    # T01 l.79: "if F(t) >= threshold (0.05), weight 1 on day[t]"; l.80: "Every night segment is 0".
    # Neighbour threshold 0.10 (l.21-23): only m+41. Neighbour lag 2 (l.24-26; l.72, k runs from `lag`): the same
    # days one session later.
    n, m = 140, 50
    l = background(n)
    l[m] = A
    p = t01_panel(l)
    sigma, E, F = t01_model(p)
    assert F[m + 1] == pytest.approx(-0.2052, abs=5e-4)
    assert F[m + 21] == pytest.approx(0.0733, abs=5e-4) and F[m + 41] == pytest.approx(0.1319, abs=5e-4)
    for params, idx in ((T01, [m + 21, m + 41]), (T01_TEN, [m + 41]), (T01_LAG2, [m + 22, m + 42])):
        assert list(t01_trades(p, params)) == idx                       # the plain code agrees with the comment
        check_daily(daily("risk_control_relevering", **params).weights(p), p, "SPY", [], t01_days(p, idx),
                    f"T01 {params}")


def test_t01_the_cap_limits_how_much_the_model_can_buy():
    # T01 l.75: "E(t) = min(cap, target_vol / sigma(t))". Calm background with sigma 0.05 (E would be 2.0; the cap
    # makes it 1.25), and one large day sized so that sigma_40 = 0.082 (E = 1.2195) while it is in the 40-session
    # window; sigma_20 = 0.1046 (E = 0.9557) while it is in the 20-session window.
    #   leaving the 20-session window (m+21): E 0.9557 -> 1.2195, F = 0.264: a trade;
    #   leaving the 40-session window (m+41): E 1.2195 -> 1.25 (the cap), F = 0.0305: no trade (without the cap
    #   F would be 0.78).
    # With cap 3.0 (the class must read the setting) the second exit trades too.
    b = 0.05 / math.sqrt(252.0)
    a = math.sqrt(0.082 ** 2 * 40.0 / 252.0 - 39.0 * b * b)
    n, m = 140, 50
    l = background(n, b)
    l[m] = a
    p = t01_panel(l)
    _, E, F = t01_model(p)
    assert E[m] == pytest.approx(1.25) and E[m + 30] == pytest.approx(1.2195, abs=1e-3)
    assert F[m + 21] == pytest.approx(0.264, abs=2e-3) and F[m + 41] == pytest.approx(0.0305, abs=1e-3)
    rule = daily("risk_control_relevering", **T01)
    check_daily(rule.weights(p), p, "SPY", [], t01_days(p, [m + 21]), "T01 capped")
    assert list(t01_trades(p, {**T01, "cap": 3.0})) == [m + 21, m + 41]
    check_daily(daily("risk_control_relevering", **{**T01, "cap": 3.0}).weights(p), p, "SPY", [],
                t01_days(p, [m + 21, m + 41]), "T01 cap 3.0")


def test_t01_volatility_is_not_demeaned():
    # T01 l.72-73: "sqrt((252 / n) x sum ... of l[t - k]^2) ... No demeaning." With a constant drift of +0.01 a day
    # instead of the alternating background every squared return is unchanged, so F(m+21) = 0.0733 and F(m+41) =
    # 0.1319 as in the first test. Demeaned, the drift would vanish (sigma 0, E at the cap, before the large day)
    # and F(m+21) would be about 0.28. The 10% neighbour separates the readings: it trades only at m+41.
    n, m = 140, 50
    l = np.full(n, B)
    l[m] = A
    p = t01_panel(l)
    assert list(t01_trades(p, T01_TEN)) == [m + 41] and list(t01_trades(p, T01)) == [m + 21, m + 41]
    check_daily(daily("risk_control_relevering", **T01_TEN).weights(p), p, "SPY", [], t01_days(p, [m + 41]),
                "T01 drift, threshold 0.10")
    check_daily(daily("risk_control_relevering", **T01).weights(p), p, "SPY", [], t01_days(p, [m + 21, m + 41]),
                "T01 drift")


def test_t01_signals_on_consecutive_sessions_hold_two_separate_days():
    # Large days at m and m+1. With lag 1:
    #   t = m+21: sigma 0.2927 (both in the 20-session window) -> 0.2355 (one in the 20, both in the 40): F = 0.0831
    #   t = m+22: sigma stays 0.2355 (sigma_40 is now the larger): F = 0
    #   t = m+41: 0.2355 -> 0.2008 (one left in the 40): F = 0.0733; t = m+42: 0.2008 -> 0.1587: F = 0.1319.
    # T01 l.79-82: day[m+41] and day[m+42] are both held; night[m+42] is not ("each is its own trade").
    n, m = 140, 50
    l = background(n)
    l[m] = l[m + 1] = A
    p = t01_panel(l)
    assert list(t01_trades(p, T01)) == [m + 21, m + 41, m + 42]
    out = daily("risk_control_relevering", **T01).weights(p)
    check_daily(out, p, "SPY", [], t01_days(p, [m + 21, m + 41, m + 42]), "T01 consecutive")
    assert [n_ for _, n_ in runs(segments(*out, "SPY"))] == [1, 1, 1]


@pytest.mark.parametrize("params, first", [(T01, 42), (T01_LAG2, 43)])
def test_t01_needs_forty_returns_plus_the_lag_before_the_first_trade(params, first):
    # T01 l.74: "sigma(t) ... Undefined until 40 + lag - 1 returns exist before t"; l.90: "the first possible trade
    # needs 40 returns plus the lag". The panel's first session (position 0) has no return; a large day (+0.08)
    # at position 1 is in every window that can exist at the start. With lag 1, sigma(41) is the first defined
    # (window l[1..40]), and at t = 42 the large day leaves: F(42) = 0.630 - 0.393 = 0.237, the first and only
    # trade. With lag 2 the first defined sigma is at 42 (also l[1..40]) and the trade is at 43. A class that
    # filled its windows from fewer returns would trade earlier (the large day leaves the 20-session window at 22).
    n = 100
    l = background(n)
    l[1] = 0.08
    p = t01_panel(l)
    sigma, _, F = t01_model(p, **params)
    assert np.isnan(sigma[:first - 1]).all() and not np.isnan(sigma[first - 1])
    assert list(t01_trades(p, params)) == [first] and F[first] == pytest.approx(0.2374, abs=1e-3)
    check_daily(daily("risk_control_relevering", **params).weights(p), p, "SPY", [], t01_days(p, [first]),
                f"T01 start {params}")


def test_t01_a_missing_close_blocks_every_trade_whose_windows_touch_it():
    # T01 l.87-88: "a missing return inside a window makes sigma undefined for every session whose window contains
    # it; no trade there." A missing close at position 80 leaves r[80] and r[81] missing, so sigma(t) is undefined
    # for t = 81 .. 121 and F(t) (which needs sigma(t-1) too, l.76) for t = 81 .. 122.
    # Large days at 30, 60 and 85. On clean prices they trade at 51 (the first leaves its 20-session window), 81
    # (the second leaves its 20-session window; at 71, when the first leaves the 40-session window, the second is
    # still in the 20-session one, so sigma does not fall), 106 and 126 (the third). With the missing close, 81
    # and 106 are blocked; 126 is not (sigma(125) and sigma(126) are clear of 80 and 81).
    n = 170
    l = background(n)
    for i in (30, 60, 85):
        l[i] = A
    clean = t01_panel(l)
    assert list(t01_trades(clean, T01)) == [51, 81, 106, 126]
    check_daily(daily("risk_control_relevering", **T01).weights(clean), clean, "SPY", [],
                t01_days(clean, [51, 81, 106, 126]), "T01 three large days")
    p = t01_panel(l, missing_close=[80])
    sigma, _, _ = t01_model(p)
    assert np.isnan(sigma[81:122]).all() and not np.isnan(sigma[80]) and not np.isnan(sigma[122])
    assert list(t01_trades(p, T01)) == [51, 126]
    check_daily(daily("risk_control_relevering", **T01).weights(p), p, "SPY", [], t01_days(p, [51, 126]),
                "T01 missing close")


def test_t01_flat_prices_never_trade():
    # T01 l.75-76: with no movement at all sigma is 0, E is the cap every day and F is 0: no trade, and no
    # weight that is not a number.
    p = flat("2019-01-02", "2019-12-31")
    out = daily("risk_control_relevering", **T01).weights(p)
    check_daily(out, p, "SPY", [], [], "T01 flat")


def t01_random(start="2014-01-02", end="2019-12-31", seed=3, drift=0.0, missing_close=()) -> Panel:
    """Fat-tailed log returns (Student t, 4 degrees of freedom) in volatility regimes of 30 to 90 sessions at
    0.4% to 2.5% a day, so that volatile spells end and the model re-levers often."""
    sess = cal.sessions(start, end)
    g = rng(seed)
    n = len(sess)
    vol = np.empty(n)
    i = 0
    while i < n:
        k = int(g.integers(30, 90))
        vol[i:i + k] = g.uniform(0.004, 0.025)
        i += k
    l = drift + vol * g.standard_t(4, size=n) / math.sqrt(2.0)
    c = 100.0 * np.exp(np.r_[0.0, np.cumsum(l[1:])])
    o = np.r_[c[0], c[:-1]] * np.exp(g.normal(0.0, 0.002, n))
    p = panel_from_prices(sess, {"SPY": o}, {"SPY": c})
    for i in missing_close:
        for f in ("c", "raw_c"):
            p.fields[f].iloc[i, 0] = np.nan
    return p


@pytest.mark.parametrize("params", [T01, T01_TEN, T01_LAG2, {**T01, "windows": [10, 30]}])
@pytest.mark.parametrize("drift, missing", [(0.0, ()), (0.004, (700, 701, 1200))])
def test_t01_matches_the_draft_on_random_prices(params, drift, missing):
    # T01 l.69-82 against the plain code, on six years of fat-tailed prices with volatility regimes; one panel has
    # a strong drift (only a class without demeaning agrees, l.73) and missing closes (l.87-88). The windows
    # setting is read as given (l.72: "for n in `windows`").
    p = t01_random(drift=drift, missing_close=missing)
    idx = t01_trades(p, params)
    assert len(idx) >= (5 if params["threshold"] >= 0.10 else 40), len(idx)
    want = pd.Series(0.0, index=p.sessions)
    want.iloc[idx] = 1.0
    out = daily("risk_control_relevering", **params).weights(p)
    check_daily(out, p, "SPY", [], want, f"T01 random {params} drift {drift}")


def test_t01_neighbours_and_baseline_differ_on_random_prices():
    # The test above has power: the three settings pick different days on the same prices.
    p = t01_random()
    a, b, c = (set(t01_trades(p, x)) for x in (T01, T01_TEN, T01_LAG2))
    assert b < a and a != c


def test_t01_is_strict_and_passes_the_look_ahead_test():
    # T01 l.84-85: "Strict: F(t) uses returns up to the close of t-1 (t-2 with lag 2), known before the opening
    # order of t. No near-close assumption." Tried at every trade session and its neighbours, at a sample of the
    # rest, and at the lab's own random dates.
    p = t01_random(start="2016-01-04", end="2018-12-31", seed=5)
    for params in (T01, T01_LAG2):
        rule = daily("risk_control_relevering", **params)
        assert not getattr(rule, "near_close_proxy", False)
        idx = t01_trades(p, params)
        others = rng(2).choice(np.arange(1, len(p.sessions)), size=30, replace=False)
        assert daily_lookahead(rule, p, positions=sorted(set(near(p, idx)) | set(int(x) for x in others))) == []
        assert daily_leak.check(rule, p)["ok"]


def t01_pools(panel: Panel, params: dict) -> tuple[list, dict, dict]:
    """T01 l.98-101: (trades, allowed sessions per trade, whether the trade used the fallback). The pool of trade t
    (year y): year y's sessions with |F(u)| < 0.01, not trade sessions, with sigma(u) between sigma(t)/1.25 and
    1.25 x sigma(t); if empty, the five sessions of year y with |F(u)| < 0.01 whose sigma is nearest sigma(t)."""
    sigma, _, F = t01_model(panel, **params)
    sess = panel.sessions
    trades = list(t01_trades(panel, params))
    calm = [u for u in range(len(sess)) if not np.isnan(F[u]) and abs(F[u]) < 0.01 and not np.isnan(sigma[u])]
    allowed, fell_back = {}, {}
    for t in trades:
        y = sess[t].year
        same = [u for u in calm if sess[u].year == y and u not in trades]
        band = [u for u in same if sigma[t] / 1.25 <= sigma[u] <= 1.25 * sigma[t]]
        if band:
            allowed[t], fell_back[t] = band, False
        else:
            allowed[t] = sorted(same, key=lambda u: abs(sigma[u] - sigma[t]))[:5]
            fell_back[t] = True
    return trades, allowed, fell_back


def check_t01_twin(rule, panel: Panel, params: dict, n_twins: int):
    """Every twin: no night, 0 or 1 on days, one day per strategy trade in the same year, each from its trade's
    pool (an assignment of draws to trades must exist). Returns how often each session was drawn."""
    trades, allowed, _ = t01_pools(panel, params)
    years = panel.sessions.year
    by_year = Counter(int(years[t]) for t in trades)
    seen = Counter()
    for seed in range(n_twins):
        tn, td = rule.null_weights(panel, rng(seed))
        assert tn.index.equals(panel.sessions) and td.index.equals(panel.sessions)
        assert not tn.to_numpy(dtype=float).any(), f"seed {seed}: the twin holds a night"
        v = col(td, "SPY").to_numpy(dtype=float)
        assert set(np.unique(v)) <= {0.0, 1.0}, f"seed {seed}: day weights {sorted(set(np.unique(v)))}"
        picks = list(np.flatnonzero(v))
        assert Counter(int(years[u]) for u in picks) == by_year, \
            (seed, Counter(int(years[u]) for u in picks), by_year)
        for y in by_year:
            ty = [t for t in trades if years[t] == y]
            py = [u for u in picks if years[u] == y]
            assert has_matching(ty, py, allowed), \
                f"seed {seed}: the {y} draws {[str(panel.sessions[u].date()) for u in py]} do not fit the pools"
        seen.update(picks)
    return trades, allowed, seen


def test_t01_twin_holds_calm_days_of_the_same_year_and_volatility():
    # T01 l.98-101: "For each strategy trade on session t (calendar year y), a twin holds day[u] for a session u
    # drawn without replacement from year y's sessions that have |F(u)| < 0.01, are not strategy trade sessions,
    # and have sigma(u) between sigma(t) / 1.25 and 1.25 x sigma(t)." Checked on three years of random prices:
    # the draws are distinct and one per trade (the year counts match), each fits its trade's pool, and over the
    # twins most of the pools' sessions get drawn.
    p = t01_random(start="2016-01-04", end="2018-12-31", seed=8)
    rule = daily("risk_control_relevering", **T01)
    trades, allowed, seen = check_t01_twin(rule, p, T01, n_twins=150)
    assert len(trades) >= 15
    pool = set().union(*(set(v) for v in allowed.values()))
    assert set(seen) <= pool and len(set(seen)) >= 0.8 * len(pool), (len(set(seen)), len(pool))


def test_t01_neighbours_twins_use_their_own_trades():
    # T01 l.98-101 with each neighbour's own F and trades (l.21-26).
    p = t01_random(start="2016-01-04", end="2018-12-31", seed=8)
    for params in (T01_TEN, T01_LAG2):
        check_t01_twin(daily("risk_control_relevering", **params), p, params, n_twins=40)


def t01_fallback_panel(seed: int) -> tuple[Panel, int, int]:
    """Quiet log returns N(0, 0.004^2) from 2018-09-04 to the trade t2; a large day (+0.06) on the last session of
    2018 (position m); a larger one (+0.10) on t2 = m+41 itself; after t2 a louder background N(0, 0.012^2)."""
    sess = cal.sessions("2018-09-04", "2019-12-31")
    g = rng(seed)
    n = len(sess)
    m = int(np.flatnonzero(sess == d("2018-12-31"))[0])
    t2 = m + 41
    l = g.normal(0.0, 0.004, n)
    l[m] = 0.06
    l[t2] = 0.10
    l[t2 + 1:] = g.normal(0.0, 0.012, n - t2 - 1)
    c = 100.0 * np.exp(np.r_[0.0, np.cumsum(l[1:])])
    return panel_from_prices(sess, {"SPY": np.r_[c[0], c[:-1]]}, {"SPY": c}), m, t2


def test_t01_twin_falls_back_to_the_five_calm_days_nearest_in_volatility():
    # T01 l.100-101: "If that pool is empty, u is drawn from the five sessions of year y with |F(u)| < 0.01 whose
    # sigma is nearest sigma(t)." The panel (t01_fallback_panel): in 2019, January has the large day of 2018-12-31
    # in its 20-session window (sigma about 0.21); m+21 is a trade as it leaves that window; m+22 .. m+40 have
    # sigma about 0.15; t2 = m+41 is a trade at the quiet sigma (about 0.064) as it leaves the 40-session window;
    # from t2+1 the second large day and the louder background keep sigma above 0.19. So no calm 2019 session is
    # within 25% of sigma(t2): its twin draws from the five calm 2019 sessions with the lowest sigma (all above
    # sigma(t2), so "nearest" is the same by difference or by ratio). Each of the five must come up.
    p, m, t2 = t01_fallback_panel(seed=4)
    trades, allowed, fell_back = t01_pools(p, T01)
    sigma, _, _ = t01_model(p)
    assert m + 21 in trades and t2 in trades and fell_back[t2] and not fell_back[m + 21]
    five = allowed[t2]
    assert len(five) == 5 and all(sigma[u] > 1.25 * sigma[t2] for u in five)
    assert len({round(sigma[u], 12) for u in five}) == 5
    rule = daily("risk_control_relevering", **T01)
    _, _, seen = check_t01_twin(rule, p, T01, n_twins=200)
    assert all(seen[u] > 0 for u in five), {str(p.sessions[u].date()): seen[u] for u in five}


# =================================================================================== T02
# foreign_night_after_us_fall: EFA from the close to the next open after SPY's day session fell >= 1 sd.
T02 = {"foreign": "EFA", "us": "SPY", "z_entry": -1.0, "lookback": 60}                     # T02 l.9-13
T02_EEM = {**T02, "foreign": "EEM"}                                                         # T02 l.22-24
T02_TWO = {**T02, "z_entry": -2.0}                                                          # T02 l.25-27
UP, DOWN = 1.0 / 32.0, -1.0 / 64.0     # SPY's background day returns, alternating (exact in binary)
SD = 3.0 / 128.0                       # their standard deviation over any 60 sessions, dividing by 60: exact


def t02_nights(panel: Panel, foreign="EFA", us="SPY", z_entry=-1.0, lookback=60) -> pd.Series:
    """T02 l.69-74 as plain code: d(t) = SPY's adjusted close / adjusted open - 1; s(t) = the standard deviation
    (dividing by the number of values) of d over t-60 .. t-1, all needed; z = d(t) / s(t); z <= z_entry puts 1 on
    the foreign fund's night[t+1]."""
    dd = (panel.fields["c"][us] / panel.fields["o"][us] - 1.0).to_numpy(dtype=float)
    T = len(dd)
    sig = np.zeros(T, dtype=bool)
    for t in range(lookback, T):
        win = dd[t - lookback:t]
        if np.isnan(win).any() or np.isnan(dd[t]):
            continue
        s = float(np.sqrt(np.mean((win - win.mean()) ** 2)))
        if s > 0 and dd[t] / s <= z_entry:
            sig[t] = True
    out = np.zeros(T)
    out[1:] = sig[:-1]
    return pd.Series(out, index=panel.sessions)


def t02_panel(day_returns, start="2018-01-02", missing_open=(), missing_close=()) -> Panel:
    """SPY opens at 64 every session and closes at 64 x (1 + its day return); EFA is flat at 50 and EEM at 30.
    Positions in missing_open / missing_close lose SPY's open / close."""
    dr = np.asarray(day_returns, dtype=float)
    sess = sessions_from(start, len(dr))
    n = len(dr)
    opens = {"SPY": np.full(n, 64.0), "EFA": np.full(n, 50.0), "EEM": np.full(n, 30.0)}
    closes = {"SPY": 64.0 * (1.0 + dr), "EFA": np.full(n, 50.0), "EEM": np.full(n, 30.0)}
    p = panel_from_prices(sess, opens, closes)
    j = p.fields["c"].columns.get_loc("SPY")
    for i in missing_open:
        for f in ("o", "raw_o"):
            p.fields[f].iloc[i, j] = np.nan
    for i in missing_close:
        for f in ("c", "raw_c"):
            p.fields[f].iloc[i, j] = np.nan
    return p


def t02_background(n: int) -> np.ndarray:
    # A DOWN day has z = -(1/64) / (3/128) = -2/3: never a signal on its own.
    return np.where(np.arange(n) % 2 == 0, UP, DOWN)


# (position, SPY's day return at it); every test value is at least 61 sessions after the one before, so each
# window holds only the background and at most the one large value placed for it.
T02_CASES = [
    (70, -1.5 * SD),               # z = -1.5: signal
    (140, -0.5 * SD),              # z = -0.5: none
    (210, -(1 + 1e-9) * SD),       # just past -1: signal
    (280, -(1 - 1e-9) * SD),       # just short of -1: none
    (350, -1.005 * SD),            # z = -1.005 dividing by 60 (signal); by 59 it would be -0.9966 (none)
    (420, 2.0 * SD),               # a rise: none
    (430, 20.0 * SD),              # a large rise, in the window of 490 (490 - 60 = 430)
    (490, -1.5 * SD),              # the window includes the large rise: z about -0.55, none
    (499, 20.0 * SD),              # a large rise just outside the window of 560 (560 - 60 = 500)
    (560, -1.5 * SD),              # window clear of it: signal
    (629, 20.0 * SD),              # a large rise on the session before 630, inside its window
    (630, -1.5 * SD),              # none
    (700, -2.5 * SD),              # signal, also for the two-standard-deviation neighbour
    (770, -(2 + 1e-9) * SD),       # signal for both
]
T02_SIGNALS = [70, 210, 350, 560, 700, 770]
T02_SIGNALS_TWO = [700, 770]


def t02_hand_panel() -> Panel:
    dr = t02_background(840)
    for i, v in T02_CASES:
        dr[i] = v
    return t02_panel(dr)


def test_t02_holds_the_foreign_night_after_each_large_fall():
    # T02 l.69-74: "s(t) = the standard deviation (dividing by the number of values) of d over the 60 sessions t-60
    # to t-1 ... z(t) = d(t) / s(t). If z(t) <= z_entry, weight 1 on the foreign fund's night[t+1] ... Every other
    # segment is 0." The background (+1/32, -1/64 alternating) has s = 3/128 exactly; the cases are in T02_CASES:
    # the window runs t-60 .. t-1 (a large rise at t-60 or t-1 counts, one at t-61 does not), divides by 60 (the
    # -1.005 case), and the class never holds SPY or a day segment.
    p = t02_hand_panel()
    s = p.sessions
    want = [s[i + 1] for i in T02_SIGNALS]
    assert held(t02_nights(p).to_frame("EFA"), "EFA") == [str(x.date()) for x in want]
    check_daily(daily("foreign_night_after_us_fall", **T02).weights(p), p, "EFA", want, [], "T02 baseline")
    # T02 l.25-27: the neighbour that needs two standard deviations
    want2 = [s[i + 1] for i in T02_SIGNALS_TWO]
    assert held(t02_nights(p, z_entry=-2.0).to_frame("EFA"), "EFA") == [str(x.date()) for x in want2]
    check_daily(daily("foreign_night_after_us_fall", **T02_TWO).weights(p), p, "EFA", want2, [], "T02 two sd")
    # T02 l.22-24: the EEM neighbour holds EEM's nights, the same ones
    rule = daily("foreign_night_after_us_fall", **T02_EEM)
    assert set(rule.symbols) == {"EEM", "SPY"}
    check_daily(rule.weights(p), p, "EEM", want, [], "T02 EEM")


@pytest.mark.parametrize("pos, signal", [(59, False), (60, True)])
def test_t02_needs_sixty_earlier_sessions(pos, signal):
    # T02 l.70: "over the 60 sessions t-60 to t-1. Needs all 60." The panel's first session is position 0, so the
    # first possible signal is at 60: a fall of three standard deviations at 59 does not trade, one at 60 does.
    dr = t02_background(120)
    dr[pos] = -3.0 * SD
    p = t02_panel(dr)
    want = [p.sessions[pos + 1]] if signal else []
    assert held(t02_nights(p).to_frame("EFA"), "EFA") == [str(x.date()) for x in want]
    check_daily(daily("foreign_night_after_us_fall", **T02).weights(p), p, "EFA", want, [], f"T02 first at {pos}")


def test_t02_a_missing_open_or_close_of_spy_stops_the_signal():
    # T02 l.81: "Missing values: no signal if d(t) or any value in the window is missing." SPY's open is missing at
    # position 100 and its close at 300, so d is missing there and no signal is possible at 100 .. 160 or 300 ..
    # 360. Falls of 1.5 sd at 100, 130, 161, 300, 330 and 361: only 161 and 361 trade.
    dr = t02_background(420)
    for i in (100, 130, 161, 300, 330, 361):
        dr[i] = -1.5 * SD
    p = t02_panel(dr, missing_open=[100], missing_close=[300])
    want = [p.sessions[162], p.sessions[362]]
    assert held(t02_nights(p).to_frame("EFA"), "EFA") == [str(x.date()) for x in want]
    check_daily(daily("foreign_night_after_us_fall", **T02).weights(p), p, "EFA", want, [], "T02 missing")


def test_t02_an_early_close_is_an_ordinary_signal_day():
    # T02 l.69-74 make no exception for half-day sessions (the NYSE calendar, CONVENTIONS.md). Falls of 1.5 sd on
    # the early closes 2019-07-03, 2019-11-29 and 2019-12-24: EFA is held on the nights into 2019-07-05 (after the
    # holiday), 2019-12-02 and 2019-12-26.
    sess = cal.sessions("2019-01-02", "2019-12-31")
    assert all(cal.is_early_close(x) for x in ("2019-07-03", "2019-11-29", "2019-12-24"))
    dr = t02_background(len(sess))
    for x in ("2019-07-03", "2019-11-29", "2019-12-24"):
        dr[sess.get_loc(d(x))] = -1.5 * SD
    p = t02_panel(dr, start="2019-01-02")
    want = ["2019-07-05", "2019-12-02", "2019-12-26"]
    assert held(t02_nights(p).to_frame("EFA"), "EFA") == want
    check_daily(daily("foreign_night_after_us_fall", **T02).weights(p), p, "EFA", want, [], "T02 early closes")


def t02_random(start="2010-01-04", end="2017-12-29", seed=7, missing=True) -> Panel:
    sess = cal.sessions(start, end)
    g = rng(seed)
    n = len(sess)
    spy_c = 100.0 * np.cumprod(1.0 + g.normal(0.0003, 0.011, n))
    spy_o = spy_c * (1.0 + g.normal(0.0, 0.009, n))
    efa_c = 60.0 * np.cumprod(1.0 + g.normal(0.0002, 0.012, n))
    eem_c = 40.0 * np.cumprod(1.0 + g.normal(0.0002, 0.015, n))
    p = panel_from_prices(sess, {"SPY": spy_o, "EFA": efa_c * (1 + g.normal(0, 0.006, n)),
                                 "EEM": eem_c * (1 + g.normal(0, 0.008, n))},
                          {"SPY": spy_c, "EFA": efa_c, "EEM": eem_c})
    if missing:
        j = p.fields["c"].columns.get_loc("SPY")
        for i in (400, 401, 1300):
            p.fields["o"].iloc[i, j] = np.nan
            p.fields["raw_o"].iloc[i, j] = np.nan
        p.fields["c"].iloc[900, j] = np.nan
        p.fields["raw_c"].iloc[900, j] = np.nan
    return p


@pytest.mark.parametrize("params", [T02, T02_EEM, T02_TWO, {**T02, "lookback": 20}])
def test_t02_matches_the_draft_on_random_prices(params):
    # T02 l.69-81 against the plain code, on eight years of random prices with missing SPY opens and a missing
    # close; the lookback is read as given (l.70 and the `lookback` parameter).
    p = t02_random()
    want = t02_nights(p, **params)
    assert want.sum() >= (30 if params["z_entry"] <= -2 else 150), want.sum()
    check_daily(daily("foreign_night_after_us_fall", **params).weights(p), p, params["foreign"], want, [],
                f"T02 random {params}")


def test_t02_declares_the_near_close_stand_in_and_passes_the_look_ahead_test():
    # T02 l.75-77: "the signal uses SPY's close of t to decide an order in the closing auction of t. The class
    # declares near_close_proxy = True". So night[t+1] may use the close of t (qlab/backtest/leak.py), and nothing
    # later: tried at every signal session and the sessions around it, at a sample of the rest, and at the lab's
    # own random dates.
    p = t02_random(start="2014-01-02", end="2016-12-30", seed=3, missing=False)
    for params in (T02, T02_EEM):
        rule = daily("foreign_night_after_us_fall", **params)
        assert getattr(rule, "near_close_proxy", False) is True
        idx = np.flatnonzero(t02_nights(p, **params).to_numpy())
        others = rng(4).choice(np.arange(1, len(p.sessions)), size=25, replace=False)
        assert daily_lookahead(rule, p, positions=sorted(set(near(p, idx)) | set(int(x) for x in others))) == []
        assert daily_leak.check(rule, p)["ok"]


@pytest.mark.parametrize("params", [T02, T02_EEM, T02_TWO])
def test_t02_twin_flips_a_fair_coin_between_the_foreign_fund_and_spy_on_the_same_nights(params):
    # T02 l.88-89: "For each strategy trade, a twin holds EFA's night with probability one half and SPY's night
    # otherwise, on exactly the same date." Checked: every twin holds exactly one of the two funds, at weight 1, on
    # each of the strategy's nights and nothing else (no day, no other night); over 400 twins each night goes to
    # the foreign fund about half the time, and the coin is flipped for each night on its own.
    p = t02_random(start="2014-01-02", end="2016-12-30", seed=3, missing=False)
    rule = daily("foreign_night_after_us_fall", **params)
    f = params["foreign"]
    nights = np.flatnonzero(t02_nights(p, **params).to_numpy())
    assert len(nights) >= 8
    n_twins = 400
    foreign_count = np.zeros(len(nights))
    per_twin = []
    for seed in range(n_twins):
        tn, td = rule.null_weights(p, rng(seed))
        assert tn.index.equals(p.sessions) and td.index.equals(p.sessions)
        assert not td.to_numpy(dtype=float).any(), f"seed {seed}: the twin holds a day segment"
        a, b = col(tn, f).to_numpy(dtype=float), col(tn, "SPY").to_numpy(dtype=float)
        assert set(np.unique(a)) | set(np.unique(b)) <= {0.0, 1.0}
        assert np.array_equal(np.flatnonzero(a + b), nights), f"seed {seed}: the twin's nights are not the rule's"
        assert (a + b)[nights].max() == 1.0 and (a + b)[nights].min() == 1.0
        rest = [c for c in tn.columns if c not in (f, "SPY")]
        assert not tn[rest].to_numpy(dtype=float).any()
        foreign_count += a[nights]
        per_twin.append(a[nights].sum())
    share = foreign_count / n_twins
    assert np.all(np.abs(share - 0.5) < 0.12), share          # 4.8 standard errors of a fair coin
    sd_sum = np.std(per_twin)
    assert 0.6 * math.sqrt(len(nights)) / 2 < sd_sum < 1.4 * math.sqrt(len(nights)) / 2, sd_sum   # independent flips


# =================================================================================== T03
# mid_month_payday: SPY over the session after the mid-month payday.
T03 = {"symbol": "SPY", "hold_sessions": 1}                                                # T03 l.9-11
T03_TWO = {**T03, "hold_sessions": 2}                                                       # T03 l.17-19


def payday(year: int, month: int) -> tuple[pd.Timestamp, pd.Timestamp]:
    """T03 l.57-59: P = the 15th if it is an NYSE session, otherwise the last session before it; I = the first
    session after P."""
    D = pd.Timestamp(year, month, 15)
    P = D if D in CALSET else before(D)
    return P, after(P)


def t03_held(panel: Panel, hold: int = 1) -> list[pd.Timestamp]:
    """T03 l.63: night and day of I (and, with hold 2, of the session after I), for every month."""
    out = set()
    for m in pd.period_range(panel.sessions[0] - pd.Timedelta(days=40), panel.sessions[-1] + pd.Timedelta(days=40),
                             freq="M"):
        _, I = payday(m.year, m.month)
        for k in range(hold):
            out.add(step(I, k))
    return sorted(x for x in out if x in set(panel.sessions))


I_2019 = ["2019-01-16", "2019-02-19", "2019-03-18", "2019-04-16", "2019-05-16", "2019-06-17", "2019-07-16",
          "2019-08-16", "2019-09-16", "2019-10-16", "2019-11-18", "2019-12-16"]


def test_t03_holds_the_session_after_each_mid_month_payday_in_2019():
    # T03 l.57-63. 2019: the 15th is a session in Jan (Tue), Feb (Fri; I is Tue 02-19 after Presidents' Day),
    # Mar, Apr, May, Jul, Aug, Oct and Nov; it is a Saturday in June (P = Fri 06-14, I = Mon 06-17) and a Sunday
    # in September and December (P = Fri the 13th, I = Mon the 16th). Night and day of I are held (l.63: "weight 1
    # on night[I] and day[I]"); the two-session neighbour also holds the session after I (l.17-19, l.63).
    p = flat("2019-01-02", "2019-12-31")
    assert [str(x.date()) for x in t03_held(p)] == I_2019
    check_daily(daily("mid_month_payday", **T03).weights(p), p, "SPY", I_2019, I_2019, "T03 2019")
    two = sorted(I_2019 + [str(step(x, 1).date()) for x in I_2019])
    assert [str(x.date()) for x in t03_held(p, 2)] == two
    check_daily(daily("mid_month_payday", **T03_TWO).weights(p), p, "SPY", two, two, "T03 2019 two sessions")


@pytest.mark.parametrize("year, month, P, I", [
    (1993, 2, "1993-02-12", "1993-02-16"),     # 15th Monday, Presidents' Day: P Friday 12th, I Tuesday (l.60-61)
    (2016, 2, "2016-02-12", "2016-02-16"),     # the same
    (2018, 1, "2018-01-12", "2018-01-16"),     # 15th Monday, Martin Luther King Day
    (2019, 6, "2019-06-14", "2019-06-17"),     # 15th Saturday: P Friday 14th, I Monday 17th (l.60)
    (2009, 2, "2009-02-13", "2009-02-17"),     # 15th Sunday and Monday 16th Presidents' Day: I Tuesday 17th
    (2012, 1, "2012-01-13", "2012-01-17"),     # 15th Sunday and Monday 16th Martin Luther King Day
    (1995, 4, "1995-04-13", "1995-04-17"),     # 15th Saturday and the 14th Good Friday: P Thursday 13th
    (2017, 4, "2017-04-13", "2017-04-17"),     # the same
    (2022, 4, "2022-04-14", "2022-04-18"),     # 15th Good Friday: P Thursday 14th, I Monday 18th
    (2001, 9, "2001-09-10", "2001-09-17"),     # 15th Saturday, the exchange shut 09-11 to 09-14: P Monday 09-10
])
def test_t03_paydays_on_weekends_and_holidays(year, month, P, I):
    # T03 l.57-59: "P (payday) = the 15th if it is an NYSE session; otherwise the last NYSE session before the 15th
    # ... I (investment session) = the first NYSE session after P." Night[I] runs from P's close (l.64: "Bought
    # in the closing auction of P").
    assert payday(year, month) == (d(P), d(I))
    p = flat(f"{year}-{month:02d}-01", pd.Period(f"{year}-{month:02d}").end_time.normalize())
    check_daily(daily("mid_month_payday", **T03).weights(p), p, "SPY", [I], [I], f"T03 {year}-{month}")
    two = [I, str(step(I, 1).date())]
    check_daily(daily("mid_month_payday", **T03_TWO).weights(p), p, "SPY", two, two, f"T03 two {year}-{month}")
    assert step(P, 1) == d(I)                                  # night[I] starts at P's close


def test_t03_first_trade_count_and_no_trade_open_at_the_end_of_2021():
    # T03 l.66: "Start: SPY from 1993-01-29; first trade in February 1993. No trade is open at 2021-12-31." T03
    # l.93 (expected trades): "12 a year, about 347 from February 1993 to December 2021 (calendar count)."
    p = flat("1993-01-29", "2021-12-31")
    out = daily("mid_month_payday", **T03).weights(p)
    want = t03_held(p)
    assert len(want) == 347 and want[0] == d("1993-02-16")
    check_daily(out, p, "SPY", want, want, "T03 1993-2021")
    trades = runs(segments(*out, "SPY"))
    assert len(trades) == 347 and all(n == 2 for _, n in trades)
    assert out[1]["SPY"].iloc[-1] == 0.0
    out2 = daily("mid_month_payday", **T03_TWO).weights(p)
    want2 = t03_held(p, 2)
    check_daily(out2, p, "SPY", want2, want2, "T03 two 1993-2021")
    assert len(runs(segments(*out2, "SPY"))) == 347


def test_t03_the_calendar_does_not_depend_on_where_the_panel_starts_or_ends():
    # T03 l.74: "Only the calendar: P and I are fixed years ahead." A panel that starts on I itself still holds
    # day[I] (its night has no return in a first session, CONVENTIONS.md "The first session", so it is not
    # checked); a panel ending on P holds nothing (I lies after it); a panel ending on I holds I.
    p = flat("2019-06-17", "2019-07-31")
    wn, wd = daily("mid_month_payday", **T03).weights(p)
    assert held(wd, "SPY") == ["2019-06-17", "2019-07-16"]
    assert set(held(wn, "SPY")) - {"2019-06-17"} == {"2019-07-16"}
    p = flat("2019-06-01", "2019-06-14")
    check_daily(daily("mid_month_payday", **T03).weights(p), p, "SPY", [], [], "T03 ends on P")
    p = flat("2019-06-01", "2019-06-17")
    check_daily(daily("mid_month_payday", **T03).weights(p), p, "SPY", ["2019-06-17"], ["2019-06-17"],
                "T03 ends on I")


def test_t03_is_strict_and_passes_the_look_ahead_test_at_every_session():
    # T03 l.64: "Calendar only: strict." l.74: only the calendar is read.
    p = flat("2019-01-02", "2019-04-30")
    for params in (T03, T03_TWO):
        rule = daily("mid_month_payday", **params)
        assert not getattr(rule, "near_close_proxy", False)
        assert daily_lookahead(rule, p) == []
    assert daily_leak.check(daily("mid_month_payday", **T03), flat("2018-01-02", "2019-12-31"))["ok"]


def t03_pools(panel: Panel) -> tuple[dict, set]:
    """T03 l.77-80: {(year, weekday): the sessions of that year and weekday that are not among the first three or
    last three of their month, not scheduled FOMC, CPI or Employment Situation sessions, not option expirations
    and not I sessions of the rule}, and the optional sessions (event_sessions)."""
    sess = panel.sessions
    mp = cal.month_positions(sess)
    edge = set(sess[((mp["from_start"] <= 3) | (mp["from_end"] <= 3)).to_numpy()])
    events, optional = event_sessions()
    opex = opex_set(sess[0], sess[-1])
    I_all = {payday(m.year, m.month)[1] for m in pd.period_range(sess[0], sess[-1], freq="M")}
    pools: dict = {}
    for s in sess:
        if s in edge or s in events or s in opex or s in I_all:
            continue
        pools.setdefault((s.year, s.weekday()), set()).add(s)
    return pools, optional


def drawn_sessions(panel: Panel, tn, td, sym: str, hold: int, first_segment: str):
    """The sessions a twin drew, from its held runs. With one session per draw every held session was drawn. With
    two (the drawn session and the one after it), a run of two sessions is one draw and a run of three is two draws
    side by side (the middle one covers the last); a longer run is ambiguous and gives None."""
    seq = segments(tn, td, sym)
    out = []
    for a, n in runs(seq):
        sess_ = touched(panel, (a, n))
        if hold == 1:
            out += sess_
            continue
        if (a % 2 == 0) != (first_segment == "night"):
            raise AssertionError(f"a twin run starts on the wrong segment: {sess_[0].date()}")
        if len(sess_) == 2:
            out.append(sess_[0])
        elif len(sess_) == 3:
            out += sess_[:2]
        else:
            return None
    return out


@pytest.mark.parametrize("params", [T03, T03_TWO])
def test_t03_twin_draws_ordinary_sessions_of_the_same_weekday_and_year(params):
    # T03 l.77-81: "For each trade (calendar year y, I on weekday w), a twin holds the same segments on a session
    # drawn without replacement from year y's sessions that have weekday w and are not: among the first three or
    # last three sessions of their month, a scheduled FOMC, CPI or Employment Situation session ..., a monthly
    # option-expiration session ..., or an I session of the rule. With hold_sessions 2 the twin holds the drawn
    # session and the one after it."
    # 2018-2019. In 2019 the I sessions fall on Mon x5, Tue x3, Wed x2, Thu x1, Fri x1. Checked: each twin holds
    # 0 or 1, nights exactly where days are; the drawn sessions match the trades' (year, weekday) counts, are
    # distinct, and each lies in its pool; over the twins the pools are covered.
    p = flat("2018-01-02", "2019-12-31")
    rule = daily("mid_month_payday", **params)
    hold = params["hold_sessions"]
    trades = [payday(m.year, m.month)[1] for m in pd.period_range("2018-01", "2019-12", freq="M")]
    want = Counter((x.year, x.weekday()) for x in trades)
    assert want[(2019, 0)] == 5 and want[(2019, 1)] == 3 and want[(2019, 4)] == 1
    pools, optional = t03_pools(p)
    seen: dict = {k: Counter() for k in want}
    n_twins, full = 200, 0
    for seed in range(n_twins):
        tn, td = rule.null_weights(p, rng(seed))
        assert tn.index.equals(p.sessions) and td.index.equals(p.sessions)
        a, b = col(tn, "SPY").to_numpy(dtype=float), col(td, "SPY").to_numpy(dtype=float)
        assert set(np.unique(a)) | set(np.unique(b)) <= {0.0, 1.0}, f"seed {seed}: weights other than 0 and 1"
        assert np.array_equal(a, b), f"seed {seed}: the twin's nights and days differ"
        # the first session of every held run is a draw, even where draws side by side make a longer run
        starts = [p.sessions[r[0] // 2] for r in runs(segments(tn, td, "SPY"))]
        drawn = drawn_sessions(p, tn, td, "SPY", hold, "night")
        for x in set(starts) | set(drawn or []):
            assert x in pools.get((x.year, x.weekday()), set()) | optional, f"seed {seed}: {x.date()} is not ordinary"
            if (x.year, x.weekday()) in seen:
                seen[(x.year, x.weekday())][x] += 1
        if drawn is None:
            continue
        full += 1
        assert len(set(drawn)) == len(drawn)
        assert Counter((x.year, x.weekday()) for x in drawn) == want, (seed, sorted(str(x.date()) for x in drawn))
    assert full >= n_twins // 4, full
    for key, pool in pools.items():
        if key in want:
            assert enough_coverage(set(seen[key]) - optional, pool - optional, want[key], n_twins), \
                (key, sorted(str(x.date()) for x in (pool - optional) - set(seen[key])))


# =================================================================================== T04
# tax_date_settlement_window: SPY from the last sale that settles before a quarterly tax date to its close.
T04 = {"symbol": "SPY", "dates": "individual_and_corporate", "extra_sessions": 0}          # T04 l.9-12
T04_EXTRA = {**T04, "extra_sessions": 1}                                                    # T04 l.18-20
T04_CORP = {**T04, "dates": "corporate"}                                                    # T04 l.21-23


def tax_date(year: int, month: int) -> pd.Timestamp:
    """T04 l.65: the 15th, or the next NYSE session when the 15th is not one."""
    return on_or_after(pd.Timestamp(year, month, 15))


def settlement(T: pd.Timestamp) -> int:
    """T04 l.72-73: 3 sessions before 2017-09-05, 2 from 2017-09-05 to 2024-05-27, 1 from 2024-05-28."""
    if T < d("2017-09-05"):
        return 3
    return 2 if T <= d("2024-05-27") else 1


def t04_windows(panel: Panel, dates="individual_and_corporate", extra=0) -> list[list[pd.Timestamp]]:
    """T04 l.61-77: for each tax date T, the s sessions after S* up to T, plus `extra` sessions after T."""
    months = (1, 4, 6, 9, 12) if dates == "individual_and_corporate" else (4, 6, 9, 12)
    out = []
    for y in range(panel.sessions[0].year, panel.sessions[-1].year + 1):
        for m in months:
            T = tax_date(y, m)
            s = settlement(T)
            win = [step(T, k) for k in range(-s + 1, extra + 1)]
            win = [x for x in win if x in set(panel.sessions)]
            if win:
                out.append(win)
    return out


def flatten(windows) -> list[str]:
    return sorted(str(x.date()) for w in windows for x in w)


def test_t04_windows_of_2019():
    # T04 l.62-77 in 2019 (T+2): Jan 15 is a Tuesday (held: 01-14, 01-15); Apr 15 a Monday (04-12, 04-15); Jun 15 a
    # Saturday, so T is Monday 06-17 (06-14, 06-17); Sep 15 and Dec 15 are Sundays (09-13, 09-16 and 12-13, 12-16).
    # "Weight 1 on the night and day segments of every session after S* up to and including T": bought at the
    # close of S*, so the night of the first held session is held too.
    p = flat("2019-01-02", "2019-12-31")
    want = ["2019-01-14", "2019-01-15", "2019-04-12", "2019-04-15", "2019-06-14", "2019-06-17", "2019-09-13",
            "2019-09-16", "2019-12-13", "2019-12-16"]
    assert flatten(t04_windows(p)) == want
    check_daily(daily("tax_date_settlement_window", **T04).weights(p), p, "SPY", want, want, "T04 2019")
    # the corporate neighbour (l.21-23) drops January; the extra-session neighbour (l.18-20) holds the session
    # after T as well
    corp = want[2:]
    check_daily(daily("tax_date_settlement_window", **T04_CORP).weights(p), p, "SPY", corp, corp, "T04 corp")
    extra = sorted(want + ["2019-01-16", "2019-04-16", "2019-06-18", "2019-09-17", "2019-12-17"])
    assert flatten(t04_windows(p, extra=1)) == extra
    check_daily(daily("tax_date_settlement_window", **T04_EXTRA).weights(p), p, "SPY", extra, extra, "T04 extra")


@pytest.mark.parametrize("year, month, held_", [
    # the settlement cycle (l.72-73): T+3 until 2017-09-05, T+2 until 2024-05-27, T+1 after
    (2017, 6, ["2017-06-13", "2017-06-14", "2017-06-15"]),     # Thursday 06-15, before 2017-09-05: three sessions
    (2017, 9, ["2017-09-14", "2017-09-15"]),                   # Friday 09-15, T+2: two
    (2024, 4, ["2024-04-12", "2024-04-15"]),                   # Monday 04-15, still T+2
    (2024, 6, ["2024-06-17"]),                                 # 15th Saturday: T Monday 06-17, T+1: one session
    (2024, 9, ["2024-09-16"]),                                 # 15th Sunday: T Monday 09-16
    # the 15th not a session (l.65: T = the next NYSE session)
    (2011, 1, ["2011-01-13", "2011-01-14", "2011-01-18"]),     # Saturday, and Monday 17th MLK Day: T Tuesday 18th
    (2006, 1, ["2006-01-12", "2006-01-13", "2006-01-17"]),     # Sunday, and Monday 16th MLK Day
    (2018, 1, ["2018-01-12", "2018-01-16"]),                   # Monday 15th MLK Day: T Tuesday 16th, T+2
    (2000, 4, ["2000-04-13", "2000-04-14", "2000-04-17"]),     # Saturday: T Monday 17th
    (2017, 4, ["2017-04-12", "2017-04-13", "2017-04-17"]),     # Saturday, and Friday 14th Good Friday (skipped)
    (2022, 4, ["2022-04-14", "2022-04-18"]),                   # Friday 15th Good Friday: T Monday 18th
    (2001, 9, ["2001-09-07", "2001-09-10", "2001-09-17"]),     # Saturday; shut 09-11 to 09-14: S* is 09-06
])
def test_t04_settlement_cycles_and_tax_dates_on_weekends_and_holidays(year, month, held_):
    # T04 l.65, l.72-77; the windows count NYSE sessions (README l.127: "the draft uses the NYSE calendar").
    T = tax_date(year, month)
    assert [str(step(T, k).date()) for k in range(-settlement(T) + 1, 1)] == held_
    p = flat(f"{year}-{month:02d}-01", pd.Period(f"{year}-{month:02d}").end_time.normalize())
    check_daily(daily("tax_date_settlement_window", **T04).weights(p), p, "SPY", held_, held_, f"T04 {year}-{month}")
    extra = held_ + [str(step(T, 1).date())]
    check_daily(daily("tax_date_settlement_window", **T04_EXTRA).weights(p), p, "SPY", extra, extra,
                f"T04 extra {year}-{month}")
    corp = [] if month == 1 else held_
    check_daily(daily("tax_date_settlement_window", **T04_CORP).weights(p), p, "SPY", corp, corp,
                f"T04 corp {year}-{month}")


def test_t04_first_window_and_counts_over_1993_to_2021():
    # T04 l.79: "Start: SPY from 1993-01-29; the first T is 1993-04-15." l.104-105: "5 windows a year, about 145
    # from 1993 to 2021 (calendar count; 116 for the corporate neighbour). Each window is 3 sessions before
    # September 2017 and 2 after." January 1993's window lies before the start: 144 windows.
    p = flat("1993-01-29", "2021-12-31")
    for params, n in ((T04, 144), (T04_CORP, 116)):
        out = daily("tax_date_settlement_window", **params).weights(p)
        wins = t04_windows(p, params["dates"])
        assert len(wins) == n
        want = flatten(wins)
        check_daily(out, p, "SPY", want, want, f"T04 history {params['dates']}")
        trades = runs(segments(*out, "SPY"))
        assert len(trades) == n
        firsts = [touched(p, r) for r in trades]
        assert [str(x.date()) for x in firsts[0]] == ["1993-04-13", "1993-04-14", "1993-04-15"]
        assert all(len(w) == (3 if w[-1] < d("2017-09-05") else 2) for w in firsts)


def test_t04_is_strict_and_passes_the_look_ahead_test_at_every_session():
    # T04 l.77: "Calendar only: strict." l.85: only the calendar and the settlement rule.
    p = flat("2019-01-02", "2019-07-31")
    for params in (T04, T04_EXTRA, T04_CORP):
        rule = daily("tax_date_settlement_window", **params)
        assert not getattr(rule, "near_close_proxy", False)
        assert daily_lookahead(rule, p) == []
    assert daily_leak.check(daily("tax_date_settlement_window", **T04), flat("2016-01-04", "2019-12-31"))["ok"]


def t04_starts(month: pd.Period, L: int, rule_window: set, edge: int, with_events: bool) -> set:
    """T04 l.88-91: the first sessions of the L-session windows of month M that keep the whole window `edge` or more
    sessions into the month from both ends (position edge .. n-edge+1), outside the rule's window and, with
    with_events, free of scheduled FOMC, CPI and Employment Situation sessions and option expirations."""
    ms = month_sessions(month)
    n = len(ms)
    events, _ = event_sessions()
    opex = set(cal.opex_days(month.start_time, month.end_time))
    out = set()
    for a in range(n - L + 1):
        if a + 1 < edge or a + L > n - edge + 1:
            continue
        win = ms[a:a + L]
        if set(win) & rule_window:
            continue
        if with_events and any(x in events or x in opex for x in win):
            continue
        out.add(win[0])
    return out


def t04_allowed(month, L, rule_window, edge) -> tuple[set, bool]:
    """T04 l.91-92: "If no start qualifies, the event-session condition is dropped for that trade"."""
    s = t04_starts(month, L, rule_window, edge, True)
    return (s, False) if s else (t04_starts(month, L, rule_window, edge, False), True)


@pytest.mark.parametrize("params, start, end", [
    (T04, "2018-01-02", "2019-12-31"), (T04, "2015-01-02", "2016-12-30"),
    (T04_EXTRA, "2018-01-02", "2019-12-31"), (T04_CORP, "2015-01-02", "2016-12-30"),
])
def test_t04_twin_moves_each_window_to_an_ordinary_place_in_its_month(params, start, end):
    # T04 l.88-92: "For each trade (a window of L sessions in month M), a twin holds a window of L consecutive
    # sessions in month M whose first session is drawn uniformly from those that keep the whole window at least
    # four sessions from the start and the end of the month, outside the rule's window, and free of scheduled FOMC,
    # CPI and Employment Situation sessions and monthly option-expiration sessions. If no start qualifies, the
    # event-session condition is dropped for that trade".
    # "At least four sessions from the start" is read two ways: four sessions before the window (it starts on the
    # 5th session or later) or the window starting on the 4th session or later. A twin start must be allowed under
    # one of them; the starts both allow must all come up. Each twin window holds night and day of its L
    # sessions, as the rule's does (l.75-76).
    p = flat(start, end)
    rule = daily("tax_date_settlement_window", **params)
    wins = t04_windows(p, params["dates"], params["extra_sessions"])
    by_month = {w[-1].to_period("M"): w for w in wins}
    allowed = {}
    for M_, w in by_month.items():
        a5, _ = t04_allowed(M_, len(w), set(w), 5)
        a4, _ = t04_allowed(M_, len(w), set(w), 4)
        allowed[M_] = (a5, a4)
    seen = {M_: Counter() for M_ in by_month}
    n_twins = 300
    for seed in range(n_twins):
        tn, td = rule.null_weights(p, rng(seed))
        seq = segments(tn, td, "SPY")
        assert set(np.unique(seq)) <= {0.0, 1.0}, f"seed {seed}"
        tr = runs(seq)
        months = Counter(p.sessions[r[0] // 2].to_period("M") for r in tr)
        assert months == Counter(list(by_month)), (seed, months)
        for r in tr:
            sess_ = touched(p, r)
            M_ = sess_[0].to_period("M")
            L = len(by_month[M_])
            assert r[0] % 2 == 0 and r[1] == 2 * L, f"seed {seed}: twin window {r} in {M_} is not {L} sessions"
            assert all(x.to_period("M") == M_ for x in sess_)
            a5, a4 = allowed[M_]
            assert sess_[0] in a5 | a4, f"seed {seed}: {M_} twin starts on {sess_[0].date()}, allowed {sorted(a5 | a4)}"
            seen[M_][sess_[0]] += 1
    for M_, (a5, a4) in allowed.items():
        both = a5 & a4
        if both and a5 <= a4:
            assert set(seen[M_]) >= both, (str(M_), sorted(str(x.date()) for x in both - set(seen[M_])))


# =================================================================================== T05
# vix_settlement_day: SPY's day segment on VIX settlement Wednesdays from 2007.
T05 = {"symbol": "SPY", "first_year": 2007, "hold_sessions": 1}                             # T05 l.9-12
T05_TWO = {**T05, "hold_sessions": 2}                                                       # T05 l.17-19


def vix_settlement(month: pd.Period) -> pd.Timestamp:
    """T05 l.60-63: F = the third Friday of M+1 (the session before it when it is not one); W = 30 calendar days
    before F (the session before that day when it is not one)."""
    nxt = month + 1
    days = pd.date_range(nxt.start_time.normalize(), nxt.end_time.normalize(), freq="D")
    F = [x for x in days if x.weekday() == 4][2]
    if F not in CALSET:
        F = before(F)
    W = F - pd.Timedelta(days=30)
    return W if W in CALSET else before(W)


def t05_W(panel: Panel, first_year=2007) -> list[pd.Timestamp]:
    """T05 l.66: every W from January of first_year that is a session of the panel."""
    out = []
    for m in pd.period_range(panel.sessions[0] - pd.Timedelta(days=40), panel.sessions[-1] + pd.Timedelta(days=40),
                             freq="M"):
        W = vix_settlement(m)
        if W.year >= first_year and W in set(panel.sessions):
            out.append(W)
    return sorted(set(out))


W_2019 = ["2019-01-16", "2019-02-13", "2019-03-19", "2019-04-17", "2019-05-22", "2019-06-19", "2019-07-17",
          "2019-08-21", "2019-09-18", "2019-10-16", "2019-11-20", "2019-12-18"]
W_2024 = ["2024-01-17", "2024-02-14", "2024-03-20", "2024-04-17", "2024-05-22", "2024-06-18", "2024-07-17",
          "2024-08-21", "2024-09-18", "2024-10-16", "2024-11-20", "2024-12-18"]


@pytest.mark.parametrize("year, W", [(2019, W_2019), (2024, W_2024)])
def test_t05_holds_the_day_of_each_vix_settlement(year, W):
    # T05 l.60-66 and the lead's addendum (README l.162-164): "Tuesday 2019-03-19 (the April 2019 S&P 500
    # expiration moved to Thursday 18 April for Good Friday, and settlement is 30 days before it) and Tuesday
    # 2024-06-18 (Juneteenth fell on the Wednesday)". Every other W is a Wednesday 30 days before a third Friday.
    # l.66: "weight 1 on day[W] (bought in the opening auction, sold in the closing auction)": no night.
    p = flat(f"{year}-01-02", f"{year}-12-31")
    assert [str(x.date()) for x in t05_W(p)] == W
    check_daily(daily("vix_settlement_day", **T05).weights(p), p, "SPY", [], W, f"T05 {year}")
    # the two-session neighbour (l.17-19, l.67): also night and day of the next session
    nxt = [str(step(x, 1).date()) for x in W]
    check_daily(daily("vix_settlement_day", **T05_TWO).weights(p), p, "SPY", nxt, sorted(W + nxt), f"T05 two {year}")


@pytest.mark.parametrize("W, why", [
    ("2008-02-19", "third Friday 2008-03-21 was Good Friday: F Thursday 03-20, W Tuesday 02-19 (a leap year)"),
    ("2014-03-18", "third Friday 2014-04-18 was Good Friday"),
    ("2022-03-15", "third Friday 2022-04-15 was Good Friday"),
    ("2026-05-19", "third Friday 2026-06-19 is Juneteenth (from 2022 a holiday)"),
])
def test_t05_holiday_on_the_third_friday_moves_the_settlement_to_tuesday(W, why):
    # T05 l.61-62: "If F is not an NYSE session, replace F by the NYSE session before it. W = the date 30 calendar
    # days before F (a Wednesday, or a Tuesday after step 2)."
    W = d(W)
    assert W.weekday() == 1 and W in CALSET, why
    p = flat(W - pd.Timedelta(days=20), W + pd.Timedelta(days=20))
    assert [x for x in t05_W(p)] == [W], why
    check_daily(daily("vix_settlement_day", **T05).weights(p), p, "SPY", [], [W], why)


def test_t05_nothing_before_2007_and_the_count_to_2021():
    # T05 l.66-67: "for each W from January 2007 (first_year) ... Before 2007: cash." The W of December 2006
    # (2006-12-20, before the January 2007 third Friday) is not traded; the first is 2007-01-17. l.89: "12 a year,
    # 180 from 2007 to 2021 (calendar count)": the last, 2021-12-22, is 30 days before January 2022's third
    # Friday, a date after a panel that ends on 2021-12-31.
    assert vix_settlement(pd.Period("2006-12")) == d("2006-12-20")
    p = flat("1993-01-29", "2021-12-31")
    out = daily("vix_settlement_day", **T05).weights(p)
    W = t05_W(p)
    assert len(W) == 180 and W[0] == d("2007-01-17") and W[-1] == d("2021-12-22")
    check_daily(out, p, "SPY", [], W, "T05 1993-2021")
    # first_year is read as given
    out = daily("vix_settlement_day", **{**T05, "first_year": 2010}).weights(p)
    W10 = t05_W(p, 2010)
    assert len(W10) == 144
    check_daily(out, p, "SPY", [], W10, "T05 from 2010")


def test_t05_is_strict_and_passes_the_look_ahead_test_at_every_session():
    # T05 l.67-68: "Calendar only: strict." l.76: only the calendar.
    p = flat("2019-02-01", "2019-06-28")
    for params in (T05, T05_TWO):
        rule = daily("vix_settlement_day", **params)
        assert not getattr(rule, "near_close_proxy", False)
        assert daily_lookahead(rule, p) == []
    assert daily_leak.check(daily("vix_settlement_day", **T05), flat("2017-01-03", "2019-12-31"))["ok"]


@pytest.mark.parametrize("params, years", [(T05, (2019, 2024)), (T05_TWO, (2019,)), (T05, (2008,))])
def test_t05_twin_draws_other_sessions_of_the_same_weekday_and_year(params, years):
    # T05 l.79-81: "For each trade on W (year y), a twin holds the same segments on a session drawn without
    # replacement from year y's sessions with W's weekday that are not settlement days, monthly option-expiration
    # days, or scheduled FOMC, CPI or Employment Situation sessions." 2019 and 2024 have eleven Wednesdays and
    # one Tuesday each, 2008 eleven and one (02-19).
    hold = params["hold_sessions"]
    for year in years:
        p = flat(f"{year}-01-02", f"{year}-12-31")
        rule = daily("vix_settlement_day", **params)
        W = t05_W(p)
        want = Counter(x.weekday() for x in W)
        assert want == Counter({2: 11, 1: 1}), want
        events, optional = event_sessions()
        settle = {vix_settlement(m) for m in pd.period_range(f"{year - 1}-11", f"{year}-12", freq="M")}
        opex = opex_set(p.sessions[0], p.sessions[-1])
        pools = {wd: {s for s in p.sessions if s.weekday() == wd and s not in settle and s not in opex
                      and s not in events} for wd in want}
        seen = {wd: Counter() for wd in want}
        n_twins, full = 200, 0
        for seed in range(n_twins):
            tn, td = rule.null_weights(p, rng(seed))
            a, b = col(tn, "SPY").to_numpy(dtype=float), col(td, "SPY").to_numpy(dtype=float)
            assert set(np.unique(a)) | set(np.unique(b)) <= {0.0, 1.0}, f"{year} seed {seed}"
            if hold == 1:
                assert not a.any(), f"{year} seed {seed}: the twin holds a night"
            drawn = drawn_sessions(p, tn, td, "SPY", hold, "day")
            if drawn is None:
                continue
            if hold == 2:
                assert set(p.sessions[np.flatnonzero(a)]) == {step(x, 1) for x in drawn}, seed
                assert set(p.sessions[np.flatnonzero(b)]) == set(drawn) | {step(x, 1) for x in drawn}, seed
            full += 1
            assert Counter(x.weekday() for x in drawn) == want, (year, seed, [str(x.date()) for x in drawn])
            for x in drawn:
                assert x in pools[x.weekday()] | optional, f"{year} seed {seed}: {x.date()} is not in the pool"
                seen[x.weekday()][x] += 1
        assert full >= n_twins // 2
        for wd, pool in pools.items():
            assert enough_coverage(set(seen[wd]) - optional, pool - optional, want[wd], full), \
                (year, wd, sorted(str(x.date()) for x in (pool - optional) - set(seen[wd])))


# =================================================================================== T06
# lunar_new_moon_window: SPY on the sessions within seven days of each mean new moon.
T06 = {"symbol": "SPY", "half_width_days": 7}                                               # T06 l.9-11
T06_EEM = {**T06, "symbol": "EEM"}                                                          # T06 l.17-19
T06_TWO = {**T06, "half_width_days": 2}                                                     # T06 l.20-22


def jde(k: int) -> float:
    """T06 l.54-55 (Meeus 49.1, the mean new moon)."""
    T = k / 1236.85
    return 2451550.09766 + 29.530588861 * k + 0.00015437 * T ** 2 - 0.000000150 * T ** 3 + 0.00000000073 * T ** 4


def new_moon_date(k: int) -> pd.Timestamp:
    """T06 l.56-58: the instant 1970-01-01 00:00 UTC + (JDE - 2440587.5) days, as a New York calendar date."""
    instant = pd.Timestamp("1970-01-01", tz="UTC") + pd.to_timedelta(jde(k) - 2440587.5, unit="D")
    return instant.tz_convert("America/New_York").tz_localize(None).normalize()


def t06_held(panel: Panel, half_width: int = 7) -> list[pd.Timestamp]:
    """T06 l.65-69: the sessions within half_width calendar days of some N(k)."""
    lo = int(math.floor((panel.sessions[0] - d("2000-01-06")).days / 29.530588861)) - 2
    hi = int(math.ceil((panel.sessions[-1] - d("2000-01-06")).days / 29.530588861)) + 2
    moons = [new_moon_date(k) for k in range(lo, hi + 1)]
    hw = pd.Timedelta(days=half_width)
    return [s for s in panel.sessions if any(N - hw <= s <= N + hw for N in moons)]


def test_t06_the_mean_new_moons_k0_and_k259():
    # T06 l.61-63 and the addendum (README l.166-167): "k = 0 gives JDE 2451550.098 (2000-01-06 14:20), and k = 259
    # gives JDE 2459198.520 (2020-12-15 00:29 UTC, New York date 14 December 2020)".
    assert jde(0) == pytest.approx(2451550.098, abs=1e-3) and jde(259) == pytest.approx(2459198.520, abs=1e-3)
    assert new_moon_date(0) == d("2000-01-06") and new_moon_date(259) == d("2020-12-14")
    # Window of k = 0 (l.65): 1999-12-30 .. 2000-01-13 (2000-01-01 was a Saturday).
    p = flat("1999-12-20", "2000-01-20")
    want = ["1999-12-30", "1999-12-31", "2000-01-03", "2000-01-04", "2000-01-05", "2000-01-06", "2000-01-07",
            "2000-01-10", "2000-01-11", "2000-01-12", "2000-01-13"]
    assert [str(x.date()) for x in t06_held(p)] == want
    check_daily(daily("lunar_new_moon_window", **T06).weights(p), p, "SPY", want, want, "T06 k=0")
    # Window of k = 259: N = 2020-12-14 (New York), so 2020-12-07 .. 2020-12-21. On the UTC date (12-15) it would
    # be 12-08 .. 12-22. Neither neighbouring window reaches December 2020's panel below.
    p = flat("2020-12-01", "2020-12-31")
    want = ["2020-12-07", "2020-12-08", "2020-12-09", "2020-12-10", "2020-12-11", "2020-12-14", "2020-12-15",
            "2020-12-16", "2020-12-17", "2020-12-18", "2020-12-21"]
    assert [str(x.date()) for x in t06_held(p)] == want
    check_daily(daily("lunar_new_moon_window", **T06).weights(p), p, "SPY", want, want, "T06 k=259")


def moon_date_read_as(k: int, how: str) -> pd.Timestamp:
    """Wrong readings of T06 l.58, to show the cases below separate them: the UTC date, or a fixed offset."""
    inst = pd.Timestamp("1970-01-01", tz="UTC") + pd.to_timedelta(jde(k) - 2440587.5, unit="D")
    shift = {"utc": 0, "utc-5": -5, "utc-4": -4}[how]
    return (inst + pd.Timedelta(hours=shift)).tz_localize(None).normalize()


@pytest.mark.parametrize("k, utc, N", [
    (216, "2017-06-24 04:55", "2017-06-24"),     # summer: 00:55 EDT, the same date; a fixed UTC-5 gives 06-23
    (265, "2021-06-10 04:53", "2021-06-10"),     # the same
    (3, "2000-04-04 04:32", "2000-04-04"),       # the same, two days after daylight saving began
    (248, "2020-01-25 04:24", "2020-01-24"),     # winter: 23:24 EST the day before; the UTC date or UTC-4 give 01-25
    (231, "2018-09-10 03:55", "2018-09-09"),     # summer: 23:55 EDT the day before; the UTC date gives 09-10
    (259, "2020-12-15 00:29", "2020-12-14"),     # the addendum's case: 19:29 EST
])
def test_t06_the_new_moon_date_is_the_new_york_date(k, utc, N):
    # T06 l.58: "N(k) = the New York calendar date of that instant (America/New_York)", daylight saving included.
    # Each case is one where the UTC date or a fixed offset would move the window by a day and change the sessions
    # held; the class must hold the New York date's window.
    inst = pd.Timestamp("1970-01-01", tz="UTC") + pd.to_timedelta(jde(k) - 2440587.5, unit="D")
    assert abs(inst - pd.Timestamp(utc, tz="UTC")) < pd.Timedelta(minutes=1)
    assert new_moon_date(k) == d(N)
    Nd = d(N)
    p = flat(Nd - pd.Timedelta(days=12), Nd + pd.Timedelta(days=12))
    want = t06_held(p)
    hw = pd.Timedelta(days=7)
    wrong = [how for how in ("utc", "utc-5", "utc-4") if moon_date_read_as(k, how) != Nd
             and [s for s in p.sessions if abs(s - moon_date_read_as(k, how)) <= hw] != want]
    assert wrong, "this case does not separate the readings"
    check_daily(daily("lunar_new_moon_window", **T06).weights(p), p, "SPY", want, want, f"T06 k={k} ({wrong})")


def test_t06_early_closes_inside_a_window_are_held():
    # T06 l.65-69 hold every session in a window; the half-day sessions after Thanksgiving 2019 (11-29) and on
    # Christmas Eve 2019 are sessions like any other. New moons: k = 246 on 2019-11-26 (window 11-19 .. 12-03) and
    # k = 247 on 2019-12-26 (window 12-19 .. 2020-01-02).
    assert new_moon_date(246) == d("2019-11-26") and new_moon_date(247) == d("2019-12-26")
    p = flat("2019-11-01", "2020-01-10")
    want = t06_held(p)
    assert d("2019-11-29") in want and d("2019-12-24") in want
    check_daily(daily("lunar_new_moon_window", **T06).weights(p), p, "SPY", want, want, "T06 early closes")


def test_t06_neighbours_two_day_window_and_eem():
    # T06 l.20-22: "within two days of each new moon only" (N-2 .. N+2); l.17-19: EEM instead of SPY. 2020-12-14:
    # the two-day window is 12-12 .. 12-16, sessions 12-14, 12-15, 12-16.
    p = flat("2020-12-01", "2020-12-31", symbols=("SPY", "EEM"))
    two = ["2020-12-14", "2020-12-15", "2020-12-16"]
    assert [str(x.date()) for x in t06_held(p, 2)] == two
    check_daily(daily("lunar_new_moon_window", **T06_TWO).weights(p), p, "SPY", two, two, "T06 two days")
    rule = daily("lunar_new_moon_window", **T06_EEM)
    assert set(rule.symbols) == {"EEM"}
    want = [str(x.date()) for x in t06_held(p)]
    check_daily(rule.weights(p), p, "EEM", want, want, "T06 EEM")


def test_t06_whole_history_and_windows_that_never_touch():
    # T06 l.65-69 over 1993-01-29 .. 2021-12-31, with negative k before 2000 (l.55). l.66-67: "Windows of
    # consecutive new moons never touch": every held run lies inside one 15-day window. l.91: "About 12.4 windows
    # a year, about 360 trades from 1993 to 2021 ... Exposure about 50%."
    p = flat("1993-01-29", "2021-12-31")
    want = t06_held(p)
    out = daily("lunar_new_moon_window", **T06).weights(p)
    check_daily(out, p, "SPY", want, want, "T06 1993-2021")
    trades = runs(segments(*out, "SPY"))
    assert 350 <= len(trades) <= 370, len(trades)
    assert all((touched(p, r)[-1] - touched(p, r)[0]).days <= 14 for r in trades)
    assert 0.45 < len(want) / len(p.sessions) < 0.55
    out = daily("lunar_new_moon_window", **T06_TWO).weights(p)
    two = t06_held(p, 2)
    check_daily(out, p, "SPY", two, two, "T06 two days 1993-2021")


def test_t06_windows_that_straddle_the_start_or_the_end_of_the_panel():
    # T06 l.65: a session is "in" if it is within 7 days of SOME N(k), including a new moon before the panel's first
    # session or after its last. 2020-12-14's window, cut at both ends.
    p = flat("2020-12-10", "2020-12-17")
    want = ["2020-12-10", "2020-12-11", "2020-12-14", "2020-12-15", "2020-12-16", "2020-12-17"]
    wn, wd = daily("lunar_new_moon_window", **T06).weights(p)
    assert held(wd, "SPY") == want and set(held(wn, "SPY")) - {want[0]} == set(want[1:])
    p = flat("2020-11-30", "2020-12-08")
    check_daily(daily("lunar_new_moon_window", **T06).weights(p), p, "SPY", ["2020-12-07", "2020-12-08"],
                ["2020-12-07", "2020-12-08"], "T06 ends inside a window")


def test_t06_uses_the_generic_shift_twin_and_is_strict():
    # T06 l.12 ('null': shift) and l.80-82: the twin is the generic time shift, so the class supplies none
    # (base.Strategy.null_weights returns None). l.70: "Calendar only: strict."
    p = flat("2019-01-02", "2019-06-28")
    for params in (T06, T06_TWO):
        rule = daily("lunar_new_moon_window", **params)
        assert rule.null_weights(p, rng(0)) is None
        assert not getattr(rule, "near_close_proxy", False)
        assert daily_lookahead(rule, p) == []
    assert daily_leak.check(daily("lunar_new_moon_window", **T06), flat("2017-01-03", "2019-12-31"))["ok"]


# =================================================================================== T07
# cross_asset_vote: each month SPY/IEF split by an equal-weight vote of LQD's last month and the T-bill rate.
T07 = {"stock": "SPY", "bond": "IEF", "credit": "LQD", "bill_months": 12, "alternative": "bond"}   # T07 l.9-14
T07_CASH = {**T07, "alternative": "cash"}                                                        # T07 l.22-25
FUNDS = ["SPY", "IEF", "LQD"]


def t07_decisions(panel: Panel, stock="SPY", bond="IEF", credit="LQD", bill_months=12, alternative="bond") -> dict:
    """T07 l.63-77 as plain code: {position of month M's last session: [stock weight, bond weight, 0]}.
    s1 = 1 if LQD's adjusted close at M's last session over that at M-1's last session, minus 1, is above 0;
    s2 = 1 if RF at M's last session is at or below the mean of RF at the last sessions of the 12 months before M;
    a member that cannot be computed is 0 (l.77). The first month-end of the panel has no month before it inside
    the panel; l.75-76 ("LQD's first full month is August 2002; the first holding starts in September 2002 ...
    before the first holding, cash") make it no decision at all."""
    sess = panel.sessions
    me = np.flatnonzero(cal.month_positions(sess)["from_end"].to_numpy() == 1)
    lqd = panel.fields["c"][credit].to_numpy(dtype=float)
    rf = panel.aux["RF"].reindex(sess).to_numpy(dtype=float)
    out = {}
    for k in range(1, len(me)):
        with np.errstate(invalid="ignore"):
            r = lqd[me[k]] / lqd[me[k - 1]] - 1.0
        s1 = 1.0 if np.isfinite(r) and r > 0 else 0.0
        s2 = 0.0
        if k >= bill_months:
            past, now = rf[me[k - bill_months:k]], rf[me[k]]
            if np.isfinite(past).all() and np.isfinite(now) and now <= past.mean():
                s2 = 1.0
        w = (s1 + s2) / 2.0
        out[int(me[k])] = [w, (1.0 - w) if alternative == "bond" else 0.0, 0.0]
    return out


def t07_oracle(panel: Panel, **params):
    return monthly_holdings(panel, t07_decisions(panel, **params), FUNDS)


# LQD's return in each month from August 2002 (T07 l.64-65) and RF at each month-end from July 2002 (l.66-67).
LQD_SIGNS = {"2002-08": 1, "2002-09": -1, "2002-10": 1, "2002-11": 0, "2002-12": 1, "2003-01": 1, "2003-02": -1,
             "2003-03": 1, "2003-04": -1, "2003-05": 1, "2003-06": -1, "2003-07": 1, "2003-08": -1, "2003-09": 1,
             "2003-10": 1, "2003-11": -1, "2003-12": 1, "2004-01": -1, "2004-02": 1, "2004-03": 1}
RF_ENDS = {**{str(m): 1 / 64 for m in pd.period_range("2002-07", "2003-07", freq="M")},
           "2003-08": 1 / 32, "2003-09": 1 / 128, "2003-10": 1 / 64, "2003-11": 1 / 32, "2003-12": 1 / 16,
           "2004-01": 0.0, "2004-02": 1 / 64, "2004-03": 1 / 32}


def t07_hand_panel() -> Panel:
    """2002-07-30 .. 2004-03-31 (T07 l.75-76: the test starts on 2002-07-30). LQD's month-end closes rise 1% in a
    '+' month, fall 1% in a '-' month and stay flat in the '0' month; on every other session of a month LQD sits on
    the other side of the previous month-end (a class reading the wrong session gets the sign wrong). RF is
    RF_ENDS on month-ends and 1/16 on every other session. SPY and IEF are flat."""
    sess = cal.sessions("2002-07-30", "2004-03-31")          # ends on a month-end, so every month is whole
    months = sess.to_period("M")
    lqd = np.empty(len(sess))
    rf = np.full(len(sess), 1 / 16)
    prev_end = 100.0
    for m in months.unique():
        rows = np.flatnonzero(months == m)
        r = 0.01 * LQD_SIGNS.get(str(m), 0)          # July 2002 (07-30 and 07-31 only): flat at 100
        end = prev_end * (1 + r)
        lqd[rows] = prev_end * (1 - r)               # the other side of the previous month-end
        lqd[rows[-1]] = end                          # the month-end close
        rf[rows[-1]] = RF_ENDS[str(m)]
        prev_end = end
    flat_ = np.full(len(sess), 100.0)
    p = panel_from_prices(sess, {"SPY": flat_, "IEF": flat_, "LQD": lqd}, {"SPY": flat_, "IEF": flat_, "LQD": lqd})
    p.aux["RF"] = pd.Series(rf, index=sess)
    return p


# The votes, worked out by hand from LQD_SIGNS and RF_ENDS (s1, s2 -> stock weight of the next month):
#   Jul 2002: the panel's first month-end, no decision: August 2002 is cash.
#   Aug 2002 .. Jun 2003: s2 cannot be computed (fewer than 12 earlier month-ends): 0; s1 from the sign, and the
#     flat November 2002 is not "above 0" -> Sep 0.5, Oct 0, Nov 0.5, Dec 0, Jan 0.5, Feb 0.5, Mar 0, Apr 0.5,
#     May 0, Jun 0.5, Jul 0 (2003).
#   Jul 2003: +, RF 1/64 equal to the mean of the twelve 1/64s before it: "at or below" -> s2 = 1: Aug 2003 1.0.
#   Aug 2003: -, 1/32 > 1/64: Sep 0.  Sep 2003: +, 1/128 < 13/768: Oct 1.0.  Oct 2003: +, 1/64 < 25/1536: Nov 1.0.
#   Nov 2003: -, 1/32 > 25/1536: Dec 0.  Dec 2003: +, 1/16 > 27/1536: Jan 2004 0.5.  Jan 2004: -, 0: Feb 0.5.
#   Feb 2004: +, 1/64 < 31/1536: Mar 2004 1.0.
T07_STOCK = {"2002-08": None, "2002-09": 0.5, "2002-10": 0.0, "2002-11": 0.5, "2002-12": 0.0, "2003-01": 0.5,
             "2003-02": 0.5, "2003-03": 0.0, "2003-04": 0.5, "2003-05": 0.0, "2003-06": 0.5, "2003-07": 0.0,
             "2003-08": 1.0, "2003-09": 0.0, "2003-10": 1.0, "2003-11": 1.0, "2003-12": 0.0, "2004-01": 0.5,
             "2004-02": 0.5, "2004-03": 1.0}


def test_t07_votes_on_a_hand_built_history():
    # T07 l.63-77. Holding (l.71-72): "from the opening auction of the first session of M+1 to the opening auction
    # of the first session of M+2 ...: day[first session of M+1], then every night and day segment up to and
    # including night[first session of M+2]". Bond weight 1 - w (l.70).
    p = t07_hand_panel()
    want = t07_oracle(p, **T07)
    sess = p.sessions
    firsts = {str(m): sess[np.flatnonzero(sess.to_period("M") == m)[0]] for m in sess.to_period("M").unique()}
    for m, w in T07_STOCK.items():
        f = firsts[m]
        stock, bond = want[1].loc[f, "SPY"], want[1].loc[f, "IEF"]
        if w is None:
            assert stock == bond == 0.0, m
        else:
            assert (stock, bond) == (w, 1.0 - w), (m, stock, bond)       # the plain code agrees with the comment
    out = daily("cross_asset_vote", **T07).weights(p)
    check_frames(out, p, "T07 hand")
    check_weights(out, want, FUNDS, "T07 hand-built")
    wn, wd = (w.reindex(columns=FUNDS, fill_value=0.0) for w in out)
    # spot checks: nothing before the first holding; Sep 2002 starts on Tuesday 09-03 (Labor Day) at its open; the
    # night into 10-01 still holds September's split; the weight changes only at an opening auction
    assert not wn.loc[:"2002-09-03"].to_numpy().any() and not wd.loc[:"2002-08-30"].to_numpy().any()
    assert list(wd.loc["2002-09-03"]) == [0.5, 0.5, 0.0] and list(wn.loc["2002-10-01"]) == [0.5, 0.5, 0.0]
    assert list(wd.loc["2002-10-01"]) == [0.0, 1.0, 0.0] and list(wd.loc["2003-08-01"]) == [1.0, 0.0, 0.0]
    # T07 l.22-25: the cash neighbour keeps the stock weight and holds no IEF
    out = daily("cross_asset_vote", **T07_CASH).weights(p)
    check_weights(out, t07_oracle(p, **T07_CASH), FUNDS, "T07 hand-built cash")


def test_t07_a_missing_lqd_close_counts_against_stocks():
    # T07 l.77: "a member that cannot be computed counts as 0 (unfavourable), so the rule leans to the bond." LQD's
    # close of 2003-09-30 is missing: September's and October's LQD returns cannot be computed, so s1 = 0 for both
    # (s2 still counts): October 2003 gets 0.5 instead of 1.0 and November 0.5 instead of 1.0.
    p = t07_hand_panel()
    for f in ("c", "raw_c"):
        p.fields[f].loc[d("2003-09-30"), "LQD"] = np.nan
    want = t07_oracle(p, **T07)
    assert want[1].loc["2003-10-01", "SPY"] == 0.5 and want[1].loc["2003-11-03", "SPY"] == 0.5
    check_weights(daily("cross_asset_vote", **T07).weights(p), want, FUNDS, "T07 missing LQD close")


def t07_random(start="2002-07-30", end="2012-12-31", seed=9) -> Panel:
    """Random SPY, IEF and LQD; RF a random walk that moves once a month (floored at 0, as the lab's series is)
    with small daily noise in between."""
    sess = cal.sessions(start, end)
    g = rng(seed)
    n = len(sess)
    c = {s: px * np.cumprod(1 + g.normal(mu, sd, n)) for s, px, mu, sd in
         (("SPY", 90.0, 0.0003, 0.011), ("IEF", 80.0, 0.0001, 0.004), ("LQD", 100.0, 0.0001, 0.004))}
    o = {s: v * (1 + g.normal(0.0, 0.002, n)) for s, v in c.items()}
    p = panel_from_prices(sess, o, c)
    months = sess.to_period("M")
    level = pd.Series(np.maximum(0.0, 0.017 + np.cumsum(g.normal(0.0, 0.003, len(months.unique())))),
                      index=months.unique())
    rf = level.reindex(months).to_numpy() + np.abs(g.normal(0.0, 0.0005, n))
    p.aux["RF"] = pd.Series(np.maximum(rf, 0.0), index=sess)
    return p


@pytest.mark.parametrize("params", [T07, T07_CASH, {**T07, "bill_months": 6}])
def test_t07_matches_the_draft_on_random_prices(params):
    # T07 l.63-77 against the plain code over ten years of random prices and rates; one LQD month-end close is
    # missing (l.77); the months of the average are read as given (`bill_months`, l.66).
    p = t07_random()
    for f in ("c", "raw_c"):
        p.fields[f].loc[d("2007-05-31"), "LQD"] = np.nan
    want = t07_oracle(p, **params)
    out = daily("cross_asset_vote", **params).weights(p)
    check_frames(out, p, f"T07 random {params}")
    check_weights(out, want, FUNDS, f"T07 random {params}")
    stock = want[1]["SPY"]
    assert set(np.unique(stock.to_numpy())) == {0.0, 0.5, 1.0}


def test_t07_the_random_test_separates_nearby_readings():
    # The test above has power against the readings closest to the draft: the average over the 12 month-ends
    # before M (l.66) rather than M-11 .. M, and LQD's month return rather than its last 21 sessions.
    p = t07_random()
    base = t07_decisions(p, **T07)
    sess = p.sessions
    me = np.flatnonzero(cal.month_positions(sess)["from_end"].to_numpy() == 1)
    rf = p.aux["RF"].to_numpy()
    lqd = p.fields["c"]["LQD"].to_numpy()
    with_m, short = 0, 0
    for k in range(12, len(me)):
        s1 = float(lqd[me[k]] / lqd[me[k - 1]] - 1 > 0)
        s2_incl = float(rf[me[k]] <= rf[me[k - 11:k + 1]].mean())
        with_m += (s1 + s2_incl) / 2 != base[int(me[k])][0]
        s1_21 = float(lqd[me[k]] / lqd[me[k] - 21] - 1 > 0)
        short += (s1_21 + (base[int(me[k])][0] * 2 - s1)) / 2 != base[int(me[k])][0]
    assert with_m >= 3 and short >= 1, (with_m, short)


def test_t07_is_strict_and_passes_the_look_ahead_test():
    # T07 l.74: "Strict: decided after the month-end close from that close and earlier data, traded at the next
    # opening auction." Tried at every month's last two and first two sessions and at a sample of the rest, then at
    # the lab's random dates.
    p = t07_random(end="2006-12-29")
    rule = daily("cross_asset_vote", **T07)
    assert not getattr(rule, "near_close_proxy", False)
    mp = cal.month_positions(p.sessions)
    edge = np.flatnonzero((mp["from_end"].to_numpy() <= 2) | (mp["from_start"].to_numpy() <= 2))
    edge = [int(x) for x in edge if x > 0 and p.sessions[x] >= d("2003-06-01")][:40]
    others = rng(6).choice(np.arange(1, len(p.sessions)), size=15, replace=False)
    assert daily_lookahead(rule, p, positions=sorted(set(edge) | set(int(x) for x in others))) == []
    assert daily_leak.check(rule, p)["ok"]
    assert daily_leak.check(daily("cross_asset_vote", **T07_CASH), p)["ok"]


@pytest.mark.parametrize("params", [T07, T07_CASH])
def test_t07_twin_deals_each_years_monthly_weights_to_that_years_months(params):
    # T07 l.83-85: "within each calendar year, the monthly weight pairs (w, 1 - w) are dealt to that year's months
    # in a random order (one permutation per year; a partial first or last year permutes only its own months)."
    # Checked on 2002-07-30 .. 2006-12-29: every twin keeps the schedule (a month's weights from its first open to
    # the next month's first open), keeps August 2002 in cash, holds IEF = 1 - SPY (bond) or none (cash), and per
    # year holds the same multiset of stock weights as the rule, in an order that varies between twins. "That
    # year" is read as the year of the holding month; the year of the decision (holding February .. January) is
    # accepted too, the same reading for every year of a twin.
    p = t07_random(end="2006-12-29")
    rule = daily("cross_asset_vote", **params)
    sess = p.sessions
    months = sess.to_period("M")
    firsts = {m: int(np.flatnonzero(months == m)[0]) for m in months.unique()}
    real = t07_oracle(p, **params)[1].reindex(columns=FUNDS)
    real_stock = {m: real["SPY"].iloc[i] for m, i in firsts.items()}
    held_months = [m for m in firsts if m >= pd.Period("2002-09", "M")]       # every month from September 2002

    def groups(reading):
        out = {}
        for m in held_months:
            key = m.year if reading == "holding" else (m - 1).year
            out.setdefault(key, []).append(m)
        complete = {}
        for key, ms in out.items():
            if reading == "decision" and (key == held_months[-1].year or len(ms) < (12 if key > 2002 else 4)):
                continue
            complete[key] = ms
        return complete

    readings = Counter()
    orders = set()
    for seed in range(200):
        tn, td = (w.reindex(columns=FUNDS, fill_value=0.0) for w in rule.null_weights(p, rng(seed)))
        assert tn.index.equals(sess) and td.index.equals(sess)
        tw = {}
        for m, i in firsts.items():
            j = firsts.get(m + 1, len(sess))
            block = td.iloc[i:j].to_numpy()
            assert np.allclose(block, block[0]), f"seed {seed}: the twin's weights change inside {m}"
            assert np.allclose(tn.iloc[i + 1:j + 1 if j < len(sess) else j].to_numpy(), block[0]), \
                f"seed {seed}: the twin's nights in {m} are not that month's weights"
            s, b, c = block[0]
            assert c == 0.0
            if m < pd.Period("2002-09", "M"):
                assert s == b == 0.0, f"seed {seed}: the twin holds something in {m}"
            else:
                assert s in (0.0, 0.5, 1.0) and b == pytest.approx((1.0 - s) if params["alternative"] == "bond" else 0.0)
            tw[m] = s
        ok = []
        for reading in ("holding", "decision"):
            gs = groups(reading)
            if all(sorted(tw[m] for m in ms) == sorted(real_stock[m] for m in ms) for ms in gs.values()):
                ok.append(reading)
        assert ok, f"seed {seed}: the twin does not keep each year's weights"
        readings.update(ok)
        orders.add(tuple(tw[m] for m in held_months))
    assert len(orders) > 50                                     # the order is dealt at random


# =================================================================================== T08
# sector_combination_forecast: the three sectors with the highest walk-forward combination forecast.
SECTORS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]                  # T08 l.10
T08 = {"sectors": SECTORS, "top": 3, "training": "expanding", "first_refit_year": 2003}  # T08 l.9-13
T08_TOP2 = {**T08, "top": 2}                                                             # T08 l.21-23
T08_ROLL = {**T08, "training": "rolling60"}                                              # T08 l.24-26


def month_returns(panel: Panel, sectors) -> tuple[np.ndarray, list, np.ndarray]:
    """(positions of the month-end sessions, their months, R) with R[k] = sector returns over month k (adjusted
    close at its last session over that at the last session of the month before, minus 1); R[0] is unknown."""
    sess = panel.sessions
    me = np.flatnonzero(cal.month_positions(sess)["from_end"].to_numpy() == 1)
    months = [sess[i].to_period("M") for i in me]
    c = panel.fields["c"][list(sectors)].to_numpy(dtype=float)[me]
    R = np.full_like(c, np.nan)
    with np.errstate(invalid="ignore"):
        R[1:] = c[1:] / c[:-1] - 1.0
    return me, months, R


def ols(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    if len(x) < 2:
        return np.nan, np.nan
    xm, ym = x.mean(), y.mean()
    sxx = float(((x - xm) ** 2).sum())
    if sxx == 0.0:
        return np.nan, np.nan
    b = float(((x - xm) * (y - ym)).sum()) / sxx
    return ym - b * xm, b


def fit(R: np.ndarray, targets: list) -> tuple[np.ndarray, np.ndarray]:
    """T08 l.71-77: for every target i and predictor j, OLS of R_i(m+1) on R_j(m) over the target months listed
    (positions into R), pairs with a missing return left out (l.93)."""
    tg = np.array([t for t in targets if t >= 1], dtype=int)
    n = R.shape[1]
    A, Bm = np.full((n, n), np.nan), np.full((n, n), np.nan)
    for i in range(n):
        for j in range(n):
            A[i, j], Bm[i, j] = ols(R[tg - 1, j], R[tg, i])
    return A, Bm


def t08_picks(panel: Panel, sectors=SECTORS, top=3, training="expanding", first_refit_year=2003,
              december="previous", whole_sample=False) -> dict:
    """T08 l.68-87 as plain code: {month-end position: picked sectors}. Refits at each December Y >= first_refit_year
    on the target months up to December Y (expanding) or the 60 ending with it (rolling60); the forecast at the end
    of month M uses the refit of December of M's year minus one (l.80-81: "the December-Y forecast itself uses the
    refit of December Y-1"); f_i = mean over j of (a_ij + b_ij R_j(M)); the `top` largest, ties by the order of
    `sectors` (l.84). december="latest" and whole_sample=True are wrong readings, used to show the tests can see
    them (whole_sample fits once on every pair of the panel: the planted look-ahead of README l.67-68)."""
    me, months, R = month_returns(panel, sectors)
    refits = {}
    everything = fit(R, list(range(1, len(months)))) if whole_sample else None
    for k, m in enumerate(months):
        if m.month == 12 and m.year >= first_refit_year:
            if whole_sample:
                refits[m.year] = everything
            elif training == "expanding":
                refits[m.year] = fit(R, list(range(1, k + 1)))
            else:
                refits[m.year] = fit(R, list(range(max(1, k - 59), k + 1)))
    out = {}
    for k, m in enumerate(months):
        Y = m.year if (december == "latest" and m.month == 12) else m.year - 1
        if Y not in refits or not np.isfinite(R[k]).all():
            continue
        A, Bm = refits[Y]
        f = (A + Bm * R[k][None, :]).mean(axis=1)
        ok = [i for i in range(len(sectors)) if np.isfinite(f[i])]
        ranked = sorted(ok, key=lambda i: (-f[i], i))[:top]
        out[int(me[k])] = [sectors[i] for i in ranked]
    return out


def t08_oracle(panel: Panel, sectors=SECTORS, top=3, **kw):
    picks = t08_picks(panel, sectors, top, **kw)
    dec = {}
    for pos, names in picks.items():
        v = np.zeros(len(SECTORS))
        for nm in names:
            v[SECTORS.index(nm)] = 1.0 / top
        dec[pos] = v
    return monthly_holdings(panel, dec, SECTORS)


class OracleT08(Strategy):
    """The draft's T08 written as a Strategy (plain code above), honest or fitted on the whole sample."""
    name = "oracle_t08"
    defaults = {"sectors": SECTORS, "top": 3, "training": "expanding", "first_refit_year": 2003,
                "whole_sample": False}

    @property
    def symbols(self):
        return list(SECTORS)

    def weights(self, panel):
        p = self.params
        return t08_oracle(panel, p["sectors"], p["top"], training=p["training"],
                          first_refit_year=p["first_refit_year"], whole_sample=p["whole_sample"])


def sector_panel(start="1998-12-22", end="2007-12-31", seed=0, kind="random", deltas=None) -> Panel:
    """Nine sector funds plus SPY (the benchmark, flat). kind "random": independent daily returns; "identical": the
    nine funds move together; "offsets": month-end closes with monthly returns common(m) + deltas[i] (every session
    of a month at that month's closing level)."""
    sess = cal.sessions(start, end)
    g = rng(seed)
    n = len(sess)
    if kind == "random":
        c = 40.0 * np.cumprod(1 + g.normal(0.0004, 0.012, (n, 9)), axis=0)
    elif kind == "identical":
        c = np.repeat(40.0 * np.cumprod(1 + g.normal(0.0004, 0.012, (n, 1)), axis=0), 9, axis=1)
    else:
        months = sess.to_period("M")
        uniq = list(months.unique())
        common = g.normal(0.005, 0.04, len(uniq))
        level = np.full(9, 50.0)
        c = np.empty((n, 9))
        for q, m in enumerate(uniq):
            if q > 0:
                level = level * (1.0 + common[q] + np.asarray(deltas))
            c[months == m] = level
    o = np.vstack([c[:1], c[:-1]]) * (1 + g.normal(0.0, 0.002, (n, 9)))
    opens = {s: o[:, i] for i, s in enumerate(SECTORS)}
    closes = {s: c[:, i] for i, s in enumerate(SECTORS)}
    opens["SPY"] = closes["SPY"] = np.full(n, 100.0)
    return panel_from_prices(sess, opens, closes)


def picks_of(out, panel: Panel) -> dict:
    """{holding month: the sectors with weight on its first session's day segment}."""
    wd = out[1].reindex(columns=SECTORS, fill_value=0.0)
    months = panel.sessions.to_period("M")
    res = {}
    for m in months.unique():
        i = int(np.flatnonzero(months == m)[0])
        row = wd.iloc[i]
        res[m] = sorted(s for s in SECTORS if row[s] != 0)
    return res


@pytest.mark.parametrize("params", [T08, T08_TOP2, T08_ROLL, {**T08, "sectors": SECTORS[::-1]}])
def test_t08_matches_the_draft_on_random_prices(params):
    # T08 l.68-93 against the plain code on nine years of random sector prices: refits each December from 2003 on
    # the expanding or rolling-60 window, forecasts from the previous December's refit (December's own forecast
    # too), the `top` largest at 1/top each, held from the next month's first open to the open after.
    p = sector_panel()
    want = t08_oracle(p, params["sectors"], params["top"], training=params["training"])
    out = daily("sector_combination_forecast", **params).weights(p)
    check_frames(out, p, f"T08 random {params}")
    check_weights(out, want, SECTORS, f"T08 random {params}")
    assert not col(out[0], "SPY").any() and not col(out[1], "SPY").any()


def test_t08_the_random_test_separates_the_readings_that_matter():
    # The test above has power: on its panel the rolling window, the December rule and a whole-sample fit each
    # change some month's pick.
    p = sector_panel()
    base = t08_picks(p)
    roll = t08_picks(p, training="rolling60")
    latest = t08_picks(p, december="latest")
    whole = t08_picks(p, whole_sample=True)
    sess = p.sessions
    assert sum(base[k] != roll[k] for k in base) >= 5
    assert any(base[k] != latest[k] for k in base if sess[k].month == 12)
    assert sum(base[k] != whole[k] for k in base) >= 5


def test_t08_first_refit_uses_fifty_nine_pairs_and_the_first_holding_is_february_2004():
    # T08 l.76-78: "expanding: every target month from February 1999 to December Y; ... The first refit (end of 2003)
    # uses 59 pairs per regression." l.86-87: "First holding: February 2004 (from the forecast at the end of January
    # 2004). Before that, cash." So nothing is held before day[2004-02-02], the night into it holds nothing, and
    # from then on the whole capital is in three sectors.
    p = sector_panel(end="2005-06-30")
    me, months, R = month_returns(p, SECTORS)
    k03 = months.index(pd.Period("2003-12", "M"))
    assert sum(1 for t in range(1, k03 + 1) if np.isfinite(R[t - 1]).all() and np.isfinite(R[t]).all()) == 59
    out = daily("sector_combination_forecast", **T08).weights(p)
    wn, wd = (w.reindex(columns=SECTORS, fill_value=0.0) for w in out)
    assert not wd.loc[:"2004-01-30"].to_numpy().any() and not wn.loc[:"2004-02-02"].to_numpy().any()
    assert wd.loc["2004-02-02"].sum() == pytest.approx(1.0) and (wd.loc["2004-02-02"] > 0).sum() == 3
    check_weights(out, t08_oracle(p), SECTORS, "T08 first holding")
    # the first refit year is read as given: from 2005 the first holding is February 2006
    q = sector_panel(end="2006-12-29")
    out = daily("sector_combination_forecast", **{**T08, "first_refit_year": 2005}).weights(q)
    wd = out[1].reindex(columns=SECTORS, fill_value=0.0)
    assert not wd.loc[:"2006-01-31"].to_numpy().any() and wd.loc["2006-02-01"].sum() == pytest.approx(1.0)
    check_weights(out, t08_oracle(q, first_refit_year=2005), SECTORS, "T08 first refit 2005")


def test_t08_ties_go_to_the_order_of_the_sectors_parameter():
    # T08 l.84: "ties broken by the order of `sectors`". When the nine funds move together every regression is the
    # same, so all nine forecasts are equal every month: the pick is the first three of the list (XLB, XLE, XLF),
    # the first two for the top-2 neighbour, and XLY, XLV, XLU with the list reversed.
    p = sector_panel(end="2005-06-30", kind="identical")
    for params, want in ((T08, ["XLB", "XLE", "XLF"]), (T08_TOP2, ["XLB", "XLE"]),
                         ({**T08, "sectors": SECTORS[::-1]}, ["XLU", "XLV", "XLY"])):
        got = picks_of(daily("sector_combination_forecast", **params).weights(p), p)
        held_months = [m for m in got if m >= pd.Period("2004-02", "M")]
        assert held_months and all(got[m] == sorted(want) for m in held_months), (params, {str(m): got[m] for m in held_months[:3]})


def test_t08_holds_the_three_highest_forecasts():
    # T08 l.82-84. When each sector's monthly return is a common return plus its own constant (deltas below), every
    # regression has the same slope b and f_i = const + delta_i: the forecasts rank the sectors by delta, so the
    # pick is XLF (0.007), XLK (0.0065) and XLY (0.0055) every month (XLF and XLK for the top-2 neighbour), each at
    # 1/3, and a sector that stays in the pick does not trade (l.86).
    deltas = [0.004, 0.000, 0.007, 0.001, 0.0065, 0.002, 0.003, 0.005, 0.0055]
    p = sector_panel(end="2006-12-29", kind="offsets", deltas=deltas)
    assert all(v == ["XLF", "XLK", "XLY"] for v in t08_picks(p).values())
    out = daily("sector_combination_forecast", **T08).weights(p)
    wn, wd = (w.reindex(columns=SECTORS, fill_value=0.0) for w in out)
    after_ = wd.loc["2004-02-02":]
    assert np.allclose(after_[["XLF", "XLK", "XLY"]].to_numpy(), 1 / 3) and not after_.drop(
        columns=["XLF", "XLK", "XLY"]).to_numpy().any()
    assert np.allclose(wn.loc["2004-02-03":, ["XLF", "XLK", "XLY"]].to_numpy(), 1 / 3)
    got = picks_of(daily("sector_combination_forecast", **T08_TOP2).weights(p), p)
    assert all(got[m] == ["XLF", "XLK"] for m in got if m >= pd.Period("2004-02", "M"))


def test_t08_a_missing_month_end_close_leaves_its_pairs_out():
    # T08 l.93: "a pair with a missing return is left out of its regression". XLK's close of 2001-06-29 (a
    # month-end) is missing: its returns of June and July 2001 cannot be computed, so every pair that uses them is
    # left out of the refits (each regression keeps its other pairs); no forecast month is affected directly.
    p = sector_panel(end="2007-12-31", seed=2)
    for f in ("c", "raw_c"):
        p.fields[f].loc[d("2001-06-29"), "XLK"] = np.nan
    want = t08_oracle(p)
    clean = sector_panel(end="2007-12-31", seed=2)
    assert picks_of(want, p) != picks_of(t08_oracle(clean), clean)        # the missing pairs matter here
    check_weights(daily("sector_combination_forecast", **T08).weights(p), want, SECTORS, "T08 missing close")


def test_t08_is_strict_and_passes_the_look_ahead_test():
    # T08 l.89-91: "every fit and forecast uses closes up to the decision's own month-end close; the order goes to
    # the next opening auction. The look-ahead test (G0) scrambles everything after a decision and should see no
    # change". Tried at the sessions around each December and January end (refits and the forecasts that use
    # them), then at the lab's random dates.
    p = sector_panel(end="2006-12-29", seed=1)
    rule = daily("sector_combination_forecast", **T08)
    assert not getattr(rule, "near_close_proxy", False)
    sess = p.sessions
    mp = cal.month_positions(sess)
    marks = [i for i in np.flatnonzero((mp["from_end"].to_numpy() == 1) | (mp["from_start"].to_numpy() == 1))
             if sess[i].month in (12, 1) and sess[i].year >= 2004]
    assert daily_lookahead(rule, p, positions=near(p, marks, width=0)) == []
    assert daily_leak.check(rule, p)["ok"]
    assert daily_leak.check(daily("sector_combination_forecast", **T08_ROLL), p)["ok"]


def test_t08_a_copy_fitted_on_the_whole_sample_is_caught_by_the_look_ahead_test():
    # README l.67-68: "The implementer should add a planted-look-ahead unit test (the same model fitted on the whole
    # sample) and confirm that G0 catches it." The plain-code model (OracleT08) is first shown to be the class (same
    # weights) and to pass the lab's look-ahead test; the same model with its coefficients fitted once on every
    # pair of the panel must fail it.
    p = sector_panel(end="2006-12-29", seed=1)
    honest, leaky = OracleT08(), OracleT08(whole_sample=True)
    check_weights(daily("sector_combination_forecast", **T08).weights(p), honest.weights(p), SECTORS,
                  "T08 class against the plain code")
    assert daily_leak.check(honest, p)["ok"]
    res = daily_leak.check(leaky, p)
    assert not res["ok"], "a model fitted on the whole sample passed the look-ahead test"
    assert any("change" in f or "depend" in f for f in res["failures"])


@pytest.mark.parametrize("params", [T08, T08_TOP2])
def test_t08_twin_holds_random_sectors_on_the_same_schedule(params):
    # T08 l.99-100: "Each twin replaces every month's pick with `top` sectors drawn uniformly without replacement
    # from the nine, from February 2004, and keeps the weights and the holding dates." Checked: nothing before
    # February 2004; from then every month holds `top` different sectors at 1/top each from its first open to the
    # next month's first open; across months and twins each sector is held top/9 of the time.
    p = sector_panel(end="2006-12-29", seed=1)
    rule = daily("sector_combination_forecast", **params)
    top = params["top"]
    sess = p.sessions
    months = sess.to_period("M")
    firsts = {m: int(np.flatnonzero(months == m)[0]) for m in months.unique()}
    count, total, distinct = Counter(), 0, set()
    for seed in range(60):
        tn, td = (w.reindex(columns=SECTORS, fill_value=0.0) for w in rule.null_weights(p, rng(seed)))
        assert tn.index.equals(sess) and td.index.equals(sess)
        seq = []
        for m, i in firsts.items():
            j = firsts.get(m + 1, len(sess))
            block = td.iloc[i:j].to_numpy()
            assert np.allclose(block, block[0]), f"seed {seed}: weights change inside {m}"
            assert np.allclose(tn.iloc[i + 1:min(j + 1, len(sess))].to_numpy(), block[0]), (seed, str(m))
            if m < pd.Period("2004-02", "M"):
                assert not block[0].any(), f"seed {seed}: the twin holds something in {m}"
                continue
            picked = [SECTORS[q] for q in np.flatnonzero(block[0])]
            assert len(picked) == top and np.allclose(block[0][block[0] > 0], 1.0 / top), (seed, str(m), block[0])
            count.update(picked)
            total += top
            seq.append(tuple(picked))
        distinct.add(tuple(seq))
    for s in SECTORS:
        assert abs(count[s] / total - 1 / 9) < 0.025, (s, count[s], total)
    assert len(distinct) == 60


# =================================================================================== all drafts
# The interface fixed by the drafts' headers: qlab.strategies.incubator.make(name, params) with each draft's
# `strategy:` and `params:`; each neighbour's params on top of the baseline's (qlab.research.runner.make_strategy).
DRAFTS = [
    ("T01", "risk_control_relevering", T01, [T01_TEN, T01_LAG2], {"SPY"}, False, "custom"),
    ("T02", "foreign_night_after_us_fall", T02, [T02_EEM, T02_TWO], {"EFA", "SPY"}, True, "custom"),
    ("T03", "mid_month_payday", T03, [T03_TWO], {"SPY"}, False, "custom"),
    ("T04", "tax_date_settlement_window", T04, [T04_EXTRA, T04_CORP], {"SPY"}, False, "custom"),
    ("T05", "vix_settlement_day", T05, [T05_TWO], {"SPY"}, False, "custom"),
    ("T06", "lunar_new_moon_window", T06, [T06_EEM, T06_TWO], {"SPY"}, False, "shift"),
    ("T07", "cross_asset_vote", T07, [T07_CASH], {"SPY", "IEF", "LQD"}, False, "custom"),
    ("T08", "sector_combination_forecast", T08, [T08_TOP2, T08_ROLL], set(SECTORS), False, "custom"),
]


@pytest.mark.parametrize("draft, name, params, neighbours, symbols, near_close, twin", DRAFTS,
                         ids=[x[0] for x in DRAFTS])
def test_each_draft_builds_from_its_header(draft, name, params, neighbours, symbols, near_close, twin):
    # Each draft's header: `strategy:` and `params:` (l.8-15 or so), the neighbours' `params:`, `'null':` (custom
    # or shift), and the symbols its rules name: T02 l.78 ("the class lists EFA and SPY"), T07 l.75-76 (the test
    # starts on the first date "all three funds" have data, so LQD is listed with SPY and IEF), T08 l.10 (the nine
    # sectors; SPY is only the benchmark, l.18-19). Only T02 declares the near-close stand-in (T02 l.75-77).
    # An unknown setting is refused (base.Strategy).
    rule = daily(name, **params)
    assert isinstance(rule, Strategy)
    got = set(rule.symbols)
    if draft == "T08":
        assert set(SECTORS) <= got <= set(SECTORS) | {"SPY"}, got
    else:
        assert got == symbols, (draft, got)
    assert bool(getattr(rule, "near_close_proxy", False)) is near_close
    for nb in neighbours:
        r2 = daily(name, **nb)
        if draft in ("T02",) and nb["foreign"] == "EEM":
            assert set(r2.symbols) == {"EEM", "SPY"}
        if draft == "T06" and nb["symbol"] == "EEM":
            assert set(r2.symbols) == {"EEM"}
    with pytest.raises(ValueError):
        daily(name, **{**params, "not_a_setting": 1})
    if draft == "T08":
        p = sector_panel(end="2005-06-30")
    elif draft == "T07":
        p = t07_random(end="2004-12-31")
    else:
        p = flat("2018-01-02", "2019-12-31", symbols=("SPY", "EFA", "EEM"))
    tw = rule.null_weights(p, rng(0))
    assert (tw is None) == (twin == "shift"), (draft, type(tw))
