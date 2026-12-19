"""Describe the lab's modelled put-write series, BEFORE 2022 ONLY (the owner's limit; 2022 on is never read).

Read-only. No rule is tested here: these are the always-on series the lab already uses as H040's benchmark,
plus SPY, VIX and the T-bill rate for context. Rows dated 2022-01-01 or later are dropped at read time.
"""
import csv
import gzip
import io
import math
import statistics as st
from datetime import date, timedelta

ROOT = __import__("pathlib").Path(__file__).resolve().parents[4]   # the lab folder (run from any copy)
CACHE = str(ROOT / "data" / "cache" / "daily") + "/"
CUTOFF = "2022-01-01"


def load(name, col="close"):
    out = {}
    with gzip.open(CACHE + name + ".csv.gz", "rt") as fh:
        for row in csv.DictReader(fh):
            if row["date"] >= CUTOFF:
                continue  # never read 2022 on
            v = row.get(col) or row.get("close")
            if v not in (None, ""):
                out[row["date"]] = float(v)
    assert max(out) < CUTOFF
    return out


atm, otm5, spr = load("PUTMODEL_ATM"), load("PUTMODEL_OTM5"), load("PUTMODEL_SPREAD10")
spy_adj, spy_open, spy_close = load("SPY", "adj_close"), load("SPY", "open"), load("SPY", "close")
vix, irx = load("VIX"), load("_IRX")

days = sorted(d for d in atm if d in spy_adj)
print(f"window {days[0]} to {days[-1]}, {len(days)} sessions (nothing from {CUTOFF} on)")


def rf_day(prev, cur):
    r = irx.get(prev)
    if r is None:
        ks = [k for k in irx if k <= prev]
        r = irx[max(ks)] if ks else 0.0
    gap = (date.fromisoformat(cur) - date.fromisoformat(prev)).days
    return r / 100 * gap / 360


def series_stats(name, s):
    ex, raw, spyx = [], [], []
    for a, b in zip(days, days[1:]):
        rf = rf_day(a, b)
        r = s[b] / s[a] - 1
        m = spy_adj[b] / spy_adj[a] - 1
        raw.append(r)
        ex.append(r - rf)
        spyx.append(m - rf)
    yrs = (date.fromisoformat(days[-1]) - date.fromisoformat(days[0])).days / 365.25
    cagr = (s[days[-1]] / s[days[0]]) ** (1 / yrs) - 1
    mean_ex = st.mean(ex) * 252
    vol = st.pstdev(ex) * math.sqrt(252)
    cov = sum((x - st.mean(ex)) * (y - st.mean(spyx)) for x, y in zip(ex, spyx)) / len(ex)
    beta = cov / st.pvariance(spyx)
    alpha = (st.mean(ex) - beta * st.mean(spyx)) * 252
    resid = [x - beta * y for x, y in zip(ex, spyx)]
    resid_vol = st.pstdev(resid) * math.sqrt(252)
    peak, mdd, mdd_at, peak_at = 0, 0, None, None
    for d in days:
        if s[d] > peak:
            peak, pk = s[d], d
        dd = s[d] / peak - 1
        if dd < mdd:
            mdd, mdd_at, peak_at = dd, d, pk
    m3 = st.mean([(x - st.mean(raw)) ** 3 for x in raw]) / st.pstdev(raw) ** 3
    print(f"\n== {name}: compound {cagr*100:.2f}% a year; over T-bills {mean_ex*100:.2f}% a year, volatility "
          f"{vol*100:.2f}%, Sharpe {mean_ex/vol:.2f}; beta to SPY {beta:.2f}; alpha over a beta-matched SPY+bills mix "
          f"{alpha*100:.2f}% a year (residual volatility {resid_vol*100:.2f}%, information ratio {alpha/resid_vol:.2f}); "
          f"daily skewness {m3:.2f}; worst fall {mdd*100:.1f}% ({peak_at} to {mdd_at})")
    return ex, spyx


ex_atm, spyx = series_stats("PUTMODEL_ATM (monthly ATM put, cash-secured)", atm)
series_stats("PUTMODEL_OTM5 (monthly put 5% below)", otm5)
series_stats("PUTMODEL_SPREAD10 (ATM put, 10%-below wing bought)", spr)
yrs = (date.fromisoformat(days[-1]) - date.fromisoformat(days[0])).days / 365.25
spy_ex = st.mean(spyx) * 252
spy_vol = st.pstdev(spyx) * math.sqrt(252)
print(f"\n== SPY itself, same window: over T-bills {spy_ex*100:.2f}% a year, volatility {spy_vol*100:.2f}%, Sharpe {spy_ex/spy_vol:.2f}")

# --- monthly cycles (roll = third Friday, or the session before it) ---------------------------------------------
def third_friday(y, m):
    d = date(y, m, 1)
    d += timedelta(days=(4 - d.weekday()) % 7)
    return d + timedelta(days=14)


