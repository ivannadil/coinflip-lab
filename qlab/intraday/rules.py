"""Registry of intraday rules, and a rule with no information for calibrating the contest.

The draft rules of league 1 live in rules_a.py (L01 to L08) and rules_b.py (L09 to L16). Nothing
in this file is approved for anything.
"""
from __future__ import annotations

import numpy as np

from .base import IntradayStrategy


class RandomIntraday(IntradayStrategy):
    """No information at all: each day it enters at `entries` random minutes and holds `minutes`
    each. The draw depends only on the seed and the calendar date, never on a price, so the rule
    has no edge by construction. It exists to calibrate the contest (how often do the tests cry
    wolf?) and is never a hypothesis."""
    name = "random_intraday"
    defaults = {"symbol": "SPY", "entries": 2, "minutes": 30, "seed": 1, "weight": 1.0}

    @property
    def symbols(self):
        return [self.params["symbol"]]

    def weights(self, panel) -> np.ndarray:
        W = self._zeros(panel)
        hold, entries = int(self.params["minutes"]), int(self.params["entries"])
        for d, day in enumerate(panel.days):
            n = int(panel.n_minutes[d])
            if n <= hold:
                continue
            rng = np.random.default_rng([int(self.params["seed"]), int(day.toordinal())])
            for start in rng.integers(0, n - hold, size=entries):
                W[d, start:start + hold, 0] = float(self.params["weight"])
        return W


def registry() -> dict:
    """Every intraday rule class by name. The draft files are imported here, not at module load,
    so a problem in one of them cannot break the engine."""
    out = {RandomIntraday.name: RandomIntraday}
    try:
        from .rules_a import REGISTRY_A
        out.update(REGISTRY_A)
    except ImportError:
        pass
    try:
        from .rules_b import REGISTRY_B
        out.update(REGISTRY_B)
    except ImportError:
        pass
    return out


def make(name: str, params: dict | None = None) -> IntradayStrategy:
    known = registry()
    if name not in known:
        raise KeyError(f"unknown intraday rule {name!r}; known: {sorted(known)}")
    return known[name](**(params or {}))
