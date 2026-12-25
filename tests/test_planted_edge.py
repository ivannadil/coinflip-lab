"""The planted-edge test (qlab/research/planted.py, research/drafts/planted-edge/PLAN.md).

What these tests hold: the made-up rule is scored by the lab's own engine and gates (every figure compared with
runner.evaluate), the planted edge has the size it says, nothing real is read and nothing but the report is written, a
rule without an edge does not get through while a large edge does, and the marks are the plan's.

Rule of the plan: while building, only 0% and 30% a year are tried. So no test here runs the plan's own sizes; the page
and the marks are tested on counts written by hand."""
from __future__ import annotations

import builtins
import json
import re
import sqlite3

import numpy as np
import pandas as pd
import pytest

from qlab import cli, config
from qlab.backtest import metrics, stats
from qlab.backtest.engine import CostModel, run_backtest
from qlab.data import store
from qlab.research import gates, ledger, planted, runner
from qlab.strategies.base import Strategy
from tests.synth import panel_from_prices

FUND = "FUND"


class Fixed(Strategy):
    """A rule that holds the fund on given sessions and reads no price."""
    name = "fixed"
    defaults: dict = {}

    def __init__(self, flags, sessions):
        super().__init__()
        self.flags = pd.Series(flags.astype(float), index=sessions)

    @property
    def symbols(self):
        return [FUND]

    def weights(self, panel):
        w = pd.DataFrame({FUND: self.flags.reindex(panel.sessions).fillna(0.0)})
        return w, w.copy()


def _panel(xn, xd, sessions):
    """Prices whose returns above cash are xn and xd: the engine takes the cash interest off each night again."""
    rate = planted.CASH
    gap = np.r_[0.0, np.diff(sessions.to_numpy()).astype("timedelta64[D]").astype(float)]
    night, day = 1.0 + xn + np.r_[0.0, np.full(len(xn) - 1, rate)] * gap / 360.0, 1.0 + xd
    night[0] = 1.0
    level = 100.0 * np.cumprod(np.column_stack([night, day]).ravel())
    return panel_from_prices(sessions, {FUND: level[0::2]}, {FUND: level[1::2]}, rf=rate)


# ------------------------------------------------------------------ the same figures as the lab's engine and gates
@pytest.mark.parametrize("kind", list(planted.KINDS))
def test_every_figure_a_gate_reads_is_the_one_the_labs_own_run_gives(kind):
    d, rng = planted.days(), np.random.default_rng([77, planted.STREAMS[kind]])
    k = planted.KINDS[kind]
    flags = planted.place(k, rng.random(len(planted.periods(k.period)[0])))
    flags[0] = True                                               # held on the very first session: the engine's edge case
    xn, xd = planted.market(rng)
    add = planted.plant(flags, 0.30) / 2.0
    xn, xd, side = xn + add, xd + add, CostModel().side_cost(FUND)
    everything = _panel(xn, xd, d.sessions)
    before = everything.truncate(config.VALIDATION_END)
    rule = Fixed(flags, d.sessions)
    ev, res = runner.evaluate(rule, before, [FUND], "shift", CostModel())
    mine = planted.book(flags[:d.pre], xn[:d.pre], xd[:d.pre], side)
    x = mine.daily()
    assert np.allclose(x, res.daily_excess.to_numpy(), atol=1e-12, rtol=0)
    got = planted.facts(x, d.year[:d.pre], planted.trades(flags[:d.pre]))
    for key, value in got.items():
        assert value == pytest.approx(ev["metrics"][key], abs=1e-9), key
    assert planted.sr_daily(x) == pytest.approx(ev["metrics"]["sr_daily"], abs=1e-12)
    twins = planted.shift_twins(mine)
    assert twins["p_value"] == ev["twins"]["p_value"] and twins["percentile"] == ev["twins"]["percentile"]
    assert mine.daily(gates.COST_STRESS).mean() * 252 == pytest.approx(ev["cost_stress"]["mean_excess_annual"], abs=1e-12)
    assert planted.max_drawdown(x) == pytest.approx(ev["metrics"]["max_drawdown"], abs=1e-12)
    # the lockbox: one run over everything, cut at its first day
    wn, wd = rule.weights(everything)
    cut = run_backtest(wn, wd, everything, CostModel()).slice(config.LOCKBOX_START, None)
    full = planted.book(flags, xn, xd, side).cut(d.pre, len(xn))
    assert np.allclose(full.daily(), cut.daily_excess.to_numpy(), atol=1e-12, rtol=0)
    lab = stats.shift_twins(cut.W, cut.X, cut.cost, n=runner.N_TWINS_SHIFT)
    assert planted.shift_twins(full)["percentile"] == lab["percentile"]
    assert planted.max_drawdown(full.daily()) == pytest.approx(metrics.max_drawdown(cut.daily_excess)[0], abs=1e-12)