rolls = []
dayset = set(days)
y0, y1 = int(days[0][:4]), int(days[-1][:4])
for y in range(y0, y1 + 1):
    for m in range(1, 13):
        tf = third_friday(y, m)
        while tf.isoformat() not in dayset and tf.isoformat() >= days[0]:
            tf -= timedelta(days=1)
        if days[0] <= tf.isoformat() <= days[-1]:
            rolls.append(tf.isoformat())
cyc = []
for a, b in zip(rolls, rolls[1:]):
    r = atm[b] / atm[a] - 1
    m = spy_adj[b] / spy_adj[a] - 1
    cyc.append((a, b, r, m))
wins = [c for c in cyc if c[2] > 0]
losses = [c for c in cyc if c[2] <= 0]
print(f"\n== Monthly cycles of PUTMODEL_ATM: {len(cyc)}; up {len(wins)} ({len(wins)/len(cyc)*100:.0f}%), "
      f"average up month {st.mean(c[2] for c in wins)*100:+.2f}%, average down month {st.mean(c[2] for c in losses)*100:+.2f}%")
tot_loss = sum(c[2] for c in losses)
worst = sorted(cyc, key=lambda c: c[2])[:10]
print(f"   the worst 10 months ({10/len(cyc)*100:.0f}% of months) hold {sum(c[2] for c in worst)/tot_loss*100:.0f}% of all monthly losses:")
for a, b, r, m in worst:
    print(f"   {a} to {b}: put-write {r*100:+.1f}%, SPY {m*100:+.1f}%, VIX at sale {vix.get(a, float('nan')):.1f}")

# --- worst single days ------------------------------------------------------------------------------------------
dd = sorted(((b, atm[b] / atm[a] - 1, spy_adj[b] / spy_adj[a] - 1, vix.get(b)) for a, b in zip(days, days[1:])), key=lambda x: x[1])[:8]
print("\n== Worst days of PUTMODEL_ATM:")
for d, r, m, v in dd:
    print(f"   {d}: put-write {r*100:+.2f}%, SPY {m*100:+.2f}%, VIX {v}")

# --- overnight gaps in SPY (the model has no overnight; real puts do) --------------------------------------------
gaps = []
for a, b in zip(days, days[1:]):
    if b in spy_open and a in spy_close:
        gaps.append((b, spy_open[b] / spy_close[a] - 1))
big = sorted(gaps, key=lambda g: g[1])[:6]
n2 = sum(1 for g in gaps if g[1] <= -0.02)
n3 = sum(1 for g in gaps if g[1] <= -0.03)
print(f"\n== SPY overnight gaps (open against previous close), {len(gaps)} nights: {n2} gaps of -2% or worse, {n3} of -3% or worse")
for d, g in big:
    print(f"   {d}: opened {g*100:+.2f}%")

# --- the premium itself: VIX against the volatility that followed (21 sessions) ----------------------------------
gap_pts, pos = [], 0
dl = days
for i in range(0, len(dl) - 22, 21):
    d = dl[i]
    if d not in vix:
        continue
    rets = [math.log(spy_adj[dl[j + 1]] / spy_adj[dl[j]]) for j in range(i, i + 21)]
    rv = st.pstdev(rets) * math.sqrt(252) * 100
    g = vix[d] / 1.15 - rv  # the model's ATM volatility (A1) against what followed
    gap_pts.append((d, vix[d], rv, g))
    pos += g > 0
print(f"\n== The model's ATM volatility (VIX / 1.15) against SPY's next-21-session realized volatility, {len(gap_pts)} months:"
      f" average gap {st.mean(g[3] for g in gap_pts):+.2f} vol points; positive in {pos/len(gap_pts)*100:.0f}% of months;"
      f" raw VIX minus realized {st.mean(g[1]-g[2] for g in gap_pts):+.2f} points")
neg = sorted(gap_pts, key=lambda g: g[3])[:5]
for d, v, rv, g in neg:
    print(f"   {d}: VIX {v:.1f}, realized next month {rv:.1f}, gap {g:+.1f}")

# --- by era -------------------------------------------------------------------------------------------------------
print("\n== PUTMODEL_ATM over T-bills by era:")
for lo, hi in (("1993", "2002"), ("2003", "2012"), ("2013", "2021")):
    sub = [(a, b) for a, b in zip(days, days[1:]) if lo <= b[:4] <= hi]
    exs = [atm[b] / atm[a] - 1 - rf_day(a, b) for a, b in sub]
    sx = [spy_adj[b] / spy_adj[a] - 1 - rf_day(a, b) for a, b in sub]
    cov = sum((x - st.mean(exs)) * (y - st.mean(sx)) for x, y in zip(exs, sx)) / len(exs)
    beta = cov / st.pvariance(sx)
    alpha = (st.mean(exs) - beta * st.mean(sx)) * 252
    print(f"   {lo}-{hi}: {st.mean(exs)*252*100:+.2f}% a year, Sharpe {st.mean(exs)/st.pstdev(exs)*math.sqrt(252):.2f}, "
          f"beta {beta:.2f}, alpha {alpha*100:+.2f}% a year")
