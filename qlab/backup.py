"""Daily copies of the lab's records, added on the owner's yes of 2026-12-04 ("Yes, add backups").

Until then no copy of the lab's ledgers existed anywhere (found by the 2026-12-04 sprint). They cannot be rebuilt:

    var/lab.db              every research trial, its verdict and every lockbox look: the count of tries
    var/paper.db            the fund bots' paper book
    var/stockbot/state.db   the stock bot's book, its decisions and its self-checks
    var/optionsbot/state.db the options bot's books, decisions and checks (optional: added 2026-12-05; it exists from
                            the bot's first run, and until then its absence is no failure)
    var/stockbot/paper.db   the stock bot's paper book, copied as stockbot-paper.db (optional: it exists from the
                            stock bot's first promotion to stage paper)
    var/stackbot/state.db   Stack 2's books, decisions and checks (optional: added on the owner's yes of 2026-12-25)

Each ledger is copied with SQLite's online backup, which is consistent even while the tick writes, and then checked
with PRAGMA integrity_check. A separate archive, extras.tar.gz, holds the small running output that git does not keep:
reports/daily, reports/ops, var/logs/notifications.jsonl, var/stockbot/top200_live.csv, var/stockbot/cache/today
(the bars each decision read), var/stackbot/top200_live.csv and var/stackbot/funds (its USO and UUP prices).
manifest.json lists every file with its size and sha256, the checks and the lab's git commit.

Three folders hold files that are written once and never change: var/stackbot/inputs (the prices each Stack 2 decision
read), var/stackbot/days (the prices each of its sessions was booked on) and var/optionsbot/inputs (the quotes each
options decision read). Copying them into fourteen day folders would store the same bytes fourteen times, so each is
copied once, into <dest>/kept/, and every day's manifest names the ones that belong with it. One that changed after
all is stored beside the first copy, never over it, and said once: it should not have. The first copy of a file stays
for as long as any stored day names the file, so a damaged one never outlives a good one. A copy goes only when no
stored day names it any more.

Where the copies go:
- <dest>/<YYYY-MM-DD>/, by default ~/coinflip-lab-backups, on this disk;
- mirrored to ~/Desktop/Claude/coinflip-lab/backups, a folder iCloud keeps off the Mac.

Each place keeps the newest 14 days and the newest 14 whole ones, so nights that failed push out no whole one; only
folders named YYYY-MM-DD and kept files no day names are ever removed. A day's folder is written under a temporary name
and renamed into place, so a run that dies leaves no half copy, and a second run on a day never puts a failed copy in the
place of a whole one. Two things are never copied: the keys file (.env), not even through a link, and the market-data
cache, which is rebuilt from the provider.

    python -m qlab.backup                  the daily run (launchd job com.coinfliplab.backup, ops/install-backup.sh)
    python -m qlab.backup --no-mirror      this disk only
    python -m qlab.backup --restore 2026-12-28 --into ~/restored
                                           rebuild that day's var/ and reports/ in a new folder, every file checked
                                           against its sha256; it never writes into the lab

Exit code 0 means the copy on this disk is complete and every ledger passed its check. Otherwise the exit code is 1
and one Discord warning is sent. One file that cannot be read costs itself alone: everything else is copied. A mirror
that cannot be written is a warning, never a failure of the copy on this disk; so are a record that the copy before
still had and the lab no longer has, and a written-once file that changed. Restoring is described in docs/BACKUPS.md.

When the copies are done, the daily run also compares the funds' stored prices with a second source (the owner's yes of
2026-12-25). That is a program of its own, qlab.data.price_check, with a time limit; whatever comes of it, the copies
and the exit code stand.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tarfile
import time
from datetime import datetime
from pathlib import Path

from . import config

LEDGERS = {"lab.db": "var/lab.db", "paper.db": "var/paper.db", "stockbot-state.db": "var/stockbot/state.db"}
# copied and checked whenever they exist; a missing one is recorded as "missing" and does not make the copy fail
OPTIONAL_LEDGERS = {"optionsbot-state.db": "var/optionsbot/state.db", "stockbot-paper.db": "var/stockbot/paper.db",
                    "stackbot-state.db": "var/stackbot/state.db"}
EXTRAS = ("reports/daily", "reports/ops", "var/logs/notifications.jsonl", "var/stockbot/top200_live.csv",
          "var/stockbot/cache/today", "var/stackbot/top200_live.csv", "var/stackbot/funds")
# folders of files written once: each file is stored once, under <dest>/kept/, and named by every day's manifest
KEPT = ("var/stackbot/inputs", "var/stackbot/days", "var/optionsbot/inputs")
NEVER = {".env"}
KEEP = 14
ROOM = 20 * 2 ** 20                     # what a kept file must leave free on the disk, so that the day itself fits
PRICE_CHECK_SECONDS = 600
DEFAULT_DEST = Path.home() / "coinflip-lab-backups"
DEFAULT_MIRROR = Path.home() / "Desktop" / "Claude" / "coinflip-lab" / "backups"
DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PARTIAL = re.compile(r"^\.\d{4}-\d{2}-\d{2}\.partial-\d+$")
KEPT_PARTIAL = re.compile(r"^\..+\.partial-\d+$")
SF_DATALESS = 0x40000000                # macOS: iCloud holds the content, this disk only the name (reading downloads it)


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


def pack_extras(root: Path, out: Path) -> tuple[list[str], list[str]]:
    """The small running output git does not keep, in one gzip tar: (the EXTRAS that are there, [what could not be
    read]). Every file is read before anything of it is written, so one that cannot be read costs itself alone. A file
    the bots are still writing (.tmp), or rename or remove meanwhile, is no error. The keys file never goes in, and no
    link is followed: it could lead there."""
    added, errors = [], []
    with tarfile.open(out, "w:gz") as tf:
        for rel in EXTRAS:
            p = root / rel
            if not p.exists():
                continue
            added.append(rel)
            files = [p]
            if p.is_dir():
                files = sorted(Path(at) / n for at, _, names in os.walk(
                    p, onerror=lambda exc: errors.append(f"{type(exc).__name__}: {exc}"[:200])) for n in names)
            for f in files:
                if _never(f.name) or f.name.endswith(".tmp"):
                    continue
                try:
                    if f.is_symlink() or not f.is_file():
                        continue
                    info, data = tf.gettarinfo(f, arcname=f.relative_to(root).as_posix()), f.read_bytes()
                except FileNotFoundError:
                    continue
                except OSError as exc:
                    errors.append(f"{f.relative_to(root)}: {type(exc).__name__}: {exc}"[:200])
                    continue
                info.type, info.linkname, info.size = tarfile.REGTYPE, "", len(data)
                tf.addfile(info, io.BytesIO(data))
    return added, errors


def _evicted(path: Path) -> bool:
    """Whether iCloud has taken the file's content off this Mac."""
    return bool(getattr(os.stat(path), "st_flags", 0) & SF_DATALESS)


