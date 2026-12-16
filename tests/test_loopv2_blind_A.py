"""Loop v2, part A (the failure memory and the scorecard): blind tests written from
research/drafts/loop-v2/BUILD-SPEC.md alone, plus the existing code (ledger.py, memory.py, cli.py) and the reference
scripts the spec names (research/drafts/loop-v2/classify_failures.py and g9_bars.py). No builder's code was read.

PAPER research only. Every ledger here is a temporary SQLite file in tmp_path: either made up, or built from the
committed fixture tests/fixtures/loopv2_blind_A_ledger.json, which holds every ledger row of the 67 failed cards (and
nothing else), extracted read-only from the ledger copy of 2026-12-16 that the spec names. Nothing reads var/ or the
live folder. The commands' other files (families.yaml, not-judgeable.yaml, checkpoints.yaml, lessons.yaml) are made up
in a temporary lab root.

Numbers are pinned only where the spec states them: the counts by group and by where (A1), each card's group against
the memo's CSV (A1), and the bars 2.24 and 0.53 (A2). Everything else is checked against the spec's formula or the
build's own output.

Readings of the spec (the stricter one where it was open; for the lead to settle under "Answers"):
- A1: `look` is the reference script's stage text (the spec's two examples are pinned on H001 and L02); `failed` is a
  list; a card whose numbers cannot be read (an unparsable gate value, no deciding trial, gates that are not JSON, a
  trial without its cost numbers, or a v2 card whose own t-hurdle cannot be read from its card) is "other" with a
  non-empty `note`, and the other cards are classified as before.
- A2: family_bars has no fixed key names in the spec, so a row's family is found as its one string value that names a
  family, and a bar is found under the window's name at the top level or inside one nested dict; trials so far exclude
  lockbox trials (as g9_bars.py and the G9 gate count them); the sample variance has ddof 1 and one value has no
  spread (g9_bars.py).
- A3 failures: each card's line holds its id, its full family name, where and group words; the counts come before the
  first card line; "last status change" is the last status_history row's `at`, not hypotheses.updated_at (which
  `research status` rewrites); with --since the output says the counts are all-time ("all-time", "all time", "all
  weeks", "every card" or "all cards").
- A3 scorecard: the six section titles are matched exactly as the spec quotes them, in order; "Since <date>" shows the
  date as YYYY-MM-DD; "today" may be local, UTC or New York; a missing file is said by naming the file or saying it is
  missing, not by "none"; with --write the page goes to the file and not to standard output; "the three files" are
  read as not-judgeable.yaml, checkpoints.yaml and families.yaml, and lessons.yaml missing is tested too; a
  not-judgeable entry's date may be a quoted string or a YAML date; "flagged" is checked as the line of a bot due within
  10 sessions differing (digits and id aside) from the line of a bot that is not.
- A3: every command is read-only: the ledger's bytes do not change, nothing is written to the lab root, and a
  missing ledger is never created.
- A4: the "Why (group)" cell holds exactly the group words; the rest of STRATEGY_REGISTRY.md, with that column taken
  out, equals today's page line for line.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import re
import shutil
import sqlite3
import subprocess
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import pytest
import yaml
from scipy import stats as sps

from qlab import cal, cli, config
from qlab.backtest import stats
from qlab.research import budget, critic, failures, ledger, memory

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "loopv2_blind_A_ledger.json"
MEMO_CSV = ROOT / "research" / "drafts" / "loop-v2" / "failures.csv"

GROUP_WORDS = {"no_edge": "no edge at all", "costs": "costs ate a clear edge",
               "twins": "no better than its coin-flip twins", "power": "too little data to tell",
               "market": "mostly market exposure", "g9": "G9's trial count alone", "other": "other"}
CSV_TO_GROUP = {"no signal": "no_edge", "costs": "costs", "twins": "twins", "power": "power", "market": "market",
                "G9": "g9", "other": "other"}
SPEC_COUNTS = {"no_edge": 23, "costs": 6, "twins": 28, "power": 8, "market": 1, "g9": 1}
SPEC_WHERE = {"backtest": 62, "held-back years": 4, "fresh stocks": 1}
FIELDS = ("id", "family", "status", "where", "look", "group", "group_words", "net", "gross", "t_gross", "net2x", "t",
          "hurdle", "twin_p", "twins_fail", "alpha_t", "dsr", "n_fam", "years", "years_needed", "near_miss", "failed")
DEFAULT_WINDOWS = {"stocks 5y": 1259, "funds 20y": 5040, "funds 29y": 7270}
NEW_FAMILY = "(a new family)"
LP = "liquidity_provision"
TITLES = ("All weeks", "G9's bar for a new card", "Ideas the power check refused", "Live checkpoints",
          "Critic flags without an answer")
FAILED_STATUSES = ("REJECTED", "FAILED_FINAL")

SINCE = "2030-01-01"
# The last status change of four fixture cards, moved past SINCE (or just before it) in a temporary copy. All four
# dates are the same calendar day in UTC, New York and California.
MOVED = {"H003": "2030-01-01T12:00:00+00:00", "H005": "2030-01-02T10:00:00+00:00",
         "R001": "2030-03-01T08:00:00+00:00", "H023": "2029-12-31T12:00:00+00:00"}
SINCE_IDS = ("H003", "H005", "R001")


# ------------------------------------------------------------------ the fixture ledger
@lru_cache(maxsize=1)
def _fixture() -> dict:
    return json.loads(FIXTURE.read_text())


def _rows(table: str) -> list[dict]:
    t = _fixture()["tables"][table]
    return [dict(zip(t["columns"], r)) for r in t["rows"]]


def _build(path: Path, *edits) -> Path:
    """A temporary ledger: the schema, the fixture's rows, then each edit(con)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.executescript(ledger.SCHEMA)
    for table, t in _fixture()["tables"].items():
        cols = t["columns"]
        con.executemany(f"INSERT INTO {table}({','.join(cols)}) VALUES({','.join('?' * len(cols))})", t["rows"])
    for edit in edits:
        edit(con)
    con.commit()
    con.close()
    return path


