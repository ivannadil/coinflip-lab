"""Clean-room replication of H001, H003, H004, H005, H007 (pre-lockbox only).

Built only from research/CONVENTIONS.md, the hypothesis cards and the data files.
Does not import or read the lab's `qlab` package.
Every series is truncated to dates <= 2021-12-31 immediately after loading (lockbox).
"""
import json
import math
import sys
from pathlib import Path

import exchange_calendars as xc
import numpy as np
import pandas as pd

ROOT = Path("/Users/ishanv/coinflip-lab")
DATA = ROOT / "data" / "cache" / "daily"
LOCK = pd.Timestamp("2021-12-31")
COST = 1.5e-4  # per side, per unit of |change in weight|
CAL = xc.get_calendar("XNYS", start="1990-01-01")


def load(sym):
    d = pd.read_csv(DATA / f"{sym}.csv.gz", parse_dates=["date"])
    d = d[d["date"] <= LOCK].copy()  # LOCKBOX: truncate immediately
    return d.set_index("date").sort_index()


def sessions(start):
    return CAL.sessions_in_range(start, LOCK)


def adjusted(sym, idx):
    d = load(sym).reindex(idx)
    f = d["adj_close"] / d["close"]
    out = pd.DataFrame({"aopen": d["open"] * f, "aclose": d["adj_close"],
                        "open": d["open"], "close": d["close"]}, index=idx)
    return out


def rf_series(idx):
    r = load("_IRX")["close"]
    # align to the calendar: union so that any value set on a session is used, then ffill
    r = r.reindex(r.index.union(idx)).ffill().reindex(idx)
    return (r / 100.0).clip(lower=0.0)


def segment_returns(px, idx, unadjusted=False):
    o = px["open"] if unadjusted else px["aopen"]
    c = px["close"] if unadjusted else px["aclose"]
    night = o / c.shift(1) - 1.0
    day = c / o - 1.0
    return night, day


def run(name, wn, wd, syms, idx, unadjusted=False, cost=COST):
    """wn, wd: DataFrames (index=sessions, columns=syms) of weights for night/day segments."""
    rf = rf_series(idx)
    caldays = pd.Series(idx, index=idx).diff().dt.days
    acc_night = (rf.shift(1) * caldays / 360.0).fillna(0.0)
    ex_n = pd.Series(0.0, index=idx)
    ex_d = pd.Series(0.0, index=idx)
    gx_n = pd.Series(0.0, index=idx)
    gx_d = pd.Series(0.0, index=idx)
    seg_ret = {}
    for s in syms:
        px = adjusted(s, idx)
        n, d = segment_returns(px, idx, unadjusted)
        n = n.fillna(0.0)  # first session has no prior close: no night segment
        seg_ret[s] = (n, d)
        gx_n += wn[s] * (n - acc_night)
        gx_d += wd[s] * d
    # costs: interleave segments night[t], day[t], night[t+1], ...
    cost_n = pd.Series(0.0, index=idx)
    cost_d = pd.Series(0.0, index=idx)
    for s in syms:
        seq = np.empty(2 * len(idx))
        seq[0::2] = wn[s].values
        seq[1::2] = wd[s].values
        prev = np.concatenate([[0.0], seq[:-1]])  # first position pays an entry cost
        c = np.abs(seq - prev) * cost
        cost_n += c[0::2]
        cost_d += c[1::2]
    ex_n_net = gx_n - cost_n
    ex_d_net = gx_d - cost_d
    net = (1 + ex_n_net) * (1 + ex_d_net) - 1
    gross = (1 + gx_n) * (1 + gx_d) - 1
    # trades: runs of consecutive non-zero segments per symbol
    trades = []
    for s in syms:
        n, d = seg_ret[s]
        seq = np.empty(2 * len(idx)); seq[0::2] = wn[s].values; seq[1::2] = wd[s].values
        r = np.empty(2 * len(idx)); r[0::2] = (n - acc_night).values; r[1::2] = d.values
        dates = np.repeat(idx.values, 2)
        i, N = 0, len(seq)
        while i < N:
            if seq[i] != 0:
                j = i
                while j + 1 < N and seq[j + 1] != 0:
                    j += 1
                tr = np.prod(1 + r[i:j + 1]) - 1 - 2 * cost
                trades.append({"sym": s, "start_seg": i, "end_seg": j,
                               "entry_close": str(pd.Timestamp(dates[i - 1])) if i > 0 else None,
                               "start": str(pd.Timestamp(dates[i]).date()),
                               "end": str(pd.Timestamp(dates[j]).date()), "ret": tr})
                i = j + 1
            else:
                i += 1
    exposure = ((wn[syms].sum(axis=1) > 0) | (wd[syms].sum(axis=1) > 0)).mean()
    return {"name": name, "net": net, "gross": gross, "trades": trades,
            "exposure": float(exposure), "ex_n": ex_n_net, "ex_d": ex_d_net,
            "acc_night": acc_night, "seg_ret": seg_ret, "cost_n": cost_n, "cost_d": cost_d}


def nw_t(x):
    x = np.asarray(x, float)
    n = len(x)
    L = int(math.floor(4 * (n / 100.0) ** (2.0 / 9.0)))
    e = x - x.mean()
    v = e @ e / n
    for j in range(1, L + 1):
        g = e[j:] @ e[:-j] / n
        v += 2 * (1 - j / (L + 1)) * g
    se = math.sqrt(v / n)
    return x.mean() / se, L


