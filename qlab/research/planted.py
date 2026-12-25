"""The planted-edge test: how often do the gates turn a real edge away? PAPER research on made-up prices only.

The noise test (runner.noise_test) shows how often a rule with no edge gets through the gates. This is its mirror image,
asked for in docs/MASTER-PROMPT.md section 8: a rule really has an edge of a known size, and we count how often all the
gates together let it through. The plan, with the sizes and with what counts as good or bad, was committed before this
file existed: research/drafts/planted-edge/PLAN.md. Read it first; every number below is from it.

What it never does. It reads no price file (the exchange calendar is the only thing taken from the real world), it opens
no ledger, it counts no try and it changes no gate. `run` writes research/reports/planted_edge.json and .md and nothing
else; any setting but the official one writes under its own name.

How one simulation goes. A made-up fund is drawn on the real calendar (`market`). A rule that reads no price is placed at
random (`place`), the edge is put on the days it holds and taken from the days it does not (`plant`), so that the fund's
own long-run return stays the same, and the rule is scored as qlab.backtest.engine would score it. `judge` then hands the
figures to the lab's own gate functions (gates.pre_lockbox_funds, gates.verdict_pre_lockbox, gates.lockbox and
stats.benjamini_hochberg). The arithmetic is repeated here only because it has to run thousands of times;
tests/test_planted_edge.py compares it with runner.evaluate, figure by figure.
"""
from __future__ import annotations

import json
import math
import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from functools import lru_cache
from multiprocessing import get_context

import numpy as np
import pandas as pd

from .. import cal, config
from ..backtest import stats
from ..backtest.engine import CostModel
from . import cards, gates, ledger

PLAN = "research/drafts/planted-edge/PLAN.md"
NAME = "planted_edge"

# ------------------------------------------------------------------ the plan's numbers
SIZES = (0.0, 0.02, 0.05, 0.10)          # the planted edges, a year
SIMS, SEED = 1000, 0                     # the official setting
FIRST, LAST = "1993-02-01", "2026-12-24"
BOND_FIRST = "2002-07-30"                # where the lab's bond funds begin
PREMIUM, VOL, CASH = 0.06, 0.17, 0.02    # the made-up fund, a year: above cash, ups and downs, cash
NIGHT = 0.25                             # the night's part of a session's variance; the premium is split in half
SHOCK, CARRY, TAILS = 0.08, 0.90, 6      # calm and wild stretches (GARCH 1,1) and fat tails (Student t)
NEIGHBOURS, KEPT = 3, 0.75               # three neighbours, each with three quarters of the rule's trades
EARLIER = 6                              # the family's earlier tries, none with an edge (10 with the card's own four)
POST_FROM = "2013-01-01"                 # G6: the source's sample ended nine years before the lockbox
BATCH = 4                                # G10: the card and three ideas without an edge
N_TWINS = 2000                           # runner.N_TWINS_SHIFT
STOCK_NOISE, STOCK_COST, STOCK_TWINS = 0.06, 0.015, 500
STOCK_FROM = {"stock24": "1998-01-02", "stock5": "2017-01-03"}
GOOD, FAIR, POOR = 0.80, 0.50, 0.20      # the marks (the plan's table, and the line under which 5% a year is bad)
GAP = 0.20                               # over 20 points under the twin test alone: the gates, not the data
HELPS, ENOUGH = 0.20, 0.50               # the second question
MODEL_LIMIT = 0.10                       # plain prices may move the answer by at most 10 points
LIMIT = 0.05                             # without an edge at most 5% may get through, as in the noise test
UNMARKED = 0.02                          # the plan: no mark at 2% a year
OWN_RETURNS, AT = (0.0, 0.03, 0.09), 0.05    # an extra look, not in the plan: other values of PREMIUM, at 5% a year


@dataclass(frozen=True)
class Kind:
    name: str
    trades: int        # a year, about
    hold: int          # sessions in a row
    period: str        # each trade is placed at random inside its own quarter, month, half-month or week


KINDS = {"slow": Kind("Slow", 4, 30, "quarter"), "monthly": Kind("Monthly", 12, 5, "month"),
         "event": Kind("Event day", 24, 1, "half-month"), "weekly": Kind("Weekly", 50, 2, "week")}
SETTINGS = {"v1_new": ("v1", 3.0), "v1_known": ("v1", 2.0), "v2": ("v2", 3.0)}
SETTING_NAMES = {"v1_new": "gates v1, a new idea (hurdle 3)", "v1_known": "gates v1, an idea already in print (hurdle 2)",
                 "v2": "gates v2"}
MAIN = "v1_new"                          # 29 of the 44 cards were judged so
CODES = ("G0", "G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8", "G9", "G10")
STREAMS = {"slow": 1, "monthly": 2, "event": 3, "weekly": 4, "stock": 5, "plain": 6}    # one set of draws each


# ------------------------------------------------------------------ the calendar
@dataclass(frozen=True)
class Days:
    sessions: pd.DatetimeIndex
    year: np.ndarray
    pre: int                     # how many sessions lie before the lockbox

    def at(self, day: str) -> int:
        return int(self.sessions.searchsorted(pd.Timestamp(day)))


