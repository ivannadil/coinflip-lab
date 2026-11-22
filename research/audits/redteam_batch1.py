"""Red-team attacks on H004 and H007 (pre-lockbox only).

LOCKBOX RULE: every series is truncated to dates <= 2021-12-31 straight after loading.
All loading goes through batch1_cleanroom.load(), which does that truncation, and this
script re-asserts it on every series it builds. Nothing after 2021-12-31 is read.

Output: research/audits/redteam_batch1_results.json
"""
import sys
sys.path.insert(0, "/Users/ishanv/coinflip-lab/research/audits")
import json
import math

import numpy as np
import pandas as pd

import batch1_cleanroom as B

LOCK = pd.Timestamp("2021-12-31")
BASE_COST = 1.5e-4
OUT = "/Users/ishanv/coinflip-lab/research/audits/redteam_batch1_results.json"
rng = np.random.default_rng(20261121)

start = max(B.load("SPY").index.min(), B.load("IEF").index.min(), B.load("TLT").index.min())
idx = B.sessions(start)
assert idx.max() <= LOCK
FS, FE = B.month_pos(idx)

PX = {s: B.adjusted(s, idx) for s in ["SPY", "IEF", "TLT"]}
for s, p in PX.items():
    assert p.index.max() <= LOCK


# ------------------------------------------------------------------ engine helpers
def interleave(wn, wd, s):
    seq = np.empty(2 * len(idx)); seq[0::2] = wn[s].values; seq[1::2] = wd[s].values
    return seq


def deinterleave(seq, s, wn, wd):
    wn[s] = seq[0::2]; wd[s] = seq[1::2]


def delay_one_auction(wn, wd, syms):
    """Every position change happens one auction later (close -> next open, open -> same-day close)."""
    wn2, wd2 = wn.copy(), wd.copy()
    for s in syms:
        seq = interleave(wn, wd, s)
        seq = np.concatenate([[0.0], seq[:-1]])
        deinterleave(seq, s, wn2, wd2)
    return wn2, wd2


def run(wn, wd, syms, mult=1.0, cent=0.0):
    """Daily net excess return under the lab's conventions, with the cost scaled by `mult`
    and an extra `cent` dollars per share on every trade."""
    r = B.run("x", wn, wd, syms, idx, cost=0.0)
    gx_n, gx_d = r["ex_n"].copy(), r["ex_d"].copy()  # zero cost -> gross
    cn = pd.Series(0.0, index=idx); cd = pd.Series(0.0, index=idx)
    for s in syms:
        seq = interleave(wn, wd, s)
        prev = np.concatenate([[0.0], seq[:-1]])
        dw = np.abs(seq - prev)
        # price of the auction where each segment's weight starts:
        # night[t] starts at close[t-1]; day[t] starts at open[t]
        pc = PX[s]["close"].shift(1).fillna(PX[s]["open"]).values
        po = PX[s]["open"].values
        price = np.empty(2 * len(idx)); price[0::2] = pc; price[1::2] = po
        c = dw * (mult * BASE_COST + cent / price)
        cn += c[0::2]; cd += c[1::2]
    net = (1 + gx_n - cn) * (1 + gx_d - cd) - 1
    gross = (1 + gx_n) * (1 + gx_d) - 1
    assert net.index.max() <= LOCK
    return net, gross


def st(x):
    x = x.dropna()
    t, _ = B.nw_t(x.values)
    sd = x.std(ddof=1)
    return {"mean_ann": round(float(x.mean() * 252), 5), "t": round(float(t), 2),
            "sharpe": round(float(x.mean() / sd * math.sqrt(252)), 3) if sd > 0 else None, "n": int(len(x))}


def paired(a, b, mask=None):
    d = (a - b)
    out = {"diff_mean_ann": round(float(d.mean() * 252), 5), "nw_t_all_sessions": round(float(B.nw_t(d.values)[0]), 2)}
    if mask is not None:
        dm = d[mask]
        out["plain_paired_t_held_sessions"] = round(float(dm.mean() / (dm.std(ddof=1) / math.sqrt(len(dm)))), 2)
        out["n_held_sessions"] = int(mask.sum())
    return out


