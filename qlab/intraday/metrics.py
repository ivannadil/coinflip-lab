"""Summary numbers for an intraday result. All returns are net of costs unless the name says
otherwise. A rule that is flat overnight earns the same interest on its cash whatever it does
during the day, so its daily net return is also its excess return over cash.

Definitions are those of qlab/backtest/metrics.py wherever the name is the same, computed on
the daily returns over every session, including the days with no trade (annual mean = daily
mean x 252; Newey-West t-statistic). As there, `years` is rounded to 2 places and the
`by_year` values to 5; nothing else is rounded.
"""
from __future__ import annotations

import math

from ..backtest import stats
from ..backtest.metrics import max_drawdown
from ..config import TRADING_DAYS
from .engine import IntradayResult


def summarize(res: IntradayResult) -> dict:
    x = res.daily_excess
    n = len(x)
    if n == 0:
        return {"sessions": 0}
    arr = x.to_numpy(dtype=float)
    sd = float(arr.std(ddof=1)) if n > 1 else 0.0
    mdd, dd_len = max_drawdown(x)
    by_year = x.groupby(x.index.year).apply(lambda s: float((1.0 + s).prod() - 1.0))
    active = by_year[by_year != 0]                  # years in which the rule did anything
    total_pnl = float(by_year.sum())
    trades = res.trades
    ret = trades["ret"]
    wins, losses = ret[ret > 0], ret[ret <= 0]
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
        # trades
        "trades": int(len(trades)),
        "trades_per_day": len(trades) / n,
        "win_rate": float((ret > 0).mean()) if len(trades) else float("nan"),
        "avg_win": float(wins.mean()) if len(wins) else 0.0,
        "avg_loss": float(losses.mean()) if len(losses) else 0.0,
        "expectancy_per_trade": float(ret.mean()) if len(trades) else float("nan"),
        "median_trade": float(ret.median()) if len(trades) else float("nan"),
        "avg_minutes_held": float(trades["minutes"].mean()) if len(trades) else 0.0,
    }
