"""The counted runner for stock cards (qlab/research/stock_runner.py; research/drafts/stock-gates/SPEC.md section 4), on
made-up markets only. Paper research only: no real prices are read, the ledger and the reports are temporary, and the
card is a temporary stock card (never H037, whose run waits for its own commit).

Covered: every precondition refuses before anything is written; each trial is recorded as soon as its numbers exist
(the baseline before the neighbours are computed, every trial before the gates); the kinds and labels; the halves come
from gates.stock_halves; the panel never runs past 2021-12-31; the report keeps the fund report's top-level keys, its
Markdown is the stock page, prelock_daily.csv is written, and runner.run_fdr works on it; a rerun is counted; fund
cards never reach this runner. A ledger that is new or holds no earlier trial is refused (review S3), and the costs
never charge a spread measured after 2021 (review S1). And the fund runner: run_lockbox and refresh_derived refuse a
stock card, a fund card with the stock_swap twin is refused, and every committed fund report still renders exactly as
committed.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from qlab import config
from qlab.research import cards, gates, ledger, runner, stock_runner
from qlab.stocks import leak, news
from qlab.stocks import panel as panel_mod
from qlab.stocks.base import StockStrategy
from qlab.stocks.costs import StockCostModel
from qlab.stocks.rules import _bars_from_nights
from tests.synth_stocks import full_span_panel

ROOT = Path(__file__).resolve().parents[1]
FUND_REPORT_KEYS = {"id", "title", "stage", "tier", "run_at", "strategy", "data", "code_sha", "card_sha",
                    "costs_bps_per_side", "verdict", "failed_gates", "gates", "evidence"}


class EveryFewSessions(StockStrategy):
    """A test rule (never on a card): at the close of every `every`-th session (by calendar day number, so the same
    on any panel), buy the `picks` first keys by name that are in the universe, hold `hold` sessions."""
    name = "test_every_few_sessions"
    version = "1"
    defaults = {"bar_minutes": 30, "every": 9, "hold": 4, "picks": 2}

    def __init__(self, **params):
        super().__init__(**params)
        self.bar_minutes = int(self.params["bar_minutes"])

    def weights(self, panel):
        D, B, K = panel.o.shape
        W, N = self._zeros(panel)
        order = np.argsort(np.array(panel.keys, dtype=object), kind="stable")
        day_number = pd.DatetimeIndex(panel.days).asi8 // 86_400_000_000_000
        until = np.full(K, -1)
        size = 1.0 / (int(self.params["picks"]) * 3)
        for d in range(D):
            until[until == d] = -1
            if day_number[d] % int(self.params["every"]) == 0:
                pool = [k for k in order if panel.U[d, k] == 1 and until[k] < 0][: int(self.params["picks"])]
                for k in pool:
                    until[k] = d + int(self.params["hold"])
            N[d] = np.where(until > d, size, 0.0)
        return _bars_from_nights(N, panel), N


def stock_meta(**over) -> dict:
    meta = {"id": "H950", "title": "a made-up stock card", "family": "test_stock_family", "status": "CARD",
            "novelty": "none", "engine": "stocks", "strategy": EveryFewSessions.name, "params": {"every": 9},
            "null": "stock_swap", "t_hurdle": 2.0, "universe": "top200", "replication_universe": "ranks201-400",
            "benchmarks": ["SPY"], "scored_pre_lockbox": ["2017-01-03", "2021-12-31"],
            "post_publication_from": "2017-01-03",
            "neighbors": [{"label": "every 7 sessions", "params": {"every": 7}},
                          {"label": "hold 6 sessions", "params": {"hold": 6}}]}
    meta.update(over)
    return meta


def seed_earlier_trial() -> None:
    """One trial of another card in the temporary ledger, so that it looks like the lab's (never empty)."""
    con = ledger.connect()
    ledger.record_trial(con, hyp_id="H001", family="an_earlier_family", kind="baseline", label="baseline",
                        strategy="earlier", params={}, data_until="2021-12-31", data_fingerprint="-", code_sha="-",
                        card_sha="-", metrics={"sr_daily": 0.01})
    con.close()


