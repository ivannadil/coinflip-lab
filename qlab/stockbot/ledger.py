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
  marks      session, rule, book, equity, ret (the engine's daily net return in excess of cash), pnl, cost, held,
             cash (the cash rate's accrual that session: equity grows by ret + cash, the pretend account's interest)
  alerts     session, cause, severity, title, body, at: at most one per cause per session
  messages   session, phase, slot, title, body, at: each message is sent once
  sessions   session, clean (1 or 0), why: whether the session counts toward the ten clean sessions
  flags      name, value
  costs      session, rule, book, key, side, measured_half_bps, model_half_bps: the quoted half-spread at 15:30 of
             each stock traded that session (stop rule F's cost check), against the cost model's
  incidents  session, cause, what, detail, at: things that went wrong, for the improvement bank (research/bank)
  stage_events  id, at, to_stage, effective_session, cause, owner_yes, owner_words, clean_in_a_row, clean, sessions,
             last_booked_session, detail, prev_sha, sha: the stage, shadow or paper (qlab.stockbot.stage), append-only
             and chained by hashes; the flag stage_head holds the last row's id and sha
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
CREATE TABLE IF NOT EXISTS costs (session TEXT, rule TEXT, book TEXT, key TEXT, side TEXT, measured_half_bps REAL,
    model_half_bps REAL, PRIMARY KEY (session, rule, book, key, side));
CREATE TABLE IF NOT EXISTS incidents (session TEXT, cause TEXT, what TEXT, detail TEXT, at TEXT,
    PRIMARY KEY (session, cause));
CREATE TABLE IF NOT EXISTS stage_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    at TEXT NOT NULL,
    to_stage TEXT NOT NULL,
    effective_session TEXT NOT NULL,
    cause TEXT NOT NULL,
    owner_yes INTEGER NOT NULL,
    owner_words TEXT NOT NULL,
    clean_in_a_row INTEGER NOT NULL,
    clean INTEGER NOT NULL,
    sessions INTEGER NOT NULL,
    last_booked_session TEXT,
    detail TEXT NOT NULL,
    prev_sha TEXT NOT NULL,
    sha TEXT NOT NULL);
"""
FINAL = ("DONE", "SKIPPED")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _day(session) -> str:
    return str(session)[:10]


def price_or_none(x) -> float | None:
    """A price, or None (stored as NULL) where there is none: a stock with no official close that day."""
    return float(x) if x is not None and float(x) > 0 else None


class Ledger:
    def __init__(self, path: Path | str, readonly: bool = False):
        """readonly: open an existing ledger for reading only (the fund tick's look at what is due), never creating or
        changing it."""
        self.path = Path(path)
        self.readonly = readonly
        if readonly:
            self.con = sqlite3.connect(f"file:{self.path}?mode=ro", uri=True, timeout=10)
            self.con.row_factory = sqlite3.Row
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.con = sqlite3.connect(str(self.path), timeout=30)
        self.con.row_factory = sqlite3.Row
        self.con.executescript(SCHEMA)
        cols = {r["name"] for r in self.con.execute("PRAGMA table_info(targets)").fetchall()}
        if "entry" not in cols:                           # a ledger written before entry sessions were kept
            self.con.execute("ALTER TABLE targets ADD COLUMN entry TEXT")
        cols = {r["name"] for r in self.con.execute("PRAGMA table_info(marks)").fetchall()}
        if "cash" not in cols:                            # a ledger written before the cash accrual was kept: 0
            self.con.execute("ALTER TABLE marks ADD COLUMN cash REAL DEFAULT 0")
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

    def final_phases(self) -> dict:
        """session -> the set of its phases that are final (DONE or SKIPPED)."""
        out: dict = {}
        for r in self.con.execute("SELECT session, phase FROM phases WHERE status IN ('DONE', 'SKIPPED')").fetchall():
            out.setdefault(r["session"], set()).add(r["phase"])
        return out

    def last_decided_before(self, session) -> str | None:
        """The last session before `session` whose decision is final (DONE or SKIPPED), or None."""
        row = self.con.execute("SELECT session FROM phases WHERE phase='DECIDE' AND status IN ('DONE', 'SKIPPED') AND "
                               "session<? ORDER BY session DESC LIMIT 1", (_day(session),)).fetchone()
        return row["session"] if row else None

    def decide_statuses(self, first, last) -> dict:
        """session -> (status, detail) of the decisions from `first` to `last` (inclusive)."""
        rows = self.con.execute("SELECT session, status, detail FROM phases WHERE phase='DECIDE' AND session>=? AND "
                                "session<=?", (_day(first), _day(last))).fetchall()
        return {r["session"]: (r["status"], json.loads(r["detail"] or "{}")) for r in rows}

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
        """A position bought at a close that has no official price keeps no entry price (NULL)."""
        con.execute("DELETE FROM positions WHERE rule=? AND book=?", (rule, book))
        con.executemany("INSERT INTO positions VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        [(rule, book, k, float(v["weight"]), float(v["shares"]), v["entry_session"],
                          price_or_none(v["entry_price"]), v.get("pair")) for k, v in rows.items()])

    def put_mark(self, con, session, rule: str, book: str, equity: float, ret: float, pnl: float, cost: float,
                 held: int, cash: float = 0.0) -> None:
        con.execute("INSERT OR REPLACE INTO marks (session, rule, book, equity, ret, pnl, cost, held, cash) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (_day(session), rule, book, float(equity), float(ret), float(pnl), float(cost), int(held),
                     float(cash)))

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
    def set_session(self, session, clean: bool, why: list[str], con=None) -> None:
        """With `con`, inside the caller's transaction (so a phase and its session record commit together)."""
        if con is not None:
            con.execute("INSERT OR REPLACE INTO sessions VALUES (?, ?, ?)", (_day(session), int(bool(clean)),
                                                                             json.dumps(list(why))))
            return
        with self.tx() as c:
            c.execute("INSERT OR REPLACE INTO sessions VALUES (?, ?, ?)", (_day(session), int(bool(clean)),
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

    # ------------------------------------------------------------------ costs (stop rule F) and incidents (the bank)
    def put_costs(self, con, session, rule: str, rows: list[tuple]) -> None:
        """rows: (rule, book, key, side, measured_half_bps, model_half_bps), replacing that session's rows of `rule`."""
        con.execute("DELETE FROM costs WHERE session=? AND rule=?", (_day(session), rule))
        con.executemany("INSERT OR REPLACE INTO costs VALUES (?, ?, ?, ?, ?, ?, ?)",
                        [(_day(session), *r) for r in rows])

    def costs_of(self, rule: str, book: str = "rule") -> list[dict]:
        rows = self.con.execute("SELECT * FROM costs WHERE rule=? AND book=? ORDER BY session, key", (rule, book))
        return [dict(r) for r in rows.fetchall()]

    def incident(self, session, cause: str, what: str, detail=None) -> bool:
        """Record something that went wrong, once per cause and session (the bank triages it later)."""
        try:
            with self.tx() as con:
                con.execute("INSERT INTO incidents VALUES (?, ?, ?, ?, ?)",
                            (_day(session), cause, what, json.dumps(detail or {}, sort_keys=True, default=str), _now()))
            return True
        except sqlite3.IntegrityError:
            return False

    def incidents(self, since=None) -> list[dict]:
        q = "SELECT * FROM incidents" + (" WHERE session>=?" if since else "") + " ORDER BY session, cause"
        rows = self.con.execute(q, (_day(since),) if since else ()).fetchall()
        return [{**dict(r), "detail": json.loads(r["detail"] or "{}")} for r in rows]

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
                      "flags", "costs", "incidents", "stage_events"):
            try:
                rows = [dict(r) for r in self.con.execute(f"SELECT * FROM {table}").fetchall()]
            except sqlite3.OperationalError:
                if table != "stage_events":       # an older ledger opened read-only has no stage record yet
                    raise
                rows = []
            for r in rows:
                r.pop("at", None)
                if table == "phases":
                    r.pop("attempts", None)
            out[table] = sorted(rows, key=lambda r: json.dumps(r, sort_keys=True, default=str))
        return out
