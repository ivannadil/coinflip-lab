"""The pipeline's rules, exercised end to end with a strategy that has no edge.

Uses the real cached prices (skipped when the cache is empty) but a throwaway
ledger and report folder, so no real hypothesis is touched or counted.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from qlab import config
from qlab.research import cards, ledger, runner


@pytest.fixture()
def sandbox(tmp_path, monkeypatch):
    if not (config.CACHE / "daily" / "SPY.csv.gz").exists():
        pytest.skip("no cached data; run `qlab data refresh`")
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "lab.db")
    monkeypatch.setattr(config, "RESEARCH", tmp_path / "research")
    card_file = tmp_path / "T001.md"
    card_file.write_text("---\nid: T001\n---\nnoise card for tests\n")
    meta = {"id": "T001", "title": "noise", "family": "test_noise", "status": "CARD", "novelty": "none",
            "strategy": "random_windows", "params": {"symbol": "SPY", "k": 4, "seed": 123}, "null": "shift",
            "t_hurdle": 2.0, "post_publication_from": "2012-01-01",
            "neighbors": [{"label": "k=5", "params": {"k": 5}}, {"label": "k=3", "params": {"k": 3}}]}
    card = cards.Card(card_file, meta, "body")
    state = {"committed": True}
    monkeypatch.setattr(cards, "find", lambda hyp_id: card)
    monkeypatch.setattr(cards, "is_committed", lambda path: state["committed"])
    monkeypatch.setattr(runner, "N_TWINS_SHIFT", 200)
    monkeypatch.setattr(Path, "relative_to", lambda self, other: self, raising=False)
    # a made-up card for other rules: loop v2's refusal of new cards is tested in test_budget_build.py
    monkeypatch.setattr(runner, "check_budget", lambda card, rerun=False: None)
    return card, state, tmp_path


def test_uncommitted_card_is_refused(sandbox):
    card, state, _ = sandbox
    state["committed"] = False
    with pytest.raises(runner.PipelineError, match="commit the card"):
        runner.run_prelock("T001")


def test_full_path_counts_trials_and_enforces_one_lockbox_look(sandbox):
    card, state, tmp = sandbox
    rep = runner.run_prelock("T001")
    assert rep["verdict"] in {"REJECTED", "INSUFFICIENT_DATA", "PASSED_GATES_PENDING_FDR"}
    assert rep["data"]["last"] <= config.VALIDATION_END              # pre-lockbox run never sees the lockbox
    assert {g["gate"] for g in rep["gates"]} >= {"G0", "G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8", "G9"}
    assert (tmp / "research" / "reports" / "T001" / "prelock.md").exists()
    con = ledger.connect()
    assert ledger.count_trials(con, "test_noise") == 3               # baseline + two neighbours, all counted
    with pytest.raises(runner.PipelineError, match="already has a baseline"):
        runner.run_prelock("T001")

    fdr = runner.run_fdr(["T001"])
    assert "bh_q" in fdr["T001"]

    if ledger.get_status(con, "T001") != "PASSED_PRE_LOCKBOX":       # the usual case for noise
        with pytest.raises(runner.PipelineError, match="has not passed"):
            runner.run_lockbox("T001")
        ledger.set_status(con, "T001", "PASSED_PRE_LOCKBOX", "forced, to test the lockbox rule")
    out = runner.run_lockbox("T001")
    assert out["data"]["first"] >= config.LOCKBOX_START
    assert {g["gate"] for g in out["gates"]} == {"L1", "L2", "L3"}
    assert ledger.lockbox_used(con, "T001")
    ledger.set_status(con, "T001", "PASSED_PRE_LOCKBOX", "forced again")
    with pytest.raises(runner.PipelineError, match="No second look"):
        runner.run_lockbox("T001")
    con.close()