@pytest.fixture()
def sandbox(tmp_path, monkeypatch):
    """A temporary ledger that already holds an earlier trial (as the lab's does) and a temporary report folder, a
    made-up panel (2016-01-04 to 2021-12-31), simple costs, no real data files, and every commit check passing unless
    a test says otherwise."""
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "lab.db")
    monkeypatch.setattr(config, "RESEARCH", tmp_path / "research")
    for name in ("VAR", "LOGS", "REPORTS"):
        monkeypatch.setattr(config, name, tmp_path / name.lower())
    seed_earlier_trial()
    monkeypatch.setitem(stock_runner.RULES, EveryFewSessions.name, EveryFewSessions)
    base = full_span_panel(n_keys=8, seed=21)
    state = {"panel": lambda: base.copy(), "committed": True, "code": "abc1234", "tree": "", "built": [],
             "snapshots": []}

    def build(start, end, bar_minutes=30, history_from=None, **kw):
        state["built"].append((str(start), str(end), bar_minutes, history_from))
        return state["panel"]()

    def attach(panel, *a, **k):
        D, K = panel.U.shape
        out = {name: np.zeros((D, K)) for name in news.FLAGS}
        panel.known.update(out)
        return out
    real_check = leak.check
    monkeypatch.setattr(leak, "check", lambda s, p, **kw: real_check(s, p, n_points=4, deep_days=1, idle_days=1,
                                                                      max_change_points=10, seed=5))
    monkeypatch.setattr(panel_mod, "build_stock_panel", build)
    monkeypatch.setattr(news, "attach", attach)
    monkeypatch.setattr(stock_runner, "stock_costs",
                        lambda snapshot=None: state["snapshots"].append(snapshot) or StockCostModel())
    monkeypatch.setattr(stock_runner, "data_fingerprint", lambda panel, spreads=None, sec_files=True: "synthetic")
    monkeypatch.setattr(cards, "is_committed", lambda path: state["committed"])
    monkeypatch.setattr(cards, "code_sha", lambda: state["code"])
    monkeypatch.setattr(stock_runner, "git_status_tracked", lambda: state["tree"])
    card_file = tmp_path / "H950-made-up.md"
    card_file.write_text("---\nid: H950\n---\nmade-up stock card for tests\n")
    state["card"] = cards.Card(card_file, stock_meta(), "body")
    monkeypatch.setattr(cards, "find", lambda hyp_id: state["card"])
    # a made-up card for other rules: loop v2's refusal of new cards is tested in test_budget_build.py
    monkeypatch.setattr(runner, "check_budget", lambda card, rerun=False: None)
    return state, tmp_path


MINE = "SELECT kind, label FROM trials WHERE hyp_id='H950' ORDER BY id"          # the test card's trials


def rows(tmp_path, sql: str, *args):
    if not (tmp_path / "lab.db").exists():
        return []
    con = sqlite3.connect(tmp_path / "lab.db")
    try:
        return con.execute(sql, args).fetchall()
    finally:
        con.close()


# ====================================================================================================== refusals
REFUSALS = [
    ("status", {"status": "AWAITING_DATA"}, "not runnable"),
    ("engine", {"engine": "daily"}, None),                       # a fund card: handled by the fund runner instead
    ("null", {"null": "custom"}, "null: stock_swap"),
    ("universe", {"universe": "ranks201-400"}, "universe: top200"),
    ("replication", {"replication_universe": "top200"}, "replication_universe"),
    ("benchmarks", {"benchmarks": ["SPY", "QQQ"]}, "benchmarks"),
    ("no benchmarks", {"benchmarks": None}, "benchmarks"),
    ("end", {"scored_pre_lockbox": ["2017-01-03", "2022-12-30"]}, "scored_pre_lockbox"),
    ("not a session", {"scored_pre_lockbox": ["2017-01-02", "2021-12-31"]}, "not an exchange session"),
    ("2018", {"scored_pre_lockbox": ["2018-01-02", "2021-12-31"]}, "not covered"),
    ("one date", {"scored_pre_lockbox": ["2017-01-03"]}, "scored_pre_lockbox"),
    ("hurdle", {"t_hurdle": "two"}, "t_hurdle"),
    ("unknown rule", {"strategy": "random_stock_windows"}, "no stock card rule"),
    ("bad params", {"params": {"every": 9, "nonsense": 1}}, "refuses these parameters"),
    ("neighbour bars", {"neighbors": [{"label": "15 minutes", "params": {"bar_minutes": 15}}]}, "baseline's panel"),
]


