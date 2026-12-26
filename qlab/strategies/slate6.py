"""Slate 6: classes for the power checks of the weekly sprint of 2026-12-26. PAPER research only.

One class per draft card in research/drafts/slate-6/. No live bot uses any class here. Timing follows
research/CONVENTIONS.md.

Registration: added to incubator.REGISTRY at the bottom; slate5 imports this module at its bottom.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .. import cal
from . import incubator as _inc
from .base import Strategy
from .slate5 import _strict


class RebalanceThreshold(Strategy):
    """Draft S6A: lean against balanced funds that rebalance when their weights drift past a band, all month.

    For each band b, simulate a 60/40 stock/bond fund: it drifts with close-to-close returns, and when the stock
    weight at a close is at least b away from 60% it is reset to 60% after that close (band 0 resets daily). The
    signal at a close is the drift (stock weight minus 60%, before any reset) averaged over the bands. Above
    `threshold`: hold the bond fund for the next session (close to close). Below -threshold: hold the stock fund.
    In between: cash. Read at the close (lag=0, near-close) or one close earlier (lag=1)."""
    name = "rebalance_threshold"
    near_close_proxy = True
    defaults = {"stock": "SPY", "bond": "IEF", "bands": [0.0, 0.005, 0.01, 0.015, 0.02, 0.025], "threshold": 0.0,
                "lag": 0, "target": 0.60}

    def __init__(self, **params):
        super().__init__(**params)
        self.near_close_proxy = self.params["lag"] == 0
        if self.params["lag"] not in (0, 1):
            raise ValueError(f"{self.name}: lag must be 0 or 1")
        if not self.params["bands"] or min(self.params["bands"]) < 0:
            raise ValueError(f"{self.name}: bands must be a non-empty list of numbers of at least 0")

    @property
    def symbols(self):
        return [self.params["stock"], self.params["bond"]]

    def signal(self, panel) -> pd.Series:
        target = float(self.params["target"])
        bands = np.asarray(self.params["bands"], dtype=float)
        rcc = panel.r_cc()
        rs, rb = rcc[self.params["stock"]].to_numpy(), rcc[self.params["bond"]].to_numpy()
        cur = np.full(len(bands), target)
        out = np.full(len(rs), np.nan)
        for i in range(len(rs)):
            if np.isnan(rs[i]) or np.isnan(rb[i]):
                cur[:] = target
                continue
            grown = cur * (1.0 + rs[i])
            cur = grown / (grown + (1.0 - cur) * (1.0 + rb[i]))
            drift = cur - target
            out[i] = drift.mean()
            cur = np.where(np.abs(drift) >= bands, target, cur)
        return pd.Series(out, index=panel.sessions)

    def weights(self, panel):
        wn, wd = self._zeros(panel)
        sig = self.signal(panel).shift(1 + self.params["lag"])
        thr = self.params["threshold"]
        for frame in (wn, wd):
            frame[self.params["bond"]] = (sig > thr).astype(float).to_numpy()
            frame[self.params["stock"]] = (sig < -thr).astype(float).to_numpy()
        return wn, wd


class LastWeekReversal(Strategy):
    """Draft S6B: own SPY in the month after a falling last week (Graziani 2024, long leg only).

    After the last session of a month, take the adjusted return from the close of the month's `friday`-th Friday (the
    session before it when that Friday is a holiday) to the month-end close. If it is below 0, hold the fund from the
    next open to the open after the next month-end; otherwise cash. A month whose reference close is the month-end
    itself gives no signal (cash)."""
    name = "last_week_reversal"
    defaults = {"symbol": "SPY", "friday": 4}

    def __init__(self, **params):
        super().__init__(**params)
        if self.params["friday"] not in (3, 4):
            raise ValueError(f"{self.name}: friday must be 3 or 4")

    @property
    def symbols(self):
        return [self.params["symbol"]]

    def targets(self, panel) -> pd.Series:
        s = self.params["symbol"]
        px = (panel.fields["ac"] if "ac" in panel.fields else panel.fields["c"])[s].to_numpy()
        days = pd.DatetimeIndex(panel.sessions).normalize()
        ends = np.flatnonzero((cal.month_positions(panel.sessions)["from_end"] == 1).to_numpy())
        tgt = np.full(len(days), np.nan)
        for i in ends:
            first = days[i].replace(day=1)
            fri = first + pd.Timedelta(days=(4 - first.weekday()) % 7 + 7 * (int(self.params["friday"]) - 1))
            j = int(days.searchsorted(fri, side="right")) - 1
            known = 0 <= j < i and days[j] >= first and np.isfinite(px[i]) and np.isfinite(px[j])
            tgt[i] = float(known and px[i] / px[j] - 1.0 < 0)
        return pd.Series(tgt, index=panel.sessions).ffill().fillna(0.0)

    def weights(self, panel):
        night, day = _strict(self.targets(panel))
        wn, wd = self._zeros(panel)
        wn[self.params["symbol"]] = night.to_numpy()
        wd[self.params["symbol"]] = day.to_numpy()
        return wn, wd


SLATE6 = (RebalanceThreshold, LastWeekReversal)
_inc.REGISTRY.update({cls.name: cls for cls in SLATE6})
