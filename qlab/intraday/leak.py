"""Look-ahead detector for intraday rules.

A weight may only use what was knowable when the order had to be sent (section 3 of
research/CONVENTIONS-INTRADAY.md). W[d, m] may use:

  the observed bars (o, h, l, c, vw, v) of day d for minutes 0 to m-1 only, and every bar
      of earlier days;
  day_return and aux up to day d-1;
  split_factor up to and including day d (it counts only the splits so far);
  known for any day: it is public in advance;
  overnight[d, i] only from the minute after symbol i's first trade of day d (never for
      m = 0; for a symbol whose first trade is at minute k, from m = k+1; never on a day
      the symbol does not trade).

The test is mechanical. A test point is a (day, minute) pair. For a point (d, m), in a copy
of the panel, corrupt everything a decision made by then is not allowed to know:

  every observed field of day d from minute m onward, and of every later day;
  overnight, day_return, split_factor and aux of every later day;
  day_return and aux of day d itself;
  overnight[d, i] for every symbol whose first trade of day d is at minute m or later, or
      that does not trade that day.

The rule's weights for all earlier days, and for day d up to and including minute m, must
not change. Each point is tried three times:

  scramble  everything listed is multiplied by random factors;
  blank     everything listed is blanked (to NaN; volume to 0, split_factor to 1). This also
            shows the rule can run live, where the rest of the day does not exist yet;
  thin      each corrupted minute is blanked with probability one half, for all symbols
            together, and the rest are multiplied by random factors, so that which later
            minutes have a bar changes too. The daily fields are multiplied as in scramble.
            (Neither of the first two can make a bar appear to be missing while later ones
            are there, which is what a rule that asks "does anything trade soon?" reads.)

`known`, and split_factor of day d and earlier, are not corrupted. Returns (overnight,
day_return) are multiplied by a factor of the opposite sign, because a rule that only reads
the sign of a return would not notice a positive factor. The rule is always handed
panel.for_rules(): read-only, and without the engine's fill_open(), last_price() and
first_trade_minute().

Points tested:

1. n_points random points over the whole panel, plus the panel's very last minute. They are
   random, but placed where a look-ahead can be seen. A point only shows a look-ahead in the
   weights up to it, so of every three points:
     one is at minute 0, where nothing of the day is known. A rule can look ahead there to
         get in or to stay out, so these go in turn to a day on which the rule holds nothing
         in the first minute, a day on which it holds something, and the final day (the live
         case: today is still empty).
     one is at a minute where the rule changes its holding. The minutes of the day at which
         the rule ever buys or sells are taken in random order, a buy and a sale in turn,
         each on a random day on which it happens, and every such minute gets a point before
         any gets a second one.
     one is spread over the day: the session is cut into as many equal slices as there are
         such points, and each slice gets one random minute on a random day.
2. Every minute of deep_days whole days, drawn at random from the days on which the rule
   holds something (from all days if it never trades), and of idle_days whole days drawn
   from the days on which it holds nothing (if there are any). The idle days are there for a
   rule that stays out of a day because of what happens later in it: such a rule has no
   weight change to try on that day.
3. Every point at which the rule's own weight changes, on every day: each minute m where
   W[d, m] differs from W[d, m-1] (with W[d, -1] = 0). If there are more than
   max_change_points of them, that many are drawn at random; the result gives both counts.
   A rule that looks ahead at one decision, or only on a few special days, is caught here
   because every one of its decisions is tried.

How points 2 and 3 are kept fast. All the points of one day are done together. They are
first tried on a short panel: the day, the 80 sessions before it and the one after it. That
is valid only if the rule behaves the same there, so the rule's weights for the day on the
short panel are compared with its weights on the full panel (one call). If they differ (the
rule needs more history), a panel with 400 sessions before the day is tried under the same
check, and if that differs too, the panel from the first session to the day after it.
Within a day the minutes are taken from the latest to the earliest, so each step only has to
corrupt the minutes down to the next point of one working copy: at minute m everything from
m onward is corrupted, exactly as the definition asks, and each corruption costs one call to
the rule. No panel is copied per point: the rule sees read-only windows on the working copy,
which is put back after each day.
"""
from __future__ import annotations

import copy

import numpy as np
import pandas as pd