@pytest.mark.parametrize("name,change,message", REFUSALS, ids=[r[0] for r in REFUSALS])
def test_each_card_condition_refuses_before_anything_is_recorded(sandbox, name, change, message):
    state, tmp = sandbox
    state["card"] = cards.Card(state["card"].path, stock_meta(**change), "body")
    if name == "engine":                                         # the fund runner takes it, never the stock runner
        with pytest.raises(runner.PipelineError):
            stock_runner.run_prelock("H950")
    else:
        with pytest.raises(runner.PipelineError, match=message):
            runner.run_prelock("H950")
    assert state["built"] == []
    assert rows(tmp, "SELECT COUNT(*) FROM trials WHERE hyp_id='H950'") == [(0,)]
    assert rows(tmp, "SELECT COUNT(*) FROM hypotheses") == [(0,)]


@pytest.mark.parametrize("what", ["card", "code", "tree", "data", "nogit"])
def test_uncommitted_things_are_refused(sandbox, monkeypatch, what):
    state, tmp = sandbox
    if what == "card":
        state["committed"] = False
        message = "commit the card"
    elif what == "code":
        state["code"] = "abc1234-dirty"
        message = "research code has uncommitted changes"
    elif what == "nogit":
        state["code"] = "nogit"
        message = "no git"
    elif what == "tree":
        state["tree"] = " M PROJECT_STATUS.md"
        message = "tracked file"
    else:
        spreads = stock_runner.stockdata.SPREAD_SUMMARY
        monkeypatch.setattr(cards, "is_committed", lambda path: path != spreads)
        message = "half_spread_bps_stocks.json is not committed"
    with pytest.raises(runner.PipelineError, match=message):
        runner.run_prelock("H950")
    assert state["built"] == [] and rows(tmp, "SELECT COUNT(*) FROM trials WHERE hyp_id='H950'") == [(0,)]


def test_the_data_files_checked_are_the_ones_the_spec_names():
    names = {p.name for p in stock_runner.data_files()}
    assert {"action_corrections.csv", "top200.csv", "half_spread_bps_stocks.json", "cik_map.csv", "unmapped.csv",
            "filings_8k.csv.gz"} <= names


def test_the_tree_check_asks_git_for_tracked_files_only(monkeypatch):
    seen = {}

    class Done:
        returncode, stdout, stderr = 0, "", ""

    def fake_run(cmd, **kw):
        seen["cmd"] = cmd
        return Done()
    monkeypatch.setattr(stock_runner.subprocess, "run", fake_run)
    assert stock_runner.git_status_tracked() == ""
    assert seen["cmd"][-3:] == ["status", "--porcelain", "--untracked-files=no"]
    Done.returncode, Done.stderr = 128, "fatal: not a git repository"
    with pytest.raises(runner.PipelineError, match="cannot read"):
        stock_runner.git_status_tracked()


def test_a_panel_past_the_lockbox_is_refused(sandbox):
    state, tmp = sandbox
    longer = full_span_panel(n_keys=6, seed=2, end="2022-01-07")
    state["panel"] = lambda: longer
    with pytest.raises(runner.PipelineError, match="never loads lockbox data"):
        runner.run_prelock("H950")
    assert rows(tmp, "SELECT COUNT(*) FROM trials WHERE hyp_id='H950'") == [(0,)]


