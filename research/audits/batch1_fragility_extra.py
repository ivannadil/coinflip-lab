"""Extra fragility tests (pre-lockbox only)."""
import sys; sys.path.insert(0, "/Users/ishanv/coinflip-lab/research/audits")
import json, pandas as pd
import batch1_cleanroom as B
out = {}
r7 = B.h007(); n7 = r7["net"]; idx = n7.index
wn = B.zeros(idx, ["TLT"]); wn["TLT"] = 1.0; wn.iloc[0] = 0.0
tlt = B.run("x", wn, wn.copy(), ["TLT"], idx, cost=0.0)["net"]
yr = pd.DataFrame({"tlt_bh": (1 + tlt).groupby(idx.year).prod() - 1, "h007": n7.groupby(idx.year).sum()})
out["H007_by_year_sum_vs_TLT_buyhold_excess"] = yr.round(4).to_dict(orient="index")
neg = yr[yr.tlt_bh < 0]
out["H007_in_TLT_down_years"] = {"years": [int(y) for y in neg.index], "mean_ann_h007": round(float(n7[n7.index.year.isin(neg.index)].mean()*252), 5)}
out["H007_share_years_positive"] = round(float((yr.h007 > 0).mean()), 3)
n5 = B.h005()["net"]
x = n5[n5.index >= "1994-01-01"]
t, _ = B.nw_t(x.values)
out["H005_from_1994"] = {"mean_ann": round(float(x.mean()*252), 5), "t": round(t, 3), "sessions": len(x)}
f = pd.read_csv(B.ROOT/'data/reference/fomc_dates.csv', parse_dates=['date']).query('scheduled==1 and date<="2021-12-31"')
out["H005_events_per_year_first_years"] = f.date.dt.year.value_counts().sort_index().head(8).to_dict()
yr5 = n5.groupby(n5.index.year).sum()
out["H005_share_years_positive"] = round(float((yr5[yr5.index >= 1994] > 0).mean()), 3)
print(json.dumps(out, indent=1, default=str))
json.dump(out, open("/Users/ishanv/coinflip-lab/research/audits/batch1_fragility_extra.json", "w"), indent=2, default=str)