def summarize(res):
    net, gross = res["net"], res["gross"]
    t, L = nw_t(net.values)
    sd = net.std(ddof=1)
    return {
        "first_date": str(net.index[0].date()), "last_date": str(net.index[-1].date()),
        "sessions": int(len(net)), "trades": len(res["trades"]),
        "mean_excess_annual": float(net.mean() * 252),
        "gross_mean_excess_annual": float(gross.mean() * 252),
        "vol_annual": float(sd * math.sqrt(252)),
        "sharpe": float(net.mean() / sd * math.sqrt(252)),
        "t_hac": float(t), "nw_lags": L, "exposure": res["exposure"],
    }


# ---------------- calendar helpers ----------------
def month_pos(idx):
    """position of each session from the start (1,2,..) and from the end (1 = last) of its month."""
    s = pd.Series(1, index=idx)
    key = [idx.year, idx.month]
    from_start = s.groupby(key).cumsum()
    from_end = s[::-1].groupby([idx[::-1].year, idx[::-1].month]).cumsum()[::-1]
    return from_start, from_end


def zeros(idx, syms):
    return pd.DataFrame(0.0, index=idx, columns=syms)


# ---------------- strategies ----------------
def h001(unadjusted=False):
    sym = "SPY"
    idx = sessions(load(sym).index.min())
    wn, wd = zeros(idx, [sym]), zeros(idx, [sym])
    wn[sym] = 1.0
    wn.iloc[0] = 0.0  # no close before the first session: first buy is at the first close
    return run("H001", wn, wd, [sym], idx, unadjusted)


def h003():
    sym = "SPY"
    idx = sessions(load(sym).index.min())
    fs, fe = month_pos(idx)
    held = (fe == 1) | (fs <= 3)  # last session of month + first three sessions
    wn, wd = zeros(idx, [sym]), zeros(idx, [sym])
    wn[sym] = held.astype(float); wd[sym] = held.astype(float)
    wn.iloc[0] = 0.0; wd.iloc[0] = 0.0  # no position can be entered before the first close of the test
    return run("H003", wn, wd, [sym], idx)


def h007(sym="TLT", window=3, unadjusted=False, idx=None):
    if idx is None:
        idx = sessions(load(sym).index.min())
    fs, fe = month_pos(idx)
    held = fe <= window
    wn, wd = zeros(idx, [sym]), zeros(idx, [sym])
    wn[sym] = held.astype(float); wd[sym] = held.astype(float)
    wn.iloc[0] = 0.0; wd.iloc[0] = 0.0  # no position can be entered before the first close of the test
    return run("H007", wn, wd, [sym], idx, unadjusted)


def h005():
    sym = "SPY"
    idx = sessions(load(sym).index.min())
    f = pd.read_csv(ROOT / "data/reference/fomc_dates.csv", parse_dates=["date"])
    f = f[f["date"] <= LOCK]
    days = pd.DatetimeIndex(f.loc[f["scheduled"] == 1, "date"])
    held = pd.Series(idx.isin(days), index=idx)
    held.iloc[0] = False  # need a prior close to buy at
    wn, wd = zeros(idx, [sym]), zeros(idx, [sym])
    wn[sym] = held.astype(float); wd[sym] = held.astype(float)
    return run("H005", wn, wd, [sym], idx)


def h004_weights(idx, stock="SPY", bond="IEF", window=5):
    S = adjusted(stock, idx)["aclose"]; B = adjusted(bond, idx)["aclose"]
    fs, fe = month_pos(idx)
    # anchor = the previous month-end close (reset to 60/40 there);
    # for the first partial month of the test, the first close of the test (interpretation choice)
    is_me = fe == 1
    me_S = S.where(is_me).ffill().shift(1)  # latest month-end close strictly before t
    me_B = B.where(is_me).ffill().shift(1)
    anchor_S = me_S.fillna(S.iloc[0]); anchor_B = me_B.fillna(B.iloc[0])
    ws = 0.6 * S / anchor_S
    wb = 0.4 * B / anchor_B
    stock_w = ws / (ws + wb)
    signal_day = fe <= window
    # decision at close t (near close, using close t); hold from close t to close t+1
    own_bond = signal_day & (stock_w > 0.6)
    own_stock = signal_day & (stock_w < 0.6)
    wn, wd = zeros(idx, [stock, bond]), zeros(idx, [stock, bond])
    wn[bond] = own_bond.shift(1, fill_value=False).astype(float)
    wd[bond] = wn[bond]
    wn[stock] = own_stock.shift(1, fill_value=False).astype(float)
    wd[stock] = wn[stock]
    return wn, wd, stock_w


def h004():
    start = max(load("SPY").index.min(), load("IEF").index.min())
    idx = sessions(start)
    wn, wd, _ = h004_weights(idx)
    return run("H004", wn, wd, ["SPY", "IEF"], idx)


ALL = {"H001": h001, "H003": h003, "H004": h004, "H005": h005, "H007": h007}

if __name__ == "__main__":
    results = {}
    for k, fn in ALL.items():
        r = fn()
        results[k] = summarize(r)
        print(k, json.dumps(results[k]))
    out = ROOT / "research/audits/batch1_cleanroom_results.json"
    out.write_text(json.dumps(results, indent=2))
    print("saved", out)