def _empty(path: Path, *edits) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.executescript(ledger.SCHEMA)
    for edit in edits:
        edit(con)
    con.commit()
    con.close()
    return path


def _insert_hyp(con, hyp_id: str, family: str, status: str, created_at: str, reason: str = "made up",
                card_path: str | None = None) -> None:
    con.execute("INSERT INTO hypotheses VALUES(?,?,?,?,?,?,?)",
                (hyp_id, f"{hyp_id}: made up for the blind tests", family, status,
                 card_path or f"research/hypotheses/{hyp_id}-made-up.md", created_at, created_at))
    con.execute("INSERT INTO status_history(hyp_id,status,reason,at) VALUES(?,?,?,?)",
                (hyp_id, status, reason, created_at))


def _insert_verdict(con, hyp_id: str, gates_text: str, stage: str = "pre_lockbox", at: str = "2026-12-14T00:00:00+00:00"):
    con.execute("INSERT INTO verdicts(hyp_id,stage,verdict,gates,at) VALUES(?,?,?,?,?)",
                (hyp_id, stage, "REJECTED", gates_text, at))


def _gates_of(hyp_id: str, stage: str = "pre_lockbox") -> list[dict]:
    rows = [r for r in _rows("verdicts") if r["hyp_id"] == hyp_id and r["stage"] == stage]
    return json.loads(rows[-1]["gates"])


def _move_decisions(con) -> None:
    for hyp_id, at in MOVED.items():
        last = con.execute("SELECT MAX(id) FROM status_history WHERE hyp_id=?", (hyp_id,)).fetchone()[0]
        con.execute("UPDATE status_history SET at=? WHERE id=?", (at, last))


def _memo_groups() -> dict[str, str]:
    with MEMO_CSV.open(newline="") as f:
        return {r["id"]: CSV_TO_GROUP[r["why (fixed order)"]] for r in csv.DictReader(f)}


def _classify(db: Path) -> list[dict]:
    con = memory._ro(db)                 # the read-only opener the spec points to (memory.py::_ro)
    try:
        return failures.classify(con)
    finally:
        con.close()


def _bars(db: Path, **kw) -> list[dict]:
    con = memory._ro(db)
    try:
        return failures.family_bars(con, **kw)
    finally:
        con.close()


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _tree(folder: Path) -> dict[str, str]:
    return {str(p.relative_to(folder)): _digest(p) for p in sorted(folder.rglob("*")) if p.is_file()}


def _real_tree_state() -> str:
    """git's view of the real worktree's files a memory command could be tempted to write (read-only check)."""
    out = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--untracked-files=all", "--",
                          "research/memory", "research/bank", "research/drafts/loop-v2", "STRATEGY_REGISTRY.md"],
                         capture_output=True, text=True)
    return out.stdout + out.stderr


def _cli(capsys, *argv: str) -> tuple[int, str]:
    code = cli.main(list(argv))
    return code, capsys.readouterr().out


# ------------------------------------------------------------------ the commands' other files, in a temporary root
@pytest.fixture()
def lab(tmp_path, monkeypatch):
    """A temporary lab root holding a copy of research/hypotheses (a v2 card's hurdle is read from its card) and the
    folders of families.yaml, not-judgeable.yaml, checkpoints.yaml and lessons.yaml. config.ROOT and config.RESEARCH
    point at it, and the three path constants of budget.py (also under the same names in memory, failures and critic,
    in case they were imported by name) point at its files. Nothing is written yet."""
    root = tmp_path / "lab"
    mem = root / "research" / "memory"
    bank = root / "research" / "bank"
    mem.mkdir(parents=True)
    bank.mkdir(parents=True)
    shutil.copytree(ROOT / "research" / "hypotheses", root / "research" / "hypotheses")
    files = {"families": mem / "families.yaml", "not_judgeable": mem / "not-judgeable.yaml",
             "checkpoints": bank / "checkpoints.yaml", "lessons": mem / "lessons.yaml"}
    monkeypatch.setattr(config, "ROOT", root)
    monkeypatch.setattr(config, "RESEARCH", root / "research")
    for mod in (budget, memory, failures, critic):
        monkeypatch.setattr(mod, "FAMILIES_FILE", files["families"], raising=False)
        monkeypatch.setattr(mod, "NOT_JUDGEABLE_FILE", files["not_judgeable"], raising=False)
        monkeypatch.setattr(mod, "CHECKPOINTS_FILE", files["checkpoints"], raising=False)
    return SimpleNamespace(root=root, tmp=tmp_path, **files)


LP_MEANING = "BLIND-MARKER-7Q: buying what forced sellers have to dump"
FAMILY_IDS = sorted({r["family"] for r in _rows("hypotheses")} | {"bond_index_flows"})