@lru_cache(maxsize=1)
def days() -> Days:
    s = cal.sessions(FIRST, LAST)
    return Days(s, s.year.to_numpy(), int(s.searchsorted(pd.Timestamp(config.LOCKBOX_START))))


@lru_cache(maxsize=None)
def periods(period: str) -> tuple[np.ndarray, np.ndarray]:
    """(first session, number of sessions) of each stretch that holds one trade."""
    s = days().sessions
    month = s.year.to_numpy() * 12 + s.month.to_numpy()
    if period == "quarter":
        key = s.year.to_numpy() * 4 + s.quarter.to_numpy()
    elif period == "month":
        key = month
    elif period == "half-month":
        at = cal.month_positions(s)
        key = month * 2 + (at["from_start"] * 2 > at["n"]).to_numpy()
    elif period == "week":
        key = (s - pd.to_timedelta(s.day_of_week, unit="D")).asi8
    else:
        raise ValueError(f"unknown period {period!r}")
    first = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    return first, np.diff(np.r_[first, len(s)])


def place(kind: Kind, u: np.ndarray) -> np.ndarray:
    """The sessions held: one trade in each period, `u` (0 to 1) saying where in it."""
    first, n = periods(kind.period)
    hold = np.minimum(kind.hold, n)
    start = first + np.floor(u * (n - hold + 1)).astype(int)
    step = np.zeros(len(days().sessions) + 1)
    step[start] += 1.0
    step[start + hold] -= 1.0
    return np.cumsum(step[:-1]) > 0.5


# ------------------------------------------------------------------ the made-up fund
def market(rng: np.random.Generator, plain: bool = False, premium: float = PREMIUM) -> tuple[np.ndarray, np.ndarray]:
    """One made-up fund: each session's night and day return above cash. plain: bell-curve moves of one size, without
    fat tails and without calm or wild stretches. premium: what the fund itself earns a year above cash; the moves are
    the same whatever it is."""
    n, v = len(days().sessions), VOL ** 2 / config.TRADING_DAYS
    if plain:
        z = rng.standard_normal((n, 2))
        size = np.full(n, v)
    else:
        z = rng.standard_t(TAILS, (n, 2)) * math.sqrt((TAILS - 2) / TAILS)
    zn, zd = z[:, 0] * math.sqrt(NIGHT), z[:, 1] * math.sqrt(1.0 - NIGHT)
    if not plain:
        size, now, base = np.empty(n), v, v * (1.0 - SHOCK - CARRY)
        both = ((zn + zd) ** 2).tolist()
        for t in range(n):
            size[t] = now
            now = base + (SHOCK * both[t] + CARRY) * now
    sd, half = np.sqrt(size), premium / config.TRADING_DAYS / 2.0
    return half + sd * zn, half + sd * zd


def plant(flags: np.ndarray, gross_annual: float) -> np.ndarray:
    """What each session's return gains or loses: `gross_annual` a year more for the rule that holds `flags`, taken
    from the days it does not hold, so that the fund's own average stays the same."""
    held, n = int(flags.sum()), len(flags)
    if not gross_annual or not held:
        return np.zeros(n)
    more = gross_annual * (n / config.TRADING_DAYS) / held
    less = more * held / (n - held) if held < n else 0.0
    return np.where(flags, more, -less)


# ------------------------------------------------------------------ scoring, as the engine does it
@dataclass
class Book:
    """One rule on one fund, in segments: weights, returns above cash and the cost paid at each auction."""
    wn: np.ndarray
    wd: np.ndarray
    xn: np.ndarray
    xd: np.ndarray
    cn: np.ndarray
    cd: np.ndarray

    def daily(self, times: float = 1.0) -> np.ndarray:
        return (1.0 + self.wn * self.xn - times * self.cn) * (1.0 + self.wd * self.xd - times * self.cd) - 1.0

    def cut(self, a: int, b: int) -> "Book":
        return Book(*(v[a:b] for v in (self.wn, self.wd, self.xn, self.xd, self.cn, self.cd)))


def book(flags: np.ndarray, xn: np.ndarray, xd: np.ndarray, side: float) -> Book:
    """The rule held on `flags`, from the first of the given sessions on. The first night has no return (there is no
    close before it): the engine holds nothing in it, and a twin that would hold it earns nothing there."""
    w = flags.astype(float)
    wn, xn = w.copy(), xn.copy()
    wn[0] = xn[0] = 0.0
    before = np.r_[0.0, w[:-1]]
    return Book(wn, w, xn, xd, np.abs(wn - before) * side, np.abs(w - wn) * side)


def trades(flags: np.ndarray) -> int:
    return int(np.count_nonzero(flags & ~np.r_[False, flags[:-1]]))


