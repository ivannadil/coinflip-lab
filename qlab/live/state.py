"""Persistent state for the session state machine (same SQLite file as the paper book).

phases     one row per (session, phase): what ran, what was skipped, and why.
decisions  every weight a bot asked for, with the price it was sized on.
parity     end-of-day re-computation of those decisions on final data.
bot_risk   the drawdown ladder's verdict for each bot.
flags      account-wide switches (portfolio drawdown review).
mirror     orders copied to the optional paper broker.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

PHASES = ("PRE_OPEN", "POST_OPEN", "PRE_CLOSE", "POST_CLOSE")
FINAL = ("DONE", "SKIPPED", "FAILED")

SCHEMA = """
CREATE TABLE IF NOT EXISTS phases (session TEXT, phase TEXT, status TEXT, attempts INTEGER DEFAULT 0, at TEXT,
    detail TEXT, PRIMARY KEY (session, phase));
CREATE TABLE IF NOT EXISTS decisions (id INTEGER PRIMARY KEY AUTOINCREMENT, session TEXT, phase TEXT, bot_id TEXT,
    stage TEXT, symbol TEXT, segment TEXT, target_session TEXT, strategy_weight REAL, effective_weight REAL,
    in_force_weight REAL, ref_price REAL, proxy INTEGER DEFAULT 0, action TEXT, order_id TEXT, note TEXT, at TEXT,
    UNIQUE (session, phase, bot_id, symbol));
CREATE TABLE IF NOT EXISTS parity (session TEXT, bot_id TEXT, symbol TEXT, segment TEXT, decided REAL,
    recomputed REAL, matched INTEGER, proxy_bps REAL, PRIMARY KEY (session, bot_id, symbol, segment));
CREATE TABLE IF NOT EXISTS bot_risk (bot_id TEXT PRIMARY KEY, state TEXT, size_mult REAL, suspended INTEGER,
    dd REAL, reason TEXT, at TEXT);
CREATE TABLE IF NOT EXISTS flags (key TEXT PRIMARY KEY, value TEXT, at TEXT);
CREATE TABLE IF NOT EXISTS mirror (client_order_id TEXT PRIMARY KEY, session TEXT, phase TEXT, symbol TEXT,
    side TEXT, qty INTEGER, gap REAL, tif TEXT, broker_id TEXT, status TEXT, fill_price REAL, note TEXT, at TEXT);
CREATE TABLE IF NOT EXISTS alerts (id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT, session TEXT, severity TEXT,
    title TEXT, body TEXT, key TEXT);
