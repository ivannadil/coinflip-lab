"""Pins for League 1's drafts L09 to L16 as code (qlab/intraday/rules_b.py). PAPER research only.

Each class must do exactly what its draft in research/drafts/league-1/ says, under
research/CONVENTIONS-INTRADAY.md (version 1.3). The tests come in six parts:

  1. The contract: names, baseline parameters, neighbours and symbols, read from the drafts.
  2. Hand-built panels, one group per draft. The expected holdings are worked out by hand in
     the comments. A comment starting "catches:" names a wrong version of the rule that fails
     the assertion beside it.
  3. The drafts again as plain loops (slow, sharing no code with rules_b), compared with the
     classes on random panels that have missing minutes, late first trades and early closes.
  4. The custom coin-flip twins of L09, L10, L14 and L15: what they keep and what they randomise.
  5. The look-ahead test on every class, for its baseline and each neighbour, and one cheating
     variant per class that the test must catch.
  6. Speed.

Synthetic prices prove the software, never the market. No rule is run on real prices here.

How a hand-built panel is written (class Sheet): every bar of a day opens and closes at one
price until a step. step(day, symbol, m, price) makes the bar of minute m close at `price`
and every later bar of that day sit there, so P[m-1] is still the old price and P[m] is the
new one. P[m] is the drafts' "last traded price at the end of minute m".
"""
from __future__ import annotations

import math
import statistics
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from qlab import cal
from qlab.intraday import leak, twins
from qlab.intraday import rules_b as rb
from qlab.intraday.base import IntradayStrategy
from qlab.intraday.engine import run_intraday
from qlab.intraday.panel import MinutePanel

from .synth_minute import random_minute_panel

NAN = float("nan")
M = 390                             # minutes in a full session
EARLY = 210                         # minutes in a session that closes at 13:00
SECTORS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]      # the drafts' list, in their order
DRAFTS = Path(__file__).resolve().parents[1] / "research" / "drafts" / "league-1"
CLASSES = {
    "L09": rb.SectorResidualFallReversal, "L10": rb.SectorEndOfDayLoser,
    "L11": rb.LateDayContinuationLargeMove, "L12": rb.LateDayReversalLargeFall,
    "L13": rb.SectorSameSlotPeriodicity, "L14": rb.LaggardOfPairReversion,
    "L15": rb.ScheduledReleaseFallFade, "L16": rb.FirstHalfHourMomentumVolatile,
}


# =====================================================================================
# Helpers
# =====================================================================================
def _front_matter(draft_id: str) -> dict:
    """The header of a draft: its strategy name, baseline parameters, neighbours and twin."""
    (path,) = DRAFTS.glob(f"{draft_id}-*.md")
    _, header, _ = path.read_text().split("---", 2)
    return yaml.safe_load(header)


def _settings(draft_id: str) -> list[dict]:
    """The baseline (no changes) and each neighbour's changes, from the draft's header."""
    return [{}] + [dict(n["params"]) for n in _front_matter(draft_id)["neighbors"]]


def _sessions(start: str, n: int) -> pd.DatetimeIndex:
    days = cal.sessions(start, pd.Timestamp(start) + pd.Timedelta(days=int(1.6 * n) + 15))[:n]
    assert len(days) == n
    return days


class Sheet:
    """A hand-written panel of full sessions. Until a line says otherwise every bar of every
    day opens and closes at `price`, every minute has a trade of 100 shares, every night
    return is 0, no split has happened and no day is an event day."""

    def __init__(self, symbols, n_days: int, price: float = 100.0, start: str = "2019-03-04"):
        self.symbols = list(symbols)
        D, N = n_days, len(self.symbols)
        self.days = _sessions(start, D)
        self.o = np.full((D, M, N), float(price))
        self.c = self.o.copy()
        self.v = np.full((D, M, N), 100.0)
        self.n_minutes = np.full(D, M, dtype=np.int64)
        self.overnight = np.zeros((D, N))
        self.split_factor = np.ones((D, N))
        self.flags = {name: np.zeros(D, dtype=np.int64) for name in ("fomc", "cpi", "empsit")}

    def _i(self, symbol: str) -> int:
        return self.symbols.index(symbol)

    def step(self, day: int, symbol: str, minute: int, price: float) -> None:
        """The bar of `minute` closes at `price`; every later bar of the day opens and closes there."""
        i = self._i(symbol)
        self.c[day, minute:, i] = price
        self.o[day, minute + 1:, i] = price

    def move(self, day: int, symbol: str, minute: int, by: float) -> None:
        """A step of `by` (0.01 is +1%) from the price the bar of `minute` opens at."""
        self.step(day, symbol, minute, self.o[day, minute, self._i(symbol)] * (1.0 + by))

    def no_trade(self, day: int, symbol: str, first: int, last: int) -> None:
        """No trade in minutes first to last (both included)."""
        i = self._i(symbol)
        self.o[day, first:last + 1, i] = np.nan
        self.c[day, first:last + 1, i] = np.nan
        self.v[day, first:last + 1, i] = 0.0

    def night(self, day: int, symbol: str, value: float) -> None:
        self.overnight[day, self._i(symbol)] = value

    def early(self, day: int) -> None:
        """A 13:00 close: the session has 210 minutes."""
        self.n_minutes[day] = EARLY

    def flag(self, name: str, day: int) -> None:
        self.flags[name][day] = 1

    def panel(self, early_flag: bool = True) -> MinutePanel:
        known = {name: pd.Series(values.copy(), index=self.days) for name, values in self.flags.items()}
        if early_flag:
            known["early_close"] = pd.Series((self.n_minutes < M).astype(np.int64), index=self.days)
        o, c = self.o.copy(), self.c.copy()
        return MinutePanel(self.days, self.symbols, o, np.fmax(o, c), np.fmin(o, c), c, self.v.copy(),
                           self.n_minutes.copy(), vw=(o + c) / 2.0, overnight=self.overnight.copy(),
                           split_factor=self.split_factor.copy(), known=known)


def _runs(W: np.ndarray, symbols: list[str]) -> list[tuple[int, int, int, str]]:
    """The weight array as a list of holdings (day, first minute, last minute, symbol), after
    checking that every weight is exactly 0 or 1 and at most one symbol is held in a minute.
    With that check the list says everything the array does."""
    assert W.ndim == 3 and W.shape[1] == M and W.shape[2] == len(symbols), W.shape
    assert np.isin(W, (0.0, 1.0)).all(), "a weight that is neither 0 nor 1"
    assert (W.sum(axis=2) <= 1.0).all(), "two funds at once"
    out = []
    for d, i in zip(*np.nonzero(W.any(axis=1))):
        held = np.flatnonzero(W[d, :, i])
        for chunk in np.split(held, np.flatnonzero(np.diff(held) > 1) + 1):
            out.append((int(d), int(chunk[0]), int(chunk[-1]), symbols[i]))
    return sorted(out)


def _own(rule, panel: MinutePanel) -> list[str]:
    """The rule's symbols in the panel's order: the columns of its weight array."""
    return [s for s in panel.symbols if s in set(rule.symbols)]


def _held(rule, panel: MinutePanel) -> list[tuple[int, int, int, str]]:
    """The rule's holdings on the panel, as a rule is handed it (the for_rules() view)."""
    W = rule.weights(panel.for_rules())
    assert W.shape[0] == len(panel.days)
    return _runs(W, _own(rule, panel))


def _last_half_hour(days, symbol: str) -> list[tuple[int, int, int, str]]:
    return [(d, 360, 389, symbol) for d in days]


def _sub(p: MinutePanel, symbols) -> MinutePanel:
    """The panel for some of its symbols, in the order given: what a runner builds for a rule."""
    cols = [p.symbols.index(s) for s in symbols]
    return MinutePanel(p.days, list(symbols), p.o[:, :, cols], p.h[:, :, cols], p.l[:, :, cols], p.c[:, :, cols],
                       p.v[:, :, cols], p.n_minutes, vw=p.vw[:, :, cols], overnight=p.overnight[:, cols],
                       day_return=p.day_return[:, cols], split_factor=p.split_factor[:, cols], aux=p.aux, known=p.known)


# =====================================================================================
# 1. The contract: each class is its draft
# =====================================================================================
@pytest.mark.parametrize("draft_id", sorted(CLASSES))
def test_name_defaults_and_neighbours_are_the_drafts(draft_id):
    head, cls = _front_matter(draft_id), CLASSES[draft_id]
    assert head["id"] == draft_id and head["engine"] == "intraday"
    assert issubclass(cls, IntradayStrategy)
    assert cls.name == head["strategy"]
    assert cls.defaults == head["params"]
    assert rb.REGISTRY_B[cls.name] is cls
    assert cls.__doc__ and f"Draft {draft_id}" in cls.__doc__              # the docstring names its draft
    assert cls().params == head["params"]
    assert 1 <= len(head["neighbors"]) <= 4
    for neighbour in head["neighbors"]:
        rule = cls(**neighbour["params"])                                   # every neighbour is reachable through parameters
        assert rule.params == {**head["params"], **neighbour["params"]}
        assert rule.params != head["params"]
    # a custom twin exactly where the draft declares one
    has_custom_twin = cls.null_weights is not IntradayStrategy.null_weights
    assert has_custom_twin == (head["null"] == "custom")


def test_registry_holds_the_eight_classes_and_nothing_else():
    assert list(rb.REGISTRY_B) == [
        "sector_residual_fall_reversal", "sector_end_of_day_loser", "late_day_continuation_large_move",
        "late_day_reversal_large_fall", "sector_same_slot_periodicity", "laggard_of_pair_reversion",
        "scheduled_release_fall_fade", "first_half_hour_momentum_volatile"]
    assert list(rb.REGISTRY_B.values()) == [CLASSES[k] for k in sorted(CLASSES)]


def test_symbols_follow_the_drafts():
    assert rb.SECTOR_FUNDS == SECTORS
    assert rb.SectorResidualFallReversal().symbols == SECTORS + ["SPY"]        # SPY is read, never held
    assert rb.SectorEndOfDayLoser().symbols == SECTORS
    assert rb.SectorEndOfDayLoser(relative_to_spy=True).symbols == SECTORS + ["SPY"]
    assert rb.LateDayContinuationLargeMove().symbols == ["SPY"]
    assert rb.LateDayContinuationLargeMove(symbol="QQQ").symbols == ["QQQ"]
    assert rb.LateDayReversalLargeFall().symbols == ["SPY"]
    assert rb.LateDayReversalLargeFall(symbol="IWM").symbols == ["IWM"]
    assert rb.SectorSameSlotPeriodicity().symbols == SECTORS
    assert rb.LaggardOfPairReversion().symbols == ["SPY", "DIA"]                # A then B
    assert rb.LaggardOfPairReversion(pair="QQQ,XLK").symbols == ["QQQ", "XLK"]
    assert rb.ScheduledReleaseFallFade().symbols == ["SPY"]
    assert rb.FirstHalfHourMomentumVolatile().symbols == ["SPY"]


@pytest.mark.parametrize("cls, bad", [
    (rb.SectorResidualFallReversal, {"z_entry": -1.0}), (rb.SectorResidualFallReversal, {"hold_minutes": 0}),
    (rb.SectorResidualFallReversal, {"hold_minutes": 30.5}), (rb.SectorResidualFallReversal, {"check_every": 0}),
    (rb.SectorResidualFallReversal, {"lookback_sessions": 0}), (rb.SectorResidualFallReversal, {"z_entry": NAN}),
    (rb.SectorResidualFallReversal, {"z_entry": "2"}), (rb.SectorResidualFallReversal, {"window": 20}),
    # the order at minute 360 may read nothing later than minute 359
    (rb.SectorEndOfDayLoser, {"signal_end_minute": 360}), (rb.SectorEndOfDayLoser, {"signal_end_minute": -1}),
    (rb.SectorEndOfDayLoser, {"relative_to_spy": "false"}), (rb.SectorEndOfDayLoser, {"relative_to_spy": 1}),
    (rb.LateDayContinuationLargeMove, {"move_mult": -0.5}), (rb.LateDayContinuationLargeMove, {"symbol": ""}),
    (rb.LateDayContinuationLargeMove, {"lookback_sessions": True}), (rb.LateDayReversalLargeFall, {"move_mult": None}),
    (rb.LateDayReversalLargeFall, {"symbol": 7}), (rb.SectorSameSlotPeriodicity, {"skip_first_slot": "no"}),
    (rb.SectorSameSlotPeriodicity, {"lookback_sessions": 0}), (rb.LaggardOfPairReversion, {"pair": "SPY"}),
    (rb.LaggardOfPairReversion, {"pair": "SPY,SPY"}), (rb.LaggardOfPairReversion, {"pair": "SPY,DIA,QQQ"}),
    (rb.LaggardOfPairReversion, {"pair": ["SPY", "DIA"]}), (rb.LaggardOfPairReversion, {"z_entry": math.inf}),
    (rb.ScheduledReleaseFallFade, {"hold_minutes": 0}), (rb.ScheduledReleaseFallFade, {"move_mult": -1}),
    (rb.FirstHalfHourMomentumVolatile, {"measure": "range"}), (rb.FirstHalfHourMomentumVolatile, {"vol_ratio": -1.5}),
    (rb.FirstHalfHourMomentumVolatile, {"signal_end_minute": 29}),         # L01's parameters are not L16's
])
def test_bad_parameters_are_refused(cls, bad):
    with pytest.raises(ValueError):
        cls(**bad)


def test_a_panel_without_the_rules_symbols_or_calendar_is_refused():
    sheet = Sheet(["SPY"], 3)
    for cls in (rb.SectorResidualFallReversal, rb.SectorEndOfDayLoser, rb.SectorSameSlotPeriodicity,
                rb.LaggardOfPairReversion):
        with pytest.raises(ValueError, match="the panel has no"):
            cls().weights(sheet.panel())
    for cls in (rb.LateDayContinuationLargeMove, rb.LateDayReversalLargeFall, rb.FirstHalfHourMomentumVolatile,
                rb.ScheduledReleaseFallFade):
        with pytest.raises(ValueError, match="the panel has no"):
            cls(symbol="QQQ").weights(sheet.panel())
    # L15 cannot know an event day without the calendar: it fails rather than report "no trades"
    p = sheet.panel()
    del p.known["cpi"]
    with pytest.raises(ValueError, match="calendar"):
        rb.ScheduledReleaseFallFade().weights(p)


@pytest.mark.parametrize("draft_id", sorted(CLASSES))
def test_sessions_that_are_not_390_minutes_are_never_traded(draft_id):
    """A panel of thirty-minute test sessions, and a panel of 13:00 closes only: nothing is
    held and nothing fails (with too little history a rule holds nothing)."""
    rule = CLASSES[draft_id]()
    short = random_minute_panel(n_days=30, n_slots=30, symbols=rule.symbols, seed=3)
    for name in ("fomc", "cpi", "empsit"):
        short.known[name] = pd.Series(1, index=short.days)
    W = rule.weights(short.for_rules())
    assert W.shape == (30, 30, len(rule.symbols)) and not W.any()
    early = random_minute_panel(n_days=30, n_slots=M, symbols=rule.symbols, seed=3,
                                early_close={d: EARLY for d in range(30)})
    for name in ("fomc", "cpi", "empsit"):
        early.known[name] = pd.Series(1, index=early.days)
    W = rule.weights(early.for_rules())
    assert W.shape == (30, M, len(rule.symbols)) and not W.any()
    none = early.truncate_days(0)
    assert rule.weights(none.for_rules()).shape == (0, M, len(rule.symbols))


