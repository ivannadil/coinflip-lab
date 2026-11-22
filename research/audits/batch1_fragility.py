"""Step 6 fragility tests for H004, H005, H007 (pre-lockbox only, dates <= 2021-12-31)."""
import sys; sys.path.insert(0, "/Users/ishanv/coinflip-lab/research/audits")
import json
import numpy as np
import pandas as pd
import batch1_cleanroom as B

out = {}

def stats(x):
    t, _ = B.nw_t(x.values)
    return {"mean_ann": round(float(x.mean() * 252), 5), "t": round(float(t), 3), "n": int(len(x))}

def ex_year(x, y):  return x[x.index.year != y]
def ex_best(x, k=5):
    drop = x.nlargest(k).index
    return x.drop(drop)
def top_share(x, k=5):
    return float(x.nlargest(k).sum() / x.sum())

# ---------- build the three ----------
start = max(B.load("SPY").index.min(), B.load("IEF").index.min())
idx4 = B.sessions(start)
_, fe4 = B.month_pos(idx4)
_, _, sw = B.h004_weights(idx4)

def h004_variant(reading="lab", bond="IEF"):
    if bond != "IEF":
        _, _, s = B.h004_weights(idx4, bond=bond)
    else:
        s = sw
    wn, wd = B.zeros(idx4, ["SPY", bond]), B.zeros(idx4, ["SPY", bond])
    if reading == "lab":
        sig, held = s.shift(1), fe4 <= 5
    else:
        sig, held = s.shift(1), (fe4 <= 5).shift(1, fill_value=False)
    wn[bond] = (held & (sig > 0.6)).astype(float); wn["SPY"] = (held & (sig < 0.6)).astype(float)
    wd[:] = wn.values
    return B.run("h004", wn, wd, ["SPY", bond], idx4), wn

r4, w4 = h004_variant("lab")          # the lab's reading (matches the lab exactly)
r4m, w4m = h004_variant("mine")       # my literal reading
r5 = B.h005()
r7 = B.h007()
n4, n5, n7 = r4["net"], r5["net"], r7["net"]

# ---------- H004 ----------
h = {}
h["baseline_lab_reading"] = stats(n4); h["baseline_my_reading"] = stats(r4m["net"])
h["ex_2008"] = stats(ex_year(n4, 2008)); h["ex_2008_my_reading"] = stats(ex_year(r4m["net"], 2008))
h["ex_best5_days"] = stats(ex_best(n4)); h["best5_share_of_total_pnl"] = round(top_share(n4), 3)
h["best5_dates"] = [str(d.date()) for d in n4.nlargest(5).index]
h["pnl_2008_share"] = round(float(n4[n4.index.year == 2008].sum() / n4.sum()), 3)
# profit while holding bonds vs stocks (session-level attribution; positions never mix in a session)
inb = w4["IEF"] > 0; ins = w4["SPY"] > 0
h["share_sessions_holding_bond"] = round(float(inb.sum() / (inb.sum() + ins.sum())), 3)
h["pnl_share_bond_sessions"] = round(float(n4[inb].sum() / n4.sum()), 3)
h["pnl_share_stock_sessions"] = round(float(n4[ins].sum() / n4.sum()), 3)
h["mean_bp_per_bond_session"] = round(float(n4[inb].mean() * 1e4), 2)
h["mean_bp_per_stock_session"] = round(float(n4[ins].mean() * 1e4), 2)
# calendar-only nulls: always IEF / always SPY in the same last-5 window
def always(sym):
    wn = B.zeros(idx4, [sym]); wn[sym] = (fe4 <= 5).astype(float); wd = wn.copy()
    return B.run("a", wn, wd, [sym], idx4)["net"]
aI, aS = always("IEF"), always("SPY")
h["always_IEF_last5"] = stats(aI); h["always_SPY_last5"] = stats(aS)
# unconditional drift: IEF excess return on every session, scaled by H004's bond exposure
wn = B.zeros(idx4, ["IEF"]); wn["IEF"] = 1.0; wn.iloc[0] = 0.0; wd = wn.copy()
ief_all = B.run("x", wn, wd, ["IEF"], idx4, cost=0.0)["net"]
h["IEF_buyhold_gross_excess_ann"] = round(float(ief_all.mean() * 252), 5)
h["drift_only_expected_from_bond_sessions_ann"] = round(float(ief_all.mean() * inb.sum() / len(idx4) * 252), 5)
h["pre_2016"] = stats(n4[n4.index < "2016-01-01"]); h["2016_2021"] = stats(n4[n4.index >= "2016-01-01"])
h["corr_with_H007_all_sessions"] = round(float(n4.corr(n7.reindex(n4.index))), 3)
both = (n4 != 0) & (n7.reindex(n4.index) != 0)
h["corr_with_H007_sessions_both_active"] = round(float(n4[both].corr(n7.reindex(n4.index)[both])), 3)
h["overlap_sessions_both_active"] = int(both.sum())
# month-level: how often does the signal say 'bond' (stocks beat bonds that month)
sig_month = (sw.shift(1)[fe4 == 5] > 0.6)
h["share_months_signal_bond"] = round(float(sig_month.mean()), 3)
out["H004"] = h

