"""NYSE trading calendar helpers (holidays, early closes, month positions, OPEX).

Everything here comes from the exchange calendar, never from "Monday to Friday".
Sessions are tz-naive midnight timestamps; open/close times are tz-aware (New York).
"""
from __future__ import annotations

from functools import lru_cache

import exchange_calendars as xcals
import numpy as np
import pandas as pd

NY = "America/New_York"
_START = "1990-01-01"


@lru_cache(maxsize=1)
def _cal():
    end = (pd.Timestamp.today().normalize() + pd.Timedelta(days=360)).strftime("%Y-%m-%d")
    return xcals.get_calendar("XNYS", start=_START, end=end)


def _clamp(ts) -> pd.Timestamp:
    c = _cal()
    ts = pd.Timestamp(ts).tz_localize(None).normalize()
    return min(max(ts, c.first_session), c.last_session)


def sessions(start, end) -> pd.DatetimeIndex:
    """All NYSE sessions between start and end, inclusive."""
    idx = _cal().sessions_in_range(_clamp(start), _clamp(end))
    return pd.DatetimeIndex(idx).tz_localize(None)


def is_session(day) -> bool:
    return bool(_cal().is_session(pd.Timestamp(day).tz_localize(None).normalize()))


def session_open(day) -> pd.Timestamp:
    return _cal().session_open(pd.Timestamp(day).normalize()).tz_convert(NY)


def session_close(day) -> pd.Timestamp:
    """Actual close for that session (13:00 New York on early-close days)."""
    return _cal().session_close(pd.Timestamp(day).normalize()).tz_convert(NY)


def is_early_close(day) -> bool:
    return session_close(day).hour < 16


def next_session(day) -> pd.Timestamp:
    c = _cal()
    d = pd.Timestamp(day).tz_localize(None).normalize()
    if c.is_session(d):
        return c.next_session(d)
    return c.date_to_session(d, direction="next")


def previous_session(day) -> pd.Timestamp:
    c = _cal()
    d = pd.Timestamp(day).tz_localize(None).normalize()
    if c.is_session(d):
        return c.previous_session(d)
    return c.date_to_session(d, direction="previous")


def month_positions(sess: pd.DatetimeIndex) -> pd.DataFrame:
    """Position of each session inside its month.

    from_start: 1 for the first session of the month. from_end: 1 for the last.
    Computed on the full calendar months, so a partial last month is still right.
    """
    start = sess[0].replace(day=1)
    end = sess[-1] + pd.offsets.MonthEnd(0)
    full = sessions(start, end)
    ym = full.to_period("M")
    ones = pd.Series(1, index=full)
    from_start = ones.groupby(ym).cumsum()
    n = ones.groupby(ym).transform("sum")
    out = pd.DataFrame({"from_start": from_start, "from_end": n - from_start + 1, "n": n})
    return out.reindex(sess)


def opex_days(start, end) -> pd.DatetimeIndex:
    """Monthly option-expiration days: the third Friday, or the session before it
    when that Friday is a market holiday."""
    out = []
    for m in pd.period_range(pd.Timestamp(start), pd.Timestamp(end), freq="M"):
        days = pd.date_range(m.start_time.normalize(), m.end_time.normalize(), freq="D")
        third_friday = [d for d in days if d.weekday() == 4][2]
        d = third_friday if is_session(third_friday) else previous_session(third_friday)
        out.append(d)
    idx = pd.DatetimeIndex(out)
    return idx[(idx >= pd.Timestamp(start)) & (idx <= pd.Timestamp(end))]


def opex_week_flags(sess: pd.DatetimeIndex) -> pd.Series:
    """True for sessions in the Monday-Friday week that contains the third Friday."""
    start = sess[0].replace(day=1)
    end = sess[-1] + pd.offsets.MonthEnd(0)
    weeks = set()
    for m in pd.period_range(start, end, freq="M"):
        days = pd.date_range(m.start_time.normalize(), m.end_time.normalize(), freq="D")
        third_friday = [d for d in days if d.weekday() == 4][2]
        iso = third_friday.isocalendar()
        weeks.add((iso.year, iso.week))
    iso = sess.isocalendar()
    flags = [(int(y), int(w)) in weeks for y, w in zip(iso["year"], iso["week"])]
    return pd.Series(flags, index=sess)


def pre_holiday_flags(sess: pd.DatetimeIndex) -> pd.Series:
    """True for a session followed by a weekday on which the exchange is closed."""
    full = sessions(sess[0], sess[-1] + pd.Timedelta(days=10))
    pos = full.get_indexer(sess)
    flags = np.zeros(len(sess), dtype=bool)
    for i, p in enumerate(pos):
        if p < 0 or p + 1 >= len(full):
            continue
        gap = pd.date_range(full[p] + pd.Timedelta(days=1), full[p + 1] - pd.Timedelta(days=1), freq="D")
        flags[i] = any(d.weekday() < 5 for d in gap)
    return pd.Series(flags, index=sess)


def calendar_days_since_previous(sess: pd.DatetimeIndex) -> np.ndarray:
    """Calendar days between each session and the one before it (1 for the first)."""
    d = np.diff(sess.values).astype("timedelta64[D]").astype(int)
    return np.r_[1, d]