# =====================================================================================
# 2a. L10: at 15:30 the sector fund down most since yesterday's close
# =====================================================================================
def _l10_sheet(symbols) -> Sheet:
    """Ten days, the nine sector funds at 100 (and SPY when it is listed). C0 = o[f] / (1 + overnight)."""
    s = Sheet(symbols, 10)
    # day 0: XLE is down 1% by 15:00, XLK down 1.5%            -> XLK
    s.step(0, "XLE", 100, 99.0)
    s.step(0, "XLK", 200, 98.5)
    # day 1: XLF opened 2% below yesterday's close and never moved (C0 = 100 / 0.98, r = -2%);
    #        XLB is down 1% on the day                         -> XLF: the night's return counts
    s.night(1, "XLF", -0.02)
    s.step(1, "XLB", 10, 99.0)
    # day 2: XLI and XLY are both down exactly 1%              -> XLI, the first of the two in the list
    s.step(2, "XLI", 50, 99.0)
    s.step(2, "XLY", 50, 99.0)
    # day 3: XLP is down 0.5% at the end of minute 329 (15:00); XLV falls 10% in minute 330
    #        -> XLP at 15:00. With the signal read at 15:30 (minute 359) -> XLV
    s.step(3, "XLP", 329, 99.5)
    s.step(3, "XLV", 330, 90.0)
    # day 4: a 13:00 close                                     -> no trade
    s.early(4)
    s.step(4, "XLE", 50, 90.0)
    # day 5: XLU fell 5% but its night return is missing (not ranked); XLY is down 1% -> XLY
    s.night(5, "XLU", NAN)
    s.step(5, "XLU", 5, 95.0)
    s.step(5, "XLY", 60, 99.0)
    # day 6: XLU and XLV have no night return and XLY's first trade is at minute 330: six funds
    #        are ranked at 15:00                               -> no trade
    #        at 15:30 XLY has traded: seven are ranked, XLB (down 1%) is the lowest -> XLB
    s.night(6, "XLU", NAN)
    s.night(6, "XLV", NAN)
    s.no_trade(6, "XLY", 0, 329)
    s.step(6, "XLB", 20, 99.0)
    # day 7: XLU (down 50%) and XLV have no night return: exactly seven are ranked; XLK is down 1% -> XLK
    s.night(7, "XLU", NAN)
    s.night(7, "XLV", NAN)
    s.step(7, "XLU", 5, 50.0)
    s.step(7, "XLK", 300, 99.0)
    # day 8: XLP's first trade of the day is the bar of minute 329, at 97, after a night return
    #        of -3%: C0 = 97 / 0.97 = 100, r = -3%. XLB is down 1% -> XLP (a trade "by the signal minute")
    s.no_trade(8, "XLP", 0, 328)
    s.o[8, 329:, s._i("XLP")] = 97.0
    s.c[8, 329:, s._i("XLP")] = 97.0
    s.night(8, "XLP", -0.03)
    s.step(8, "XLB", 20, 99.0)
    # day 9: nothing moves: nine returns of exactly 0          -> XLB, the first in the list
    return s


def test_l10_buys_the_days_loser_for_the_last_half_hour():
    p = _l10_sheet(SECTORS).panel()
    want = [(0, "XLK"), (1, "XLF"), (2, "XLI"), (3, "XLP"), (5, "XLY"), (7, "XLK"), (8, "XLP"), (9, "XLB")]
    # catches: ignoring the night's return (day 1 gives XLB); the last of two tied funds (day 2 gives XLY);
    # reading the price at 15:30 or at the close (day 3 gives XLV); ranking a fund with no night return
    # (days 5 and 7 give XLU); trading with six funds (day 6); refusing seven (day 7); "a trade before
    # the signal minute" instead of "by" it (day 8 gives XLB)
    assert _held(rb.SectorEndOfDayLoser(), p) == [(d, 360, 389, fund) for d, fund in want]
    run_intraday(rb.SectorEndOfDayLoser().weights(p.for_rules()), p)        # and the engine accepts the weights


def test_l10_neighbour_reads_the_signal_at_1530():
    p = _l10_sheet(SECTORS).panel()
    want = [(0, "XLK"), (1, "XLF"), (2, "XLI"), (3, "XLV"), (5, "XLY"), (6, "XLB"), (7, "XLK"), (8, "XLP"), (9, "XLB")]
    assert _held(rb.SectorEndOfDayLoser(signal_end_minute=359), p) == [(d, 360, 389, fund) for d, fund in want]


def test_l10_relative_to_spy_ranks_the_same_fund_and_needs_spys_return():
    s = _l10_sheet(SECTORS + ["SPY"])
    s.step(0, "SPY", 30, 97.0)              # SPY down 3%: every fund beat it, the order of the funds is unchanged
    s.night(2, "SPY", 0.01)
    s.night(9, "SPY", NAN)                  # day 9: SPY's own return is unknown, so nothing can be ranked
    s.no_trade(8, "SPY", 0, 329)            # day 8: SPY has no trade by 15:00
    p = s.panel()
    rule = rb.SectorEndOfDayLoser(relative_to_spy=True)
    want = [(0, "XLK"), (1, "XLF"), (2, "XLI"), (3, "XLP"), (5, "XLY"), (7, "XLK")]
    assert _held(rule, p) == [(d, 360, 389, fund) for d, fund in want]
    W = rule.weights(p.for_rules())
    assert W.shape == (10, M, 10) and not W[:, :, p.symbols.index("SPY")].any()      # SPY is never held
    # the baseline on a panel that also carries SPY returns the nine funds' columns only
    assert rb.SectorEndOfDayLoser().weights(p.for_rules()).shape == (10, M, 9)


def test_l10_ties_follow_the_drafts_list_whatever_the_panels_order():
    """The weight columns follow the panel's order; "the first in the list" is the draft's list."""
    backwards = _l10_sheet(SECTORS[::-1]).panel()
    forwards = _l10_sheet(SECTORS).panel()
    rule = rb.SectorEndOfDayLoser()
    assert _held(rule, backwards) == _held(rule, forwards)                 # day 2 is XLI and day 9 XLB in both
    np.testing.assert_array_equal(rule.weights(backwards.for_rules()), rule.weights(forwards.for_rules())[:, :, ::-1])


def test_l10_early_close_is_told_by_the_calendar_flag_or_by_the_length():
    """known["early_close"] and the session's length each mark an early close."""
    s = _l10_sheet(SECTORS)
    p = s.panel(early_flag=False)                                           # no flag on the panel: day 4 is short all the same
    assert 4 not in {d for d, *_ in _held(rb.SectorEndOfDayLoser(), p)}
    flagged = s.panel()
    flagged.known["early_close"].iloc[0] = 1                                # the calendar says day 0 closes early
    assert [d for d, *_ in _held(rb.SectorEndOfDayLoser(), flagged)] == [1, 2, 3, 5, 7, 8, 9]


# =====================================================================================
# 2b. L11 and L12: SPY's last half hour after a large rise / fall since yesterday's close
# =====================================================================================
Q = 0.25            # a daily return that is exact in binary, so that "r equals the yardstick" can be tested


def _filler(s: Sheet, day: int, symbol: str = "SPY") -> None:
    """A day at 64 until its last bar, which closes at 80 (even days) or 48 (odd days):
    R = (1 + 0) x L / o[f] - 1 = +0.25 or -0.25, while the move to 15:30 is 0."""
    s.step(day, symbol, 389, 80.0 if day % 2 == 0 else 48.0)


def _threshold_sheet(symbol: str = "SPY") -> Sheet:
    """Twenty filler days, then six test days. Every window of 20 days holds ten returns of
    +0.25 and ten of -0.25, so sigmaD = 0.25 exactly on days 20 to 25."""
    s = Sheet([symbol], 26, price=64.0)
    for d in range(20):
        _filler(s, d, symbol)
    s.step(20, symbol, 359, 80.0)           # up 25% by the end of minute 359: r = 0.25 = sigmaD       (R = +0.25)
    s.step(21, symbol, 359, 48.0)           # down 25% by the end of minute 359: r = -0.25             (R = -0.25)
    s.step(22, symbol, 360, 80.0)           # the same rise one minute later: r = 0 at 15:30           (R = +0.25)
    s.step(23, symbol, 360, 48.0)           # the same fall one minute later                           (R = -0.25)
    s.step(24, symbol, 100, 76.8)           # up 20% at 15:30, 25% at the close: r = 0.2               (R = +0.25)
    s.step(24, symbol, 389, 80.0)
    s.step(25, symbol, 100, 51.2)           # down 20% at 15:30, 25% at the close: r = -0.2            (R = -0.25)
    s.step(25, symbol, 389, 48.0)
    return s


def test_l11_holds_the_last_half_hour_after_a_rise_of_one_daily_standard_deviation():
    p = _threshold_sheet().panel()
    # day 20: r = 80/64 - 1 = 0.25 and sigmaD = 0.25: "at least" includes equal
    # catches: > instead of >=; a standard deviation dividing by n-1 (0.2565 > 0.25); reading minute 360
    # (day 22 would trade); the sign reversed (day 21); the panel's day_return, which this panel leaves blank
    assert _held(rb.LateDayContinuationLargeMove(), p) == _last_half_hour([20], "SPY")
    # neighbour: half a standard deviation (0.125). Day 24's r = 0.2 now counts.
    assert _held(rb.LateDayContinuationLargeMove(move_mult=0.5), p) == _last_half_hour([20, 24], "SPY")
    run_intraday(rb.LateDayContinuationLargeMove().weights(p.for_rules()), p)


def test_l12_holds_the_last_half_hour_after_a_fall_of_one_daily_standard_deviation():
    p = _threshold_sheet().panel()
    # day 21: r = 48/64 - 1 = -0.25 = -sigmaD. catches: < instead of <=; L11's sign; reading minute 360 (day 23)
    assert _held(rb.LateDayReversalLargeFall(), p) == _last_half_hour([21], "SPY")
    assert _held(rb.LateDayReversalLargeFall(move_mult=0.5), p) == _last_half_hour([21, 25], "SPY")
    run_intraday(rb.LateDayReversalLargeFall().weights(p.for_rules()), p)


def test_l11_and_l12_neighbours_trade_the_other_fund():
    for cls, symbol, day in ((rb.LateDayContinuationLargeMove, "QQQ", 20), (rb.LateDayReversalLargeFall, "IWM", 21)):
        p = _threshold_sheet(symbol).panel()
        assert _held(cls(symbol=symbol), p) == _last_half_hour([day], symbol)


def _night_sheet() -> Sheet:
    """The daily returns come from the night, not from the day. Even filler days open 25% up
    (overnight +0.25), give it back by minute 10 (64 x 0.8 = 51.2) and end at 64; odd days the
    reverse. So R = (1 +- 0.25) x 64/64 - 1 = +-0.25 while r at 15:30 is 0. sigmaD = 0.25."""
    s = Sheet(["SPY"], 23, price=64.0)
    for d in range(20):
        up = d % 2 == 0
        s.night(d, "SPY", Q if up else -Q)
        s.step(d, "SPY", 10, 64.0 / (1 + Q) if up else 64.0 / (1 - Q))
        s.step(d, "SPY", 389, 64.0)
    return s


def test_l11_and_l12_measure_the_move_from_yesterdays_close_and_the_daily_return_night_times_day():
    s = _night_sheet()
    # day 20: opens 30% up and stays there: r = 64 / (64 / 1.3) - 1 = 0.3 >= 0.25      -> L11 holds
    s.night(20, "SPY", 0.30)
    # day 21: no gap, up 10% by minute 100: r = 0.1 < sigmaD (about 0.25)             -> nobody holds
    s.step(21, "SPY", 100, 70.4)
    # day 22: opens 30% down and stays there: r = -0.3. The window (days 2 to 21) holds nine +0.25,
    # nine -0.25, 0.3 and 0.1: mean 0.02, mean square 1.225 / 20, sigmaD = sqrt(0.06125 - 0.0004) = 0.2467
    s.night(22, "SPY", -0.30)
    p = s.panel()
    # catches: r measured from today's open (0 on days 20 and 22: no trade); R without the night's return
    # (every R is 0 until day 20, sigmaD = 0 and day 21's r = 0.1 would trade)
    assert _held(rb.LateDayContinuationLargeMove(), p) == _last_half_hour([20], "SPY")
    assert _held(rb.LateDayReversalLargeFall(), p) == _last_half_hour([22], "SPY")


def _history_sheet(sign: int) -> Sheet:
    """Forty days of fillers (R = +0.25 on even days, -0.25 on odd days, nothing by 15:30) with
    "big days" on which the fund has moved 50% by minute 100 and stays there (r = R = sign x 0.5)."""
    s = Sheet(["SPY"], 40, price=64.0)
    for d in range(40):
        _filler(s, d)
    for d in (14, 15, 16, 36, 37):
        s.o[d, :, 0] = s.c[d, :, 0] = 64.0                                  # not a filler
        s.step(d, "SPY", 100, 64.0 * (1 + sign * 0.5))
    for d in range(16, 22):
        s.night(d, "SPY", NAN)                                              # six days with no night return
    s.no_trade(7, "SPY", 0, 4)              # day 7's first trade is the bar of minute 5: R[7] is still known, from o[5]
    return s


@pytest.mark.parametrize("cls, sign", [(rb.LateDayContinuationLargeMove, +1), (rb.LateDayReversalLargeFall, -1)])
def test_l11_and_l12_need_fifteen_known_daily_returns_and_todays_night_return(cls, sign):
    p = _history_sheet(sign).panel()
    # day 14: fourteen earlier returns                                       -> no trade
    # day 15: fifteen (days 0 to 14): fourteen of +-0.25 and one of +-0.5; sigmaD = sqrt(0.075 - (0.5/15)^2)
    #         = 0.2718 and |r| = 0.5                                         -> trade
    # day 16: overnight[16] is missing                                       -> no trade
    # day 36: the window is days 16 to 35, six of them unknown: fourteen known -> no trade
    # day 37: the window is days 17 to 36, five unknown: fifteen known       -> trade
    # catches: needing all twenty (day 15 and day 37 would not trade); needing fewer than fifteen (days 14, 36);
    # trading without today's night return (day 16); a daily return measured from the bar of minute 0
    # instead of the day's first trade (day 7 would be unknown, and day 15 would have fourteen)
    assert _held(cls(), p) == _last_half_hour([15, 37], "SPY")


@pytest.mark.parametrize("cls, sign", [(rb.LateDayContinuationLargeMove, +1), (rb.LateDayReversalLargeFall, -1)])
def test_l11_and_l12_standard_deviation_divides_by_the_number_of_known_returns(cls, sign):
    s = Sheet(["SPY"], 17, price=64.0)
    for d in range(15):
        _filler(s, d)
    s.step(15, "SPY", 100, 64.0 * (1 + sign * 0.23))        # |r| = 0.23, and it stays there
    s.step(16, "SPY", 100, 64.0 * (1 + sign * 0.26))        # |r| = 0.26
    # day 15: fifteen known returns, eight of +0.25 and seven of -0.25: mean 0.25/15, so
    #         sigmaD = sqrt(0.0625 - (0.25/15)^2) = 0.2494 > 0.23 -> no trade
    #         (dividing by the window's 20 instead of the 15 known, sigmaD would be 0.216, and a trade)
    # day 16: sixteen known returns: sigmaD = 0.247 (L11) or 0.249 (L12) <= 0.26 -> trade
    assert _held(cls(), s.panel()) == _last_half_hour([16], "SPY")


def test_l11_early_closes_count_among_the_twenty_daily_returns():
    """ "Early-close sessions count here: a daily return is a daily return." """
    s = Sheet(["SPY"], 22, price=64.0)
    for d in range(19):
        _filler(s, d)
    s.early(19)
    s.step(19, "SPY", 209, 128.0)           # a 13:00 close that doubles in its last bar: R = +1.0
    s.step(20, "SPY", 100, 83.2)            # r = 0.30 and it stays there (R = 0.30)
    s.step(21, "SPY", 100, 86.4)            # r = 0.35
    p = s.panel()
    # day 20, window days 0 to 19: ten +0.25, nine -0.25 and 1.0. mean = 1.25/20, mean square = 2.1875/20,
    #   sigmaD = sqrt(0.109375 - 0.00390625) = 0.3248 > 0.30                 -> no trade
    #   (left out, the early close would leave nineteen returns of +-0.25: sigmaD = 0.2497 and a trade)
    # day 21, window days 1 to 20: nine +0.25, nine -0.25, 1.0 and 0.3. mean = 1.3/20, mean square = 2.215/20,
    #   sigmaD = sqrt(0.11075 - 0.004225) = 0.3264 <= 0.35                   -> trade
    assert _held(rb.LateDayContinuationLargeMove(), p) == _last_half_hour([21], "SPY")


