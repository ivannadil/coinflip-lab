"""Market regimes (research/memory/README.md): one label per session from SPY's own closes, so any result can be
split by the kind of market it happened in. The guide the owner sent (2026-11-30) asks the memory to keep "the
market regime during testing"; these are the lab's fixed definitions of the four it names.

The rules were written on 2026-11-30, before any result was split by them, and are never tuned:

  high_vol       SPY's 21-session volatility, a year, is above 25% (about where the VIX's stress readings start)
  trending_up    otherwise, SPY's 50-session average is above its 200-session average and the close is above the 50
  trending_down  otherwise, the 50 is below the 200 and the close is below the 50
  choppy         everything else

The label of session T uses closes up to T only. It describes the market a result came from; it is never a signal,
and a rule that trades only in some regimes is a new card on fresh data (never a rescue of a rejected one).
Sessions before the 200-session average exists are "unlabelled".

A first draft measured volatility against its own last 252 sessions; its test showed that labels about a fifth of
any calm stretch "high volatility" by construction, so the fixed level replaced it before any result was split.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

from ..backtest import stats

LABELS = ("trending_up", "trending_down", "choppy", "high_vol")
VOL_WINDOW, VOL_HIGH = 21, 0.25
FAST, SLOW = 50, 200
VERSION = "regimes 1.0 (2026-11-30)"


def label_sessions(close: pd.Series) -> pd.Series:
    """SPY's closes (adjusted, one per session) -> one label per session."""
    c = close.astype(float).sort_index()
    r = c.pct_change()
    vol = r.rolling(VOL_WINDOW).std() * math.sqrt(252)
    fast, slow = c.rolling(FAST).mean(), c.rolling(SLOW).mean()
    out = pd.Series("choppy", index=c.index, dtype=object)
    up = (fast > slow) & (c > fast)
    down = (fast < slow) & (c < fast)
    out[up] = "trending_up"
    out[down] = "trending_down"
    out[vol > VOL_HIGH] = "high_vol"
    known = vol.notna() & slow.notna()
    out[~known] = "unlabelled"
    return out


def spy_labels(end: str | None = None) -> pd.Series:
    """Labels from the lab's own SPY history (the same cached data every backtest uses)."""
    from ..data.panel import build_panel
    p = build_panel(["SPY"])
    close = p.fields["c"]["SPY"]
    if end:
        close = close[close.index <= pd.Timestamp(end)]
    return label_sessions(close.dropna())


def spy_excess(end: str | None = None) -> pd.Series:
    """SPY's close-to-close return over cash, with cash accrued as the engine does (the previous close's rate over the
    calendar days since, on a 360-day year)."""
    from .. import cal
    from ..data.panel import build_panel
    p = build_panel(["SPY"])
    r = p.r_cc()["SPY"].astype(float)
    sess = r.index
    rf = p.aux.get("RF", pd.Series(0.0, index=sess)).reindex(sess).ffill().fillna(0.0).to_numpy()
    cash = np.r_[0.0, rf[:-1]] * cal.calendar_days_since_previous(sess) / 360.0
    out = (r - cash).dropna()
    return out[out.index <= pd.Timestamp(end)] if end else out


def market_beta(returns: pd.Series, market: pd.Series) -> float | None:
    """The slope of the returns on the market's over every session both have (ordinary least squares)."""
    both = pd.concat([returns.astype(float), market.astype(float)], axis=1, join="inner").dropna()
    if len(both) < 60 or both.iloc[:, 1].var() == 0:
        return None
    return float(np.cov(both.iloc[:, 0], both.iloc[:, 1])[0, 1] / both.iloc[:, 1].var())


def breakdown(returns: pd.Series, labels: pd.Series, market: pd.Series | None = None,
              beta: float | None = None) -> list[dict]:
    """A daily return series split by regime: sessions, share, mean a day, a year, HAC t and the share of up days
    among the days it was in the market (a zero return counts as out of the market). With the market's returns and
    the rule's beta, also what is left after the market's own move (returns - beta x market), a year, and its t: a
    rule that moves 1.3 times the market makes money in rising markets whatever its edge."""
    x = returns.astype(float).dropna()
    lab = labels.reindex(x.index).fillna("unlabelled")
    left = None
    if market is not None and beta is not None:
        left = x - beta * market.reindex(x.index).fillna(0.0)
    rows = []
    n = len(x)
    for name in LABELS + ("unlabelled",):
        part = x[lab == name].to_numpy()
        if not len(part):
            continue
        active = part[part != 0]
        t = stats.hac_tstat(part) if len(part) >= 20 else float("nan")
        rows.append({
            "regime": name, "sessions": int(len(part)), "share": len(part) / n if n else 0.0,
            "mean_daily_bps": float(part.mean() * 1e4), "annual": float(part.mean() * 252),
            "t_hac": None if (isinstance(t, float) and math.isnan(t)) else float(t),
            "up_days": float((active > 0).mean()) if len(active) else None,
            "total": float(np.prod(1.0 + part) - 1.0),
        })
        if left is not None:
            lp = left[lab == name].to_numpy()
            lt = stats.hac_tstat(lp) if len(lp) >= 20 else float("nan")
            rows[-1].update({"after_market_annual": float(lp.mean() * 252),
                             "after_market_t": None if (isinstance(lt, float) and math.isnan(lt)) else float(lt)})
    return rows


def format_rows(rows: list[dict]) -> list[str]:
    adj = any("after_market_annual" in r for r in rows)
    head = f"  {'regime':14s} {'sessions':>8s} {'share':>6s} {'a day':>9s} {'a year':>8s} {'t':>6s} {'up days':>8s}"
    out = [head + (f" {'after the market':>17s} {'t':>6s}" if adj else "")]
    for r in rows:
        t = "" if r["t_hac"] is None else f"{r['t_hac']:+.2f}"
        up = "" if r["up_days"] is None else f"{r['up_days']:.0%}"
        line = (f"  {r['regime']:14s} {r['sessions']:8d} {r['share']:6.0%} {r['mean_daily_bps']:+7.1f}bp "
                f"{r['annual']:+8.1%} {t:>6s} {up:>8s}")
        if adj:
            at = "" if r.get("after_market_t") is None else f"{r['after_market_t']:+.2f}"
            line += f" {r.get('after_market_annual', float('nan')):+16.1%} {at:>6s}"
        out.append(line)
    return out
