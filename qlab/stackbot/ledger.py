"""The stack bot's ledger: var/stackbot/state.db (SQLite; BOT-SPEC section 12). PAPER only.

One writer, the run (it holds var/stackbot/lock). `status`, `pending` and `launch` open it read-only. SQLite's default
rollback journal is used, as in D09's and the options bot's ledgers, not WAL: a read-only open of a WAL database
creates its -wal and -shm files, and `status` must write nothing (BOT-BUILD-NOTES.md). A reader waits at most a few
seconds while a run commits.

Tables (dates are New York session dates, YYYY-MM-DD; money in dollars; weights signed fractions of a book's equity)
  meta           key, value: schema, card, card sha, fingerprint, start, first run, first trade, history_from, capital,
                 control seed, kill levels and their source sha, created at
  runs           id, pid, started, finished, session, steps, result, error
  sessions       one row per session from the first run on: decision day (monthly, weekly), data, book and decide
                 status, check status, clean (1, 0 or null), why not clean, attempts, last attempt, last error, booked
                 at, decided at, fund_wait (a run of the session found a fund input of its decision missing)
  decisions      id; unique (book, sleeve, decide): book (stack or control), sleeve, decide, trade, cash, choice (JSON)
  legs           (decision, side, key): beta, weight at gross 1, real key (control only)
  control_spells id: sleeve, side, real key, control key (null when dropped), start and end decide, eligible count
  control_rng    decide: the generator's state before and after that decision day's draws (JSON)
  held           (session, book, key): night and day weights (non-zero only)
  fills          (session, book, key): from, to, kind, official open, value, shares, rate, cost
  blocked        (session, book, key): why a queued change was not made in full, target, held
  marks          (session, book): the dollar items of BOT-SPEC 10.2 and the session's fractions
  positions      (session, book, key): weight, close, shares, value at the close
  events         (session, book, key, kind): dividends, splits and spin-offs of held keys (information)
  queued         (session, book, key): held H(t) and the target in force at t+1
  restatements   id: found, book, first session, booked and restated equity, adjustment, cause, detail, the excess
                 adjustment (without the T-bill part, for the kill-level measure), and the session whose booking
                 applied it (null while pending: a run that fails after the restatement leaves it for the next)
  stops          (key, book, last bar): kind (stopped or failed), found, weight
  inputs         decide: the stored decision inputs (path, sha256, first and last session, keys, bytes, kept)
  checks         id: session, kind (replay_exact, replay_stored, reconcile, engine, revision, vendor, share_basis),
                 result (ok, differs, error), detail
  data_days      session: keys wanted, keys with a bar, funds with a value, ^IRX's last row, sector files' last row,
                 the month list, when downloaded, the day file's sha256
  incidents      id; unique (session, cause): detail, at
  flags          name: value, at (kill level, notice, stage)
  path           (session, book): the path each booked session is compared with by the restatement check (10.6): its
                 fractions and weights as booked, replaced by the recomputed ones when a restatement covers it (the
                 booked rows themselves are never edited)
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path

SCHEMA_VERSION = "1"
SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS runs (id INTEGER PRIMARY KEY AUTOINCREMENT, pid INTEGER, started TEXT, finished TEXT,
    session TEXT, steps TEXT, result TEXT, error TEXT);
CREATE TABLE IF NOT EXISTS sessions (session TEXT PRIMARY KEY, monthly INTEGER DEFAULT 0, weekly INTEGER DEFAULT 0,
    first_run INTEGER DEFAULT 0, data_status TEXT, book_status TEXT, decide_status TEXT, decide_detail TEXT,
    decide_tries INTEGER DEFAULT 0, decide_error TEXT, check_status TEXT, clean INTEGER, why_not_clean TEXT, attempts INTEGER DEFAULT 0,
    last_attempt TEXT, last_error TEXT, booked_at TEXT, decided_at TEXT, problems TEXT, booked_by TEXT,
    fund_wait INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS decisions (id INTEGER PRIMARY KEY AUTOINCREMENT, book TEXT, sleeve TEXT, decide TEXT,
    trade TEXT, cash INTEGER, n_choice INTEGER, choice TEXT, first_run INTEGER, made_at TEXT, inputs_sha TEXT,
    UNIQUE (book, sleeve, decide));
CREATE TABLE IF NOT EXISTS legs (decision INTEGER, side TEXT, key TEXT, beta REAL, weight REAL, real_key TEXT,
    PRIMARY KEY (decision, side, key));
CREATE TABLE IF NOT EXISTS control_spells (id INTEGER PRIMARY KEY AUTOINCREMENT, sleeve TEXT, side TEXT, real_key TEXT,
    control_key TEXT, start_decide TEXT, end_decide TEXT, eligible INTEGER);
CREATE TABLE IF NOT EXISTS control_rng (decide TEXT PRIMARY KEY, state_before TEXT, state_after TEXT);
CREATE TABLE IF NOT EXISTS held (session TEXT, book TEXT, key TEXT, night REAL, day REAL,
    PRIMARY KEY (session, book, key));
CREATE TABLE IF NOT EXISTS fills (session TEXT, book TEXT, key TEXT, ticker TEXT, from_w REAL, to_w REAL, kind TEXT,
    open REAL, value REAL, shares REAL, rate_bps REAL, cost REAL, PRIMARY KEY (session, book, key));
CREATE TABLE IF NOT EXISTS blocked (session TEXT, book TEXT, key TEXT, why TEXT, target REAL, held REAL,
    PRIMARY KEY (session, book, key));
CREATE TABLE IF NOT EXISTS marks (session TEXT, book TEXT, e_prev REAL, adjustment REAL, positions_night REAL,
    interest REAL, borrow_fee REAL, bill_charge REAL, stop_cost REAL, e_open REAL, trading_cost REAL,
    positions_day REAL, e_close REAL, long_value REAL, short_value REAL, idle_cash REAL, short_proceeds REAL, cash REAL,
    rfn REAL, night_net REAL, day_net REAL, daily_net REAL, total_return REAL, n_long INTEGER, n_short INTEGER,
    gross REAL, first INTEGER, PRIMARY KEY (session, book));
CREATE TABLE IF NOT EXISTS positions (session TEXT, book TEXT, key TEXT, ticker TEXT, weight REAL, close REAL,
    shares REAL, value REAL, PRIMARY KEY (session, book, key));
CREATE TABLE IF NOT EXISTS events (session TEXT, book TEXT, key TEXT, kind TEXT, amount REAL, weight REAL,
    PRIMARY KEY (session, book, key, kind));
CREATE TABLE IF NOT EXISTS queued (session TEXT, book TEXT, key TEXT, held REAL, target REAL,
    PRIMARY KEY (session, book, key));
CREATE TABLE IF NOT EXISTS restatements (id INTEGER PRIMARY KEY AUTOINCREMENT, found TEXT, book TEXT,
    first_session TEXT, booked_equity REAL, restated_equity REAL, adjustment REAL, cause TEXT, detail TEXT,
    excess_adjustment REAL, applied TEXT);
CREATE TABLE IF NOT EXISTS stops (key TEXT, book TEXT, last_bar TEXT, kind TEXT, found TEXT, weight REAL,
    PRIMARY KEY (key, book, last_bar));
CREATE TABLE IF NOT EXISTS inputs (decide TEXT PRIMARY KEY, path TEXT, sha256 TEXT, content_sha TEXT, first TEXT,
    last TEXT, n_keys INTEGER, bytes INTEGER, kept INTEGER);
CREATE TABLE IF NOT EXISTS checks (id INTEGER PRIMARY KEY AUTOINCREMENT, session TEXT, kind TEXT, result TEXT,
    detail TEXT, at TEXT);
CREATE TABLE IF NOT EXISTS data_days (session TEXT PRIMARY KEY, keys_wanted INTEGER, keys_with_bar INTEGER,
    funds_with_bar INTEGER, irx_last TEXT, sector_last TEXT, top_month TEXT, downloaded_at TEXT, day_file_sha TEXT,
    detail TEXT);
CREATE TABLE IF NOT EXISTS incidents (id INTEGER PRIMARY KEY AUTOINCREMENT, session TEXT, cause TEXT, detail TEXT,
    at TEXT, UNIQUE (session, cause));
CREATE TABLE IF NOT EXISTS flags (name TEXT PRIMARY KEY, value TEXT, at TEXT);
CREATE TABLE IF NOT EXISTS path (session TEXT, book TEXT, night_net REAL, day_net REAL, rfn REAL, weights TEXT,
    found TEXT, PRIMARY KEY (session, book));
"""
ADDED_COLUMNS = (("sessions", "fund_wait", "INTEGER DEFAULT 0"), ("restatements", "excess_adjustment", "REAL"),
                 ("restatements", "applied", "TEXT"))
