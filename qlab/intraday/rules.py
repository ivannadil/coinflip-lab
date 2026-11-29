"""Registry of intraday rules, and a rule with no information for calibrating the contest.

The draft rules of league 1 live in rules_a.py (L01 to L08) and rules_b.py (L09 to L16); slate 2's S07 and S09 are in rules_c.py. Nothing
in this file is approved for anything.
"""
from __future__ import annotations

import importlib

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
    so the engine does not depend on them. A draft file that exists but fails to import raises:
    a contest must never run with half its entrants silently missing."""
    out = {RandomIntraday.name: RandomIntraday}
    import importlib.util
    for module, attribute in (("rules_a", "REGISTRY_A"), ("rules_b", "REGISTRY_B"), ("rules_c", "REGISTRY_C")):
        if importlib.util.find_spec(f"{__package__}.{module}") is None:
            continue                                   # the file is not there: fine
        found = getattr(importlib.import_module(f"{__package__}.{module}"), attribute)   # a broken file raises
        clash = set(found) & set(out)
        if clash:
            raise ValueError(f"two intraday rules share a name: {sorted(clash)}")
        out.update(found)
    return out


def make(name: str, params: dict | None = None) -> IntradayStrategy:
    known = registry()
    if name not in known:
        raise KeyError(f"unknown intraday rule {name!r}; known: {sorted(known)}")
    return known[name](**(params or {}))
