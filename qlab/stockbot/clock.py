"""When each of the stock bot's five phases is due (docs/STOCK-BOT.md section 2). New York time and the exchange
calendar only: never the Mac's own time zone.

    OPEN_BOOK   09:50 (full and early-close days)     bookkeeping: catches up later, however long the Mac slept
    DECIDE      15:47 / 12:47, never after 15:58 / 12:58   a decision: a missed window is skipped, never chased
    CLOSE_BOOK  16:20 / 13:20                          bookkeeping
    REFRESH     16:40 / 13:40                          bookkeeping
    CHECK       16:50 / 13:50                          bookkeeping: the decision against a replay on the stored data

Quiet windows: no bookkeeping phase starts inside the fund bots' order windows (08:30-09:18 and 15:20-15:45 on a full
day, from config/system.yaml) or in the run-up to the decision (from 15 minutes before DECIDE to the window's end),
so the stock bot never competes with an order window or delays its own decision.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from .. import cal

NY = "America/New_York"
PHASES = ("OPEN_BOOK", "DECIDE", "CLOSE_BOOK", "REFRESH", "CHECK")
BOOKKEEPING = ("OPEN_BOOK", "CLOSE_BOOK", "REFRESH", "CHECK")
OPEN_BOOK_AFTER_OPEN = pd.Timedelta(minutes=20)
DECIDE_BEFORE_CLOSE = pd.Timedelta(minutes=13)
DECIDE_LAST_BEFORE_CLOSE = pd.Timedelta(minutes=2)
CLOSE_BOOK_AFTER_CLOSE = pd.Timedelta(minutes=20)
REFRESH_AFTER_CLOSE = pd.Timedelta(minutes=40)
CHECK_AFTER_CLOSE = pd.Timedelta(minutes=50)
CATCH_UP_SESSIONS = 5                 # the default look-back of due(); the bot passes every unfinished session
QUIET_BEFORE_DECIDE = pd.Timedelta(minutes=15)
# how long a new month's list waits for the first prices of a stock that has just joined the index: until 07:50 before the
# month's first session, when the stack bot ends its own wait (its LAST_START_BEFORE_OPEN)
NEW_MEMBER_WAIT_ENDS = pd.Timedelta(minutes=100)
# the fund bots' order windows, minutes before the open and the close (config/system.yaml `schedule`; these are its
# values on 2026-11-30 and the fallback when the file cannot be read)
FUND_SCHEDULE = {"pre_open_start_min": 60, "pre_open_end_min": 12, "pre_close_start_min": 40, "pre_close_end_min": 15}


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
            "REFRESH": c + REFRESH_AFTER_CLOSE, "CHECK": c + CHECK_AFTER_CLOSE}


def recent_sessions(now, back: int = CATCH_UP_SESSIONS) -> list[pd.Timestamp]:
    """Sessions from `back` sessions before today up to today (today only if it is a session), in order."""
    now = as_ny(now)
    today = now.tz_localize(None).normalize()
    out = list(cal.sessions(today - pd.Timedelta(days=4 * back + 10), today))
    out = [s for s in out if s <= today]
    return out[-(back + 1):]


def sessions_since(first, now) -> list[pd.Timestamp]:
    """Every session from `first` up to today (today only if it is a session), in order."""
    today = as_ny(now).tz_localize(None).normalize()
    first = pd.Timestamp(first).normalize()
    if first > today:
        return []
    return [s for s in cal.sessions(first, today) if s <= today]


def due(now, status, sessions=None) -> list[tuple[pd.Timestamp, str, str]]:
    """What to do now: (session, phase, "run" or "skip"), session by session in order. `status(session, phase)`
    returns the phase's recorded status (None when it never ran); a phase is final when DONE or SKIPPED. `sessions`
    are the sessions to look at (default: the last few)."""
    now = as_ny(now)
    out = []
    today = now.tz_localize(None).normalize()
    for s in (recent_sessions(now) if sessions is None else sessions):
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


def window_check(session, phase: str, now) -> str | None:
    """None when `phase` of `session` may run at `now` (the time a live run would run it); otherwise why not. A
    decision runs only inside its own window on its own day; a bookkeeping phase only once its time has come."""
    now = as_ny(now)
    s = pd.Timestamp(session).normalize()
    t = times(s)
    if phase == "DECIDE":
        if now.tz_localize(None).normalize() != s:
            return f"a decision runs only on its own day ({s:%Y-%m-%d}), between {t['DECIDE']:%H:%M} and " \
                   f"{t['DECIDE_LAST']:%H:%M} New York time"
        if now < t["DECIDE"]:
            return f"it is {now:%H:%M} New York time: the decision's window opens at {t['DECIDE']:%H:%M} (the bars to " \
                   f"{(t['close'] - pd.Timedelta(minutes=30)):%H:%M} are not all in before then)"
        if now > t["DECIDE_LAST"]:
            return f"it is {now:%H:%M} New York time: the decision's window closed at {t['DECIDE_LAST']:%H:%M}; a " \
                   "missed decision is never made late"
        return None
    if now < t[phase]:
        return f"{phase} of {s:%Y-%m-%d} is due at {t[phase]:%H:%M} New York time, not before"
    return None


def fund_schedule(path: Path | None = None) -> dict:
    """The fund bots' order windows from config/system.yaml (its `schedule`), or the fallback values."""
    out = dict(FUND_SCHEDULE)
    try:
        import yaml
        from .. import config as lab_config
        p = Path(path) if path is not None else lab_config.ROOT / "config" / "system.yaml"
        sched = (yaml.safe_load(p.read_text()) or {}).get("schedule") or {}
        out.update({k: float(sched[k]) for k in FUND_SCHEDULE if k in sched})
    except Exception:  # noqa: BLE001 - the fallback values are the file's own
        pass
    return out


def quiet(now, schedule: dict | None = None) -> str | None:
    """Why no bookkeeping phase may start now (a fund order window, or the run-up to the decision), or None."""
    now = as_ny(now)
    today = now.tz_localize(None).normalize()
    if not cal.is_session(today):
        return None
    sch = schedule or fund_schedule()
    o, c = cal.session_open(today), cal.session_close(today)
    t = times(today)
    m = lambda key: pd.Timedelta(minutes=float(sch[key]))  # noqa: E731
    windows = (("the fund bots' pre-open order window", o - m("pre_open_start_min"), o - m("pre_open_end_min")),
               ("the fund bots' pre-close order window", c - m("pre_close_start_min"), c - m("pre_close_end_min")),
               ("the run-up to the stock bot's decision", t["DECIDE"] - QUIET_BEFORE_DECIDE, t["DECIDE_LAST"]))
    for what, a, b in windows:
        if a <= now <= b:
            return f"{what} ({a:%H:%M}-{b:%H:%M} New York time)"
    return None
