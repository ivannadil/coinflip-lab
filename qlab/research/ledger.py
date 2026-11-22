"""The ledger: an append-only record of every hypothesis, trial, lockbox access and
verdict. Rows are never edited or deleted (status changes are appended to a history
table), so the count of things tried is always honest.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone

from .. import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS hypotheses(
    id TEXT PRIMARY KEY, title TEXT, family TEXT, status TEXT, card_path TEXT,
    created_at TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS status_history(
    id INTEGER PRIMARY KEY AUTOINCREMENT, hyp_id TEXT, status TEXT, reason TEXT, at TEXT);
CREATE TABLE IF NOT EXISTS trials(
    id INTEGER PRIMARY KEY AUTOINCREMENT, hyp_id TEXT, family TEXT, kind TEXT, label TEXT,
    strategy TEXT, params TEXT, data_until TEXT, data_fingerprint TEXT, code_sha TEXT,
    card_sha TEXT, started_at TEXT, metrics TEXT);
CREATE TABLE IF NOT EXISTS lockbox_access(
    hyp_id TEXT PRIMARY KEY, at TEXT, card_sha TEXT, code_sha TEXT);
CREATE TABLE IF NOT EXISTS verdicts(
    id INTEGER PRIMARY KEY AUTOINCREMENT, hyp_id TEXT, stage TEXT, verdict TEXT, gates TEXT, at TEXT);
CREATE TABLE IF NOT EXISTS papers(
    id TEXT PRIMARY KEY, citation TEXT, year INTEGER, venue TEXT, url TEXT, read_level TEXT,
    verdict TEXT, notes TEXT, added_at TEXT);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect() -> sqlite3.Connection:
    config.ensure_dirs()
    con = sqlite3.connect(config.DB_PATH)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con


def upsert_hypothesis(con, hyp_id: str, title: str, family: str, card_path: str, status: str = "CARD") -> None:
    row = con.execute("SELECT id FROM hypotheses WHERE id=?", (hyp_id,)).fetchone()
    if row is None:
        con.execute("INSERT INTO hypotheses VALUES(?,?,?,?,?,?,?)",
                    (hyp_id, title, family, status, card_path, now(), now()))
        con.execute("INSERT INTO status_history(hyp_id,status,reason,at) VALUES(?,?,?,?)",
                    (hyp_id, status, "card registered", now()))
    else:
        con.execute("UPDATE hypotheses SET title=?, family=?, card_path=?, updated_at=? WHERE id=?",
                    (title, family, card_path, now(), hyp_id))
    con.commit()


def set_status(con, hyp_id: str, status: str, reason: str) -> None:
    con.execute("UPDATE hypotheses SET status=?, updated_at=? WHERE id=?", (status, now(), hyp_id))
    con.execute("INSERT INTO status_history(hyp_id,status,reason,at) VALUES(?,?,?,?)",
                (hyp_id, status, reason, now()))
    con.commit()


def get_status(con, hyp_id: str) -> str | None:
    row = con.execute("SELECT status FROM hypotheses WHERE id=?", (hyp_id,)).fetchone()
    return row["status"] if row else None


def record_trial(con, *, hyp_id, family, kind, label, strategy, params, data_until, data_fingerprint,
                 code_sha, card_sha, metrics: dict) -> int:
    cur = con.execute(
        "INSERT INTO trials(hyp_id,family,kind,label,strategy,params,data_until,data_fingerprint,code_sha,"
        "card_sha,started_at,metrics) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
        (hyp_id, family, kind, label, strategy, json.dumps(params, sort_keys=True), data_until,
         data_fingerprint, code_sha, card_sha, now(), json.dumps(metrics)))
    con.commit()
    return int(cur.lastrowid)


def family_trials(con, family: str) -> list[dict]:
    rows = con.execute("SELECT metrics FROM trials WHERE family=? AND kind!='lockbox'", (family,)).fetchall()
    return [json.loads(r["metrics"]) for r in rows]


def count_trials(con, family: str | None = None) -> int:
    if family:
        return int(con.execute("SELECT COUNT(*) FROM trials WHERE family=? AND kind!='lockbox'",
                               (family,)).fetchone()[0])
    return int(con.execute("SELECT COUNT(*) FROM trials WHERE kind!='lockbox'").fetchone()[0])


def lockbox_used(con, hyp_id: str) -> bool:
    return con.execute("SELECT 1 FROM lockbox_access WHERE hyp_id=?", (hyp_id,)).fetchone() is not None


def record_lockbox(con, hyp_id: str, card_sha: str, code_sha: str) -> None:
    con.execute("INSERT INTO lockbox_access VALUES(?,?,?,?)", (hyp_id, now(), card_sha, code_sha))
    con.commit()


def record_verdict(con, hyp_id: str, stage: str, verdict: str, gates: list[dict]) -> None:
    con.execute("INSERT INTO verdicts(hyp_id,stage,verdict,gates,at) VALUES(?,?,?,?,?)",
                (hyp_id, stage, verdict, json.dumps(gates), now()))
    con.commit()


def latest_verdict(con, hyp_id: str, stage: str) -> dict | None:
    row = con.execute("SELECT * FROM verdicts WHERE hyp_id=? AND stage=? ORDER BY id DESC LIMIT 1",
                      (hyp_id, stage)).fetchone()
    if row is None:
        return None
    return {"verdict": row["verdict"], "gates": json.loads(row["gates"]), "at": row["at"]}


def add_paper(con, **p) -> None:
    con.execute("INSERT OR REPLACE INTO papers VALUES(?,?,?,?,?,?,?,?,?)",
                (p["id"], p["citation"], p.get("year"), p.get("venue"), p.get("url"), p.get("read_level"),
                 p.get("verdict"), p.get("notes"), now()))
    con.commit()