def zero_best(x, k):
    y = x.copy(); y[x.nlargest(k).index] = 0.0; return y


def monthly(x):
    return x.groupby([x.index.year, x.index.month]).apply(lambda v: float(np.prod(1 + v.values) - 1))


def monthly_sum(x):
    return x.groupby([x.index.year, x.index.month]).sum()


def concentration(x):
    out = {"base": st(x), "zero_best5_days": st(zero_best(x, 5)), "zero_best10_days": st(zero_best(x, 10)),
           "best5_days": [str(d.date()) for d in x.nlargest(5).index],
           "best10_share_of_profit": round(float(x.nlargest(10).sum() / x.sum()), 3),
           "drop_2008": st(x[x.index.year != 2008])}
    drops = {int(y): st(x[x.index.year != y]) for y in sorted(set(x.index.year))}
    wy = min(drops, key=lambda y: drops[y]["mean_ann"])
    wt = min(drops, key=lambda y: drops[y]["t"])
    out["drop_each_year_worst_mean"] = {"year_dropped": wy, **drops[wy]}
    out["drop_each_year_worst_t"] = {"year_dropped": wt, **drops[wt]}
    ms = monthly_sum(x)
    out["top10_months_share_of_profit"] = round(float(ms.nlargest(10).sum() / ms.sum()), 3)
    out["top10_months"] = [f"{a}-{b:02d}" for a, b in ms.nlargest(10).index]
    out["months_positive_share"] = round(float((ms > 0).mean()), 3)
    return out


def quarters(x):
    n = len(x); q = n // 4; out = {}
    for i in range(4):
        part = x.iloc[i * q:(i + 1) * q] if i < 3 else x.iloc[3 * q:]
        out[f"Q{i + 1} {part.index[0].date()}..{part.index[-1].date()}"] = st(part)
    yr = x.groupby(x.index.year).sum()
    yr = yr[yr.index >= 2003]  # full years only
    X = np.vstack([np.ones(len(yr)), yr.index.values - yr.index.values.mean()]).T
    beta, res, *_ = np.linalg.lstsq(X, yr.values, rcond=None)
    resid = yr.values - X @ beta
    se = math.sqrt(resid @ resid / (len(yr) - 2) / ((X[:, 1] ** 2).sum()))
    out["annual_sum_trend_per_year"] = {"slope_pp_per_year": round(float(beta[1] * 100), 3), "t": round(float(beta[1] / se), 2),
                                        "years": "2003-2021"}
    return out


def zeros(syms):
    return pd.DataFrame(0.0, index=idx, columns=syms)


# ------------------------------------------------------------------ strategies
S = PX["SPY"]["aclose"]; I = PX["IEF"]["aclose"]; T = PX["TLT"]["aclose"]


def stock_weight(bond_close):
    is_me = FE == 1
    aS = S.where(is_me).ffill().shift(1).fillna(S.iloc[0])
    aB = bond_close.where(is_me).ffill().shift(1).fillna(bond_close.iloc[0])
    ws = 0.6 * S / aS; wb = 0.4 * bond_close / aB
    return ws / (ws + wb)


SW = stock_weight(I)


def h004_w(lag=0, sw=SW, bond="IEF"):
    """The lab's reading: hold over the last five sessions, deciding at the close before each."""
    sig = sw.shift(1 + lag)
    held = FE <= 5
    wn = zeros(["SPY", bond])
    wn[bond] = (held & (sig > 0.6)).astype(float)
    wn["SPY"] = (held & (sig < 0.6)).astype(float)
    return wn, wn.copy()


def h007_w(window=3, end_k=0, sym="TLT"):
    if end_k >= 0:
        held = (FE > end_k) & (FE <= end_k + window)
    else:  # window runs |end_k| sessions into the next month
        held = (FE <= window + end_k) | (FS <= -end_k)
    wn = zeros([sym]); wn[sym] = held.astype(float); wn.iloc[0] = 0.0
    return wn, wn.copy()


