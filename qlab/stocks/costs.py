"""What a stock trade costs, per side, as a fraction of the value traded (section 5 of research/CONVENTIONS-STOCKS.md).

    side = max(floor, half_spread) + extra          extra = 0.35 bp (SEC fee and slippage), floor = 0.15 bp

The half-spread comes from the measured table when it has the key (data/reference/sp500/half_spread_bps_stocks.json,
written by qlab.data.stocks.summarise_spreads): `open` for the opening auction (bar 0), `rest` for later bars and
the close, for the key's year or the nearest sampled year (the earlier on a tie). Without a measured value it is
half of a one-cent spread at the day's open, 0.5 x 0.01 / O[d, k]. On a day a key has no daily bar nothing in it can
be bought or sold (qlab/stocks/engine.py); its rate is still defined, from the last day with an open. A basis point
(bp) is one hundredth of one percent. Every result is also reported with costs doubled (`scaled(2)`).
"""
from __future__ import annotations

import copy
import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from ..data import stocks
from .panel import StockPanel


@dataclass
class StockCostModel:
    """Per-side trading cost.

    tick: assumed quoted spread in dollars, for keys with no measured half-spread.
    extra_bps: fee and slippage allowance, in basis points per side.
    floor_bps: smallest half-spread charged, in basis points.
    multiplier: every cost is multiplied by this (2.0 is the doubled-cost report).
    half_spread_table: {key: {year: {"open": bp, "rest": bp}}}, or the file's own layout
        {key: {"open": {year: bp}, "rest": {year: bp}}}.
    """

    tick: float = 0.01
    extra_bps: float = 0.35
    floor_bps: float = 0.15
    multiplier: float = 1.0
    half_spread_table: dict | None = None

    def scaled(self, k: float) -> "StockCostModel":
        """A copy with every cost multiplied by k."""
        return StockCostModel(self.tick, self.extra_bps, self.floor_bps, self.multiplier * k,
                              copy.deepcopy(self.half_spread_table))

    @classmethod
    def measured(cls, path: str | Path | None = None) -> "StockCostModel":
        """The model with the half-spreads measured from quotes (qlab.data.stocks.summarise_spreads)."""
        path = Path(path) if path is not None else stocks.SPREAD_SUMMARY
        if not path.exists():
            raise FileNotFoundError(f"there are no measured stock spreads yet: {path} does not exist. "
                                    "qlab.data.stocks.sample_spreads and summarise_spreads write it.")
        body = json.loads(path.read_text())
        return cls(half_spread_table=body.get("keys", body))

    # ------------------------------------------------------------------ the formula
    def _measured_years(self, key: str) -> dict[int, tuple[float | None, float | None]]:
        """{year: (open, rest)} in basis points for a key in the table (None where that value was not sampled)."""
        entry = (self.half_spread_table or {}).get(key) or {}
        out: dict[int, list] = {}
        if isinstance(entry.get("open"), Mapping) or isinstance(entry.get("rest"), Mapping):
            for slot, name in ((0, "open"), (1, "rest")):
                for year, bps in (entry.get(name) or {}).items():
                    if bps is not None and np.isfinite(float(bps)):
                        out.setdefault(int(year), [None, None])[slot] = float(bps)
        else:
            for year, pair in entry.items():
                if not str(year).lstrip("-").isdigit():
                    continue
                open_bps, rest_bps = (pair.get("open"), pair.get("rest")) if isinstance(pair, Mapping) else pair
                out[int(year)] = [None if open_bps is None else float(open_bps),
                                  None if rest_bps is None else float(rest_bps)]
        return {y: (v[0], v[1]) for y, v in out.items()}

    def rates(self, panel: StockPanel) -> tuple[np.ndarray, np.ndarray]:
        """(open, rest): D x K costs per side of a trade in the opening auction (bar 0) and of a trade in a later
        bar or at the close."""
        D, K = panel.O.shape
        price = pd.DataFrame(np.where(panel.O > 0, panel.O, np.nan)).ffill().bfill().to_numpy()
        with np.errstate(all="ignore"):
            half = 0.5 * self.tick / price                      # half a cent at the day's open
        half = np.where(np.isfinite(half), half, 0.0)
        half_open, half_rest = half.copy(), half.copy()
        years = panel.days.year.to_numpy()
        for k, key in enumerate(panel.keys):
            measured = self._measured_years(key)
            if not measured:
                continue
            opens = {y: v[0] for y, v in measured.items() if v[0] is not None}
            rests = {y: v[1] for y, v in measured.items() if v[1] is not None}
            for year in np.unique(years):
                rows = years == year
                rest = rests[_nearest(rests, int(year))] if rests else None
                at_open = opens[_nearest(opens, int(year))] if opens else rest
                if rest is not None:
                    half_rest[rows, k] = rest / 1e4
                if at_open is not None:
                    half_open[rows, k] = at_open / 1e4
        floor, extra = self.floor_bps / 1e4, self.extra_bps / 1e4
        return (self.multiplier * (np.maximum(floor, half_open) + extra),
                self.multiplier * (np.maximum(floor, half_rest) + extra))

    def side_cost(self, panel: StockPanel) -> np.ndarray:
        """D x B x K: the cost per side of a trade at the start of each bar (bar 0 the opening auction); 0 beyond
        the session's last bar."""
        at_open, rest = self.rates(panel)
        out = np.repeat(rest[:, None, :], panel.o.shape[1], axis=1)
        out[:, 0] = at_open
        out[panel._outside()] = 0.0
        return out

    def close_cost(self, panel: StockPanel) -> np.ndarray:
        """D x K: the cost per side of a trade at the close."""
        return self.rates(panel)[1]


def _nearest(by_year: Mapping, year: int) -> int:
    """The year in the table nearest to `year`; the earlier one when two are equally near."""
    return min(by_year, key=lambda known: (abs(int(known) - year), int(known)))
