"""Noise of a sold monthly at-the-money put against its daily delta control, on the lab's other funds. BEFORE 2022 ONLY.

Same method as hedge_noise.py. The lab has no implied volatility for these funds (no VXN, RVX, GVZ, VXTLT or VXEEM in
the cache), so the put is priced at a PROXY volatility: the fund's own realized volatility over the previous 21
sessions, times 1.10. The proxy only sets the put's delta and premium level; the noise comes mostly from the fund's
real moves. SPY is run twice, with VIX / 1.15 (the lab's model) and with the proxy, to see how much the proxy moves the
noise. Nothing is written to the lab; no rule is tested.
"""
import math
import sys

import numpy as np
import pandas as pd

ROOT = __import__("pathlib").Path(__file__).resolve().parents[4]   # the lab folder (run from any copy)
sys.path.insert(0, str(ROOT))
from qlab.research import putmodel as pm  # noqa: E402

CACHE = str(ROOT / "data" / "cache" / "daily") + "/"
CUTOFF = pd.Timestamp("2022-01-01")
Q = {"SPY": 0.018, "QQQ": 0.007, "IWM": 0.013, "TLT": 0.025, "GLD": 0.0, "EEM": 0.02, "XLE": 0.03, "HYG": 0.05}


def load(name):
    df = pd.read_csv(CACHE + name + ".csv.gz", parse_dates=["date"])
    df = df[df.date < CUTOFF].set_index("date")
    assert df.index.max() < CUTOFF
    return df


irx = load("_IRX")
vix = load("VIX")


def ncdf(x):
    return 0.5 * math.erfc(-x / math.sqrt(2.0))


def put_delta(s, k, T, r, sig, q):
    if T <= 0:
        return max(k - s, 0.0), (-1.0 if s < k else 0.0)
    sd = sig * math.sqrt(T)
    d1 = (math.log(s / k) + (r - q + 0.5 * sig * sig) * T) / sd
    return k * math.exp(-r * T) * ncdf(-(d1 - sd)) - s * math.exp(-q * T) * ncdf(-d1), -math.exp(-q * T) * ncdf(-d1)


def run(sym, use_vix=False):
    df = load(sym)
    sess = df.index
    S = df["close"].to_numpy(float)
    A = df["adj_close"].to_numpy(float)
    DIV = df["dividend"].fillna(0.0).to_numpy(float)
    R = (irx["close"].reindex(irx.index.union(sess)).ffill().reindex(sess) / 100).clip(lower=0).fillna(0).to_numpy(float)
    lr = np.r_[np.nan, np.diff(np.log(A))]
    rv = pd.Series(lr).rolling(21).std().to_numpy() * math.sqrt(252)
    if use_vix:
        IV = (vix["close"].reindex(vix.index.union(sess)).ffill().reindex(sess) / 100 / pm.VIX_TO_ATM).to_numpy(float)
    else:
        IV = rv * 1.10
    ex = set(pm.expiry_sessions(sess))
    exp_idx = [i for i, d in enumerate(sess) if d in ex and i >= 22]
    cal = np.r_[np.diff(sess.values).astype("timedelta64[D]").astype(float), 1.0]
    q = Q.get(sym, 0.015)
    leads, cycles, prem = [], [], []
    for i, j in zip(exp_idx, exp_idx[1:]):
        if not np.isfinite(IV[i]) or IV[i] <= 0:
            continue
        k = S[i]
        n = 1.0 / k
        Tend = sess[j]
        p0, d0 = put_delta(S[i], k, (Tend - sess[i]).days / 365, R[i], IV[i], q)
        prem.append(p0 / k)
        cash_b = 1.0 + n * p0
        vb, vc = 1.0, 1.0
        h = -d0 * n
        cash_c = 1.0 - h * S[i]
        for t in range(i + 1, j + 1):
            rf = R[t - 1] * cal[t - 1] / 360
            cash_b *= 1 + rf
            if t == j:
                p, d = max(k - S[t], 0.0), 0.0
            else:
                sig = IV[t] if np.isfinite(IV[t]) and IV[t] > 0 else IV[i]
                p, d = put_delta(S[t], k, (Tend - sess[t]).days / 365, R[t], sig, q)
            nb = cash_b - n * p
            cash_c = cash_c * (1 + rf) + h * DIV[t]
            nc = cash_c + h * S[t]
            vb, vc = nb, nc
            if t < j:
                hn = -d * n * vb
                cash_c -= (hn - h) * S[t]
                h = hn
        cycles.append((sess[i], sess[j], vb - 1, vc - 1))
    cl = np.array([c[2] - c[3] for c in cycles])
    yrs = (sess[exp_idx[-1]] - sess[exp_idx[0]]).days / 365.25
    noise = cl.std() * math.sqrt(len(cl) / yrs)
    worst = sorted(cycles, key=lambda c: c[2] - c[3])[0]
    return {"sym": sym + (" (VIX model)" if use_vix else " (proxy)"), "from": sess[exp_idx[0]].date(), "years": yrs,
            "cycles": len(cl), "noise": noise, "mean_lead": cl.mean() * len(cl) / yrs, "prem": np.mean(prem),
            "worst": worst}


def power(prem, noise, years, bar):
    return 0.5 * math.erfc(-((prem / noise) * math.sqrt(years) - bar) / math.sqrt(2))


rows = [run("SPY", use_vix=True)] + [run(s) for s in ("SPY", "QQQ", "IWM", "TLT", "GLD", "EEM", "XLE", "HYG")]
print("Monthly ATM put, cash-secured, against a control re-set to its delta every session (cycle leads), to 2021:")
for r in rows:
    a, b, rb, rc = r["worst"]
    print(f"  {r['sym']:<18} from {r['from']} ({r['years']:.1f} y, {r['cycles']} cycles): noise {r['noise']*100:.2f}% a year;"
          f" premium sold {r['prem']*100:.2f}% of strike a month; worst cycle {a.date()} lead {(rb-rc)*100:+.2f}%;"
          f" power for t 2.84 within 10 years at a 2.4% / 1.2% premium: {power(0.024, r['noise'], 10, 2.84)*100:.0f}% / "
          f"{power(0.012, r['noise'], 10, 2.84)*100:.0f}%")
