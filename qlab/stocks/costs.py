"""What a stock trade costs, per side, as a fraction of the value traded (section 5 of research/CONVENTIONS-STOCKS.md).

    side = max(floor, half_spread) + extra          extra = 0.35 bp (SEC fee and slippage), floor = 0.15 bp

Later bars and the close use the `rest` half-spread of the measured table (data/reference/sp500/
half_spread_bps_stocks.json, written by qlab.data.stocks.summarise_spreads), for the key's year or the nearest sampled
year (the earlier on a tie); without a measured value, half of a one-cent spread at the day's open, 0.5 x 0.01 /
O[d, k].

A trade at the official open (bar 0), since version 1.3: the key's measured opening-auction cost for the year (the
nearest sampled year, the earlier on a tie) from data/reference/sp500/open_auction_bps_stocks.json (written by
qlab.data.stocks.summarise_open_auction: the median distance of the official open from the midquote of the next
second); without an auction value for the key, the 09:31 quoted `open` half-spread; without that, half a cent over the
open. When the model has no auction table (the file was not there), bar 0 is charged as in versions 1.0 to 1.2, as
league 4's round 1 ran: the quoted `open` half-spread, else the key's `rest`, else half a cent. `open_rule` says which
of the two applies, and `sources` names the files the model was loaded from.

On a day a key has no daily bar nothing in it can be bought or sold (qlab/stocks/engine.py); its rate is still
defined, from the last day with an open. A basis point (bp) is one hundredth of one percent. Every result is also
reported with costs doubled (`scaled(2)`).
"""
from __future__ import annotations

import copy
import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from ..data import stocks
from .panel import StockPanel

AUCTION_RULE = "auction"            # version 1.3: bar 0 pays the measured opening-auction cost
QUOTED_RULE = "quoted_open"         # versions 1.0 to 1.2: bar 0 pays the 09:31 quoted half-spread


@dataclass
class StockCostModel:
    """Per-side trading cost.

    tick: assumed quoted spread in dollars, for keys with no measured half-spread.
    extra_bps: fee and slippage allowance, in basis points per side.
    floor_bps: smallest half-spread charged, in basis points.
    multiplier: every cost is multiplied by this (2.0 is the doubled-cost report).
    half_spread_table: {key: {year: {"open": bp, "rest": bp}}}, or the file's own layout
        {key: {"open": {year: bp}, "rest": {year: bp}}}.
    auction_table: {key: {year: bp}}, or the file's own layout {key: {"auction": {year: bp}, "samples": n}}; None
        means there is none, and bar 0 is charged as in versions 1.0 to 1.2.
    sources: the files the model was loaded from (path and short hash), for the record.
    """

    tick: float = 0.01
    extra_bps: float = 0.35
    floor_bps: float = 0.15
    multiplier: float = 1.0
    half_spread_table: dict | None = None
    auction_table: dict | None = None
    sources: dict = field(default_factory=dict)

    @property
    def open_rule(self) -> str:
        """Which charge applies to a trade at the official open: "auction" (1.3) or "quoted_open" (1.0 to 1.2)."""
        return AUCTION_RULE if self.auction_table is not None else QUOTED_RULE

    def scaled(self, k: float) -> "StockCostModel":
        """A copy with every cost multiplied by k."""
        return StockCostModel(self.tick, self.extra_bps, self.floor_bps, self.multiplier * k,
                              copy.deepcopy(self.half_spread_table), copy.deepcopy(self.auction_table),
                              dict(self.sources))

    @classmethod
    def measured(cls, path: str | Path | None = None, auction_path: str | Path | None = None) -> "StockCostModel":
        """The model with the half-spreads measured from quotes (qlab.data.stocks.summarise_spreads) and, when the
        file is there, the measured opening-auction costs (qlab.data.stocks.summarise_open_auction). A missing
        auction file, or one marked {"absent": true}, leaves bar 0 as in version 1.2."""
        path = Path(path) if path is not None else stocks.SPREAD_SUMMARY
        if not path.exists():
            raise FileNotFoundError(f"there are no measured stock spreads yet: {path} does not exist. "
                                    "qlab.data.stocks.sample_spreads and summarise_spreads write it.")
        spreads = json.loads(path.read_text())
        sources = {"spreads": {"path": str(path), "sha": _sha(path)}}
        auction_path = Path(auction_path) if auction_path is not None else stocks.AUCTION_SUMMARY
        auction = None
        if auction_path.exists():
            body = json.loads(auction_path.read_text())
            if not body.get("absent"):
                auction = body.get("keys", body)
            sources["auction"] = {"path": str(auction_path), "sha": _sha(auction_path),
                                  "absent": bool(body.get("absent", False))}
        else:
            sources["auction"] = {"path": str(auction_path), "sha": None, "absent": True}
        return cls(half_spread_table=spreads.get("keys", spreads), auction_table=auction, sources=sources)

    # ------------------------------------------------------------------ the formula
    def _measured_years(self, key: str) -> dict[int, tuple[float | None, float | None]]:
        """{year: (open, rest)} in basis points for a key in the spread table (None where not sampled)."""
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

    def _auction_years(self, key: str) -> dict[int, float]:
        """{year: bp}: the key's measured opening-auction cost by year (empty when it has none)."""
        entry = (self.auction_table or {}).get(key) or {}
        values = entry.get("auction", entry) if isinstance(entry, Mapping) else {}
        out = {}
        for year, bps in (values or {}).items():
            if str(year).lstrip("-").isdigit() and bps is not None and np.isfinite(float(bps)):
                out[int(year)] = float(bps)
        return out

    def rates(self, panel: StockPanel) -> tuple[np.ndarray, np.ndarray]:
        """(open, rest): D x K costs per side of a trade at the official open (bar 0) and of a trade in a later bar
        or at the close."""
        price = pd.DataFrame(np.where(panel.O > 0, panel.O, np.nan)).ffill().bfill().to_numpy()
        with np.errstate(all="ignore"):
            half = 0.5 * self.tick / price                      # half a cent at the day's open
        half = np.where(np.isfinite(half), half, 0.0)
        half_open, half_rest = half.copy(), half.copy()
        years = panel.days.year.to_numpy()
        use_auction = self.auction_table is not None
        for k, key in enumerate(panel.keys):
            measured = self._measured_years(key)
            auctions = self._auction_years(key) if use_auction else {}
            if not measured and not auctions:
                continue
            opens = {y: v[0] for y, v in measured.items() if v[0] is not None}
            rests = {y: v[1] for y, v in measured.items() if v[1] is not None}
            for year in np.unique(years):
                rows = years == year
                rest = rests[_nearest(rests, int(year))] if rests else None
                if use_auction:                                 # version 1.3: auction, else the quoted open
                    at_open = (auctions[_nearest(auctions, int(year))] if auctions
                               else opens[_nearest(opens, int(year))] if opens else None)
                else:                                           # versions 1.0 to 1.2, as round 1 ran
                    at_open = opens[_nearest(opens, int(year))] if opens else rest
                if rest is not None:
                    half_rest[rows, k] = rest / 1e4
                if at_open is not None:
                    half_open[rows, k] = at_open / 1e4
        floor, extra = self.floor_bps / 1e4, self.extra_bps / 1e4
        return (self.multiplier * (np.maximum(floor, half_open) + extra),
                self.multiplier * (np.maximum(floor, half_rest) + extra))

    def side_cost(self, panel: StockPanel) -> np.ndarray:
        """D x B x K: the cost per side of a trade at the start of each bar (bar 0 the official open); 0 beyond the
        session's last bar."""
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


def _sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:12]
