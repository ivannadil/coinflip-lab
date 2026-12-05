"""Spec tests for the options bot's clock (research/drafts/options-1/SPEC.md section 2; cards O01 and O02, rule 2).

Written blind, from the SPEC and the cards only. New York time and the exchange calendar decide everything: 15:45 on a
full session and 12:45 on a 13:00 early close, a window that ends ten minutes later and is never reopened, and
bookkeeping that waits for its time and then catches up however late. No network, no wall clock: every test passes
its own `now`.
"""
from __future__ import annotations

from datetime import date

import pandas as pd
import pytest

from qlab.optionsbot import clock

NY = "America/New_York"
KEYS = ("open", "close", "OPEN_BOOK", "DECIDE", "DECIDE_LAST", "CLOSE_BOOK", "CHECK")
FULL = ["09:30", "16:00", "09:50", "15:45", "15:55", "16:20", "16:50"]
EARLY = ["09:30", "13:00", "09:50", "12:45", "12:55", "13:20", "13:50"]


def ny(text) -> pd.Timestamp:
    return pd.Timestamp(text, tz=NY)


def hm(ts) -> str:
    return pd.Timestamp(ts).tz_convert(NY).strftime("%H:%M")


def utc_hm(ts) -> str:
    return pd.Timestamp(ts).tz_convert("UTC").strftime("%H:%M")


def day(ts) -> str:
    return f"{pd.Timestamp(ts):%Y-%m-%d}"


def status_from(done: dict):
    """status(session, phase) from {("YYYY-MM-DD", phase): "DONE" | "SKIPPED"}."""
    return lambda s, p: done.get((day(s), p))


def all_done(*days) -> dict:
    return {(d, p): "DONE" for d in days for p in clock.PHASES}


def norm(items) -> list:
    order = {p: i for i, p in enumerate(clock.PHASES)}
    return sorted(((day(s), p, a) for s, p, a in items), key=lambda x: (x[0], order[x[1]]))


def sessions(*days) -> list:
    return [pd.Timestamp(d) for d in days]


# =====================================================================================================================
# the phase times
# =====================================================================================================================
def test_the_four_phases_in_their_order():
    assert tuple(clock.PHASES) == ("OPEN_BOOK", "DECIDE", "CLOSE_BOOK", "CHECK")


@pytest.mark.parametrize("session, want", [
    ("2026-12-07", FULL), ("2026-12-11", FULL),
    ("2026-11-30", FULL),        # the Monday after Thanksgiving
    ("2026-12-28", FULL),        # after Christmas
    ("2027-01-04", FULL),        # after New Year's Day
    ("2027-03-29", FULL),        # after Good Friday
    ("2026-11-27", EARLY),       # the day after Thanksgiving: 13:00 close
    ("2026-12-24", EARLY),       # Christmas Eve: 13:00 close
])
def test_phase_times_on_full_days_and_early_closes(session, want):
    t = clock.times(session)
    assert [hm(t[k]) for k in KEYS] == want
    for k in KEYS:
        assert pd.Timestamp(t[k]).tzinfo is not None                      # tz-aware
        assert pd.Timestamp(t[k]).tz_convert(NY).strftime("%Y-%m-%d") == session


def test_times_accept_any_form_of_the_session():
    want = [hm(x) for x in (clock.times("2026-12-07")[k] for k in KEYS)]
    for s in (pd.Timestamp("2026-12-07"), date(2026, 12, 7)):
        assert [hm(clock.times(s)[k]) for k in KEYS] == want


def test_new_york_time_whatever_the_offset_to_utc():
    # spring forward on Sunday 2027-03-14: Friday the 12th is EST (UTC-5), Monday the 15th EDT (UTC-4)
    assert utc_hm(clock.times("2027-03-12")["DECIDE"]) == "20:45"
    assert utc_hm(clock.times("2027-03-15")["DECIDE"]) == "19:45"
    assert utc_hm(clock.times("2027-03-12")["OPEN_BOOK"]) == "14:50"
    assert utc_hm(clock.times("2027-03-15")["OPEN_BOOK"]) == "13:50"
    assert utc_hm(clock.times("2027-03-12")["DECIDE_LAST"]) == "20:55"
    assert utc_hm(clock.times("2027-03-15")["DECIDE_LAST"]) == "19:55"
    # fall back on Sunday 2026-11-01
    assert utc_hm(clock.times("2026-10-30")["CHECK"]) == "20:50"
    assert utc_hm(clock.times("2026-11-02")["CHECK"]) == "21:50"
    assert utc_hm(clock.times("2026-10-30")["CLOSE_BOOK"]) == "20:20"
    assert utc_hm(clock.times("2026-11-02")["CLOSE_BOOK"]) == "21:20"


