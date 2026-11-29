"""Slate 2, daily drafts S01 to S06 and S08, as classes. PAPER research only.

Each class is one draft from research/drafts/slate-2/, written to the letter of the draft and of
research/CONVENTIONS.md. Nothing here has been run on real prices. Where a draft left a choice open,
the choice is recorded in research/drafts/slate-2/RECONCILIATION.md.

Every rule is calendar-driven (S03 also reads the announcement session's own close, after it).
All are strict: none reads the close of the session before a night segment.

Registration: the classes are added to incubator.REGISTRY at the bottom of this file, and incubator
imports this module at its own bottom, so either module can be imported first.
"""
from __future__ import annotations

import logging
from collections import Counter
from functools import lru_cache

import numpy as np
import pandas as pd

from .. import cal
from ..data.panel import Panel
from . import incubator as _inc
from .base import Strategy

log = logging.getLogger(__name__)

QUARTERLY_MONTHS = (3, 6, 9, 12)


# ------------------------------------------------------------------------------ helpers
@lru_cache(maxsize=1)
def _all_sessions() -> pd.DatetimeIndex:
    """Every session of the lab's calendar, from its first to its last."""
    return cal.sessions("1990-01-01", "2100-01-01")


def _symbol(rule: str, value) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{rule}: symbol must be a ticker, not {value!r}")
    return value


def _whole(rule: str, name: str, value, low: int) -> int:
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, np.integer)) or value < low:
        raise ValueError(f"{rule}: {name} must be a whole number of at least {low}, not {value!r}")
    return int(value)


def _one_of(rule: str, name: str, value, allowed) -> str:
    if not isinstance(value, str) or value not in allowed:
        raise ValueError(f"{rule}: {name} must be one of {list(allowed)}, not {value!r}")
    return value


def _positions(index: pd.DatetimeIndex, dates) -> np.ndarray:
    """Positions in `index` of the dates that are in it (others dropped)."""
    pos = index.get_indexer(pd.DatetimeIndex(dates))
    return pos[pos >= 0]


def _mask(sessions: pd.DatetimeIndex, dates) -> np.ndarray:
    return np.asarray(sessions.isin(pd.DatetimeIndex(dates)))


def _segments(wn: np.ndarray, wd: np.ndarray) -> np.ndarray:
    """Night(t0), day(t0), night(t1), ... as one vector."""
    seg = np.empty(2 * len(wn))
    seg[0::2], seg[1::2] = wn, wd
    return seg


def _runs(held: np.ndarray) -> list[tuple[int, int]]:
    """(first, last) segment index of each run of consecutive held segments."""
    h = np.concatenate([[False], held, [False]])
    edges = np.flatnonzero(h[1:] != h[:-1])
    return [(int(a), int(b) - 1) for a, b in zip(edges[0::2], edges[1::2])]


class _OneFundDaily(Strategy):
    @property
    def symbols(self):
        return [self.params["symbol"]]

    def _frames(self, panel: Panel, night: np.ndarray, day: np.ndarray):
        wn, wd = self._zeros(panel)
        sym = self.params["symbol"]
        wn[sym] = np.asarray(night, dtype=float)
        wd[sym] = np.asarray(day, dtype=float)
        return wn, wd


