"""Blind tests of card H043, Stack 2 (research/hypotheses/H043-long-short-stock-stack.md), written from the card and the
build contract (research/drafts/stack-2/BUILD-CONTRACT.md) before the build existed; the builders' branches were not
read. PAPER research: every world here is made up (tests/_h043_spec_support.py); no real price is read, no network is
used and nothing is written outside pytest's temporary folders.

The class under test: qlab.stocks.ls_data.LSData, qlab.strategies.stack2.LSStockStack and Decision,
qlab.stocks.ls_engine.run_ls and LSCosts, qlab.stocks.ls_twins.spells and twin_decisions,
qlab.research.ls_runner.run_prelock. Each test imports what it needs when it runs, so the module collects before the
build exists and each test then fails with the reason.

Test names start with the card's rule (R1 to R9, "twin", "neighbour", "runner", "G0", "contract"). The notes for the
review are in tests/H043_TEST_NOTES.md.
"""
from __future__ import annotations

import copy
import dataclasses
import json
import sqlite3

import numpy as np
import pandas as pd
import pytest

from qlab import config
from tests import _h043_spec_support as S
from tests._h043_spec_support import Ambiguous, ODec

T = pd.Timestamp
ATOL_W = 1e-12          # held weights
RTOL_W = 1e-7
ATOL_R = 1e-10          # daily returns and costs


# ====================================================================================================== cases
_CACHE: dict = {}


def cached(key, make):
    if key not in _CACHE:
        _CACHE[key] = make()
    return _CACHE[key]


def params_of(which: str) -> dict:
    if which == "base":
        return S.card_params()
    return S.neighbour_params(int(which[1]))


def random_table(seed: int, keys: list[str]) -> dict:
    """A made-up spread table: most keys with `rest` half-spreads for some years up to 2021 (and an `open` value the
    rule must not read), a few keys without any (they pay half a cent over the open)."""
    rng = np.random.default_rng(seed + 7)
    out = {}
    for key in keys:
        u = rng.random()
        if u < 0.15:
            continue
        years = sorted(rng.choice(np.arange(2014, 2022), int(rng.integers(1, 4)), replace=False).tolist())
        rest = {y: float(np.round(rng.uniform(0.05, 6.0), 4)) for y in years}
        out[key] = {"rest": rest, "open": {y: float(np.round(rng.uniform(5.0, 15.0), 4)) for y in years}}
    return out


class Case:
    """One made-up world, its oracle, and the class's answers on it (each computed once)."""

    def __init__(self, w: S.World, entries: dict):
        self.w = w
        self.o = S.Oracle(w)
        self.entries = entries
        self._data = None
        self._exp: dict = {}
        self._got: dict = {}

    @property
    def data(self):
        if self._data is None:
            self._data = S.lsdata(self.w)
        return self._data

    def expect(self, which: str = "base") -> dict:
        if which not in self._exp:
            p = params_of(which)
            decs, ds, ss = self.o.decisions(p)
            if which == "n4":
                ss = self.expect("base")["s_star"]
                decs = {s: [d for d in lst if d.until > ss] for s, lst in decs.items()}
            h = self.o.held(decs, ss, p)
            self._exp[which] = {"decisions": decs, "d_star": ds, "s_star": ss, "held": h, "params": p}
        return self._exp[which]

    def stack(self, which: str = "base"):
        key = ("stack", which)
        if key not in self._got:
            self._got[key] = S.make_stack(params_of(which))
        return self._got[key]

    def got_decisions(self, which: str = "base") -> dict:
        key = ("decisions", which)
        if key not in self._got:
            raw = self.stack(which).decisions(self.data)
            ss = self.expect("base")["s_star"]
            self._got[key] = {s: [S.from_decision(d) for d in lst if int(d.until) > ss] for s, lst in raw.items()}
        return self._got[key]

    def got_held(self, which: str = "base"):
        key = ("held", which)
        if key not in self._got:
            start = self.expect("base")["s_star"] if which == "n4" else None
            self._got[key] = S.held_of(self.stack(which), self.data, start=start)
        return self._got[key]


def _good_world(seed: int, **kw) -> S.World:
    """The first world from seed, seed + 1000, ... on which every answer the tests read is clear of float noise."""
    for attempt in range(8):
        w = S.random_world(seed + 1000 * attempt, **kw)
        o = S.Oracle(w)
        try:
            base, ds, ss = o.decisions()
            o.held(base, ss)
            for i in (2, 3):
                p = S.neighbour_params(i)
                d2, _, s2 = o.decisions(p)
                o.held(d2, s2, p)
            p4 = S.neighbour_params(4)
            d4, _, _ = o.decisions(p4)
            o.held({s: [d for d in lst if d.until > ss] for s, lst in d4.items()}, ss, p4)
            tw, _ = o.twin(base, np.random.default_rng([43, 0, 0]))
            o.held(tw, ss)
        except Ambiguous:
            continue
        return w
    raise RuntimeError(f"no clear world near seed {seed}")


def rcase(name: str) -> Case:
    seeds = {"r2": 2, "r3": 3}

    def make():
        w = _good_world(seeds[name])
        return Case(w, random_table(seeds[name], list(w.keys)))
    return cached(("case", name), make)


RANDOM_CASES = ["r2", "r3"]


# ====================================================================================================== helpers
def names(case: Case, idx) -> list[str]:
    return sorted(case.w.keys[i] for i in idx)


def describe_dec(case: Case, d: ODec) -> str:
    return (f"{d.sleeve} decided {case.w.sessions[d.decide].date()} (trade {case.w.sessions[d.trade].date()}, "
            f"until index {d.until}), cash={d.cash}, N={len(d.choice)}, long={names(case, d.long)}, "
            f"short={names(case, d.short)}")


def day_of(case: Case, i: int):
    return str(case.w.sessions[i].date()) if 0 <= i < len(case.w.sessions) else i


def assert_same_decisions(case: Case, exp: list, got: list, sleeve: str):
    assert [(d.decide, d.trade, d.until) for d in got] == [(d.decide, d.trade, d.until) for d in exp], (
        f"{sleeve}: the decisions held in the window differ in timing: expected "
        f"{[(str(case.w.sessions[d.decide].date()), d.trade, d.until) for d in exp]}, got "
        f"{[(day_of(case, d.decide), d.trade, d.until) for d in got]}")
    for e, g in zip(exp, got):
        assert g.cash == e.cash, f"cash differs:\n expected {describe_dec(case, e)}\n got      {describe_dec(case, g)}"
        assert g.choice == e.choice, (f"choice set differs at {describe_dec(case, e)}: missing "
                                      f"{names(case, set(e.choice) - set(g.choice))}, extra "
                                      f"{names(case, set(g.choice) - set(e.choice))}")
        assert g.long == e.long and g.short == e.short, (
            f"legs differ:\n expected {describe_dec(case, e)}\n got      {describe_dec(case, g)}")


def assert_weights(case_or_w, exp: np.ndarray, got: np.ndarray, what: str, rows=None, atol=ATOL_W, rtol=RTOL_W):
    w = case_or_w.w if isinstance(case_or_w, Case) else case_or_w
    exp, got = np.asarray(exp, float), np.asarray(got, float)
    assert got.shape == exp.shape, f"{what}: shape {got.shape}, expected {exp.shape}"
    sel = slice(None) if rows is None else rows
    bad = ~np.isclose(got[sel], exp[sel], atol=atol, rtol=rtol)
    if bad.any():
        r, k = np.argwhere(bad)[0]
        r = (np.arange(len(exp))[sel])[r]
        pytest.fail(f"{what}: {int(bad.sum())} cells differ; first at {w.sessions[r].date()} {w.keys[k]}: expected "
                    f"{exp[r, k]!r}, got {got[r, k]!r}")


def hand(o: S.Oracle, first: str, legs: dict, sleeves=None, choice=None) -> dict:
    """Hand-made decisions for every sleeve from the decision on `first` (a month-end; for N2 the week-end on or
    before it): {sleeve: {decide date: (long names, short names)}} or {sleeve: (long, short)} for every decision;
    any other decision is cash. Every choice set is every key (or `choice`)."""
    sleeves = sleeves or S.SLEEVES
    name_idx = {n: i for i, n in enumerate(o.names)}
    first_i = o.idx(first)
    out = {}
    for s in sleeves:
        plan = [(d, t) for _, d, t in (o.week_decisions() if s == "N2" else o.month_decisions())]
        if s == "N2":
            before = [p for p in plan if p[0] <= first_i]
            plan = ([before[-1]] if before else []) + [p for p in plan if p[0] > first_i]
        else:
            plan = [p for p in plan if p[0] >= first_i]
        spec = legs.get(s)
        rows = []
        for i, (d, t) in enumerate(plan):
            until = plan[i + 1][1] if i + 1 < len(plan) else o.D
            if isinstance(spec, tuple):
                lo, sh = spec
            elif isinstance(spec, dict):
                lo, sh = spec.get(o.sess[d], ([], []))
            else:
                lo, sh = [], []
            cash = not (lo and sh)
            ch = tuple(range(o.K)) if choice is None else tuple(sorted(choice))
            rows.append(ODec(s, d, t, until, ch, () if cash else tuple(sorted(name_idx[x] for x in lo)),
                             () if cash else tuple(sorted(name_idx[x] for x in sh)), cash))
        out[s] = rows
    return out


def keylist(prefix: str, n: int) -> list[str]:
    return [f"{prefix}{i:02d}" for i in range(n)]


def shuffled(keys: list[str], seed: int = 0) -> list[str]:
    rng = np.random.default_rng(seed)
    return [keys[i] for i in rng.permutation(len(keys))]


# ====================================================================================================== the contract
def test_contract_the_five_modules_give_the_names_of_the_build_contract():
    from qlab.research.ls_runner import run_prelock          # noqa: F401
    from qlab.stocks.ls_data import LSData, build_ls_data      # noqa: F401
    from qlab.stocks.ls_engine import LSCosts, run_ls          # noqa: F401
    from qlab.stocks.ls_twins import spells, twin_decisions    # noqa: F401
    from qlab.strategies.stack2 import Decision, LSStockStack
    assert dataclasses.is_dataclass(LSData)
    have = {f.name for f in dataclasses.fields(LSData)}
    assert set(S.LSDATA_FIELDS) <= have, f"LSData lacks {sorted(set(S.LSDATA_FIELDS) - have)}"
    assert dataclasses.is_dataclass(Decision)
    assert {"sleeve", "decide", "trade", "until", "choice", "long", "short", "cash"} <= {
        f.name for f in dataclasses.fields(Decision)}
    assert LSStockStack.name == S.STRATEGY
    assert callable(getattr(LSCosts, "scaled", None)), "LSCosts.scaled(k) is part of the contract"
    for m in ("decisions", "score_start", "betas", "held_weights", "sleeve_ids"):
        assert hasattr(LSStockStack, m), m


def test_contract_ls_stock_stack_is_registered_in_the_incubator():
    from qlab.strategies import incubator
    from qlab.strategies.stack2 import LSStockStack
    assert incubator.REGISTRY.get(S.STRATEGY) is LSStockStack
    made = incubator.make(S.STRATEGY, S.card_params())
    assert isinstance(made, LSStockStack)


@pytest.mark.parametrize("which", ["base", "n1", "n2", "n3", "n4"])
def test_contract_the_class_takes_the_cards_params_and_each_neighbours(which):
    stack = S.make_stack(params_of(which))
    want = S.PUBLISHED if which == "n4" else S.SLEEVES
    assert list(stack.sleeve_ids) == want, f"sleeve_ids must be R6's order after sleeves_used: {stack.sleeve_ids}"


def test_contract_LSData_copy_is_deep_and_truncate_keeps_sessions_up_to_the_index():
    case = rcase("r2")
    data = case.data
    c = data.copy()
    c.O[5, 3] = -123.0
    c.funds["SPY"]["adj_close"][7] = -1.0
    assert data.O[5, 3] != -123.0 and data.funds["SPY"]["adj_close"][7] != -1.0, "copy() must not share arrays"
    end = 300
    t = data.truncate(end)
    assert list(t.sessions) == list(case.w.sessions[:end + 1])
    assert t.O.shape == (end + 1, len(case.w.keys)) and t.has_bar.shape == (end + 1, len(case.w.keys))
    assert len(t.rf) == end + 1 and len(t.funds["XLK"]["volume"]) == end + 1
    assert np.array_equal(np.asarray(t.C), np.asarray(data.C)[:end + 1], equal_nan=True)
    assert list(t.keys) == list(data.keys)


def test_runner_sends_an_engine_stocks_ls_card_to_ls_runner(tmp_path, monkeypatch):
    # Contract, allowed edits: `qlab research run` sends a card with engine: stocks_ls to qlab/research/ls_runner.py.
    from qlab.data import panel as fund_panel
    from qlab.data import store
    from qlab.research import cards, ls_runner, runner
    monkeypatch.setattr(config, "RESEARCH", tmp_path / "research")
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "lab.db")
    monkeypatch.setattr(cards, "is_committed", lambda path: True)

    def no_data(*a, **k):
        raise AssertionError("the fund runner read data for an engine: stocks_ls card")
    monkeypatch.setattr(fund_panel, "build_panel", no_data)
    monkeypatch.setattr(runner, "build_panel", no_data)
    monkeypatch.setattr(store, "load", no_data)
    calls = []
    monkeypatch.setattr(ls_runner, "run_prelock", lambda hyp_id, rerun=False, **kw: calls.append((hyp_id, rerun))
                        or {"sent": True})
    out = runner.run_prelock("H043")
    assert calls == [("H043", False)] and out == {"sent": True}


# =============================================================================================== R1, R2: D* and S*
@pytest.mark.parametrize("name", RANDOM_CASES)
def test_R2_D_star_is_2017_01_31_and_S_star_2017_02_01_on_a_world_from_2016_01_04(name):
    # Check dates (card): every monthly sleeve is first live at 2017-01-31, the first month-end with a 252-session
    # beta (session 252 is 2017-01-03); N2 at the first week-end after session 252 (2017-01-06). D* is the latest.
    case = rcase(name)
    e = case.expect()
    assert case.w.sessions[e["d_star"]] == T("2017-01-31") and case.w.sessions[e["s_star"]] == T("2017-02-01")
    got = case.stack().score_start(case.data)
    assert int(got) == case.w.i("2017-02-01"), f"S* at {case.w.sessions[int(got)].date()}"


def test_R2_S_star_waits_for_the_last_sleeve_to_go_live():
    # N3 needs month m-2's list (R6: "Month M must be a month with a list"). With lists from 2016-12, N3's first
    # decision is ME(2017-02); the other sleeves are live from 2017-01-31; D* is the LATEST first live decision.
    w = _good_world(21, list_from="2016-12")
    o = S.Oracle(w)
    _, ds, ss = o.decisions()
    assert w.sessions[ds] == T("2017-02-28") and w.sessions[ss] == T("2017-03-01")
    d = w.i("2017-01-31")
    assert len(o.sleeve_at("SP19", d, d + 1, pd.Period("2017-01", "M"), legs=False)["choice"]) >= 50
    assert len(o.sleeve_at("N3", d, d + 1, pd.Period("2017-01", "M"), legs=False)["choice"]) == 0
    stack = S.make_stack()
    assert int(stack.score_start(S.lsdata(w))) == w.i("2017-03-01")


def test_R1_R2_the_beta_needs_the_first_bar_252_sessions_before_the_decision():
    # Every key's first bar on 2016-03-01: a beta exists from that session + 252, so the first month-end with a
    # choice set is the first one at or after it; S* is the session after.
    keys = shuffled(keylist("Q", 64), 1)
    w = S.blank_world("2016-01-04", "2017-06-30", keys, seed=4)
    i0 = w.i("2016-03-01")
    for k in range(len(keys)):
        S.remove_bars(w, k, np.arange(0, i0))
    S.recompute_segments(w)
    month_ends = [w.i(S.ME(m)) for m in pd.period_range("2016-03", "2017-05", freq="M")]
    first = next(d for d in month_ends if d >= i0 + 252)
    o = S.Oracle(w)
    _, ds, ss = o.decisions()
    assert ds == first and w.sessions[ds] == T("2017-03-31")
    assert int(S.make_stack().score_start(S.lsdata(w))) == first + 1