def tom_w():
    held = (FE == 1) | (FS <= 3)
    wn = zeros(["SPY"]); wn["SPY"] = held.astype(float); wn.iloc[0] = 0.0
    return wn, wn.copy()


def window_const(weights):
    held = FE <= 5
    wn = zeros(list(weights))
    for s, w in weights.items():
        wn[s] = held.astype(float) * w
    return wn, wn.copy()


R = {}
w4n, w4d = h004_w()
n4, g4 = run(w4n, w4d, ["SPY", "IEF"])
w7n, w7d = h007_w()
n7, g7 = run(w7n, w7d, ["TLT"])
wtn, wtd = tom_w()
ntom, _ = run(wtn, wtd, ["SPY"])

# ------------------------------------------------------------------ attack 1: costs
for name, (wn, wd, syms, net) in {"H004": (w4n, w4d, ["SPY", "IEF"], n4), "H007": (w7n, w7d, ["TLT"], n7)}.items():
    R.setdefault(name, {})["1_costs"] = {
        "base_1.5bp": st(net),
        "gross": st(run(wn, wd, syms, mult=0.0)[0]),
        "3x_4.5bp": st(run(wn, wd, syms, mult=3.0)[0]),
        "5x_7.5bp": st(run(wn, wd, syms, mult=5.0)[0]),
        "1.5bp_plus_1cent_per_share": st(run(wn, wd, syms, mult=1.0, cent=0.01)[0]),
        "5x_plus_1cent": st(run(wn, wd, syms, mult=5.0, cent=0.01)[0]),
        "breakeven_cost_bps_per_side": None,
    }
    # break-even per-side cost
    lo, hi = 0.0, 200.0
    for _ in range(50):
        mid = (lo + hi) / 2
        m = run(wn, wd, syms, mult=mid)[0].mean()
        lo, hi = (mid, hi) if m > 0 else (lo, mid)
    R[name]["1_costs"]["breakeven_cost_bps_per_side"] = round(lo * 1.5, 1)
    # one cent in bp, typical
    p = PX[syms[0]]["close"]
    R[name]["1_costs"]["one_cent_in_bp_first_last_median"] = [round(100 / p.iloc[0], 2), round(100 / p.iloc[-1], 2),
                                                              round(float((100 / p).median()), 2)]
R["H004"]["1_costs"]["turnover_note"] = "H004 pays two legs on every SPY<->IEF switch"

# ------------------------------------------------------------------ attack 2: timing
dn, dd = delay_one_auction(w4n, w4d, ["SPY", "IEF"])
R["H004"]["2_timing"] = {
    "base_decide_and_trade_at_same_close": st(n4),
    "trade_at_next_open_instead": st(run(dn, dd, ["SPY", "IEF"])[0]),
    "signal_1_close_stale": st(run(*h004_w(lag=1), ["SPY", "IEF"])[0]),
    "signal_2_closes_stale": st(run(*h004_w(lag=2), ["SPY", "IEF"])[0]),
    "signal_1_stale_and_next_open": st(run(*delay_one_auction(*h004_w(lag=1), ["SPY", "IEF"]), ["SPY", "IEF"])[0]),
}
dn7, dd7 = delay_one_auction(w7n, w7d, ["TLT"])
R["H007"]["2_timing"] = {
    "base": st(n7),
    "every_trade_one_auction_later_(enter_next_open,exit_first_open_of_new_month)": st(run(dn7, dd7, ["TLT"])[0]),
    "window_one_session_earlier_(exit_at_close_before_month_end)": st(run(*h007_w(end_k=1), ["TLT"])[0]),
    "window_one_session_later_(exit_at_close_of_first_session)": st(run(*h007_w(end_k=-1), ["TLT"])[0]),
}

# ------------------------------------------------------------------ attack 3: concentration
R["H004"]["3_concentration"] = concentration(n4)
R["H007"]["3_concentration"] = concentration(n7)