def _write_families(lab) -> None:
    lab.families.write_text(yaml.safe_dump({"families": [
        {"id": f, "means": LP_MEANING if f == LP else f"made-up meaning of {f}"} for f in FAMILY_IDS]}, sort_keys=False))


def _write_not_judgeable(lab, empty: bool = False) -> None:
    if empty:
        lab.not_judgeable.write_text("refused: []\n")
        return
    lab.not_judgeable.write_text(
        "refused:\n"
        "  - date: '2030-01-05'\n    card: research/drafts/blind/idea-one.md\n    title: blind idea one\n"
        "    family: carry\n    edge_annual: 0.02\n    p_all: 0.21\n    p_g2: 0.31\n    p_g3: 0.62\n    p_g9: 0.47\n"
        "    reason: made up for the blind tests\n    code_sha: abc1234\n"
        "  - date: 2030-01-06\n    card: research/drafts/blind/idea-two.md\n    title: blind idea two\n"
        "    family: lead_lag\n    edge_annual: 0.01\n    p_all: 0.12\n    p_g2: 0.2\n    p_g3: 0.5\n    p_g9: 0.3\n"
        "    reason: made up for the blind tests\n    code_sha: abc1234\n"
        "  - date: '2029-12-01'\n    card: research/drafts/blind/idea-old.md\n    title: blind idea old\n"
        "    family: carry\n    edge_annual: 0.02\n    p_all: 0.33\n    p_g2: 0.4\n    p_g3: 0.7\n    p_g9: 0.6\n"
        "    reason: made up for the blind tests\n    code_sha: abc1234\n")


def _write_checkpoints(lab, empty: bool = False) -> None:
    if empty:
        lab.checkpoints.write_text("bots: []\n")
        return
    today = pd.Timestamp.today().normalize()
    past = cal.sessions(today - pd.Timedelta(days=500), today)       # every session up to today
    near, far = past[-247], past[-190]       # next checkpoint (session 252) about 5 and about 62 sessions away
    lab.checkpoints.write_text("# made up for the blind tests\n" + yaml.safe_dump({"bots": [
        {"id": "blind_near_bot", "plan": "research/bank/blind-plan.md", "first_live_session": str(near.date()),
         "look_every": 252, "proven_p": 0.005},
        {"id": "blind_far_bot", "plan": "research/bank/blind-plan.md", "first_live_session": str(far.date()),
         "look_every": 252, "proven_p": 0.005},
        {"id": "O01", "plan": "docs/OPTIONS-BOT.md"},
    ]}, sort_keys=False))


LESSONS = [
    ("H004", "2026-12-01", "research/reviews/review-blind.md", "Weekly critic: blind flag H004, answered later."),
    ("H004", "2026-12-02", "the owner", "Answer: checked, the SPY rally (blind)."),
    ("H007", "2026-12-03", "research/reviews/review-blind.md", "Weekly critic: blind flag H007, never answered."),
    ("D09", "2026-12-01", "the owner", "Answer: an answer written before the flag (blind)."),
    ("D09", "2026-12-08", "research/reviews/review-blind.md", "Weekly critic: blind flag D09, after its old answer."),
    ("O01", "2026-12-08", "research/reviews/review-blind.md", "Weekly critic: blind flag O01, its answer went elsewhere."),
    ("O02", "2026-12-09", "the owner", "Answer: filed under O02 (blind)."),
    ("H010", "2026-12-09", "a note", 'A lesson that quotes "Weekly critic:" without starting with it (blind).'),
]
SHOWN, NOT_SHOWN = ("H007", "D09", "O01"), ("H004", "O02", "H010")


def _write_lessons(lab, flags: bool = True) -> None:
    rows = LESSONS if flags else [LESSONS[-1]]
    lab.lessons.write_text("lessons:\n" + "".join(
        "  " + line + "\n" for line in yaml.safe_dump(
            [{"id": i, "date": d, "source": s, "text": t} for i, d, s, t in rows], sort_keys=False,
            width=200).splitlines()))


def _write_all(lab) -> None:
    _write_families(lab)
    _write_not_judgeable(lab)
    _write_checkpoints(lab)
    _write_lessons(lab)


def _sections(page: str, since: str) -> list[str]:
    """The scorecard's six sections, in the spec's order (fails if one is missing or out of order)."""
    heads = (f"Since {since}",) + TITLES
    at, pos = [], 0
    for h in heads:
        i = page.find(h, pos)
        assert i >= 0, f"no section {h!r} after the previous one:\n{page}"
        at.append(i)
        pos = i + len(h)
    at.append(len(page))
    return [page[at[k]:at[k + 1]] for k in range(len(heads))]


def _says_none(text: str) -> bool:
    return re.search(r"\bnone\b", text, re.I) is not None


def _says_missing(text: str, name: str) -> bool:
    return name in text or re.search(r"missing|not found|no such file|does not exist|absent|no file", text,
                                     re.I) is not None


def _token(text: str, word: str) -> bool:
    return re.search(rf"(?<![\w-]){re.escape(word)}(?![\w-])", text) is not None


def _card_line(text: str, rec: dict, family: bool = True) -> str | None:
    for line in text.splitlines():
        if (_token(line, rec["id"]) and rec["where"] in line and rec["group_words"] in line
                and (not family or rec["family"] in line)):
            return line
    return None


