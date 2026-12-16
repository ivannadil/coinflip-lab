"""The stock gates: tests written from research/drafts/stock-gates/SPEC.md alone, by an independent tester. Paper
research only. Nothing here reads a real price or the lab's ledger: every ledger is a temporary file and every market
is made up.

Written 2026-12-04 from research/drafts/stock-gates/APPROVED.md, PROPOSAL.md and SPEC.md, before the stock gates
existed. The builder's branch was not read. Existing code was read only to learn the interfaces these tests call or
reuse: qlab/research/gates.py (the fund gates as they are), cards.py, promote.py, ledger.py, runner.py
(PipelineError), qlab/stocks/ (base, panel, leak, engine, rules) and the market helpers of tests/test_league4_spec.py.

Covered: SPEC section 1 (gates.stock_halves, pre_lockbox_stocks, replication_stocks, verdict_replication, the new
constants, and the fund gates left exactly as they were), section 2 (cards.NULL_KINDS), section 3 (promote's
replication rule) and, from section 5, the no-edge rule qlab.stocks.noise_rules.RandomStockWindows. Not covered: the
stock runner (section 4), the noise-test driver and H037's card (section 6).

How the gates are pinned. Each check of section 1 is a "case": a function of an implementation object (anything
that looks like the module qlab.research.gates) that raises AssertionError when it disagrees with the SPEC. The same
cases run three ways:
  - on qlab.research.gates itself (test_spec_case_on_qlab_gates);
  - on a reference written from the SPEC (tests/_stock_gates_reference.py), which must pass every case;
  - on 44 mutants of that reference, each one plausible misreading or slip, every one of which must fail at least
    one case (test_every_gate_mutant_is_caught).
The fund gates' oracle is qlab/research/gates.py at the base commit (ref.BASE_SHA, read with `git show`), never the
module under test. The no-edge rule is pinned the same way: RW cases (properties, since the SPEC does not fix the
order of the random draws), a reference rule, two other readings of what the SPEC leaves open (both must pass every
case) and 11 mutants. The cases read only the public names the SPEC gives, so they run unchanged on the builder's
branch.

Readings where the SPEC is open or silent. Each test takes the reading named here, or avoids the open case:
  S1  G1: "metrics['first'] == ev['first_scoreable']" and "metrics['last'] == STOCK_LAST_PRE_LOCKBOX" are read as
      written (==): a stretch that starts BEFORE the first scoreable session, or runs past 2021-12-31 into the
      lockbox, fails G1, as a late start or an early end does.
  S2  "A missing key fails the gate (it never raises)" is read for the whole call: with metrics['trades'],
      ['first'] or ['last'] missing, or ev['first_scoreable'] missing, pre_lockbox_stocks returns ten gates and G1
      is False (not None). With first_scoreable missing, G5 is also False (the halves cannot be checked).
  S3  G1 and G5 are always True or False (Python bools, as _g makes them: verdict_pre_lockbox tests `is False`);
      their value, need and note are text. G0's value stays what the fund gate gives (an int).
  S4  Gate names are the SPEC's quoted strings: "Enough history (stocks)", "Stable through time (stocks)",
      "Makes money after costs on ranks 201-400", "Beats its coin-flip twins on ranks 201-400", "The rule unchanged
      since its lockbox look".
  S5  stock_halves returns a tuple of two (from, to) tuples of "YYYY-MM-DD" strings; a pandas.Timestamp at
      midnight gives "2017-01-03", not "2017-01-03 00:00:00". Any date in 2016 or 2017 is accepted (the runner,
      not stock_halves, checks that it is a session).
  S6  G5 compares only the halves' nominal "from" and "to" with stock_halves; their "first" and "last" (the first
      and last session inside) play no part. A realistic passing ev has the second half's "first" on 2019-01-02 or
      2020-01-02 while its "from" is the holiday stock_halves names.
  S7  G5 with a first_scoreable outside 2016 and 2017 fails without raising, whatever the slices say.
  S8  G5's half results: missing key fails (the SPEC), NaN fails (NaN > 0 is false). None is not tested.
  S9  G5's top-year share "is a finite number <= 0.40" is read literally: 0.0 passes, +inf and -inf fail (these
      cannot come out of qlab.stocks.metrics.summarize; the fund idiom `(_num(x) or 9) <= 0.40` would fail 0.0).
      share_positive_years exactly 0.55 passes; None and NaN fail.
  S10 G0, G2, G3, G4, G6, G7, G8, G9 are compared (==) with the base file's pre_lockbox on a fund-shaped ev, also on
      odd but valid inputs where the fund idioms decide: p = 0.0 fails G3 (`p or 1.0`), a missing p_value or kind,
      a NaN t, an empty post-publication slice, no neighbours. Inputs on which the base fund function itself
      raises (None for t_hac, p_value, alpha_t or the DSR) are not used.
  S11 R2: p exactly 0.05 passes; None and NaN fail without raising; p = 0.0 passes ("p <= 0.05"; the fund idiom
      `p or 1.0` would fail it; a real twin p is never 0). R1: NaN fails. R3: both shas must be non-empty and
      equal; two empty strings, or None, fail (a missing key is not tested).
  S12 verdict_replication returns a plain str ("PASSED_REPLICATION" / "FAILED_REPLICATION"), not the
      (verdict, failed) tuple verdict_pre_lockbox returns. Replication gate dicts carry at least the _g keys.
  S13 Promotion: the refusal names the top 200 (matched as /top[ -]?200/, case ignored); the refusal "even then"
      names "no promotion path" (case ignored) and differs from the first. A stock card is refused unless BOTH the
      ledger status is PASSED_REPLICATION and the newest replication verdict is PASSED_REPLICATION: a
      PASSED_LOCKBOX status with a passed replication verdict is refused on the top-200 message. Nothing is
      written, to the bot list or to the ledger, by a refused promotion. The engine is read from the card that
      cards.find returns (card.meta["engine"]); a card with no engine key is a fund card.
  S14 RandomStockWindows: "traded by 15:30" is a trade in a bar that ends by the decision's cut, the bars before
      panel.close_bars(): 12 of 13 on a full day and 6 of 7 on an early close, where the cut is 12:30
      (panel.decision_bars; rules.last_trade_by reads P(d, k) the same way). A trade only in an early close's last
      bar (12:30 to 13:00) does not count. On the test panels a bar has a finite open, close and VWAP, a volume and
      a trade count exactly when it has a trade, so any of these readings of "a trade" gives the same flags.
  S15 RandomStockWindows: whether a key (or a place) sold at the close of d can be bought (used) by a window
      starting at d is not pinned. The holding-length and window-count tests use a panel on which every key is in
      the universe only every 6th session, so a bought key cannot be eligible again before it is sold and each run
      of held nights is one window, under either reading. Whether a window may start on the panel's last session is
      not pinned either: the prefix test ignores the cut panel's last night.
  S16 RandomStockWindows: the order of the random draws (Poisson count, lengths, u) is not pinned, so no test
      reproduces exact windows; only properties are tested, with bands of 4.5 standard deviations or more: the
      count of windows (mean windows_per_year / 252 a session, variance about equal to the mean), holding lengths
      uniform in 1 to hold_max (both ends included), and the key bought uniform over the candidates' positions in
      name order. A key in the universe that traded by 15:30 and is not held is a candidate; the test panels keep
      the parameters inside the noise test's own ranges (places 10 or 40, windows_per_year 60 to 600).
  S17 RandomStockWindows: a holding bought at the close of d and sold at the close of d + h is held in every bar of
      sessions d+1 .. d+h and over the nights d .. d+h-1: W[d, b] = N[d-1] for b < n_bars[d], W[0] = 0.
  S18 RandomStockWindows: its parameters are exactly seed, windows_per_year, hold_max, places and bar_minutes (30
      by default), passed as keywords; the choice among candidates is by key name, so permuting the panel's columns,
      or changing rank and sector, changes nothing; the windows depend on the position of a session, not its date.
"""
from __future__ import annotations

import ast
import copy
import datetime
import functools
import importlib
import math
import re
import sqlite3
import subprocess
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
import yaml

from qlab import cal, config
from qlab.research import cards, gates, ledger, promote, runner
from qlab.stocks import engine, leak
from qlab.stocks.base import StockStrategy
from qlab.stocks.panel import BAR_FIELDS, KEY_FIELDS
from tests import _stock_gates_reference as ref
from tests.test_league4_spec import Market

ROOT = Path(__file__).resolve().parents[1]
NAN, INF = math.nan, math.inf
MISSING = object()
LAST = "2021-12-31"
SPLITS = {2016: ("2018-12-31", "2019-01-01"), 2017: ("2019-12-31", "2020-01-01")}      # SPEC section 1
SESSION_AFTER = {"2019-01-01": "2019-01-02", "2020-01-01": "2020-01-02"}               # both are holidays
G_KEYS = {"gate", "name", "passed", "value", "need", "note"}
ORDER = ["G0", "G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8", "G9"]
FUND_CODES = ("G0", "G2", "G3", "G4", "G6", "G7", "G8", "G9")
OLD_NULL_KINDS = {"shift", "custom", "paired_night_day", "n/a"}


# ====================================================================================================== helpers
def must_not_raise(what: str, fn, *args):
    try:
        return fn(*args)
    except Exception as exc:  # noqa: BLE001 - any exception is a disagreement with the SPEC here
        raise AssertionError(f"{what} raised {type(exc).__name__}: {exc}") from exc


def must_raise(exc_type, what: str, fn, *args) -> None:
    try:
        out = fn(*args)
    except exc_type:
        return
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"{what}: expected {exc_type.__name__}, got {type(exc).__name__}: {exc}") from exc
    raise AssertionError(f"{what}: expected {exc_type.__name__}, got {out!r}")


def by_code(gs) -> dict:
    return {g["gate"]: g for g in gs}


def stock_gates(impl, ev, t: float = 2.0) -> list:
    gs = must_not_raise("pre_lockbox_stocks", impl.pre_lockbox_stocks, ev, t)
    assert isinstance(gs, list), f"pre_lockbox_stocks returned {type(gs).__name__}, not a list"
    return gs


def gate(impl, ev, code: str, t: float = 2.0) -> dict:
    gs = stock_gates(impl, ev, t)
    found = [g for g in gs if isinstance(g, dict) and g.get("gate") == code]
    codes = [g.get("gate") if isinstance(g, dict) else g for g in gs]
    assert len(found) == 1, f"{code} appears {len(found)} times among {codes}"
    return found[0]