# ====================================================================================================== the run
def test_a_full_run_records_each_trial_first_then_the_gates(sandbox, monkeypatch):
    state, tmp = sandbox
    seen = {"neighbour_calls": [], "gates_calls": []}
    real_score, real_gates = stock_runner.score_only, gates.pre_lockbox_stocks

    def score(*a, **k):
        seen["neighbour_calls"].append(rows(tmp, MINE))
        return real_score(*a, **k)

    def gate_check(ev, t):
        seen["gates_calls"].append((rows(tmp, MINE),
                                    rows(tmp, "SELECT COUNT(*) FROM verdicts")[0][0], t))
        return real_gates(ev, t)
    monkeypatch.setattr(stock_runner, "score_only", score)
    monkeypatch.setattr(gates, "pre_lockbox_stocks", gate_check)
    rep = runner.run_prelock("H950")
    # the baseline is recorded before any neighbour is computed; each neighbour before the next
    assert seen["neighbour_calls"] == [[("baseline", "baseline")],
                                       [("baseline", "baseline"), ("neighbour", "every 7 sessions")]]
    # every trial is in the ledger before the gates are computed, and no verdict yet
    assert seen["gates_calls"] == [([("baseline", "baseline"), ("neighbour", "every 7 sessions"),
                                     ("neighbour", "hold 6 sessions")], 0, 2.0)]
    assert rows(tmp, "SELECT hyp_id, stage, verdict FROM verdicts") == [("H950", "pre_lockbox", rep["verdict"])]
    assert rows(tmp, "SELECT status FROM hypotheses WHERE id='H950'") == [(rep["verdict"],)]
    t = rows(tmp, "SELECT family, strategy, data_until, data_fingerprint, code_sha, card_sha, params FROM trials "
                  "WHERE hyp_id='H950'")
    assert {r[:6] for r in t} == {("test_stock_family", EveryFewSessions.name, "2021-12-31", "synthetic", "abc1234",
                                   state["card"].sha())}
    assert [json.loads(r[6])["every"] for r in t] == [9, 7, 9]
    baseline = json.loads(rows(tmp, "SELECT metrics FROM trials WHERE kind='baseline' AND hyp_id='H950'")[0][0])
    assert {"mean_excess_annual", "sharpe", "t_hac", "sr_daily", "trades", "twin_p", "look_ahead_ok",
            "mean_at_double_cost", "first", "last"} <= set(baseline)
    # the panel: history from 2016-01-04, never past 2021-12-31
    assert state["built"] == [("2017-01-03", "2021-12-31", 30, "2016-01-04")]
    # the gates, the evidence and the halves
    assert [g["gate"] for g in rep["gates"]] == [f"G{i}" for i in range(10)]
    ev = rep["evidence"]
    (h1f, h1t), (h2f, h2t) = gates.stock_halves("2017-01-03")
    first, second = ev["slices"]["first_half"], ev["slices"]["second_half"]
    assert (first["from"], first["to"], second["from"], second["to"]) == (h1f, h1t, h2f, h2t)
    assert first["first"] == "2017-01-03" and first["last"] == "2019-12-31"
    assert second["first"] == "2020-01-02" and second["last"] == "2021-12-31"
    assert ev["first_scoreable"] == "2017-01-03"
    assert ev["metrics"]["first"] == "2017-01-03" and ev["metrics"]["last"] == "2021-12-31"
    assert ev["twins"]["kind"] == "stock_swap" and ev["twins"]["n_twins"] == 500
    assert set(ev["leak"]) >= {"ok", "dates_tested", "failures"} and ev["leak"]["dates_tested"] > 0
    assert ev["alpha"]["benchmarks"] == ["SPY"] and len(ev["alpha"]["betas"]) == 1
    assert ev["cost_stress"]["mean_excess_annual"] < ev["metrics"]["mean_excess_annual"]
    assert ev["dsr"]["n_family"] == 3 and ev["dsr"]["n_lab"] == 4           # the lab's earlier trial counts too
    assert state["snapshots"] == [tmp / "research" / "reports" / "H950" / stock_runner.SPREADS_SNAPSHOT]
    assert [n["label"] for n in ev["neighbours"]] == ["every 7 sessions", "hold 6 sessions"]
    assert ev["slices"]["post_publication"]["first"] == "2017-01-03"
    for key in ("bootstrap", "drawdown_1y", "psr"):
        assert key in ev
    g1 = next(g for g in rep["gates"] if g["gate"] == "G1")
    assert g1["passed"] is True                                  # the stretch is the whole one
    # the report and its files
    folder = tmp / "research" / "reports" / "H950"
    saved = json.loads((folder / "prelock.json").read_text())
    assert FUND_REPORT_KEYS <= set(saved) and saved["engine"] == "stocks"
    assert saved["verdict"] == rep["verdict"] and saved["gates"] == json.loads(json.dumps(rep["gates"]))
    md = (folder / "prelock.md").read_text()
    assert "Stable through time (stocks)" in md and "ranks 201 to 400" in md and "bps_per_night" not in md
    daily = pd.read_csv(folder / "prelock_daily.csv", index_col=0)
    assert daily.index[0] == "2017-01-03" and daily.index[-1] == "2021-12-31"
    assert abs(daily["net_excess"].mean() * 252 - ev["metrics"]["mean_excess_annual"]) < 1e-9
    # the batch check works on the report unchanged
    fdr = runner.run_fdr(["H950"])
    assert fdr["H950"]["batch_size"] == 1
    again = json.loads((folder / "prelock.json").read_text())
    assert again["gates"][-1]["gate"] == "G10" and "fdr" in again
    assert "Batch check" in (folder / "prelock.md").read_text()
    runner.rerender("H950")
    assert "Stable through time (stocks)" in (folder / "prelock.md").read_text()


