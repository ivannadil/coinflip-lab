"""qlab.backup: the daily copies of the lab's ledgers (owner's yes, 2026-12-04)."""
import json
import sqlite3
import tarfile
from pathlib import Path

import pytest

from qlab import backup


def _db(path: Path, rows: int) -> None:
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
def lab(tmp_path):
    root = tmp_path / "lab"
    _db(root / "var/lab.db", 5)
    _db(root / "var/paper.db", 2)
    _db(root / "var/stockbot/state.db", 7)
    (root / "reports/daily").mkdir(parents=True)
    (root / "reports/daily/2026-12-04.md").write_text("report")
    (root / "var/logs").mkdir(parents=True, exist_ok=True)
    (root / "var/logs/notifications.jsonl").write_text("{}\n")
    (root / ".env").write_text("SECRET=do-not-copy\n")
    return root


def test_each_ledger_is_copied_whole_and_checked(lab, tmp_path):
    m = backup.make_backup(lab, tmp_path / "dest", day="2026-12-04")
    day = tmp_path / "dest/2026-12-04"
    for name, n in (("lab.db", 5), ("paper.db", 2), ("stockbot-state.db", 7)):
        assert _count(day / name) == n
        assert m["ledgers"][name] == {"status": "ok", "integrity": "ok", "source": m["ledgers"][name]["source"]}
    for name, info in m["files"].items():
        assert backup._sha256(day / name) == info["sha256"]
    assert json.loads((day / "manifest.json").read_text())["ok"] is True


def test_the_keys_file_is_never_copied(lab, tmp_path):
    (lab / "reports/ops").mkdir(parents=True)
    (lab / "reports/ops/.env").write_text("SECRET=do-not-copy\n")
    (lab / "reports/ops/notes.md").write_text("a note")
    backup.make_backup(lab, tmp_path / "dest", day="2026-12-04")
    day = tmp_path / "dest/2026-12-04"
    with tarfile.open(day / "extras.tar.gz") as tf:
        names = tf.getnames()
        text = b"".join(tf.extractfile(m).read() for m in tf.getmembers() if m.isfile())
    assert "reports/daily/2026-12-04.md" in names and "reports/ops/notes.md" in names
    assert not any(Path(n).name == ".env" for n in names) and b"do-not-copy" not in text
    assert not any(p.name == ".env" for p in day.rglob("*"))


def test_a_missing_ledger_is_a_failure_not_a_crash(lab, tmp_path):
    (lab / "var/paper.db").unlink()
    m = backup.make_backup(lab, tmp_path / "dest", day="2026-12-04")
    assert m["ledgers"]["paper.db"]["status"] == "missing" and m["ok"] is False
    assert _count(tmp_path / "dest/2026-12-04/lab.db") == 5


def test_a_copy_taken_while_another_connection_writes_is_consistent(lab, tmp_path):
    writer = sqlite3.connect(lab / "var/lab.db", isolation_level=None)
    writer.execute("BEGIN IMMEDIATE")
    writer.execute("INSERT INTO t VALUES (99)")              # not committed while the copy is taken
    m = backup.make_backup(lab, tmp_path / "dest", day="2026-12-04")
    writer.execute("ROLLBACK")
    writer.close()
    assert m["ledgers"]["lab.db"]["integrity"] == "ok"
    assert _count(tmp_path / "dest/2026-12-04/lab.db") == 5


def test_a_rerun_the_same_day_replaces_that_day_and_leaves_no_partial_folder(lab, tmp_path):
    dest = tmp_path / "dest"
    backup.make_backup(lab, dest, day="2026-12-04")
    con = sqlite3.connect(lab / "var/lab.db")
    con.execute("INSERT INTO t VALUES (99)")
    con.commit()
    con.close()
    backup.make_backup(lab, dest, day="2026-12-04")
    assert _count(dest / "2026-12-04/lab.db") == 6
    assert [p.name for p in dest.iterdir()] == ["2026-12-04"]


def test_only_the_newest_days_are_kept_and_nothing_else_is_touched(tmp_path):
    dest = tmp_path / "dest"
    dest.mkdir()
    for d in range(1, 21):
        (dest / f"2026-11-{d:02d}").mkdir()
    (dest / "notes").mkdir()
    (dest / "readme.txt").write_text("keep me")
    (dest / "2026-11").mkdir()
    (dest / ".2026-11-30.partial-123").mkdir()               # left by a run that died
    removed = backup.prune(dest, keep=14)
    left = {p.name for p in dest.iterdir()}
    days = sorted(n for n in left if backup.DAY.match(n))
    assert days == [f"2026-11-{d:02d}" for d in range(7, 21)]
    assert {"notes", "readme.txt", "2026-11"} <= left and ".2026-11-30.partial-123" not in left
    assert len(removed) == 7


def test_the_mirror_gets_the_same_day_and_keeps_14(lab, tmp_path, monkeypatch):
    dest, mir = tmp_path / "dest", tmp_path / "mirror"
    mir.mkdir()
    for d in range(1, 16):
        (mir / f"2026-11-{d:02d}").mkdir()
    monkeypatch.setattr(backup, "_warn", lambda *a: pytest.fail(f"no warning expected: {a}"))
    code = backup.main(["--root", str(lab), "--dest", str(dest), "--mirror", str(mir), "--day", "2026-12-04"])
    assert code == 0
    days = sorted(p.name for p in mir.iterdir())
    assert len(days) == 14 and days[-1] == "2026-12-04"
    for name in ("lab.db", "paper.db", "stockbot-state.db", "extras.tar.gz", "manifest.json"):
        assert backup._sha256(mir / "2026-12-04" / name) == backup._sha256(dest / "2026-12-04" / name)
    assert "OK" in (lab / "var/logs/backup.log").read_text()


def test_a_mirror_that_cannot_be_written_does_not_fail_the_copy(lab, tmp_path, monkeypatch):
    blocked = tmp_path / "blocked"
    blocked.write_text("a file where the mirror folder should be")
    sent = []
    monkeypatch.setattr(backup, "_warn", lambda title, body: sent.append(title))
    code = backup.main(["--root", str(lab), "--dest", str(tmp_path / "dest"), "--mirror", str(blocked / "backups"),
                        "--day", "2026-12-04"])
    assert code == 0 and (tmp_path / "dest/2026-12-04/lab.db").exists()
    assert sent == ["Backup mirror failed"]


def test_a_failed_backup_exits_1_and_warns_once(lab, tmp_path, monkeypatch):
    (lab / "var/lab.db").unlink()
    sent = []
    monkeypatch.setattr(backup, "_warn", lambda title, body: sent.append(title))
    code = backup.main(["--root", str(lab), "--dest", str(tmp_path / "dest"), "--no-mirror", "--day", "2026-12-04"])
    assert code == 1 and sent == ["Backup failed"]
    assert "FAILED" in (lab / "var/logs/backup.log").read_text()


def test_the_source_ledgers_are_never_written(lab, tmp_path):
    before = {p: backup._sha256(lab / p) for p in backup.LEDGERS.values()}
    backup.make_backup(lab, tmp_path / "dest", day="2026-12-04")
    assert {p: backup._sha256(lab / p) for p in backup.LEDGERS.values()} == before