# =====================================================================================================================
# the windows: a decision only inside its own, never late; bookkeeping once its time has come
# =====================================================================================================================
@pytest.mark.parametrize("now, ok", [
    ("2026-12-07 15:45:00", True), ("2026-12-07 15:50:00", True), ("2026-12-07 15:54:59", True),
    ("2026-12-07 15:44:59", False), ("2026-12-07 15:55:01", False), ("2026-12-07 15:59:00", False),
    ("2026-12-07 16:30:00", False), ("2026-12-07 09:50:00", False),
    ("2026-12-08 15:50:00", False),       # the next day, inside the same hours: never made late
    ("2026-12-04 15:50:00", False),       # an earlier day
])
def test_the_decision_window_on_a_full_day(now, ok):
    why = clock.window_check("2026-12-07", "DECIDE", ny(now))
    assert (why is None) is ok
    if not ok:
        assert isinstance(why, str) and why


@pytest.mark.parametrize("session, now, ok", [
    ("2026-11-27", "2026-11-27 12:45:00", True), ("2026-11-27", "2026-11-27 12:54:00", True),
    ("2026-11-27", "2026-11-27 12:44:00", False), ("2026-11-27", "2026-11-27 12:56:00", False),
    ("2026-11-27", "2026-11-27 15:50:00", False),       # a full day's time on an early close
    ("2026-12-24", "2026-12-24 12:50:00", True), ("2026-12-24", "2026-12-24 15:45:00", False),
])
def test_the_decision_window_on_an_early_close(session, now, ok):
    assert (clock.window_check(session, "DECIDE", ny(now)) is None) is ok


@pytest.mark.parametrize("session, phase, now, ok", [
    ("2026-12-07", "OPEN_BOOK", "2026-12-07 09:49:00", False), ("2026-12-07", "OPEN_BOOK", "2026-12-07 09:50:00", True),
    ("2026-12-07", "CLOSE_BOOK", "2026-12-07 16:19:59", False), ("2026-12-07", "CLOSE_BOOK", "2026-12-07 16:20:00", True),
    ("2026-12-07", "CHECK", "2026-12-07 16:49:00", False), ("2026-12-07", "CHECK", "2026-12-07 16:50:00", True),
    ("2026-12-07", "CLOSE_BOOK", "2026-12-09 10:00:00", True),     # bookkeeping catches up later
    ("2026-12-07", "CHECK", "2026-12-14 03:00:00", True),
    ("2026-11-27", "CLOSE_BOOK", "2026-11-27 13:20:00", True), ("2026-11-27", "CLOSE_BOOK", "2026-11-27 13:19:00", False),
    ("2026-11-27", "CHECK", "2026-11-27 13:50:00", True), ("2026-11-27", "CHECK", "2026-11-27 13:49:00", False),
])
def test_bookkeeping_runs_once_its_time_has_come(session, phase, now, ok):
    assert (clock.window_check(session, phase, ny(now)) is None) is ok


# =====================================================================================================================
# what is due
# =====================================================================================================================
def test_one_ordinary_day_phase_by_phase():
    s = sessions("2026-12-07")
    nothing = status_from({})
    assert norm(clock.due(ny("2026-12-07 09:40"), nothing, s)) == []
    assert norm(clock.due(ny("2026-12-07 09:51"), nothing, s)) == [("2026-12-07", "OPEN_BOOK", "run")]
    opened = status_from({("2026-12-07", "OPEN_BOOK"): "DONE"})
    assert norm(clock.due(ny("2026-12-07 15:30"), opened, s)) == []
    assert norm(clock.due(ny("2026-12-07 15:44:59"), opened, s)) == []
    assert norm(clock.due(ny("2026-12-07 15:45"), opened, s)) == [("2026-12-07", "DECIDE", "run")]
    assert norm(clock.due(ny("2026-12-07 15:54"), opened, s)) == [("2026-12-07", "DECIDE", "run")]
    assert norm(clock.due(ny("2026-12-07 15:56"), opened, s)) == [("2026-12-07", "DECIDE", "skip")]
    decided = status_from({("2026-12-07", "OPEN_BOOK"): "DONE", ("2026-12-07", "DECIDE"): "DONE"})
    assert norm(clock.due(ny("2026-12-07 16:19"), decided, s)) == []
    assert norm(clock.due(ny("2026-12-07 16:20"), decided, s)) == [("2026-12-07", "CLOSE_BOOK", "run")]
    assert norm(clock.due(ny("2026-12-07 16:21"), decided, s)) == [("2026-12-07", "CLOSE_BOOK", "run")]
    assert norm(clock.due(ny("2026-12-07 16:51"), decided, s)) == [("2026-12-07", "CLOSE_BOOK", "run"),
                                                                    ("2026-12-07", "CHECK", "run")]
    skipped = status_from({("2026-12-07", "OPEN_BOOK"): "DONE", ("2026-12-07", "DECIDE"): "SKIPPED",
                           ("2026-12-07", "CLOSE_BOOK"): "DONE"})
    assert norm(clock.due(ny("2026-12-07 16:51"), skipped, s)) == [("2026-12-07", "CHECK", "run")]   # SKIPPED is final
    assert norm(clock.due(ny("2026-12-07 17:30"), status_from(all_done("2026-12-07")), s)) == []


