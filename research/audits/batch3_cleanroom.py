"""Clean-room recomputation of three batch-3 cards in plain pandas (2026-11-29): H023 (FOMC-cycle even
weeks, the near miss), H025 and H028 (the owner's "day of" and "day before").

Written from the cards and research/CONVENTIONS.md only. It does not import the strategy classes, the
backtest engine or the runner. Inputs: the daily SPY and ^IRX files, the FOMC and release calendars.
Paper trading only. Run: .venv/bin/python research/audits/batch3_cleanroom.py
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
from qlab.data import store               # noqa: E402  file readers only

FIRST, LAST, SIDE = "1993-01-29", "2021-12-31", 1.5e-4


def segments():
    """Night and day excess returns of SPY over cash, by session (the conventions' definitions)."""
    sess = cal.sessions(FIRST, LAST)
    d = store.load("SPY").reindex(sess)
    factor = d["adj_close"] / d["close"]
    o, c = d["open"] * factor, d["adj_close"]
    night, day = o / c.shift(1) - 1.0, c / o - 1.0
    rf = (store.load("^IRX")["close"].reindex(sess).ffill() / 100.0).clip(lower=0.0).fillna(0.0)
    gap = pd.Series(sess, index=sess).diff().dt.days.fillna(0).to_numpy()
    rf_night = np.r_[0.0, rf.to_numpy()[:-1]] * gap / 360.0
    return sess, (night.fillna(0.0) - rf_night).to_numpy(), day.fillna(0.0).to_numpy(), night.isna().to_numpy()


def score(sess, xn, xd, hold_n, hold_d, bad_night):
    hold_n = hold_n & ~bad_night                       # a segment with no price is not held
    w = np.empty(2 * len(sess)); w[0::2], w[1::2] = hold_n, hold_d
    x = np.empty(2 * len(sess)); x[0::2], x[1::2] = xn, xd
    cost = np.abs(np.diff(w, prepend=0.0)) * SIDE
    seg = w * x - cost
    daily = (1 + seg[0::2]) * (1 + seg[1::2]) - 1
    trades = int(((w > 0) & ~np.r_[False, w[:-1] > 0]).sum())
    return {"mean_excess_annual": float(daily.mean() * 252), "trades": trades,
            "sessions_held": int((hold_n | hold_d).sum()),
            "sharpe": float(daily.mean() / daily.std(ddof=1) * np.sqrt(252))}


def fomc_cycle(sess):
    f = pd.read_csv(ROOT / "data/reference/fomc_dates.csv", parse_dates=["date"])
    days = sorted(set(pd.DatetimeIndex(f.loc[f["scheduled"] == 1, "date"])) & set(sess))
    pos = np.array([sess.get_loc(x) for x in days])
    i = np.arange(len(sess))
    last = np.searchsorted(pos, i, side="right") - 1           # the latest meeting at or before i
    nxt = np.searchsorted(pos, i, side="right")                # the next meeting after i
    k = np.where(last >= 0, i - pos[np.clip(last, 0, None)], -1)
    j = np.where(nxt < len(pos), pos[np.clip(nxt, None, len(pos) - 1)] - i, -1)
    held = (j == 1) | ((k >= 0) & ((k <= 3) | ((k >= 9) & (k <= 13)) | ((k >= 19) & (k <= 23)) | ((k >= 29) & (k <= 33))))
    return held


def release_sessions(sess):
    m = pd.read_csv(ROOT / "data/reference/macro_release_dates.csv", parse_dates=["date"])
    m = m[m["report"].isin(["CPI", "EMPSIT"]) & (m["scheduled"].fillna(1) != 0)]
    n_of = np.searchsorted(sess, pd.DatetimeIndex(m["date"]))          # first session on or after the date
    n_of = n_of[(n_of > 0) & (n_of < len(sess))]
    return np.unique(n_of)


if __name__ == "__main__":
    sess, xn, xd, bad = segments()
    out = {}
    held = fomc_cycle(sess)
    out["H023"] = score(sess, xn, xd, held, held, bad)
    n = release_sessions(sess)
    p = n - 1
    run_up = np.zeros(len(sess), bool); run_up[p] = True
    release_night = np.zeros(len(sess), bool); release_night[n] = True
    out["H025"] = score(sess, xn, xd, run_up | release_night, run_up, bad)           # out at the open of N(D)
    out["H028"] = score(sess, xn, xd, run_up & ~release_night, run_up, bad)          # never holds a release night
    for h in out:
        e = json.loads((ROOT / f"research/reports/{h}/prelock.json").read_text())["evidence"]["metrics"]
        out[h]["engine"] = {k: e[k] for k in ("mean_excess_annual", "trades", "sharpe")}
        print(f"{h}: clean room {out[h]['mean_excess_annual']:+.4%} a year, {out[h]['trades']} trades, Sharpe {out[h]['sharpe']:.3f}; "
              f"engine {e['mean_excess_annual']:+.4%}, {e['trades']} trades, Sharpe {e['sharpe']:.3f}")
    (ROOT / "research/audits/batch3_cleanroom.json").write_text(json.dumps(out, indent=1))
