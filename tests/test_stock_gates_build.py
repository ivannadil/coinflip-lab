"""The stock gates as built (research/drafts/stock-gates/SPEC.md sections 1 to 3; the owner's option A in APPROVED.md):
the builder's own tests for sections 1 to 3. An independent tester checks sections 1, 2, 3 and the no-edge rule from
the spec alone, in another file; these tests were written with the code. Paper research only: no real prices are
read here.

Covered: gates.stock_halves, gates.pre_lockbox_stocks (the stock G1 and G5; the other eight gates equal to the fund
ones for the same inputs, checked on many random inputs; a missing or unreadable input fails its gate and nothing
raises), gates.replication_stocks and verdict_replication, the fund gates' text pinned, the stock_swap twin kind in
the card parser, and the promotion guard. The runner's tests (section 4) are in test_stock_runner.py.
"""
from __future__ import annotations

import copy
import datetime
import hashlib
import inspect
import json
import math

import numpy as np
import pandas as pd
import pytest

from qlab import config
from qlab.research import cards, gates, ledger, promote, runner

KEYS = {"gate", "name", "passed", "value", "need", "note"}
FUND_CODES = ("G0", "G2", "G3", "G4", "G6", "G7", "G8", "G9")


def good_ev(first="2017-01-03") -> dict:
    (h1f, h1t), (h2f, h2t) = gates.stock_halves(first)
    return {
        "first_scoreable": first,
        "metrics": {"trades": 120, "first": first, "last": "2021-12-31", "years": 4.99, "mean_excess_annual": 0.06,
                    "t_hac": 2.6, "share_positive_years": 0.8, "top_year_share_of_pnl": 0.35, "sr_daily": 0.07},
        "leak": {"ok": True, "dates_tested": 50, "failures": []},
        "twins": {"p_value": 0.01, "kind": "stock_swap"},
        "cost_stress": {"mean_excess_annual": 0.04},
        "slices": {"first_half": {"from": h1f, "to": h1t, "first": first, "last": h1t, "mean_excess_annual": 0.05},
                   "second_half": {"from": h2f, "to": h2t, "first": "2020-01-02", "last": h2t,
                                   "mean_excess_annual": 0.07},
                   "post_publication": {"mean_excess_annual": 0.06, "years": 4.99, "t_hac": 2.6}},
        "neighbours": [{"label": "n1", "mean_excess_annual": 0.05}, {"label": "n2", "mean_excess_annual": 0.04}],
        "alpha": {"alpha_annual": 0.05, "alpha_t": 2.3, "betas": [0.4], "benchmarks": ["SPY"]},
        "dsr": {"family": 0.97, "n_family": 5, "lab": 0.96, "n_lab": 250},
    }


def fund_shaped(ev: dict) -> dict:
    out = copy.deepcopy(ev)
    out["slices"] = {"development": {"mean_excess_annual": 0.01}, "validation": {"mean_excess_annual": 0.01},
                     **({"post_publication": ev["slices"]["post_publication"]} if "post_publication" in ev["slices"]
                        else {})}
    return out


def by_code(gs: list[dict]) -> dict:
    return {g["gate"]: g for g in gs}


# ====================================================================================================== stock_halves
@pytest.mark.parametrize("first", ["2016-04-01", datetime.date(2016, 4, 1), pd.Timestamp("2016-04-01"),
                                   datetime.datetime(2016, 4, 1), "2016-04-01 00:00:00", np.datetime64("2016-04-01")])
def test_halves_of_a_2016_start(first):
    assert gates.stock_halves(first) == (("2016-04-01", "2018-12-31"), ("2019-01-01", "2021-12-31"))


def test_halves_of_a_2017_start_and_the_constants():
    assert gates.stock_halves("2017-01-03") == (("2017-01-03", "2019-12-31"), ("2020-01-01", "2021-12-31"))
    assert gates.STOCK_LAST_PRE_LOCKBOX == "2021-12-31"
    assert gates.STOCK_SPLITS == {2016: ("2018-12-31", "2019-01-01"), 2017: ("2019-12-31", "2020-01-01")}
    assert gates.REPLICATION_BAND == (201, 400)
    for value in [x for pair in gates.stock_halves(pd.Timestamp("2017-06-01")) for x in pair]:
        assert isinstance(value, str) and len(value) == 10