def test_R2_a_sleeve_is_live_only_with_a_choice_set_of_50():
    # In January 2017 only 45 keys have a sector: SP11 and SP12 cannot fill a choice set of 50 at 2017-01-31, so they
    # are first live at ME(2017-02) and D* moves there (N2 is live from its inputs either way, R2).
    w = _good_world(31)
    jan = np.flatnonzero(w.sessions.to_period("M") == pd.Period("2017-01", "M"))
    rng = np.random.default_rng(3)
    with_sector = np.flatnonzero(w.sector[jan[-1]] >= 0)
    drop = rng.choice(with_sector, len(with_sector) - 45, replace=False)
    for k in drop:
        w.sector[jan, k] = -1
    o = S.Oracle(w)
    d = w.i("2017-01-31")
    assert len(o.sleeve_at("SP11", d, d + 1, pd.Period("2017-01", "M"), legs=False)["choice"]) < 50
    _, ds, ss = o.decisions()
    assert w.sessions[ss] == T("2017-03-01")
    assert int(S.make_stack().score_start(S.lsdata(w))) == w.i("2017-03-01")


# ============================================================================================= R1 and R5: the beta
def beta_world():
    keys = shuffled(keylist("B", 60), 2)
    w = S.blank_world("2016-01-04", "2017-05-31", keys, seed=5)
    w.rf[:] = 0.05
    w.rf[w.sessions.weekday == 4] = 0.07          # the previous session's rate decides each night's cash
    S.recompute_segments(w)
    o = S.Oracle(w)
    return w, o


def test_R5_beta_is_0_6_ols_plus_0_4_floored_at_0_1_with_no_cap_on_excess_returns_with_an_intercept():
    w, o = beta_world()
    d = w.i("2017-03-31")
    xs = o.xf["SPY"]
    a = 0.0007
    want = {}
    for j, b in enumerate([-1.0, -0.5, 0.0, 0.5, 1.0, 2.5]):
        k = j
        r = np.zeros(len(w.sessions))
        r[1:] = o.rfn[1:] + a + b * xs[1:]
        S.set_returns(w, k, r)
        want[w.keys[k]] = max(0.1, 0.6 * b + 0.4)
    S.recompute_segments(w)
    o2 = S.Oracle(w)
    got = S.make_stack().betas(S.lsdata(w))
    assert d in got, "betas(data) must hold every decision session (here ME(2017-03))"
    for name, b in want.items():
        k = w.keys.index(name)
        assert o2.beta(d)[k] == pytest.approx(b, rel=1e-9, abs=1e-12)
        assert float(got[d][k]) == pytest.approx(b, rel=1e-9, abs=1e-12), (name, b)
    # the world can tell excess from raw returns and an intercept from none (each differs by far more than 1e-9)
    k = w.keys.index(list(want)[2])                                   # b = 0: beta 0.4
    s = np.arange(d - 251, d + 1)
    rk, rm = o2.r[s, k], o2.xf["SPY"][s] + o2.rfn[s]                 # raw returns of the key and of SPY
    raw = np.polyfit(rm, rk, 1)[0]
    assert abs(max(0.1, 0.6 * raw + 0.4) - 0.4) > 1e-6
    x = o2.x[s, k]
    thru0 = float(xs[s] @ x / (xs[s] @ xs[s]))
    assert abs(max(0.1, 0.6 * thru0 + 0.4) - 0.4) > 1e-6


def test_R1_the_window_rule_first_bar_on_or_before_d_252_and_168_of_252():
    w, o = beta_world()
    d = w.i("2017-03-31")
    kx, ky, k168, k167 = 0, 1, 2, 3
    S.remove_bars(w, kx, np.arange(0, d - 252))                       # first bar at d-252: qualifies
    S.remove_bars(w, ky, np.arange(0, d - 251))                       # first bar at d-251: does not
    lone = list(range(d - 240, d - 240 + 3 * 42, 3))                  # 42 lone missing bars: 84 returns lost
    S.remove_bars(w, k168, lone)
    S.remove_bars(w, k167, lone[:41] + [d - 100, d - 99])             # 41 lone + one pair: 85 lost
    S.recompute_segments(w)
    o = S.Oracle(w)
    sl = slice(d - 251, d + 1)
    assert np.isfinite(o.x[sl, k168]).sum() == 168 and np.isfinite(o.x[sl, k167]).sum() == 167
    got = S.make_stack().betas(S.lsdata(w))[d]
    assert np.isfinite(got[kx]) and np.isfinite(got[k168])
    assert np.isnan(got[ky]), "first bar after d-252: no beta (R1 (i))"
    assert np.isnan(got[k167]), "167 finite pairs of 252: no beta (R1 (ii))"
    exp = o.beta(d)
    fin = np.isfinite(exp)
    assert np.array_equal(np.isfinite(np.asarray(got, float)), fin)
    assert np.allclose(np.asarray(got, float)[fin], exp[fin], rtol=1e-9, atol=1e-12)


def test_R5_a_beta_is_a_property_of_the_data_not_of_the_universe():
    # R5 and R1 define the beta from the key's returns and SPY's; nothing in them reads U. A key out of the universe
    # at d still has its beta (a twin key held after its choice set changes, R5 and the twin's point 5, reads it).
    w, o = beta_world()
    d = w.i("2017-03-31")
    k = 5
    w.U[:, k] = False
    got = S.make_stack().betas(S.lsdata(w))[d]
    assert np.isfinite(got[k]) and float(got[k]) == pytest.approx(S.Oracle(w).beta(d)[k], rel=1e-9)


@pytest.mark.parametrize("name", RANDOM_CASES)
def test_R5_betas_at_every_decision_match_the_card(name):
    case = rcase(name)
    got = case.stack().betas(case.data)
    decs = case.expect()["decisions"]
    days = sorted({d.decide for lst in decs.values() for d in lst})
    for d in days:
        assert d in got, f"betas(data) lacks the decision session {case.w.sessions[d].date()}"
        exp, g = case.o.beta(d), np.asarray(got[d], float)
        assert np.array_equal(np.isfinite(g), np.isfinite(exp)), (
            f"{case.w.sessions[d].date()}: betas defined for {int(np.isfinite(g).sum())} keys, the card "
            f"{int(np.isfinite(exp).sum())}")
        fin = np.isfinite(exp)
        assert np.allclose(g[fin], exp[fin], rtol=1e-8, atol=1e-12), case.w.sessions[d].date()


# ====================================================================================================== R3: timing
@pytest.mark.parametrize("name", RANDOM_CASES)
def test_R3_monthly_sleeves_decide_at_each_month_end_and_trade_at_the_next_open(name):
    case = rcase(name)
    got = case.got_decisions()
    sess = case.w.sessions
    for s in S.MONTHLY:
        lst = got[s]
        assert lst, s
        for i, d in enumerate(lst):
            day = sess[d.decide]
            assert day == S.ME(day.to_period("M")), f"{s} decided on {day.date()}, not a month-end"
            assert d.trade == d.decide + 1 and sess[d.trade] == S.FS(day.to_period("M") + 1)
            nxt = lst[i + 1].trade if i + 1 < len(lst) else len(sess)
            assert d.until == nxt
        assert sess[lst[0].trade] == T("2017-02-01") and sess[lst[-1].decide] == T("2017-07-31")


@pytest.mark.parametrize("name", RANDOM_CASES)
def test_R3_N2_decides_at_each_week_end_and_holds_to_the_next_weeks_first_open(name):
    case = rcase(name)
    lst = case.got_decisions()["N2"]
    sess = case.w.sessions
    for i, d in enumerate(lst):
        day = sess[d.decide]
        assert day == S.WE(day), f"N2 decided on {day.date()}, not the last session of its week"
        assert d.trade == d.decide + 1
        nxt = lst[i + 1].trade if i + 1 < len(lst) else len(sess)
        assert d.until == nxt
    by_day = {sess[d.decide]: sess[d.trade] for d in lst}
    assert sess[lst[0].decide] == T("2017-01-27") and sess[lst[0].trade] == T("2017-01-30")   # in force at S*
    assert by_day[T("2017-02-17")] == T("2017-02-21")       # Presidents' Day: Tuesday
    assert by_day[T("2017-04-13")] == T("2017-04-17")       # Good Friday: decided Thursday
    assert by_day[T("2017-05-26")] == T("2017-05-30")       # Memorial Day
    assert by_day[T("2017-06-30")] == T("2017-07-03") and by_day[T("2017-07-07")] == T("2017-07-10")
    assert sess[lst[-1].decide] == T("2017-08-25") and lst[-1].until == len(sess)


def test_R3_a_position_is_held_from_day_of_its_trade_through_night_of_the_next_trade():
    keys = shuffled(keylist("H", 60), 3)
    w = S.blank_world("2016-01-04", "2017-06-30", keys, seed=6)
    o = S.Oracle(w)
    p = {**S.neighbour_params(3), "band": 0.0}           # dollar-neutral: exact weights; band 0: held = target
    a, b, c = keys[0], keys[1], keys[2]
    decs = hand(o, "2017-01-31", {"SP19": {T("2017-02-28"): ([a], [b]), T("2017-03-31"): ([c], [b])}})
    start = w.i("2017-02-01")
    night, day = S.held_of(S.make_stack(p), S.lsdata(w), S.to_decisions(decs), start)
    ka, kb, kc = (w.k(x) for x in (a, b, c))
    t1, t2 = w.i("2017-03-01"), w.i("2017-04-03")
    v = 0.5 / 9
    assert np.all(day[start:t1, ka] == 0) and np.all(night[start:t1 + 1, ka] == 0)   # night[FS(Mar)]: the old
    assert np.allclose(day[t1:t2, ka], v, atol=1e-15) and np.allclose(night[t1 + 1:t2 + 1, ka], v, atol=1e-15)
    assert day[t2, ka] == 0 and night[t2 + 1, ka] == 0                          # sold at the next trade's open
    assert np.allclose(day[t1:, kb][: (w.i("2017-05-01") - t1)], -v, atol=1e-15)   # kept short through both
    assert np.allclose(night[t1 + 1:w.i("2017-05-01") + 1, kb], -v, atol=1e-15)
    assert night[t2, kc] == 0 and day[t2, kc] == pytest.approx(v, abs=1e-15)
    assert np.all(night[:start] == 0) and np.all(day[:start] == 0)
    for t in range(start + 1, len(w.sessions)):
        assert np.array_equal(night[t], day[t - 1]), f"a night carries the weight of the day before it ({t})"


def test_R2_on_S_star_every_position_in_force_is_bought_at_the_open_and_there_is_no_night():
    case = rcase("r2")
    e = case.expect()
    ss = e["s_star"]
    night, day = case.got_held()
    assert np.all(night[:ss + 1] == 0), "nothing is held before day[S*], night[S*] included"
    assert np.all(day[:ss] == 0)
    assert_weights(case, e["held"]["day"][ss:ss + 1], day[ss:ss + 1], "day[S*]")
    n2 = [d for d in e["decisions"]["N2"] if d.trade < ss < d.until]
    assert len(n2) == 1 and case.w.sessions[n2[0].decide] == T("2017-01-27")


def test_R2_N2s_position_decided_before_S_star_is_bought_at_S_star():
    # The week of 2017-01-23 made pressured in four sectors, so N2's decision of 2017-01-27 holds stocks at S*.
    w = rcase("r2").w.copy()
    week = np.flatnonzero((w.sessions >= T("2017-01-23")) & (w.sessions <= T("2017-01-27")))
    for f in ("XLB", "XLF", "XLK", "XLV"):
        w.funds[f]["volume"][week] *= 2.5
    o = S.Oracle(w)
    decs, ds, ss = o.decisions()
    n2 = [d for d in decs["N2"] if d.trade < ss < d.until][0]
    assert not n2.cash, "the design should make N2 active in the week before S*"
    exp = o.held(decs, ss)
    night, day = S.held_of(S.make_stack(), S.lsdata(w))
    assert_weights(w, exp["day"][ss:ss + 1], day[ss:ss + 1], "day[S*] with N2 active")
    only_n2 = [k for k in n2.long + n2.short if not any(k in d.long + d.short for s, lst in decs.items()
                                                        if s != "N2" for d in lst if d.trade <= ss < d.until)]
    res = o.restricted(ss)
    free = [k for k in only_n2 if o.hb[ss, k] and not (k in n2.short and res[k] != 0)]
    assert free and all(day[ss, k] != 0 for k in free), "N2's stocks are held from day[S*]"


# ========================================================================================== R4 and R6: each sleeve
@pytest.mark.parametrize("name", RANDOM_CASES)
@pytest.mark.parametrize("sleeve", S.SLEEVES)
def test_R4_R6_each_sleeves_choice_sets_and_legs_match_the_card(name, sleeve):
    case = rcase(name)
    exp = case.expect()["decisions"][sleeve]
    got = case.got_decisions()[sleeve]
    assert_same_decisions(case, exp, got, sleeve)


def sp06_world():
    """60 keys. In the formation days of 2017-01-31 (d-251 .. d-21) each key has n_up up days and 231 - n_up down
    days; the size of the steps sets PRET. Winners W1 (ID -69/231), W2 (-47/231, eight tied), W3 (-23/231) have
    PRETs 0.30-0.38, 0.40-0.48 and 0.50-0.60 (W3 the highest); losers L1 (ID -69/231), L2 (-47/231, eight tied),
    L3 (-23/231) have PRETs -0.35..-0.30, -0.45..-0.40 and -0.55..-0.50 (L3 the lowest); twelve keys sit near 0."""
    keys = shuffled(keylist("F", 60), 7)
    w = S.blank_world("2016-01-04", "2017-04-28", keys, seed=8, noise=0.0)
    d = w.i("2017-01-31")
    form = np.arange(d - 251, d - 20)
    rng = np.random.default_rng(9)
    groups = {}
    spec = [("W1", 150, (0.30, 0.38)), ("W2", 139, (0.40, 0.48)), ("W3", 127, (0.50, 0.60)),
            ("L1", 81, (-0.35, -0.30)), ("L2", 92, (-0.45, -0.40)), ("L3", 104, (-0.55, -0.50)),
            ("M", 115, (-0.05, 0.05))]
    i = 0
    for g, n_up, (lo, hi) in spec:
        n = 12 if g == "M" else 8
        members = keys[i:i + n]
        i += n
        groups[g] = members
        for j, name in enumerate(members):
            k = w.k(name)
            target = lo + (hi - lo) * (j + 0.5) / n
            r = np.zeros(len(w.sessions))
            n_dn = 231 - n_up
            if target >= 0:
                v = 0.004
                u = ((1 + target) / (1 - v) ** n_dn) ** (1 / n_up) - 1
            else:
                u = 0.004
                v = 1 - ((1 + target) / (1 + u) ** n_up) ** (1 / n_dn)
            days = np.array([u] * n_up + [-v] * n_dn)
            rng.shuffle(days)
            r[form] = days
            r[:form[0]] = rng.normal(0, 0.01, form[0])
            S.set_returns(w, k, r)
    S.recompute_segments(w)
    return w, groups


def test_R6_SP06_sorts_on_past_return_first_then_takes_the_lowest_ID_with_ties_to_the_earlier_key():
    w, g = sp06_world()
    o = S.Oracle(w)
    d = w.i("2017-01-31")
    res = o.sleeve_at("SP06", d, d + 1)
    n = 12                                               # N = 60: ceil(60/5) = 12, q = 24
    assert len(res["choice"]) == 60
    want_long = sorted(g["W1"] + sorted(g["W2"])[:4])
    want_short = sorted(g["L1"] + sorted(g["L2"])[:4])
    assert sorted(w.keys[k] for k in res["long"]) == want_long and len(res["long"]) == n
    assert sorted(w.keys[k] for k in res["short"]) == want_short
    got = {s: [S.from_decision(x) for x in lst] for s, lst in S.make_stack().decisions(S.lsdata(w)).items()}
    dec = next(x for x in got["SP06"] if x.decide == d)
    assert sorted(w.keys[k] for k in dec.long) == want_long, (
        f"long {sorted(w.keys[k] for k in dec.long)}; the card: W1 and the four earliest of the tied W2")
    assert sorted(w.keys[k] for k in dec.short) == want_short, (
        f"short {sorted(w.keys[k] for k in dec.short)}; the card: L1 and the four earliest of the tied L2")