def _same_evidence(mine: dict, lab: dict, where: str = "") -> None:
    """Every number handed to the gates by the planted-edge test is the lab's own."""
    for key, value in mine.items():
        if key in ("leak", "kind", "applicable", "label"):
            continue
        if isinstance(value, dict):
            _same_evidence(value, lab[key], f"{where}.{key}")
        elif isinstance(value, list) and value and isinstance(value[0], dict):
            assert len(value) == len(lab[key]), where
            for one, other in zip(value, lab[key]):
                _same_evidence(one, other, f"{where}.{key}")
        else:
            assert value == pytest.approx(lab[key], abs=1e-9, nan_ok=True), f"{where}.{key}"


@pytest.mark.parametrize("i, size", [(0, 0.0), (1, 0.30), (2, 0.0), (3, 0.30)])
def test_the_gates_get_the_labs_own_numbers_and_give_its_verdicts(monkeypatch, i, size):
    """fund_once against runner.evaluate, its slices, neighbours and DSR and its lockbox cut, on the same draws."""
    d, kind = planted.days(), planted.KINDS["monthly"]
    handed, looked = [], []
    real_gates, real_lockbox = gates.pre_lockbox_funds, gates.lockbox
    monkeypatch.setattr(gates, "pre_lockbox_funds", lambda ev, *a: handed.append(ev) or real_gates(ev, *a))
    monkeypatch.setattr(gates, "lockbox", lambda ev, before: looked.append((ev, before)) or real_lockbox(ev, before))
    judged = planted.fund_once(kind, np.random.default_rng([5, i]), (size,), {"all": planted.FIRST})[("all", size)]
    monkeypatch.undo()
    rng = np.random.default_rng([5, i])                            # the same draws again, in the same order
    xn, xd = planted.market(rng)
    n = len(planted.periods(kind.period)[0])
    u = rng.random(n)
    flags = planted.place(kind, u)
    near = [planted.place(kind, np.where(rng.random(n) < planted.KEPT, u, rng.random(n))) for _ in range(3)]
    past = [planted.place(kind, rng.random(n)) for _ in range(6)]
    others = list(rng.random(3))
    rule = Fixed(flags, d.sessions)
    bare = _panel(xn, xd, d.sessions)
    cost = run_backtest(*rule.weights(bare), bare, CostModel()).cost.sum() / (len(xn) / 252)
    add = planted.plant(flags, size + cost) / 2.0 if size else 0.0
    everything = _panel(xn + add, xd + add, d.sessions)
    panel = everything.truncate(config.VALIDATION_END)
    ev, res = runner.evaluate(rule, panel, [FUND], "shift", CostModel())
    nothing = bare.truncate(config.VALIDATION_END)                 # the earlier tries have no edge: none planted for them
    rest = [runner.evaluate(Fixed(f, d.sessions), where, [FUND], "shift", CostModel(), full=False)[0]["metrics"]
            for fs, where in ((near, panel), (past, nothing)) for f in fs]
    cut = lambda a, b: runner._slice_metrics(res, CostModel(), a, b)          # noqa: E731
    ev["slices"] = {"development": cut(None, config.DISCOVERY_END), "validation": cut("2016-01-01", None),
                    "post_publication": cut(planted.POST_FROM, None)}
    ev["neighbours"] = [{"label": str(j), "mean_excess_annual": m["mean_excess_annual"]} for j, m in enumerate(rest[:3])]
    family = [ev["metrics"]["sr_daily"], *(m["sr_daily"] for m in rest)]
    dsr = stats.dsr(res.daily_excess.to_numpy(), 10, family)
    ev["dsr"] = {"family": dsr, "n_family": 10, "lab": dsr, "n_lab": 10}
    assert len(handed) == len(planted.SETTINGS)
    _same_evidence(handed[0], ev)
    q = stats.benjamini_hochberg([ev["twins"]["p_value"], *others])[0]
    for name, (version, hurdle) in planted.SETTINGS.items():
        want = real_gates({**ev, "leak": handed[0]["leak"]}, hurdle, version)
        assert judged["failed"][name] == gates.verdict_pre_lockbox(want)[1] + ([] if q <= gates.FDR_Q else ["G10"]), name
    # the one look at the lockbox: the same run over everything, cut at its first day (runner.run_lockbox)
    wn, wd = rule.weights(everything)
    whole = run_backtest(wn, wd, everything, CostModel())
    late = whole.slice(config.LOCKBOX_START, None)
    lab = {"metrics": metrics.summarize(late, CostModel()),
           "twins": runner.twins(rule, everything, whole, "shift", CostModel(), start=config.LOCKBOX_START)}
    (got, before), = looked
    _same_evidence(got, lab)
    assert before == pytest.approx(ev["metrics"]["max_drawdown"], abs=1e-12)
    assert judged["lockbox"] == all(g["passed"] for g in real_lockbox(lab, ev["metrics"]["max_drawdown"]))
    assert judged["mean"] == pytest.approx(ev["metrics"]["mean_excess_annual"], abs=1e-12)
    assert judged["g9_without_own"] == (stats.dsr(res.daily_excess.to_numpy(), 10, family[4:]) >= gates.DSR_MIN)
    assert judged["g9_first"] == (stats.dsr(res.daily_excess.to_numpy(), 4, family[:4]) >= gates.DSR_MIN)


