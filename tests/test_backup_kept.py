"""qlab.backup: the stack bot's records, the two bots' stored inputs, and restoring (bank B052; the owner's yes of
2026-12-25: "Back up its records and the options bot's saved quotes, and try one restore").

Files that are written once and never change (what a decision read, a day's prices, the options quotes a decision read)
are copied once each into <dest>/kept/, beside the day folders; every day's manifest names the ones it belongs with.
Everything here works in temporary folders on made-up files; no test reads the lab's own records.
"""
from __future__ import annotations

import errno
import gzip
import json
import os
import shutil
import sqlite3
import tarfile
import time
from pathlib import Path

import pytest

from qlab import backup

from .test_backup import _count, _db, lab  # noqa: F401 - the made-up lab of the backup's own tests

INPUT = "var/stackbot/inputs/2026-12-18.npz"
DAY_FILE = "var/stackbot/days/2026-12-18.csv.gz"
QUOTES = "var/optionsbot/inputs/2026-12-18.json.gz"


def _write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


@pytest.fixture
def bots(lab):                                                                                          # noqa: F811
    """The made-up lab with the stack bot's records and both bots' stored inputs."""
    _db(lab / "var/stackbot/state.db", 4)
    _write(lab / "var/stackbot/top200_live.csv", b"month,key\n2026-12,ABC\n")
    _write(lab / "var/stackbot/funds/USO.csv.gz", gzip.compress(b"date,adj_close\n2026-12-18,70\n", mtime=0))
    _write(lab / "var/stackbot/cache/daily/ABC.csv.gz", b"market data, never copied")
    _write(lab / INPUT, b"the window a decision read" * 50)
    _write(lab / DAY_FILE, b"a day's prices" * 20)
    _write(lab / QUOTES, b"the quotes a decision read" * 30)
    return lab


def _backup(root, dest, day):
    return backup.make_backup(root, dest, day=day)


def _files(folder: Path) -> dict:
    return {str(p.relative_to(folder)): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()}


def _night(root, tmp_path, day, monkeypatch, *more) -> tuple[int, list]:
    """One nightly run with its second place: (exit code, [(title, body)] of the warnings it sent)."""
    sent = []
    monkeypatch.setattr(backup, "_warn", lambda title, body: sent.append((title, body)))
    code = backup.main(["--root", str(root), "--dest", str(tmp_path / "dest"), "--mirror", str(tmp_path / "mirror"),
                        "--day", day, *more])
    return code, sent


# =====================================================================================================================
# 1. What is copied
# =====================================================================================================================
def test_the_stack_bots_ledger_is_copied_and_checked(bots, tmp_path):
    m = _backup(bots, tmp_path / "dest", "2026-12-18")
    day = tmp_path / "dest/2026-12-18"
    assert _count(day / "stackbot-state.db") == 4 and m["ok"] is True
    assert m["ledgers"]["stackbot-state.db"] == {"status": "ok", "integrity": "ok", "optional": True,
                                                 "source": str(bots / "var/stackbot/state.db")}
    assert "stackbot-state.db" not in backup.LEDGERS                          # it exists only once the bot has run
    assert {"var/stackbot/top200_live.csv", "var/stackbot/funds"} <= set(m["extras"])
    for path in ("var/stackbot/state.db", "var/stackbot/inputs", "var/stackbot/days", "var/optionsbot/inputs"):
        assert path in (backup.__doc__ or ""), path


def test_a_damaged_stack_ledger_fails_the_run_and_the_others_are_still_copied(bots, tmp_path):
    (bots / "var/stackbot/state.db").write_bytes(b"this is not a database" * 200)
    m = _backup(bots, tmp_path / "dest", "2026-12-18")
    assert m["ok"] is False and m["ledgers"]["stackbot-state.db"]["status"] in ("error", "corrupt")
    assert _count(tmp_path / "dest/2026-12-18/lab.db") == 5


def test_a_file_written_once_is_stored_once_and_named_by_every_day(bots, tmp_path):
    dest = tmp_path / "dest"
    first = _backup(bots, dest, "2026-12-18")
    assert first["kept"]["new"] == 3 and first["kept"]["errors"] == []
    stamps = {p: (dest / "kept" / p).stat().st_mtime_ns for p in (INPUT, DAY_FILE, QUOTES)}
    _write(bots / "var/stackbot/days/2026-12-21.csv.gz", b"the next day's prices")
    second = _backup(bots, dest, "2026-12-21")
    assert second["kept"]["new"] == 1 and len(second["kept"]["files"]) == 4
    assert {p: (dest / "kept" / p).stat().st_mtime_ns for p in stamps} == stamps        # not written again
    info = second["kept"]["files"][INPUT]
    assert info == {"stored": INPUT, "bytes": len((bots / INPUT).read_bytes()), "sha256": backup._sha256(bots / INPUT)}
    assert not any("inputs" in str(p) or "days" in str(p) for p in (dest / "2026-12-21").rglob("*"))
    assert not (dest / "kept/var/stackbot/cache").exists()                               # market data stay out


def test_a_file_that_changed_after_all_is_stored_beside_the_first(bots, tmp_path):
    """Nothing here is ever overwritten: the day before still restores what it held."""
    dest = tmp_path / "dest"
    old = (bots / DAY_FILE).read_bytes()
    _backup(bots, dest, "2026-12-18")
    _write(bots / DAY_FILE, b"written again with other prices")
    m = _backup(bots, dest, "2026-12-21")
    stored = m["kept"]["files"][DAY_FILE]["stored"]
    assert stored != DAY_FILE and stored == f"{DAY_FILE}.{backup._sha256(bots / DAY_FILE)[:12]}"
    assert (dest / "kept" / DAY_FILE).read_bytes() == old
    assert (dest / "kept" / stored).read_bytes() == b"written again with other prices"
    assert _backup(bots, dest, "2026-12-22")["kept"]["new"] == 0
    for day, want in (("2026-12-18", old), ("2026-12-22", b"written again with other prices")):
        r = backup.restore(dest / day, tmp_path / f"back-{day}")
        assert r["ok"] and (tmp_path / f"back-{day}" / DAY_FILE).read_bytes() == want


def test_the_keys_file_and_half_written_files_are_never_kept(bots, tmp_path):
    for name in (".env", ".env.local", ".2026-12-21.npz.tmp", "2026-12-21.npz.tmp", ".DS_Store"):
        _write(bots / "var/stackbot/inputs" / name, b"SECRET=do-not-copy")
    m = _backup(bots, tmp_path / "dest", "2026-12-18")
    assert set(m["kept"]["files"]) == {INPUT, DAY_FILE, QUOTES}
    assert not any(b"do-not-copy" in v for v in _files(tmp_path / "dest").values())


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads every file")
def test_a_file_that_cannot_be_read_fails_the_run_and_stops_no_other_copy(bots, tmp_path, monkeypatch):
    (bots / QUOTES).chmod(0)
    sent = []
    monkeypatch.setattr(backup, "_warn", lambda title, body: sent.append((title, body)))
    try:
        code = backup.main(["--root", str(bots), "--dest", str(tmp_path / "dest"), "--no-mirror", "--day", "2026-12-18"])
    finally:
        (bots / QUOTES).chmod(0o644)
    m = json.loads((tmp_path / "dest/2026-12-18/manifest.json").read_text())
    assert code == 1 and m["ok"] is False and [t for t, _ in sent] == ["Backup failed"]
    assert len(m["kept"]["errors"]) == 1 and QUOTES in m["kept"]["errors"][0] and QUOTES in sent[0][1]
    assert set(m["kept"]["files"]) == {INPUT, DAY_FILE} and _count(tmp_path / "dest/2026-12-18/stackbot-state.db") == 4


def test_with_nothing_to_keep_there_is_no_kept_folder(lab, tmp_path):                                   # noqa: F811
    m = _backup(lab, tmp_path / "dest", "2026-12-18")
    assert m["kept"] == {"files": {}, "new": 0, "changed": [], "errors": []} and m["ok"] is True
    assert [p.name for p in (tmp_path / "dest").iterdir()] == ["2026-12-18"]