def _count_line(lines: list[str], words: str, n: int) -> int | None:
    num = re.compile(rf"(?<![\w.]){n}(?![\w.])")
    for i, line in enumerate(lines):
        if words in line and num.search(line.replace(words, " ")):
            return i
    return None


def _count_lines(lines: list[str]) -> dict[str, int | None]:
    out = {GROUP_WORDS[g]: _count_line(lines, GROUP_WORDS[g], n) for g, n in SPEC_COUNTS.items()}
    out.update({w: _count_line(lines, w, n) for w, n in SPEC_WHERE.items()})
    return out


# ================================================================== A1: failures.classify
def test_the_fixture_is_the_67_failed_cards_and_nothing_else():
    hyps = _rows("hypotheses")
    ids = {r["id"] for r in hyps}
    assert len(hyps) == 67 and ids == set(_memo_groups()) == set(_fixture()["failed_ids"])
    assert all(r["status"] in FAILED_STATUSES for r in hyps)
    for table in ("status_history", "trials", "verdicts", "lockbox_access"):
        assert {r["hyp_id"] for r in _rows(table)} <= ids, f"{table} holds rows of other cards"


def test_classify_gives_the_spec_counts_on_the_ledger_copy(tmp_path):
    out = _classify(_build(tmp_path / "lab.db"))
    assert len(out) == 67
    assert Counter(r["group"] for r in out) == Counter(SPEC_COUNTS)
    assert Counter(r["where"] for r in out) == Counter(SPEC_WHERE)


def test_classify_matches_the_memo_csv_card_by_card(tmp_path):
    got = {r["id"]: r["group"] for r in _classify(_build(tmp_path / "lab.db"))}
    want = _memo_groups()
    wrong = {i: (got.get(i), g) for i, g in want.items() if got.get(i) != g}
    assert not wrong, f"cards whose group differs from failures.csv (got, memo): {wrong}"


def test_classify_gives_every_field_in_plain_words(tmp_path):
    out = _classify(_build(tmp_path / "lab.db"))
    hyps = {r["id"]: r for r in _rows("hypotheses")}
    for r in out:
        missing = [k for k in FIELDS if k not in r]
        assert not missing, f"{r.get('id')}: no field {missing}"
        assert r["group"] in GROUP_WORDS and r["group_words"] == GROUP_WORDS[r["group"]], r
        assert r["where"] in SPEC_WHERE, r
        assert isinstance(r["look"], str) and r["look"].strip(), r
        assert r["family"] == hyps[r["id"]]["family"] and r["status"] == hyps[r["id"]]["status"]
        assert isinstance(r["failed"], (list, tuple)), r
        assert r["near_miss"] is None or isinstance(r["near_miss"], str), r
    looks = {r["id"]: r["look"] for r in out}
    assert looks["H001"] == "pre-lockbox gates" and looks["L02"] == "league round 1 (2016-19)"


def test_classify_orders_by_created_at_then_id(tmp_path):
    out = _classify(_build(tmp_path / "lab.db"))
    want = [r["id"] for r in sorted(_rows("hypotheses"), key=lambda r: (r["created_at"], r["id"]))]
    assert [r["id"] for r in out] == want


def test_classify_reads_only_rejected_and_failed_final_cards(tmp_path):
    gates = json.dumps(_gates_of("H001"))
    others = ("CARD", "SHADOW", "PASSED_PRE_LOCKBOX", "PASSED_GATES_PENDING_FDR", "FORWARD_TEST", "AWAITING_DATA",
              "INSUFFICIENT_DATA", "HELD_UP", "LEAGUE_4")

    def add(con):
        for i, status in enumerate(others):
            _insert_hyp(con, f"Y{900 + i}", "carry", status, f"2026-12-14T00:00:0{i}+00:00")
            _insert_verdict(con, f"Y{900 + i}", gates)
    out = _classify(_build(tmp_path / "lab.db", add))
    assert {r["id"] for r in out} == set(_memo_groups())


def _add_unreadable(con) -> None:
    """Four failed cards whose numbers cannot be read, dated after every fixture card."""
    g = _gates_of("H001")
    for x in g:
        if x["gate"] == "G2":
            x["value"] = "mean n/a, t n/a"
    _insert_hyp(con, "X901", "carry", "REJECTED", "2026-12-14T00:00:01+00:00", "failed G2")
    _insert_verdict(con, "X901", json.dumps(g))
    _insert_hyp(con, "X902", "intraday_momentum", "REJECTED", "2026-12-14T00:00:02+00:00",
                "league 1 round 1: failed made money at double cost")             # and no trial row at all
    _insert_hyp(con, "X903", "carry", "REJECTED", "2026-12-14T00:00:03+00:00", "failed G2, G3")
    _insert_verdict(con, "X903", "this is not JSON {")
    base = next(r for r in _rows("trials") if r["hyp_id"] == "L02" and r["kind"] == "league1_r1_baseline")
    metrics = {k: v for k, v in json.loads(base["metrics"]).items() if k not in ("cost_annual", "mean_at_double_cost")}
    _insert_hyp(con, "X904", "intraday_momentum", "REJECTED", "2026-12-14T00:00:04+00:00",
                "league 1 round 1: failed made money at double cost")
    cols = [c for c in base if c != "id"]
    row = {**base, "hyp_id": "X904", "metrics": json.dumps(metrics)}
    con.execute(f"INSERT INTO trials({','.join(cols)}) VALUES({','.join('?' * len(cols))})", [row[c] for c in cols])


