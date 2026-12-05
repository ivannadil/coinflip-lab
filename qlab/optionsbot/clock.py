"""When each of the options bot's four phases is due (research/drafts/options-1/SPEC.md section 2). New York time and
the exchange calendar only: never the Mac's own time zone. It mirrors qlab/stockbot/clock.py.

    OPEN_BOOK   open + 20 min (09:50)                     bookkeeping: sells shares an assignment left, at the open
    DECIDE      close - 15 min (15:45 / 12:45), never after close - 5 min (15:55 / 12:55): a missed window is
                skipped, never chased
    CLOSE_BOOK  close + 20 min (16:20 / 13:20)            bookkeeping: expiry, marks, the controls, interest, rule A
    CHECK       close + 50 min (16:50 / 13:50)            bookkeeping: the self-check, the fill check, rules C K X E F

Quiet windows: no bookkeeping phase starts inside the fund bots' order windows or the stock bot's decision run-up
(qlab.stockbot.clock.quiet), nor from 15 minutes before this bot's DECIDE to the end of its window.
"""
from __future__ import annotations

import pandas as pd

from .. import cal
from ..stockbot import clock as stock_clock

NY = "America/New_York"
PHASES = ("OPEN_BOOK", "DECIDE", "CLOSE_BOOK", "CHECK")
BOOKKEEPING = ("OPEN_BOOK", "CLOSE_BOOK", "CHECK")
ORDER = {p: i for i, p in enumerate(PHASES)}              # the order of a session's phases (the ledger's events)
OPEN_BOOK_AFTER_OPEN = pd.Timedelta(minutes=20)
DECIDE_BEFORE_CLOSE = pd.Timedelta(minutes=15)            # the cards' decision_before_close_min
DECIDE_LAST_BEFORE_CLOSE = pd.Timedelta(minutes=5)        # the cards' deadline_before_close_min
REFERENCE_BEFORE_CLOSE = pd.Timedelta(minutes=30)         # the cards' reference_bar_end_before_close_min
CLOSE_BOOK_AFTER_CLOSE = pd.Timedelta(minutes=20)
CHECK_AFTER_CLOSE = pd.Timedelta(minutes=50)
QUIET_BEFORE_DECIDE = pd.Timedelta(minutes=15)


def as_ny(now) -> pd.Timestamp:
    ts = pd.Timestamp.now(tz=NY) if now is None else pd.Timestamp(now)
    return ts.tz_localize(NY) if ts.tzinfo is None else ts.tz_convert(NY)


def times(session) -> dict:
    """The phase times of one session (New York, tz-aware): open, close, each phase and DECIDE_LAST."""
    s = pd.Timestamp(session).normalize()
    o, c = cal.session_open(s), cal.session_close(s)
    return {"open": o, "close": c, "OPEN_BOOK": o + OPEN_BOOK_AFTER_OPEN, "DECIDE": c - DECIDE_BEFORE_CLOSE,
            "DECIDE_LAST": c - DECIDE_LAST_BEFORE_CLOSE, "CLOSE_BOOK": c + CLOSE_BOOK_AFTER_CLOSE,
            "CHECK": c + CHECK_AFTER_CLOSE}


def sessions_since(first, now) -> list[pd.Timestamp]:
    """Every session from `first` up to today (today only if it is a session), in order."""
    today = as_ny(now).tz_localize(None).normalize()
    first = pd.Timestamp(first).normalize()
    if first > today:
        return []
    return [s for s in cal.sessions(first, today) if s <= today]


def due(now, status, sessions) -> list[tuple[pd.Timestamp, str, str]]:
    """What to do now: (session, phase, "run" or "skip"), session by session in order. `status(session, phase)` is the
    phase's recorded status (None when it never ran); DONE and SKIPPED are final. A DECIDE of an earlier day, or of
    today after its window, is "skip"; inside its window "run"; a bookkeeping phase is "run" once its time has come."""
    now = as_ny(now)
    out = []
    today = now.tz_localize(None).normalize()
    for s in sessions:
        t = times(s)
        for phase in PHASES:
            if status(s, phase) in ("DONE", "SKIPPED"):
                continue
            if phase == "DECIDE":
                if s < today or now > t["DECIDE_LAST"]:
                    out.append((s, phase, "skip"))
                elif now >= t["DECIDE"]:
                    out.append((s, phase, "run"))
            elif now >= t[phase]:
                out.append((s, phase, "run"))
    return out


def window_check(session, phase: str, now) -> str | None:
    """None when `phase` of `session` may run at `now`; otherwise why not. A decision runs only inside its own window
    on its own day; a bookkeeping phase only once its time has come."""
    if phase not in PHASES:
        return f"no phase called {phase!r} (the phases are {', '.join(PHASES)})"
    now = as_ny(now)
    s = pd.Timestamp(session).normalize()
    if not cal.is_session(s):
        return f"{s:%Y-%m-%d} is not a session"
    t = times(s)
    if phase == "DECIDE":
        if now.tz_localize(None).normalize() != s:
            return f"a decision runs only on its own day ({s:%Y-%m-%d}), between {t['DECIDE']:%H:%M} and " \
                   f"{t['DECIDE_LAST']:%H:%M} New York time"
        if now < t["DECIDE"]:
            return f"it is {now:%H:%M} New York time: the decision's window opens at {t['DECIDE']:%H:%M}"
        if now > t["DECIDE_LAST"]:
            return f"it is {now:%H:%M} New York time: the decision's window closed at {t['DECIDE_LAST']:%H:%M}; a " \
                   "missed decision is never made late"
        return None
    if now < t[phase]:
        return f"{phase} of {s:%Y-%m-%d} is due at {t[phase]:%H:%M} New York time, not before"
    return None


def quiet(now) -> str | None:
    """Why no bookkeeping phase may start now (a fund order window, the stock bot's decision run-up, or this bot's own
    decision run-up and window), or None."""
    now = as_ny(now)
    why = stock_clock.quiet(now)
    if why:
        return why
    today = now.tz_localize(None).normalize()
    if not cal.is_session(today):
        return None
    t = times(today)
    a, b = t["DECIDE"] - QUIET_BEFORE_DECIDE, t["DECIDE_LAST"]
    if a <= now <= b:
        return f"the run-up to the options bot's decision ({a:%H:%M}-{b:%H:%M} New York time)"
    return None
