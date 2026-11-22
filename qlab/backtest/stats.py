"""Statistics for deciding whether a result is distinguishable from luck.

Nothing here proves an edge. Each function answers one narrow question and says
what it assumes. References: Lo (2002) on Sharpe-ratio sampling error; Bailey &
Lopez de Prado (2012, 2014) on the Probabilistic and Deflated Sharpe Ratio; Politis
& Romano (1994) stationary bootstrap; Bailey, Borwein, Lopez de Prado & Zhu (2017)
on the probability of backtest overfitting; Newey & West (1987).
"""
from __future__ import annotations

import math

import numpy as np
from scipy import stats as sps

from ..config import TRADING_DAYS

EULER_GAMMA = 0.5772156649015329


# ---------------------------------------------------------------- basics
def sharpe(x: np.ndarray, periods: int = TRADING_DAYS) -> float:
    x = np.asarray(x, dtype=float)
    sd = x.std(ddof=1)
    return float(x.mean() / sd * math.sqrt(periods)) if sd > 0 else 0.0


def hac_tstat(x: np.ndarray, lags: int | None = None) -> float:
    """t-statistic of the mean with Newey-West standard errors (handles autocorrelation)."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    if n < 10:
        return float("nan")
    if lags is None:
        lags = int(math.floor(4 * (n / 100.0) ** (2.0 / 9.0)))
    d = x - x.mean()
    var = float(d @ d) / n
    for k in range(1, lags + 1):
        w = 1.0 - k / (lags + 1.0)
        var += 2.0 * w * float(d[k:] @ d[:-k]) / n
    if var <= 0:
        return float("nan")
    return float(x.mean() / math.sqrt(var / n))


def one_sided_p_from_t(t: float) -> float:
    return float(1.0 - sps.norm.cdf(t)) if np.isfinite(t) else float("nan")


# ---------------------------------------------------------------- Sharpe under selection
def psr(x: np.ndarray, sr_benchmark: float = 0.0) -> float:
    """Probabilistic Sharpe Ratio: P(true per-period Sharpe > sr_benchmark).

    sr_benchmark is per period (not annualised). Accounts for sample length, skew
    and fat tails; assumes returns are stationary.
    """
    x = np.asarray(x, dtype=float)
    n = len(x)
    sd = x.std(ddof=1)
    if n < 30 or sd == 0:
        return float("nan")
    sr = x.mean() / sd
    g3 = float(sps.skew(x))
    g4 = float(sps.kurtosis(x, fisher=False))
    denom = 1.0 - g3 * sr + (g4 - 1.0) / 4.0 * sr * sr
    if denom <= 0:
        return float("nan")
    return float(sps.norm.cdf((sr - sr_benchmark) * math.sqrt(n - 1.0) / math.sqrt(denom)))


def expected_max_sharpe(n_trials: int, var_sr: float) -> float:
    """Expected best per-period Sharpe among n_trials unskilled, independent trials
    whose Sharpe estimates have variance var_sr (Bailey & Lopez de Prado 2014)."""
    if n_trials <= 1:
        return 0.0
    a = sps.norm.ppf(1.0 - 1.0 / n_trials)
    b = sps.norm.ppf(1.0 - 1.0 / (n_trials * math.e))
    return float(math.sqrt(var_sr) * ((1.0 - EULER_GAMMA) * a + EULER_GAMMA * b))


def dsr(x: np.ndarray, n_trials: int, trial_sharpes_per_period: list[float] | None = None) -> float:
    """Deflated Sharpe Ratio: PSR against the best Sharpe luck alone would be expected
    to produce after n_trials attempts.

    The variance of trial Sharpes is the larger of the observed one and the sampling
    variance 1/(T-1) under no skill. That treats correlated variants as independent,
    which is conservative.
    """
    x = np.asarray(x, dtype=float)
    n = len(x)
    if n < 30:
        return float("nan")
    var_null = 1.0 / (n - 1.0)
    var_obs = float(np.var(trial_sharpes_per_period, ddof=1)) if trial_sharpes_per_period and len(trial_sharpes_per_period) > 1 else 0.0
    return psr(x, expected_max_sharpe(n_trials, max(var_null, var_obs)))


def min_backtest_length_years(n_trials: int, target_annual_sharpe: float = 1.0) -> float:
    """Years of data below which the best of n_trials unskilled strategies is expected
    to show the target Sharpe in-sample (Bailey, Borwein, Lopez de Prado, Zhu 2014)."""
    if n_trials <= 1:
        return 0.0
    e_max = expected_max_sharpe(n_trials, 1.0)
    return float((e_max / target_annual_sharpe) ** 2)


# ---------------------------------------------------------------- bootstrap
def stationary_bootstrap_indices(n: int, mean_block: float, rng: np.random.Generator) -> np.ndarray:
    """Indices for one stationary-bootstrap resample (Politis & Romano 1994): blocks
    of random, geometrically distributed length, each starting at a random point and
    wrapping around the end of the sample."""
    jumps = rng.random(n) < 1.0 / mean_block
    jumps[0] = True
    starts = rng.integers(n, size=n)
    pos = np.arange(n)
    block_start_pos = np.maximum.accumulate(np.where(jumps, pos, 0))
    return (starts[block_start_pos] + (pos - block_start_pos)) % n


def bootstrap_ci(x: np.ndarray, n_boot: int = 2000, mean_block: float = 10.0, seed: int = 7,
                 level: float = 0.95) -> dict:
    """Stationary-bootstrap confidence intervals for the annualised mean and Sharpe."""
    x = np.asarray(x, dtype=float)
    rng = np.random.default_rng(seed)
    means, sharpes = np.empty(n_boot), np.empty(n_boot)
    for b in range(n_boot):
        s = x[stationary_bootstrap_indices(len(x), mean_block, rng)]
        means[b] = s.mean() * TRADING_DAYS
        sharpes[b] = sharpe(s)
    lo, hi = (1 - level) / 2 * 100, (1 + level) / 2 * 100
    return {
        "mean_annual": [float(np.percentile(means, lo)), float(np.percentile(means, hi))],
        "sharpe": [float(np.percentile(sharpes, lo)), float(np.percentile(sharpes, hi))],
        "p_mean_le_0": float((means <= 0).mean()),
    }


def bootstrap_max_drawdown(x: np.ndarray, n_boot: int = 2000, mean_block: float = 10.0, seed: int = 11,
                           horizon: int | None = None) -> dict:
    """Distribution of maximum drawdown over a horizon, resampled from history.

    Used to set drawdown limits before a bot goes live, so a normal losing streak
    is not mistaken for a broken strategy (or the reverse).
    """
    x = np.asarray(x, dtype=float)
    rng = np.random.default_rng(seed)
    h = horizon or len(x)
    out = np.empty(n_boot)
    for b in range(n_boot):
        idx = stationary_bootstrap_indices(len(x), mean_block, rng)[:h]   # resample from the whole history
        eq = np.cumprod(1.0 + x[idx])
        out[b] = float((1.0 - eq / np.maximum.accumulate(eq)).max())
    return {"p50": float(np.percentile(out, 50)), "p95": float(np.percentile(out, 95)),
            "p99": float(np.percentile(out, 99))}


# ---------------------------------------------------------------- coin-flip twins
def shift_twins(W: np.ndarray, X: np.ndarray, cost: np.ndarray, n: int = 2000, seed: int = 3,
                min_shift_sessions: int = 5) -> dict:
    """Coin-flip twins by circular shift.

    Each twin keeps the strategy's exact pattern of positions (same number of trades,
    same holding lengths, same costs) but slides it in time by a random number of
    whole sessions, so it is in the market just as much and has no idea when.
    The p-value is the share of twins that did at least as well as the real strategy.

    Not valid for a strategy that is always in the market: shifting changes nothing.
    """
    segs = W.shape[0]
    T = segs // 2
    if T < 4 * min_shift_sessions:
        return {"applicable": False}
    nights, days = W[0::2][1:], W[1::2][1:]     # the very first night has no return and is always empty
    if np.ptp(nights, axis=0).max() < 1e-12 and np.ptp(days, axis=0).max() < 1e-12:
        return {"applicable": False}
    rng = np.random.default_rng(seed)
    actual = float((W * X).sum(axis=1).mean() - cost.mean())
    shifts = rng.integers(min_shift_sessions, T - min_shift_sessions, size=n)
    null = np.empty(n)
    for i, k in enumerate(shifts):
        null[i] = float((np.roll(W, 2 * int(k), axis=0) * X).sum(axis=1).mean() - cost.mean())
    per_year = 2 * TRADING_DAYS  # segments per year
    return {
        "applicable": True,
        "actual_annual": actual * per_year,
        "twin_mean_annual": float(null.mean() * per_year),
        "twin_p95_annual": float(np.percentile(null, 95) * per_year),
        "p_value": float((1 + (null >= actual).sum()) / (1 + n)),
        "percentile": float((null < actual).mean() * 100.0),
        "n_twins": int(n),
    }


def paired_segment_test(a: np.ndarray, b: np.ndarray) -> dict:
    """Is the mean of a (e.g. night returns) above the mean of b (day returns)?
    HAC t-test on the paired difference; one-sided p-value."""
    d = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    t = hac_tstat(d)
    return {"mean_diff_annual": float(d.mean() * TRADING_DAYS), "t": t, "p_value": one_sided_p_from_t(t)}


# ---------------------------------------------------------------- benchmark regression
def alpha_regression(y: np.ndarray, X: np.ndarray, lags: int | None = None) -> dict:
    """Regress strategy excess returns on one or more benchmarks' excess returns and
    report the intercept with a HAC t-statistic.

    Answers: is this more than a stake in the benchmark(s)? A long-only timing
    strategy with alpha t below 2 is not distinguishable from holding less of them.
    """
    y = np.asarray(y, dtype=float)
    X = np.asarray(X, dtype=float)
    if X.ndim == 1:
        X = X[:, None]
    ok = ~(np.isnan(y) | np.isnan(X).any(axis=1))
    y, X = y[ok], X[ok]
    n = len(y)
    Xm = np.column_stack([np.ones(n), X])
    coef, *_ = np.linalg.lstsq(Xm, y, rcond=None)
    resid = y - Xm @ coef
    if lags is None:
        lags = int(math.floor(4 * (n / 100.0) ** (2.0 / 9.0)))
    XtX_inv = np.linalg.inv(Xm.T @ Xm)
    u = Xm * resid[:, None]
    S = u.T @ u
    for k in range(1, lags + 1):
        w = 1.0 - k / (lags + 1.0)
        G = u[k:].T @ u[:-k]
        S += w * (G + G.T)
    cov = XtX_inv @ S @ XtX_inv
    se_alpha = math.sqrt(max(cov[0, 0], 0.0))
    return {
        "alpha_annual": float(coef[0] * TRADING_DAYS),
        "betas": [round(float(b), 3) for b in coef[1:]],
        "alpha_t": float(coef[0] / se_alpha) if se_alpha > 0 else float("nan"),
        "r2": float(1.0 - resid.var() / y.var()) if y.var() > 0 else float("nan"),
    }


# ---------------------------------------------------------------- multiple testing
def holm(pvals: list[float]) -> list[float]:
    """Holm step-down adjusted p-values (controls the chance of any false positive)."""
    m = len(pvals)
    order = np.argsort(pvals)
    adj = np.empty(m)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, (m - rank) * pvals[i])
        adj[i] = min(1.0, running)
    return [float(a) for a in adj]


def benjamini_hochberg(pvals: list[float]) -> list[float]:
    """Benjamini-Hochberg q-values (controls the expected share of false discoveries)."""
    m = len(pvals)
    order = np.argsort(pvals)
    q = np.empty(m)
    prev = 1.0
    for rank in range(m - 1, -1, -1):
        i = order[rank]
        prev = min(prev, pvals[i] * m / (rank + 1))
        q[i] = prev
    return [float(v) for v in q]


def pbo_cscv(trial_returns: np.ndarray, n_blocks: int = 10) -> dict:
    """Probability of Backtest Overfitting by combinatorially symmetric cross-validation.

    trial_returns: (T, N) per-period returns for N competing configurations.
    Split time into n_blocks; for every way of choosing half of them as in-sample,
    pick the configuration with the best in-sample Sharpe and record its rank
    out-of-sample. PBO is how often the in-sample winner lands in the bottom half.
    Only meaningful when a best configuration was actually selected from several.
    """
    from itertools import combinations

    M = np.asarray(trial_returns, dtype=float)
    T, N = M.shape
    if N < 2 or T < n_blocks * 20:
        return {"applicable": False}
    blocks = np.array_split(np.arange(T), n_blocks)
    logits = []
    for combo in combinations(range(n_blocks), n_blocks // 2):
        is_idx = np.concatenate([blocks[i] for i in combo])
        oos_idx = np.concatenate([blocks[i] for i in range(n_blocks) if i not in combo])
        sr_is = M[is_idx].mean(0) / (M[is_idx].std(0, ddof=1) + 1e-12)
        sr_oos = M[oos_idx].mean(0) / (M[oos_idx].std(0, ddof=1) + 1e-12)
        best = int(np.argmax(sr_is))
        rank = (sr_oos < sr_oos[best]).sum() + 0.5 * (sr_oos == sr_oos[best]).sum()
        w = min(max(rank / N, 1e-6), 1 - 1e-6)
        logits.append(math.log(w / (1.0 - w)))
    logits = np.array(logits)
    return {"applicable": True, "pbo": float((logits <= 0).mean()), "n_splits": int(len(logits))}
