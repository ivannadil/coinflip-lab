"""Look-ahead detector.

A decision may only use what was knowable when the order had to be sent:

  day[t]   weights (sent before the open of t)   -> data up to the close of t-1
  night[t] weights (sent before the close of t-1)
        strict strategies                        -> data up to the open of t-1
        "near-close" strategies                  -> data up to the close of t-1,
              on the assumption that the price ten minutes before the close is a
              fair stand-in for the close. That assumption is declared on the
              strategy and must be checked live.

The test is mechanical: scramble (or blank out) everything a decision is not
allowed to know and require that the decision does not change. Blanking also proves
the strategy can run live, where the current session's data does not exist yet.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..data.panel import Panel

LATE_FIELDS = ("h", "l", "c", "v", "raw_c")   # not known until a session has closed
OPEN_FIELDS = ("o", "raw_o")                  # known just after the open


def _scramble(panel: Panel, pos: int, strict_night: bool, rng: np.random.Generator, blank: bool) -> Panel:
    """Corrupt everything from session index pos onward; for strict strategies also
    the late fields (and aux closes) of session pos-1."""
    p = panel.copy()
    n = len(p.sessions) - pos

    def hit(arr: np.ndarray) -> np.ndarray:
        if blank:
            return np.full_like(arr, np.nan, dtype=float)
        return arr * rng.uniform(0.5, 1.5, size=arr.shape)

    for name, df in p.fields.items():
        vals = df.to_numpy(dtype=float, copy=True)
        vals[pos:] = hit(vals[pos:])
        if strict_night and name in LATE_FIELDS and pos >= 1:
            vals[pos - 1] = hit(vals[pos - 1])
        p.fields[name] = pd.DataFrame(vals, index=df.index, columns=df.columns)
    for name, s in p.aux.items():
        vals = s.to_numpy(dtype=float, copy=True)
        vals[pos:] = hit(vals[pos:])
        if strict_night and pos >= 1:
            vals[pos - 1:pos] = hit(vals[pos - 1:pos])
        p.aux[name] = pd.Series(vals, index=s.index, name=s.name)
    assert n >= 0
    return p


def check(strategy, panel: Panel, n_dates: int = 12, seed: int = 5) -> dict:
    """Run the scramble/blank test at random dates. Returns {"ok": bool, "failures": [...]}"""
    rng = np.random.default_rng(seed)
    wn0, wd0 = strategy.weights(panel)
    T = len(panel.sessions)
    lo = min(max(300, T // 10), T - 2)
    picks = sorted(set(int(v) for v in rng.integers(lo, T - 1, size=n_dates)) | {T - 1})
    failures = []
    strict = not getattr(strategy, "near_close_proxy", False)
    for pos in picks:
        for blank in (False, True):
            label = "blank" if blank else "scramble"
            # 1) nothing at or after session pos may matter for decisions up to pos
            p1 = _scramble(panel, pos, strict_night=False, rng=rng, blank=blank)
            wn1, wd1 = strategy.weights(p1)
            if not _same(wn0.iloc[: pos + 1], wn1.iloc[: pos + 1]):
                failures.append(f"night weights at/before {panel.sessions[pos].date()} depend on data from that session or later ({label})")
            if not _same(wd0.iloc[: pos + 1], wd1.iloc[: pos + 1]):
                failures.append(f"day weights at/before {panel.sessions[pos].date()} depend on data from that session or later ({label})")
            # 2) strict strategies: night[pos] may not use the close of pos-1 either
            if strict:
                p2 = _scramble(panel, pos, strict_night=True, rng=rng, blank=blank)
                wn2, _ = strategy.weights(p2)
                if not _same(wn0.iloc[pos: pos + 1], wn2.iloc[pos: pos + 1]):
                    failures.append(f"night weight on {panel.sessions[pos].date()} uses the previous close but the strategy is not declared near-close ({label})")
        if len(failures) > 6:
            break
    return {"ok": not failures, "failures": failures[:8], "dates_tested": len(picks), "strict": strict}


def _same(a: pd.DataFrame, b: pd.DataFrame) -> bool:
    return bool(np.allclose(a.to_numpy(dtype=float), b.to_numpy(dtype=float), atol=1e-12, equal_nan=True))