def sector_world(seed=11):
    keys = shuffled(keylist("S", 63), seed)
    w = S.blank_world("2016-01-04", "2017-04-28", keys, seed=seed)
    return w


def test_R6_SP11_reads_the_sector_of_the_decision_session_and_total_returns():
    # Month m = 2017-01 (d = 2017-01-31, a = 2016-12-30). XLK rises 8% and XLU falls 8% over the month.
    # Q: flat, mapped XLU in December and XLK in January (sector read on d): score +0.08, the top of the order.
    # P: no sector on d: out of SP11's choice set. M: no bar at a: out. Dv: flat price but a 12% dividend in
    # January (total return +12% against a flat XLB): score about -0.12, in the short leg (a price return reads 0).
    w = sector_world()
    o0 = S.Oracle(w)
    a, d = w.i("2016-12-30"), w.i("2017-01-31")
    for f, ret in (("XLK", 0.08), ("XLU", -0.08), ("XLB", 0.0)):
        p = w.funds[f]["adj_close"]
        p[a + 1:d + 1] = p[a] * (1 + ret)
    q, pk, mk, dv = (w.keys.index(x) for x in ("S00", "S01", "S02", "S03"))
    jan = np.flatnonzero(w.sessions.to_period("M") == pd.Period("2017-01", "M"))
    dec = np.flatnonzero(w.sessions.to_period("M") == pd.Period("2016-12", "M"))
    w.sector[dec, q], w.sector[jan, q] = S.SECTORS.index("XLU"), S.SECTORS.index("XLK")
    w.sector[jan, pk] = -1
    w.sector[jan, dv] = S.SECTORS.index("XLB")
    for k in (q, dv):
        r = np.r_[0.0, o0.r[1:, k]]
        r[a + 1:] = 0.0
        S.set_returns(w, k, r)
    ex = w.i("2017-01-17")
    w.dividend[ex, dv] = 0.12 * w.C[ex - 1, dv]
    r = np.r_[0.0, o0.r[1:, dv]]
    r[a + 1:] = 0.0
    r[ex] = 0.12 / 0.88                           # the open stays at the last close: the dividend is all return
    S.set_returns(w, dv, r, night_part=1.0)
    S.remove_bars(w, mk, [a])
    S.recompute_segments(w)
    o = S.Oracle(w)
    res = o.sleeve_at("SP11", d, d + 1, pd.Period("2017-01", "M"))
    assert q in res["long"] and dv in res["short"]
    assert pk not in res["choice"] and mk not in res["choice"]
    assert res["score"][q] == pytest.approx(0.08, abs=1e-12)
    got = [S.from_decision(x) for x in S.make_stack().decisions(S.lsdata(w))["SP11"]]
    g = next(x for x in got if x.decide == d)
    assert q in g.long, "the sector is read on the decision session (R6 SP11; Choice 8)"
    assert dv in g.short, "R_k is the total return (dividends in): R1"
    assert pk not in g.choice and mk not in g.choice
    assert g.long == tuple(sorted(res["long"])) and g.short == tuple(sorted(res["short"]))


def test_R4_ties_are_broken_by_key_one_order_long_first_short_last_SP19():
    # Twenty calm clones (one price path, so their volatilities are equal as stored numbers) and twenty jumpy clones.
    # SP19 is long the lowest volatility: the long leg is the twelve EARLIEST calm clones by name; the short leg is
    # the LAST twelve of the one order, so the twelve LATEST jumpy clones by name (R4).
    keys = shuffled(keylist("T", 60), 12)
    w = S.blank_world("2016-01-04", "2017-04-28", keys, seed=13)
    rng = np.random.default_rng(14)
    calm, jumpy = keys[:20], keys[20:40]
    D = len(w.sessions)
    rc, rj = rng.normal(0, 0.002, D), rng.normal(0, 0.04, D)
    for group, r in ((calm, rc), (jumpy, rj)):
        for name in group:
            k = w.k(name)
            w.C[0, k] = 100.0
            S.set_returns(w, k, r)
    S.recompute_segments(w)
    o = S.Oracle(w)
    d = w.i("2017-01-31")
    res = o.sleeve_at("SP19", d, d + 1, pd.Period("2017-01", "M"))
    assert sorted(w.keys[k] for k in res["long"]) == sorted(calm)[:12]
    assert sorted(w.keys[k] for k in res["short"]) == sorted(jumpy)[-12:]
    got = [S.from_decision(x) for x in S.make_stack().decisions(S.lsdata(w))["SP19"]]
    g = next(x for x in got if x.decide == d)
    assert sorted(w.keys[k] for k in g.long) == sorted(calm)[:12], "ties: earlier key first in the one order"
    assert sorted(w.keys[k] for k in g.short) == sorted(jumpy)[-12:], (
        "the short leg is the LAST ceil(N/5) of the same order, so ties there go to the later keys")


def test_R6_SP19_reads_total_returns_not_excess_returns():
    # ^IRX at 5%, so the night's cash accrual varies with the calendar (1, 3 or 4 days). In January 2017, A's daily
    # total return equals the cash accrual (its excess return is 0: volatility 0 in excess, about 4e-5 in total);
    # B's total return is constant (0 in total, about 4e-5 in excess); eleven keys have total-return noise of 2e-5
    # (about 4.5e-5 in excess). On total returns (R6, SP19: "sd of r_k(s)") the calmest twelve are B and the eleven:
    # A is 13th. On excess returns A would be the calmest.
    keys = shuffled(keylist("W", 60), 25)
    w = S.blank_world("2016-01-04", "2017-04-28", keys, seed=26)
    w.rf[:] = 0.05
    o0 = S.Oracle(w)
    jan = np.flatnonzero(w.sessions.to_period("M") == pd.Period("2017-01", "M"))
    rng = np.random.default_rng(27)
    names_ = sorted(keys)
    a, b, calm = names_[0], names_[1], names_[2:13]
    for name in [a, b] + calm:
        k = w.k(name)
        r = np.r_[0.0, o0.r[1:, k]]
        if name == a:
            r[jan] = o0.rfn[jan]
        elif name == b:
            r[jan] = 0.0002
        else:
            r[jan] = 0.0002 + rng.normal(0, 2e-5, len(jan))
        S.set_returns(w, k, r)
    S.recompute_segments(w)
    o = S.Oracle(w)
    d = w.i("2017-01-31")
    res = o.sleeve_at("SP19", d, d + 1, pd.Period("2017-01", "M"))
    assert w.k(a) not in res["long"] and w.k(b) in res["long"] and all(w.k(n) in res["long"] for n in calm)
    x_sd = lambda name: float(np.std(o.x[jan, w.k(name)], ddof=1))            # noqa: E731
    assert x_sd(a) < min(x_sd(n) for n in [b] + calm), "the design: on excess returns A would be the calmest"
    got = [S.from_decision(x) for x in S.make_stack().decisions(S.lsdata(w))["SP19"]]
    g = next(x for x in got if x.decide == d)
    assert w.k(a) not in g.long and w.k(b) in g.long, "SP19's volatility is of total returns r_k, not excess returns"


def test_R6_SP27_volume_on_one_share_basis_and_four_of_five_formation_bars():
    # 60 keys with steady random volumes. K1 splits 2:1 on 2016-12-01 (its shares double): on one basis no shock,
    # unadjusted a shock near 1.8 (top). K2 trades five times its volume in the last week but has no bar on two of
    # the five formation sessions: out of the choice set. K3 the same with one missing bar: in, and long.
    keys = shuffled(keylist("V", 60), 15)
    w = S.blank_world("2016-01-04", "2017-04-28", keys, seed=16)
    rng = np.random.default_rng(17)
    D = len(w.sessions)
    for k in range(len(keys)):
        w.V[:, k] = 1e6 * rng.lognormal(0, 0.2, D)
    d = w.i("2017-01-31")
    k1, k2, k3 = w.k(keys[0]), w.k(keys[1]), w.k(keys[2])
    e = w.i("2016-12-01")
    w.split[e, k1] = 2.0
    S.set_returns(w, k1, np.r_[0.0, S.Oracle(w).r[1:, k1]])
    w.V[e:, k1] *= 2.0
    for k in (k2, k3):
        w.V[d - 4:d + 1, k] *= 5.0
    S.remove_bars(w, k2, [d - 1, d - 3])
    S.remove_bars(w, k3, [d - 2])
    S.recompute_segments(w)
    o = S.Oracle(w)
    res = o.sleeve_at("SP27", d, d + 1)
    assert k1 not in res["long"] and k2 not in res["choice"] and k3 in res["long"]
    assert abs(res["score"][k1] - 1.0) < 0.3
    got = [S.from_decision(x) for x in S.make_stack().decisions(S.lsdata(w))["SP27"]]
    g = next(x for x in got if x.decide == d)
    assert k1 not in g.long, "volumes are put on d's share basis with the split ratios (R6 SP27)"
    assert k2 not in g.choice, "a bar on at least 4 of the 5 formation sessions"
    assert k3 in g.long
    assert g.long == tuple(sorted(res["long"])) and g.short == tuple(sorted(res["short"]))


def se05_world():
    """Flat prices at 100 (no noise), 60 keys, decision 2017-01-31 (m = 2017-01; predicted months for 2017-02:
    ex-dates in 2016-11, 2016-08, 2016-05 or 2016-02; the trailing year 2016-02 .. 2017-01).
    P00..P11: quarterly in Feb/May/Aug/Nov 2016, amounts 2.2 .. 3.0: scores about +0.015 .. +0.02.
    Q4: 1.0 in Feb, May, Aug and 3.0 in Nov 2016 (the latest is 3.0): score +0.025, the top.
    Q3: 2.0 in Feb/May/Aug/Nov 2016, then a 2:1 split in December: on today's basis 1.0 each, about +0.0134
        (14th, outside the long leg); unadjusted about +0.027 (inside).
    O0..O7: quarterly in Jan/Apr/Jul/Oct (not predicted for February): negative scores, the eight lowest.
    Q6: no bar on 2017-01-31: out of SE05's choice set. The other 33 keys pay nothing: score 0."""
    keys = shuffled([f"P{i:02d}" for i in range(12)] + ["Q4", "Q3", "Q6"] + [f"O{i}" for i in range(8)]
                    + keylist("Z", 37), 18)
    w = S.blank_world("2016-01-04", "2017-04-28", keys, seed=19, noise=0.0)
    sess = w.sessions

    def ex(name, month, amount, day=10):
        k = w.k(name)
        m = pd.Period(month, "M")
        t = int(np.flatnonzero(sess.to_period("M") == m)[min(day, 15)])
        w.dividend[t, k] = amount
    for i in range(12):
        for month in ("2016-02", "2016-05", "2016-08", "2016-11"):
            ex(f"P{i:02d}", month, round(2.2 + 0.07 * i, 4))
    for month, amt in (("2016-02", 1.0), ("2016-05", 1.0), ("2016-08", 1.0), ("2016-11", 3.0)):
        ex("Q4", month, amt)
    for month in ("2016-02", "2016-05", "2016-08", "2016-11"):
        ex("Q3", month, 2.0)
    w.split[w.i("2016-12-15"), w.k("Q3")] = 2.0
    for i in range(8):
        for month in ("2016-01", "2016-04", "2016-07", "2016-10", "2017-01"):
            ex(f"O{i}", month, round(1.0 + 0.2 * i, 4), day=5)
    zero = np.zeros(len(sess))
    for name in keys:
        S.set_returns(w, w.k(name), zero)
    S.remove_bars(w, w.k("Q6"), [w.i("2017-01-31")])
    S.recompute_segments(w)
    return w


def test_R6_SE05_predicted_dividend_against_the_trailing_year_on_todays_share_basis():
    w = se05_world()
    o = S.Oracle(w)
    d = w.i("2017-01-31")
    res = o.sleeve_at("SE05", d, d + 1, pd.Period("2017-01", "M"))
    k = w.k
    assert res["score"][k("Q4")] == pytest.approx((3.0 - 6.0 / 12) / w.C[d, k("Q4")], rel=1e-12)
    zeros = sorted(n for n in w.keys if n.startswith("Z"))
    want_long = sorted(["Q4"] + [f"P{i:02d}" for i in range(1, 12)])
    want_short = sorted([f"O{i}" for i in range(8)] + zeros[-4:])
    assert sorted(w.keys[x] for x in res["long"]) == want_long
    assert sorted(w.keys[x] for x in res["short"]) == want_short
    got = [S.from_decision(x) for x in S.make_stack().decisions(S.lsdata(w))["SE05"]]
    g = next(x for x in got if x.decide == d)
    assert k("Q6") not in g.choice, "SE05 needs a bar at d"
    assert k("Z00") in g.choice, "a non-payer scores 0 and stays in the choice set"
    assert k("Q3") not in g.long, "dividends are put on d's share basis (divided by the splits after them)"
    assert k("Q4") in g.long, "D_pred is the LATEST predicted ex-date's amount"
    assert sorted(w.keys[x] for x in g.long) == want_long
    assert sorted(w.keys[x] for x in g.short) == want_short, (
        "the short leg: the eight off-month payers, then the four LATEST zero-score keys (one order, R4)")


def n2_world():
    """90 keys with designed sector sizes (choice-set keys): XLB 8, XLE 6, XLF 12, XLI 10, XLK 12, XLP 10, XLU 12,
    XLV 6, XLY 14. Fund volumes steady except the designed weeks; designed sector-fund returns in those weeks."""
    sizes = {"XLB": 8, "XLE": 6, "XLF": 12, "XLI": 10, "XLK": 12, "XLP": 10, "XLU": 12, "XLV": 6, "XLY": 14}
    keys = shuffled(keylist("N", 90), 21)
    w = S.blank_world("2016-01-04", "2017-06-30", keys, seed=22)
    i = 0
    for f, n in sizes.items():
        for name in keys[i:i + n]:
            w.sector[w.sessions.to_period("M") >= pd.Period("2016-05", "M"), w.k(name)] = S.SECTORS.index(f)
        i += n
    return w


def design_week(w, friday: str, pressured: dict):
    """In the week ending `friday`: the funds in `pressured` trade twice their volume and return RR (against SPY)
    from the previous week-end to this one."""
    d = w.i(friday)
    mon = S.monday_of(T(friday))
    week = np.flatnonzero((w.sessions >= mon) & (w.sessions <= T(friday)))
    prev = w.i(S.WE(mon - pd.Timedelta(days=3)))
    spy = w.funds["SPY"]["adj_close"]
    r_spy = spy[d] / spy[prev] - 1.0
    for f, rr in pressured.items():
        w.funds[f]["volume"][week] *= 2.0
        p = w.funds[f]["adj_close"]
        p[d] = p[prev] * (1.0 + r_spy + rr)
    return d