TABLES = ("meta", "runs", "sessions", "decisions", "legs", "control_spells", "control_rng", "held", "fills", "blocked",
          "marks", "positions", "events", "queued", "restatements", "stops", "inputs", "checks", "data_days",
          "incidents", "flags", "path")
# columns left out of dump(): wall-clock times and process ids, which differ between two identical runs
VOLATILE = {"runs": None, "checks": ("at",), "incidents": ("at",), "data_days": ("downloaded_at",)}


def _day(session) -> str:
    return str(session)[:10]


class Ledger:
    def __init__(self, path: Path | str, readonly: bool = False):
        """readonly: open an existing ledger for reading only (sqlite3.OperationalError when it does not exist)."""
        self.path = Path(path)
        self.readonly = readonly
        if readonly:
            if not self.path.exists():
                raise sqlite3.OperationalError(f"no ledger at {self.path}")
            self.con = sqlite3.connect(f"file:{self.path}?mode=ro", uri=True, timeout=5)
            self.con.row_factory = sqlite3.Row
            self.con.execute("SELECT 1 FROM meta LIMIT 1").fetchall()
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.con = sqlite3.connect(str(self.path), timeout=30)
        self.con.row_factory = sqlite3.Row
        self.con.executescript(SCHEMA)
        for table, column, kind in ADDED_COLUMNS:          # ledgers made before the column existed
            have = {r[1] for r in self.con.execute(f"PRAGMA table_info({table})").fetchall()}
            if column not in have:
                self.con.execute(f"ALTER TABLE {table} ADD COLUMN {column} {kind}")
        if self.con.execute("SELECT value FROM meta WHERE key='schema'").fetchone() is None:
            self.con.execute("INSERT INTO meta VALUES ('schema', ?)", (SCHEMA_VERSION,))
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

    def _rows(self, sql: str, args=()) -> list[dict]:
        return [dict(r) for r in self.con.execute(sql, args).fetchall()]

    # ------------------------------------------------------------------ meta and flags
    def meta(self) -> dict:
        return {r["key"]: r["value"] for r in self._rows("SELECT key, value FROM meta")}

    def set_meta(self, con, **values) -> None:
        for k, v in values.items():
            con.execute("INSERT OR REPLACE INTO meta VALUES (?, ?)", (k, None if v is None else str(v)))

    def flags(self) -> dict:
        return {r["name"]: r["value"] for r in self._rows("SELECT name, value FROM flags")}

    def set_flag(self, con, name: str, value, at: str) -> None:
        if value is None:
            con.execute("DELETE FROM flags WHERE name=?", (name,))
        else:
            con.execute("INSERT OR REPLACE INTO flags VALUES (?, ?, ?)", (name, str(value), at))

    # ------------------------------------------------------------------ sessions
    def session(self, s) -> dict | None:
        row = self.con.execute("SELECT * FROM sessions WHERE session=?", (_day(s),)).fetchone()
        return dict(row) if row else None

    def sessions(self) -> list[dict]:
        return self._rows("SELECT * FROM sessions ORDER BY session")

    def ensure_session(self, con, s, monthly: bool, weekly: bool, first_run: bool = False) -> None:
        con.execute("INSERT OR IGNORE INTO sessions (session, monthly, weekly, first_run, data_status, book_status, "
                    "decide_status, check_status) VALUES (?, ?, ?, ?, 'NONE', 'PENDING', 'NONE', 'PENDING')",
                    (_day(s), int(monthly), int(weekly), int(first_run)))
        if first_run:
            con.execute("UPDATE sessions SET first_run=1 WHERE session=?", (_day(s),))

    def update_session(self, con, s, **values) -> None:
        if not values:
            return
        cols = ", ".join(f"{k}=?" for k in values)
        con.execute(f"UPDATE sessions SET {cols} WHERE session=?", (*values.values(), _day(s)))

    # ------------------------------------------------------------------ decisions, legs, control
    def decisions(self, book: str | None = None) -> list[dict]:
        sql = "SELECT * FROM decisions" + (" WHERE book=?" if book else "") + " ORDER BY decide, sleeve"
        out = self._rows(sql, (book,) if book else ())
        legs = {}
        for r in self._rows("SELECT * FROM legs ORDER BY decision, side, key"):
            legs.setdefault(r["decision"], []).append(r)
        for d in out:
            d["choice"] = json.loads(d["choice"] or "[]")
            rows = legs.get(d["id"], [])
            d["long"] = sorted(r["key"] for r in rows if r["side"] == "long")
            d["short"] = sorted(r["key"] for r in rows if r["side"] == "short")
            d["legs"] = rows
        return out

    def decision(self, book: str, sleeve: str, decide) -> dict | None:
        for d in self.decisions(book):
            if d["sleeve"] == sleeve and d["decide"] == _day(decide):
                return d
        return None

    def spells(self, open_only: bool = False) -> list[dict]:
        sql = "SELECT * FROM control_spells" + (" WHERE end_decide IS NULL" if open_only else "") + " ORDER BY id"
        return self._rows(sql)

    def rng_states(self) -> dict:
        return {r["decide"]: (r["state_before"], r["state_after"]) for r in self._rows("SELECT * FROM control_rng")}

    # ------------------------------------------------------------------ books
    def marks(self, book: str) -> list[dict]:
        return self._rows("SELECT * FROM marks WHERE book=? ORDER BY session", (book,))

    def mark(self, s, book: str) -> dict | None:
        row = self.con.execute("SELECT * FROM marks WHERE session=? AND book=?", (_day(s), book)).fetchone()
        return dict(row) if row else None

    def held(self, book: str, s) -> dict:
        """{key: (night, day)} booked for the session."""
        return {r["key"]: (r["night"], r["day"]) for r in
                self._rows("SELECT key, night, day FROM held WHERE book=? AND session=?", (book, _day(s)))}

    def held_all(self, book: str) -> list[dict]:
        return self._rows("SELECT * FROM held WHERE book=? ORDER BY session, key", (book,))

    def fills(self, s, book: str) -> list[dict]:
        return self._rows("SELECT * FROM fills WHERE session=? AND book=? ORDER BY key", (_day(s), book))

    def blocked(self, s, book: str) -> list[dict]:
        return self._rows("SELECT * FROM blocked WHERE session=? AND book=? ORDER BY key", (_day(s), book))

    def positions(self, s, book: str) -> list[dict]:
        return self._rows("SELECT * FROM positions WHERE session=? AND book=? ORDER BY key", (_day(s), book))

    def queued(self, s, book: str) -> list[dict]:
        return self._rows("SELECT * FROM queued WHERE session=? AND book=? ORDER BY key", (_day(s), book))

    def events(self, s, book: str) -> list[dict]:
        return self._rows("SELECT * FROM events WHERE session=? AND book=? ORDER BY key, kind", (_day(s), book))

    def restatements(self) -> list[dict]:
        return self._rows("SELECT * FROM restatements ORDER BY id")

    def stops(self) -> list[dict]:
        return self._rows("SELECT * FROM stops ORDER BY last_bar, key, book")

    def inputs(self) -> list[dict]:
        return self._rows("SELECT * FROM inputs ORDER BY decide")

    def checks(self, s=None) -> list[dict]:
        if s is None:
            return self._rows("SELECT * FROM checks ORDER BY id")
        return self._rows("SELECT * FROM checks WHERE session=? ORDER BY id", (_day(s),))

    def add_check(self, con, s, kind: str, result: str, detail, at: str) -> None:
        con.execute("INSERT INTO checks (session, kind, result, detail, at) VALUES (?, ?, ?, ?, ?)",
                    (_day(s), kind, result, json.dumps(detail, sort_keys=True, default=str)[:20000], at))

    def data_day(self, s) -> dict | None:
        row = self.con.execute("SELECT * FROM data_days WHERE session=?", (_day(s),)).fetchone()
        return dict(row) if row else None

    def incidents(self) -> list[dict]:
        return self._rows("SELECT * FROM incidents ORDER BY id")

    def incident(self, con, s, cause: str, detail, at: str) -> bool:
        """At most one per cause per session; True when this one is new. A detail too long to keep whole is cut inside
        an object that is still JSON, with its `text` whole: the line reads that back."""
        text = json.dumps(detail, sort_keys=True, default=str)
        if len(text) > 4000:
            text = json.dumps({"text": detail.get("text") if isinstance(detail, dict) else None, "cut": text[:3000]})
        cur = con.execute("INSERT OR IGNORE INTO incidents (session, cause, detail, at) VALUES (?, ?, ?, ?)",
                          (_day(s), cause, text, at))
        return cur.rowcount > 0

    def accepted(self, book: str) -> dict:
        """{session: {"night_net", "day_net", "rfn", "weights": {key: [night, day]}}} of a book's accepted path."""
        out = {}
        for r in self._rows("SELECT * FROM path WHERE book=? ORDER BY session", (book,)):
            out[r["session"]] = {"night_net": r["night_net"], "day_net": r["day_net"], "rfn": r["rfn"],
                                 "weights": json.loads(r["weights"] or "{}")}
        return out

    def set_accepted(self, con, s, book: str, night_net, day_net, rfn, weights: dict, found) -> None:
        con.execute("INSERT OR REPLACE INTO path VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (_day(s), book, night_net, day_net, rfn, json.dumps(weights, sort_keys=True), _day(found)))

    def runs(self, limit: int = 3) -> list[dict]:
        return self._rows("SELECT * FROM runs ORDER BY id DESC LIMIT ?", (limit,))

    # ------------------------------------------------------------------ counts and the whole
    def clean_counts(self) -> dict:
        """{"in_a_row", "clean", "judged", "sessions"}: clean sessions in a row (back from the latest verdict), clean
        sessions in all, sessions with a verdict, and sessions since the first run."""
        rows = self._rows("SELECT session, clean FROM sessions ORDER BY session")
        judged = [r for r in rows if r["clean"] is not None]
        row = 0
        for r in reversed(judged):
            if r["clean"] != 1:
                break
            row += 1
        return {"in_a_row": row, "clean": sum(1 for r in judged if r["clean"] == 1), "judged": len(judged),
                "sessions": len(rows)}

    def dump(self) -> dict:
        """Every table's rows (sorted), without wall-clock times and process ids: two identical runs dump alike."""
        out = {}
        for t in TABLES:
            if t in VOLATILE and VOLATILE[t] is None:
                continue
            drop = set(VOLATILE.get(t) or ())
            rows = []
            for r in self._rows(f"SELECT * FROM {t}"):
                rows.append({k: v for k, v in r.items() if k not in drop and not (t in ("checks", "incidents")
                                                                                and k == "id")})
            out[t] = sorted(rows, key=lambda r: json.dumps(r, sort_keys=True, default=str))
        return out