from .panel import DAILY_FIELDS, OBSERVED_FIELDS, MinutePanel

ATOL = 1e-12                # "unchanged" allows for rounding noise only
HISTORY_SESSIONS = (80, 400)                    # sessions before the day on the short panel, then on the longer one
MODES = ("scramble", "blank", "thin")           # the three corruptions every point is tried with
BLANK = {"v": 0.0, "split_factor": 1.0}         # what a blanked value becomes; everything else becomes NaN
RETURNS = ("overnight", "day_return")           # multiplied by a factor of the opposite sign


def _spoil(part: np.ndarray, name: str, rng: np.random.Generator, mode: str) -> None:
    """Corrupt part of one daily field in place: blank it, or multiply it by random factors
    (thinning is about which minutes have a bar: the daily fields are multiplied)."""
    if mode == "blank":
        part[...] = BLANK.get(name, np.nan)
    else:
        factors = rng.uniform(0.5, 1.5, size=part.shape)
        part *= -factors if name in RETURNS else factors


def _spoil_bars(panel: MinutePanel, where, rng: np.random.Generator, mode: str) -> None:
    """Corrupt the observed fields of the minutes that `where` selects (an index over days and
    minutes), in place. Thinning blanks each of those minutes with probability one half, the
    same minutes in every field and for every symbol, and multiplies the others."""
    gone = None
    for name in OBSERVED_FIELDS:
        part = getattr(panel, name)[where]          # a window on the array: ... x symbols
        if mode == "blank":
            part[...] = BLANK.get(name, np.nan)
            continue
        part *= rng.uniform(0.5, 1.5, size=part.shape)
        if mode == "thin":
            if gone is None:
                gone = rng.random(part.shape[:-1]) < 0.5
            part[gone] = BLANK.get(name, np.nan)


def _spoil_series(panel: MinutePanel, d: int, rng: np.random.Generator, mode: str) -> None:
    """Corrupt every aux series from day d onward (each series is replaced, never changed in place)."""
    for name, series in panel.aux.items():
        values = series.to_numpy(dtype=float, copy=True)
        _spoil(values[d:], "aux", rng, mode)
        panel.aux[name] = pd.Series(values, index=series.index, name=series.name)


def _spoil_later_days(panel: MinutePanel, d: int, end: int, rng: np.random.Generator, mode: str) -> None:
    """Corrupt, in place, the arrays' part that stays unknown through the whole of day d: every
    field of the later days up to `end`, and day d's own day_return. (split_factor of day d
    itself is known that day and is left alone.)"""
    _spoil_bars(panel, slice(d + 1, end), rng, mode)
    for name in DAILY_FIELDS:
        _spoil(getattr(panel, name)[d + 1:end], name, rng, mode)
    _spoil(panel.day_return[d], "day_return", rng, mode)


def _spoil_overnight(panel: MinutePanel, d: int, symbols: np.ndarray, rng: np.random.Generator, mode: str) -> None:
    """Corrupt overnight[d, i] for the symbols flagged in `symbols`. Changes `panel` in place."""
    if symbols.any():
        gaps = panel.overnight[d, symbols]
        _spoil(gaps, "overnight", rng, mode)
        panel.overnight[d, symbols] = gaps


def _own_copy(panel: MinutePanel) -> MinutePanel:
    """A full, writable copy to corrupt, whether the panel given is the full one or a rules view."""
    return MinutePanel.slice_days(panel, 0, len(panel.days))


def _corrupt(panel: MinutePanel, d: int, m: int, first_trade: np.ndarray, rng: np.random.Generator,
             mode: str) -> MinutePanel:
    """A copy of the panel with everything unknown at the start of minute m of day d corrupted.
    first_trade is the full panel's first_trade_minute(); mode is one of MODES."""
    p = _own_copy(panel)
    _spoil_bars(p, (d, slice(m, None)), rng, mode)
    _spoil_later_days(p, d, len(p.days), rng, mode)
    _spoil_series(p, d, rng, mode)
    _spoil_overnight(p, d, (first_trade[d] < 0) | (first_trade[d] >= m), rng, mode)
    return p