@pytest.mark.parametrize("kind", list(planted.KINDS))
def test_the_earlier_tries_hold_no_part_of_the_planted_edge(monkeypatch, kind):
    """The plan: six earlier tries without an edge. Judged on the planted prices, slow ones earned 1.45 points of a 5-point
    edge, because trades placed at random in the same quarters share more days than chance; that lowered G9's bar."""
    seen = []
    monkeypatch.setattr(planted, "judge", lambda x, **kw: seen.append((x, kw)) or {"drawdown": 0.1})
    planted.fund_once(planted.KINDS[kind], np.random.default_rng([9, 1]), (0.0, 0.30), {"all": planted.FIRST})
    (bare, without), (rule, with_edge) = seen
    assert len(without["earlier"]) == 6
    for one, other in zip(without["earlier"], with_edge["earlier"]):
        assert np.array_equal(one, other)
    assert (rule.mean() - bare.mean()) * 252 > 0.25                 # while the rule and its neighbours do have it
    assert all((b.mean() - a.mean()) * 252 > 0.10 for a, b in zip(without["neighbours"], with_edge["neighbours"]))


def test_a_fund_that_earns_more_or_less_is_the_same_market(monkeypatch):
    base = planted.market(np.random.default_rng([8, 1]))
    for own in planted.OWN_RETURNS:
        moved = planted.market(np.random.default_rng([8, 1]), premium=own)
        for a, b in zip(base, moved):
            assert np.allclose(b - a, (own - planted.PREMIUM) / 252 / 2, atol=1e-15, rtol=0)
    asked = []
    monkeypatch.setattr(planted, "fund_once", lambda kind, rng, sizes, windows, plain=False, premium=planted.PREMIUM:
                        asked.append((kind.name, rng.random(), windows, premium)) or {})
    for group in ("slow", "slow@0.03"):
        planted._part((group, 0, 4, 5, (0.05,)))
    assert asked[0][:2] == asked[1][:2] and [a[3] for a in asked] == [0.06, 0.03]           # the same draws
    assert [list(a[2]) for a in asked] == [["slow"], ["slow@0.03"]]