# ------------------------------------------------------------------ attack 4: simpler explanations
held4 = (w4n.sum(axis=1) > 0)
aI, _ = run(*window_const({"IEF": 1.0}), ["IEF"])
aS, _ = run(*window_const({"SPY": 1.0}), ["SPY"])
a64, _ = run(*window_const({"SPY": 0.6, "IEF": 0.4}), ["SPY", "IEF"])
R["H004"]["4a_unconditional"] = {
    "always_IEF_last5": st(aI), "always_SPY_last5": st(aS), "always_60_40_last5": st(a64),
    "H004_minus_IEF": paired(n4, aI, held4), "H004_minus_SPY": paired(n4, aS, held4),
    "H004_minus_60_40": paired(n4, a64, held4),
}
# 4b: split by asset held, with the forgone asset on the same sessions
inb = w4n["IEF"] > 0; ins = w4n["SPY"] > 0
gI = run(*window_const({"IEF": 1.0}), ["IEF"], mult=0)[1]
gS = run(*window_const({"SPY": 1.0}), ["SPY"], mult=0)[1]
tot = n4.sum()
R["H004"]["4b_by_asset"] = {
    "IEF_sessions": int(inb.sum()), "SPY_sessions": int(ins.sum()),
    "profit_share_IEF_sessions": round(float(n4[inb].sum() / tot), 3),
    "profit_share_SPY_sessions": round(float(n4[ins].sum() / tot), 3),
    "ann_contrib_IEF_branch": round(float(n4[inb].sum() / len(idx) * 252), 5),
    "ann_contrib_SPY_branch": round(float(n4[ins].sum() / len(idx) * 252), 5),
    "net_bp_per_session_IEF_held": round(float(n4[inb].mean() * 1e4), 2),
    "net_bp_per_session_SPY_held": round(float(n4[ins].mean() * 1e4), 2),
    "gross_bp_IEF_on_IEF_sessions": round(float(gI[inb].mean() * 1e4), 2),
    "gross_bp_SPY_on_IEF_sessions_(forgone)": round(float(gS[inb].mean() * 1e4), 2),
    "gross_bp_SPY_on_SPY_sessions": round(float(gS[ins].mean() * 1e4), 2),
    "gross_bp_IEF_on_SPY_sessions_(forgone)": round(float(gI[ins].mean() * 1e4), 2),
    "IEF_gross_bp_all_window_sessions": round(float(gI[FE <= 5].mean() * 1e4), 2),
    "SPY_gross_bp_all_window_sessions": round(float(gS[FE <= 5].mean() * 1e4), 2),
    "SPY_branch_ex_2008_profit_share": round(float(n4[ins & (idx.year != 2008)].sum() / n4[idx.year != 2008].sum()), 3),
    "profit_share_SPY_sessions_in_2008": round(float(n4[ins & (idx.year == 2008)].sum() / tot), 3),
}
# value of the choice per branch: held asset minus forgone asset, paired t on held sessions
d_b = (gI - gS)[inb]; d_s = (gS - gI)[ins]
R["H004"]["4b_by_asset"]["choice_value_IEF_branch_bp_t"] = [round(float(d_b.mean() * 1e4), 2), round(float(d_b.mean() / (d_b.std() / math.sqrt(len(d_b)))), 2)]
R["H004"]["4b_by_asset"]["choice_value_SPY_branch_bp_t"] = [round(float(d_s.mean() * 1e4), 2), round(float(d_s.mean() / (d_s.std() / math.sqrt(len(d_s)))), 2)]

