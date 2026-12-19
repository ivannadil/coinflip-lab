"""How noisy is a sold put against a control that holds its delta in SPY, re-set every session?

Paper research for the overnight options report, BEFORE 2022 ONLY (rows from 2022-01-01 on are dropped at read time).
It uses the lab's own put model (qlab/research/putmodel.py: VIX / 1.15 as the at-the-money volatility, Black-Scholes,
a fixed 1.8% dividend yield) on SPY's real closes, VIX and the T-bill rate. No card's rule is tested and nothing is
written to the lab. The model sets the LEVEL of the premium by assumption, so the mean lead below says little; the
point is the NOISE of the lead (book minus control), which comes mostly from SPY's real moves and VIX's real changes.
That noise decides how many years any put-selling card needs before its lead can be told from luck.

Designs (all one at-the-money put, fully cash-secured at the strike, held to expiry, settled at intrinsic value):
  monthly: sold at each standard monthly expiry session for the next (PUT's and H040's calendar)
  weekly:  sold at each week's last session for the next week's last session (O01's calendar)
  daily:   sold at each session's close for the next session (O02's calendar, close to close)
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


def load(name):
    df = pd.read_csv(CACHE + name + ".csv.gz", parse_dates=["date"])
    df = df[df.date < CUTOFF].set_index("date")       # never read 2022 on
    assert df.index.max() < CUTOFF
    return df


spy, vix, irx = load("SPY"), load("VIX"), load("_IRX")
sess = spy.index[spy.index >= pd.Timestamp("1993-02-19")]
S = spy["close"].reindex(sess).ffill().to_numpy(float)                 # raw close, as the model
DIV = spy["dividend"].reindex(sess).fillna(0.0).to_numpy(float)
V = vix["close"].reindex(vix.index.union(sess)).ffill().reindex(sess).to_numpy(float)
R = (irx["close"].reindex(irx.index.union(sess)).ffill().reindex(sess) / 100.0).clip(lower=0).to_numpy(float)
caldays = np.r_[np.diff(sess.values).astype("timedelta64[D]").astype(float), 1.0]
N = len(sess)


def ncdf(x):
    return 0.5 * math.erfc(-x / math.sqrt(2.0))


def put_and_delta(s, k, T, r, sig, q=pm.DIV_YIELD):
    if T <= 0:
        return max(k - s, 0.0), (-1.0 if s < k else 0.0)
    sd = sig * math.sqrt(T)
    d1 = (math.log(s / k) + (r - q + 0.5 * sig * sig) * T) / sd
    p = k * math.exp(-r * T) * ncdf(-(d1 - sd)) - s * math.exp(-q * T) * ncdf(-d1)
    return p, -math.exp(-q * T) * ncdf(-d1)                              # put delta (negative)


def expiry_flags(kind):
    if kind == "monthly":
        ex = set(pm.expiry_sessions(sess))
        return np.array([d in ex for d in sess])
    if kind == "weekly":
        wk = pd.Series(sess.isocalendar().week.values * 10000 + sess.year.values, index=sess)
        last = wk.ne(wk.shift(-1)).to_numpy()
        last[-1] = True
        return last
    return np.ones(N, bool)                                               # daily: every session


def run(kind):
    is_exp = expiry_flags(kind)
    exp_idx = np.flatnonzero(is_exp)
    lead, book_r, ctrl_r, cyc = [], [], [], []
    i0 = exp_idx[0]
    nxt = {a: b for a, b in zip(exp_idx, exp_idx[1:])}
    i = i0
    while i in nxt:
        j = nxt[i]                                   # sold at close of i, expires at close of j
        k = S[i]
        n = 1.0 / k                                  # $1 of capital, cash-secured at the strike
        T_end = sess[j]
        p_prev, d_prev = put_and_delta(S[i], k, (T_end - sess[i]).days / 365.0, R[i], V[i] / 100 / pm.VIX_TO_ATM)
        cash_b = 1.0 + n * p_prev                    # premium received (gross: no spread here)
        val_b = 1.0                                  # book value = cash - n * put
        h = -d_prev * n                              # control's shares (positive)
        cash_c = 1.0 - h * S[i]
        val_c = 1.0
        cyc_b0, cyc_c0 = 1.0, 1.0
        for t in range(i + 1, j + 1):
            rf = R[t - 1] * caldays[t - 1] / 360.0
            cash_b *= 1.0 + rf
            T = (T_end - sess[t]).days / 365.0
            if t == j:
                p, d = max(k - S[t], 0.0), 0.0
            else:
                p, d = put_and_delta(S[t], k, T, R[t], V[t] / 100 / pm.VIX_TO_ATM)
            new_b = cash_b - n * p
            cash_c = cash_c * (1.0 + rf) + h * DIV[t]
            new_c = cash_c + h * S[t]
            rb, rc = new_b / val_b - 1.0, new_c / val_c - 1.0
            book_r.append(rb)
            ctrl_r.append(rc)
            lead.append(rb - rc)
            val_b, val_c = new_b, new_c
            if t < j:                                # re-set the control to today's delta at the close
                h_new = -d * n * (val_b / 1.0)       # the control tracks the book's exposure
                cash_c -= (h_new - h) * S[t]
                h = h_new
        cyc.append((sess[i], sess[j], val_b - 1.0, val_c - 1.0))
        i = j
    lead, book_r, ctrl_r = map(np.array, (lead, book_r, ctrl_r))
    yrs = len(lead) / 252.0
    c_lead = np.array([c[2] - c[3] for c in cyc])
    out = {
        "kind": kind, "years": yrs, "cycles": len(cyc),
        "mean_lead_pa": lead.mean() * 252, "noise_pa": lead.std() * math.sqrt(252),
        "cycle_lead_mean": c_lead.mean(), "cycle_lead_sd": c_lead.std(),
        "cycle_noise_pa": c_lead.std() * math.sqrt(len(cyc) / yrs),
        "book_vol_pa": book_r.std() * math.sqrt(252),
        "worst_cycles": sorted(cyc, key=lambda c: c[2] - c[3])[:4],
    }
    # a fixed half-share control instead (beta 0.5 against SPY), for comparison
    spy_r = np.array([S[t] / S[t - 1] - 1 + DIV[t] / S[t - 1] for t in range(1, N)])
    out["premium_gross_pa"] = None
    return out, c_lead


res = {}
for kind in ("monthly", "weekly", "daily"):
    o, cl = run(kind)
    res[kind] = o
    print(f"\n== {kind}: {o['cycles']} cycles over {o['years']:.1f} years")
    print(f"   lead of the book over its daily delta control: mean {o['mean_lead_pa']*100:+.2f}% a year (the model's"
          f" assumed premium, gross of spreads), noise {o['noise_pa']*100:.2f}% a year from daily leads,"
          f" {o['cycle_noise_pa']*100:.2f}% a year from cycle leads; the book's own volatility {o['book_vol_pa']*100:.1f}%")
    for a, b, rb, rc in o["worst_cycles"]:
        print(f"   worst cycle {a.date()} to {b.date()}: book {rb*100:+.2f}%, control {rc*100:+.2f}%, lead {(rb-rc)*100:+.2f}%")

print("\n== Years until the lead's t-statistic is expected to reach a bar, by premium size (t = premium/noise x sqrt(years))")
for kind, o in res.items():
    z = o["cycle_noise_pa"]
    row = []
    for prem in (0.024, 0.012, 0.006):
        y2, y284, y364 = ((t * z / prem) ** 2 for t in (2.0, 2.84, 3.64))
        row.append(f"premium {prem*100:.1f}%: t 2 in {y2:.0f} y, 2.84 in {y284:.0f} y, 3.64 in {y364:.0f} y")
    print(f"   {kind} (noise {z*100:.2f}% a year): " + "; ".join(row))


def power(prem, noise, years, bar):
    return 0.5 * math.erfc(-((prem / noise) * math.sqrt(years) - bar) / math.sqrt(2))


print("\n== Chance of reaching the bar (power), assuming the lead's true size")
for kind, bar in (("weekly", 2.84), ("daily", 3.64), ("monthly", 2.84)):
    z = res[kind]["cycle_noise_pa"]
    for prem in (0.024, 0.012):
        print(f"   {kind}, bar t {bar}: premium {prem*100:.1f}% a year -> after 10 years {power(prem, z, 10, bar)*100:.0f}%,"
              f" 14 years {power(prem, z, 14, bar)*100:.0f}%, 20 years {power(prem, z, 20, bar)*100:.0f}%")