def test_R6_N2_pressured_sectors_the_a_b_rule_cash_weeks_ties_by_ticker_and_no_sign_condition():
    w = n2_world()
    # week 1: pressured XLB +3%, XLE -2%, XLK +1%, XLV -4% against SPY: order (score = -RR) XLV, XLE, XLK, XLB;
    #   a = 2 (XLV 6 + XLE 6 >= 10), b = 2 (XLB 8 + XLK 12), a + b = 4 <= p = 4: long XLV, XLE; short XLK, XLB.
    d1 = design_week(w, "2017-03-10", {"XLB": 0.03, "XLE": -0.02, "XLK": 0.01, "XLV": -0.04})
    # week 2: pressured XLV, XLE, XLB: a = 2, b = 2 (XLB 8 + XLE 6), a + b = 4 > p = 3: cash.
    d2 = design_week(w, "2017-03-24", {"XLV": -0.04, "XLE": -0.02, "XLB": 0.03})
    # week 3: one pressured sector: cash.
    d3 = design_week(w, "2017-04-07", {"XLY": -0.03})
    # week 4: XLF and XLU tie exactly (one price path), XLY above them: a = 1 (XLY 14); the tie goes by ticker, XLF
    #   before XLU, so XLU is last: b = 1, short XLU (not XLF).
    d4 = design_week(w, "2017-04-21", {"XLY": -0.03, "XLF": 0.02})
    w.funds["XLU"]["adj_close"] = w.funds["XLF"]["adj_close"].copy()
    wk4 = np.flatnonzero((w.sessions >= T("2017-04-17")) & (w.sessions <= T("2017-04-21")))
    w.funds["XLU"]["volume"][wk4] *= 2.0
    # week 5: four pressured sectors, all of which ROSE against SPY: no sign condition, still long the highest score
    d5 = design_week(w, "2017-05-05", {"XLB": 0.05, "XLE": 0.01, "XLK": 0.02, "XLV": 0.005})
    # week 6: the 26-week base is a mean over SESSIONS. XLI trades 40 times its volume in the four-session week of
    #   2017-01-16 (inside the 26 weeks); its volume in the week of 2017-06-09 is 1.3 times the mean over sessions,
    #   under 1.25 times a mean of weekly means. Pressured XLI (score +5%), XLV, XLE, XLB: a = 1 (XLI 10),
    #   b = 2 (XLB 8 + XLE 6), a + b = 3 <= 4: long XLI, short XLE, XLB. Without XLI (p = 3): cash.
    mlk = np.flatnonzero((w.sessions >= T("2017-01-16")) & (w.sessions <= T("2017-01-20")))
    assert len(mlk) == 4
    w.funds["XLI"]["volume"][mlk] *= 40.0
    d6 = design_week(w, "2017-06-09", {"XLV": -0.03, "XLE": 0.01, "XLB": 0.03})
    o6 = S.Oracle(w)
    mon6 = S.monday_of(T("2017-06-09"))
    week6 = np.flatnonzero(o6.monday == mon6)
    prior = [np.flatnonzero(o6.monday == mon6 - pd.Timedelta(weeks=i)) for i in range(1, 27)]
    vol = w.funds["XLI"]["volume"]
    pooled = float(np.mean(vol[np.concatenate(prior)]))
    by_week = float(np.mean([np.mean(vol[x]) for x in prior]))
    vol[week6] = 1.3 * pooled
    assert 1.3 * pooled / by_week < 1.25, "the design: a mean of weekly means would leave XLI unpressured"
    p_xli = w.funds["XLI"]["adj_close"]
    prev6 = w.i(S.WE(mon6 - pd.Timedelta(days=3)))
    spy = w.funds["SPY"]["adj_close"]
    p_xli[d6] = p_xli[prev6] * (1.0 + spy[d6] / spy[prev6] - 1.0 - 0.05)
    o = S.Oracle(w)
    sec = lambda names_: {S.SECTORS[o.sector[d1, k]] for k in names_}          # noqa: E731
    exp = {d: o.sleeve_at("N2", d, d + 1) for d in (d1, d2, d3, d4, d5, d6)}
    assert (sec(exp[d6]["long"]), sec(exp[d6]["short"])) == ({"XLI"}, {"XLE", "XLB"})
    assert (sec(exp[d1]["long"]), sec(exp[d1]["short"])) == ({"XLV", "XLE"}, {"XLK", "XLB"})
    assert exp[d2]["cash"] and exp[d3]["cash"]
    assert (sec(exp[d4]["long"]), sec(exp[d4]["short"])) == ({"XLY"}, {"XLU"})
    assert (sec(exp[d5]["long"]), sec(exp[d5]["short"])) == ({"XLV", "XLE"}, {"XLK", "XLB"})
    got = {x.decide: x for x in (S.from_decision(y) for y in S.make_stack().decisions(S.lsdata(w))["N2"])}
    for d, label in ((d1, "week 1"), (d2, "week 2 (a + b > p: cash)"), (d3, "week 3 (one sector: cash)"),
                     (d4, "week 4 (tie by ticker)"), (d5, "week 5 (no sign condition)"),
                     (d6, "week 6 (the 26-week base is a mean over sessions)")):
        g, e = got[d], exp[d]
        assert g.cash == e["cash"], label
        assert (set(g.long), set(g.short)) == (set(e["long"]), set(e["short"])), (
            f"{label}: long {sorted(sec(g.long))}, short {sorted(sec(g.short))}")
        assert set(g.choice) == set(e["choice"]), label


def n3_world():
    """60 keys; the lists of 2016-11 (m-2) and 2017-02 (m+1) for the decision of 2017-01-31 are designed (every other
    month ranks every key by its position). Rank changes Delta = rank(m-2) - rank(m+1), every rank on a list unique:
      climb100: Delta +100, the largest climbs (seven from 101..107 to 1..7, and one NEW to the list: 201 - 101);
      climb60:  Delta +60, ten tied (nine from 68..76 to 8..16, one NEW: 201 - 141);
      fall150:  Delta -150, nine (17..25 to 167..175); fall100: Delta -100, six tied (26..31 to 126..131);
      the other 27: Delta -28, tied in the middle (32..58 to 60..86)."""
    keys = shuffled(keylist("R", 60), 23)
    w = S.blank_world("2016-01-04", "2017-04-28", keys, seed=24)
    old, new = "2016-11", "2017-02"
    srt = sorted(keys)
    climb100, climb60 = srt[0:8], srt[8:18]
    fall150, fall100 = srt[18:27], srt[27:33]
    rest = srt[33:]
    r_old, r_new = {}, {}
    r_new[climb100[0]] = 101                                       # new to the list
    for j, n in enumerate(climb100[1:]):
        r_old[n], r_new[n] = 101 + j, 1 + j
    r_new[climb60[0]] = 141                                        # new to the list
    for j, n in enumerate(climb60[1:]):
        r_old[n], r_new[n] = 68 + j, 8 + j
    for j, n in enumerate(fall150):
        r_old[n], r_new[n] = 17 + j, 167 + j
    for j, n in enumerate(fall100):
        r_old[n], r_new[n] = 26 + j, 126 + j
    for j, n in enumerate(rest):
        r_old[n], r_new[n] = 32 + j, 60 + j
    assert len(set(r_old.values())) == len(r_old) and len(set(r_new.values())) == len(r_new)
    w.month_ranks[old] = r_old
    w.month_ranks[new] = r_new
    for month, ranks in ((old, r_old), (new, r_new)):
        for t in np.flatnonzero(w.sessions.to_period("M") == pd.Period(month, "M")):
            for k, n in enumerate(w.keys):
                w.U[t, k] = n in ranks
                w.rank[t, k] = ranks.get(n, np.nan)
    return w, dict(climb100=climb100, climb60=climb60, fall150=fall150, fall100=fall100, new=[climb100[0],
                                                                                               climb60[0]])


def test_R6_N3_rank_201_for_a_key_new_to_the_list_and_ties_by_key():
    w, g = n3_world()
    o = S.Oracle(w)
    d = w.i("2017-01-31")
    res = o.sleeve_at("N3", d, d + 1, pd.Period("2017-01", "M"))
    deltas = {w.keys[k]: -res["score"][k] for k in res["choice"]}
    assert all(deltas[n] == 100 for n in g["climb100"]) and all(deltas[n] == 60 for n in g["climb60"])
    assert len(res["choice"]) == 60
    want_short = sorted(g["climb100"] + sorted(g["climb60"])[-4:])
    want_long = sorted(g["fall150"] + sorted(g["fall100"])[:3])
    assert sorted(w.keys[k] for k in res["short"]) == want_short
    assert sorted(w.keys[k] for k in res["long"]) == want_long
    got = [S.from_decision(x) for x in S.make_stack().decisions(S.lsdata(w))["N3"]]
    x = next(y for y in got if y.decide == d)
    assert len(x.choice) == 60, "a key new to the list counts as rank 201: it stays in the choice set"
    assert all(w.k(n) in x.short for n in g["new"][:1]), "a key new to the list climbed from rank 201"
    assert sorted(w.keys[k] for k in x.short) == want_short, (
        "short: the +100 climbers (four of them new, 201 - 101) and the four LATEST of the tied +60")
    assert sorted(w.keys[k] for k in x.long) == want_long, "long: the -150 fallers and the three EARLIEST of the -100"


@pytest.mark.parametrize("name", RANDOM_CASES)
def test_R4_a_choice_set_under_50_puts_a_sleeve_in_T_bills_for_that_month(name):
    # Thirty keys lose eight lone bars each in April 2017 (none in its last five sessions): their April returns fail
    # SP19's and SP12's two thirds, so those two sleeves' choice sets fall under 50 at ME(2017-04).
    case = rcase(name)
    w = case.w.copy()
    apr = np.flatnonzero(w.sessions.to_period("M") == pd.Period("2017-04", "M"))
    o0 = S.Oracle(w)
    d = w.i("2017-04-28")
    ch = o0.sleeve_at("SP19", d, d + 1, pd.Period("2017-04", "M"), legs=False)["choice"]
    rng = np.random.default_rng(5)
    for k in rng.choice(ch, 30, replace=False):
        S.remove_bars(w, int(k), apr[1:16:2])
    S.recompute_segments(w)
    o = S.Oracle(w)
    try:
        decs, ds, ss = o.decisions()
        exp_h = o.held(decs, ss)
    except Ambiguous as exc:
        pytest.skip(f"this world sits on a float boundary: {exc}")
    for s in ("SP19", "SP12"):
        e = next(x for x in decs[s] if x.decide == d)
        assert e.cash and len(e.choice) < 50
    stack = S.make_stack()
    data = S.lsdata(w)
    got = {s: [S.from_decision(x) for x in lst if int(x.until) > ss] for s, lst in stack.decisions(data).items()}
    for s in S.SLEEVES:
        assert_same_decisions(Case(w, {}), decs[s], got[s], s)
    night, day = S.held_of(stack, data)
    assert_weights(w, exp_h["day"], day, "held day weights with two sleeves in cash in May")


# ====================================================================================================== R5: sizing
@pytest.mark.parametrize("name", RANDOM_CASES)
def test_R5_each_sleeve_is_beta_neutral_at_formation_with_gross_one_and_equal_weights_in_a_leg(name):
    case = rcase(name)
    o = case.o
    e = case.expect()
    ss = e["s_star"]
    p = {**S.card_params(), "band": 0.0}
    stack = S.make_stack(p)
    for s in S.SLEEVES:
        cand = [d for d in e["decisions"][s] if not d.cash and d.trade >= ss and
                all(o.hb[d.trade, k] and np.nan_to_num(o.restricted(d.trade)[k]) == 0 for k in d.long + d.short)]
        if not cand:
            continue
        dec = cand[0]
        solo = {x: [ODec(y.sleeve, y.decide, y.trade, y.until, y.choice, (), (), True) for y in e["decisions"][x]]
                for x in S.SLEEVES}
        solo[s] = [y if y is dec else ODec(y.sleeve, y.decide, y.trade, y.until, y.choice, (), (), True)
                   for y in e["decisions"][s]]
        _, day = S.held_of(stack, case.data, S.to_decisions(solo), ss)
        wv = 9.0 * day[dec.trade]
        lo, sh = list(dec.long), list(dec.short)
        b = o.beta(dec.decide)
        gl, gs = wv[lo].sum(), -wv[sh].sum()
        assert gl + gs == pytest.approx(1.0, abs=1e-12), f"{s}: gross {gl + gs}"
        assert np.allclose(wv[lo], gl / len(lo), rtol=1e-12) and np.allclose(wv[sh], -gs / len(sh), rtol=1e-12)
        assert gl == pytest.approx(b[sh].mean() / (b[lo].mean() + b[sh].mean()), rel=1e-9), s
        assert float(wv @ np.nan_to_num(b)) == pytest.approx(0.0, abs=1e-12), f"{s}: beta at formation"
        others = np.setdiff1d(np.arange(o.K), lo + sh)
        assert np.all(wv[others] == 0)
        # constant until the sleeve's next decision (no drift), for keys that trade every day and never stop
        steady = [kk for kk in lo + sh if o.hb[dec.trade:min(dec.until, o.D), kk].all()]
        stopped = {kk for _, kk, _, _ in case.o.held(solo, ss, p)["endings"]}
        for kk in steady:
            if kk not in stopped:
                assert np.all(day[dec.trade:dec.until, kk] == day[dec.trade, kk]), (s, case.w.keys[kk])


# ====================================================================================================== R7: the stack
def mech_world(n_keys=110, seed=31, end="2017-09-29"):
    keys = shuffled(keylist("M", n_keys), seed)
    return S.blank_world("2016-01-04", end, keys, seed=seed + 1)


def test_R7_opposite_positions_in_two_sleeves_cancel():
    w = mech_world(60)
    o = S.Oracle(w)
    a, b, c = sorted(w.keys)[:3]
    decs = hand(o, "2017-01-31", {"SP06": ([a], [b]), "SP11": ([c], [a])})
    p = {**S.neighbour_params(3), "band": 0.0}
    night, day = S.held_of(S.make_stack(p), S.lsdata(w), S.to_decisions(decs), w.i("2017-02-01"))
    t = w.i("2017-02-01")
    assert day[t, w.k(a)] == pytest.approx(0.0, abs=1e-15), "long in SP06 and short in SP11 net to nothing"
    assert day[t, w.k(b)] == pytest.approx(-0.5 / 9, abs=1e-15) and day[t, w.k(c)] == pytest.approx(0.5 / 9, abs=1e-15)


def band_decisions(o, keys):
    """SP19 long 16 keys in February, 17 in March, 18 in April and 19 in May; short 16 others throughout
    (dollar-neutral: each long key's target is (0.5 / 9) / n)."""
    longs, shorts = keys[:19], keys[19:35]
    spec = {T("2017-01-31"): (longs[:16], shorts), T("2017-02-28"): (longs[:17], shorts),
            T("2017-03-31"): (longs[:18], shorts), T("2017-04-28"): (longs[:19], shorts)}
    return hand(o, "2017-01-31", {"SP19": spec}), longs


def test_R7_the_band_compares_the_target_with_the_held_weight_at_0_0002():
    # Changes of an old key's target: 1/16 -> 1/17 is (0.5/9)/272 = 0.000204 (>= 0.0002: trades); 1/17 -> 1/18 is
    # 0.000182 (holds at 1/17); 1/18 -> 1/19 is under the band from the TARGET, but 0.000344 from the HELD 1/17:
    # trades.
    w = mech_world(60)
    o = S.Oracle(w)
    decs, longs = band_decisions(o, sorted(w.keys))
    p = S.neighbour_params(3)
    night, day = S.held_of(S.make_stack(p), S.lsdata(w), S.to_decisions(decs), w.i("2017-02-01"))
    k = w.k(longs[0])
    v = 0.5 / 9
    f = {m: w.i(S.FS(m)) for m in ("2017-02", "2017-03", "2017-04", "2017-05")}
    assert day[f["2017-02"], k] == pytest.approx(v / 16, abs=1e-15)
    assert day[f["2017-03"], k] == pytest.approx(v / 17, abs=1e-15), "a change of 0.000204 trades"
    assert day[f["2017-04"], k] == pytest.approx(v / 17, abs=1e-15), "a change of 0.000182 is held"
    assert day[f["2017-05"], k] == pytest.approx(v / 19, abs=1e-15), (
        "the band compares the new target with the HELD weight (1/17), not with the last target (1/18)")
    assert day[f["2017-04"], w.k(longs[17])] == pytest.approx(v / 18, abs=1e-15), "a new key is bought"
    exp = o.held(decs, w.i("2017-02-01"), p)
    assert_weights(w, exp["day"], day, "held weights")


@pytest.mark.parametrize("nudge", ["at the band", "1e-9 above the change"])
def test_R7_a_change_exactly_at_the_band_trades_and_one_just_under_it_holds(nudge):
    # R7 step 1: |T - H-| >= band trades. No real change equals 0.0002 in floating point, so the band parameter is set
    # to the exact change d of the class's own targets (read with band 0); with band d it trades, with d + 1e-9 not
    # (an allowance of 1e-12 for float noise is fine either way).
    w = mech_world(60)
    o = S.Oracle(w)
    decs, longs = band_decisions(o, sorted(w.keys))
    data = S.lsdata(w)
    p = S.neighbour_params(3)
    start = w.i("2017-02-01")
    _, t0 = S.held_of(S.make_stack({**p, "band": 0.0}), data, S.to_decisions(decs), start)
    k = w.k(longs[0])
    f2, f3 = w.i("2017-02-01"), w.i("2017-03-01")
    d = abs(t0[f3, k] - t0[f2, k])
    assert 0.0002 < d < 0.00021
    band = d if nudge == "at the band" else d + 1e-9
    _, day = S.held_of(S.make_stack({**p, "band": band}), data, S.to_decisions(decs), start)
    assert day[f2, k] == t0[f2, k]
    assert day[f3, k] == (t0[f3, k] if nudge == "at the band" else t0[f2, k])


