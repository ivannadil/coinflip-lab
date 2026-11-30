"""Red team of D09, step 0: only the published daily series (round1_daily.csv D05.n3 = D09's settings in round 1,
round2_daily.csv D09, final_daily.csv D09) and market series the live bots already read (SPY, ^IRX, VIX, QQQ, IWM,
the nine sector funds). No rule is run here. PAPER research only.

Writes step0_results.json next to this file.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from qlab.data import store
from qlab.stocks.metrics import alpha_beta, newey_west_lags
from qlab.backtest import stats

HERE = Path(__file__).resolve().parent
REP = HERE.parent
TD = 252


def load_series():
    r1 = pd.read_csv(REP / "round1_daily.csv", index_col=0, parse_dates=True)["D05.n3"]
    r2 = pd.read_csv(REP / "round2_daily.csv", index_col=0, parse_dates=True)["D09"]
    fi = pd.read_csv(REP / "final_daily.csv", index_col=0, parse_dates=True)["D09"]
    return r1, r2, fi


def fund_excess(name: str, rf: pd.Series) -> pd.Series:
    """(1 + night - rf_night) x (1 + day) - 1 on Yahoo's total-return prices (CONVENTIONS.md segments)."""
    df = store.load(name)
    fac = df["adj_close"] / df["close"]
    ao, ac = df["open"] * fac, df["adj_close"]
    night = ao / ac.shift(1) - 1.0
    day = ac / ao - 1.0
    idx = df.index
    cal_days = pd.Series(idx, index=idx).diff().dt.days
    rfn = rf.reindex(idx).ffill().shift(1) * cal_days / 360.0
    return ((1.0 + night - rfn) * (1.0 + day) - 1.0).rename(name)


def cash_rate() -> pd.Series:
    irx = store.load("^IRX")["close"]
    return (irx.ffill() / 100.0).clip(lower=0.0)


def comp(x: pd.Series) -> float:
    return float((1.0 + x).prod() - 1.0)


def max_dd(x: pd.Series):
    w = (1.0 + x).cumprod()
    peak = w.cummax()
    dd = 1.0 - w / peak
    end = dd.idxmax()
    start = w.loc[:end].idxmax()
    rec = w.loc[end:]
    recovered = rec[rec >= w.loc[start]]
    return float(dd.max()), str(start.date()), str(end.date()), (str(recovered.index[0].date()) if len(recovered) else None)


def worst_window(x: pd.Series, n: int):
    lw = np.log1p(x)
    roll = lw.rolling(n).sum()
    i = roll.idxmin()
    return float(math.expm1(roll.min())), str(x.index[x.index.get_loc(i) - n + 1].date()), str(i.date())


def window_quantiles(x: pd.Series, n: int):
    lw = np.log1p(x).rolling(n).sum().dropna()
    return {q: float(math.expm1(np.quantile(lw, q))) for q in (0.01, 0.05, 0.5)}