def test_the_source_files_are_never_written(bots, tmp_path):
    before = _files(bots / "var")
    _backup(bots, tmp_path / "dest", "2026-12-18")
    assert _files(bots / "var") == before


def test_a_kept_copy_is_checked_and_never_left_half_written(bots, tmp_path, monkeypatch):
    """A copy that comes out different is no copy: nothing with the file's name is left, and the run says so."""
    real = shutil.copyfile

    def cut(src, dst, **kw):
        real(src, dst, **kw)
        if str(src).endswith(Path(DAY_FILE).name):
            assert Path(dst).name.startswith(".")                               # written under another name first
            Path(dst).write_bytes(Path(dst).read_bytes()[:10])
        return dst
    monkeypatch.setattr(shutil, "copyfile", cut)
    m = _backup(bots, tmp_path / "dest", "2026-12-18")
    assert m["ok"] is False and len(m["kept"]["errors"]) == 1 and DAY_FILE in m["kept"]["errors"][0]
    assert set(_files(tmp_path / "dest/kept")) == {INPUT, QUOTES} == set(m["kept"]["files"])


def test_a_kept_copy_damaged_on_this_disk_is_made_good(bots, tmp_path):
    dest = tmp_path / "dest"
    _backup(bots, dest, "2026-12-18")
    (dest / "kept" / QUOTES).write_bytes(b"damaged on this disk")
    m = _backup(bots, dest, "2026-12-21")
    beside = m["kept"]["files"][QUOTES]["stored"]
    assert m["ok"] and beside != QUOTES and m["kept"]["changed"] == [QUOTES]
    (dest / "kept" / beside).write_bytes(b"damaged too")
    m = _backup(bots, dest, "2026-12-22")
    assert m["kept"]["new"] == 1 and m["kept"]["changed"] == []                  # known already: not said again
    for day in ("2026-12-18", "2026-12-21", "2026-12-22"):
        r = backup.restore(dest / day, tmp_path / f"back-{day}")
        assert r["ok"] and (tmp_path / f"back-{day}" / QUOTES).read_bytes() == (bots / QUOTES).read_bytes()


def test_a_link_in_a_kept_folder_is_not_followed(bots, tmp_path):
    _write(tmp_path / "elsewhere.bin", b"not the lab's")
    os.symlink(tmp_path / "elsewhere.bin", bots / "var/stackbot/inputs/2026-12-21.npz")
    m = _backup(bots, tmp_path / "dest", "2026-12-18")
    assert set(m["kept"]["files"]) == {INPUT, DAY_FILE, QUOTES} and m["ok"]


def test_a_folder_inside_a_kept_folder_is_no_error(bots, tmp_path):
    _write(bots / "var/stackbot/inputs/old/2026-12-21.npz", b"put aside by hand")
    m = _backup(bots, tmp_path / "dest", "2026-12-18")
    assert set(m["kept"]["files"]) == {INPUT, DAY_FILE, QUOTES} and m["ok"]


def test_a_nearly_full_disk_still_gets_the_ledgers(bots, tmp_path, monkeypatch):
    """The files written once wait for room; the day itself does not. One warning, not one a file."""
    _night(bots, tmp_path, "2026-12-18", monkeypatch, "--no-mirror")
    for n in (21, 22, 23):
        _write(bots / f"var/stackbot/days/2026-12-{n}.csv.gz", b"more prices" * n)
    use = shutil.disk_usage(tmp_path)
    monkeypatch.setattr(shutil, "disk_usage", lambda p: use._replace(free=backup.ROOM + 10))
    code, sent = _night(bots, tmp_path, "2026-12-23", monkeypatch, "--no-mirror")
    m = json.loads((tmp_path / "dest/2026-12-23/manifest.json").read_text())
    assert code == 1 and len(sent) == 1 and len(m["kept"]["errors"]) == 1 and "nearly full" in sent[0][1]
    assert _count(tmp_path / "dest/2026-12-23/lab.db") == 5 and _count(tmp_path / "dest/2026-12-23/stackbot-state.db") == 4
    assert set(m["kept"]["files"]) == {INPUT, DAY_FILE, QUOTES}                  # what is stored already is still named
    monkeypatch.setattr(shutil, "disk_usage", lambda p: use._replace(free=backup.ROOM * 1000))
    assert _night(bots, tmp_path, "2026-12-24", monkeypatch, "--no-mirror") == (0, [])
    assert len(_files(tmp_path / "dest/kept")) == 6


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads every file")
def test_one_small_file_that_cannot_be_read_costs_only_itself(bots, tmp_path, monkeypatch):
    """USO's file cannot be read. Until this was repaired, no ledger was copied that night."""
    _write(bots / "var/stackbot/funds/UUP.csv.gz", b"the dollar fund")
    f = bots / "var/stackbot/funds/USO.csv.gz"
    f.chmod(0)
    try:
        code, sent = _night(bots, tmp_path, "2026-12-28", monkeypatch)
    finally:
        f.chmod(0o644)
    assert code == 1 and [t for t, _ in sent] == ["Backup failed"] and "funds/USO.csv.gz" in sent[0][1]
    for place in ("dest", "mirror"):
        day = tmp_path / place / "2026-12-28"
        assert _count(day / "lab.db") == 5 and _count(day / "stackbot-state.db") == 4
        with tarfile.open(day / "extras.tar.gz") as tf:
            names = tf.getnames()
        assert "var/stackbot/funds/UUP.csv.gz" in names and "reports/daily/2026-12-04.md" in names
        assert "var/stackbot/funds/USO.csv.gz" not in names


def test_a_small_file_the_bot_is_writing_is_no_error(bots, tmp_path, monkeypatch):
    """Both jobs start when the Mac wakes: the bot writes USO.csv.gz.tmp and renames it while the archive is made."""
    funds = bots / "var/stackbot/funds"
    (funds / "USO.csv.gz.tmp").write_bytes(b"half written")
    real = Path.read_bytes

    def read(self):
        if self == funds / "USO.csv.gz" and self.exists():
            self.unlink()                                                       # gone between the listing and the read
        return real(self)
    monkeypatch.setattr(Path, "read_bytes", read)
    code, sent = _night(bots, tmp_path, "2026-12-28", monkeypatch)
    assert (code, sent) == (0, []) and _count(tmp_path / "dest/2026-12-28/lab.db") == 5
    with tarfile.open(tmp_path / "dest/2026-12-28/extras.tar.gz") as tf:
        assert not [n for n in tf.getnames() if "USO" in n]


def test_an_archive_that_cannot_be_written_does_not_cost_the_ledgers(bots, tmp_path, monkeypatch):
    def full(*a, **k):
        raise OSError(errno.ENOSPC, "No space left on device")
    monkeypatch.setattr(backup, "pack_extras", full)
    code, sent = _night(bots, tmp_path, "2026-12-28", monkeypatch, "--no-mirror")
    assert code == 1 and "extras.tar.gz: OSError" in sent[0][1]
    assert _count(tmp_path / "dest/2026-12-28/lab.db") == 5 and not (tmp_path / "dest/2026-12-28/extras.tar.gz").exists()


def test_a_link_to_the_keys_file_is_not_followed(bots, tmp_path):
    _write(bots / ".env", b"SECRET=made-up")
    os.symlink(bots / ".env", bots / "reports/daily/settings.txt")
    _backup(bots, tmp_path / "dest", "2026-12-28")
    with tarfile.open(tmp_path / "dest/2026-12-28/extras.tar.gz") as tf:
        assert not [m.name for m in tf.getmembers() if "settings" in m.name
                    or m.isfile() and b"made-up" in tf.extractfile(m).read()]


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads every folder")
def test_a_folder_of_the_archive_that_cannot_be_listed_is_said(bots, tmp_path, monkeypatch):
    (bots / "reports/daily").chmod(0)
    try:
        code, sent = _night(bots, tmp_path, "2026-12-28", monkeypatch)
    finally:
        (bots / "reports/daily").chmod(0o755)
    assert code == 1 and "NOT COPIED: PermissionError" in sent[0][1]


