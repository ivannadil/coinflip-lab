"""Each statistic against a case with a known answer."""
from __future__ import annotations

import math

import numpy as np
import pytest

from qlab.backtest import stats


def test_hac_t_matches_plain_t_for_independent_data():
    rng = np.random.default_rng(1)
    x = rng.normal(0.001, 0.01, 5000)
    plain = x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))
    assert stats.hac_tstat(x) == pytest.approx(plain, rel=0.1)


def test_hac_t_is_smaller_when_returns_are_positively_autocorrelated():
    rng = np.random.default_rng(2)
    e = rng.normal(0, 0.01, 5000)
    x = np.empty_like(e)
    x[0] = e[0]
    for i in range(1, len(e)):
        x[i] = 0.5 * x[i - 1] + e[i]
    x = x + 0.001
    plain = x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))
    assert abs(stats.hac_tstat(x)) < abs(plain)


def test_psr_is_a_coin_flip_for_zero_mean_and_high_for_a_real_edge():
    rng = np.random.default_rng(3)
    zero = rng.normal(0, 0.01, 2520)
    zero = zero - zero.mean()
    assert stats.psr(zero) == pytest.approx(0.5, abs=0.01)
    good = rng.normal(0.001, 0.01, 2520)          # annual Sharpe about 1.6 for ten years
    assert stats.psr(good) > 0.99


def test_expected_max_sharpe_grows_with_trials_and_dsr_falls():
    v = 1 / 2519
    assert stats.expected_max_sharpe(1, v) == 0.0
    assert stats.expected_max_sharpe(10, v) < stats.expected_max_sharpe(100, v)
    # 100 unskilled ten-year backtests: the best is expected to show an annual Sharpe near 0.8
    assert 0.6 < stats.expected_max_sharpe(100, v) * math.sqrt(252) < 1.0
    rng = np.random.default_rng(4)
    x = rng.normal(0.0004, 0.01, 2520)
    assert stats.dsr(x, 1) > stats.dsr(x, 20) > stats.dsr(x, 500)


def test_min_backtest_length_matches_the_published_rule_of_thumb():
    # Bailey et al.: with about 45 independent trials, 5 years of data is not enough
    # to trust an in-sample Sharpe of 1.
    assert 4.0 < stats.min_backtest_length_years(45, 1.0) < 6.5


def test_holm_and_bh_on_a_textbook_example():
    p = [0.01, 0.04, 0.03, 0.005]
    assert stats.holm(p) == pytest.approx([0.03, 0.06, 0.06, 0.02])
    assert stats.benjamini_hochberg(p) == pytest.approx([0.02, 0.04, 0.04, 0.02])


def test_bootstrap_interval_covers_the_truth_most_of_the_time():
    covered = 0
    for seed in range(20):
        x = np.random.default_rng(seed).normal(0.0005, 0.01, 1500)
        lo, hi = stats.bootstrap_ci(x, n_boot=300, seed=seed)["mean_annual"]
        covered += lo <= 0.0005 * 252 <= hi
    assert covered >= 16


def test_alpha_regression_recovers_planted_alpha_and_beta():
    rng = np.random.default_rng(6)
    bench = rng.normal(0.0003, 0.01, 4000)
    y = 0.0002 + 0.4 * bench + rng.normal(0, 0.002, 4000)
    out = stats.alpha_regression(y, bench)
    assert out["betas"][0] == pytest.approx(0.4, abs=0.02)
    assert out["alpha_annual"] == pytest.approx(0.0002 * 252, rel=0.25)
    assert out["alpha_t"] > 3
    pure_beta = 0.4 * bench + rng.normal(0, 0.002, 4000)
    assert abs(stats.alpha_regression(pure_beta, bench)["alpha_t"]) < 2.5


def test_pbo_is_high_for_noise_and_low_when_one_config_is_really_better():
    rng = np.random.default_rng(7)
    noise = rng.normal(0, 0.01, (2000, 20))
    assert stats.pbo_cscv(noise, n_blocks=8)["pbo"] > 0.3
    real = noise.copy()
    real[:, 0] += 0.002
    assert stats.pbo_cscv(real, n_blocks=8)["pbo"] < 0.1


def test_drawdown_bootstrap_orders_its_percentiles():
    x = np.random.default_rng(8).normal(0.0003, 0.01, 2000)
    d = stats.bootstrap_max_drawdown(x, n_boot=300, horizon=252)
    assert 0 < d["p50"] < d["p95"] < d["p99"] < 1


def test_drawdown_bootstrap_samples_the_whole_history_not_just_its_start():
    # first year flat, then volatile: a one-year drawdown estimate must see the volatile part
    x = np.r_[np.zeros(300), np.random.default_rng(9).normal(0, 0.02, 3000)]
    d = stats.bootstrap_max_drawdown(x, n_boot=300, horizon=252)
    assert d["p50"] > 0.05