def shift_twins(b: Book, seed: int = 3, n: int = N_TWINS) -> dict:
    """stats.shift_twins for a book, every shift at once: the same shifts from the same seed, the same p-value."""
    T, least = len(b.wn), 5
    if T < 4 * least or (np.ptp(b.wn[1:]) < 1e-12 and np.ptp(b.wd[1:]) < 1e-12):
        return {"applicable": False, "p_value": float("nan"), "percentile": float("nan")}
    f = np.fft.rfft
    sums = np.fft.irfft(np.conj(f(b.wn)) * f(b.xn) + np.conj(f(b.wd)) * f(b.xd), T)      # by how far it is shifted
    cost = (b.cn.sum() + b.cd.sum()) / (2 * T)
    actual = float((b.wn * b.xn).sum() + (b.wd * b.xd).sum()) / (2 * T) - cost
    null = sums[np.random.default_rng(seed).integers(least, T - least, size=n)] / (2 * T) - cost
    return {"applicable": True, "p_value": float((1 + (null >= actual).sum()) / (1 + n)),
            "percentile": float((null < actual).mean() * 100.0)}


def max_drawdown(x: np.ndarray) -> float:
    eq = np.cumprod(1.0 + x)
    return float((1.0 - eq / np.maximum.accumulate(eq)).max())


def sr_daily(x: np.ndarray) -> float:
    sd = x.std(ddof=1)
    return float(x.mean() / sd) if sd > 0 else 0.0


def facts(x: np.ndarray, year: np.ndarray, n_trades: int) -> dict:
    """The figures of metrics.summarize that a gate reads."""
    first = np.flatnonzero(np.r_[True, year[1:] != year[:-1]])
    by_year = np.multiply.reduceat(1.0 + x, first) - 1.0
    active, total = by_year[by_year != 0], float(by_year.sum())
    return {"trades": n_trades, "years": round(len(x) / config.TRADING_DAYS, 2),
            "mean_excess_annual": float(x.mean() * config.TRADING_DAYS), "t_hac": stats.hac_tstat(x),
            "share_positive_years": float((active > 0).mean()) if len(active) else float("nan"),
            "top_year_share_of_pnl": float(by_year.max() / total) if total > 0 else float("nan")}


# ------------------------------------------------------------------ the gates
def judge(x: np.ndarray, *, year: np.ndarray, doubled: float, bench: np.ndarray, neighbours: list[np.ndarray],
          earlier: list[np.ndarray], twins: dict, n_trades: int, halves: int, post: int, others: np.ndarray,
          stock: bool = False) -> dict:
    """Every gate before the lockbox for one rule: {setting: the gates it failed}. x is its daily return after costs
    above cash; `doubled` its daily mean at double costs; `halves` where G5's second stretch starts and `post` where
    the time after the source's sample starts (positions in x); `others` the p-values of the batch's other ideas.
    stock: G1 as the stock gates read it (gates._stock_g1: no years condition). Their G5 asks for two stretches fixed
    by date, which is what `halves` gives."""
    y = config.TRADING_DAYS
    m = facts(x, year, n_trades)
    family = [sr_daily(v) for v in (x, *neighbours, *earlier)]
    d = stats.dsr(x, len(family), family)
    ev = {"leak": {"ok": True, "dates_tested": 0, "failures": []}, "metrics": m,
          "twins": {**twins, "kind": "made-up"}, "cost_stress": {"mean_excess_annual": float(doubled * y)},
          "slices": {"development": {"mean_excess_annual": float(x[:halves].mean() * y)},
                     "validation": {"mean_excess_annual": float(x[halves:].mean() * y)},
                     "post_publication": {"mean_excess_annual": float(x[post:].mean() * y)}},
          "neighbours": [{"label": f"neighbour {i + 1}", "mean_excess_annual": float(v.mean() * y)}
                         for i, v in enumerate(neighbours)],
          "alpha": stats.alpha_regression(x, bench),
          "dsr": {"family": d, "n_family": len(family), "lab": d, "n_lab": len(family)}}
    p = twins["p_value"] if np.isfinite(twins["p_value"]) else 1.0
    in_batch = stats.benjamini_hochberg([p, *others])[0] <= gates.FDR_Q
    out = {}
    for name, (version, hurdle) in SETTINGS.items():
        got = gates.pre_lockbox_funds(ev, hurdle, version)
        if stock:
            got = [{**g, "passed": n_trades >= gates.MIN_TRADES} if g["gate"] == "G1" else g for g in got]
        out[name] = [*gates.verdict_pre_lockbox(got)[1], *([] if in_batch else ["G10"])]
    # two extra looks at G9, not in the plan: if its spread left out the card's own tries (added after the first run),
    # and for a card that is the first of its family (added after the review)
    own = family[:1 + len(neighbours)]
    alone = stats.dsr(x, len(family), family[len(own):]) >= gates.DSR_MIN
    first = stats.dsr(x, len(own), own) >= gates.DSR_MIN
    return {"failed": out, "mean": m["mean_excess_annual"], "drawdown": max_drawdown(x), "g9_without_own": bool(alone),
            "g9_first": bool(first)}