@pytest.mark.parametrize("bad", ["2015-12-31", "2018-01-02", "2021-03-01", None, "", "soon", pd.NaT, 2017, 2017.0,
                                 ["2017-01-03"]])
def test_halves_refuse_every_other_year_and_non_dates(bad):
    with pytest.raises(ValueError):
        gates.stock_halves(bad)


# ====================================================================================================== the stock gates
def test_ten_gates_in_order_with_exactly_the_keys_of_g():
    g = gates.pre_lockbox_stocks(good_ev(), 2.0)
    assert [x["gate"] for x in g] == [f"G{i}" for i in range(10)]
    for x in g:
        assert set(x) == KEYS
        assert x["passed"] in (True, False, None)
        assert isinstance(x["need"], str) and isinstance(x["note"], str)
    assert all(x["passed"] for x in g)
    assert gates.verdict_pre_lockbox(g) == ("PASSED_GATES_PENDING_FDR", [])
    assert by_code(g)["G1"]["name"] == "Enough history (stocks)"
    assert by_code(g)["G5"]["name"] == "Stable through time (stocks)"
    assert isinstance(by_code(g)["G1"]["value"], str) and isinstance(by_code(g)["G5"]["value"], str)


def test_the_eight_fund_gates_equal_pre_lockbox_on_the_same_inputs():
    ev = good_ev()
    fund = by_code(gates.pre_lockbox(fund_shaped(ev), 2.0))
    stock = by_code(gates.pre_lockbox_stocks(ev, 2.0))
    for code in FUND_CODES:
        assert stock[code] == fund[code], code


def _random_ev(rng) -> dict:
    ev = good_ev(rng.choice(["2016-04-01", "2017-01-03"]))
    pick = lambda *xs: xs[int(rng.integers(len(xs)))]            # noqa: E731
    num = lambda lo, hi: pick(float(rng.uniform(lo, hi)), float(rng.uniform(lo, hi)), float("nan"))   # noqa: E731
    ev["metrics"]["mean_excess_annual"] = num(-0.1, 0.1)
    ev["metrics"]["t_hac"] = num(-3, 4)
    ev["leak"] = {"ok": pick(True, False), "dates_tested": int(rng.integers(0, 90)),
                  "failures": pick([], ["scramble from 2017-03-01 bar 3: changed"], ["a", "b", "c"])}
    ev["twins"] = pick({"p_value": float(rng.uniform(0, 0.2)), "kind": "stock_swap"},
                       {"p_value": float("nan"), "kind": "stock_swap"}, {"kind": "stock_swap"}, {})
    ev["cost_stress"] = {"mean_excess_annual": num(-0.05, 0.05)}
    ev["slices"]["post_publication"] = pick(None, {"mean_excess_annual": num(-0.05, 0.05), "years": 3.2,
                                                   "t_hac": num(-2, 3)}, {"sessions": 12})
    ev["neighbours"] = pick([], None, [{"label": f"n{i}", "mean_excess_annual": num(-0.05, 0.08)}
                                       for i in range(int(rng.integers(1, 5)))])
    ev["alpha"] = {"alpha_annual": num(-0.05, 0.08), "alpha_t": num(-2, 4),
                   "betas": [round(float(rng.uniform(0, 1)), 3)], "benchmarks": ["SPY"]}
    ev["dsr"] = {"family": num(0, 1), "n_family": int(rng.integers(1, 30)), "lab": num(0, 1),
                 "n_lab": int(rng.integers(30, 300))}
    if rng.random() < 0.3:
        del ev["slices"]["post_publication"]                    # the fund reads it with .get: n/a
    return ev


