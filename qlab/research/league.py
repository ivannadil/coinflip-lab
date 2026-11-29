"""A contest between intraday rules on past prices (docs/INTRADAY-LEAGUE.md).

Every entrant goes through the same steps: the look-ahead test, the engine with measured costs,
the same run at double cost, and its coin-flip twins. Then the whole field is tested together:
is the best rule better than the best of that many lucky rules (qlab/research/contest.py)?

Nothing here decides anything. A rule passes or fails by rules written down before the run, and
`run_league` refuses to run a slate the owner has not approved.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

from ..backtest import stats
from ..config import TRADING_DAYS
from ..intraday import leak
from ..intraday.costs import IntradayCostModel
from ..intraday.engine import run_intraday
from ..intraday.metrics import summarize
from ..intraday.panel import MinutePanel, build_minute_panel
from ..intraday.twins import twin_test
from . import contest

ROUND_1 = ("2016-01-04", "2019-12-31")
ROUND_2 = ("2020-01-01", "2021-12-31")
FINAL_FROM = "2022-01-01"
TWIN_P = 0.05

_panels: dict = {}


def panel_for(symbols: list[str], start: str, end: str | None) -> MinutePanel:
    """The minute panel for exactly these symbols and dates (the last one built is kept)."""
    key = (tuple(symbols), start, end)
    if key not in _panels:
        _panels.clear()
        _panels[key] = build_minute_panel(list(symbols), start, end)
    return _panels[key]


def run_entry(strategy, twin_kind: str, panel: MinutePanel, costs: IntradayCostModel, n_twins: int = 500,
              seed: int = 3, check_leak: bool = True) -> dict:
    """One rule on one panel: summary numbers, the daily series, the result at double cost, the
    coin-flip twins and the look-ahead test. The rule is always handed the rules view."""
    W = strategy.weights(panel.for_rules())
    res = run_intraday(W, panel, costs)
    out = {"metrics": summarize(res), "daily": res.daily_excess,
           "mean_at_double_cost": float(run_intraday(W, panel, costs.scaled(2.0)).daily_excess.mean() * TRADING_DAYS),
           "twins": twin_test(W, panel, costs, twin_kind, n=n_twins, seed=seed,
                              null_weights=strategy.null_weights if twin_kind == "custom" else None)}
    if check_leak:
        out["leak"] = leak.check(strategy, panel)
    return out


def is_finalist(entry: dict) -> tuple[bool, list[str]]:
    """The four conditions for going through round 1, and which ones failed."""
    m, tw = entry["metrics"], entry["twins"]
    failed = []
    if "leak" in entry and not entry["leak"]["ok"]:
        failed.append("look-ahead test")
    if not m.get("mean_excess_annual", 0.0) > 0:
        failed.append("made money after costs")
    if not entry["mean_at_double_cost"] > 0:
        failed.append("made money at double cost")
    if not (tw.get("applicable") and tw.get("p_value", 1.0) <= TWIN_P):
        failed.append("beat its coin-flip twins")
    return (not failed), failed


def field_tests(daily: pd.DataFrame, n_boot: int = 2000, seed: int = 17) -> dict:
    """The tests across the whole field. `daily` has one column per entrant; a session an entrant
    has no row for counts as a zero return (it held nothing)."""
    X = daily.fillna(0.0).to_numpy(dtype=float)
    years = len(daily) / TRADING_DAYS
    sharpes = [stats.sharpe(X[:, j]) for j in range(X.shape[1])]
    return {"entrants": int(X.shape[1]), "sessions": int(len(daily)), "years": round(years, 2),
            "best_sharpe": float(np.max(sharpes)) if sharpes else float("nan"),
            "luck_sharpe": contest.luck_sharpe(X.shape[1], years),
            "reality_check": contest.reality_check(X, n_boot=n_boot, seed=seed),
            "spa": contest.spa_test(X, n_boot=n_boot, seed=seed)}


def table(entries: dict[str, dict]) -> pd.DataFrame:
    """The league table, best Sharpe ratio first."""
    rows = []
    for name, e in entries.items():
        m, tw = e["metrics"], e["twins"]
        ok, failed = is_finalist(e)
        rows.append({"entrant": name, "mean_a_year": m.get("mean_excess_annual"), "sharpe": m.get("sharpe"),
                     "t": m.get("t_hac"), "trades_a_day": m.get("trades_per_day"), "cost_a_year": m.get("cost_annual"),
                     "win_rate": m.get("win_rate"), "worst_fall": m.get("max_drawdown"),
                     "mean_at_double_cost": e["mean_at_double_cost"], "twin_p": tw.get("p_value"),
                     "look_ahead_ok": e.get("leak", {}).get("ok"), "finalist": ok, "failed": ", ".join(failed)})
    return pd.DataFrame(rows).sort_values("sharpe", ascending=False, na_position="last").reset_index(drop=True)


def run_field(specs: list[dict], panel_of, costs: IntradayCostModel, n_twins: int = 500, check_leak: bool = True,
              n_boot: int = 2000) -> dict:
    """Run every entrant and the field tests. `specs` is a list of {"id", "strategy" (an object),
    "null"}; `panel_of(strategy)` returns the panel to run it on."""
    entries = {}
    for spec in specs:
        entries[spec["id"]] = run_entry(spec["strategy"], spec["null"], panel_of(spec["strategy"]), costs,
                                        n_twins=n_twins, check_leak=check_leak)
    daily = pd.DataFrame({k: e["daily"] for k, e in entries.items()})
    return {"entries": entries, "table": table(entries), "field": field_tests(daily, n_boot=n_boot)}


# ------------------------------------------------------------------ calibration on rules with no edge
def random_specs(k: int, seed: int, symbol: str = "SPY") -> list[dict]:
    """k rules with no information: random entry minutes, a mix of holding lengths and trade counts."""
    from ..intraday.rules import RandomIntraday
    rng = np.random.default_rng(seed)
    out = []
    for j in range(k):
        st = RandomIntraday(symbol=symbol, entries=int(rng.integers(1, 5)), minutes=int(rng.choice([5, 15, 30, 60, 120])),
                            seed=int(rng.integers(1, 2**31 - 1)))
        out.append({"id": f"R{j + 1:02d}", "strategy": st, "null": "time_shift" if j % 2 else "day_shuffle"})
    return out


def calibrate(panel: MinutePanel, costs: IntradayCostModel, fields: int = 100, rules_per_field: int = 16,
              twin_rules: int = 60, n_twins: int = 200, n_boot: int = 500, seed: int = 11) -> dict:
    """How often do the contest's tests cry wolf when no rule has any edge?

    Runs `fields` separate contests of `rules_per_field` random rules each and counts how often
    the Reality Check and the SPA test come out at 5% or below, and how often a contest ends
    with a "finalist" (a rule that made money after costs and at double cost; twins are checked
    on a smaller sample, `twin_rules` rules, because they are slower)."""
    rng = np.random.default_rng(seed)
    rc_hits = spa_hits = fields_with_profit = 0
    best_sharpes, means, costs_paid = [], [], []
    for _ in range(fields):
        specs = random_specs(rules_per_field, int(rng.integers(1, 2**31 - 1)), panel.symbols[0])
        cols, any_profit = {}, False
        for spec in specs:
            W = spec["strategy"].weights(panel.for_rules())
            res = run_intraday(W, panel, costs)
            cols[spec["id"]] = res.daily_excess
            means.append(float(res.daily_excess.mean() * TRADING_DAYS))
            costs_paid.append(float(res.daily_cost.mean() * TRADING_DAYS))
            if res.daily_excess.mean() > 0 and run_intraday(W, panel, costs.scaled(2.0)).daily_excess.mean() > 0:
                any_profit = True
        f = field_tests(pd.DataFrame(cols), n_boot=n_boot, seed=int(rng.integers(1, 2**31 - 1)))
        rc_hits += f["reality_check"]["p_value"] <= 0.05
        spa_hits += f["spa"]["p_consistent"] <= 0.05
        fields_with_profit += any_profit
        best_sharpes.append(f["best_sharpe"])
    p_values = []
    for spec in random_specs(twin_rules, int(rng.integers(1, 2**31 - 1)), panel.symbols[0]):
        W = spec["strategy"].weights(panel.for_rules())
        tw = twin_test(W, panel, costs, spec["null"], n=n_twins, seed=int(rng.integers(1, 2**31 - 1)))
        if tw["applicable"]:
            p_values.append(tw["p_value"])
    p_values = np.array(p_values)
    years = len(panel.days) / TRADING_DAYS
    return {"sessions": int(len(panel.days)), "years": round(years, 2), "fields": int(fields),
            "rules_per_field": int(rules_per_field),
            "reality_check_false_alarms": rc_hits / fields, "spa_false_alarms": spa_hits / fields,
            "fields_with_a_rule_profitable_at_double_cost": fields_with_profit / fields,
            "best_sharpe_mean": float(np.mean(best_sharpes)), "best_sharpe_p95": float(np.percentile(best_sharpes, 95)),
            "luck_sharpe_formula": contest.luck_sharpe(rules_per_field, years),
            "mean_net_a_year": float(np.mean(means)), "mean_cost_a_year": float(np.mean(costs_paid)),
            "twin_rules": int(len(p_values)), "twin_p_at_or_below_5pct": float((p_values <= 0.05).mean()),
            "twin_p_median": float(np.median(p_values))}