def test_l11_and_l12_use_the_first_trade_of_the_day_and_need_a_trade_by_1530():
    s = _threshold_sheet()
    s.no_trade(20, "SPY", 0, 4)             # day 20's first trade is the bar of minute 5: C0 = o[5] / (1 + 0) = 64
    s.no_trade(21, "SPY", 0, 364)           # day 21's first trade comes after 15:30, at 48
    p = s.panel()
    # catches: C0 from the bar of minute 0 (blank on day 20: no trade)
    assert _held(rb.LateDayContinuationLargeMove(), p) == _last_half_hour([20], "SPY")
    assert _held(rb.LateDayReversalLargeFall(), p) == []


# =====================================================================================
# 2c. L16: L01's last half hour, only after an unusually rough (or busy) first half hour
# =====================================================================================
# Below, F stands for the RV of a calm morning: one step of +0.1%, so F = ln(1.001) = 0.0009995.
# A rough morning has one step of 1%: RV = ln(1.01) = 0.00995, about ten times F.


def _calm(s: Sheet, day: int) -> None:
    """One step of +0.1% in minute 10: RV = ln(1.001), r1 = +0.1%, 3,000 shares in the first half hour."""
    s.step(day, "SPY", 10, 100.1)


def _l16_sheet() -> Sheet:
    s = Sheet(["SPY"], 31)
    special = {14, 15, 16, 20, 21, 22, 24, 25, 26, 27, 28, 29, 30}
    for d in range(31):
        if d not in special:
            _calm(s, d)
    s.step(14, "SPY", 5, 101.0)             # rough and up, but only fourteen earlier sessions
    s.step(15, "SPY", 5, 101.0)             # rough and up, fifteen earlier sessions
    s.step(16, "SPY", 5, 100.1)             # two steps of +0.1%: RV = sqrt(2) x a calm morning's, less than 1.5 x
    s.step(16, "SPY", 15, 100.1 * 1.001)
    s.step(20, "SPY", 5, 99.0)              # rough and down at 10:00 (r1 = -1%), up 1% a minute later
    s.step(20, "SPY", 30, 101.0)
    s.step(21, "SPY", 5, 101.0)             # rough, and back at 100 by 10:00: r1 = 0, which is not "up"
    s.step(21, "SPY", 20, 100.0)
    s.step(22, "SPY", 10, 100.0 * 1.001 ** 1.8)     # RV = 1.8 x a calm morning's
    s.step(23, "SPY", 30, 101.1)            # a calm morning that is up, then a 1% step in minute 30: too late for RV
    s.step(24, "SPY", 0, 101.0)             # the 1% step is inside the 09:30 bar: RV leaves it out, r1 = +1%
    s.night(25, "SPY", 0.02)                # a 2% gap up and a dead flat morning: RV = 0
    s.step(26, "SPY", 5, 101.0)             # rough and up 1% on the day, after a night of -3%: r1 = -2.03%
    s.night(26, "SPY", -0.03)
    s.step(27, "SPY", 5, 99.0)              # rough and down 1% on the day, after a night of +3%: r1 = +1.97%
    s.night(27, "SPY", 0.03)
    s.early(28)                             # rough and up on a 13:00 close
    s.step(28, "SPY", 5, 101.0)
    s.step(29, "SPY", 5, 101.0)             # rough and up, no night return
    s.night(29, "SPY", NAN)
    s.step(30, "SPY", 29, 101.0)            # rough and up, all of it in the bar of minute 29
    return s


def test_l16_holds_the_last_half_hour_after_a_rough_first_half_hour_that_was_up():
    p = _l16_sheet().panel()
    # RV of a rough morning = |ln(1.01)| or |ln(0.99)|, about 0.0100; of a calm one ln(1.001) = 0.0010.
    # The median of the previous 20 full sessions is a calm morning's RV on every day below: at most
    # nine of the twenty are rougher than calm and two (days 24, 25) are 0, so the tenth and eleventh
    # smallest values are both calm ones.
    # day 14: fourteen earlier sessions -> no trade.        day 15: fifteen -> trade.
    # day 16: RV = sqrt(0.001^2 + 0.001^2) = 1.41 x median.   day 20: r1 < 0 at 10:00.   day 21: r1 = 0.
    # day 22: RV = 1.8 x median >= 1.5 x median -> trade.     day 23: RV is a calm morning's.
    # day 24: RV = 0 (only the 09:30 bar moved).   day 25: RV = 0 (only the gap).
    # day 26: r1 = 101 / (100 / 0.97) - 1 < 0.   day 27: r1 = 99 / (100 / 1.03) - 1 > 0 -> trade.
    # day 28: early close.   day 29: no night return.   day 30: -> trade.
    # catches: the sum of absolute moves in place of the root of the sum of squares (day 16: 2 x median);
    # r1 read at the end of minute 30 (day 20); RV running into minute 30 (day 23) or stopping at minute 28
    # (day 30); counting the 09:30 bar's own move or the gap in RV (days 24, 25); r1 from today's open
    # instead of yesterday's close (days 26, 27); r1 >= 0 (day 21); trading with fourteen sessions (day 14)
    # or waiting for twenty (day 15)
    assert _held(rb.FirstHalfHourMomentumVolatile(), p) == _last_half_hour([15, 22, 27, 30], "SPY")
    # neighbour: twice the median. Day 22 (1.8 times) no longer counts.
    assert _held(rb.FirstHalfHourMomentumVolatile(vol_ratio=2.0), p) == _last_half_hour([15, 27, 30], "SPY")
    run_intraday(rb.FirstHalfHourMomentumVolatile().weights(p.for_rules()), p)


def test_l16_yardstick_is_the_median_of_the_sessions_that_give_a_value():
    s = Sheet(["SPY"], 43)
    for d in range(43):
        _calm(s, d)
    for d in (3, 6, 9, 12, 15):             # five mornings that fall 20%: RV = 0.223, r1 < 0
        s.o[d, :, 0] = s.c[d, :, 0] = 100.0
        s.step(d, "SPY", 5, 80.0)
    for d in (20, 21, 27, 41, 42):          # rough and up
        s.o[d, :, 0] = s.c[d, :, 0] = 100.0
        s.step(d, "SPY", 5, 101.0)
    for d in range(21, 27):                 # six days with no trade in the 09:30 bar: RV has no first term
        s.no_trade(d, "SPY", 0, 0)
    p = s.panel()
    # day 20: the twenty earlier values are fifteen calm ones and five of 0.223. Their median is a calm
    #         morning's (0.0010); their mean is 0.0565. RV = 0.00995 -> trade by the median, not by the mean.
    # day 21: rough and up, but the 09:30 bar has no trade: RV does not exist -> no trade.
    # day 27: the window is days 7 to 26; days 21 to 26 give no value: fourteen values -> no trade.
    # day 41: the window is days 21 to 40: fourteen values again -> no trade.
    # day 42: the window is days 22 to 41: fifteen values -> trade.
    # catches: the mean in place of the median (day 20); an RV that skips its missing terms (days 21, 27, 41);
    # counting sessions rather than values (days 27, 41)
    assert _held(rb.FirstHalfHourMomentumVolatile(), p) == _last_half_hour([20, 42], "SPY")


@pytest.mark.parametrize("multiple, traded", [(2.9, False), (3.1, True)])
def test_l16_median_of_an_even_number_of_values_is_the_mean_of_the_middle_two(multiple, traded):
    s = Sheet(["SPY"], 21)
    for d in range(20):                     # even days: RV = F and up. Odd days: RV = 3F and down (never held)
        s.step(d, "SPY", 10, 100.0 * 1.001 ** (1 if d % 2 == 0 else -3))
    s.step(20, "SPY", 10, 100.0 * 1.001 ** multiple)
    # the twenty earlier values are ten of F and ten of 3F: the median is 2F and the bar is 3F.
    # catches: the lower of the middle two (bar 1.5F: 2.9F would trade); the upper (bar 4.5F: 3.1F would not)
    assert _held(rb.FirstHalfHourMomentumVolatile(), s.panel()) == _last_half_hour([20] if traded else [], "SPY")


@pytest.mark.parametrize("price, traded", [(100.15002, False), (100.1501, True)])
def test_l16_volatility_is_measured_in_logs(price, traded):
    s = Sheet(["SPY"], 21)
    for d in range(20):
        _calm(s, d)
    s.step(20, "SPY", 10, price)
    # the bar is 1.5 x ln(1.001) = 0.00149925. ln(1.0015002) = 0.00149908 falls short of it and
    # ln(1.001501) = 0.00149987 clears it. catches: plain returns (0.0015002 >= 1.5 x 0.001 would trade)
    assert _held(rb.FirstHalfHourMomentumVolatile(), s.panel()) == _last_half_hour([20] if traded else [], "SPY")


def test_l16_window_is_the_earlier_full_length_sessions_only():
    """With a window of one session the yardstick is the previous full-length session's RV."""
    s = Sheet(["SPY"], 6)
    _calm(s, 0)
    s.early(1)
    s.step(1, "SPY", 5, 120.0)              # a 13:00 close with a 20% first half hour
    s.step(2, "SPY", 5, 101.0)              # rough and up: compared with day 0 (calm), not with day 1  -> trade
    s.step(3, "SPY", 5, 101.0)              # rough and up again: no rougher than day 2                 -> no trade
    _calm(s, 4)                             # calm: compared with day 3
    s.step(5, "SPY", 5, 101.0)              # rough and up: compared with day 4 (calm)                  -> trade
    rule = rb.FirstHalfHourMomentumVolatile(lookback_sessions=1)
    # catches: an early close inside the window (day 2 would not trade); today inside its own window
    # (nothing would trade: RV >= 1.5 x RV is never true); a window longer than asked for (day 3 would
    # trade against the median of days 0 and 2)
    assert _held(rule, s.panel()) == _last_half_hour([2, 5], "SPY")


def _l16_volume_sheet() -> Sheet:
    s = Sheet(["SPY"], 25)
    for d in range(25):
        _calm(s, d)                         # every morning is up 0.1%; 100 shares a minute
    s.v[14, :30, 0] = 200.0                 # 6,000 shares in the first half hour, fourteen earlier sessions
    s.v[15, :30, 0] = 200.0                 # 6,000: twice the median of 3,000
    s.v[16, :30, 0] = 199.0                 # 5,970: 1.99 times
    s.v[17, 30:60, 0] = 1000.0              # busy from 10:00 only: 3,000 in the first half hour
    s.v[18, :30, 0] = 200.0                 # 6,000, on a morning that is down
    s.o[18, :, 0] = s.c[18, :, 0] = 100.0
    s.step(18, "SPY", 10, 99.9)
    s.v[19, 29, 0] = 3100.0                 # 2,900 + 3,100 in the bar of minute 29 = 6,000
    s.v[20, 30, 0] = 5000.0                 # the bar of minute 30 is outside the half hour: 3,000
    s.split_factor[22:, 0] = 2.0            # a 2-for-1 split takes effect on day 22: every share count doubles
    s.v[22:, :, 0] = 200.0                  # an ordinary morning is now 6,000 shares
    s.v[23, :30, 0] = 400.0                 # 12,000: twice an ordinary morning on the new share basis
    return s


def test_l16_volume_neighbour_compares_share_counts_on_one_share_basis():
    p = _l16_volume_sheet().panel()
    rule = rb.FirstHalfHourMomentumVolatile(measure="volume")
    # day 15: 6,000 >= 1.5 x 3,000 -> trade.   day 16: 5,970 >= 4,500 -> trade.   day 19: -> trade.
    # day 22: 6,000 raw shares after the split. The earlier mornings, on day 22's share basis, are
    #         3,000 x 2 / 1 = 6,000: an ordinary morning -> no trade.   day 23: 12,000 >= 9,000 -> trade.
    # catches: raw shares across the split (day 22 would trade); the factor upside down (day 24 would
    # trade); minute 30 inside the half hour (day 20) or minute 29 outside it (day 19)
    assert _held(rule, p) == _last_half_hour([15, 16, 19, 23], "SPY")
    # with twice the median: 6,000 >= 2 x 3,000 and 12,000 >= 2 x 6,000 still count ("at least"), 5,970 does not
    twice = rb.FirstHalfHourMomentumVolatile(measure="volume", vol_ratio=2.0)
    assert _held(twice, p) == _last_half_hour([15, 19, 23], "SPY")
    # the volatility measure sees thirty identical mornings and never trades
    assert _held(rb.FirstHalfHourMomentumVolatile(), p) == []


def test_l16_needs_a_trade_by_ten_oclock():
    s = _l16_sheet()
    s.no_trade(15, "SPY", 0, 29)            # day 15's first trade is the bar of minute 30
    s.no_trade(30, "SPY", 3, 29)            # day 30 trades in minutes 0 to 2 only, then again from minute 30 (at 101):
    #                                         P[29] is the price carried from minute 2 (100): r1 = 0 and RV = 0
    assert _held(rb.FirstHalfHourMomentumVolatile(), s.panel()) == _last_half_hour([22, 27], "SPY")


# =====================================================================================
# 2d. L13: in each half hour, the sector fund that did best in that half hour lately
# =====================================================================================
def _l13_pattern(s: Sheet, day: int) -> None:
    """The same half-hour pattern every day. Each fund starts the day at 100."""
    s.step(day, "XLP", 0, 100.3)            # inside the 09:30 bar: slot 0 is +0.3% measured from o[0]
    s.step(day, "XLU", 10, 99.9)            # slot 0: -0.1%
    s.step(day, "XLI", 59, 100.6)           # the last minute of slot 1 (10:00 to 10:30): +0.6%
    s.step(day, "XLB", 60, 100.7)           # the first minute of slot 2: +0.7%
    s.step(day, "XLK", 100, 100.1)          # slot 3: +0.1%
    s.step(day, "XLV", 160, 100.05)         # slot 5: +0.05%
    s.step(day, "XLE", 215, 100.2)          # slot 7: +0.2%
    s.step(day, "XLF", 389, 100.4)          # the day's last bar, slot 12: +0.4%


# the schedule that pattern earns: the best fund of each half hour, XLB (first in the list) where all are 0
L13_DAY = [(0, 29, "XLP"), (30, 59, "XLI"), (60, 89, "XLB"), (90, 119, "XLK"), (120, 149, "XLB"), (150, 179, "XLV"),
           (180, 209, "XLB"), (210, 239, "XLE"), (240, 359, "XLB"), (360, 389, "XLF")]


def _on(days, schedule) -> list[tuple[int, int, int, str]]:
    return sorted((d, a, b, fund) for d in days for a, b, fund in schedule)


def _l13_sheet(n_days: int = 22) -> Sheet:
    s = Sheet(SECTORS, n_days)
    for d in range(n_days):
        _l13_pattern(s, d)
    s.step(10, "XLY", 160, 100.6)           # once, on day 10: XLY +0.6% in slot 5
    return s


def test_l13_holds_each_half_hours_best_fund_of_the_last_twenty_sessions():
    p = _l13_sheet().panel()
    # days 0 to 14 have fewer than fifteen earlier sessions: flat. From day 15 the schedule is the same
    # every day. Slot 5: XLV averages +0.05%; XLY's one +0.6% averages 0.6 / 15 = 0.04% at most -> XLV.
    # catches: the best single day instead of the average (XLY in slot 5); slot 0 measured from P[0]
    # (XLP's move disappears: XLB); the wrong minutes in a slot (XLI and XLB swap); a last slot that
    # stops before minute 389 (XLF disappears); starting before fifteen sessions
    assert _held(rb.SectorSameSlotPeriodicity(), p) == _on(range(15, 22), L13_DAY)
    run_intraday(rb.SectorSameSlotPeriodicity().weights(p.for_rules()), p)
    # nothing of the day itself is read: the first minute is already held
    W = rb.SectorSameSlotPeriodicity().weights(p.for_rules())
    assert W[15, 0, SECTORS.index("XLP")] == 1.0 and W.sum(axis=2)[15:].min() == 1.0