def test_the_eight_fund_gates_equal_pre_lockbox_on_random_inputs():
    rng = np.random.default_rng(11)
    checked = 0
    for _ in range(400):
        ev = _random_ev(rng)
        hurdle = float(rng.choice([2.0, 3.0]))
        try:
            fund = by_code(gates.pre_lockbox(fund_shaped(ev), hurdle))
        except Exception:  # noqa: BLE001 - the fund function raises on some of these inputs; nothing to compare
            continue
        stock = by_code(gates.pre_lockbox_stocks(ev, hurdle))
        for code in FUND_CODES:
            a, b = stock[code], fund[code]
            assert a.keys() == b.keys()
            for k in a:
                same = a[k] == b[k] or (isinstance(a[k], float) and math.isnan(a[k]) and math.isnan(b[k]))
                assert same, (code, k, a[k], b[k])
        checked += 1
    assert checked > 200


def test_g1_needs_60_trades_and_the_whole_stretch():
    ok = good_ev()
    g1 = lambda ev: by_code(gates.pre_lockbox_stocks(ev, 2.0))["G1"]["passed"]   # noqa: E731
    assert g1(ok) is True
    for change in ({"trades": 59}, {"trades": float("nan")}, {"trades": None}, {"first": "2017-01-04"},
                   {"last": "2021-12-30"}, {"first": None}, {"last": "2022-01-03"}):
        ev = copy.deepcopy(ok)
        ev["metrics"].update(change)
        assert g1(ev) is False, change
    ev = copy.deepcopy(ok)
    ev["metrics"]["trades"] = 60
    ev["metrics"]["years"] = 1.0                                 # no years condition for stocks
    assert g1(ev) is True
    for key in ("trades", "first", "last"):
        ev = copy.deepcopy(ok)
        del ev["metrics"][key]
        assert g1(ev) is False, key
    ev = copy.deepcopy(ok)
    del ev["first_scoreable"]
    assert g1(ev) is False
    ev = copy.deepcopy(ok)                                       # the same day in another form still matches
    ev["first_scoreable"] = pd.Timestamp("2017-01-03")
    assert g1(ev) is True


def test_g5_needs_the_fixed_halves_both_positive_and_the_year_tests():
    ok = good_ev()
    g5 = lambda ev: by_code(gates.pre_lockbox_stocks(ev, 2.0))["G5"]   # noqa: E731
    assert g5(ok)["passed"] is True
    changes = [("first_half", "mean_excess_annual", 0.0), ("second_half", "mean_excess_annual", -0.01),
               ("first_half", "mean_excess_annual", float("nan")), ("second_half", "mean_excess_annual", None),
               ("first_half", "to", "2018-12-31"), ("second_half", "from", "2019-01-01"),
               ("first_half", "from", "2017-01-04")]
    for half, key, value in changes:
        ev = copy.deepcopy(ok)
        ev["slices"][half][key] = value
        assert g5(ev)["passed"] is False, (half, key, value)
    for half in ("first_half", "second_half"):
        ev = copy.deepcopy(ok)
        del ev["slices"][half]["mean_excess_annual"]
        assert g5(ev)["passed"] is False
        ev = copy.deepcopy(ok)
        del ev["slices"][half]
        assert g5(ev)["passed"] is False
    for key, value in (("share_positive_years", 0.54), ("share_positive_years", None),
                       ("share_positive_years", float("nan")), ("top_year_share_of_pnl", 0.41),
                       ("top_year_share_of_pnl", float("nan")), ("top_year_share_of_pnl", None),
                       ("top_year_share_of_pnl", float("inf"))):
        ev = copy.deepcopy(ok)
        ev["metrics"][key] = value
        assert g5(ev)["passed"] is False, (key, value)
    ev = copy.deepcopy(ok)
    ev["metrics"].update(share_positive_years=0.55, top_year_share_of_pnl=0.40)   # the bounds are included
    assert g5(ev)["passed"] is True
    ev = copy.deepcopy(ok)                                       # a 2016 rule cannot use the 2017 halves
    ev["first_scoreable"] = "2016-04-01"
    ev["metrics"]["first"] = "2016-04-01"
    assert g5(ev)["passed"] is False
    ev = copy.deepcopy(ok)                                       # a start the ruling does not cover
    ev["first_scoreable"] = "2018-01-02"
    assert g5(ev)["passed"] is False


