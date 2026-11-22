"""The exchange calendar is the only clock the system trusts. These tests pin the
cases a naive Monday-to-Friday, 9:30-to-4:00 schedule gets wrong."""
import pandas as pd

from qlab import cal


def test_thanksgiving_and_christmas_are_closed():
    assert not cal.is_session("2026-11-26")      # Thanksgiving, a Thursday
    assert not cal.is_session("2026-12-25")
    assert not cal.is_session("2026-11-21")      # a Saturday
    assert cal.is_session("2026-11-25")
    assert cal.is_session("2026-11-27")


def test_early_close_day_after_thanksgiving():
    close = cal.session_close("2026-11-27")
    assert (close.hour, close.minute) == (13, 0)
    assert cal.is_early_close("2026-11-27")
    assert cal.is_early_close("2026-12-24")
    normal = cal.session_close("2026-11-25")
    assert (normal.hour, normal.minute) == (16, 0)
    assert not cal.is_early_close("2026-11-25")


def test_open_is_930_new_york_on_both_sides_of_daylight_saving():
    before, after = cal.session_open("2026-03-06"), cal.session_open("2026-03-09")   # clocks change on 8 March
    assert (before.hour, before.minute) == (9, 30) and (after.hour, after.minute) == (9, 30)
    assert before.tz_convert("UTC").hour == 14 and after.tz_convert("UTC").hour == 13
    fall_before, fall_after = cal.session_open("2026-10-30"), cal.session_open("2026-11-02")  # and back on 1 November
    assert fall_before.tz_convert("UTC").hour == 13 and fall_after.tz_convert("UTC").hour == 14
    assert str(before.tz) == "America/New_York"


def test_sessions_skip_holidays_and_weekends():
    week = cal.sessions("2026-11-23", "2026-11-30")
    assert [d.strftime("%m-%d") for d in week] == ["11-23", "11-24", "11-25", "11-27", "11-30"]
    assert cal.next_session("2026-11-25") == pd.Timestamp("2026-11-27")
    assert cal.previous_session("2026-11-27") == pd.Timestamp("2026-11-25")
    assert cal.next_session("2026-11-21") == pd.Timestamp("2026-11-23")       # from a Saturday
    assert cal.previous_session("2026-11-22") == pd.Timestamp("2026-11-20")   # from a Sunday


def test_month_positions_full_month():
    nov = cal.sessions("2026-11-01", "2026-11-30")
    mp = cal.month_positions(nov)
    assert len(nov) == 20
    assert mp.loc[pd.Timestamp("2026-11-02"), "from_start"] == 1
    assert mp.loc[pd.Timestamp("2026-11-30"), "from_end"] == 1
    assert mp.loc[pd.Timestamp("2026-11-27"), "from_end"] == 2
    assert mp.loc[pd.Timestamp("2026-11-25"), "from_end"] == 3      # Thanksgiving is not counted
    assert (mp["n"] == 20).all()


def test_month_positions_are_right_when_the_data_stops_mid_month():
    part = cal.sessions("2026-11-02", "2026-11-20")
    mp = cal.month_positions(part)
    # five sessions remain after 20 Nov (23, 24, 25, 27, 30), known from the calendar
    assert mp.loc[pd.Timestamp("2026-11-20"), "from_end"] == 6
    assert mp.loc[pd.Timestamp("2026-11-20"), "from_start"] == 15


def test_opex_is_the_third_friday_or_the_session_before_a_holiday():
    assert list(cal.opex_days("2026-11-01", "2026-11-30")) == [pd.Timestamp("2026-11-20")]
    # 19 April 2019 was the third Friday and Good Friday: expiration moved to Thursday
    assert list(cal.opex_days("2019-04-01", "2019-04-30")) == [pd.Timestamp("2019-04-18")]
    flags = cal.opex_week_flags(cal.sessions("2026-11-09", "2026-11-27"))
    assert flags.loc["2026-11-16":"2026-11-20"].all()
    assert not flags.loc[pd.Timestamp("2026-11-13")] and not flags.loc[pd.Timestamp("2026-11-23")]


def test_pre_holiday_flags():
    sess = cal.sessions("2026-06-25", "2026-12-31")
    flags = cal.pre_holiday_flags(sess)
    assert flags.loc[pd.Timestamp("2026-11-25")]         # day before Thanksgiving
    assert not flags.loc[pd.Timestamp("2026-11-27")]     # only a weekend follows
    assert flags.loc[pd.Timestamp("2026-07-02")]         # 4 July 2026 is a Saturday, observed Friday the 3rd
    assert flags.loc[pd.Timestamp("2026-12-24")]
    assert not flags.loc[pd.Timestamp("2026-11-20")]     # an ordinary Friday
    assert flags.loc[pd.Timestamp("2026-12-31")]         # last row: the next session is known from the calendar


def test_calendar_days_between_sessions():
    days = cal.calendar_days_since_previous(cal.sessions("2026-11-20", "2026-11-30"))
    # Fri 20, Mon 23, Tue 24, Wed 25, Fri 27, Mon 30
    assert list(days) == [1, 3, 1, 1, 2, 3]
