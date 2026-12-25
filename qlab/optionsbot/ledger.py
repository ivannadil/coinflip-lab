"""The options bot's ledger: var/optionsbot/state.db (SQLite). Paper only.

Every change to a book's cash, put or shares is an event, written in the same transaction as its phase's status. A
book's state at any moment is the fold of its events in time order (session, then the phase's place in the day,
then the event's place in the phase), so a decision made while an earlier session's bookkeeping was still waiting
(the Mac asleep) and that bookkeeping run afterwards still add up in the right order.

Tables
  phases       session, phase, status (DONE, SKIPPED, RETRY), attempts, at, detail
  events       session, ord (the phase's place: OPEN_BOOK 0, DECIDE 1, CLOSE_BOOK 2, CHECK 3), phase, book, seq, kind,
               cash (the signed change to the book's cash), data. Kinds:
                 sale, buy, fee_buy, fee_sale (DECIDE: the day's fees split between the buy-back and the sale),
                 expired, assigned (CLOSE_BOOK), shares_sold (OPEN_BOOK), interest, dividend, control_trade
  decisions    session, book, spec, state (the effective state decide was given), decision (what it returned)
  inputs       session, file, sha256, moment: the decision's stored inputs (var/optionsbot/inputs/<day>.json.gz)
  marks        session, book, value, ret, excess (ret less the night's cash rate), cash, shares, mark (the open put's
               mid at the close), carried (1: no usable quote, the last mark kept), close (SPY's official close), symbol
  boundaries   book, session, book_value, control_value, detail: the cycle boundaries (decisions with the book all cash)
  cycles       book, start, end, book_ret, control_ret, lead, cost, detail
  fill_checks  session, book, symbol, side, price, result (pass, fail, unchecked, error), low, high, trades
  checkpoints  card, number, session, t, cycles, agreement, result, detail
  prices       key, value: SPY prices read after a decision (bar closes, official opens and closes), read once
  alerts       session, cause, severity, title, body, at: at most one per cause per session
  messages     session, phase, slot, title, body, at: each message is sent once
  sessions     session, clean (1 or 0), why
  flags        name, value
  incidents    session, cause, what, detail, at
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
CREATE TABLE IF NOT EXISTS events (session TEXT, ord INTEGER, phase TEXT, book TEXT, seq INTEGER, kind TEXT, cash REAL,
    data TEXT, PRIMARY KEY (session, ord, book, seq));
CREATE INDEX IF NOT EXISTS events_book ON events (book, session, ord, seq);
CREATE TABLE IF NOT EXISTS decisions (session TEXT, book TEXT, spec TEXT, state TEXT, decision TEXT,
    PRIMARY KEY (session, book));
CREATE TABLE IF NOT EXISTS inputs (session TEXT PRIMARY KEY, file TEXT, sha256 TEXT, moment TEXT, at TEXT);
CREATE TABLE IF NOT EXISTS marks (session TEXT, book TEXT, value REAL, ret REAL, excess REAL, cash REAL, shares REAL,
    mark REAL, carried INTEGER, close REAL, symbol TEXT, PRIMARY KEY (session, book));
CREATE TABLE IF NOT EXISTS boundaries (book TEXT, session TEXT, book_value REAL, control_value REAL, detail TEXT,
    PRIMARY KEY (book, session));
CREATE TABLE IF NOT EXISTS cycles (book TEXT, start TEXT, end TEXT, book_ret REAL, control_ret REAL, lead REAL,
    cost REAL, detail TEXT, PRIMARY KEY (book, end));
CREATE TABLE IF NOT EXISTS fill_checks (session TEXT, book TEXT, symbol TEXT, side TEXT, price REAL, result TEXT,
    low REAL, high REAL, trades INTEGER, PRIMARY KEY (session, book, symbol, side));
CREATE TABLE IF NOT EXISTS checkpoints (card TEXT, number INTEGER, session TEXT, t REAL, cycles INTEGER,
    agreement INTEGER, result TEXT, detail TEXT, PRIMARY KEY (card, number));
CREATE TABLE IF NOT EXISTS prices (key TEXT PRIMARY KEY, value REAL);
CREATE TABLE IF NOT EXISTS alerts (session TEXT, cause TEXT, severity TEXT, title TEXT, body TEXT, at TEXT,
    PRIMARY KEY (session, cause));
CREATE TABLE IF NOT EXISTS messages (session TEXT, phase TEXT, slot TEXT, title TEXT, body TEXT, at TEXT,
    PRIMARY KEY (session, phase, slot));
CREATE TABLE IF NOT EXISTS sessions (session TEXT PRIMARY KEY, clean INTEGER, why TEXT);
CREATE TABLE IF NOT EXISTS flags (name TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS incidents (session TEXT, cause TEXT, what TEXT, detail TEXT, at TEXT,
    PRIMARY KEY (session, cause));
"""
TABLES = ("phases", "events", "decisions", "inputs", "marks", "boundaries", "cycles", "fill_checks", "checkpoints",
          "prices", "alerts", "messages", "sessions", "flags", "incidents")
