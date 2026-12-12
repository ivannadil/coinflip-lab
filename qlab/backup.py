"""Daily copies of the lab's records, added on the owner's yes of 2026-12-04 ("Yes, add backups").

Until then no copy of the lab's ledgers existed anywhere (found by the 2026-12-04 sprint). They are small, under 1 MB
together, and they cannot be rebuilt:

    var/lab.db              every research trial, its verdict and every lockbox look: the count of tries
    var/paper.db            the fund bots' paper book
    var/stockbot/state.db   the stock bot's book, its decisions and its self-checks
    var/optionsbot/state.db the options bot's books, decisions and checks (optional: added 2026-12-05; it exists from
                            the bot's first run, and until then its absence is no failure)
    var/stockbot/paper.db   the stock bot's paper book, copied as stockbot-paper.db (optional: it exists from the
                            stock bot's first promotion to stage paper)

Each ledger is copied with SQLite's online backup, which is consistent even while the tick writes, and then checked
with PRAGMA integrity_check. A separate archive, extras.tar.gz, holds the small running output that git does not keep:
reports/daily, reports/ops, var/logs/notifications.jsonl, var/stockbot/top200_live.csv and var/stockbot/cache/today
(the bars each decision read). manifest.json lists every file with its size and sha256, the checks and the lab's git
commit.

Where the copies go:
- <dest>/<YYYY-MM-DD>/, by default ~/coinflip-lab-backups, on this disk;
- mirrored to ~/Desktop/Claude/coinflip-lab/backups, a folder iCloud keeps off the Mac.

Each place keeps the newest 14 days, and only folders named YYYY-MM-DD are ever removed. A day's folder is written
under a temporary name and renamed into place, so a run that dies leaves no half copy. Two things are never copied:
the keys file (.env) and the market-data cache, which is rebuilt from the provider.

    python -m qlab.backup                  the daily run (launchd job com.coinfliplab.backup, ops/install-backup.sh)
    python -m qlab.backup --no-mirror      this disk only

Exit code 0 means the copy on this disk is complete and every ledger passed its check. Otherwise the exit code is 1
and one Discord warning is sent. A mirror that cannot be written is a warning, never a failure of the copy on this
disk. Restoring is described in docs/BACKUPS.md.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import tarfile
from datetime import datetime
from pathlib import Path

from . import config

LEDGERS = {"lab.db": "var/lab.db", "paper.db": "var/paper.db", "stockbot-state.db": "var/stockbot/state.db"}
# copied and checked whenever they exist; a missing one is recorded as "missing" and does not make the copy fail
OPTIONAL_LEDGERS = {"optionsbot-state.db": "var/optionsbot/state.db", "stockbot-paper.db": "var/stockbot/paper.db"}
EXTRAS = ("reports/daily", "reports/ops", "var/logs/notifications.jsonl", "var/stockbot/top200_live.csv",
          "var/stockbot/cache/today")
NEVER = {".env"}
KEEP = 14
DEFAULT_DEST = Path.home() / "coinflip-lab-backups"
DEFAULT_MIRROR = Path.home() / "Desktop" / "Claude" / "coinflip-lab" / "backups"
DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PARTIAL = re.compile(r"^\.\d{4}-\d{2}-\d{2}\.partial-\d+$")


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _never(name: str) -> bool:
    base = Path(name).name
    return base in NEVER or base.startswith(".env.")


def copy_ledger(src: Path, dst: Path) -> dict:
    """One SQLite file, copied whole with the online backup and checked. Never writes to `src`."""
    if not src.exists():
        return {"status": "missing", "source": str(src)}
    s = sqlite3.connect(f"{src.as_uri()}?mode=ro", uri=True)
    d = sqlite3.connect(dst)
    try:
        s.backup(d)
    finally:
        d.close()
        s.close()
    c = sqlite3.connect(dst)
    try:
        integrity = c.execute("PRAGMA integrity_check").fetchone()[0]
    finally:
        c.close()
    return {"status": "ok" if integrity == "ok" else "corrupt", "integrity": integrity, "source": str(src)}


def pack_extras(root: Path, out: Path) -> list[str]:
    """The small running output git does not keep, in one gzip tar. The keys file never goes in."""
    added = []

    def keep(info: tarfile.TarInfo):
        return None if _never(info.name) else info

    with tarfile.open(out, "w:gz") as tf:
        for rel in EXTRAS:
            p = root / rel
            if p.exists():
                tf.add(p, arcname=rel, filter=keep)
                added.append(rel)
    return added


def _git_head(root: Path) -> str | None:
    try:
        r = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root, capture_output=True, text=True,
                           timeout=10)
        return r.stdout.strip() or None
    except Exception:  # noqa: BLE001 - a missing git must not stop a backup
        return None


def _replace(tmp: Path, final: Path) -> None:
    """Move a finished day's folder into place, replacing an earlier copy of the same day."""
    if final.exists():
        shutil.rmtree(final)
    tmp.rename(final)