def test_a_second_run_needs_rerun_and_is_counted(sandbox):
    state, tmp = sandbox
    state["card"] = cards.Card(state["card"].path, stock_meta(neighbors=[]), "body")
    stock_runner.run_prelock("H950", n_twins=20)
    with pytest.raises(runner.PipelineError, match="already has a baseline"):
        runner.run_prelock("H950")
    assert rows(tmp, "SELECT kind FROM trials WHERE hyp_id='H950'") == [("baseline",)]
    rep = stock_runner.run_prelock("H950", rerun=True, n_twins=20)
    assert rows(tmp, "SELECT kind FROM trials WHERE hyp_id='H950' ORDER BY id") == [("baseline",), ("rerun",)]
    assert rep["evidence"]["dsr"]["n_family"] == 2
    assert rows(tmp, "SELECT COUNT(*) FROM verdicts") == [(2,)]


def test_disclosed_smoke_runs_are_counted_once(sandbox):
    state, tmp = sandbox
    state["card"] = cards.Card(state["card"].path, stock_meta(neighbors=[], prior_trials=2), "body")
    stock_runner.run_prelock("H950", n_twins=10)
    assert [k for k, _ in rows(tmp, MINE)] == ["smoke", "smoke", "baseline"]
    stock_runner.run_prelock("H950", rerun=True, n_twins=10)
    assert rows(tmp, "SELECT COUNT(*) FROM trials WHERE kind='smoke' AND hyp_id='H950'") == [(2,)]


def test_a_2016_start_takes_the_2016_halves_and_a_short_stretch_fails_g1(sandbox):
    state, tmp = sandbox
    state["card"] = cards.Card(state["card"].path, stock_meta(scored_pre_lockbox=["2016-04-01", "2021-12-31"],
                                                              neighbors=[]), "body")
    short = full_span_panel(n_keys=8, seed=21, end="2021-12-30")      # one session short of the stretch
    state["panel"] = lambda: short.copy()
    rep = stock_runner.run_prelock("H950", n_twins=10)
    first = rep["evidence"]["slices"]["first_half"]
    assert (first["from"], first["to"]) == ("2016-04-01", "2018-12-31")
    g = {x["gate"]: x for x in rep["gates"]}
    assert g["G1"]["passed"] is False and "2021-12-30" in g["G1"]["value"]


def test_the_earnings_rule_runs_end_to_end_on_made_up_filings(sandbox, monkeypatch):
    """H037's own class through the runner, on a made-up market whose firms report every 63 sessions."""
    state, tmp = sandbox
    rng = np.random.default_rng(4)

    def attach(panel, *a, **k):
        D, K = panel.U.shape
        out = {name: np.zeros((D, K)) for name in news.FLAGS}
        for k_ in range(K):
            out["sec_202"][int(rng.integers(0, 63))::63, k_] = 1.0
        panel.known.update(out)
        return out
    monkeypatch.setattr(news, "attach", attach)
    state["card"] = cards.Card(state["card"].path, stock_meta(
        strategy="predicted_earnings_window", params={"places": 8},
        neighbors=[{"label": "enter two sessions before", "params": {"lead_sessions": 2}}]), "body")
    rep = stock_runner.run_prelock("H950", n_twins=20)
    assert rep["evidence"]["metrics"]["trades"] > 60
    assert rep["strategy"]["name"] == "predicted_earnings_window"
    assert next(g for g in rep["gates"] if g["gate"] == "G0")["passed"] is True
    assert rows(tmp, MINE) == [("baseline", "baseline"),
                                                                       ("neighbour", "enter two sessions before")]