def describe(x: pd.Series, spy: pd.Series, label: str) -> dict:
    s = spy.reindex(x.index)
    a, b, at = alpha_beta(x.to_numpy(), s.to_numpy())
    bench = b * s
    out = {
        "label": label, "first": str(x.index[0].date()), "last": str(x.index[-1].date()), "sessions": int(len(x)),
        "mean_annual": float(x.mean() * TD), "vol_annual": float(x.std(ddof=1) * math.sqrt(TD)),
        "t_hac": stats.hac_tstat(x.to_numpy()), "beta": b, "alpha_annual": a * TD, "alpha_t": at,
        "corr_spy": float(np.corrcoef(x[s.notna()], s.dropna())[0, 1]),
        "spy_mean_annual": float(s.mean() * TD),
        "beta_bench_mean_annual": float(bench.mean() * TD),
        "share_of_mean_from_beta": float(bench.mean() / x.mean()) if x.mean() > 0 else None,
        "compounded_total": comp(x), "beta_bench_compounded_total": comp(bench), "spy_compounded_total": comp(s),
        "max_dd": max_dd(x), "beta_bench_max_dd": max_dd(bench), "spy_max_dd": max_dd(s),
        "worst_10": worst_window(x, 10), "worst_60": worst_window(x, 60),
        "beta_bench_worst_60": worst_window(bench, 60),
        "q_10": window_quantiles(x, 10), "q_60": window_quantiles(x, 60),
        "by_year": {}, "best5_days": [], "without_best5_days_mean_annual": None,
    }
    for y, g in x.groupby(x.index.year):
        sg = s.reindex(g.index)
        out["by_year"][int(y)] = {"rule": comp(g), "spy_excess": comp(sg), "beta_bench": comp(b * sg),
                                  "rule_minus_beta_bench_mean": float((g - b * sg).mean() * TD)}
    best = x.sort_values(ascending=False).head(5)
    out["best5_days"] = [[str(d.date()), float(v)] for d, v in best.items()]
    out["without_best5_days_mean_annual"] = float(x.drop(best.index).sum() / len(x) * TD)
    best10 = x.sort_values(ascending=False).head(10)
    out["without_best10_days_mean_annual"] = float(x.drop(best10.index).sum() / len(x) * TD)
    out["without_worst5_days_mean_annual"] = float(x.drop(x.sort_values().head(5).index).sum() / len(x) * TD)
    # alpha without the best 5 days of the residual (rule - beta x SPY)
    resid = x - b * s
    rb = resid.sort_values(ascending=False).head(5)
    out["alpha_without_best5_resid_days_annual"] = float((resid.drop(rb.index).sum() / len(x)) * TD)
    out["best5_resid_days"] = [[str(d.date()), float(v)] for d, v in rb.items()]
    # months
    m = (1.0 + x).groupby(x.index.to_period("M")).prod() - 1.0
    out["months_positive_share"] = float((m > 0).mean())
    out["best_months"] = [[str(p), float(v)] for p, v in m.sort_values(ascending=False).head(5).items()]
    out["worst_months"] = [[str(p), float(v)] for p, v in m.sort_values().head(5).items()]
    tot_log = float(np.log1p(m).sum())
    top3 = float(np.log1p(m.sort_values(ascending=False).head(3)).sum())
    out["log_return_total"] = tot_log
    out["log_share_best3_months"] = top3 / tot_log if tot_log > 0 else None
    # up and down markets (by SPY's month)
    sm = (1.0 + s).groupby(s.index.to_period("M")).prod() - 1.0
    up = sm > 0
    out["months_spy_up"] = int(up.sum())
    out["mean_month_when_spy_up"] = float(m[up].mean())
    out["mean_month_when_spy_down"] = float(m[~up].mean())
    out["beta_bench_month_when_spy_up"] = float((b * sm)[up].mean())
    out["beta_bench_month_when_spy_down"] = float((b * sm)[~up].mean())
    # up/down day betas
    upd = s > 0
    _, bu, _ = alpha_beta(x[upd].to_numpy(), s[upd].to_numpy())
    _, bd, _ = alpha_beta(x[~upd & s.notna()].to_numpy(), s[~upd & s.notna()].to_numpy())
    out["beta_up_days"], out["beta_down_days"] = bu, bd
    return out


def windows(x: pd.Series, spy: pd.Series, b: float, spans: dict) -> dict:
    out = {}
    for name, (a, z) in spans.items():
        g = x.loc[a:z]
        if not len(g):
            continue
        sg = spy.reindex(g.index)
        out[name] = {"from": a, "to": z, "rule": comp(g), "spy_excess": comp(sg), "beta_bench": comp(b * sg)}
    return out


def stationary_bootstrap_dd(x: np.ndarray, horizon: int, n_boot: int, mean_block: float, seed: int) -> np.ndarray:
    """Max drawdown over `horizon` sessions of paths resampled with Politis-Romano blocks (mean length mean_block)."""
    rng = np.random.default_rng(seed)
    n = len(x)
    p = 1.0 / mean_block
    out = np.empty(n_boot)
    for i in range(n_boot):
        idx = np.empty(horizon, dtype=np.int64)
        j = rng.integers(n)
        for t in range(horizon):
            if t > 0 and rng.random() < p:
                j = rng.integers(n)
            idx[t] = j
            j = (j + 1) % n
        w = np.cumprod(1.0 + x[idx])
        w = np.r_[1.0, w]
        out[i] = float((1.0 - w / np.maximum.accumulate(w)).max())
    return out


