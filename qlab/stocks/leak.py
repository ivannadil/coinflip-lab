"""Look-ahead test for stock rules (section 3 of research/CONVENTIONS-STOCKS.md). Paper research only.

A decision point is (day d, bar b), where W[d, b] is decided at the start of bar b, or (day d, the close), where
N[d] is decided at 15:45 (12:45 on an early close). For a point it corrupts, in a working copy of the panel,
everything the decision may not know:

    (d, b)       bars b onward of day d; C, H, L, V, VW and day of day d; O[d] and night[d] when b = 0
    (d, close)   the bars of day d that end after the decision time (bar 12 of 13, or 25 of 26); C, H, L, V, VW and
                 day of day d
    both         every field of every later day (bars, daily bars, night, day, split, dividend, spin_value, U, rank,
                 sector), the funds' fields the same way, aux (closing values: VIX, rf) of day d and later, and the
                 per-key `known` flags beyond their read-ahead (exdate more than 5 sessions ahead, added and removed
                 more than 2)

U, rank, sector, the corporate actions of day d and earlier, the calendar flags in `known` and the per-key flags
within their read-ahead are never corrupted. The weights W and N up to and including the point must not change.
Each point is tried three times: scramble (prices and volumes multiplied by random factors from 0.5 to 1.5, returns
by factors of the opposite sign, and every event field flipped: a split where there was none and none where there
was one, U from 0 to 1 and back, a rank where there was none, another sector); blank (to NaN, volumes to 0, sectors
to -1: the live case, where the rest of the day does not exist yet); thin (a random half of the corrupted bars
blanked for all keys and funds together, the rest multiplied, the daily fields as in scramble).

Points: n_points random points (a third at the open, a third where the rule changes its holding, a third spread
over the day) plus the panel's last close; every point of deep_days days on which the rule holds something and of
idle_days days on which it holds nothing; and every point at which the rule's own weight changes (up to
max_change_points of them, drawn at random if there are more). Points 2 and 3 are done a day at a time on a short
panel, which is used only if the rule gives the same weights for that day on it as on the full panel: the 80
sessions before the day to 5 sessions after it (the page says "to the session after"; the 5 sessions make room for
the read-ahead of `known`, and every one of them is corrupted except what `known` may read; ENGINE-NOTES item L1),
then 400 sessions before it, then the full panel. Within a day the points are taken from the latest to the earliest
on one working copy, so each step corrupts a little more, exactly as the definition asks.
"""
from __future__ import annotations

import copy

import numpy as np
import pandas as pd

from . import engine
from .panel import BAR_COUNT_FIELDS, BAR_FIELDS, KEY_FIELDS, READ_AHEAD, FundRef, StockPanel

ATOL = 1e-12
HISTORY_SESSIONS = (80, 400)
AHEAD = max(READ_AHEAD.values())                # sessions after the day on the short panels
MODES = ("scramble", "blank", "thin")
CLOSE = -1                                      # the point "the close" of a day

STOCK_DAY_CLOSE = ("C", "H", "L", "V", "VW", "day")
STOCK_DAY_OPEN = ("O", "night")
FUND_DAY_CLOSE = ("C", "day")
FUND_DAY_OPEN = ("O", "night")
EVENTS = ("split", "dividend", "spin_value", "U", "rank", "sector")
RETURNS = ("night", "day")
COUNTS = (*BAR_COUNT_FIELDS, "V")


# ====================================================================================================== corrupting
def _spoil(part: np.ndarray, name: str, rng: np.random.Generator, mode: str) -> None:
    """Corrupt `part` (a writable window of one field) in place."""
    if part.size == 0:
        return
    if name in EVENTS or name.startswith("known:"):
        if mode == "blank":
            part[...] = -1 if name == "sector" else np.nan
        elif name == "split":
            part[...] = np.where(part == 1.0, 2.0, 1.0)
        elif name in ("dividend", "spin_value"):
            part[...] = np.where(part > 0, 0.0, 0.5)
        elif name == "rank":
            part[...] = np.where(np.isnan(part), rng.integers(1, 201, size=part.shape).astype(float), np.nan)
        elif name == "sector":
            part[...] = (part + 1 + rng.integers(1, 10, size=part.shape)) % 10 - 1
        else:                                               # U and the known flags: 0 <-> 1
            part[...] = np.where(part == 1.0, 0.0, 1.0)
        return
    if mode == "blank":
        part[...] = 0.0 if name in COUNTS else np.nan
        return
    factors = rng.uniform(0.5, 1.5, size=part.shape)
    part *= -factors if name in RETURNS else factors