def _decisions(W0: np.ndarray, panel: MinutePanel) -> list[tuple[np.ndarray, np.ndarray]]:
    """[(days, minutes) of every buy, (days, minutes) of every sale] after minute 0, inside the session."""
    step = W0[:, 1:, :] - W0[:, :-1, :]
    out = []
    for moved in ((step > 0).any(axis=2), (step < 0).any(axis=2)):
        dd, mm = np.nonzero(moved)
        mm = mm + 1
        inside = mm < panel.n_minutes[dd]           # the drop to 0 after an early close is not a decision
        out.append((dd[inside], mm[inside]))
    return out


def _pick_points(W0: np.ndarray, panel: MinutePanel, n_points: int, rng: np.random.Generator) -> list[tuple[int, int]]:
    """n_points random (day, minute) points, drawn as the module docstring describes."""
    D, M, n = len(panel.days), W0.shape[1], panel.n_minutes
    n_open = n_decision = n_points // 3
    n_spread = n_points - n_open - n_decision

    def some(candidates: np.ndarray, k: int) -> np.ndarray:
        """k of the candidates at random, without repeats while there are enough of them."""
        if k <= 0:
            return np.empty(0, dtype=np.intp)
        return rng.choice(candidates, size=k, replace=len(candidates) < k)

    points: list[tuple[int, int]] = []
    # one third at minute 0: days the rule is out at the open, days it is in, and the final day
    at_open = (W0[:, 0, :] != 0).any(axis=1)
    days_of = {"out": np.nonzero(~at_open)[0], "in": np.nonzero(at_open)[0]}
    order = (["out", "in", "last"] + ["out", "in"] * n_open)[:n_open]
    wanted = {kind: order.count(kind) for kind in ("out", "in")}
    for kind, other in (("out", "in"), ("in", "out")):
        if not len(days_of[kind]):                  # no such day: its points go to the other kind
            wanted[other] += wanted[kind]
            wanted[kind] = 0
    for kind in ("out", "in"):
        points += [(int(d), 0) for d in some(days_of[kind], wanted[kind])]
    if "last" in order:
        points.append((D - 1, 0))

    # one third at decisions: every minute of the day at which the rule ever changes its holding gets a
    # point before any gets a second one (buys and sales in turn, where a minute has both)
    decisions = _decisions(W0, panel)
    happens = [np.bincount(mm, minlength=M) > 0 for _, mm in decisions]      # happens[buy or sale][minute]
    first, second = [], []
    for j, minute in enumerate(rng.permutation(np.flatnonzero(happens[0] | happens[1]))):
        side = j % 2 if happens[j % 2][minute] else 1 - j % 2
        first.append((side, int(minute)))
        if happens[1 - side][minute]:
            second.append((1 - side, int(minute)))
    kinds = first + second
    if kinds:
        for j in range(n_decision):
            side, minute = kinds[j % len(kinds)]
            dd, mm = decisions[side]
            points.append((int(rng.choice(dd[mm == minute])), minute))
    else:
        n_spread += n_decision                      # a rule that never changes its holding after the open

    # the rest spread over the session: one random minute from each of that many equal slices of
    # the day, each on a random day
    for j in range(n_spread):
        d = int(rng.integers(0, D))
        low, high = j * n[d] // n_spread, (j + 1) * n[d] // n_spread
        points.append((d, int(rng.integers(low, max(high, low + 1)))))
    return sorted(points)


def _first_change(W0: np.ndarray, W1: np.ndarray, d: int, m: int) -> tuple[int, int] | None:
    """The first (day, minute) at which weights that had to stay the same differ, or None."""
    before, today = (W0[:d], W1[:d]), (W0[d, :m + 1], W1[d, :m + 1])
    if np.array_equal(*before) and np.array_equal(*today):     # the usual case, and the quick one
        return None
    earlier = ~np.isclose(*before, rtol=0.0, atol=ATOL, equal_nan=True)
    if earlier.any():
        dd, mm = np.nonzero(earlier.any(axis=2))
        return int(dd[0]), int(mm[0])
    changed = ~np.isclose(*today, rtol=0.0, atol=ATOL, equal_nan=True)
    if changed.any():
        return d, int(np.nonzero(changed.any(axis=1))[0][0])
    return None