def test_l13_neighbours_one_day_lag_and_skipping_the_first_half_hour():
    p = _l13_sheet().panel()
    # one-day lag: yesterday's same half hour only. Trading starts on day 1. On day 11 slot 5 goes to XLY,
    # which was up 0.6% in that half hour on day 10.
    after_xly = [(a, b, "XLY" if fund == "XLV" else fund) for a, b, fund in L13_DAY]
    want = _on([d for d in range(1, 22) if d != 11], L13_DAY) + _on([11], after_xly)
    assert _held(rb.SectorSameSlotPeriodicity(lookback_sessions=1), p) == sorted(want)
    # flat from 09:30 to 10:00
    assert _held(rb.SectorSameSlotPeriodicity(skip_first_slot=True), p) == _on(range(15, 22), L13_DAY[1:])


def _l13_early_sheet() -> Sheet:
    s = Sheet(SECTORS, 24)
    for d in range(24):
        _l13_pattern(s, d)
    s.early(12)
    s.step(12, "XLU", 100, 99.9 * 1.05)     # on the 13:00 close of day 12 XLU gains 5% in slot 3
    s.early(19)
    return s


def test_l13_skips_early_closes_in_the_window_and_stands_aside_on_them():
    p = _l13_early_sheet().panel()
    # day 15 has fourteen earlier full-length sessions (days 0 to 14 without day 12): flat. Day 16 has fifteen.
    # day 19 is a 13:00 close: flat, although its whole schedule could be worked out.
    # slot 3 stays XLK's (+0.1% a day). With day 12 in the window XLU would average 5% / 20 = 0.25%.
    assert _held(rb.SectorSameSlotPeriodicity(), p) == _on([16, 17, 18, 20, 21, 22, 23], L13_DAY)


def test_l13_ranks_a_fund_only_with_fifteen_values_and_leaves_a_slot_flat_when_none_can_be_ranked():
    s = Sheet(SECTORS, 23)
    for d in range(23):
        s.step(d, "XLY", 280, 105.0)        # XLY gains 5% in slot 9 (14:00 to 14:30) every day
        s.step(d, "XLK", 280, 104.0)        # XLK gains 4% in the same half hour
    for d in range(6):
        for fund in SECTORS:
            s.no_trade(d, fund, 0, 0)       # days 0 to 5: no fund trades in the 09:30 bar, so slot 0 has no o[0]
        s.no_trade(d, "XLY", 0, 269)        # and XLY's first trade is the bar of minute 270: no P[269]
    p = s.panel()
    # days 15 to 20: slot 0 has at most fourteen values for every fund -> flat from 09:30 to 10:00.
    #                XLY has at most fourteen values in slot 9 -> not ranked -> XLK (+4%) holds slot 9.
    # days 21, 22:   the window is days 1 to 20 (2 to 21): fifteen (sixteen) values -> slot 0 is ranked
    #                (all 0, XLB), and in slot 9 XLY's average of 5% over its fifteen values beats XLK's 4%
    #                over twenty.
    # catches: ranking on fourteen values; slot 0 measured from the day's first trade instead of o[0];
    # a sum in place of the average (XLK's twenty 4%s add up to more than XLY's fifteen 5%s)
    want = (_on(range(15, 21), [(30, 269, "XLB"), (270, 299, "XLK"), (300, 389, "XLB")])
            + _on([21, 22], [(0, 269, "XLB"), (270, 299, "XLY"), (300, 389, "XLB")]))
    assert _held(rb.SectorSameSlotPeriodicity(), p) == sorted(want)


def test_l13_ties_follow_the_drafts_list_whatever_the_panels_order():
    forwards, backwards = _l13_sheet().panel(), Sheet(SECTORS[::-1], 22)
    for d in range(22):
        _l13_pattern(backwards, d)
    backwards.step(10, "XLY", 160, 100.6)
    rule = rb.SectorSameSlotPeriodicity()
    assert _held(rule, backwards.panel()) == _held(rule, forwards)
    np.testing.assert_array_equal(rule.weights(backwards.panel()), rule.weights(forwards)[:, :, ::-1])


# =====================================================================================
# 2e. L09: a sector fund for 30 minutes after a sharp 30-minute fall that SPY did not share
# =====================================================================================
A9 = 0.002          # SPY's move in each half hour of the history: +0.2% in even slots, -0.2% in odd ones
B9 = 0.001          # each fund's residual in each half hour of the history: +0.1% one day, -0.1% the next
BETAS = {"XLB": 1.0, "XLE": 1.5, "XLF": 0.5, "XLI": 1.0, "XLK": 1.0, "XLP": 1.0, "XLU": 1.0, "XLV": 2.0, "XLY": 1.0}
L09_SYMBOLS = SECTORS + ["SPY"]


def _l09_history(s: Sheet, days, market=None, drift=None) -> None:
    """History days with yardsticks that can be worked out by hand.

    On each listed day SPY makes one move per half hour, in the bar of minute 30s + 5: +0.2% in
    even slots and -0.2% in odd ones (or market(slot)). Each fund moves beta times as much, plus a
    residual of +0.1% on the 1st, 3rd, ... listed day and -0.1% on the others (plus drift[fund]).

    Over an even number of days the residual is uncorrelated with SPY's move and averages 0, so
    the least-squares slope is the fund's beta and the residuals' standard deviation is 0.1%:
    sigma_e = 0.001. SPY's thirteen moves a day are seven of +0.2% and six of -0.2%: their mean is
    0.2% / 13, so sigma_M = 0.002 x sqrt(1 - 1/169) = 0.0019941.

    Every check on such a day sees exactly one of those moves (they are 30 minutes apart): SPY has
    moved 0.2%, more than sigma_M, and every z is +1 or -1. So a history day never trades.
    """
    for k, d in enumerate(days):
        e = B9 if k % 2 == 0 else -B9
        for slot in range(13):
            x = (A9 if slot % 2 == 0 else -A9) if market is None else market(slot)
            s.move(d, "SPY", 30 * slot + 5, x)
            for fund, beta in BETAS.items():
                s.move(d, fund, 30 * slot + 5, beta * x + e + (drift or {}).get(fund, 0.0))


def _l09_case(edit, n_history: int = 20, **params) -> list[tuple[int, int, int, str]]:
    """The rule's holdings on `n_history` history days followed by one test day, which sits at
    100 until edit(sheet, day) writes on it."""
    s = Sheet(L09_SYMBOLS, n_history + 1)
    _l09_history(s, range(n_history))
    edit(s, n_history)
    return _held(rb.SectorResidualFallReversal(**params), s.panel())


def _falls(*moves):
    """An edit: each (symbol, minute, by) is one move on the test day."""
    def edit(s: Sheet, day: int) -> None:
        for symbol, minute, by in moves:
            s.move(day, symbol, minute, by)
    return edit


def test_l09_buys_the_fund_at_the_check_after_its_fall_and_sells_thirty_minutes_later():
    # XLE falls 0.25% in minute 40 and SPY stands still: at the 10:15 check (m = 45)
    # r = P[44] / P[14] - 1 = -0.0025, e = r - 1.5 x 0 = -0.0025 and z = e / 0.001 = -2.5 <= -2.
    # At the 10:30 check the fall is still inside the 30 minutes looked at, but the rule is holding.
    # At 10:45 the holding has ended (minutes 45 to 74) and P[74] / P[44] - 1 = 0.
    # catches: a repeat signal that extends the holding (45 to 89); 29 or 31 minutes held; an entry at 44 or 46
    assert _l09_case(_falls(("XLE", 40, -0.0025))) == [(20, 45, 74, "XLE")]
    # the last bar a check may read is m - 1
    assert _l09_case(_falls(("XLE", 44, -0.0025))) == [(20, 45, 74, "XLE")]
    # a fall in the bar of minute 45 is not known at the 10:15 check; the 10:30 check sees it
    assert _l09_case(_falls(("XLE", 45, -0.0025))) == [(20, 60, 89, "XLE")]
    # the 30 minutes looked at start after P[m-31]: a fall in the bar of minute 14 is already in P[14]
    assert _l09_case(_falls(("XLE", 14, -0.0025))) == []
    assert _l09_case(_falls(("XLE", 15, -0.0025))) == [(20, 45, 74, "XLE")]
    # too small a fall: z = -1.9
    assert _l09_case(_falls(("XLE", 40, -0.0019))) == []
    # "at most -2.0": z = -2.002 enters and z = -1.998 does not. sigma_e divides by the 260 pairs: divided
    # by 259 it would be 0.0010019 and the first fall would only reach z = -1.998
    assert _l09_case(_falls(("XLE", 40, -0.002002))) == [(20, 45, 74, "XLE")]
    assert _l09_case(_falls(("XLE", 40, -0.001998))) == []


def test_l09_checks_run_from_1015_to_1515_and_a_late_holding_ends_at_the_close():
    assert _l09_case(_falls(("XLE", 20, -0.0025))) == [(20, 45, 74, "XLE")]        # 10:15 is the first check
    assert _l09_case(_falls(("XLE", 340, -0.0025))) == [(20, 345, 374, "XLE")]      # 15:15 is the last
    assert _l09_case(_falls(("XLE", 350, -0.0025))) == []                           # no check after 15:15
    # neighbour, 60 minutes: bought at 15:15, it would be sold at 16:15: it is sold at the close
    assert _l09_case(_falls(("XLE", 340, -0.0025)), hold_minutes=60) == [(20, 345, 389, "XLE")]
    # a check every 30 minutes (10:15, 10:45, ...): a fall at 10:20 waits for the 10:45 check
    assert _l09_case(_falls(("XLE", 50, -0.0025)), check_every=30) == [(20, 75, 104, "XLE")]
    assert _l09_case(_falls(("XLE", 50, -0.0025))) == [(20, 60, 89, "XLE")]


def test_l09_judges_the_fall_net_of_beta_times_spys_move_and_only_when_spys_move_is_ordinary():
    # SPY falls 0.30%, more than sigma_M = 0.199%: not an ordinary half hour. XLE (beta 1.5) falls 0.70%,
    # so e = -0.0070 + 1.5 x 0.0030 = -0.0025 and z = -2.5, but there is no entry.
    assert _l09_case(_falls(("SPY", 40, -0.003), ("XLE", 40, -0.007))) == []
    # SPY falls 0.15% (ordinary), XLE 0.475%: e = -0.00475 + 1.5 x 0.0015 = -0.0025, z = -2.5 -> XLE
    assert _l09_case(_falls(("SPY", 40, -0.0015), ("XLE", 40, -0.00475))) == [(20, 45, 74, "XLE")]
    # SPY falls 0.15%. XLE falls 0.40%: e = -0.0040 + 0.00225 = -0.00175, z = -1.75: not enough.
    # XLF (beta 0.5) falls 0.30%: e = -0.0030 + 0.00075 = -0.00225, z = -2.25 -> XLF, the smaller fall.
    # catches: z from the raw return (XLE); a beta of 1 for every fund (XLE's z would be -2.5)
    assert _l09_case(_falls(("SPY", 40, -0.0015), ("XLE", 40, -0.004), ("XLF", 40, -0.003))) == [(20, 45, 74, "XLF")]


def test_l09_market_yardstick_is_the_standard_deviation_about_the_mean_dividing_by_n():
    # sigma_M = 0.0019941. (About zero it would be 0.0020000; dividing by n-1 it would be 0.0019980.)
    # SPY falls 0.1997%: just more than sigma_M -> no entry, though XLE's z is -2.5
    assert _l09_case(_falls(("SPY", 40, -0.001997), ("XLE", 40, 1.5 * -0.001997 - 0.0025))) == []
    # SPY falls 0.1990%: just less -> entry
    assert _l09_case(_falls(("SPY", 40, -0.00199), ("XLE", 40, 1.5 * -0.00199 - 0.0025))) == [(20, 45, 74, "XLE")]


def test_l09_takes_the_lowest_z_and_on_a_tie_the_first_fund_in_the_list():
    # XLF falls 0.25% (z = -2.5), XLV 0.30% (z = -3.0)        -> XLV, not the first fund past the bar
    assert _l09_case(_falls(("XLF", 40, -0.0025), ("XLV", 40, -0.003))) == [(20, 45, 74, "XLV")]
    # XLB, XLI and XLK have the same beta and the same history: equal falls give equal z
    assert _l09_case(_falls(("XLI", 40, -0.0025), ("XLB", 40, -0.0025))) == [(20, 45, 74, "XLB")]
    assert _l09_case(_falls(("XLK", 40, -0.0025), ("XLI", 40, -0.0025))) == [(20, 45, 74, "XLI")]
    # the same on a panel whose columns run the other way: the list is the draft's, not the panel's
    s = Sheet(L09_SYMBOLS[::-1], 21)
    _l09_history(s, range(20))
    _falls(("XLK", 40, -0.0025), ("XLI", 40, -0.0025))(s, 20)
    rule = rb.SectorResidualFallReversal()
    assert _held(rule, s.panel()) == [(20, 45, 74, "XLI")]
    W = rule.weights(s.panel().for_rules())
    assert W.shape == (21, M, 10) and not W[:, :, 0].any()                  # SPY, the first column here, is never held
    run_intraday(W, s.panel())


def test_l09_a_new_entry_may_be_made_at_the_minute_a_holding_ends():
    # XLE falls 0.25% in minute 40 and again in minute 70: entries at 10:15 and, the holding having ended,
    # at 10:45. The same fund: the weight simply stays 1 from minute 45 to minute 104.
    again = _falls(("XLE", 40, -0.0025), ("XLE", 70, -0.0025))
    assert _l09_case(again) == [(20, 45, 104, "XLE")]
    # XLE falls in minute 40, XLK in minute 70: XLE is sold and XLK bought at minute 75
    switch = _falls(("XLE", 40, -0.0025), ("XLK", 70, -0.0025))
    assert _l09_case(switch) == [(20, 45, 74, "XLE"), (20, 75, 104, "XLK")]
    # neighbour, 60 minutes: XLE is held to minute 104. XLK's fall is seen at 10:45 and 11:00, while holding,
    # and is out of the 30 minutes looked at by 11:15 (minute 105), when the rule is flat again.
    assert _l09_case(switch, hold_minutes=60) == [(20, 45, 104, "XLE")]


def test_l09_neighbour_needs_three_residual_standard_deviations():
    assert _l09_case(_falls(("XLE", 40, -0.0025)), z_entry=3.0) == []
    assert _l09_case(_falls(("XLE", 40, -0.0035)), z_entry=3.0) == [(20, 45, 74, "XLE")]


def test_l09_missing_minutes_today():
    def late_fund(first_trade):
        def edit(s, d):
            s.no_trade(d, "XLE", 0, first_trade - 1)
            s.move(d, "XLE", 40, -0.0025)
        return edit
    # "a fund cannot be chosen at check m unless it has a trade at or before minute m-31 today"
    assert _l09_case(late_fund(14)) == [(20, 45, 74, "XLE")]                # a trade in minute 14 = 45 - 31
    assert _l09_case(late_fund(15)) == [(20, 60, 89, "XLE")]                # one minute later: only the 10:30 check
    assert _l09_case(late_fund(20)) == [(20, 60, 89, "XLE")]

    def late_spy(s, d):
        s.no_trade(d, "SPY", 0, 19)
        s.move(d, "XLE", 40, -0.0025)
    assert _l09_case(late_spy) == [(20, 60, 89, "XLE")]                     # "no entry at all if SPY does not"

    def gap(s, d):
        s.move(d, "XLE", 40, -0.0025)
        s.no_trade(d, "XLE", 41, 50)                                        # bridged by the last traded price
        s.no_trade(d, "SPY", 30, 44)
    assert _l09_case(gap) == [(20, 45, 74, "XLE")]


