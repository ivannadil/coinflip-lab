"""The stock bot's stage, shadow or paper (research/drafts/d09-paper/SPEC.md, sections 3.1 to 3.3). PAPER ONLY.

The stage lives in one place: the append-only table stage_events in var/stockbot/state.db. Each row is chained to the
one before it by a SHA-256, and the flag stage_head holds the last row's id and sha. Only the bot writes the table:
promote-to-paper, back-to-shadow, the three automatic returns to shadow (the kill switch, a parity error, paper orders
that could not be recorded) and the seeding of a replay or dry-run copy, which writes only into temporary copies.

config/stockbot.yaml keeps `stage: shadow` for good. Any other value there is a hand edit, and so is any change to the
table the chain does not explain. A record with a hand edit makes the bot act in shadow (no orders), with one alert,
and the session is not clean: a hand edit never gives orders.

The stage of session S comes from the event in force: the event with the largest id among those whose effective
session is S or earlier (shadow when there is none). Its id is the paper stage's number, its epoch.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .. import cal
from . import clock
from .ledger import _now

STAGES = ("shadow", "paper")
CAUSES = ("owner", "kill_switch", "parity_error", "paper_failure", "promotion_incomplete", "replay", "dry_run")
MIN_CLEAN = 10
HEAD_FLAG = "stage_head"
SEEDED = ("replay", "dry_run")          # the causes that only ever belong in a temporary copy


@dataclass(frozen=True)
class StageView:
    """The stage of one session. `acting` is `stage` when the record is sound, and shadow when it has problems."""
    stage: str
    acting: str
    epoch: int | None
    event: dict | None
    problems: tuple = ()


def _day(session) -> str:
    return f"{pd.Timestamp(session):%Y-%m-%d}"


def row_sha(row: dict) -> str:
    """The lowercase hex SHA-256 of the row's chained fields, as recorded (detail is the stored JSON text)."""
    text = json.dumps([row["prev_sha"], row["id"], row["at"], row["to_stage"], row["effective_session"], row["cause"],
                       row["owner_yes"], row["owner_words"], row["clean_in_a_row"], row["clean"], row["sessions"],
                       row["last_booked_session"], row["detail"]], separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def events(ledger) -> list[dict]:
    """Every stage event in id order. A ledger whose file lacks the table (an older ledger opened read-only) has
    none."""
    try:
        rows = ledger.con.execute("SELECT * FROM stage_events ORDER BY id").fetchall()
    except sqlite3.OperationalError as exc:
        if "no such table" in str(exc):
            return []
        raise
    return [dict(r) for r in rows]


def record(ledger, *, to_stage: str, effective_session, cause: str, owner_yes: int = 0, owner_words: str = "",
           last_booked_session: str | None = None, detail: dict | None = None) -> dict:
    """Record one stage event, in one transaction: the row with an empty sha, then its sha (which needs the new id),
    then the flag stage_head. Returns the row as recorded."""
    counts = ledger.clean_counts()
    at = _now()
    text = json.dumps(detail or {}, sort_keys=True, default=str)
    with ledger.tx() as con:
        last = con.execute("SELECT sha FROM stage_events ORDER BY id DESC LIMIT 1").fetchone()
        prev_sha = last["sha"] if last else ""
        values = {"at": at, "to_stage": str(to_stage), "effective_session": _day(effective_session),
                  "cause": str(cause), "owner_yes": int(owner_yes), "owner_words": str(owner_words or ""),
                  "clean_in_a_row": int(counts["clean_in_a_row"]), "clean": int(counts["clean"]),
                  "sessions": int(counts["sessions"]), "last_booked_session": last_booked_session,
                  "detail": text, "prev_sha": prev_sha}
        cur = con.execute("INSERT INTO stage_events (at, to_stage, effective_session, cause, owner_yes, owner_words, "
                          "clean_in_a_row, clean, sessions, last_booked_session, detail, prev_sha, sha) "
                          "VALUES (:at, :to_stage, :effective_session, :cause, :owner_yes, :owner_words, "
                          ":clean_in_a_row, :clean, :sessions, :last_booked_session, :detail, :prev_sha, '')", values)
        row = {"id": int(cur.lastrowid), **values}
        row["sha"] = row_sha(row)
        con.execute("UPDATE stage_events SET sha=? WHERE id=?", (row["sha"], row["id"]))
        con.execute("INSERT OR REPLACE INTO flags VALUES (?, ?)",
                    (HEAD_FLAG, json.dumps({"id": row["id"], "sha": row["sha"]}, default=str)))
    return row


def _live_state_db() -> Path | None:
    try:
        from .bot import BotPaths          # read at call time: tests point the live paths elsewhere
        return Path(BotPaths.live().state_db).resolve()
    except Exception:  # noqa: BLE001 - no live paths to compare with
        return None


def _not_the_bots(r: dict) -> str | None:
    """Why a row is not one the bot writes, or None."""
    if r["to_stage"] not in STAGES:
        return f"its stage {r['to_stage']!r} is neither shadow nor paper"
    if r["cause"] not in CAUSES:
        return f"its cause {r['cause']!r} is not one the bot records"
    if r["to_stage"] == "paper":
        if r["cause"] not in ("owner", "replay", "dry_run"):
            return f"a move to paper with cause {r['cause']}: only the owner's yes, a replay or a dry run moves to paper"
        if r["cause"] == "owner":
            if r["owner_yes"] != 1:
                return "a promotion without the owner's yes"
            if not str(r["owner_words"] or "").strip():
                return "a promotion without the owner's words"
            try:
                n = int(r["clean_in_a_row"])
            except (TypeError, ValueError):
                n = -1
            if n < MIN_CLEAN:
                return f"a promotion after {r['clean_in_a_row']} clean session(s) in a row, fewer than {MIN_CLEAN}"
    try:
        day = pd.Timestamp(str(r["effective_session"]))
        ok = day == day.normalize() and cal.is_session(day)
    except (TypeError, ValueError):
        ok = False
    if not ok:
        return f"its effective session {r['effective_session']!r} is not an exchange session"
    return None


def verify(ledger, cfg) -> list[str]:
    """The hand edits found in the stage record, as plain sentences; an empty list means the record is sound."""
    out = []
    configured = getattr(cfg, "stage", "shadow")
    if configured != "shadow":
        out.append(f"config/stockbot.yaml says stage: {configured}; the stage is not set there and must say shadow")
    rows = events(ledger)
    prev = ""
    for r in rows:
        if r["prev_sha"] != prev or r["sha"] != row_sha(r):
            out.append(f"the stage record was changed outside the bot (event {r['id']})")
        prev = r["sha"]
    head = ledger.get_flag(HEAD_FLAG)
    last = rows[-1] if rows else None
    if last is None:
        broken = head is not None
    else:
        broken = not isinstance(head, dict) or head.get("id") != last["id"] or head.get("sha") != last["sha"]
    if broken:
        head_id = head.get("id") if isinstance(head, dict) else head
        out.append(f"the stage record was changed outside the bot (its last event is "
                   f"{last['id'] if last else 'none'}, the bot recorded {head_id if head is not None else 'none'})")
    live = _live_state_db()
    try:
        here = Path(ledger.path).resolve()
    except Exception:  # noqa: BLE001
        here = None
    for r in rows:
        why = _not_the_bots(r)
        if why:
            out.append(f"stage event {r['id']} is not one the bot writes ({why})")
        if r["cause"] in SEEDED and live is not None and here == live:
            out.append(f"stage event {r['id']} came from a {r['cause']} and does not belong in the live ledger")
    return out


def stage_at(ledger, cfg, session) -> StageView:
    """The stage recorded for `session`, the stage the bot acts in, the paper stage's number and the record's
    problems."""
    day = _day(session)
    in_force = None
    for r in events(ledger):
        if str(r["effective_session"]) <= day and (in_force is None or r["id"] > in_force["id"]):
            in_force = r
    stage = in_force["to_stage"] if in_force is not None else "shadow"
    epoch = int(in_force["id"]) if in_force is not None and stage == "paper" else None
    problems = tuple(verify(ledger, cfg))
    return StageView(stage, stage if not problems else "shadow", epoch, in_force, problems)


def runup_start(session) -> pd.Timestamp:
    """When the run-up to the session's decision starts: 15:32 on a full day, 12:32 on an early close."""
    return clock.times(session)["DECIDE"] - clock.QUIET_BEFORE_DECIDE


def effective_session(ledger, now, *, before_runup: bool) -> pd.Timestamp:
    """The first session a stage change recorded at `now` acts on: today, when today is a session whose DECIDE has
    no record (and, with before_runup, its run-up has not started); otherwise the first session after today."""
    now = clock.as_ny(now)
    today = now.tz_localize(None).normalize()
    if cal.is_session(today) and ledger.phase(today, "DECIDE") is None:
        if not before_runup or now < runup_start(today):
            return today
    nxt = pd.Timestamp(cal.next_session(today))
    return (nxt.tz_localize(None) if nxt.tzinfo is not None else nxt).normalize()
