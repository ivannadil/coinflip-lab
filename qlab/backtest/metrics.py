"""Performance summaries. All returns are net of costs and in excess of cash unless
the name says otherwise."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

from ..config import TRADING_DAYS
from . import stats
from .engine import BacktestResult, CostModel, episodes


def max_drawdown(x: pd.Series) -> tuple[float, int]:
    """(largest peak-to-trough loss, longest time under water in sessions)."""
    if x.empty:
        return 0.0, 0
    eq = (1.0 + x).cumprod()
    peak = eq.cummax()
    dd = 1.0 - eq / peak
    under = (dd > 0).astype(int)
    longest = int(under.groupby((under == 0).cumsum()).sum().max()) if len(under) else 0
    return float(dd.max()), longest


def summarize(res: BacktestResult, costs: CostModel | None = None) -> dict:
    x = res.daily_excess
    n = len(x)
    if n == 0:
        return {"sessions": 0}
    years = n / TRADING_DAYS
    arr = x.to_numpy()
    sd = arr.std(ddof=1) if n > 1 else 0.0
    downside = arr[arr < 0]
    dsd = math.sqrt((downside ** 2).sum() / n) if len(downside) else 0.0
    mdd, dd_len = max_drawdown(x)
    mean_ann = float(arr.mean() * TRADING_DAYS)
    by_year = x.groupby(x.index.year).apply(lambda s: float((1.0 + s).prod() - 1.0))
    pos_years = by_year[by_year != 0]
    total_pnl = float(by_year.sum())
    q05 = float(np.percentile(arr, 5))
    tail = arr[arr <= q05]
    ep = episodes(res, costs)
    wins, losses = ep[ep["ret"] > 0]["ret"], ep[ep["ret"] <= 0]["ret"]
    seg_gross = (res.W * res.X).sum(axis=1)
    out = {
        "sessions": int(n), "years": round(years, 2),
        "first": str(res.sessions[0].date()), "last": str(res.sessions[-1].date()),
        "mean_excess_annual": mean_ann,
        "gross_mean_excess_annual": float(res.daily_gross_excess.mean() * TRADING_DAYS),
        "cost_annual": float(res.cost.sum() / years) if years > 0 else 0.0,
        "vol_annual": float(sd * math.sqrt(TRADING_DAYS)),
        "sharpe": stats.sharpe(arr),
        "sortino": float(arr.mean() / dsd * math.sqrt(TRADING_DAYS)) if dsd > 0 else 0.0,
        "t_hac": stats.hac_tstat(arr),
        "max_drawdown": mdd, "longest_underwater_sessions": dd_len,
        "calmar": float(mean_ann / mdd) if mdd > 0 else 0.0,
        "skew": float(pd.Series(arr).skew()), "kurtosis": float(pd.Series(arr).kurt() + 3.0),
        "var_95_daily": q05, "cvar_95_daily": float(tail.mean()) if len(tail) else q05,
        "exposure": float(res.exposure.mean()),
        "turnover_annual": float(res.turnover.sum() / years) if years > 0 else 0.0,
        "share_positive_years": float((pos_years > 0).mean()) if len(pos_years) else float("nan"),
        "n_years_active": int(len(pos_years)),
        "top_year_share_of_pnl": float(by_year.max() / total_pnl) if total_pnl > 0 else float("nan"),
        "by_year": {int(k): round(float(v), 5) for k, v in by_year.items()},
        # per-segment view: how the average invested night and day did
        "bps_per_night_held": _bps_when_held(seg_gross[0::2], res.W[0::2]),
        "bps_per_day_held": _bps_when_held(seg_gross[1::2], res.W[1::2]),
        # trades
        "trades": int(len(ep)),
        "win_rate": float((ep["ret"] > 0).mean()) if len(ep) else float("nan"),
        "avg_win": float(wins.mean()) if len(wins) else 0.0,
        "avg_loss": float(losses.mean()) if len(losses) else 0.0,
        "expectancy_per_trade": float(ep["ret"].mean()) if len(ep) else float("nan"),
        "median_trade": float(ep["ret"].median()) if len(ep) else float("nan"),
        "profit_factor": float(wins.sum() / -losses.sum()) if len(losses) and losses.sum() < 0 else float("nan"),
        "max_consecutive_losses": _max_run(ep["ret"].to_numpy() <= 0) if len(ep) else 0,
        "avg_segments_held": float(ep["segments"].mean()) if len(ep) else 0.0,
    }
    return out


def _bps_when_held(seg_ret: np.ndarray, w: np.ndarray) -> float:
    held = w.sum(axis=1) > 0
    if not held.any():
        return float("nan")
    return float((seg_ret[held] / w.sum(axis=1)[held]).mean() * 1e4)


def _max_run(flags: np.ndarray) -> int:
    best = cur = 0
    for f in flags:
        cur = cur + 1 if f else 0
        best = max(best, cur)
    return int(best)