def cap_decisions(o, keys, a_from=50, a_to=51):
    """Every sleeve (N2 every week) long A[0:50] and short B[0:50] in February (gross 1: each key 0.01); in March the
    monthly sleeves are long A[0:51]: the old longs' targets fall by less than the band, so after the band the book
    is above 1."""
    A, B = keys[:60], keys[60:110]
    spec = {s: {T("2017-01-31"): (A[:a_from], B[:50]), T("2017-02-28"): (A[:a_to], B[:50]),
                T("2017-03-31"): (A[:a_to], B[:50])} for s in S.MONTHLY}
    spec["N2"] = (A[:50], B[:50])
    return hand(o, "2017-01-31", spec), A, B


def test_R7_the_cap_resets_every_key_held_above_its_target_when_the_book_is_over_one():
    w = mech_world(110, end="2017-05-31")
    o = S.Oracle(w)
    decs, A, B = cap_decisions(o, sorted(w.keys))
    p = S.neighbour_params(3)
    start = w.i("2017-02-01")
    night, day = S.held_of(S.make_stack(p), S.lsdata(w), S.to_decisions(decs), start)
    t = w.i("2017-03-01")
    tgt_old = (8 * 0.5 / 51 + 0.01) / 9
    assert abs(tgt_old - 0.01) < 0.0002, "the design: the old longs' targets move by less than the band"
    assert np.abs(day[start]).sum() == pytest.approx(1.0, abs=1e-12)
    for name in A[:50]:
        assert day[t, w.k(name)] == pytest.approx(tgt_old, abs=1e-14), (
            "after the band the book is 1.0087: EVERY key held above its target is set to its target")
    assert day[t, w.k(A[50])] == pytest.approx(8 * 0.5 / 51 / 9, abs=1e-14)
    assert np.abs(day[t]).sum() == pytest.approx(1.0, abs=1e-12)
    exp = o.held(decs, start, p)
    assert_weights(w, exp["day"], day, "held weights")


def test_R7_the_steps_run_band_cap_rule_201_no_bar_so_only_a_key_without_a_bar_lifts_the_book_over_one():
    # February: every sleeve (N2 every week) long A00..A49 and short B00..B49, 0.01 each (gross 1). On 2017-03-01
    # the monthly sleeves go long A01..A49 (49 keys) and short B00..B50 (51 keys); N2 changes only from 2017-03-06.
    # Targets that day: A00 0.01/9 (N2 only); A01..A49 8/9 x 0.5/49 + 0.01/9 = 0.010181 (under the band: held at
    # 0.01); B00..B49 8/9 x 0.5/51 + 0.01/9 = 0.009826 (under the band: held at 0.01, ABOVE target); B50 new.
    # After the band (A00 moved to its target) the book is 0.99983: no cap. A00 has no bar that day, so step 4 puts
    # it back to 0.01 and the book ends at 1.0087. Had "no bar" come before the cap, the book would have been over 1
    # at the cap, and the cap would have set B00..B49 (and A00, unless spared) to their targets.
    w = mech_world(112, end="2017-05-31")
    keys = sorted(w.keys)
    A, B = keys[:60], keys[60:112]
    t = w.i("2017-03-01")
    S.remove_bars(w, w.k(A[0]), [t])
    S.recompute_segments(w)
    o = S.Oracle(w)
    spec = {s: {T("2017-01-31"): (A[:50], B[:50]), T("2017-02-28"): (A[1:50], B[:51])} for s in S.MONTHLY}
    spec["N2"] = {T(x): (A[:50], B[:50]) for x in ("2017-01-27", "2017-02-03", "2017-02-10", "2017-02-17",
                                                   "2017-02-24")}
    spec["N2"].update({T(x): (A[1:50], B[:51]) for x in ("2017-03-03", "2017-03-10", "2017-03-17", "2017-03-24",
                                                         "2017-03-31")})
    decs = hand(o, "2017-01-31", spec)
    p = S.neighbour_params(3)
    start = w.i("2017-02-01")
    night, day = S.held_of(S.make_stack(p), S.lsdata(w), S.to_decisions(decs), start)
    k = w.k
    t_b = 8 / 9 * 0.5 / 51 + 0.01 / 9
    after_band = 0.01 / 9 + 49 * 0.01 + 50 * 0.01 + 8 / 9 * 0.5 / 51
    assert 1 - 1e-3 < after_band < 1 - 1e-4, "the design: under 1 after the band, over 1 with A00 carried"
    assert day[t - 1, k(A[0])] == pytest.approx(0.01, abs=1e-14)
    assert day[t, k(A[0])] == pytest.approx(0.01, abs=1e-14), "no bar on t: A00 keeps its weight (step 4, last)"
    for name in B[:50]:
        assert day[t, k(name)] == pytest.approx(-0.01, abs=1e-14), (
            f"{name}: held above its target ({-t_b:.6f}) under the band; the cap did not act (0.99983 after the band)")
    assert day[t, k(B[50])] == pytest.approx(-8 / 9 * 0.5 / 51, abs=1e-14)
    assert day[t, k(A[1])] == pytest.approx(0.01, abs=1e-14)
    assert np.abs(day[t]).sum() == pytest.approx(after_band - 0.01 / 9 + 0.01, abs=1e-12)
    assert np.abs(day[t]).sum() > 1.0 + 1e-3, "the book exceeds 1 only through the key without a bar"
    assert day[t + 1, k(A[0])] == pytest.approx(0.01 / 9, abs=1e-14), "sold down at the next open with a bar"
    exp = o.held(decs, start, p)
    assert_weights(w, exp["day"], day, "held weights")


def r201_world():
    """Flat keys (noise 0) so every price is known: the first of March 2017 is t; t-1 = 2017-02-28, t-2 = 02-27."""
    keys = shuffled(keylist("X", 60), 41)
    w = S.blank_world("2016-01-04", "2017-05-31", keys, seed=42, noise=0.0)
    return w


def test_R7_R8_rule_201_blocks_a_new_or_larger_short_and_places_it_at_the_first_open_without_a_restriction():
    w = r201_world()
    t = w.i("2017-03-01")
    ks = sorted(w.keys)
    k = {n: w.k(n) for n in ks}
    # (A): A1's low on t-1 is 15% under the close before: restricted at t (not at t+1)
    w.L[t - 1, k[ks[0]]] = 85.0
    # (A) on t-1's share basis: a 12.00 dividend on t-1 (open 88), low 84: -4.5%, not restricted
    w.dividend[t - 1, k[ks[1]]] = 12.0
    S.set_returns(w, k[ks[1]], np.zeros(len(w.sessions)))
    w.L[t - 1, k[ks[1]]] = 84.0
    # ... and a 2:1 split on t-1 (open 50), low 46: -8%, not restricted
    w.split[t - 1, k[ks[2]]] = 2.0
    S.set_returns(w, k[ks[2]], np.zeros(len(w.sessions)))
    w.L[t - 1, k[ks[2]]] = 46.0
    # (B): A4 opens 12% under the previous close on t: restricted at t
    for a in ("O", "H", "L", "C"):
        getattr(w, a)[t:, k[ks[3]]] *= 0.88
    # (A) across a gap: no bar on t-2; low on t-1 15% under the close of t-3: restricted
    S.remove_bars(w, k[ks[4]], [t - 2])
    w.L[t - 1, k[ks[4]]] = 85.0
    # (A) cannot trigger without a bar on t-1 (a deep low on t-2 does not count at t)
    S.remove_bars(w, k[ks[5]], [t - 1])
    w.L[t - 2, k[ks[5]]] = 80.0
    S.recompute_segments(w)
    o = S.Oracle(w)
    short_new = ks[0:6]
    # held in February: ks[7] long, ks[6] and ks[8] short; all three restricted at t by (A)
    for n in (ks[6], ks[7], ks[8]):
        w.L[t - 1, k[n]] = 85.0
    S.recompute_segments(w)
    o = S.Oracle(w)
    longs = ks[20:40]
    # February: long 13, short 12 (-0.5/12 each); March: long 12, short 8 (-0.5/8 each: ks[6]'s short grows,
    # ks[7] turns short, ks[8] is covered)
    spec = {"SP19": {T("2017-01-31"): (longs[:12] + [ks[7]], [ks[6], ks[8]] + ks[40:50]),
                     T("2017-02-28"): (longs[:12], short_new + [ks[6], ks[7]])}}
    decs = hand(o, "2017-01-31", spec)
    p = S.neighbour_params(3)
    start = w.i("2017-02-01")
    night, day = S.held_of(S.make_stack(p), S.lsdata(w), S.to_decisions(decs), start)
    exp = o.held(decs, start, p)
    tgt = exp["target"]
    assert all(tgt[t, k[n]] < 0 for n in short_new + [ks[6], ks[7]])
    assert day[t, k[ks[0]]] == 0.0, "(A): the low of t-1 10% or more under the close before it"
    assert day[t + 1, k[ks[0]]] == pytest.approx(tgt[t + 1, k[ks[0]]], abs=1e-15), (
        "a blocked short is placed at the first open without a restriction")
    assert day[t, k[ks[1]]] == pytest.approx(tgt[t, k[ks[1]]], abs=1e-15), "(A) on t-1's basis: the dividend"
    assert day[t, k[ks[2]]] == pytest.approx(tgt[t, k[ks[2]]], abs=1e-15), "(A) on t-1's basis: the split"
    assert day[t, k[ks[3]]] == 0.0, "(B): a night return into t of -10% or worse"
    assert day[t, k[ks[4]]] == 0.0, "(A) across a gap uses the last close before t-1"
    assert day[t, k[ks[5]]] == pytest.approx(tgt[t, k[ks[5]]], abs=1e-15), "(A) cannot trigger without a bar on t-1"
    assert day[t, k[ks[6]]] == pytest.approx(day[t - 1, k[ks[6]]], abs=1e-15), "a larger short is not allowed"
    assert day[t, k[ks[7]]] == 0.0, "a long may be sold but not turned short"
    assert day[t - 1, k[ks[8]]] < 0 and day[t, k[ks[8]]] == 0.0, "covering a short is allowed when restricted"
    assert day[t - 1, k[ks[6]]] == pytest.approx(-0.5 / 12 / 9, abs=1e-15) and tgt[t, k[ks[6]]] == pytest.approx(
        -0.5 / 8 / 9, abs=1e-15)
    assert_weights(w, exp["day"], day, "held weights")


def test_R7_R9_a_key_without_a_bar_is_not_traded_and_its_gap_counts_in_the_first_night_after():
    # G is long in February (1 of 12 in SP19's long leg); March's leg has 11, so its target rises at t = 2017-03-01,
    # a day G has no bar (and an ex-date of 5.00). The weight is carried through t (no trade, no cost, no return)
    # and bought up at t+1. The move across the gap, 100 -> (100 - 5) -> 105, is 105/95 - 1 and counts in night[t+1]
    # with the weight carried from February.
    w = r201_world()
    ks = sorted(w.keys)
    t = w.i("2017-03-01")
    g = w.k(ks[0])
    S.remove_bars(w, g, [t])
    w.dividend[t, g] = 5.0
    for a in ("O", "H", "L", "C"):
        getattr(w, a)[t + 1:, g] = 105.0
    S.recompute_segments(w)
    assert np.isnan(w.night[t + 1, g]), "LSData's night after a gap is NaN (as the panel's): the build bridges it"
    o = S.Oracle(w)
    spec = {"SP19": {T("2017-01-31"): ([ks[0]] + ks[10:21], ks[30:42]), T("2017-02-28"): ([ks[0]] + ks[10:20],
                                                                                            ks[30:42])}}
    decs = hand(o, "2017-01-31", spec)
    p = S.neighbour_params(3)
    start = w.i("2017-02-01")
    data = S.lsdata(w)
    night, day = S.held_of(S.make_stack(p), data, S.to_decisions(decs), start)
    h0, h1 = 0.5 / 12 / 9, 0.5 / 11 / 9
    assert day[t - 1, g] == pytest.approx(h0, abs=1e-15)
    assert day[t, g] == pytest.approx(h0, abs=1e-15), "no daily bar on t: the held weight is kept (R7 step 4)"
    assert day[t + 1, g] == pytest.approx(h1, abs=1e-15), "traded at the next open with a bar"
    assert_weights(w, o.held(decs, start, p)["day"], day, "held weights")
    # the engine on G alone
    nw, dw = np.zeros_like(night), np.zeros_like(day)
    nw[:, g], dw[:, g] = night[:, g], day[:, g]
    end = w.i("2017-03-10")
    res = S.run_engine(nw, dw, data, S.make_costs({}), start, end)
    net = S.on_days(S.series_of(res, "net"), w.sessions, start, end)
    tr = S.on_days(S.series_of(res, "trading"), w.sessions, start, end)
    rfn = lambda i: w.rf[i - 1] * (w.sessions[i] - w.sessions[i - 1]).days / 360       # noqa: E731
    assert tr[t - start] == 0.0, "nothing is traded in a key without a bar"
    assert net[t - start] == pytest.approx(h0 * (0.0 - rfn(t)), abs=1e-15), "no return on the day without a bar"
    rate = max(0.15e-4, 0.5 * 0.01 / 105.0) + 0.35e-4
    want = (1 + h0 * (105.0 / 95.0 - 1 - rfn(t + 1))) * (1 - (h1 - h0) * rate) - 1
    assert net[t + 1 - start] == pytest.approx(want, abs=1e-15), (
        "the gap's move, the 5.00 dividend in, counts in the first night after it")


# ====================================================================================================== R8: costs
def cost_world():
    keys = ["CA", "CB", "CC", "CD", "CE", "CF"] + keylist("CZ", 54)
    w = S.blank_world("2016-01-04", "2019-06-28", keys, seed=51, noise=0.0)
    k = w.k("CC")
    for a in ("O", "L"):
        getattr(w, a)[:, k] = 10.0                     # half a cent over the OPEN, 10.00, is 5 bp
    for a in ("H", "C"):
        getattr(w, a)[:, k] = 12.5                     # (over the close, 12.50, it would be 4 bp)
    k = w.k("CF")
    for a in ("O", "H", "L", "C"):
        getattr(w, a)[:, k] = 500.0                    # half a cent over 500 is 0.1 bp: the 0.15 bp floor
    S.recompute_segments(w)
    entries = {"CA": {"rest": {2015: 2.0, 2019: 4.0}},
               "CB": {"rest": {2017: 0.05}},
               "CD": {"open": {2017: 9.0}},
               "CE": {"rest": {2016: 1.0, 2017: 3.0, 2018: 2.0}, "open": {2017: 12.0}}}
    return w, entries