FINAL = ("DONE", "SKIPPED")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _day(session) -> str:
    return str(session)[:10]


class Ledger:
    def __init__(self, path: Path | str, readonly: bool = False):
        """readonly: open an existing ledger for reading only (the fund tick's look at what is due)."""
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
        out: dict = {}
        for r in self.con.execute("SELECT session, phase FROM phases WHERE status IN ('DONE', 'SKIPPED')").fetchall():
            out.setdefault(r["session"], set()).add(r["phase"])
        return out

    # ------------------------------------------------------------------ events
    def add_events(self, con, session, ord_: int, phase: str, book: str, rows: list[tuple]) -> None:
        """rows: (kind, cash, data). Appended after the book's events already in this phase."""
        start = con.execute("SELECT COALESCE(MAX(seq) + 1, 0) FROM events WHERE session=? AND ord=? AND book=?",
                            (_day(session), int(ord_), book)).fetchone()[0]
        con.executemany("INSERT INTO events VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        [(_day(session), int(ord_), phase, book, start + i, kind, float(cash),
                          json.dumps(data or {}, sort_keys=True, default=str))
                         for i, (kind, cash, data) in enumerate(rows)])

    def events(self, book: str | None = None, session=None, until: tuple | None = None, inclusive: bool = False
               ) -> list[dict]:
        """A book's events in time order. until = (session, ord): only those before it (or up to its end, with
        `inclusive`)."""
        q, args = "SELECT * FROM events WHERE 1=1", []
        if book is not None:
            q += " AND book=?"
            args.append(book)
        if session is not None:
            q += " AND session=?"
            args.append(_day(session))
        if until is not None:
            s, o = _day(until[0]), int(until[1])
            q += " AND (session<? OR (session=? AND ord" + ("<=" if inclusive else "<") + "?))"
            args += [s, s, o]
        rows = self.con.execute(q + " ORDER BY session, ord, seq, book", args).fetchall()
        return [{**dict(r), "data": json.loads(r["data"] or "{}")} for r in rows]

    # ------------------------------------------------------------------ decisions and inputs
    def put_decision(self, con, session, book: str, spec: dict, state: dict, decision: dict) -> None:
        con.execute("INSERT OR REPLACE INTO decisions VALUES (?, ?, ?, ?, ?)",
                    (_day(session), book, json.dumps(spec, sort_keys=True, default=str),
                     json.dumps(state, sort_keys=True, default=str), json.dumps(decision, sort_keys=True, default=str)))

    def decision(self, session, book: str) -> dict | None:
        row = self.con.execute("SELECT * FROM decisions WHERE session=? AND book=?", (_day(session), book)).fetchone()
        if row is None:
            return None
        return {"session": row["session"], "book": row["book"], "spec": json.loads(row["spec"]),
                "state": json.loads(row["state"]), "decision": json.loads(row["decision"])}

    def decisions(self, session) -> list[dict]:
        rows = self.con.execute("SELECT book FROM decisions WHERE session=? ORDER BY book", (_day(session),)).fetchall()
        return [self.decision(session, r["book"]) for r in rows]

    def put_inputs(self, con, session, file: str, sha256: str, moment: str) -> None:
        con.execute("INSERT OR REPLACE INTO inputs VALUES (?, ?, ?, ?, ?)", (_day(session), file, sha256, moment, _now()))

    def inputs(self, session) -> dict | None:
        row = self.con.execute("SELECT * FROM inputs WHERE session=?", (_day(session),)).fetchone()
        return dict(row) if row else None

    # ------------------------------------------------------------------ marks, boundaries, cycles
    def put_mark(self, con, session, book: str, value: float, ret: float, excess: float, cash: float, shares: float,
                 mark, carried: bool, close: float, symbol: str | None = None) -> None:
        con.execute("INSERT OR REPLACE INTO marks VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (_day(session), book, float(value), float(ret), float(excess), float(cash), float(shares),
                     None if mark is None else float(mark), int(bool(carried)), float(close), symbol))

    def mark(self, session, book: str) -> dict | None:
        row = self.con.execute("SELECT * FROM marks WHERE session=? AND book=?", (_day(session), book)).fetchone()
        return dict(row) if row else None

    def shift_marks(self, con, book: str, session, amount: float) -> int:
        """A late credit as of `session` (a dividend booked after that session's close): every daily value and cash of
        `book` from `session` on is raised by `amount`, and the daily returns from `session` on are worked out again
        (each keeps its night's cash rate). Returns the rows changed."""
        rows = con.execute("SELECT * FROM marks WHERE book=? AND session>=? ORDER BY session",
                           (book, _day(session))).fetchall()
        before = con.execute("SELECT value FROM marks WHERE book=? AND session<? ORDER BY session DESC LIMIT 1",
                             (book, _day(session))).fetchone()
        prev = float(before["value"]) if before else None
        for r in rows:
            old_value, new_value = float(r["value"]), float(r["value"]) + float(amount)
            night = float(r["ret"]) - float(r["excess"])
            ret = new_value / prev - 1.0 if prev is not None else (1.0 + float(r["ret"])) * new_value / old_value - 1.0
            con.execute("UPDATE marks SET value=?, cash=?, ret=?, excess=? WHERE session=? AND book=?",
                        (new_value, float(r["cash"]) + float(amount), ret, ret - night, r["session"], book))
            prev = new_value
        return len(rows)

    def shift_boundaries(self, con, book: str, session, amount: float, control_amount: float) -> int:
        """The same late credit in `book`'s cycles: every boundary from `session` on is raised (the book's side by
        `amount`, its control's by `control_amount`), and each cycle that ends there is worked out again from its two
        boundaries. Returns the cycles changed."""
        day = _day(session)
        con.execute("UPDATE boundaries SET book_value=book_value+?, control_value=control_value+? "
                    "WHERE book=? AND session>=?", (float(amount), float(control_amount), book, day))
        rows = con.execute("SELECT * FROM cycles WHERE book=? AND end>=? ORDER BY end", (book, day)).fetchall()
        for r in rows:
            a, b = (con.execute("SELECT book_value, control_value FROM boundaries WHERE book=? AND session=?",
                                (book, r[k])).fetchone() for k in ("start", "end"))
            book_ret = b["book_value"] / a["book_value"] - 1.0
            control_ret = b["control_value"] / a["control_value"] - 1.0
            detail = {**json.loads(r["detail"] or "{}"), "start_values": [a["book_value"], a["control_value"]],
                      "end_values": [b["book_value"], b["control_value"]]}
            self.put_cycle(con, book, r["start"], r["end"], book_ret, control_ret, book_ret - control_ret, r["cost"],
                           detail)
        return len(rows)

    def closes(self) -> dict:
        """SPY's official closes the bot has read: session -> close."""
        rows = self.con.execute("SELECT key, value FROM prices WHERE key LIKE 'close:%' AND value IS NOT NULL "
                                "ORDER BY key").fetchall()
        return {r["key"][6:]: float(r["value"]) for r in rows}

    def marks_of(self, book: str, until=None) -> list[dict]:
        q = "SELECT * FROM marks WHERE book=?" + (" AND session<=?" if until is not None else "") + " ORDER BY session"
        args = (book, _day(until)) if until is not None else (book,)
        return [dict(r) for r in self.con.execute(q, args).fetchall()]

    def last_mark(self, book: str, before=None) -> dict | None:
        if before is None:
            row = self.con.execute("SELECT * FROM marks WHERE book=? ORDER BY session DESC LIMIT 1", (book,)).fetchone()
        else:
            row = self.con.execute("SELECT * FROM marks WHERE book=? AND session<? ORDER BY session DESC LIMIT 1",
                                   (book, _day(before))).fetchone()
        return dict(row) if row else None

    def put_boundary(self, con, book: str, session, book_value: float, control_value: float, detail: dict) -> None:
        con.execute("INSERT OR REPLACE INTO boundaries VALUES (?, ?, ?, ?, ?)",
                    (book, _day(session), float(book_value), float(control_value),
                     json.dumps(detail, sort_keys=True, default=str)))

    def last_boundary(self, book: str, before) -> dict | None:
        row = self.con.execute("SELECT * FROM boundaries WHERE book=? AND session<? ORDER BY session DESC LIMIT 1",
                               (book, _day(before))).fetchone()
        return {**dict(row), "detail": json.loads(row["detail"] or "{}")} if row else None

    def put_cycle(self, con, book: str, start, end, book_ret: float, control_ret: float, lead: float, cost,
                  detail: dict) -> None:
        con.execute("INSERT OR REPLACE INTO cycles VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (book, _day(start), _day(end), float(book_ret), float(control_ret), float(lead),
                     None if cost is None else float(cost), json.dumps(detail, sort_keys=True, default=str)))

    def cycles(self, book: str, until=None) -> list[dict]:
        q = "SELECT * FROM cycles WHERE book=?" + (" AND end<=?" if until is not None else "") + " ORDER BY end"
        args = (book, _day(until)) if until is not None else (book,)
        return [{**dict(r), "detail": json.loads(r["detail"] or "{}")} for r in self.con.execute(q, args).fetchall()]

    # ------------------------------------------------------------------ fill checks and checkpoints
    def put_fill_check(self, con, session, book: str, symbol: str, side: str, price: float, result: str, low, high,
                       trades: int) -> None:
        con.execute("INSERT OR REPLACE INTO fill_checks VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (_day(session), book, symbol, side, float(price), result, low, high, int(trades)))

    def fill_checks(self, book: str | None = None, session=None) -> list[dict]:
        q, args = "SELECT * FROM fill_checks WHERE 1=1", []
        if book is not None:
            q += " AND book=?"
            args.append(book)
        if session is not None:
            q += " AND session=?"
            args.append(_day(session))
        return [dict(r) for r in self.con.execute(q + " ORDER BY session, book, symbol, side", args).fetchall()]

    def put_checkpoint(self, con, card: str, number: int, session, t, cycles: int, agreement: bool, result: str,
                       detail: dict) -> None:
        con.execute("INSERT OR REPLACE INTO checkpoints VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (card, int(number), _day(session), None if t is None else float(t), int(cycles), int(bool(agreement)),
                     result, json.dumps(detail, sort_keys=True, default=str)))

    def checkpoints(self, card: str | None = None) -> list[dict]:
        q = "SELECT * FROM checkpoints" + (" WHERE card=?" if card else "") + " ORDER BY card, number"
        rows = self.con.execute(q, (card,) if card else ()).fetchall()
        return [{**dict(r), "detail": json.loads(r["detail"] or "{}")} for r in rows]

    # ------------------------------------------------------------------ prices read once
    def price(self, key: str):
        """(True, value) when `key` was read before (value may be None: read, and there was none); else (False, None)."""
        row = self.con.execute("SELECT value FROM prices WHERE key=?", (key,)).fetchone()
        return (True, row["value"]) if row else (False, None)

    def prices(self, prefix: str) -> dict:
        """Every price read so far whose key starts with `prefix`: key -> value (None: read, and there was none)."""
        rows = self.con.execute("SELECT key, value FROM prices WHERE substr(key, 1, ?)=? ORDER BY key",
                                (len(prefix), prefix)).fetchall()
        return {r["key"]: r["value"] for r in rows}

    def put_price(self, key: str, value) -> None:
        if self.readonly:
            return
        with self.tx() as con:
            con.execute("INSERT OR REPLACE INTO prices VALUES (?, ?)", (key, None if value is None else float(value)))

    # ------------------------------------------------------------------ alerts and messages
    def alert_once(self, session, cause: str, severity: str, title: str, body: str) -> bool:
        try:
            with self.tx() as con:
                con.execute("INSERT INTO alerts VALUES (?, ?, ?, ?, ?, ?)", (_day(session), cause, severity, title,
                                                                               body, _now()))
            return True
        except sqlite3.IntegrityError:
            return False

    def alerts(self, session=None, limit: int | None = None) -> list[dict]:
        q, args = "SELECT * FROM alerts", ()
        if session is not None:
            q, args = q + " WHERE session=?", (_day(session),)
        q += " ORDER BY at DESC, session DESC, cause" if limit else " ORDER BY session, at, cause"
        if limit:
            q += f" LIMIT {int(limit)}"
        return [dict(r) for r in self.con.execute(q, args).fetchall()]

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
    def session_record(self, session) -> dict | None:
        row = self.con.execute("SELECT * FROM sessions WHERE session=?", (_day(session),)).fetchone()
        return {"session": row["session"], "clean": bool(row["clean"]), "why": json.loads(row["why"])} if row else None

    def not_clean(self, session, why: list[str], con=None) -> None:
        """Add reasons the session is not clean (they are kept; a session never becomes clean again)."""
        why = [str(w) for w in why if w]
        if not why:
            return
        rec = self.session_record(session)
        old = list(rec["why"]) if rec else []
        new = old + [w for w in why if w not in old]
        c = con or self.con
        c.execute("INSERT OR REPLACE INTO sessions VALUES (?, ?, ?)", (_day(session), 0, json.dumps(new)))
        if con is None:
            self.con.commit()

    def ensure_session(self, session, con=None) -> None:
        """A session with no reason against it is clean."""
        c = con or self.con
        c.execute("INSERT OR IGNORE INTO sessions VALUES (?, ?, ?)", (_day(session), 1, "[]"))
        if con is None:
            self.con.commit()

    def clean_counts(self) -> dict:
        rows = self.con.execute("SELECT session, clean FROM sessions ORDER BY session").fetchall()
        run = 0
        for r in rows:
            run = run + 1 if r["clean"] else 0
        return {"sessions": len(rows), "clean": sum(r["clean"] for r in rows), "clean_in_a_row": run}

    # ------------------------------------------------------------------ incidents and flags
    def incident(self, session, cause: str, what: str, detail=None) -> bool:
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

    def get_flag(self, name: str, default=None):
        row = self.con.execute("SELECT value FROM flags WHERE name=?", (name,)).fetchone()
        return json.loads(row["value"]) if row else default

    def set_flag(self, name: str, value, con=None) -> None:
        """With `con`, inside the caller's transaction (it commits with the caller's other writes)."""
        if con is not None:
            con.execute("INSERT OR REPLACE INTO flags VALUES (?, ?)", (name, json.dumps(value, default=str)))
            return
        with self.tx() as c:
            c.execute("INSERT OR REPLACE INTO flags VALUES (?, ?)", (name, json.dumps(value, default=str)))

    def flags(self, prefix: str = "") -> dict:
        rows = self.con.execute("SELECT * FROM flags WHERE name LIKE ? ORDER BY name", (prefix + "%",)).fetchall()
        return {r["name"]: json.loads(r["value"]) for r in rows}

    def dump(self) -> dict:
        """Every table's rows except times (for idempotency tests)."""
        out = {}
        for table in TABLES:
            rows = [dict(r) for r in self.con.execute(f"SELECT * FROM {table}").fetchall()]
            for r in rows:
                r.pop("at", None)
                if table == "phases":
                    r.pop("attempts", None)
            out[table] = sorted(rows, key=lambda r: json.dumps(r, sort_keys=True, default=str))
        return out
