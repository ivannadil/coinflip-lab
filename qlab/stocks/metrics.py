"""Summary numbers for a stock result (section 8 of research/CONVENTIONS-STOCKS.md). All returns are net of costs
and in excess of cash unless the name says otherwise.

Definitions are those of qlab/intraday/metrics.py (and so of qlab/backtest/metrics.py) wherever the name is the
same, computed on the daily returns over every session of the result, days with nothing held included (annual mean =
daily mean x 252; Newey-West t-statistic with floor(4 x (n/100)^(2/9)) lags). `years` is rounded to 2 places and the
`by_year` values to 5. New here: avg_segments_held and avg_nights_held (instead of avg_minutes_held),
distinct_keys_traded, share_of_pnl_top5_keys (the five keys with the largest net result, as a share of the net result
of all keys; NaN when that is not positive), and, reported but never deciding, beta_spy, alpha_annual and alpha_t:
ordinary least squares of the daily net excess return on SPY's daily excess return (1 + night - rf_night) x
(1 + day) - 1 over the days both exist, with a Newey-West t-statistic for the alpha (same lag rule).
"""
from __future__ import annotations

import math

import numpy as np

from ..backtest import stats
from ..backtest.metrics import max_drawdown
from ..config import TRADING_DAYS
from .engine import StockResult


def newey_west_lags(n: int) -> int:
    return int(math.floor(4 * (n / 100.0) ** (2.0 / 9.0)))


def alpha_beta(y: np.ndarray, x: np.ndarray) -> tuple[float, float, float]:
    """(alpha per day, beta, Newey-West t-statistic of alpha) of y = alpha + beta x + u over the days both exist."""
    y, x = np.asarray(y, dtype=float), np.asarray(x, dtype=float)
    ok = np.isfinite(y) & np.isfinite(x)
    y, x = y[ok], x[ok]
    n = len(y)
    if n < 10 or float(np.var(x)) == 0.0:
        return float("nan"), float("nan"), float("nan")
    X = np.column_stack([np.ones(n), x])
    xtx_inv = np.linalg.inv(X.T @ X)
    coef = xtx_inv @ (X.T @ y)
    u = y - X @ coef
    Xu = X * u[:, None]
    S = Xu.T @ Xu
    for lag in range(1, newey_west_lags(n) + 1):
        w = 1.0 - lag / (newey_west_lags(n) + 1.0)
        G = Xu[lag:].T @ Xu[:-lag]
        S += w * (G + G.T)
    cov = xtx_inv @ S @ xtx_inv
    se = math.sqrt(cov[0, 0]) if cov[0, 0] > 0 else float("nan")
    return float(coef[0]), float(coef[1]), float(coef[0] / se) if se and np.isfinite(se) else float("nan")


def summarize(res: StockResult) -> dict:
    x = res.daily_excess
    n = len(x)
    if n == 0:
        return {"sessions": 0}
    arr = x.to_numpy(dtype=float)
    sd = float(arr.std(ddof=1)) if n > 1 else 0.0
    mdd, dd_len = max_drawdown(x)
    by_year = x.groupby(x.index.year).apply(lambda s: float((1.0 + s).prod() - 1.0))
    active = by_year[by_year != 0]
    total_pnl = float(by_year.sum())
    trades = res.trades
    ret = trades["ret"]
    wins, losses = ret[ret > 0], ret[ret <= 0]
    pnl = res.pnl_by_key if res.pnl_by_key is not None else None
    if pnl is not None and len(pnl):
        total_key = float(pnl.sum())
        top5 = float(pnl.sort_values(ascending=False).head(5).sum())
        share_top5 = top5 / total_key if total_key > 0 else float("nan")
    else:
        share_top5 = float("nan")
    if res.spy_excess is not None:
        alpha, beta, alpha_t = alpha_beta(arr, res.spy_excess.to_numpy(dtype=float))
    else:
        alpha, beta, alpha_t = float("nan"), float("nan"), float("nan")
    return {
        "sessions": int(n), "years": round(n / TRADING_DAYS, 2),
        "first": str(res.days[0].date()), "last": str(res.days[-1].date()),
        "mean_excess_annual": float(arr.mean() * TRADING_DAYS),
        "gross_mean_excess_annual": float(res.daily_gross_excess.mean() * TRADING_DAYS),
        "cost_annual": float(res.daily_cost.mean() * TRADING_DAYS),
        "vol_annual": sd * math.sqrt(TRADING_DAYS),
        "sharpe": stats.sharpe(arr) if n > 1 else 0.0,
        "t_hac": stats.hac_tstat(arr),
        "max_drawdown": mdd, "longest_underwater_sessions": dd_len,
        "by_year": {int(year): round(float(value), 5) for year, value in by_year.items()},
        "share_positive_years": float((active > 0).mean()) if len(active) else float("nan"),
        "n_years_active": int(len(active)),
        "top_year_share_of_pnl": float(by_year.max() / total_pnl) if total_pnl > 0 else float("nan"),
        "exposure": float(res.exposure.mean()),
        "turnover_annual": float(res.turnover.sum() / (n / TRADING_DAYS)),
        "trades": int(len(trades)),
        "trades_per_day": len(trades) / n,
        "win_rate": float((ret > 0).mean()) if len(trades) else float("nan"),
        "avg_win": float(wins.mean()) if len(wins) else 0.0,
        "avg_loss": float(losses.mean()) if len(losses) else 0.0,
        "expectancy_per_trade": float(ret.mean()) if len(trades) else float("nan"),
        "median_trade": float(ret.median()) if len(trades) else float("nan"),
        "avg_segments_held": float(trades["segments"].mean()) if len(trades) else 0.0,
        "avg_nights_held": float(trades["nights"].mean()) if len(trades) else 0.0,
        "distinct_keys_traded": int(trades["key"].nunique()) if len(trades) else 0,
        "share_of_pnl_top5_keys": share_top5,
        "beta_spy": beta, "alpha_annual": alpha * TRADING_DAYS if np.isfinite(alpha) else float("nan"),
        "alpha_t": alpha_t,
    }