def _lockbox(b: Book, before: float) -> bool:
    """The one look at 2022 on, as runner.run_lockbox takes it: the same run, cut at the lockbox."""
    cut = b.cut(days().pre, len(b.wn))
    x = cut.daily()
    ev = {"metrics": {"mean_excess_annual": float(x.mean() * config.TRADING_DAYS), "t_hac": stats.hac_tstat(x),
                      "years": round(len(x) / config.TRADING_DAYS, 2), "max_drawdown": max_drawdown(x)},
          "twins": shift_twins(cut)}
    return all(g["passed"] for g in gates.lockbox(ev, before))


# ------------------------------------------------------------------ one simulation
def fund_once(kind: Kind, rng: np.random.Generator, sizes, windows: dict[str, str], plain: bool = False,
              premium: float = PREMIUM) -> dict:
    """One made-up fund and one rule of this kind on it, with each size of edge planted: {(window, size): judged}.
    The six earlier tries are judged where nothing was planted for them. On the planted prices they would hold part of
    the edge: a trade placed at random in its quarter covers the middle more often than the ends, so slow rules share
    more days than chance would have it (until the review of 2026-12-25 they were judged there, and too much got
    through)."""
    d, side = days(), CostModel().side_cost("a fund")
    xn, xd = market(rng, plain, premium)
    n_periods = len(periods(kind.period)[0])
    u = rng.random(n_periods)
    flags = place(kind, u)
    near = [place(kind, np.where(rng.random(n_periods) < KEPT, u, rng.random(n_periods))) for _ in range(NEIGHBOURS)]
    past = [place(kind, rng.random(n_periods)) for _ in range(EARLIER)]
    others = rng.random(BATCH - 1)
    own = book(flags, xn, xd, side)
    cost = float((own.cn + own.cd).sum()) / (len(xn) / config.TRADING_DAYS)
    out = {}
    for size in sizes:
        add = plant(flags, size + cost) / 2.0 if size else 0.0          # half on the night, half on the day
        pn, pd_ = xn + add, xd + add
        for window, start in windows.items():
            a, b = d.at(start), d.pre
            cut = lambda f: book(f[a:b], pn[a:b], pd_[a:b], side)        # noqa: E731, B023 - used at once
            rule = cut(flags)
            fund = Book(np.r_[0.0, np.ones(b - a - 1)], np.ones(b - a), pn[a:b], pd_[a:b], np.zeros(b - a),
                        np.zeros(b - a))
            got = judge(rule.daily(), year=d.year[a:b], doubled=rule.daily(gates.COST_STRESS).mean(),
                        bench=fund.daily(), neighbours=[cut(f).daily() for f in near],
                        earlier=[book(f[a:b], xn[a:b], xd[a:b], side).daily() for f in past], twins=shift_twins(rule),
                        n_trades=trades(flags[a:b]), halves=d.at(config.DISCOVERY_END) + 1 - a,
                        post=d.at(POST_FROM) - a, others=others)
            if a == 0:
                got["lockbox"] = _lockbox(book(flags, pn, pd_, side), got["drawdown"])
            out[(window, size)] = got
    return out


def stock_once(rng: np.random.Generator, sizes) -> dict:
    """One made-up market and one rule that always holds 20 large stocks, judged on a long and on a short stretch."""
    d, y = days(), config.TRADING_DAYS
    xn, xd = market(rng)
    n = len(xn)
    split = (math.sqrt(NIGHT), math.sqrt(1.0 - NIGHT))
    sd = STOCK_NOISE / math.sqrt(y)
    own = rng.standard_normal((n, 2)) * sd
    near = [KEPT * own + math.sqrt(1.0 - KEPT ** 2) * sd * rng.standard_normal((n, 2)) for _ in range(NEIGHBOURS)]
    past = [rng.standard_normal((n, 2)) * sd for _ in range(EARLIER)]
    twin_draws, others = rng.standard_normal(STOCK_TWINS), rng.random(BATCH - 1)
    out = {}
    for size in sizes:
        gross = size + STOCK_COST if size else 0.0
        for window, start in STOCK_FROM.items():
            a, b = d.at(start), d.pre
            years = (b - a) / y
            # the stock gates fix 2017 to 2021's two stretches by date; no ruling covers the longer file: halves
            second = d.at(gates.stock_halves(start)[1][0]) - a if window == "stock5" else (b - a) // 2

            def daily(noise, edge, times=1.0):
                night = xn[a:b] + noise[a:b, 0] * split[0] + edge / y / 2.0
                day = xd[a:b] + noise[a:b, 1] * split[1] + edge / y / 2.0 - times * STOCK_COST / y
                return (1.0 + night) * (1.0 + day) - 1.0

            picks = float((own[a:b] * split).sum(axis=1).mean() * y) + gross        # its own part, a year
            null = twin_draws * STOCK_NOISE / math.sqrt(years)                      # the same of 500 other books
            tw = {"applicable": True, "p_value": float((1 + (null >= picks).sum()) / (1 + STOCK_TWINS)),
                  "percentile": float((null < picks).mean() * 100.0)}
            out[(window, size)] = judge(
                daily(own, gross), year=d.year[a:b], doubled=daily(own, gross, gates.COST_STRESS).mean(),
                bench=(1.0 + xn[a:b]) * (1.0 + xd[a:b]) - 1.0, neighbours=[daily(v, KEPT * gross) for v in near],
                earlier=[daily(v, 0.0) for v in past], twins=tw, n_trades=int(50 * years), halves=second,
                post=max(0, d.at(POST_FROM) - a), others=others, stock=True)
    return out