# ------------------------------------------------------------------------------ S01
class ExpirationMorningDrift(_OneFundDaily):
    """Draft S01: own the fund from the close before each monthly option expiration F to the
    opening auction of F (night[F] only). F is cal.opex_days. months: all, or non_quarterly."""
    name = "expiration_morning_drift"
    defaults = {"symbol": "SPY", "months": "all"}

    def __init__(self, **params):
        super().__init__(**params)
        _symbol(self.name, self.params["symbol"])
        _one_of(self.name, "months", self.params["months"], ("all", "non_quarterly"))

    def _opex(self, panel: Panel) -> pd.DatetimeIndex:
        opex = cal.opex_days(panel.sessions[0], panel.sessions[-1])
        return opex[opex.isin(panel.sessions)]

    def _held(self, panel: Panel) -> pd.DatetimeIndex:
        opex = self._opex(panel)
        if self.params["months"] == "non_quarterly":
            opex = opex[~opex.month.isin(QUARTERLY_MONTHS)]
        return opex

    def weights(self, panel):
        night = _mask(panel.sessions, self._held(panel))
        return self._frames(panel, night, np.zeros(len(night)))

    def null_weights(self, panel, rng):
        """Twin: each trade's night moved to another session of the same year and weekday whose
        previous session is the previous calendar day, not an expiration, a scheduled CPI or
        payrolls release, or a scheduled FOMC announcement. Drawn without replacement."""
        sess = panel.sessions
        T = len(sess)
        held = _mask(sess, self._held(panel))
        bad = (_mask(sess, cal.opex_days(sess[0], sess[-1])) | _mask(sess, _inc.load_macro_dates(("CPI", "EMPSIT")))
               | _mask(sess, _inc.load_fomc_dates()))
        one_night = cal.calendar_days_since_previous(sess) == 1
        one_night[0] = False
        ok = one_night & ~bad
        year, weekday = np.asarray(sess.year), np.asarray(sess.weekday)
        night = np.zeros(T)
        want = Counter(zip(year[held].tolist(), weekday[held].tolist()))
        for (y, w), n in sorted(want.items()):
            pool = np.flatnonzero(ok & (year == y) & (weekday == w))
            take = min(n, len(pool))
            if take < n:
                log.warning("%s twin: only %d ordinary sessions for %d trades (year %d, weekday %d)",
                            self.name, len(pool), n, y, w)
            night[rng.choice(pool, size=take, replace=False)] = 1.0
        return self._frames(panel, night, np.zeros(T))


# ------------------------------------------------------------------------------ S02
class FomcCycle(_OneFundDaily):
    """Draft S02: own the fund in the even weeks of the FOMC cycle (days counted in sessions).

    k(s) = sessions since the latest scheduled announcement session at or before s; j(s) = sessions
    until the next one after s. Week 0 = j == 1 or k in 0..3; week 2 = k 9..13; week 4 = k 19..23;
    week 6 = k 29..33. Held sessions have night and day weight 1. Calendar counts use the whole
    exchange calendar, so a panel that starts late counts from the same announcements."""
    name = "fomc_cycle"
    defaults = {"symbol": "SPY", "weeks": (0, 2, 4, 6)}

    def __init__(self, **params):
        super().__init__(**params)
        _symbol(self.name, self.params["symbol"])
        weeks = self.params["weeks"]
        if (isinstance(weeks, (str, bytes)) or not len(weeks) or len(set(weeks)) != len(weeks)
                or any(isinstance(w, (bool, np.bool_)) or w not in (0, 2, 4, 6) for w in weeks)):
            raise ValueError(f"{self.name}: weeks must be a non-empty list drawn from 0, 2, 4, 6, not {weeks!r}")

    def _held_full(self) -> np.ndarray:
        full = _all_sessions()
        ann = np.sort(_positions(full, _inc.load_fomc_dates()))
        idx = np.arange(len(full))
        after = np.searchsorted(ann, idx, side="right")              # announcements at or before s
        k = np.where(after > 0, idx - ann[np.maximum(after - 1, 0)], -1)
        nxt = np.searchsorted(ann, idx, side="right")                # first announcement after s
        j = np.where(nxt < len(ann), ann[np.minimum(nxt, len(ann) - 1)] - idx, -1)
        held = np.zeros(len(full), dtype=bool)
        for w in self.params["weeks"]:
            if w == 0:
                held |= (j == 1) | ((k >= 0) & (k <= 3))
            else:
                held |= (k >= 5 * w - 1) & (k <= 5 * w + 3)
        return held

    def weights(self, panel):
        full = _all_sessions()
        held = pd.Series(self._held_full(), index=full).reindex(panel.sessions).fillna(False).to_numpy(bool)
        return self._frames(panel, held, held)