def _assert_other_with_note(rec: dict) -> None:
    assert rec["group"] == "other" and rec["group_words"] == "other", rec
    assert isinstance(rec.get("note"), str) and rec["note"].strip(), f"{rec['id']}: an unreadable card needs a note"


def test_classify_gives_other_with_a_note_when_numbers_cannot_be_read(tmp_path):
    out = _classify(_build(tmp_path / "lab.db", _add_unreadable))
    by_id = {r["id"]: r for r in out}
    for hyp_id in ("X901", "X902", "X903", "X904"):
        _assert_other_with_note(by_id[hyp_id])
    assert [r["id"] for r in out][-4:] == ["X901", "X902", "X903", "X904"]
    assert {i: by_id[i]["group"] for i in _memo_groups()} == _memo_groups(), "the readable cards changed group"


def test_classify_gives_other_when_a_v2_cards_own_hurdle_cannot_be_read(tmp_path):
    def add(con):
        _insert_hyp(con, "X905", "calendar_behavioural", "REJECTED", "2026-12-14T00:00:05+00:00", "failed G3",
                    card_path="research/hypotheses/X905-no-such-card.md")
        _insert_verdict(con, "X905", json.dumps(_gates_of("H044")))     # gates v2: G2 has no t-hurdle of its own
    out = _classify(_build(tmp_path / "lab.db", add))
    _assert_other_with_note(next(r for r in out if r["id"] == "X905"))


def test_classify_reads_without_writing_and_handles_an_empty_ledger(tmp_path):
    db = _build(tmp_path / "lab.db")
    before = _digest(db)
    assert len(_classify(db)) == 67
    assert _digest(db) == before
    assert _classify(_empty(tmp_path / "empty.db")) == []


# ================================================================== A2: G9's bar per family
def _formula(sessions: int, n_trials: int, sharpes: list[float]) -> float:
    var_null = 1.0 / (sessions - 1)
    var_obs = float(np.var(sharpes, ddof=1)) if len(sharpes) > 1 else 0.0
    emax = stats.expected_max_sharpe(n_trials, max(var_null, var_obs))
    return (emax + sps.norm.ppf(0.95) / math.sqrt(sessions - 1)) * math.sqrt(252)


@pytest.mark.parametrize("sessions,n_trials,sharpes", [
    (7270, 5, []), (5040, 5, []), (1259, 5, []), (1259, 1, []), (2520, 2, [0.02]),
    (5040, 30, [0.01, 0.03, -0.02, 0.05, 0.0]), (7270, 72, [0.0, 0.1, -0.1, 0.05]), (7270, 100, [0.001, 0.0011]),
])
def test_g9_bar_is_the_spec_formula(sessions, n_trials, sharpes):
    got = failures.g9_bar(sessions, n_trials, sharpes)
    assert got == pytest.approx(_formula(sessions, n_trials, sharpes), rel=1e-9, abs=1e-12)


def test_g9_bar_takes_the_larger_variance():
    base = failures.g9_bar(7270, 10, [])
    assert failures.g9_bar(7270, 10, [0.02]) == pytest.approx(base, rel=1e-12)           # one value: no spread
    assert failures.g9_bar(7270, 10, [0.0010, 0.0011]) == pytest.approx(base, rel=1e-12)  # spread below chance
    assert failures.g9_bar(7270, 10, [0.0, 0.1, -0.1]) > base + 0.5                        # a wide spread sets it
    assert failures.g9_bar(7270, 50, []) > failures.g9_bar(7270, 10, []) > failures.g9_bar(7270, 2, [])
    assert failures.g9_bar(1259, 10, []) > failures.g9_bar(5040, 10, []) > failures.g9_bar(7270, 10, [])


def test_g9_bar_of_a_new_family_on_funds_29y_is_053():
    assert failures.g9_bar(7270, 5, []) == pytest.approx(0.53, abs=0.01)


def _trial_families(db: Path) -> dict[str, tuple[int, list[float]]]:
    con = sqlite3.connect(db)
    try:
        out: dict[str, list] = {}
        for fam, m in con.execute("SELECT family, metrics FROM trials WHERE kind != 'lockbox'"):
            out.setdefault(fam, []).append(json.loads(m or "{}").get("sr_daily"))
    finally:
        con.close()
    return {f: (len(v), [x for x in v if x is not None]) for f, v in out.items()}


def _family_of(row: dict, known: set[str]) -> str:
    hits = {v for v in row.values() if isinstance(v, str) and (v in known or v == NEW_FAMILY)}
    assert len(hits) == 1, f"cannot tell which family this row is for: {row}"
    return hits.pop()


def _bar(row: dict, window: str) -> float:
    v = row.get(window)
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    for v in row.values():
        if isinstance(v, dict) and window in v:
            return float(v[window])
    raise AssertionError(f"no bar for the window {window!r} in {row}")


def _ints(row: dict) -> list[int]:
    """Every whole number the row holds, at the top level or inside one nested dict."""
    values = list(row.values()) + [v for d in row.values() if isinstance(d, dict) for v in d.values()]
    return [int(v) for v in values if isinstance(v, (int, float)) and not isinstance(v, bool) and float(v).is_integer()]


