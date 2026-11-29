"""Intraday backtest engine: minute-by-minute, flat overnight. Paper research only.

A rule supplies target weights W[d, m, i]: the fraction of the bot's capital held in symbol
i during minute m of day d. The trade that changes the holding is made at the start of the
minute, at fill_open() (section 4 of research/CONVENTIONS-INTRADAY.md). Every day starts
flat, and at the end of the session whatever is held is sold at the last traded price.
Every trade pays the per-side cost of its minute, and the closing sale is charged in the last
minute at the last minute's rate.

    r[d, m, i]  = F[d, m+1, i] / F[d, m, i] - 1          (last minute: L[d, i] / F[d, last, i] - 1)
    g[d, m]     = sum over i of W[d, m, i] x r[d, m, i]
    cost[d, m]  = sum over i of |W[d, m, i] - W[d, m-1, i]| x side[d, m, i]   (+ the closing sale in the last minute)
    day's net   = product over the day's minutes of (1 + g - cost), minus 1

A symbol that does not trade at all on a day has no prices: any weight in it that day counts
as 0 everywhere, and each such cell adds one to zeroed_weights.

A bot that is flat overnight earns the same interest on its cash whatever it does during
the day, so the day's net return is also its excess return over cash, and "do nothing"
scores exactly zero.

The engine cannot see how the weights were made. Whether they used information that was
available in time is checked separately by intraday/leak.py.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .costs import IntradayCostModel
from .panel import MinutePanel, _RulesView

SUM_TOLERANCE = 1e-9             # weights may sum to 1 plus this
NEGATIVE_TOLERANCE = 1e-12       # weights down to minus this are rounding noise and count as 0
TRADE_COLUMNS = ["day", "symbol", "entry_minute", "exit_minute", "minutes", "weight", "gross", "ret"]


@dataclass
class IntradayResult:
    days: pd.DatetimeIndex
    symbols: list[str]
    daily_excess: pd.Series         # net of costs; flat overnight, so also in excess of cash
    daily_gross_excess: pd.Series   # the same before costs
    daily_cost: pd.Series           # the day's total cost, as a fraction of capital
    exposure: pd.Series             # mean over the day's minutes of total weight
    turnover: pd.Series             # the day's traded value including the closing sale, as a fraction of capital
    trades: pd.DataFrame            # one row per trade (see _trades)
    zeroed_weights: int             # weights dropped because the symbol had no price there


@dataclass
class _Market:
    """Everything the panel and the cost model fix before any weight is known."""
    fill: np.ndarray            # D x M x N fill prices F
    close: np.ndarray           # D x N closing prices L
    r: np.ndarray               # D x M x N return of each symbol over each minute; 0 where a price is missing
    valid: np.ndarray           # D x M x N, True where that return exists
    complete: bool              # True when every minute inside a session has a return: nothing can be zeroed
    side: np.ndarray            # D x M x N cost per side; 0 beyond the session and on a day the symbol does not trade
    side_last: np.ndarray       # D x N cost per side in the session's last minute: the closing sale's rate
    last: np.ndarray            # D, the index of each session's last minute
    outside: np.ndarray | None  # D x M, True beyond the session; None when every session uses every slot
    n_minutes: np.ndarray       # D


def _market(panel: MinutePanel, costs: IntradayCostModel) -> _Market:
    if isinstance(panel, _RulesView):
        raise ValueError("the engine needs the full panel, not the for_rules() view that rules are handed")
    px = panel.px()
    F = panel._fill_open(px)
    L = panel._last_price(px)
    D = F.shape[0]
    last = panel.n_minutes - 1
    nxt = np.full_like(F, np.nan)               # the price each minute's holding is valued at when the minute ends
    nxt[:, :-1] = F[:, 1:]
    rows = np.arange(D)
    nxt[rows, last] = L                         # the last minute ends with the closing sale
    side = costs._side(panel, F[:, 0, :])       # F at minute 0 is the open of the day's first bar with a trade
    # a return exists where both prices do (a missing price is NaN, and NaN > 0 is False)
    valid = (F > 0) & (nxt > 0)
    r = nxt                                     # the same array, turned into returns in place
    np.divide(nxt, F, out=r, where=valid)
    np.subtract(r, 1.0, out=r, where=valid)
    r[~valid] = 0.0                             # where either price is missing the return is 0
    outside = panel._outside()
    complete = bool(valid[~outside].all())
    return _Market(fill=F, close=L, r=r, valid=valid, complete=complete, side=side, side_last=side[rows, last],
                   last=last, outside=outside if outside.any() else None, n_minutes=panel.n_minutes)


def _checked(W, panel: MinutePanel) -> np.ndarray:
    """The weights as a float array, or ValueError when they break the rules of section 3."""
    W = np.asarray(W, dtype=np.float64)
    if W.shape != panel.o.shape:
        raise ValueError(f"weights have shape {W.shape}; this panel needs {panel.o.shape} (days x minutes x symbols)")
    if not np.isfinite(W).all():
        raise ValueError("weights contain NaN or infinity")
    if (W < -NEGATIVE_TOLERANCE).any():
        raise ValueError("negative weights: this lab is long-only")
    if (W < 0).any():
        W = np.where(W < 0, 0.0, W)             # rounding noise below zero counts as 0 (a new array: the caller's is kept)
    if (W.sum(axis=2) > 1.0 + SUM_TOLERANCE).any():
        raise ValueError("weights sum above 1: no leverage")
    outside = panel._outside()
    if outside.any() and (W[outside] != 0).any():
        raise ValueError("non-zero weight at or beyond the session's last minute (n_minutes)")
    return W


def _effective(W: np.ndarray, mk: _Market) -> tuple[np.ndarray, int]:
    """Weights with every holding that has no return treated as 0, and how many were dropped."""
    if mk.complete:
        return W, 0
    dropped = (W != 0) & ~mk.valid
    zeroed = int(dropped.sum())
    return (np.where(dropped, 0.0, W), zeroed) if zeroed else (W, 0)


def _across_symbols(X: np.ndarray, per_symbol) -> np.ndarray:
    """Sum over symbols i of X[:, :, i] x per_symbol(i), as a days x minutes array."""
    D, M, N = X.shape
    if N == 0:
        return np.zeros((D, M))
    out = X[:, :, 0] * per_symbol(0)
    for i in range(1, N):
        out += X[:, :, i] * per_symbol(i)
    return out


def _minutes(W: np.ndarray, mk: _Market) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(g, cost, traded): each minute's gross return and cost (D x M), and each day's traded
    value (D), for weights that are already checked and effective."""
    rows = np.arange(W.shape[0])
    g = _across_symbols(W, lambda i: mk.r[:, :, i])
    dW = np.empty_like(W)
    dW[:, 0] = W[:, 0]                              # every day starts flat: W[d, -1] = 0
    np.subtract(W[:, 1:], W[:, :-1], out=dW[:, 1:])
    np.abs(dW, out=dW)
    if mk.outside is not None:
        dW[mk.outside] = 0.0                        # the drop to 0 after an early close is the closing sale, charged below
    closing = W[rows, mk.last]                      # D x N, sold at the session's last traded price
    cost = _across_symbols(dW, lambda i: mk.side[:, :, i])
    cost[rows, mk.last] += (closing * mk.side_last).sum(axis=1)     # the closing sale, at the last minute's rate
    traded = dW.sum(axis=(1, 2)) + closing.sum(axis=1)
    return g, cost, traded