def test_the_stock_rules_edge_costs_and_twins_are_the_plans(monkeypatch):
    seen = []
    monkeypatch.setattr(planted, "judge", lambda x, **kw: seen.append((x, kw)) or {})
    flat = np.full(len(planted.days().sessions), planted.PREMIUM / 252 / 2)
    monkeypatch.setattr(planted, "market", lambda rng, plain=False: (flat, flat))          # a market without noise
    with monkeypatch.context() as m:
        m.setattr(planted, "STOCK_NOISE", 1e-9)                    # and stocks without any of their own
        planted.stock_once(np.random.default_rng(0), (0.0, 0.30))
    y = lambda x: x.mean() * 252                                   # noqa: E731
    for x, kw in seen:
        edge = 0.30 if y(x) > 0.2 else 0.0
        assert y(x) == pytest.approx(0.06 + (edge or -planted.STOCK_COST), abs=1e-3)       # after its costs
        assert kw["doubled"] * 252 == pytest.approx(y(x) - planted.STOCK_COST, abs=1e-3)
        near = 0.06 + (0.75 * (edge + planted.STOCK_COST) if edge else 0.0) - planted.STOCK_COST
        assert [y(v) for v in kw["neighbours"]] == pytest.approx([near] * 3, abs=1e-3)
        assert [y(v) for v in kw["earlier"]] == pytest.approx([0.06 - planted.STOCK_COST] * 6, abs=1e-3)
    assert len(seen) == 4 and sum(y(x) > 0.2 for x, _ in seen) == 2
    # without an edge its place among the 500 twin books is a fair draw, on the short stretch and on the long one
    seen.clear()
    for i in range(400):
        planted.stock_once(np.random.default_rng([4, i]), (0.0,))
    for long in (True, False):
        p = [kw["twins"]["p_value"] for x, kw in seen if (len(x) > 1300) == long]
        assert len(p) == 400 and 0.02 <= np.mean(np.array(p) <= 0.05) <= 0.09 and 0.44 <= np.mean(p) <= 0.56


def test_counting():
    rows = [("slow", 0.05, {s: bad for s in planted.SETTINGS}, box, bad == ["G9"], bad == ["G8", "G9"])
            for bad, box in (([], True), ([], False), (["G9"], None), (["G8", "G9"], None), (["G9"], None))]
    c = planted.count(rows)["slow"][0.05]
    s = planted.MAIN
    assert c["g9_without_own"] == 2 and c["g9_first"] == 1
    assert c["n"] == 5 and c["through"][s] == 2 and c["lockbox"][s] == 1 and c["only"][s] == {"G9": 2}
    assert c["passed"][s]["G9"] == 2 and c["passed"][s]["G8"] == 4 and c["passed"][s]["G1"] == 5