# ---------- H005 ----------
h = {}
h["baseline"] = stats(n5)
h["ex_2008"] = stats(ex_year(n5, 2008))
h["ex_best5_days"] = stats(ex_best(n5)); h["best5_share_of_total_pnl"] = round(top_share(n5), 3)
h["best5_dates"] = [str(d.date()) for d in n5.nlargest(5).index]
act = n5[n5 != 0]
ev = act.index
h["events_used"] = int((B.zeros(n5.index, ['x']).index.isin(pd.read_csv(B.ROOT/'data/reference/fomc_dates.csv', parse_dates=['date']).query('scheduled==1 and date<="2021-12-31"').date)).sum())
h["first_event"] = str(pd.read_csv(B.ROOT/'data/reference/fomc_dates.csv', parse_dates=['date']).query('scheduled==1').date.min().date())
for a, b in [("1994-01-01", "1999-12-31"), ("2000-01-01", "2015-12-31"), ("2016-01-01", "2021-12-31"), ("2012-01-01", "2021-12-31")]:
    x = n5[(n5.index >= a) & (n5.index <= b)]
    h[f"{a[:4]}_{b[:4]}"] = stats(x)
# night vs day split of the event (gross, per event, bp)
spy = B.adjusted("SPY", n5.index); ni, dy = B.segment_returns(spy, n5.index)
evd = n5.index[n5.index.isin(pd.read_csv(B.ROOT/'data/reference/fomc_dates.csv', parse_dates=['date']).query('scheduled==1').date)]
h["avg_event_night_bp"] = round(float(ni[evd].mean() * 1e4), 2); h["avg_event_day_bp"] = round(float(dy[evd].mean() * 1e4), 2)
h["share_events_positive"] = round(float((n5[evd] > 0).mean()), 3)
h["avg_SPY_close_to_close_all_days_bp"] = round(float(((1 + ni) * (1 + dy) - 1).mean() * 1e4), 2)
h["avg_net_per_event_bp"] = round(float(n5[evd].mean() * 1e4), 2)
out["H005"] = h

# ---------- H007 ----------
h = {}
h["baseline"] = stats(n7)
h["ex_2008"] = stats(ex_year(n7, 2008))
h["ex_best5_days"] = stats(ex_best(n7)); h["best5_share_of_total_pnl"] = round(top_share(n7), 3)
h["best5_dates"] = [str(d.date()) for d in n7.nlargest(5).index]
ru = B.h007(unadjusted=True)
h["unadjusted_close_open"] = stats(ru["net"])
idx7 = n7.index
raw = B.load("TLT").reindex(idx7)
fs7, fe7 = B.month_pos(idx7)
exd = raw.index[raw["dividend"] > 0]
h["n_dividends"] = int(len(exd))
h["exdates_in_window_last3"] = int((fe7[exd] <= 3).sum())
h["exdates_by_from_start"] = {int(k): int(v) for k, v in fs7[exd].value_counts().sort_index().items()}
wn = B.zeros(idx7, ["TLT"]); wn["TLT"] = 1.0; wn.iloc[0] = 0.0; wd = wn.copy()
tlt_all = B.run("x", wn, wd, ["TLT"], idx7, cost=0.0)["net"]
h["TLT_buyhold_gross_excess_ann"] = round(float(tlt_all.mean() * 252), 5)
h["drift_only_expected_at_H007_exposure_ann"] = round(float(tlt_all.mean() * (fe7 <= 3).mean() * 252), 5)
h["TLT_mean_bp_in_window_session"] = round(float(tlt_all[fe7 <= 3].mean() * 1e4), 2)
h["TLT_mean_bp_other_sessions"] = round(float(tlt_all[fe7 > 3].mean() * 1e4), 2)
# shift test: 3-session windows ending k sessions before month end (k = 0 is the strategy)
shift = {}
for k in range(0, 12):
    m = (fe7 > k) & (fe7 <= k + 3)
    shift[k] = round(float(tlt_all[m].mean() * 1e4), 2)
h["TLT_bp_per_session_for_3day_window_ending_k_before_monthend"] = shift
for a, b in [("2002-01-01", "2015-12-31"), ("2016-01-01", "2021-12-31")]:
    x = n7[(n7.index >= a) & (n7.index <= b)]
    h[f"{a[:4]}_{b[:4]}"] = stats(x)
# first trade is a one-session partial window entered at the first close of the test
h["first_trade"] = r7["trades"][0]
out["H007"] = h

print(json.dumps(out, indent=1, default=str))
json.dump(out, open("/Users/ishanv/coinflip-lab/research/audits/batch1_fragility_results.json", "w"), indent=2, default=str)
