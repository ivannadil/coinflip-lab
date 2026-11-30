"""The stock bot's ledger: var/stockbot/state.db (SQLite; docs/STOCK-BOT.md section 5). Paper only.

Tables
  phases     session, phase, status (DONE, SKIPPED, FAILED_CLOSED, RETRY), attempts, at, detail
  targets    session, rule, book (rule or control), key, night (N[session]), next_bars (W of the next session's
             bars), pair (the rule key a control key stands in for), entry (the session the bot bought it): the
             weights a phase decided, as fractions of the rule's own capital. These are the bot's own holdings, which
             follow the rule's transitions from the bot's first session on, never the rule's simulated book
  decisions  session, phase, rule, book, key, action (buy, sell, hold, renew, dropped), target, reason
  fills      session, phase, rule, book, key, side, weight, shares, price, price_source, cost
  positions  rule, book, key, weight, shares, entry_session, entry_price, pair
  marks      session, rule, book, equity, ret (the engine's daily net return in excess of cash), pnl, cost, held
  alerts     session, cause, severity, title, body, at: at most one per cause per session
  messages   session, phase, slot, title, body, at: each message is sent once
  sessions   session, clean (1 or 0), why: whether the session counts toward the ten clean sessions
  flags      name, value
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS phases (session TEXT, phase TEXT, status TEXT, attempts INTEGER DEFAULT 0, at TEXT,
    detail TEXT, PRIMARY KEY (session, phase));
CREATE TABLE IF NOT EXISTS targets (session TEXT, rule TEXT, book TEXT, key TEXT, night REAL, next_bars REAL,
    pair TEXT, entry TEXT, PRIMARY KEY (session, rule, book, key));
CREATE TABLE IF NOT EXISTS decisions (session TEXT, phase TEXT, rule TEXT, book TEXT, key TEXT, action TEXT,
    target REAL, reason TEXT, PRIMARY KEY (session, phase, rule, book, key));
CREATE TABLE IF NOT EXISTS fills (session TEXT, phase TEXT, rule TEXT, book TEXT, key TEXT, side TEXT, weight REAL,
    shares REAL, price REAL, price_source TEXT, cost REAL, PRIMARY KEY (session, phase, rule, book, key));
CREATE TABLE IF NOT EXISTS positions (rule TEXT, book TEXT, key TEXT, weight REAL, shares REAL, entry_session TEXT,
    entry_price REAL, pair TEXT, PRIMARY KEY (rule, book, key));
CREATE TABLE IF NOT EXISTS marks (session TEXT, rule TEXT, book TEXT, equity REAL, ret REAL, pnl REAL, cost REAL,
    held INTEGER, PRIMARY KEY (session, rule, book));
CREATE TABLE IF NOT EXISTS alerts (session TEXT, cause TEXT, severity TEXT, title TEXT, body TEXT, at TEXT,
    PRIMARY KEY (session, cause));
CREATE TABLE IF NOT EXISTS messages (session TEXT, phase TEXT, slot TEXT, title TEXT, body TEXT, at TEXT,
    PRIMARY KEY (session, phase, slot));
CREATE TABLE IF NOT EXISTS sessions (session TEXT PRIMARY KEY, clean INTEGER, why TEXT);
CREATE TABLE IF NOT EXISTS flags (name TEXT PRIMARY KEY, value TEXT);
"""
FINAL = ("DONE", "SKIPPED")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _day(session) -> str:
    return str(session)[:10]


