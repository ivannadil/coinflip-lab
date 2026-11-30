"""Red team of D09, step 1 (pre-lockbox only: every date is on or before 2021-12-31). PAPER research.

Builds the research panel 2016-01-04 .. 2021-12-31 with the lab's own code, runs D09's rule (the class and params of
config/stockbot.yaml), re-scores round 1 (2016-04-01 .. 2019-12-31) and round 2 (2020-01-02 .. 2021-12-31) as the
league runner does, and then keeps what the published reports do not show:
  - every coin-flip twin's daily series (same seed and count as the league), so the twins' betas and alphas can be
    compared with the rule's;
  - the rule's and the twins' picks' volatility and market beta at entry (is the "same riskiness" match tight?);
  - the rule at three times the cost, and with every fill one cent worse;
  - arrays for step 2 (positions, prices, scores), saved to step1_arrays.npz.
Nothing after 2021-12-31 is loaded. Writes step1_results.json next to this file.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from qlab.research.league4 import start_flat
from qlab.stocks import engine, rules, twins
from qlab.stocks.costs import StockCostModel
from qlab.stocks.metrics import alpha_beta, summarize
from qlab.stocks.panel import build_stock_panel
from qlab.backtest import stats

HERE = Path(__file__).resolve().parent
REP = HERE.parent
TD = 252
PARAMS = {"bar_minutes": 30, "component": "trading_hours", "signal": "residual", "formation_sessions": 5,
          "hold_sessions": 10, "picks_per_session": 2, "max_positions": 20, "beta_window": 120,
          "beta_min_sessions": 80}
END = "2021-12-31"
ROUNDS = {"round1": ("2016-04-01", "2019-12-31", REP / "round1_runs" / "half_spread_bps_stocks.snapshot.json"),
          "round2": ("2020-01-02", "2021-12-31", REP / "round2_runs" / "half_spread_bps_stocks.snapshot.json")}
N_TWINS = 500


def rolling_beta(r: np.ndarray, m: np.ndarray, window: int = 60, min_obs: int = 40) -> np.ndarray:
    """D x K: OLS slope of r on m over the `window` sessions before each day (earlier days only)."""
    D, K = r.shape
    mm = np.broadcast_to(m[:, None], (D, K))
    ok = np.isfinite(r) & np.isfinite(mm)
    x = np.where(ok, mm, 0.0)
    y = np.where(ok, r, 0.0)
    c = {name: np.zeros((D + 1, K)) for name in ("n", "x", "y", "xx", "xy")}
    np.cumsum(ok, axis=0, out=c["n"][1:])
    np.cumsum(x, axis=0, out=c["x"][1:])
    np.cumsum(y, axis=0, out=c["y"][1:])
    np.cumsum(x * x, axis=0, out=c["xx"][1:])
    np.cumsum(x * y, axis=0, out=c["xy"][1:])
    hi = np.arange(D)
    lo = np.maximum(hi - window, 0)
    s = {k: v[hi] - v[lo] for k, v in c.items()}
    with np.errstate(all="ignore"):
        cov = s["xy"] - s["x"] * s["y"] / s["n"]
        var = s["xx"] - s["x"] ** 2 / s["n"]
        b = cov / var
    b[s["n"] < min_obs] = np.nan
    return b


def main():
    out = {"note": "PAPER research, pre-lockbox only (panel ends 2021-12-31)."}
    t0 = time.time()
    panel = build_stock_panel("2016-04-01", END, history_from="2016-01-04")
    out["panel_build_seconds"] = round(time.time() - t0, 1)
    D, B, K = panel.o.shape
    out["panel_shape"] = [D, B, K]
    rule = rules.make("trading_hours_residual_reversal", PARAMS)
    t1 = time.time()
    W, N = rule.weights(panel.for_rules())
    out["rule_seconds"] = round(time.time() - t1, 1)
    days = panel.days
    keys = np.array(panel.keys, dtype=object)

    # ------------------------------------------------------------------ the rule's own intermediate arrays
    last_bar = panel.close_bars() - 1
    P = rules.last_trade_by(panel.c, last_bar)
    n_f, O_f, C_f, P_f = rules._fund_arrays(panel, last_bar)
    r = rules.daily_returns(panel.night, panel.O, panel.C)
    r_f = rules.daily_returns(n_f, O_f, C_f)
    beta = rules.monthly_betas(panel, r, r_f, PARAMS["beta_window"], PARAMS["beta_min_sessions"])
    R, R_f = rule._formation(panel, P, P_f, n_f, O_f, C_f)
    e = R - beta * rules._gather(R_f, panel.sector)
    eligible = ((panel.U == 1) & (panel.sector >= 0) & (panel.sector <= 8) & np.isfinite(beta) & np.isfinite(e))
    vol = twins.volatility(panel)
    qfull = twins.vol_quintiles(panel, vol)
    spy = panel.ref["SPY"]
    spy_tot = (1.0 + spy.night) * (1.0 + spy.day) - 1.0
    beta60 = rolling_beta(r, spy_tot)

    # ------------------------------------------------------------------ the two rounds, as the league scores them
    sub = {}
    for name, (a_day, z_day, snap) in ROUNDS.items():
        a = int(np.searchsorted(days, pd.Timestamp(a_day)))
        z = int(np.searchsorted(days, pd.Timestamp(z_day), side="right"))
        costs = StockCostModel.measured(snap, open_rule="rest_like_close")
        W2, N2, dropped = start_flat(W, N, panel, a)
        scored = panel.slice_days(a, z)
        Ws, Ns = W2[a:z], N2[a:z]
        res = engine.run(Ws, Ns, scored, costs)
        m = summarize(res)
        x = res.daily_excess
        pub_col = "D05.n3" if name == "round1" else "D09"
        pub = pd.read_csv(REP / f"{name}_daily.csv", index_col=0, parse_dates=True)[pub_col]
        both = pd.concat([x, pub], axis=1, join="inner").dropna()
        row = {"first": str(days[a].date()), "last": str(days[z - 1].date()), "sessions": int(z - a),
               "dropped_at_start": int(dropped),
               "mean_excess_annual": m["mean_excess_annual"], "gross": m["gross_mean_excess_annual"],
               "cost_annual": m["cost_annual"], "t_hac": m["t_hac"], "trades": m["trades"],
               "beta_spy": m["beta_spy"], "alpha_annual": m["alpha_annual"], "alpha_t": m["alpha_t"],
               "share_of_pnl_top5_keys": m["share_of_pnl_top5_keys"], "distinct_keys": m["distinct_keys_traded"],
               "published_mean": float(pub.mean() * TD),
               "corr_with_published": float(np.corrcoef(both.iloc[:, 0], both.iloc[:, 1])[0, 1]),
               "max_abs_diff_with_published": float((both.iloc[:, 0] - both.iloc[:, 1]).abs().max())}
        # costs three times, and one cent worse on every fill (at the close: |dN| x 0.01 / C)
        res3 = engine.run(Ws, Ns, scored, costs.scaled(3.0))
        row["mean_at_triple_cost"] = float(res3.daily_excess.mean() * TD)
        row["t_at_triple_cost"] = stats.hac_tstat(res3.daily_excess.to_numpy())
        prevN = np.vstack([np.zeros((1, K)), Ns[:-1]])
        dN = np.abs(Ns - prevN)                                       # traded at each close
        with np.errstate(all="ignore"):
            tick = np.where(scored.C > 0, 0.01 / scored.C, 0.0)
        tick_cost_close = np.nansum(dN * tick, axis=1)               # booked against the next day (the night)
        tick_daily = np.r_[0.0, tick_cost_close[:-1]]
        row["one_cent_worse_cost_annual"] = float(tick_daily.mean() * TD)
        row["mean_one_cent_worse"] = float((x.to_numpy() - tick_daily).mean() * TD)
        row["mean_triple_cost_and_one_cent"] = float((res3.daily_excess.to_numpy() - tick_daily).mean() * TD)
        held_price = np.where(Ns > 0, scored.C, np.nan)
        row["median_price_held"] = float(np.nanmedian(held_price))
        # ---------------------------------------------------------------- twins with their daily series
        g, T, runs = twins._prepare(Ws, Ns, scored)
        mk = engine.make_market(scored, costs, g)
        ev = twins._Evaluator(runs, mk)
        eff, _, forced = engine.effective(T, mk)
        actual = engine.daily_net(eff, mk, forced)
        spyx = np.asarray(res.spy_excess, dtype=float)
        static = twins._static_eligible(runs, scored, mk.has_daily)
        q_scored = twins.vol_quintiles(scored)
        rng = np.random.default_rng(3)
        assigned = twins._assign_swaps(runs, static, N_TWINS, rng, "vol_quintile", q_scored, ev.nxt, g.S)
        series = np.vstack([ev.daily(assigned[j]) for j in range(N_TWINS)])
        rng_u = np.random.default_rng(3)
        assigned_u = twins._assign_swaps(runs, static, N_TWINS, rng_u, "none", None, ev.nxt, g.S)
        series_u = np.vstack([ev.daily(assigned_u[j]) for j in range(N_TWINS)])
        means = series.mean(axis=1)
        row["twin_p_recomputed"] = float((1 + (means >= actual.mean()).sum()) / (1 + N_TWINS))
        row["twin_mean_annual"] = float(means.mean() * TD)
        row["twin_p_unmatched_recomputed"] = float((1 + (series_u.mean(axis=1) >= actual.mean()).sum()) / (1 + N_TWINS))
        ab = np.array([alpha_beta(s, spyx) for s in series])
        a_r, b_r, t_r = alpha_beta(actual, spyx)
        row["rule_alpha_beta"] = [a_r * TD, b_r, t_r]
        row["twin_beta_mean"] = float(ab[:, 1].mean())
        row["twin_beta_p05_p95"] = [float(np.percentile(ab[:, 1], 5)), float(np.percentile(ab[:, 1], 95))]
        row["share_twins_beta_at_least_rule"] = float((ab[:, 1] >= b_r).mean())
        row["twin_alpha_mean_annual"] = float(ab[:, 0].mean() * TD)
        row["alpha_twin_p"] = float((1 + (ab[:, 0] >= a_r).sum()) / (1 + N_TWINS))
        # the rule minus each twin, day by day: how noisy is the comparison?
        diff = actual[None, :] - series
        row["rule_minus_twin_mean_annual"] = float(diff.mean() * TD)
        row["rule_minus_twin_daily_sd_annualised"] = float(diff.std(axis=1, ddof=1).mean() * np.sqrt(TD))
        # up and down market days (SPY excess), rule against its twins
        up = spyx > 0
        row["rule_minus_twin_mean_annual_spy_up_days"] = float(diff[:, up].mean() * TD)
        row["rule_minus_twin_mean_annual_spy_down_days"] = float(diff[:, ~up].mean() * TD)
        months = pd.PeriodIndex(scored.days, freq="M")
        dm = pd.DataFrame(diff.T, index=months).groupby(level=0).sum().mean(axis=1)
        sm = pd.Series(spyx, index=months).groupby(level=0).sum()
        row["months_rule_beat_twins_avg"] = float((dm > 0).mean())
        row["months_rule_beat_twins_avg_spy_up"] = float((dm[sm > 0] > 0).mean())
        row["months_rule_beat_twins_avg_spy_down"] = float((dm[sm <= 0] > 0).mean())
        # the picks against their twins' picks at entry: volatility, quintile, 60-session beta
        a_day_idx = runs.entry_day + a                             # entry day on the full panel
        kr = runs.key
        vol_rule = vol[a_day_idx, kr]
        b_rule = beta60[a_day_idx, kr]
        vol_tw = np.where(assigned >= 0, vol[a_day_idx[None, :], np.maximum(assigned, 0)], np.nan)
        b_tw = np.where(assigned >= 0, beta60[a_day_idx[None, :], np.maximum(assigned, 0)], np.nan)
        q_rule_scored = q_scored[runs.entry_day, kr]
        row["trades"] = int(runs.J)
        row["trades_with_unknown_vol_on_scored_slice"] = int((q_rule_scored == 0).sum())
        row["first_entry_with_known_vol"] = str(scored.days[runs.entry_day[q_rule_scored > 0].min()].date()) \
            if (q_rule_scored > 0).any() else None
        row["rule_pick_quintile_shares"] = {int(v): float((qfull[a_day_idx, kr] == v).mean()) for v in range(6)}
        row["vol_rule_mean"] = float(np.nanmean(vol_rule))
        row["vol_twin_mean"] = float(np.nanmean(vol_tw))
        row["beta60_rule_mean"] = float(np.nanmean(b_rule))
        row["beta60_twin_mean"] = float(np.nanmean(b_tw))
        top = qfull[a_day_idx, kr] == 5
        row["share_trades_top_quintile"] = float(top.mean())
        row["top_quintile_vol_rule_mean"] = float(np.nanmean(vol_rule[top]))
        row["top_quintile_vol_twin_mean"] = float(np.nanmean(vol_tw[:, top]))
        row["top_quintile_beta60_rule_mean"] = float(np.nanmean(b_rule[top]))
        row["top_quintile_beta60_twin_mean"] = float(np.nanmean(b_tw[:, top]))
        # within the matched quintile, where does the rule's pick rank by volatility among the day's universe keys?
        pct = []
        for j in range(runs.J):
            d = a_day_idx[j]
            qq = qfull[d, kr[j]]
            if qq == 0:
                continue
            same = (qfull[d] == qq) & np.isfinite(vol[d])
            v = vol[d, same]
            pct.append(float((v < vol[d, kr[j]]).mean()))
        row["rule_pick_vol_percentile_within_quintile_mean"] = float(np.mean(pct)) if pct else None
        sub[name] = row
        np.savez_compressed(HERE / f"step1_twins_{name}.npz", days=scored.days.astype("datetime64[ns]").astype(np.int64),
                            actual=actual, series=series, series_u=series_u, spyx=spyx)
        print(name, json.dumps({k: row[k] for k in ("mean_excess_annual", "published_mean", "corr_with_published",
                                                    "twin_p_recomputed", "rule_alpha_beta", "twin_beta_mean",
                                                    "alpha_twin_p")}), flush=True)
    out["rounds"] = sub
    # ------------------------------------------------------------------ arrays for step 2
    rf = np.asarray(panel.aux["rf"], dtype=float)
    cal_days = np.r_[1, np.diff(days.values).astype("timedelta64[D]").astype(int)]
    rf_night = np.r_[0.0, rf[:-1]] * cal_days / 360.0
    costs2 = StockCostModel.measured(ROUNDS["round2"][2], open_rule="rest_like_close")
    _, rest_rate = costs2.rates(panel)
    np.savez_compressed(HERE / "step1_arrays.npz", days=days.values.astype("datetime64[ns]").astype(np.int64),
                        keys=keys.astype(str), N=N, U=panel.U, sector=panel.sector, O=panel.O, C=panel.C,
                        night=panel.night, P=P, e=e, eligible=eligible, beta=beta, vol=vol, q=qfull, beta60=beta60,
                        rf_night=rf_night, spy_tot=spy_tot, spy_night=spy.night, spy_day=spy.day, rest_rate=rest_rate,
                        n_bars=panel.n_bars, rank=panel.rank)
    (HERE / "step1_results.json").write_text(json.dumps(out, indent=1, default=str))
    print("panel", out["panel_build_seconds"], "s, rule", out["rule_seconds"], "s, shape", out["panel_shape"])


if __name__ == "__main__":
    main()