def test_the_development_period_is_not_read():
    ev = good_ev()
    ev["slices"]["development"] = {"mean_excess_annual": -1.0}
    ev["slices"]["validation"] = {"mean_excess_annual": -1.0}
    assert by_code(gates.pre_lockbox_stocks(ev, 2.0))["G5"]["passed"] is True


def test_verdicts_are_the_fund_rule():
    ev = good_ev()
    ev["metrics"]["trades"] = 10                                 # G1 alone
    assert gates.verdict_pre_lockbox(gates.pre_lockbox_stocks(ev, 2.0)) == ("INSUFFICIENT_DATA", ["G1"])
    ev["metrics"]["t_hac"] = 1.0
    assert gates.verdict_pre_lockbox(gates.pre_lockbox_stocks(ev, 2.0))[0] == "REJECTED"
    assert gates.verdict_pre_lockbox(gates.pre_lockbox_stocks(good_ev(), 3.0)) == ("REJECTED", ["G2"])


@pytest.mark.parametrize("damage", [
    lambda ev: ev.pop("leak"), lambda ev: ev.pop("metrics"), lambda ev: ev.pop("twins"), lambda ev: ev.pop("slices"),
    lambda ev: ev.pop("neighbours"), lambda ev: ev.pop("alpha"), lambda ev: ev.pop("dsr"),
    lambda ev: ev.pop("cost_stress"), lambda ev: ev.pop("first_scoreable"),
    lambda ev: ev["metrics"].pop("t_hac"), lambda ev: ev["metrics"].update(t_hac=None),
    lambda ev: ev["metrics"].update(mean_excess_annual=None), lambda ev: ev["twins"].update(p_value=None),
    lambda ev: ev["alpha"].update(alpha_t=None), lambda ev: ev["alpha"].pop("betas"),
    lambda ev: ev["dsr"].update(family=None), lambda ev: ev["cost_stress"].update(mean_excess_annual=None),
    lambda ev: ev["leak"].pop("failures"), lambda ev: ev["neighbours"].append({"label": "x"}),
    lambda ev: ev["slices"].update(post_publication={"mean_excess_annual": None}),
    lambda ev: ev.update(slices=None), lambda ev: ev.update(metrics="none"),
])
def test_a_missing_or_unreadable_input_fails_its_gate_and_never_raises(damage):
    ev = good_ev()
    damage(ev)
    g = gates.pre_lockbox_stocks(ev, 2.0)
    assert [x["gate"] for x in g] == [f"G{i}" for i in range(10)]
    assert all(set(x) == KEYS for x in g)
    assert any(x["passed"] is False for x in g)
    assert gates.verdict_pre_lockbox(g)[0] in ("REJECTED", "INSUFFICIENT_DATA")


def test_nothing_raises_on_nonsense():
    for ev in (None, {}, [], "ev", {"metrics": None, "slices": {"first_half": "x"}}):
        for hurdle in (2.0, None, "x", float("nan")):
            g = gates.pre_lockbox_stocks(ev, hurdle)
            assert len(g) == 10 and all(x["passed"] is not True for x in g if x["gate"] != "G7")


def test_nan_inputs_fail_their_gates():
    ev = good_ev()
    for path in (("metrics", "mean_excess_annual"), ("metrics", "t_hac"), ("twins", "p_value"),
                 ("cost_stress", "mean_excess_annual"), ("alpha", "alpha_annual"), ("alpha", "alpha_t"),
                 ("dsr", "family")):
        bad = copy.deepcopy(ev)
        bad[path[0]][path[1]] = float("nan")
        failed = gates.verdict_pre_lockbox(gates.pre_lockbox_stocks(bad, 2.0))[1]
        assert failed, path