def test_a_missed_decision_is_skipped_never_chased():
    s = sessions("2026-12-07", "2026-12-08")
    st = status_from({**all_done(), ("2026-12-07", "OPEN_BOOK"): "DONE", ("2026-12-08", "OPEN_BOOK"): "DONE"})
    # the next day inside the same hours: yesterday's decision is skipped, today's runs
    got = norm(clock.due(ny("2026-12-08 15:50"), st, s))
    assert ("2026-12-07", "DECIDE", "skip") in got and ("2026-12-08", "DECIDE", "run") in got
    assert ("2026-12-07", "DECIDE", "run") not in got


def test_catch_up_after_a_long_sleep():
    s = sessions("2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10")
    st = status_from(all_done("2026-12-07"))
    got = norm(clock.due(ny("2026-12-10 09:55"), st, s))
    assert got == [("2026-12-08", "OPEN_BOOK", "run"), ("2026-12-08", "DECIDE", "skip"),
                   ("2026-12-08", "CLOSE_BOOK", "run"), ("2026-12-08", "CHECK", "run"),
                   ("2026-12-09", "OPEN_BOOK", "run"), ("2026-12-09", "DECIDE", "skip"),
                   ("2026-12-09", "CLOSE_BOOK", "run"), ("2026-12-09", "CHECK", "run"),
                   ("2026-12-10", "OPEN_BOOK", "run")]


def test_an_early_close_and_a_holiday():
    s = sessions("2026-12-24")
    opened = status_from({("2026-12-24", "OPEN_BOOK"): "DONE"})
    assert norm(clock.due(ny("2026-12-24 12:50"), opened, s)) == [("2026-12-24", "DECIDE", "run")]
    assert norm(clock.due(ny("2026-12-24 12:56"), opened, s)) == [("2026-12-24", "DECIDE", "skip")]
    decided = status_from({("2026-12-24", "OPEN_BOOK"): "DONE", ("2026-12-24", "DECIDE"): "DONE"})
    assert norm(clock.due(ny("2026-12-24 13:21"), decided, s)) == [("2026-12-24", "CLOSE_BOOK", "run")]
    assert norm(clock.due(ny("2026-12-24 13:51"), decided, s)) == [("2026-12-24", "CLOSE_BOOK", "run"),
                                                                    ("2026-12-24", "CHECK", "run")]
    # Christmas Day: nothing new is due once Christmas Eve is done
    assert norm(clock.due(ny("2026-12-25 15:50"), status_from(all_done("2026-12-24")), s)) == []


# =====================================================================================================================
# quiet windows: no bookkeeping inside the fund bots' order windows, the stock bot's decision run-up, or from 15
# minutes before this bot's decision to its window's end
# =====================================================================================================================
@pytest.mark.parametrize("now, quiet", [
    ("2026-12-07 08:45", True),     # the fund bots' pre-open order window (08:30-09:18)
    ("2026-12-07 09:20", False), ("2026-12-07 09:50", False), ("2026-12-07 12:00", False),
    ("2026-12-07 15:25", True),     # the fund bots' pre-close order window (15:20-15:45)
    ("2026-12-07 15:31", True), ("2026-12-07 15:50", True), ("2026-12-07 15:54", True),
    ("2026-12-07 15:57", True),     # the stock bot's decision run-up lasts to 15:58
    ("2026-12-07 15:59", False), ("2026-12-07 16:20", False), ("2026-12-07 16:50", False),
    ("2026-11-27 12:31", True), ("2026-11-27 12:50", True), ("2026-11-27 12:57", True),
    ("2026-11-27 13:20", False), ("2026-11-27 09:50", False),
    ("2026-12-05 15:50", False),    # a Saturday
    ("2026-12-25 15:50", False),    # Christmas Day
])
def test_quiet_windows(now, quiet):
    why = clock.quiet(ny(now))
    assert bool(why) is quiet
    if quiet:
        assert isinstance(why, str)


def test_the_options_bots_own_run_up_is_quiet_even_where_no_other_window_is(monkeypatch):
    """With the fund bots' pre-close window moved away (a changed config/system.yaml), 15:30-15:32 is covered only by
    this bot's own run-up (15 minutes before its 15:45 decision): it must still be quiet."""
    from qlab.stockbot import clock as stock_clock
    moved = {"pre_open_start_min": 60, "pre_open_end_min": 12, "pre_close_start_min": 200, "pre_close_end_min": 190}
    monkeypatch.setattr(stock_clock, "fund_schedule", lambda path=None: dict(moved))
    assert clock.quiet(ny("2026-12-07 15:30:30"))
    assert clock.quiet(ny("2026-12-07 15:31:30"))
    assert clock.quiet(ny("2026-11-27 12:30:30"))
    assert clock.quiet(ny("2026-11-27 12:31:30"))
