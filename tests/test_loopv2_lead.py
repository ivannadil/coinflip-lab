"""Loop v2, part E (the lead's own work; research/drafts/loop-v2/BUILD-SPEC.md part E and its Answers). PAPER research
only: made-up cards, made-up prices, temporary ledgers and folders. Nothing here opens the lab's own ledger.

Covered:
- `qlab research register`, `run` and `status` no longer record a new card (any but H001 to H044) before its first run:
  the first run records it, after the budget check (cli._register). A card the budget refuses therefore leaves nothing
  in the ledger, and a card that only waits does not count against its family's two new cards a month.
- Through the command line, the third new card of a family in one month is refused with nothing recorded, while the
  first two run.
- Grandfathered cards, and new cards already in the ledger, are recorded exactly as before.
- `qlab power` is one of the commands (cli.py's module loop).
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import pytest
import yaml

from qlab import cli, config
from qlab.research import budget, cards, ledger, runner
from tests.synth import random_panel

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 20, 18, 0, tzinfo=timezone.utc)
POWER = {"checked_on": "2026-12-18", "sims": 200, "p_all": 0.62, "verdict": "judgeable",
         "source": "research/papers/made-up-note.md, entry 1", "edge_annual": 0.03}


def fund_meta(hyp_id: str, family: str = "carry", **over) -> dict:
    meta = {"id": hyp_id, "title": f"a made-up fund card {hyp_id} for loop v2's tests", "family": family,
            "status": "CARD", "novelty": "none", "engine": "daily", "strategy": "random_windows",
            "params": {"symbol": "SPY", "k": 4, "seed": 123}, "null": "shift", "t_hurdle": 3.0, "power": dict(POWER)}
    meta.update(over)
    return meta


def write_card(folder: Path, meta: dict) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{meta['id']}-made-up.md"
    path.write_text(f"---\n{yaml.safe_dump(meta, sort_keys=False)}---\nA made-up card for tests (PAPER research only).\n")
    return path


def rows(path: Path, table: str, hyp_id: str) -> list:
    con = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
    try:
        col = "id" if table == "hypotheses" else "hyp_id"
        return con.execute(f"SELECT * FROM {table} WHERE {col}=?", (hyp_id,)).fetchall()   # noqa: S608 (fixed names)
    finally:
        con.close()


def trial_kinds(path: Path, hyp_id: str) -> list:
    con = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
    try:
        return con.execute("SELECT kind FROM trials WHERE hyp_id=? ORDER BY id", (hyp_id,)).fetchall()
    finally:
        con.close()


@pytest.fixture()
def lab(tmp_path, monkeypatch):
    """A temporary lab with H044's real card (grandfathered), a fixed clock, made-up prices and a ledger holding one
    trial of another family (a lab whose ledger exists)."""
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.setattr(config, "RESEARCH", tmp_path / "research")
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "var" / "lab.db")
    for name in ("VAR", "LOGS", "REPORTS"):
        monkeypatch.setattr(config, name, tmp_path / name.lower())
    folder = tmp_path / "research" / "hypotheses"
    monkeypatch.setattr(cards, "CARD_DIR", folder)
    monkeypatch.setattr(cards, "is_committed", lambda path: True)
    monkeypatch.setattr(cards, "code_sha", lambda: "abc1234")
    monkeypatch.setattr(runner, "build_panel", lambda symbols, *a, **k: random_panel(
        "2010-01-04", "2021-12-31", symbols=tuple(sorted(symbols)), seed=7))
    monkeypatch.setattr(runner.store, "dataset_fingerprint", lambda names: "synthetic")
    monkeypatch.setattr(runner, "N_TWINS_SHIFT", 100)
    monkeypatch.setattr(budget, "_now", lambda: NOW)
    monkeypatch.setattr(ledger, "now", lambda: "2026-12-20T18:00:00+00:00")
    real = next((ROOT / "research" / "hypotheses").glob("H044-*.md"))
    folder.mkdir(parents=True)
    (folder / real.name).write_text(real.read_text())
    con = ledger.connect()
    con.execute("INSERT INTO trials(hyp_id,family,kind,label,strategy,params,data_until,data_fingerprint,code_sha,"
                "card_sha,started_at,metrics) VALUES('H001','overnight_risk_transfer','baseline','baseline','s','{}',"
                "'2021-12-31','-','-','-','2026-12-01T00:00:00+00:00','{\"sr_daily\": 0.01}')")
    con.commit()
    con.close()

    class Lab:
        tmp = tmp_path
        db = tmp_path / "var" / "lab.db"
        cards_dir = folder

    return Lab


def test_register_records_grandfathered_cards_and_leaves_a_new_card_for_its_first_run(lab, capsys):
    write_card(lab.cards_dir, fund_meta("H045"))
    assert cli.main(["research", "register"]) == 0
    out = capsys.readouterr().out
    assert "1 cards registered; 1 new card(s) wait for their first run, which records them (loop v2): H045" in out
    assert len(rows(lab.db, "hypotheses", "H044")) == 1
    assert rows(lab.db, "hypotheses", "H045") == [] and rows(lab.db, "status_history", "H045") == []


def test_status_lists_the_waiting_card_under_the_table_without_recording_it(lab, capsys):
    write_card(lab.cards_dir, fund_meta("H045"))
    assert cli.main(["research", "status"]) == 0
    page = (lab.tmp / "STRATEGY_REGISTRY.md").read_text()
    assert "| H044 |" in page and "| H045 |" not in page
    assert page.rstrip().endswith("New cards waiting for their first run, which records them in the ledger (loop v2): "
                                  "H045.")
    assert rows(lab.db, "hypotheses", "H045") == []


def test_status_with_no_new_card_is_the_page_it_was(lab, capsys):
    assert cli.main(["research", "status"]) == 0
    page = (lab.tmp / "STRATEGY_REGISTRY.md").read_text()
    assert "waiting for their first run" not in page
    assert page.rstrip().endswith("Lockbox looks used: 0.")


def test_a_new_card_already_in_the_ledger_is_recorded_as_before(lab):
    write_card(lab.cards_dir, fund_meta("H045"))
    con = ledger.connect()
    ledger.upsert_hypothesis(con, "H045", "an older title", "carry", "research/hypotheses/H045-made-up.md")
    con.close()
    assert cli.main(["research", "register"]) == 0
    assert rows(lab.db, "hypotheses", "H045")[0][1] == "a made-up fund card H045 for loop v2's tests"


def test_the_third_new_card_of_a_family_is_refused_through_the_command_line_with_nothing_recorded(lab, capsys):
    """Three new cards of one family run together on made-up prices: the first two run and are recorded when their
    run starts; the third is refused before anything about it is written (before this fix, all three were recorded
    first and each refused the others)."""
    for hyp_id in ("H045", "H046", "H047"):
        write_card(lab.cards_dir, fund_meta(hyp_id))
    assert cli.main(["research", "run", "H045", "H046", "H047", "--no-fdr"]) == 0
    out = capsys.readouterr().out
    assert "H045: skipped" not in out and "H046: skipped" not in out
    assert ("H047: skipped (H047: not run, and nothing recorded (loop v2)" in out
            and "already has 2 other new cards" in out)
    for hyp_id in ("H045", "H046"):
        assert [kind for kind, in trial_kinds(lab.db, hyp_id)] == ["baseline"]
    for table in ("hypotheses", "status_history", "trials", "verdicts", "lockbox_access"):
        assert rows(lab.db, table, "H047") == []
    assert not (lab.tmp / "research" / "reports" / "H047").exists()


def test_a_refused_card_on_its_own_leaves_the_ledger_byte_for_byte(lab, capsys):
    write_card(lab.cards_dir, fund_meta("H045", power={**POWER, "verdict": "not_judgeable", "p_all": 0.2}))
    assert cli.main(["research", "register"]) == 0      # the ledger as it stands before the run
    before = lab.db.read_bytes()
    assert cli.main(["research", "run", "H045", "--no-fdr"]) == 0
    assert "H045: skipped (H045: not run, and nothing recorded (loop v2)" in capsys.readouterr().out
    assert lab.db.read_bytes() == before


def test_power_is_a_command(capsys):
    with pytest.raises(SystemExit) as exc:
        cli.main(["power", "--help"])
    assert exc.value.code == 0
    assert "--refuse" in capsys.readouterr().out


def test_a_new_card_is_never_run_on_a_ledger_the_command_itself_made(tmp_path, monkeypatch, capsys):
    """With no ledger at all (a worktree or a fresh copy), `qlab research run` makes one while recording the cards
    (cli._register, as before). A new card is checked against the ledger as it stood before that, so it is refused,
    and nothing about it is recorded (build lesson 3)."""
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.setattr(config, "RESEARCH", tmp_path / "research")
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "var" / "lab.db")
    for name in ("VAR", "LOGS", "REPORTS"):
        monkeypatch.setattr(config, name, tmp_path / name.lower())
    folder = tmp_path / "research" / "hypotheses"
    monkeypatch.setattr(cards, "CARD_DIR", folder)
    monkeypatch.setattr(cards, "is_committed", lambda path: True)
    monkeypatch.setattr(budget, "_now", lambda: NOW)
    monkeypatch.setattr(runner, "build_panel", lambda *a, **k: pytest.fail("a new card was run"))
    write_card(folder, fund_meta("H045"))
    assert cli.main(["research", "run", "H045", "--no-fdr"]) == 0
    out = capsys.readouterr().out
    assert "H045: skipped (H045: not run, and nothing recorded (loop v2)" in out and "does not exist" in out
    for table in ("hypotheses", "status_history", "trials"):
        assert rows(tmp_path / "var" / "lab.db", table, "H045") == []


# ====================================================================================================== review fixes
# The independent review of 2026-12-16 (BUILD-SPEC.md, Answers 14).
def test_one_unfinished_new_card_never_stops_the_others(lab, capsys, monkeypatch):
    """Finding 3: the printed power: block has `source: ''` until the literature note is filled in. While such a card
    sits in research/hypotheses, every other card still loads and runs; the unfinished one is named and never run."""
    write_card(lab.cards_dir, fund_meta("H045", power={**POWER, "source": ""}))
    assert [c.id for c in cards.all_cards()] == ["H044"]
    assert "power.source" in cards.incomplete_cards()["H045"]
    assert cards.find("H044").id == "H044"
    with pytest.raises(cards.IncompleteCard, match=r"power\.source"):
        cards.find("H045")
    assert cli.main(["research", "status"]) == 0
    page = (lab.tmp / "STRATEGY_REGISTRY.md").read_text()
    assert "New cards not in form yet, so they cannot run (loop v2):\n- H045: H045-made-up.md: power.source" in page
    assert rows(lab.db, "hypotheses", "H045") == []
    capsys.readouterr()
    assert cli.main(["research", "run", "H045", "--no-fdr"]) == 0
    assert ("H045: skipped (H045: not run, and nothing recorded (loop v2): H045-made-up.md: power.source"
            in capsys.readouterr().out)
    ran = []
    monkeypatch.setattr(runner, "run_prelock", lambda h, rerun=False: ran.append(h) or (_ for _ in ()).throw(
        runner.PipelineError(f"{h}: stopped by the test")))
    assert cli.main(["research", "run", "--all", "--no-fdr"]) == 0
    out = capsys.readouterr().out
    assert ran == ["H044"] and "H045: skipped (H045: not run, and nothing recorded (loop v2):" in out
    assert rows(lab.db, "hypotheses", "H045") == []


def test_a_trial_run_of_the_power_check_cannot_let_a_card_run(lab, capsys):
    """Finding 2: a block from a trial run of a few simulations, or with an edge above 100% a year, is refused when the
    card is read, so the card cannot run, and nothing about it is recorded."""
    for hyp_id, power in (("H045", {**POWER, "sims": 3}), ("H046", {**POWER, "edge_annual": 2.0})):
        write_card(lab.cards_dir, fund_meta(hyp_id, power=power))
    assert cli.main(["research", "run", "H045", "H046", "--no-fdr"]) == 0
    out = capsys.readouterr().out
    assert "H045: skipped" in out and "power.sims must be a whole number of at least 200" in out
    assert "H046: skipped" in out and "power.edge_annual must be a number above 0 and at most 1" in out
    for hyp_id in ("H045", "H046"):
        assert rows(lab.db, "hypotheses", hyp_id) == []


def test_a_checkpoint_reached_midweek_still_asks_on_saturday(tmp_path, monkeypatch):
    """Finding 5: the scorecard keeps showing a reached checkpoint until an `Answer:` lesson dated on or after it
    records the owner's decision; only then does it show the next one."""
    from datetime import date

    from qlab.research import failures
    root = tmp_path / "lab"
    (root / "research" / "bank").mkdir(parents=True)
    (root / "research" / "memory").mkdir(parents=True)
    cp = root / "research" / "bank" / "checkpoints.yaml"
    cp.write_text("bots:\n  - id: bot\n    first_live_session: '2026-12-21'\n    look_every: 10\n")
    lessons = root / "research" / "memory" / "lessons.yaml"
    lessons.write_text("lessons:\n")
    monkeypatch.setattr(budget, "CHECKPOINTS_FILE", cp)
    (row,) = failures.checkpoint_rows(date(2027, 1, 8), root=root)   # session 10 was Tuesday 2027-01-05
    assert (row["checkpoint_no"], row["next_checkpoint"], row["date"], row["due_in"], row["soon"]) == (
        1, 10, "2027-01-05", -3, True)
    con = sqlite3.connect(":memory:")
    con.executescript(ledger.SCHEMA)
    page = failures.scorecard(con, since=date(2027, 1, 2), today=date(2027, 1, 8), root=root)
    assert ("- bot: 13 sessions so far; checkpoint 1 at session 10, 2027-01-05 (REACHED 3 sessions ago; it asks the "
            "owner until an `Answer:` lesson for bot records the decision) **SOON**") in page
    lessons.write_text("lessons:\n  - id: bot\n    date: '2027-01-06'\n    source: owner\n"
                       "    text: 'Answer: keep it as it is.'\n")
    (row,) = failures.checkpoint_rows(date(2027, 1, 8), root=root)
    assert (row["checkpoint_no"], row["next_checkpoint"], row["due_in"]) == (2, 20, 7)


