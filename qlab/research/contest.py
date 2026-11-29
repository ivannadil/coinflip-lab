"""Is the best of many rules better than luck? Tests for a contest between rules.

Every function takes a table of daily net returns: one row per session, one column per rule,
all on the same dates, each already after costs and in excess of cash. "Do nothing" is a column
of zeros, so zero is the benchmark every rule is compared with.

The danger these tests answer: try K rules on the same history and the best one looks good by
luck alone. A single rule's t-statistic does not know how many others were tried.

- reality_check   White (2000): is the best average return more than the best of K lucky draws?
- spa_test        Hansen (2005): the same question on t-statistics, so one wild rule cannot hide
                  the others, and with rules that are clearly losing set aside (more power).
- luck_sharpe     the Sharpe ratio the best of K no-edge rules is expected to show by chance.
- forward_sessions_needed   how long a forward test must run before a given Sharpe ratio can be
                  told from zero.

Sources and their reading status are in research/papers/2026-11-28-fair-contests-on-past-data.md.
"""
from __future__ import annotations

import math

import numpy as np
import scipy.stats as sps

from ..backtest import stats
from ..config import TRADING_DAYS


def _table(X) -> np.ndarray:
    X = np.asarray(X, dtype=float)
    if X.ndim != 2 or X.shape[0] < 30 or X.shape[1] < 1:
        raise ValueError("need a table of daily returns: at least 30 sessions by at least one rule")
    if not np.isfinite(X).all():
        raise ValueError("the table has missing values: every rule needs a return on every session")
    return X


def bootstrap_means(X, n_boot: int = 2000, mean_block: float = 10.0, seed: int = 17) -> np.ndarray:
    """Mean of every rule in each stationary-bootstrap resample of the sessions. Whole sessions
    are resampled, so the rules keep their correlation with each other; blocks of sessions keep
    the day-to-day dependence. Shape: n_boot by rules."""
    X = _table(X)
    rng = np.random.default_rng(seed)
    out = np.empty((n_boot, X.shape[1]))
    for b in range(n_boot):
        out[b] = X[stats.stationary_bootstrap_indices(X.shape[0], mean_block, rng)].mean(axis=0)
    return out


def reality_check(X, n_boot: int = 2000, mean_block: float = 10.0, seed: int = 17) -> dict:
    """White's Reality Check. The statistic is sqrt(T) times the best rule's mean. Its chance
    distribution is sqrt(T) times the best (resampled mean minus own mean) across rules. A small
    p-value says the best rule is better than the best of that many lucky rules."""
    X = _table(X)
    T, K = X.shape
    mean = X.mean(axis=0)
    boot = bootstrap_means(X, n_boot, mean_block, seed)
    stat = math.sqrt(T) * float(mean.max())
    null = math.sqrt(T) * (boot - mean).max(axis=1)
    return {"test": "reality check", "p_value": float((1 + (null >= stat).sum()) / (1 + n_boot)),
            "best": int(mean.argmax()), "statistic": stat, "rules": int(K), "sessions": int(T), "n_boot": int(n_boot)}


def spa_test(X, n_boot: int = 2000, mean_block: float = 10.0, seed: int = 17) -> dict:
    """Hansen's test for superior predictive ability. Each rule's mean is divided by its own
    daily standard deviation before the best is taken. Three p-values:
    upper (every rule assumed to have exactly zero edge, the most cautious), consistent (rules
    that are clearly losing are set aside; the one to report), and lower (the least cautious).
    Rules that never vary (for example one that never trades) are left out."""
    X = _table(X)
    T, K = X.shape
    mean = X.mean(axis=0)
    boot = bootstrap_means(X, n_boot, mean_block, seed)
    # Each rule's own day-to-day standard deviation. A standard error taken from the resamples
    # instead is noisy enough, with many rules, to make the best t-statistic too large (checked
    # 2026-11-29: 10% false alarms at a nominal 5%). The resampled means below still carry any
    # day-to-day dependence, in the statistic's chance distribution.
    omega = X.std(axis=0, ddof=1)
    active = omega > 1e-15
    if not active.any():
        return {"test": "spa", "p_consistent": 1.0, "p_upper": 1.0, "p_lower": 1.0, "best": None, "statistic": 0.0,
                "rules": int(K), "rules_tested": 0, "sessions": int(T), "n_boot": int(n_boot)}
    m, w, bm = mean[active], omega[active], boot[:, active]
    t = math.sqrt(T) * m / w
    stat = max(0.0, float(t.max()))
    threshold = -math.sqrt(2.0 * math.log(math.log(T)))

    def p_value(centre: np.ndarray) -> float:
        null = np.maximum(0.0, (math.sqrt(T) * (bm - centre) / w).max(axis=1))
        return float((1 + (null >= stat).sum()) / (1 + n_boot))

    return {"test": "spa", "p_consistent": p_value(np.where(t >= threshold, m, 0.0)), "p_upper": p_value(m),
            "p_lower": p_value(np.maximum(m, 0.0)), "best": int(np.flatnonzero(active)[int(t.argmax())]),
            "statistic": stat, "rules": int(K), "rules_tested": int(active.sum()), "sessions": int(T),
            "n_boot": int(n_boot)}


def luck_sharpe(n_rules: int, years: float) -> float:
    """Annual Sharpe ratio the best of n_rules independent rules with no edge is expected to
    show over `years` of daily data (Bailey and Lopez de Prado's expected maximum)."""
    sessions = max(2.0, years * TRADING_DAYS)
    return float(stats.expected_max_sharpe(int(n_rules), 1.0 / (sessions - 1.0)) * math.sqrt(TRADING_DAYS))


def forward_sessions_needed(annual_sharpe: float, rules_watched: int = 1, alpha: float = 0.05) -> float:
    """Sessions of forward data before a true Sharpe ratio of `annual_sharpe` is expected to be
    told from zero at one-sided level alpha (about a 50% chance of getting there), for returns
    close to normal. Watching several rules at once splits alpha between them (Bonferroni).
    From the minimum-track-record-length formula of Bailey and Lopez de Prado."""
    if annual_sharpe <= 0:
        return float("inf")
    sr = annual_sharpe / math.sqrt(TRADING_DAYS)
    z = sps.norm.ppf(1.0 - alpha / max(1, int(rules_watched)))
    return float(1.0 + (1.0 + 0.5 * sr * sr) * (z / sr) ** 2)
