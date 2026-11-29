"""What an intraday trade costs, per side, as a fraction of the value traded.

    side[d, m, i] = max(floor, half_spread[d, m, i]) + extra

A market order pays half the quoted spread each way. `extra` covers the SEC fee on sales
(about 0.10 basis points averaged over a buy and a sell) and slippage (0.25). `floor` is the
least any half-spread may be, measured or assumed. A basis point is one hundredth of one
percent.

Where the half-spread comes from:
  a measured table, when the model has one for the symbol. table[symbol][year] holds two
      numbers in basis points, `open` and `rest`: minutes 0 to open_minutes - 1 (the first
      fifteen) use `open`, later minutes use `rest`. A year missing from the table uses the
      nearest year that is present (the earlier one when two are equally near). Year keys
      may be integers or strings.
  otherwise half of a one-cent spread, 0.5 x tick / P[d, i], where P[d, i] is the open of
      the day's first bar that has a trade.

A symbol costs nothing on a day it does not trade: no weight can be held in it that day.
Every result is also reported with costs doubled (`scaled(2)`).
"""
from __future__ import annotations

import copy
import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .. import config
from .panel import MinutePanel

MEASURED_FILE = "half_spread_bps.json"      # in data/reference, written by `qlab minute spreads`


@dataclass
class IntradayCostModel:
    """Per-side trading cost.

    tick: assumed quoted spread in dollars, for symbols with no measured half-spread.
    extra_bps: fee and slippage allowance, in basis points per side.
    floor_bps: smallest half-spread charged, in basis points.
    multiplier: every cost is multiplied by this (2.0 is the doubled-cost report).
    half_spread_table: {symbol: {year: {"open": basis points, "rest": basis points}}}.
    open_minutes: how many minutes from the open use the `open` value.
    """

    tick: float = 0.01
    extra_bps: float = 0.35
    floor_bps: float = 0.15
    multiplier: float = 1.0
    half_spread_table: dict | None = None
    open_minutes: int = 15

    def side_cost(self, panel: MinutePanel) -> np.ndarray:
        """D x M x N cost per side. Zeros beyond a session's last minute, and zeros for a symbol
        on a day it does not trade."""
        first = panel.first_trade_minute()
        price = np.take_along_axis(panel.o, np.maximum(first, 0)[:, None, :], axis=1)[:, 0, :]
        return self._side(panel, np.where(first >= 0, price, np.nan))

    def scaled(self, k: float) -> "IntradayCostModel":
        """A copy with every cost multiplied by k."""
        return IntradayCostModel(self.tick, self.extra_bps, self.floor_bps, self.multiplier * k,
                                 copy.deepcopy(self.half_spread_table), self.open_minutes)

    @classmethod
    def measured(cls, path: str | Path | None = None) -> "IntradayCostModel":
        """The model with the half-spreads measured from quotes (data/reference/half_spread_bps.json,
        written by `qlab minute spreads`; see qlab/data/quotes.py). `open` is the half-spread just
        after the open (09:31), `rest` the one over all sampled moments of the day."""
        path = Path(path) if path is not None else config.REFERENCE / MEASURED_FILE
        if not path.exists():
            raise FileNotFoundError(f"there are no measured spreads yet: {path} does not exist. "
                                    "`qlab minute spreads` writes it.")
        table: dict = {}
        for symbol, entry in json.loads(path.read_text())["symbols"].items():
            rest = {int(year): float(bps) for year, bps in (entry.get("half_spread_bps") or {}).items()}
            at_open = {int(year): float(bps) for year, bps in (entry.get("half_spread_bps_at_open") or {}).items()}
            if not rest:
                continue
            table[symbol] = {}
            for year in sorted(set(rest) | set(at_open)):
                all_day = rest[_nearest(rest, year)]
                table[symbol][year] = {"open": at_open[_nearest(at_open, year)] if at_open else all_day, "rest": all_day}
        return cls(half_spread_table=table)

    # ------------------------------------------------------------ the formula
    def _measured_years(self, symbol: str) -> dict[int, tuple[float, float]]:
        """{year: (open, rest)} in basis points for a symbol in the table; empty when it is not there."""
        out = {}
        for year, pair in ((self.half_spread_table or {}).get(symbol) or {}).items():
            open_bps, rest_bps = (pair["open"], pair["rest"]) if isinstance(pair, Mapping) else pair
            out[int(year)] = (float(open_bps), float(rest_bps))
        return out

    def _side(self, panel: MinutePanel, first_price: np.ndarray) -> np.ndarray:
        """side[d, m, i], given P (D x N): the open of each day's first bar with a trade, NaN on a
        day the symbol does not trade. The engine calls this with the prices it already has."""
        D, M, N = panel.o.shape
        price = np.asarray(first_price, dtype=np.float64)
        trades_today = price > 0                                    # a missing or non-positive price is no price
        price = np.where(trades_today, price, 1.0)                  # (any number: those days are set to 0 below)
        half = np.repeat((0.5 * self.tick / price)[:, None, :], M, axis=1)      # half a cent: the same all day
        years = panel.days.year.to_numpy()
        for i, symbol in enumerate(panel.symbols):
            measured = self._measured_years(symbol)
            for year in (np.unique(years) if measured else ()):
                open_bps, rest_bps = measured[_nearest(measured, int(year))]
                rows = years == year
                half[rows, :, i] = rest_bps / 1e4
                half[rows, :self.open_minutes, i] = open_bps / 1e4
        side = self.multiplier * (np.maximum(self.floor_bps / 1e4, half) + self.extra_bps / 1e4)
        side[panel._outside()] = 0.0
        side *= trades_today[:, None, :]                            # nothing can be held on a day with no trade
        return side


def _nearest(by_year: Mapping, year: int) -> int:
    """The year in the table nearest to `year`; the earlier one when two are equally near."""
    return min(by_year, key=lambda known: (abs(known - year), known))