def test_two_names_of_one_file_are_both_stored_whole(bots, tmp_path):
    """The archive must not hold the second one as a link to the first: a restore refuses links that lead nowhere."""
    _write(bots / "var/stackbot/funds/UUP.csv.gz", b"the dollar fund")
    os.link(bots / "var/stackbot/funds/UUP.csv.gz", bots / "var/stackbot/funds/UUP-2.csv.gz")
    _backup(bots, tmp_path / "dest", "2026-12-28")
    with tarfile.open(tmp_path / "dest/2026-12-28/extras.tar.gz") as tf:
        got = [m for m in tf.getmembers() if "UUP" in m.name]
        assert len(got) == 2 and all(m.isreg() and tf.extractfile(m).read() == b"the dollar fund" for m in got)


# =====================================================================================================================
# 1b. Records that change or vanish although they never should
# =====================================================================================================================
def test_the_good_copy_of_a_file_damaged_later_stays(bots, tmp_path, monkeypatch):
    """An options day's quotes are damaged in the lab after a good night. They cannot be fetched again. Every later day
    names the damaged file; the good copy used to go with the last day that named it, and no run said a word."""
    good = (bots / QUOTES).read_bytes()
    assert _night(bots, tmp_path, "2026-12-28", monkeypatch) == (0, [])
    (bots / QUOTES).write_bytes(good[: len(good) // 2])
    said = [x for n in range(20) for x in _night(bots, tmp_path, f"2027-01-{n + 1:02d}", monkeypatch)[1]]
    assert len(said) == 1 and QUOTES in said[0][1] and "differs from its first copy" in said[0][1]
    for place in ("dest", "mirror"):
        assert not (tmp_path / place / "2026-12-28").exists()                    # the day itself is long gone
        assert (tmp_path / place / "kept" / QUOTES).read_bytes() == good
    log = (bots / "var/logs/backup.log").read_text().splitlines()
    assert [("LOOK" in x) for x in log] == [False, True] + [False] * 19 and all(" OK " in x for x in log)


@pytest.mark.parametrize("what", ["var/stackbot/state.db", "var/optionsbot/inputs", "var/stackbot/funds"])
def test_a_record_that_vanished_from_the_lab_is_said_once(bots, tmp_path, monkeypatch, what):
    assert _night(bots, tmp_path, "2026-12-28", monkeypatch) == (0, [])
    p = bots / what
    shutil.rmtree(p) if p.is_dir() else p.unlink()
    code, sent = _night(bots, tmp_path, "2026-12-29", monkeypatch)
    assert code == 0 and len(sent) == 1
    assert f"in the copy of 2026-12-28 and no longer in the lab: {what}" in sent[0][1] and "14 nights" in sent[0][1]
    assert _night(bots, tmp_path, "2026-12-30", monkeypatch) == (0, [])


@pytest.mark.parametrize("rel", [QUOTES, "var/stackbot/days/2026-12-17.csv.gz"])
def test_a_single_record_that_vanished_is_said_once(bots, tmp_path, monkeypatch, rel):
    """Nothing in the lab removes one of these; the other files of its folder are still there."""
    _write(bots / rel, b"a record nobody removes")
    _write((bots / rel).with_name("2026-12-09" + rel[rel.index("."):]), b"another day")
    assert _night(bots, tmp_path, "2026-12-28", monkeypatch) == (0, [])
    (bots / rel).unlink()
    code, sent = _night(bots, tmp_path, "2026-12-29", monkeypatch)
    assert code == 0 and len(sent) == 1
    assert f"in the copy of 2026-12-28 and no longer in the lab: {rel}. " in sent[0][1] and "14 nights" in sent[0][1]
    assert _night(bots, tmp_path, "2026-12-30", monkeypatch) == (0, [])


def test_what_vanished_on_a_night_that_failed_is_still_said(bots, tmp_path, monkeypatch):
    """The comparison is with the newest whole copy: one that failed may not know what the lab had."""
    assert _night(bots, tmp_path, "2026-12-28", monkeypatch) == (0, [])

    def full(*a, **k):
        raise OSError("planted")
    with monkeypatch.context() as mp:
        mp.setattr(backup, "pack_extras", full)
        code, sent = _night(bots, tmp_path, "2026-12-29", mp)
    assert code == 1 and "planted" in sent[0][1] and "no longer in the lab" not in sent[0][1]         # all still there
    shutil.rmtree(bots / "var/stackbot/funds")
    code, sent = _night(bots, tmp_path, "2026-12-30", monkeypatch)
    assert code == 0 and "in the copy of 2026-12-28 and no longer in the lab: var/stackbot/funds." in sent[0][1]


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads every file")
def test_what_cannot_be_read_is_not_called_gone(bots, tmp_path, monkeypatch):
    assert _night(bots, tmp_path, "2026-12-28", monkeypatch) == (0, [])
    (bots / "var/optionsbot/inputs").chmod(0)
    try:
        code, sent = _night(bots, tmp_path, "2026-12-29", monkeypatch)
    finally:
        (bots / "var/optionsbot/inputs").chmod(0o755)
    assert code == 1 and "PermissionError" in sent[0][1] and "no longer in the lab" not in sent[0][1]


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads every file")
def test_a_folder_is_not_called_gone_while_a_file_that_cannot_be_read_is_in_it(bots, tmp_path, monkeypatch):
    other = "var/optionsbot/inputs/2026-12-17.json.gz"
    _write(bots / other, b"another day's quotes")
    assert _night(bots, tmp_path, "2026-12-28", monkeypatch) == (0, [])
    (bots / QUOTES).unlink()
    (bots / other).chmod(0)
    try:
        code, sent = _night(bots, tmp_path, "2026-12-29", monkeypatch)
    finally:
        (bots / other).chmod(0o644)
    assert code == 1 and sent[0][1].endswith(f"no longer in the lab: {QUOTES}")


def test_what_the_bot_removes_itself_is_no_loss(bots, tmp_path, monkeypatch):
    """The stack bot keeps the inputs of its last 20 decisions. A copy from before the change has none of these lists."""
    _write(bots / "var/stackbot/inputs/2026-12-24.npz", b"a later window")
    assert _night(bots, tmp_path, "2026-12-28", monkeypatch) == (0, [])
    (bots / INPUT).unlink()
    assert _night(bots, tmp_path, "2026-12-29", monkeypatch) == (0, [])
    path = tmp_path / "dest/2026-12-29/manifest.json"
    m = json.loads(path.read_text())
    for name in ("kept", "extras_errors"):
        del m[name]
    del m["ledgers"]["stackbot-state.db"]
    path.write_text(json.dumps(m))
    assert _night(bots, tmp_path, "2026-12-30", monkeypatch) == (0, [])


# =====================================================================================================================
# 2. What is removed
# =====================================================================================================================
def test_a_kept_file_goes_when_no_remaining_day_names_it(bots, tmp_path):
    """The bot deletes its oldest inputs itself; their copies stay for as long as a stored day names them."""
    dest = tmp_path / "dest"
    _backup(bots, dest, "2026-12-01")
    (bots / INPUT).unlink()
    for day in ("2026-12-02", "2026-12-03"):
        _backup(bots, dest, day)
    assert backup.prune(dest, keep=3) == [] and backup.prune_kept(dest) == [] and (dest / "kept" / INPUT).exists()
    assert backup.prune(dest, keep=2) == ["2026-12-01"]
    assert backup.prune_kept(dest) == [INPUT]
    assert not (dest / "kept" / INPUT).exists() and (dest / "kept" / DAY_FILE).exists()


def _held(tmp_path, content: bytes) -> set:
    return {place for place in ("dest", "mirror") for v in _files(tmp_path / place).values() if v == content}


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads every file")
def test_the_good_copy_of_a_file_that_cannot_be_read_any_more_stays(bots, tmp_path, monkeypatch):
    """No later day names the file, so its good copy used to go after 14 nights of "Backup failed"."""
    good = (bots / QUOTES).read_bytes()
    assert _night(bots, tmp_path, "2026-12-28", monkeypatch) == (0, [])
    (bots / QUOTES).chmod(0)
    try:
        assert {_night(bots, tmp_path, f"2027-01-{n + 1:02d}", monkeypatch)[0] for n in range(16)} == {1}
    finally:
        (bots / QUOTES).chmod(0o644)
    assert _held(tmp_path, good) == {"dest", "mirror"}


def test_the_good_copy_stays_while_the_disk_is_nearly_full(bots, tmp_path, monkeypatch):
    """The damaged file cannot be stored, so no day names it. Old days still go, or the disk would fill up faster."""
    good = (bots / QUOTES).read_bytes()
    assert _night(bots, tmp_path, "2026-12-28", monkeypatch) == (0, [])
    (bots / QUOTES).write_bytes(good[: len(good) // 2])
    use = shutil.disk_usage(tmp_path)
    monkeypatch.setattr(shutil, "disk_usage", lambda p: use._replace(free=backup.ROOM // 2))
    for n in range(16):
        assert _night(bots, tmp_path, f"2027-01-{n + 1:02d}", monkeypatch)[0] == 1
    assert _held(tmp_path, good) == {"dest", "mirror"}
    assert not (tmp_path / "dest/2026-12-28").exists() and not (tmp_path / "mirror/2026-12-28").exists()


@pytest.mark.parametrize("what", ["var/stackbot/state.db", "var/lab.db", "var/lab.db is gone", "reports/ops/notes.md"])
def test_a_night_that_cannot_copy_a_record_removes_no_older_copy_of_it(bots, tmp_path, monkeypatch, what):
    """A ledger damaged in the lab failed its copy every night, and after 14 of them no good copy was left anywhere."""
    if what.endswith(".md"):
        if os.geteuid() == 0:
            pytest.skip("root reads every file")
        _write(bots / what, b"the lab's notes")
    path = bots / what.split()[0]
    assert _night(bots, tmp_path, "2026-12-28", monkeypatch) == (0, [])
    good = path.read_bytes()
    if what.endswith("gone"):
        path.unlink()
    elif what.endswith(".md"):
        path.chmod(0)
    else:
        path.write_bytes(b"no database at all" * 400)
    for n in range(16):
        code, sent = _night(bots, tmp_path, f"2027-01-{n + 1:02d}", monkeypatch)
        assert code == 1 and sent[0][0] == "Backup failed"
        assert _count(tmp_path / f"dest/2027-01-{n + 1:02d}/paper.db") == 2               # the others are copied
    for place in ("dest", "mirror"):
        assert (tmp_path / place / "2026-12-28/manifest.json").exists()
    path.unlink(missing_ok=True)
    path.write_bytes(good)                                         # put right: 14 whole nights push the older ones out
    for n in range(17, 17 + backup.KEEP):
        assert _days(tmp_path)[0] == "2026-12-28"
        assert _night(bots, tmp_path, f"2027-01-{n}", monkeypatch)[0] == 0
    assert _days(tmp_path) == [f"2027-01-{n}" for n in range(17, 17 + backup.KEEP)]


def _days(tmp_path) -> list[str]:
    """The day folders, the same in both places."""
    here, there = (sorted(p.name for p in (tmp_path / x).iterdir() if backup.DAY.match(p.name)) for x in ("dest", "mirror"))
    assert here == there
    return here


@pytest.mark.parametrize("then", ["it is moved aside", "the bot starts a new one"])
def test_the_night_on_which_a_fault_ends_does_not_take_the_good_copy(bots, tmp_path, monkeypatch, then):
    """Fourteen failed nights stood beside it, the fifteenth was whole, and the newest fourteen were all without it. The
    same run said that the last copy goes after 14 nights."""
    path = bots / "var/stackbot/state.db"
    assert _night(bots, tmp_path, "2026-12-28", monkeypatch) == (0, [])
    path.write_bytes(b"no database at all" * 400)
    for n in range(1, 16):
        assert _night(bots, tmp_path, f"2027-01-{n:02d}", monkeypatch)[0] == 1
    path.unlink()
    if then != "it is moved aside":
        _db(path, 0)
    code, sent = _night(bots, tmp_path, "2027-01-16", monkeypatch)
    assert code == 0 and len(sent) == (then == "it is moved aside")
    assert not sent or "goes after 14 nights" in sent[0][1]
    for n in range(17, 30):
        assert _count(tmp_path / "mirror/2026-12-28/stackbot-state.db") == _count(
            tmp_path / "dest/2026-12-28/stackbot-state.db") == 4
        assert _night(bots, tmp_path, f"2027-01-{n}", monkeypatch)[0] == 0
    assert _days(tmp_path) == [f"2027-01-{n}" for n in range(16, 30)]                             # 14 whole nights later


def test_a_second_run_on_a_day_never_replaces_a_whole_copy_with_a_failed_one(bots, tmp_path, monkeypatch):
    """The Mac was asleep, so the missed run was made in the morning. In the evening a ledger could not be read."""
    place = tmp_path / "dest/2026-12-28"
    good = (bots / "var/lab.db").read_bytes()
    (bots / "var/lab.db").write_bytes(b"no database at all" * 400)
    assert _night(bots, tmp_path, "2026-12-28", monkeypatch)[0] == 1 and not (place / "lab.db").exists()
    (bots / "var/lab.db").write_bytes(good)
    assert _night(bots, tmp_path, "2026-12-28", monkeypatch) == (0, [])                           # a better one replaces it
    (bots / "var/lab.db").write_bytes(b"no database at all" * 400)
    (bots / DAY_FILE).with_name("2026-12-28.csv.gz").write_bytes(b"new")
    code, sent = _night(bots, tmp_path, "2026-12-28", monkeypatch)
    assert code == 1 and [t for t, _ in sent] == ["Backup failed"]
    assert (tmp_path / "dest/kept/var/stackbot/days/2026-12-28.csv.gz").read_bytes() == b"new"    # what it could copy stays
    assert "the whole copy made earlier that day stays" in sent[0][1] and "file is not a database" in sent[0][1]
    for where in ("dest", "mirror"):
        assert _count(tmp_path / where / "2026-12-28/lab.db") == 5
    (bots / "var/lab.db").write_bytes(good)
    assert _night(bots, tmp_path, "2026-12-28", monkeypatch) == (0, [])                           # and a newer whole one too
    assert len(json.loads((place / "manifest.json").read_text())["kept"]["files"]) == 4


def test_a_disk_without_room_for_one_more_ledger_finds_room_again(bots, tmp_path, monkeypatch):
    """The ledger copied last does not fit beside fourteen days. The failed night makes room, so the next one is whole."""
    dest = tmp_path / "dest"
    assert _night(bots, tmp_path, "2026-12-01", monkeypatch, "--no-mirror") == (0, [])

    def size(p):
        return sum(x.stat().st_size for x in p.rglob("*") if x.is_file())
    day, last = size(dest / "2026-12-01"), (dest / "2026-12-01/stackbot-state.db").stat().st_size
    disk, real = size(dest) + 14 * day - last // 2, backup.copy_ledger

    def copy(src, dst):
        if Path(src).exists() and size(dest) + Path(src).stat().st_size > disk:
            raise sqlite3.OperationalError("database or disk is full")
        return real(src, dst)
    use = shutil.disk_usage(tmp_path)
    monkeypatch.setattr(backup, "copy_ledger", copy)
    monkeypatch.setattr(backup, "ROOM", day)
    monkeypatch.setattr(backup.shutil, "disk_usage", lambda p: use._replace(free=max(0, disk - size(dest))))
    codes = [_night(bots, tmp_path, f"2026-12-{n:02d}", monkeypatch, "--no-mirror")[0] for n in range(2, 32)]
    assert 1 in codes and not any(a and b for a, b in zip(codes, codes[1:]))                      # never two nights in a row


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads every file")
def test_a_written_once_file_that_fails_for_weeks_keeps_its_place_in_every_day(bots, tmp_path, monkeypatch):
    """No day named its good copy any more: a restored day lacked it, what vanished meanwhile was not said, and the copy
    went in silence on the night the file was moved aside."""
    good, stack = (bots / QUOTES).read_bytes(), bots / "var/stackbot/state.db"
    _write((bots / QUOTES).with_name("2026-12-09.json.gz"), b"another day's quotes")
    assert _night(bots, tmp_path, "2026-12-28", monkeypatch) == (0, [])
    (bots / QUOTES).chmod(0)
    try:
        for n in range(1, 16):
            code, sent = _night(bots, tmp_path, f"2027-01-{n:02d}", monkeypatch)
            assert code == 1 and QUOTES in sent[0][1]
        r = backup.restore(tmp_path / "mirror/2027-01-15", tmp_path / "back")
        assert r["ok"] and (tmp_path / "back" / QUOTES).read_bytes() == good
        aside = stack.rename(stack.with_name("state.db.damaged"))
        code, sent = _night(bots, tmp_path, "2027-01-16", monkeypatch)
        assert code == 1 and "in the copy of 2027-01-15 and no longer in the lab: var/stackbot/state.db" in sent[0][1]
        aside.rename(stack)
        (bots / QUOTES).rename(bots / "aside.gz")
    finally:
        for p in (bots / QUOTES, bots / "aside.gz"):
            if p.exists():
                p.chmod(0o644)
    code, sent = _night(bots, tmp_path, "2027-01-17", monkeypatch)
    assert code == 0 and len(sent) == 1 and f"no longer in the lab: {QUOTES}. The last copy" in sent[0][1]
    assert _held(tmp_path, good) == {"dest", "mirror"}


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads every file")
def test_a_day_names_no_copy_that_is_not_there(bots, tmp_path, monkeypatch):
    assert _night(bots, tmp_path, "2026-12-28", monkeypatch) == (0, [])
    (tmp_path / "dest/kept" / QUOTES).unlink()
    (bots / QUOTES).chmod(0)
    try:
        assert _night(bots, tmp_path, "2026-12-29", monkeypatch)[0] == 1
    finally:
        (bots / QUOTES).chmod(0o644)
    m = json.loads((tmp_path / "dest/2026-12-29/manifest.json").read_text())
    assert sorted(m["kept"]["files"]) == sorted([INPUT, DAY_FILE]) and QUOTES in m["kept"]["errors"][0]


@pytest.mark.skipif(os.geteuid() == 0, reason="root lists every folder")
def test_a_folder_that_cannot_be_listed_keeps_its_files_named(bots, tmp_path, monkeypatch):
    assert _night(bots, tmp_path, "2026-12-28", monkeypatch) == (0, [])
    folder = (bots / DAY_FILE).parent
    folder.chmod(0)
    try:
        assert _night(bots, tmp_path, "2026-12-29", monkeypatch)[0] == 1
    finally:
        folder.chmod(0o755)
    r = backup.restore(tmp_path / "dest/2026-12-29", tmp_path / "back")
    assert r["ok"] and (tmp_path / "back" / DAY_FILE).read_bytes() == (bots / DAY_FILE).read_bytes()


@pytest.mark.skipif(os.geteuid() == 0, reason="root looks into every folder")
@pytest.mark.parametrize("folder", ["lab/var/optionsbot/inputs", "lab/reports/ops", "dest/kept/var/optionsbot/inputs"])
def test_a_folder_nobody_can_look_into_costs_itself_alone(bots, tmp_path, monkeypatch, capsys, folder):
    """`chmod -R 644` takes the x of a folder too: its names can be listed, but nothing in it can be looked at. That cost
    the whole night's copy, the ledgers included."""
    _write(bots / "reports/ops/notes.md", b"notes")
    assert _night(bots, tmp_path, "2026-12-28", monkeypatch) == (0, [])
    (tmp_path / folder).chmod(0o444)
    try:
        code, sent = _night(bots, tmp_path, "2026-12-29", monkeypatch)
    finally:
        (tmp_path / folder).chmod(0o755)
    m = json.loads((tmp_path / "dest/2026-12-29/manifest.json").read_text())
    assert code == 1 and "Permission denied" in sent[0][1] and "reports/daily" in m["extras"]
    assert _count(tmp_path / "dest/2026-12-29/lab.db") == 5 and DAY_FILE in m["kept"]["files"]
    for day, incomplete in (("2026-12-28", False), ("2026-12-29", True)):       # a restored day says what it never had
        capsys.readouterr()
        backup.main(["--restore", day, "--into", str(tmp_path / f"back-{day}"), "--dest", str(tmp_path / "dest")])
        assert ("could not be copied that night" in capsys.readouterr().out) is incomplete


@pytest.mark.skipif(os.geteuid() == 0, reason="root lists every folder")
def test_a_folder_of_copies_that_cannot_be_listed_still_gets_the_ledgers(bots, tmp_path, monkeypatch):
    assert _night(bots, tmp_path, "2026-12-28", monkeypatch) == (0, [])
    (tmp_path / "dest").chmod(0o300)
    try:
        _night(bots, tmp_path, "2026-12-29", monkeypatch)
    finally:
        (tmp_path / "dest").chmod(0o755)
    assert _count(tmp_path / "dest/2026-12-29/lab.db") == _count(tmp_path / "mirror/2026-12-29/lab.db") == 5
    assert _night(bots, tmp_path, "2026-12-30", monkeypatch) == (0, [])


@pytest.mark.parametrize("odd", ["[]", '{"kept": []}', '{"kept": {"files": ["a"]}}', '{"kept": {"files": {"a": "b"}}}',
                                 '{"kept": {"files": {"a": {}}}}'])
def test_an_odd_manifest_of_an_older_day_costs_the_night_nothing(bots, tmp_path, monkeypatch, odd):
    assert _night(bots, tmp_path, "2026-12-28", monkeypatch) == (0, [])
    (tmp_path / "dest/2026-12-28/manifest.json").write_text(odd)
    assert _night(bots, tmp_path, "2026-12-29", monkeypatch)[0] == 0
    m = json.loads((tmp_path / "dest/2026-12-29/manifest.json").read_text())
    assert m["ok"] and _count(tmp_path / "dest/2026-12-29/lab.db") == 5 and QUOTES in m["kept"]["files"]


def test_whatever_goes_wrong_with_the_kept_files_the_ledgers_are_copied(bots, tmp_path, monkeypatch):
    assert _night(bots, tmp_path, "2026-12-28", monkeypatch) == (0, [])
    before = sorted(p.relative_to(tmp_path) for p in tmp_path.glob("*/kept/**/*") if p.is_file())
    monkeypatch.setattr(backup, "keep_files", lambda root, dest: 1 / 0)
    code, sent = _night(bots, tmp_path, "2026-12-29", monkeypatch)
    m = json.loads((tmp_path / "dest/2026-12-29/manifest.json").read_text())
    assert code == 1 and "ZeroDivisionError" in sent[0][1] and "reports/daily" in m["extras"]
    assert _count(tmp_path / "dest/2026-12-29/lab.db") == _count(tmp_path / "mirror/2026-12-29/lab.db") == 5
    assert sorted(p.relative_to(tmp_path) for p in tmp_path.glob("*/kept/**/*") if p.is_file()) == before


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads every file")
@pytest.mark.parametrize("then", ["the file is gone", "it cannot be read, and is moved aside two weeks later"])
def test_a_night_on_which_all_of_them_failed_hides_no_later_loss(bots, tmp_path, monkeypatch, then):
    """The next night compares with that day, so it names the last good copies too."""
    path, good, real, day = bots / QUOTES, (bots / QUOTES).read_bytes(), backup.keep_files, 2
    _write(path.with_name("2026-12-09.json.gz"), b"another day's quotes")
    assert _night(bots, tmp_path, "2026-12-28", monkeypatch) == (0, [])
    monkeypatch.setattr(backup, "keep_files", lambda root, dest: 1 / 0)
    assert _night(bots, tmp_path, "2027-01-01", monkeypatch)[0] == 1
    monkeypatch.setattr(backup, "keep_files", real)
    if then != "the file is gone":
        path.chmod(0)
        for day in range(2, 17):
            assert _night(bots, tmp_path, f"2027-01-{day:02d}", monkeypatch)[0] == 1
        path.chmod(0o644)
    path.rename(bots / "aside.gz")
    code, sent = _night(bots, tmp_path, f"2027-01-{day + 1:02d}", monkeypatch)
    assert code == 0 and QUOTES in sent[0][1] and "no longer in the lab" in sent[0][1]
    assert _held(tmp_path, good) == {"dest", "mirror"}


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads every file")
@pytest.mark.parametrize("state", ["the copies on this disk are lost", "it was away for one night"])
def test_the_only_good_copy_stays_while_its_file_cannot_be_read(bots, tmp_path, monkeypatch, state):
    """No later day names the file in these two states, so its copy went after 14 nights of "Backup failed"."""
    good, aside = (bots / QUOTES).read_bytes(), bots / "aside.gz"
    _write((bots / QUOTES).with_name("2026-12-09.json.gz"), b"another day's quotes")
    assert _night(bots, tmp_path, "2026-12-28", monkeypatch) == (0, [])
    if state == "it was away for one night":
        (bots / QUOTES).rename(aside)
        assert _night(bots, tmp_path, "2026-12-29", monkeypatch)[0] == 0
        aside.rename(bots / QUOTES)
    else:
        shutil.rmtree(tmp_path / "dest")
    (bots / QUOTES).chmod(0)
    try:
        assert {_night(bots, tmp_path, f"2027-01-{n:02d}", monkeypatch)[0] for n in range(1, 17)} == {1}
    finally:
        (bots / QUOTES).chmod(0o644)
    assert _held(tmp_path, good) == ({"mirror"} if "lost" in state else {"dest", "mirror"})


def test_on_a_nearly_full_disk_the_newest_whole_day_stays(bots, tmp_path, monkeypatch):
    for day in ("2026-12-27", "2026-12-28"):
        assert _night(bots, tmp_path, day, monkeypatch) == (0, [])
    (bots / "var/stackbot/state.db").write_bytes(b"no database at all" * 400)
    use = shutil.disk_usage(tmp_path)
    monkeypatch.setattr(backup.shutil, "disk_usage", lambda p: use._replace(free=backup.ROOM - 1))
    for n in range(1, 16):
        assert _night(bots, tmp_path, f"2027-01-{n:02d}", monkeypatch)[0] == 1
    assert _days(tmp_path) == ["2026-12-28", *(f"2027-01-{n:02d}" for n in range(2, 16))]


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads every file")
def test_a_failing_file_is_named_as_in_the_newest_day(bots, tmp_path, monkeypatch):
    new = (bots / QUOTES).with_name("2026-12-29.json.gz")
    assert _night(bots, tmp_path, "2026-12-28", monkeypatch) == (0, [])
    _write(new, b"the next day's quotes")
    assert _night(bots, tmp_path, "2026-12-29", monkeypatch) == (0, [])
    new.chmod(0)
    try:
        assert _night(bots, tmp_path, "2026-12-30", monkeypatch)[0] == 1
    finally:
        new.chmod(0o644)
    m = json.loads((tmp_path / "dest/2026-12-30/manifest.json").read_text())
    assert new.relative_to(bots).as_posix() in m["kept"]["files"]


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads every file")
def test_a_failing_file_that_had_changed_is_named_with_its_newest_copy(bots, tmp_path, monkeypatch):
    path = bots / QUOTES
    assert _night(bots, tmp_path, "2026-12-28", monkeypatch) == (0, [])
    _write(path, b"the same day's quotes, written again")
    _night(bots, tmp_path, "2026-12-29", monkeypatch)
    path.chmod(0)
    try:
        assert _night(bots, tmp_path, "2026-12-30", monkeypatch)[0] == 1
    finally:
        path.chmod(0o644)
    named = [json.loads((tmp_path / f"dest/{d}/manifest.json").read_text())["kept"]["files"][QUOTES]
             for d in ("2026-12-28", "2026-12-29", "2026-12-30")]
    assert named[2] == named[1] != named[0]


def test_the_mirrors_whole_days_are_known_when_icloud_has_taken_their_manifests(bots, tmp_path, monkeypatch):
    path = bots / "var/stackbot/state.db"
    assert _night(bots, tmp_path, "2026-12-28", monkeypatch) == (0, [])
    monkeypatch.setattr(backup, "_evicted", lambda p: (tmp_path / "mirror") in p.parents)
    path.write_bytes(b"no database at all" * 400)
    for n in range(1, 17):
        assert _night(bots, tmp_path, f"2027-01-{n:02d}", monkeypatch)[0] == 1
    assert _days(tmp_path)[0] == "2026-12-28" and _count(tmp_path / "mirror/2026-12-28/stackbot-state.db") == 4


def test_a_days_manifest_that_cannot_be_read_removes_nothing(bots, tmp_path):
    dest = tmp_path / "dest"
    _backup(bots, dest, "2026-12-01")
    (bots / INPUT).unlink()
    _backup(bots, dest, "2026-12-02")
    _backup(bots, dest, "2026-12-03")
    backup.prune(dest, keep=2)
    good = (dest / "2026-12-02/manifest.json").read_text()
    (dest / "2026-12-02/manifest.json").write_text(good[:200])
    assert backup.prune_kept(dest) == [] and (dest / "kept" / INPUT).exists()
    (dest / "2026-12-02/manifest.json").unlink()
    assert backup.prune_kept(dest) == [] and (dest / "kept" / INPUT).exists()
    (dest / "2026-12-02/manifest.json").write_text(good)
    assert backup.prune_kept(dest) == [INPUT]


def test_a_manifest_icloud_has_taken_off_the_mac_is_not_read_and_removes_nothing(bots, tmp_path, monkeypatch):
    """Reading such a file would download it, and may wait for ever without a network."""
    dest = tmp_path / "dest"
    _backup(bots, dest, "2026-12-01")
    (bots / INPUT).unlink()
    _backup(bots, dest, "2026-12-02")
    backup.prune(dest, keep=1)
    monkeypatch.setattr(backup, "_evicted", lambda p: True)
    assert backup.prune_kept(dest) == [] and (dest / "kept" / INPUT).exists()


def test_a_manifest_from_before_names_no_kept_file(bots, tmp_path):
    """The day folders written before 2026-12-25 have no such list: that is an answer, not a damaged file."""
    dest = tmp_path / "dest"
    _backup(bots, dest, "2026-12-01")
    for day in ("2026-12-01",):
        m = json.loads((dest / day / "manifest.json").read_text())
        del m["kept"]
        (dest / day / "manifest.json").write_text(json.dumps(m))
    assert sorted(backup.prune_kept(dest)) == sorted([INPUT, DAY_FILE, QUOTES])
    r = backup.restore(dest / "2026-12-01", tmp_path / "back")
    assert r["ok"] and _count(tmp_path / "back/var/stackbot/state.db") == 4


def test_a_kept_folder_that_cannot_be_listed_does_not_undo_a_whole_copy(bots, tmp_path, monkeypatch):
    assert _night(bots, tmp_path, "2026-12-28", monkeypatch)[0] == 0
    real = Path.iterdir

    def iterdir(self):
        if self == tmp_path / "dest/kept/var/stackbot/days":
            raise PermissionError(errno.EPERM, "Operation not permitted", str(self))
        return real(self)
    monkeypatch.setattr(Path, "iterdir", iterdir)
    assert _night(bots, tmp_path, "2026-12-29", monkeypatch) == (0, [])
    assert (tmp_path / "dest/2026-12-29/manifest.json").exists() and (tmp_path / "mirror/2026-12-29/lab.db").exists()


def test_an_old_copy_that_cannot_be_removed_does_not_undo_a_whole_copy(bots, tmp_path, monkeypatch):
    def stuck(dest, keep, *more):
        if Path(dest) == tmp_path / "dest":
            raise PermissionError(errno.EPERM, "Operation not permitted")
        return []
    monkeypatch.setattr(backup, "prune", stuck)
    code, sent = _night(bots, tmp_path, "2026-12-28", monkeypatch)
    assert code == 0 and [t for t, _ in sent] == ["Backup made, but look at this"] and "not removed" in sent[0][1]
    assert (tmp_path / "mirror/2026-12-28/lab.db").exists()


def test_only_the_kept_folders_own_files_are_ever_removed(bots, tmp_path):
    dest = tmp_path / "dest"
    _backup(bots, dest, "2026-12-01")
    _write(dest / "kept/notes.txt", b"mine")
    _write(dest / "kept/var/other/file.bin", b"mine")
    fresh, stale = (dest / "kept/var/stackbot/inputs" / f".x{n}.npz.partial-{n}" for n in (1, 2))
    _write(fresh, b"half")
    _write(stale, b"half")
    os.utime(stale, (time.time() - 3 * 86400,) * 2)                           # left by a run that died three days ago
    backup.prune_kept(dest)
    left = set(_files(dest / "kept"))
    assert {"notes.txt", "var/other/file.bin", INPUT, DAY_FILE, QUOTES} <= left
    assert fresh.exists() and not stale.exists()


# =====================================================================================================================
# 3. The second place
# =====================================================================================================================
def _main(root, tmp_path, day, *more):
    return backup.main(["--root", str(root), "--dest", str(tmp_path / "dest"), "--mirror", str(tmp_path / "mirror"),
                        "--day", day, *more])


def test_the_mirror_gets_the_kept_files_and_copies_each_once(bots, tmp_path, monkeypatch):
    monkeypatch.setattr(backup, "_warn", lambda *a: pytest.fail(f"no warning expected: {a}"))
    assert _main(bots, tmp_path, "2026-12-18") == 0
    mir = tmp_path / "mirror"
    assert _files(mir / "kept") == _files(tmp_path / "dest/kept") and len(_files(mir / "kept")) == 3
    stamps = {p: (mir / "kept" / p).stat().st_mtime_ns for p in (INPUT, DAY_FILE, QUOTES)}
    _write(bots / "var/stackbot/days/2026-12-21.csv.gz", b"the next day's prices")
    assert _main(bots, tmp_path, "2026-12-21") == 0
    assert _files(mir / "kept") == _files(tmp_path / "dest/kept")
    assert all((mir / "kept" / p).stat().st_mtime_ns == stamps[p] for p in stamps)
    log = (bots / "var/logs/backup.log").read_text().splitlines()
    assert "kept files 3 (3 new)" in log[0] and "kept files 4 (1 new)" in log[1]


def test_a_copy_of_another_size_in_the_mirror_is_left_and_the_good_one_goes_beside_it(bots, tmp_path, monkeypatch):
    """It may be the first copy of a file that changed, and nothing here is ever written over: every day in the mirror
    still restores what it held."""
    old, mir = (bots / DAY_FILE).read_bytes(), tmp_path / "mirror"
    assert _night(bots, tmp_path, "2026-12-28", monkeypatch)[0] == 0
    shutil.rmtree(tmp_path / "dest/kept")                                      # the copies on this disk are lost
    _write(bots / DAY_FILE, b"written again with other prices")
    (mir / "kept" / QUOTES).write_bytes(b"cut")
    for day in ("2026-12-29", "2026-12-30"):
        assert _night(bots, tmp_path, day, monkeypatch)[0] == 0
    assert (mir / "kept" / DAY_FILE).read_bytes() == old
    assert len(_files(mir / "kept")) == 5                                      # two files, each with one beside it
    for day, want in (("2026-12-28", old), ("2026-12-30", b"written again with other prices")):
        r = backup.restore(mir / day, tmp_path / f"back-{day}")
        assert r["ok"] and (tmp_path / f"back-{day}" / DAY_FILE).read_bytes() == want, r["not_restored"]
        assert (tmp_path / f"back-{day}" / QUOTES).read_bytes() == (bots / QUOTES).read_bytes()


def test_the_mirror_prunes_by_the_copies_on_this_disk(bots, tmp_path, monkeypatch):
    monkeypatch.setattr(backup, "_warn", lambda *a: pytest.fail(f"no warning expected: {a}"))
    _write(bots / "var/stackbot/inputs/2026-12-24.npz", b"a later window")
    assert _main(bots, tmp_path, "2026-12-01", "--keep", "2") == 0
    (bots / INPUT).unlink()
    assert _main(bots, tmp_path, "2026-12-02", "--keep", "2") == 0
    assert (tmp_path / "mirror/kept" / INPUT).exists()
    monkeypatch.setattr(backup, "_evicted", lambda p: (tmp_path / "mirror") in p.parents)     # its own are off the Mac
    assert _main(bots, tmp_path, "2026-12-03", "--keep", "2") == 0
    for place in ("dest", "mirror"):
        assert not (tmp_path / place / "kept" / INPUT).exists() and (tmp_path / place / "kept" / DAY_FILE).exists()


def test_a_kept_file_that_cannot_reach_the_mirror_is_a_warning(bots, tmp_path, monkeypatch):
    sent = []
    monkeypatch.setattr(backup, "_warn", lambda title, body: sent.append(title))
    (tmp_path / "mirror").mkdir()
    (tmp_path / "mirror/kept").write_text("a file where the folder should be")
    assert _main(bots, tmp_path, "2026-12-18") == 0
    assert sent == ["Backup mirror failed"] and (tmp_path / "dest/kept" / INPUT).exists()
    assert _count(tmp_path / "mirror/2026-12-18/stackbot-state.db") == 4       # the day itself is there


# =====================================================================================================================
# 4. Restoring
# =====================================================================================================================
@pytest.mark.parametrize("place", ["dest", "mirror"])
def test_a_restored_copy_holds_the_same_records(bots, tmp_path, place):
    assert _main(bots, tmp_path, "2026-12-18") == 0
    into = tmp_path / "back"
    code = backup.main(["--restore", "2026-12-18", "--into", str(into), "--dest", str(tmp_path / place)])
    assert code == 0
    for rel, n in (("var/lab.db", 5), ("var/paper.db", 2), ("var/stockbot/state.db", 7), ("var/stackbot/state.db", 4)):
        assert _count(into / rel) == n
    for rel in (INPUT, DAY_FILE, QUOTES, "var/stackbot/top200_live.csv", "var/stackbot/funds/USO.csv.gz",
                "reports/daily/2026-12-04.md"):
        assert (into / rel).read_bytes() == (bots / rel).read_bytes(), rel
    assert not (into / ".env").exists() and not (into / "var/stackbot/cache").exists()
    assert not (bots / "back").exists()


@pytest.mark.parametrize("damage", ["ledger", "extras", "kept", "kept_missing"])
def test_a_damaged_copy_is_named_and_the_rest_is_restored(bots, tmp_path, damage, capsys):
    dest = tmp_path / "dest"
    _backup(bots, dest, "2026-12-18")
    path, name = {"ledger": (dest / "2026-12-18/stackbot-state.db", "stackbot-state.db"),
                  "extras": (dest / "2026-12-18/extras.tar.gz", "extras.tar.gz"),
                  "kept": (dest / "kept" / INPUT, INPUT), "kept_missing": (dest / "kept" / INPUT, INPUT)}[damage]
    if damage == "kept_missing":
        path.unlink()
    else:
        raw = bytearray(path.read_bytes())
        raw[len(raw) // 2] ^= 0xFF
        path.write_bytes(bytes(raw))
    into = tmp_path / "back"
    code = backup.main(["--restore", "2026-12-18", "--into", str(into), "--dest", str(dest)])
    out = capsys.readouterr().out
    assert code == 1 and name in out and "NOT RESTORED" in out
    assert _count(into / "var/lab.db") == 5 and not (into / "var/stackbot/state.db").exists() == (damage == "ledger")
    if damage.startswith("kept"):
        assert not (into / INPUT).exists() and (into / DAY_FILE).exists()


def test_restoring_into_the_lab_or_over_other_files_is_refused(bots, tmp_path, monkeypatch, capsys):
    dest = tmp_path / "dest"
    _backup(bots, dest, "2026-12-18")
    before = _files(bots)
    _write(tmp_path / "full/x.txt", b"mine")
    monkeypatch.setattr(backup.config, "ROOT", tmp_path / "this-lab")
    for into in (bots, bots / "var", bots / "new", bots.parent, tmp_path / "this-lab/var2", tmp_path / "full",
                 dest / "back"):
        assert backup.main(["--restore", "2026-12-18", "--into", str(into), "--dest", str(dest)]) == 1, into
        assert "refused" in capsys.readouterr().out
    assert _files(bots) == before and _files(tmp_path / "full") == {"x.txt": b"mine"}
    assert backup.main(["--restore", "2026-12-19", "--into", str(tmp_path / "b"), "--dest", str(dest)]) == 1
    assert "no copy" in capsys.readouterr().out
    assert backup.main(["--restore", "2026-12-18", "--dest", str(dest)]) == 1          # it must be told where to
    assert "--into" in capsys.readouterr().out


def test_the_lab_is_refused_in_any_letter_case(bots, tmp_path):
    _backup(bots, tmp_path / "dest", "2026-12-18")
    other = bots.with_name(bots.name.upper())
    if not other.exists():
        pytest.skip("this disk tells letter case apart")
    with pytest.raises(backup.Refused):
        backup.restore(tmp_path / "dest/2026-12-18", other / "var" / "back")
    with pytest.raises(backup.Refused):
        backup.restore(tmp_path / "dest/2026-12-18", (tmp_path / "DEST") / "back")
    assert not (bots / "var/back").exists() and not (tmp_path / "dest/back").exists()


def test_a_manifest_can_not_send_a_file_outside_the_folder(bots, tmp_path):
    dest = tmp_path / "dest"
    _backup(bots, dest, "2026-12-18")
    path = dest / "2026-12-18/manifest.json"
    m = json.loads(path.read_text())
    m["kept"]["files"]["../../outside.bin"] = m["kept"]["files"][INPUT]
    m["kept"]["files"]["var/stackbot/inputs/../../../../outside2.bin"] = m["kept"]["files"][INPUT]
    path.write_text(json.dumps(m))
    r = backup.restore(dest / "2026-12-18", tmp_path / "a/b/back")
    assert r["ok"] is False and len(r["not_restored"]) == 2
    assert not list(tmp_path.rglob("outside*"))


def test_a_restored_stack_bot_has_the_same_totals_and_goes_on_the_same_way(lab, tmp_path):                # noqa: F811
    """"A restored copy gives the same totals" (the review's test of this change), on a bot that ran made-up days; and
    the next day run on the restored copy is the next day run on the original, to the cent and the share."""
    from qlab.stackbot import bot as B, messages as M
    from .test_stackbot_build import at, cfg, days, line_at, make_bot
    b = make_bot(lab / "var/stackbot")
    for d in days("2026-12-15", "2026-12-18"):
        b.run(at(d))
    assert _main(lab, tmp_path, "2026-12-18") == 0
    into = tmp_path / "back"
    assert backup.restore(tmp_path / "mirror/2026-12-18", into)["ok"]
    now = at("2026-12-18", "16:30")
    live, back = (M.status_text(B.status(now, root=r / "var/stackbot", cfg=cfg())) for r in (lab, into))
    assert live == back and "last booked: 2026-12-18" in live
    assert line_at(lab / "var/stackbot", now) == line_at(into / "var/stackbot", now)
    again = make_bot(into / "var/stackbot")
    for one in (b, again):
        assert one.run(at("2026-12-21"))["booked"] == ["2026-12-21"]
    for book in ("stack", "control"):
        assert b.led.marks(book) == again.led.marks(book)
        assert b.led.held(book, "2026-12-21") == again.led.held(book, "2026-12-21")
    b.close()
    again.close()


def test_a_restored_ledger_is_checked_as_a_database(bots, tmp_path):
    """The sha256 only says that the copy is the one that was made; the check says that it is a ledger."""
    day = tmp_path / "dest/2026-12-18"
    _backup(bots, tmp_path / "dest", "2026-12-18")
    assert backup.restore(day, tmp_path / "back")["ok"]
    (day / "stackbot-state.db").write_bytes(b"the bytes the manifest names, and no database" * 50)
    m = json.loads((day / "manifest.json").read_text())
    m["files"]["stackbot-state.db"]["sha256"] = backup._sha256(day / "stackbot-state.db")
    (day / "manifest.json").write_text(json.dumps(m))
    r = backup.restore(day, tmp_path / "back2")
    assert r["ok"] is False and len(r["not_restored"]) == 1
    assert r["not_restored"][0].startswith("stackbot-state.db: integrity check: ")
    assert not (tmp_path / "back2/var/stackbot/state.db").exists() and _count(tmp_path / "back2/var/lab.db") == 5


def test_the_written_restore_step_gives_the_copy_back(tmp_path):
    """docs/BACKUPS.md, "Restoring a file", step 3, after the Mac died in the middle of a write: the dead write's journal
    still lies beside the damaged ledger, and SQLite would play it into the good copy that takes its place."""
    step = (Path(backup.__file__).parents[1] / "docs/BACKUPS.md").read_text().split("## Restoring a file")[1]
    for name in ("var/lab.db-journal", "var/lab.db-wal", "var/lab.db-shm"):
        assert name in step, name
    live, lab_ = tmp_path / "live", tmp_path / "lab"
    live.mkdir()
    c = sqlite3.connect(live / "lab.db", isolation_level=None)
    c.execute("PRAGMA cache_size=5")
    c.execute("CREATE TABLE marks (session TEXT PRIMARY KEY, equity REAL, note TEXT)")
    c.execute("BEGIN")
    c.executemany("INSERT INTO marks VALUES (?, ?, ?)", [(f"s{i:04d}", 10000 + i, "x" * 200) for i in range(400)])
    c.execute("COMMIT")
    backup.copy_ledger(live / "lab.db", tmp_path / "nightly.db")
    c.execute("BEGIN")
    c.executemany("INSERT INTO marks VALUES (?, ?, ?)", [(f"s{i:04d}", 1.0, "y" * 200) for i in range(400, 700)])
    c.execute("DELETE FROM marks WHERE session < 's0200'")
    c.execute("COMMIT")
    c.execute("BEGIN")
    c.executemany("UPDATE marks SET note = ? WHERE rowid = ?", [("z" * 180, 200 + i) for i in range(400)])
    shutil.copytree(live, lab_)                                                # the disk as the power cut left it
    c.execute("ROLLBACK")
    c.close()
    assert (lab_ / "lab.db-journal").exists()
    for name in ("lab.db", "lab.db-journal", "lab.db-wal", "lab.db-shm"):       # the step as written
        if (lab_ / name).exists():
            os.rename(lab_ / name, lab_ / f"{name}.damaged")
    shutil.copyfile(tmp_path / "nightly.db", lab_ / "lab.db")
    r = sqlite3.connect(lab_ / "lab.db")
    assert r.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert r.execute("SELECT count(*), min(session), max(session) FROM marks").fetchone() == (400, "s0000", "s0399")
    r.close()


def test_the_operators_page_knows_what_is_copied():
    page = " ".join((Path(backup.__file__).parents[1] / "OPERATIONS.md").read_text().split())
    assert "the decisions' stored quotes) is not in it" not in page


def test_a_restored_bot_without_its_price_store_fetches_every_session_again(tmp_path, monkeypatch):
    """The market-data cache is not copied. The next run asks once for every session since the research files end, and
    the store it then holds is the one it would have had (a pretend data host; no network)."""
    import pandas as pd
    from .test_stackbot_build import _feed_bot, at
    wanted = ["AAPL", "MSFT"]
    kept_on, _ = _feed_bot(tmp_path / "a", monkeypatch, wanted)
    for d in ("2026-12-15", "2026-12-16", "2026-12-17"):
        assert kept_on.provider.refresh(kept_on, pd.Timestamp(d), at(d))["errors"] == []
    restored, _ = _feed_bot(tmp_path / "b", monkeypatch, wanted)
    assert restored.cache.stored_sessions() == []
    assert restored.provider.refresh(restored, pd.Timestamp("2026-12-17"), at("2026-12-17"))["errors"] == []
    assert restored.cache.stored_sessions() == kept_on.cache.stored_sessions()
    assert restored.cache.missing_history("2026-12-18") == [] and len(restored.cache.stored_sessions()) >= 13
    for k in wanted:
        assert restored.cache.daily(k).equals(kept_on.cache.daily(k))
        assert pd.read_csv(restored.cache.bars_path(k, 2026)).equals(pd.read_csv(kept_on.cache.bars_path(k, 2026)))
    kept_on.close()
    restored.close()
