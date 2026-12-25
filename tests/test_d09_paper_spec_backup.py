"""D09's paper stage, area H: backups and the rest of the suite (SPEC sections 1 R2-R3, 8, 10 and 9.H, tests T49 and
T50), with the frozen and untouched areas the ground rules name. Blind tests.

Written from research/drafts/d09-paper/SPEC.md as committed at 648ca9e and from the code and tests of main 9b93c30,
never from the build. The comparisons with main 9b93c30 read it with `git show` / `git diff`, as SPEC T23 and section
10 do: they pin this build's untouched areas to the commit it was cut from.

T50's other half, "the whole suite passes", is the suite itself; this file checks that no existing test file changed.
Offline and in temporary folders only: see tests/_d09_paper_spec_support.py.
"""
from __future__ import annotations

import json
import os
import sqlite3
import subprocess
from pathlib import Path

import pytest
import yaml

from qlab import backup

from ._d09_paper_spec_support import BASE, REPO, network_tripwire, never_the_real_env  # noqa: F401


def _git(*args: str) -> subprocess.CompletedProcess:
    out = subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, timeout=120)
    assert out.returncode in (0, 1), out.stderr.decode()[:300]
    return out


def _show(path: str) -> bytes:
    out = _git("show", f"{BASE}:{path}")
    assert out.returncode == 0, f"{path} is not in {BASE}"
    return out.stdout


def _db(path: Path, rows: int) -> None:
    """As tests/test_backup.py builds its tiny ledgers."""
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE t(x INTEGER)")
    con.executemany("INSERT INTO t VALUES (?)", [(i,) for i in range(rows)])
    con.commit()
    con.close()


def _count(path: Path) -> int:
    con = sqlite3.connect(path)
    try:
        return con.execute("SELECT count(*) FROM t").fetchone()[0]
    finally:
        con.close()


@pytest.fixture
def backup_lab(tmp_path):
    """tests/test_backup.py's lab root, under its own name (it must not clash with live_fixtures.lab)."""
    root = tmp_path / "lab"
    _db(root / "var/lab.db", 5)
    _db(root / "var/paper.db", 2)
    _db(root / "var/stockbot/state.db", 7)
    (root / "reports/daily").mkdir(parents=True)
    (root / "reports/daily/2026-12-14.md").write_text("report")
    (root / "var/logs").mkdir(parents=True, exist_ok=True)
    (root / "var/logs/notifications.jsonl").write_text("{}\n")
    (root / ".env").write_text("SECRET=do-not-copy\n")
    return root


# ===================================================================================================== T49
def test_T49_the_ledgers_lists_gain_exactly_one_optional_entry():
    """SPEC 8, C8, F9: LEDGERS keeps its three; OPTIONAL_LEDGERS gains stockbot-paper.db -> var/stockbot/paper.db; the
    module docstring names it. (Stack 2's ledger joined them on the owner's yes of 2026-12-25.)"""
    assert backup.LEDGERS == {"lab.db": "var/lab.db", "paper.db": "var/paper.db",
                              "stockbot-state.db": "var/stockbot/state.db"}
    assert backup.OPTIONAL_LEDGERS == {"optionsbot-state.db": "var/optionsbot/state.db",
                                       "stockbot-paper.db": "var/stockbot/paper.db",
                                       "stackbot-state.db": "var/stackbot/state.db"}
    assert "var/stockbot/paper.db" in (backup.__doc__ or "")


def test_T49_the_paper_book_is_copied_and_checked(backup_lab, tmp_path):
    """T49: a valid var/stockbot/paper.db is copied as stockbot-paper.db, checked, listed and never written; the fund
    bots' var/paper.db is still its own ledger."""
    src = backup_lab / "var/stockbot/paper.db"
    _db(src, 4)
    before = backup._sha256(src)
    m = backup.make_backup(backup_lab, tmp_path / "dest", day="2026-12-14")
    day = tmp_path / "dest/2026-12-14"
    assert _count(day / "stockbot-paper.db") == 4 and _count(day / "paper.db") == 2
    assert m["ledgers"]["stockbot-paper.db"] == {"status": "ok", "integrity": "ok", "optional": True,
                                                 "source": str(src)}
    assert m["files"]["stockbot-paper.db"]["sha256"] == backup._sha256(day / "stockbot-paper.db")
    assert m["ok"] is True and json.loads((day / "manifest.json").read_text())["ok"] is True
    assert backup._sha256(src) == before


def test_T49_a_missing_paper_book_is_recorded_and_is_no_failure(backup_lab, tmp_path, monkeypatch):
    """T49: without the file (shadow, before any promotion): status missing, the manifest ok, exit 0, no warning."""
    m = backup.make_backup(backup_lab, tmp_path / "dest", day="2026-12-14")
    assert m["ledgers"]["stockbot-paper.db"]["status"] == "missing"
    assert m["ledgers"]["stockbot-paper.db"]["optional"] is True
    assert m["ok"] is True and not (tmp_path / "dest/2026-12-14/stockbot-paper.db").exists()
    monkeypatch.setattr(backup, "_warn", lambda *a: pytest.fail(f"no warning expected: {a}"))
    assert backup.main(["--root", str(backup_lab), "--dest", str(tmp_path / "dest"), "--no-mirror",
                        "--day", "2026-12-15"]) == 0