def _spoil_bars(panel: StockPanel, where, rng: np.random.Generator, mode: str) -> None:
    """Corrupt the bars selected by `where` (an index over days and bars) of every key and every fund, in place.
    Thinning blanks a random half of those bars (the same bars for every key and fund) and multiplies the rest."""
    shape = panel.o[where].shape[:-1]                   # the selected (day, bar) slots
    gone = rng.random(shape) < 0.5 if mode == "thin" else None
    for name in BAR_FIELDS:
        _spoil_block(getattr(panel, name)[where], name, rng, mode, None if gone is None else gone[..., None])
    for fund in panel.ref.values():
        for name in FundRef.BAR:
            _spoil_block(getattr(fund, name)[where], name, rng, mode, gone)


def _spoil_block(part: np.ndarray, name: str, rng: np.random.Generator, mode: str, gone) -> None:
    """Corrupt one window of bars in place (`gone`: the bars thinning blanks)."""
    if part.size == 0:
        return
    blank = 0.0 if name in COUNTS else np.nan
    if mode == "blank":
        part[...] = blank
        return
    part *= rng.uniform(0.5, 1.5, size=part.shape)
    if gone is not None:
        part[np.broadcast_to(gone, part.shape)] = blank


def _spoil_day_fields(panel: StockPanel, d: int, stock_fields, fund_fields, rng, mode, aux: bool) -> None:
    for name in stock_fields:
        _spoil(getattr(panel, name)[d:d + 1], name, rng, mode)
    for fund in panel.ref.values():
        for name in fund_fields:
            _spoil(getattr(fund, name)[d:d + 1], name, rng, mode)
    if aux:
        for name, values in panel.aux.items():
            _spoil(values[d:d + 1], "aux", rng, mode)


def _spoil_later(panel: StockPanel, d: int, end: int, rng: np.random.Generator, mode: str) -> None:
    """Everything of days d+1 .. end-1 except what `known` may read ahead."""
    a = d + 1
    if a >= end:
        return
    _spoil_bars(panel, slice(a, end), rng, mode)
    for name in (*STOCK_DAY_CLOSE, *STOCK_DAY_OPEN, *EVENTS):
        _spoil(getattr(panel, name)[a:end], name, rng, mode)
    for fund in panel.ref.values():
        for name in FundRef.DAILY:
            _spoil(getattr(fund, name)[a:end], name, rng, mode)
    for name, values in panel.aux.items():
        _spoil(values[a:end], "aux", rng, mode)
    for name, limit in READ_AHEAD.items():
        if name in panel.known:
            _spoil(panel.known[name][d + limit + 1:end], "known:" + name, rng, mode)


def _restore(work: StockPanel, panel: StockPanel, a: int, b: int) -> None:
    """Put days a .. b-1 of the working copy back as they are on the panel."""
    for name in (*BAR_FIELDS, *KEY_FIELDS):
        getattr(work, name)[a:b] = getattr(panel, name)[a:b]
    for fund_name, fund in work.ref.items():
        for name in FundRef.FIELDS:
            getattr(fund, name)[a:b] = getattr(panel.ref[fund_name], name)[a:b]
    for target, source in ((work.known, panel.known), (work.aux, panel.aux)):
        for name in target:
            target[name][a:b] = source[name][a:b]


