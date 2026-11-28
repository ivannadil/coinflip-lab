"""Data-quality checks. A series that fails a hard check is not used for research.

Checks are deliberately simple and loud: missing sessions against the exchange
calendar, impossible bars, unexplained jumps, stale last bar, and (where a second
source exists) disagreement between sources.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from .. import cal, config
from . import store


def check_daily(name: str, df: pd.DataFrame, jump: float = 0.25) -> dict:
    issues: list[str] = []
    hard: list[str] = []
    sess = cal.sessions(df.index[0], df.index[-1])
    missing = sess.difference(df.index)
    extra = df.index.difference(sess)
    if len(missing):
        (hard if len(missing) > 5 else issues).append(
            f"{len(missing)} missing sessions (first {missing[0].date()})")
    if len(extra):
        issues.append(f"{len(extra)} rows on non-session days (first {extra[0].date()})")
    if df.index.duplicated().any():
        hard.append("duplicate dates")
    if not df.index.is_monotonic_increasing:
        hard.append("dates out of order")

    px = df[["open", "high", "low", "close"]]
    if (px <= 0).any().any():
        hard.append(f"{int((px <= 0).any(axis=1).sum())} bars with non-positive prices")
    bad_hl = df["high"] < df["low"] - 1e-9
    if bad_hl.any():
        hard.append(f"{int(bad_hl.sum())} bars with high < low")
    tol = 1e-6 + 0.0005 * df["close"]
    outside = (df["open"] > df["high"] + tol) | (df["open"] < df["low"] - tol) | \
              (df["close"] > df["high"] + tol) | (df["close"] < df["low"] - tol)
    if outside.any():
        issues.append(f"{int(outside.sum())} bars with open/close outside high-low")

    ret = df["adj_close"].pct_change()
    big = ret.abs() > jump
    if big.any():
        issues.append(f"{int(big.sum())} daily moves over {jump:.0%} (first {ret[big].index[0].date()})")
    flat = (df["high"] == df["low"]) & (df["volume"] > 0)
    if flat.sum() > 5:
        issues.append(f"{int(flat.sum())} bars with high == low")
    zero_vol = (df["volume"] == 0) & ~name.startswith("^")
    if zero_vol.sum() > 0 and not name.startswith("^"):
        issues.append(f"{int(zero_vol.sum())} zero-volume bars")
    factor = df["adj_close"] / df["close"]
    if (factor <= 0).any() or factor.isna().any():
        hard.append("bad adjustment factor")
    elif (factor.pct_change().dropna() < -1e-3).sum() > 0:
        issues.append(f"adjustment factor falls by more than 0.1% on {int((factor.pct_change().dropna() < -1e-3).sum())} days (unusual)")
    if (df["dividend"] < 0).any():
        hard.append("negative dividend")

    return {
        "name": name, "rows": int(len(df)), "first": str(df.index[0].date()), "last": str(df.index[-1].date()),
        "hard_failures": hard, "warnings": issues, "ok": not hard,
    }


def check_index(name: str, df: pd.DataFrame, low_gap: float = 0.25, high_gap: float = 0.50) -> dict:
    """Checks for an index with open, high, low and close only (VIX from Cboe).

    Cboe's own file has rows dated on some exchange holidays (35 of 9,325 on 2026-11-27, Thanksgiving
    2026-11-26 among them) and a few extreme intraday prints (2026-11-23: low 15.39 against an open of
    31.38 and a close of 26.62). Research uses only the close, lined up with exchange sessions
    (`panel.build_panel`), so these are reported, not used. The series is optional, so only bars that
    cannot be real fail it.
    """
    issues: list[str] = []
    hard: list[str] = []
    sess = cal.sessions(df.index[0], df.index[-1])
    extra = df.index.difference(sess)
    missing = sess.difference(df.index)
    if len(extra):
        issues.append(f"{len(extra)} rows on days the exchange was closed (latest {extra[-1].date()}); "
                      "research panels drop them")
    if len(missing):
        issues.append(f"{len(missing)} missing sessions (first {missing[0].date()})")
    if df.index.duplicated().any():
        hard.append("duplicate dates")
    if not df.index.is_monotonic_increasing:
        hard.append("dates out of order")
    px = df[["open", "high", "low", "close"]]
    if (px <= 0).any().any():
        hard.append(f"{int((px <= 0).any(axis=1).sum())} bars with non-positive prices")
    if (df["high"] < df["low"] - 1e-9).any():
        hard.append(f"{int((df['high'] < df['low'] - 1e-9).sum())} bars with high < low")
    body_lo, body_hi = df[["open", "close"]].min(axis=1), df[["open", "close"]].max(axis=1)
    odd = (df["low"] < (1.0 - low_gap) * body_lo) | (df["high"] > (1.0 + high_gap) * body_hi)
    if odd.any():
        latest = ", ".join(str(d.date()) for d in df.index[odd][-3:])
        issues.append(f"{int(odd.sum())} bars with a high or low far outside the open and close "
                      f"(latest {latest}); only the close is used")
    return {
        "name": name, "rows": int(len(df)), "first": str(df.index[0].date()), "last": str(df.index[-1].date()),
        "hard_failures": hard, "warnings": issues, "ok": not hard,
    }


def stale(name: str, df: pd.DataFrame, asof=None, max_lag_sessions: int = 1) -> bool:
    """True when the last bar is older than it should be on the given date."""
    asof = pd.Timestamp(asof or pd.Timestamp.today()).normalize()
    expected = cal.sessions(asof - pd.Timedelta(days=15), asof)
    if not len(expected):
        return False
    lag = int((expected > df.index[-1]).sum())
    return lag > max_lag_sessions


def cross_check(a: pd.Series, b: pd.Series, tol: float = 0.005) -> dict:
    """Compare two sources for the same series: share of days differing by more than tol."""
    both = pd.concat([a, b], axis=1, join="inner").dropna()
    if both.empty:
        return {"overlap": 0, "bad_share": float("nan")}
    rel = (both.iloc[:, 0] / both.iloc[:, 1] - 1.0).abs()
    return {"overlap": int(len(both)), "bad_share": float((rel > tol).mean()), "max_rel_diff": float(rel.max())}


def run_all(write: bool = True) -> dict:
    out = {}
    for name in store.manifest():
        df = store.load(name)
        if {"open", "adj_close"}.issubset(df.columns) and not name.startswith("^"):
            out[name] = check_daily(name, df)
        elif {"open", "high", "low", "close"}.issubset(df.columns) and "adj_close" not in df.columns:
            out[name] = check_index(name, df)
        else:
            out[name] = {"name": name, "rows": int(len(df)), "first": str(df.index[0].date()),
                         "last": str(df.index[-1].date()), "hard_failures": [], "warnings": [], "ok": True}
    # second-source check for the risk-free proxy when FRED was reachable
    try:
        irx = store.load("^IRX")["close"]
        dtb3 = store.load("DTB3")["close"]
        out["^IRX_vs_DTB3"] = cross_check(irx, dtb3, tol=0.05) | {"name": "^IRX vs FRED DTB3", "ok": True,
                                                                    "hard_failures": [], "warnings": []}
    except Exception:  # noqa: BLE001
        pass
    if write:
        config.ensure_dirs()
        (config.REFERENCE / "quality_report.json").write_text(json.dumps(out, indent=1))
    return out


def second_source(symbols: tuple[str, ...] = ("SPY", "IEF", "TLT"), years: int = 10, tol: float = 0.001) -> dict:
    """Compare Yahoo's raw open and close with nasdaq.com for the last `years` years.

    Reports, per symbol, how many days the two sources overlap and the share of days
    on which they disagree by more than `tol` (0.1%). Only raw prices can be compared:
    nasdaq.com does not publish dividend-adjusted prices, so Yahoo's dividend
    adjustment remains unverified by a second source.
    """
    from . import sources

    end = pd.Timestamp.today().normalize()
    start = end - pd.DateOffset(years=years) + pd.Timedelta(days=5)
    out = {}
    for sym in symbols:
        try:
            other = sources.nasdaq_daily(sym, str(start.date()), str(end.date()))
        except sources.DataError as exc:
            out[sym] = {"ok": None, "error": str(exc)[:160]}
            continue
        mine = store.load(sym)
        res = {"source": "nasdaq.com quote API"}
        for col in ("open", "close"):
            res[col] = cross_check(mine[col], other[col], tol=tol)
        res["ok"] = max(res["open"]["bad_share"], res["close"]["bad_share"]) <= 0.01
        res["first"], res["last"] = str(other.index[0].date()), str(other.index[-1].date())
        out[sym] = res
    config.ensure_dirs()
    path = config.REFERENCE / "second_source_check.json"
    path.write_text(json.dumps({"run_at": pd.Timestamp.now(tz="UTC").isoformat(timespec="seconds"), "tolerance": tol,
                                "results": out}, indent=1))
    return out