def _compound(per_minute: np.ndarray) -> np.ndarray:
    """Each day's return from its minutes' returns: the product of (1 + return), minus 1.
    Minutes beyond the session hold 0 and change nothing."""
    return np.prod(1.0 + per_minute, axis=1) - 1.0


def _daily_net(W: np.ndarray, mk: _Market) -> np.ndarray:
    """Each day's net return for checked weights (zeroing included). The twins use this."""
    W, _ = _effective(W, mk)
    g, cost, _ = _minutes(W, mk)
    return _compound(g - cost)


def run_intraday(W, panel: MinutePanel, costs: IntradayCostModel | None = None) -> IntradayResult:
    """Simulate target weights W (days x minutes x symbols) on the panel.

    Raises ValueError for a weight that is not a finite number, for a weight below -1e-12, for
    weights summing above 1 + 1e-9, for a wrong shape, and for a non-zero weight at or beyond
    n_minutes[d]. Weights between -1e-12 and 0 are treated as 0. The array it is given is
    never changed.
    """
    costs = costs or IntradayCostModel()
    W = _checked(W, panel)
    mk = _market(panel, costs)
    W, zeroed = _effective(W, mk)
    g, cost, traded = _minutes(W, mk)
    days = panel.days

    def per_day(values: np.ndarray) -> pd.Series:
        return pd.Series(values, index=days)

    return IntradayResult(
        days=days, symbols=list(panel.symbols),
        daily_excess=per_day(_compound(g - cost)),
        daily_gross_excess=per_day(_compound(g)),
        daily_cost=per_day(cost.sum(axis=1)),
        exposure=per_day(W.sum(axis=(1, 2)) / mk.n_minutes),
        turnover=per_day(traded),
        trades=_trades(W, mk, panel),
        zeroed_weights=zeroed,
    )