def test_family_bars_on_the_ledger_copy(tmp_path):
    db = _build(tmp_path / "lab.db")
    fams = _trial_families(db)
    rows = _bars(db)
    by_family = {_family_of(r, set(fams)): r for r in rows}
    assert len(by_family) == len(rows), "one row per family"
    assert set(by_family) == set(fams) | {NEW_FAMILY}, "one row per family that has trials, plus a new family"
    assert _bar(by_family[LP], "funds 29y") == pytest.approx(2.24, abs=0.01)
    assert _bar(by_family[NEW_FAMILY], "funds 29y") == pytest.approx(0.53, abs=0.01)
    assert 67 in _ints(by_family[LP]) and 0 in _ints(by_family[NEW_FAMILY]), "each row holds its trials so far"
    for fam, row in by_family.items():
        n, srs = fams.get(fam, (0, []))
        for window, sessions in DEFAULT_WINDOWS.items():
            assert _bar(row, window) == pytest.approx(_formula(sessions, n + 5, srs), abs=0.006), (fam, window)


def test_family_bars_take_other_windows(tmp_path):
    db = _build(tmp_path / "lab.db")
    fams = _trial_families(db)
    rows = _bars(db, windows={"blind 4y": 1008})
    for row in rows:
        fam = _family_of(row, set(fams))
        n, srs = fams.get(fam, (0, []))
        assert _bar(row, "blind 4y") == pytest.approx(_formula(1008, n + 5, srs), abs=0.006), fam


def test_family_bars_on_an_empty_ledger_hold_only_a_new_family(tmp_path):
    rows = _bars(_empty(tmp_path / "empty.db"))
    assert len(rows) == 1 and _family_of(rows[0], set()) == NEW_FAMILY
    assert _bar(rows[0], "funds 29y") == pytest.approx(0.53, abs=0.01)


def test_family_bars_leave_lockbox_trials_out(tmp_path):
    def add(con):
        con.execute("INSERT INTO trials(hyp_id,family,kind,label,metrics) VALUES(?,?,?,?,?)",
                    ("D09", LP, "lockbox", "lockbox", json.dumps({"sr_daily": 5.0})))
    db = _build(tmp_path / "lab.db", add)
    row = next(r for r in _bars(db) if _family_of(r, set(_trial_families(db))) == LP)
    assert _bar(row, "funds 29y") == pytest.approx(2.24, abs=0.01) and 67 in _ints(row)


# ================================================================== A3: qlab memory failures
def test_memory_failures_prints_the_counts_then_one_line_per_card(tmp_path, capsys):
    db = _build(tmp_path / "lab.db")
    recs = _classify(db)
    code, out = _cli(capsys, "memory", "failures", "--ledger", str(db))
    assert code == 0
    lines = out.splitlines()
    counts = _count_lines(lines)
    assert all(i is not None for i in counts.values()), f"counts missing in plain words: {counts}\n{out}"
    card_at = {}
    for rec in recs:
        line = _card_line(out, rec)
        assert line, f"no line for {rec['id']} with its family, where and group words"
        card_at[rec["id"]] = lines.index(line)
    assert max(counts.values()) < min(card_at.values()), "the counts come first, then the cards"


def test_memory_failures_since_lists_recent_cards_and_keeps_all_time_counts(tmp_path, capsys):
    db = _build(tmp_path / "lab.db", _move_decisions)
    recs = _classify(db)
    code, out = _cli(capsys, "memory", "failures", "--since", SINCE, "--ledger", str(db))
    assert code == 0
    listed = {r["id"] for r in recs if _card_line(out, r)}
    assert listed == set(SINCE_IDS), f"listed since {SINCE}: {sorted(listed)}"
    assert all(i is not None for i in _count_lines(out.splitlines()).values()), "the counts stay all-time"
    assert re.search(r"all[- ]?time|all weeks|every card|all cards", out, re.I), "the output says the counts are all-time"


@pytest.mark.parametrize("command", ["failures", "families", "scorecard"])
def test_memory_commands_read_config_db_path_by_default(lab, monkeypatch, capsys, command):
    _write_all(lab)
    db = _build(lab.tmp / "default" / "lab.db")
    monkeypatch.setattr(config, "DB_PATH", db)
    extra = ["--since", "2000-01-01"] if command == "scorecard" else []
    code, out = _cli(capsys, "memory", command, *extra)
    assert code == 0
    assert (LP if command == "families" else "H001") in out


def test_memory_commands_are_read_only(lab, capsys):
    _write_all(lab)
    db = _build(lab.tmp / "ro" / "lab.db", _move_decisions)
    os.chmod(db, 0o444)
    before, lab_before, real_before = _digest(db), _tree(lab.root), _real_tree_state()
    for argv in (["memory", "failures", "--ledger", str(db)], ["memory", "failures", "--since", SINCE, "--ledger", str(db)],
                 ["memory", "families", "--ledger", str(db)], ["memory", "scorecard", "--ledger", str(db)],
                 ["memory", "scorecard", "--since", SINCE, "--ledger", str(db)]):
        code, _ = _cli(capsys, *argv)
        assert code == 0, argv
    assert _digest(db) == before, "a memory command wrote to the ledger"
    assert _tree(lab.root) == lab_before, "a memory command wrote a file in the lab"
    assert _real_tree_state() == real_before, "a memory command wrote into the worktree"
    assert sorted(p.name for p in db.parent.iterdir()) == ["lab.db"]