def test_the_stock_rule_is_read_as_the_stock_gates_read_it(monkeypatch):
    """G1 and G5 of the five-year stock row against gates.pre_lockbox_stocks, on the same figures."""
    seen = []
    real = planted.judge
    monkeypatch.setattr(planted, "judge", lambda x, **kw: seen.append((x, kw, real(x, **kw))) or seen[-1][2])
    d = planted.days()
    results = set()
    for i in range(12):
        planted.stock_once(np.random.default_rng([6, i]), (0.0, 0.30))
    for x, kw, judged in seen:
        if len(x) > 1300:                                          # the 24-year row: no ruling covers it
            continue
        m = planted.facts(x, kw["year"], kw["n_trades"])
        half = kw["halves"]
        first = d.at(planted.STOCK_FROM["stock5"])
        assert str(d.sessions[first + half].date()) == "2020-01-02"          # the ruling's second stretch
        ev = {"first_scoreable": "2017-01-03", "metrics": {**m, "first": "2017-01-03", "last": "2021-12-31"},
              "slices": {"first_half": {"from": "2017-01-03", "to": "2019-12-31", "mean_excess_annual": x[:half].mean() * 252},
                         "second_half": {"from": "2020-01-01", "to": "2021-12-31", "mean_excess_annual": x[half:].mean() * 252}}}
        lab = {g["gate"]: g["passed"] for g in gates.pre_lockbox_stocks(ev, 3.0)}
        for g in ("G1", "G5"):
            assert (g not in judged["failed"][planted.MAIN]) == lab[g]
        results.add(lab["G5"])
    assert results == {True, False}
    with pytest.raises(ValueError):                                # what the page says of a file from 1998: no ruling
        gates.stock_halves(planted.STOCK_FROM["stock24"])
    assert sorted(gates.STOCK_SPLITS) == [2016, 2017]


# ------------------------------------------------------------------ the made-up prices and the planted edge
def test_the_made_up_fund_has_the_plans_numbers():
    moves = [np.sum(planted.market(np.random.default_rng([8, i])), axis=0) for i in range(60)]
    x = np.array(moves)
    assert x.mean() * 252 == pytest.approx(planted.PREMIUM, abs=0.012)
    assert x.std() * 252 ** 0.5 == pytest.approx(planted.VOL, abs=0.01)
    assert np.median([stats.sps.kurtosis(v, fisher=False) for v in x]) > 5                       # fat tails
    assert np.median([np.corrcoef(v[1:] ** 2, v[:-1] ** 2)[0, 1] for v in x]) > 0.08             # calm and wild stretches
    plain = np.array([np.sum(planted.market(np.random.default_rng([8, i]), plain=True), axis=0) for i in range(60)])
    assert plain.std() * 252 ** 0.5 == pytest.approx(planted.VOL, abs=0.003)
    assert np.median([stats.sps.kurtosis(v, fisher=False) for v in plain]) == pytest.approx(3.0, abs=0.1)


def test_the_rules_trade_as_often_and_hold_as_long_as_the_plan_says():
    text = (config.ROOT / planted.PLAN).read_text()
    for key, share in (("slow", 48), ("monthly", 24), ("event", 10), ("weekly", 40)):
        k = planted.KINDS[key]
        row = next(line for line in text.splitlines() if line.startswith(f"| {k.name}"))
        cells = [c.strip() for c in row.strip("|").split("|")]
        assert int(cells[1]) == k.trades and int(re.match(r"\d+", cells[2]).group()) == k.hold and cells[3] == f"{share}%"
        flags = planted.place(k, np.random.default_rng(1).random(len(planted.periods(k.period)[0])))
        years = len(flags) / 252
        assert planted.trades(flags) / years == pytest.approx(k.trades, rel=0.06)
        assert flags.mean() * 100 == pytest.approx(share, abs=2)