def _over_runs(ufunc: np.ufunc, flat: np.ndarray, starts: np.ndarray, ends: np.ndarray) -> np.ndarray:
    """ufunc reduced over each run flat[start .. end] (both ends included; runs in increasing order)."""
    bounds = np.empty(2 * len(starts), dtype=np.intp)
    bounds[0::2], bounds[1::2] = starts, ends + 1
    if bounds[-1] >= len(flat):
        bounds = bounds[:-1]                        # the last run reaches the end of the array
    return ufunc.reduceat(flat, bounds)[0::2]


def _trades(W: np.ndarray, mk: _Market, panel: MinutePanel) -> pd.DataFrame:
    """One row per trade: a run of consecutive minutes within one day with a non-zero weight
    in one symbol. A holding whose weight changes without reaching zero is one trade.

    gross is the symbol's compounded return over the run: bought at the fill of the entry
    minute, sold at the fill of the minute after the exit minute, or at the closing price when
    the run reaches the session's last minute. ret is gross minus one entry at the entry
    minute's rate and one exit at the rate of the minute in which the holding was sold (the
    minute after the exit minute, or the last minute when it was held to the close). ret is per
    unit of weight and leaves out the cost of resizing a holding, which is in the daily series,
    so the trade table does not add up to the daily returns.
    """
    D, M, N = W.shape
    by_symbol = np.ascontiguousarray(W.transpose(0, 2, 1))        # D x N x M: one row of minutes per day and symbol
    held = by_symbol != 0
    entry = held.copy()
    entry[:, :, 1:] &= ~held[:, :, :-1]
    exit_ = held.copy()
    exit_[:, :, :-1] &= ~held[:, :, 1:]
    d, i, m0 = np.nonzero(entry)                    # both lists come out sorted by day, symbol, minute,
    _, _, m1 = np.nonzero(exit_)                    # so the k-th entry and the k-th exit are the same run
    if len(d) == 0:
        return pd.DataFrame({"day": panel.days[:0], "symbol": np.array([], dtype=object),
                             "entry_minute": np.array([], dtype=np.int64), "exit_minute": np.array([], dtype=np.int64),
                             "minutes": np.array([], dtype=np.int64), "weight": np.array([], dtype=float),
                             "gross": np.array([], dtype=float), "ret": np.array([], dtype=float)},
                            columns=TRADE_COLUMNS)
    minutes = m1 - m0 + 1
    flat = by_symbol.ravel()
    start, end = (d * N + i) * M + m0, (d * N + i) * M + m1
    low, high = _over_runs(np.minimum, flat, start, end), _over_runs(np.maximum, flat, start, end)
    weight = np.where(low == high, low, _over_runs(np.add, flat, start, end) / minutes)   # exact when it never changed

    bought = mk.fill[d, m0, i]
    to_close = m1 >= mk.last[d]
    sold = np.where(to_close, mk.close[d, i], mk.fill[d, np.minimum(m1 + 1, M - 1), i])
    gross = sold / bought - 1.0
    exit_rate = np.where(to_close, mk.side_last[d, i], mk.side[d, np.minimum(m1 + 1, M - 1), i])
    ret = gross - mk.side[d, m0, i] - exit_rate

    order = np.lexsort((i, m0, d))                  # by day, then entry minute, then symbol position
    out = pd.DataFrame({
        "day": panel.days[d[order]], "symbol": np.array(panel.symbols, dtype=object)[i[order]],
        "entry_minute": m0[order].astype(np.int64), "exit_minute": m1[order].astype(np.int64),
        "minutes": minutes[order].astype(np.int64), "weight": weight[order],
        "gross": gross[order], "ret": ret[order],
    }, columns=TRADE_COLUMNS)
    return out
