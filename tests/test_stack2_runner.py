"""Builder B's tests of the counted runner of card H043 (qlab/research/ls_runner.py) and the one-line dispatch from
`qlab research run` (qlab/research/runner.py). Made-up data and a stub stack only (tests/_ls_support.py); the ledger
and the reports are temporary; the card is a temporary long-short card (never H043, whose run waits for its noise test
and the owner). PAPER research only.

Covered: the guard refuses, before anything is recorded, without each of gates v2's three noise reports and without
the long-short noise report (missing, not official, not ok); a v1 card and a card of the wrong kind are refused; S*
must be the card's; the counted run records the baseline and each neighbour as trials as soon as their numbers exist,
one verdict row marked v2, and writes the report, its page and the daily csv; runner.run_fdr works on the report; a
second run needs --rerun; G0 compares decisions() and targets() up to each point and never held_weights (the lead's
ruling: R9 reads up to 5 sessions ahead by design), so it catches stacks that peek (at the next close, at the next T-bill
rate, inside targets()) and is not fooled by the stopped-trading rule's own look ahead; the twins are the card's seeds;
and the dispatch sends only `engine: stocks_ls` cards to the long-short runner.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from qlab import config
from qlab.research import cards, gates, ledger, ls_runner, runner, stock_runner
from qlab.stocks import ls_twins
from qlab.stocks.ls_engine import LSCosts

from ._ls_support import StubStack, card_meta, make_data, refresh

ROOT = Path(__file__).resolve().parents[1]
FUND_REPORT_KEYS = {"id", "title", "stage", "tier", "run_at", "strategy", "data", "code_sha", "card_sha",
                    "costs_bps_per_side", "verdict", "failed_gates", "gates", "evidence"}
V2_REPORTS = ("noise_test_v2", "noise_test_stocks_v2", "noise_test_stacks_v2")
MINE = "SELECT kind, label FROM trials WHERE hyp_id='H951' ORDER BY id"


@pytest.fixture(scope="module")
def made_up():
    data = make_data(n_keys=26, seed=8)
    first = str(data.sessions[StubStack(**card_meta("2016-01-04")["params"]).score_start(data)].date())
    return data, first


def write_reports(research: Path, ls: dict | None = None, skip: tuple = ()) -> None:
    reports = research / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    for name in V2_REPORTS:
        if name not in skip:
            (reports / f"{name}.json").write_text(json.dumps({"ok": True, "official": True, "n": 200}))
    if ls is not None:
        (reports / f"{ls_runner.LS_NOISE_REPORT}.json").write_text(json.dumps(ls))


@pytest.fixture()
def sandbox(tmp_path, monkeypatch, made_up):
    data, first = made_up
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "lab.db")
    monkeypatch.setattr(config, "RESEARCH", tmp_path / "research")
    con = ledger.connect()
    ledger.record_trial(con, hyp_id="H001", family="forecast_combination", kind="baseline", label="baseline",
                        strategy="earlier", params={}, data_until="2021-12-31", data_fingerprint="-", code_sha="-",
                        card_sha="-", metrics={"sr_daily": 0.01})
    con.close()
    write_reports(tmp_path / "research", ls={"ok": True, "official": True, "n": 200, "name": "noise_test_ls_stacks_v2"})
    state = {"card": None, "loaded": []}
    card_file = tmp_path / "H951-made-up.md"
    card_file.write_text("---\nid: H951\n---\nmade-up long-short card for tests\n")
    state["card"] = cards.Card(card_file, card_meta(first), "body")
    monkeypatch.setattr(cards, "find", lambda hyp_id: state["card"])
    monkeypatch.setattr(cards, "is_committed", lambda path: True)
    monkeypatch.setattr(cards, "code_sha", lambda: "abc1234")
    monkeypatch.setattr(stock_runner, "git_status_tracked", lambda: "")
    monkeypatch.setattr(ls_runner, "stack_class", lambda: StubStack)
    monkeypatch.setattr(ls_runner, "load_data", lambda end=ls_runner.END: state["loaded"].append(end) or data)
    monkeypatch.setattr(ls_runner, "ls_costs", lambda snapshot: LSCosts())
    monkeypatch.setattr(ls_runner, "data_fingerprint", lambda d, spreads: "synthetic")
    real_points = ls_runner.g0_points
    monkeypatch.setattr(ls_runner, "g0_points",
                        lambda decisions, sessions, start, end, **kw: real_points(decisions, sessions, start, end,
                                                                                  **kw)[::40])
    return state, tmp_path


def rows(tmp_path, sql: str):
    con = sqlite3.connect(tmp_path / "lab.db")
    try:
        return con.execute(sql).fetchall()
    finally:
        con.close()


# ====================================================================================================== the guard
@pytest.mark.parametrize("missing", [*V2_REPORTS, "ls missing", "ls not official", "ls not ok"])
def test_the_guard_refuses_before_anything_is_recorded(sandbox, missing):
    state, tmp = sandbox
    reports = tmp / "research" / "reports"
    for p in reports.glob("*.json"):
        p.unlink()
    ls = {"ls missing": None, "ls not official": {"ok": True, "official": False},
          "ls not ok": {"ok": False, "official": True}}.get(missing, {"ok": True, "official": True})
    write_reports(tmp / "research", ls=ls, skip=(missing,))
    with pytest.raises(runner.PipelineError, match="noise test"):
        ls_runner.run_prelock("H951")
    assert rows(tmp, MINE) == [] and rows(tmp, "SELECT COUNT(*) FROM trials") == [(1,)]
    assert rows(tmp, "SELECT COUNT(*) FROM hypotheses WHERE id='H951'") == [(0,)]
    assert rows(tmp, "SELECT COUNT(*) FROM verdicts") == [(0,)] and state["loaded"] == []
    assert not (tmp / "research" / "reports" / "H951").exists()


def test_a_card_not_judged_by_gates_v2_or_of_another_kind_is_refused(sandbox):
    state, tmp = sandbox
    base = state["card"]
    for change, words in (({"gates": None}, "gates v2 only"), ({"engine": "stocks"}, "engine"),
                          ({"null": "stock_swap"}, "null"), ({"benchmarks": ["SPY", "IEF"]}, "benchmarks"),
                          ({"scored_pre_lockbox": ["2017-02-01", "2022-06-30"]}, "scored_pre_lockbox"),
                          ({"params": {"sleeves": ["SP06"], "twins": {"kind": "shift", "n": 5, "seed": [1]}}},
                           "twins")):
        meta = {**base.meta, **change}
        if meta.get("gates") is None:
            meta.pop("gates")
        state["card"] = cards.Card(base.path, meta, "body")
        with pytest.raises(runner.PipelineError, match=words):
            ls_runner.run_prelock("H951")
    assert rows(tmp, MINE) == [] and state["loaded"] == []


def test_the_stacks_s_star_must_be_the_cards(sandbox):
    state, tmp = sandbox
    meta = {**state["card"].meta, "scored_pre_lockbox": ["2016-08-01", "2021-12-31"],
            "post_publication_from": "2016-08-01"}
    state["card"] = cards.Card(state["card"].path, meta, "body")
    with pytest.raises(runner.PipelineError, match="S\\*"):
        ls_runner.run_prelock("H951")
    assert rows(tmp, MINE) == []


# ====================================================================================================== the counted run
def test_the_counted_run(sandbox):
    state, tmp = sandbox
    rep = ls_runner.run_prelock("H951")
    assert state["loaded"] == ["2021-12-31"]
    got = rows(tmp, MINE)
    assert got == [("baseline", "baseline"), ("neighbour", "terciles"), ("neighbour", "dollar-neutral"),
                   ("neighbour", "fewer sleeves")]
    trial = json.loads(rows(tmp, "SELECT metrics FROM trials WHERE hyp_id='H951' AND kind='baseline'")[0][0])
    assert set(trial) >= {"mean_excess_annual", "sharpe", "t_hac", "sr_daily", "trades", "twin_p", "look_ahead_ok",
                          "mean_at_double_cost"}
    verdicts = rows(tmp, "SELECT hyp_id, stage, verdict, gates FROM verdicts")
    assert len(verdicts) == 1 and verdicts[0][:2] == ("H951", "pre_lockbox")
    marked = json.loads(verdicts[0][3])
    assert [g["gate"] for g in marked] == list(gates.STOCK_GATES) and {g["gates_version"] for g in marked} == {"v2"}
    assert rep["verdict"] == verdicts[0][2] and rep["gates_version"] == "v2" and rep["engine"] == "stocks_ls"
    assert set(rep) >= FUND_REPORT_KEYS and rep["paper_trading"] is True
    ev = rep["evidence"]
    g = {x["gate"]: x for x in rep["gates"]}
    assert g["G8"]["passed"] is None                                  # v2: alpha is reported, never deciding
    assert g["G2"]["need"] == gates.V2_G2_NEED
    assert ev["leak"]["ok"] is True and ev["leak"]["dates_tested"] >= 5
    assert ev["twins"]["n_twins"] == 6 and 1 / 7 <= ev["twins"]["p_value"] <= 1.0
    assert ev["metrics"]["first"] == state["card"].meta["scored_pre_lockbox"][0]
    assert ev["metrics"]["last"] == "2021-12-31"
    (h1, h2) = gates.stock_halves(ev["metrics"]["first"])
    assert (ev["slices"]["first_half"]["from"], ev["slices"]["first_half"]["to"]) == h1
    assert (ev["slices"]["second_half"]["from"], ev["slices"]["second_half"]["to"]) == h2
    assert [n["label"] for n in ev["neighbours"]] == ["terciles", "dollar-neutral", "fewer sleeves"]
    assert ev["dsr"]["n_family"] == 5                                 # the earlier trial and this run's four
    assert [s["sleeve"] for s in ev["standalone"]] == ["SP06", "SP11", "SP19", "N2"]
    assert all("mean_excess_annual" in s for s in ev["standalone"])
    folder = tmp / "research" / "reports" / "H951"
    page = (folder / "prelock.md").read_text()
    assert "Each sleeve alone" in page and "PAPER research" in page and "| G3 |" in page
    daily = pd.read_csv(folder / "prelock_daily.csv", index_col=0)
    assert list(daily.columns)[:3] == ["net_excess", "gross_excess", "cost"] and len(daily) == ev["metrics"]["sessions"]
    status = rows(tmp, "SELECT status FROM hypotheses WHERE id='H951'")[0][0]
    assert status == rep["verdict"]
    # G10 works on the report as on every other (the fund page renders it without a missing key)
    out = runner.run_fdr(["H951"])
    assert "H951" in out and json.loads((folder / "prelock.json").read_text())["fdr"]["batch_size"] == 1
    # a second run needs --rerun, and is then counted
    with pytest.raises(runner.PipelineError, match="already has a baseline"):
        ls_runner.run_prelock("H951")
    ls_runner.run_prelock("H951", rerun=True)
    assert [r[0] for r in rows(tmp, MINE)].count("rerun") == 1


def test_the_twins_use_the_cards_seeds(sandbox, monkeypatch, made_up):
    data, first = made_up
    seen = []
    real = ls_twins.twin_decisions_many

    def spy(decisions, d, rngs, start=None, end=None, prepared=None):
        seen.extend(r.bit_generator.state for r in rngs)
        return real(decisions, d, rngs, start, end, prepared)

    monkeypatch.setattr(ls_runner.ls_twins, "twin_decisions_many", spy)
    st = StubStack(**card_meta(first)["params"])
    dec = st.decisions(data)
    s = st.score_start(data)
    ls_runner.twin_test(st, data, dec, s, len(data.sessions) - 1, LSCosts(), 0.0, n=3, seed=[43, 0])
    assert seen == [np.random.default_rng([43, 0, j]).bit_generator.state for j in range(3)]


def test_the_real_cards_header_satisfies_the_runner():
    card = cards.parse(ROOT / "research" / "hypotheses" / "H043-long-short-stock-stack.md")
    assert card.meta["engine"] == "stocks_ls" and cards.gates_version(card.meta) == "v2"
    first, hurdle, tw = ls_runner.check_card(card) if cards.is_committed(card.path) else (None, None, None)
    if first is not None:
        assert (first, hurdle, tw) == ("2017-02-01", 3.0, {"kind": "spell_preserving_swap", "n": 200, "seed": [43, 0]})
    assert ls_runner.twin_setting(card.meta, "H043") == ls_runner.TWINS


# ====================================================================================================== G0
@pytest.fixture(scope="module")
def g0_case():
    data = make_data(n_keys=22, seed=4, halts=0, stops=False)
    return data


def _g0(data, peek=None, points=None, every=30):
    st = StubStack(sleeves=["SP06", "SP11", "N2"], peek=peek)
    dec = st.decisions(data)
    s = st.score_start(data)
    e = len(data.sessions) - 1
    pts = points if points is not None else ls_runner.g0_points(dec, data.sessions, s, e)[::every]
    return ls_runner.look_ahead(st, data, dec, s, e, points=pts), st, dec, s


def test_g0_passes_an_honest_stack(g0_case):
    out, *_ = _g0(g0_case)
    assert out["ok"] is True and out["failures"] == [] and out["dates_tested"] >= 10
    assert out["modes"] == list(ls_runner.G0_MODES) and out["targets_compared"] is True


@pytest.mark.parametrize("peek", ["decisions", "rf"])
def test_g0_catches_a_stack_that_reads_the_next_close_or_the_next_bill_rate(g0_case, peek):
    out, *_ = _g0(g0_case, peek=peek)
    assert out["ok"] is False and out["failures"]
    assert any(w in out["failures"][0] for w in ("decision", "betas", "target"))


def test_g0_catches_targets_that_read_the_next_close(g0_case):
    out, *_ = _g0(g0_case, peek="targets")
    assert out["ok"] is False and "targets()" in out["failures"][0]


def trade_points(data, n=4):
    st = StubStack(sleeves=["SP06", "SP11", "N2"])
    dec = st.decisions(data)
    s = st.score_start(data)
    return [t for t in sorted({d.trade for decs in dec.values() for d in decs if not d.cash}) if t > s + 30][:n]


def test_g0_never_reads_held_weights(g0_case, monkeypatch):
    data = g0_case
    points = trade_points(data)                 # trade sessions: a held weight changes at that open
    out, *_ = _g0(data, peek="held", points=points)
    assert out["ok"] is True                    # execution at the opens (and R9) is outside G0 by design
    calls = []
    real = StubStack.held_weights
    monkeypatch.setattr(StubStack, "held_weights", lambda self, *a, **k: calls.append(1) or real(self, *a, **k))
    out, *_ = _g0(data, points=points[:2])
    assert out["ok"] is True and calls == []


def test_g0_asks_for_the_baseline_window(g0_case, monkeypatch):
    seen = []
    real = StubStack.decisions
    monkeypatch.setattr(StubStack, "decisions", lambda self, data, start=None: seen.append(start) or
                        real(self, data, start=start))
    out, st, dec, s = _g0(g0_case, points=[400])
    assert out["ok"] is True and seen[-3:] == [s, s, s]           # three corruptions, each asked from S*
    assert ls_runner.stack_decisions(type("Old", (), {"decisions": lambda self, data: "no start"})(), None, 5) == \
        "no start"                                                  # a stack without `start` is asked without it


def test_g0_is_not_fooled_by_the_stopped_trading_rule_reading_ahead():
    data = make_data(n_keys=22, seed=4, halts=0, stops=False)
    st = StubStack(sleeves=["SP06", "SP11", "N2"])
    dec = st.decisions(data)
    s = st.score_start(data)
    _, dw = ls_runner.held(st, data, dec, s)
    d = s + 200
    while not (np.abs(dw[d - 2]) > 0).any() or d in {x.trade for v in dec.values() for x in v}:
        d += 1
    k = int(np.flatnonzero(np.abs(dw[d - 2]) > 0)[0])
    data.has_bar[d - 1:d + 1, k] = False                # a halt of two sessions; its bars come back at d + 1
    refresh(data)
    out, st, dec, s = _g0(data, points=[d])
    assert out["ok"] is True, out["failures"]
    # blanking after d reveals a "stop" at d - 2, which ends the holding at its last close: R9's own look ahead, which
    # is why G0 compares decisions() and targets() and never the held weights
    nw, _ = ls_runner.held(st, data, dec, s)
    blank = ls_runner.corrupt(data, d, "blank", np.random.default_rng(0))
    nw2, _ = ls_runner.held(st, blank, st.decisions(blank, start=s), s)
    assert nw[d - 1, k] != 0 and nw2[d - 1, k] == 0
    assert np.array_equal(st.targets(data, dec)[:d + 2], st.targets(blank, st.decisions(blank, start=s))[:d + 2])


def test_corrupt_spoils_every_later_value_but_the_known_ones(g0_case):
    data = g0_case
    d = 400
    for mode in ls_runner.G0_MODES:
        c = ls_runner.corrupt(data, d, mode, np.random.default_rng(1))
        for name in ("O", "C", "night", "day", "V"):
            a, b = getattr(data, name), getattr(c, name)
            assert np.array_equal(a[:d + 1], b[:d + 1], equal_nan=True)
            assert not np.array_equal(a[d + 1:], b[d + 1:], equal_nan=True)
        assert np.array_equal(c.rf[:d + 1], data.rf[:d + 1]) and not np.array_equal(c.rf[d + 1:], data.rf[d + 1:],
                                                                                      equal_nan=True)
        f0, f1 = data.funds["XLK"]["adj_close"], c.funds["XLK"]["adj_close"]
        assert np.array_equal(f0[:d + 1], f1[:d + 1]) and not np.array_equal(f0[d + 1:], f1[d + 1:], equal_nan=True)
        for name in ("U", "rank", "sector"):
            assert getattr(c, name) is getattr(data, name)
        assert c.month_ranks is data.month_ranks
        if mode == "blank":
            assert not c.has_bar[d + 1:].any() and (c.V[d + 1:] == 0).all()
    assert data.has_bar[d + 1:].any()                     # the data themselves are never changed


# ====================================================================================================== the dispatch
def test_qlab_research_run_sends_only_long_short_cards_here(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(ls_runner, "run_prelock", lambda h, rerun=False: calls.append(("ls", h)) or {"ls": True})
    monkeypatch.setattr(stock_runner, "run_prelock", lambda h, rerun=False: calls.append(("stock", h)) or {"s": 1})
    path = tmp_path / "card.md"
    path.write_text("x")
    kinds = {"H951": {"engine": "stocks_ls"}, "H952": {"engine": "stocks"}, "H953": {}}
    monkeypatch.setattr(cards, "find", lambda h: cards.Card(path, {"id": h, "status": "REJECTED", **kinds[h]}, ""))
    # a made-up card for other rules: loop v2's refusal of new cards is tested in test_budget_build.py
    monkeypatch.setattr(runner, "check_budget", lambda card, rerun=False: None)
    assert runner.run_prelock("H951") == {"ls": True}
    assert runner.run_prelock("H952") == {"s": 1}
    with pytest.raises(runner.PipelineError, match="not runnable"):     # a fund card: the fund path, as before
        runner.run_prelock("H953")
    assert calls == [("ls", "H951"), ("stock", "H952")]