@pytest.mark.parametrize("kind", list(planted.KINDS))
def test_the_edge_is_what_is_left_after_costs_and_the_fund_keeps_its_own_return(kind):
    k, n = planted.KINDS[kind], len(planted.days().sessions)
    flags = planted.place(k, np.random.default_rng(3).random(len(planted.periods(k.period)[0])))
    quiet = np.full(n, planted.PREMIUM / 252 / 2)                  # a fund that goes up evenly, without any noise
    side = CostModel().side_cost(FUND)
    own = planted.book(flags, quiet, quiet, side)
    cost = (own.cn + own.cd).sum() / (n / 252)
    add = planted.plant(flags, 0.30 + cost)
    got = planted.book(flags, quiet + add / 2, quiet + add / 2, side)
    seg = (got.wn * got.xn + got.wd * got.xd - got.cn - got.cd).mean() * 252
    assert seg == pytest.approx(0.30 + flags.mean() * planted.PREMIUM, abs=2e-4)
    assert add.sum() == pytest.approx(0.0, abs=1e-9)              # the fund's own long-run return stays the same
    assert not planted.plant(flags, 0.0).any() and not planted.plant(np.zeros(n, dtype=bool), 0.05).any()


# ------------------------------------------------------------------ the truth test, and what is read and written
def test_no_edge_does_not_get_through_and_a_large_one_does(tmp_path, monkeypatch):
    """docs/MASTER-PROMPT.md section 8, in the test suite: a known edge is found, no edge is not."""
    def never(*a, **k):
        raise AssertionError("the planted-edge test reads no price file and opens no ledger")

    for where, what in ((store, "load"), (ledger, "connect"), (sqlite3, "connect"), (pd, "read_csv")):
        monkeypatch.setattr(where, what, never)
    real_open = builtins.open

    def watched(file, *a, **k):
        assert "data/cache" not in str(file) and not str(file).endswith((".db", ".env")), file
        return real_open(file, *a, **k)

    monkeypatch.setattr(builtins, "open", watched)
    r = planted.run(sims=100, sizes=(0.0, 0.30), workers=1, folder=tmp_path)
    assert sorted(p.name for p in tmp_path.iterdir()) == [f"{r['name']}.json", f"{r['name']}.md"]
    for k in planted.KINDS:
        assert r["counts"][k]["0.0"]["through"][planted.MAIN] <= 2
        assert all(r["counts"][k]["0.0"]["through"][s] <= 8 for s in planted.SETTINGS)
        assert r["counts"][k]["0.3"]["through"][planted.MAIN] >= 90, k
        assert r["counts"][k]["0.3"]["n"] == 100
    twin = sum(r["counts"][k]["0.0"]["passed"][planted.MAIN]["G3"] for k in planted.KINDS)
    assert 4 <= twin <= 40                                        # about 5% of 400: the twin test is fair to no edge
    assert not r["official"] and r["name"] == "planted_edge_n100_seed0_0-30"
    assert "Not the official run" in (tmp_path / f"{r['name']}.md").read_text()


def test_the_same_seed_gives_the_same_counts_however_many_workers(tmp_path):
    one = planted.run(sims=6, sizes=(0.30,), workers=1, folder=tmp_path / "a")
    two = planted.run(sims=6, sizes=(0.30,), workers=2, folder=tmp_path / "b")
    other = planted.run(sims=6, seed=1, sizes=(0.30,), workers=1, folder=tmp_path / "c")
    assert one["counts"] == two["counts"] and one["counts"] != other["counts"]


def test_only_the_plans_setting_takes_the_official_name(tmp_path, monkeypatch):
    monkeypatch.setattr(planted, "_part", lambda job: [(w, z, {s: [] for s in planted.SETTINGS}, True, True, True) for z in job[4]
                                                       for w in {"stock": ("stock5", "stock24"), "monthly": ("monthly", "bond")}
                                                       .get(job[0], (job[0],)) for _ in range(job[2], job[3])])
    r = planted.run(workers=1, folder=tmp_path)
    assert r["official"] and r["name"] == "planted_edge" and r["sizes"] == [0.0, 0.02, 0.05, 0.1]
    assert all(r["counts"][k][z]["n"] == 1000 for k in planted.KINDS for z in ("0.0", "0.02", "0.05", "0.1"))
    assert list(r["counts"]["plain"]) == ["0.05"]                  # the plain prices are for one figure only
    for own in ("0.0", "0.03", "0.09"):                            # and so is each of the fund's other own returns
        assert all(list(r["counts"][f"{k}@{own}"]) == ["0.05"] for k in planted.KINDS)
    for kw in ({"sims": 999}, {"seed": 1}, {"sizes": (0.0, 0.05, 0.10)}):
        assert planted.run(workers=1, folder=tmp_path, **kw)["name"] != "planted_edge"
    for kw in ({"sims": 0}, {"seed": -1}, {"sizes": ()}, {"sizes": (5,)}, {"workers": 0}):
        with pytest.raises(ValueError):
            planted.run(folder=tmp_path, **{"workers": 1, **kw})