def passes(impl, ev, code: str, why: str = "", t: float = 2.0) -> None:
    g = gate(impl, ev, code, t)
    assert g["passed"] is True, f"{code} should pass ({why}): {g}"


def fails(impl, ev, code: str, why: str = "", t: float = 2.0) -> None:
    g = gate(impl, ev, code, t)
    assert g["passed"] is False, f"{code} should fail ({why}): {g}"


def _pick(rng, options):
    return options[int(rng.integers(len(options)))]


# ====================================================================================================== evidence
def halves_for(start: str):
    end_first, start_second = SPLITS[int(start[:4])]
    return ((start, end_first), (start_second, LAST))


@functools.lru_cache(maxsize=None)
def _sessions_from(start: str) -> int:
    return len(cal.sessions(start, LAST))


def good_ev(start: str = "2016-04-01") -> dict:
    """A stock rule's evidence on which every pre-lockbox gate passes (G6 has no post-publication slice: n/a). Shaped
    as SPEC section 1's table says, with the extra keys the real summaries carry."""
    (f1, t1), (f2, t2) = halves_for(start)
    n = _sessions_from(start)
    if start.startswith("2016"):
        by_year = {2016: 0.02, 2017: 0.01, 2018: -0.004, 2019: 0.015, 2020: 0.018, 2021: 0.012}
    else:
        by_year = {2017: 0.01, 2018: -0.004, 2019: 0.015, 2020: 0.018, 2021: 0.012}
    total = sum(by_year.values())
    metrics = {
        "sessions": n, "years": round(n / 252, 2), "first": start, "last": LAST,
        "mean_excess_annual": 0.045, "gross_mean_excess_annual": 0.071, "cost_annual": 0.026, "vol_annual": 0.04,
        "sharpe": 1.12, "sr_daily": 0.0706, "t_hac": 3.4, "max_drawdown": 0.061, "longest_underwater_sessions": 83,
        "by_year": by_year, "share_positive_years": sum(v > 0 for v in by_year.values()) / len(by_year),
        "n_years_active": len(by_year), "top_year_share_of_pnl": max(by_year.values()) / total, "exposure": 0.31,
        "turnover_annual": 21.0, "trades": 240, "trades_per_day": 240 / n, "win_rate": 0.55, "avg_win": 0.021,
        "avg_loss": -0.018, "expectancy_per_trade": 0.0033, "median_trade": 0.002, "avg_segments_held": 13.0,
        "avg_nights_held": 6.1, "distinct_keys_traded": 150, "share_of_pnl_top5_keys": 0.18, "beta_spy": 0.11,
        "alpha_annual": 0.041, "alpha_t": 3.1,
    }
    half = {"years": 2.75, "sharpe": 1.0, "t_hac": 2.5, "max_drawdown": 0.05, "trades": 110, "win_rate": 0.55,
            "expectancy_per_trade": 0.003, "exposure": 0.3}
    return {
        "first_scoreable": start,
        "metrics": metrics,
        "leak": {"ok": True, "dates_tested": 120, "failures": [], "points_tested": 120, "change_points_total": 914,
                 "change_points_tested": 300},
        "twins": {"applicable": True, "kind": "stock swap, matched on volatility", "p_value": 0.004, "n_twins": 500,
                  "percentile": 99.6, "actual_annual": 0.045, "twin_mean_annual": 0.0, "twin_p95_annual": 0.02},
        "cost_stress": {"mean_excess_annual": 0.019, "sharpe": 0.47},
        "slices": {
            "first_half": {"from": f1, "to": t1, "first": f1, "last": t1, "mean_excess_annual": 0.05, **half},
            "second_half": {"from": f2, "to": t2, "first": SESSION_AFTER[f2], "last": t2, "mean_excess_annual": 0.04,
                            **half},
            "post_publication": None,
        },
        "neighbours": [
            {"label": "enter two sessions before the predicted report", "mean_excess_annual": 0.03, "sharpe": 0.8,
             "t_hac": 2.1, "sr_daily": 0.05, "trades": 230, "years": metrics["years"]},
            {"label": "enter ten sessions before the predicted report", "mean_excess_annual": 0.035, "sharpe": 0.9,
             "t_hac": 2.4, "sr_daily": 0.055, "trades": 236, "years": metrics["years"]},
            {"label": "give up two sessions after the predicted report", "mean_excess_annual": 0.05, "sharpe": 1.2,
             "t_hac": 3.5, "sr_daily": 0.075, "trades": 240, "years": metrics["years"]},
            {"label": "give up ten sessions after the predicted report", "mean_excess_annual": 0.04, "sharpe": 1.0,
             "t_hac": 3.0, "sr_daily": 0.065, "trades": 240, "years": metrics["years"]},
        ],
        "alpha": {"alpha_annual": 0.041, "alpha_t": 3.1, "betas": [0.11], "benchmarks": ["SPY"]},
        "dsr": {"family": 0.97, "n_family": 5, "lab": 0.955, "n_lab": 310},
        "bootstrap": {"mean_annual": [0.01, 0.08], "sharpe": [0.3, 1.9]},
        "drawdown_1y": {"p50": 0.03, "p95": 0.06, "p99": 0.08},
        "psr": 0.995,
    }


def fund_expected(ev: dict, t: float) -> dict:
    """What the base file's pre_lockbox gives for a fund-shaped ev holding the same leak, metrics, twins,
    cost_stress, post-publication slice, neighbours, alpha and DSR (SPEC section 1)."""
    shaped = {"leak": ev["leak"], "metrics": ev["metrics"], "twins": ev["twins"], "cost_stress": ev["cost_stress"],
              "slices": {"development": {}, "validation": {}, "post_publication": ev["slices"]["post_publication"]},
              "neighbours": ev["neighbours"], "alpha": ev["alpha"], "dsr": ev["dsr"]}
    return by_code(ref.base_gates().pre_lockbox(copy.deepcopy(shaped), t))


def _either(rng, good: list, bad: list, p_good: float):
    """A value from the passing pool with probability p_good, else from the failing (or odd) pool."""
    return _pick(rng, good) if rng.random() < p_good else _pick(rng, bad)


def random_stock_ev(rng) -> tuple[dict, float]:
    """A stock ev with every gate's inputs drawn near and away from its thresholds (and the odd inputs the fund
    idioms decide), plus a t hurdle of 2 or 3. Each gate passes in roughly a quarter to a half of the draws."""
    start = _pick(rng, ["2016-04-01", "2016-01-04", "2016-07-01", "2017-01-03", "2017-04-03", "2018-01-02"])
    ev = good_ev(start if start[:4] in ("2016", "2017") else "2016-04-01")
    ev["first_scoreable"] = start
    m = ev["metrics"]
    m["trades"] = _either(rng, [60, 61, 240, int(rng.integers(60, 3000))], [0, 59, int(rng.integers(0, 60))], 0.75)
    m["first"] = _either(rng, [start], ["2016-01-04", "2016-04-04", "2017-01-03", "2016-04-01"], 0.75)
    m["last"] = _either(rng, [LAST], ["2021-12-30", "2021-06-30", "2022-01-03"], 0.75)
    m["years"] = _pick(rng, [4.0, 5.0, 5.75, 9.99, 10.0, 12.5])
    m["mean_excess_annual"] = _either(rng, [1e-9, 0.02, 0.045, abs(float(rng.normal(0, 0.04))) + 1e-6],
                                      [-0.03, 0.0, -abs(float(rng.normal(0, 0.04)))], 0.7)
    m["t_hac"] = _pick(rng, [NAN, -1.2, 1.99, 2.0, 2.5, 2.99, 3.0, 3.4, float(rng.normal(2.5, 1.5))])
    m["share_positive_years"] = _either(rng, [0.55, 0.6, 2 / 3, 0.8, 1.0], [None, NAN, 0.5, 0.55 - 1e-9], 0.75)
    m["top_year_share_of_pnl"] = _either(rng, [0.0, 0.2, 0.39, 0.4], [None, NAN, INF, 0.4 + 1e-9, 0.6, 1.3], 0.75)
    ev["leak"] = {"ok": bool(rng.random() < 0.75), "dates_tested": int(rng.integers(0, 500)),
                  "failures": [f"scramble from 2019-03-0{i + 1} bar {i}: the weight changed" for i in
                               range(int(rng.integers(0, 4)))], "points_tested": int(rng.integers(0, 500))}
    tw = {"applicable": True, "kind": "stock swap, matched on volatility", "n_twins": 500}
    p = _either(rng, [0.002, 0.03, 0.05], [0.0, 0.05 + 1e-9, 0.07, 0.1, 0.4, NAN, MISSING], 0.5)
    if p is not MISSING:
        tw["p_value"] = p
    if rng.random() < 0.15:
        del tw["kind"]
    ev["twins"] = tw
    ev["cost_stress"] = {"mean_excess_annual": _either(rng, [1e-9, 0.02, abs(float(rng.normal(0, 0.03))) + 1e-6],
                                                       [-0.01, 0.0, -abs(float(rng.normal(0, 0.03)))], 0.6),
                         "sharpe": 0.3}
    h1, h2 = ev["slices"]["first_half"], ev["slices"]["second_half"]
    if rng.random() < 0.15:                                      # the other split's halves
        y = 2017 if start.startswith("2016") else 2016
        h1["to"], h2["from"] = SPLITS[y]
    if rng.random() < 0.07:
        h1["from"] = "2016-01-04" if h1["from"] != "2016-01-04" else "2016-04-01"
    for h in (h1, h2):
        v = _either(rng, [1e-9, 0.03, 0.05], [NAN, -0.01, 0.0, MISSING], 0.8)
        if v is MISSING:
            h.pop("mean_excess_annual", None)
        else:
            h["mean_excess_annual"] = v
    ev["slices"]["post_publication"] = _pick(rng, [
        None, None, {}, {"mean_excess_annual": -0.01, "years": 2.0, "t_hac": -0.4},
        {"mean_excess_annual": 0.0, "years": 3.5, "t_hac": 0.0},
        {"first": "2017-01-03", "last": LAST, "years": 4.99, "mean_excess_annual": 0.02, "sharpe": 0.6, "t_hac": 1.3},
        {"mean_excess_annual": 0.03}])
    ev["neighbours"] = [{"label": f"neighbour {i + 1}", "params": {"lead_sessions": i + 1},
                         "mean_excess_annual": _pick(rng, [-0.01, 0.0, 0.005, 0.01, 0.0225, 0.03, 0.06]),
                         "sharpe": 0.4, "t_hac": 1.0, "sr_daily": 0.02, "trades": 100, "years": 5.0}
                        for i in range(int(rng.integers(0, 5)))]
    ev["alpha"] = {"alpha_annual": _either(rng, [0.01, 0.04], [NAN, -0.01, 0.0], 0.7),
                   "alpha_t": _either(rng, [2.0, 2.6, 3.5], [NAN, -1.0, 1.99], 0.7),
                   "betas": [round(float(rng.uniform(-0.2, 1.2)), 3)], "benchmarks": ["SPY"]}
    ev["dsr"] = {"family": _either(rng, [0.95, 0.99, 1.0], [NAN, 0.3, 0.9499], 0.5),
                 "n_family": int(rng.integers(1, 40)), "lab": _pick(rng, [NAN, 0.5, 0.96]),
                 "n_lab": int(rng.integers(40, 400))}
    return ev, float(_pick(rng, [2.0, 3.0]))