class Ledger:
    def __init__(self, path: Path | str):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.con = sqlite3.connect(str(self.path))
        self.con.row_factory = sqlite3.Row
        self.con.executescript(SCHEMA)
        cols = {r["name"] for r in self.con.execute("PRAGMA table_info(targets)").fetchall()}
        if "entry" not in cols:                           # a ledger written before entry sessions were kept
            self.con.execute("ALTER TABLE targets ADD COLUMN entry TEXT")
        self.con.commit()

    def close(self) -> None:
        self.con.close()

    @contextmanager
    def tx(self):
        try:
            yield self.con
            self.con.commit()
        except BaseException:
            self.con.rollback()
            raise

    # ------------------------------------------------------------------ phases
    def phase(self, session, phase: str) -> dict | None:
        row = self.con.execute("SELECT * FROM phases WHERE session=? AND phase=?", (_day(session), phase)).fetchone()
        return dict(row) if row else None

    def phase_status(self, session, phase: str) -> str | None:
        p = self.phase(session, phase)
        return p["status"] if p else None

    def set_phase(self, session, phase: str, status: str, detail: dict | None = None, con=None) -> None:
        c = con or self.con
        old = self.phase(session, phase)
        attempts = (old["attempts"] if old else 0) + 1
        c.execute("INSERT OR REPLACE INTO phases VALUES (?, ?, ?, ?, ?, ?)",
                  (_day(session), phase, status, attempts, _now(), json.dumps(detail or {}, sort_keys=True, default=str)))
        if con is None:
            self.con.commit()

    def phases(self, limit: int = 40) -> list[dict]:
        rows = self.con.execute("SELECT * FROM phases ORDER BY session DESC, at DESC LIMIT ?", (limit,)).fetchall()
        return [dict(r) for r in rows]

    # ------------------------------------------------------------------ weights
    def put_targets(self, con, session, rule: str, book: str, rows: dict) -> None:
        """rows: key -> (night, next_bars, pair[, entry]). Replaces that session's targets for the rule and book."""
        con.execute("DELETE FROM targets WHERE session=? AND rule=? AND book=?", (_day(session), rule, book))
        con.executemany("INSERT INTO targets (session, rule, book, key, night, next_bars, pair, entry) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        [(_day(session), rule, book, k, float(v[0]), float(v[1]), v[2] if len(v) > 2 else None,
                          v[3] if len(v) > 3 else None) for k, v in rows.items()])

    def targets(self, session, rule: str, book: str) -> dict:
        """key -> (night, next_bars, pair). See entries() for the sessions they were bought."""
        rows = self.con.execute("SELECT key, night, next_bars, pair FROM targets WHERE session=? AND rule=? AND book=?",
                                (_day(session), rule, book)).fetchall()
        return {r["key"]: (r["night"], r["next_bars"], r["pair"]) for r in rows}

    def entries(self, session, rule: str, book: str) -> dict:
        rows = self.con.execute("SELECT key, entry FROM targets WHERE session=? AND rule=? AND book=?",
                                (_day(session), rule, book)).fetchall()
        return {r["key"]: r["entry"] for r in rows}

    def has_targets(self, session, rule: str, book: str) -> bool:
        return self.con.execute("SELECT 1 FROM phases WHERE session=? AND phase='DECIDE' AND status='DONE'",
                                (_day(session),)).fetchone() is not None

    def put_decisions(self, con, session, phase: str, rule: str, book: str, rows: list[tuple]) -> None:
        con.execute("DELETE FROM decisions WHERE session=? AND phase=? AND rule=? AND book=?",
                    (_day(session), phase, rule, book))
        con.executemany("INSERT INTO decisions VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        [(_day(session), phase, rule, book, *r) for r in rows])

    def decisions(self, session, rule: str | None = None) -> list[dict]:
        q = "SELECT * FROM decisions WHERE session=?" + (" AND rule=?" if rule else "") + " ORDER BY rule, book, key"
        return [dict(r) for r in self.con.execute(q, (_day(session), rule) if rule else (_day(session),)).fetchall()]

    # ------------------------------------------------------------------ fills, positions, marks
    def put_fills(self, con, session, phase: str, rule: str, book: str, rows: list[tuple]) -> None:
        con.execute("DELETE FROM fills WHERE session=? AND phase=? AND rule=? AND book=?", (_day(session), phase, rule, book))
        con.executemany("INSERT INTO fills VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        [(_day(session), phase, rule, book, *r) for r in rows])

    def fills(self, session, phase: str | None = None) -> list[dict]:
        q = "SELECT * FROM fills WHERE session=?" + (" AND phase=?" if phase else "") + " ORDER BY rule, book, key"
        return [dict(r) for r in self.con.execute(q, (_day(session), phase) if phase else (_day(session),)).fetchall()]

    def positions(self, rule: str, book: str) -> dict:
        rows = self.con.execute("SELECT * FROM positions WHERE rule=? AND book=?", (rule, book)).fetchall()
        return {r["key"]: dict(r) for r in rows}

    def set_positions(self, con, rule: str, book: str, rows: dict) -> None:
        con.execute("DELETE FROM positions WHERE rule=? AND book=?", (rule, book))
        con.executemany("INSERT INTO positions VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        [(rule, book, k, float(v["weight"]), float(v["shares"]), v["entry_session"],
                          float(v["entry_price"]), v.get("pair")) for k, v in rows.items()])

    def put_mark(self, con, session, rule: str, book: str, equity: float, ret: float, pnl: float, cost: float,
                 held: int) -> None:
        con.execute("INSERT OR REPLACE INTO marks VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (_day(session), rule, book, float(equity), float(ret), float(pnl), float(cost), int(held)))

    def mark(self, session, rule: str, book: str) -> dict | None:
        row = self.con.execute("SELECT * FROM marks WHERE session=? AND rule=? AND book=?",
                               (_day(session), rule, book)).fetchone()
        return dict(row) if row else None

    def marks_of(self, rule: str, book: str, until=None) -> list[dict]:
        q = "SELECT * FROM marks WHERE rule=? AND book=?" + (" AND session<=?" if until is not None else "")
        args = (rule, book, _day(until)) if until is not None else (rule, book)
        return [dict(r) for r in self.con.execute(q + " ORDER BY session", args).fetchall()]

    def last_mark(self, rule: str, book: str, before=None) -> dict | None:
        if before is None:
            row = self.con.execute("SELECT * FROM marks WHERE rule=? AND book=? ORDER BY session DESC LIMIT 1",
                                   (rule, book)).fetchone()
        else:
            row = self.con.execute("SELECT * FROM marks WHERE rule=? AND book=? AND session<? ORDER BY session DESC "
                                   "LIMIT 1", (rule, book, _day(before))).fetchone()
        return dict(row) if row else None

    # ------------------------------------------------------------------ alerts and messages
    def alert_once(self, session, cause: str, severity: str, title: str, body: str) -> bool:
        try:
            with self.tx() as con:
                con.execute("INSERT INTO alerts VALUES (?, ?, ?, ?, ?, ?)", (_day(session), cause, severity, title,
                                                                               body, _now()))
            return True
        except sqlite3.IntegrityError:
            return False

    def alerts(self, limit: int = 20) -> list[dict]:
        rows = self.con.execute("SELECT * FROM alerts ORDER BY at DESC LIMIT ?", (limit,)).fetchall()
        return [dict(r) for r in rows]

    def message_once(self, session, phase: str, slot: str, title: str, body: str) -> bool:
        try:
            with self.tx() as con:
                con.execute("INSERT INTO messages VALUES (?, ?, ?, ?, ?, ?)", (_day(session), phase, slot, title,
                                                                                 body, _now()))
            return True
        except sqlite3.IntegrityError:
            return False

    def messages(self, session=None) -> list[dict]:
        if session is None:
            rows = self.con.execute("SELECT * FROM messages ORDER BY at, session, phase, slot").fetchall()
        else:
            rows = self.con.execute("SELECT * FROM messages WHERE session=? ORDER BY rowid", (_day(session),)).fetchall()
        return [dict(r) for r in rows]

    # ------------------------------------------------------------------ clean sessions
    def set_session(self, session, clean: bool, why: list[str]) -> None:
        with self.tx() as con:
            con.execute("INSERT OR REPLACE INTO sessions VALUES (?, ?, ?)", (_day(session), int(bool(clean)),
                                                                             json.dumps(list(why))))

    def session_record(self, session) -> dict | None:
        row = self.con.execute("SELECT * FROM sessions WHERE session=?", (_day(session),)).fetchone()
        return {"session": row["session"], "clean": bool(row["clean"]), "why": json.loads(row["why"])} if row else None

    def clean_counts(self) -> dict:
        """Clean sessions in all, and in a row since the last session that was not clean (the count the owner's
        ten-session rule uses: it restarts after any session that is not clean)."""
        rows = self.con.execute("SELECT session, clean FROM sessions ORDER BY session").fetchall()
        run = 0
        for r in rows:
            run = run + 1 if r["clean"] else 0
        return {"sessions": len(rows), "clean": sum(r["clean"] for r in rows), "clean_in_a_row": run}

    # ------------------------------------------------------------------ flags
    def get_flag(self, name: str, default=None):
        row = self.con.execute("SELECT value FROM flags WHERE name=?", (name,)).fetchone()
        return json.loads(row["value"]) if row else default

    def set_flag(self, name: str, value) -> None:
        with self.tx() as con:
            con.execute("INSERT OR REPLACE INTO flags VALUES (?, ?)", (name, json.dumps(value, default=str)))

    def dump(self) -> dict:
        """Every table's rows except times (for idempotency tests)."""
        out = {}
        for table in ("phases", "targets", "decisions", "fills", "positions", "marks", "alerts", "messages", "sessions",
                      "flags"):
            rows = [dict(r) for r in self.con.execute(f"SELECT * FROM {table}").fetchall()]
            for r in rows:
                r.pop("at", None)
                if table == "phases":
                    r.pop("attempts", None)
            out[table] = sorted(rows, key=lambda r: json.dumps(r, sort_keys=True, default=str))
        return out