@pytest.mark.parametrize("command", ["failures", "families", "scorecard"])
def test_memory_commands_never_create_a_missing_ledger(lab, capsys, command):
    _write_all(lab)
    in_folder = lab.tmp / "missing-lab.db"               # its folder exists: a read-write connect would create it
    nowhere = lab.tmp / "nowhere" / "lab.db"             # its folder does not exist either
    for missing in (in_folder, nowhere):
        try:
            cli.main(["memory", command, "--ledger", str(missing)])
        except BaseException:  # noqa: BLE001 - how it refuses is not pinned; that it creates nothing is
            pass
        capsys.readouterr()
    assert not in_folder.exists(), "a read-only command created a ledger"
    assert not nowhere.exists() and not nowhere.parent.exists(), "a read-only command created a ledger folder"


# ================================================================== A3: qlab memory families
def test_memory_families_shows_the_bars_and_each_definition(lab, capsys):
    _write_all(lab)
    db = _build(lab.tmp / "lab.db")
    code, out = _cli(capsys, "memory", "families", "--ledger", str(db))
    assert code == 0
    for fam in set(_trial_families(db)) | {NEW_FAMILY}:
        assert fam in out, f"{fam} is missing from the table"
    assert LP_MEANING in out, "the family's one-line definition from families.yaml is shown"


def test_memory_families_runs_without_families_yaml(lab, capsys):
    _write_not_judgeable(lab)
    _write_checkpoints(lab)
    _write_lessons(lab)
    assert not lab.families.exists()
    code, out = _cli(capsys, "memory", "families", "--ledger", str(_build(lab.tmp / "lab.db")))
    assert code == 0 and LP in out and NEW_FAMILY in out


# ================================================================== A3: qlab memory scorecard
def test_scorecard_has_its_six_sections_in_order_with_their_content(lab, capsys):
    _write_all(lab)
    db = _build(lab.tmp / "lab.db", _move_decisions)
    recs = {r["id"]: r for r in _classify(db)}
    code, page = _cli(capsys, "memory", "scorecard", "--since", SINCE, "--ledger", str(db))
    assert code == 0
    since, weeks, g9, refused, checkpoints, flags = _sections(page, SINCE)

    for hyp_id in SINCE_IDS:                                     # 1. each card decided since then
        line = _card_line(since, recs[hyp_id], family=False)
        assert line, f"Since {SINCE}: no line for {hyp_id} with its group words and where"
        if recs[hyp_id]["near_miss"]:
            assert recs[hyp_id]["near_miss"] in line, f"{hyp_id}: its near miss is not shown"
    for hyp_id in set(recs) - set(SINCE_IDS):
        assert not _token(since, hyp_id), f"{hyp_id} was not decided since {SINCE}"

    assert all(i is not None for i in _count_lines(weeks.splitlines()).values()), weeks   # 2. all weeks

    assert LP in g9 and NEW_FAMILY in g9, g9                     # 3. the A2 table, funds 20y and stocks 5y only
    assert "20y" in g9 and "5y" in g9 and "29y" not in g9, g9

    assert "blind idea one" in refused or "idea-one.md" in refused, refused    # 4. refused since --since
    assert "blind idea two" in refused or "idea-two.md" in refused, refused
    assert "blind idea old" not in refused and "idea-old.md" not in refused, refused
    assert re.search(r"(?<![\w.-])[23](?![\w.-])", refused), "the total is shown"

    near = next((x for x in checkpoints.splitlines() if "blind_near_bot" in x), None)    # 5. live checkpoints
    far = next((x for x in checkpoints.splitlines() if "blind_far_bot" in x), None)
    assert near and far, checkpoints

    def plain(line: str, bot: str) -> str:
        return re.sub(r"\d", "", line.replace(bot, "")).strip()
    assert plain(near, "blind_near_bot") != plain(far, "blind_far_bot"), (
        f"a checkpoint within 10 sessions is not flagged:\n{near}\n{far}")

    for hyp_id in SHOWN:                                          # 6. critic flags without an answer
        assert _token(flags, hyp_id), f"{hyp_id}'s unanswered flag is missing:\n{flags}"
    for hyp_id in NOT_SHOWN:
        assert not _token(flags, hyp_id), f"{hyp_id} has no unanswered flag:\n{flags}"


def test_scorecard_says_none_in_each_empty_section(lab, capsys):
    _write_families(lab)
    _write_not_judgeable(lab, empty=True)
    _write_checkpoints(lab, empty=True)
    _write_lessons(lab, flags=False)
    db = _empty(lab.tmp / "lab.db", lambda con: _insert_hyp(con, "H004", "rebalancing_flows", "SHADOW",
                                                            "2026-11-22T01:12:31+00:00"))
    code, page = _cli(capsys, "memory", "scorecard", "--since", SINCE, "--ledger", str(db))
    assert code == 0
    since, weeks, g9, refused, checkpoints, flags = _sections(page, SINCE)
    for name, text in (("Since", since), ("All weeks", weeks), ("refused", refused), ("checkpoints", checkpoints),
                       ("flags", flags)):
        assert _says_none(text), f"the empty section {name} does not say none:\n{text}"
    assert NEW_FAMILY in g9