def threshold_evs() -> list[tuple[dict, float]]:
    """The good ev moved to each fund gate's threshold, one input at a time."""
    out = []

    def variant(t=2.0, start="2016-04-01", **paths):
        ev = good_ev(start)
        for path, value in paths.items():
            *head, last = path.split("__")
            node = ev
            for key in head:
                node = node[key]
            if value is MISSING:
                node.pop(last, None)
            else:
                node[last] = value
        out.append((ev, t))

    for p in (0.0, 0.05, 0.05 + 1e-9, 0.07, 0.1, NAN, MISSING):
        variant(twins__p_value=p)
    variant(twins__kind=MISSING)
    for t_hac, hurdle in ((2.5, 3.0), (3.0, 3.0), (2.0, 2.0), (1.99, 2.0), (NAN, 2.0), (2.99, 3.0)):
        variant(t=hurdle, metrics__t_hac=t_hac)
    for mean in (0.0, -0.01, 1e-9):
        variant(metrics__mean_excess_annual=mean)
    for stress in (0.0, 1e-9, -0.001):
        variant(cost_stress__mean_excess_annual=stress)
    for post in ({"mean_excess_annual": 0.02, "years": 3.0, "t_hac": 1.1},
                 {"mean_excess_annual": 0.0, "years": 3.0, "t_hac": 0.0}, {}, {"mean_excess_annual": -0.02}):
        variant(slices__post_publication=post)
    for means in ([], [0.02, 0.02], [0.0199, 0.02], [-0.01, 0.05, 0.06], [0.03], [0.02, 0.019, 0.05]):
        variant(metrics__mean_excess_annual=0.04,
                neighbours=[{"label": f"n{i}", "mean_excess_annual": v} for i, v in enumerate(means)])
    for a, at in ((0.01, 2.0), (0.01, 1.99), (0.0, 3.0), (NAN, NAN), (0.02, NAN)):
        variant(alpha__alpha_annual=a, alpha__alpha_t=at)
    for fam in (0.95, 0.9499, NAN, 1.0):
        variant(dsr__family=fam)
    variant(leak={"ok": False, "dates_tested": 37, "failures": ["blank from 2018-05-02 bar 4: the weight at ...",
                                                                "thin from 2018-05-02 the close: ...", "a third"]})
    variant(leak={"ok": True, "dates_tested": 0, "failures": ["ignored when ok"]})
    for start in ("2017-01-03", "2016-01-04"):
        variant(start=start, t=3.0)
    return out


def random_fund_ev(rng) -> tuple[dict, float]:
    ev, t = random_stock_ev(rng)
    fund = {k: ev[k] for k in ("leak", "metrics", "twins", "cost_stress", "neighbours", "alpha", "dsr")}

    def piece():
        return _either(rng, [{"mean_excess_annual": 0.02}, {"mean_excess_annual": 1e-9}],
                       [{}, {"sessions": 40}, {"mean_excess_annual": NAN}, {"mean_excess_annual": -0.01},
                        {"mean_excess_annual": 0.0}], 0.75)
    fund["slices"] = {"development": piece(), "validation": piece(),
                      "post_publication": ev["slices"]["post_publication"]}
    fund["metrics"]["years"] = _pick(rng, [4.0, 9.99, 10.0, 10.01, 22.0])
    return fund, t


def random_gate_list(rng) -> list[dict]:
    codes = list(ORDER) + (["G10"] if rng.random() < 0.3 else [])
    kind = int(rng.integers(0, 6))
    out = []
    for c in codes:
        if kind == 0:
            passed = c != "G1"
        elif kind == 1:
            passed = c != "G5"
        elif kind == 2:
            passed = c not in ("G1", "G5")
        elif kind == 3:
            passed = None if c in ("G6", "G7") else True
        else:
            passed = _pick(rng, [True, True, True, None, False])
        out.append({"gate": c, "name": c, "passed": passed, "value": "", "need": "", "note": ""})
    return out if rng.random() > 0.03 else []


def random_lockbox_ev(rng) -> tuple[dict, float]:
    tw = {"kind": "same trades, shifted in time"}
    pct = _pick(rng, [NAN, 0.0, 49.9, 50.0, 50.1, 95.0, MISSING])
    if pct is not MISSING:
        tw["percentile"] = pct
    pre_dd = _pick(rng, [0.05, 0.1, 0.2, float(rng.uniform(0.01, 0.3))])
    m = {"mean_excess_annual": _pick(rng, [-0.02, 0.0, 1e-9, 0.03]), "t_hac": _pick(rng, [NAN, -0.5, 1.2]),
         "years": _pick(rng, [1.0, 4.9]), "max_drawdown": float(rng.uniform(0.0, 0.4))}
    if rng.random() < 0.2:
        m["max_drawdown"] = ref.base_gates().LOCKBOX_DD_MULT * pre_dd       # exactly at the limit
    return {"metrics": m, "twins": tw}, pre_dd


def replication_ev(mean=0.021, p=0.01, card="3f2a9c1d7e45", lockbox_card="3f2a9c1d7e45") -> dict:
    ev = {"metrics": {"mean_excess_annual": mean, "t_hac": 2.2, "trades": 180, "years": 4.9, "sharpe": 0.8},
          "twins": {"applicable": True, "kind": "stock swap, matched on volatility", "n_twins": 500},
          "card_sha": card, "lockbox_card_sha": lockbox_card}
    if p is not MISSING:
        ev["twins"]["p_value"] = p
    for key, value in (("card_sha", card), ("lockbox_card_sha", lockbox_card)):
        if value is MISSING:
            del ev[key]
    return ev


# ====================================================================================================== the gate cases
GATE_CASES: dict = {}


def case(fn):
    GATE_CASES[fn.__name__] = fn
    return fn


# ---------------------------------------------------------------- constants
@case
def constant_last_session_before_the_lockbox(impl):
    assert impl.STOCK_LAST_PRE_LOCKBOX == "2021-12-31", impl.STOCK_LAST_PRE_LOCKBOX


@case
def constant_stock_splits(impl):
    assert impl.STOCK_SPLITS == SPLITS, impl.STOCK_SPLITS


@case
def constant_replication_band(impl):
    assert impl.REPLICATION_BAND == (201, 400), impl.REPLICATION_BAND


