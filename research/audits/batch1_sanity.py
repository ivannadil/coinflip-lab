"""Sanity checks for the clean-room replication (pre-lockbox only)."""
import sys; sys.path.insert(0, "/Users/ishanv/coinflip-lab/research/audits")
import pandas as pd, numpy as np
import batch1_cleanroom as B

# 1) H007 first three trades by hand
r = B.h007()
idx = r["net"].index
px = B.adjusted("TLT", idx)
raw = B.load("TLT")
rf = B.rf_series(idx)
for tr in r["trades"][:3]:
    s, e = pd.Timestamp(tr["start"]), pd.Timestamp(tr["end"])
    i0 = idx.get_loc(s); entry = idx[i0 - 1]
    days = idx[i0: idx.get_loc(e) + 1]
    print(f"\nTrade {tr['start']}..{tr['end']}  (buy at close {entry.date()})")
    tot = 1.0
    for d in days:
        p = idx[idx.get_loc(d) - 1]
        f = raw.loc[d, "adj_close"] / raw.loc[d, "close"]
        ao = raw.loc[d, "open"] * f; ac = raw.loc[d, "adj_close"]; pc = raw.loc[p, "adj_close"]
        cd = (d - p).days; acc = rf.loc[p] * cd / 360
        n = ao / pc - 1; dy = ac / ao - 1
        print(f"  {d.date()}: factor={raw.loc[d,'adj_close']:.6f}/{raw.loc[d,'close']:.4f}={f:.6f}; adj open={raw.loc[d,'open']:.4f}x{f:.6f}={ao:.6f}; "
              f"night={ao:.6f}/{pc:.6f}-1={n:+.6%}; accrual={rf.loc[p]:.4%}x{cd}/360={acc:.6%}; day={ac:.6f}/{ao:.6f}-1={dy:+.6%}")
        tot *= (1 + n - acc) * (1 + dy)
    print(f"  compounded excess = {tot-1:+.6%}; minus 2 x 1.5bp = {tot-1-3e-4:+.6%}; engine-free script says {tr['ret']:+.6%}")
    # session-level series check
    sess = (1 + r["ex_n"].loc[days]) * (1 + r["ex_d"].loc[days])
    print(f"  session excess (incl. entry cost on first night, none at exit since exit cost is charged on the next segment):",
          [f"{x-1:+.6%}" for x in sess.values])

# 2) a strategy holding nothing has exactly zero excess return
z = B.zeros(idx, ["TLT"])
rz = B.run("empty", z, z, ["TLT"], idx)
print("\nEmpty strategy: max |net| =", float(rz["net"].abs().max()), " trades =", len(rz["trades"]))
z2 = B.zeros(B.sessions(B.load("SPY").index.min()), ["SPY"])
rz2 = B.run("empty", z2, z2, ["SPY"], z2.index)
print("Empty SPY strategy: max |net| =", float(rz2["net"].abs().max()), " mean*252 =", float(rz2["net"].mean()*252))

# 3) exit cost placement: H007 session after each trade carries the 1.5bp exit cost
after = [idx[idx.get_loc(pd.Timestamp(t["end"])) + 1] for t in r["trades"][:3]]
print("Exit-cost sessions:", [(str(d.date()), round(float(r['net'].loc[d]) * 1e4, 3)) for d in after], "bp")