class _Walker:
    """Corrupts one working copy step by step for the points of one day, from the latest to the earliest."""

    def __init__(self, work: StockPanel, d: int, end: int, rng: np.random.Generator, mode: str):
        self.work, self.d, self.end, self.rng, self.mode = work, d, end, rng, mode
        self.first_bad = None                       # the first bar of day d corrupted so far
        self.opened = False

    def to(self, point: int) -> None:
        w, d = self.work, self.d
        if self.first_bad is None:
            _spoil_later(w, d, self.end, self.rng, self.mode)
            _spoil_day_fields(w, d, STOCK_DAY_CLOSE, FUND_DAY_CLOSE, self.rng, self.mode, aux=True)
            self.first_bad = w.o.shape[1]
        start = int(w.close_bars()[d]) if point == CLOSE else int(point)
        if start < self.first_bad:
            _spoil_bars(w, (d, slice(start, self.first_bad)), self.rng, self.mode)
            self.first_bad = start
        if point == 0 and not self.opened:
            _spoil_day_fields(w, d, STOCK_DAY_OPEN, FUND_DAY_OPEN, self.rng, self.mode, aux=False)
            self.opened = True


# ====================================================================================================== comparing
def _first_change(W0, N0, W1, N1, d: int, point: int) -> str | None:
    """Where weights that had to stay the same first differ, or None."""
    def same(a, b):
        return a.shape == b.shape and (np.array_equal(a, b) or bool(np.isclose(a, b, rtol=0.0, atol=ATOL,
                                                                                 equal_nan=True).all()))
    for day in range(d):
        if not same(W0[day], W1[day]):
            b = int(np.nonzero((~np.isclose(W0[day], W1[day], rtol=0, atol=ATOL, equal_nan=True)).any(axis=1))[0][0])
            return f"{day}:{b}"
        if not same(N0[day], N1[day]):
            return f"{day}:close"
    if point == CLOSE:
        if not same(W0[d], W1[d]):
            b = int(np.nonzero((~np.isclose(W0[d], W1[d], rtol=0, atol=ATOL, equal_nan=True)).any(axis=1))[0][0])
            return f"{d}:{b}"
        if not same(N0[d], N1[d]):
            return f"{d}:close"
        return None
    upto = W0[d, :point + 1], W1[d, :point + 1]
    if not same(*upto):
        b = int(np.nonzero((~np.isclose(*upto, rtol=0, atol=ATOL, equal_nan=True)).any(axis=1))[0][0])
        return f"{d}:{b}"
    return None


def _quick_same(W0, N0, W1, N1, d: int, point: int) -> bool:
    if point == CLOSE:
        return np.array_equal(W0[:d + 1], W1[:d + 1]) and np.array_equal(N0[:d + 1], N1[:d + 1])
    return (np.array_equal(W0[:d], W1[:d]) and np.array_equal(N0[:d], N1[:d])
            and np.array_equal(W0[d, :point + 1], W1[d, :point + 1]))


def _label(days, d: int, point: int) -> str:
    return f"{days[d].date()} " + ("the close" if point == CLOSE else f"bar {point}")


def _ask(strategy, view: StockPanel):
    out = strategy.weights(view)
    if not isinstance(out, (tuple, list)) or len(out) != 2:
        raise TypeError("weights(panel) must return (W, N)")
    return np.asarray(out[0], dtype=float), np.asarray(out[1], dtype=float)


def _verdict(strategy, view, base, days, j: int, point: int, mode: str) -> str | None:
    where = _label(days, j, point)
    try:
        W1, N1 = _ask(strategy, view)
    except Exception as exc:  # noqa: BLE001 - whatever stops the rule here would stop it live
        return f"{mode} from {where}: the rule failed with {type(exc).__name__}: {exc}"
    W0, N0 = base
    if W1.shape != W0.shape or N1.shape != N0.shape:
        return f"{mode} from {where}: the weights changed shape from {W0.shape}, {N0.shape} to {W1.shape}, {N1.shape}"
    if _quick_same(W0, N0, W1, N1, j, point):
        return None
    changed = _first_change(W0, N0, W1, N1, j, point)
    if changed is None:
        return None
    day, at = changed.split(":")
    at_label = "the close" if at == "close" else f"bar {at}"
    return (f"{mode} from {where}: the weight at {days[int(day)].date()} {at_label} depends on data from {where} "
            f"or later")