# 4c: overlap with H007 and turn-of-month
w4tn, w4td = h004_w(sw=stock_weight(T), bond="TLT")
n4tlt, _ = run(w4tn, w4td, ["SPY", "TLT"])
both = (n4 != 0) & (n7 != 0)
D = pd.DataFrame({"H004": n4, "H007": n7, "TOM_SPY": ntom, "H004_TLT_neighbour": n4tlt})
M = D.apply(monthly)
last3 = FE <= 3
R["H004"]["4c_overlap"] = {
    "daily_corr_all_sessions": D.corr().round(3).to_dict(),
    "daily_corr_H004_H007_both_active": round(float(n4[both].corr(n7[both])), 3),
    "monthly_corr": M.corr().round(3).to_dict(),
    "share_of_H007_sessions_where_H004_holds_IEF": round(float((inb & last3).sum() / last3.sum()), 3),
    "share_of_H007_sessions_where_H004_holds_SPY": round(float((ins & last3).sum() / last3.sum()), 3),
    "share_of_H004_sessions_inside_H007_window": round(float((held4 & last3).sum() / held4.sum()), 3),
    "share_of_months_signal_says_bond": round(float((SW.shift(1)[FE == 5] > 0.6).mean()), 3),
}
# does the bond signal pick better TLT month-ends? H007 window return in bond-signal vs stock-signal months
sig_m = (SW.shift(1)[FE == 3] > 0.6)
sig_m.index = pd.MultiIndex.from_arrays([sig_m.index.year, sig_m.index.month])
m7 = monthly_sum(n7)
j = pd.concat([m7.rename("h7"), sig_m.rename("bond")], axis=1).dropna()
a, b = j.loc[j.bond == True, "h7"], j.loc[j.bond == False, "h7"]
R["H004"]["4c_overlap"]["H007_month_return_bond_signal_vs_stock_signal_pct"] = {
    "bond_signal_months": [round(float(a.mean() * 100), 3), int(len(a))],
    "stock_signal_months": [round(float(b.mean() * 100), 3), int(len(b))],
    "welch_t": round(float((a.mean() - b.mean()) / math.sqrt(a.var() / len(a) + b.var() / len(b))), 2)}
# regression of H004 monthly on H007 and TOM monthly
Y = M["H004"].values; Xm = np.column_stack([np.ones(len(M)), M["H007"].values, M["TOM_SPY"].values])
beta, *_ = np.linalg.lstsq(Xm, Y, rcond=None)
res = Y - Xm @ beta
R2 = 1 - res @ res / ((Y - Y.mean()) @ (Y - Y.mean()))
R["H004"]["4c_overlap"]["monthly_regression_H004_on_H007_TOM"] = {
    "alpha_pct_per_month": round(float(beta[0] * 100), 3), "beta_H007": round(float(beta[1]), 3),
    "beta_TOM": round(float(beta[2]), 3), "R2": round(float(R2), 3)}
R["H004"]["4c_overlap"]["H004_TLT_neighbour"] = st(n4tlt)
R["H007"]["4c_overlap"] = {"see": "H004 section 4c", "daily_corr_H007_TOM": round(float(n7.corr(ntom)), 3),
                          "monthly_corr_H007_TOM": round(float(M["H007"].corr(M["TOM_SPY"])), 3)}

# 4d: H007 position profile. Window of 3 sessions ending k sessions before month-end (k = 0 is H007).
prof = {}
for k in range(0, 19):
    wn, wd = h007_w(end_k=k)
    net, gross = run(wn, wd, ["TLT"])
    held = wn["TLT"] > 0
    s_ = st(net)
    prof[k] = {"net_mean_ann": s_["mean_ann"], "t": s_["t"], "gross_bp_per_held_session": round(float(gross[held].mean() * 1e4), 2)}
vals = np.array([prof[k]["net_mean_ann"] for k in prof])
tvals = np.array([prof[k]["t"] for k in prof])
# month-level paired test: last-3 excess vs the average 3-session block elsewhere in the same month
gT = run(*h007_w(window=40, end_k=0), ["TLT"], mult=0)[1]  # TLT gross excess on (nearly) every session
gT = gT.copy(); gT.iloc[0] = np.nan
key = [idx.year, idx.month]
endsum = gT[FE <= 3].groupby([idx[FE <= 3].year, idx[FE <= 3].month]).sum()
oth = gT[FE > 3].groupby([idx[FE > 3].year, idx[FE > 3].month]).mean() * 3
dm = (endsum - oth).dropna()
# first-of-month positions too (from the start)
prof_start = {}
for k in range(1, 19):
    held = (FS >= k) & (FS < k + 3)
    wn = zeros(["TLT"]); wn["TLT"] = held.astype(float); wn.iloc[0] = 0.0
    net, gross = run(wn, wn.copy(), ["TLT"])
    prof_start[k] = {"net_mean_ann": st(net)["mean_ann"], "t": st(net)["t"]}
