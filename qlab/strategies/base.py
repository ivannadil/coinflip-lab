"""The contract every bot obeys, in research and live.

A strategy is a pure function from a Panel to two weight tables (night, day).
The same function produces the backtest and the live decision, so there is no
separate "live version" that could drift from what was tested.

Information rules (enforced by backtest/leak.py, see there):
  day[t]   may use data up to the close of t-1.
  night[t] may use data up to the open of t-1, or up to the close of t-1 when the
           class sets near_close_proxy = True (a declared, live-checked assumption).

Long-only, no leverage: weights are >= 0 and sum to at most 1.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..data.panel import Panel


class Strategy:
    name: str = "base"
    version: str = "1"
    near_close_proxy: bool = False
    always_on: bool = False          # True when the position pattern never varies
    defaults: dict = {}

    def __init__(self, **params):
        unknown = set(params) - set(self.defaults)
        if unknown:
            raise ValueError(f"{self.name}: unknown parameters {sorted(unknown)}")
        self.params = {**self.defaults, **params}

    @property
    def symbols(self) -> list[str]:
        raise NotImplementedError

    def weights(self, panel: Panel) -> tuple[pd.DataFrame, pd.DataFrame]:
        raise NotImplementedError

    def null_weights(self, panel: Panel, rng: np.random.Generator):
        """Optional strategy-specific coin-flip twin: same positions in time, with the
        one decision the hypothesis is about replaced by a coin flip. Return None to
        use the generic time-shift twins."""
        return None

    # helpers -----------------------------------------------------------
    def _zeros(self, panel: Panel) -> tuple[pd.DataFrame, pd.DataFrame]:
        z = pd.DataFrame(0.0, index=panel.sessions, columns=self.symbols)
        return z.copy(), z.copy()

    def describe(self) -> dict:
        return {"name": self.name, "version": self.version, "params": dict(self.params),
                "symbols": self.symbols, "near_close_proxy": self.near_close_proxy}
