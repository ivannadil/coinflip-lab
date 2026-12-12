"""The reel's stacking recipe, run on signals that are worthless by construction.

Recipe (from the reel's caption): 1. find signals that work a little on their own (Sharpe about 0.6 or more);
2. make sure they don't move together; 3. size them (equal risk) and stack them.

Every signal here is a coin flip: a random on/off switch on one of the lab's 21 funds, long or in cash
(long-only, no leverage, as the lab trades), 1.5 bp per switch. No signal can know the future, so any Sharpe the
stack shows above plain diversification is luck plus selection.

Data: the lab's own cached daily files, pre-lockbox only (to 2021-12-31). Pick window 2007-04-12 to 2014-06-30,
"after" window 2014-07-01 to 2021-12-31 (the recipe never sees it). No trial is recorded: nothing here is a rule.
"""
import gzip
import sys
from pathlib import Path

import numpy as np
import pandas as pd

LAB = Path.home() / "coinflip-lab"
FUNDS = ["DIA", "EEM", "EFA", "GLD", "HYG", "IEF", "IWM", "LQD", "QQQ", "SHY", "SPY", "TLT",
         "XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
START, SPLIT, END = "2007-04-12", "2014-07-01", "2021-12-31"
COST = 1.5e-4          # per switch, the lab's fund cost
M = 2000               # coin-flip signals per run
KEEP_SHARPE = 0.6      # "works a little on its own"
AVG_CORR = 0.13        # "doesn't move together": the reel's own average
MAX_CORR = 0.50        # and no pair above this
N_STACK = 23           # the reel's count
SEEDS = 20
TWINS = 500


def load(sym):
    with gzip.open(LAB / "data/cache/daily" / f"{sym}.csv.gz", "rt") as f:
        d = pd.read_csv(f, usecols=["date", "adj_close", "close"], parse_dates=["date"]).set_index("date")
    return d


px = pd.DataFrame({s: load(s)["adj_close"] for s in FUNDS}).dropna()
px = px.loc[(px.index >= pd.Timestamp(START) - pd.Timedelta(days=10)) & (px.index <= END)]
irx = load("_IRX")["close"].reindex(px.index).ffill()
ret = px.pct_change()
cash = (irx.shift(1) / 100.0 / 252.0)
xs = ret.sub(cash, axis=0).loc[START:END]          # each fund's daily return over T-bills
dates = xs.index
n_days = len(dates)
is_pick = np.asarray(dates < pd.Timestamp(SPLIT))
X = xs.to_numpy()                                   # days x funds


def sharpe(r):
    s = r.std()
    return np.nan if s == 0 else r.mean() / s * np.sqrt(252)


def months_green(r, idx):
    m = pd.Series(r, index=idx).groupby([idx.year, idx.month]).sum()
    return (m > 0).mean(), len(m)


def signals(rng):
    """M random on/off switches: fund, average on-spell and off-spell lengths 5 to 60 sessions."""
    fund = rng.integers(0, len(FUNDS), M)
    l_on = rng.uniform(5, 60, M)
    l_off = rng.uniform(5, 60, M)
    pos = np.zeros((n_days, M))
    state = rng.random(M) < l_on / (l_on + l_off)
    u = rng.random((n_days, M))
    for t in range(n_days):
        pos[t] = state
        flip = np.where(state, u[t] < 1 / l_on, u[t] < 1 / l_off)
        state = np.where(flip, ~state, state)
    return fund, pos


def stream(fund, pos):
    """Position decided at the close of day t-1 earns day t; 1.5 bp per switch."""
    held = np.vstack([np.zeros((1, pos.shape[1])), pos[:-1]])
    switches = np.abs(np.diff(np.vstack([np.zeros((1, pos.shape[1])), held]), axis=0))
    return held * X[:, fund] - COST * switches


def recipe(r_pick):
    """Steps 1 and 2: keep Sharpe >= 0.6 in the pick window, then, best first, add each one whose average
    correlation with those already picked is at most 0.13 and whose highest is below 0.50."""
    sr = np.array([sharpe(r_pick[:, j]) for j in range(r_pick.shape[1])])
    cand = [j for j in np.argsort(-np.nan_to_num(sr, nan=-9)) if sr[j] >= KEEP_SHARPE]
    corr = np.corrcoef(r_pick[:, cand].T)
    picked = []
    for i, j in enumerate(cand):
        cs = [corr[i, cand.index(k)] for k in picked]
        if not cs or (np.mean(cs) <= AVG_CORR and max(cs) < MAX_CORR):
            picked.append(j)
        if len(picked) == N_STACK:
            break
    return picked, sr, len(cand)


def stack(r, cols, w):
    return (r[:, cols] * w).sum(axis=1) / len(cols)


def avg_corr(r, cols):
    c = np.corrcoef(r[:, cols].T)
    return c[np.triu_indices(len(cols), 1)].mean()


rows, twin_rows = [], []
for seed in range(SEEDS):
    rng = np.random.default_rng(1000 + seed)
    fund, pos = signals(rng)
    R = stream(fund, pos)
    picked, sr, n_keep = recipe(R[is_pick])
    if len(picked) < N_STACK:
        print("seed", seed, "only", len(picked), "picked"); continue
    vol = R[is_pick][:, picked].std(axis=0)
    w = (vol.mean() / vol)                      # step 3: equal risk, sized on the pick window only
    rec = {"seed": seed, "kept_06": n_keep}
    for n in (1, 5, 10, 23):
        cols, ww = picked[:n], w[:n]
        rec[f"pick_{n}"] = sharpe(stack(R[is_pick], cols, ww))
        rec[f"after_{n}"] = sharpe(stack(R[~is_pick], cols, ww))
    rec["corr_pick"] = avg_corr(R[is_pick], picked)
    rec["corr_after"] = avg_corr(R[~is_pick], picked)
    s23 = stack(R, picked, w)
    rec["green_pick"], rec["months_pick"] = months_green(s23[is_pick], dates[is_pick])
    rec["green_after"], rec["months_after"] = months_green(s23[~is_pick], dates[~is_pick])
    # the same recipe with step 1 and 2 skipped: 23 coin flips taken as they come (plain diversification)
    plain = rng.choice(M, N_STACK, replace=False)
    pv = R[is_pick][:, plain].std(axis=0)
    pw = pv.mean() / pv
    rec["plain_pick"] = sharpe(stack(R[is_pick], plain, pw))
    rec["plain_after"] = sharpe(stack(R[~is_pick], plain, pw))
    # the lab's twin test for the 23-stack, in each window: each signal's on/off pattern shifted in time
    if len(twin_rows) < 10:
        for win, mask in (("pick", is_pick), ("after", ~is_pick)):
            Xw = X[mask]
            P = pos[mask][:, picked]
            actual = sharpe(stack(R[mask], picked, w))
            tw = []
            for _ in range(TWINS):
                sh = rng.integers(20, mask.sum() - 20, N_STACK)
                Ps = np.column_stack([np.roll(P[:, k], sh[k]) for k in range(N_STACK)])
                held = np.vstack([np.zeros((1, N_STACK)), Ps[:-1]])
                sw = np.abs(np.diff(np.vstack([np.zeros((1, N_STACK)), held]), axis=0))
                Rt = held * Xw[:, fund[picked]] - COST * sw
                tw.append(sharpe((Rt * w).sum(axis=1) / N_STACK))
            tw = np.array(tw)
            twin_rows.append({"seed": seed, "window": win, "stack": actual, "twins_median": np.median(tw),
                              "p_twins": (tw >= actual).mean()})
    rows.append(rec)

df = pd.DataFrame(rows)
pd.set_option("display.width", 200)
print(f"days {n_days}: pick window {is_pick.sum()} sessions ({dates[0].date()} to {dates[is_pick][-1].date()}), "
      f"after window {(~is_pick).sum()} ({dates[~is_pick][0].date()} to {dates[-1].date()})")
print(df.round(2).to_string(index=False))
print("\nMEDIANS over", len(df), "runs")
print(df.median(numeric_only=True).round(2).to_string())
print("\nTWIN TEST (first 5 runs)")
print(pd.DataFrame(twin_rows).round(3).to_string(index=False))

# context: the funds' own Sharpe in each window, and SPY over the stock gates' pre-lockbox span
for name, mask in (("pick", is_pick), ("after", ~is_pick)):
    print(name, "fund Sharpes:", {s: round(sharpe(X[mask][:, i]), 2) for i, s in enumerate(FUNDS)})
spy = xs["SPY"].loc["2016-04-01":"2021-12-31"]
yrs = len(spy) / 252
print(f"\nSPY over 2016-04 to 2021-12: excess {spy.mean()*252:.2%}/yr, Sharpe {sharpe(spy.to_numpy()):.2f}, "
      f"t about {sharpe(spy.to_numpy()) * np.sqrt(yrs):.2f} over {yrs:.2f} years")