def test_l09_early_closes_no_trade_on_them_and_none_in_the_window():
    def early_day(s, d):
        s.early(d)
        s.move(d, "XLE", 40, -0.0025)
    assert _l09_case(early_day) == []
    # an early close in the middle of the history, with XLE swinging 3% each half hour while SPY sleeps.
    # It is skipped: the window is the twenty full-length sessions around it and sigma_e stays 0.001.
    # (Counted, XLE's sigma_e would be about 0.005 and its z about -0.5.)
    s = Sheet(L09_SYMBOLS, 22)
    _l09_history(s, [d for d in range(21) if d != 10])
    s.early(10)
    for slot in range(7):
        s.move(10, "XLE", 30 * slot + 5, 0.03 if slot % 2 == 0 else -0.03)
    s.move(21, "XLE", 40, -0.0025)
    assert _held(rb.SectorResidualFallReversal(), s.panel()) == [(21, 45, 74, "XLE")]


def test_l09_beta_needs_two_hundred_complete_half_hour_pairs():
    fall = _falls(("XLE", 40, -0.0025))
    assert _l09_case(fall, n_history=15) == []                              # 15 x 13 = 195 pairs
    assert _l09_case(fall, n_history=16) == [(16, 45, 74, "XLE")]           # 16 x 13 = 208

    def without_xle_on(days):
        s = Sheet(L09_SYMBOLS, 21)
        _l09_history(s, range(20))
        for d in days:
            s.no_trade(d, "XLE", 0, M - 1)                                  # XLE does not trade at all that day
        _falls(("XLE", 40, -0.0025), ("XLK", 40, -0.0022))(s, 20)           # z = -2.5 and -2.2
        return _held(rb.SectorResidualFallReversal(), s.panel())
    assert without_xle_on((2, 3, 8, 9)) == [(20, 45, 74, "XLE")]            # 208 complete pairs: XLE has the lower z
    assert without_xle_on((2, 3, 8, 9, 14)) == [(20, 45, 74, "XLK")]        # 195: XLE cannot be chosen
    # "at least 200": sixteen days are 208 pairs. With no XLE trade before minute 239 on day 3, its half
    # hours 0 to 7 of that day have no value: exactly 200 pairs are left. One minute later (no P[239] either)
    # half hour 8 goes too: 199.
    def with_xle_starting_at(minute):
        s = Sheet(L09_SYMBOLS, 17)
        _l09_history(s, range(16))
        s.no_trade(3, "XLE", 0, minute - 1)
        s.move(16, "XLE", 40, -0.0025)
        return _held(rb.SectorResidualFallReversal(), s.panel())
    assert with_xle_starting_at(239) == [(16, 45, 74, "XLE")]
    assert with_xle_starting_at(240) == []
    # a history in which nothing ever moves gives no line and no yardstick: no trade
    flat = Sheet(L09_SYMBOLS, 21)
    flat.move(20, "XLE", 40, -0.0025)
    assert _held(rb.SectorResidualFallReversal(), flat.panel()) == []


def test_l09_slope_is_that_of_a_line_with_an_intercept_and_the_check_subtracts_none():
    """SPY's half hours alternate between 0 and +0.4%, and XLP gains an extra 0.4% in every half
    hour of the history: y = 1.0 x + 0.004 + residual. With an intercept the slope is 1.0 and the
    residuals' standard deviation is 0.001. Through the origin the slope would be 2.0 and the
    residuals would be spread 0.0022 wide."""
    def case(fall):
        s = Sheet(L09_SYMBOLS, 21)
        _l09_history(s, range(20), market=lambda slot: 0.0 if slot % 2 == 0 else 0.004, drift={"XLP": 0.004})
        s.move(20, "XLP", 40, fall)
        return _held(rb.SectorResidualFallReversal(), s.panel())
    # z = -0.0025 / 0.001 = -2.5. catches: a line through the origin (z = -1.1); residuals measured
    # without the intercept (z = -0.6)
    assert case(-0.0025) == [(20, 45, 74, "XLP")]
    # e = r - beta x r_M = -0.0018: z = -1.8. catches: taking the intercept off as well (z = -5.8)
    assert case(-0.0018) == []


def test_l09_first_half_hour_of_the_history_is_measured_from_the_open_of_the_0930_bar():
    """XLU moves 1% inside the 09:30 bar on every history day (up one day, down the next). Measured
    from o[0], its first half hour carries that 1%: sigma_e^2 = (0.011^2 + 12 x 0.001^2) / 13, so
    sigma_e = 0.0032. Measured from the end of the 09:30 bar it would be 0.001."""
    def case(fall):
        s = Sheet(L09_SYMBOLS, 21)
        for k in range(20):
            s.move(k, "XLU", 0, 0.01 if k % 2 == 0 else -0.01)
        _l09_history(s, range(20))
        s.move(20, "XLU", 40, fall)
        return _held(rb.SectorResidualFallReversal(), s.panel())
    assert case(-0.005) == []                                               # z = -1.56 (it would be -5)
    assert case(-0.008) == [(20, 45, 74, "XLU")]                            # z = -2.5


# =====================================================================================
# 2f. L14: the laggard of SPY and DIA for 30 minutes after they drift apart
# =====================================================================================
G14 = 0.001         # DIA's log move in each half hour of the history (SPY never moves): +0.1% then -0.1%


def _l14_history(s: Sheet, days, a: str = "SPY", b: str = "DIA", first_minute: int = 5) -> None:
    """On each listed day B makes one log move per half hour: +0.001 in even slots, -0.001 in odd
    ones, in the bar of minute 30s + 5 (the first one in the bar of `first_minute`). A stands still.
    The gap x = ln(B's move) - ln(A's move) is +0.001 seven times a day and -0.001 six times:
    sigma_x = 0.001 x sqrt(1 - 1/169) = 0.00099704, so two of them are 0.0019941 and three 0.0029911.
    Every check on such a day sees one move of 0.001: no entry."""
    for d in days:
        for slot in range(13):
            minute = first_minute if slot == 0 else 30 * slot + 5
            s.move(d, b, minute, math.expm1(G14 if slot % 2 == 0 else -G14))


def _l14_case(edit, n_history: int = 20, symbols=("SPY", "DIA"), **params) -> list[tuple[int, int, int, str]]:
    s = Sheet(list(symbols), n_history + 1)
    _l14_history(s, range(n_history))
    edit(s, n_history)
    return _held(rb.LaggardOfPairReversion(**params), s.panel())


def _log_moves(*moves):
    """An edit: each (symbol, minute, log move) is one move on the test day."""
    def edit(s: Sheet, day: int) -> None:
        for symbol, minute, log_move in moves:
            s.move(day, symbol, minute, math.expm1(log_move))
    return edit


def test_l14_buys_the_fund_that_lagged_and_holds_it_thirty_minutes():
    # B = DIA falls 0.25% in minute 40: x = -0.0025 <= -2 sigma_x at the 10:15 check -> hold DIA, minutes 45 to 74
    assert _l14_case(_log_moves(("DIA", 40, -0.0025))) == [(20, 45, 74, "DIA")]
    # A = SPY falls 0.25%: x = +0.0025 -> A lagged -> hold SPY
    assert _l14_case(_log_moves(("SPY", 40, -0.0025))) == [(20, 45, 74, "SPY")]
    # DIA rises 0.25%: x = +0.0025 -> SPY lagged. catches: buying the fund that moved
    assert _l14_case(_log_moves(("DIA", 40, 0.0025))) == [(20, 45, 74, "SPY")]
    assert _l14_case(_log_moves(("SPY", 40, 0.0025))) == [(20, 45, 74, "DIA")]
    # both fall the same 0.25%: no gap. catches: a rule that looks at one fund only
    assert _l14_case(_log_moves(("DIA", 40, -0.0025), ("SPY", 40, -0.0025))) == []
    # one bar later the fall is not known at 10:15: the 10:30 check sees it
    assert _l14_case(_log_moves(("DIA", 45, -0.0025))) == [(20, 60, 89, "DIA")]
    assert _l14_case(_log_moves(("DIA", 14, -0.0025))) == []                # already in P[14]
    assert _l14_case(_log_moves(("DIA", 340, -0.0025))) == [(20, 345, 374, "DIA")]
    assert _l14_case(_log_moves(("DIA", 350, -0.0025))) == []               # no check after 15:15
    p = Sheet(["SPY", "DIA"], 21)
    _l14_history(p, range(20))
    _log_moves(("DIA", 40, -0.0025))(p, 20)
    run_intraday(rb.LaggardOfPairReversion().weights(p.panel().for_rules()), p.panel())


def test_l14_yardstick_is_the_standard_deviation_about_the_mean_dividing_by_n():
    # 2 sigma_x = 0.0019941. (About zero it would be 0.0020000; dividing by n-1, 0.0019980.)
    assert _l14_case(_log_moves(("DIA", 40, -0.001997))) == [(20, 45, 74, "DIA")]
    assert _l14_case(_log_moves(("DIA", 40, -0.00199))) == []
    assert _l14_case(_log_moves(("SPY", 40, -0.001997))) == [(20, 45, 74, "SPY")]
    assert _l14_case(_log_moves(("SPY", 40, -0.00199))) == []
    # the gap is a difference of logs: a log move of -0.0019945 is past 0.0019941, while the same fall as a
    # plain return, -0.0019925, would not be
    assert _l14_case(_log_moves(("DIA", 40, -0.0019945))) == [(20, 45, 74, "DIA")]


def test_l14_neighbours_three_standard_deviations_and_the_other_pair():
    assert _l14_case(_log_moves(("DIA", 40, -0.0025)), z_entry=3.0) == []   # 3 sigma_x = 0.0029911
    assert _l14_case(_log_moves(("DIA", 40, -0.0035)), z_entry=3.0) == [(20, 45, 74, "DIA")]
    # QQQ and XLK: A is QQQ, B is XLK
    s = Sheet(["QQQ", "XLK"], 21)
    _l14_history(s, range(20), a="QQQ", b="XLK")
    _log_moves(("XLK", 40, -0.0025), ("QQQ", 100, -0.0025))(s, 20)
    assert _held(rb.LaggardOfPairReversion(pair="QQQ,XLK"), s.panel()) == [(20, 45, 74, "XLK"), (20, 105, 134, "QQQ")]


def test_l14_a_new_entry_may_be_made_at_the_minute_a_holding_ends():
    # DIA falls 0.25% in minute 40; SPY falls 0.5% in minute 70. At 10:45 the DIA holding has ended and
    # x = 0 - (-0.005) = +0.005: SPY lagged.
    switch = _log_moves(("DIA", 40, -0.0025), ("SPY", 70, -0.005))
    assert _l14_case(switch) == [(20, 45, 74, "DIA"), (20, 75, 104, "SPY")]
    # DIA falls again in minute 70: the same fund, the weight stays 1
    assert _l14_case(_log_moves(("DIA", 40, -0.0025), ("DIA", 70, -0.0025))) == [(20, 45, 104, "DIA")]
    # held 60 minutes, the second signal comes while holding and is gone by the next free check
    assert _l14_case(switch, hold_minutes=60) == [(20, 45, 104, "DIA")]
    assert _l14_case(_log_moves(("DIA", 340, -0.0025)), hold_minutes=60) == [(20, 345, 389, "DIA")]


def test_l14_missing_minutes_early_closes_and_the_two_hundred_half_hours():
    def late(symbol, first_trade):
        def edit(s, d):
            s.no_trade(d, symbol, 0, first_trade - 1)
            s.move(d, "DIA", 40, math.expm1(-0.0025))
        return edit
    # "no entry at check m unless both funds have a trade at or before minute m-31 today"
    assert _l14_case(late("DIA", 14)) == [(20, 45, 74, "DIA")]
    assert _l14_case(late("DIA", 15)) == [(20, 60, 89, "DIA")]
    assert _l14_case(late("SPY", 15)) == [(20, 60, 89, "DIA")]

    def early_day(s, d):
        s.early(d)
        s.move(d, "DIA", 40, math.expm1(-0.0025))
    assert _l14_case(early_day) == []
    fall = _log_moves(("DIA", 40, -0.0025))
    assert _l14_case(fall, n_history=15) == []                              # 195 half hours
    assert _l14_case(fall, n_history=16) == [(16, 45, 74, "DIA")]           # 208
    # an early close in the history, on which DIA swings 3% each half hour, is skipped
    s = Sheet(["SPY", "DIA"], 22)
    _l14_history(s, [d for d in range(21) if d != 10])
    s.early(10)
    for slot in range(7):
        s.move(10, "DIA", 30 * slot + 5, 0.03 if slot % 2 == 0 else -0.03)
    s.move(21, "DIA", 40, math.expm1(-0.0025))
    assert _held(rb.LaggardOfPairReversion(), s.panel()) == [(21, 45, 74, "DIA")]
    # half hours in which one fund has no value are not complete: SPY does not trade on five history days
    s = Sheet(["SPY", "DIA"], 21)
    _l14_history(s, range(20))
    for d in (2, 3, 8, 9, 14):
        s.no_trade(d, "SPY", 0, M - 1)
    s.move(20, "DIA", 40, math.expm1(-0.0025))
    assert _held(rb.LaggardOfPairReversion(), s.panel()) == []              # 195 complete half hours

    # "at least 200": sixteen days are 208. No SPY trade before minute 239 on day 3 takes eight away (200);
    # none before minute 240 takes nine (199)
    def with_spy_starting_at(minute):
        s = Sheet(["SPY", "DIA"], 17)
        _l14_history(s, range(16))
        s.no_trade(3, "SPY", 0, minute - 1)
        s.move(16, "DIA", 40, math.expm1(-0.0025))
        return _held(rb.LaggardOfPairReversion(), s.panel())
    assert with_spy_starting_at(239) == [(16, 45, 74, "DIA")]
    assert with_spy_starting_at(240) == []


def test_l14_first_half_hour_of_the_history_is_measured_from_each_funds_own_open():
    """DIA's first move of each history day comes inside the 09:30 bar. Measured from o[0] the
    yardstick is unchanged (2 sigma_x = 0.0019941). Measured from the end of the 09:30 bar the
    first half hour would be 0 every day and 2 sigma_x would be 0.0019215."""
    def case(log_move):
        s = Sheet(["SPY", "DIA"], 21)
        _l14_history(s, range(20), first_minute=0)
        s.move(20, "DIA", 40, math.expm1(log_move))
        return _held(rb.LaggardOfPairReversion(), s.panel())
    assert case(-0.00196) == []
    assert case(-0.0021) == [(20, 45, 74, "DIA")]


def test_l14_legs_follow_the_pair_whatever_the_panels_order():
    # the panel lists DIA first; A is still SPY and B is still DIA
    assert _l14_case(_log_moves(("DIA", 40, -0.0025)), symbols=("DIA", "SPY")) == [(20, 45, 74, "DIA")]
    assert _l14_case(_log_moves(("SPY", 40, -0.0025)), symbols=("DIA", "SPY")) == [(20, 45, 74, "SPY")]
    # and the pair written the other way round makes DIA the first leg: the same holdings
    assert _l14_case(_log_moves(("DIA", 40, -0.0025)), pair="DIA,SPY") == [(20, 45, 74, "DIA")]


# =====================================================================================
# 2g. L15: SPY for an hour after a sharp fall on a CPI or payrolls open, or at 14:15 on an FOMC day
# =====================================================================================
Q15 = 1.0 / 128.0   # 0.0078125, exact in binary, so that "the fall equals the yardstick" can be tested
MORNING, AFTERNOON = (1, 60), (285, 344)


def _l15_sheet(n_days: int, start: str = "2019-03-04") -> Sheet:
    """SPY at 64. Even days open 1/128 above yesterday's close and step to 64.5 in minute 275;
    odd days open 1/128 below and step to 63.5. So overnight[d] = +-1/128 and
    a = P[284] / P[269] - 1 = +-1/128 exactly, and a yardstick over equal numbers of even and odd
    days is exactly 1/128. A yardstick over unequal numbers is a little less."""
    s = Sheet(["SPY"], n_days, price=64.0, start=start)
    for d in range(n_days):
        s.night(d, "SPY", Q15 if d % 2 == 0 else -Q15)
        s.step(d, "SPY", 275, 64.5 if d % 2 == 0 else 63.5)
    return s