# ------------------------------------------------------------------------------ S03
class PostFomcBondDrift(_OneFundDaily):
    """Draft S03: after a scheduled FOMC announcement session A on which the fund's total return was
    positive, own it from the open of A+1 to the close of A+H (day weights A+1..A+H, night weights
    A+2..A+H; overlapping windows are the union)."""
    name = "post_fomc_bond_drift"
    defaults = {"symbol": "TLT", "hold_sessions": 15}

    def __init__(self, **params):
        super().__init__(**params)
        _symbol(self.name, self.params["symbol"])
        _whole(self.name, "hold_sessions", self.params["hold_sessions"], 1)

    def _announcements(self, panel: Panel) -> np.ndarray:
        """Positions of scheduled announcements that have a previous and a next session in the panel."""
        pos = _positions(panel.sessions, _inc.load_fomc_dates())
        return np.sort(pos[(pos >= 1) & (pos <= len(panel.sessions) - 2)])

    def _on(self, panel: Panel, pos: np.ndarray) -> np.ndarray:
        c = panel.fields["c"][self.params["symbol"]].to_numpy(dtype=float)
        with np.errstate(invalid="ignore", divide="ignore"):
            r = c[pos] / c[pos - 1] - 1.0
        return pos[np.nan_to_num(r, nan=0.0) > 0]            # zero or missing is off

    def _build(self, panel: Panel, starts: np.ndarray):
        T, H = len(panel.sessions), int(self.params["hold_sessions"])
        night, day = np.zeros(T), np.zeros(T)
        for a in starts:
            day[a + 1:min(a + H, T - 1) + 1] = 1.0
            night[a + 2:min(a + H, T - 1) + 1] = 1.0
        return self._frames(panel, night, day)

    def weights(self, panel):
        return self._build(panel, self._on(panel, self._announcements(panel)))

    def null_weights(self, panel, rng):
        """Twin: per calendar year, as many announcements as the rule used, drawn without replacement
        from that year's announcements (the rule's own are in the pool), same windows."""
        pool = self._announcements(panel)
        on = self._on(panel, pool)
        years = np.asarray(panel.sessions.year)
        picked = []
        for y in sorted(set(years[on].tolist())):
            n = int((years[on] == y).sum())
            in_year = pool[years[pool] == y]
            picked.extend(rng.choice(in_year, size=n, replace=False).tolist())
        return self._build(panel, np.array(sorted(picked), dtype=int))