other = vals[1:]
R["H007"]["4d_profile"] = {
    "window_ending_k_sessions_before_month_end": prof,
    "windows_starting_session_k_of_month": prof_start,
    "rank_of_k0_among_19": int((vals > vals[0]).sum() + 1),
    "k0_mean_vs_other_mean_sd": [round(float(vals[0]), 4), round(float(other.mean()), 4), round(float(other.std()), 4)],
    "count_other_positions_with_t_above_2": int((tvals[1:] > 2).sum()),
    "month_level_last3_minus_avg_other_block_pct": {"mean": round(float(dm.mean() * 100), 3),
                                                    "t": round(float(dm.mean() / (dm.std() / math.sqrt(len(dm)))), 2),
                                                    "months": int(len(dm))},
}
# 4e: rising- vs falling-yield years. No long-yield series is cached, so the proxy is the sign of TLT's
# price-only (not total-return) change over the calendar year: price down = long yields rose.
tp = PX["TLT"]["close"]
yr_ret = tp.groupby(tp.index.year).apply(lambda v: v.iloc[-1] / v.iloc[0] - 1)
rising = [int(y) for y in yr_ret.index if yr_ret[y] < 0]
falling = [int(y) for y in yr_ret.index if yr_ret[y] >= 0]
h7y = n7.groupby(n7.index.year).sum()
R["H007"]["4e_yield_regime"] = {
    "proxy": "TLT price-only return over the calendar year < 0 => rising long yields",
    "rising_years": rising, "falling_years": falling,
    "H007_mean_ann_rising_years": st(n7[n7.index.year.isin(rising)]),
    "H007_mean_ann_falling_years": st(n7[n7.index.year.isin(falling)]),
    "H007_sum_by_year_pct": {int(y): round(float(v * 100), 2) for y, v in h7y.items()},
    "TLT_price_return_by_year_pct": {int(y): round(float(v * 100), 1) for y, v in yr_ret.items()},
}
# same split by month: months in which TLT's price fell over the whole month (ex post)
mret = tp.groupby([tp.index.year, tp.index.month]).apply(lambda v: v.iloc[-1] / v.iloc[0] - 1)
jj = pd.concat([m7.rename("h7"), mret.rename("m")], axis=1).dropna()
R["H007"]["4e_yield_regime"]["H007_pct_per_month_when_TLT_month_down_vs_up"] = [
    round(float(jj.loc[jj.m < 0, "h7"].mean() * 100), 3), round(float(jj.loc[jj.m >= 0, "h7"].mean() * 100), 3)]

# ------------------------------------------------------------------ attack 5: decay
R["H004"]["5_decay"] = quarters(n4)
R["H007"]["5_decay"] = quarters(n7)

# ------------------------------------------------------------------ attack 7: implementation
dec = PX["SPY"].index[(PX["SPY"].index >= "2021-12-01")]
rnd = {}
for s in ["SPY", "IEF", "TLT"]:
    p = PX[s]["close"][dec]
    rnd[s] = {"dec2021_price_range": [round(float(p.min()), 2), round(float(p.max()), 2)]}
    for sleeve in [2500.0, 5000.0]:
        sh = np.floor(0.995 * sleeve / p.values + 1e-9)  # the live code's 0.5% cash buffer, whole shares
        idle = 1 - sh * p.values / sleeve
        rnd[s][f"sleeve_{int(sleeve)}"] = {"shares": [int(sh.min()), int(sh.max())],
                                           "idle_cash_pct_mean": round(float(idle.mean() * 100), 2),
                                           "idle_cash_pct_max": round(float(idle.max() * 100), 2),
                                           "one_share_as_pct_of_sleeve": round(float(p.mean() / sleeve * 100), 2)}
R["implementation_rounding"] = rnd

# near-close stand-in: how close to the 60% line are H004's decisions, and what does a stale quote do?
dec_sig = SW.shift(1)[FE <= 5].dropna()
drift = (dec_sig - 0.6).abs()
R["H004"]["7_stand_in"] = {"decisions": int(len(dec_sig)),
                           "share_within_0.10pt": round(float((drift < 0.001).mean()), 3),
                           "share_within_0.25pt": round(float((drift < 0.0025).mean()), 3),
                           "share_within_0.50pt": round(float((drift < 0.005).mean()), 3)}
