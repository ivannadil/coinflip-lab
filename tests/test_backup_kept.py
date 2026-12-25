"""qlab.backup: the stack bot's records, the two bots' stored inputs, and restoring (bank B052; the owner's yes of
2026-12-25: "Back up its records and the options bot's saved quotes, and try one restore").

Files that are written once and never change (what a decision read, a day's prices, the options quotes a decision read)
are copied once each into <dest>/kept/, beside the day folders; every day's manifest names the ones it belongs with.
Everything here works in temporary folders on made-up files; no test reads the lab's own records.
"""
from __future__ import annotations

import gzip
import json
import os
import sqlite3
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
    assert m["kept"] == {"files": {}, "new": 0, "errors": []} and m["ok"] is True
    assert [p.name for p in (tmp_path / "dest").iterdir()] == ["2026-12-18"]


def test_the_source_files_are_never_written(bots, tmp_path):
    before = _files(bots / "var")
    _backup(bots, tmp_path / "dest", "2026-12-18")
    assert _files(bots / "var") == before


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
    (mir / "kept" / QUOTES).write_bytes(b"cut")                                # a copy that is not whole
    assert _main(bots, tmp_path, "2026-12-21") == 0
    assert _files(mir / "kept") == _files(tmp_path / "dest/kept")
    assert all((mir / "kept" / p).stat().st_mtime_ns == stamps[p] for p in (INPUT, DAY_FILE))
    log = (bots / "var/logs/backup.log").read_text().splitlines()
    assert "kept files 3 (3 new)" in log[0] and "kept files 4 (1 new)" in log[1]


def test_the_mirror_prunes_by_the_copies_on_this_disk(bots, tmp_path, monkeypatch):
    monkeypatch.setattr(backup, "_warn", lambda *a: pytest.fail(f"no warning expected: {a}"))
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
    _backup(bots, tmp_path / "dest", "2026-12-18")
    assert backup.restore(tmp_path / "dest/2026-12-18", tmp_path / "back")["ok"]
    con = sqlite3.connect(tmp_path / "back/var/stackbot/state.db")
    assert con.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    con.close()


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