def _part(job: tuple) -> list[tuple]:
    """Simulations first to last of one group, as (window, size, failed gates by setting, lockbox, the two extra looks at
    G9) rows. A group "slow@0.03" is the slow rule on the same markets, with a fund that earns 3% a year above cash."""
    group, seed, first, last, sizes = job
    name, _, premium = group.partition("@")
    rows = []
    for i in range(first, last):
        rng = np.random.default_rng([int(seed), STREAMS[name], i])
        if group == "stock":
            got = stock_once(rng, sizes)
        elif group == "plain":
            got = fund_once(KINDS["monthly"], rng, sizes, {"plain": FIRST}, plain=True)
        elif premium:
            got = fund_once(KINDS[name], rng, sizes, {group: FIRST}, premium=float(premium))
        else:
            windows = {group: FIRST, **({"bond": BOND_FIRST} if group == "monthly" else {})}
            got = fund_once(KINDS[group], rng, sizes, windows)
        rows += [(window, size, one["failed"], one.get("lockbox"), one["g9_without_own"], one["g9_first"])
                 for (window, size), one in got.items()]
    return rows


# ------------------------------------------------------------------ counting and marking
def count(rows: list[tuple]) -> dict:
    """{window: {size: the counts}}."""
    out: dict = {}
    for window, size, failed, lockbox, alone, first in rows:
        c = out.setdefault(window, {}).setdefault(size, {
            "n": 0, "through": {s: 0 for s in SETTINGS}, "passed": {s: {g: 0 for g in CODES} for s in SETTINGS},
            "only": {s: {} for s in SETTINGS}, "lockbox": {s: 0 for s in SETTINGS}, "g9_without_own": 0, "g9_first": 0})
        c["n"] += 1
        c["g9_without_own"] += bool(alone)
        c["g9_first"] += bool(first)
        for s in SETTINGS:
            bad = failed[s]
            c["through"][s] += not bad
            c["lockbox"][s] += bool(not bad and lockbox)
            for g in CODES:
                c["passed"][s][g] += g not in bad
            if len(bad) == 1:
                c["only"][s][bad[0]] = c["only"][s].get(bad[0], 0) + 1
    return out


def mark(share: float) -> str:
    return "good" if share >= GOOD else "fair" if share >= FAIR else "bad"


def whole(at10: float, at5: float) -> str:
    """The plan's mark for the gates as a whole, from the averages of the four kinds at 10% and at 5% a year."""
    if at10 >= GOOD and at5 >= FAIR:
        return "good"
    return "bad" if at10 < FAIR or at5 < POOR else "mixed"


def _share(counts: dict, window: str, size: float, setting: str = MAIN) -> float:
    c = counts[window][size]
    return c["through"][setting] / c["n"]


def _average(counts: dict, size: float, setting: str = MAIN, own: str = "") -> float:
    """The four kinds' average; own: "@0.03" for the markets where the fund itself earns 3% a year above cash."""
    return float(np.mean([_share(counts, k + own, size, setting) for k in KINDS]))


def _close(counts: dict, setting: str) -> bool:
    """Whether chance alone (two standard errors of an average of the four kinds) could move the mark of the whole."""
    def near(size, *lines):
        v = [_share(counts, k, size, setting) for k in KINDS]
        off = 2.0 * math.sqrt(sum(p * (1.0 - p) / counts[k][size]["n"] for p, k in zip(v, KINDS))) / len(v)
        return any(abs(float(np.mean(v)) - line) < off for line in lines)
    return near(0.05, FAIR, POOR) or near(0.10, GOOD, FAIR)