# ------------------------------------------------------------------ the marks and the page
def test_the_marks_are_the_plans():
    assert [planted.mark(v) for v in (1.0, 0.80, 0.7999, 0.50, 0.4999, 0.0)] == ["good", "good", "fair", "fair", "bad", "bad"]
    assert planted.whole(0.80, 0.50) == "good"
    assert planted.whole(0.7999, 0.90) == "mixed" and planted.whole(0.95, 0.4999) == "mixed"
    assert planted.whole(0.4999, 0.40) == "bad" and planted.whole(0.95, 0.1999) == "bad" and planted.whole(0.50, 0.20) == "mixed"
    text = " ".join((config.ROOT / planted.PLAN).read_text().split())
    assert "| 80% or more | good |" in text and "| 50% up to 80% | fair |" in text and "| under 50% | bad |" in text
    assert "**Good:** at least 80% at 10% a year, and at least 50% at 5% a year." in text
    assert "**Bad:** under 50% at 10% a year, or under 20% at 5% a year." in text


def _counts(at: dict, stock5=10, stock24=40, plain=400, monthly=None) -> dict:
    """Counts written by hand: `at` = {size: how many of 1,000 get through}, the same for each kind."""
    def cell(through, twin):
        failed = 1000 - through
        return {"n": 1000, "through": {s: through for s in planted.SETTINGS},
                "passed": {s: {**{g: 1000 for g in planted.CODES}, "G3": twin, "G8": 1000 - failed, "G9": 1000 - failed}
                           for s in planted.SETTINGS},
                "only": {s: {"G9": 7} for s in planted.SETTINGS}, "lockbox": {s: through // 2 for s in planted.SETTINGS},
                "g9_without_own": 990, "g9_first": 980}

    out = {k: {z: cell(v, min(1000, v + 150)) for z, v in at.items()} for k in planted.KINDS}
    if monthly:
        out["monthly"][0.05] = cell(*monthly)
    out["bond"] = {z: cell(v, v) for z, v in at.items()}
    out["stock5"], out["stock24"] = ({z: cell(n, n) for z in at} for n in (stock5, stock24))
    out["plain"] = {0.05: cell(plain, plain)}
    for n, own in ((110, 0.0), (260, 0.03), (710, 0.09)):
        out.update({f"{k}@{own}": {0.05: cell(n, 1000)} for k in planted.KINDS})
    return out


def test_what_is_read_from_the_counts():
    read = planted.conclude(_counts({0.0: 10, 0.02: 100, 0.05: 450, 0.10: 900}))
    assert read["check_ok"] and read["whole"][planted.MAIN] == "mixed" and read["gates_not_data"] == {}
    assert read["longer_stock_data"] == {"with_5_years": 0.01, "with_24_years": 0.04, "helps": False, "enough": False}
    assert read["plain_prices"]["moved"] == pytest.approx(-0.05) and not read["plain_prices"]["depends_on_the_model"]
    assert read["own_return"] == pytest.approx({"0.0": 0.11, "0.03": 0.26, "0.06": 0.45, "0.09": 0.71})
    assert not planted.conclude(_counts({0.0: 51, 0.02: 1, 0.05: 1, 0.10: 1}))["check_ok"]
    read = planted.conclude(_counts({0.0: 0, 0.02: 0, 0.05: 600, 0.10: 900}, stock5=10, stock24=510, monthly=(300, 510)))
    assert read["longer_stock_data"]["helps"] and read["longer_stock_data"]["enough"]
    assert list(read["gates_not_data"]) == ["monthly 0.05"]        # 21 points under the twin test alone
    assert read["gates_not_data"]["monthly 0.05"]["least_passed"] == ["G8", "G9"]
    assert not read["plain_prices"]["depends_on_the_model"]        # 30% against 40%: exactly 10 points


@pytest.mark.parametrize("at5, at10, close", [(450, 900, False), (486, 900, True), (514, 900, True), (517, 900, False),
                                              (450, 790, True), (450, 850, False), (210, 900, True), (450, 512, True)])
def test_a_mark_that_chance_could_move_is_said_to_be_close(at5, at10, close):
    """Four kinds of 1,000 markets each: an average near 50% is right within 1.6 points, one near 80% within 1.3."""
    read = planted.conclude(_counts({0.0: 0, 0.02: 0, 0.05: at5, 0.10: at10}))
    assert read["close"] == {s: close for s in planted.SETTINGS}


def test_the_page_says_the_answer_in_plain_words(tmp_path, monkeypatch):
    counts = _counts({0.0: 10, 0.02: 100, 0.05: 450, 0.10: 900}, stock5=20, stock24=330)
    monkeypatch.setattr(planted, "count", lambda rows: counts)
    monkeypatch.setattr(planted, "_part", lambda job: [])
    r = planted.run(workers=1, folder=tmp_path)
    page = (tmp_path / "planted_edge.md").read_text()
    assert json.loads((tmp_path / "planted_edge.json").read_text())["read"] == json.loads(json.dumps(r["read"]))
    assert "| Monthly | 12 | 24% | 1% (16%) | 10% (25%) | 45% bad (60%) | 90% good (100%) |" in page       # none at 2%
    assert "| **Average** | | | **1.0%** | **10.0%** | **45.0%** | **90.0%** |" in page
    assert "**The gates as a whole: mixed.** Good needs an average of 80% at 10% a year (it is 90.0%) and of 50% at 5% a " \
           "year (it is 45.0%)." in page and "at most 5% may get through: ok." in page
    assert "- At 5% a year: nowhere." in page and "| If the spread left out the card's own tries | 99% | 99% |" in page
    assert "| If the card had no earlier tries | 98% | 98% | 98% | 98% |" in page and "earns 6% a year above cash" in page
    assert "| The fund's own return a year above cash | 0% | 3% | 6% (used above) | 9% |" in page
    assert "| Through every gate | 11.0% | 26.0% | 45.0% | 71.0% |" in page and "too close" not in page
    assert "covers cards that start in 2016 or 2017, so under today's gates none of them would get through" in page
    assert "**Longer stock history helps** at 5% a year: 2% get through with 5 years, 33% with 24. Even so" in page
    assert "| The same stock rule on a file from 1998 | 24 |" in page and "50% of 3,600" in page
    assert "No real price was read" in page and "nan" not in page and "Not the official run" not in page
    assert max(len(line) for line in page.splitlines()) < 700


def test_the_command_prints_the_page_and_refuses_nonsense(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(config, "RESEARCH", tmp_path)
    assert cli.main(["planted-edge", "--sims", "2", "--sizes", "0,30", "--workers", "1"]) == 0
    out = capsys.readouterr().out
    assert "# The planted-edge test" in out and "a trial setting: not the official run" in out
    assert [p.name for p in (tmp_path / "reports").iterdir()].count("planted_edge_n2_seed0_0-30.md") == 1
    assert cli.main(["planted-edge", "--sizes", "500"]) == 2 and cli.main(["planted-edge", "--sizes", "five"]) == 2
    assert cli.main(["planted-edge", "--sims", "0"]) == 2
