"""Red team of D09, step 2 (pre-lockbox only: 2016-01-04 .. 2021-12-31). PAPER research.

From step 1's arrays (the rule's own positions on the lab's panel), with simple close-to-close arithmetic:
  A. concentration by stock, sector, year and month (net P&L and the edge over same-volatility stocks);
  B. where in the ten-session hold the edge sits (matters for late entries: the bot's first day, outage days);
  C. the engine's constant weights against a book that holds its shares (no free daily rebalancing);
  D. how close the picks are (gap between the second pick and the next stock) and how often small price
     differences (1 to 20 bp) change the book, re-running the whole selection path;
  E. how much the funds' and stocks' opening prices differ between sources (the official open the backtest uses
     against the first trade), and whether that changes the picks.
Writes step2_results.json next to this file.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from qlab.stocks import rules
from qlab.stocks.panel import SECTOR_FUNDS, build_stock_panel

HERE = Path(__file__).resolve().parent
TD = 252
HOLD, PICKS, SIZE = 10, 2, 0.05
STARTS = {"round1": "2016-04-01", "round2": "2020-01-02"}
ENDS = {"round1": "2019-12-31", "round2": "2021-12-31"}


def load():
    z = np.load(HERE / "step1_arrays.npz", allow_pickle=False)
    a = {k: z[k] for k in z.files}
    a["days"] = pd.DatetimeIndex(a["days"].astype("datetime64[ns]"))
    return a


def selection_path(score: np.ndarray, eligible: np.ndarray, names_rank: np.ndarray):
    """The rule's loop (qlab.stocks.rules._ResidualReversal.weights) on a given score: N, picks per day, and the
    candidates each day (eligible and not held with a later exit)."""
    D, K = score.shape
    exit_at = np.full(K, -1, dtype=np.int64)
    N = np.zeros((D, K))
    picks_by_day, cand_by_day = [], []
    for d in range(D):
        later = exit_at > d
        cand = eligible[d] & ~later
        idx = np.flatnonzero(cand)
        if len(idx):
            order = np.lexsort((names_rank[idx], score[d, idx]))
            picks = idx[order[:PICKS]]
        else:
            picks = idx
        pick_mask = np.zeros(K, dtype=bool)
        pick_mask[picks] = True
        due = exit_at == d
        exit_at[due & ~pick_mask] = -1
        exit_at[pick_mask] = d + HOLD
        N[d] = np.where(exit_at > d, SIZE, 0.0)
        picks_by_day.append(picks)
        cand_by_day.append(idx)
    return N, picks_by_day, cand_by_day


def trades_from(N: np.ndarray):
    """Runs of consecutive held nights: (key, entry day e, last held night x); the trade earns days e+1 .. x+1."""
    held = N > 0
    D, K = held.shape
    out = []
    for k in range(K):
        h = held[:, k]
        if not h.any():
            continue
        starts = np.flatnonzero(h & ~np.r_[False, h[:-1]])
        ends = np.flatnonzero(h & ~np.r_[h[1:], False])
        out += [(k, int(s), int(e)) for s, e in zip(starts, ends)]
    return out


def main():
    a = load()
    days, keys = a["days"], a["keys"]
    D, K = a["N"].shape
    N = a["N"]
    rC = (1.0 + a["night"]) * (a["C"] / a["O"]) - 1.0
    rC = np.where(np.isfinite(rC), rC, 0.0)
    rfn = a["rf_night"]
    xs = rC - rfn[:, None]                                # excess over cash, close to close
    rest = a["rest_rate"]
    extra = 0.35e-4
    side = np.maximum(rest, 0.15e-4) + 0.0 if False else rest  # rest_rate already holds max(floor, half) + extra
    q = a["q"]
    U = a["U"]
    sector = a["sector"].astype(int)
    out = {"note": "PAPER research, pre-lockbox (2016-2021); close-to-close arithmetic on the rule's own positions."}

    # check the selection loop against the rule's own N (same eligible and score as the class)
    names_rank = np.argsort(np.argsort(keys.astype(object), kind="stable"), kind="stable")
    score = np.where(np.isfinite(a["e"]), a["e"], np.inf)
    elig = a["eligible"].astype(bool) & np.isfinite(a["e"])
    N0, picks0, cand0 = selection_path(score, elig, names_rank)
    out["selection_loop_matches_rule"] = bool(np.array_equal(N0 > 0, N > 0))

    # ------------------------------------------------------------------ the scored books (start flat)
    def scored_book(name):
        a0 = int(np.searchsorted(days, pd.Timestamp(STARTS[name])))
        z0 = int(np.searchsorted(days, pd.Timestamp(ENDS[name]), side="right"))
        Nb = N.copy()
        for k, e, x in trades_from(N):
            if e < a0 <= x:                             # carried into the stretch: left out until sold
                Nb[a0:x + 1, k] = 0.0
        Nb[:a0] = 0.0
        return Nb, a0, z0

    # quintile benchmark: equal-weight return of universe keys in each volatility quintile, each day
    qb = np.full((D, 6), np.nan)
    for d in range(D):
        for lvl in range(1, 6):
            m = (q[d] == lvl) & (U[d] == 1) & np.isfinite(a["C"][d]) & (a["O"][d] > 0)
            if m.any():
                qb[d, lvl] = xs[d, m].mean()
    res = {}
    for name in ("round1", "round2"):
        Nb, a0, z0 = scored_book(name)
        rng_days = slice(a0, z0)
        prevN = np.vstack([np.zeros((1, K)), Nb[:-1]])
        gross_kd = prevN * xs                               # held through the session
        dN = np.abs(Nb - prevN)
        cost_kd = dN * rest                                 # booked at the close where it trades
        net_kd = gross_kd - np.vstack([np.zeros((1, K)), cost_kd[:-1]])
        daily = net_kd.sum(axis=1)[rng_days]
        r = {"mean_annual_held_through_session": float(daily.mean() * TD)}
        pub = pd.read_csv(HERE.parent / f"{name}_daily.csv", index_col=0, parse_dates=True)
        pub = pub["D05.n3" if name == "round1" else "D09"]
        r["engine_mean_annual"] = float(pub.mean() * TD)
        r["bar_compounding_artifact_annual"] = r["engine_mean_annual"] - r["mean_annual_held_through_session"]
        # ---------------------------------------------------------- A. concentration
        sl = net_kd[rng_days]
        pnl_key = pd.Series(sl.sum(axis=0), index=keys)
        tot = float(pnl_key.sum())
        r["net_pnl_sum"] = tot
        top = pnl_key.sort_values(ascending=False)
        r["top5_keys"] = [[k, float(v)] for k, v in top.head(5).items()]
        r["top5_share"] = float(top.head(5).sum() / tot)
        r["top10_share"] = float(top.head(10).sum() / tot)
        r["bottom5_keys"] = [[k, float(v)] for k, v in top.tail(5).items()]
        r["without_top5_keys_mean_annual"] = float((tot - top.head(5).sum()) / (z0 - a0) * TD)
        # the edge over same-volatility stocks (quintile at entry), by key and by sector
        edge_kd = np.zeros((D, K))
        sector_at_entry = np.full((D, K), -1)
        trades = [t for t in trades_from(Nb) if t[1] < z0]
        prof = np.zeros(16)
        prof_n = np.zeros(16)
        night1, day1, n1 = 0.0, 0.0, 0
        qnight = np.full((D, 6), np.nan)
        qday = np.full((D, 6), np.nan)
        dayr = np.where(a["O"] > 0, a["C"] / a["O"] - 1.0, np.nan)
        for d in range(D):
            for lvl in range(1, 6):
                m = (q[d] == lvl) & (U[d] == 1) & np.isfinite(dayr[d]) & np.isfinite(a["night"][d])
                if m.any():
                    qnight[d, lvl] = a["night"][d, m].mean()
                    qday[d, lvl] = dayr[d, m].mean()
        for k, e, x in trades:
            lvl = int(q[e, k])
            if lvl == 0:
                continue
            for d in range(e + 1, min(x + 2, D)):
                if np.isfinite(qb[d, lvl]):
                    edge_kd[d, k] += SIZE * (xs[d, k] - qb[d, lvl])
                sector_at_entry[d, k] = sector[e, k]
            for j in range(1, 16):
                d = e + j
                if d < D and np.isfinite(qb[d, lvl]):
                    prof[j] += xs[d, k] - qb[d, lvl]
                    prof_n[j] += 1
            d = e + 1
            if d < D and np.isfinite(qnight[d, lvl]) and np.isfinite(a["night"][d, k]) and np.isfinite(dayr[d, k]):
                night1 += a["night"][d, k] - qnight[d, lvl]
                day1 += dayr[d, k] - qday[d, lvl]
                n1 += 1
        el = edge_kd[rng_days]
        r["edge_over_quintile_mean_annual"] = float(el.sum(axis=1).mean() * TD)
        ek = pd.Series(el.sum(axis=0), index=keys).sort_values(ascending=False)
        etot = float(ek.sum())
        r["edge_top5_keys"] = [[k, float(v)] for k, v in ek.head(5).items()]
        r["edge_top5_share"] = float(ek.head(5).sum() / etot) if etot > 0 else None
        r["edge_without_top5_keys_mean_annual"] = float((etot - ek.head(5).sum()) / (z0 - a0) * TD)
        sec = sector_at_entry[rng_days]
        by_sec, by_sec_edge, by_sec_days = {}, {}, {}
        for s in range(9):
            m = sec == s
            by_sec[SECTOR_FUNDS[s]] = float((sl * m).sum())
            by_sec_edge[SECTOR_FUNDS[s]] = float((el * m).sum())
            by_sec_days[SECTOR_FUNDS[s]] = float((prevN[rng_days] * m).sum() / SIZE)
        r["net_pnl_by_sector"] = by_sec
        r["edge_by_sector"] = by_sec_edge
        r["position_days_by_sector"] = by_sec_days
        best_sec = max(by_sec_edge, key=by_sec_edge.get)
        r["edge_without_best_sector_mean_annual"] = float((etot - by_sec_edge[best_sec]) / (z0 - a0) * TD)
        r["edge_best_sector"] = best_sec
        ed = pd.Series(el.sum(axis=1), index=days[rng_days])
        r["edge_by_year_annual"] = {int(y): float(g.mean() * TD) for y, g in ed.groupby(ed.index.year)}
        em = ed.groupby(ed.index.to_period("M")).sum()
        r["edge_months_positive_share"] = float((em > 0).mean())
        r["edge_best3_months"] = [[str(p), float(v)] for p, v in em.sort_values(ascending=False).head(3).items()]
        r["edge_best3_months_share"] = float(em.sort_values(ascending=False).head(3).sum() / em.sum()) if em.sum() > 0 else None
        # ---------------------------------------------------------- B. the edge by session of the hold
        r["edge_by_hold_session_bp"] = {int(j): float(prof[j] / prof_n[j] * 1e4) for j in range(1, 16) if prof_n[j]}
        r["edge_first_night_bp"] = float(night1 / n1 * 1e4) if n1 else None
        r["edge_first_day_bp"] = float(day1 / n1 * 1e4) if n1 else None
        r["trades_profiled"] = int(prof_n[1])
        # ---------------------------------------------------------- C. a book that holds its shares
        h = np.zeros(K)
        cash, eq = 1.0, 1.0
        rets = []
        for d in range(a0, z0):
            if d > a0:
                h = h * (1.0 + rC[d])
                cash = cash * (1.0 + rfn[d])
                new_eq = h.sum() + cash
                rets.append(new_eq / eq - 1.0 - rfn[d])
                eq = new_eq
            sell = (h > 0) & (Nb[d] <= 0)
            cash += float((h[sell] * (1.0 - rest[d, sell])).sum())
            h[sell] = 0.0
            buy = (h <= 0) & (Nb[d] > 0)
            spend = SIZE * eq
            h[buy] = spend
            cash -= float((spend * (1.0 + rest[d, buy])).sum())
            eq = h.sum() + cash
        rets = np.array(rets)
        r["buy_and_hold_book_mean_annual"] = float(rets.mean() * TD)
        r["free_daily_rebalancing_artifact_annual"] = r["mean_annual_held_through_session"] - r["buy_and_hold_book_mean_annual"]
        r["engine_minus_buy_and_hold_annual"] = r["engine_mean_annual"] - r["buy_and_hold_book_mean_annual"]
        # ---------------------------------------------------------- one session late, every entry
        late = np.zeros_like(Nb)
        late[1:] = Nb[:-1]
        late = np.where(U == 1, late, np.where(Nb > 0, late, late))        # entering needs the universe; ignored
        prevL = np.vstack([np.zeros((1, K)), late[:-1]])
        dL = np.abs(late - prevL)
        netL = prevL * xs - np.vstack([np.zeros((1, K)), (dL * rest)[:-1]])
        r["one_session_late_mean_annual"] = float(netL.sum(axis=1)[rng_days].mean() * TD)
        res[name] = r
    out["rounds"] = res

    # ------------------------------------------------------------------ D. how close the picks are
    gaps = []
    for d in range(D):
        idx = cand0[d]
        if len(idx) >= 3:
            s = np.sort(score[d, idx])
            gaps.append(s[2] - s[1])
    gaps = np.array(gaps)
    out["gap_second_pick_to_next_bp"] = {"median": float(np.median(gaps) * 1e4),
                                         "p10": float(np.percentile(gaps, 10) * 1e4),
                                         "share_below_5bp": float((gaps < 5e-4).mean()),
                                         "share_below_20bp": float((gaps < 20e-4).mean())}
    pert = {}
    rngp = np.random.default_rng(17)
    held0 = N0 > 0
    a2 = int(np.searchsorted(days, pd.Timestamp("2020-01-02")))
    a1 = int(np.searchsorted(days, pd.Timestamp("2016-04-01")))
    prev0 = np.vstack([np.zeros((1, K)), N0[:-1]])
    base_daily = (prev0 * xs).sum(axis=1)
    for sigma_bp in (1, 5, 10, 20):
        overlaps, dmeans, pick_change = [], [], []
        for rep in range(10):
            noisy = score + rngp.normal(0.0, sigma_bp * 1e-4, size=score.shape)
            Np, picksp, _ = selection_path(noisy, elig, names_rank)
            hp = Np > 0
            both = (hp & held0)[a1:].sum()
            overlaps.append(float(both / held0[a1:].sum()))
            prevp = np.vstack([np.zeros((1, K)), Np[:-1]])
            dmeans.append(float(((prevp * xs).sum(axis=1) - base_daily)[a1:].mean() * TD))
            ch = np.mean([set(p.tolist()) != set(q0.tolist()) for p, q0 in zip(picksp[a1:], picks0[a1:])])
            pick_change.append(float(ch))
        pert[sigma_bp] = {"position_day_overlap_mean": float(np.mean(overlaps)),
                          "share_of_days_picks_differ": float(np.mean(pick_change)),
                          "gross_mean_change_annual_mean": float(np.mean(dmeans)),
                          "gross_mean_change_annual_sd": float(np.std(dmeans, ddof=1))}
    out["price_noise_on_the_whole_path"] = pert

    # ------------------------------------------------------------------ E. opening prices by source
    panel = build_stock_panel("2016-04-01", "2021-12-31", history_from="2016-01-04")
    fund_gap = {}
    for f in SECTOR_FUNDS:
        ref = panel.ref[f]
        first = ref.o[:, 0]
        with np.errstate(all="ignore"):
            g = np.log(first / ref.O)
        g = g[np.isfinite(g)]
        fund_gap[f] = {"median_abs_bp": float(np.median(np.abs(g)) * 1e4), "p99_abs_bp": float(np.percentile(np.abs(g), 99) * 1e4),
                       "share_over_10bp": float((np.abs(g) > 1e-3).mean())}
    out["fund_first_trade_vs_official_open"] = fund_gap
    with np.errstate(all="ignore"):
        sg = np.log(panel.o[:, 0, :] / panel.O)
    held_days = (np.vstack([np.zeros((1, K)), N[:-1]]) > 0) | (N > 0)
    sgu = sg[(panel.U == 1) & np.isfinite(sg)]
    out["stock_first_trade_vs_official_open_universe"] = {"median_abs_bp": float(np.median(np.abs(sgu)) * 1e4),
                                                         "p90_abs_bp": float(np.percentile(np.abs(sgu), 90) * 1e4),
                                                         "p99_abs_bp": float(np.percentile(np.abs(sgu), 99) * 1e4)}
    # picks with today's open taken from the first trade (stocks and funds) instead of the official open
    last_bar = panel.close_bars() - 1
    P = rules.last_trade_by(panel.c, last_bar)
    n_f, O_f, C_f, P_f = rules._fund_arrays(panel, last_bar)
    first_f = np.column_stack([panel.ref[f].o[:, 0] for f in SECTOR_FUNDS])
    O_today_f = np.where(np.isfinite(first_f), first_f, O_f)
    O_today_s = np.where(np.isfinite(panel.o[:, 0, :]), panel.o[:, 0, :], panel.O)
    earlier = rules._ratio(panel.C, panel.O) - 1.0
    earlier_f = rules._ratio(C_f, O_f) - 1.0
    lag = rules.lag_product(earlier, 4)
    lag_f = rules.lag_product(earlier_f, 4)
    for label, (Os, Of) in {"funds_only": (panel.O, O_today_f), "stocks_and_funds": (O_today_s, O_today_f)}.items():
        R = (1.0 + rules._ratio(P, Os) - 1.0) * lag - 1.0
        R_f = (1.0 + rules._ratio(P_f, Of) - 1.0) * lag_f - 1.0
        e2 = R - a["beta"] * rules._gather(R_f, panel.sector)
        s2 = np.where(np.isfinite(e2), e2, np.inf)
        el2 = elig & np.isfinite(e2)
        N2, picks2, _ = selection_path(s2, el2, names_rank)
        h2 = N2 > 0
        prev2 = np.vstack([np.zeros((1, K)), N2[:-1]])
        out[f"open_from_first_trade_{label}"] = {
            "position_day_overlap": float((h2 & held0)[a1:].sum() / held0[a1:].sum()),
            "share_of_days_picks_differ": float(np.mean([set(p.tolist()) != set(q0.tolist())
                                                         for p, q0 in zip(picks2[a1:], picks0[a1:])])),
            "gross_mean_change_annual": float(((prev2 * xs).sum(axis=1) - base_daily)[a1:].mean() * TD)}
    (HERE / "step2_results.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, indent=1, default=str)[:6000])


if __name__ == "__main__":
    main()