def conclude(counts: dict) -> dict:
    """What the plan says to read from the counts, for the sizes that were run."""
    sizes = sorted(counts["slow"])
    out: dict = {"average": {s: {str(z): _average(counts, z, s) for z in sizes} for s in SETTINGS}}
    if 0.0 in sizes:
        out["without_edge"] = {k: _share(counts, k, 0.0) for k in KINDS}
        out["check_ok"] = all(_share(counts, k, 0.0, s) <= LIMIT for k in KINDS for s in SETTINGS)
    if {0.05, 0.10} <= set(sizes):
        out["whole"] = {s: whole(_average(counts, 0.10, s), _average(counts, 0.05, s)) for s in SETTINGS}
        out["close"] = {s: _close(counts, s) for s in SETTINGS}
        gaps = {}
        for k in KINDS:
            for z in (z for z in sizes if z):
                c = counts[k][z]
                gap = round((c["passed"][MAIN]["G3"] - c["through"][MAIN]) / c["n"], 9)
                if gap > GAP:
                    least = sorted((g for g in CODES if g != "G3"), key=lambda g: c["passed"][MAIN][g])[:2]
                    gaps[f"{k} {z}"] = {"gap": gap, "least_passed": least}
        out["gates_not_data"] = gaps
        short, long = _share(counts, "stock5", 0.05), _share(counts, "stock24", 0.05)
        out["longer_stock_data"] = {"with_5_years": short, "with_24_years": long,
                                    "helps": round(long - short, 9) >= HELPS, "enough": long >= ENOUGH}
        moved = round(_share(counts, "plain", 0.05) - _share(counts, "monthly", 0.05), 9)
        out["plain_prices"] = {"moved": moved, "depends_on_the_model": abs(moved) > MODEL_LIMIT}
        out["own_return"] = {str(v): _average(counts, AT, MAIN, "" if v == PREMIUM else f"@{v}")
                             for v in sorted((PREMIUM, *OWN_RETURNS))}
    return out


# ------------------------------------------------------------------ the run
def run(sims: int = SIMS, seed: int = SEED, sizes=SIZES, workers: int = 3, folder=None) -> dict:
    """The planted-edge test. Writes <folder>/planted_edge.json and .md (research/reports by default); a setting other
    than the plan's writes under its own name."""
    sizes = tuple(float(s) for s in sizes)
    if not sizes or not all(0.0 <= s <= 1.0 for s in sizes):
        raise ValueError("sizes are fractions a year, 0.05 for 5%")
    if int(sims) < 1 or int(seed) < 0 or int(workers) < 1:
        raise ValueError("at least one simulation and one worker, and a seed of 0 or more")
    official = (int(sims), int(seed), sizes) == (SIMS, SEED, SIZES)
    step = max(1, math.ceil(int(sims) / (4 * int(workers))))
    extra = [f"{k}@{v}" for v in OWN_RETURNS for k in KINDS] if AT in sizes else []
    once = {"plain", *extra} if AT in sizes else set()             # these are for one figure only
    jobs = [(g, int(seed), a, min(a + step, int(sims)), (AT,) if g in once else sizes)
            for g in (*STREAMS, *extra) for a in range(0, int(sims), step)]
    if workers == 1:
        parts = [_part(j) for j in jobs]
    else:
        with ProcessPoolExecutor(int(workers), mp_context=get_context("spawn")) as pool:
            parts = list(pool.map(_part, jobs))
    counts = count([row for part in parts for row in part])
    d = days()
    years = {**{k: d.pre for k in KINDS}, "bond": d.pre - d.at(BOND_FIRST),
             **{k: d.pre - d.at(v) for k, v in STOCK_FROM.items()}, "plain": d.pre}
    r = {"test": "the planted-edge test: how often do the gates turn a real edge away?", "paper_trading": True,
         "plan": PLAN, "official": official, "run_at": ledger.now(), "code_sha": cards.code_sha(), "sims": int(sims),
         "seed": int(seed), "sizes": list(sizes), "main_setting": MAIN,
         "years_before_lockbox": {k: round(v / config.TRADING_DAYS, 1) for k, v in years.items()},
         "counts": {w: {str(z): c for z, c in by.items()} for w, by in counts.items()}, "read": conclude(counts)}
    where = folder or config.RESEARCH / "reports"
    where.mkdir(parents=True, exist_ok=True)
    r["name"] = NAME if official else f"{NAME}_n{int(sims)}_seed{int(seed)}_" + "-".join(f"{s * 100:g}" for s in sizes)
    for ending, text in ((".json", json.dumps(r, indent=1)), (".md", markdown(r))):
        part = where / f"{r['name']}{ending}.part"
        part.write_text(text)
        os.replace(part, where / f"{r['name']}{ending}")
    return r


# ------------------------------------------------------------------ the page
WHAT = {"G1": "enough history", "G2": "positive after costs, beyond chance", "G3": "beats its coin-flip twins",
        "G4": "survives doubled costs", "G5": "stable through time", "G6": "holds after the source's sample",
        "G7": "neighbours agree", "G8": "more than a stake in the market", "G9": "corrected for the number of tries",
        "G10": "corrected for the batch"}
ROWS = (("monthly", "Monthly rule on a stock fund"), ("bond", "The same rule on a bond fund's history"),
        ("stock5", "Stock rule on what the lab has (2017 to 2021)"), ("stock24", "The same stock rule on a file from 1998"))


def _pc(v: float) -> str:
    return f"{v:.0%}"