def _plain_afternoon(s: Sheet, day: int) -> None:
    s.o[day, :, 0] = s.c[day, :, 0] = 64.0


def _l15_events() -> Sheet:
    s = _l15_sheet(76)
    s.flag("cpi", 61)                       # odd: opens 1/128 down                              -> morning trade
    s.flag("empsit", 62)                    # even: opens up                                     -> nothing
    s.flag("fomc", 63)                      # odd: falls 1/128 from 13:59 to 14:14               -> afternoon trade
    s.flag("fomc", 64)                      # even: rises                                        -> nothing
    s.flag("fomc", 65)                      # odd, a CPI release on an FOMC day                  -> both trades
    s.flag("cpi", 65)
    s.flag("empsit", 67)                    # odd, but no trade in the 09:30 bar                 -> nothing
    s.no_trade(67, "SPY", 0, 0)
    s.flag("cpi", 69)                       # opens 0.9/128 down: less than the yardstick        -> nothing
    s.night(69, "SPY", -0.9 * Q15)
    s.flag("cpi", 70)                       # opens exactly unchanged                            -> nothing
    s.night(70, "SPY", 0.0)
    s.flag("fomc", 71)                      # a 1.6% fall in the bar of minute 285, after a tiny rise: a > 0
    _plain_afternoon(s, 71)
    s.step(71, "SPY", 280, 64.01)
    s.step(71, "SPY", 285, 63.0)
    s.flag("fomc", 73)                      # a 1.6% fall inside the 13:59 bar (minute 269), then a tiny rise: a > 0
    _plain_afternoon(s, 73)
    s.step(73, "SPY", 269, 63.0)
    s.step(73, "SPY", 275, 63.01)
    s.flag("cpi", 75)                       # odd, on a 13:00 close                              -> nothing
    s.early(75)
    return s


def _hours(pairs) -> list[tuple[int, int, int, str]]:
    return sorted((d, a, b, "SPY") for d, (a, b) in pairs)


def test_l15_buys_for_an_hour_after_a_fall_of_one_standard_deviation_on_event_days():
    p = _l15_events().panel()
    # day 61: sigmaN over days 1 to 60 is exactly 1/128 and g = -1/128: "at least one" includes equal.
    # day 63: sigmaF over the last 60 ordinary sessions (days 1 to 60) is exactly 1/128 and a = -1/128.
    # day 65: both, as two separate holdings.
    # catches: < instead of <=; a standard deviation dividing by n-1; a morning trade without a trade in the
    # 09:30 bar (day 67); holding from minute 0; a reaction window that includes the 13:59 bar (day 73) or
    # the 14:15 bar (day 71); trading on ordinary days
    want = [(61, MORNING), (63, AFTERNOON), (65, MORNING), (65, AFTERNOON)]
    assert _held(rb.ScheduledReleaseFallFade(), p) == _hours(want)
    run_intraday(rb.ScheduledReleaseFallFade().weights(p.for_rules()), p)
    # neighbour: hold 30 minutes
    half = [(61, (1, 30)), (63, (285, 314)), (65, (1, 30)), (65, (285, 314))]
    assert _held(rb.ScheduledReleaseFallFade(hold_minutes=30), p) == _hours(half)
    # neighbour: any fall (threshold 0). Day 69 (down 0.9/128) now trades. So does day 70, whose open is
    # exactly unchanged: the draft's test g <= -0 x sigmaN is true for g = 0.
    any_fall = want + [(69, MORNING), (70, MORNING)]
    assert _held(rb.ScheduledReleaseFallFade(move_mult=0.0), p) == _hours(any_fall)


def test_l15_morning_yardstick_counts_every_session_early_closes_too():
    def case(wild_night):
        s = _l15_sheet(62)
        s.early(55)
        s.night(55, "SPY", wild_night)
        s.flag("cpi", 61)
        return _held(rb.ScheduledReleaseFallFade(), s.panel())
    # "overnight[d'] over the previous 60 sessions": the 13:00 close of day 55 opened 50% down, so
    # sigmaN is about 0.064 and a fall of 1/128 is nothing unusual
    assert case(-0.5) == []
    assert case(-Q15) == _hours([(61, MORNING)])


def test_l15_afternoon_yardstick_leaves_out_fomc_and_release_days():
    s = _l15_sheet(64)
    s.flag("fomc", 50)                      # an FOMC day on which SPY falls 20% from 13:59 to 14:14
    _plain_afternoon(s, 50)
    s.step(50, "SPY", 275, 51.2)
    s.flag("cpi", 52)                       # a release day (opening up) with the same 20% fall
    _plain_afternoon(s, 52)
    s.step(52, "SPY", 275, 51.2)
    s.flag("fomc", 63)                      # an FOMC day with the usual fall of 1/128
    # day 50: both yardsticks have exactly 50 known values (days 0 to 49)   -> afternoon trade
    # day 63: sigmaF is over the last 60 ordinary sessions: days 50 and 52 are not among them, so it is
    #         just under 1/128                                                -> afternoon trade
    #         (with them it would be about 0.037, and no trade)
    assert _held(rb.ScheduledReleaseFallFade(), s.panel()) == _hours([(50, AFTERNOON), (63, AFTERNOON)])


def test_l15_yardsticks_need_fifty_known_values_and_no_trade_while_either_is_missing():
    def release_on(day, *, earlier_event=None):
        s = _l15_sheet(52)
        s.flag("cpi", day)
        s.night(day, "SPY", -Q15)
        if earlier_event is not None:
            s.flag("empsit", earlier_event)
        return _held(rb.ScheduledReleaseFallFade(), s.panel())
    assert release_on(49) == []                                             # 49 earlier night returns
    assert release_on(50) == _hours([(50, MORNING)])                        # 50 of each
    # read literally ("no trade if overnight[d] or a yardstick is missing"): on day 50 sigmaN has its 50
    # values, but day 20 was a release day, so only 49 ordinary sessions stand behind sigmaF -> no trade
    assert release_on(50, earlier_event=20) == []


@pytest.mark.parametrize("missing, traded", [(10, True), (11, False)])
def test_l15_morning_yardstick_counts_known_night_returns(missing, traded):
    s = _l15_sheet(62)
    for d in range(1, 1 + missing):
        s.night(d, "SPY", NAN)
    s.flag("cpi", 61)
    assert _held(rb.ScheduledReleaseFallFade(), s.panel()) == (_hours([(61, MORNING)]) if traded else [])


@pytest.mark.parametrize("missing, traded", [(10, True), (11, False)])
def test_l15_afternoon_yardstick_counts_days_with_a_trade_by_1359(missing, traded):
    s = _l15_sheet(64)
    for d in range(40, 40 + missing):
        s.no_trade(d, "SPY", 0, 269)        # the first trade is the bar of minute 270: no P[269], no value
    s.flag("fomc", 63)
    assert _held(rb.ScheduledReleaseFallFade(), s.panel()) == (_hours([(63, AFTERNOON)]) if traded else [])


def test_l15_missing_data_on_the_day():
    def fomc_day(edit):
        s = _l15_sheet(64)
        s.flag("fomc", 63)
        edit(s)
        return _held(rb.ScheduledReleaseFallFade(), s.panel())
    assert fomc_day(lambda s: None) == _hours([(63, AFTERNOON)])
    assert fomc_day(lambda s: s.no_trade(63, "SPY", 0, 269)) == []          # "no trade by minute 269"
    assert fomc_day(lambda s: s.no_trade(63, "SPY", 0, 268)) == _hours([(63, AFTERNOON)])
    assert fomc_day(lambda s: s.no_trade(63, "SPY", 270, 284)) == []        # nothing traded after 13:59: a = 0
    # read literally, a missing night return stops the afternoon trade as well
    assert fomc_day(lambda s: s.night(63, "SPY", NAN)) == []

    def release_day(edit):
        s = _l15_sheet(64)
        s.flag("empsit", 63)
        edit(s)
        return _held(rb.ScheduledReleaseFallFade(), s.panel())
    assert release_day(lambda s: None) == _hours([(63, MORNING)])
    assert release_day(lambda s: s.night(63, "SPY", NAN)) == []
    assert release_day(lambda s: s.no_trade(63, "SPY", 0, 0)) == []         # "no bar at minute 0"
    assert release_day(lambda s: s.no_trade(63, "SPY", 1, 100)) == _hours([(63, MORNING)])


def test_l15_a_long_hold_ends_at_the_close():
    s = _l15_sheet(64)
    s.flag("fomc", 63)
    assert _held(rb.ScheduledReleaseFallFade(hold_minutes=200), s.panel()) == [(63, 285, 389, "SPY")]


# =====================================================================================
# 2h. Early closes by their length alone
# =====================================================================================
def test_l13_and_l15_tell_an_early_close_by_its_length_when_the_calendar_has_no_flag():
    """A 210-minute session is an early close whether or not panel.known says so. L13 reads
    nothing of the day and L15's morning hour fits inside a short session, so only the session's
    length keeps them out."""
    s = _l15_sheet(62)
    s.flag("cpi", 61)
    assert _held(rb.ScheduledReleaseFallFade(), s.panel(early_flag=False)) == _hours([(61, MORNING)])
    s.early(61)
    assert _held(rb.ScheduledReleaseFallFade(), s.panel(early_flag=False)) == []
    p = _l13_early_sheet().panel(early_flag=False)
    assert _held(rb.SectorSameSlotPeriodicity(), p) == _on([16, 17, 18, 20, 21, 22, 23], L13_DAY)


# =====================================================================================
# 4. The custom coin-flip twins: what is kept and what is randomised
# =====================================================================================
def _twins(rule, panel: MinutePanel, n: int, seed: int = 0) -> list[np.ndarray]:
    """n twins, each from the same random stream, as twin_test draws them (on the for_rules() view)."""
    rng = np.random.default_rng(seed)
    view = panel.for_rules()
    return [rule.null_weights(view, rng) for _ in range(n)]


def _fund_in(twin: np.ndarray, day: int, first: int, last: int) -> int:
    """The one column held at weight 1 through minutes first to last of `day`."""
    block = twin[day, first:last + 1]
    (columns,) = np.nonzero(block.any(axis=0))
    assert len(columns) == 1 and (block[:, columns[0]] == 1.0).all(), "a twin holds one fund through one entry's minutes"
    return int(columns[0])


def _evenly(counts, draws: int, choices: int) -> bool:
    """Every count within five standard deviations of draws / choices."""
    mean = draws / choices
    spread = math.sqrt(draws * (1 / choices) * (1 - 1 / choices))
    return all(abs(c - mean) < 5 * spread for c in counts)


def _l09_twin_panel() -> MinutePanel:
    """Four entries of the rule on day 20: XLE at 10:15, XLK at 10:45, XLE at 13:00 and XLE again at
    13:30 (the same fund, so the rule's weight runs on from minute 210 to minute 269)."""
    s = Sheet(L09_SYMBOLS, 21)
    _l09_history(s, range(20))
    _falls(("XLE", 40, -0.0025), ("XLK", 70, -0.0025), ("XLE", 200, -0.0025), ("XLE", 230, -0.0025))(s, 20)
    return s.panel()


def test_l09_twin_keeps_the_minutes_and_draws_a_fund_for_each_entry():
    p, rule = _l09_twin_panel(), rb.SectorResidualFallReversal()
    W = rule.weights(p.for_rules())
    assert _runs(W, p.symbols) == [(20, 45, 74, "XLE"), (20, 75, 104, "XLK"), (20, 210, 269, "XLE")]
    entries = [(45, 74), (75, 104), (210, 239), (240, 269)]
    draws = 900
    twins_ = _twins(rule, p, draws)
    picks = np.empty((draws, len(entries)), dtype=int)
    for j, twin in enumerate(twins_):
        assert twin.shape == W.shape and np.isin(twin, (0.0, 1.0)).all()
        np.testing.assert_array_equal(twin.sum(axis=2), W.sum(axis=2))      # kept: exactly the rule's holding minutes
        assert not twin[:, :, p.symbols.index("SPY")].any()                 # the yardstick is never held
        picks[j] = [_fund_in(twin, 20, a, b) for a, b in entries]
    # randomised: the fund, evenly over the nine, one new draw for each entry
    for k in range(len(entries)):
        assert _evenly(np.bincount(picks[:, k], minlength=9)[:9], draws, 9), np.bincount(picks[:, k], minlength=9)
    # the draws are separate: two entries land on the same fund one time in nine, also the two that the
    # rule itself made in one fund (the twin usually switches at minute 240, where the rule held on)
    for k, other in ((0, 1), (2, 3), (0, 3)):
        assert _evenly([(picks[:, k] == picks[:, other]).sum()], draws, 9)
    assert any(not np.array_equal(twin, W) for twin in twins_)
    # the same random stream gives the same twins, and the twin never changes the panel's answer
    np.testing.assert_array_equal(_twins(rule, p, 3)[2], twins_[2])
    np.testing.assert_array_equal(rule.weights(p.for_rules()), W)


def test_l10_twin_keeps_the_days_and_the_half_hour_and_draws_the_fund():
    for relative in (False, True):
        p = _l10_sheet(SECTORS + ["SPY"] if relative else SECTORS).panel()
        rule = rb.SectorEndOfDayLoser(relative_to_spy=relative)
        W = rule.weights(p.for_rules())
        days = sorted({d for d, *_ in _runs(W, p.symbols)})
        assert days == [0, 1, 2, 3, 5, 7, 8, 9]
        draws = 900
        picks = np.empty((draws, len(days)), dtype=int)
        for j, twin in enumerate(_twins(rule, p, draws)):
            assert twin.shape == W.shape and np.isin(twin, (0.0, 1.0)).all()
            np.testing.assert_array_equal(twin.sum(axis=2), W.sum(axis=2))  # kept: the days, and minutes 360 to 389
            picks[j] = [_fund_in(twin, d, 360, 389) for d in days]
        names = np.array(p.symbols)[picks]
        assert "SPY" not in names                                           # one of the nine sector funds
        for k in range(len(days)):                                          # randomised: the fund, evenly, day by day
            assert _evenly([(names[:, k] == fund).sum() for fund in SECTORS], draws, 9)
        assert _evenly([(picks[:, 0] == picks[:, 1]).sum()], draws, 9)      # one day's draw says nothing about the next


def _l14_twin_panel() -> MinutePanel:
    """Four entries on day 20: DIA at 10:15, SPY at 10:45, DIA at 13:00 and DIA again at 13:30."""
    s = Sheet(["SPY", "DIA"], 21)
    _l14_history(s, range(20))
    _log_moves(("DIA", 40, -0.0025), ("SPY", 70, -0.005), ("DIA", 200, -0.0025), ("DIA", 230, -0.0025))(s, 20)
    return s.panel()


def test_l14_twin_keeps_the_minutes_and_flips_a_coin_for_the_leg_at_each_entry():
    p, rule = _l14_twin_panel(), rb.LaggardOfPairReversion()
    W = rule.weights(p.for_rules())
    assert _runs(W, p.symbols) == [(20, 45, 74, "DIA"), (20, 75, 104, "SPY"), (20, 210, 269, "DIA")]
    entries = [(45, 74), (75, 104), (210, 239), (240, 269)]
    draws = 800
    picks = np.empty((draws, len(entries)), dtype=int)
    for j, twin in enumerate(_twins(rule, p, draws)):
        assert twin.shape == W.shape and np.isin(twin, (0.0, 1.0)).all()
        np.testing.assert_array_equal(twin.sum(axis=2), W.sum(axis=2))      # kept: exactly the same minutes
        picks[j] = [_fund_in(twin, 20, a, b) for a, b in entries]
    for k in range(len(entries)):                                           # randomised: A or B, one half each
        assert _evenly(np.bincount(picks[:, k], minlength=2), draws, 2)
    for k, other in ((0, 1), (2, 3)):                                       # a new flip at each entry
        assert _evenly([(picks[:, k] == picks[:, other]).sum()], draws, 2)


