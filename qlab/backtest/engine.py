"""Auction-to-auction backtest engine.

Every session has two segments: night (previous close -> open) and day (open -> close).
A strategy supplies a target weight per symbol for each segment. Positions change
only in the opening or closing auction, at the official print, and every change
pays a per-side cost. Idle cash earns the T-bill rate, and results are reported as
excess returns over that rate, so "hold cash" scores exactly zero.

The engine cannot see how the weights were made. Whether they used information
that was available in time is checked separately by backtest/leak.py.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .. import cal
from ..data.panel import Panel


# Per-side cost of the six funds added for card H042 (rule R8; research/CONVENTIONS.md, 2026-12-12): 10 bp, half of
# an 18 bp quoted spread plus 1 bp of slippage, because their spreads from 2007 on are unknown. Every other symbol
# keeps the default half_spread_bps + slippage_bps (1.5 bp).
ADDED_FUND_BPS = {"USO": 10.0, "DBA": 10.0, "UUP": 10.0, "FXY": 10.0, "TIP": 10.0, "BWX": 10.0}


@dataclass
class CostModel:
    """Per-side trading cost as a fraction of traded value.

    half_spread_bps: half the quoted spread of the instrument (liquid ETFs trade a
        cent wide, i.e. well under 1 bp of half-spread; auction orders pay no spread
        at all, so charging it is conservative).
    slippage_bps: allowance for the auction print moving against a retail order and
        for whole-share rounding.
    per_symbol_bps: a symbol's own full per-side cost, replacing the two above; by default
        ADDED_FUND_BPS. multiplier scales every cost (G4 doubles them all).
    """

    half_spread_bps: float = 0.5
    slippage_bps: float = 1.0
    per_symbol_bps: dict[str, float] = field(default_factory=lambda: dict(ADDED_FUND_BPS))
    multiplier: float = 1.0

    def side_cost(self, symbol: str) -> float:
        bps = self.per_symbol_bps.get(symbol, self.half_spread_bps + self.slippage_bps)
        return self.multiplier * bps / 1e4

    def scaled(self, k: float) -> "CostModel":
        return CostModel(self.half_spread_bps, self.slippage_bps, dict(self.per_symbol_bps), self.multiplier * k)


@dataclass
class BacktestResult:
    sessions: pd.DatetimeIndex
    symbols: list[str]
    W: np.ndarray            # (2T, N) weights per segment: night(t0), day(t0), night(t1), ...
    X: np.ndarray            # (2T, N) asset excess returns per segment
    cost: np.ndarray         # (2T,) cost paid at the auction that opens the segment
    rf_seg: np.ndarray       # (2T,) risk-free accrual per segment
    daily_excess: pd.Series  # net of costs, in excess of cash
    daily_gross_excess: pd.Series
    daily_total: pd.Series   # net of costs, including interest on idle cash
    exposure: pd.Series      # mean gross weight across the session's two segments
    turnover: pd.Series      # traded value per session, as a fraction of equity
    zeroed_weights: int      # weights dropped because the asset had no return there

    @property
    def equity(self) -> pd.Series:
        return (1.0 + self.daily_total).cumprod()

    def slice(self, start=None, end=None) -> "BacktestResult":
        """Results restricted to a date range (weights and returns are unchanged)."""
        mask = np.ones(len(self.sessions), dtype=bool)
        if start is not None:
            mask &= self.sessions >= pd.Timestamp(start)
        if end is not None:
            mask &= self.sessions <= pd.Timestamp(end)
        seg = np.repeat(mask, 2)
        return BacktestResult(
            self.sessions[mask], self.symbols, self.W[seg], self.X[seg], self.cost[seg], self.rf_seg[seg],
            self.daily_excess[mask], self.daily_gross_excess[mask], self.daily_total[mask],
            self.exposure[mask], self.turnover[mask], self.zeroed_weights,
        )


def segment_returns(panel: Panel, symbols: list[str]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(R, rf_seg, valid): raw segment returns, cash accrual per segment, data mask."""
    sess = panel.sessions
    rn = panel.r_night()[symbols].to_numpy(dtype=float)
    rd = panel.r_day()[symbols].to_numpy(dtype=float)
    T, N = rn.shape
    R = np.empty((2 * T, N))
    R[0::2], R[1::2] = rn, rd
    valid = ~np.isnan(R)
    R = np.where(valid, R, 0.0)
    rf_annual = panel.aux.get("RF", pd.Series(0.0, index=sess)).reindex(sess).ffill().fillna(0.0).to_numpy()
    days = cal.calendar_days_since_previous(sess)
    rf_seg = np.zeros(2 * T)
    # interest accrues over the calendar nights between the previous close and this open,
    # at the rate known at the previous close
    rf_seg[0::2] = np.r_[0.0, rf_annual[:-1]] * days / 360.0
    return R, rf_seg, valid