def test_the_runner_names_only_listed_rules():
    from qlab.stocks.earnings_rules import PredictedEarningsWindow
    from qlab.stocks.noise_rules import RandomStockWindows
    assert stock_runner.RULES["predicted_earnings_window"] is PredictedEarningsWindow
    from qlab.stocks import rules
    assert not set(stock_runner.RULES) & (set(rules.REGISTRY) | set(rules.BANK_RULES))
    assert RandomStockWindows.name not in stock_runner.RULES
    with pytest.raises(runner.PipelineError, match="no stock card rule"):
        stock_runner.make_rule(RandomStockWindows.name, {})
    with pytest.raises(runner.PipelineError, match="no stock card rule"):
        stock_runner.make_rule("trading_hours_residual_reversal", {})    # league 4's rules are not cards' rules


def test_fund_cards_never_reach_the_stock_runner(sandbox, monkeypatch):
    state, tmp = sandbox
    called = []
    monkeypatch.setattr(stock_runner, "run_prelock", lambda *a, **k: called.append(a))
    state["card"] = cards.Card(state["card"].path, {**stock_meta(), "engine": "daily", "null": "shift",
                                                    "status": "INSUFFICIENT_DATA"}, "body")
    with pytest.raises(runner.PipelineError, match="not runnable"):
        runner.run_prelock("H950")
    state["card"] = cards.Card(state["card"].path, {k: v for k, v in stock_meta().items() if k != "engine"} |
                               {"null": "shift", "status": "AWAITING_DATA"}, "body")
    with pytest.raises(runner.PipelineError, match="not runnable"):
        runner.run_prelock("H950")
    assert called == []


# ====================================================================================================== the ledger
def test_a_ledger_that_did_not_exist_before_the_run_is_refused_and_not_created(sandbox, monkeypatch):
    state, tmp = sandbox
    missing = tmp / "a-worktree" / "var" / "lab.db"
    monkeypatch.setattr(config, "DB_PATH", missing)
    with pytest.raises(runner.PipelineError,
                       match=r"does not exist: run it from the lab's own folder \(~/coinflip-lab\)"):
        runner.run_prelock("H950")
    assert not missing.exists() and not missing.parent.exists()
    assert state["built"] == [] and state["snapshots"] == []


def test_a_ledger_with_no_earlier_trial_is_refused(sandbox, monkeypatch):
    state, tmp = sandbox
    empty = tmp / "empty.db"
    monkeypatch.setattr(config, "DB_PATH", empty)
    con = ledger.connect()                                       # the tables, a hypothesis and a lockbox row only
    ledger.upsert_hypothesis(con, "H001", "t", "f", "x")
    ledger.record_trial(con, hyp_id="H001", family="f", kind="lockbox", label="lockbox", strategy="s", params={},
                        data_until="2026-11-27", data_fingerprint="-", code_sha="-", card_sha="-", metrics={})
    con.close()
    before = empty.read_bytes()
    with pytest.raises(runner.PipelineError, match="holds no earlier trial: run it from the lab's own folder"):
        runner.run_prelock("H950")
    assert empty.read_bytes() == before                          # read only: nothing registered, nothing counted
    assert state["built"] == [] and state["snapshots"] == []


def test_the_ledger_check_passes_the_lab_s_kind_of_ledger_and_says_when_it_cannot_read_one(sandbox, monkeypatch):
    state, tmp = sandbox
    stock_runner.check_ledger()                                  # the sandbox's ledger holds an earlier trial
    other = tmp / "not-a-ledger.db"
    other.write_text("this is not a SQLite file")
    monkeypatch.setattr(config, "DB_PATH", other)
    with pytest.raises(runner.PipelineError, match="cannot read the ledger"):
        runner.run_prelock("H950")
    assert other.read_text() == "this is not a SQLite file" and state["built"] == []


