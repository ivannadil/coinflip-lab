"""The contest statistics (qlab/research/contest.py): known answers and simulated calibration."""
from __future__ import annotations

import numpy as np
import pytest

from qlab.research import contest


def test_luck_sharpe_matches_the_worked_table():
    # research/papers/2026-11-28-fair-contests-on-past-data.md: best of K no-edge rules, annual Sharpe
    table = {(20, 5): 0.85, (20, 10): 0.60, (100, 5): 1.13, (100, 10): 0.80, (1000, 5): 1.46, (1000, 10): 1.03}
    for (k, years), expected in table.items():
        assert contest.luck_sharpe(k, years) == pytest.approx(expected, abs=0.02), (k, years)
    assert contest.luck_sharpe(1, 5) == 0.0
    assert contest.luck_sharpe(100, 5) > contest.luck_sharpe(20, 5) > contest.luck_sharpe(20, 10)


def test_forward_test_length_matches_the_worked_table():
    assert contest.forward_sessions_needed(1.0) / 252 == pytest.approx(2.7, abs=0.05)
    assert contest.forward_sessions_needed(1.0, rules_watched=20) / 252 == pytest.approx(7.9, abs=0.1)
    assert contest.forward_sessions_needed(2.0) == pytest.approx(172, abs=2)
    assert contest.forward_sessions_needed(0.5) / 252 == pytest.approx(10.8, abs=0.15)
    assert contest.forward_sessions_needed(0.0) == float("inf")


def noise(T, K, seed, sd=0.01):
    return np.random.default_rng(seed).normal(0.0, sd, size=(T, K))


def test_a_planted_edge_is_found_and_named():
    X = noise(1000, 12, seed=1)
    X[:, 7] += 0.0015                      # a daily Sharpe of 0.15, about 2.4 a year
    rc = contest.reality_check(X, n_boot=500)
    spa = contest.spa_test(X, n_boot=500)
    assert rc["best"] == 7 and rc["p_value"] < 0.02
    assert spa["best"] == 7 and spa["p_consistent"] < 0.02
    assert spa["p_lower"] <= spa["p_consistent"] <= spa["p_upper"]
    assert rc["rules"] == 12 and rc["sessions"] == 1000


def test_no_edge_is_rejected_about_one_time_in_twenty():
    sims, hits_rc, hits_spa = 160, 0, 0
    for s in range(sims):
        X = noise(400, 10, seed=1000 + s)
        hits_rc += contest.reality_check(X, n_boot=200, seed=s)["p_value"] <= 0.05
        hits_spa += contest.spa_test(X, n_boot=200, seed=s)["p_upper"] <= 0.05
    assert 0.01 <= hits_rc / sims <= 0.12, hits_rc / sims
    assert 0.01 <= hits_spa / sims <= 0.12, hits_spa / sims


def test_the_best_of_many_lucky_rules_does_not_pass():
    X = noise(750, 100, seed=5)
    best = X.mean(axis=0).argmax()
    t_alone = X[:, best].mean() / X[:, best].std(ddof=1) * np.sqrt(750)
    assert t_alone > 1.9                                   # on its own the winner looks significant
    assert contest.reality_check(X, n_boot=500)["p_value"] > 0.10
    assert contest.spa_test(X, n_boot=500)["p_consistent"] > 0.10


def test_a_wild_losing_rule_cannot_hide_a_good_one_in_the_studentised_test():
    rng = np.random.default_rng(9)
    good = rng.normal(0.001, 0.005, 1000)                  # steady and good
    wild = rng.normal(-0.002, 0.2, 1000)                   # losing, forty times as volatile
    X = np.column_stack([good, wild])
    spa = contest.spa_test(X, n_boot=500)
    assert spa["best"] == 0 and spa["p_consistent"] < 0.02
    assert contest.reality_check(X, n_boot=500)["p_value"] > spa["p_consistent"]


def test_rules_that_never_trade_are_left_out_and_bad_input_is_refused():
    X = noise(300, 3, seed=2)
    X[:, 1] = 0.0                                          # never trades
    spa = contest.spa_test(X, n_boot=200)
    assert spa["rules"] == 3 and spa["rules_tested"] == 2 and spa["best"] in (0, 2)
    quiet = contest.spa_test(np.zeros((300, 2)), n_boot=50)
    assert quiet["p_consistent"] == 1.0 and quiet["best"] is None
    with pytest.raises(ValueError):
        contest.reality_check(np.ones(300))                # not a table
    with pytest.raises(ValueError):
        contest.reality_check(noise(10, 2, seed=1))        # too few sessions
    bad = noise(300, 2, seed=1); bad[5, 0] = np.nan
    with pytest.raises(ValueError):
        contest.spa_test(bad)


def test_losing_rules_all_give_a_p_value_of_one():
    X = noise(500, 5, seed=3) - 0.01                       # every rule loses 1% a day
    assert contest.reality_check(X, n_boot=200)["p_value"] > 0.9
    assert contest.spa_test(X, n_boot=200)["p_consistent"] == 1.0