def _verdict(strategy, handed: MinutePanel, W0: np.ndarray, days: pd.DatetimeIndex, d: int, m: int, label: str) -> str | None:
    """Ask the rule for its weights on a corrupted panel. None if the weights up to (d, m) are
    the same as W0, else one sentence saying what went wrong."""
    where = f"{days[d].date()} minute {m}"
    try:
        W1 = np.asarray(strategy.weights(handed), dtype=float)
    except Exception as exc:  # noqa: BLE001 - whatever stops the rule here would stop it live
        return f"{label} from {where}: the rule failed with {type(exc).__name__}: {exc}"
    if W1.shape != W0.shape:
        return f"{label} from {where}: the weights changed shape from {W0.shape} to {W1.shape}"
    changed = _first_change(W0, W1, d, m)
    if changed is None:
        return None
    hint = " (in the first minute nothing of the day is known)" if changed == (d, 0) else ""
    return (f"{label} from {where}: the weight at {days[changed[0]].date()} minute {changed[1]} depends on data "
            f"from {where} or later{hint}")


def _same(a: np.ndarray, b: np.ndarray) -> bool:
    return a.shape == b.shape and (np.array_equal(a, b) or bool(np.isclose(a, b, rtol=0.0, atol=ATOL, equal_nan=True).all()))


def _change_points(W0: np.ndarray, panel: MinutePanel) -> tuple[np.ndarray, np.ndarray]:
    """(days, minutes) of every point at which the rule's weight changes: W[d, m] differs from
    W[d, m-1], with W[d, -1] = 0. Minutes beyond the session are not points."""
    changed = np.empty(W0.shape[:2], dtype=bool)
    changed[:, 0] = (W0[:, 0, :] != 0).any(axis=1)
    changed[:, 1:] = (W0[:, 1:, :] != W0[:, :-1, :]).any(axis=2)
    changed &= ~panel._outside()
    return np.nonzero(changed)


def _baseline(strategy, panel: MinutePanel, a: int, b: int) -> tuple[np.ndarray | None, str | None]:
    """The rule's weights on the clean panel of sessions a to b-1: (weights, None), or (None, what went wrong)."""
    window = panel._view(a, b, for_rules=True)
    where = f"on the panel from {window.days[0].date()} to {window.days[-1].date()}"
    try:
        base = np.asarray(strategy.weights(window), dtype=float)
    except Exception as exc:  # noqa: BLE001 - with too little history a rule should hold nothing, not fail
        return None, f"{where} the rule failed with {type(exc).__name__}: {exc}"
    if base.ndim != 3 or base.shape[:2] != window.o.shape[:2]:
        return None, f"{where} the weights have shape {base.shape}"
    return base, None


def _walk_days(strategy, panel: MinutePanel, W0: np.ndarray, minutes_of: dict[int, set[int]],
               rng: np.random.Generator) -> tuple[list[str], set[int]]:
    """Try the listed minutes of each listed day (points 2 and 3). Returns (failures, the days
    whose points were tried). How it is kept fast is in the module docstring."""
    failures: list[str] = []
    done: set[int] = set()
    if not minutes_of:
        return failures, done
    D = len(panel.days)
    work = _own_copy(panel)                         # the one working copy: corrupted two days at a time, then put back
    first_trade = MinutePanel.first_trade_minute(panel)
    aux_values = {name: series.to_numpy(dtype=float) for name, series in panel.aux.items()}
    for d in sorted(minutes_of):
        minutes = sorted(minutes_of[d], reverse=True)               # from the latest to the earliest
        end = min(D, d + 2)
        for back in (*HISTORY_SESSIONS, d):         # 80 sessions before the day, then 400, then all there are
            start = max(0, d - back)
            base, problem = _baseline(strategy, panel, start, end)
            if problem is not None or start == 0 or _same(base[d - start], W0[d]):
                break                               # (otherwise the rule needs more history than this panel has)
        if problem is not None:
            failures.append(problem)
            continue
        j = d - start                               # the day's place on the panel used
        for mode in MODES:
            _spoil_later_days(work, d, end, rng, mode)
            _spoil_overnight(work, d, first_trade[d] < 0, rng, mode)         # no trade that day: the gap is never known
            aux = {}
            for name, values in aux_values.items():
                spoiled = values[start:end].copy()
                _spoil(spoiled[j:], "aux", rng, mode)
                aux[name] = pd.Series(spoiled, index=panel.days[start:end], name=name)
            window = work._view(start, end, for_rules=True, aux=aux)
            upto = int(panel.n_minutes[d])
            for m in minutes:
                _spoil_bars(work, (d, slice(m, upto)), rng, mode)   # minutes m to the last point join the unknown
                _spoil_overnight(work, d, (first_trade[d] >= m) & (first_trade[d] < upto), rng, mode)
                upto = m
                problem = _verdict(strategy, copy.copy(window), base, window.days, j, m, mode)
                if problem is not None:
                    failures.append(problem)
            for name in (*OBSERVED_FIELDS, *DAILY_FIELDS):
                getattr(work, name)[d:end] = getattr(panel, name)[d:end]         # put the day and the one after back
        done.add(d)
    return failures, done