def markdown(r: dict) -> str:
    """The plain-words page."""
    c, read, sizes = r["counts"], r["read"], r["sizes"]
    real = [z for z in sizes if z]

    def share(window, z, setting=MAIN):
        one = c[window][str(z)]
        return one["through"][setting] / one["n"]

    L = ["# The planted-edge test", "",
         f"PAPER research on made-up prices. Run {r['run_at'][:16]} UTC, {r['sims']:,} made-up markets for each kind of "
         f"rule, seed {r['seed']}, code {r['code_sha']}. Plan, sizes and marks: `{r['plan']}`, committed first. No real "
         "price was read, no try was counted, no gate was changed.", ""]
    if not r["official"]:
        L += ["**Not the official run:** a trial setting. Its figures decide nothing.", ""]
    L += ["## How often a real edge gets through", "",
          f"Share that passes every gate before the lockbox (G0 to G10), {SETTING_NAMES[MAIN]}. In brackets: the share "
          f"that passes the twin test (G3) alone. The made-up fund itself earns {PREMIUM:.0%} a year above cash, with ups "
          f"and downs of {VOL:.0%} a year; how much hangs on that stands further down.", "",
          "| Kind of rule | Trades a year | In the market | " + " | ".join(
              "No edge" if not z else f"{z:.0%} a year" for z in sizes) + " |", "|---|---:|---:|" + "---:|" * len(sizes)]
    for k, kind in KINDS.items():
        held = place(kind, np.full(len(periods(kind.period)[0]), 0.5)).mean()
        cells = [f"{_pc(share(k, z))}{f' {mark(share(k, z))}' if z and z != UNMARKED else ''} "
                 f"({_pc(c[k][str(z)]['passed'][MAIN]['G3'] / c[k][str(z)]['n'])})" for z in sizes]
        L.append(f"| {kind.name} | {kind.trades} | {_pc(held)} | " + " | ".join(cells) + " |")
    L.append("| **Average** | | | " + " | ".join(f"**{read['average'][MAIN][str(z)]:.1%}**" for z in sizes) + " |")
    off = 200 * math.sqrt(0.25 / r["sims"])
    L += ["", f"Marks: good from {GOOD:.0%}, fair from {FAIR:.0%}, bad below; none at {UNMARKED:.0%} a year, where a low "
          f"figure says more about the data than about the gates. With {r['sims']:,} markets a figure near 50% is right "
          f"within about {off:.0f} points, the average of the four within about {off / 2:.1f}.", ""]
    if "check_ok" in read:
        L += [f"**The check on the test itself:** without an edge at most {LIMIT:.0%} may get through: "
              + ("ok." if read["check_ok"] else "NOT ok. The other figures are not used until this is explained."), ""]
    if "whole" in read:
        at = read["average"]
        word = {s: read["whole"][s] + (", but too close to a line to be sure" if read["close"][s] else "") for s in SETTINGS}
        L += [f"**The gates as a whole: {word[MAIN]}.** Good needs an average of {GOOD:.0%} at 10% a year (it is "
              f"{at[MAIN]['0.1']:.1%}) and of {FAIR:.0%} at 5% a year (it is {at[MAIN]['0.05']:.1%}). "
              + " ".join(f"{SETTING_NAMES[s][0].upper()}{SETTING_NAMES[s][1:]}: {word[s]} ({at[s]['0.1']:.1%} and "
                         f"{at[s]['0.05']:.1%})." for s in SETTINGS if s != MAIN), ""]
    L += ["## The same under the milder settings", "", "The average of the four kinds.", "",
          "| Setting | " + " | ".join("No edge" if not z else f"{z:.0%} a year" for z in sizes) + " |",
          "|---|" + "---:|" * len(sizes)]
    L += [f"| {SETTING_NAMES[s]} | " + " | ".join(f"{read['average'][s][str(z)]:.1%}" for z in sizes) + " |"
          for s in SETTINGS]
    L += ["", "## Which gate turns them away", "",
          f"Share that passes each gate, all four kinds together ({SETTING_NAMES[MAIN]}). In brackets: how often it was "
          "the only gate failed.", "",
          "| Gate | " + " | ".join("No edge" if not z else f"{z:.0%} a year" for z in sizes) + " |",
          "|---|" + "---:|" * len(sizes)]
    for g in CODES[1:]:
        cells = []
        for z in sizes:
            four = [c[k][str(z)] for k in KINDS]
            n = sum(o["n"] for o in four)
            cells.append(f"{_pc(sum(o['passed'][MAIN][g] for o in four) / n)} "
                         f"({_pc(sum(o['only'][MAIN].get(g, 0) for o in four) / n)})")
        L.append(f"| {g} {WHAT[g]} | " + " | ".join(cells) + " |")
    if "gates_not_data" in read:
        gaps = read["gates_not_data"]
        L += ["", f"**Data or gates?** The twin test alone is the most direct question the data can answer. Where all gates "
              f"together let through over {GAP * 100:.0f} points less than it, the extra gates turn the edge away, not the "
              "data."]
        for z in real:
            here = {k: gaps[f"{k} {z}"] for k in KINDS if f"{k} {z}" in gaps}
            worst = sorted({g["least_passed"][0] for g in here.values()})
            L.append(f"- At {z:.0%} a year: " + (", ".join(f"{KINDS[k].name.lower()} ({g['gap'] * 100:.0f} points)"
                                                           for k, g in here.items())
                                                 + f". The gate passed least: {' and '.join(worst)}." if here else
                                                 "nowhere."))
        L.append("\nIt is never the gates alone: more years of data carry more through the same gates (the table on longer "
                 "data, below).")
    four = {z: [c[k][str(z)] for k in KINDS] for z in sizes}
    n = {z: sum(o["n"] for o in four[z]) for z in sizes}
    L += ["", "**A closer look at G9 (added after the first run, not in the plan).** G9 asks whether a result beats the best "
          "of ten lucky tries. It reads how far luck can carry a try from the spread of the family's results, and the "
          "card's own four tries are part of that spread. So a rule that really works raises its own bar. The six earlier "
          "tries raise it too: the last row is a card that is the first of its family.", "",
          "| Share that passes G9 | " + " | ".join("No edge" if not z else f"{z:.0%} a year" for z in sizes) + " |",
          "|---|" + "---:|" * len(sizes),
          "| As it is | " + " | ".join(_pc(sum(o["passed"][MAIN]["G9"] for o in four[z]) / n[z]) for z in sizes) + " |",
          "| If the spread left out the card's own tries | "
          + " | ".join(_pc(sum(o["g9_without_own"] for o in four[z]) / n[z]) for z in sizes) + " |",
          "| If the card had no earlier tries | "
          + " | ".join(_pc(sum(o["g9_first"] for o in four[z]) / n[z]) for z in sizes) + " |", "",
          "That is a question for the owner, not a change, and no reason to reopen a rejected card."]
    L += ["", "## And then the lockbox", "",
          "Of those that got through the gates, the share that also passes its one look at 2022 to 2026 (all four kinds).",
          "", "| | " + " | ".join(f"{z:.0%} a year" for z in real) + " |", "|---|" + "---:|" * len(real)]
    for s in SETTINGS:
        cells = []
        for z in real:
            four = [c[k][str(z)] for k in KINDS]
            got, through = sum(o["lockbox"][s] for o in four), sum(o["through"][s] for o in four)
            cells.append(f"{_pc(got / through)} of {through:,}" if through else "none got there")
        L.append(f"| {SETTING_NAMES[s]} | " + " | ".join(cells) + " |")
    L += ["", "## Would longer data help?", "", f"Share through every gate before the lockbox, {SETTING_NAMES[MAIN]}; in "
          f"brackets with {SETTING_NAMES['v2']}.", "",
          "| Row | Years | " + " | ".join("No edge" if not z else f"{z:.0%} a year" for z in sizes) + " |",
          "|---|---:|" + "---:|" * len(sizes)]
    for w, name in ROWS:
        L.append(f"| {name} | {r['years_before_lockbox'][w]:g} | " + " | ".join(
            f"{_pc(share(w, z))} ({_pc(share(w, z, 'v2'))})" for z in sizes) + " |")
    if "longer_stock_data" in read:
        q = read["longer_stock_data"]
        L += ["", f"**Longer stock history {'helps' if q['helps'] else 'does not help enough to matter'}** at 5% a year: "
              f"{_pc(q['with_5_years'])} get through with 5 years, {_pc(q['with_24_years'])} with 24. "
              + ("That would be enough" if q["enough"] else "Even so, it would not be enough")
              + f" (the line is {ENOUGH:.0%}). The rows on a file from 1998 assume a ruling the lab does not have: its "
              "stock G5 covers cards that start in " + " or ".join(str(y) for y in sorted(gates.STOCK_SPLITS))
              + ", so under today's gates none of them would get through."]
        p = read["plain_prices"]
        L += ["", "## Does it depend on the made-up prices?", "",
              f"With plain bell-curve prices the monthly rule at 5% a year moves by {p['moved'] * 100:+.0f} points. "
              + ("That is more than 10, so the answer depends on the model." if p["depends_on_the_model"]
                 else "That is within 10, so the answer does not hang on fat tails or on calm and wild stretches."), "",
              "**It does hang on how well the fund itself does (added after the review, not in the plan).** G2 and G9 score "
              "all that a rule earns above cash, the fund's own rise included. The average of the four kinds at "
              f"{AT:.0%} a year, on the same markets:", "",
              "| The fund's own return a year above cash | " + " | ".join(
                  f"{float(v):.0%}{' (used above)' if float(v) == PREMIUM else ''}" for v in read["own_return"]) + " |",
              "|---|" + "---:|" * len(read["own_return"]),
              "| Through every gate | " + " | ".join(f"{v:.1%}" for v in read["own_return"].values()) + " |"]
    L += ["", "## What this does not say", "",
          "- The planted edges are steady for 34 years. Real ones fade, so real chances are lower.",
          "- The results of the lab's real families are often spread wider than those of made-up families without a working "
          "rule, which raises G9's bar further.",
          "- The rule, its neighbours, its family and its batch are round numbers from the lab's past cards, not a forecast "
          "for one idea. `qlab power CARD` does that.",
          "- No gate changes because of this page. A change needs the owner's yes, a log note and a fresh noise test."]
    return "\n".join(L) + "\n"
