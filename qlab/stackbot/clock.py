"""When the stack bot runs and decides (BOT-SPEC section 6; BOT-SPEC-DECISIONS item 2). New York time and the exchange
calendar only, never the Mac's own time zone.

    the run of session t      due at close(t) + 17 minutes (16:17; 13:17 on an early close)
    the forbidden interval    no run starts from open(S) - 100 minutes (07:50) to close(S) + 17 minutes on a session S
    decision deadline of t    open(t+1) - 100 minutes: a decision of t is made only by a run that starts before it
    fund cutoff of t          close(t) + 55 minutes (16:55; 13:55): a decision whose fund inputs (the stored fund files
                              of SPY, IEF, HYG, GLD and the nine sector funds, Alpaca's USO and UUP) are still missing
                              then is FAILED (the lead's item 2: a cutoff chosen before 17:00 New York)

Month-ends and week-ends (Monday to Sunday) come from the XNYS calendar (card R1).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .. import cal

NY = "America/New_York"
RUN_AFTER_CLOSE = pd.Timedelta(minutes=17)
LAST_START_BEFORE_OPEN = pd.Timedelta(minutes=100)
FUND_CUTOFF_AFTER_CLOSE = pd.Timedelta(minutes=55)
MONTHLY = ("SP06", "SP11", "SP12", "SP19", "SP27", "SE05", "N1", "N3")
WEEKLY = ("N2",)
SLEEVES = ("SP06", "SP11", "SP12", "SP19", "SP27", "SE05", "N1", "N2", "N3")       # card R6's order


def as_ny(now) -> pd.Timestamp:
    ts = pd.Timestamp.now(tz=NY) if now is None else pd.Timestamp(now)
    return ts.tz_localize(NY) if ts.tzinfo is None else ts.tz_convert(NY)


def day_of(value) -> pd.Timestamp:
    """The New York calendar date of a time (or a date) as a tz-naive midnight."""
    ts = pd.Timestamp(value)
    if ts.tzinfo is not None:
        ts = ts.tz_convert(NY).tz_localize(None)
    return ts.normalize()


def next_session(session) -> pd.Timestamp:
    return pd.Timestamp(cal.next_session(day_of(session))).normalize()


def previous_session(session) -> pd.Timestamp:
    return pd.Timestamp(cal.previous_session(day_of(session))).normalize()


def run_time(session) -> pd.Timestamp:
    """When the run of a session is due: its close (the calendar's, 13:00 on an early close) plus 17 minutes."""
    return cal.session_close(day_of(session)) + RUN_AFTER_CLOSE


def decision_deadline(session) -> pd.Timestamp:
    """The next session's open minus 100 minutes (07:50 on a 09:30 open)."""
    return cal.session_open(next_session(session)) - LAST_START_BEFORE_OPEN


def fund_cutoff(session) -> pd.Timestamp:
    """The latest moment a decision waits for its fund inputs (close + 55 minutes; before 17:00 New York)."""
    return cal.session_close(day_of(session)) + FUND_CUTOFF_AFTER_CLOSE


def may_start(now) -> str | None:
    """None when a run may start at `now`; otherwise why not (the forbidden interval of that day's session)."""
    now = as_ny(now)
    day = now.tz_localize(None).normalize()
    if not cal.is_session(day):
        return None
    a = cal.session_open(day) - LAST_START_BEFORE_OPEN
    b = cal.session_close(day) + RUN_AFTER_CLOSE
    if a <= now < b:
        return (f"no stack-bot run starts from {a:%H:%M} to {b:%H:%M} New York time on a session ({day:%Y-%m-%d}): "
                "never during market hours or next to another bot's order window")
    return None


def latest_due_session(now) -> pd.Timestamp:
    """The latest session whose run time is at or before `now`."""
    now = as_ny(now)
    day = now.tz_localize(None).normalize()
    for s in reversed(list(cal.sessions(day - pd.Timedelta(days=14), day))):
        if run_time(s) <= now:
            return pd.Timestamp(s).normalize()
    raise ValueError(f"no session with a run time before {now}")


def _week(day: pd.Timestamp) -> int:
    d = pd.Timestamp(day).normalize()
    monday = d - pd.Timedelta(days=int(d.weekday()))
    return int((np.datetime64(monday.date(), "D").astype(np.int64) + 3) // 7)


def is_month_end(session) -> bool:
    s = day_of(session)
    return next_session(s).to_period("M") != s.to_period("M")


def is_week_end(session) -> bool:
    s = day_of(session)
    return _week(next_session(s)) != _week(s)


def deciding_sleeves(session) -> tuple[str, ...]:
    """The sleeves that decide after the close of a session, in card R6's order."""
    s = day_of(session)
    if not cal.is_session(s):
        return ()
    me, we = is_month_end(s), is_week_end(s)
    return tuple(x for x in SLEEVES if (me and x in MONTHLY) or (we and x in WEEKLY))


def is_decision_day(session) -> bool:
    return bool(deciding_sleeves(session))


def latest_month_end(session) -> pd.Timestamp:
    """The latest month-end at or before a session."""
    s = day_of(session)
    for d in reversed(list(cal.sessions(s - pd.Timedelta(days=45), s))):
        if is_month_end(d):
            return pd.Timestamp(d).normalize()
    raise ValueError(f"no month-end before {s.date()}")


def latest_week_end(session) -> pd.Timestamp:
    s = day_of(session)
    for d in reversed(list(cal.sessions(s - pd.Timedelta(days=14), s))):
        if is_week_end(d):
            return pd.Timestamp(d).normalize()
    raise ValueError(f"no week-end before {s.date()}")


def sessions_between(first, last) -> list[pd.Timestamp]:
    """The sessions from first to last, both included."""
    a, b = day_of(first), day_of(last)
    if b < a:
        return []
    return [pd.Timestamp(s).normalize() for s in cal.sessions(a, b)]


def session_back(session, n: int) -> pd.Timestamp:
    """The session n sessions before `session` (n = 0: itself)."""
    s = day_of(session)
    days = cal.sessions(s - pd.Timedelta(days=int(2 * n + 30)), s)
    if len(days) <= n:
        raise ValueError(f"the calendar has fewer than {n} sessions before {s.date()}")
    return pd.Timestamp(days[-1 - n]).normalize()
