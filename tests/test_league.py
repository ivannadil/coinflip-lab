"""The contest runner (qlab/research/league.py) and the no-information rule, on synthetic minutes."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from qlab.intraday import leak
from qlab.intraday.costs import IntradayCostModel
from qlab.intraday.engine import run_intraday
from qlab.intraday.rules import RandomIntraday, make, registry
from qlab.research import league
from tests.synth_minute import random_minute_panel


def test_the_random_rule_depends_on_the_date_and_seed_only():
    p = random_minute_panel(n_days=40, n_slots=390, seed=1)
    q = random_minute_panel(n_days=40, n_slots=390, seed=99)            # other prices, same dates
    a, b = RandomIntraday(symbol="AAA", seed=5).weights(p), RandomIntraday(symbol="AAA", seed=5).weights(q)
    assert np.array_equal(a, b) and not np.array_equal(a, RandomIntraday(symbol="AAA", seed=6).weights(p))
    assert np.array_equal(a[10:20], RandomIntraday(symbol="AAA", seed=5).weights(p.slice_days(10, 20)))   # a slice gives the same days
    assert set(np.unique(a)) <= {0.0, 1.0} and a.sum() > 0
    held = a[:, :, 0].sum(axis=1)
    assert held.max() <= 2 * 30 and held.min() >= 30                    # two entries of 30 minutes, which may overlap
    assert leak.check(RandomIntraday(symbol="AAA", seed=5), p)["ok"]
    assert make("random_intraday", {"entries": 1}).params["entries"] == 1 and "random_intraday" in registry()
    with pytest.raises(KeyError):
        make("no_such_rule")


def test_a_rule_with_no_information_earns_about_minus_its_costs_on_a_driftless_walk():
    p = random_minute_panel(n_days=400, n_slots=390, seed=3, drift=0.0)
    costs = IntradayCostModel()
    res = run_intraday(RandomIntraday(symbol="AAA", entries=3, minutes=30, seed=2).weights(p), p, costs)
    mean, cost = res.daily_excess.mean(), res.daily_cost.mean()
    spread = res.daily_gross_excess.std(ddof=1) / np.sqrt(len(p.days))
    assert cost > 0 and abs(mean + cost) < 3 * spread                   # net = gross (about zero) minus cost


def test_run_entry_table_and_the_four_conditions():
    p = random_minute_panel(n_days=120, n_slots=390, seed=4)
    costs = IntradayCostModel()
    e = league.run_entry(RandomIntraday(symbol="AAA", seed=1), "day_shuffle", p, costs, n_twins=40)
    assert set(e) == {"metrics", "daily", "mean_at_double_cost", "twins", "leak"}
    assert e["leak"]["ok"] and len(e["daily"]) == 120
    assert e["mean_at_double_cost"] < e["metrics"]["mean_excess_annual"]  # costs only hurt
    ok, failed = league.is_finalist(e)
    assert isinstance(ok, bool) and (ok or failed)
    winner = {"metrics": {"mean_excess_annual": 0.05}, "mean_at_double_cost": 0.03, "leak": {"ok": True},
              "twins": {"applicable": True, "p_value": 0.01}}
    assert league.is_finalist(winner) == (True, [])
    for change, reason in ((("leak", {"ok": False}), "look-ahead test"), (("mean_at_double_cost", -0.01), "made money at double cost"),
                           (("twins", {"applicable": True, "p_value": 0.06}), "beat its coin-flip twins"),
                           (("twins", {"applicable": False, "p_value": float("nan")}), "beat its coin-flip twins"),
                           (("metrics", {"mean_excess_annual": -0.01}), "made money after costs")):
        loser = {**winner, change[0]: change[1]}
        assert league.is_finalist(loser) == (False, [reason])


def test_a_field_of_random_rules_is_ranked_and_tested_together():
    p = random_minute_panel(n_days=150, n_slots=390, seed=6)
    specs = league.random_specs(6, seed=3, symbol=p.symbols[0])
    out = league.run_field(specs, lambda s: p, IntradayCostModel(), n_twins=30, n_boot=200)
    t = out["table"]
    assert list(t["entrant"]) == sorted(t["entrant"], key=lambda k: -out["entries"][k]["metrics"]["sharpe"])
    assert out["field"]["entrants"] == 6 and out["field"]["sessions"] == 150
    assert 0 < out["field"]["reality_check"]["p_value"] <= 1 and 0 < out["field"]["spa"]["p_consistent"] <= 1
    assert out["field"]["luck_sharpe"] > 1.0                            # six lucky rules over 0.6 years
    assert {"mean_a_year", "sharpe", "trades_a_day", "cost_a_year", "win_rate", "worst_fall", "twin_p", "finalist"} <= set(t.columns)


def test_a_planted_edge_wins_the_field_and_passes_the_luck_test():
    bonus = np.zeros((300, 390)); bonus[:, 100:130] = 2e-4               # an extra 2 bp a minute in minutes 100 to 129
    p = random_minute_panel(n_days=300, n_slots=390, seed=8, bonus=bonus)

    class Planted(RandomIntraday):
        name = "planted"
        def weights(self, panel):
            W = self._zeros(panel); W[:, 100:130, 0] = 1.0
            return W

    specs = league.random_specs(7, seed=5, symbol=p.symbols[0]) + [{"id": "EDGE", "strategy": Planted(symbol="AAA"), "null": "time_shift"}]
    out = league.run_field(specs, lambda s: p, IntradayCostModel(), n_twins=60, n_boot=400)
    assert out["table"].iloc[0]["entrant"] == "EDGE" and bool(out["table"].iloc[0]["finalist"])
    assert out["field"]["reality_check"]["p_value"] < 0.05 and out["field"]["spa"]["p_consistent"] < 0.05


def test_calibrate_reports_false_alarm_rates():
    p = random_minute_panel(n_days=120, n_slots=390, seed=9)
    out = league.calibrate(p, IntradayCostModel(), fields=6, rules_per_field=5, twin_rules=6, n_twins=20, n_boot=100)
    assert out["fields"] == 6 and out["twin_rules"] <= 6
    for key in ("reality_check_false_alarms", "spa_false_alarms", "twin_p_at_or_below_5pct"):
        assert 0.0 <= out[key] <= 1.0
    assert out["mean_cost_a_year"] > 0 and out["mean_net_a_year"] < out["mean_cost_a_year"]