# ====================================================================================================== points
def _points_of_day(panel: StockPanel, d: int) -> list[int]:
    return [*range(int(panel.n_bars[d])), CLOSE]


def _change_points(T: np.ndarray, g: engine.Grid) -> list[tuple[int, int]]:
    """Every (day, point) at which the rule's weight changes, in time order."""
    changed = np.zeros(g.S + 1, dtype=bool)
    changed[1:] = (T[1:] != T[:-1]).any(axis=1)
    out = []
    for s in np.flatnonzero(changed).tolist():
        if g.slot_bar[s] < 0:
            out.append((int(g.slot_day[s]) - 1, CLOSE))      # a night slot: decided at the close before it
        else:
            out.append((int(g.slot_day[s]), int(g.slot_bar[s])))
    return out


def _pick_points(W0, N0, changes, panel: StockPanel, n_points: int, rng: np.random.Generator) -> list:
    D = len(panel.days)
    n_open = n_decision = n_points // 3
    n_spread = n_points - n_open - n_decision
    points = []
    at_open = (W0[:, 0, :] != 0).any(axis=1)
    pools = {"out": np.flatnonzero(~at_open), "in": np.flatnonzero(at_open)}
    order = (["out", "in", "last"] + ["out", "in"] * n_open)[:n_open]
    for kind in order:
        if kind == "last":
            points.append((D - 1, 0))
            continue
        pool = pools[kind] if len(pools[kind]) else pools["in" if kind == "out" else "out"]
        points.append((int(rng.choice(pool)), 0))
    if changes:
        by_position: dict[int, list] = {}
        for d, p in changes:
            by_position.setdefault(p, []).append(d)
        positions = rng.permutation(sorted(by_position))
        for j in range(n_decision):
            p = int(positions[j % len(positions)])
            points.append((int(rng.choice(by_position[p])), p))
    else:
        n_spread += n_decision
    for j in range(n_spread):
        d = int(rng.integers(0, D))
        options = _points_of_day(panel, d)
        lo, hi = j * len(options) // n_spread, (j + 1) * len(options) // n_spread
        points.append((d, options[int(rng.integers(lo, max(hi, lo + 1)))]))
    points.append((D - 1, CLOSE))
    return points


def _time_order(point: int, n_bars: int) -> int:
    return n_bars if point == CLOSE else point


