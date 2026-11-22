"""Extra splits for the red-team notes (pre-lockbox only; loads via batch1_cleanroom, truncated at 2021-12-31)."""
import sys; sys.path.insert(0, "/Users/ishanv/coinflip-lab/research/audits")
import json, math
import numpy as np, pandas as pd
import redteam_batch1 as RT  # re-runs the main script (same truncation) and exposes its series
n4, n7, w4n, FE, idx = RT.n4, RT.n7, RT.w4n, RT.FE, RT.idx
assert idx.max() <= pd.Timestamp("2021-12-31")
inb = w4n["IEF"] > 0; ins = w4n["SPY"] > 0
out = {}
m = inb & (n7 != 0)
out["corr_H004_IEF_branch_vs_H007_same_sessions"] = [round(float(n4[m].corr(n7[m])), 3), int(m.sum())]
m2 = ins & (n7 != 0)
out["corr_H004_SPY_branch_vs_H007_same_sessions"] = [round(float(n4[m2].corr(n7[m2])), 3), int(m2.sum())]
tab = {}
for k in range(1, 6):
    a = (FE == k)
    tab[k] = {"IEF_branch_profit_share": round(float(n4[a & inb].sum() / n4.sum()), 3),
              "SPY_branch_profit_share": round(float(n4[a & ins].sum() / n4.sum()), 3),
              "SPY_branch_net_bp": round(float(n4[a & ins].mean() * 1e4), 2), "SPY_branch_n": int((a & ins).sum()),
              "IEF_branch_net_bp": round(float(n4[a & inb].mean() * 1e4), 2)}
out["H004_by_from_end_and_branch"] = tab
# H004 with the fe=4 session removed (set to flat) -- a concentration check, not a variant
x = n4.copy(); x[FE == 4] = 0.0
t, _ = RT.B.nw_t(x.values)
out["H004_fe4_session_zeroed"] = {"mean_ann": round(float(x.mean() * 252), 5), "t": round(float(t), 2)}
x = n7.copy(); x[FE == 1] = 0.0
t, _ = RT.B.nw_t(x.values)
out["H007_last_session_zeroed"] = {"mean_ann": round(float(x.mean() * 252), 5), "t": round(float(t), 2)}
# combined book: both run side by side with equal capital
c = 0.5 * n4 + 0.5 * n7
out["equal_weight_combo"] = RT.st(c)
out["months_both_hold_bonds_in_last3_share"] = round(float((inb & (FE <= 3)).groupby([idx.year, idx.month]).any().mean()), 3)
print(json.dumps(out, indent=1))
json.dump(out, open("/Users/ishanv/coinflip-lab/research/audits/redteam_batch1_extra.json", "w"), indent=1)