def _store(src: Path, dst: Path, sha: str) -> None:
    """Copy one file whole: under a temporary name, checked, then renamed into place."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(f".{dst.name}.partial-{os.getpid()}")
    try:
        shutil.copyfile(src, tmp)
        if _sha256(tmp) != sha:
            raise OSError(f"the copy of {src.name} differs from it")
        os.replace(tmp, dst)
    finally:
        tmp.unlink(missing_ok=True)


def _manifest(day: Path, manifests: Path | None = None) -> dict | None:
    """The manifest of a stored day; None when it cannot be read. It is read from `manifests` (the copies on this disk)
    when it is there: the mirror holds the same one, and iCloud may have taken it off the Mac."""
    path = day / "manifest.json"
    if manifests is not None and (manifests / day.name / "manifest.json").exists():
        path = manifests / day.name / "manifest.json"
    try:
        m = None if _evicted(path) else json.loads(path.read_text())
    except (OSError, ValueError):
        return None
    return m if isinstance(m, dict) else None


def _stored_names(rel: str, sha: str) -> tuple[str, str]:
    """Where a kept file may lie under kept/: its own path, or beside it if its content changed after the first copy."""
    return rel, f"{rel}.{sha[:12]}"


def keep_files(root: Path, dest: Path) -> dict:
    """Copy into <dest>/kept/ each file of the KEPT folders that is not there yet. Returns the manifest's entry:
    {"files": {path: {"stored", "bytes", "sha256"}}, "new": how many were copied now, "changed": [paths stored now
    beside a first copy they differ from], "errors": [text]}. A file that cannot be copied is an error of the run and
    stops no other copy, and the manifest names its last good copy; one the bot deletes meanwhile is no error. On a disk
    that is nearly full nothing more is copied here, so that the day itself still fits."""
    out: dict = {"files": {}, "new": 0, "changed": [], "errors": []}
    last, full = _last_kept(dest), False
    for folder in KEPT:
        base = root / folder
        try:
            names = sorted(base.iterdir()) if base.is_dir() else []
        except OSError as exc:
            out["errors"].append(f"{folder}: {type(exc).__name__}: {exc}"[:200])
            out["files"] |= {rel: x for rel, x in last.items() if Path(rel).parent.as_posix() == folder}
            continue
        for src in names:
            if src.name.startswith(".") or src.name.endswith(".tmp") or _never(src.name):
                continue
            rel = f"{folder}/{src.name}"
            try:
                if not src.is_file() or src.is_symlink():
                    continue
                sha = _sha256(src)
                own, beside = (dest / "kept" / n for n in _stored_names(rel, sha))
                if own.exists() and _sha256(own) != sha:             # changed after all: the first copy stays as it is
                    own = beside
                if not own.exists() or _sha256(own) != sha:
                    if full or shutil.disk_usage(dest).free < src.stat().st_size + ROOM:
                        if not full:
                            out["errors"].append(f"{rel} and any new one after it: the disk is nearly full")
                        full = True
                        out["files"] |= {rel: last[rel]} if rel in last else {}
                        continue
                    first = not own.exists()
                    _store(src, own, sha)
                    out["new"] += 1
                    if own == beside and first:
                        out["changed"].append(rel)
                out["files"][rel] = {"stored": str(own.relative_to(dest / "kept")), "bytes": src.stat().st_size,
                                     "sha256": sha}
            except FileNotFoundError:
                continue
            except Exception as exc:  # noqa: BLE001 - named in the manifest and the warning
                out["errors"].append(f"{rel}: {type(exc).__name__}: {exc}"[:200])
                out["files"] |= {rel: last[rel]} if rel in last else {}
    return out


def _last_kept(dest: Path) -> dict:
    """{path: its entry} of the kept files any stored day names that are there, each as in the newest day that names it:
    where the good copy of a file lies that cannot be copied tonight."""
    out: dict = {}
    try:
        days = sorted(p for p in dest.iterdir() if DAY.match(p.name))
    except OSError:                                              # unknown tonight; the ledgers are copied all the same
        return out
    for p in days:
        try:
            files = ((_manifest(p) or {}).get("kept") or {}).get("files") or {}
            out |= {rel: x for rel, x in files.items() if os.path.exists(dest / "kept" / x["stored"])}
        except (AttributeError, KeyError, TypeError):            # not a manifest this module wrote
            continue
    return out


def _is_gone(path: Path) -> bool:
    """Whether nothing lies at `path` any more. One that cannot be looked at is not known to be gone."""
    try:
        os.stat(path)
    except (FileNotFoundError, NotADirectoryError):
        return True
    except OSError:
        return False
    return False


def vanished(dest: Path, m: dict) -> tuple[str | None, list[str]]:
    """(the day of the newest whole copy before this one, [what it names and the lab no longer has]): an optional
    ledger, one of the EXTRAS, a folder of files written once, or a single one of those files. Nothing in the lab
    removes such a file, except that the stack bot keeps only its newest inputs (the first of KEPT)."""
    day, root = None, Path(m["root"])
    try:
        for p in sorted((p for p in Path(dest).iterdir() if DAY.match(p.name) and p.name < m["day"]), reverse=True):
            old = _manifest(p)
            if old is not None and _whole(old):
                day = p.name
                break
        if day is None:
            return None, []
        gone = [rel for name, rel in OPTIONAL_LEDGERS.items() if (old["ledgers"].get(name) or {}).get("status") == "ok"
                and _is_gone(root / rel)]
        gone += [x for x in old.get("extras") or [] if x in EXTRAS and _is_gone(root / x)]
        had = (old.get("kept") or {}).get("files") or {}
        for folder in KEPT:
            stored = [rel for rel in had if Path(rel).parent.as_posix() == folder]
            lost = sorted(rel for rel in stored if _is_gone(root / rel))
            if lost and len(lost) == len(stored) and not any(rel.startswith(folder + "/") for rel in m["kept"]["files"]):
                gone.append(folder)
            elif folder != KEPT[0]:
                gone += lost
        return day, gone
    except Exception:  # noqa: BLE001 - an older copy that cannot be read says nothing about today's
        return day, []


def _git_head(root: Path) -> str | None:
    try:
        r = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root, capture_output=True, text=True,
                           timeout=10)
        return r.stdout.strip() or None
    except Exception:  # noqa: BLE001 - a missing git must not stop a backup
        return None


def _replace(tmp: Path, final: Path) -> bool:
    """Move a finished day's folder into place, replacing an earlier copy of the same day. When only the earlier one is
    whole it stays, and False comes back."""
    if final.exists():
        if _whole(_manifest(final)) and not _whole(_manifest(tmp)):
            shutil.rmtree(tmp)
            return False
        shutil.rmtree(final)
    tmp.rename(final)
    return True


def make_backup(root: Path, dest: Path, day: str | None = None) -> dict:
    """Write <dest>/<day>/: the three ledgers (and each optional one that exists), extras.tar.gz and manifest.json, and
    into <dest>/kept/ the files written once that are not there yet. Returns the manifest, and with it `in_place`: False
    when the day's folder is still a whole copy made earlier that day, because this one is not."""
    root, dest = Path(root), Path(dest)
    day = day or datetime.now().strftime("%Y-%m-%d")
    if not DAY.match(day):
        raise ValueError(f"not a day: {day!r}")
    dest.mkdir(parents=True, exist_ok=True)
    tmp = dest / f".{day}.partial-{os.getpid()}"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir()
    ledgers = {}
    for name, rel in {**LEDGERS, **OPTIONAL_LEDGERS}.items():
        try:                         # a ledger that cannot be copied fails the run, never the others' copies
            ledgers[name] = copy_ledger(root / rel, tmp / name)
        except Exception as exc:  # noqa: BLE001
            (tmp / name).unlink(missing_ok=True)
            ledgers[name] = {"status": "error", "error": f"{type(exc).__name__}: {exc}"[:200], "source": str(root / rel)}
        if name in OPTIONAL_LEDGERS:
            ledgers[name]["optional"] = True
    try:                             # as a ledger: it fails the run, never the ledgers' copies
        extras, lost = pack_extras(root, tmp / "extras.tar.gz")
    except Exception as exc:  # noqa: BLE001
        (tmp / "extras.tar.gz").unlink(missing_ok=True)
        extras, lost = [], [f"extras.tar.gz: {type(exc).__name__}: {exc}"[:200]]
    try:                             # the same again; before the manifest is in place, so none names a file not there
        kept = keep_files(root, dest)
    except Exception as exc:  # noqa: BLE001
        kept = {"files": _last_kept(dest), "new": 0, "changed": [],
                "errors": [f"files written once: {type(exc).__name__}: {exc}"[:200]]}
    files = {p.name: {"bytes": p.stat().st_size, "sha256": _sha256(p)} for p in sorted(tmp.iterdir()) if p.is_file()}
    manifest = {
        "day": day,
        "written": datetime.now().astimezone().isoformat(timespec="seconds"),
        "lab_commit": _git_head(root),
        "root": str(root),
        "ledgers": ledgers,
        "extras": extras,
        "extras_errors": lost,
        "files": files,
        "kept": kept,
        "ok": not lost and not kept["errors"] and _ledgers_whole(ledgers),
    }
    (tmp / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    return {**manifest, "in_place": _replace(tmp, dest / day)}


def _ledgers_whole(ledgers: dict) -> bool:
    return all(v["status"] == "ok" or (v.get("optional") and v["status"] == "missing") for v in ledgers.values())


def _whole(m: dict | None) -> bool:
    """Whether a day's manifest says that every ledger and the archive are whole. One nobody can read does not count; a
    file written once that failed that night does not matter here (its last good copy is named: `keep_files`)."""
    return m is not None and bool(m.get("ledgers")) and _ledgers_whole(m["ledgers"]) and not m.get("extras_errors")


def prune(dest: Path, keep: int = KEEP, manifests: Path | None = None) -> list[str]:
    """Keep the newest `keep` day folders and the newest `keep` whole ones (`_whole`; `manifests` as in `_manifest`): a
    fault that lasts pushes out no whole day, nor does the night on which it ends. On a disk that is nearly full only the
    newest whole one stays beside the newest days, so that the next night has room. Only folders named YYYY-MM-DD, or a
    dead run's .partial folder, go."""
    dest = Path(dest)
    if not dest.is_dir():
        return []
    days = sorted(p for p in dest.iterdir() if p.is_dir() and DAY.match(p.name))
    whole = [p for p in days if _whole(_manifest(p, manifests))]
    if shutil.disk_usage(dest).free < ROOM:
        whole = whole[-1:]
    gone = [p for p in days if p not in days[-keep:] and p not in whole[-keep:]] if keep > 0 else days
    gone += [p for p in dest.iterdir() if p.is_dir() and PARTIAL.match(p.name)]
    for p in gone:
        shutil.rmtree(p)
    return [p.name for p in gone]


def _named(dest: Path, manifests: Path | None = None) -> set | None:
    """The stored names under kept/ that the day folders of `dest` still need; None when one day's manifest cannot be
    read. For every file a day names that is where it says it lies, the first copy under the file's own name (the good
    one, if the file was damaged later) and the name beside it, where another place may hold it. `manifests` as in
    `_manifest`."""
    named = set()
    for day in (p for p in dest.iterdir() if p.is_dir() and DAY.match(p.name)):
        try:
            files = (_manifest(day, manifests).get("kept") or {}).get("files", {})
            named |= {n for rel, f in files.items() for n in (f["stored"], *_stored_names(rel, f["sha256"]))}
        except Exception:  # noqa: BLE001 - what it names is unknown
            return None
    return named


def prune_kept(dest: Path, manifests: Path | None = None) -> list[str]:
    """Remove the kept files that no stored day names any more, and what a dead run left half copied. Nothing is removed
    when any day's manifest is missing, unreadable or off this Mac; nothing outside the KEPT folders ever is. One that
    cannot be removed stays for the next night."""
    dest = Path(dest)
    if not (dest / "kept").is_dir():
        return []
    named = _named(dest, manifests)
    gone = []
    for folder in KEPT:
        base = dest / "kept" / folder
        try:
            stored = sorted(base.iterdir()) if base.is_dir() else []
        except OSError:
            continue
        for p in stored:
            try:
                if KEPT_PARTIAL.match(p.name):
                    if time.time() - p.stat().st_mtime > 86400:
                        p.unlink()
                elif named is not None and p.is_file() and not p.name.startswith(".") \
                        and f"{folder}/{p.name}" not in named:
                    p.unlink()
                    gone.append(f"{folder}/{p.name}")
            except OSError:
                continue
    return gone


def mirror_kept(day_dir: Path, mirror_root: Path) -> int:
    """Copy to the second place the kept files the day names and the place lacks. One that is there is compared by size
    alone: reading it back may mean downloading it from iCloud. One of another size may be the first copy of a file that
    changed, so it is left alone and today's goes beside it (restore looks under both names). Returns how many were
    copied."""
    files = (json.loads((day_dir / "manifest.json").read_text()).get("kept") or {}).get("files", {})
    n = 0
    for rel, f in files.items():
        src, there = day_dir.parent / "kept" / f["stored"], mirror_root / "kept"
        names = dict.fromkeys([f["stored"], _stored_names(rel, f["sha256"])[1]])
        if any((there / x).exists() and (there / x).stat().st_size == f["bytes"] for x in names):
            continue
        _store(src, next((there / x for x in names if not (there / x).exists()), there / list(names)[-1]), f["sha256"])
        n += 1
    return n


def mirror(day_dir: Path, mirror_root: Path, keep: int = KEEP) -> dict:
    """Copy one finished day folder, and the kept files it names, to the second place and prune there. Any failure is
    reported, not raised."""
    try:
        mirror_root = Path(mirror_root)
        mirror_root.mkdir(parents=True, exist_ok=True)
        tmp = mirror_root / f".{day_dir.name}.partial-{os.getpid()}"
        if tmp.exists():
            shutil.rmtree(tmp)
        shutil.copytree(day_dir, tmp)
        _replace(tmp, mirror_root / day_dir.name)
        removed = prune(mirror_root, keep, day_dir.parent)
        same = all(_sha256(mirror_root / day_dir.name / n) == _sha256(day_dir / n)
                   for n in os.listdir(day_dir))
        mirror_kept(day_dir, mirror_root)
        if not ((_manifest(day_dir) or {}).get("kept") or {}).get("errors"):   # as in `main`
            prune_kept(mirror_root, day_dir.parent)
        return {"status": "ok" if same else "differs", "path": str(mirror_root / day_dir.name), "removed": removed}
    except Exception as exc:  # noqa: BLE001 - the copy on this disk stands whatever happens here
        return {"status": "failed", "path": str(mirror_root), "error": f"{type(exc).__name__}: {exc}"}


class Refused(ValueError):
    """A restore that must not run as asked."""


def _inside(path: Path, folder: Path) -> bool:
    """Whether `path` is the folder or lies in it, in whatever letter case it was typed (macOS does not tell them
    apart)."""
    if path == folder or folder in path.parents:
        return True
    return folder.exists() and any(p.exists() and os.path.samefile(p, folder) for p in (path, *path.parents))


def restore(day_dir: Path, into: Path) -> dict:
    """Rebuild one day's var/ and reports/ in `into`, a new or empty folder: every ledger under its own path and checked
    as a database, the small running output, and the kept files the day names. A file is written only when its sha256 is
    the manifest's. Returns {"ok", "restored": how many files, "not_restored": [name: why], "not_in_copy": [ledgers the
    lab did not have that day], "failed_then": [what could not be copied that night]}. Raises Refused for a folder that
    holds something, or that lies inside a lab or the copies: putting a restored file into the lab is a step for a
    person (docs/BACKUPS.md)."""
    day_dir, into = Path(day_dir).expanduser().resolve(), Path(into).expanduser().resolve()
    if not (day_dir / "manifest.json").exists():
        raise Refused(f"no copy of that day in {day_dir.parent}")
    m = json.loads((day_dir / "manifest.json").read_text())
    for lab in {config.ROOT.resolve(), Path(m.get("root") or config.ROOT).resolve(), day_dir.parent}:
        if _inside(into, lab):
            raise Refused(f"{into} is inside {lab}; restore into a new folder outside it")
    if into.exists() and (not into.is_dir() or any(into.iterdir())):
        raise Refused(f"{into} is not empty")
    into.mkdir(parents=True, exist_ok=True)
    out: dict = {"ok": True, "restored": 0, "not_restored": [], "not_in_copy": [],
                 "failed_then": [*(m.get("extras_errors") or []), *((m.get("kept") or {}).get("errors") or [])]}

    def bad(name, why):
        out["not_restored"].append(f"{name}: {why}")

    def whole(name) -> bool:
        path, want = day_dir / name, (m["files"].get(name) or {}).get("sha256")
        if not path.exists():
            bad(name, "the file is missing from the copy")
        elif _sha256(path) != want:
            bad(name, "the file is damaged (its sha256 is not the manifest's)")
        else:
            return True
        return False

    for name, rel in {**LEDGERS, **OPTIONAL_LEDGERS}.items():
        status = (m["ledgers"].get(name) or {"status": "missing"})["status"]
        if status == "missing":
            out["not_in_copy"].append(rel)
        elif status != "ok":
            bad(name, f"it was {status} when the copy was made")
        elif whole(name):
            got = copy_ledger_into(day_dir / name, into / rel)
            if got == "ok":
                out["restored"] += 1
            else:
                (into / rel).unlink()
                bad(name, f"integrity check: {got}")
    if whole("extras.tar.gz"):
        try:
            with tarfile.open(day_dir / "extras.tar.gz") as tf:
                tf.extractall(into, filter="data")                  # never outside `into`, never a device or a link out
                out["restored"] += sum(1 for x in tf.getmembers() if x.isfile())
        except (tarfile.TarError, OSError) as exc:
            bad("extras.tar.gz", f"{type(exc).__name__}: {exc}")
    for rel, f in sorted(((m.get("kept") or {}).get("files") or {}).items()):
        if Path(rel).parent.as_posix() not in KEPT or Path(rel).name in ("", ".", ".."):
            bad(rel, "not a path the lab keeps")
            continue
        names = dict.fromkeys([f["stored"], *_stored_names(rel, f["sha256"])])
        found = [p for p in (day_dir.parent / "kept" / n for n in names) if p.is_file()]
        src = next((p for p in found if _sha256(p) == f["sha256"]), None)
        if src is None:
            bad(rel, "the file is damaged (its sha256 is not the manifest's)" if found else "the file is missing from kept/")
            continue
        _store(src, into / rel, f["sha256"])
        out["restored"] += 1
    out["ok"] = not out["not_restored"]
    return out


def copy_ledger_into(src: Path, dst: Path) -> str:
    """One stored ledger under its own path in a restored folder; "ok" or what its integrity check said."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    con = sqlite3.connect(dst)
    try:
        return con.execute("PRAGMA integrity_check").fetchone()[0]
    except sqlite3.DatabaseError as exc:
        return str(exc)
    finally:
        con.close()


def _restore_main(a) -> int:
    if not a.into:
        print("refused: say where to with --into <a new folder outside the lab>")
        return 1
    if not DAY.match(a.restore):
        print(f"refused: not a day: {a.restore!r}")
        return 1
    try:
        r = restore(Path(a.dest).expanduser() / a.restore, Path(a.into))
    except Refused as exc:
        print(f"refused: {exc}")
        return 1
    print(f"restored {r['restored']} files of {a.restore} into {Path(a.into).expanduser().resolve()}, each checked "
          "against the manifest")
    for x in r["not_in_copy"]:
        print(f"  not in this copy: {x} (the lab did not have it that day)")
    for x in r["failed_then"]:
        print(f"  could not be copied that night: {x}")
    for x in r["not_restored"]:
        print(f"  NOT RESTORED {x}")
    return 0 if r["ok"] else 1


def _few(names: list[str]) -> str:
    return ", ".join(names if len(names) <= 5 else [*names[:4], f"{len(names) - 4} more"])


def _warn(title: str, body: str) -> None:
    """One Discord warning (paper lab's own channel). A notification problem never fails the backup."""
    try:
        from .live.paths import Paths
        from .notify.discord import Notifier
        Notifier(Paths.live().ensure()).send("WARNING", title, body)
    except Exception:  # noqa: BLE001
        pass


def price_check(root: Path) -> str:
    """The nightly look at a second price source (qlab.data.price_check), and what it said in a line. It uses the network
    and the stored keys, which the backup never does, so it runs in a process of its own, which is ended if it takes too
    long. Never raises."""
    try:
        r = subprocess.run([sys.executable, "-m", "qlab.cli", "data", "price-check", "--nightly"], cwd=root,
                           capture_output=True, text=True, timeout=PRICE_CHECK_SECONDS)
        said = (r.stdout.strip() or r.stderr.strip()).splitlines()
        return said[-1][:600] if said else f"the price check said nothing (exit code {r.returncode})"
    except subprocess.TimeoutExpired:
        return f"the price check was ended after {PRICE_CHECK_SECONDS} seconds"
    except Exception as exc:  # noqa: BLE001
        return f"the price check could not be started ({type(exc).__name__}: {exc})"


def _log(root: Path, line: str) -> None:
    """One line in var/logs/backup.log and on the screen. A log that cannot be written never fails the run."""
    try:
        log = root / "var" / "logs" / "backup.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a") as fh:
            fh.write(line + "\n")
    except Exception:  # noqa: BLE001
        pass
    print(line)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m qlab.backup", description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", default=str(config.ROOT), help="the lab folder (default: this lab)")
    ap.add_argument("--dest", default=str(DEFAULT_DEST), help=f"copies on this disk (default {DEFAULT_DEST})")
    ap.add_argument("--mirror", default=str(DEFAULT_MIRROR), help=f"second copy (default {DEFAULT_MIRROR})")
    ap.add_argument("--no-mirror", action="store_true", help="skip the second copy")
    ap.add_argument("--keep", type=int, default=KEEP, help=f"days kept in each place (default {KEEP})")
    ap.add_argument("--day", default=None, help="the day's folder name (default today); for tests")
    ap.add_argument("--restore", metavar="DAY", default=None, help="rebuild one stored day (YYYY-MM-DD) from --dest "
                                                                   "in the folder --into names; copies nothing")
    ap.add_argument("--into", default=None, help="with --restore: a new or empty folder outside the lab")
    a = ap.parse_args(argv)
    if a.restore:
        return _restore_main(a)
    root, dest = Path(a.root), Path(a.dest)
    m, error, removed, stays, mir = None, None, [], None, None
    look: list[str] = []                         # what a person should look at although the copy is whole
    try:
        m = make_backup(root, dest, a.day)
    except Exception as exc:  # noqa: BLE001 - reported below, never silent
        error = f"{type(exc).__name__}: {exc}"
    if m is not None:
        before, gone = vanished(dest, m)         # before anything is removed
        if gone:
            look.append(f"in the copy of {before} and no longer in the lab: {_few(gone)}")
        if m["kept"]["changed"]:
            look.append(f"should never change and differs from its first copy: {_few(m['kept']['changed'])}")
        try:
            removed = prune(dest, a.keep)
            # otherwise no stored day may name the files this run has just kept, or the last good copy of one that failed
            if m["in_place"] and not m["kept"]["errors"]:
                prune_kept(dest)
        except Exception as exc:  # noqa: BLE001 - the copy is whole; old ones stay for the next night
            stays = f"{type(exc).__name__}: {exc}"[:200]
        if not a.no_mirror:
            mir = mirror(dest / m["day"], Path(a.mirror), a.keep)
    ok = m is not None and m["ok"]
    stamp = datetime.now().astimezone().isoformat(timespec="seconds")
    if m is not None:
        states = ", ".join(f"{k} {v['status']}" for k, v in m["ledgers"].items())
        k, why = m["kept"], [f"{n}: {v['error']}" for n, v in m["ledgers"].items() if v.get("error")]
        lost = [*why, *m["extras_errors"], *m["kept"]["errors"]]
        line = f"{stamp} {'OK' if ok else 'FAILED'} {dest / m['day']} ({states})" \
               f"{'' if m['in_place'] else '; the whole copy made earlier that day stays'}; kept files {len(k['files'])} " \
               f"({k['new']} new); mirror {'skipped' if mir is None else mir['status']}; removed {len(removed)} old " \
               f"day(s){'; NOT COPIED: ' + '; '.join(lost) if lost else ''}" \
               f"{'; OLD COPIES NOT REMOVED: ' + stays if stays else ''}{''.join('; LOOK: ' + x for x in look)}"
    else:
        line = f"{stamp} FAILED before the copy was complete: {error}"
    _log(root, line)
    if not ok:
        _warn("Backup failed", line)
    elif mir is not None and mir["status"] != "ok":
        _warn("Backup mirror failed", f"{line}\n{mir.get('error', mir['status'])}")
    elif look or stays:
        _warn("Backup made, but look at this", "; ".join([*look, *([f"old copies not removed: {stays}"] if stays else [])])
              + (f". The last copy that has it goes after {a.keep} nights" if gone else "")
              + ". How to restore: docs/BACKUPS.md")
    if root == config.ROOT and a.day is None:             # the lab's own daily run, not a copy of another folder
        _log(root, f"{datetime.now().astimezone().isoformat(timespec='seconds')} PRICES {price_check(root)}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
