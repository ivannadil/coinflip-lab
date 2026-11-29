"""League 1, drafts L01 to L08 (qlab/intraday/rules_a.py): what each rule class must do.

Every class is pinned three ways, each independent of the other two:

  1. Hand-built panels. The holding is worked out by hand in the comments, from the draft's
     own sentences, and compared with the whole weight array: the entry minute, the exit
     minute, the stop, no trade when the condition fails, no trade on a short session,
     nothing during the warm-up.
  2. The draft again as plain loops, one day and one minute at a time (`_slow_...`). The
     class must give the same weights on messy random panels: minutes without a trade, late
     first trades, a fund that does not trade, short sessions, unknown overnight gaps.
  3. The look-ahead test (qlab.intraday.leak.check) for the baseline and each neighbour, and
     a cheating copy of each rule that is shown the bars one minute early, which the test
     must catch.

Numbers in the hand-built panels are chosen so that the arithmetic is exact in binary
(1/64, 63, 64, 65, 128, 130): a price that sits exactly on a line tests "above" against "at
or above". Synthetic prices prove the software, never the market. No test reads a real price.
"""
from __future__ import annotations

import math
import time
from fractions import Fraction
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from qlab.intraday import leak, rules_a, twins
from qlab.intraday.base import IntradayStrategy
from qlab.intraday.costs import IntradayCostModel
from qlab.intraday.engine import run_intraday
from qlab.intraday.panel import MinutePanel

from .synth_minute import random_minute_panel