# ---------------------------------------------------------------- stock_halves
def check_halves(impl, given, want) -> None:
    got = must_not_raise(f"stock_halves({given!r})", impl.stock_halves, given)
    assert got == want, f"stock_halves({given!r}) = {got!r}; the SPEC gives {want!r}"
    assert isinstance(got, tuple) and len(got) == 2 and all(isinstance(h, tuple) and len(h) == 2 for h in got), \
        f"stock_halves({given!r}) = {got!r}: not ((from, to), (from, to)) tuples"
    for x in (x for h in got for x in h):
        assert isinstance(x, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", x), f"{x!r} is not a 'YYYY-MM-DD' string"


@case
def halves_for_a_start_in_2016(impl):
    for start in ("2016-04-01", "2016-01-04", "2016-12-30"):
        check_halves(impl, start, ((start, "2018-12-31"), ("2019-01-01", "2021-12-31")))


@case
def halves_for_a_start_in_2017(impl):
    for start in ("2017-01-03", "2017-06-30", "2017-12-29"):
        check_halves(impl, start, ((start, "2019-12-31"), ("2020-01-01", "2021-12-31")))


@case
def halves_accept_datetime_dates(impl):
    check_halves(impl, datetime.date(2016, 4, 1), (("2016-04-01", "2018-12-31"), ("2019-01-01", "2021-12-31")))
    check_halves(impl, datetime.date(2017, 1, 3), (("2017-01-03", "2019-12-31"), ("2020-01-01", "2021-12-31")))


@case
def halves_accept_pandas_timestamps(impl):
    check_halves(impl, pd.Timestamp("2016-04-01"), (("2016-04-01", "2018-12-31"), ("2019-01-01", "2021-12-31")))
    check_halves(impl, pd.Timestamp("2017-01-03"), (("2017-01-03", "2019-12-31"), ("2020-01-01", "2021-12-31")))


@case
def halves_refuse_every_other_year(impl):
    others = ["2015-12-31", "2014-01-02", "2018-01-02", "2019-06-03", "2020-03-02", "2021-12-31", "2022-01-03",
              datetime.date(2018, 1, 2), datetime.date(2015, 12, 31), pd.Timestamp("2018-01-02"),
              pd.Timestamp("2015-12-31")]
    for given in others:
        must_raise(ValueError, f"stock_halves({given!r})", impl.stock_halves, given)


# ---------------------------------------------------------------- the list of stock gates
def sample_evs() -> list[dict]:
    """Passing, failing and odd evs for the structural checks."""
    evs = [good_ev("2016-04-01"), good_ev("2017-01-03")]
    ev = good_ev()
    ev["metrics"]["trades"] = 12
    ev["slices"]["second_half"]["mean_excess_annual"] = -0.01
    evs.append(ev)
    for key in ("trades", "first", "last"):
        ev = good_ev()
        del ev["metrics"][key]
        evs.append(ev)
    ev = good_ev()
    del ev["first_scoreable"]
    evs.append(ev)
    ev = good_ev()
    ev["first_scoreable"] = ev["metrics"]["first"] = "2018-01-02"
    evs.append(ev)
    ev = good_ev()
    ev["metrics"]["share_positive_years"] = None
    ev["metrics"]["top_year_share_of_pnl"] = NAN
    del ev["slices"]["first_half"]["mean_excess_annual"]
    evs.append(ev)
    return evs


@case
def stock_gates_are_g0_to_g9_in_order(impl):
    for ev in sample_evs():
        gs = stock_gates(impl, ev)
        codes = [g.get("gate") if isinstance(g, dict) else g for g in gs]
        assert codes == ORDER, f"gates {codes}; the SPEC lists {ORDER}"


@case
def stock_gate_dicts_have_exactly_the_keys_of_g(impl):
    for ev in sample_evs():
        for g in stock_gates(impl, ev):
            assert isinstance(g, dict) and set(g) == G_KEYS, f"{g!r}: the keys of _g are {sorted(G_KEYS)}"


@case
def stock_g1_and_g5_names(impl):
    gs = by_code(stock_gates(impl, good_ev()))
    assert gs["G1"]["name"] == "Enough history (stocks)", gs["G1"]["name"]
    assert gs["G5"]["name"] == "Stable through time (stocks)", gs["G5"]["name"]


@case
def stock_g1_and_g5_are_true_or_false_with_text_fields(impl):
    for ev in sample_evs():
        gs = by_code(stock_gates(impl, ev))
        for code in ("G1", "G5"):
            g = gs[code]
            assert g["passed"] is True or g["passed"] is False, f"{code} passed is {g['passed']!r}, not True/False"
            for key in ("value", "need", "note"):
                assert isinstance(g[key], str), f"{code} {key} is {type(g[key]).__name__}, not text"


# ---------------------------------------------------------------- G1 (stocks)
@case
def g1_passes_at_60_trades_over_the_whole_stretch(impl):
    for start in ("2016-04-01", "2017-01-03", "2016-01-04"):
        ev = good_ev(start)
        ev["metrics"]["trades"] = 60
        passes(impl, ev, "G1", f"60 trades from {start} to 2021-12-31")


@case
def g1_fails_at_59_trades(impl):
    for start in ("2016-04-01", "2017-01-03"):
        ev = good_ev(start)
        ev["metrics"]["trades"] = 59
        fails(impl, ev, "G1", "59 trades")


@case
def g1_fails_when_the_stretch_starts_after_the_first_scoreable_session(impl):
    for start, first in (("2016-04-01", "2016-04-04"), ("2017-01-03", "2017-02-01"), ("2016-01-04", "2017-01-03")):
        ev = good_ev(start)
        ev["metrics"]["first"] = first
        fails(impl, ev, "G1", f"scored from {first}, first scoreable {start}")


@case
def g1_fails_when_the_stretch_starts_before_the_first_scoreable_session(impl):
    for start, first in (("2016-04-01", "2016-01-04"), ("2017-01-03", "2016-04-01")):
        ev = good_ev(start)
        ev["metrics"]["first"] = first
        fails(impl, ev, "G1", f"scored from {first}, first scoreable {start} (SPEC: ==)")


@case
def g1_fails_when_the_stretch_ends_before_2021_12_31(impl):
    for last in ("2021-12-30", "2021-06-30", "2019-12-31"):
        ev = good_ev()
        ev["metrics"]["last"] = last
        fails(impl, ev, "G1", f"stretch ends {last}")


@case
def g1_fails_when_the_stretch_runs_into_the_lockbox(impl):
    for last in ("2022-01-03", "2026-11-27"):
        ev = good_ev()
        ev["metrics"]["last"] = last
        fails(impl, ev, "G1", f"stretch ends {last} (SPEC: ==)")


@case
def g1_has_no_years_condition(impl):
    for start, years in (("2016-04-01", 5.75), ("2017-01-03", 5.0), ("2017-01-03", 4.0), ("2016-04-01", 0.5)):
        ev = good_ev(start)
        ev["metrics"]["trades"] = 60
        ev["metrics"]["years"] = years
        passes(impl, ev, "G1", f"{years} years")


@case
def g1_fails_without_raising_when_a_metric_is_missing(impl):
    for key in ("trades", "first", "last"):
        ev = good_ev()
        del ev["metrics"][key]
        fails(impl, ev, "G1", f"metrics[{key!r}] missing")


@case
def g1_fails_without_raising_when_first_scoreable_is_missing(impl):
    ev = good_ev()
    del ev["first_scoreable"]
    fails(impl, ev, "G1", "ev['first_scoreable'] missing")


def g1_expected(ev) -> bool:
    m = ev["metrics"]
    return m["trades"] >= 60 and m["first"] == ev["first_scoreable"] and m["last"] == LAST


@case
def g1_on_random_evidence(impl):
    rng = np.random.default_rng(101)
    for _ in range(300):
        ev, t = random_stock_ev(rng)
        g = gate(impl, ev, "G1", t)
        assert g["passed"] is g1_expected(ev), (f"G1 is {g['passed']} for trades {ev['metrics']['trades']}, "
                                                f"{ev['metrics']['first']} to {ev['metrics']['last']}, first "
                                                f"scoreable {ev['first_scoreable']}")


# ---------------------------------------------------------------- G5 (stocks)
@case
def g5_passes_on_the_fixed_halves_for_2016_starts(impl):
    for start in ("2016-04-01", "2016-01-04"):
        passes(impl, good_ev(start), "G5", f"start {start}, halves {halves_for(start)}")


@case
def g5_passes_on_the_fixed_halves_for_a_2017_start(impl):
    passes(impl, good_ev("2017-01-03"), "G5", f"halves {halves_for('2017-01-03')}")


@case
def g5_reads_the_nominal_halves_not_their_first_and_last_sessions(impl):
    ev = good_ev()
    h1, h2 = ev["slices"]["first_half"], ev["slices"]["second_half"]
    h1["first"], h1["last"], h2["first"], h2["last"] = "2016-04-04", "2018-12-28", "2019-01-03", "2021-12-30"
    passes(impl, ev, "G5", "first/last sessions inside the halves differ from their nominal from/to")


@case
def g5_fails_unless_the_first_half_made_money(impl):
    for x in (0.0, -0.02):
        ev = good_ev()
        ev["slices"]["first_half"]["mean_excess_annual"] = x
        fails(impl, ev, "G5", f"first half {x}")
    ev = good_ev()
    ev["slices"]["first_half"]["mean_excess_annual"] = 1e-9
    passes(impl, ev, "G5", "first half 1e-9")


@case
def g5_fails_unless_the_second_half_made_money(impl):
    for start in ("2016-04-01", "2017-01-03"):
        for x in (0.0, -0.02):
            ev = good_ev(start)
            ev["slices"]["second_half"]["mean_excess_annual"] = x
            fails(impl, ev, "G5", f"second half {x}")
        ev = good_ev(start)
        ev["slices"]["second_half"]["mean_excess_annual"] = 1e-9
        passes(impl, ev, "G5", "second half 1e-9")


@case
def g5_fails_without_raising_when_a_half_has_no_result(impl):
    for half in ("first_half", "second_half"):
        ev = good_ev()
        del ev["slices"][half]["mean_excess_annual"]
        ev["slices"][half]["sessions"] = 40
        fails(impl, ev, "G5", f"{half} without mean_excess_annual")


@case
def g5_fails_when_a_half_result_is_nan(impl):
    for half in ("first_half", "second_half"):
        ev = good_ev()
        ev["slices"][half]["mean_excess_annual"] = NAN
        fails(impl, ev, "G5", f"{half} NaN")


@case
def g5_fails_when_the_halves_are_not_stock_halves(impl):
    def moved(start="2016-04-01", **change):
        ev = good_ev(start)
        for name, value in change.items():
            half, key = name.split("__")
            ev["slices"][half][key] = value
        return ev
    for ev, why in (
        (moved(first_half__to="2019-12-31", second_half__from="2020-01-01"), "2017's split on a 2016 start"),
        (moved(first_half__from="2016-01-04"), "first half from 2016-01-04, not the first scoreable session"),
        (moved(first_half__to="2018-12-28"), "first half to the last session of 2018's last week"),
        (moved(second_half__from="2019-01-02"), "second half from its first session, not 2019-01-01"),
        (moved(second_half__to="2021-12-30"), "second half to 2021-12-30"),
        (moved(second_half__to="2022-12-30"), "second half into the lockbox"),
        (moved(first_half__from="2019-01-01", first_half__to="2021-12-31", second_half__from="2016-04-01",
               second_half__to="2018-12-31"), "halves swapped"),
    ):
        fails(impl, ev, "G5", why)


@case
def g5_fails_for_a_2017_start_given_the_2016_halves(impl):
    ev = good_ev("2017-01-03")
    ev["slices"]["first_half"]["to"], ev["slices"]["second_half"]["from"] = "2018-12-31", "2019-01-01"
    fails(impl, ev, "G5", "2016's split on a 2017 start")


@case
def g5_fails_without_raising_for_a_start_outside_2016_and_2017(impl):
    for start in ("2018-01-02", "2015-12-31", "2019-01-02"):
        for split in (2016, 2017):
            ev = good_ev()
            ev["first_scoreable"] = ev["metrics"]["first"] = start
            h1, h2 = ev["slices"]["first_half"], ev["slices"]["second_half"]
            h1["from"] = h1["first"] = start
            h1["to"], h2["from"] = SPLITS[split]
            fails(impl, ev, "G5", f"first scoreable session {start}: stock_halves raises")


@case
def g5_fails_without_raising_when_first_scoreable_is_missing(impl):
    ev = good_ev()
    del ev["first_scoreable"]
    fails(impl, ev, "G5", "ev['first_scoreable'] missing: the halves cannot be checked")


@case
def g5_years_up_at_least_55_percent(impl):
    for share, ok in ((0.55, True), (0.55 - 1e-9, False), (0.56, True), (0.5, False), (1.0, True), (0.0, False)):
        ev = good_ev()
        ev["metrics"]["share_positive_years"] = share
        (passes if ok else fails)(impl, ev, "G5", f"share of years up {share!r}")


@case
def g5_years_up_none_or_nan_fails(impl):
    for share in (None, NAN):
        ev = good_ev()
        ev["metrics"]["share_positive_years"] = share
        fails(impl, ev, "G5", f"share of years up {share!r}")


@case
def g5_top_year_at_most_40_percent(impl):
    for top, ok in ((0.40, True), (0.40 + 1e-9, False), (0.39, True), (0.2, True), (0.6, False), (1.3, False)):
        ev = good_ev()
        ev["metrics"]["top_year_share_of_pnl"] = top
        (passes if ok else fails)(impl, ev, "G5", f"top-year share {top!r}")


@case
def g5_top_year_none_or_nan_fails(impl):
    for top in (None, NAN):
        ev = good_ev()
        ev["metrics"]["top_year_share_of_pnl"] = top
        fails(impl, ev, "G5", f"top-year share {top!r} (the years sum to a loss)")


@case
def g5_top_year_is_any_finite_number_up_to_40_percent(impl):
    """Literal edges that summarize() cannot produce (reading S9)."""
    for top, ok in ((0.0, True), (INF, False), (-INF, False)):
        ev = good_ev()
        ev["metrics"]["top_year_share_of_pnl"] = top
        (passes if ok else fails)(impl, ev, "G5", f"top-year share {top!r}")


def g5_expected(ev) -> bool:
    start = ev["first_scoreable"]
    if int(start[:4]) not in SPLITS:
        return False
    sl, m = ev["slices"], ev["metrics"]
    h1, h2 = sl["first_half"], sl["second_half"]
    if ((h1["from"], h1["to"]), (h2["from"], h2["to"])) != halves_for(start):
        return False

    def positive(h):
        x = h.get("mean_excess_annual")
        return x is not None and x > 0
    share, top = m["share_positive_years"], m["top_year_share_of_pnl"]
    return (positive(h1) and positive(h2) and share is not None and share >= 0.55 and top is not None
            and math.isfinite(top) and top <= 0.40)


@case
def g5_on_random_evidence(impl):
    rng = np.random.default_rng(202)
    for _ in range(300):
        ev, t = random_stock_ev(rng)
        g = gate(impl, ev, "G5", t)
        sl, m = ev["slices"], ev["metrics"]
        assert g["passed"] is g5_expected(ev), (
            f"G5 is {g['passed']} for start {ev['first_scoreable']}, halves "
            f"{[(sl[h]['from'], sl[h]['to'], sl[h].get('mean_excess_annual')) for h in ('first_half', 'second_half')]}"
            f", years up {m['share_positive_years']}, top year {m['top_year_share_of_pnl']}")


# ---------------------------------------------------------------- the other eight gates are the fund gates
def compare_fund_gates(impl, ev, t, label) -> None:
    want = fund_expected(ev, t)
    got = by_code(stock_gates(impl, copy.deepcopy(ev), t))
    for code in FUND_CODES:
        assert got.get(code) == want[code], f"{label}: {code} is {got.get(code)}; the fund gate gives {want[code]}"


@case
def other_gates_equal_the_fund_gates_at_their_thresholds(impl):
    for i, (ev, t) in enumerate(threshold_evs()):
        compare_fund_gates(impl, ev, t, f"threshold ev {i}")


@case
def other_gates_equal_the_fund_gates_on_random_evidence(impl):
    rng = np.random.default_rng(303)
    for i in range(300):
        ev, t = random_stock_ev(rng)
        compare_fund_gates(impl, ev, t, f"random ev {i} (t hurdle {t})")


# ---------------------------------------------------------------- the verdict on stock gates
def verdict_of(impl, ev):
    return must_not_raise("verdict_pre_lockbox", impl.verdict_pre_lockbox, stock_gates(impl, ev))


@case
def verdict_none_failed_is_pending_fdr(impl):
    for start in ("2016-04-01", "2017-01-03"):
        assert verdict_of(impl, good_ev(start)) == ("PASSED_GATES_PENDING_FDR", [])


@case
def verdict_g1_alone_is_insufficient_data(impl):
    ev = good_ev()
    ev["metrics"]["trades"] = 59
    assert verdict_of(impl, ev) == ("INSUFFICIENT_DATA", ["G1"])
    ev = good_ev("2017-01-03")
    ev["metrics"]["last"] = "2021-06-30"                         # a shorter stretch
    assert verdict_of(impl, ev) == ("INSUFFICIENT_DATA", ["G1"])


@case
def verdict_g1_with_another_is_rejected(impl):
    ev = good_ev()
    ev["metrics"]["trades"] = 59
    ev["twins"]["p_value"] = 0.2
    assert verdict_of(impl, ev) == ("REJECTED", ["G1", "G3"])
    ev = good_ev()
    ev["metrics"]["trades"] = 59
    ev["slices"]["second_half"]["mean_excess_annual"] = -0.01
    assert verdict_of(impl, ev) == ("REJECTED", ["G1", "G5"])


@case
def verdict_g5_alone_is_rejected(impl):
    ev = good_ev()
    ev["slices"]["second_half"]["mean_excess_annual"] = -0.01
    assert verdict_of(impl, ev) == ("REJECTED", ["G5"])
    ev = good_ev("2017-01-03")
    ev["metrics"]["top_year_share_of_pnl"] = NAN
    assert verdict_of(impl, ev) == ("REJECTED", ["G5"])


# ---------------------------------------------------------------- the replication look
def rep_gates(impl, ev) -> list:
    gs = must_not_raise("replication_stocks", impl.replication_stocks, ev)
    assert isinstance(gs, list) and len(gs) == 3, f"replication_stocks gave {gs!r}; the SPEC has three gate dicts"
    return gs


def rep_passed(impl, ev, code) -> object:
    return by_code(rep_gates(impl, ev))[code]["passed"]


@case
def replication_gates_are_r1_r2_r3_in_order(impl):
    for ev in (replication_ev(), replication_ev(mean=-0.01, p=NAN, card="", lockbox_card="")):
        gs = rep_gates(impl, ev)
        assert [g.get("gate") for g in gs] == ["R1", "R2", "R3"], gs
        for g in gs:
            assert G_KEYS <= set(g), f"{g!r} lacks some of the keys of _g"
            assert g["passed"] is True or g["passed"] is False, g


@case
def replication_gate_names(impl):
    names = [g["name"] for g in rep_gates(impl, replication_ev())]
    assert names == ["Makes money after costs on ranks 201-400", "Beats its coin-flip twins on ranks 201-400",
                     "The rule unchanged since its lockbox look"], names


@case
def r1_needs_a_result_above_zero(impl):
    for mean, ok in ((0.021, True), (1e-9, True), (0.0, False), (-0.01, False), (NAN, False)):
        assert rep_passed(impl, replication_ev(mean=mean), "R1") is ok, f"R1 with mean {mean!r} should be {ok}"


@case
def r2_needs_p_at_most_005(impl):
    for p, ok in ((0.05, True), (0.01, True), (0.002, True), (0.05 + 1e-9, False), (0.06, False), (0.5, False)):
        assert rep_passed(impl, replication_ev(p=p), "R2") is ok, f"R2 with p {p!r} should be {ok}"


@case
def r2_none_or_nan_fails_without_raising(impl):
    for p in (None, NAN):
        assert rep_passed(impl, replication_ev(p=p), "R2") is False, f"R2 with p {p!r} should fail"


@case
def r2_accepts_a_p_of_zero(impl):
    """p = 0.0 is "at most 0.05" (reading S11; a real twin p is never 0)."""
    assert rep_passed(impl, replication_ev(p=0.0), "R2") is True


@case
def r3_needs_the_same_non_empty_card(impl):
    for card, lockbox_card, ok in (("3f2a9c1d7e45", "3f2a9c1d7e45", True), ("3f2a9c1d7e45", "3f2a9c1d7e46", False),
                                   ("", "", False), (None, None, False), ("3f2a9c1d7e45", None, False),
                                   (None, "3f2a9c1d7e45", False), ("", "3f2a9c1d7e45", False)):
        got = rep_passed(impl, replication_ev(card=card, lockbox_card=lockbox_card), "R3")
        assert got is ok, f"R3 with card {card!r} and lockbox card {lockbox_card!r} should be {ok}, is {got!r}"


@case
def verdict_replication_passes_only_when_all_three_pass(impl):
    def verdict(ev):
        return must_not_raise("verdict_replication", impl.verdict_replication, rep_gates(impl, ev))
    got = verdict(replication_ev())
    assert got == "PASSED_REPLICATION" and isinstance(got, str), f"all three passed: {got!r}"
    for ev, why in ((replication_ev(mean=-0.01), "R1"), (replication_ev(p=0.2), "R2"),
                    (replication_ev(lockbox_card="000000000000"), "R3"),
                    (replication_ev(mean=0.0, p=None, card="", lockbox_card=""), "all three")):
        got = verdict(ev)
        assert got == "FAILED_REPLICATION" and isinstance(got, str), f"{why} failed: {got!r}"


# ---------------------------------------------------------------- the fund gates, unchanged
@case
def fund_constants_keep_their_values(impl):
    base = ref.base_gates()
    for name in (n for n in dir(base) if n.isupper()):
        assert hasattr(impl, name), f"{name} is gone"
        now, was = getattr(impl, name), getattr(base, name)
        assert now == was, f"{name} is {now!r}, was {was!r}"


@case
def fund_pre_lockbox_is_unchanged(impl):
    base = ref.base_gates()
    rng = np.random.default_rng(404)
    for i in range(300):
        ev, t = random_fund_ev(rng)
        want = base.pre_lockbox(copy.deepcopy(ev), t)
        got = must_not_raise("pre_lockbox", impl.pre_lockbox, copy.deepcopy(ev), t)
        assert got == want, f"fund ev {i}: pre_lockbox gives {got}; the base gives {want}"


@case
def fund_verdict_is_unchanged(impl):
    base = ref.base_gates()
    rng = np.random.default_rng(505)
    for i in range(300):
        gs = random_gate_list(rng)
        want = base.verdict_pre_lockbox(copy.deepcopy(gs))
        got = must_not_raise("verdict_pre_lockbox", impl.verdict_pre_lockbox, copy.deepcopy(gs))
        assert got == want, f"gate list {i} ({[(g['gate'], g['passed']) for g in gs]}): {got} against {want}"


@case
def fund_lockbox_is_unchanged(impl):
    base = ref.base_gates()
    rng = np.random.default_rng(606)
    for i in range(200):
        ev, dd = random_lockbox_ev(rng)
        want = base.lockbox(copy.deepcopy(ev), dd)
        got = must_not_raise("lockbox", impl.lockbox, copy.deepcopy(ev), dd)
        assert got == want, f"lockbox ev {i}: {got} against {want}"


# ================================================================================================= the gate cases, run
@pytest.mark.parametrize("name", list(GATE_CASES))
def test_spec_case_on_qlab_gates(name):
    GATE_CASES[name](gates)


@pytest.mark.parametrize("name", list(GATE_CASES))
def test_spec_case_on_the_reference(name):
    GATE_CASES[name](ref.StockGatesReference())


def first_failing_case(impl, cases: dict):
    for name, fn in cases.items():
        try:
            fn(impl)
        except AssertionError as exc:
            return name, exc
    return None, None


@pytest.mark.parametrize("mutant", ref.GATE_MUTANTS, ids=lambda m: m.__name__)
def test_every_gate_mutant_is_caught(mutant):
    name, _ = first_failing_case(mutant(), GATE_CASES)
    assert name is not None, f"no spec case catches the mutant {mutant.__name__}: {mutant.__doc__}"


def test_there_are_enough_gate_mutants():
    assert len(ref.GATE_MUTANTS) >= 15 and len(set(ref.GATE_MUTANTS)) == len(ref.GATE_MUTANTS)


# ====================================================================================================== the gates file
def _top_level(src: str) -> dict:
    out = {}
    for node in ast.parse(src).body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out[node.name] = ast.get_source_segment(src, node)
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    out[target.id] = ast.get_source_segment(src, node)
    return out


def test_fund_functions_and_constants_keep_their_text():
    """SPEC section 1: the fund functions and every existing constant keep their text exactly."""
    old = _top_level(ref.base_source())
    new = _top_level(Path(gates.__file__).read_text())
    names = ["pre_lockbox", "verdict_pre_lockbox", "lockbox", "_g", "_num"] + [n for n in old if n.isupper()]
    changed = [n for n in names if new.get(n) != old[n]]
    assert not changed, f"changed since {ref.BASE_SHA[:7]}: {changed}"


def test_the_gates_file_only_gains_lines():
    """SPEC section 1: `git diff` of qlab/research/gates.py (against the base commit) shows added lines only."""
    out = subprocess.run(["git", "-C", str(ROOT), "diff", "--no-color", "--no-ext-diff", "--minimal", "-U0",
                          ref.BASE_SHA, "--", ref.GATES_PATH], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    removed = [ln for ln in out.stdout.splitlines() if ln.startswith("-") and not ln.startswith("---")]
    assert not removed, f"lines removed or changed since {ref.BASE_SHA[:7]}: {removed[:10]}"


# ===================================================================================================== section 2: cards
CARD_TEXT = """---
id: H990
title: a card made up for a test
family: test_family
status: CARD
novelty: none
strategy: some_rule
params: {{}}
'null': {kind}
t_hurdle: 2.0
new_family: {{reason: made up for a test, checked_by: the test}}
power: {{checked_on: '2026-12-16', sims: 200, p_all: 0.9, verdict: judgeable, source: made up, edge_annual: 0.05,
        sharpe_annual: 1.0}}
---
A made-up card.
"""


def write_card(tmp_path, kind: str) -> Path:
    path = tmp_path / "H990-made-up.md"
    path.write_text(CARD_TEXT.format(kind=kind))
    return path


def test_null_kinds_gain_stock_swap():
    assert "stock_swap" in cards.NULL_KINDS, sorted(cards.NULL_KINDS)


def test_null_kinds_keep_every_old_kind_and_gain_nothing_else():
    assert OLD_NULL_KINDS <= set(cards.NULL_KINDS), sorted(cards.NULL_KINDS)
    assert set(cards.NULL_KINDS) - OLD_NULL_KINDS <= {"stock_swap"}, sorted(cards.NULL_KINDS)


def test_a_card_naming_the_stock_swap_twin_parses(tmp_path):
    assert cards.parse(write_card(tmp_path, "stock_swap")).meta["null"] == "stock_swap"


@pytest.mark.parametrize("kind", sorted(OLD_NULL_KINDS))
def test_cards_with_the_old_twin_kinds_still_parse(tmp_path, kind):
    assert cards.parse(write_card(tmp_path, kind)).meta["null"] == kind


@pytest.mark.parametrize("kind", ["stock-swap", "stockswap", "Stock_Swap", "swap", "bogus"])
def test_a_card_with_an_unknown_twin_is_still_refused(tmp_path, kind):
    with pytest.raises(ValueError, match="unknown coin-flip twin"):
        cards.parse(write_card(tmp_path, kind))


# ================================================================================================= section 3: promotion
STOCK_ID, FUND_ID, DAILY_ID = "HSG1", "HSG2", "HSG3"
TOP_200 = re.compile(r"(?i)\btop[\s-]?200\b")
NO_PATH = re.compile(r"(?i)\bno\s+promotion\s+path\b")
BOTS_TEXT = """# The bot list (a copy made for a test)
bots:
- id: keep_me_v1
  strategy: month_end_window
  params:
    symbol: TLT
    window: 3
    skip_last: 0
  stage: shadow
  capital_fraction: 0.2
"""


def _card_meta(hyp_id: str, engine_name: str | None) -> dict:
    meta = {"id": hyp_id, "title": "a card made up for a test", "family": "test_family", "status": "CARD",
            "novelty": "transplant", "t_hurdle": 2.0}
    if engine_name == "stocks":
        meta.update({"engine": "stocks", "strategy": "predicted_earnings_window",
                     "params": {"bar_minutes": 30, "lead_sessions": 5, "places": 40}, "null": "stock_swap",
                     "universe": "top200", "scored_pre_lockbox": ["2017-01-03", "2021-12-31"],
                     "scored_lockbox": ["2022-01-03", "2026-11-27"], "replication_universe": "ranks201-400",
                     "benchmarks": ["SPY"]})
    else:
        meta.update({"strategy": "month_end_window", "params": {"symbol": "TLT", "window": 3, "skip_last": 0},
                     "null": "shift", "benchmarks": ["TLT"]})
        if engine_name is not None:
            meta["engine"] = engine_name
    return meta


@pytest.fixture()
def promo(tmp_path, monkeypatch):
    """A temporary ledger, bot list and audit folder; cards.find knows three made-up cards: a stock card, a fund
    card with no engine field and a fund card with engine: daily."""
    var = tmp_path / "var"
    monkeypatch.setattr(config, "DB_PATH", var / "lab.db")
    monkeypatch.setattr(config, "VAR", var)
    monkeypatch.setattr(config, "LOGS", var / "logs")
    audits = tmp_path / "audits"
    audits.mkdir()
    monkeypatch.setattr(promote, "AUDITS", audits)
    bots = tmp_path / "bots.yaml"
    bots.write_text(BOTS_TEXT)
    monkeypatch.setattr(promote, "BOTS_FILE", bots)
    made = {}
    for hyp_id, engine_name in ((STOCK_ID, "stocks"), (FUND_ID, None), (DAILY_ID, "daily")):
        path = tmp_path / f"{hyp_id}-made-up.md"
        path.write_text(f"---\nid: {hyp_id}\n---\nA made-up card.\n")
        made[hyp_id] = cards.Card(path, _card_meta(hyp_id, engine_name), "A made-up card.")

    def find(hyp_id):
        if hyp_id in made:
            return made[hyp_id]
        raise KeyError(f"no card with id {hyp_id}")
    monkeypatch.setattr(cards, "find", find)
    con = ledger.connect()
    con.close()
    return SimpleNamespace(tmp=tmp_path, bots=bots, audits=audits, cards=made)


def set_ledger(hyp_id: str, status: str | None, verdicts=(), stage: str = "replication") -> None:
    con = ledger.connect()
    if status is not None:
        if ledger.get_status(con, hyp_id) is None:
            ledger.upsert_hypothesis(con, hyp_id, "made up", "test_family", f"research/hypotheses/{hyp_id}.md",
                                     status=status)
        else:
            ledger.set_status(con, hyp_id, status, "set by a test")
    for verdict in verdicts:
        ledger.record_verdict(con, hyp_id, stage, verdict,
                              [{"gate": "R1", "name": "made up", "passed": verdict == "PASSED_REPLICATION",
                                "value": "", "need": "", "note": ""}])
    con.close()


def ledger_rows() -> dict:
    con = sqlite3.connect(config.DB_PATH)
    out = {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
           for t in ("hypotheses", "status_history", "trials", "lockbox_access", "verdicts")}
    out["statuses"] = con.execute("SELECT id, status FROM hypotheses ORDER BY id").fetchall()
    con.close()
    return out


def refused(hyp_id: str, promo) -> str:
    before_rows, before_bots = ledger_rows(), promo.bots.read_bytes()
    with pytest.raises(runner.PipelineError) as exc:
        promote.promote(hyp_id)
    assert promo.bots.read_bytes() == before_bots, "a refused promotion wrote to the bot list"
    assert ledger_rows() == before_rows, "a refused promotion wrote to the ledger"
    return str(exc.value)


@pytest.mark.parametrize("status,verdicts", [
    (None, []),
    (None, ["PASSED_REPLICATION"]),
    ("CARD", []),
    ("PASSED_LOCKBOX", []),
    ("PASSED_LOCKBOX", ["PASSED_REPLICATION"]),
    ("PASSED_REPLICATION", []),
    ("PASSED_REPLICATION", ["FAILED_REPLICATION"]),
    ("PASSED_REPLICATION", ["PASSED_REPLICATION", "FAILED_REPLICATION"]),
    ("FAILED_REPLICATION", ["FAILED_REPLICATION"]),
], ids=lambda x: "-".join(x) if isinstance(x, list) else str(x))
def test_a_stock_card_is_never_promoted_on_the_top_200_alone(promo, status, verdicts):
    set_ledger(STOCK_ID, status, verdicts)
    msg = refused(STOCK_ID, promo)
    assert TOP_200.search(msg), f"the refusal should say a stock card is never promoted on the top 200 alone: {msg!r}"


def test_a_passed_replication_verdict_at_another_stage_does_not_count(promo):
    set_ledger(STOCK_ID, "PASSED_REPLICATION", ["PASSED_REPLICATION"], stage="lockbox")
    msg = refused(STOCK_ID, promo)
    assert TOP_200.search(msg), msg


@pytest.mark.parametrize("verdicts", [["PASSED_REPLICATION"], ["FAILED_REPLICATION", "PASSED_REPLICATION"]],
                         ids=lambda x: "-".join(x))
def test_a_stock_card_that_passed_its_replication_still_has_no_promotion_path(promo, verdicts):
    set_ledger(STOCK_ID, "PASSED_REPLICATION", verdicts)
    msg = refused(STOCK_ID, promo)
    assert NO_PATH.search(msg), f"the refusal should say a stock card has no promotion path yet: {msg!r}"
    con = ledger.connect()
    assert ledger.get_status(con, STOCK_ID) == "PASSED_REPLICATION"
    con.close()


def test_the_two_stock_refusals_say_different_things(promo):
    set_ledger(STOCK_ID, "PASSED_LOCKBOX", [])
    first = refused(STOCK_ID, promo)
    set_ledger(STOCK_ID, "PASSED_REPLICATION", ["PASSED_REPLICATION"])
    second = refused(STOCK_ID, promo)
    assert first != second and TOP_200.search(first) and NO_PATH.search(second), (first, second)


@pytest.mark.parametrize("hyp_id", [FUND_ID, DAILY_ID])
def test_fund_cards_are_refused_as_before(promo, hyp_id):
    set_ledger(hyp_id, "PASSED_PRE_LOCKBOX")
    assert "only PASSED_LOCKBOX can be promoted" in refused(hyp_id, promo)
    set_ledger(hyp_id, "PASSED_REPLICATION", ["PASSED_REPLICATION"])          # the replication rule is for stocks
    assert "only PASSED_LOCKBOX can be promoted" in refused(hyp_id, promo)
    set_ledger(hyp_id, "PASSED_LOCKBOX")
    assert "no clean-room audit mentions it" in refused(hyp_id, promo)


def test_a_fund_card_is_still_promoted_as_before(promo, monkeypatch):
    """The whole fund path, on made-up files: audit, red-team memo, pre-lockbox report, card; the bot list gains the
    bot and its coin-flip twin and the ledger says SHADOW."""
    tmp = promo.tmp
    monkeypatch.setattr(config, "ROOT", tmp)
    monkeypatch.setattr(config, "RESEARCH", tmp / "research")
    card = promo.cards[DAILY_ID]
    (promo.audits / "batch9_cleanroom.md").write_text(f"# Clean-room audit\n\n{DAILY_ID}: reproduced.\n")
    (promo.audits / f"{DAILY_ID}-redteam.md").write_text("# Red team\n\nVerdict: FRAGILE but standing.\n")
    report = tmp / "research" / "reports" / DAILY_ID
    report.mkdir(parents=True)
    (report / "prelock.json").write_text(
        '{"card_sha": "%s", "evidence": {"drawdown_1y": {"p50": 0.03, "p95": 0.061, "p99": 0.083}}}' % card.sha())
    set_ledger(DAILY_ID, "PASSED_LOCKBOX")
    added = promote.promote(DAILY_ID, capital_fraction=0.2)
    assert [e["stage"] for e in added] == ["shadow", "control"]
    listed = yaml.safe_load(promo.bots.read_text())["bots"]
    assert [b["id"] for b in listed] == ["keep_me_v1"] + [e["id"] for e in added]
    assert promo.bots.read_text().startswith("# The bot list (a copy made for a test)")
    con = ledger.connect()
    assert ledger.get_status(con, DAILY_ID) == "SHADOW"
    con.close()


# ========================================================================================== section 5: the no-edge rule
def complete_trades(panel):
    """n and vw follow c, so that a bar with a trade has a price, a VWAP, a volume and a trade count, and a bar
    without one has none (reading S14)."""
    has = np.isfinite(panel.c)
    panel.n = np.where(has, 7.0, 0.0)
    panel.vw = np.where(has, panel.c, NAN)
    return panel


def shuffled_names(rng, n: int) -> list[str]:
    names = [f"S{i:02d}" for i in range(n)]
    return [names[i] for i in rng.permutation(n)]                # the column order is not the name order


def random_returns(m: Market, rng) -> None:
    D, K = m.D, m.K
    m.nt[:] = rng.normal(0, 0.006, (D, K))
    m.u[:] = rng.normal(0, 0.010, (D, K))
    m.w[:] = rng.normal(0, 0.003, (D, K))


@functools.lru_cache(maxsize=None)
def busy_panel():
    """160 sessions from 2017-05-01, 14 keys: a random 15% of key-sessions out of the universe (and one key out for
    a month), 12% with no trade by 15:30 but a trade in the last bar, a two-session halt, random ranks and sectors.
    Sessions 44 and 145 (2017-07-03 and 2017-11-24) are early closes, with half the keys trading only in the last
    bar (12:30 to 13:00), after the decision's cut (reading S14)."""
    rng = np.random.default_rng(71)
    m = Market(shuffled_names(rng, 14), 160, start="2017-05-01")
    random_returns(m, rng)
    m.U = (rng.random((m.D, m.K)) >= 0.15).astype(float)
    m.U[20:41, 0] = 0.0
    m.no_trade = rng.random((m.D, m.K)) < 0.12
    early = np.flatnonzero(m.n_bars < 13)
    assert list(early) == [44, 145], early
    m.no_trade[early] = rng.random((len(early), m.K)) < 0.5
    m.halted[50:52, 1] = True
    m.sector[:] = rng.integers(0, 9, m.K)[None, :]
    panel = complete_trades(m.panel())
    panel.rank = np.where(rng.random((m.D, m.K)) < 0.9, rng.integers(1, 201, (m.D, m.K)), NAN).astype(float)
    return panel


@functools.lru_cache(maxsize=None)
def sparse_panel():
    """700 sessions, 60 keys, every key trading every session but in the universe only on sessions d with
    (d + k) % 6 == 0: 10 candidates a session, and a key bought on its session cannot be a candidate again before it
    is sold (holdings are at most 5 sessions here), so each run of held nights is one window (reading S15)."""
    rng = np.random.default_rng(72)
    m = Market(shuffled_names(rng, 60), 700)
    random_returns(m, rng)
    d, k = np.arange(m.D)[:, None], np.arange(m.K)[None, :]
    m.U = (((d + k) % 6) == 0).astype(float)
    return complete_trades(m.panel())


def traded_by_1530(panel) -> np.ndarray:
    cb = np.asarray(panel.close_bars())
    by = np.arange(panel.c.shape[1])[None, :] < cb[:, None]
    return (np.isfinite(panel.c) & by[:, :, None]).any(axis=1)


def rw_weights(rule, panel):
    W, N = must_not_raise("RandomStockWindows.weights", rule.weights, panel.for_rules())
    W, N = np.asarray(W, dtype=float), np.asarray(N, dtype=float)
    assert W.shape == panel.o.shape and N.shape == panel.O.shape, (W.shape, N.shape)
    return W, N


def entries(N) -> list[tuple[int, int]]:
    """(session, column) of every purchase: held overnight from d but not from d - 1."""
    on = N > 1e-12
    first = on.copy()
    first[1:] &= ~on[:-1]
    return [(int(d), int(k)) for d, k in zip(*np.nonzero(first))]


def runs(N) -> list[tuple[int, int, int | None]]:
    """(column, first night, nights held) of every run of held nights; None when it is still open at the end."""
    D, K = N.shape
    out = []
    on = N > 1e-12
    for k in range(K):
        d = 0
        while d < D:
            if on[d, k]:
                e = d
                while e + 1 < D and on[e + 1, k]:
                    e += 1
                out.append((k, d, e - d + 1 if e + 1 < D else None))
                d = e + 1
            else:
                d += 1
    return out


def same(a, b) -> bool:
    return a.shape == b.shape and bool(np.allclose(a, b, rtol=0.0, atol=1e-12))


BUSY = {"seed": 5, "windows_per_year": 600, "hold_max": 5, "places": 10}
RW_CASES: dict = {}


def rw_case(fn):
    RW_CASES[fn.__name__] = fn
    return fn


@rw_case
def rw_weights_obey_the_engine_rules(cls):
    panel = busy_panel()
    W, N = rw_weights(cls(**BUSY), panel)
    must_not_raise("engine.checked", engine.checked, W, N, panel)
    assert N.sum() > 0, "the rule never holds anything on this panel: the test would prove nothing"
    nb = np.asarray(panel.n_bars)
    assert not W[0].any(), "held during the first session, before any close"
    for d in range(1, len(nb)):
        assert np.allclose(W[d, :nb[d]], N[d - 1][None, :], rtol=0, atol=1e-12), \
            f"session {d}: the bars do not hold what was held overnight (reading S17)"
        assert not W[d, nb[d]:].any(), f"session {d}: weight beyond the session's last bar"


@rw_case
def rw_enters_only_keys_in_the_universe_that_traded_by_1530(cls):
    panel = busy_panel()
    _, N = rw_weights(cls(**BUSY), panel)
    ok = (np.asarray(panel.U) == 1) & traded_by_1530(panel)
    bought = entries(N)
    assert len(bought) > 50, f"only {len(bought)} purchases: the test would prove little"
    bad = [(panel.days[d].date(), panel.keys[k], float(panel.U[d, k]), bool(traded_by_1530(panel)[d, k]))
           for d, k in bought if not ok[d, k]]
    assert not bad, f"bought keys out of the universe or with no trade by 15:30 (day, key, U, traded): {bad[:5]}"


@rw_case
def rw_holds_at_most_places_each_one_over_places(cls):
    panel = busy_panel()
    for params, fills in ((BUSY, False), ({"seed": 6, "windows_per_year": 600, "hold_max": 20, "places": 10}, True)):
        _, N = rw_weights(cls(**params), panel)
        size = 1.0 / params["places"]
        held = N > 1e-12
        assert np.allclose(N[held], size, rtol=0, atol=1e-12), f"holdings other than 1/{params['places']}"
        count = held.sum(axis=1)
        assert count.max() <= params["places"], f"{count.max()} holdings at once with {params['places']} places"
        if fills:
            assert (count == params["places"]).any(), "the places never fill: the test would prove little"


@rw_case
def rw_same_seed_same_weights_other_seed_other_weights(cls):
    panel = busy_panel()
    W1, N1 = rw_weights(cls(**BUSY), panel)
    W2, N2 = rw_weights(cls(**BUSY), panel)
    assert np.array_equal(W1, W2) and np.array_equal(N1, N2), "the same seed gave other weights"
    for other in (BUSY["seed"] + 1, 123456789):
        _, N3 = rw_weights(cls(**{**BUSY, "seed": other}), panel)
        assert not np.array_equal(N1, N3), f"seed {other} gave the same weights as seed {BUSY['seed']}"


@rw_case
def rw_early_sessions_do_not_change_when_the_panel_is_cut_shorter(cls):
    panel = busy_panel()
    W, N = rw_weights(cls(**BUSY), panel)
    for cut in (40, 97, 131, 159):
        Wc, Nc = rw_weights(cls(**BUSY), panel.slice_days(0, cut))
        assert same(Wc, W[:cut]), f"cut at {cut}: the bars of earlier sessions changed"
        assert same(Nc[:cut - 1], N[:cut - 1]), f"cut at {cut}: the nights of earlier sessions changed"


def with_other_prices(panel, seed: int):
    """Every price, return and volume changed; the universe, the trading flags (which bars have a trade), rank,
    sector, the corporate actions and the `known` flags kept."""
    rng = np.random.default_rng(seed)
    q = panel.copy()

    def scale(obj, name, lo=0.5, hi=1.5):
        a = getattr(obj, name)
        setattr(obj, name, a * rng.uniform(lo, hi, a.shape))
    for name in ("o", "h", "l", "c", "vw", "O", "H", "L", "C", "VW"):
        scale(q, name)
    for name in ("v", "n", "V"):
        scale(q, name, 0.5, 2.0)
    for name in ("night", "day"):
        a = getattr(q, name)
        setattr(q, name, np.where(np.isfinite(a), rng.normal(0, 0.05, a.shape), NAN))
    for fund in q.ref.values():
        for name in ("o", "h", "l", "c", "vw", "O", "C", "v"):
            scale(fund, name)
        for name in ("night", "day"):
            a = getattr(fund, name)
            setattr(fund, name, np.where(np.isfinite(a), rng.normal(0, 0.03, a.shape), NAN))
    q.aux["VIX"] = q.aux["VIX"] * rng.uniform(0.5, 1.5, q.aux["VIX"].shape)
    q.aux["rf"] = rng.uniform(0.0, 0.05, q.aux["rf"].shape)
    assert np.array_equal(np.isfinite(q.c), np.isfinite(panel.c)) and np.array_equal(q.v > 0, panel.v > 0)
    assert not np.allclose(np.nan_to_num(q.c), np.nan_to_num(panel.c))
    return q


@rw_case
def rw_prices_returns_and_volumes_do_not_matter(cls):
    panel = busy_panel()
    W, N = rw_weights(cls(**BUSY), panel)
    for seed in (1, 2):
        W2, N2 = rw_weights(cls(**BUSY), with_other_prices(panel, seed))
        assert same(N2, N) and same(W2, W), "the weights changed with the prices, returns or volumes"


@rw_case
def rw_rank_and_sector_do_not_matter(cls):
    panel = busy_panel()
    W, N = rw_weights(cls(**BUSY), panel)
    rng = np.random.default_rng(8)
    q = panel.copy()
    q.rank = np.where(rng.random(q.rank.shape) < 0.5, rng.integers(1, 201, q.rank.shape), NAN).astype(float)
    q.sector = rng.integers(-1, 9, q.sector.shape).astype(np.int64)
    W2, N2 = rw_weights(cls(**BUSY), q)
    assert same(N2, N) and same(W2, W), "the weights changed with rank or sector (candidates go by key name)"


def with_columns_permuted(panel, perm):
    q = panel.copy()
    for name in BAR_FIELDS:
        setattr(q, name, getattr(q, name)[:, :, perm])
    for name in KEY_FIELDS:
        setattr(q, name, getattr(q, name)[:, perm])
    q.keys = [panel.keys[i] for i in perm]
    q.known = {name: (v[:, perm] if v.ndim == 2 else v) for name, v in q.known.items()}
    return q


@rw_case
def rw_candidates_are_in_key_name_order(cls):
    panel = busy_panel()
    W, N = rw_weights(cls(**BUSY), panel)
    for seed in (3, 4):
        perm = np.random.default_rng(seed).permutation(len(panel.keys))
        q = with_columns_permuted(panel, perm)
        W2, N2 = rw_weights(cls(**BUSY), q)
        for j, name in enumerate(q.keys):
            k = panel.keys.index(name)
            assert same(N2[:, j], N[:, k]) and same(W2[:, :, j], W[:, :, k]), \
                f"{name} is held differently when the panel's columns are in another order"


@rw_case
def rw_windows_depend_on_position_not_date(cls):
    panel = busy_panel().slice_days(45, 145)                     # between the two early closes: all full days
    W, N = rw_weights(cls(**BUSY), panel)
    q = panel.copy()
    q.days = pd.DatetimeIndex(cal.sessions("2020-01-02", "2021-12-31")[:len(panel.days)])   # full days too
    assert (np.asarray(q.n_bars) == 13).all() and not any(cal.is_early_close(d) for d in q.days)
    W2, N2 = rw_weights(cls(**BUSY), q)
    assert same(N2, N) and same(W2, W), "the same panel on other dates gave other weights"


@rw_case
def rw_windows_start_at_windows_per_year_over_252_a_session(cls):
    """A Poisson count of windows a session with mean windows_per_year / 252: the total within 4.5 standard
    deviations (plus 1% for windows the panel's end or a full session could swallow), and the per-session counts
    as dispersed as a Poisson count's (variance about equal to the mean)."""
    panel = sparse_panel()
    for wpy in (60, 252, 600):
        counts = []
        for seed in (11, 12, 13, 14):
            _, N = rw_weights(cls(seed=seed, windows_per_year=wpy, hold_max=5, places=40), panel)
            per_session = np.zeros(len(panel.days))
            for _, d, _ in runs(N):
                per_session[d] += 1
            counts.append(per_session)
        counts = np.concatenate(counts)
        expected = len(counts) * wpy / 252.0
        ratio = counts.sum() / expected
        assert abs(ratio - 1.0) <= 4.5 / math.sqrt(expected) + 0.01, \
            f"{counts.sum():.0f} windows in {len(counts)} sessions at {wpy} a year: {ratio:.3f} x the expected"
        dispersion = counts.var(ddof=1) / counts.mean()
        assert 0.85 <= dispersion <= 1.15, f"at {wpy} a year the counts a session have variance/mean " \
                                           f"{dispersion:.3f}; a Poisson count has 1"


@rw_case
def rw_picks_are_uniform_over_the_candidates_in_name_order(cls):
    """floor(u x n) with u uniform in [0, 1): on sessions where one window starts, the position of the key bought
    among that session's ten candidates, in key-name order, is uniform."""
    panel = sparse_panel()
    in_universe = np.asarray(panel.U) == 1
    positions = []
    for seed in (31, 32, 33, 34):
        _, N = rw_weights(cls(seed=seed, windows_per_year=252, hold_max=5, places=40), panel)
        bought: dict = {}
        for d, k in entries(N):
            bought.setdefault(d, []).append(k)
        for d, ks in bought.items():
            if len(ks) == 1:
                cand = sorted(np.flatnonzero(in_universe[d]).tolist(), key=lambda j: panel.keys[j])
                assert len(cand) == 10 and ks[0] in cand, (d, ks, cand)
                positions.append(cand.index(ks[0]))
    assert len(positions) > 800, len(positions)
    shares = np.bincount(positions, minlength=10) / len(positions)
    assert shares.min() >= 0.05 and shares.max() <= 0.15, f"shares of positions 0..9: {np.round(shares, 3)}"


@rw_case
def rw_holding_lengths_are_1_to_hold_max(cls):
    panel = sparse_panel()
    lengths = []
    for seed in (21, 22, 23):
        _, N = rw_weights(cls(seed=seed, windows_per_year=252, hold_max=5, places=40), panel)
        lengths += [n for _, _, n in runs(N) if n is not None]
    lengths = np.array(lengths)
    assert len(lengths) > 1000, len(lengths)
    assert lengths.min() >= 1 and lengths.max() <= 5, (lengths.min(), lengths.max())
    assert lengths.min() == 1 and lengths.max() == 5, "lengths 1 and hold_max should both occur (uniform 1..5)"
    assert 2.7 <= lengths.mean() <= 3.3, f"mean holding {lengths.mean():.3f}; uniform 1..5 gives 3"


@rw_case
def rw_passes_the_look_ahead_test(cls):
    panel = busy_panel()
    out = must_not_raise("leak.check", leak.check, cls(seed=9, windows_per_year=600, hold_max=4, places=10), panel,
                         6, 1, 1, 30, 5)
    assert out["ok"], out["failures"][:4]
    assert out["change_points_total"] > 0, "the rule never trades on this panel"


def noise_rule_class():
    return importlib.import_module("qlab.stocks.noise_rules").RandomStockWindows


@pytest.mark.parametrize("name", list(RW_CASES))
def test_random_stock_windows_case(name):
    RW_CASES[name](noise_rule_class())


@pytest.mark.parametrize("reading", ref.RW_READINGS, ids=lambda c: c.__name__)
@pytest.mark.parametrize("name", list(RW_CASES))
def test_rw_case_on_the_reference_rule(name, reading):
    """The reference, and the readings of what the SPEC leaves open (S15), pass every RW case."""
    RW_CASES[name](reading)


@pytest.mark.parametrize("mutant", ref.RW_MUTANTS, ids=lambda m: m.__name__)
def test_every_rw_mutant_is_caught(mutant):
    name, _ = first_failing_case(mutant, RW_CASES)
    assert name is not None, f"no case catches the mutant {mutant.__name__}: {mutant.__doc__}"


def test_the_look_ahead_case_alone_catches_the_peeking_mutant():
    with pytest.raises(AssertionError):
        RW_CASES["rw_passes_the_look_ahead_test"](ref.RWPeeksAtTomorrow)


def test_random_stock_windows_is_a_stock_rule_no_card_or_bot_can_name():
    cls = noise_rule_class()
    assert issubclass(cls, StockStrategy)
    rule = cls(seed=1, windows_per_year=252, hold_max=5, places=20)
    assert set(rule.params) == {"seed", "windows_per_year", "hold_max", "places", "bar_minutes"}, rule.params
    assert rule.params["bar_minutes"] == 30 and int(rule.bar_minutes) == 30
    from qlab.stocks import rules as stock_rules
    from qlab.strategies import incubator
    for registry in (stock_rules.REGISTRY, stock_rules.BANK_RULES, incubator.REGISTRY):
        assert cls not in registry.values() and getattr(cls, "name", None) not in registry
    with pytest.raises(KeyError):
        stock_rules.make(cls.name, {})
    with pytest.raises(KeyError):
        incubator.make(cls.name, {})