# Monte Carlo: the decision uses a price 15-40 min before the close. Model the gap to the close as
# N(0, daily vol x sqrt(40/390)) for SPY and IEF independently (rolling 20-session close-to-close vol).
rS = S.pct_change(); rI = I.pct_change()
vS = rS.rolling(20, min_periods=10).std().bfill() * math.sqrt(40 / 390)
vI = rI.rolling(20, min_periods=10).std().bfill() * math.sqrt(40 / 390)
w_true = SW
flips, means = [], []
for _ in range(300):
    eS = rng.standard_normal(len(idx)) * vS.values; eI = rng.standard_normal(len(idx)) * vI.values
    # the stand-in prices are the close divided by (1 + gap); the weight moves by w(1-w)(gS - gI) to first order
    w_est = w_true - w_true * (1 - w_true) * (eS - eI)
    sig = w_est.shift(1); held = FE <= 5
    wn = zeros(["SPY", "IEF"])
    wn["IEF"] = (held & (sig > 0.6)).astype(float); wn["SPY"] = (held & (sig < 0.6)).astype(float)
    flips.append(float(((w_est > 0.6) != (w_true > 0.6))[FE.shift(-1).fillna(0).values <= 5].mean()))
    means.append(float(run(wn, wn.copy(), ["SPY", "IEF"])[0].mean() * 252))
R["H004"]["7_stand_in"]["mc_flip_rate_mean"] = round(float(np.mean(flips)), 4)
R["H004"]["7_stand_in"]["mc_mean_ann_avg_p5_p95"] = [round(float(np.mean(means)), 5), round(float(np.percentile(means, 5)), 5),
                                                    round(float(np.percentile(means, 95)), 5)]

# bond ETF pricing: ex-dividend sessions near the windows, and the March 2020 dislocation
R["H007"]["7_bond_etf"] = {
    "H007_return_2020_03_window_pct": round(float(n7["2020-03"].sum() * 100), 2),
    "H007_best_days": [str(d.date()) for d in n7.nlargest(5).index],
}


# ------------------------------------------------------------------ extra: where in the window the money is
def seg_split(sym, mask):
    r = B.run("x", *window_const({sym: 1.0}), [sym], idx, cost=0.0)
    return None
for sym in ["TLT", "SPY", "IEF"]:
    px = PX[sym]; ni, dy = B.segment_returns(px, idx); ni = ni.fillna(0.0)
    rf = B.rf_series(idx); cal = pd.Series(idx, index=idx).diff().dt.days
    acc = (rf.shift(1) * cal / 360.0).fillna(0.0)
    exn = ni - acc
    tab = {}
    for name, m in [(f"from_end_{k}", FE == k) for k in range(1, 7)] + [(f"from_start_{k}", FS == k) for k in range(1, 4)]:
        tot_ = (1 + exn[m]) * (1 + dy[m]) - 1
        tab[name] = {"night_bp": round(float(exn[m].mean() * 1e4), 2), "day_bp": round(float(dy[m].mean() * 1e4), 2),
                     "session_bp": round(float(tot_.mean() * 1e4), 2),
                     "t": round(float(tot_.mean() / (tot_.std() / math.sqrt(m.sum()))), 2)}
    R.setdefault("session_profile_gross_excess", {})[sym] = tab
# share of H007 net profit earned on the month-end session alone
R["H007"]["share_of_profit_on_last_session"] = round(float(n7[FE == 1].sum() / n7.sum()), 3)
R["H007"]["share_of_profit_month_end_night_segment"] = None
# H004: SPY branch split by session position
for k in range(1, 6):
    m = (FE == k)
    R["H004"].setdefault("profit_share_by_from_end", {})[k] = round(float(n4[m].sum() / n4.sum()), 3)

print(json.dumps(R, indent=1, default=str))
json.dump(R, open(OUT, "w"), indent=1, default=str)
print("saved", OUT)