def check(strategy, panel: MinutePanel, n_points: int = 12, deep_days: int = 3, idle_days: int = 2,
          max_change_points: int = 3000, seed: int = 5) -> dict:
    """The look-ahead test: n_points random (day, minute) points and the panel's very last
    minute; every minute of deep_days whole days on which the rule holds something and of
    idle_days whole days on which it holds nothing; and every point at which the rule's own
    weight changes, up to max_change_points of them (see the module docstring).

    Returns {"ok": bool, "failures": [...], "points_tested": int, "change_points_total": int,
    "change_points_tested": int}. A rule that raises an error on corrupted data, or on a
    shorter panel, fails: it could not run live either.
    """
    if n_points < 1:
        raise ValueError("n_points must be at least 1: a test with no points proves nothing")
    rng = np.random.default_rng(seed)
    W0 = np.asarray(strategy.weights(panel.for_rules()), dtype=float)
    D, M = panel.o.shape[:2]

    def result(failures: list[str], tested: int, total: int = 0, tried: int = 0) -> dict:
        return {"ok": not failures, "failures": failures, "points_tested": tested, "change_points_total": total,
                "change_points_tested": tried}

    if W0.ndim != 3 or W0.shape[:2] != (D, M):
        return result([f"weights have shape {W0.shape}; expected ({D}, {M}, symbols)"], 0)
    if D == 0:
        return result(["the panel has no sessions: nothing could be tested"], 0)
    failures = []
    # 1. random points over the whole panel, plus its very last minute
    points = _pick_points(W0, panel, n_points, rng) + [(D - 1, int(panel.n_minutes[-1]) - 1)]
    first_trade = MinutePanel.first_trade_minute(panel)
    for d, m in points:
        for mode in MODES:
            corrupted = _corrupt(panel, d, m, first_trade, rng, mode).for_rules()
            problem = _verdict(strategy, corrupted, W0, panel.days, d, m, mode)
            if problem is not None:
                failures.append(problem)
    # 2. every minute of a few whole days: days on which the rule holds something, and days on which it holds nothing
    holds = (W0 != 0).any(axis=(1, 2))
    busy, idle = np.nonzero(holds)[0], np.nonzero(~holds)[0]
    minutes_of: dict[int, set[int]] = {}
    for pool, wanted in ((busy if len(busy) else np.arange(D), deep_days), (idle, idle_days)):
        for day in rng.choice(pool, size=min(max(int(wanted), 0), len(pool)), replace=False):
            minutes_of[int(day)] = set(range(int(panel.n_minutes[day])))
    # 3. every point at which the rule's weight changes, up to max_change_points of them
    change_days, change_minutes = _change_points(W0, panel)
    total = len(change_days)
    chosen = np.arange(total)
    if total > max_change_points:
        chosen = rng.choice(total, size=max(int(max_change_points), 0), replace=False)
    for d, m in zip(change_days[chosen].tolist(), change_minutes[chosen].tolist()):
        minutes_of.setdefault(d, set()).add(m)
    problems, done = _walk_days(strategy, panel, W0, minutes_of, rng)
    failures += problems
    skipped = set(minutes_of) - done                # days on which the rule could not be asked at all
    tested = len(points) + sum(len(minutes_of[d]) for d in done)
    tried = int(np.isin(change_days[chosen], list(skipped), invert=True).sum()) if skipped else len(chosen)
    return result(failures, tested, total, tried)