# ------------------------------------------------------------------------------ S04 and S08
class PreReleaseRunUp(_OneFundDaily):
    """Drafts S04 and S08: own the fund in the `lead` sessions ending with P(D), the last session before a
    scheduled CPI / payrolls release date D, then (exit "open") also through the release night, sold at
    the open of N(D); or (exit "close") sold at the close of P(D) and never holding a release night.

    P(D) = last session strictly before D, N(D) = first session on or after D (so a release on a closed
    day maps to the Thursday before and the Monday after). Sessions are taken from the whole calendar."""
    name = "pre_release_run_up"
    defaults = {"symbol": "SPY", "reports": "CPI,EMPSIT", "lead": 1, "exit": "open"}

    def __init__(self, **params):
        super().__init__(**params)
        _symbol(self.name, self.params["symbol"])
        _whole(self.name, "lead", self.params["lead"], 1)
        _one_of(self.name, "exit", self.params["exit"], ("open", "close"))
        self._reports()

    def _reports(self) -> tuple:
        rep = self.params["reports"]
        reports = tuple(r.strip() for r in rep.split(",")) if isinstance(rep, str) else tuple(rep)
        unknown = set(reports) - {"CPI", "EMPSIT"}
        if unknown or not reports or "" in reports:
            raise ValueError(f"{self.name}: unknown report name(s) {sorted(unknown)}; known: CPI, EMPSIT")
        return reports

    @staticmethod
    def _release_positions(reports, panel: Panel, lead: int):
        """(run-up mask, release-night mask) on the panel's sessions for these reports."""
        full = _all_sessions()
        dates = _inc.load_macro_dates(reports)
        n_pos = full.searchsorted(dates, side="left")
        keep = (n_pos < len(full)) & (n_pos >= 1)
        n_pos = n_pos[keep]
        runup = np.zeros(len(panel.sessions), dtype=bool)
        nights = np.zeros(len(panel.sessions), dtype=bool)
        for k in range(lead):
            p = full[n_pos - 1 - k] if k == 0 else full[np.maximum(n_pos - 1 - k, 0)]
            runup[_positions(panel.sessions, p)] = True
        nights[_positions(panel.sessions, full[n_pos])] = True
        return runup, nights

    def _masks(self, panel: Panel):
        return self._release_positions(self._reports(), panel, int(self.params["lead"]))

    def weights(self, panel):
        runup, nights = self._masks(panel)
        if self.params["exit"] == "open":
            return self._frames(panel, runup | nights, runup)
        return self._frames(panel, runup & ~nights, runup)

    def null_weights(self, panel, rng):
        """Twin: each trade (run of consecutive held segments) is placed, with the same segment shape, at
        a start session of the same calendar year whose touched sessions are all ordinary (not a release
        session N(D) of either report, not in the run's own run-ups, not a scheduled FOMC session). Twin
        trades may not overlap or touch; a draw that would is redrawn, at most 100 times, then skipped."""
        sym = self.params["symbol"]
        wn, wd = self.weights(panel)
        T = len(panel.sessions)
        seg = _segments(wn[sym].to_numpy(), wd[sym].to_numpy()) > 0
        runs = _runs(seg)
        runup, _ = self._masks(panel)
        _, all_nights = self._release_positions(("CPI", "EMPSIT"), panel, 1)
        bad = runup | all_nights | _mask(panel.sessions, _inc.load_fomc_dates())
        bad_cum = np.concatenate([[0], np.cumsum(bad)])
        years = np.asarray(panel.sessions.year)
        taken = np.zeros(2 * T + 2, dtype=bool)         # segment index + 1, with a gap on each side
        out = np.zeros(2 * T)
        cand_cache: dict = {}
        skipped = 0
        for a, b in runs:
            kind, length = a % 2, b - a
            span = (b // 2) - (a // 2)                   # extra sessions touched
            key = (kind, length, span)
            if key not in cand_cache:
                starts = np.arange(0, T - span)
                good = (bad_cum[starts + span + 1] - bad_cum[starts]) == 0
                good &= (2 * starts + kind + length) < 2 * T
                cand_cache[key] = starts[good]
            cand = cand_cache[key]
            y = years[a // 2]
            pool = cand[years[cand] == y]
            if len(pool) == 0:
                skipped += 1
                continue
            for _ in range(100):
                s = int(pool[rng.integers(len(pool))])
                lo = 2 * s + kind
                hi = lo + length
                if not taken[lo:hi + 3].any():           # slots lo-1 .. hi+1 in the shifted index
                    taken[lo + 1:hi + 2] = True
                    out[lo:hi + 1] = 1.0
                    break
            else:
                skipped += 1
        if skipped:
            log.warning("%s twin: %d of %d trades found no place and were skipped", self.name, skipped, len(runs))
        return self._frames(panel, out[0::2], out[1::2])


# ------------------------------------------------------------------------------ S05
class Sector52WeekHigh(Strategy):
    """Draft S05: at each month-end close rank the funds by raw close / highest raw high of the last
    `lookback` sessions, pick the `top`, and hold each month's pick as a cohort for `hold_months`
    months, each cohort carrying 1 / hold_months of capital split equally over its funds.

    A cohort's day weights run from the first session after the month-end up to (not including) the
    first session of month M+1+hold_months; its night weights from the second session through that
    session's night. The raw high is h x raw_c / c on the same session."""
    name = "sector_52_week_high"
    defaults = {"sectors": ("XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"),
                "top": 3, "lookback": 252, "hold_months": 6}

    def __init__(self, **params):
        super().__init__(**params)
        p = self.params
        s = p["sectors"]
        if isinstance(s, (str, bytes)) or not len(s) or len(set(s)) != len(s) or not all(isinstance(x, str) for x in s):
            raise ValueError(f"{self.name}: sectors must be a list of distinct tickers, not {s!r}")
        _whole(self.name, "top", p["top"], 1)
        if p["top"] > len(s):
            raise ValueError(f"{self.name}: top ({p['top']}) is more than the {len(s)} sectors")
        _whole(self.name, "lookback", p["lookback"], 1)
        _whole(self.name, "hold_months", p["hold_months"], 1)

    @property
    def symbols(self):
        return list(self.params["sectors"])

    def _month_ends(self, panel: Panel) -> np.ndarray:
        return np.flatnonzero((cal.month_positions(panel.sessions)["from_end"] == 1).to_numpy())

    def _picks(self, panel: Panel) -> dict:
        """{index of the month-end in the month-end list: the picked columns}, only where every fund's
        nearness is defined."""
        syms, L = self.symbols, int(self.params["lookback"])
        rawc = panel.fields["raw_c"][syms]
        raw_high = panel.fields["h"][syms] * rawc / panel.fields["c"][syms]
        near = (rawc / raw_high.rolling(L, min_periods=L).max()).to_numpy(dtype=float)
        out = {}
        for i, p in enumerate(self._month_ends(panel)):
            v = near[p]
            if np.isfinite(v).all():
                out[i] = np.argsort(-v, kind="stable")[:int(self.params["top"])].tolist()   # ties: list order
        return out

    def _build(self, panel: Panel, picks: dict):
        T, N = len(panel.sessions), len(self.symbols)
        me = self._month_ends(panel)
        hold, top = int(self.params["hold_months"]), int(self.params["top"])
        wn, wd = np.zeros((T, N)), np.zeros((T, N))
        w = 1.0 / (hold * top)
        for i, cols in picks.items():
            a = me[i] + 1
            if a >= T:
                continue
            e = me[i + hold] + 1 if i + hold < len(me) else T
            wd[a:min(e, T), cols] += w
            wn[a + 1:min(e + 1, T), cols] += w
        idx = panel.sessions
        return pd.DataFrame(wn, index=idx, columns=self.symbols), pd.DataFrame(wd, index=idx, columns=self.symbols)

    def weights(self, panel):
        return self._build(panel, self._picks(panel))

    def null_weights(self, panel, rng):
        """Twin: every month's pick replaced by `top` funds drawn without replacement; months, cohorts,
        holding and weights unchanged."""
        picks = {i: rng.choice(len(self.symbols), size=int(self.params["top"]), replace=False).tolist()
                 for i in self._picks(panel)}
        return self._build(panel, picks)


# ------------------------------------------------------------------------------ S06
class PreFomcBond(_OneFundDaily):
    """Draft S06: own the fund in the session A-1 before a scheduled FOMC announcement session A: night[A-1]
    and day[A-1] (exit "close"), plus night[A] (exit "open")."""
    name = "pre_fomc_bond"
    defaults = {"symbol": "TLT", "exit": "close"}

    def __init__(self, **params):
        super().__init__(**params)
        _symbol(self.name, self.params["symbol"])
        _one_of(self.name, "exit", self.params["exit"], ("close", "open"))

    def _before(self, panel: Panel):
        """(positions of A-1, positions of A) on the panel; A is looked up on the whole calendar, so the
        session before an announcement that is not yet in the panel still counts."""
        full = _all_sessions()
        a = np.sort(_positions(full, _inc.load_fomc_dates()))
        a = a[a >= 1]
        pre = pd.Series(np.arange(len(panel.sessions)), index=panel.sessions).reindex(full[a - 1])
        ann = pd.Series(np.arange(len(panel.sessions)), index=panel.sessions).reindex(full[a])
        keep = pre.notna().to_numpy()
        return pre.to_numpy()[keep].astype(int), ann.to_numpy()[keep]

    def _build(self, panel: Panel, starts: np.ndarray):
        T = len(panel.sessions)
        night, day = np.zeros(T), np.zeros(T)
        night[starts] = day[starts] = 1.0
        if self.params["exit"] == "open":
            nxt = starts + 1
            night[nxt[nxt < T]] = 1.0
        return self._frames(panel, night, day)

    def weights(self, panel):
        pre, _ = self._before(panel)
        return self._build(panel, pre)

    def null_weights(self, panel, rng):
        """Twin: per trade, a session of the trade's year with the same month-end status (one of the last
        three sessions of its month, or not), ordinary (not an announcement, not the session before one,
        not a scheduled CPI / payrolls release session; for exit "open" the next session also ordinary).
        Drawn without replacement within year and status."""
        sess = panel.sessions
        T = len(sess)
        pre, _ = self._before(panel)
        bad = _mask(sess, _inc.load_fomc_dates()) | _mask(sess, _inc.load_macro_dates(("CPI", "EMPSIT")))
        bad[pre] = True
        ok = ~bad
        if self.params["exit"] == "open":
            ok = ok & np.r_[~bad[1:], False]
        month_end = (cal.month_positions(sess)["from_end"] <= 3).to_numpy()
        year = np.asarray(sess.year)
        starts = []
        for (y, m), n in sorted(Counter(zip(year[pre].tolist(), month_end[pre].tolist())).items()):
            pool = np.flatnonzero(ok & (year == y) & (month_end == m))
            take = min(n, len(pool))
            if take < n:
                log.warning("%s twin: only %d ordinary sessions for %d trades (year %d)", self.name, len(pool), n, y)
            starts.extend(rng.choice(pool, size=take, replace=False).tolist())
        return self._build(panel, np.array(sorted(starts), dtype=int))


SLATE2 = (ExpirationMorningDrift, FomcCycle, PostFomcBondDrift, PreReleaseRunUp, Sector52WeekHigh, PreFomcBond)
_inc.REGISTRY.update({cls.name: cls for cls in SLATE2})


# Slate 3 (2026-11-29) imports the helpers above; importing it from here keeps every import order working.
from . import slate3  # noqa: E402,F401