"""


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class StateStore:
    def __init__(self, db_path: Path | str, clock=None):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self.clock = clock or _utc_now

    def close(self) -> None:
        self.conn.close()

    # ------------------------------------------------------------------ phases
    def phase(self, session: str, phase: str) -> dict | None:
        r = self.conn.execute("SELECT * FROM phases WHERE session=? AND phase=?", (session, phase)).fetchone()
        if r is None:
            return None
        d = dict(r)
        d["detail"] = json.loads(d["detail"] or "{}")
        return d

    def phase_status(self, session: str, phase: str) -> str | None:
        p = self.phase(session, phase)
        return p["status"] if p else None

    def phase_final(self, session: str, phase: str) -> bool:
        return self.phase_status(session, phase) in FINAL

    def set_phase(self, session: str, phase: str, status: str, **detail) -> None:
        prev = self.phase(session, phase)
        attempts = (prev["attempts"] if prev else 0) + 1
        with self.conn:
            self.conn.execute(
                "INSERT INTO phases VALUES (?,?,?,?,?,?) ON CONFLICT(session, phase) DO UPDATE SET"
                " status=excluded.status, attempts=excluded.attempts, at=excluded.at, detail=excluded.detail",
                (session, phase, status, attempts, self.clock(), json.dumps(detail, default=str, sort_keys=True)))

    def phases_for(self, session: str) -> dict[str, dict]:
        return {p: self.phase(session, p) for p in PHASES if self.phase(session, p)}

    def unfinished_sessions(self, before: str, lookback: int = 15) -> list[str]:
        """Earlier sessions that started but never had their close booked."""
        rows = self.conn.execute(
            "SELECT DISTINCT session FROM phases WHERE session<? ORDER BY session DESC LIMIT ?", (before, lookback))
        out = [r["session"] for r in rows if not self.phase_final(r["session"], "POST_CLOSE")]
        return sorted(out)

    def last_booked(self, before: str) -> str | None:
        """The latest session before `before` whose close was booked."""
        r = self.conn.execute("SELECT MAX(session) AS s FROM phases WHERE phase='POST_CLOSE' AND status='DONE' AND "
                              "session<?", (before,)).fetchone()
        return r["s"] if r else None

    def last_session(self) -> str | None:
        r = self.conn.execute("SELECT MAX(session) AS s FROM phases").fetchone()
        return r["s"] if r else None

    # ------------------------------------------------------------------ decisions and parity
    def record_decision(self, session: str, phase: str, bot_id: str, stage: str, symbol: str, segment: str,
                        target_session: str, strategy_weight: float, effective_weight: float,
                        in_force_weight: float, ref_price: float | None, proxy: bool, action: str,
                        order_id: str | None, note: str = "") -> None:
        with self.conn:
            self.conn.execute(
                "INSERT INTO decisions (session, phase, bot_id, stage, symbol, segment, target_session,"
                " strategy_weight, effective_weight, in_force_weight, ref_price, proxy, action, order_id, note, at)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(session, phase, bot_id, symbol) DO NOTHING",
                (session, phase, bot_id, stage, symbol, segment, target_session, float(strategy_weight),
                 float(effective_weight), float(in_force_weight), None if ref_price is None else float(ref_price),
                 int(bool(proxy)), action, order_id, note, self.clock()))

    def decisions(self, session: str, bot_id: str | None = None) -> list[dict]:
        q, args = "SELECT * FROM decisions WHERE session=?", [session]
        if bot_id is not None:
            q += " AND bot_id=?"
            args.append(bot_id)
        return [dict(r) for r in self.conn.execute(q + " ORDER BY id", args)]

    def record_parity(self, session: str, bot_id: str, symbol: str, segment: str, decided: float,
                      recomputed: float, matched: bool, proxy_bps: float | None) -> None:
        with self.conn:
            self.conn.execute(
                "INSERT INTO parity VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(session, bot_id, symbol, segment) DO UPDATE"
                " SET decided=excluded.decided, recomputed=excluded.recomputed, matched=excluded.matched,"
                " proxy_bps=excluded.proxy_bps",
                (session, bot_id, symbol, segment, float(decided), float(recomputed), int(bool(matched)), proxy_bps))

    def parity(self, session: str) -> list[dict]:
        return [dict(r) for r in self.conn.execute("SELECT * FROM parity WHERE session=? ORDER BY bot_id, symbol", (session,))]

    # ------------------------------------------------------------------ risk state
    def bot_risk(self, bot_id: str) -> dict:
        r = self.conn.execute("SELECT * FROM bot_risk WHERE bot_id=?", (bot_id,)).fetchone()
        if r is None:
            return {"bot_id": bot_id, "state": "ok", "size_mult": 1.0, "suspended": 0, "dd": 0.0, "reason": ""}
        return dict(r)

    def set_bot_risk(self, bot_id: str, state: str, size_mult: float, suspended: bool, dd: float, reason: str = "") -> None:
        with self.conn:
            self.conn.execute(
                "INSERT INTO bot_risk VALUES (?,?,?,?,?,?,?) ON CONFLICT(bot_id) DO UPDATE SET state=excluded.state,"
                " size_mult=excluded.size_mult, suspended=excluded.suspended, dd=excluded.dd, reason=excluded.reason,"
                " at=excluded.at", (bot_id, state, float(size_mult), int(bool(suspended)), float(dd), reason, self.clock()))

    def flag(self, key: str) -> str | None:
        r = self.conn.execute("SELECT value FROM flags WHERE key=?", (key,)).fetchone()
        return r["value"] if r else None

    def set_flag(self, key: str, value: str | None) -> None:
        with self.conn:
            if value is None:
                self.conn.execute("DELETE FROM flags WHERE key=?", (key,))
            else:
                self.conn.execute("INSERT INTO flags VALUES (?,?,?) ON CONFLICT(key) DO UPDATE SET"
                                  " value=excluded.value, at=excluded.at", (key, value, self.clock()))

    # ------------------------------------------------------------------ alerts and mirror
    def record_alert(self, session: str, severity: str, title: str, body: str = "", key: str | None = None) -> bool:
        """Store an alert. With a key, the same alert is stored (and so sent) once per session."""
        if key is not None:
            seen = self.conn.execute("SELECT 1 FROM alerts WHERE session=? AND key=?", (session, key)).fetchone()
            if seen:
                return False
        with self.conn:
            self.conn.execute("INSERT INTO alerts (at, session, severity, title, body, key) VALUES (?,?,?,?,?,?)",
                              (self.clock(), session, severity, title, body, key))
        return True

    def alerts(self, session: str | None = None, limit: int = 50) -> list[dict]:
        if session is None:
            rows = self.conn.execute("SELECT * FROM alerts ORDER BY id DESC LIMIT ?", (limit,))
        else:
            rows = self.conn.execute("SELECT * FROM alerts WHERE session=? ORDER BY id", (session,))
        return [dict(r) for r in rows]

    def record_mirror(self, session: str, phase: str, m) -> None:
        with self.conn:
            self.conn.execute(
                "INSERT INTO mirror VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(client_order_id) DO UPDATE SET"
                " broker_id=excluded.broker_id, status=excluded.status, note=excluded.note, at=excluded.at",
                (m.client_order_id, session, phase, m.symbol, m.side, int(m.qty), float(m.gap), m.tif, m.broker_id,
                 m.status, None, m.note, self.clock()))

    def mirror_rows(self, session: str) -> list[dict]:
        return [dict(r) for r in self.conn.execute("SELECT * FROM mirror WHERE session=? ORDER BY client_order_id", (session,))]

    def set_mirror_fill(self, client_order_id: str, status: str, fill_price: float | None) -> None:
        with self.conn:
            self.conn.execute("UPDATE mirror SET status=?, fill_price=?, at=? WHERE client_order_id=?",
                              (status, fill_price, self.clock(), client_order_id))
