"""When each of the stock bot's four phases is due (docs/STOCK-BOT.md section 2). New York time and the exchange
calendar only: never the Mac's own time zone.

    OPEN_BOOK   09:50 (full and early-close days)     bookkeeping: may catch up later that day or the next
    DECIDE      15:47 / 12:47, never after 15:58 / 12:58   a decision: a missed window is skipped, never chased
    CLOSE_BOOK  16:20 / 13:20                          bookkeeping
    REFRESH     16:40 / 13:40                          bookkeeping
"""
from __future__ import annotations

import pandas as pd

from .. import cal

NY = "America/New_York"
PHASES = ("OPEN_BOOK", "DECIDE", "CLOSE_BOOK", "REFRESH")
BOOKKEEPING = ("OPEN_BOOK", "CLOSE_BOOK", "REFRESH")
OPEN_BOOK_AFTER_OPEN = pd.Timedelta(minutes=20)
DECIDE_BEFORE_CLOSE = pd.Timedelta(minutes=13)
DECIDE_LAST_BEFORE_CLOSE = pd.Timedelta(minutes=2)
CLOSE_BOOK_AFTER_CLOSE = pd.Timedelta(minutes=20)
REFRESH_AFTER_CLOSE = pd.Timedelta(minutes=40)
CATCH_UP_SESSIONS = 5                 # how far back bookkeeping phases are caught up


def as_ny(now) -> pd.Timestamp:
    ts = pd.Timestamp.now(tz=NY) if now is None else pd.Timestamp(now)
    return ts.tz_localize(NY) if ts.tzinfo is None else ts.tz_convert(NY)


def session_of(day) -> pd.Timestamp:
    return pd.Timestamp(day).tz_localize(None).normalize() if pd.Timestamp(day).tzinfo is None else \
        pd.Timestamp(day).tz_convert(NY).tz_localize(None).normalize()


def times(session) -> dict:
    """The phase times of one session (New York, tz-aware)."""
    s = pd.Timestamp(session).normalize()
    o, c = cal.session_open(s), cal.session_close(s)
    return {"open": o, "close": c, "OPEN_BOOK": o + OPEN_BOOK_AFTER_OPEN, "DECIDE": c - DECIDE_BEFORE_CLOSE,
            "DECIDE_LAST": c - DECIDE_LAST_BEFORE_CLOSE, "CLOSE_BOOK": c + CLOSE_BOOK_AFTER_CLOSE,
            "REFRESH": c + REFRESH_AFTER_CLOSE}


def recent_sessions(now, back: int = CATCH_UP_SESSIONS) -> list[pd.Timestamp]:
    """Sessions from `back` sessions before today up to today (today only if it is a session), in order."""
    now = as_ny(now)
    today = now.tz_localize(None).normalize()
    out = list(cal.sessions(today - pd.Timedelta(days=4 * back + 10), today))
    out = [s for s in out if s <= today]
    return out[-(back + 1):]


def due(now, status) -> list[tuple[pd.Timestamp, str, str]]:
    """What to do now: (session, phase, "run" or "skip"), in the order to do it. `status(session, phase)` returns the
    phase's recorded status (None when it never ran). A phase is final when DONE or SKIPPED."""
    now = as_ny(now)
    out = []
    today = now.tz_localize(None).normalize()
    for s in recent_sessions(now):
        t = times(s)
        for phase in PHASES:
            st = status(s, phase)
            if st in ("DONE", "SKIPPED"):
                continue
            if phase == "DECIDE":
                if s < today or now > t["DECIDE_LAST"]:
                    out.append((s, phase, "skip"))
                elif now >= t["DECIDE"]:
                    out.append((s, phase, "run"))
            elif now >= t[phase]:
                out.append((s, phase, "run"))
    return out