def make_backup(root: Path, dest: Path, day: str | None = None) -> dict:
    """Write <dest>/<day>/: the three ledgers (and each optional one that exists), extras.tar.gz and manifest.json.
    Returns the manifest."""
    root, dest = Path(root), Path(dest)
    day = day or datetime.now().strftime("%Y-%m-%d")
    if not DAY.match(day):
        raise ValueError(f"not a day: {day!r}")
    dest.mkdir(parents=True, exist_ok=True)
    tmp = dest / f".{day}.partial-{os.getpid()}"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir()
    ledgers = {name: copy_ledger(root / rel, tmp / name) for name, rel in LEDGERS.items()}
    for name, rel in OPTIONAL_LEDGERS.items():
        try:                         # an optional ledger that cannot be copied fails the run, never the others' copies
            ledgers[name] = {**copy_ledger(root / rel, tmp / name), "optional": True}
        except Exception as exc:  # noqa: BLE001
            (tmp / name).unlink(missing_ok=True)
            ledgers[name] = {"status": "error", "error": f"{type(exc).__name__}: {exc}"[:200],
                             "source": str(root / rel), "optional": True}
    extras = pack_extras(root, tmp / "extras.tar.gz")
    files = {p.name: {"bytes": p.stat().st_size, "sha256": _sha256(p)} for p in sorted(tmp.iterdir()) if p.is_file()}
    manifest = {
        "day": day,
        "written": datetime.now().astimezone().isoformat(timespec="seconds"),
        "lab_commit": _git_head(root),
        "root": str(root),
        "ledgers": ledgers,
        "extras": extras,
        "files": files,
        "ok": all(v["status"] == "ok" or (v.get("optional") and v["status"] == "missing") for v in ledgers.values()),
    }
    (tmp / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    _replace(tmp, dest / day)
    return manifest


def prune(dest: Path, keep: int = KEEP) -> list[str]:
    """Keep the newest `keep` day folders. Only folders named YYYY-MM-DD, or a dead run's .partial folder, go."""
    dest = Path(dest)
    if not dest.is_dir():
        return []
    days = sorted(p for p in dest.iterdir() if p.is_dir() and DAY.match(p.name))
    gone = days[:-keep] if keep > 0 else days
    gone += [p for p in dest.iterdir() if p.is_dir() and PARTIAL.match(p.name)]
    for p in gone:
        shutil.rmtree(p)
    return [p.name for p in gone]


def mirror(day_dir: Path, mirror_root: Path, keep: int = KEEP) -> dict:
    """Copy one finished day folder to the second place and prune there. Any failure is reported, not raised."""
    try:
        mirror_root = Path(mirror_root)
        mirror_root.mkdir(parents=True, exist_ok=True)
        tmp = mirror_root / f".{day_dir.name}.partial-{os.getpid()}"
        if tmp.exists():
            shutil.rmtree(tmp)
        shutil.copytree(day_dir, tmp)
        _replace(tmp, mirror_root / day_dir.name)
        removed = prune(mirror_root, keep)
        same = all(_sha256(mirror_root / day_dir.name / n) == _sha256(day_dir / n)
                   for n in os.listdir(day_dir))
        return {"status": "ok" if same else "differs", "path": str(mirror_root / day_dir.name), "removed": removed}
    except Exception as exc:  # noqa: BLE001 - the copy on this disk stands whatever happens here
        return {"status": "failed", "path": str(mirror_root), "error": f"{type(exc).__name__}: {exc}"}


def _warn(title: str, body: str) -> None:
    """One Discord warning (paper lab's own channel). A notification problem never fails the backup."""
    try:
        from .live.paths import Paths
        from .notify.discord import Notifier
        Notifier(Paths.live().ensure()).send("WARNING", title, body)
    except Exception:  # noqa: BLE001
        pass


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m qlab.backup", description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", default=str(config.ROOT), help="the lab folder (default: this lab)")
    ap.add_argument("--dest", default=str(DEFAULT_DEST), help=f"copies on this disk (default {DEFAULT_DEST})")
    ap.add_argument("--mirror", default=str(DEFAULT_MIRROR), help=f"second copy (default {DEFAULT_MIRROR})")
    ap.add_argument("--no-mirror", action="store_true", help="skip the second copy")
    ap.add_argument("--keep", type=int, default=KEEP, help=f"days kept in each place (default {KEEP})")
    ap.add_argument("--day", default=None, help="the day's folder name (default today); for tests")
    a = ap.parse_args(argv)
    root, dest = Path(a.root), Path(a.dest)
    try:
        m = make_backup(root, dest, a.day)
        removed = prune(dest, a.keep)
        error = None
    except Exception as exc:  # noqa: BLE001 - reported below, never silent
        m, removed, error = None, [], f"{type(exc).__name__}: {exc}"
    mir = None
    if m is not None and not a.no_mirror:
        mir = mirror(dest / m["day"], Path(a.mirror), a.keep)
    ok = m is not None and m["ok"]
    stamp = datetime.now().astimezone().isoformat(timespec="seconds")
    if m is not None:
        states = ", ".join(f"{k} {v['status']}" for k, v in m["ledgers"].items())
        line = f"{stamp} {'OK' if ok else 'FAILED'} {dest / m['day']} ({states}); mirror " \
               f"{'skipped' if mir is None else mir['status']}; removed {len(removed)} old day(s)"
    else:
        line = f"{stamp} FAILED before the copy was complete: {error}"
    try:
        log = root / "var" / "logs" / "backup.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a") as fh:
            fh.write(line + "\n")
    except Exception:  # noqa: BLE001
        pass
    print(line)
    if not ok:
        _warn("Backup failed", line)
    elif mir is not None and mir["status"] != "ok":
        _warn("Backup mirror failed", f"{line}\n{mir.get('error', mir['status'])}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