# ====================================================================================================== the costs
def write_table(path: Path, keys: dict) -> Path:
    path.write_text(json.dumps({"note": "made up for a test", "keys": keys}))
    return path


def test_pre_lockbox_costs_never_charge_a_spread_measured_after_2021(tmp_path, monkeypatch):
    panel = full_span_panel(n_keys=4, seed=3)                    # 2016-2021
    a, b, c, d = sorted(panel.keys)
    late = {9.0, 7.0, 8.0, 6.0, 19.0}                            # every spread measured after 2021, in bp
    table = write_table(tmp_path / "half_spread_bps_stocks.json", {
        a: {"open": {"2018": 4.0, "2022": 19.0}, "rest": {"2018": 3.0, "2022": 9.0}},   # 2022 is nearest to 2021
        b: {"rest": {"2022": 7.0, "2024": 8.0}},                                         # samples after 2021 only
        c: {"rest": {"2016": 2.0, "2026": 6.0}}})                                        # d is never sampled
    monkeypatch.setattr(stock_runner.stockdata, "SPREAD_SUMMARY", table)
    col = {k: panel.keys.index(k) for k in panel.keys}
    extra = 0.35 / 1e4
    _, fallback = StockCostModel().rates(panel)                  # half a cent at the day's open, for every key
    snapshot = tmp_path / "run" / stock_runner.SPREADS_SNAPSHOT
    for model in (stock_runner.stock_costs(snapshot), stock_runner.stock_costs()):
        at_open, rest = model.rates(panel)
        assert np.array_equal(at_open, rest)                     # conventions 1.4: the open is charged like the close
        assert np.allclose(rest[:, col[a]], 3.0 / 1e4 + extra)   # 2018's sample in every year, never 2022's
        assert np.allclose(rest[:, col[c]], 2.0 / 1e4 + extra)
        for k in (b, d):
            assert np.array_equal(rest[:, col[k]], fallback[:, col[k]])     # only later samples: the fallback
        assert not np.isin(np.round((rest - extra) * 1e4, 9), sorted(late)).any()
        assert not np.isin(np.round((model.scaled(2.0).rates(panel)[1] / 2 - extra) * 1e4, 9), sorted(late)).any()
    _, uncut = StockCostModel.measured(table).rates(panel)       # the whole table would charge 2021 the 2022 sample
    assert np.allclose(uncut[panel.days.year == 2021, col[a]], 9.0 / 1e4 + extra)
    kept = json.loads(snapshot.read_text())
    assert set(kept["keys"]) == {a, c} and kept["years_up_to"] == 2021
    assert all(int(y) <= 2021 for entry in kept["keys"].values() for years in entry.values() for y in years)


def test_the_real_cut_is_league_4s_round_2_snapshot():
    """The committed spread table cut to 2021 is, key by key and year by year, the snapshot league 4's round 2 was
    costed from (319 keys)."""
    cut = stock_runner.pre_lockbox_spreads()
    snap = json.loads((ROOT / "research" / "reports" / "league-4" / "round2_runs" /
                       "half_spread_bps_stocks.snapshot.json").read_text())
    want = {}
    for key, entry in snap["keys"].items():
        years = {slot: dict(entry[slot]) for slot in ("open", "rest") if entry.get(slot)}
        if years:
            want[key] = years
    assert cut["keys"] == want and len(want) == 319
    assert max(int(y) for entry in cut["keys"].values() for years in entry.values() for y in years) == 2021


def test_the_fingerprint_hashes_only_the_spreads_a_run_can_be_charged(tmp_path, monkeypatch):
    from types import SimpleNamespace
    keys = {"AAA": {"rest": {"2019": 3.0, "2023": 4.0}}}
    table = write_table(tmp_path / "half_spread_bps_stocks.json", keys)
    monkeypatch.setattr(stock_runner.stockdata, "SPREAD_SUMMARY", table)
    panel = SimpleNamespace(keys=["AAA"], ref={})
    snapshot = tmp_path / "run" / stock_runner.SPREADS_SNAPSHOT

    def fingerprint():
        return stock_runner.data_fingerprint(panel, stock_runner.write_spreads_snapshot(snapshot), sec_files=False)
    first = fingerprint()
    keys["AAA"]["rest"]["2023"] = 5.0                            # a later year: never charged, the same data
    write_table(table, keys)
    assert fingerprint() == first
    keys["AAA"]["rest"]["2019"] = 3.5                            # a year the run can be charged: other data
    write_table(table, keys)
    assert fingerprint() != first