def test_R8_the_trading_cost_of_conventions_1_4_nearest_year_earlier_on_a_tie_floor_and_half_a_cent():
    w, entries = cost_world()
    D, K = len(w.sessions), len(w.keys)
    day = np.zeros((D, K))
    moves = {"2016-06-01": 0.10, "2017-06-01": -0.10, "2018-06-01": 0.05, "2019-03-01": -0.02}
    for dt, x in moves.items():
        day[w.i(dt):] += x
    night = np.zeros((D, K))
    night[1:] = day[:-1]
    rate = {"CA": {2016: 2.35, 2017: 2.35, 2018: 4.35, 2019: 4.35},   # 2017: 2015 and 2019 tie, the earlier
            "CB": {2017: 0.5, 2016: 0.5, 2018: 0.5, 2019: 0.5},       # max(0.15, 0.05) + 0.35
            "CC": {y: 5.35 for y in (2016, 2017, 2018, 2019)},          # half a cent over 10.00
            "CD": {y: 0.5 * 0.01 / 100 * 1e4 + 0.35 for y in (2016, 2017, 2018, 2019)},   # no rest value: half a cent
            "CE": {2016: 1.35, 2017: 3.35, 2018: 2.35, 2019: 2.35},
            "CF": {y: 0.5 for y in (2016, 2017, 2018, 2019)}}            # floor 0.15 + 0.35
    names = list(rate)
    for n in names:
        day[:, w.k(n)] *= 1.0
    mask = np.zeros(K, dtype=bool)
    mask[[w.k(n) for n in names]] = True
    day[:, ~mask] = 0.0
    night[:, ~mask] = 0.0
    data = S.lsdata(w)
    start, end = w.i("2016-03-01"), D - 2
    res = S.run_engine(night, day, data, S.make_costs(entries), start, end)
    tr = S.on_days(S.series_of(res, "trading"), w.sessions, start, end)
    for dt, x in moves.items():
        i = w.i(dt)
        y = int(dt[:4])
        want = sum(abs(x) * rate[n][y] / 1e4 for n in names)
        assert tr[i - start] == pytest.approx(want, rel=1e-9, abs=1e-15), dt
    others = np.ones(len(tr), dtype=bool)
    others[[w.i(dt) - start for dt in moves]] = False
    assert np.all(tr[others] == 0), "only changes of held weight pay"
    o = S.Oracle(w)
    exp = o.engine(night, day, start, end, entries)
    assert np.allclose(tr, exp["trading"][start:end + 1], rtol=1e-9, atol=1e-15)
    g4 = S.run_engine(night, day, data, S.scaled(S.make_costs(entries), 2.0), start, end)
    assert np.allclose(S.on_days(S.series_of(g4, "trading"), w.sessions, start, end), 2 * tr, rtol=1e-12, atol=0)


def test_R8_buys_sells_short_sales_and_covers_pay_the_same_rate_on_the_change_and_the_entry_at_the_start():
    w, entries = cost_world()
    D, K = len(w.sessions), len(w.keys)
    k = w.k("CE")
    day = np.zeros((D, K))
    seq = [("2017-02-01", 0.2), ("2017-02-02", -0.1), ("2017-02-03", 0.05), ("2017-02-06", -0.3),
           ("2017-02-07", 0.0)]
    for dt, x in seq:
        day[w.i(dt):, k] = x
    night = np.zeros((D, K))
    night[1:] = day[:-1]
    start = w.i("2017-02-01")
    res = S.run_engine(night, day, S.lsdata(w), S.make_costs(entries), start, w.i("2017-02-10"))
    tr = S.on_days(S.series_of(res, "trading"), w.sessions, start, w.i("2017-02-10"))
    prev = 0.0
    for dt, x in seq:
        assert tr[w.i(dt) - start] == pytest.approx(abs(x - prev) * 3.35e-4, rel=1e-12), dt
        prev = x
    assert tr[0] == pytest.approx(0.2 * 3.35e-4, rel=1e-12), "the first position pays its entry at the start"
    assert tr[-1] == 0.0, "no exit cost for a position open at the end"


def borrow_world():
    keys = keylist("BW", 60)
    w = S.blank_world("2016-01-04", "2017-06-30", keys, seed=61, noise=0.0)
    w.rf[:] = 0.02
    fri = w.i("2017-02-03")
    w.rf[fri] = 0.03
    w.rf[fri + 1:] = 0.05                                       # Monday 2017-02-06 onward
    return w


def test_R8_borrow_fee_and_bill_charge_accrue_in_night_segments_over_calendar_days_on_the_previous_rate():
    w = borrow_world()
    D, K = len(w.sessions), len(w.keys)
    ks, kl = w.k("BW00"), w.k("BW01")
    day = np.zeros((D, K))
    a = w.i("2017-02-01")
    day[a:, ks] = -0.3
    day[a:, kl] = 0.3
    night = np.zeros((D, K))
    night[1:] = day[:-1]
    end = w.i("2017-02-10")
    data = S.lsdata(w)
    res = S.run_engine(night, day, data, S.make_costs({}), a, end)
    sess = w.sessions
    bor = S.on_days(S.series_of(res, "borrow"), sess, a, end)
    bill = S.on_days(S.series_of(res, "bill"), sess, a, end)
    net = S.on_days(S.series_of(res, "net"), sess, a, end)
    mon = w.i("2017-02-06")
    tue = w.i("2017-02-07")
    assert bor[0] == 0.0 and bill[0] == 0.0, "nothing is short over night[S*]"
    assert bor[mon - a] == pytest.approx(0.01 * 3 / 360 * 0.3, rel=1e-12), "Friday to Monday: three calendar days"
    assert bill[mon - a] == pytest.approx(0.03 * 3 / 360 * 0.3, rel=1e-12), "the bill charge uses rf(t-1), Friday's"
    assert bor[tue - a] == pytest.approx(0.01 * 1 / 360 * 0.3, rel=1e-12)
    assert bill[tue - a] == pytest.approx(0.05 * 1 / 360 * 0.3, rel=1e-12)
    # flat prices: the long earns nothing over cash (-0.3 rfn), the short has no cash credit (bill) and pays the fee
    for t in (mon, tue):
        rfn = w.rf[t - 1] * (sess[t] - sess[t - 1]).days / 360
        assert net[t - a] == pytest.approx(-0.3 * rfn - 0.3 * rfn - 0.01 * (sess[t] - sess[t - 1]).days / 360 * 0.3
                                           + 0.3 * rfn, rel=1e-9)
    g4 = S.run_engine(night, day, data, S.scaled(S.make_costs({}), 2.0), a, end)
    assert np.allclose(S.on_days(S.series_of(g4, "borrow"), sess, a, end), 2 * bor, rtol=1e-12, atol=0)
    assert np.allclose(S.on_days(S.series_of(g4, "bill"), sess, a, end), bill, rtol=1e-12, atol=0), (
        "G4 doubles trading and the borrow fee, never the bill charge")


def test_R8_a_short_pays_the_dividend_through_total_returns():
    w = borrow_world()
    w.rf[:] = 0.0
    D, K = len(w.sessions), len(w.keys)
    k = w.k("BW02")
    e = w.i("2017-02-08")
    w.dividend[e, k] = 5.0
    S.set_returns(w, k, np.zeros(D))                           # the open drops by the dividend: night (total) = 0
    S.recompute_segments(w)
    assert w.night[e, k] == pytest.approx(0.0, abs=1e-15)
    day = np.zeros((D, K))
    a = w.i("2017-02-01")
    day[a:, k] = -0.2
    night = np.zeros((D, K))
    night[1:] = day[:-1]
    res = S.run_engine(night, day, S.lsdata(w), S.make_costs({}), a, w.i("2017-02-10"))
    net = S.on_days(S.series_of(res, "net"), w.sessions, a, w.i("2017-02-10"))
    c = (w.sessions[e] - w.sessions[e - 1]).days
    assert net[e - a] == pytest.approx(-0.01 * c / 360 * 0.2, abs=1e-15), (
        "a short gains nothing from the price drop on an ex-date (the panel's night is a total return)")


def test_R8_a_day_is_its_night_and_its_day_compounded():
    w = borrow_world()
    w.rf[:] = 0.0
    D, K = len(w.sessions), len(w.keys)
    k = w.k("BW03")
    t = w.i("2017-02-08")
    r = np.zeros(D)
    r[t] = (1.02 * 1.03) - 1.0
    S.set_returns(w, k, r, night_part=0.02 / r[t])
    S.recompute_segments(w)
    assert w.night[t, k] == pytest.approx(0.02, abs=1e-12) and w.day[t, k] == pytest.approx(0.03 / 1.0, rel=1e-3)
    day = np.zeros((D, K))
    day[w.i("2017-02-01"):, k] = 0.5
    night = np.zeros((D, K))
    night[1:] = day[:-1]
    a = w.i("2017-02-01")
    res = S.run_engine(night, day, S.lsdata(w), S.make_costs({}), a, w.i("2017-02-10"))
    net = S.on_days(S.series_of(res, "net"), w.sessions, a, w.i("2017-02-10"))
    n, d = 0.5 * w.night[t, k], 0.5 * w.day[t, k]
    assert net[t - a] == pytest.approx((1 + n) * (1 + d) - 1, abs=1e-15)
    assert abs((1 + n) * (1 + d) - 1 - (n + d)) > 1e-5


# ====================================================================================== R8 and R9 on random worlds
@pytest.mark.parametrize("name", RANDOM_CASES)
def test_R7_R9_held_weights_match_the_card_on_every_segment(name):
    case = rcase(name)
    e = case.expect()
    night, day = case.got_held()
    assert_weights(case, e["held"]["night"], night, "night held weights")
    assert_weights(case, e["held"]["day"], day, "day held weights")


@pytest.mark.parametrize("name", RANDOM_CASES)
def test_R8_the_engine_on_the_classs_held_weights_matches_the_card_day_by_day(name):
    case = rcase(name)
    e = case.expect()
    ss = e["s_star"]
    end = len(case.w.sessions) - 2
    night, day = case.got_held()
    res = S.run_engine(night, day, case.data, S.make_costs(case.entries), ss, end)
    exp = case.o.engine(e["held"]["night"], e["held"]["day"], ss, end, case.entries, endings=e["held"]["endings"])
    sess = case.w.sessions
    allow = np.zeros(len(sess))
    rates = case.o.rates(case.entries)
    for t, k, kind, h in e["held"]["endings"]:            # a stopped holding's sale at its last close: allowed
        allow[t:t + 2] += abs(h) * np.nanmax(rates[:, k]) * 1.01
    for kind in ("net", "trading", "borrow", "bill"):
        got = S.on_days(S.series_of(res, kind), sess, ss, end)
        want = exp[kind][ss:end + 1]
        tol = ATOL_R + allow[ss:end + 1]
        bad = np.abs(got - want) > tol
        assert not bad.any(), (f"{kind}: {int(bad.sum())} days differ; first {sess[ss + np.flatnonzero(bad)[0]].date()}"
                               f": expected {want[bad][0]!r}, got {got[bad][0]!r}")
    assert {kind for _, _, kind, _ in e["held"]["endings"]} <= {"stopped", "failed"}


@pytest.mark.parametrize("name", RANDOM_CASES)
def test_R8_G4_doubles_trading_and_the_borrow_fee_never_the_bill_and_S_star_pays_its_entry(name):
    case = rcase(name)
    ss = case.expect()["s_star"]
    end = len(case.w.sessions) - 2
    night, day = case.got_held()
    costs = S.make_costs(case.entries)
    r1 = S.run_engine(night, day, case.data, costs, ss, end)
    r2 = S.run_engine(night, day, case.data, S.scaled(costs, 2.0), ss, end)
    sess = case.w.sessions
    get = lambda r, kind: S.on_days(S.series_of(r, kind), sess, ss, end)          # noqa: E731
    assert np.allclose(get(r2, "trading"), 2 * get(r1, "trading"), rtol=1e-12, atol=0)
    assert np.allclose(get(r2, "borrow"), 2 * get(r1, "borrow"), rtol=1e-12, atol=0)
    assert np.allclose(get(r2, "bill"), get(r1, "bill"), rtol=1e-12, atol=0)
    assert get(r1, "bill").sum() > 0 and get(r1, "borrow").sum() > 0
    rates = case.o.rates(case.entries)
    assert get(r1, "trading")[0] == pytest.approx(float((np.abs(day[ss]) * rates[ss]).sum()), rel=1e-12)
    assert get(r1, "borrow")[0] == 0.0 and get(r1, "bill")[0] == 0.0, "on S* nothing is held over the night"
    d_gross = float((day[ss] * case.o.seg_day[ss]).sum())
    assert get(r1, "net")[0] == pytest.approx(d_gross - get(r1, "trading")[0], abs=1e-15), (
        "S* has no night: its result is the day segment less the entry cost")


@pytest.mark.parametrize("name", RANDOM_CASES)
def test_R9_trades_are_runs_of_one_sign_on_the_classs_held_weights(name):
    case = rcase(name)
    e = case.expect()
    ss = e["s_star"]
    end = len(case.w.sessions) - 2
    night, day = case.got_held()
    res = S.run_engine(night, day, case.data, S.make_costs(case.entries), ss, end)
    n = len(S.trades_of(res))
    assert n in (S.Oracle.trade_count(night, day, ss, end), S.Oracle.trade_count(night, day, ss, end + 1)), (
        f"{n} trades; runs of one sign give {S.Oracle.trade_count(night, day, ss, end)}")


def test_R9_a_switch_from_long_to_short_ends_a_trade_and_a_resize_does_not():
    w = borrow_world()
    D, K = len(w.sessions), len(w.keys)
    a, b = w.k("BW04"), w.k("BW05")
    day = np.zeros((D, K))
    s0 = w.i("2017-02-01")
    day[s0:s0 + 3, a] = 0.1
    day[s0 + 3:s0 + 6, a] = -0.1                                # sign switch: a second trade
    day[s0 + 8:s0 + 10, a] = 0.05
    day[s0 + 10:s0 + 12, a] = 0.08                              # resize: the same trade
    day[s0:, b] = 0.2
    night = np.zeros((D, K))
    night[1:] = day[:-1]
    res = S.run_engine(night, day, S.lsdata(w), S.make_costs({}), s0, s0 + 20)
    tr = S.trades_of(res)
    assert len(tr) == 4
    if "key" in getattr(tr, "columns", []):
        assert sorted(tr["key"].astype(str).value_counts().to_dict().items()) == [("BW04", 3), ("BW05", 1)]


def stop_world():
    """60 keys (sorted names). L = 2017-03-14. ST00, ST03 and ST04 have no bar on the six sessions after L, then trade
    again (stopped: their closes are near the closes 20 sessions before). ST01 and ST02 fall to 40% over the 20
    sessions to L and never trade again (failures)."""
    keys = sorted(keylist("ST", 60))
    w = S.blank_world("2016-01-04", "2017-06-30", keys, seed=71)
    sess = w.sessions
    L = w.i("2017-03-14")
    gap = np.arange(L + 1, L + 7)
    for name in ("ST00", "ST03", "ST04"):
        S.remove_bars(w, w.k(name), gap)
    for name in ("ST01", "ST02"):
        k = w.k(name)
        r = np.r_[0.0, S.Oracle(w).r[1:, k]]
        r[L - 19:L + 1] = 0.4 ** (1 / 20) - 1
        S.set_returns(w, k, r)
        S.remove_bars(w, k, np.arange(L + 1, len(sess)))
    S.recompute_segments(w)
    return w, L