def run_backtest(w_night: pd.DataFrame, w_day: pd.DataFrame, panel: Panel,
                 costs: CostModel | None = None) -> BacktestResult:
    costs = costs or CostModel()
    sess = panel.sessions
    symbols = list(w_night.columns)
    if list(w_day.columns) != symbols:
        raise ValueError("night and day weights must have the same columns")
    R, rf_seg, valid = segment_returns(panel, symbols)
    T, N = len(sess), len(symbols)
    W = np.empty((2 * T, N))
    W[0::2] = w_night.reindex(sess).fillna(0.0).to_numpy(dtype=float)
    W[1::2] = w_day.reindex(sess).fillna(0.0).to_numpy(dtype=float)
    if (W < -1e-12).any():
        raise ValueError("negative weights: this lab is long-only")
    if (W.sum(axis=1) > 1.0 + 1e-9).any():
        raise ValueError("weights sum above 1: no leverage")
    zeroed = int(((W != 0) & ~valid).sum())
    W = np.where(valid, W, 0.0)

    side = np.array([costs.side_cost(s) for s in symbols])
    dW = np.abs(np.diff(W, axis=0, prepend=np.zeros((1, N))))
    cost = dW @ side
    X = R - rf_seg[:, None]
    gross_excess = (W * X).sum(axis=1)
    net_excess = gross_excess - cost
    total = net_excess + rf_seg

    def daily(seg: np.ndarray) -> np.ndarray:
        return (1.0 + seg[0::2]) * (1.0 + seg[1::2]) - 1.0

    return BacktestResult(
        sessions=sess, symbols=symbols, W=W, X=X, cost=cost, rf_seg=rf_seg,
        daily_excess=pd.Series(daily(net_excess), index=sess),
        daily_gross_excess=pd.Series(daily(gross_excess), index=sess),
        daily_total=pd.Series(daily(total), index=sess),
        exposure=pd.Series((W[0::2].sum(axis=1) + W[1::2].sum(axis=1)) / 2.0, index=sess),
        turnover=pd.Series(dW[0::2].sum(axis=1) + dW[1::2].sum(axis=1), index=sess),
        zeroed_weights=zeroed,
    )


def episodes(res: BacktestResult, costs: CostModel | None = None) -> pd.DataFrame:
    """One row per trade: a run of consecutive segments with a position in a symbol.

    ret is the asset's excess return over the run, net of one entry and one exit.
    """
    costs = costs or CostModel()
    rows = []
    for j, sym in enumerate(res.symbols):
        held = res.W[:, j] > 0
        if not held.any():
            continue
        edges = np.diff(held.astype(int), prepend=0, append=0)
        starts, ends = np.where(edges == 1)[0], np.where(edges == -1)[0]
        for a, b in zip(starts, ends):
            gross = float(np.prod(1.0 + res.X[a:b, j]) - 1.0)
            rows.append({
                "symbol": sym,
                "entry": res.sessions[a // 2],
                "exit": res.sessions[(b - 1) // 2],
                "segments": int(b - a),
                "weight": float(res.W[a:b, j].mean()),
                "gross": gross,
                "ret": gross - 2.0 * costs.side_cost(sym),
            })
    return pd.DataFrame(rows, columns=["symbol", "entry", "exit", "segments", "weight", "gross", "ret"])
