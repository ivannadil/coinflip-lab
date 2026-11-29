"""Pins for three batch-2 classes: the slow trend sleeve (card H022), the release-day rule
(card H013) and the coin-flip twin of the one-sided rebalancing rule.

The code review of 2026-11-29 built fifteen deliberately wrong versions of these classes and
the whole test suite passed with each of them in place. The classes were right; the tests
were too weak. Every test below states one behaviour from the card, its erratum or the class
docstring on a hand-built panel, with the expected weights worked out by hand in the
comments. A comment starting "catches:" names the wrong versions that fail the assertion
beside it. All fifteen are named at least once; three tests that pin something else say so.

Synthetic prices prove the software, never the market. The H013 tests also read the lab's
release calendar (data/reference/macro_release_dates.csv): dates, not prices.

night[s] runs from the close of s-1 to the open of s; day[s] from the open of s to its close.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from qlab import cal
from qlab.strategies import incubator as inc
from tests.synth import panel_from_prices


# ----------------------------------------------------------------------------- helpers

def _differences(got: pd.DataFrame, want: pd.DataFrame) -> list:
    """Sessions where two weight tables differ, as (date, got, want). Empty when equal.
    A NaN equals nothing, so a table with a NaN in it never passes."""
    assert list(got.columns) == list(want.columns), (list(got.columns), list(want.columns))
    assert got.index.equals(want.index)
    g, w = got.to_numpy(dtype=float), want.to_numpy(dtype=float)
    bad = ~np.isclose(g, w, rtol=0.0, atol=1e-12).all(axis=1)
    return [(str(got.index[i].date()), [round(float(x), 6) for x in g[i]], [round(float(x), 6) for x in w[i]])
            for i in np.flatnonzero(bad)][:6]


def _held(w: pd.DataFrame, sym: str = "SPY") -> list[str]:
    """Dates of the sessions whose weight in `sym` is not zero."""
    return [str(d.date()) for d, x in zip(w.index, w[sym].to_numpy(dtype=float)) if x != 0.0]


def _values(*tables: pd.DataFrame) -> set:
    """The distinct weights in the tables."""
    out: set = set()
    for w in tables:
        out |= {float(x) for x in np.unique(w.to_numpy(dtype=float))}
    return out


# ============================================ H022 monthly_trend and monthly_trend_basket
#
# Card: "at the close of the last session of every month: take the fund's adjusted close on
# that session and the simple average of its last ten month-end adjusted closes, that month
# included. If the close is above the average the slot is 'on' for the coming month,
# otherwise 'off'. Until ten month-ends exist the slot is off."
#
# The trend panels run from 2019-01-17 to 2020-02-14. January 2019 is cut short at the
# front, as November 2004 is in the registered run, and its last session still counts as the
# first month-end (erratum 1: ten month-ends of the test window). Thirteen month-ends:
MONTH_ENDS = ["2019-01-31", "2019-02-28", "2019-03-29", "2019-04-30", "2019-05-31", "2019-06-28", "2019-07-31",
              "2019-08-30", "2019-09-30", "2019-10-31", "2019-11-29", "2019-12-31", "2020-01-31"]
# The tenth is 2019-10-31, so November 2019 is the first month a ten-month slot can be on.
#
# Card: "A slot that is on holds its fund from the opening auction of the first session of
# the coming month to the opening auction of the first session of the month after": day[first
# session of M], then every night and day up to and including night[first session of M+1].
# Written out from the exchange calendar for each month M used below:
#               first day     last day      first night   last night
HELD = {
    "2019-09": ("2019-09-03", "2019-09-30", "2019-09-04", "2019-10-01"),
    "2019-10": ("2019-10-01", "2019-10-31", "2019-10-02", "2019-11-01"),
    "2019-11": ("2019-11-01", "2019-11-29", "2019-11-04", "2019-12-02"),
    "2019-12": ("2019-12-02", "2019-12-31", "2019-12-03", "2020-01-02"),
    "2020-01": ("2020-01-02", "2020-01-31", "2020-01-03", "2020-02-03"),
    "2020-02": ("2020-02-03", "2020-02-14", "2020-02-04", "2020-02-14"),     # the panel ends on 2020-02-14
}

# Month-end closes, January 2019 to January 2020; the tenth value is October's. "Oct" below
# is the decision at the October month-end, which sets November, and so on.
#
# RISE            100 x7, 120 x4, 100 x2
#   Oct  Jan..Oct = 7x100 + 3x120 = 1060, average 106.0; close 120 is above -> ON, November held
#   Nov  Feb..Nov = 6x100 + 4x120 = 1080, average 108.0; close 120 is above -> ON, December held
#   Dec  Mar..Dec = 5x100 + 4x120 + 100 = 1080, average 108.0; close 100 is below -> off
#   Jan  Apr..Jan = 4x100 + 4x120 + 2x100 = 1080, average 108.0; close 100 is below -> off
RISE = [100, 100, 100, 100, 100, 100, 100, 120, 120, 120, 120, 100, 100]
# FALL            the mirror image: 100 x7, 80 x4, 100 x2
#   Oct  7x100 + 3x80 = 940, average 94.0; close 80 is below -> off
#   Nov  6x100 + 4x80 = 920, average 92.0; close 80 is below -> off
#   Dec  5x100 + 4x80 + 100 = 920, average 92.0; close 100 is above -> ON, January held
#   Jan  4x100 + 4x80 + 2x100 = 920, average 92.0; close 100 is above -> ON, February held
FALL = [100, 100, 100, 100, 100, 100, 100, 80, 80, 80, 80, 100, 100]
# OLD_HIGH        200, 100 x8, 105 x3, 100
#   Oct  Jan..Oct = 200 + 8x100 + 105 = 1105, average 110.5; close 105 is below -> off
#        (the nine month-ends Feb..Oct average 905/9 = 100.6, which 105 is above)
#   Nov  Feb..Nov = 8x100 + 2x105 = 1010, average 101.0; close 105 is above -> ON, December held
#        (the eleven month-ends Jan..Nov average 1210/11 = 110.0 and the ten before November,
#         Jan..Oct, 110.5: 105 is below both)
#   Dec  Mar..Dec = 7x100 + 3x105 = 1015, average 101.5; close 105 is above -> ON, January held
#   Jan  Apr..Jan = 6x100 + 3x105 + 100 = 1015, average 101.5; close 100 is below -> off
OLD_HIGH = [200, 100, 100, 100, 100, 100, 100, 100, 100, 105, 105, 105, 100]
# OLD_LOW         20, 100 x8, 95 x3, 100
#   Oct  Jan..Oct = 20 + 8x100 + 95 = 915, average 91.5; close 95 is above -> ON, November held
#        (Feb..Oct average 895/9 = 99.4, which 95 is below)
#   Nov  Feb..Nov = 8x100 + 2x95 = 990, average 99.0; close 95 is below -> off
#        (Jan..Nov average 1010/11 = 91.8 and Jan..Oct 91.5: 95 is above both)
#   Dec  Mar..Dec = 7x100 + 3x95 = 985, average 98.5; close 95 is below -> off
#   Jan  Apr..Jan = 6x100 + 3x95 + 100 = 985, average 98.5; close 100 is above -> ON, February held
OLD_LOW = [20, 100, 100, 100, 100, 100, 100, 100, 100, 95, 95, 95, 100]
# TWO_OLD_HIGHS   200 x2, 100 x7, 110 x3, 95
#   Oct  Jan..Oct = 2x200 + 7x100 + 110 = 1210, mean 121.0; close 110 is below -> off
#        (seven of the ten closes are 100, so their median is 100, which 110 is above)
#   Nov  Feb..Nov = 200 + 7x100 + 2x110 = 1120, mean 112.0; close 110 is below -> off
#        (median still 100)
#   Dec  Mar..Dec = 7x100 + 3x110 = 1030, mean 103.0; close 110 is above -> ON, January held
#   Jan  Apr..Jan = 6x100 + 3x110 + 95 = 1025, mean 102.5; close 95 is below -> off
TWO_OLD_HIGHS = [200, 200, 100, 100, 100, 100, 100, 100, 100, 110, 110, 110, 95]
# TWO_OLD_LOWS    20 x2, 100 x7, 95 x4
#   Oct  Jan..Oct = 2x20 + 7x100 + 95 = 835, mean 83.5; close 95 is above -> ON, November held
#        (median 100, which 95 is below)
#   Nov  Feb..Nov = 20 + 7x100 + 2x95 = 910, mean 91.0; close 95 is above -> ON, December held
#        (median still 100)
#   Dec  Mar..Dec = 7x100 + 3x95 = 985, mean 98.5; close 95 is below -> off
#   Jan  Apr..Jan = 6x100 + 4x95 = 980, mean 98.0; close 95 is below -> off
TWO_OLD_LOWS = [20, 20, 100, 100, 100, 100, 100, 100, 100, 95, 95, 95, 95]
# LEVEL           96 and 104 in turn x4, then 100, 100, 101, 100, 99
#   Oct  Jan..Oct = 4x96 + 4x104 + 100 + 100 = 1000, average exactly 100.0; close 100 is
#        equal to it, not above -> off
#   Nov  Feb..Nov = 4x104 + 3x96 + 100 + 100 + 101 = 1005, average 100.5; close 101 is above
#        -> ON, December held
#   Dec  Mar..Dec = 3x96 + 3x104 + 100 + 100 + 101 + 100 = 1001, average 100.1; close 100 is below -> off
#   Jan  Apr..Jan = 3x104 + 2x96 + 100 + 100 + 101 + 100 + 99 = 1004, average 100.4; close 99 is below -> off
LEVEL = [96, 104, 96, 104, 96, 104, 96, 104, 100, 100, 101, 100, 99]
# FLAT            100 throughout: every close equals its own average, so the slot is never on.
FLAT = [100] * 13


def _trend_panel(month_end_closes: dict, elsewhere: float = 77.0, day_before: dict | None = None):
    """A panel in which a fund's close carries its listed value on each of the thirteen
    month-ends and `elsewhere` on every other session. `day_before` sets the close of the
    session just before each month-end instead. Opens are a fixed 55 and the unadjusted
    prices a flat 50, so a rule that read either would not reproduce these tests."""
    sess = cal.sessions("2019-01-17", "2020-02-14")
    closes = {}
    for sym, values in month_end_closes.items():
        assert len(values) == len(MONTH_ENDS)
        c = np.full(len(sess), float(elsewhere))
        for d, v in zip(MONTH_ENDS, (day_before or {}).get(sym, [])):
            c[sess.get_loc(pd.Timestamp(d)) - 1] = float(v)
        for d, v in zip(MONTH_ENDS, values):
            c[sess.get_loc(pd.Timestamp(d))] = float(v)
        closes[sym] = c
    p = panel_from_prices(sess, {s: [55.0] * len(sess) for s in closes}, closes)
    for raw in ("raw_o", "raw_c"):
        p.fields[raw] = pd.DataFrame(50.0, index=sess, columns=p.fields["c"].columns)
    return p


def _trend_tables(sessions: pd.DatetimeIndex, on: dict, weight: float):
    """(night, day) tables with `weight` in a fund over each month listed for it."""
    wn = pd.DataFrame(0.0, index=sessions, columns=list(on))
    wd = wn.copy()
    for sym, months in on.items():
        for m in months:
            first_day, last_day, first_night, last_night = HELD[m]
            wd.loc[first_day:last_day, sym] = weight
            wn.loc[first_night:last_night, sym] = weight
    return wn, wd


def _check_trend(p, on: dict, slot: float, months: int = 10) -> None:
    """Both classes against the months worked out by hand: monthly_trend one fund at a time
    with all the capital, and monthly_trend_basket with the same funds in equal slots."""
    for sym, held in on.items():
        wn, wd = inc.make("monthly_trend", {"symbol": sym, "months": months}).weights(p)
        want_n, want_d = _trend_tables(p.sessions, {sym: held}, 1.0)
        assert _differences(wd, want_d) == [], f"monthly_trend, {sym}, day weights"
        assert _differences(wn, want_n) == [], f"monthly_trend, {sym}, night weights"
    wn, wd = inc.make("monthly_trend_basket", {"symbols": list(on), "months": months}).weights(p)
    want_n, want_d = _trend_tables(p.sessions, on, slot)
    assert _differences(wd, want_d) == [], "monthly_trend_basket, day weights"
    assert _differences(wn, want_n) == [], "monthly_trend_basket, night weights"


def test_h022_a_slot_is_on_after_a_close_above_the_average_and_off_after_one_below():
    p = _trend_panel({"SPY": RISE, "IEF": FALL})
    # catches: on when BELOW the average instead of above. That version holds SPY in January
    # and February and IEF in November and December, the exact opposite.
    # catches: the current month left out of the average, and an 11-month average. Both need
    # eleven month-ends before they can say anything, so neither holds SPY in November. Ten
    # are enough: the tenth close is itself one of the ten.
    _check_trend(p, {"SPY": ["2019-11", "2019-12"], "IEF": ["2020-01", "2020-02"]}, slot=0.5)
    # The same in dates, for SPY. "Until ten month-ends exist the slot is off": RISE closed
    # above every average there was from August on (120 against 102.5 over eight month-ends
    # and 104.4 over nine), yet the first segment held is day[2019-11-01], the first after
    # the tenth month-end. Bought at that open, so the night before it is cash; sold at the
    # open of 2020-01-02, so that session's night is the last segment held.
    for st, weight in ((inc.make("monthly_trend"), 1.0),
                       (inc.make("monthly_trend_basket", {"symbols": ["SPY", "IEF"]}), 0.5)):
        wn, wd = st.weights(p)
        assert _held(wd)[0] == "2019-11-01" and _held(wn)[0] == "2019-11-04"
        assert _held(wd)[-1] == "2019-12-31" and _held(wn)[-1] == "2020-01-02"
        assert wd["SPY"].loc["2019-11-01"] == weight and wn["SPY"].loc["2020-01-02"] == weight


def test_h022_the_average_is_over_exactly_the_last_ten_month_ends():
    p = _trend_panel({"SPY": OLD_HIGH, "IEF": OLD_LOW})
    # November is decided at the October month-end, where January's close is the oldest of
    # the ten. catches: a 9-month average. It drops January, so it holds OLD_HIGH in November
    # (real: off) and does not hold OLD_LOW (real: on).
    # December is decided at the November month-end, where January has left the ten.
    # catches: an 11-month average, and the current month left out of the average. Both still
    # count January, so they miss OLD_HIGH in December (real: on) and hold OLD_LOW (real: off).
    _check_trend(p, {"SPY": ["2019-12", "2020-01"], "IEF": ["2019-11", "2020-02"]}, slot=0.5)


def test_h022_the_average_is_a_mean_not_a_median():
    p = _trend_panel({"SPY": TWO_OLD_HIGHS, "IEF": TWO_OLD_LOWS})
    # catches: a median instead of a mean. The median of every ten is 100, so that version
    # holds TWO_OLD_HIGHS in November, December and January (real: January only) and never
    # holds TWO_OLD_LOWS (real: November and December).
    _check_trend(p, {"SPY": ["2020-01"], "IEF": ["2019-11", "2019-12"]}, slot=0.5)


def test_h022_a_close_equal_to_the_average_leaves_the_slot_off():
    p = _trend_panel({"SPY": LEVEL, "IEF": FLAT})
    # catches: >= instead of >. That version holds LEVEL in November as well (its October
    # close of 100 equals the average of 100) and holds FLAT in every month from November.
    _check_trend(p, {"SPY": ["2019-12"], "IEF": []}, slot=0.5)


def test_h022_only_month_end_closes_enter_the_average():
    # The same month-end closes with every other close far above them (500) and far below
    # them (1). The rule reads the thirteen month-ends and nothing else, so nothing changes.
    # catches: a daily average instead of month-end closes. An average over the last 210
    # sessions sits near the other closes: at 500 no month-end close is above it and nothing
    # is ever held; at 1 every month-end close is above it and both funds are held in every
    # month from November.
    for elsewhere in (500.0, 1.0):
        p = _trend_panel({"SPY": RISE, "IEF": FALL}, elsewhere=elsewhere)
        _check_trend(p, {"SPY": ["2019-11", "2019-12"], "IEF": ["2020-01", "2020-02"]}, slot=0.5)


def test_h022_the_close_read_is_the_month_ends_own_not_the_one_before_it():
    # SPY: 100 on every month-end, while the session before each month-end follows RISE.
    #      Read at the month-end it is never above its average: never held.
    # IEF: RISE on the month-ends, while the session before each is a flat 100.
    #      Held in November and December, as RISE always is.
    p = _trend_panel({"SPY": FLAT, "IEF": RISE}, day_before={"SPY": RISE, "IEF": FLAT})
    # catches: the signal read one day early. That version sees the closes of the sessions
    # before the month-ends, so it holds SPY in November and December and never holds IEF.
    _check_trend(p, {"SPY": [], "IEF": ["2019-11", "2019-12"]}, slot=0.5)


def test_h022_five_funds_each_follow_the_rule_in_their_own_twenty_percent_slot():
    # The registered baseline: SPY, EFA, EEM, IEF, GLD with a ten-month average. Each fund
    # gets one of the paths above, so each column is worked out there.
    p = _trend_panel({"SPY": RISE, "EFA": LEVEL, "EEM": OLD_HIGH, "IEF": TWO_OLD_HIGHS, "GLD": OLD_LOW})
    on = {"SPY": ["2019-11", "2019-12"], "EFA": ["2019-12"], "EEM": ["2019-12", "2020-01"],
          "IEF": ["2020-01"], "GLD": ["2019-11", "2020-02"]}
    st = inc.make("monthly_trend_basket")
    assert st.symbols == ["SPY", "EFA", "EEM", "IEF", "GLD"] and st.params["months"] == 10
    wn, wd = st.weights(p)
    want_n, want_d = _trend_tables(p.sessions, on, 0.2)
    # catches, in the basket class on its own: all eight wrong trend versions. Inverted moves
    # every column; an 11-month average and the current month left out miss SPY in November;
    # a 9-month average holds EEM in November; a median holds IEF in November; >= holds EFA
    # in November; a daily average (other closes are 77) holds everything from November;
    # the signal read one day early holds nothing at all.
    assert _differences(wd, want_d) == [], "five funds, day weights"
    assert _differences(wn, want_n) == [], "five funds, night weights"
    assert _values(wn, wd) == {0.0, 0.2}
    # "Slots never lend to each other": the total is the number of slots on, times 20%.
    total = wd.sum(axis=1).round(12)
    assert total.loc["2019-10-31"] == 0.0           # nothing up to and including the tenth month-end
    assert total.loc["2019-11-15"] == 0.4           # SPY, GLD
    assert total.loc["2019-12-16"] == 0.6           # SPY, EFA, EEM
    assert total.loc["2020-01-15"] == 0.4           # EEM, IEF
    assert total.loc["2020-02-14"] == 0.2           # GLD
    # The declared neighbour without EEM: the same four columns in 25% slots.
    four = ["SPY", "EFA", "IEF", "GLD"]
    wn, wd = inc.make("monthly_trend_basket", {"symbols": four}).weights(p)
    want_n, want_d = _trend_tables(p.sessions, {s: on[s] for s in four}, 0.25)
    assert _differences(wd, want_d) == [], "four funds, day weights"
    assert _differences(wn, want_n) == [], "four funds, night weights"


def test_h022_the_declared_neighbours_use_eight_and_twelve_month_ends():
    # Not one of the fifteen: it pins the `months` setting, which the two neighbours on the
    # card change. Same paths, other window lengths.
    p = _trend_panel({"SPY": RISE, "IEF": OLD_LOW})
    # Eight month-ends; the first decision is at the eighth, 2019-08-30.
    #   RISE     Aug  Jan..Aug = 7x100 + 120 = 820, average 102.5; 120 above -> ON, September
    #            Sep  Feb..Sep = 6x100 + 2x120 = 840, average 105.0; 120 above -> ON, October
    #            Oct  Mar..Oct = 5x100 + 3x120 = 860, average 107.5; 120 above -> ON, November
    #            Nov  Apr..Nov = 4x100 + 4x120 = 880, average 110.0; 120 above -> ON, December
    #            Dec  May..Dec = 3x100 + 4x120 + 100 = 880, average 110.0; 100 below -> off
    #            Jan  Jun..Jan = 2x100 + 4x120 + 2x100 = 880, average 110.0; 100 below -> off
    #   OLD_LOW  Aug  Jan..Aug = 20 + 7x100 = 720, average 90.0; 100 above -> ON, September
    #            Sep  Feb..Sep = 8x100 = 800, average 100.0; 100 equal -> off
    #            Oct  Mar..Oct = 7x100 + 95 = 795, average 99.4; 95 below -> off
    #            Nov  Apr..Nov = 6x100 + 2x95 = 790, average 98.75; 95 below -> off
    #            Dec  May..Dec = 5x100 + 3x95 = 785, average 98.1; 95 below -> off
    #            Jan  Jun..Jan = 4x100 + 3x95 + 100 = 785, average 98.1; 100 above -> ON, February
    _check_trend(p, {"SPY": ["2019-09", "2019-10", "2019-11", "2019-12"], "IEF": ["2019-09", "2020-02"]},
                 slot=0.5, months=8)
    # Twelve month-ends; the first decision is at the twelfth, 2019-12-31.
    #   RISE     Dec  Jan..Dec = 7x100 + 4x120 + 100 = 1280, average 106.7; 100 below -> off
    #            Jan  Feb..Jan = 6x100 + 4x120 + 2x100 = 1280, average 106.7; 100 below -> off
    #   OLD_LOW  Dec  Jan..Dec = 20 + 8x100 + 3x95 = 1105, average 92.1; 95 above -> ON, January
    #            Jan  Feb..Jan = 8x100 + 3x95 + 100 = 1185, average 98.75; 100 above -> ON, February
    _check_trend(p, {"SPY": [], "IEF": ["2020-01", "2020-02"]}, slot=0.5, months=12)
    # Ten month-ends, for comparison (worked out at the top): a different answer each time.
    _check_trend(p, {"SPY": ["2019-11", "2019-12"], "IEF": ["2019-11", "2020-02"]}, slot=0.5)


# ============================================================= H013 macro_event_day
#
# Card: "For every release day t: buy SPY in the closing auction of session t-1 and sell it
# in the closing auction of session t. The returns earned are night[t] and day[t]. Every
# other segment is cash." Position size 100%. The rule reads the calendar and never a price,
# so the prices in these panels are flat.

def _flat_panel(start: str, end: str):
    sess = cal.sessions(start, end)
    return panel_from_prices(sess, {"SPY": [100.0] * len(sess)}, {"SPY": [100.0] * len(sess)})


# The six releases of the first quarter of 2019 (calendar rows, all `scheduled` 1).
PAYROLLS_Q1_2019 = ["2019-01-04", "2019-02-01", "2019-03-08"]
CPI_Q1_2019 = ["2019-01-11", "2019-02-13", "2019-03-12"]
BOTH_Q1_2019 = ["2019-01-04", "2019-01-11", "2019-02-01", "2019-02-13", "2019-03-08", "2019-03-12"]

# Erratum 1: the ten releases from 1994 to 2021 that fell on Good Friday, when the exchange
# is closed, each with the session that follows it (the Monday after Easter). Eight are
# payrolls reports; 2017-04-14 and 2020-04-10 are CPI reports.
GOOD_FRIDAY_RELEASES = {
    "1994-04-01": "1994-04-04", "1996-04-05": "1996-04-08", "1999-04-02": "1999-04-05", "2007-04-06": "2007-04-09",
    "2010-04-02": "2010-04-05", "2012-04-06": "2012-04-09", "2015-04-03": "2015-04-06", "2017-04-14": "2017-04-17",
    "2020-04-10": "2020-04-13", "2021-04-02": "2021-04-05",
}


def test_h013_releases_with_an_empty_scheduled_value_are_traded_and_delayed_ones_are_not():
    # Card: "Rows with scheduled 0 (13 delayed or moved releases) are left out because their
    # dates were not on the calendar in advance. Rows with an empty scheduled value (1994 to
    # 1996 and five later rows) are kept."
    #
    # February and March 1994 hold the first four rows of the calendar. Like nearly all of
    # 1994 to 1996, their `scheduled` value is empty.
    first_four = ["1994-02-04", "1994-02-17", "1994-03-04", "1994-03-16"]
    wn, wd = inc.make("macro_event_day").weights(_flat_panel("1994-02-01", "1994-03-31"))
    # catches: the 1994 to 1996 rows (empty `scheduled` value) dropped. That version holds
    # nothing here.
    assert _held(wn) == first_four and _held(wd) == first_four
    # The last quarter of 2013 has six rows. The shutdown delayed four of them (10-22, 10-30,
    # 11-08, 11-20: scheduled 0, left out). The two December releases have an empty value
    # (the schedule page was edited after the shutdown) and are kept.
    wn, wd = inc.make("macro_event_day").weights(_flat_panel("2013-10-01", "2013-12-31"))
    # catches: the same wrong version (it holds nothing in this quarter either).
    assert _held(wn) == ["2013-12-06", "2013-12-17"] and _held(wd) == ["2013-12-06", "2013-12-17"]
    # The same through the loader. Card: "662 usable release days from February 1994 to
    # December 2021" (calendar rows; see the erratum test below for how many are sessions).
    dates = inc.load_macro_dates(("CPI", "EMPSIT"))
    to_2021 = dates[dates <= pd.Timestamp("2021-12-31")]
    assert to_2021.min() == pd.Timestamp("1994-02-04")
    assert len(to_2021) == 662                         # catches: the same (593 without the empty rows)
    for kept in first_four + ["1995-06-02", "1996-12-12", "2013-12-06", "2013-12-17"]:
        assert pd.Timestamp(kept) in dates, kept
    for left_out in ("1996-01-19", "1996-02-01", "1996-02-28", "1998-11-05",
                     "2013-10-22", "2013-10-30", "2013-11-08", "2013-11-20"):
        assert pd.Timestamp(left_out) not in dates, left_out


def test_h013_a_release_on_a_day_the_market_is_closed_is_not_traded():
    # The March 2021 payrolls report came out on Good Friday, 2021-04-02. The sessions either
    # side of it are Thursday 04-01 and Monday 04-05. Erratum 1, reading 1, the registered
    # behaviour: "A release on a closed day has no session, so the rule never holds for it."
    # The only release with a session in these four weeks is CPI on Tuesday 04-13.
    p = _flat_panel("2021-03-22", "2021-04-16")
    assert pd.Timestamp("2021-04-02") in inc.load_macro_dates(("EMPSIT",)) and not cal.is_session("2021-04-02")
    wn, wd = inc.make("macro_event_day").weights(p)
    # catches: a release on Good Friday rolled to the next session instead of skipped. That
    # version also holds night and day of Monday 2021-04-05.
    assert _held(wn) == ["2021-04-13"] and _held(wd) == ["2021-04-13"]
    assert wn["SPY"].loc["2021-04-05"] == 0.0 and wd["SPY"].loc["2021-04-05"] == 0.0
    assert wn["SPY"].loc["2021-04-01"] == 0.0 and wd["SPY"].loc["2021-04-01"] == 0.0   # nor moved back a session
    # Payrolls only: nothing at all to trade in these four weeks.
    wn, wd = inc.make("macro_event_day", {"reports": "EMPSIT"}).weights(p)
    assert _held(wn) == [] and _held(wd) == []
    # The same for a CPI release: March 2017's came out on Good Friday 2017-04-14 (the next
    # session is Monday 04-17). April 2017 keeps only its payrolls day, Friday 04-07.
    p = _flat_panel("2017-04-03", "2017-04-28")
    wn, wd = inc.make("macro_event_day").weights(p)
    assert _held(wn) == ["2017-04-07"] and _held(wd) == ["2017-04-07"]
    wn, wd = inc.make("macro_event_day", {"reports": "CPI"}).weights(p)
    assert _held(wn) == [] and _held(wd) == []


def test_h013_the_registered_reading_trades_652_sessions_not_662():
    # Erratum 1 gives two readings for the ten Good Friday releases. Reading 1, "no session,
    # no trade", is what the pre-lockbox run used: 652 trades. Reading 2, "move each to the
    # next session", gives 662. The window is the registered run's, 1993-01-29 to 2021-12-31.
    p = _flat_panel("1993-01-29", "2021-12-31")
    wn, wd = inc.make("macro_event_day").weights(p)
    dates = inc.load_macro_dates(("CPI", "EMPSIT"))
    rows = dates[(dates >= p.sessions[0]) & (dates <= p.sessions[-1])]
    assert len(rows) == 662                            # the card's count: calendar rows, not sessions
    held = _held(wd)
    # catches: the two readings of the erratum not told apart. Reading 2 holds 662 sessions.
    assert len(held) == 652
    assert _held(wn) == held and _values(wn, wd) == {0.0, 1.0}
    for release, next_session in GOOD_FRIDAY_RELEASES.items():
        assert pd.Timestamp(release) in dates and pd.Timestamp(release) not in p.sessions, release
        # catches: the same, one release at a time (reading 2 holds each of these Mondays).
        assert wn["SPY"].loc[next_session] == 0.0 and wd["SPY"].loc[next_session] == 0.0, release
    # "The calendar starts in February 1994, so 1993 has no trades."
    assert held[0] == "1994-02-04" and held[-1] == "2021-12-10"
    assert set(held) <= set(rows.strftime("%Y-%m-%d"))                 # nothing is held that is not a release day
    # By report, as the registered run's two neighbours traded (research/reports/H013/prelock.json):
    # 331 calendar rows each; CPI loses its two Good Fridays, payrolls its eight.
    for report, sessions in (("CPI", 329), ("EMPSIT", 323)):
        day = inc.make("macro_event_day", {"reports": report}).weights(p)[1]
        assert len(_held(day)) == sessions, report


def test_h013_segment_night_keeps_the_night_before_the_open_and_day_the_session_itself():
    # Neighbours on the card: "night only (close to open)" and "day only (open to close)".
    # night[t] is the close of t-1 to the open of t, the segment the 08:30 number lands in.
    p = _flat_panel("2019-01-02", "2019-03-29")
    for params in ({}, {"segment": "both"}):
        wn, wd = inc.make("macro_event_day", params).weights(p)
        assert _held(wn) == BOTH_Q1_2019 and _held(wd) == BOTH_Q1_2019 and _values(wn, wd) == {0.0, 1.0}
    # catches: night and day swapped for the `segment` setting. That version gives "night"
    # the day weights and "day" the night weights, so each assertion below fails on its own.
    wn, wd = inc.make("macro_event_day", {"segment": "night"}).weights(p)
    assert _held(wn) == BOTH_Q1_2019 and _held(wd) == [] and _values(wn) == {0.0, 1.0}
    wn, wd = inc.make("macro_event_day", {"segment": "day"}).weights(p)
    assert _held(wn) == [] and _held(wd) == BOTH_Q1_2019 and _values(wd) == {0.0, 1.0}


def test_h013_cpi_only_and_payrolls_only_each_read_their_own_dates():
    # Neighbours on the card: "CPI days only" and "payrolls days only".
    p = _flat_panel("2019-01-02", "2019-03-29")
    # catches: reports="CPI" also reading payroll dates. That version holds all six sessions.
    wn, wd = inc.make("macro_event_day", {"reports": "CPI"}).weights(p)
    assert _held(wn) == CPI_Q1_2019 and _held(wd) == CPI_Q1_2019
    wn, wd = inc.make("macro_event_day", {"reports": "EMPSIT"}).weights(p)
    assert _held(wn) == PAYROLLS_Q1_2019 and _held(wd) == PAYROLLS_Q1_2019
    wn, wd = inc.make("macro_event_day", {"reports": "CPI,EMPSIT"}).weights(p)
    assert _held(wn) == BOTH_Q1_2019 and _held(wd) == BOTH_Q1_2019
    # The same through the loader.
    cpi, payrolls = inc.load_macro_dates(("CPI",)), inc.load_macro_dates(("EMPSIT",))
    for d in CPI_Q1_2019:
        assert pd.Timestamp(d) in cpi and pd.Timestamp(d) not in payrolls, d
    for d in PAYROLLS_Q1_2019:
        assert pd.Timestamp(d) in payrolls and pd.Timestamp(d) not in cpi, d     # catches: the same


# =================================================== rebalance_flow_side and its coin-flip twin
#
# Docstrings: side="stock" owns the stock fund only on the sessions where the two-sided rule
# would own it, side="bond" the bond fund only where that rule would own it; every other
# session is cash. The twin is "the parent's twin (same window sessions, a monthly coin picks
# stock or bond), with the other side's picks left in cash. So in each month the coin decides
# whether this side is held over the whole window."
#
# Hand-built panel, 2019-01-02 to 2019-04-30. The bond fund IEF never moves. SPY moves six
# times, at the close of the session shown. The simulated balanced fund starts each month 60%
# in stocks, and with bonds flat a stock move of r takes a stock share w to
# w(1+r) / (w(1+r) + 1 - w):
#   Jan 15   100 -> 110  (+10%)     0.600 -> 0.660 / 1.060 = 62.3%   overweight: the rule holds bonds
#   Feb 15   110 ->  99  (-10%)     0.600 -> 0.540 / 0.940 = 57.4%   underweight: it holds stocks
#   Mar 15    99 -> 110  (+11.1%)   0.600 -> 0.667 / 1.067 = 62.5%   overweight
#   Mar 26   110 ->  88  (-20%)     0.625 -> 0.500 / 0.875 = 57.1%   underweight
#   Apr 15    88 ->  80  (-9.1%)    0.600 -> 0.545 / 0.945 = 57.7%   underweight
#   Apr 26    80 -> 100  (+25%)     0.577 -> 0.721 / 1.144 = 63.0%   overweight
# The window is the last five sessions of a month, and a window session s acts on the share
# after the close of s-1 (lag 0). So January's window is all bonds and February's all stocks.
# March 26 is March's second window session: 03-25 and 03-26 are bonds, and the fall at the
# 03-26 close turns 03-27, 03-28 and 03-29 to stocks. April 26 is April's third: 04-24, 04-25
# and 04-26 are stocks, and the jump at the 04-26 close turns 04-29 and 04-30 to bonds.
WINDOW = {
    "2019-01": ["2019-01-25", "2019-01-28", "2019-01-29", "2019-01-30", "2019-01-31"],
    "2019-02": ["2019-02-22", "2019-02-25", "2019-02-26", "2019-02-27", "2019-02-28"],
    "2019-03": ["2019-03-25", "2019-03-26", "2019-03-27", "2019-03-28", "2019-03-29"],
    "2019-04": ["2019-04-24", "2019-04-25", "2019-04-26", "2019-04-29", "2019-04-30"],
}
STOCK_SESSIONS = WINDOW["2019-02"] + ["2019-03-27", "2019-03-28", "2019-03-29", "2019-04-24", "2019-04-25", "2019-04-26"]
BOND_SESSIONS = WINDOW["2019-01"] + ["2019-03-25", "2019-03-26", "2019-04-29", "2019-04-30"]
SIDES = (("stock", "SPY", "IEF", STOCK_SESSIONS), ("bond", "IEF", "SPY", BOND_SESSIONS))


def _flow_panel():
    sess = cal.sessions("2019-01-02", "2019-04-30")
    spy = pd.Series(np.nan, index=sess)
    for first, level in (("2019-01-02", 100.0), ("2019-01-15", 110.0), ("2019-02-15", 99.0), ("2019-03-15", 110.0),
                         ("2019-03-26", 88.0), ("2019-04-15", 80.0), ("2019-04-26", 100.0)):
        spy.loc[first:] = level
    flat = [100.0] * len(sess)
    return panel_from_prices(sess, {"SPY": [90.0] * len(sess), "IEF": [90.0] * len(sess)},
                             {"SPY": spy.to_numpy(), "IEF": flat})


def _in_month(dates: list[str], month: str) -> list[str]:
    return [d for d in dates if d.startswith(month)]


def test_one_side_holds_its_own_fund_where_the_two_sided_rule_does_and_cash_elsewhere():
    # Not one of the fifteen: the rule itself on the hand-built panel, so that the twin tests
    # below start from sessions checked against the working above.
    p = _flow_panel()
    pn, pd_ = inc.make("rebalance_flow").weights(p)
    assert _held(pd_, "SPY") == STOCK_SESSIONS and _held(pd_, "IEF") == BOND_SESSIONS
    assert _differences(pn, pd_) == []
    for side, own, other, sessions in SIDES:
        wn, wd = inc.make("rebalance_flow_side", {"side": side}).weights(p)
        assert _held(wd, own) == sessions and _held(wn, own) == sessions
        assert _held(wd, other) == [] and _held(wn, other) == []
        assert _values(wn, wd) == {0.0, 1.0}


def test_one_side_twin_holds_a_whole_window_or_nothing_never_a_part_of_one():
    # Seen month by month over forty seeds: the twin holds this side's fund on all five window
    # sessions of the month or on none of them, and both happen. It never holds the other fund.
    p = _flow_panel()
    for side, own, other, _ in SIDES:
        st = inc.make("rebalance_flow_side", {"side": side})
        seen = {m: set() for m in WINDOW}
        for seed in range(40):
            tn, td = st.null_weights(p, np.random.default_rng(seed))
            assert _differences(tn, td) == [] and _values(tn, td) <= {0.0, 1.0}
            assert _held(td, other) == []
            for m in WINDOW:
                seen[m].add(tuple(_in_month(_held(td, own), m)))
        for m, days in WINDOW.items():
            # catches: a twin equal to the strategy itself. With side "stock" the rule is in
            # cash all January (stocks were overweight) and holds all of February, so that
            # twin never holds January and never lets go of February; in March and April it
            # holds the same three sessions of the five every time. (Side "bond": all of
            # January, none of February, the other two sessions of March and of April.)
            # catches: a twin that is a random half of the strategy's own trades. It can only
            # hold what the rule itself holds: with side "stock" nothing in January and three
            # of the five in March and April, never a whole window there.
            assert seen[m] == {(), tuple(days)}, (side, m, seen[m])


def test_one_side_twin_is_the_two_sided_twin_with_the_other_fund_left_in_cash():
    # The coin of each month is read off the two-sided rule's own twin under the same seed:
    # that twin holds one fund, and only that fund, over the month's whole window. The
    # one-sided twin must hold exactly the windows its fund won, and nothing else.
    p = _flow_panel()
    parent = inc.make("rebalance_flow")
    coins = {m: set() for m in WINDOW}
    for seed in range(40):
        _, td = parent.null_weights(p, np.random.default_rng(seed))
        won = {"SPY": [], "IEF": []}
        for m, days in WINDOW.items():
            spy, ief = _in_month(_held(td, "SPY"), m), _in_month(_held(td, "IEF"), m)
            assert (spy, ief) in ((days, []), ([], days)), (seed, m)
            won["SPY" if spy else "IEF"] += days
            coins[m].add("SPY" if spy else "IEF")
        for side, own, other, _ in SIDES:
            tn, td_side = inc.make("rebalance_flow_side", {"side": side}).null_weights(p, np.random.default_rng(seed))
            # catches: a twin equal to the strategy itself (it holds the same eleven or nine
            # sessions whatever the coins say), and a twin that is a random half of the
            # strategy's own trades (it leaves out every window session the rule itself skips).
            assert _held(td_side, own) == won[own] and _held(tn, own) == won[own], (side, seed)
            assert _held(td_side, other) == [] and _held(tn, other) == [], (side, seed)
    assert all(c == {"SPY", "IEF"} for c in coins.values())      # each month's coin fell both ways


def test_one_side_twin_stays_on_the_sessions_the_two_sided_rule_trades():
    # Not one of the fifteen. The parent's twin holds the "same sessions in the market" as the
    # two-sided rule, so the one-sided twin, built from it, never trades a window session that
    # rule sits out. With a threshold of 2.4 weight points the drifts worked out above give:
    #   January   +2.3 points, inside the threshold: the two-sided rule is in cash all window
    #   February  -2.6: stocks on all five sessions
    #   March     +2.5, then -2.9: bonds on 03-25 and 03-26, stocks on 03-27, 03-28 and 03-29
    #   April     -2.3, inside the threshold: cash on 04-24, 04-25 and 04-26;
    #             then +3.0: bonds on 04-29 and 04-30
    # So the twin of either side can hold nothing in January, all five sessions in February
    # and in March, and only 04-29 and 04-30 in April.
    p = _flow_panel()
    _, pd_ = inc.make("rebalance_flow", {"threshold": 0.024}).weights(p)
    assert _held(pd_, "SPY") == WINDOW["2019-02"] + ["2019-03-27", "2019-03-28", "2019-03-29"]
    assert _held(pd_, "IEF") == ["2019-03-25", "2019-03-26", "2019-04-29", "2019-04-30"]
    can_hold = {"2019-01": [], "2019-02": WINDOW["2019-02"], "2019-03": WINDOW["2019-03"],
                "2019-04": ["2019-04-29", "2019-04-30"]}
    for side, own, other, _ in SIDES:
        st = inc.make("rebalance_flow_side", {"side": side, "threshold": 0.024})
        seen = {m: set() for m in WINDOW}
        for seed in range(40):
            tn, td = st.null_weights(p, np.random.default_rng(seed))
            assert _differences(tn, td) == [] and _held(td, other) == []
            for m in WINDOW:
                seen[m].add(tuple(_in_month(_held(td, own), m)))
        for m, days in can_hold.items():
            # catches: a twin built on the calendar window instead of the two-sided rule's own
            # sessions. It holds all five sessions of January and of April.
            assert seen[m] == ({(), tuple(days)} if days else {()}), (side, m, seen[m])
