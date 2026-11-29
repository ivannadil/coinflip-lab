"""Clean-room recomputation of league 1's finalist L08 (round 1 and round 2), in plain pandas.

Written from the draft (research/drafts/league-1/L08-gap-up-follow.md) and sections 4 to 6 of
research/CONVENTIONS-INTRADAY.md only: it does not import the intraday engine, the panel builder,
the rule classes or the cost model. Inputs are the raw minute files, the daily file (open, close,
dividend) and the measured half-spread table. Paper trading only.

Run: .venv/bin/python research/audits/league1_L08_cleanroom.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from qlab import cal                      # noqa: E402  the NYSE session calendar
from qlab.data import minute, store       # noqa: E402  file readers only

SYMBOL, GAP_MULT, LOOKBACK, AT_LEAST = "SPY", 1.0, 60, 50
EXTRA_BPS, FLOOR_BPS, OPEN_MINUTES = 0.35, 0.15, 15
SPREADS = json.loads((ROOT / "data/reference/half_spread_bps.json").read_text())["symbols"][SYMBOL]


def half_spread(year: int, minute_index: int) -> float:
    """Measured half-spread in bp: the 09:31 figure for minutes 0 to 14, the all-day figure after."""
    table = SPREADS["half_spread_bps_at_open" if minute_index < OPEN_MINUTES else "half_spread_bps"]
    years = sorted(int(y) for y in table)
    nearest = min(years, key=lambda y: (abs(y - year), y))
    return float(table[str(nearest)])


def side_cost(year: int, minute_index: int) -> float:
    return (max(FLOOR_BPS, half_spread(year, minute_index)) + EXTRA_BPS) / 1e4


def overnight_returns() -> pd.Series:
    """Total-return night return: (open + dividend paid that morning) / previous close - 1."""
    d = store.load(SYMBOL)
    return (d["open"] + d["dividend"].fillna(0.0)) / d["close"].shift(1) - 1.0


def session_bars(day: pd.Timestamp, bars: pd.DataFrame) -> pd.DataFrame:
    """The day's regular-session bars keyed by minute index 0 (09:30) to 389."""
    b = bars.loc[str(day.date())]
    t = b.index
    m = (t.hour - 9) * 60 + t.minute - 30
    b = b.assign(m=m)
    return b[(b["m"] >= 0) & (b["m"] < 390)].set_index("m").sort_index()


def run(history_from: str, scored_from: str, last: str) -> dict:
    days = cal.sessions(history_from, last)
    night = overnight_returns()
    all_sessions = cal.sessions("2015-01-01", last)            # the 60 sessions before need not be in the panel
    bars = minute.load(SYMBOL, history_from, last)
    net, gross, trades = [], [], []
    for day in days:
        if day < pd.Timestamp(scored_from):
            continue
        pos = all_sessions.get_loc(day)
        before = night.reindex(all_sessions[max(0, pos - LOOKBACK):pos])
        # the panel only knows sessions from its first day: earlier ones count as unknown
        before = before[before.index >= pd.Timestamp(history_from)]
        known = before.dropna()
        g = night.get(day, np.nan)
        day_net = day_gross = 0.0
        full = not cal.is_early_close(day)
        b = session_bars(day, bars)
        if full and len(known) >= AT_LEAST and np.isfinite(g) and 0 in b.index:
            sigma = float(known.std(ddof=0))
            if g >= GAP_MULT * sigma:
                last_m = 389
                price = b["c"].reindex(range(390)).ffill()        # P[m]: last traded price at the end of minute m
                first = b["o"].reindex(range(390))                # first price of a minute with a trade
                fill = first.fillna(price.shift(1))               # F[m]: its first price, else the last traded price
                c0 = float(b.loc[0, "o"]) / (1.0 + g)
                exit_m = None
                for m in range(2, last_m + 1):
                    if price[m - 1] <= c0:
                        exit_m = m
                        break
                held = range(1, (exit_m if exit_m is not None else last_m + 1))
                growth_net = growth_gross = 1.0
                for m in held:
                    if m < last_m:
                        r = fill[m + 1] / fill[m] - 1.0
                    else:
                        r = price[last_m] / fill[m] - 1.0      # the closing sale at the last traded price
                    c = side_cost(day.year, 1) if m == 1 else 0.0
                    if exit_m is None and m == last_m:
                        c += side_cost(day.year, last_m)         # charged at the last minute's rate
                    growth_net *= 1.0 + r - c
                    growth_gross *= 1.0 + r
                if exit_m is not None:
                    growth_net *= 1.0 - side_cost(day.year, exit_m)   # sold at the start of exit_m, nothing held then
                day_net, day_gross = growth_net - 1.0, growth_gross - 1.0
                trades.append({"day": str(day.date()), "gap": g, "sigma": sigma, "exit_minute": exit_m,
                               "net": day_net})
        net.append(day_net)
        gross.append(day_gross)
    net, gross = np.array(net), np.array(gross)
    return {"sessions": int(len(net)), "trades": len(trades), "mean_net_annual": float(net.mean() * 252),
            "mean_gross_annual": float(gross.mean() * 252),
            "sharpe": float(net.mean() / net.std(ddof=1) * np.sqrt(252)),
            "win_rate": float(np.mean([t["net"] > 0 for t in trades])),
            "stopped": int(sum(t["exit_minute"] is not None for t in trades)), "first_trades": trades[:3]}


if __name__ == "__main__":
    out = {"round1": run("2016-01-04", "2016-04-01", "2019-12-31"),
           "round2": run("2019-07-12", "2020-01-01", "2021-12-31")}
    reports = ROOT / "research/reports/league-1"
    for k, name in (("round1", "round1.json"), ("round2", "round2.json")):
        e = json.loads((reports / name).read_text())["rows"]["L08"]
        out[k]["engine"] = {"trades": e["trades"], "mean_net_annual": e["mean_excess_annual"],
                            "mean_gross_annual": e["gross_mean_excess_annual"], "sharpe": e["sharpe"],
                            "win_rate": e["win_rate"]}
    (ROOT / "research/audits/league1_L08_cleanroom.json").write_text(json.dumps(out, indent=1, default=str))
    for k in ("round1", "round2"):
        r = out[k]
        print(f"{k}: clean room {r['trades']} trades, net {r['mean_net_annual']:+.4%}, gross {r['mean_gross_annual']:+.4%}, "
              f"Sharpe {r['sharpe']:.3f}, win rate {r['win_rate']:.3f}; engine {r['engine']}")