def _l15_two_years() -> Sheet:
    """Ninety sessions from October 2018; session 63 is the first of 2019. Seven trades of the rule:
    2018: day 57 morning, day 59 afternoon, day 61 both. 2019: day 65 morning, 67 afternoon, 69 morning.
    One 13:00 close in each year."""
    s = _l15_sheet(90, start="2018-10-01")
    assert s.days[62].year == 2018 and s.days[63].year == 2019
    for name, day in (("cpi", 57), ("fomc", 59), ("fomc", 61), ("empsit", 61), ("cpi", 65), ("fomc", 67), ("cpi", 69)):
        s.flag(name, day)
    s.early(30)
    s.early(80)
    return s


def test_l15_twin_moves_each_trade_to_an_ordinary_session_of_its_year():
    s = _l15_two_years()
    p, rule = s.panel(), rb.ScheduledReleaseFallFade()
    W = rule.weights(p.for_rules())
    own = _hours([(57, MORNING), (59, AFTERNOON), (61, MORNING), (61, AFTERNOON), (65, MORNING), (67, AFTERNOON),
                  (69, MORNING)])
    assert _runs(W, ["SPY"]) == own
    pools = {2018: set(range(0, 63)) - {30, 57, 59, 61}, 2019: set(range(63, 90)) - {65, 67, 69, 80}}
    want = {(2018, MORNING): 2, (2018, AFTERNOON): 2, (2019, MORNING): 2, (2019, AFTERNOON): 1}
    draws = 400
    used = {2018: [], 2019: []}
    for twin in _twins(rule, p, draws):
        runs = _runs(twin, ["SPY"])
        got = {}
        for d, a, b, _ in runs:
            assert (a, b) in (MORNING, AFTERNOON)                           # kept: the same minutes of the day
            year = 2018 if d < 63 else 2019
            assert d in pools[year]                                         # an ordinary full-length session of that year
            got[(year, (a, b))] = got.get((year, (a, b)), 0) + 1
            used[year].append(d)
        assert got == want                                                  # kept: how many of each kind in each year
        assert len({d for d, *_ in runs}) == len(runs) == 7                 # without replacement: no session twice
        assert twin.sum() == W.sum()
    # randomised: the day. Every ordinary session of the year is drawn, about equally often.
    for year, k in ((2018, 4), (2019, 3)):
        counts = np.bincount(used[year], minlength=90)[sorted(pools[year])]
        assert (counts > 0).all()
        mean, share = draws * k / len(pools[year]), k / len(pools[year])
        assert (np.abs(counts - mean) < 5 * math.sqrt(draws * share * (1 - share))).all(), counts


def test_l15_twin_refuses_a_year_without_enough_ordinary_sessions():
    s = _l15_sheet(65, start="2018-10-01")  # 2019 has two sessions here: a release day that trades and an FOMC day
    s.flag("cpi", 63)
    s.flag("fomc", 64)
    p, rule = s.panel(), rb.ScheduledReleaseFallFade()
    assert _held(rule, p) == _hours([(63, MORNING)])
    with pytest.raises(ValueError, match="ordinary"):
        rule.null_weights(p.for_rules(), np.random.default_rng(0))


def test_twin_test_runs_each_custom_twin_through_the_engine():
    cases = [(rb.SectorResidualFallReversal(), _l09_twin_panel()), (rb.SectorEndOfDayLoser(), _l10_sheet(SECTORS).panel()),
             (rb.LaggardOfPairReversion(), _l14_twin_panel()), (rb.ScheduledReleaseFallFade(), _l15_two_years().panel())]
    for rule, p in cases:
        W = rule.weights(p.for_rules())
        out = twins.twin_test(W, p, None, "custom", n=25, seed=1, null_weights=rule.null_weights)
        assert out["kind"] == "custom" and out["applicable"] is True and out["n_twins"] == 25, rule.name
        assert 0.0 < out["p_value"] <= 1.0
    # the four rules without a custom twin say so
    for cls in (rb.LateDayContinuationLargeMove, rb.LateDayReversalLargeFall, rb.SectorSameSlotPeriodicity,
                rb.FirstHalfHourMomentumVolatile):
        assert cls().null_weights(cases[0][1], np.random.default_rng(0)) is None