# ====================================================================================================== the test
def check(strategy, panel: StockPanel, n_points: int = 12, deep_days: int = 3, idle_days: int = 2,
          max_change_points: int = 3000, seed: int = 5) -> dict:
    """The look-ahead test (module docstring). Returns {"ok", "failures", "points_tested", "change_points_total",
    "change_points_tested"}. A rule that raises on corrupted data, or on a shorter panel, fails: it could not run
    live either."""
    if n_points < 1:
        raise ValueError("n_points must be at least 1: a test with no points proves nothing")
    rng = np.random.default_rng(seed)
    W0, N0 = _ask(strategy, panel.for_rules())
    D = len(panel.days)

    def result(failures, tested, total=0, tried=0) -> dict:
        return {"ok": not failures, "failures": failures, "points_tested": int(tested),
                "change_points_total": int(total), "change_points_tested": int(tried)}

    if W0.shape != panel.o.shape or N0.shape != panel.O.shape:
        return result([f"weights have shapes {W0.shape}, {N0.shape}; expected {panel.o.shape}, {panel.O.shape}"], 0)
    if D == 0:
        return result(["the panel has no sessions: nothing could be tested"], 0)
    g = engine.make_grid(panel)
    Wc = np.where(W0 < 0, 0.0, W0) if (W0 < 0).any() else W0
    Nc = np.where(N0 < 0, 0.0, N0) if (N0 < 0).any() else N0
    T = engine.to_slots(np.nan_to_num(Wc), np.nan_to_num(Nc), g)
    changes = _change_points(T, g)
    failures: list[str] = []
    work = _own_copy(panel)                         # the one working copy: corrupted, asked, put back

    # 1. random points on the whole panel, and its last close
    points = _pick_points(W0, N0, changes, panel, n_points, rng)
    for d, p in points:
        for mode in MODES:
            walker = _Walker(work, d, D, rng, mode)
            walker.to(p)
            problem = _verdict(strategy, work._view(0, D, for_rules=True), (W0, N0), panel.days, d, p, mode)
            if problem is not None:
                failures.append(problem)
            _restore(work, panel, d, D)
    tested = len(points)

    # 2. every point of a few whole days, and 3. every change point
    holds = (W0 != 0).any(axis=(1, 2)) | (N0 != 0).any(axis=1)
    holds[1:] |= (N0[:-1] != 0).any(axis=1)
    busy, idle = np.flatnonzero(holds), np.flatnonzero(~holds)
    wanted: dict[int, set[int]] = {}
    for pool, count in ((busy if len(busy) else np.arange(D), deep_days), (idle, idle_days)):
        for day in rng.choice(pool, size=min(max(int(count), 0), len(pool)), replace=False):
            wanted[int(day)] = set(_points_of_day(panel, int(day)))
    total = len(changes)
    chosen = np.arange(total)
    if total > max_change_points:
        chosen = np.sort(rng.choice(total, size=max(int(max_change_points), 0), replace=False))
    for i in chosen.tolist():
        d, p = changes[i]
        wanted.setdefault(d, set()).add(p)
    problems, done = _walk_days(strategy, panel, work, W0, N0, wanted, rng)
    failures += problems
    tested += sum(len(wanted[d]) for d in done)
    skipped = set(wanted) - done
    tried = sum(1 for i in chosen.tolist() if changes[i][0] not in skipped)
    return result(failures, tested, total, tried)


def _own_copy(panel: StockPanel) -> StockPanel:
    return StockPanel.slice_days(panel, 0, len(panel.days))


def _walk_days(strategy, panel, work, W0, N0, wanted, rng) -> tuple[list[str], set[int]]:
    failures: list[str] = []
    done: set[int] = set()
    D = len(panel.days)

    def same(a, b):
        return a.shape == b.shape and (np.array_equal(a, b) or bool(np.isclose(a, b, rtol=0, atol=ATOL,
                                                                                 equal_nan=True).all()))
    for d in sorted(wanted):
        points = sorted(wanted[d], key=lambda p: _time_order(p, int(panel.n_bars[d])), reverse=True)
        end = min(D, d + 1 + AHEAD)
        tries = []
        for back in HISTORY_SESSIONS:
            t = (max(0, d - back), end)
            if t not in tries:
                tries.append(t)
        if (0, D) not in tries:
            tries.append((0, D))
        base, problem, window = None, None, None
        for start, stop in tries:
            if (start, stop) == (0, D):
                base, window = (W0, N0), (start, stop)
                break
            view = panel._view(start, stop, for_rules=True)
            try:
                Wb, Nb = _ask(strategy, view)
            except Exception as exc:  # noqa: BLE001 - with too little history a rule should hold nothing, not fail
                problem = (f"on the panel from {view.days[0].date()} to {view.days[-1].date()} the rule failed with "
                           f"{type(exc).__name__}: {exc}")
                break
            if Wb.shape[:2] != view.o.shape[:2] or Nb.shape[0] != len(view.days):
                problem = f"on the panel from {view.days[0].date()} the weights have shapes {Wb.shape}, {Nb.shape}"
                break
            if same(Wb[d - start], W0[d]) and same(Nb[d - start], N0[d]):
                base, window = (Wb, Nb), (start, stop)
                break
        if problem is not None:
            failures.append(problem)
            continue
        start, stop = window
        j = d - start
        for mode in MODES:
            walker = _Walker(work, d, stop, rng, mode)
            for p in points:
                walker.to(p)
                view = work._view(start, stop, for_rules=True)
                problem = _verdict(strategy, copy.copy(view), base, panel.days[start:stop], j, p, mode)
                if problem is not None:
                    failures.append(problem)
            _restore(work, panel, d, stop)
        done.add(d)
    return failures, done