# ====================================================================================================== replication
def rep_ev(**over) -> dict:
    ev = {"metrics": {"mean_excess_annual": 0.02}, "twins": {"p_value": 0.03, "kind": "stock_swap"},
          "card_sha": "a1b2c3d4e5f6", "lockbox_card_sha": "a1b2c3d4e5f6"}
    ev.update(over)
    return ev


def test_replication_gates_and_verdict():
    g = gates.replication_stocks(rep_ev())
    assert [x["gate"] for x in g] == ["R1", "R2", "R3"] and all(set(x) == KEYS for x in g)
    assert gates.verdict_replication(g) == "PASSED_REPLICATION"
    assert "201-400" in g[0]["name"] and "201-400" in g[1]["name"]
    fails = [rep_ev(metrics={"mean_excess_annual": 0.0}), rep_ev(metrics={"mean_excess_annual": float("nan")}),
             rep_ev(metrics={}), rep_ev(twins={"p_value": 0.051}), rep_ev(twins={"p_value": None}),
             rep_ev(twins={"p_value": float("nan")}), rep_ev(twins={}), rep_ev(card_sha="other"),
             rep_ev(card_sha="", lockbox_card_sha=""), rep_ev(card_sha=None, lockbox_card_sha=None),
             {k: v for k, v in rep_ev().items() if k != "lockbox_card_sha"}, {}]
    for ev in fails:
        out = gates.replication_stocks(ev)
        assert gates.verdict_replication(out) == "FAILED_REPLICATION", ev
    assert gates.verdict_replication(gates.replication_stocks(rep_ev(twins={"p_value": 0.05}))) == "PASSED_REPLICATION"
    assert gates.verdict_replication([]) == "FAILED_REPLICATION"
    assert gates.verdict_replication(None) == "FAILED_REPLICATION"


# ====================================================================================================== the fund gates
FUND_GATES_SHA = "39466460d5cd1218"      # the fund gates' text at 212f73b (the stock gates only add lines)


def _fund_text() -> str:
    parts = [inspect.getsource(f) for f in (gates._g, gates._num, gates.pre_lockbox, gates.verdict_pre_lockbox,
                                            gates.lockbox)]
    consts = {k: getattr(gates, k) for k in ("MIN_TRADES", "MIN_YEARS", "T_REPLICATION", "T_NOVEL", "TWIN_P",
                                             "COST_STRESS", "MIN_POSITIVE_YEARS", "MAX_TOP_YEAR_SHARE",
                                             "NEIGHBOUR_MEDIAN_RATIO", "ALPHA_T", "DSR_MIN", "FDR_Q",
                                             "LOCKBOX_DD_MULT")}
    return "".join(parts) + json.dumps(consts, sort_keys=True)


def test_the_fund_gates_and_thresholds_are_unchanged():
    """A change to a fund gate or threshold needs the owner's yes, a research-log note and a fresh noise test
    (CLAUDE.md). This pin fails on any edit, so that such a change is never made by accident."""
    assert hashlib.sha256(_fund_text().encode()).hexdigest()[:16] == FUND_GATES_SHA


# ====================================================================================================== card parser
def test_the_card_parser_knows_the_stock_swap_twin(tmp_path):
    assert "stock_swap" in cards.NULL_KINDS
    assert {"shift", "custom", "paired_night_day", "n/a"} <= cards.NULL_KINDS
    p = tmp_path / "H999-x.md"
    p.write_text("---\nid: H999\ntitle: t\nfamily: f\nstatus: CARD\nnovelty: n\nengine: stocks\nstrategy: s\n"
                 "params: {}\n'null': stock_swap\nt_hurdle: 2.0\n"
                 "new_family: {reason: made up for a test, checked_by: the test}\n"     # loop v2: a new card's fields
                 "power: {checked_on: '2026-12-16', sims: 200, p_all: 0.9, verdict: judgeable, source: made up, "
                 "sharpe_annual: 1.0}\n---\nbody\n")
    assert cards.parse(p).meta["null"] == "stock_swap"
    p.write_text(p.read_text().replace("stock_swap", "stock_swop"))
    with pytest.raises(ValueError):
        cards.parse(p)