def test_R9_stopped_trading_ends_longs_and_shorts_at_the_close_a_failure_at_zero():
    w, L = stop_world()
    o = S.Oracle(w)
    k = w.k
    longs = ["ST00", "ST01", "ST03"] + [f"ST{i:02d}" for i in range(10, 19)]
    shorts = ["ST02", "ST04"] + [f"ST{i:02d}" for i in range(30, 40)]
    spec = {"SP19": {T("2017-01-31"): (longs, shorts), T("2017-02-28"): (longs, shorts),
                     T("2017-03-31"): (longs, shorts)},
            "N2": {T(x): (["ST03"] + [f"ST{i:02d}" for i in range(20, 29)], [f"ST{i:02d}" for i in range(41, 51)])
                   for x in ("2017-03-10", "2017-03-17", "2017-03-24", "2017-03-31")}}
    decs = hand(o, "2017-01-31", spec)
    p = S.neighbour_params(3)
    start = w.i("2017-02-01")
    data = S.lsdata(w)
    night, day = S.held_of(S.make_stack(p), data, S.to_decisions(decs), start)
    exp = o.held(decs, start, p)
    kinds = {w.keys[kk]: kind for _, kk, kind, _ in exp["endings"]}
    assert kinds == {"ST00": "stopped", "ST01": "failed", "ST02": "failed", "ST03": "stopped", "ST04": "stopped"}
    for name in kinds:
        assert day[L, k(name)] != 0 and night[L + 1, k(name)] == 0, f"{name}: the holding ends at the close of L"
    back, fs_apr = L + 7, w.i("2017-04-03")
    for name in ("ST00", "ST04"):
        assert np.all(day[L + 1:fs_apr, k(name)] == 0), f"{name}: zero until the sleeve's next decision"
        assert day[fs_apr, k(name)] != 0, f"{name}: the sleeve's next decision holds it again"
    n2_next = [d for d in decs["N2"] if d.trade > L][0].trade
    first_back = max(back, n2_next)
    assert np.all(day[L + 1:first_back, k("ST03")] == 0)
    assert day[first_back, k("ST03")] == pytest.approx(0.5 / 10 / 9, abs=1e-15), (
        "N2's next decision holds ST03 again (N2's share only) while SP19's part waits for SP19's next decision")
    assert day[fs_apr, k("ST03")] == pytest.approx(0.5 / 10 / 9 + 0.5 / 12 / 9, abs=1e-15)
    assert_weights(w, exp["night"], night, "night held weights")
    assert_weights(w, exp["day"], day, "day held weights")
    # the engine, one key at a time, on day L: a stopped holding ends at its close (only its day's move); a failed
    # one is worth zero at that close: a long loses its weight, a short gains it
    rfn = w.rf[L - 1] * (w.sessions[L] - w.sessions[L - 1]).days / 360
    c = (w.sessions[L] - w.sessions[L - 1]).days
    for name in ("ST00", "ST01", "ST02", "ST04"):
        kk = k(name)
        nw, dw = np.zeros_like(night), np.zeros_like(day)
        nw[:, kk], dw[:, kk] = night[:, kk], day[:, kk]
        res = S.run_engine(nw, dw, data, S.make_costs({}), start, L + 3)
        net = S.on_days(S.series_of(res, "net"), w.sessions, start, L + 3)
        h = dw[L, kk]
        n_net = h * (w.night[L, kk] - rfn) - (abs(h) * (rfn + 0.01 * c / 360) if h < 0 else 0.0)
        d_net = -h if kinds[name] == "failed" else h * w.day[L, kk]
        want = (1 + n_net) * (1 + d_net) - 1
        assert net[L - start] == pytest.approx(want, abs=1e-12), (name, kinds[name])
        # the sale at the ending pays its cost where the new weight (zero) starts, night[L+1] (CONVENTIONS, Costs):
        # about 1.25 bp of |h| here; nothing else may move the day after the ending
        assert abs(net[L + 1 - start]) <= abs(h) * 3e-4, f"{name}: nothing is held after the ending"
    eng = o.engine(exp["night"], exp["day"], start, len(w.sessions) - 2, {}, endings=exp["endings"])
    res = S.run_engine(night, day, data, S.make_costs({}), start, len(w.sessions) - 2)
    net = S.on_days(S.series_of(res, "net"), w.sessions, start, len(w.sessions) - 2)
    tol = np.full(len(net), ATOL_R)
    tol[L - start:L - start + 2] += 5 * 0.012 * 1e-4                # a stopped holding's sale at its close: allowed
    assert np.all(np.abs(net - eng["net"][start:len(w.sessions) - 1]) <= tol)


# ====================================================================================================== the twin
def twin_world():
    keys = shuffled([f"{c}{i}" for c in "abcdefghijklmn" for i in (1, 2)], 81)
    w = S.blank_world("2016-01-04", "2017-07-31", keys, seed=82)
    return w


def twin_decisions_designed(w):
    """Hand-made decisions with small choice sets for SP06, SP11 and N3 (monthly) and N2 (weekly, three weeks), from
    2017-01-31: legs of two or three keys, keys moving between legs and in and out of the choice sets."""
    ks = sorted(w.keys)
    months = ["2017-01-31", "2017-02-28", "2017-03-31", "2017-04-28", "2017-05-31"]
    weeks = ["2017-01-27", "2017-02-03", "2017-02-10"]
    rng = np.random.default_rng(83)
    out = {}
    for s in S.SLEEVES:
        plan = weeks if s == "N2" else months
        rows = []
        for i, day in enumerate(plan):
            dd = w.i(day)
            until = w.i(plan[i + 1]) + 1 if i + 1 < len(plan) else len(w.sessions)
            if s in ("SP06", "SP11", "N3", "N2"):
                choice = sorted(rng.choice(len(ks), 12, replace=False).tolist())
                if rows and rng.random() < 0.8:                        # carry some legs over
                    prev = rows[-1]
                    keep_l = [x for x in prev.long if x in choice][:2]
                    keep_s = [x for x in prev.short if x in choice and x not in keep_l][:2]
                else:
                    keep_l, keep_s = [], []
                pool = [x for x in choice if x not in keep_l + keep_s]
                lo = keep_l + pool[:3 - len(keep_l)]
                sh = keep_s + [x for x in pool[3 - len(keep_l):]][:3 - len(keep_s)]
                rows.append(ODec(s, dd, dd + 1, until, tuple(choice), tuple(sorted(lo)), tuple(sorted(sh)), False))
            else:
                rows.append(ODec(s, dd, dd + 1, until, tuple(range(len(ks))), (), (), True))
        out[s] = rows
    return out


def test_twin_spells_are_maximal_runs_in_one_leg():
    w = twin_world()
    decs = twin_decisions_designed(w)
    exp = sorted((s, side, w.keys[k], i0, L) for s, side, k, i0, L in S.Oracle.spells(decs))
    got = sorted(S.spell_tuple(sp, decs, list(w.keys)) for sp in S.spells_of(S.to_decisions(decs)))
    assert got == exp


@pytest.mark.parametrize("j", [0, 1, 2, 3, 57, 199])
def test_twin_draws_follow_the_cards_order_seed_and_eligibility_exactly(j):
    w = twin_world()
    o = S.Oracle(w)
    decs = twin_decisions_designed(w)
    exp, dropped = o.twin(decs, np.random.default_rng([43, 0, j]))
    got = S.twin_decisions_of(S.to_decisions(decs), S.lsdata(w), np.random.default_rng([43, 0, j]))
    for s in S.SLEEVES:
        g = [S.from_decision(x) for x in got[s]]
        assert [(x.decide, x.trade, x.until, x.cash) for x in g] == [(x.decide, x.trade, x.until, x.cash)
                                                                     for x in exp[s]], s
        for x, y in zip(g, exp[s]):
            assert (x.long, x.short) == (y.long, y.short), (
                f"twin {j}, {s} at {w.sessions[y.decide].date()}: long {names(Case(w, {}), x.long)}, short "
                f"{names(Case(w, {}), x.short)}; the card's draw gives long {names(Case(w, {}), y.long)}, short "
                f"{names(Case(w, {}), y.short)}")


def test_twin_keys_are_eligible_over_the_whole_spell_and_spells_never_merge():
    # Over 200 seeds on a random world's real decisions (where the oracle finds no spell that needs the fallback):
    # every twin key is in its sleeve's choice set at every decision of its spell, no twin key is held by the same
    # sleeve (either side) at the decision before its spell or right after it, and every leg keeps its size.
    case = rcase("r2")
    e = case.expect()
    bdecs = S.to_decisions(e["decisions"])
    for j in range(200):
        exp, dropped = case.o.twin(e["decisions"], np.random.default_rng([43, 0, j]))
        assert case.o.twin_fallbacks == 0 and dropped == 0
        got = S.twin_decisions_of(bdecs, case.data, np.random.default_rng([43, 0, j]))
        tw = {s: [S.from_decision(x) for x in got[s]] for s in S.SLEEVES}
        for s, side, k, i0, L in S.Oracle.spells(tw):
            for i in range(i0, i0 + L):
                assert k in tw[s][i].choice, f"twin {j}: {s} {side} {case.w.keys[k]} outside the choice set at {i}"
            for i in (i0 - 1, i0 + L):
                if 0 <= i < len(tw[s]):
                    assert k not in tw[s][i].long + tw[s][i].short, (
                        f"twin {j}: {s} {side} spell of {case.w.keys[k]} merges with a twin spell at decision {i}")
        for s in S.SLEEVES:
            assert [(len(x.long), len(x.short)) for x in tw[s]] == [
                (len(x.long), len(x.short)) for x in e["decisions"][s]], "each leg's size at every decision is kept"


def fallback_decisions(w):
    """SP11 at four month-ends. M0's choice set {h, c}: long c, short h. M1 {h, a, c}: long h, short a. M2 {h, b, c}:
    long h, short b. M3 {b, c, d, e, f, g, h}: long d, short e. The draws: M0 long (c or h by the generator), M0 short
    (the other); M1 long h (L = 2): the keys in both choice sets are h and c, both held at M0 (i0-1): none eligible,
    so the choice set at M1 only: {a}; M1 short a: {h, a, c} minus h, c and a: none, also at M1 only: dropped (no
    draw); M2 short b: from {h, b, c} minus a; M3 long and short: from seven keys minus those held at M2. (Numpy keeps
    half of a 64-bit word for small draws, so a stray draw at the drop shows only two draws later: hence M3.)"""
    a, b, c, h, d, e, f, g = (w.k(n) for n in ("a1", "b1", "c1", "h1", "d1", "e1", "f1", "g1"))
    days = ["2017-01-31", "2017-02-28", "2017-03-31", "2017-04-28"]
    sets = [(sorted([h, c]), [c], [h]), (sorted([h, a, c]), [h], [a]), (sorted([h, b, c]), [h], [b]),
            (sorted([b, c, d, e, f, g, h]), [d], [e])]
    rows = []
    for i, (day, (ch, lo, sh)) in enumerate(zip(days, sets)):
        dd = w.i(day)
        until = w.i(days[i + 1]) + 1 if i + 1 < len(days) else len(w.sessions)
        rows.append(ODec("SP11", dd, dd + 1, until, tuple(ch), tuple(lo), tuple(sh), False))
    out = {s: [] for s in S.SLEEVES}
    out["SP11"] = rows
    return out, (a, b, c, h)


@pytest.mark.parametrize("j", [0, 1, 2, 3, 4, 5])
def test_twin_falls_back_to_the_choice_set_at_the_start_and_drops_and_counts_a_spell_with_none(j):
    w = twin_world()
    o = S.Oracle(w)
    decs, (a, b, c, h) = fallback_decisions(w)
    exp, dropped = o.twin(decs, np.random.default_rng([43, 0, j]))
    # M1: the long spell falls back to a, the short spell is dropped; a leg emptied by drops makes the decision
    # T-bills (the lead's reading at integration, 2026-12-12), while a stays drawn and is held at M2.
    assert dropped == 1 and exp["SP11"][1].long == () and exp["SP11"][1].short == () and exp["SP11"][1].cash
    got = S.twin_decisions_of(S.to_decisions(decs), S.lsdata(w), np.random.default_rng([43, 0, j]))
    g = [S.from_decision(x) for x in got["SP11"]]
    assert set(g[0].long + g[0].short) == {c, h}
    assert g[1].long == () and g[1].short == (), "the short spell is dropped, so M1 is T-bills for the twin"
    assert g[2].long == (a,), "no key fit the whole spell: the fallback key a (the choice set at its start only, never \
merging) is held for the rest of its spell"
    assert [(x.long, x.short) for x in g] == [(x.long, x.short) for x in exp["SP11"]]
    assert S.dropped_count(S.to_decisions(decs), S.lsdata(w), np.random.default_rng([43, 0, j])) == 1


def test_twin_keeps_cash_months_and_weeks():
    case = rcase("r2")
    e = case.expect()
    got = S.twin_decisions_of(S.to_decisions(e["decisions"]), case.data, np.random.default_rng([43, 0, 7]))
    for s in S.SLEEVES:
        g = [S.from_decision(x) for x in got[s]]
        assert [x.cash for x in g] == [x.cash for x in e["decisions"][s]]
        assert all(not x.long and not x.short for x in g if x.cash)
    assert any(x.cash for x in e["decisions"]["N2"]) and any(not x.cash for x in e["decisions"]["N2"])


@pytest.mark.parametrize("name", RANDOM_CASES)
@pytest.mark.parametrize("j", [0, 1, 199])
def test_twin_on_a_random_world_draws_and_held_weights_match_the_card(name, j):
    case = rcase(name)
    e = case.expect()
    rng_seed = [43, 0, j]
    exp, _ = case.o.twin(e["decisions"], np.random.default_rng(rng_seed))
    got = S.twin_decisions_of(S.to_decisions(e["decisions"]), case.data, np.random.default_rng(rng_seed))
    gd = {s: [S.from_decision(x) for x in got[s]] for s in S.SLEEVES}
    for s in S.SLEEVES:
        assert [(x.long, x.short, x.cash) for x in gd[s]] == [(x.long, x.short, x.cash) for x in exp[s]], s
    try:
        eh = case.o.held(exp, e["s_star"])
    except Ambiguous as exc:
        pytest.skip(f"this twin's book sits on a float boundary: {exc}")
    night, day = S.held_of(case.stack(), case.data, got, e["s_star"])
    assert_weights(case, eh["day"], day, f"twin {j}: day held weights (betas recomputed for the twin's keys)")
    assert_weights(case, eh["night"], night, f"twin {j}: night held weights")


def test_twin_chance_stacks_and_their_twins_use_the_same_function_and_seeds():
    # The card's seeds: twin j [43, 0, j]; chance stack c [43, 1, c], filled by the same generator; its twins
    # [43, 2, c, j].
    p = S.card_params()
    assert p["twins"]["seed"] == [43, 0] and p["stack_noise_test"]["seeds"] == {"stacks": [43, 1], "twins": [43, 2]}
    case = rcase("r3")
    e = case.expect()
    for c in (0, 5):
        chance, _ = case.o.twin(e["decisions"], np.random.default_rng([43, 1, c]))
        g_chance = S.twin_decisions_of(S.to_decisions(e["decisions"]), case.data, np.random.default_rng([43, 1, c]))
        assert {s: [S.from_decision(x) for x in g_chance[s]] for s in S.SLEEVES} == chance
        tw, _ = case.o.twin(chance, np.random.default_rng([43, 2, c, 3]))
        g_tw = S.twin_decisions_of(g_chance, case.data, np.random.default_rng([43, 2, c, 3]))
        assert {s: [S.from_decision(x) for x in g_tw[s]] for s in S.SLEEVES} == tw


def test_twin_a_key_without_a_beta_at_a_later_decision_uses_its_latest_earlier_beta():
    # Keys whose excess returns are exact multiples of SPY's (betas constant). Z trades only every other session from
    # 70 sessions before 2017-03-31, so it has a beta at that month-end (182 pairs) but not at 2017-04-28 (under 168).
    # Decisions hold Z long in SP19 at both month-ends: at 2017-04-28 its beta is its latest earlier one, 1.3.
    keys = keylist("Y", 60)
    w = S.blank_world("2016-01-04", "2017-06-30", keys, seed=91)
    o0 = S.Oracle(w)
    xs = o0.xf["SPY"]
    bmap = {"Y00": 1.5, "Y01": 0.5, "Y02": 1.0, "Y03": 2.5}
    for name, b in bmap.items():
        r = np.zeros(len(w.sessions))
        r[1:] = o0.rfn[1:] + b * xs[1:]
        S.set_returns(w, w.k(name), r)
    d1, d2 = w.i("2017-03-31"), w.i("2017-04-28")
    A = d1 - 70
    S.remove_bars(w, w.k("Y00"), np.arange(A + 1, len(w.sessions), 2))
    S.recompute_segments(w)
    o = S.Oracle(w)
    z = w.k("Y00")
    assert np.isfinite(o.beta(d1)[z]) and np.isnan(o.beta(d2)[z])
    assert o.beta(d1)[z] == pytest.approx(1.3, rel=1e-9)
    spec = {"SP19": {T("2017-03-31"): (["Y00", "Y01"], ["Y02", "Y03"]),
                     T("2017-04-28"): (["Y00", "Y01"], ["Y02", "Y03"])}}
    decs = hand(o, "2017-03-31", spec)
    p = {**S.card_params(), "band": 0.0}
    start = w.i("2017-04-03")
    night, day = S.held_of(S.make_stack(p), S.lsdata(w), S.to_decisions(decs), start)
    bl, bs = (1.3 + 0.7) / 2, (1.0 + 1.9) / 2
    gl = bs / (bl + bs)
    t2 = d2 + 1
    assert day[t2, w.k("Y01")] == pytest.approx(gl / 2 / 9, rel=1e-9), (
        "Z's latest earlier beta (1.3) sizes the legs at 2017-04-28")
    assert day[t2, w.k("Y02")] == pytest.approx(-(1 - gl) / 2 / 9, rel=1e-9)
    exp = o.held(decs, start, p)
    assert_weights(w, exp["day"], day, "held weights", rtol=1e-8)


