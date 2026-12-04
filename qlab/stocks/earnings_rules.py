"""H037 (research/hypotheses/H037-earnings-announcement-premium.md): own a stock over its predicted earnings
announcement. Paper research only. Not imported by the live side; no bot runs it.

The rule, on the rules view of a StockPanel with the SEC flags attached (qlab/stocks/news.py):
    f(d, k)        known["sec_202"]: 1 on the session an 8-K with item 2.02 (results) counts for. A release after
                   the 15:30 cut (most are after 16:00 or before 09:30) counts for the next session, so f marks the
                   session whose opening auction or trading is the first to react: the "event session". Read-ahead 0.
    start          an event session with no other f in the `cluster_gap` sessions before it (a quarter's first results
                   filing; later 2.02s in the same weeks are amendments, pre-announcements or presentations)
    predicted p    for each start e: the first session on or after the calendar date of e plus `predict_days` days
                   (364: the same weekday of the same week one year later, Frazzini and Lamont's method)
    entry          at the close of session d = p - `lead_sessions` (in sessions), if on d: the key is in the month's
                   universe (U = 1), it traded by 15:30 (P finite), it has had no f in the `quiet_sessions` sessions up
                   to and including d (this quarter's results are not out yet), and the latest start up to d lies
                   `cycle_min` to `cycle_max` sessions before p (the firm still reports quarterly on its old cycle)
    exit           at the close of the first later session with f = 1 (the actual event session: its night and day are
                   held), or at the close of p + `late_cap_sessions` if no f has come by then
    size           each position 1 / `places` of capital, at most `places` at once; when there are more entries than
                   free places, the lower rank (the more traded stock) first, then the key name; a held key is not
                   bought again
All decisions are at the 15:45 close decision (closing auction), from flags counted by that session's 15:30 cut,
and the exchange calendar (known in advance). Nothing reads a price, a return or a filing after the decision.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .base import StockStrategy
from .panel import StockPanel
from .rules import _bars_from_nights, _check_bars, _known, last_trade_by, name_order


class PredictedEarningsWindow(StockStrategy):
    name = "predicted_earnings_window"
    version = "1"
    defaults = {"bar_minutes": 30, "predict_days": 364, "lead_sessions": 5, "late_cap_sessions": 5,
                "cluster_gap": 20, "quiet_sessions": 40, "cycle_min": 50, "cycle_max": 75, "places": 40}

    def __init__(self, **params):
        super().__init__(**params)
        self.bar_minutes = int(self.params["bar_minutes"])
        for name in ("predict_days", "lead_sessions", "cluster_gap", "quiet_sessions", "cycle_min", "cycle_max",
                     "places"):
            v = self.params[name]
            if isinstance(v, bool) or int(v) != v or int(v) < 1:
                raise ValueError(f"{self.name}: {name} must be a whole number of at least 1, not {v!r}")
        late = self.params["late_cap_sessions"]
        if isinstance(late, bool) or int(late) != late or int(late) < 0:
            raise ValueError(f"{self.name}: late_cap_sessions must be a whole number of at least 0, not {late!r}")
        if int(self.params["cycle_min"]) > int(self.params["cycle_max"]):
            raise ValueError(f"{self.name}: cycle_min must not exceed cycle_max")
        if int(self.params["quiet_sessions"]) <= int(self.params["lead_sessions"]):
            raise ValueError(f"{self.name}: quiet_sessions must exceed lead_sessions")

    # ---------------------------------------------------------------------------------------------- the calendar
    def starts(self, f: np.ndarray) -> np.ndarray:
        """D x K bool: event sessions with no other event in the cluster_gap sessions before them."""
        gap = int(self.params["cluster_gap"])
        hit = (f > 0).astype(np.int64)
        total = np.cumsum(hit, axis=0)
        before = np.zeros_like(total)                    # events in sessions d-gap .. d-1
        before[1:] = total[:-1]
        before[gap + 1:] -= total[:-gap - 1]
        return (hit == 1) & (before == 0)

    def predicted(self, days: pd.DatetimeIndex, S: np.ndarray) -> np.ndarray:
        """D x K int: for a start at (e, k), the session index of its prediction one year on (-1 elsewhere, and where
        the predicted date is past the panel's last session)."""
        D = len(days)
        target = days + pd.Timedelta(days=int(self.params["predict_days"]))
        pos = np.searchsorted(days.asi8, target.asi8, side="left")
        out = np.full(S.shape, -1, dtype=np.int64)
        e, k = np.nonzero(S)
        ok = pos[e] < D
        out[e[ok], k[ok]] = pos[e[ok]]
        return out

    # ---------------------------------------------------------------------------------------------- the weights
    def weights(self, panel: StockPanel):
        _check_bars(self, panel)
        D, B, K = panel.o.shape
        W, N = self._zeros(panel)
        if D < 2 or K == 0:
            return W, N
        f = _known(panel, "sec_202", self.name) > 0
        S = self.starts(f)
        pred = self.predicted(pd.DatetimeIndex(panel.days), S)
        lead = int(self.params["lead_sessions"])
        quiet = int(self.params["quiet_sessions"])
        cmin, cmax = int(self.params["cycle_min"]), int(self.params["cycle_max"])
        late = int(self.params["late_cap_sessions"])
        # entry_p[d, k]: the predicted session p whose entry day is d (-1 if none)
        entry_p = np.full((D, K), -1, dtype=np.int64)
        e, k = np.nonzero(pred >= 0)
        p = pred[e, k]
        d = p - lead
        ok = d > e
        entry_p[d[ok], k[ok]] = p[ok]
        # the latest start up to each session, and the number of events in the last `quiet` sessions
        idx = np.where(S, np.arange(D)[:, None], -1)
        latest = np.maximum.accumulate(idx, axis=0)
        total = np.cumsum(f.astype(np.int64), axis=0)
        recent = total.copy()
        recent[quiet:] -= total[:-quiet]
        P = last_trade_by(panel.c, panel.close_bars() - 1)
        gap = entry_p - latest
        cand = ((entry_p >= 0) & (panel.U == 1) & np.isfinite(P) & (recent == 0) & (latest >= 0)
                & (gap >= cmin) & (gap <= cmax))
        rank = np.where(np.isfinite(panel.rank), panel.rank, np.inf)
        names = name_order(panel.keys)
        places = int(self.params["places"])
        size = 1.0 / places
        deadline = np.full(K, -1, dtype=np.int64)       # >= 0 while held: the last session it may be held through
        for day in range(D):
            held = deadline >= 0
            if held.any():
                out = held & (f[day] | (day >= deadline))
                deadline[out] = -1
            held = deadline >= 0
            free = places - int(held.sum())
            pool = np.flatnonzero(cand[day] & ~held)
            if free > 0 and len(pool):
                order = np.lexsort((names[pool], rank[day, pool]))
                chosen = pool[order[:free]]
                deadline[chosen] = entry_p[day, chosen] + late
            N[day] = np.where(deadline >= 0, size, 0.0)
        return _bars_from_nights(N, panel), N

    def entries(self, panel: StockPanel) -> pd.DataFrame:
        """The trades the rule makes, for counting and audits: key, entry session, predicted session, exit session."""
        _, N = self.weights(panel)
        rows = []
        D, K = N.shape
        for k in range(K):
            on = N[:, k] > 0
            d = 0
            while d < D:
                if on[d] and (d == 0 or not on[d - 1]):
                    x = d
                    while x + 1 < D and on[x + 1]:
                        x += 1
                    rows.append({"key": str(panel.keys[k]), "entry": panel.days[d],
                                 "exit": panel.days[x + 1] if x + 1 < D else pd.NaT})
                    d = x + 1
                else:
                    d += 1
        return pd.DataFrame(rows)