# ====================================================================================================== promotion
@pytest.fixture()
def lab(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "lab.db")
    for name in ("VAR", "LOGS", "REPORTS"):
        monkeypatch.setattr(config, name, tmp_path / name.lower())
    monkeypatch.setattr(config, "RESEARCH", tmp_path / "research")
    monkeypatch.setattr(promote, "BOTS_FILE", tmp_path / "bots.yaml")
    monkeypatch.setattr(promote, "AUDITS", tmp_path / "audits")
    made = {}

    def card(hyp_id, **meta):
        path = tmp_path / f"{hyp_id}.md"
        path.write_text("---\nid: x\n---\n")
        made[hyp_id] = cards.Card(path, {"id": hyp_id, "title": "t", "family": "f", "status": "CARD",
                                         "strategy": "s", "params": {}, "null": "shift", **meta}, "body")
        return made[hyp_id]

    def find(hyp_id):
        if hyp_id not in made:
            raise KeyError(hyp_id)
        return made[hyp_id]
    monkeypatch.setattr(cards, "find", find)
    return card, tmp_path


def _status(hyp_id: str, status: str, replication: str | None = None) -> None:
    con = ledger.connect()
    ledger.upsert_hypothesis(con, hyp_id, "t", "f", "x")
    ledger.set_status(con, hyp_id, status, "set by a test")
    if replication:
        ledger.record_verdict(con, hyp_id, "replication", replication, [])
    con.close()


def test_a_stock_card_is_never_promoted_on_the_top_200_alone(lab):
    card, tmp = lab
    cases = (("PASSED_LOCKBOX", None), ("PASSED_LOCKBOX", "PASSED_REPLICATION"), ("PASSED_REPLICATION", None),
             ("PASSED_REPLICATION", "FAILED_REPLICATION"), ("SHADOW", "PASSED_REPLICATION"), (None, None))
    for i, (status, look) in enumerate(cases):
        hyp_id = f"H91{i}"
        card(hyp_id, engine="stocks", null="stock_swap")
        if status:
            _status(hyp_id, status, look)
        with pytest.raises(runner.PipelineError, match="never promoted on the top 200 alone"):
            promote.promote(hyp_id)
    assert not (tmp / "bots.yaml").exists()
    con = ledger.connect()                                       # a later failed look outranks an earlier pass
    ledger.upsert_hypothesis(con, "H920", "t", "f", "x")
    ledger.record_verdict(con, "H920", "replication", "PASSED_REPLICATION", [])
    ledger.record_verdict(con, "H920", "replication", "FAILED_REPLICATION", [])
    ledger.set_status(con, "H920", "PASSED_REPLICATION", "set by a test")
    con.close()
    card("H920", engine="stocks", null="stock_swap")
    with pytest.raises(runner.PipelineError, match="never promoted on the top 200 alone"):
        promote.promote("H920")


def test_a_replicated_stock_card_still_has_no_promotion_path(lab):
    card, tmp = lab
    card("H902", engine="stocks", null="stock_swap")
    _status("H902", "PASSED_REPLICATION", "PASSED_REPLICATION")
    with pytest.raises(runner.PipelineError, match="no promotion path yet"):
        promote.promote("H902")
    assert not (tmp / "bots.yaml").exists()
    con = ledger.connect()
    assert ledger.get_status(con, "H902") == "PASSED_REPLICATION"           # nothing written
    con.close()


def test_fund_cards_go_through_promotion_as_before(lab):
    card, tmp = lab
    card("H903", engine="daily")
    _status("H903", "PASSED_PRE_LOCKBOX")
    with pytest.raises(runner.PipelineError, match="only PASSED_LOCKBOX can be promoted"):
        promote.promote("H903")
    _status("H903", "PASSED_LOCKBOX")
    with pytest.raises(runner.PipelineError, match="clean-room audit"):
        promote.promote("H903")
    with pytest.raises(runner.PipelineError, match="only PASSED_LOCKBOX"):  # no card at all: as before
        promote.promote("H904")
