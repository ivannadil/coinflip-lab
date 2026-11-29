"""Coin-flip twins for intraday rules.

A twin keeps what the rule holds and how often it trades, and takes away one thing the rule
claims to know. If the rule's skill is real, it should do better than nearly all of its
twins. Nothing here proves an edge; a twin test only says how often blind luck does as well.

  day_shuffle  the same daily weight patterns, dealt out to other days of the same calendar
               year and the same session length. Exposure by time of day, the number of
               trades and the weights are the same; which day each pattern lands on is
               random. It asks whether the rule's choice of days and its reaction to that
               day's prices add anything. A rule with the same pattern every day cannot be
               tested this way: every twin is the rule itself.
  time_shift   each day's pattern rotated by a random number of minutes inside that day's
               own session, so the same holdings fall at other times of the same day. A
               holding that the rotation wraps around the end of the day is split in two
               (it pays one more entry and exit); that is accepted, and it means a rule that
               is invested all day should use day_shuffle.
  custom       the rule's own null_weights(panel, rng). Like any call to a rule it is handed
               panel.for_rules(), the view without the engine's price helpers.

A twin goes through the same arithmetic as the rule (intraday/engine.py), with the same costs.
"""
from __future__ import annotations

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

from ..config import TRADING_DAYS
from . import engine
from .costs import IntradayCostModel
from .panel import MinutePanel

KINDS = ("day_shuffle", "time_shift", "custom")
SAME_AS_RULE_TWINS = 20         # when this many twins in a row are the rule itself, the twin tests nothing


def day_shuffle(W, panel: MinutePanel, rng: np.random.Generator) -> np.ndarray:
    """Within each calendar year, deal the weight patterns of sessions of the same length out to
    those same sessions in a random order: one random permutation per year and per session
    length (the years in order, and within a year the shorter sessions first)."""
    W = np.asarray(W, dtype=np.float64)
    source = np.arange(W.shape[0])                  # source[d]: the day whose pattern day d gets
    years, lengths = panel.days.year.to_numpy(), panel.n_minutes
    for year in np.unique(years):
        for length in np.unique(lengths[years == year]):
            members = np.nonzero((years == year) & (lengths == length))[0]
            source[members] = rng.permutation(members)
    return W[source]


def time_shift(W, panel: MinutePanel, rng: np.random.Generator) -> np.ndarray:
    """Rotate each day's pattern by a random number of minutes within that day's own session
    length: a different shift each day, from 0 to n_minutes[d] - 1, every value equally likely.
    A shift of k moves the holding of minute m to minute m + k, wrapping around the session's end."""
    W = np.asarray(W, dtype=np.float64)
    n = panel.n_minutes
    shift = rng.integers(0, n)                      # one draw per day
    out = np.zeros_like(W)                          # nothing is held beyond the session
    for length in np.unique(n):                     # the full sessions together, the early closes together
        days = np.nonzero(n == length)[0]
        session = W[days, :length]
        twice = np.concatenate([session, session], axis=1)      # the pattern laid end to end with itself
        # the rotated day is the stretch of `twice` that starts at minute length - shift
        stretches = sliding_window_view(twice, length, axis=1)      # days x (length + 1) starts x symbols x length
        rotated = stretches[np.arange(len(days)), length - shift[days]]
        out[days, :length] = rotated.transpose(0, 2, 1)
    return out


def twin_test(W, panel: MinutePanel, costs: IntradayCostModel | None, kind: str, n: int = 500, seed: int = 3,
              null_weights=None) -> dict:
    """Run n twins of the rule and say how many did at least as well.

    actual_annual     the rule's mean daily net return x 252
    twin_mean_annual  the mean of the same number across the twins
    twin_p95_annual   its 95th percentile across the twins
    percentile        the share of twins strictly below the rule, times 100
    p_value           (1 + number of twins whose mean net daily return is at least the rule's) / (1 + n)

    kind is "day_shuffle", "time_shift" or "custom" (then null_weights(panel, rng) supplies each
    twin, and is handed panel.for_rules()); any other kind raises ValueError. `applicable` is
    False, and the p-value and the percentile NaN, when the rule never trades, or when the first
    20 twins (all of them if n is below 20) equal the rule's own weights: a rule with the same
    pattern every day cannot be tested by shuffling days.
    """
    if kind not in KINDS:
        raise ValueError(f"unknown twin kind {kind!r}; use one of {KINDS}")
    if kind == "custom" and null_weights is None:
        raise ValueError('kind "custom" needs null_weights(panel, rng)')
    if n < 1:
        raise ValueError("n must be at least 1")
    costs = costs or IntradayCostModel()
    W = engine._checked(W, panel)
    market = engine._market(panel, costs)
    daily = engine._daily_net(W, market)
    actual = float(daily.mean()) if len(daily) else float("nan")

    def not_applicable(twins_run: int) -> dict:
        return {"kind": kind, "applicable": False, "actual_annual": actual * TRADING_DAYS,
                "twin_mean_annual": float("nan"), "twin_p95_annual": float("nan"), "p_value": float("nan"),
                "percentile": float("nan"), "n_twins": twins_run}

    if not engine._effective(W, market)[0].any():       # the rule never holds anything: there is nothing to compare
        return not_applicable(0)
    rng = np.random.default_rng(seed)
    null = np.empty(n)
    looked_at = min(SAME_AS_RULE_TWINS, n)              # the first 20 twins, or all of them if there are fewer
    all_the_rule_itself = True
    for_rules = panel.for_rules() if kind == "custom" else None
    for j in range(n):
        if kind == "day_shuffle":
            twin = day_shuffle(W, panel, rng)
        elif kind == "time_shift":
            twin = time_shift(W, panel, rng)
        else:
            twin = null_weights(for_rules, rng)
            if twin is None:
                raise ValueError("null_weights(panel, rng) returned None: there is no custom twin")
            twin = engine._checked(twin, panel)
        if all_the_rule_itself and j < looked_at:
            all_the_rule_itself = bool(np.array_equal(twin, W))
        if all_the_rule_itself and j == looked_at - 1:
            return not_applicable(looked_at)            # those twins are the rule itself: this twin tests nothing
        null[j] = engine._daily_net(twin, market).mean()
    return {
        "kind": kind, "applicable": True,
        "actual_annual": actual * TRADING_DAYS,
        "twin_mean_annual": float(null.mean() * TRADING_DAYS),
        "twin_p95_annual": float(np.percentile(null, 95) * TRADING_DAYS),
        "p_value": float((1 + (null >= actual).sum()) / (1 + n)),
        "percentile": float((null < actual).mean() * 100.0),
        "n_twins": int(n),
    }
