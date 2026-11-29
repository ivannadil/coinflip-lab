"""The contract every intraday rule obeys.

A rule is a pure function from a MinutePanel to target weights W with shape
days x minutes x symbols. W[d, m, i] is the fraction of the bot's capital held in symbol i
during minute m of day d. The trade that moves the holding from W[d, m-1] to W[d, m] is made
at the start of minute m, and every day starts and ends flat. A rule never changes the panel
it is given.

Information rules (enforced by intraday/leak.py, written out in section 3 of
research/CONVENTIONS-INTRADAY.md). W[d, m] may use:
  the bars of day d (o, h, l, c, vw, v, and px()) for minutes 0 to m-1 only, and every bar of
      earlier days;
  day_return and aux up to day d-1;
  split_factor up to and including day d: it counts only the splits so far;
  known for any day: it is public in advance;
  overnight[d, i] only from the minute after symbol i's first trade of day d, and never on a
      day the symbol does not trade.
A rule is handed panel.for_rules(): the same data, read-only, on which fill_open() and
last_price() raise. Those two belong to the engine and hold prices from later in the day.
With too little history a rule holds nothing; it does not fail.

Long-only, no leverage: weights are finite, >= 0 and sum to at most 1 in every minute.
Weights at minutes at or beyond the session's length (n_minutes[d]) must be 0.
"""
from __future__ import annotations

import numpy as np

from .panel import MinutePanel


class IntradayStrategy:
    name: str = "base"
    version: str = "1"
    defaults: dict = {}

    def __init__(self, **params):
        unknown = set(params) - set(self.defaults)
        if unknown:
            raise ValueError(f"{self.name}: unknown parameters {sorted(unknown)}")
        self.params = {**self.defaults, **params}

    @property
    def symbols(self) -> list[str]:
        raise NotImplementedError

    def weights(self, panel: MinutePanel) -> np.ndarray:
        """Target weights, days x minutes x symbols, in the order of panel.symbols restricted
        to this rule's own symbols. The engine is given a panel built for exactly those."""
        raise NotImplementedError

    def null_weights(self, panel: MinutePanel, rng: np.random.Generator):
        """Optional rule-specific coin-flip twin: the same kind of holdings, with the one
        decision the hypothesis is about replaced by a coin flip. Return None to use the
        generic twins in intraday/twins.py."""
        return None

    # helpers -----------------------------------------------------------
    def _zeros(self, panel: MinutePanel) -> np.ndarray:
        """All-cash weights of the right shape for this rule on this panel."""
        own = set(self.symbols)
        n = sum(1 for s in panel.symbols if s in own)
        return np.zeros((panel.o.shape[0], panel.o.shape[1], n))

    def describe(self) -> dict:
        return {"name": self.name, "version": self.version, "params": dict(self.params),
                "symbols": list(self.symbols)}