# ====================================================================================================== the fund runner
@pytest.fixture()
def lab(tmp_path, monkeypatch):
    """A temporary ledger and cards made by the test (no data, no panel)."""
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "lab.db")
    for name in ("VAR", "LOGS", "REPORTS"):
        monkeypatch.setattr(config, name, tmp_path / name.lower())
    monkeypatch.setattr(config, "RESEARCH", tmp_path / "research")
    made = {}

    def card(hyp_id, **meta):
        path = tmp_path / f"{hyp_id}.md"
        path.write_text("---\nid: x\n---\n")
        made[hyp_id] = cards.Card(path, {"id": hyp_id, "title": "t", "family": "f", "status": "CARD",
                                         "strategy": "s", "params": {}, "null": "shift", **meta}, "body")
        return made[hyp_id]
    monkeypatch.setattr(cards, "find", lambda hyp_id: made[hyp_id])
    # a made-up card for other rules: loop v2's refusal of new cards is tested in test_budget_build.py
    monkeypatch.setattr(runner, "check_budget", lambda card, rerun=False: None)
    return card, tmp_path


def _status(hyp_id: str, status: str) -> None:
    con = ledger.connect()
    ledger.upsert_hypothesis(con, hyp_id, "t", "f", "x")
    ledger.set_status(con, hyp_id, status, "set by a test")
    con.close()


def test_the_fund_runner_refuses_stock_cards_at_the_lockbox_and_refresh(lab):
    card, _ = lab
    card("H905", engine="stocks", null="stock_swap")
    _status("H905", "PASSED_PRE_LOCKBOX")
    with pytest.raises(runner.PipelineError, match="no stock lockbox path"):
        runner.run_lockbox("H905")
    con = ledger.connect()
    assert not ledger.lockbox_used(con, "H905")
    con.close()
    with pytest.raises(runner.PipelineError, match="stock card"):
        runner.refresh_derived("H905", "x")


def test_a_fund_card_with_the_stock_swap_twin_is_refused(lab):
    card, _ = lab
    card("H906", engine="daily", null="stock_swap")
    for call in (lambda: runner.run_prelock("H906"), lambda: runner.run_lockbox("H906"),
                 lambda: runner.refresh_derived("H906", "x")):
        with pytest.raises(runner.PipelineError, match="stock_swap twin is for stock cards"):
            call()
    con = ledger.connect()
    assert con.execute("SELECT COUNT(*) FROM trials").fetchone()[0] == 0
    con.close()


def test_a_stock_card_goes_to_the_stock_runner_and_a_fund_card_does_not(lab, monkeypatch):
    from qlab.research import stock_runner
    card, _ = lab
    card("H907", engine="stocks", null="stock_swap")
    card("H908", status="AWAITING_DATA")
    seen = []
    monkeypatch.setattr(stock_runner, "run_prelock", lambda h, rerun=False, n_twins=500: seen.append((h, rerun)) or {})
    runner.run_prelock("H907", rerun=True)
    assert seen == [("H907", True)]
    with pytest.raises(runner.PipelineError, match="not runnable"):
        runner.run_prelock("H908")
    assert seen == [("H907", True)]


def test_fund_reports_render_exactly_as_committed():
    """The Markdown of every committed fund report is what render_markdown makes of its JSON: the stock renderer's
    dispatch changes nothing for funds. (A stock card's report, once one is committed, renders as the stock page.)"""
    paths = sorted((ROOT / "research" / "reports").glob("H*/*.json"))
    fund = 0
    for p in paths:
        if p.name == stock_runner.SPREADS_SNAPSHOT:    # the spread table a stock run charged, kept beside its report
            continue
        report = json.loads(p.read_text())
        if report.get("engine") == "stocks":
            assert runner.render_markdown(report) == stock_runner.render_markdown(report), p.name
            continue
        assert runner.render_markdown(report) == p.with_suffix(".md").read_text(), p.name
        fund += 1
    assert fund >= 30