# =====================================================================================
# 3. The drafts again, with plain loops. Slow; written from the drafts' text and sharing
#    no code with rules_b, so that a slip in the fast version shows up as a difference.
# =====================================================================================
def _messy(symbols, n_days: int, seed: int, early=(7, 19), events_from: int | None = None) -> MinutePanel:
    """Random-walk bars with what real data has: 3% of minutes missing, two 13:00 closes, symbols
    whose first trade of some days comes late, one symbol that does not trade at all one day, and
    a few missing night returns. With events_from, every second session from there on is a
    release day or an FOMC day."""
    symbols = list(symbols)
    rng = np.random.default_rng(1000 + seed)
    late_first = {(int(rng.integers(0, n_days)), int(rng.integers(0, len(symbols)))): int(rng.integers(1, 80))
                  for _ in range(max(3, n_days // 5))}
    never = [(int(rng.integers(0, n_days)), int(rng.integers(0, len(symbols))))]
    p = random_minute_panel(n_days=n_days, n_slots=M, symbols=symbols, seed=seed, missing=0.03, late_first=late_first,
                            never_trades=never, early_close={d: EARLY for d in early if d < n_days})
    p.overnight[rng.random(p.overnight.shape) < 0.02] = np.nan
    flags = {name: np.zeros(n_days, dtype=np.int64) for name in ("fomc", "cpi", "empsit")}
    if events_from is not None:
        for k, d in enumerate(range(events_from, n_days, 2)):
            for name in (("cpi",), ("fomc",), ("empsit",), ("fomc", "cpi"))[k % 4]:
                flags[name][d] = 1
    for name, values in flags.items():
        p.known[name] = pd.Series(values, index=p.days)
    return p


def _roughen(p: MinutePanel, day: int, factor: float) -> None:
    """Make every move of one day `factor` times as large (in logs), around each symbol's first price."""
    for i in range(len(p.symbols)):
        traded = np.flatnonzero(~np.isnan(p.o[day, :, i]))
        if len(traded):
            base = p.o[day, traded[0], i]
            for field in (p.o, p.h, p.l, p.c, p.vw):
                field[day, :, i] = base * (field[day, :, i] / base) ** factor


def _l16_messy(seed: int, n_days: int = 100) -> MinutePanel:
    """A messy SPY panel on which L16 has something to do: about a quarter of the days are three
    times as rough as the rest, a quarter of the mornings three times as busy, and a 2-for-1
    split doubles every share count from day 40 on."""
    p = _messy(["SPY"], n_days, seed, early=(7, 19, 33))
    rng = np.random.default_rng(seed)
    for d in rng.choice(np.arange(10, n_days), size=n_days // 4, replace=False):
        _roughen(p, int(d), 3.0)
    for d in rng.choice(np.arange(10, n_days), size=n_days // 4, replace=False):
        p.v[int(d), :30] *= 3.0
    p.split_factor[40:] = 2.0
    p.v[40:] *= 2.0
    return p


def _ref_full(p: MinutePanel, d: int) -> bool:
    return int(p.n_minutes[d]) == M and not bool(p.known["early_close"].iloc[d])


def _ref_first(p: MinutePanel, d: int, i: int) -> int | None:
    """The first minute of day d in which symbol i trades."""
    for m in range(int(p.n_minutes[d])):
        if not math.isnan(p.o[d, m, i]):
            return m
    return None


def _ref_since_close(p: MinutePanel, P: np.ndarray, d: int, i: int, minute: int) -> float | None:
    """P[minute] / C0 - 1 with C0 = o[f] / (1 + overnight[d]); None when it cannot be known."""
    f, g = _ref_first(p, d, i), p.overnight[d, i]
    if f is None or f > minute or math.isnan(g) or math.isnan(P[d, minute, i]):
        return None
    return P[d, minute, i] / (p.o[d, f, i] / (1.0 + g)) - 1.0


def _ref_half_hour_prices(p: MinutePanel, P: np.ndarray, d: int, i: int, slot: int) -> tuple[float, float] | None:
    """(start, end) of half hour `slot`: from o[0] for slot 0, from P[30s - 1] otherwise, to P[30s + 29]."""
    start = p.o[d, 0, i] if slot == 0 else P[d, 30 * slot - 1, i]
    end = P[d, 30 * slot + 29, i]
    return None if math.isnan(start) or math.isnan(end) else (start, end)


def _ref_half_hour(p: MinutePanel, P: np.ndarray, d: int, i: int, slot: int) -> float | None:
    prices = _ref_half_hour_prices(p, P, d, i, slot)
    return None if prices is None else prices[1] / prices[0] - 1.0


def _ref_earlier(d: int, k: int, wanted=lambda e: True) -> list[int]:
    """The k most recent days before d for which wanted(day) holds, the most recent first."""
    out = []
    for e in range(d - 1, -1, -1):
        if len(out) == k:
            break
        if wanted(e):
            out.append(e)
    return out


def _ref_needed(window: int, part: int, whole: int) -> int:
    """`part` of `whole`, as a share of `window`, rounded up: 15 of 20 for a window of 20."""
    return math.ceil(window * part / whole)


def _ref_l09(p, z_entry=2.0, hold_minutes=30, lookback_sessions=20, check_every=15) -> np.ndarray:
    P, W = p.px(), np.zeros(p.o.shape)
    spy = p.symbols.index("SPY")
    for d in range(len(p.days)):
        if not _ref_full(p, d):
            continue
        slots = [(e, s) for e in _ref_earlier(d, lookback_sessions, lambda e: _ref_full(p, e)) for s in range(13)]
        market = [_ref_half_hour(p, P, e, spy, s) for e, s in slots]
        if all(x is None for x in market):
            continue
        sigma_m = statistics.pstdev([x for x in market if x is not None])
        lines = {}
        for fund in SECTORS:
            i = p.symbols.index(fund)
            pairs = [(x, y) for x, y in zip(market, (_ref_half_hour(p, P, e, i, s) for e, s in slots))
                     if x is not None and y is not None]
            if len(pairs) < 10 * lookback_sessions:
                continue
            x, y = np.array(pairs).T
            if np.ptp(x) == 0:
                continue
            slope, intercept = np.polyfit(x, y, 1)                          # the least-squares line
            sigma_e = float(np.std(y - intercept - slope * x))
            if sigma_e > 0:
                lines[fund] = (i, slope, sigma_e)
        free_from = 0
        for m in range(45, 346, check_every):
            if m < free_from or math.isnan(P[d, m - 31, spy]):
                continue
            r_m = P[d, m - 1, spy] / P[d, m - 31, spy] - 1.0
            if abs(r_m) > sigma_m:
                continue
            best = None
            for fund in SECTORS:                                            # in the draft's order: a tie keeps the first
                if fund in lines and not math.isnan(P[d, m - 31, lines[fund][0]]):
                    i, slope, sigma_e = lines[fund]
                    z = (P[d, m - 1, i] / P[d, m - 31, i] - 1.0 - slope * r_m) / sigma_e
                    if best is None or z < best[0]:
                        best = (z, i)
            if best is not None and best[0] <= -z_entry:
                W[d, m:min(m + hold_minutes, M), best[1]] = 1.0
                free_from = m + hold_minutes
    return W


def _ref_l10(p, signal_end_minute=329, relative_to_spy=False) -> np.ndarray:
    P, W = p.px(), np.zeros(p.o.shape)
    for d in range(len(p.days)):
        if not _ref_full(p, d):
            continue
        market = _ref_since_close(p, P, d, p.symbols.index("SPY"), signal_end_minute) if relative_to_spy else 0.0
        ranked = []
        for fund in SECTORS:
            r = _ref_since_close(p, P, d, p.symbols.index(fund), signal_end_minute)
            if r is not None and market is not None:
                ranked.append((r - market, fund))
        if len(ranked) >= 7:
            loser = min(ranked, key=lambda pair: pair[0])[1]                 # min keeps the first of equals
            W[d, 360:390, p.symbols.index(loser)] = 1.0
    return W


def _ref_large_move(p, sign: int, symbol="SPY", move_mult=1.0, lookback_sessions=20) -> np.ndarray:
    P, W, i = p.px(), np.zeros(p.o.shape), p.symbols.index(symbol)

    def daily_return(e):                                                    # R = (1 + overnight) x L / o[f] - 1
        f, g = _ref_first(p, e, i), p.overnight[e, i]
        return None if f is None or math.isnan(g) else (1.0 + g) * P[e, int(p.n_minutes[e]) - 1, i] / p.o[e, f, i] - 1.0

    for d in range(len(p.days)):
        if not _ref_full(p, d):
            continue
        r = _ref_since_close(p, P, d, i, 359)
        known = [x for x in map(daily_return, _ref_earlier(d, lookback_sessions)) if x is not None]
        if r is None or len(known) < _ref_needed(lookback_sessions, 15, 20):
            continue
        sigma = statistics.pstdev(known)
        if (r >= move_mult * sigma) if sign > 0 else (r <= -move_mult * sigma):
            W[d, 360:390, i] = 1.0
    return W


def _ref_l13(p, lookback_sessions=20, skip_first_slot=False) -> np.ndarray:
    P, W = p.px(), np.zeros(p.o.shape)
    for d in range(len(p.days)):
        if not _ref_full(p, d):
            continue
        window = _ref_earlier(d, lookback_sessions, lambda e: _ref_full(p, e))
        for slot in range(1 if skip_first_slot else 0, 13):
            best = None
            for fund in SECTORS:
                i = p.symbols.index(fund)
                values = [v for v in (_ref_half_hour(p, P, e, i, slot) for e in window) if v is not None]
                if len(values) >= _ref_needed(lookback_sessions, 15, 20):
                    score = sum(values) / len(values)
                    if best is None or score > best[0]:
                        best = (score, i)
            if best is not None:
                W[d, 30 * slot:30 * slot + 30, best[1]] = 1.0
    return W


def _ref_l14(p, pair="SPY,DIA", z_entry=2.0, hold_minutes=30, lookback_sessions=20, check_every=15) -> np.ndarray:
    P, W = p.px(), np.zeros(p.o.shape)
    a, b = (p.symbols.index(ticker) for ticker in pair.split(","))
    for d in range(len(p.days)):
        if not _ref_full(p, d):
            continue
        gaps = []
        for e in _ref_earlier(d, lookback_sessions, lambda e: _ref_full(p, e)):
            for slot in range(13):
                pa, pb = _ref_half_hour_prices(p, P, e, a, slot), _ref_half_hour_prices(p, P, e, b, slot)
                if pa is not None and pb is not None:
                    gaps.append(math.log(pb[1] / pb[0]) - math.log(pa[1] / pa[0]))
        if len(gaps) < 10 * lookback_sessions:
            continue
        sigma_x = statistics.pstdev(gaps)
        free_from = 0
        for m in range(45, 346, check_every):
            if m < free_from or math.isnan(P[d, m - 31, a]) or math.isnan(P[d, m - 31, b]):
                continue
            x = math.log(P[d, m - 1, b] / P[d, m - 31, b]) - math.log(P[d, m - 1, a] / P[d, m - 31, a])
            if x <= -z_entry * sigma_x:
                leg = b
            elif x >= z_entry * sigma_x:
                leg = a
            else:
                continue
            W[d, m:min(m + hold_minutes, M), leg] = 1.0
            free_from = m + hold_minutes
    return W


def _ref_l15(p, symbol="SPY", move_mult=1.0, hold_minutes=60, lookback_sessions=60) -> np.ndarray:
    P, W, i = p.px(), np.zeros(p.o.shape), p.symbols.index(symbol)
    needed = _ref_needed(lookback_sessions, 50, 60)

    def release(d):
        return bool(p.known["cpi"].iloc[d]) or bool(p.known["empsit"].iloc[d])

    def fomc(d):
        return bool(p.known["fomc"].iloc[d])

    def reaction(d):                                                        # a = P[284] / P[269] - 1
        return None if math.isnan(P[d, 269, i]) else P[d, 284, i] / P[d, 269, i] - 1.0

    for d in range(len(p.days)):
        if not _ref_full(p, d):
            continue
        g = p.overnight[d, i]
        nights = [x for x in (p.overnight[e, i] for e in _ref_earlier(d, lookback_sessions)) if not math.isnan(x)]
        ordinary = _ref_earlier(d, lookback_sessions, lambda e: _ref_full(p, e) and not release(e) and not fomc(e))
        moves = [x for x in map(reaction, ordinary) if x is not None]
        if math.isnan(g) or len(nights) < needed or len(moves) < needed:   # the literal reading of "no trade if ..."
            continue
        if release(d) and not math.isnan(p.o[d, 0, i]) and g <= -move_mult * statistics.pstdev(nights):
            W[d, 1:min(1 + hold_minutes, M), i] = 1.0
        a = reaction(d)
        if fomc(d) and a is not None and a <= -move_mult * statistics.pstdev(moves):
            W[d, 285:min(285 + hold_minutes, M), i] = 1.0
    return W


def _ref_l16(p, symbol="SPY", vol_ratio=1.5, lookback_sessions=20, measure="volatility") -> np.ndarray:
    P, W, i = p.px(), np.zeros(p.o.shape), p.symbols.index(symbol)

    def rv(d):
        total = 0.0
        for k in range(1, 30):
            if math.isnan(P[d, k - 1, i]) or math.isnan(P[d, k, i]):
                return None
            total += math.log(P[d, k, i] / P[d, k - 1, i]) ** 2
        return math.sqrt(total)

    def shares(e, on_day):                                                  # day e's first half hour on on_day's share basis
        return float(sum(p.v[e, :30, i])) * (p.split_factor[on_day, i] / p.split_factor[e, i])

    for d in range(len(p.days)):
        if not _ref_full(p, d):
            continue
        r1 = _ref_since_close(p, P, d, i, 29)
        window = _ref_earlier(d, lookback_sessions, lambda e: _ref_full(p, e))
        if measure == "volatility":
            today, earlier = rv(d), [x for x in map(rv, window) if x is not None]
        else:
            today, earlier = shares(d, d), [shares(e, d) for e in window]
        if r1 is None or r1 <= 0 or today is None or len(earlier) < _ref_needed(lookback_sessions, 15, 20):
            continue
        if today >= vol_ratio * statistics.median(earlier):
            W[d, 360:390, i] = 1.0
    return W


def _same_as_the_loops(rule, p: MinutePanel, reference: np.ndarray) -> np.ndarray:
    W = rule.weights(p.for_rules())
    assert W.dtype == np.float64 and W.shape == reference.shape
    different = np.argwhere((W != reference).any(axis=2))
    assert len(different) == 0, f"{rule.name} {rule.params}: differs from the plain loops first at day, minute {different[0]}"
    run_intraday(W, p)                                                      # valid weights for the engine
    return W


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_l09_matches_the_plain_loops_on_messy_panels(seed):
    p = _messy(L09_SYMBOLS, 34, seed)
    for params in _settings("L09") + [{"check_every": 20, "hold_minutes": 45}, {"lookback_sessions": 17, "z_entry": 1.5}]:
        W = _same_as_the_loops(rb.SectorResidualFallReversal(**params), p, _ref_l09(p, **params))
        assert W.any() or params.get("z_entry") == 3.0


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_l10_matches_the_plain_loops_on_messy_panels(seed):
    p = _messy(L09_SYMBOLS, 30, seed)
    p.overnight[5, :4] = np.nan                                             # a day with only five or six funds ranked
    nine = _sub(p, SECTORS)
    for params in _settings("L10") + [{"signal_end_minute": 0}, {"signal_end_minute": 359, "relative_to_spy": True}]:
        panel = p if params.get("relative_to_spy") else nine
        W = _same_as_the_loops(rb.SectorEndOfDayLoser(**params), panel, _ref_l10(panel, **params))
        assert W.any() and not W[5].any()


@pytest.mark.parametrize("seed", [1, 2, 3, 4])
def test_l11_and_l12_match_the_plain_loops_on_messy_panels(seed):
    p = _messy(["SPY", "QQQ", "IWM"], 60, seed, early=(7, 19, 33))
    for cls, sign, draft_id in ((rb.LateDayContinuationLargeMove, +1, "L11"), (rb.LateDayReversalLargeFall, -1, "L12")):
        held = 0
        for params in _settings(draft_id) + [{"lookback_sessions": 7, "move_mult": 0.0}]:
            one = _sub(p, [params.get("symbol", "SPY")])
            held += int(_same_as_the_loops(cls(**params), one, _ref_large_move(one, sign, **params)).any())
        assert held >= 3


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_l13_matches_the_plain_loops_on_messy_panels(seed):
    p = _messy(SECTORS, 30, seed)
    for params in _settings("L13") + [{"lookback_sessions": 3, "skip_first_slot": True}]:
        W = _same_as_the_loops(rb.SectorSameSlotPeriodicity(**params), p, _ref_l13(p, **params))
        assert W.any()


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_l14_matches_the_plain_loops_on_messy_panels(seed):
    p = _messy(["SPY", "DIA", "QQQ", "XLK"], 34, seed)
    for params in _settings("L14") + [{"check_every": 20, "hold_minutes": 45, "z_entry": 1.0}, {"pair": "XLK,SPY"}]:
        two = _sub(p, params.get("pair", "SPY,DIA").split(",")[::-1])       # the panel lists the second leg first
        W = _same_as_the_loops(rb.LaggardOfPairReversion(**params), two, _ref_l14(two, **params))
        assert W.any() or params.get("z_entry") == 3.0


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_l15_matches_the_plain_loops_on_messy_panels(seed):
    p = _messy(["SPY"], 130, seed, early=(7, 19, 90), events_from=56)
    trades = 0
    for params in _settings("L15") + [{"lookback_sessions": 30, "hold_minutes": 250}]:
        W = _same_as_the_loops(rb.ScheduledReleaseFallFade(**params), p, _ref_l15(p, **params))
        trades += int(W[:, 1].sum() > 0) + int(W[:, 285].sum() > 0)
    assert trades >= 6                                                      # mornings and afternoons both traded


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_l16_matches_the_plain_loops_on_messy_panels(seed):
    p = _l16_messy(seed)
    for params in _settings("L16") + [{"lookback_sessions": 5, "vol_ratio": 1.2}, {"measure": "volume", "vol_ratio": 1.2}]:
        W = _same_as_the_loops(rb.FirstHalfHourMomentumVolatile(**params), p, _ref_l16(p, **params))
        assert W.any(), params


# =====================================================================================
# 5. The look-ahead test: every class passes it, for its baseline and each neighbour,
#    and a cheating copy of each class is caught
# =====================================================================================
LEAK_DAYS = {"L09": 30, "L10": 12, "L11": 44, "L12": 44, "L13": 26, "L14": 30}


def _leak_panel(draft_id: str, rule, seed: int = 1) -> MinutePanel:
    """A messy panel for the rule's own symbols on which it trades: several sessions, two (or
    three) 13:00 closes, 3% of minutes missing, late first trades, missing night returns."""
    if draft_id == "L15":
        return _messy(rule.symbols, 130, seed, early=(7, 19, 90), events_from=56)
    if draft_id == "L16":
        return _sub(_l16_messy(seed, n_days=70), rule.symbols)
    return _messy(rule.symbols, LEAK_DAYS[draft_id], seed)


LEAK_CASES = [(draft_id, k) for draft_id in sorted(CLASSES) for k in range(len(_settings(draft_id)))]   # baseline plus each declared neighbour


@pytest.mark.parametrize("draft_id, k", LEAK_CASES, ids=[f"{d}-{'baseline' if k == 0 else f'neighbour-{k}'}" for d, k in LEAK_CASES])
def test_every_rule_passes_the_lookahead_test(draft_id, k):
    params = _settings(draft_id)[k]
    rule = CLASSES[draft_id](**params)
    p = _leak_panel(draft_id, rule)
    assert (p.n_minutes == EARLY).any() and np.isnan(p.c[:, :EARLY]).any() and len(p.days) >= 12
    W = rule.weights(p.for_rules())
    assert W.any(), "the rule never holds anything on this panel: the test would prove nothing"
    out = leak.check(rule, p)
    assert out["ok"] is True and out["failures"] == [], (rule.name, params, out["failures"][:3])
    # every one of the rule's own decisions was tried, and whole days besides
    assert out["change_points_total"] >= 2 and out["change_points_tested"] == out["change_points_total"]
    assert out["points_tested"] > 13 + M


class _BarsAhead:
    """A cheating copy of a rule: its clock runs `minutes` late. What it reads as the bar of
    minute m is really the bar of minute m + minutes, so a decision "on bars up to m-1" has
    already seen the bar of minute m, the one it is trading in."""

    def __init__(self, rule, minutes: int):
        self.rule, self.minutes = rule, minutes
        self.name, self.params, self.symbols = f"{rule.name}_reading_ahead", dict(rule.params), rule.symbols

    def weights(self, panel: MinutePanel) -> np.ndarray:
        def ahead(field: np.ndarray, blank: float) -> np.ndarray:
            out = np.full_like(field, blank)
            out[:, :-self.minutes] = field[:, self.minutes:]
            return out
        seen = MinutePanel(panel.days, panel.symbols, ahead(panel.o, NAN), ahead(panel.h, NAN), ahead(panel.l, NAN),
                           ahead(panel.c, NAN), ahead(panel.v, 0.0), panel.n_minutes, vw=ahead(panel.vw, NAN),
                           overnight=panel.overnight, day_return=panel.day_return, split_factor=panel.split_factor,
                           aux=panel.aux, known=panel.known)
        return self.rule.weights(seen)


class _DaysAhead:
    """A cheating copy of a rule whose calendar is a day behind: what it reads as yesterday's
    bars are today's. A rule that fixes its day before the open from "earlier sessions" has
    then read the whole of today."""

    def __init__(self, rule):
        self.rule = rule
        self.name, self.params, self.symbols = f"{rule.name}_reading_today", dict(rule.params), rule.symbols

    def weights(self, panel: MinutePanel) -> np.ndarray:
        def ahead(field: np.ndarray, blank: float) -> np.ndarray:
            out = np.full_like(field, blank)
            out[:-1] = field[1:]
            return out
        seen = MinutePanel(panel.days, panel.symbols, ahead(panel.o, NAN), ahead(panel.h, NAN), ahead(panel.l, NAN),
                           ahead(panel.c, NAN), ahead(panel.v, 0.0), panel.n_minutes, vw=ahead(panel.vw, NAN),
                           overnight=panel.overnight, day_return=panel.day_return, split_factor=panel.split_factor,
                           aux=panel.aux, known=panel.known)
        return self.rule.weights(seen)


# Each cheat is the class itself, reading the bar of the minute it trades in:
CHEATS = {
    "L09": lambda rule: _BarsAhead(rule, 1),        # the 10:15 check reads P[45] / P[15]
    "L10": lambda rule: _BarsAhead(rule, 31),       # the "15:00" price is P[360], the bar being bought
    "L11": lambda rule: _BarsAhead(rule, 1),        # the move "to 15:30" ends with P[360]
    "L12": lambda rule: _BarsAhead(rule, 1),
    "L13": _DaysAhead,                              # today's own half hours are in the average
    "L14": lambda rule: _BarsAhead(rule, 1),        # the gap at the 10:15 check ends with P[45]
    "L15": lambda rule: _BarsAhead(rule, 1),        # the reaction window ends with P[285]; the "09:30 bar" is 09:31's
    "L16": lambda rule: _BarsAhead(rule, 331),      # the "first half hour" is 15:01 to 15:31: it ends with P[360]
}


@pytest.mark.parametrize("draft_id", sorted(CLASSES))
def test_a_cheating_copy_of_each_rule_is_caught(draft_id):
    honest = CLASSES[draft_id]()
    cheat = CHEATS[draft_id](honest)
    p = _leak_panel(draft_id, honest)
    assert cheat.weights(p.for_rules()).any(), "the cheat never holds anything on this panel: the test would prove nothing"
    out = leak.check(cheat, p, deep_days=0)                                 # its own decisions and the random points are enough
    assert out["ok"] is False
    assert any("depends on data from" in problem for problem in out["failures"]), out["failures"][:3]   # a look-ahead, not a crash
    assert leak.check(honest, p, deep_days=0)["ok"] is True                 # the same call passes the honest rule


def _long_panel(draft_id: str, rule, seed: int = 3) -> MinutePanel:
    """A longer messy panel, for checks that need no look-ahead test."""
    if draft_id == "L15":
        return _messy(rule.symbols, 190, seed, early=(7, 19, 90), events_from=56)
    if draft_id == "L16":
        return _sub(_l16_messy(seed, n_days=70), rule.symbols)
    return _messy(rule.symbols, 64, seed)


@pytest.mark.parametrize("draft_id", sorted(CLASSES))
def test_weights_do_not_change_when_later_days_are_cut_off_or_older_days_dropped(draft_id):
    """Two more checks of the same property, without the look-ahead test's machinery. The first
    k days come out the same whether or not later days exist. And a day's weights need only the
    sessions the draft names: on a panel that starts 20 sessions later, the days that still have
    their whole window behind them come out the same."""
    # how many sessions back a decision can reach on these panels: 20 full-length sessions and up to
    # three early closes; for L15, 60 ordinary sessions when every second session is an event day
    reach = {"L10": 0, "L15": 130}.get(draft_id, 24)
    compared = 0
    for params in _settings(draft_id):
        rule = CLASSES[draft_id](**params)
        p = _long_panel(draft_id, rule)
        D = len(p.days)
        full = rule.weights(p.for_rules())
        for k in (1, D // 2, D - 1):
            np.testing.assert_array_equal(rule.weights(p.truncate_days(k).for_rules()), full[:k])
        later = rule.weights(p.slice_days(20, D).for_rules())
        np.testing.assert_array_equal(later[reach:], full[20 + reach:])
        compared += int(full[20 + reach:].any())
    assert compared >= 2                    # the days compared are days on which the rule trades


# =====================================================================================
# 6. Speed
# =====================================================================================
def test_speed_on_a_thousand_days_of_ten_symbols():
    p = random_minute_panel(n_days=1000, n_slots=M, symbols=L09_SYMBOLS, start="2012-01-03", seed=7, missing=0.01,
                            early_close={d: EARLY for d in range(60, 1000, 97)})
    for k, name in enumerate(("fomc", "cpi", "empsit")):
        p.known[name] = pd.Series((np.arange(1000) % 17 == 3 + 5 * k).astype(np.int64), index=p.days)
    rules = [rb.SectorResidualFallReversal(), rb.SectorResidualFallReversal(hold_minutes=60),
             rb.SectorEndOfDayLoser(relative_to_spy=True), rb.SectorSameSlotPeriodicity(),
             rb.SectorSameSlotPeriodicity(lookback_sessions=1), rb.LaggardOfPairReversion(pair="SPY,XLK"),
             rb.LateDayContinuationLargeMove(), rb.LateDayReversalLargeFall(), rb.ScheduledReleaseFallFade(),
             rb.FirstHalfHourMomentumVolatile(), rb.FirstHalfHourMomentumVolatile(measure="volume")]
    for rule in rules:
        view = _sub(p, rule.symbols).for_rules()
        t0 = time.perf_counter()
        W = rule.weights(view)
        seconds = time.perf_counter() - t0
        assert W.shape == (1000, M, len(rule.symbols))
        assert seconds < 2.0, f"{rule.name} {rule.params}: weights() took {seconds:.2f} s on 1,000 days"
    rng = np.random.default_rng(0)
    for rule in (rules[0], rules[2], rules[5], rules[8]):                   # the custom twins are no slower
        view = _sub(p, rule.symbols).for_rules()
        t0 = time.perf_counter()
        twin = rule.null_weights(view, rng)
        assert twin.shape == (1000, M, len(rule.symbols)) and time.perf_counter() - t0 < 2.0