@pytest.mark.parametrize("missing", ["not_judgeable", "checkpoints", "families", "lessons", "all"])
def test_scorecard_runs_with_a_file_missing(lab, capsys, missing):
    writers = {"families": _write_families, "not_judgeable": _write_not_judgeable,
               "checkpoints": _write_checkpoints, "lessons": _write_lessons}
    for name, write in writers.items():
        if missing not in (name, "all"):
            write(lab)
    db = _build(lab.tmp / "lab.db", _move_decisions)
    code, page = _cli(capsys, "memory", "scorecard", "--since", SINCE, "--ledger", str(db))
    assert code == 0
    sections = _sections(page, SINCE)
    if missing in ("not_judgeable", "all"):
        assert _says_missing(sections[3], "not-judgeable.yaml"), f"section 4 does not say its file is missing:\n{sections[3]}"
    if missing in ("checkpoints", "all"):
        assert _says_missing(sections[4], "checkpoints.yaml"), f"section 5 does not say its file is missing:\n{sections[4]}"
    assert _card_line(sections[0], next(r for r in _classify(db) if r["id"] == "H003"), family=False)


def test_scorecard_since_defaults_to_seven_days_before_today(lab, capsys):
    _write_all(lab)
    code, page = _cli(capsys, "memory", "scorecard", "--ledger", str(_empty(lab.tmp / "lab.db")))
    assert code == 0
    todays = {date.today(), datetime.now(timezone.utc).date(), datetime.now(ZoneInfo("America/New_York")).date()}
    assert any(f"Since {(d - timedelta(days=7)).isoformat()}" in page for d in todays), page[:400]


def test_scorecard_write_puts_the_page_in_the_file_only(lab, capsys):
    _write_all(lab)
    db = _build(lab.tmp / "lab.db", _move_decisions)
    before = _digest(db)
    target = lab.tmp / "out" / "scorecard.md"
    target.parent.mkdir()
    code, out = _cli(capsys, "memory", "scorecard", "--since", SINCE, "--ledger", str(db), "--write", str(target))
    assert code == 0 and target.exists()
    _sections(target.read_text(), SINCE)
    assert TITLES[-1] not in out, "with --write the page goes to the file, not to standard output"
    assert _digest(db) == before
    assert sorted(p.name for p in target.parent.iterdir()) == ["scorecard.md"]


# ================================================================== A4: the registry shows why
def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip()[1:-1].split("|")]


def _join(cells: list[str]) -> str:
    if cells and all(c and set(c) <= set("-:") for c in cells):
        return "|" + "|".join(cells) + "|"
    return "| " + " | ".join(cells) + " |"


def _today_page(db: Path) -> list[str]:
    """STRATEGY_REGISTRY.md as `qlab research status` writes it before loop v2 (cli.py at the base commit)."""
    con = sqlite3.connect(db)
    try:
        lines = ["# Strategy registry", "", "Generated from the ledger by `qlab research status`. Do not edit by hand.",
                 "", "| Id | Hypothesis | Family | Status | Decided by |", "|---|---|---|---|---|"]
        for hid, title, fam, status in con.execute("SELECT id,title,family,status FROM hypotheses ORDER BY id"):
            hist = con.execute("SELECT reason FROM status_history WHERE hyp_id=? ORDER BY id DESC LIMIT 1",
                               (hid,)).fetchone()
            lines.append(f"| {hid} | {title} | {fam} | {status} | {hist[0] if hist else ''} |")
        trials = con.execute("SELECT COUNT(*) FROM trials WHERE kind!='lockbox'").fetchone()[0]
        looks = con.execute("SELECT COUNT(*) FROM lockbox_access").fetchone()[0]
    finally:
        con.close()
    lines += ["", f"Trials recorded so far: {trials} (every backtest run counts).", f"Lockbox looks used: {looks}."]
    return [_join(_cells(x)) if x.startswith("|") else x for x in lines]


def test_research_status_adds_why_group_and_keeps_the_rest_of_the_page(lab, monkeypatch, capsys):
    def add(con):
        _insert_hyp(con, "H004", "rebalancing_flows", "SHADOW", "2026-11-22T01:12:31+00:00", "promoted to shadow")
        _insert_hyp(con, "O03", "volatility_risk_premium", "CARD", "2026-12-11T23:18:34+00:00", "card registered")
    db = _build(lab.tmp / "var" / "lab.db", add)
    monkeypatch.setattr(config, "DB_PATH", db)
    monkeypatch.setattr(config, "VAR", db.parent)
    monkeypatch.setattr(config, "LOGS", db.parent / "logs")
    monkeypatch.setattr(cli, "_register", lambda: [])      # the card register is not the registry writer's change
    real_registry = ROOT / "STRATEGY_REGISTRY.md"
    real_before = _digest(real_registry) if real_registry.exists() else None
    code, _ = _cli(capsys, "research", "status")
    assert code == 0
    page = (lab.root / "STRATEGY_REGISTRY.md").read_text().rstrip("\n").split("\n")
    head = next(x for x in page if x.startswith("| Id |"))
    cells = _cells(head)
    assert "Why (group)" in cells and len(cells) == 6, head
    k = cells.index("Why (group)")
    rest, why = [], {}
    for line in page:
        if not line.startswith("|"):
            rest.append(line)
            continue
        c = _cells(line)
        assert len(c) == 6, line
        w = c.pop(k)
        rest.append(_join(c))
        if c[0] not in ("Id",) and not set(c[0]) <= set("-:"):
            why[c[0]] = w
    assert rest == _today_page(db), "the page changed beyond the new column"
    memo = _memo_groups()
    for hyp_id, w in why.items():
        assert w == (GROUP_WORDS[memo[hyp_id]] if hyp_id in memo else ""), (hyp_id, w)
    assert set(why) == set(memo) | {"H004", "O03"}
    assert (_digest(real_registry) if real_registry.exists() else None) == real_before
