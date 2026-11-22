"""Coin-flip control bots.

The lab's standard is "better than a coin flip", so the live book carries literal
coin-flip twins next to the real bots: same instruments, same sizing, same costs,
same broker, with the one thing the hypothesis claims to know replaced by chance.
If a real bot cannot beat its twin over time, it has shown no edge.

Three ways to build a twin, picked by `mode`:
  null   use the strategy's own `null_weights` (e.g. a coin picks which fund to
         hold, or the sectors are drawn at random).
  coin   for strategies that are always in the market: each session a coin decides
         whether the position is held at all.
  shift  replay the strategy's own positions `k` sessions late, so the twin trades
         just as often and holds just as long, at times unrelated to the signal.
  auto   null if the strategy has one, else coin for always-on strategies, else shift.

Every twin is deterministic given its seed, so the daily parity check can re-derive it.
"""
from __future__ import annotations

import hashlib

import numpy as np
import pandas as pd

from ..data.panel import Panel


def _coin(seed: int, day: pd.Timestamp) -> bool:
    h = hashlib.sha256(f"{seed}:{pd.Timestamp(day).date()}".encode()).digest()
    return h[0] % 2 == 0


class ControlTwin:
    """Wraps a real strategy and exposes the same `weights(panel)` contract."""

    def __init__(self, strategy, seed: int = 1, mode: str = "auto"):
        self.strategy = strategy
        self.seed = int(seed)
        self.name = f"control[{strategy.name}]"
        self.version = getattr(strategy, "version", "1")
        self.params = dict(getattr(strategy, "params", {}))
        if mode == "auto":
            mode = self._auto_mode()
        if mode not in ("null", "coin", "shift"):
            raise ValueError(f"unknown control mode {mode!r}")
        self.mode = mode
        # a lagged copy needs nothing from today; the other twins inherit the strategy's rule
        self.near_close_proxy = False if mode == "shift" else bool(getattr(strategy, "near_close_proxy", False))
        self.shift = 5 + int(np.random.default_rng(self.seed).integers(0, 58))   # 5..62 sessions late

    @property
    def symbols(self) -> list[str]:
        return self.strategy.symbols

    def _auto_mode(self) -> str:
        if type(self.strategy).null_weights is not _base_null():
            return "null"
        return "coin" if getattr(self.strategy, "always_on", False) else "shift"

    def weights(self, panel: Panel) -> tuple[pd.DataFrame, pd.DataFrame]:
        if self.mode == "null":
            out = self.strategy.null_weights(panel, np.random.default_rng(self.seed))
            if out is None:
                raise ValueError(f"{self.strategy.name} has no null_weights; use mode shift or coin")
            return out
        wn, wd = self.strategy.weights(panel)
        if self.mode == "shift":
            return wn.shift(self.shift).fillna(0.0), wd.shift(self.shift).fillna(0.0)
        flips = np.array([_coin(self.seed, d) for d in panel.sessions], dtype=float)
        return wn.mul(flips, axis=0), wd.mul(flips, axis=0)

    def describe(self) -> dict:
        return {"name": self.name, "mode": self.mode, "seed": self.seed, "shift": self.shift,
                "symbols": self.symbols, "near_close_proxy": self.near_close_proxy}


def _base_null():
    from ..strategies.base import Strategy

    return Strategy.null_weights