def test_T49_a_damaged_paper_book_fails_the_run_and_the_rest_is_still_copied(backup_lab, tmp_path, monkeypatch):
    """T49 and SPEC 8: a copy that exists but fails its check fails the run; lab.db is still copied."""
    bad = backup_lab / "var/stockbot/paper.db"
    bad.write_bytes(b"this is not a database" * 200)
    sent = []
    monkeypatch.setattr(backup, "_warn", lambda title, body: sent.append(title))
    code = backup.main(["--root", str(backup_lab), "--dest", str(tmp_path / "dest"), "--no-mirror",
                        "--day", "2026-12-14"])
    m = json.loads((tmp_path / "dest/2026-12-14/manifest.json").read_text())
    assert code == 1 and m["ok"] is False and sent == ["Backup failed"]
    assert m["ledgers"]["stockbot-paper.db"]["status"] in ("error", "corrupt")
    assert _count(tmp_path / "dest/2026-12-14/lab.db") == 5
    assert _count(tmp_path / "dest/2026-12-14/stockbot-state.db") == 7


def test_the_backup_docs_name_the_paper_book():
    """SPEC 8: docs/BACKUPS.md's table row and restore mapping stockbot-paper.db -> var/stockbot/paper.db."""
    text = (REPO / "docs" / "BACKUPS.md").read_text()
    assert "stockbot-paper.db" in text and "var/stockbot/paper.db" in text


# ===================================================================================================== T50, R2, R3
ACCEPTANCE_REASON = ("an acceptance check of the paper build against main 9b93c30 (SPEC section 10), run before the "
                     "merge; once the build is on main it would flag every later change to these files, so it runs only "
                     "with QLAB_D09_PAPER_ACCEPTANCE=1")
ACCEPTANCE_ONLY = pytest.mark.skipif(os.environ.get("QLAB_D09_PAPER_ACCEPTANCE") != "1", reason=ACCEPTANCE_REASON)


@ACCEPTANCE_ONLY
def test_T50_no_existing_test_file_changed():
    """T50 and SPEC 10 item 2: every file under tests/ at main 9b93c30 is byte-identical to it."""
    out = _git("ls-tree", "-r", "--name-only", BASE, "tests/")
    paths = [p for p in out.stdout.decode().splitlines() if p]
    assert "tests/test_stockbot.py" in paths and "tests/test_backup.py" in paths
    changed = [p for p in paths if not (REPO / p).exists() or (REPO / p).read_bytes() != _show(p)]
    assert changed == []


UNTOUCHED = ["config/bots.yaml", "qlab/data/minute.py", "ops", "prompts", "qlab/optionsbot", "qlab/live",
             "qlab/execution", "qlab/stocks", "qlab/stockbot/clock.py", "qlab/stockbot/fingerprint.py",
             "qlab/stockbot/control.py", "qlab/stockbot/universe.py", "qlab/stockbot/feed.py", "config/system.yaml"]


@ACCEPTANCE_ONLY
def test_R2_R3_the_frozen_and_untouched_areas_have_no_diff():
    """R2 (D09 frozen), R3 (untouched areas) and SPEC 10 item 3: `git diff 9b93c30 -- <those paths>` is empty."""
    out = _git("diff", "--stat", BASE, "--", *UNTOUCHED)
    assert out.returncode == 0 and out.stdout.decode().strip() == "", out.stdout.decode()[:2000]


def _d09_entry(text: str) -> str:
    """config/stockbot.yaml's D09 rule entry, from `id: D09` to the fingerprint line (SPEC 10 item 3)."""
    lines = text.splitlines()
    a = next(i for i, x in enumerate(lines) if x.strip() == "- id: D09")
    b = next(i for i in range(a, len(lines)) if lines[i].strip().startswith("fingerprint:"))
    return "\n".join(lines[a:b + 1])


def test_R2_the_d09_entry_and_the_stage_key_of_the_config_are_unchanged():
    """R2, F8, C9: the D09 entry (strategy, params, capital_fraction, card, proven, failed_conditions and fingerprint
    60019a4486f13fcd) is the text of main 9b93c30; the file still says stage: shadow; the fund side's switch in
    config/system.yaml stays false."""
    now, then = (REPO / "config" / "stockbot.yaml").read_text(), _show("config/stockbot.yaml").decode()
    assert _d09_entry(now) == _d09_entry(then)
    raw, old = yaml.safe_load(now), yaml.safe_load(then)
    assert raw["stage"] == "shadow"
    assert raw["rules"] == old["rules"] and raw["rules"][0]["fingerprint"] == "60019a4486f13fcd"
    assert raw["capital"] == old["capital"] and raw["control"] == old["control"]
    system = yaml.safe_load((REPO / "config" / "system.yaml").read_text())
    assert system["execution"]["alpaca_paper"]["enabled"] is False


def test_the_docs_describe_the_paper_stage():
    """SPEC 8: STOCK-BOT.md gains "The paper stage"; OPERATIONS.md covers promote, stop, the kill switch's effect,
    the mirror and mirror-check, and what to do after a parity error."""
    stock = (REPO / "docs" / "STOCK-BOT.md").read_text()
    assert "The paper stage" in stock and "mirror.py" in stock
    ops = (REPO / "OPERATIONS.md").read_text()
    for word in ("promote-to-paper", "back-to-shadow", "mirror-check", "parity"):
        assert word in ops, word
