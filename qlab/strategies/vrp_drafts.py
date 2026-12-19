"""Draft rules from the overnight options research of 2026-12-19 (research/drafts/vrp-2027-01/). PAPER research.

These are NOT registered cards. The classes exist only so that the power check (`qlab power`) can run a draft's own
rule on made-up prices, which loop v2 asks for before any card is registered. No rule here has been run on real
data, and nothing here is wired into a bot. Branch `vrp-research` only.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..research import putmodel as _pm
from . import incubator as _inc
from .base import Strategy


def _strict(target: pd.Series) -> tuple[pd.Series, pd.Series]:
    """As slate4._strict: decided after the close of t, traded at the next opening auction (day[t+1], night[t+2])."""
    day = target.shift(1).fillna(0.0)
    night = target.shift(2).fillna(0.0)
    return night, day


class VixHighPutWrite(Strategy):
    """Draft VRP-J2: hold a modelled put-writing series only in cycles that begin while VIX is above its own median.

    Roll sessions are the standard monthly expiry sessions (third Friday, or the session before it), as H040. The
    decision for the cycle that starts at roll session r uses data up to the close of the session before r: VIX's
    close on that session against the median of VIX's closes on the `window` sessions up to and including it (all of
    them present). On when strictly above; off otherwise, before the first roll, and when a value is missing. The
    decision is the target for every session from r to the one before the next roll. Strict timing."""
    name = "vix_high_put_write"
    defaults = {"series": "PUTMODEL_ATM", "window": 252}

    def __init__(self, **params):
        super().__init__(**params)
        w = self.params["window"]
        if isinstance(w, bool) or not isinstance(w, (int, np.integer)) or w < 2:
            raise ValueError(f"{self.name}: window must be a whole number of at least 2, not {w!r}")

    @property
    def symbols(self):
        return [self.params["series"]]

    def targets(self, panel) -> pd.Series:
        w = int(self.params["window"])
        sess = panel.sessions
        vix = panel.aux["VIX"].reindex(sess).to_numpy(dtype=float)
        med = pd.Series(vix).rolling(w, min_periods=w).median().to_numpy()
        rolls = np.flatnonzero(sess.isin(_pm.expiry_sessions(sess)))
        target = np.zeros(len(sess))
        for j, r in enumerate(rolls):
            end = rolls[j + 1] if j + 1 < len(rolls) else len(sess)
            p = r - 1
            on = bool(p >= 0 and np.isfinite(vix[p]) and np.isfinite(med[p]) and vix[p] > med[p])
            target[r:end] = 1.0 if on else 0.0
        return pd.Series(target, index=sess)

    def weights(self, panel):
        night, day = _strict(self.targets(panel))
        wn, wd = self._zeros(panel)
        wn[self.params["series"]] = night.to_numpy()
        wd[self.params["series"]] = day.to_numpy()
        return wn, wd


_inc.REGISTRY.update({VixHighPutWrite.name: VixHighPutWrite})