# ====================================================================================================== neighbours
@pytest.mark.parametrize("name", RANDOM_CASES)
@pytest.mark.parametrize("which", ["n2", "n3", "n4"])
def test_neighbours_2_3_4_decisions_and_held_weights_match_the_card(name, which):
    case = rcase(name)
    e = case.expect(which)
    got = case.got_decisions(which)
    for s in (S.PUBLISHED if which == "n4" else S.SLEEVES):
        assert_same_decisions(case, e["decisions"][s], got[s], f"{which} {s}")
    if which == "n4":
        assert not ({"N1", "N2", "N3"} & set(got)) or all(
            all(d.cash or not (d.long or d.short) for d in got.get(s, [])) for s in ("N1", "N2", "N3"))
    night, day = case.got_held(which)
    assert_weights(case, e["held"]["day"], day, f"{which}: day held weights")
    assert_weights(case, e["held"]["night"], night, f"{which}: night held weights")


@pytest.mark.parametrize("name", RANDOM_CASES)
def test_neighbour_2_terciles_SP06_first_stage_is_half_and_N2_is_unchanged(name):
    case = rcase(name)
    base = case.expect()["decisions"]
    e = case.expect("n2")["decisions"]
    for d in e["SP06"]:
        if not d.cash:
            n = -(-len(d.choice) // 3)
            assert len(d.long) == n and len(d.short) == n
    assert e["N2"] == base["N2"]
    assert case.got_decisions("n2")["N2"] == case.got_decisions()["N2"]


@pytest.mark.parametrize("name", RANDOM_CASES)
def test_neighbour_3_dollar_neutral_keeps_the_baselines_choice_sets_with_half_a_side(name):
    case = rcase(name)
    base = case.got_decisions()
    dn = case.got_decisions("n3")
    for s in S.SLEEVES:
        assert [d.choice for d in dn[s]] == [d.choice for d in base[s]], s
    e = case.expect("n3")
    ss = e["s_star"]
    p = {**S.neighbour_params(3), "band": 0.0}
    dec = next(d for d in e["decisions"]["SP19"] if not d.cash and d.trade >= ss)
    solo = {x: [ODec(y.sleeve, y.decide, y.trade, y.until, y.choice, (), (), True) for y in e["decisions"][x]]
            for x in S.SLEEVES}
    solo["SP19"] = [y if y is dec else ODec(y.sleeve, y.decide, y.trade, y.until, y.choice, (), (), True)
                    for y in e["decisions"]["SP19"]]
    _, day = S.held_of(S.make_stack(p), case.data, S.to_decisions(solo), ss)
    ok = [k for k in dec.long + dec.short if case.o.hb[dec.trade, k]]
    lo = [k for k in dec.long if k in ok]
    assert np.allclose(9 * day[dec.trade, lo], 0.5 / len(dec.long), rtol=1e-12)


@pytest.mark.parametrize("name", RANDOM_CASES)
def test_neighbour_1_shares_stay_one_ninth_until_every_sleeve_has_63_held_sessions(name):
    # The monthly sleeves first hold at S* (2017-02-01); by ME(2017-04) they have held at most 61 sessions, so the
    # shares are 1/9 through May 2017 whatever N2 did: neighbour 1 equals the baseline there.
    case = rcase(name)
    night1, day1 = case.got_held("n1")
    night0, day0 = case.got_held()
    end = case.w.i("2017-06-01")
    assert np.allclose(day1[:end], day0[:end], atol=1e-15, rtol=0)
    assert np.allclose(night1[:end + 1], night0[:end + 1], atol=1e-15, rtol=0)


def test_neighbour_1_shares_are_proportional_to_one_over_each_sleeves_volatility_when_invested():
    # Hand-made decisions: every sleeve holds five keys a side of its own (disjoint), every period, from
    # 2017-05-01 (a Monday and a month's first session, so N2 and the monthly sleeves start together). Nights are
    # flat and cash is 0, so a session's paper return is its day's. Each sleeve's keys have their own volatility.
    # With the band at 0, a sleeve's share is the sum of |held| over its keys. Shares are 1/9 until ME(2017-07),
    # when every sleeve has 64 held sessions; then (1/sigma) / sum(1/sigma).
    vols = {"SP06": 0.005, "SP11": 0.01, "SP12": 0.02, "SP19": 0.04, "SP27": 0.008, "SE05": 0.015, "N1": 0.03,
            "N2": 0.012, "N3": 0.006}
    keys = keylist("E", 100)
    w = S.blank_world("2016-01-04", "2017-09-29", keys, seed=101)
    w.rf[:] = 0.0
    rng = np.random.default_rng(102)
    groups = {}
    for i, s in enumerate(S.SLEEVES):
        members = keys[10 * i:10 * i + 10]
        groups[s] = members
        for name in members:
            r = rng.normal(0, vols[s], len(w.sessions))
            S.set_returns(w, w.k(name), r, night_part=0.0)
    S.recompute_segments(w)
    o = S.Oracle(w)
    legs = {s: (groups[s][:5], groups[s][5:]) for s in S.SLEEVES}
    decs = hand(o, "2017-04-28", legs)
    assert all(lst[0].trade == w.i("2017-05-01") for lst in decs.values())
    p = {**S.neighbour_params(1), "band": 0.0}
    start = w.i("2017-05-01")
    night, day = S.held_of(S.make_stack(p), S.lsdata(w), S.to_decisions(decs), start)
    share = lambda t, s: float(np.abs(day[t, [w.k(n) for n in groups[s]]]).sum())     # noqa: E731
    for t in (start, w.i("2017-06-15"), w.i("2017-07-31")):
        for s in S.SLEEVES:
            assert share(t, s) == pytest.approx(1 / 9, rel=1e-9), (w.sessions[t].date(), s)
    o.shares(decs, p, S.SLEEVES)
    table = o._share_table[w.i("2017-08-01")]                  # the card's shares for August, set at ME(2017-07)
    assert max(table.values()) / min(table.values()) > 5
    for t in (w.i("2017-08-07"), w.i("2017-08-31")):
        got = {s: share(t, s) for s in S.SLEEVES}
        assert sum(got.values()) == pytest.approx(1.0, abs=1e-9)
        for s in S.SLEEVES:
            assert got[s] == pytest.approx(table[s], rel=0.03), (s, got[s], table[s])


# ====================================================================================================== G0
@pytest.mark.parametrize("mode", ["factors", "blank", "thin"])
def test_G0_corrupting_everything_after_a_decision_leaves_its_decisions_betas_and_held_weights(mode):
    case = rcase("r2")
    w0 = case.w
    base_dec = case.got_decisions()
    base_beta = case.stack().betas(case.data)
    base_night, base_day = case.got_held()
    # the points: a month-end, and the first week-end from May 2017 at which N2 holds stocks (so that a peek at the
    # next session's fund volume could change its legs). Held weights are compared for the keys that trade on each
    # of the six sessions up to the point (stopped trading looks five sessions ahead).
    n2_active = [x.decide for x in case.expect()["decisions"]["N2"] if not x.cash and x.decide >= w0.i("2017-05-01")]
    assert n2_active, "the world should have an active N2 week from May 2017"
    for d in (w0.i("2017-04-28"), n2_active[0]):
        day_ = str(w0.sessions[d].date())
        clean = [k for k in range(len(w0.keys)) if w0.has_bar[d - 5:d + 1, k].all()]
        w = w0.copy()
        rng = np.random.default_rng(d)
        after = slice(d + 1, None)
        n = len(w.sessions) - d - 1
        K = len(w.keys)
        if mode == "factors":
            for a in ("O", "H", "L", "C", "V", "night", "day", "dividend", "spin_value"):
                getattr(w, a)[after] *= rng.uniform(0.5, 1.5, (n, K))
            w.split[after] = np.where(rng.random((n, K)) < 0.02, 2.0, 1.0)
            for f in w.funds:
                w.funds[f]["adj_close"][after] *= rng.uniform(0.5, 1.5, n)
                w.funds[f]["volume"][after] *= rng.uniform(0.2, 5.0, n)
            w.rf[after] *= rng.uniform(0.0, 3.0, n)
        elif mode == "blank":
            for a in ("O", "H", "L", "C", "night", "day"):
                getattr(w, a)[after] = np.nan
            w.V[after] = 0.0
            w.has_bar[after] = False
            w.dividend[after] = 0.0
            for f in w.funds:
                w.funds[f]["adj_close"][after] = np.nan
                w.funds[f]["volume"][after] = 0.0
            w.rf[after] = np.nan
        else:
            hole = rng.random((n, K)) < 0.5
            for a in ("O", "H", "L", "C", "night", "day"):
                x = getattr(w, a)[after]
                x[hole] = np.nan
                getattr(w, a)[after] = x
            v = w.V[after]
            v[hole] = 0.0
            w.V[after] = v
            hb = w.has_bar[after]
            hb[hole] = False
            w.has_bar[after] = hb
            for f in w.funds:
                for c in ("adj_close", "volume"):
                    x = w.funds[f][c][after]
                    x[rng.random(n) < 0.5] = np.nan
                    w.funds[f][c][after] = x
            x = w.rf[after]
            x[rng.random(n) < 0.5] = np.nan
            w.rf[after] = x
        stack = S.make_stack()
        data = S.lsdata(w)
        got = stack.decisions(data)
        for s in S.SLEEVES:
            before = [x for x in base_dec[s] if x.decide <= d]
            after_ = [S.from_decision(x) for x in got[s] if int(x.decide) <= d and int(x.until) > case.expect()[
                "s_star"]]
            assert after_ == before, f"{mode}, {day_}: {s}'s decisions up to the point changed"
        betas = stack.betas(data)
        for dd in [x for x in base_beta if x <= d]:
            if dd in betas:
                a, b = np.asarray(base_beta[dd], float), np.asarray(betas[dd], float)
                assert np.array_equal(np.isfinite(a), np.isfinite(b)) and np.allclose(a[np.isfinite(a)],
                                                                                      b[np.isfinite(b)], rtol=1e-12)
        night, day = S.held_of(stack, data)
        assert np.allclose(day[:d + 1, clean], base_day[:d + 1, clean], atol=1e-15, rtol=0), f"{mode} {day_}"
        assert np.allclose(night[:d + 1, clean], base_night[:d + 1, clean], atol=1e-15, rtol=0), f"{mode} {day_}"


# ============================================================================================== the runner's guard
class Reached(Exception):
    """The run went past the guard: it tried to build data or to record."""


class GuardLab:
    """A made-up lab for the runner's guard: research/ and the ledger in a temporary folder (the ledger holds one
    earlier trial, as the lab's own does); the card's commit, the repository and the data checks answered yes; and
    every way past the guard (building the data, recording in the ledger, reading a stock panel or a fund file)
    stubbed to raise Reached, so that no real data is ever read."""

    def __init__(self, tmp_path, monkeypatch):
        from qlab.research import ledger
        self.mp = monkeypatch
        monkeypatch.setattr(config, "RESEARCH", tmp_path / "research")
        self.db = tmp_path / "lab.db"
        monkeypatch.setattr(config, "DB_PATH", self.db)
        self.reports = tmp_path / "research" / "reports"
        self.reports.mkdir(parents=True)
        con = sqlite3.connect(self.db)
        con.executescript(ledger.SCHEMA)
        con.execute("INSERT INTO trials(hyp_id,family,kind,label,strategy,params,data_until,data_fingerprint,"
                    "code_sha,card_sha,started_at,metrics) VALUES('H000','x','baseline','b','s','{}','2021-12-31','f',"
                    "'c','c','2026-01-01','{}')")
        con.commit()
        con.close()
        self.calls = []

    def arm(self):
        """Imports the build's modules (inside the test, so a missing build fails the test) and sets the stubs."""
        from qlab.data import store
        from qlab.research import cards, ledger, ls_runner, stock_runner
        from qlab.stocks import ls_data
        from qlab.stocks import panel as stock_panel
        mp = self.mp
        mp.setattr(cards, "is_committed", lambda path: True)
        mp.setattr(cards, "code_sha", lambda: "abc1234")
        mp.setattr(stock_runner, "git_status_tracked", lambda: "")
        mp.setattr(stock_runner, "check_data_committed", lambda: None)
        if hasattr(ls_runner, "git_status_tracked"):
            mp.setattr(ls_runner, "git_status_tracked", lambda *a, **k: "")
        if hasattr(ls_runner, "check_data_committed"):
            mp.setattr(ls_runner, "check_data_committed", lambda *a, **k: None)
        if hasattr(ls_runner, "check_repository"):
            mp.setattr(ls_runner, "check_repository", lambda *a, **k: "abc1234")

        def reached(what):
            def f(*a, **k):
                self.calls.append(what)
                raise Reached(what)
            return f
        mp.setattr(ls_data, "build_ls_data", reached("build_ls_data"))
        if hasattr(ls_runner, "build_ls_data"):
            mp.setattr(ls_runner, "build_ls_data", reached("build_ls_data"))
        for name in ("record_trial", "upsert_hypothesis", "record_verdict", "set_status"):
            mp.setattr(ledger, name, reached(name))
        mp.setattr(stock_panel, "build_stock_panel", reached("build_stock_panel"))
        mp.setattr(store, "load", reached("store.load"))
        return ls_runner

    def write(self, v2=("noise_test_v2", "noise_test_stocks_v2", "noise_test_stacks_v2"), ls=None):
        for name in ("noise_test_v2", "noise_test_stocks_v2", "noise_test_stacks_v2"):
            path = self.reports / f"{name}.json"
            if name in v2:
                path.write_text(json.dumps({"ok": True, "official": True}))
            elif path.exists():
                path.unlink()
        path = self.reports / "noise_test_ls_stacks_v2.json"
        if ls is None:
            if path.exists():
                path.unlink()
        else:
            path.write_text(ls if isinstance(ls, str) else json.dumps(ls))

    def rows(self):
        con = sqlite3.connect(self.db)
        try:
            return [con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("hypotheses", "trials",
                                                                                     "verdicts")]
        finally:
            con.close()


@pytest.fixture
def guard_lab(tmp_path, monkeypatch):
    return GuardLab(tmp_path, monkeypatch)


def refused(lab: GuardLab, **reports) -> str:
    ls_runner = lab.arm()
    lab.write(**reports)
    before = lab.rows()
    with pytest.raises(Exception) as info:
        ls_runner.run_prelock("H043")
    assert not isinstance(info.value, Reached), f"the run went past the guard to {info.value}"
    assert lab.calls == [], f"refused only after {lab.calls}"
    assert lab.rows() == before, "something was recorded before the refusal"
    return str(info.value)


@pytest.mark.parametrize("ls", [None, {"ok": True, "official": False}, {"ok": False, "official": True},
                                {"official": True}, "not json at all"],
                         ids=["missing", "not official", "not ok", "no ok", "unreadable"])
def test_runner_refuses_unless_the_ls_noise_report_exists_is_official_and_says_ok(guard_lab, ls):
    msg = refused(guard_lab, ls=ls)
    assert "noise_test_ls_stacks_v2" in msg, f"the refusal should name the L/S noise report: {msg!r}"


def test_runner_refuses_until_gates_v2_is_in_force_even_with_the_ls_report_ok(guard_lab):
    msg = refused(guard_lab, v2=("noise_test_v2", "noise_test_stocks_v2"), ls={"ok": True, "official": True})
    assert "gates v2 is not in force yet" in msg


def test_runner_goes_past_the_guard_when_both_hold(guard_lab):
    ls_runner = guard_lab.arm()
    guard_lab.write(ls={"ok": True, "official": True, "n": 200})
    try:
        ls_runner.run_prelock("H043")
    except Reached:
        return
    except Exception as exc:  # noqa: BLE001
        text = str(exc)
        assert "noise_test_ls_stacks_v2" not in text and "gates v2 is not in force" not in text, (
            f"refused with every report in place: {text}")
        return
    pytest.fail("run_prelock returned without building data or recording (the test stubs both)")
