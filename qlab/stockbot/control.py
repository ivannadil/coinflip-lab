"""The coin-flip control twin (docs/STOCK-BOT.md section 6): for each trade a rule opens, the twin opens the same
weight at the same close in a stock drawn at random (fixed seed) from that day's universe, in the same volatility
quintile, not already held by the twin, as qlab.stocks.twins.stock_swap draws it; it closes when the rule's trade
closes. Live, a trade's exit is not known when it opens, so "not held over the span" is checked at the entry."""
from __future__ import annotations

import zlib

import numpy as np
import pandas as pd

from ..stocks import twins


def _rng(seed: int, rule: str, session, slot: int) -> np.random.Generator:
    day = int(pd.Timestamp(session).strftime("%Y%m%d"))
    return np.random.default_rng([int(seed), zlib.crc32(rule.encode()), day, int(slot)])


def draw(panel, d: int, rule_key: str, taken: set, seed: int, rule: str, slot: int,
         quintiles: np.ndarray | None = None) -> str | None:
    """One twin key for the rule's new trade in `rule_key` at session d, or None when no key is eligible."""
    q = twins.vol_quintiles(panel) if quintiles is None else quintiles
    keys = list(panel.keys)
    j = keys.index(rule_key)
    has = panel.has_daily()[d]
    cand = (panel.U[d] == 1) & has & np.array([k not in taken for k in keys])
    pool = twins._matched_pool(cand[None, :], q[d], int(q[d, j]))[0]
    idx = np.flatnonzero(pool)
    if not len(idx):
        idx = np.flatnonzero(cand)
    if not len(idx):
        return None
    return keys[int(_rng(seed, rule, panel.days[d], slot).choice(idx))]
