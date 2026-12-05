"""Made-up stock panels for the stock-gate tests (stock runner, stock noise test). Paper research only: the prices are
invented, so nothing computed from them is evidence about markets.

full_span_panel() covers real exchange sessions (2016-01-04 to 2021-12-31 by default, the whole pre-lockbox stock
stretch) with random daily returns, bars that walk from the official open to the close, a universe that changes from
month to month, and SPY among the funds (the stock metrics' alpha and beta read it).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from qlab import cal
from qlab.stocks.panel import FundRef, StockPanel

B = 13


def _bars(O: np.ndarray, C: np.ndarray, n_bars: np.ndarray):
    """o, h, l, c (D x B x K): bar b of day d walks from O toward C in equal steps; bars beyond n_bars are blank."""
    D, K = O.shape
    o = np.full((D, B, K), np.nan)
    c = np.full((D, B, K), np.nan)
    for nb in np.unique(n_bars):
        rows = np.flatnonzero(n_bars == nb)
        frac = np.arange(1, nb + 1) / nb
        path = O[rows, None, :] + (C[rows] - O[rows])[:, None, :] * frac[None, :, None]
        c[rows, :nb] = path
        o[rows, 0] = O[rows]
        o[rows, 1:nb] = path[:, :-1]
    return o, np.fmax(o, c), np.fmin(o, c), c


def _prices(night: np.ndarray, day: np.ndarray, start: float = 100.0):
    D, K = night.shape
    O = np.empty((D, K))
    C = np.empty((D, K))
    level = np.full(K, start)
    for d in range(D):
        O[d] = level * (1.0 + (night[d] if d else 0.0))
        C[d] = O[d] * (1.0 + day[d])
        level = C[d]
    return O, C


def full_span_panel(n_keys: int = 10, seed: int = 0, start: str = "2016-01-04", end: str = "2021-12-31",
                    drift: float = 0.0002, months_out: float = 0.1, spy: bool = True) -> StockPanel:
    rng = np.random.default_rng(seed)
    days = cal.sessions(start, end)
    D, K = len(days), int(n_keys)
    n_bars = np.array([7 if cal.is_early_close(x) else 13 for x in days], dtype=np.int64)
    keys = [f"S{k:02d}" for k in rng.permutation(K)]                     # column order is not the name order
    market_n, market_d = rng.normal(drift / 2, 0.004, D), rng.normal(drift / 2, 0.007, D)
    beta = rng.uniform(0.5, 1.5, K)
    night = beta[None, :] * market_n[:, None] + rng.normal(0, 0.006, (D, K))
    day = beta[None, :] * market_d[:, None] + rng.normal(0, 0.010, (D, K))
    O, C = _prices(night, day)
    o, h, l, c = _bars(O, C, n_bars)
    v = np.where(np.isfinite(c), 1000.0, 0.0)
    months = days.to_period("M")
    U = np.ones((D, K))
    for month in months.unique():                                       # some keys leave the universe for a month
        rows = np.flatnonzero(months == month)
        U[np.ix_(rows, np.flatnonzero(rng.random(K) < months_out))] = 0.0
    rank = np.where(U == 1, np.arange(1, K + 1)[None, :].astype(float), np.nan)
    ref = {}
    if spy:
        fO, fC = _prices(market_n[:, None], market_d[:, None])
        fo, fh, fl, fc = _bars(fO, fC, n_bars)
        with np.errstate(all="ignore"):
            f_night = np.r_[np.nan, fO[1:, 0] / fC[:-1, 0] - 1.0]
        ref["SPY"] = FundRef(fo[:, :, 0], fh[:, :, 0], fl[:, :, 0], fc[:, :, 0],
                             np.where(np.isfinite(fc[:, :, 0]), 1000.0, 0.0), np.full((D, B), np.nan),
                             fO[:, 0], fC[:, 0], f_night, fC[:, 0] / fO[:, 0] - 1.0)
    panel = StockPanel(days, keys, o, h, l, c, v, O, C, n_bars, bar_minutes=30, U=U, rank=rank, ref=ref,
                       aux={"rf": np.full(D, 0.01)})
    panel.meta = {"conventions": "synthetic", "start": str(days[0].date()), "end": str(days[-1].date())}
    return panel


def with_news(panel: StockPanel, seed: int = 1, rate: float = 0.02) -> StockPanel:
    """Random SEC flags on the panel (qlab.stocks.news.FLAGS), as news.attach would put real ones."""
    from qlab.stocks import news
    rng = np.random.default_rng(seed)
    D, K = panel.U.shape
    for name in news.FLAGS:
        panel.known[name] = (rng.random((D, K)) < rate).astype(float)
    return panel


def days_index(panel: StockPanel, day) -> int:
    return int(pd.DatetimeIndex(panel.days).get_loc(pd.Timestamp(day)))
