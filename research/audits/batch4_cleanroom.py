"""Clean-room recomputation of batch 4's two near misses in plain pandas (2026-11-29): H030 (EFA the night
after a large SPY fall) and H035 (the monthly SPY/IEF vote of LQD's month and the T-bill rate).

Written from the cards and research/CONVENTIONS.md only; it does not import the strategy classes, the engine or
the runner. Inputs: the daily files of EFA, SPY, IEF, LQD and ^IRX. Paper trading only.
Run: .venv/bin/python research/audits/batch4_cleanroom.py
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

LAST, SIDE = "2021-12-31", 1.5e-4


def frame(symbols, first):
    sess = cal.sessions(first, LAST)
    seg = {}
    for s in symbols:
        d = store.load(s).reindex(sess)
        f = d["adj_close"] / d["close"]
        o, c = d["open"] * f, d["adj_close"]
        seg[s] = (o / c.shift(1) - 1.0, c / o - 1.0, c)
    rf = (store.load("^IRX")["close"].reindex(sess).ffill() / 100.0).clip(lower=0.0).fillna(0.0)
    gap = pd.Series(sess, index=sess).diff().dt.days.fillna(0).to_numpy()
    rf_night = np.r_[0.0, rf.to_numpy()[:-1]] * gap / 360.0
    return sess, seg, rf, rf_night


def score(sess, seg, rf_night, weights):
    """weights: {symbol: (night array, day array)}; returns the annual mean excess and trade count."""
    T = len(sess)
    total = np.zeros(2 * T)
    cost = np.zeros(2 * T)
    held = np.zeros(2 * T, bool)
    for s, (wn, wd) in weights.items():
        rn, rd, _ = seg[s]
        w = np.empty(2 * T); w[0::2], w[1::2] = wn, wd
        x = np.empty(2 * T); x[0::2] = rn.fillna(0.0).to_numpy() - rf_night; x[1::2] = rd.fillna(0.0).to_numpy()
        valid = np.empty(2 * T, bool); valid[0::2] = rn.notna().to_numpy(); valid[1::2] = rd.notna().to_numpy()
        w = np.where(valid, w, 0.0)
        total += w * x
        cost += np.abs(np.diff(w, prepend=0.0)) * SIDE
        held |= w > 0
    seg_net = total - cost
    daily = (1 + seg_net[0::2]) * (1 + seg_net[1::2]) - 1
    return {"mean_excess_annual": float(daily.mean() * 252),
            "sharpe": float(daily.mean() / daily.std(ddof=1) * np.sqrt(252))}


def h030():
    sess, seg, rf, rf_night = frame(["EFA", "SPY"], "2001-08-27")
    d = seg["SPY"][1].to_numpy()
    T = len(sess)
    wn = np.zeros(T)
    for t in range(60, T - 1):
        win = d[t - 60:t]
        if np.isnan(d[t]) or np.isnan(win).any():
            continue
        s = win.std(ddof=0)
        if s > 0 and d[t] / s <= -1.0:
            wn[t + 1] = 1.0
    out = score(sess, seg, rf_night, {"EFA": (wn, np.zeros(T))})
    out["trades"] = int(wn.sum())
    return out


def h035():
    sess, seg, rf, rf_night = frame(["SPY", "IEF", "LQD"], "2002-07-30")
    T = len(sess)
    month = sess.to_period("M")
    ends = [i for i in range(T) if i == T - 1 or month[i + 1] != month[i]]     # last session of each month in the panel
    firsts = [i for i in range(T) if i == 0 or month[i - 1] != month[i]]
    lqd = seg["LQD"][2].to_numpy()
    rfv = rf.to_numpy()
    w_spy_n, w_spy_d, w_ief_n, w_ief_d = (np.zeros(T) for _ in range(4))
    for k in range(1, len(ends)):
        e, prev = ends[k], ends[k - 1]
        if e == T - 1:
            break                                                              # nothing can be held after the panel
        s1 = 1.0 if (np.isfinite(lqd[e]) and np.isfinite(lqd[prev]) and lqd[e] / lqd[prev] - 1.0 > 0) else 0.0
        s2 = 0.0
        if k >= 12:
            s2 = 1.0 if rfv[e] <= np.mean([rfv[ends[j]] for j in range(k - 12, k)]) else 0.0
        w = (s1 + s2) / 2.0
        start = e + 1                                                          # first session of the next month
        nxt = [f for f in firsts if f > start]
        stop = nxt[0] if nxt else T                                            # first session of the month after, or past the panel
        w_spy_d[start], w_ief_d[start] = w, 1 - w
        for i in range(start + 1, min(stop + 1, T)):
            w_spy_n[i], w_ief_n[i] = w, 1 - w
            if i < stop:                                                       # the holding runs on through the panel's end
                w_spy_d[i], w_ief_d[i] = w, 1 - w
    return score(sess, seg, rf_night, {"SPY": (w_spy_n, w_spy_d), "IEF": (w_ief_n, w_ief_d)})


if __name__ == "__main__":
    out = {"H030": h030(), "H035": h035()}
    for h in out:
        e = json.loads((ROOT / f"research/reports/{h}/prelock.json").read_text())["evidence"]["metrics"]
        out[h]["engine"] = {k: e[k] for k in ("mean_excess_annual", "sharpe", "trades")}
        print(f"{h}: clean room {out[h]['mean_excess_annual']:+.4%} a year, Sharpe {out[h]['sharpe']:.3f}"
              f"{', ' + str(out[h]['trades']) + ' trades' if 'trades' in out[h] else ''}; engine {e['mean_excess_annual']:+.4%}, "
              f"Sharpe {e['sharpe']:.3f}, {e['trades']} trades")
    (ROOT / "research/audits/batch4_cleanroom.json").write_text(json.dumps(out, indent=1))