def test_one_odd_options_record_leaves_the_other_cards_row(tmp_path, monkeypatch):
    """Finding 6: a record the critic cannot read (here a TypeError) turns only that card's row into words; the other
    card's row, and the review, go on."""
    from qlab.research import critic
    from tests.test_critic_v2_build import _options_cfg, _options_ledger
    folder = tmp_path / "optionsbot"
    _options_ledger(folder, cycles=[("O02", "2026-12-07", "2026-12-08", 0.0010)], flags={}, sessions={})
    real = critic.options_row

    def odd(card, *a, **k):
        if card.id == "O01":
            raise TypeError("unsupported operand type(s) for +: 'float' and 'NoneType'")
        return real(card, *a, **k)
    monkeypatch.setattr(critic, "options_row", odd)
    o1, o2 = critic._options_rows(root=folder, when="2026-12-16", cfg=_options_cfg())
    assert o1["id"] == "O01" and "its record could not be read" in o1["status"] and "TypeError" in o1["status"]
    assert o2["id"] == "O02" and o2["cycles"] == 1


def test_the_power_command_refuses_a_card_whose_prices_are_not_cached(tmp_path, monkeypatch, capsys):
    """Finding 4: a draft naming a symbol the data cache does not hold gets a plain refusal, not a traceback."""
    from qlab.data.sources import DataError
    from qlab.research import power

    def missing(*a, **k):
        raise DataError("no cached data for ZZZZ: run `qlab data refresh`")
    monkeypatch.setattr(power, "check", missing)
    card = write_card(tmp_path, fund_meta("H045"))
    assert cli.main(["power", str(card), "--edge", "3"]) == 2
    assert "qlab power: refused: the card's prices are not in the data cache (DataError" in capsys.readouterr().out


def test_a_stock_cards_printed_block_says_nothing_was_simulated():
    """Style finding: a stock card's answer is worked out, not simulated, so its block says sims 0, and its head line
    does not claim made-up prices."""
    from qlab.research import power
    r = {"simulated": False, "sims": 200, "p_all": 0.41, "verdict": "not_judgeable", "sharpe_annual": 1.6}
    block = yaml.safe_load(power.power_block(r, today="2026-12-16"))["power"]
    assert block["sims"] == 0 and block["sharpe_annual"] == 1.6 and "edge_annual" not in block
