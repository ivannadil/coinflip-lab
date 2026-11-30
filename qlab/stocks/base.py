"""The contract every stock rule obeys (section 10 of research/CONVENTIONS-STOCKS.md).

A rule is a pure function from a StockPanel to two weight arrays: W (days x bars x keys), the fraction of capital
held in each key during each bar, and N (days x keys), the fraction held from each close to the next open. A rule
never changes the panel it is given; it is handed panel.for_rules(), on which fill() and close_fill() raise.

Information rules (section 3, checked by qlab/stocks/leak.py). W[d, b] may use every field of earlier days, bars 0
to b-1 of day d, O[d] and night[d] only from b = 1, U, rank and sector of day d, `known` within its read-ahead
(exdate up to 5 sessions ahead, added and removed up to 2, the calendar flags any time), and the funds in `ref` under
the same rules. N[d] is decided at 15:45 (12:45 on an early close): the bars of day d that end by then
(panel.close_bars()[d] of them), O[d], night[d], and everything W[d, 0] may use; never C, H, L, V, VW or day of day d.
With too little history a rule holds nothing; it does not fail.

Long-only, no leverage: weights are finite, 0 to 1, and sum to at most 1 in every bar and every night; weights in
bars at or beyond n_bars[d] are 0; a weight may rise only where U[d, k] = 1 that day.
"""
from __future__ import annotations

import numpy as np

from .panel import StockPanel


class StockStrategy:
    name: str = "base"
    version: str = "1"
    bar_minutes: int = 30
    defaults: dict = {}

    def __init__(self, **params):
        unknown = set(params) - set(self.defaults)
        if unknown:
            raise ValueError(f"{self.name}: unknown parameters {sorted(unknown)}")
        self.params = {**self.defaults, **params}

    def weights(self, panel: StockPanel) -> tuple[np.ndarray, np.ndarray]:
        """(W, N): W days x bars x keys, N days x keys, in the order of panel.keys."""
        raise NotImplementedError

    def null_weights(self, panel: StockPanel, rng: np.random.Generator):
        """Optional rule-specific coin-flip twin, (W, N), for a draft that names one. Return None to use the
        stock-swap twin of qlab/stocks/twins.py."""
        return None

    # helpers -----------------------------------------------------------
    def _zeros(self, panel: StockPanel) -> tuple[np.ndarray, np.ndarray]:
        """All-cash weights of the right shapes for this panel."""
        return np.zeros(panel.o.shape), np.zeros(panel.O.shape)

    def describe(self) -> dict:
        return {"name": self.name, "version": self.version, "bar_minutes": self.bar_minutes,
                "params": dict(self.params)}