M = 390
NAN = float("nan")
DRAFTS = Path(__file__).resolve().parents[1] / "research" / "drafts" / "league-1"
# the draft's own order (L06, "Universe"): a tie in relative volume goes to the first
EQUITY15 = ["SPY", "QQQ", "IWM", "DIA", "EFA", "EEM", "XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
ALL21 = EQUITY15 + ["IEF", "TLT", "SHY", "LQD", "HYG", "GLD"]

CLASSES = {
    "L01": (rules_a.FirstHalfHourMomentum, "L01-first-half-hour-predicts-last.md"),
    "L02": (rules_a.NoiseBoundaryMomentum, "L02-noise-boundary-momentum.md"),
    "L03": (rules_a.VwapTrend, "L03-vwap-trend.md"),
    "L04": (rules_a.VwapReversion, "L04-vwap-reversion.md"),
    "L05": (rules_a.OpeningRangeBreakout, "L05-opening-range-breakout.md"),
    "L06": (rules_a.InPlayFundBreakout, "L06-in-play-fund-breakout.md"),
    "L07": (rules_a.GapDownFade, "L07-gap-down-fade.md"),
    "L08": (rules_a.GapUpFollow, "L08-gap-up-follow.md"),
}


# =====================================================================================
# Helpers
# =====================================================================================
class _Sheet:
    """Hand-written minute bars. Every minute of every day starts as one quiet bar at `price`
    (open = high = low = close = vw, 1,000 shares, no overnight gap, full-length session); a
    test then rewrites only the bars it is about."""

    def __init__(self, n_days: int, symbols=("SPY",), price: float = 100.0):
        self.symbols = list(symbols)
        D, N = n_days, len(self.symbols)
        self.o, self.h, self.l, self.c, self.vw = (np.full((D, M, N), float(price)) for _ in range(5))
        self.v = np.full((D, M, N), 1000.0)
        self.n_minutes = np.full(D, M)
        self.overnight = np.zeros((D, N))
        self.split_factor = np.ones((D, N))

    def _i(self, sym) -> int:
        return self.symbols.index(sym) if isinstance(sym, str) else sym

    def quiet(self, d, price: float, minutes=slice(None), sym=0, v: float = 1000.0) -> None:
        """Quiet bars at one price."""
        i = self._i(sym)
        for field in (self.o, self.h, self.l, self.c, self.vw):
            field[d, minutes, i] = price
        self.v[d, minutes, i] = v

    def bar(self, d, m, sym=0, **fields) -> None:
        """Rewrite the named parts (o, h, l, c, vw, v) of one bar, or of a run of bars."""
        i = self._i(sym)
        for name, value in fields.items():
            getattr(self, name)[d, m, i] = value

    def close(self, d, m, price: float, sym=0) -> None:
        """Bars that close at `price`: the close, with the high or low stretched to hold it.
        Open, vw and volume stay as they were, so the session VWAP does not move."""
        i = self._i(sym)
        self.c[d, m, i] = price
        self.h[d, m, i] = np.maximum(self.h[d, m, i], price)
        self.l[d, m, i] = np.minimum(self.l[d, m, i], price)

    def no_bar(self, d, minutes, sym=0) -> None:
        i = self._i(sym)
        for field in (self.o, self.h, self.l, self.c, self.vw):
            field[d, minutes, i] = NAN
        self.v[d, minutes, i] = 0.0

    def short(self, d, length: int = 210) -> None:
        """A session that closes at 13:00."""
        self.n_minutes[d] = length

    def panel(self) -> MinutePanel:
        days = pd.bdate_range("2019-01-02", periods=len(self.n_minutes))
        return MinutePanel(days, self.symbols, self.o, self.h, self.l, self.c, self.v, self.n_minutes, vw=self.vw,
                           overnight=self.overnight, split_factor=self.split_factor)


def _own(rule, panel) -> list[str]:
    wanted = set(rule.symbols)
    return [s for s in panel.symbols if s in wanted]


def _runs(W: np.ndarray, own: list[str]) -> dict:
    """{day: [(first minute, last minute), ...]} for every day with a holding; for a rule with
    several funds the key is (day, ticker)."""
    out = {}
    for d, i in zip(*np.nonzero(W.any(axis=1))):
        on = np.flatnonzero(W[d, :, i])
        cut = np.flatnonzero(np.diff(on) > 1)
        runs = list(zip(np.r_[on[0], on[cut + 1]].tolist(), np.r_[on[cut], on[-1]].tolist()))
        out[int(d) if len(own) == 1 else (int(d), own[i])] = runs
    return out


def _assert_holds(rule, panel: MinutePanel, expected: dict) -> None:
    """The rule's whole weight array is 1 in exactly the listed minutes and 0 everywhere else.
    `expected` is {day: [(first minute, last minute), ...]}, both ends included; a rule with
    several funds uses (day, ticker) keys. The rule is given the read-only view it gets in a run."""
    own = _own(rule, panel)
    W = rule.weights(panel.for_rules())
    assert W.shape == (len(panel.days), panel.o.shape[1], len(own))
    assert _runs(W, own) == expected                        # a readable message when they differ
    want = np.zeros(W.shape)
    for key, runs in expected.items():
        d, i = (key, 0) if len(own) == 1 else (key[0], own.index(key[1]))
        for a, b in runs:
            want[d, a:b + 1, i] = 1.0
    np.testing.assert_array_equal(W, want)                  # and the exact array


def _draft(lid: str) -> tuple[dict, str]:
    """The YAML header and the text of a draft."""
    _, header, body = (DRAFTS / CLASSES[lid][1]).read_text().split("---", 2)
    return yaml.safe_load(header), body


LATE_FIRST = ((3, 12), (5, 45), (9, 2), (10, 31), (14, 33), (18, 50), (26, 20), (28, 47), (40, 5), (55, 60), (66, 31),
              (81, 1), (95, 44))            # (day, minutes without a trade at the start of it)
NEVER_TRADES = (11, 13, 20, 33, 62)         # days on which one fund does not trade at all


def _messy(symbols, n_days: int, seed: int, short=(7, 22)) -> MinutePanel:
    """Random bars with everything that goes wrong in real data: 4% of minutes without a trade,
    short sessions, late first trades and days without a trade (each fund in turn), unknown gaps."""
    N = len(symbols)
    p = random_minute_panel(n_days=n_days, n_slots=M, symbols=symbols, seed=seed, missing=0.04, start="2017-03-01",
                            early_close={d: 210 for d in short if d < n_days},
                            late_first={(d, k % N): minutes for k, (d, minutes) in enumerate(LATE_FIRST) if d < n_days},
                            never_trades=[(d, (k + 1) % N) for k, d in enumerate(NEVER_TRADES) if d < n_days])
    p.overnight[6] = NAN
    p.overnight[n_days - 3] = NAN
    for d, gap in ((60, -0.014), (64, 0.014), (70, -0.013), (74, 0.013), (78, -0.017), (84, 0.017)):
        if d < n_days - 3:                  # a few gaps of three standard deviations and more, so that the stricter
            p.overnight[d] = gap            # gap rules trade
    return p


# ---- the drafts again, as plain loops ------------------------------------------------
def _lists(panel: MinutePanel, d: int, i: int, *names: str):
    return tuple(getattr(panel, name)[d, :, i].tolist() for name in names)


def _first_minute(o: list) -> int | None:
    for m, x in enumerate(o):
        if not math.isnan(x):
            return m
    return None


def _carried(c: list) -> list:
    """P: the last traded price so far."""
    out, last = [], NAN
    for x in c:
        if not math.isnan(x):
            last = x
        out.append(last)
    return out


def _vwap_so_far(h: list, l: list, c: list, vw: list, v: list) -> list:
    """The session VWAP after each minute: the bar's own vw, or (h + l + c) / 3 for a bar without one."""
    out, value, shares = [], 0.0, 0.0
    for high, low, close, own, size in zip(h, l, c, vw, v):
        price = own if not math.isnan(own) else (high + low + close) / 3
        if not math.isnan(price) and size > 0:
            value += price * size
            shares += size
        out.append(value / shares if shares > 0 else NAN)
    return out


def _slow_l01(panel, symbol="SPY", signal_end_minute=29, hold_minutes=30, combine_twelfth=False):
    i = panel.symbols.index(symbol)
    W = np.zeros((len(panel.days), M, 1))
    for d in range(len(panel.days)):
        if panel.n_minutes[d] != 390:
            continue
        o, c = _lists(panel, d, i, "o", "c")
        f, g = _first_minute(o), float(panel.overnight[d, i])
        if f is None or f > signal_end_minute or math.isnan(g):
            continue
        P = _carried(c)
        r1 = P[signal_end_minute] / (o[f] / (1 + g)) - 1
        if not r1 > 0:
            continue
        if combine_twelfth and not P[359] / P[329] - 1 > 0:
            continue
        for m in range(390 - hold_minutes, 390):
            W[d, m, 0] = 1.0
    return W


def _slow_l02(panel, symbol="SPY", lookback_sessions=14, band_mult=1.0, exit_rule="band_or_vwap"):
    i = panel.symbols.index(symbol)
    W = np.zeros((len(panel.days), M, 1))
    checks = list(range(30, 361, 30))
    history = []                    # per earlier full session: {minute k: |P[k] / O - 1|, or None}
    for d in range(len(panel.days)):
        if panel.n_minutes[d] != 390:
            continue
        o, h, l, c, vw, v = _lists(panel, d, i, "o", "h", "l", "c", "vw", "v")
        P, V, f, g = _carried(c), _vwap_so_far(h, l, c, vw, v), _first_minute(o), float(panel.overnight[d, i])
        O = o[f] if f is not None else None
        C0 = O / (1 + g) if O is not None and not math.isnan(g) else None
        recent = history[-lookback_sessions:]
        holding = False
        for m in range(1, 390):
            if m in checks:
                k = m - 1
                values = [day[k] for day in recent if day[k] is not None]
                s = sum(values) / len(values) if len(values) >= 10 else None
                defined = C0 is not None and s is not None and not math.isnan(P[k])
                U = max(O, C0) * (1 + band_mult * s) if defined else None
                if not holding:
                    holding = U is not None and P[k] > U
                else:                                       # U exists: it did at the entry, and later minutes only add sessions
                    stop = U if exit_rule == "band" or math.isnan(V[k]) else max(U, V[k])
                    if P[k] <= stop:
                        holding = False
            W[d, m, 0] = 1.0 if holding else 0.0
        history.append({m - 1: (abs(P[m - 1] / O - 1) if O is not None and not math.isnan(P[m - 1]) else None)
                        for m in checks})
    return W


def _slow_l03(panel, symbol="QQQ", buffer_bp=0.0):
    i = panel.symbols.index(symbol)
    W = np.zeros((len(panel.days), M, 1))
    for d in range(len(panel.days)):
        if panel.n_minutes[d] != 390:
            continue
        o, h, l, c, vw, v = _lists(panel, d, i, "o", "h", "l", "c", "vw", "v")
        V = _vwap_so_far(h, l, c, vw, v)
        holding = False
        for m in range(1, 390):
            if not math.isnan(o[m - 1]):                    # bar m-1 exists
                line = V[m - 1] if holding else V[m - 1] * (1 + buffer_bp / 10_000)
                holding = c[m - 1] > line
            W[d, m, 0] = 1.0 if holding else 0.0
    return W


def _slow_l04(panel, symbol="SPY", depth_mult=1.0, lookback_sessions=20, first_entry_minute=30, last_entry_minute=359):
    i = panel.symbols.index(symbol)
    W = np.zeros((len(panel.days), M, 1))
    history = []                    # per earlier full session: its 13 half-hour moves, or None
    for d in range(len(panel.days)):
        if panel.n_minutes[d] != 390:
            continue
        o, h, l, c, vw, v = _lists(panel, d, i, "o", "h", "l", "c", "vw", "v")
        P, V, f = _carried(c), _vwap_so_far(h, l, c, vw, v), _first_minute(o)
        giving = [moves for moves in history[-lookback_sessions:] if moves is not None]
        sigma30 = sum(sum(moves) for moves in giving) / (13 * len(giving)) if len(giving) >= 15 else None
        bars = sum(1 for m in range(30) if not math.isnan(o[m]))
        holding = False
        for m in range(first_entry_minute, 390):
            price, line = P[m - 1], V[m - 1]
            if holding:
                if price >= line:
                    holding = False
            elif m <= last_entry_minute and sigma30 is not None and bars >= 27 and not math.isnan(price):
                side = max(0.000015, 0.5 * 0.01 / o[f]) + 0.000035
                if price <= line * (1 - max(depth_mult * sigma30, 3 * 2 * side)):
                    holding = True
            W[d, m, 0] = 1.0 if holding else 0.0
        if f is not None and f <= 29:
            history.append([abs(P[29] / o[f] - 1)] + [abs(P[30 * s + 29] / P[30 * s - 1] - 1) for s in range(1, 13)])
        else:
            history.append(None)
    return W


def _slow_breakout(o: list, l: list, c: list, R: int) -> tuple[bool, bool, list]:
    """(the fund may be used today, its opening range closed up, the minutes it is then held)."""
    bars = [m for m in range(R) if not math.isnan(o[m])]
    if math.isnan(o[0]) or len(bars) < R - 1:
        return False, False, []
    P = _carried(c)
    if not P[R - 1] > o[0]:
        return True, False, []
    low, held, holding = min(l[m] for m in bars), [], True
    for m in range(R, 390):
        if m >= R + 1 and holding and P[m - 1] < low:
            holding = False                                 # and no second entry
        if holding:
            held.append(m)
    return True, True, held


def _slow_l05(panel, symbol="QQQ", range_minutes=5):
    i = panel.symbols.index(symbol)
    W = np.zeros((len(panel.days), M, 1))
    for d in range(len(panel.days)):
        if panel.n_minutes[d] != 390:
            continue
        _, _, held = _slow_breakout(*_lists(panel, d, i, "o", "l", "c"), range_minutes)
        W[d, held, 0] = 1.0
    return W


def _slow_l06(panel, universe="equity15", rv_lookback_sessions=14, rv_min=1.0, range_minutes=5):
    """(weights, {day: what the twin may do}) for the in-play breakout."""
    names = {"equity15": EQUITY15, "all21": ALL21}[universe]
    own = [s for s in panel.symbols if s in names]
    W = np.zeros((len(panel.days), M, len(own)))
    history = {name: [] for name in names}      # per earlier full session: (opening volume, split factor)
    twin = {}
    for d in range(len(panel.days)):
        if panel.n_minutes[d] != 390:
            continue
        best, best_rv, today = None, None, {}
        for name in names:
            i = panel.symbols.index(name)
            o, l, c, v = _lists(panel, d, i, "o", "l", "c", "v")
            opening, factor = sum(v[:range_minutes]), float(panel.split_factor[d, i])
            recent = history[name][-rv_lookback_sessions:]
            rv = None
            if sum(1 for shares, _ in recent if shares > 0) >= 10:
                on_todays_basis = [shares * factor / then for shares, then in recent]
                rv = opening / (sum(on_todays_basis) / len(on_todays_basis))
            usable, up, held = _slow_breakout(o, l, c, range_minutes)
            today[name] = (usable and rv is not None, up, held)
            if usable and rv is not None and (best is None or rv > best_rv):    # an equal RV does not replace an earlier fund
                best, best_rv = name, rv
            history[name].append((opening, factor))
        if best is not None and best_rv >= rv_min and today[best][1]:
            W[d, today[best][2], own.index(best)] = 1.0
            twin[d] = {name: held for name, (selectable, up, held) in today.items() if selectable and up}
    return W, twin


def _slow_gap(panel, symbol, gap_mult, lookback_sessions, down: bool, exit_on_fill=True):
    i = panel.symbols.index(symbol)
    W = np.zeros((len(panel.days), M, 1))
    gaps = panel.overnight[:, i].tolist()
    for d in range(len(panel.days)):
        known = [x for x in gaps[max(0, d - lookback_sessions):d] if not math.isnan(x)]
        if panel.n_minutes[d] != 390 or len(known) < 50:
            continue
        mean = sum(known) / len(known)
        sigma = math.sqrt(sum((x - mean) ** 2 for x in known) / len(known))
        o, c = _lists(panel, d, i, "o", "c")
        g = gaps[d]
        if math.isnan(g) or math.isnan(o[0]):
            continue
        if not (g <= -gap_mult * sigma if down else g >= gap_mult * sigma):
            continue
        C0, P, holding = o[0] / (1 + g), _carried(c), True
        for m in range(1, 390):
            if m >= 2 and holding:
                if down and exit_on_fill and P[m - 1] >= C0:
                    holding = False
                if not down and P[m - 1] <= C0:
                    holding = False
            W[d, m, 0] = 1.0 if holding else 0.0
    return W


# ---- the look-ahead test ---------------------------------------------------------------
def _assert_no_lookahead(rule, panel: MinutePanel, **kw) -> dict:
    W = rule.weights(panel.for_rules())
    assert W.any(axis=(1, 2)).sum() >= 3, "the rule trades on fewer than three days here: the test would prove little"
    out = leak.check(rule, panel, **kw)
    assert out["ok"] is True and out["failures"] == [], out["failures"][:3]
    assert out["change_points_tested"] == out["change_points_total"] > 0     # every decision of every day was tried
    return out


class _Peek:
    """A cheat with the shape of the rule it wraps: the same rule, shown every bar `ahead`
    minutes early. The holding it sets for minute m has then read the bars up to minute
    m - 1 + ahead: with ahead = 1, the current minute's own bar."""

    def __init__(self, rule, ahead: int = 1):
        self.rule, self.ahead = rule, ahead
        self.name, self.params = f"peek_{rule.name}", dict(rule.params)

    @property
    def symbols(self) -> list[str]:
        return self.rule.symbols

    def weights(self, panel: MinutePanel) -> np.ndarray:
        def early(x: np.ndarray, empty: float) -> np.ndarray:
            out = np.full(x.shape, empty)
            out[:, :-self.ahead] = x[:, self.ahead:]
            return out

        shown = MinutePanel(panel.days, panel.symbols, early(panel.o, NAN), early(panel.h, NAN), early(panel.l, NAN),
                            early(panel.c, NAN), early(panel.v, 0.0), panel.n_minutes, vw=early(panel.vw, NAN),
                            overnight=panel.overnight, day_return=panel.day_return, split_factor=panel.split_factor,
                            aux=panel.aux, known=panel.known)
        return self.rule.weights(shown)


def _assert_caught(cheat, panel: MinutePanel, **kw) -> None:
    assert cheat.weights(panel.for_rules()).any(), "the cheat never trades here: the test would prove nothing"
    out = leak.check(cheat, panel, **kw)
    assert out["ok"] is False and out["failures"], cheat.name


# =====================================================================================
# 0. The contract: names, parameters, neighbours, shapes
# =====================================================================================
@pytest.mark.parametrize("lid", sorted(CLASSES))
def test_name_defaults_and_neighbours_are_the_drafts_own(lid):
    cls = CLASSES[lid][0]
    meta, _ = _draft(lid)
    assert meta["id"] == lid and meta["engine"] == "intraday"
    assert cls.name == meta["strategy"]
    assert cls.defaults == meta["params"]                   # the baseline, value for value
    assert rules_a.REGISTRY_A[meta["strategy"]] is cls
    assert issubclass(cls, IntradayStrategy)
    assert cls().params == meta["params"]
    assert len(meta["neighbors"]) == 2
    for neighbour in meta["neighbors"]:                     # every neighbour setting is reachable through parameters
        assert cls(**neighbour["params"]).params == {**meta["params"], **neighbour["params"]}
    has_own_twin = cls.null_weights is not IntradayStrategy.null_weights
    assert has_own_twin == (meta["null"] == "custom")      # a twin of its own exactly where the draft asks for one
    assert lid in (cls.__doc__ or "")                      # the docstring names its draft


def test_registry_holds_the_eight_rules_and_nothing_else():
    assert list(rules_a.REGISTRY_A) == [
        "first_half_hour_momentum", "noise_boundary_momentum", "vwap_trend", "vwap_reversion",
        "opening_range_breakout", "in_play_fund_breakout", "gap_down_fade", "gap_up_follow"]
    assert [cls for cls in rules_a.REGISTRY_A.values()] == [CLASSES[lid][0] for lid in sorted(CLASSES)]


def test_symbols_follow_the_parameters():
    for lid in ("L01", "L02", "L04", "L07", "L08"):
        assert CLASSES[lid][0]().symbols == ["SPY"]
    for lid in ("L03", "L05"):
        assert CLASSES[lid][0]().symbols == ["QQQ"]
    assert rules_a.FirstHalfHourMomentum(symbol="IWM").symbols == ["IWM"]
    assert rules_a.VwapTrend(symbol="SPY").symbols == ["SPY"]
    # L06: the draft's list, in the draft's order
    body = " ".join(_draft("L06")[1].split())               # the draft's own sentence, whatever its line breaks
    assert ("Universe `equity15`: SPY, QQQ, IWM, DIA, EFA, EEM, XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY. "
            "`all21` adds IEF, TLT, SHY, LQD, HYG, GLD.") in body
    assert rules_a.InPlayFundBreakout().symbols == EQUITY15
    assert rules_a.InPlayFundBreakout(universe="all21").symbols == ALL21
    assert rules_a.InPlayFundBreakout().describe()["symbols"] == EQUITY15


def test_parameters_that_make_no_sense_are_refused():
    bad = [
        (rules_a.FirstHalfHourMomentum, {"colour": "red"}),                 # unknown name (the base class)
        (rules_a.FirstHalfHourMomentum, {"hold_minutes": 0}),
        (rules_a.FirstHalfHourMomentum, {"hold_minutes": 30.5}),
        (rules_a.FirstHalfHourMomentum, {"signal_end_minute": 360}),        # the signal would not be known at the entry
        (rules_a.FirstHalfHourMomentum, {"combine_twelfth": True, "hold_minutes": 31}),    # P[359] is not known at minute 359
        (rules_a.FirstHalfHourMomentum, {"combine_twelfth": "yes"}),
        (rules_a.FirstHalfHourMomentum, {"symbol": 7}),
        (rules_a.NoiseBoundaryMomentum, {"exit_rule": "vwap"}),
        (rules_a.NoiseBoundaryMomentum, {"lookback_sessions": 9}),          # the draft needs 10 sessions with a value
        (rules_a.NoiseBoundaryMomentum, {"band_mult": NAN}),
        (rules_a.VwapTrend, {"buffer_bp": -1.0}),
        (rules_a.VwapReversion, {"first_entry_minute": 29}),                # the bar count of minutes 0 to 29 is not known yet
        (rules_a.VwapReversion, {"last_entry_minute": 29}),
        (rules_a.VwapReversion, {"last_entry_minute": 390}),
        (rules_a.VwapReversion, {"lookback_sessions": 14}),
        (rules_a.VwapReversion, {"depth_mult": -1.0}),
        (rules_a.OpeningRangeBreakout, {"range_minutes": 0}),
        (rules_a.OpeningRangeBreakout, {"range_minutes": True}),
        (rules_a.InPlayFundBreakout, {"universe": "stocks"}),
        (rules_a.InPlayFundBreakout, {"rv_lookback_sessions": 9}),
        (rules_a.InPlayFundBreakout, {"range_minutes": 390}),
        (rules_a.GapDownFade, {"exit_on_fill": 1}),
        (rules_a.GapDownFade, {"lookback_sessions": 49}),                   # the draft needs 50 known gaps
        (rules_a.GapUpFollow, {"gap_mult": -1.0}),
        (rules_a.GapUpFollow, {"exit_on_fill": False}),                     # L08 has no such parameter
    ]
    for cls, params in bad:
        with pytest.raises(ValueError):
            cls(**params)
    assert rules_a.FirstHalfHourMomentum(combine_twelfth=True, hold_minutes=30).params["hold_minutes"] == 30
    assert rules_a.FirstHalfHourMomentum(combine_twelfth=True, hold_minutes=10).params["hold_minutes"] == 10


def _one_of_each() -> list:
    """The baseline and both neighbours of every one-fund draft, and of L06."""
    out = []
    for lid in sorted(CLASSES):
        cls = CLASSES[lid][0]
        out.append(cls())
        out += [cls(**neighbour["params"]) for neighbour in _draft(lid)[0]["neighbors"]]
    return out


def test_weights_have_the_contract_shape_and_only_whole_holdings():
    """Days x 390 x the rule's own funds in the panel's order; 0 or 1; one fund at a time;
    flat in minute 0, on short sessions and beyond a session's end; the panel is not changed;
    and the engine accepts the array when the panel is built for exactly the rule's funds."""
    one = _messy(["IWM", "SPY", "QQQ"], 110, seed=3)
    funds = _fund_panel(ALL21, 30, 4)
    for rule in _one_of_each():
        p = funds if len(rule.symbols) > 1 else one
        before = {name: getattr(p, name).copy() for name in ("o", "h", "l", "c", "vw", "v", "overnight", "split_factor")}
        W = rule.weights(p.for_rules())
        own = _own(rule, p)
        assert W.shape == (len(p.days), M, len(own)) and W.dtype == np.float64, rule.describe()
        assert set(np.unique(W).tolist()) <= {0.0, 1.0}
        assert W.any(), rule.describe()
        assert W.sum(axis=2).max() <= 1.0                   # one fund at a time, all of the capital
        assert not W[:, 0].any()                            # nothing about today is known in the first minute
        assert not W[p.n_minutes != 390].any()              # every draft stands aside on a short session
        for name, values in before.items():
            np.testing.assert_array_equal(getattr(p, name), values)
        np.testing.assert_array_equal(rule.weights(p), W)   # the full panel and the read-only view agree
        # the engine's own checks, on a panel built for exactly this rule's funds
        cols = [p.symbols.index(s) for s in own]
        exact = MinutePanel(p.days, own, *(getattr(p, name)[:, :, cols] for name in ("o", "h", "l", "c", "v")),
                            p.n_minutes, vw=p.vw[:, :, cols], overnight=p.overnight[:, cols],
                            split_factor=p.split_factor[:, cols])
        np.testing.assert_array_equal(rule.weights(exact.for_rules()), W)
        res = run_intraday(W, exact)
        assert res.zeroed_weights == 0                      # nothing is ever held in a fund that has no price that day


def test_a_panel_without_full_sessions_or_without_the_fund():
    small = random_minute_panel(n_days=6, n_slots=30, symbols=("SPY", "QQQ"), seed=1)      # the engine's own test size
    short = random_minute_panel(n_days=6, n_slots=M, symbols=("SPY", "QQQ"), seed=1, early_close={d: 210 for d in range(6)})
    for rule in _one_of_each():
        if len(rule.symbols) > 1:
            with pytest.raises(ValueError, match="the panel has no"):
                rule.weights(small)                         # a missing fund is a wiring mistake: it is not hidden
            continue
        if rule.symbols[0] not in small.symbols:
            with pytest.raises(ValueError, match="the panel has no IWM"):
                rule.weights(small)
            continue
        for p in (small, short):                            # no full-length session: nothing is held, and nothing fails
            W = rule.weights(p.for_rules())
            assert W.shape == (6, p.o.shape[1], 1) and not W.any()


def test_shared_pieces_match_the_panel_and_the_cost_model():
    p = _messy(["AAA", "BBB", "CCC"], 12, seed=8, short=(2, 7))
    px = p.px()
    for i in range(3):                                      # the drafts' P is the panel's px(), number for number
        np.testing.assert_array_equal(rules_a._last_price_so_far(p.c[:, :, i], p.n_minutes), px[:, :, i])
    # session VWAP from the bars' own vw: 100 x 300 shares, then 104 x 100 shares -> 101. A minute without a bar adds
    # nothing, and neither does a bar without volume (the last one).
    def tiny(vw, v, h=None, l=None, c=None) -> MinutePanel:
        vw = np.array(vw, dtype=float)[None, :, None]
        bar = np.where(np.array(v)[None, :, None] > 0, 1.0, NAN)
        h, l, c = (bar * 100.0 if x is None else np.array(x, dtype=float)[None, :, None] for x in (h, l, c))
        return MinutePanel(pd.bdate_range("2019-01-02", periods=1), ["AAA"], c, h, l, c, np.array(v, dtype=float)[None, :, None],
                           vw.shape[1], vw=vw)

    got = rules_a._session_vwap(tiny([NAN, 100.0, NAN, 104.0, 104.0], [0.0, 300.0, 0.0, 100.0, 0.0]), 0)
    assert np.isnan(got[0, 0]) and got[0, 1:].tolist() == [100.0, 100.0, 101.0, 101.0]
    # a bar that carries no vw: the drafts' stand-in, its typical price (103 + 99 + 101) / 3 = 101, on 100 shares
    got = rules_a._session_vwap(tiny([99.0, NAN], [100.0, 100.0], h=[99.0, 103.0], l=[99.0, 99.0], c=[99.0, 101.0]), 0)
    assert got[0].tolist() == [99.0, 100.0]
    # bars that all traded at one price: the VWAP is that price exactly, whatever the volumes. (In floating point
    # 54.39 x 159,346 / 159,346 is not 54.39, so without care a close AT this VWAP would count as above it.)
    assert 54.39 * 159346.0 / 159346.0 != 54.39
    got = rules_a._session_vwap(tiny([54.39] * 4, [159346.0, 7.0, 1234567.0, 31.0]), 0)
    assert got[0].tolist() == [54.39] * 4
    # and on a messy panel it is the exact weighted average to twelve digits (exact fractions against running sums
    # of up to 390 floats)
    for i in range(3):
        got = rules_a._session_vwap(p, i)
        for d in (0, 5):
            value = shares = Fraction(0)
            for m in range(int(p.n_minutes[d])):
                if p.v[d, m, i] > 0:
                    value += Fraction(float(p.vw[d, m, i])) * Fraction(float(p.v[d, m, i]))
                    shares += Fraction(float(p.v[d, m, i]))
                if shares == 0:
                    assert np.isnan(got[d, m])
                else:
                    assert abs(got[d, m] - float(value / shares)) <= 1e-12 * got[d, m], (i, d, m)
    # L04's cost per side is the conventions' default model (one cent, floor 0.15 bp, extra 0.35 bp)
    model = IntradayCostModel()
    assert (model.tick, model.floor_bps, model.extra_bps, model.multiplier, model.half_spread_table) == (0.01, 0.15, 0.35, 1.0, None)
    first_open = p.fill_open()[:, 0, :]
    np.testing.assert_array_equal(rules_a._cost_per_side(first_open)[~np.isnan(first_open)],
                                  model.side_cost(p)[:, 0, :][~np.isnan(first_open)])
    assert rules_a._cost_per_side(np.array([100.0, 400.0])).tolist() == pytest.approx([0.5e-4 + 0.35e-4, 0.15e-4 + 0.35e-4])
    # the rows before a row: never the row itself, NaN where the history has not started
    table = np.array([1.0, 2.0, NAN, 4.0, 5.0])
    before = rules_a._rows_before(table, 2)
    assert np.isnan(before[0]).all() and np.isnan(before[1, 0]) and before[1, 1] == 1.0
    assert before[2].tolist() == [1.0, 2.0] and before[4, 1] == 4.0 and np.isnan(before[4, 0])
    means = rules_a._mean_of_rows_before(table, 2, at_least=2)
    assert np.isnan(means[[0, 1, 3, 4]]).all() and means[2] == 1.5
    spread = rules_a._spread_of_rows_before(np.array([0.0, 2.0, 4.0, 9.0]), 3, at_least=3)
    assert np.isnan(spread[:3]).all() and spread[3] == pytest.approx(math.sqrt(8.0 / 3.0))     # divided by n, not n - 1


# =====================================================================================
# L01  first_half_hour_momentum
# =====================================================================================
def test_l01_holds_the_last_half_hour_when_the_move_from_yesterdays_close_to_ten_is_up():
    s = _Sheet(12)                                          # quiet days at 100, no gap: C0 = 100
    # day 0: nothing moves. r1 = P[29] / C0 - 1 = 0, which is not above 0: no trade.
    s.close(1, 29, 101.0)                                   # day 1: P[29] = 101, r1 = +1%: held 360..389 (bar 30 is back at 100)
    s.close(2, [28, 30], 101.0)                             # day 2: up at minutes 28 and 30 but P[29] = 100: no trade
    s.quiet(3, 125.0)                                       # day 3: gap up 25% (C0 = 125 / 1.25 = 100), then a fall to 110 by 10:00:
    s.overnight[3, 0] = 0.25                                #        down from the open, UP from yesterday's close (r1 = +10%): held
    s.close(3, 29, 110.0)
    s.quiet(4, 75.0)                                        # day 4: gap down 25% (C0 = 75 / 0.75 = 100), then a rise to 90:
    s.overnight[4, 0] = -0.25                               #        up from the open, DOWN from yesterday's close: no trade
    s.close(4, 29, 90.0)
    s.quiet(5, 125.0)                                       # day 5: gap up 25%, back at exactly yesterday's close: r1 = 0: no trade
    s.overnight[5, 0] = 0.25
    s.close(5, 29, 100.0)
    s.close(6, 29, 101.0)                                   # day 6: an up morning on a short session: no trade
    s.short(6)
    s.close(7, 29, 101.0)                                   # day 7: an up morning, overnight unknown: no trade
    s.overnight[7, 0] = NAN
    s.no_bar(8, slice(0, 30))                               # day 8: the first bar is at minute 30 (f > 29): no trade
    s.quiet(8, 101.0, slice(30, M))
    s.no_bar(9, slice(0, 29))                               # day 9: the first bar is minute 29: C0 = o[29] = 100, P[29] = 101: held
    s.close(9, 29, 101.0)
    s.close(10, 28, 101.0)                                  # day 10: no bar at minute 29, so P[29] is minute 28's close, 101: held
    s.no_bar(10, 29)
    s.no_bar(11, slice(None))                               # day 11: the fund does not trade: no trade
    last = [(360, 389)]
    _assert_holds(rules_a.FirstHalfHourMomentum(), s.panel(), {1: last, 3: last, 9: last, 10: last})
    # the other two parameters move the window and the reading minute
    _assert_holds(rules_a.FirstHalfHourMomentum(hold_minutes=10), s.panel(), {d: [(380, 389)] for d in (1, 3, 9, 10)})
    # read at the end of minute 30 instead: day 2 is up there (101); days 3 and 5 are back at 125 against a
    # previous close of 100; days 1, 9 and 10 are back at 100; day 8's first bar is minute 30, opening and closing at 101
    _assert_holds(rules_a.FirstHalfHourMomentum(signal_end_minute=30), s.panel(), {2: last, 3: last, 5: last})


def test_l01_neighbour_also_wants_the_twelfth_half_hour_up():
    s = _Sheet(6)
    for d in range(5):
        s.close(d, 29, 101.0)                               # days 0 to 4: r1 = +1%
    # day 0: P[329] = P[359] = 100, r12 = 0: no trade with the neighbour
    s.close(1, 359, 100.5)                                  # day 1: P[359] = 100.5 against P[329] = 100: r12 > 0: held
    s.close(2, 329, 99.5)                                   # day 2: P[329] = 99.5 against P[359] = 100: r12 > 0: held
    s.close(3, 329, 100.5)                                  # day 3: P[329] = 100.5 against P[359] = 100: r12 < 0: no trade
    s.close(4, [328, 330, 358], [99.0, 99.0, 101.0])        # day 4: the minutes next to 329 and 359 do not count: r12 = 0
    s.close(5, 359, 100.5)                                  # day 5: r12 > 0 but the morning was flat (r1 = 0): no trade
    last = [(360, 389)]
    _assert_holds(rules_a.FirstHalfHourMomentum(combine_twelfth=True), s.panel(), {1: last, 2: last})
    _assert_holds(rules_a.FirstHalfHourMomentum(), s.panel(), {d: last for d in range(5)})


def test_l01_neighbour_on_another_fund_reads_that_fund_only():
    s = _Sheet(2, symbols=("SPY", "IWM"))
    s.close(0, 29, 101.0, sym="SPY")                        # day 0: SPY up, IWM flat
    s.close(1, 29, 101.0, sym="IWM")                        # day 1: IWM up, SPY flat
    _assert_holds(rules_a.FirstHalfHourMomentum(), s.panel(), {0: [(360, 389)]})
    _assert_holds(rules_a.FirstHalfHourMomentum(symbol="IWM"), s.panel(), {1: [(360, 389)]})


# =====================================================================================
# L02  noise_boundary_momentum
# =====================================================================================
def _band_sheet(history: int = 14, short=(), late=()) -> tuple[_Sheet, int]:
    """`history` earlier sessions and one test day (returned as its index).

    In a history session the fund opens at 64 and trades at 65 from its first close on: at
    every check minute it is |65 / 64 - 1| = 1/64 from its open, and it never trades (65 is
    on its own band of 64 x 65/64, not above it). A session listed in `late` has its first bar
    at minute 45, so it gives no value for the 10:00 check and one for all later checks. A
    session listed in `short` closes at 13:00 after doubling from its open.

    The test day is quiet at 128 with no gap: O = C0 = 128, the session VWAP is 128, and once
    s exists the band is 128 x (1 + 1/64) = 130 at every check.
    """
    s = _Sheet(history + 1, price=65.0)
    for d in range(history):
        if d in late:
            s.no_bar(d, slice(0, 45))
            s.bar(d, 45, o=64.0, l=64.0)
        else:
            s.bar(d, 0, o=64.0, l=64.0)
        if d in short:
            s.short(d)
            s.close(d, slice(0, M), 128.0)
    s.quiet(history, 128.0)
    return s, history


def test_l02_buys_above_the_band_at_a_check_and_sells_back_at_the_stop_line():
    s, T = _band_sheet()
    s.close(T, 29, 130.0)                                   # 10:00: P[29] = 130 is ON the band, not above: flat
    s.close(T, slice(59, 119), 131.0)                       # 10:30: P[59] = 131 > 130: buy at 60. 11:00: P[89] = 131: keep
    s.close(T, slice(100, 110), 90.0)                       # a collapse between two checks is not looked at
    s.close(T, 119, 130.0)                                  # 11:30: P[119] = 130 <= max(band 130, VWAP 128): sell at 120
    s.close(T, slice(149, M), 132.0)                        # 12:00: P[149] = 132: buy again at 150; above at every later check
    for rule in (rules_a.NoiseBoundaryMomentum(), rules_a.NoiseBoundaryMomentum(exit_rule="band")):
        _assert_holds(rule, s.panel(), {T: [(60, 119), (150, 389)]})


def test_l02_each_check_reads_the_minute_before_it_and_only_checks_trade():
    s, T = _band_sheet()
    s.close(T, 29, 131.0)                                   # only minute 29 is high: buy at 30; at 10:30 P[59] = 128: sell at 60
    _assert_holds(rules_a.NoiseBoundaryMomentum(), s.panel(), {T: [(30, 59)]})
    s, T = _band_sheet()
    s.close(T, [28, 30], 131.0)                             # high at minutes 28 and 30, P[29] = 128: nothing
    s.close(T, slice(31, 59), 131.0)                        # high all the way between two checks, P[59] = 128: nothing
    _assert_holds(rules_a.NoiseBoundaryMomentum(), s.panel(), {})
    s, T = _band_sheet()
    s.close(T, 28, 131.0)                                   # no bar at minute 29: P[29] is minute 28's close: buy at 30
    s.no_bar(T, 29)
    _assert_holds(rules_a.NoiseBoundaryMomentum(), s.panel(), {T: [(30, 59)]})
    s, T = _band_sheet()
    s.close(T, slice(359, M), 131.0)                        # the last check is 15:30: buy at 360 and hold to the close
    _assert_holds(rules_a.NoiseBoundaryMomentum(), s.panel(), {T: [(360, 389)]})
    s, T = _band_sheet()
    s.close(T, slice(360, M), 131.0)                        # above the band only after the last check: nothing
    _assert_holds(rules_a.NoiseBoundaryMomentum(), s.panel(), {})
    s, T = _band_sheet()
    s.no_bar(T, slice(0, 40))                               # the first bar is at minute 40: at 10:00 there is no price, no entry
    s.close(T, slice(59, M), 131.0)                         # at 10:30 O = o[40] = 128 and P[59] = 131: buy at 60
    _assert_holds(rules_a.NoiseBoundaryMomentum(), s.panel(), {T: [(60, 389)]})


def test_l02_stop_line_is_the_higher_of_band_and_vwap_and_the_neighbour_drops_vwap():
    def day(price_at_the_second_check: float) -> MinutePanel:
        s, T = _band_sheet()
        s.close(T, slice(29, 59), 131.0)                    # 10:00: P[29] = 131 > 130: buy at 30
        s.close(T, 59, price_at_the_second_check)
        # minutes 30 to 59 trade mostly near their highs: vw = 136 on the same volume as the first 30 minutes,
        # so VWAP[59] = (30 x 128 + 30 x 136) / 60 = 132. (Their typical price (137 + 128 + c) / 3 is about 132,
        # which would put a typical-price VWAP near 130: the bars' own vw is what counts.)
        s.bar(T, slice(30, 60), vw=136.0, h=137.0)
        return s.panel()

    T = 14
    with_vwap, band_only = rules_a.NoiseBoundaryMomentum(), rules_a.NoiseBoundaryMomentum(exit_rule="band")
    # P[59] = 131: above the band (130), at or below VWAP (132). Baseline sells at 60; the neighbour keeps until
    # the 11:00 check, where P[89] = 128 is below the band.
    _assert_holds(with_vwap, day(131.0), {T: [(30, 59)]})
    _assert_holds(band_only, day(131.0), {T: [(30, 89)]})
    _assert_holds(with_vwap, day(132.0), {T: [(30, 59)]})   # exactly on VWAP: "at or below" sells
    _assert_holds(with_vwap, day(132.5), {T: [(30, 89)]})   # above both lines: kept until 11:00


def test_l02_band_is_drawn_from_the_higher_of_the_open_and_yesterdays_close():
    s, T = _band_sheet()
    s.quiet(T, 96.0)                                        # gap down 25%: O = 96, C0 = 96 / 0.75 = 128, band = 130
    s.overnight[T, 0] = -0.25
    s.close(T, slice(29, 59), 100.0)                        # 10:00: 100 is far above the open's own band (97.5), below 130: flat
    s.close(T, slice(59, M), 131.0)                         # 10:30: above 130: buy at 60, never back at 130: held to the close
    _assert_holds(rules_a.NoiseBoundaryMomentum(), s.panel(), {T: [(60, 389)]})
    s, T = _band_sheet()
    s.overnight[T, 0] = 1.0                                 # gap up 100%: C0 = 64, O = 128, band = 130 (from the open)
    s.close(T, slice(29, 59), 129.0)                        # 10:00: 129 is above yesterday's close and its band (65), below 130: flat
    s.close(T, slice(59, M), 130.5)                         # 10:30: above 130: buy at 60
    _assert_holds(rules_a.NoiseBoundaryMomentum(), s.panel(), {T: [(60, 389)]})


def test_l02_band_multiple_and_lookback_are_honoured():
    for price, held in ((131.0, {}), (132.0, {}), (132.5, {14: [(30, 389)]})):
        s, T = _band_sheet()
        s.close(T, slice(29, M), price)                     # twice the usual distance: the band is 128 x (1 + 2/64) = 132
        _assert_holds(rules_a.NoiseBoundaryMomentum(band_mult=2.0), s.panel(), held)
    # a 20-session window still reaches a session 20 back that doubled from its open; the 14-session window does not
    s, T = _band_sheet(history=20)
    s.close(0, slice(0, M), 128.0)
    s.close(T, slice(29, M), 131.0)
    _assert_holds(rules_a.NoiseBoundaryMomentum(), s.panel(), {T: [(30, 389)]})
    _assert_holds(rules_a.NoiseBoundaryMomentum(lookback_sessions=20), s.panel(), {})      # band 128 x (1 + (19/64 + 1) / 20) = 136.3


def test_l02_a_last_price_without_an_open_does_not_stand_in_for_the_days_first_bar():
    s, T = _band_sheet()
    s.close(T, slice(29, M), 131.0)
    s.bar(T, slice(0, 41), o=NAN)                           # a broken panel: 41 minutes with closes and no opens. The day's
    # opening price is then o[41], which the 10:00 check cannot know: nothing is bought there, although a last price
    # exists. The 10:30 check can: buy at 60. Fail closed, and no look-ahead.
    _assert_holds(rules_a.NoiseBoundaryMomentum(), s.panel(), {T: [(60, 389)]})


def test_l02_no_trade_without_a_gap_on_a_short_session_or_in_the_warm_up():
    def test_day_far_above(**kw) -> tuple[_Sheet, int]:
        s, T = _band_sheet(**kw)
        s.close(T, slice(29, M), 131.0)                     # above 130 at every check from 10:00
        return s, T

    rule = rules_a.NoiseBoundaryMomentum()
    s, T = test_day_far_above()
    _assert_holds(rule, s.panel(), {T: [(30, 389)]})        # the plain case
    s, T = test_day_far_above()
    s.overnight[T, 0] = NAN                                 # yesterday's close is unknown: C0 undefined, no entry all day
    _assert_holds(rule, s.panel(), {})
    s, T = test_day_far_above()
    s.short(T)                                              # the test day closes at 13:00: no trade
    _assert_holds(rule, s.panel(), {})
    s, T = test_day_far_above(history=9)                    # only 9 earlier sessions give a value: no entry
    _assert_holds(rule, s.panel(), {})
    s, T = test_day_far_above(history=10)                   # 10 give one (their mean is still 1/64): trade
    _assert_holds(rule, s.panel(), {T: [(30, 389)]})
    # five of the 14 sessions had no trade by 10:00, so only 9 give a value for the 10:00 check: no entry there.
    # All 14 give one for 10:30 (each was 1/64 from its own open): buy at 60.
    s, T = test_day_far_above(late=(2, 3, 4, 5, 6))
    _assert_holds(rule, s.panel(), {T: [(60, 389)]})
    s, T = test_day_far_above(late=(2, 3, 4, 5))            # four: 10 values for 10:00: buy at 30
    _assert_holds(rule, s.panel(), {T: [(30, 389)]})
    # an earlier short session is skipped. Counted, its doubling (a distance of 1.0) would lift the average to
    # (13/64 + 1) / 14 = 0.086 and the band to 139, and 131 would not be above it.
    s, T = test_day_far_above(history=15, short=(7,))
    _assert_holds(rule, s.panel(), {T: [(30, 389)]})
    # only the previous 14 full sessions count: the fifteenth back doubled from its open, and that is not looked at
    s, T = test_day_far_above(history=15)
    s.close(0, slice(0, M), 128.0)
    _assert_holds(rule, s.panel(), {T: [(30, 389)]})
    s, T = test_day_far_above(history=15)                   # the same doubling fourteen sessions back is inside the window:
    s.close(1, slice(0, M), 128.0)                          # the band is 128 x (1 + (13/64 + 1) / 14) = 139, and 131 is below it
    _assert_holds(rule, s.panel(), {})


# =====================================================================================
# L03  vwap_trend
# =====================================================================================
def test_l03_holds_in_every_minute_after_a_close_above_vwap():
    s = _Sheet(9, symbols=("QQQ",))                         # quiet at 100 on 1,000 shares a minute: VWAP = 100 all day
    # day 0: every close is ON VWAP, never above: flat all day
    s.close(1, 9, 101.0)                                    # day 1: bar 9 closes above: hold minute 10; bar 10 is back at 100: flat at 11
    s.close(2, slice(9, 20), 101.0)                         # day 2: bars 9..19 close above: hold 10..20
    s.no_bar(2, 15)                                         #        bar 15 is missing: the weight of minute 16 is unchanged (held)
    s.no_bar(2, 30)                                         #        a missing bar while flat changes nothing either
    s.close(2, slice(388, M), 101.0)                        #        bar 388 above: hold the last minute; bar 389 decides nothing
    s.close(3, 0, 101.0)                                    # day 3: the first bar closes above: hold minute 1 (minute 0 is always flat)
    s.close(4, 50, 101.0)                                   # day 4: bar 50 above, then no bars until 60: held 51..60,
    s.no_bar(4, slice(51, 60))                              #        and bar 60 (at VWAP) ends it at 61
    s.close(5, slice(9, 20), 101.0)                         # day 5: a short session: no trade
    s.short(5)
    # day 6: VWAP is weighted by volume and contains the bar itself. Ten bars at 100 (10,000 shares), then bar 10
    # with 10,000 shares at vw 110: VWAP[10] = (1,000,000 + 1,100,000) / 20,000 = 105. Its close, 104, is not above.
    s.bar(6, 10, vw=110.0, v=10_000.0, h=110.0, c=104.0)
    # bar 11: 1,000 shares at vw 105 keep VWAP at 105; the close, 106, is above: hold minute 12. Bar 12 is at 100: flat.
    s.bar(6, 11, vw=105.0, h=106.0, c=106.0)
    # day 7: the bar's own vw counts, not its typical price. Bar 10: low 99, high 103, close 101, vw 102.5 on 100,000
    # shares. VWAP[10] = (1,000,000 + 10,250,000) / 110,000 = 102.3, above the close: flat. (A VWAP from the typical
    # price (103 + 99 + 101) / 3 = 101 would be 100.9, below the close.)
    s.bar(7, 10, l=99.0, h=103.0, c=101.0, vw=102.5, v=100_000.0)
    s.no_bar(8, slice(0, 50))                               # day 8: no trade until minute 50: flat until then;
    s.close(8, 50, 101.0)                                   #        bar 50 closes above its own vw (100): hold minute 51
    _assert_holds(rules_a.VwapTrend(), s.panel(),
                  {1: [(10, 10)], 2: [(10, 20), (389, 389)], 3: [(1, 1)], 4: [(51, 60)], 6: [(12, 12)], 8: [(51, 51)]})
    _assert_holds(rules_a.VwapTrend(symbol="QQQ", buffer_bp=0.0), s.panel(),
                  {1: [(10, 10)], 2: [(10, 20), (389, 389)], 3: [(1, 1)], 4: [(51, 60)], 6: [(12, 12)], 8: [(51, 51)]})


def test_l03_a_close_exactly_at_vwap_is_not_above_it_whatever_the_rounding():
    s = _Sheet(3, symbols=("QQQ",), price=54.39)
    rng = np.random.default_rng(0)
    s.v[:] = rng.integers(1, 2_000_000, size=s.v.shape).astype(float)     # every bar at 54.39 on awkward volumes:
    s.close(1, 200, 54.40)                                  # VWAP is 54.39 exactly. Day 0: flat all day. Day 1: one close
    s.no_bar(2, slice(0, 17))                               # a cent above: hold minute 201. Day 2: a late start changes nothing.
    _assert_holds(rules_a.VwapTrend(), s.panel(), {1: [(201, 201)]})
    _assert_holds(rules_a.VwapTrend(buffer_bp=5.0), s.panel(), {})          # 54.40 is 1.8 bp above: not enough for the neighbour


def test_l03_on_a_panel_without_vw_the_typical_price_stands_in():
    s = _Sheet(1, symbols=("QQQ",))
    s.bar(0, 10, l=99.0, h=103.0, c=101.0, v=100_000.0)    # the bar of day 7 above, on a panel that carries no vw at all:
    s.vw[:] = NAN                                           # its typical price is (103 + 99 + 101) / 3 = 101 and the VWAP
    #                                                         (1,000,000 + 10,100,000) / 110,000 = 100.9. The close, 101, is above.
    _assert_holds(rules_a.VwapTrend(), s.panel(), {0: [(11, 11)]})


def test_l03_neighbour_needs_five_basis_points_to_enter_and_only_vwap_to_stay():
    s = _Sheet(1, symbols=("QQQ",))                         # VWAP = 100; the entry line is 100 x 1.0005 = 100.05
    s.close(0, 9, 100.04)                                   # above VWAP, below the entry line: the buffer rule stays flat
    s.close(0, 19, 100.06)                                  # above the entry line: buy at 20
    s.close(0, 20, 100.02)                                  # above VWAP only: a holder keeps (21)
    s.close(0, 21, 100.04)                                  # still above VWAP: keeps (22); bar 22 closes ON VWAP: flat at 23
    s.close(0, 23, 100.04)                                  # above VWAP, below the entry line, and flat: stays flat
    _assert_holds(rules_a.VwapTrend(buffer_bp=5.0), s.panel(), {0: [(20, 22)]})
    _assert_holds(rules_a.VwapTrend(), s.panel(), {0: [(10, 10), (20, 22), (24, 24)]})


# =====================================================================================
# L04  vwap_reversion
# =====================================================================================
def _reversion_sheet(history: int = 20, late=(), short=(), price: float = 64.0, calm: bool = False) -> tuple[_Sheet, int]:
    """`history` earlier sessions and one test day (returned as its index).

    A history session opens at 64 and trades at 77 from its first close on. Its first half
    hour moved |77 / 64 - 1| = 13/64 and its other twelve did not move, so its 13 half-hour
    moves average 1/64. It never trades (its price is on its own VWAP). With calm=True the
    history sessions are quiet at `price` instead: sigma30 = 0. A session listed in `late`
    has its first bar at minute 30 and gives no sigma30. A session listed in `short` closes
    at 13:00 after doubling from its open.

    The test day is quiet at `price` (64): VWAP = 64 all day. With sigma30 = 1/64 the depth is
    1/64 (the cost floor, 6 x 1.13 bp, is far smaller) and the entry line is 64 x 63/64 = 63.
    """
    s = _Sheet(history + 1, price=price if calm else 77.0)
    for d in range(history):
        if d in late:
            s.no_bar(d, slice(0, 30))
        elif not calm:
            s.bar(d, 0, o=64.0, l=64.0)
        if d in short:
            s.short(d)
            s.close(d, slice(0, M), 128.0)
    s.quiet(history, price)
    return s, history


def test_l04_buys_one_typical_half_hour_move_below_vwap_and_sells_back_at_vwap():
    rule = rules_a.VwapReversion()
    s, T = _reversion_sheet()
    s.close(T, slice(99, 150), 63.0)                        # P[99] = 63 is ON the entry line (at or below): buy at 100
    #                                                         bar 150 is back at 64 = VWAP: sell at 151
    s.close(T, slice(200, M), 62.5)                         # P[200] = 62.5: buy again at 201; never back at 64: sold at the close
    _assert_holds(rule, s.panel(), {T: [(100, 150), (201, 389)]})
    s, T = _reversion_sheet()
    s.close(T, slice(99, M), 63.01)                         # a cent above the line all day: nothing
    _assert_holds(rule, s.panel(), {})
    s, T = _reversion_sheet()
    s.close(T, slice(99, 380), 63.0)                        # bought at 100, back at VWAP in bar 380: an exit may come after 15:29
    s.no_bar(T, slice(120, 140))                            # minutes without a bar change nothing while holding
    _assert_holds(rule, s.panel(), {T: [(100, 380)]})


def test_l04_entries_only_from_ten_oclock_to_fifteen_twenty_nine():
    rule = rules_a.VwapReversion()
    s, T = _reversion_sheet()
    s.close(T, slice(20, 29), 60.0)                         # far below before 10:00, back at 64 in bar 29: nothing
    _assert_holds(rule, s.panel(), {})
    s, T = _reversion_sheet()
    s.close(T, slice(20, 40), 60.0)                         # still far below at the end of minute 29: buy at 30, the first
    _assert_holds(rule, s.panel(), {T: [(30, 40)]})         # entry minute; bar 40 is back at VWAP: sell at 41
    s, T = _reversion_sheet()
    s.close(T, slice(359, M), 60.0)                         # falls in bar 359: the entry would be minute 360, too late
    _assert_holds(rule, s.panel(), {})
    s, T = _reversion_sheet()
    s.close(T, 358, 60.0)                                   # falls in bar 358: buy at 359, the last entry minute;
    _assert_holds(rule, s.panel(), {T: [(359, 359)]})       # bar 359 is back at VWAP: sell at 360
    s, T = _reversion_sheet()
    s.close(T, slice(358, M), 60.0)                         # the same, never back: held to the close
    _assert_holds(rule, s.panel(), {T: [(359, 389)]})
    s, T = _reversion_sheet()
    s.close(T, slice(50, M), 60.0)
    _assert_holds(rules_a.VwapReversion(first_entry_minute=120, last_entry_minute=200), s.panel(), {T: [(120, 389)]})
    _assert_holds(rules_a.VwapReversion(first_entry_minute=30, last_entry_minute=40), s.panel(), {})    # it fell after minute 40


def test_l04_vwap_is_the_bars_own_vw_weighted_by_volume_and_contains_the_last_bar():
    rule = rules_a.VwapReversion()
    # Bars 40..49: 10,000 shares each, almost all at the high (vw = 64), closing at 62.8 with a low of 60.
    # VWAP stays 64, the line stays 63, and 62.8 is below it: buy at 41. Bar 50 is back at 64: sell at 51.
    # (With the typical price (64 + 60 + 62.8) / 3 = 62.27 the VWAP would fall to 63.65 after bar 40 and the line to
    # 62.66, above which 62.8 sits: no trade.)
    s, T = _reversion_sheet()
    s.bar(T, slice(40, 50), l=60.0, c=62.8, v=10_000.0)
    _assert_holds(rule, s.panel(), {T: [(41, 50)]})
    # Holding at 63 with VWAP at 64. Bar 200 trades a million shares at vw 60 and closes at 63:
    # VWAP[200] = (200 x 64 x 1,000 + 60 x 1,000,000) / 1,200,000 = 60.67, and 63 is at or above it: sell at 201.
    # Afterwards the price is above VWAP, so there is no second entry.
    s, T = _reversion_sheet()
    s.close(T, slice(99, M), 63.0)
    s.bar(T, 200, vw=60.0, l=60.0, v=1_000_000.0)
    _assert_holds(rule, s.panel(), {T: [(100, 200)]})


def test_l04_depth_is_the_larger_of_the_typical_move_and_three_round_trips():
    # neighbour: twice as far. The line is 64 x (1 - 2/64) = 62.
    for price, held in ((63.0, {}), (62.0, {20: [(100, 389)]})):
        s, T = _reversion_sheet()
        s.close(T, slice(99, M), price)
        _assert_holds(rules_a.VwapReversion(depth_mult=2.0), s.panel(), held)
    # the cost floor. After 20 sessions without any move sigma30 = 0, so the depth is 3 x 2 x side. At a price of 100,
    # side = max(0.15 bp, half a cent / 100 = 0.5 bp) + 0.35 bp = 0.85 bp, the depth 5.1 bp, the line 99.949.
    for price, held in ((99.95, {}), (99.94, {20: [(100, 389)]})):
        s, T = _reversion_sheet(price=100.0, calm=True)
        s.close(T, slice(99, M), price)
        _assert_holds(rules_a.VwapReversion(), s.panel(), held)
    # At a price of 400 half a cent is 0.125 bp, below the 0.15 bp floor: side = 0.5 bp, depth 3 bp, line 399.88.
    for price, held in ((399.89, {}), (399.87, {20: [(100, 389)]})):
        s, T = _reversion_sheet(price=400.0, calm=True)
        s.close(T, slice(99, M), price)
        _assert_holds(rules_a.VwapReversion(), s.panel(), held)


def test_l04_no_entry_on_a_thin_morning_a_short_session_or_in_the_warm_up():
    def far_below(**kw) -> tuple[_Sheet, int]:
        s, T = _reversion_sheet(**kw)
        s.close(T, slice(99, M), 60.0)
        return s, T

    rule = rules_a.VwapReversion()
    s, T = far_below()
    _assert_holds(rule, s.panel(), {T: [(100, 389)]})       # the plain case
    s, T = far_below()
    s.no_bar(T, [3, 7, 11, 15])                             # 26 bars in minutes 0 to 29: a thin VWAP, no entry
    _assert_holds(rule, s.panel(), {})
    s, T = far_below()
    s.no_bar(T, [3, 7, 11])                                 # 27 bars: enough
    _assert_holds(rule, s.panel(), {T: [(100, 389)]})
    s, T = far_below()
    s.short(T)                                              # the test day closes at 13:00
    _assert_holds(rule, s.panel(), {})
    s, T = far_below(history=14)                            # 14 earlier sessions: no sigma30
    _assert_holds(rule, s.panel(), {})
    s, T = far_below(history=15)                            # 15: enough
    _assert_holds(rule, s.panel(), {T: [(100, 389)]})
    s, T = far_below(late=(1, 2, 3, 4, 5, 6))               # six of the 20 had no trade by 10:00: 14 give sigma30
    _assert_holds(rule, s.panel(), {})
    # five such sessions: 15 give one, and it is still 1/64, so 63 is on the line and 63.01 is not
    for price, held in ((63.0, {20: [(100, 389)]}), (63.01, {})):
        s, T = _reversion_sheet(late=(1, 2, 3, 4, 5))
        s.close(T, slice(99, M), price)
        _assert_holds(rule, s.panel(), held)
    # an earlier short session is skipped: it is not one of "the previous 20 full-length sessions". Here 21 sessions
    # come before the test day: one short, five that give no sigma30, fifteen that do. Skipping the short one, the 20
    # full sessions hold all fifteen: trade. Counted as one of the 20, it would push the oldest session out and leave
    # fourteen: no trade.
    s, T = _reversion_sheet(history=21, late=(1, 2, 3, 4, 5), short=(10,))
    s.close(T, slice(99, M), 63.0)
    _assert_holds(rule, s.panel(), {T: [(100, 389)]})
    # only the previous 20 full sessions count. A session 21 back that fell by half in its first half hour is not
    # looked at: the line is still 63. The same session 20 back is: its day averages (1/2) / 13, sigma30 becomes
    # (19/64 + 1/26) / 20 = 0.0168, the line 64 x (1 - 0.0168) = 62.93, and 63 is above it.
    for wild, held in ((0, {21: [(100, 389)]}), (1, {})):
        s, T = _reversion_sheet(history=21)
        s.close(wild, slice(0, M), 32.0)
        s.bar(wild, slice(1, M), o=32.0, vw=32.0)           # it stays at 32, on its own VWAP: it does not trade itself
        s.close(T, slice(99, M), 63.0)
        _assert_holds(rule, s.panel(), held)


# =====================================================================================
# L05  opening_range_breakout
# =====================================================================================
def test_l05_holds_from_the_end_of_an_up_opening_range_until_a_close_below_its_low():
    s = _Sheet(16, symbols=("QQQ",))                        # quiet at 100: o[0] = 100 and the range's low is 100
    s.close(0, 4, 101.0)                                    # day 0: P[4] = 101 > o[0]: buy at 5. Later closes are AT the low (100),
    #                                                                not below it: held to the close
    s.bar(1, 2, l=99.5)                                     # day 1: the range's low is 99.5
    s.close(1, 4, 101.0)
    s.close(1, 100, 99.6)                                   #        a close above the low: nothing
    s.close(1, 150, 99.5)                                   #        a close AT the low: nothing
    s.close(1, 200, 99.4)                                   #        a close below it: sell at 201
    s.close(1, slice(250, M), 105.0)                        #        a recovery: no second entry
    s.close(2, slice(5, M), 110.0)                          # day 2: P[4] = 100 = o[0], not above: no trade, whatever comes later
    s.close(3, 4, 99.0)                                     # day 3: the range closed down: no trade
    s.close(4, 4, 101.0)                                    # day 4: an up range on a short session: no trade
    s.short(4)
    s.no_bar(5, 0)                                          # day 5: no bar at minute 0 (o[0] unknown): no trade
    s.close(5, 4, 101.0)
    s.no_bar(6, [2, 3])                                     # day 6: only 3 of the first 5 minutes have a bar: no trade
    s.close(6, 4, 101.0)
    s.no_bar(7, 3)                                          # day 7: 4 of 5: enough
    s.close(7, 4, 101.0)
    s.close(8, 3, 101.0)                                    # day 8: no bar at minute 4, so P[4] is minute 3's close, 101: trade
    s.no_bar(8, 4)
    s.close(9, 4, 101.0)                                    # day 9: a bar that dips to 90 and closes at 100 does not stop it
    s.bar(9, 60, l=90.0)
    s.close(10, 4, 101.0)                                   # day 10: bar 5 closes below the low: sell at 6, the first stop minute
    s.close(10, 5, 99.0)
    s.close(11, 4, 101.0)                                   # day 11: bar 388 closes below: sell at 389
    s.close(11, 388, 99.0)
    s.close(12, 4, 101.0)                                   # day 12: only the last bar closes below: there is no later minute
    s.close(12, 389, 99.0)
    s.close(13, 4, 101.0)                                   # day 13: bar 49 closes below, then no bars for ten minutes: sell at 50
    s.close(13, 49, 99.0)
    s.no_bar(13, slice(50, 60))
    s.close(14, 4, 101.0)                                   # day 14: a low of 90 in bar 5 is outside the range: the stop level
    s.bar(14, 5, l=90.0)                                    #         stays 100, and a close at 99.9 in bar 100 is below it
    s.close(14, 100, 99.9)
    s.bar(15, 0, o=99.0, l=99.0)                            # day 15: the range opens at 99 (its first bar closes at 100):
    #                                                                 P[4] = 100 > o[0] = 99: trade, and the low is 99
    s.close(15, 300, 99.0)                                  #         a close AT 99: nothing
    full = [(5, 389)]
    _assert_holds(rules_a.OpeningRangeBreakout(), s.panel(),
                  {0: full, 1: [(5, 200)], 7: full, 8: full, 9: full, 10: [(5, 5)], 11: [(5, 388)], 12: full,
                   13: [(5, 49)], 14: [(5, 100)], 15: full})


def test_l05_neighbours_fifteen_minute_range_and_another_fund():
    s = _Sheet(6, symbols=("QQQ", "SPY"))
    s.close(0, 14, 101.0)                                   # day 0: P[14] = 101 > o[0]: buy at 15
    s.bar(0, 9, l=99.0)                                     #        the low of the 15 minutes is 99
    s.close(0, 30, 98.9)                                    #        a close below it: sell at 31
    s.close(1, 4, 101.0)                                    # day 1: up after 5 minutes, flat after 15: no trade with R = 15
    s.no_bar(2, [6, 11])                                    # day 2: 13 of 15 bars: no trade
    s.close(2, 14, 101.0)
    s.no_bar(3, 6)                                          # day 3: 14 of 15: enough
    s.close(3, 14, 101.0)
    s.close(4, 14, 101.0)                                   # day 4: bar 15 closes below the low: sell at 16, the first stop minute
    s.close(4, 15, 98.0)
    s.close(5, 4, 101.0, sym="SPY")                         # day 5: SPY's five minutes are up; QQQ's are flat
    _assert_holds(rules_a.OpeningRangeBreakout(range_minutes=15), s.panel(),
                  {0: [(15, 30)], 3: [(15, 389)], 4: [(15, 15)]})
    _assert_holds(rules_a.OpeningRangeBreakout(), s.panel(), {1: [(5, 389)]})
    _assert_holds(rules_a.OpeningRangeBreakout(symbol="SPY"), s.panel(), {5: [(5, 389)]})


def test_l05_range_that_ends_with_the_session():
    s = _Sheet(2, symbols=("QQQ",))
    s.close(0, 388, 101.0)                                  # R = 389: the range is minutes 0 to 388 and the entry is minute 389,
    s.close(1, 388, 99.0)                                   # the last one. There is no later minute for a stop.
    _assert_holds(rules_a.OpeningRangeBreakout(range_minutes=389), s.panel(), {0: [(389, 389)]})
    _assert_holds(rules_a.OpeningRangeBreakout(range_minutes=388), s.panel(), {})          # P[387] = 100 = o[0]


def test_l05_a_bar_without_a_low_gives_no_stop_level_and_no_trade():
    s = _Sheet(1, symbols=("QQQ",))
    s.close(0, 4, 101.0)
    s.bar(0, slice(0, 5), l=NAN)                            # a broken panel: bars with an open and no low. Fail closed.
    _assert_holds(rules_a.OpeningRangeBreakout(), s.panel(), {})


# =====================================================================================
# L06  in_play_fund_breakout
# =====================================================================================
PANEL_FUNDS = ["XLY", "XLV", "XLU", "XLP", "XLK", "ZZZ", "XLI", "XLF", "XLE", "XLB", "EEM", "EFA", "DIA", "IWM", "QQQ", "SPY"]


def _funds_sheet(history: int = 14, tests: int = 1, symbols=PANEL_FUNDS) -> tuple[_Sheet, int]:
    """`history` earlier sessions and `tests` test days (the first test day's index is returned).

    Every fund is quiet at 100 on 1,000 shares a minute: its opening volume (five minutes) is
    5,000 every day, its relative volume is 1.0, and no opening range closes up, so nothing
    trades until a test says so. The panel lists the funds in the reverse of the draft's order
    and carries ZZZ, a fund outside the universe.
    """
    return _Sheet(history + tests, symbols), history


def _busy(s: _Sheet, d: int, sym: str, rv: float, up: bool = True) -> None:
    """Give the fund `rv` times its usual opening volume on day d, and an up opening range if asked."""
    s.bar(d, slice(0, 5), sym=sym, v=1000.0 * rv)
    if up:
        s.close(d, 4, 101.0, sym=sym)


def test_l06_takes_the_fund_with_the_highest_relative_volume_and_trades_it_alone():
    rule = rules_a.InPlayFundBreakout()
    s, T = _funds_sheet()
    _busy(s, T, "QQQ", 2.0)                                 # RV: QQQ 2.0, XLF 1.5, SPY and the rest 1.0; all three are up
    _busy(s, T, "XLF", 1.5)
    _busy(s, T, "SPY", 1.0)
    _busy(s, T, "ZZZ", 9.0)                                 # ZZZ is not in the universe
    _assert_holds(rule, s.panel(), {(T, "QQQ"): [(5, 389)]})
    s, T = _funds_sheet()
    _busy(s, T, "QQQ", 2.0, up=False)                       # the selected fund's range did not close up: no trade today,
    _busy(s, T, "XLF", 1.5)                                 # and the runner-up is not tried
    _assert_holds(rule, s.panel(), {})
    s, T = _funds_sheet()
    _busy(s, T, "QQQ", 2.0)                                 # the stop is the selected fund's own: its range's low is 99.5,
    s.bar(T, 2, sym="QQQ", l=99.5)
    s.close(T, 200, 99.4, sym="QQQ")                        # bar 200 closes below it: sell at 201
    s.close(T, slice(250, M), 105.0, sym="QQQ")             # no second entry
    s.close(T, slice(100, M), 50.0, sym="XLF")              # what another fund does is not looked at
    _assert_holds(rule, s.panel(), {(T, "QQQ"): [(5, 200)]})


def test_l06_threshold_and_ties():
    s, T = _funds_sheet()
    for sym in EQUITY15:
        _busy(s, T, sym, 0.9)                               # every fund at 0.9 of its usual volume, all up: the best RV is below 1.0
    _assert_holds(rules_a.InPlayFundBreakout(), s.panel(), {})
    s, T = _funds_sheet()
    for sym in EQUITY15:
        _busy(s, T, sym, 1.0)                               # all exactly 1.0: at least rv_min, and the tie goes to SPY, the first
    _assert_holds(rules_a.InPlayFundBreakout(), s.panel(), {(T, "SPY"): [(5, 389)]})      # in the draft's list (last on the panel)
    s, T = _funds_sheet()
    _busy(s, T, "XLF", 2.0)                                 # XLF and QQQ tie at 2.0: QQQ comes first in the draft's list
    _busy(s, T, "QQQ", 2.0)
    _assert_holds(rules_a.InPlayFundBreakout(), s.panel(), {(T, "QQQ"): [(5, 389)]})
    _assert_holds(rules_a.InPlayFundBreakout(rv_min=2.0), s.panel(), {(T, "QQQ"): [(5, 389)]})    # neighbour: 2.0 is enough
    s, T = _funds_sheet()
    _busy(s, T, "QQQ", 1.9)                                 # 1.9: enough for the baseline, not for the neighbour
    _assert_holds(rules_a.InPlayFundBreakout(), s.panel(), {(T, "QQQ"): [(5, 389)]})
    _assert_holds(rules_a.InPlayFundBreakout(rv_min=2.0), s.panel(), {})


def test_l06_funds_that_cannot_be_selected():
    rule = rules_a.InPlayFundBreakout()
    s, T = _funds_sheet()
    _busy(s, T, "QQQ", 2.0)
    _busy(s, T, "IWM", 3.0)                                 # IWM has the highest RV but no bar at minute 0 (its four other
    s.bar(T, slice(1, 5), sym="IWM", v=3750.0)              # minutes carry the 15,000 shares): it cannot be selected
    s.no_bar(T, 0, sym="IWM")
    _busy(s, T, "EEM", 3.0)                                 # EEM too, but only 3 of its first 5 minutes have a bar
    s.bar(T, [0, 1, 4], sym="EEM", v=5000.0)
    s.no_bar(T, [2, 3], sym="EEM")
    _assert_holds(rule, s.panel(), {(T, "QQQ"): [(5, 389)]})
    s, T = _funds_sheet()
    _busy(s, T, "QQQ", 2.0)
    _busy(s, T, "EEM", 3.0)                                 # with 4 of 5 bars (15,000 shares in them) EEM can be selected
    s.bar(T, [0, 1, 2, 4], sym="EEM", v=3750.0)
    s.no_bar(T, 3, sym="EEM")
    _assert_holds(rule, s.panel(), {(T, "EEM"): [(5, 389)]})
    # DIA had no opening volume in 5 of the 14 earlier sessions: only 9 with OV > 0, so it has no RV
    s, T = _funds_sheet()
    _busy(s, T, "QQQ", 2.0)
    _busy(s, T, "DIA", 50.0)
    s.no_bar(slice(0, 5), slice(0, 5), sym="DIA")
    _assert_holds(rule, s.panel(), {(T, "QQQ"): [(5, 389)]})


def test_l06_the_average_counts_sessions_without_opening_volume_as_zero():
    # DIA: 7,000 shares in the opening range on 10 earlier sessions and none on 4. Over all 14 the average is
    # 70,000 / 14 = 5,000, so 10,000 shares today is an RV of exactly 2.0 and beats QQQ's 1.9.
    # (Averaged over the 10 active sessions only it would be 10,000 / 7,000 = 1.43, and QQQ would be taken.)
    s, T = _funds_sheet()
    s.bar(slice(0, T), slice(0, 5), sym="DIA", v=1400.0)
    s.no_bar(slice(0, 4), slice(0, 5), sym="DIA")
    _busy(s, T, "DIA", 2.0)
    _busy(s, T, "QQQ", 1.9)
    _assert_holds(rules_a.InPlayFundBreakout(), s.panel(), {(T, "DIA"): [(5, 389)]})


def test_l06_volumes_are_compared_on_one_share_basis():
    rule = rules_a.InPlayFundBreakout()
    # XLF splits 2-for-1 on the test day (split_factor 1 before, 2 from then on). Its 15,000 raw shares today are
    # 1.5 times its usual 5,000 old shares = 10,000 new shares, not 3 times: QQQ, at 2.0, is the busiest fund.
    s, T = _funds_sheet()
    s.split_factor[T, s.symbols.index("XLF")] = 2.0
    _busy(s, T, "XLF", 3.0)
    _busy(s, T, "QQQ", 2.0)
    _assert_holds(rule, s.panel(), {(T, "QQQ"): [(5, 389)]})
    # A 1-for-2 reverse split on the test day (factor 0.5): 5,000 old shares are 2,500 new ones, so the usual
    # 5,000 raw shares today are an RV of 2.0. QQQ, at 1.9, is second.
    s, T = _funds_sheet()
    s.split_factor[T, s.symbols.index("XLF")] = 0.5
    _busy(s, T, "XLF", 1.0)
    _busy(s, T, "QQQ", 1.9)
    _assert_holds(rule, s.panel(), {(T, "XLF"): [(5, 389)]})
    # A 2-for-1 split in the middle of the window: 5,000 raw shares a morning before it, 10,000 after it, and
    # 10,000 today. On today's basis every morning is 10,000: RV = 1.0 (raw shares would say 10,000 / 7,500 = 1.33).
    # QQQ, at 1.2, is the busiest fund.
    s, T = _funds_sheet()
    i = s.symbols.index("XLF")
    s.split_factor[7:, i] = 2.0
    s.bar(slice(7, T + 1), slice(0, 5), sym="XLF", v=2000.0)
    s.close(T, 4, 101.0, sym="XLF")
    _busy(s, T, "QQQ", 1.2)
    _assert_holds(rule, s.panel(), {(T, "QQQ"): [(5, 389)]})


def test_l06_no_trade_on_a_short_session_or_in_the_warm_up_and_short_sessions_are_skipped():
    rule = rules_a.InPlayFundBreakout()
    s, T = _funds_sheet()
    _busy(s, T, "QQQ", 2.0)
    s.short(T)                                              # the test day closes at 13:00
    _assert_holds(rule, s.panel(), {})
    s, T = _funds_sheet(history=9)                          # 9 earlier sessions with opening volume: no RV
    _busy(s, T, "QQQ", 2.0)
    _assert_holds(rule, s.panel(), {})
    s, T = _funds_sheet(history=10)                         # 10: enough
    _busy(s, T, "QQQ", 2.0)
    _assert_holds(rule, s.panel(), {(T, "QQQ"): [(5, 389)]})
    # an earlier short session with 100 times QQQ's usual opening volume is skipped. Counted, it would put QQQ's
    # average at (13 x 5,000 + 500,000) / 14 and its RV at 0.25, and XLF (1.5) would be taken instead.
    s, T = _funds_sheet(history=15)
    s.short(7)
    s.bar(7, slice(0, 5), sym="QQQ", v=100_000.0)
    _busy(s, T, "QQQ", 2.0)
    _busy(s, T, "XLF", 1.5)
    _assert_holds(rule, s.panel(), {(T, "QQQ"): [(5, 389)]})
    # only the previous 14 full sessions count: the same busy morning 15 sessions back is not looked at (QQQ is
    # taken), and 14 sessions back it is (QQQ's RV is 0.25, and XLF is taken)
    for busy, taken in ((0, "QQQ"), (1, "XLF")):
        s, T = _funds_sheet(history=15)
        s.bar(busy, slice(0, 5), sym="QQQ", v=100_000.0)
        _busy(s, T, "QQQ", 2.0)
        _busy(s, T, "XLF", 1.5)
        _assert_holds(rule, s.panel(), {(T, taken): [(5, 389)]})


def test_l06_neighbours_wider_universe_and_range():
    symbols = ALL21[::-1]
    s, T = _funds_sheet(symbols=symbols)
    _busy(s, T, "GLD", 3.0)                                 # gold is the busiest fund, QQQ the busiest equity fund
    _busy(s, T, "QQQ", 2.0)
    p = s.panel()
    _assert_holds(rules_a.InPlayFundBreakout(), p, {(T, "QQQ"): [(5, 389)]})
    _assert_holds(rules_a.InPlayFundBreakout(universe="all21"), p, {(T, "GLD"): [(5, 389)]})
    assert rules_a.InPlayFundBreakout().weights(p).shape == (15, M, 15)
    assert rules_a.InPlayFundBreakout(universe="all21").weights(p).shape == (15, M, 21)
    # a 15-minute range: volume, selection and the breakout all use minutes 0 to 14
    s, T = _funds_sheet()
    s.bar(T, slice(5, 15), sym="XLE", v=3000.0)             # XLE: 5,000 + 30,000 shares in 15 minutes against 15,000: RV 2.33
    s.close(T, 14, 101.0, sym="XLE")
    _busy(s, T, "QQQ", 2.0)                                 # QQQ: 10,000 + 10,000 against 15,000: RV 1.33, and it is flat by minute 14
    _assert_holds(rules_a.InPlayFundBreakout(range_minutes=15), s.panel(), {(T, "XLE"): [(15, 389)]})
    _assert_holds(rules_a.InPlayFundBreakout(), s.panel(), {(T, "QQQ"): [(5, 389)]})


def test_l06_twin_keeps_the_days_and_the_breakout_and_draws_the_fund():
    rule = rules_a.InPlayFundBreakout()
    s, T = _funds_sheet(tests=3)
    # day T: the rule owns QQQ. Three funds could be selected and closed up: SPY, QQQ and XLF.
    _busy(s, T, "QQQ", 2.0)
    _busy(s, T, "XLF", 1.5)
    s.bar(T, 2, sym="XLF", l=99.5)                          # XLF would be stopped at 201; the others never
    s.close(T, 200, 99.4, sym="XLF")
    _busy(s, T, "SPY", 1.0)
    _busy(s, T, "DIA", 1.2, up=False)                       # can be selected, did not close up: never drawn
    _busy(s, T, "IWM", 1.2)                                 # closed up, cannot be selected (no bar at minute 0): never drawn
    s.no_bar(T, 0, sym="IWM")
    # day T+1: the busiest fund did not close up: the rule does not trade, so the twin does not either
    _busy(s, T + 1, "QQQ", 3.0, up=False)
    _busy(s, T + 1, "XLF", 1.5)
    # day T+2: only the rule's own fund closed up: the twin must take it
    _busy(s, T + 2, "EFA", 3.0)
    p = s.panel()
    _assert_holds(rule, p, {(T, "QQQ"): [(5, 389)], (T + 2, "EFA"): [(5, 389)]})
    own = _own(rule, p)
    holdings = {"SPY": [(5, 389)], "QQQ": [(5, 389)], "XLF": [(5, 200)]}
    drawn = {name: 0 for name in holdings}
    rng = np.random.default_rng(7)
    for _ in range(300):
        W = rule.null_weights(p.for_rules(), rng)
        assert W.shape == (len(p.days), M, 15) and set(np.unique(W).tolist()) == {0.0, 1.0}
        runs = _runs(W, own)
        assert set(d for d, _ in runs) == {T, T + 2} and len(runs) == 2          # the rule's days, one fund a day
        assert runs[(T + 2, "EFA")] == [(5, 389)]
        (name,) = [sym for d, sym in runs if d == T]
        assert runs[(T, name)] == holdings[name]            # the same entry, stop and close exit, on the drawn fund
        drawn[name] += 1
    assert all(70 <= n <= 130 for n in drawn.values()), drawn       # each of the three about a third of the time
    # the same generator state gives the same twin
    a = rule.null_weights(p, np.random.default_rng(3))
    np.testing.assert_array_equal(a, rule.null_weights(p, np.random.default_rng(3)))
    # the twin test accepts it as a custom twin (synthetic data: this proves the plumbing only)
    cols = [p.symbols.index(sym) for sym in own]
    exact = MinutePanel(p.days, own, *(getattr(p, name)[:, :, cols] for name in ("o", "h", "l", "c", "v")), p.n_minutes,
                        vw=p.vw[:, :, cols], overnight=p.overnight[:, cols], split_factor=p.split_factor[:, cols])
    out = twins.twin_test(rule.weights(exact), exact, None, "custom", n=25, null_weights=rule.null_weights)
    assert out["kind"] == "custom" and out["applicable"] is True and out["n_twins"] == 25
    # a rule that never trades has a twin that never trades, and it draws nothing
    quiet, _ = _funds_sheet()
    rng = np.random.default_rng(1)
    state = rng.bit_generator.state
    assert not rule.null_weights(quiet.panel(), rng).any() and rng.bit_generator.state == state


# =====================================================================================
# L07  gap_down_fade  and  L08  gap_up_follow
# =====================================================================================
def _gap_sheet(history: int = 60, usual: float = 1 / 32, price: float = 63.0, unknown=(), short=(), symbols=("SPY",)):
    """`history` earlier sessions and one test day (returned as its index).

    The earlier overnight returns alternate 0 and `usual` (+1/32 for the gap-down rule, -1/32
    for the gap-up rule). Over an even number of them the mean is usual / 2 and the standard
    deviation, dividing by n, is exactly 1/64. None of them is a large gap in the direction the
    rule trades, so no history session trades. The test day is quiet at `price`.
    """
    s = _Sheet(history + 1, symbols, price=price)
    s.overnight[:history, :] = np.where(np.arange(history) % 2 == 0, 0.0, usual)[:, None]
    for d in unknown:
        s.overnight[d, :] = NAN
    for d in short:
        s.short(d)
    return s, history


def test_l07_buys_at_nine_thirty_one_after_a_large_down_gap_and_sells_when_the_gap_is_filled():
    rule, down = rules_a.GapDownFade(), -1 / 64             # one standard deviation of the last 60 gaps, to the digit
    s, T = _gap_sheet()
    s.overnight[T, 0] = down                                # g = -sigmaN exactly ("at least one standard deviation"): buy at 1.
    _assert_holds(rule, s.panel(), {T: [(1, 389)]})         # C0 = 63 / (63/64) = 64 and the price stays at 63: held to the close
    s, T = _gap_sheet()
    s.overnight[T, 0] = -1 / 128                            # half a standard deviation: no trade
    _assert_holds(rule, s.panel(), {})
    s, T = _gap_sheet()
    s.overnight[T, 0] = down
    s.close(T, 99, 63.99)                                   # just short of yesterday's close: nothing
    s.close(T, 100, 64.0)                                   # P[100] = 64 = C0, the gap is filled: sell at 101
    s.close(T, slice(200, M), 60.0)                         # a later fall: no second entry
    _assert_holds(rule, s.panel(), {T: [(1, 100)]})
    _assert_holds(rules_a.GapDownFade(exit_on_fill=False), s.panel(), {T: [(1, 389)]})    # neighbour: held to the close anyway
    s, T = _gap_sheet()
    s.overnight[T, 0] = down
    s.close(T, 0, 65.0)                                     # the first bar itself closes above C0 and bar 1 is back at 63:
    _assert_holds(rule, s.panel(), {T: [(1, 389)]})         # the exit starts with P[1] (m >= 2), so nothing is sold
    s, T = _gap_sheet()
    s.overnight[T, 0] = down
    s.close(T, 1, 64.0)                                     # bar 1 fills the gap: sell at 2, the first exit minute
    _assert_holds(rule, s.panel(), {T: [(1, 1)]})
    s, T = _gap_sheet()
    s.overnight[T, 0] = down
    s.close(T, 0, 65.0)                                     # bar 0 closes above C0 and minute 1 has no bar: P[1] is still 65: sell at 2
    s.no_bar(T, 1)
    _assert_holds(rule, s.panel(), {T: [(1, 1)]})


def test_l07_no_trade_without_the_open_the_gap_its_yardstick_or_a_full_session():
    rule, down = rules_a.GapDownFade(), -1 / 64

    def gap_day(**kw) -> tuple[_Sheet, int]:
        s, T = _gap_sheet(**kw)
        s.overnight[T, 0] = down
        return s, T

    s, T = gap_day()
    s.no_bar(T, 0)                                          # the first bar is at minute 1: no trade
    _assert_holds(rule, s.panel(), {})
    s, T = gap_day()
    s.overnight[T, 0] = NAN                                 # the gap is unknown
    _assert_holds(rule, s.panel(), {})
    s, T = gap_day()
    s.short(T)                                              # the test day closes at 13:00
    _assert_holds(rule, s.panel(), {})
    s, T = gap_day(history=49)                              # 49 earlier gaps: sigmaN undefined
    _assert_holds(rule, s.panel(), {})
    s, T = gap_day(history=50)                              # 50 (25 of each value: still exactly 1/64): trade
    _assert_holds(rule, s.panel(), {T: [(1, 389)]})
    s, T = gap_day(unknown=(0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10))     # 11 of the 60 unknown: 49 known, no trade
    _assert_holds(rule, s.panel(), {})
    s, T = gap_day(unknown=(0, 1, 2, 3, 4, 5, 6, 7, 8, 9))         # 10 unknown (5 of each value): 50 known, sigmaN = 1/64
    _assert_holds(rule, s.panel(), {T: [(1, 389)]})
    # earlier short sessions are ordinary nights: their gaps count. With 50 earlier sessions of which three are
    # short, skipping them would leave 47 known gaps and no trade.
    s, T = gap_day(history=50, short=(10, 20, 30))
    _assert_holds(rule, s.panel(), {T: [(1, 389)]})
    # only the previous 60 sessions count. A crash 61 sessions ago (-50%) is outside the window: sigmaN is 1/64.
    # Inside it, sigmaN would be about 0.066 and a gap of -1/64 would be nothing special.
    s, T = _gap_sheet(history=61)
    s.overnight[:61, 0] = np.r_[-0.5, np.where(np.arange(60) % 2 == 0, 0.0, 1 / 32)]
    s.overnight[T, 0] = down
    _assert_holds(rule, s.panel(), {T: [(1, 389)]})


def test_l07_neighbour_wants_two_standard_deviations():
    rule = rules_a.GapDownFade(gap_mult=2.0)
    s, T = _gap_sheet()
    s.overnight[T, 0] = -1 / 64                             # one standard deviation: not enough
    _assert_holds(rule, s.panel(), {})
    s, T = _gap_sheet(price=62.0)
    s.overnight[T, 0] = -1 / 32                             # two: buy at 1. C0 = 62 / (31/32) = 64
    s.close(T, 50, 64.0)                                    # filled in bar 50: sell at 51
    _assert_holds(rule, s.panel(), {T: [(1, 50)]})
    _assert_holds(rules_a.GapDownFade(), s.panel(), {T: [(1, 50)]})


def test_l08_buys_at_nine_thirty_one_after_a_large_up_gap_and_sells_when_it_is_given_back():
    rule, up = rules_a.GapUpFollow(), 1 / 64

    def gap_day(**kw) -> tuple[_Sheet, int]:
        s, T = _gap_sheet(usual=-1 / 32, price=65.0, **kw)
        s.overnight[T, 0] = up                              # C0 = 65 / (65/64) = 64
        return s, T

    s, T = gap_day()                                        # g = +sigmaN exactly: buy at 1; 65 stays above 64: held to the close
    _assert_holds(rule, s.panel(), {T: [(1, 389)]})
    s, T = gap_day()
    s.overnight[T, 0] = 1 / 128                             # half a standard deviation: no trade
    _assert_holds(rule, s.panel(), {})
    s, T = gap_day()
    s.close(T, 99, 64.01)                                   # a cent above yesterday's close: nothing
    s.close(T, 100, 64.0)                                   # P[100] = 64 = C0, the whole gap given back: sell at 101
    s.close(T, slice(200, M), 70.0)                         # a later rally: no second entry
    _assert_holds(rule, s.panel(), {T: [(1, 100)]})
    s, T = gap_day()
    s.close(T, 0, 63.0)                                     # the first bar closes below C0, bar 1 is back at 65: the stop starts
    _assert_holds(rule, s.panel(), {T: [(1, 389)]})         # with P[1] (m >= 2): nothing is sold
    s, T = gap_day()
    s.close(T, 1, 63.0)                                     # bar 1 closes below: sell at 2
    _assert_holds(rule, s.panel(), {T: [(1, 1)]})
    s, T = gap_day()
    s.no_bar(T, 0)                                          # the first bar is at minute 1
    _assert_holds(rule, s.panel(), {})
    s, T = gap_day()
    s.overnight[T, 0] = NAN
    _assert_holds(rule, s.panel(), {})
    s, T = gap_day()
    s.short(T)
    _assert_holds(rule, s.panel(), {})
    s, T = gap_day(history=49)                              # the warm-up: 49 earlier gaps
    _assert_holds(rule, s.panel(), {})
    s, T = gap_day(history=50)
    _assert_holds(rule, s.panel(), {T: [(1, 389)]})
    s, T = gap_day(history=50, short=(10, 20, 30))          # earlier short sessions count
    _assert_holds(rule, s.panel(), {T: [(1, 389)]})
    s, T = gap_day(unknown=tuple(range(11)))                # 49 known
    _assert_holds(rule, s.panel(), {})


def test_l08_neighbours_two_standard_deviations_and_another_fund():
    s, T = _gap_sheet(usual=-1 / 32, price=66.0)
    s.overnight[T, 0] = 1 / 32                              # two standard deviations: C0 = 66 / (33/32) = 64
    s.close(T, 50, 64.0)
    _assert_holds(rules_a.GapUpFollow(gap_mult=2.0), s.panel(), {T: [(1, 50)]})
    s, T = _gap_sheet(usual=-1 / 32, price=65.0)
    s.overnight[T, 0] = 1 / 64                              # one: not enough for the neighbour
    _assert_holds(rules_a.GapUpFollow(gap_mult=2.0), s.panel(), {})
    # another fund: QQQ gaps up, SPY does not
    s, T = _gap_sheet(usual=-1 / 32, price=65.0, symbols=("SPY", "QQQ"))
    s.overnight[T, 1] = 1 / 64
    _assert_holds(rules_a.GapUpFollow(symbol="QQQ"), s.panel(), {T: [(1, 389)]})
    _assert_holds(rules_a.GapUpFollow(), s.panel(), {})


def test_l07_and_l08_lookback_is_honoured():
    # The five oldest of the 60 earlier nights were moves of 50%. Looking back 60 sessions, sigmaN is about 0.14 and a
    # gap of 1/32 is nothing. Looking back 55 they are not seen: sigmaN is about 1/64 and the gap is two of those.
    for cls, usual, wild, gap, price in ((rules_a.GapDownFade, 1 / 32, -0.5, -1 / 32, 63.0),
                                         (rules_a.GapUpFollow, -1 / 32, 0.5, 1 / 32, 65.0)):
        s, T = _gap_sheet(usual=usual, price=price)
        s.overnight[:5, 0] = wild
        s.overnight[T, 0] = gap
        _assert_holds(cls(), s.panel(), {})
        _assert_holds(cls(lookback_sessions=55), s.panel(), {T: [(1, 389)]})


def test_l07_and_l08_are_mirror_conditions_on_different_days():
    """On one panel the two rules never hold the same day: a day cannot gap up and down."""
    p = _messy(["SPY"], 120, seed=12)
    down, up = rules_a.GapDownFade().weights(p), rules_a.GapUpFollow().weights(p)
    assert down.any() and up.any()
    assert not (down.any(axis=(1, 2)) & up.any(axis=(1, 2))).any()
    assert (down[:, 1].sum() + up[:, 1].sum()) == (down.any(axis=(1, 2)).sum() + up.any(axis=(1, 2)).sum())    # every trade starts at 09:31


# =====================================================================================
# The classes against the drafts written as plain loops, on messy random panels
# =====================================================================================
ONE_FUND_CASES = [
    (rules_a.FirstHalfHourMomentum, _slow_l01, {}, 30),
    (rules_a.FirstHalfHourMomentum, _slow_l01, {"combine_twelfth": True}, 30),
    (rules_a.FirstHalfHourMomentum, _slow_l01, {"symbol": "IWM"}, 30),
    (rules_a.NoiseBoundaryMomentum, _slow_l02, {}, 45),
    (rules_a.NoiseBoundaryMomentum, _slow_l02, {"exit_rule": "band"}, 45),
    (rules_a.NoiseBoundaryMomentum, _slow_l02, {"symbol": "QQQ"}, 45),
    (rules_a.VwapTrend, _slow_l03, {}, 30),
    (rules_a.VwapTrend, _slow_l03, {"buffer_bp": 5.0}, 30),
    (rules_a.VwapTrend, _slow_l03, {"symbol": "SPY"}, 30),
    (rules_a.VwapReversion, _slow_l04, {}, 50),
    (rules_a.VwapReversion, _slow_l04, {"depth_mult": 2.0}, 50),
    (rules_a.VwapReversion, _slow_l04, {"symbol": "QQQ"}, 50),
    (rules_a.OpeningRangeBreakout, _slow_l05, {}, 30),
    (rules_a.OpeningRangeBreakout, _slow_l05, {"symbol": "SPY"}, 30),
    (rules_a.OpeningRangeBreakout, _slow_l05, {"range_minutes": 15}, 30),
    (rules_a.GapDownFade, lambda p, **kw: _slow_gap(p, down=True, **kw), {}, 110),
    (rules_a.GapDownFade, lambda p, **kw: _slow_gap(p, down=True, **kw), {"gap_mult": 2.0}, 110),
    (rules_a.GapDownFade, lambda p, **kw: _slow_gap(p, down=True, **kw), {"exit_on_fill": False}, 110),
    (rules_a.GapUpFollow, lambda p, **kw: _slow_gap(p, down=False, **kw), {}, 110),
    (rules_a.GapUpFollow, lambda p, **kw: _slow_gap(p, down=False, **kw), {"gap_mult": 2.0}, 110),
    (rules_a.GapUpFollow, lambda p, **kw: _slow_gap(p, down=False, **kw), {"symbol": "QQQ"}, 110),
    # settings no draft declares: every parameter is honoured, not only the ones the neighbours move
    (rules_a.FirstHalfHourMomentum, _slow_l01, {"signal_end_minute": 59, "hold_minutes": 15}, 30),
    (rules_a.NoiseBoundaryMomentum, _slow_l02, {"lookback_sessions": 20, "band_mult": 0.5}, 45),
    (rules_a.VwapReversion, _slow_l04, {"lookback_sessions": 25, "depth_mult": 0.5, "first_entry_minute": 60,
                                        "last_entry_minute": 300}, 50),
    (rules_a.OpeningRangeBreakout, _slow_l05, {"range_minutes": 30}, 30),
    (rules_a.GapDownFade, lambda p, **kw: _slow_gap(p, down=True, **kw), {"lookback_sessions": 55, "gap_mult": 0.5}, 110),
    (rules_a.GapUpFollow, lambda p, **kw: _slow_gap(p, down=False, **kw), {"lookback_sessions": 75, "gap_mult": 0.5}, 110),
]


@pytest.mark.parametrize("cls, slow, params, n_days", ONE_FUND_CASES,
                         ids=[f"{cls.name}{params or ''}" for cls, _, params, _ in ONE_FUND_CASES])
def test_one_fund_rules_match_the_draft_written_as_plain_loops(cls, slow, params, n_days):
    rule = cls(**params)
    trades = 0
    for seed in (21, 22, 23):
        p = _messy(["IWM", "SPY", "QQQ"], n_days, seed=seed)
        if seed == 22:                                      # one bar in ten carries no vw: the typical price stands in
            holes = np.random.default_rng(seed).random(p.vw.shape) < 0.1
            p.vw[holes] = NAN
        if seed == 23:                                      # wider gaps: fewer of them are filled or given back
            p.overnight[:] = p.overnight * 3.0
        W = rule.weights(p.for_rules())
        want = slow(p, **rule.params)
        assert _runs(W, rule.symbols) == _runs(want, rule.symbols)
        np.testing.assert_array_equal(W, want)
        trades += int(((W[:, 1:] > 0) & (W[:, :-1] == 0)).sum())
    assert trades >= 3, "too few trades for the comparison to mean anything"


def _fund_panel(names, n_days: int, seed: int) -> MinutePanel:
    """A messy panel for L06: the funds in a shuffled order with an outsider among them, some
    mornings with several times the usual volume, and one fund that splits 2-for-1 on the way."""
    rng = np.random.default_rng(seed)
    symbols = [names[k] for k in rng.permutation(len(names))]
    symbols.insert(3, "ZZZ")
    p = _messy(symbols, n_days, seed=seed)
    for _ in range(3 * n_days):                             # busy mornings
        d, i = int(rng.integers(0, n_days)), int(rng.integers(0, len(symbols)))
        p.v[d, :15, i] *= float(rng.uniform(1.5, 5.0))
    i = symbols.index("XLK")
    p.split_factor[n_days // 2:, i] = 2.0                   # twice the shares from here on, for the same activity
    p.v[n_days // 2:, :, i] *= 2.0
    return p


L06_SETTINGS = [{}, {"rv_min": 2.0}, {"universe": "all21"}, {"range_minutes": 15}, {"rv_lookback_sessions": 11, "rv_min": 1.5}]


@pytest.mark.parametrize("params", L06_SETTINGS, ids=lambda params: str(params or "baseline"))
def test_l06_matches_the_draft_written_as_plain_loops_and_so_does_its_twin(params):
    rule = rules_a.InPlayFundBreakout(**params)
    trades = 0
    for seed in (31, 32):
        p = _fund_panel(ALL21, 36, seed)
        own = _own(rule, p)
        W = rule.weights(p.for_rules())
        want, may = _slow_l06(p, **rule.params)
        assert _runs(W, own) == _runs(want, own)
        np.testing.assert_array_equal(W, want)
        trades += len(may)
        # the twin: the rule's days; one fund from those that could be selected and closed up; that fund's own holding
        rng = np.random.default_rng(seed)
        seen = {d: set() for d in may}
        for _ in range(120):
            twin = _runs(rule.null_weights(p.for_rules(), rng), own)
            assert sorted(d for d, _ in twin) == sorted(may)                # the rule's days, one fund a day
            for (d, name), runs in twin.items():
                held = may[d][name]                         # KeyError if the fund was not a candidate that day
                assert runs == [(held[0], held[-1])] and len(held) == held[-1] - held[0] + 1
                seen[d].add(name)
        for d in may:                                       # in 120 draws every one of up to eight candidates turns up
            assert seen[d] == set(may[d]) or len(may[d]) > 8, (d, seen[d], sorted(may[d]))
    assert trades >= 5, "too few trades for the comparison to mean anything"


@pytest.mark.parametrize("rule", [cls() for cls, _ in CLASSES.values()], ids=lambda rule: rule.name)
def test_weights_do_not_change_when_the_future_is_cut_off(rule):
    """An independent check of the information rule: the weights of the first k days are the same
    whether or not the later days exist."""
    p = _fund_panel(EQUITY15, 30, 5) if len(rule.symbols) > 1 else _messy(["IWM", "SPY", "QQQ"], 80, seed=6)
    full = rule.weights(p)
    for k in (1, 17, len(p.days) - 1):
        np.testing.assert_array_equal(rule.weights(p.truncate_days(k)), full[:k])


# =====================================================================================
# The look-ahead test: every setting passes, and a copy that reads one minute too far fails
# =====================================================================================
LEAK_CASES = [
    # the baseline and both neighbours of each draft, and the number of sessions the panel needs
    (rules_a.FirstHalfHourMomentum, {}, 30),
    (rules_a.FirstHalfHourMomentum, {"combine_twelfth": True}, 30),
    (rules_a.FirstHalfHourMomentum, {"symbol": "IWM"}, 30),
    (rules_a.NoiseBoundaryMomentum, {}, 30),
    (rules_a.NoiseBoundaryMomentum, {"exit_rule": "band"}, 30),
    (rules_a.NoiseBoundaryMomentum, {"symbol": "QQQ"}, 30),
    (rules_a.VwapTrend, {}, 12),
    (rules_a.VwapTrend, {"buffer_bp": 5.0}, 12),
    (rules_a.VwapTrend, {"symbol": "SPY"}, 12),
    (rules_a.VwapReversion, {}, 34),
    (rules_a.VwapReversion, {"depth_mult": 2.0}, 34),
    (rules_a.VwapReversion, {"symbol": "QQQ"}, 34),
    (rules_a.OpeningRangeBreakout, {}, 16),
    (rules_a.OpeningRangeBreakout, {"symbol": "SPY"}, 16),
    (rules_a.OpeningRangeBreakout, {"range_minutes": 15}, 16),
    (rules_a.GapDownFade, {}, 100),
    (rules_a.GapDownFade, {"gap_mult": 2.0}, 100),
    (rules_a.GapDownFade, {"exit_on_fill": False}, 100),
    (rules_a.GapUpFollow, {}, 100),
    (rules_a.GapUpFollow, {"gap_mult": 2.0}, 100),
    (rules_a.GapUpFollow, {"symbol": "QQQ"}, 100),
]


def _leak_panel(n_days: int, seed: int = 41) -> MinutePanel:
    """Three funds, short sessions on days 7 and 22 (where the panel is that long), 4% of minutes
    without a trade, late first trades, a day without a trade, unknown gaps."""
    return _messy(["IWM", "SPY", "QQQ"], n_days, seed=seed)


def _depth(params: dict, seed_number: int) -> dict:
    """How deep each look-ahead test goes. Every one tries every decision of every day and twelve
    random points. A draft's baseline on the first panel also gets the default whole-day sweeps
    (three days it trades on, two it sits out); a neighbour, which differs by one parameter, gets
    one of each; the second panel gets none."""
    if seed_number > 0:
        return {"deep_days": 0, "idle_days": 0}
    return {} if not params else {"deep_days": 1, "idle_days": 1}


@pytest.mark.parametrize("cls, params, n_days", LEAK_CASES, ids=[f"{cls.name}{params or ''}" for cls, params, _ in LEAK_CASES])
def test_one_fund_rules_pass_the_lookahead_test(cls, params, n_days):
    for k, seed in enumerate((41, 43)):
        p = _leak_panel(n_days, seed)
        assert (p.n_minutes == 210).any() and np.isnan(p.o[p.n_minutes == 390][:, :389]).any()
        out = _assert_no_lookahead(cls(**params), p, **_depth(params, k))
        if k == 0 and not params:
            assert out["points_tested"] >= 13 + 3 * 390     # the whole days include three on which the rule trades


@pytest.mark.parametrize("params", [{}, {"rv_min": 2.0}, {"universe": "all21"}], ids=lambda params: str(params or "baseline"))
def test_l06_passes_the_lookahead_test(params):
    for k, seed in enumerate((42, 44)):
        p = _fund_panel(ALL21, 26, seed=seed)
        assert (p.n_minutes == 210).any() and (p.split_factor != 1.0).any()
        out = _assert_no_lookahead(rules_a.InPlayFundBreakout(**params), p, **_depth(params, k))
        if k == 0 and not params:
            assert out["points_tested"] >= 13 + 3 * 390


CHEATS = [
    # (the rule, how many minutes early it is shown the bars, sessions on the panel)
    (rules_a.FirstHalfHourMomentum(), 331, 30),             # P[29] becomes P[360]: the entry at minute 360 reads minute 360's bar
    (rules_a.FirstHalfHourMomentum(combine_twelfth=True), 1, 30),      # P[359] becomes P[360]
    (rules_a.NoiseBoundaryMomentum(), 1, 30),               # the 10:00 check reads minute 30, and so on
    (rules_a.VwapTrend(), 1, 12),                           # the holding of minute m reads bar m
    (rules_a.VwapReversion(), 1, 34),
    (rules_a.OpeningRangeBreakout(), 1, 16),                # the entry at 09:35 reads minute 5; each stop reads its own minute
    (rules_a.GapDownFade(), 1, 100),                        # the entry at 09:31 needs minute 1's bar
    (rules_a.GapUpFollow(), 1, 100),
]


@pytest.mark.parametrize("rule, ahead, n_days", CHEATS, ids=[f"{rule.name}+{ahead}" for rule, ahead, _ in CHEATS])
def test_a_copy_of_each_rule_that_reads_the_current_minute_is_caught(rule, ahead, n_days):
    p = _leak_panel(n_days)
    _assert_caught(_Peek(rule, ahead), p, deep_days=1, idle_days=1)
    # and by its own decisions alone: no whole days, one random point
    _assert_caught(_Peek(rule, ahead), p, n_points=1, deep_days=0, idle_days=0)
    assert leak.check(rule, p, deep_days=0, idle_days=0)["ok"] is True      # the honest rule passes on the very same panel


def test_a_copy_of_l06_that_reads_the_current_minute_is_caught():
    p = _fund_panel(ALL21, 26, seed=42)
    cheat = _Peek(rules_a.InPlayFundBreakout(), 1)          # its volume, its selection and its range include minute 5
    _assert_caught(cheat, p, deep_days=1, idle_days=1)
    _assert_caught(cheat, p, n_points=1, deep_days=0, idle_days=0)
    assert leak.check(rules_a.InPlayFundBreakout(), p, deep_days=0, idle_days=0)["ok"] is True


# =====================================================================================
# Speed
# =====================================================================================
def test_weights_are_fast_on_a_thousand_days():
    p = random_minute_panel(n_days=1000, n_slots=M, symbols=("SPY",), seed=2, missing=0.01, early_close={50: 210, 700: 210})
    for lid in ("L01", "L02", "L03", "L04", "L05", "L07", "L08"):
        rule = CLASSES[lid][0](symbol="SPY")
        rule.weights(p)                                     # warm up
        best = min(_timed(lambda: rule.weights(p)) for _ in range(3))
        assert best < 0.5, f"{rule.name}: weights() took {best:.2f} s on 1,000 days of one fund"
    # L06 reads 15 funds: 250 days of them is the same number of bars as 3,750 days of one fund
    funds = random_minute_panel(n_days=250, n_slots=M, symbols=tuple(EQUITY15), seed=3, missing=0.01)
    rule = rules_a.InPlayFundBreakout()
    rule.weights(funds)
    best = min(_timed(lambda: rule.weights(funds)) for _ in range(3))
    assert best < 0.5, f"{rule.name}: weights() took {best:.2f} s on 250 days of 15 funds"
    twin = min(_timed(lambda: rule.null_weights(funds, np.random.default_rng(0))) for _ in range(3))
    assert twin < 0.5, f"{rule.name}: one twin took {twin:.2f} s; 500 would take too long"


def _timed(fn) -> float:
    t0 = time.perf_counter()
    fn()
    return time.perf_counter() - t0