def main():
    rf = cash_rate()
    spy = fund_excess("SPY", rf)
    r1, r2, fi = load_series()
    res = {"note": "PAPER research. Published daily net excess returns; SPY excess as conventions (Yahoo)."}
    res["round1_D05n3"] = describe(r1, spy, "round 1 (D05.n3 = D09's settings, in-sample: chosen from it)")
    res["round2_D09"] = describe(r2, spy, "round 2 (D09)")
    res["final_D09"] = describe(fi, spy, "final (D09)")
    allx = pd.concat([r1, r2, fi]).sort_index()
    res["all_2016_2026"] = describe(allx, spy, "all three stretches joined")
    oos = pd.concat([r2, fi]).sort_index()
    res["out_of_sample_2020_2026"] = describe(oos, spy, "round 2 + final (not used to choose D09)")
    b_all = res["all_2016_2026"]["beta"]
    spans = {
        "2018_q4_selloff": ("2018-10-01", "2018-12-24"),
        "2020_covid_crash": ("2020-02-19", "2020-03-23"),
        "2020_rebound_to_june": ("2020-03-24", "2020-06-08"),
        "2020_vaccine_rally_nov": ("2020-11-02", "2020-12-31"),
        "2022_bear_to_oct_low": ("2022-01-03", "2022-10-12"),
        "2022_oct_low_to_year_end": ("2022-10-13", "2022-12-30"),
        "2023_march_banks": ("2023-03-08", "2023-03-31"),
        "2023_nov_dec_rally": ("2023-10-30", "2023-12-29"),
        "2024_aug_unwind": ("2024-07-17", "2024-08-07"),
        "2025_tariff_fall": ("2025-02-19", "2025-04-08"),
        "2025_tariff_rebound": ("2025-04-09", "2025-06-30"),
    }
    res["crisis_windows_beta_all"] = b_all
    res["crisis_windows"] = windows(allx, spy, b_all, spans)
    # without the best calendar year of each stretch
    for key, x in (("round2_D09", r2), ("final_D09", fi), ("out_of_sample_2020_2026", oos)):
        yrs = x.groupby(x.index.year).apply(comp)
        best = int(yrs.idxmax())
        rest = x[x.index.year != best]
        s = spy.reindex(rest.index)
        a, b, at = alpha_beta(rest.to_numpy(), s.to_numpy())
        res[key]["without_best_year"] = {"best_year": best, "mean_annual": float(rest.mean() * TD),
                                         "t_hac": stats.hac_tstat(rest.to_numpy()), "alpha_annual": a * TD,
                                         "alpha_t": at, "beta": b}
    # multi-factor check on the final and on all: SPY plus QQQ-SPY and IWM-SPY spreads, and the sector funds
    others = {n: fund_excess(n, rf) for n in ("QQQ", "IWM", "XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV",
                                              "XLY")}
    for key, x in (("final_D09", fi), ("out_of_sample_2020_2026", oos), ("all_2016_2026", allx)):
        X1 = pd.concat([spy, others["QQQ"] - spy, others["IWM"] - spy], axis=1).reindex(x.index)
        r = stats.alpha_regression(x.to_numpy(), X1.to_numpy())
        res[key]["three_factor_spy_qqq_iwm"] = r
        X2 = pd.concat([others[n] for n in ("XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY")],
                       axis=1).reindex(x.index)
        res[key]["nine_sector_funds"] = stats.alpha_regression(x.to_numpy(), X2.to_numpy())
    # bootstrap drawdowns for the stop rules: from the out-of-sample net series and from all three joined
    boot = {}
    for key, x in (("out_of_sample_2020_2026", oos), ("all_2016_2026", allx)):
        arr = x.to_numpy(dtype=float)
        boot[key] = {}
        for h in (10, 21, 60, 126, 252):
            d = stationary_bootstrap_dd(arr, h, 4000, 10.0, 7)
            boot[key][h] = {q: float(np.quantile(d, q)) for q in (0.5, 0.9, 0.95, 0.99)}
    res["bootstrap_max_dd"] = boot
    # the same for the rule minus its beta benchmark (relative drawdown), all joined
    rel = allx - b_all * spy.reindex(allx.index)
    res["relative_to_beta_bench"] = {"beta": b_all, "worst_60": worst_window(rel, 60),
                                     "worst_126": worst_window(rel, 126), "worst_252": worst_window(rel, 252),
                                     "q_60": window_quantiles(rel, 60), "q_126": window_quantiles(rel, 126),
                                     "q_252": window_quantiles(rel, 252), "max_dd": max_dd(rel)}
    relb = {}
    arr = rel.to_numpy(dtype=float)
    for h in (60, 126, 252):
        d = stationary_bootstrap_dd(arr, h, 4000, 10.0, 11)
        relb[h] = {q: float(np.quantile(d, q)) for q in (0.5, 0.9, 0.95, 0.99)}
    res["relative_to_beta_bench"]["bootstrap_max_dd"] = relb
    # VIX regime: mean daily net by previous VIX close above / below its one-year median (all joined)
    vix = store.load("VIX")["close"].reindex(allx.index).ffill()
    med = store.load("VIX")["close"].rolling(252, min_periods=60).median().reindex(allx.index).ffill()
    hi = (vix.shift(1) > med.shift(1))
    res["vix_regime_all"] = {"days_high": int(hi.sum()), "mean_annual_high": float(allx[hi].mean() * TD),
                             "mean_annual_low": float(allx[~hi].mean() * TD),
                             "beta_bench_high": float((b_all * spy.reindex(allx.index))[hi].mean() * TD),
                             "beta_bench_low": float((b_all * spy.reindex(allx.index))[~hi].mean() * TD)}
    (HERE / "step0_results.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: (v if not isinstance(v, dict) else {kk: vv for kk, vv in v.items()
                                                              if kk in ("mean_annual", "beta", "alpha_annual",
                                                                        "alpha_t", "beta_bench_mean_annual",
                                                                        "max_dd", "worst_10", "worst_60")})
                      for k, v in res.items() if k in ("round1_D05n3", "round2_D09", "final_D09",
                                                      "out_of_sample_2020_2026", "all_2016_2026")}, indent=1))


if __name__ == "__main__":
    main()
