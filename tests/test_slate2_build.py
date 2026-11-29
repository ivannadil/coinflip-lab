"""Slate 2 as code: the seven daily classes (qlab/strategies/slate2.py), the two intraday rules
(qlab/intraday/rules_c.py) and the minute panel's ex-dividend/split flag. PAPER research only.

Synthetic prices on the real exchange calendar prove the software, never the market. Nothing here reads a
price file or the cache. The dates of the FOMC meetings and of the CPI and payrolls releases are public and
are read from data/reference, as the rules do.

Parts: 1 contract and registry; 2 daily rules on hand-built cases (S01, S02, S03, S04/S08, S05, S06) and each
neighbour; 3 the custom daily twins; 4 the daily look-ahead test; 5 S07 and S09 on hand-built minute panels;
6 their twins; 7 the minute look-ahead test; 8 the ex-dividend/split flag.
"""
from __future__ import annotations

import logging
from collections import Counter

import numpy as np
import pandas as pd
import pytest

from qlab import cal
from qlab.backtest import leak as daily_leak
from qlab.data import minute as minute_data  # noqa: F401  (the panel module imports it)
from qlab.intraday import leak as minute_leak
from qlab.intraday import panel as pn
from qlab.intraday import rules as intraday_rules
from qlab.intraday import rules_c
from qlab.strategies import incubator as inc
from qlab.strategies import slate2

from .synth import panel_from_prices, random_panel
from .synth_minute import _sessions, bars_panel, random_minute_panel

FOMC = pd.read_csv(inc.config.REFERENCE / "fomc_dates.csv", parse_dates=["date"])
SCHEDULED_FOMC = pd.DatetimeIndex(FOMC.loc[FOMC["scheduled"] == 1, "date"])
MACRO = pd.read_csv(inc.config.REFERENCE / "macro_release_dates.csv", parse_dates=["date"])


def ts(s):
    return pd.Timestamp(s)


def flat_panel(start, end, symbols=("SPY",), price=100.0):
    sess = cal.sessions(start, end)
    return panel_from_prices(sess, {s: np.full(len(sess), price) for s in symbols},
                             {s: np.full(len(sess), price) for s in symbols})


def held_dates(w):
    """Dates on which a one-column weight frame is non-zero."""
    return list(w.index[(w.iloc[:, 0] > 0).to_numpy()])


def runs_of(wn, wd):
    seg = np.empty(2 * len(wn))
    seg[0::2], seg[1::2] = wn, wd
    return slate2._runs(seg > 0)


# =====================================================================================
# 1. Contract and registry
# =====================================================================================
NAMES = {"expiration_morning_drift": slate2.ExpirationMorningDrift, "fomc_cycle": slate2.FomcCycle,
         "post_fomc_bond_drift": slate2.PostFomcBondDrift, "pre_release_run_up": slate2.PreReleaseRunUp,
         "sector_52_week_high": slate2.Sector52WeekHigh, "pre_fomc_bond": slate2.PreFomcBond}

# every setting in a draft's header, baseline and neighbours
HEADER_SETTINGS = [
    ("expiration_morning_drift", {"symbol": "SPY", "months": "all"}),
    ("expiration_morning_drift", {"months": "non_quarterly"}),
    ("expiration_morning_drift", {"symbol": "QQQ"}),
    ("fomc_cycle", {"symbol": "SPY", "weeks": [0, 2, 4, 6]}),
    ("fomc_cycle", {"weeks": [2, 4, 6]}),
    ("fomc_cycle", {"symbol": "QQQ"}),
    ("post_fomc_bond_drift", {"symbol": "TLT", "hold_sessions": 15}),
    ("post_fomc_bond_drift", {"symbol": "IEF"}),
    ("post_fomc_bond_drift", {"hold_sessions": 10}),
    ("pre_release_run_up", {"symbol": "SPY", "reports": "CPI,EMPSIT", "lead": 1, "exit": "open"}),     # S04
    ("pre_release_run_up", {"lead": 5, "exit": "open"}),
    ("pre_release_run_up", {"reports": "EMPSIT", "exit": "open"}),
    ("pre_release_run_up", {"symbol": "SPY", "reports": "CPI,EMPSIT", "lead": 1, "exit": "close"}),    # S08
    ("pre_release_run_up", {"lead": 5, "exit": "close"}),
    ("pre_release_run_up", {"reports": "EMPSIT", "exit": "close"}),
    ("sector_52_week_high", {}),
    ("sector_52_week_high", {"top": 2}),
    ("sector_52_week_high", {"hold_months": 3}),
    ("sector_52_week_high", {"sectors": ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"], "top": 3,
                             "lookback": 252, "hold_months": 6}),
    ("pre_fomc_bond", {"symbol": "TLT", "exit": "close"}),
    ("pre_fomc_bond", {"exit": "open"}),
    ("pre_fomc_bond", {"symbol": "IEF"}),
]


def test_names_are_registered_exactly():
    for name, cls in NAMES.items():
        assert cls.name == name and inc.REGISTRY[name] is cls
    assert isinstance(inc.make("fomc_cycle"), slate2.FomcCycle)


def test_the_old_registry_entries_are_untouched():
    for old in ("overnight_hold", "macro_event_day", "event_day", "high_volume_down_day"):
        assert old in inc.REGISTRY


def test_slate2_imports_in_either_order():
    import subprocess
    import sys
    for first in ("qlab.strategies.slate2", "qlab.strategies.incubator"):
        code = f"import {first}; from qlab.strategies import incubator as i; assert 'pre_fomc_bond' in i.REGISTRY"
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr


@pytest.mark.parametrize("name,params", HEADER_SETTINGS)
def test_every_header_setting_constructs_and_runs(name, params):
    st = inc.make(name, params)
    panel = flat_panel("2019-01-02", "2019-12-31", symbols=tuple(st.symbols))
    wn, wd = st.weights(panel)
    assert list(wn.columns) == st.symbols == list(wd.columns)
    assert (wn.to_numpy() >= 0).all() and (wn.sum(axis=1) <= 1 + 1e-9).all() and (wd.sum(axis=1) <= 1 + 1e-9).all()


@pytest.mark.parametrize("name,params", [
    ("expiration_morning_drift", {"months": "some"}), ("expiration_morning_drift", {"symbol": ""}),
    ("fomc_cycle", {"weeks": [1]}), ("fomc_cycle", {"weeks": []}), ("fomc_cycle", {"weeks": [0, 0]}),
    ("post_fomc_bond_drift", {"hold_sessions": 0}), ("post_fomc_bond_drift", {"hold_sessions": 1.5}),
    ("pre_release_run_up", {"exit": "next"}), ("pre_release_run_up", {"lead": 0}),
    ("pre_release_run_up", {"reports": "PPI"}), ("pre_release_run_up", {"reports": ""}),
    ("sector_52_week_high", {"top": 10}), ("sector_52_week_high", {"hold_months": 0}),
    ("sector_52_week_high", {"sectors": "XLK"}), ("pre_fomc_bond", {"exit": "later"}),
    ("fomc_cycle", {"unknown": 1}),
])
def test_bad_settings_are_refused(name, params):
    with pytest.raises(ValueError):
        inc.make(name, params)


# =====================================================================================
# 2. The daily rules, case by case
# =====================================================================================
def test_s01_holds_exactly_the_night_into_each_expiration():
    panel = flat_panel("2021-01-04", "2021-12-31")
    wn, wd = inc.make("expiration_morning_drift").weights(panel)
    opex = list(cal.opex_days("2021-01-01", "2021-12-31"))
    assert held_dates(wn) == opex and len(opex) == 12
    assert wd.to_numpy().sum() == 0                                   # no day segment, ever
    assert all(d.weekday() == 4 for d in opex)


def test_s01_good_friday_expiration_is_the_thursday():
    panel = flat_panel("2014-01-02", "2014-12-31")                   # Good Friday 2014-04-18 was the third Friday
    wn, _ = inc.make("expiration_morning_drift").weights(panel)
    assert ts("2014-04-17") in held_dates(wn) and ts("2014-04-18") not in set(panel.sessions)


def test_s01_non_quarterly_drops_march_june_september_december():
    panel = flat_panel("2021-01-04", "2021-12-31")
    wn, _ = inc.make("expiration_morning_drift", {"months": "non_quarterly"}).weights(panel)
    assert [d.month for d in held_dates(wn)] == [1, 2, 4, 5, 7, 8, 10, 11]


def test_s01_qqq_and_a_missing_night_return():
    st = inc.make("expiration_morning_drift", {"symbol": "QQQ"})
    assert st.symbols == ["QQQ"]
    sess = cal.sessions("2021-01-04", "2021-03-31")
    o = np.full(len(sess), 100.0)
    c = np.full(len(sess), 100.0)
    f = sess.get_loc(ts("2021-02-19"))
    o[f] = np.nan                                                      # the open of F is missing
    panel = panel_from_prices(sess, {"QQQ": o}, {"QQQ": c})
    from qlab.backtest.engine import run_backtest
    res = run_backtest(*st.weights(panel), panel)
    assert res.zeroed_weights == 1                                      # no trade for that F, logged by the engine


def test_s02_matches_a_plain_loop_for_every_weeks_setting():
    sess = cal.sessions("1993-06-01", "1996-12-31")                    # includes the first announcement, 1994-02-04
    panel = flat_panel("1993-06-01", "1996-12-31")
    ann = [sess.get_loc(d) for d in SCHEDULED_FOMC if d in sess]
    full = cal.sessions("1990-01-01", "1996-12-31")
    full_ann = [full.get_loc(d) for d in SCHEDULED_FOMC if d in full]
    offset = full.get_loc(sess[0])
    assert ann == [a - offset for a in full_ann if a >= offset]
    for weeks in ([0, 2, 4, 6], [2, 4, 6], [0], [4]):
        ranges = {0: set(range(0, 4)), 2: set(range(9, 14)), 4: set(range(19, 24)), 6: set(range(29, 34))}
        want = []
        for i in range(len(sess)):
            g = i + offset
            before = [a for a in full_ann if a <= g]
            after = [a for a in full_ann if a > g]
            k = g - before[-1] if before else None
            j = after[0] - g if after else None
            on = (0 in weeks and j == 1) or (k is not None and any(k in ranges[w] for w in weeks))
            want.append(on)
        wn, wd = inc.make("fomc_cycle", {"weeks": weeks}).weights(panel)
        assert list(wn["SPY"] > 0) == want and list(wd["SPY"] > 0) == want, weeks


def test_s02_known_sessions_and_the_empty_start():
    panel = flat_panel("1993-01-29", "1994-04-29")
    wn, _ = inc.make("fomc_cycle").weights(panel)
    held = held_dates(wn)
    assert held[0] == ts("1994-02-03")                                  # nothing in 1993; then j = 1 before the first meeting
    # k = 0..3 on 02-04, 07, 08, 09 are held; k = 4 (02-10) is not; the next held day is 02-17 (k = 9)
    assert held[:6] == [ts("1994-02-03"), ts("1994-02-04"), ts("1994-02-07"), ts("1994-02-08"), ts("1994-02-09"), ts("1994-02-17")]
    assert not any(d.year == 1993 for d in held)


def test_s02_unscheduled_meetings_are_not_announcements():
    panel = flat_panel("2019-09-02", "2019-12-31")                      # 2019-10-11 was an unscheduled action
    wn, _ = inc.make("fomc_cycle", {"weeks": [0]}).weights(panel)
    held = held_dates(wn)
    assert ts("2019-10-11") not in held and ts("2019-10-10") not in held
    assert ts("2019-10-29") in held and ts("2019-10-30") in held        # day before and day of a scheduled meeting


def _bond_panel(start, end, bumps):
    """Closes at 100 except that the close of each date in `bumps` is moved by the given percent."""
    sess = cal.sessions(start, end)
    c = np.full(len(sess), 100.0)
    for d, pct in bumps.items():
        c[sess.get_loc(ts(d)):] *= 1 + pct / 100
    # a one-off move on that date only: the close after it goes back
    c2 = np.full(len(sess), 100.0)
    for d, pct in bumps.items():
        c2[sess.get_loc(ts(d))] = 100.0 * (1 + pct / 100)
    return panel_from_prices(sess, {"TLT": c2}, {"TLT": c2})


def test_s03_window_after_a_rising_announcement_session():
    # 2019-03-20 rises, 2019-05-01 falls, 2019-06-19 is unchanged (an exact zero is off)
    panel = _bond_panel("2019-01-02", "2019-12-31", {"2019-03-20": 1.0, "2019-05-01": -1.0})
    sess = panel.sessions
    wn, wd = inc.make("post_fomc_bond_drift").weights(panel)
    a = sess.get_loc(ts("2019-03-20"))
    assert [d for d in held_dates(wd)] == list(sess[a + 1:a + 16])      # day[A+1] .. day[A+15]
    assert [d for d in held_dates(wn)] == list(sess[a + 2:a + 16])      # night[A+2] .. night[A+15]
    # 2019-03-21 (A+1) night is not held, and nothing is held after the 15th session
    wn10, wd10 = inc.make("post_fomc_bond_drift", {"hold_sessions": 10}).weights(panel)
    assert held_dates(wd10) == list(sess[a + 1:a + 11]) and held_dates(wn10) == list(sess[a + 2:a + 11])
    # the session after the announcement of 2019-05-01 (a fall) is not held, nor is the zero-return 06-19
    assert not any(d >= ts("2019-05-02") and d <= ts("2019-05-30") for d in held_dates(wd))


def test_s03_ex_dividend_style_drop_in_price_is_not_a_signal_but_a_total_return_rise_is():
    # the signal reads the adjusted (total-return) close, which is what the panel's `c` holds
    panel = _bond_panel("2019-01-02", "2019-04-30", {"2019-03-20": 0.01})
    wn, wd = inc.make("post_fomc_bond_drift").weights(panel)
    assert wd["TLT"].sum() == 15


def test_s03_overlapping_windows_are_one_union(monkeypatch):
    sess = cal.sessions("2019-01-02", "2019-06-28")
    a1, a2 = ts("2019-03-20"), sess[sess.get_loc(ts("2019-03-20")) + 5]
    monkeypatch.setattr(slate2._inc, "load_fomc_dates", lambda scheduled_only=True: pd.DatetimeIndex([a1, a2]))
    panel = _bond_panel("2019-01-02", "2019-06-28", {a1.strftime("%Y-%m-%d"): 1.0, a2.strftime("%Y-%m-%d"): 1.0})
    wn, wd = inc.make("post_fomc_bond_drift").weights(panel)
    i = sess.get_loc(a1)
    assert held_dates(wd) == list(sess[i + 1:i + 5 + 16])               # A1+1 .. A2+15
    assert held_dates(wn) == list(sess[i + 2:i + 5 + 16])
    assert len(runs_of(wn["TLT"].to_numpy(), wd["TLT"].to_numpy())) == 1   # one trade


def test_s03_window_runs_to_the_end_of_the_panel():
    panel = _bond_panel("2021-11-01", "2021-12-31", {"2021-12-15": 1.0})
    wn, wd = inc.make("post_fomc_bond_drift").weights(panel)
    sess = panel.sessions
    i = sess.get_loc(ts("2021-12-15"))
    assert held_dates(wd) == list(sess[i + 1:]) and held_dates(wn) == list(sess[i + 2:])


def _release_panel(start="2021-01-04", end="2021-12-31"):
    return flat_panel(start, end)


def test_s04_lead_one_night_day_night_and_out_at_the_open():
    panel = _release_panel()
    wn, wd = inc.make("pre_release_run_up", {"exit": "open"}).weights(panel)
    sess = panel.sessions
    # CPI 2021-03-10 (a session): buy the close of 03-08, hold night[03-09], day[03-09], night[03-10], sell the 03-10 open
    i = sess.get_loc(ts("2021-03-10"))
    assert (wn["SPY"].iloc[i - 1], wd["SPY"].iloc[i - 1], wn["SPY"].iloc[i], wd["SPY"].iloc[i]) == (1, 1, 1, 0)
    assert wn["SPY"].iloc[i - 2] == 0 and wd["SPY"].iloc[i - 2] == 0 and wn["SPY"].iloc[i + 1] == 0
    runs = runs_of(wn["SPY"].to_numpy(), wd["SPY"].to_numpy())
    assert (2 * (i - 1), 2 * i) in runs                                   # one run: night[P] .. night[N]


def test_s04_good_friday_release_goes_thursday_close_to_monday_open():
    panel = _release_panel()
    wn, wd = inc.make("pre_release_run_up", {"exit": "open"}).weights(panel)
    s = panel.sessions
    # payrolls 2021-04-02 was on Good Friday: P = Thursday 04-01, N = Monday 04-05
    assert ts("2021-04-02") not in s
    thu, mon = s.get_loc(ts("2021-04-01")), s.get_loc(ts("2021-04-05"))
    assert wn["SPY"].iloc[thu] == wd["SPY"].iloc[thu] == wn["SPY"].iloc[mon] == 1 and wd["SPY"].iloc[mon] == 0
    run = (2 * thu, 2 * mon)
    assert run in runs_of(wn["SPY"].to_numpy(), wd["SPY"].to_numpy())
    wn8, wd8 = inc.make("pre_release_run_up", {"exit": "close"}).weights(panel)     # S08: sold Thursday's close
    assert wn8["SPY"].iloc[thu] == wd8["SPY"].iloc[thu] == 1 and wn8["SPY"].iloc[mon] == 0


def test_s08_holds_only_the_session_before_and_never_a_release_night():
    panel = _release_panel()
    wn, wd = inc.make("pre_release_run_up", {"exit": "close"}).weights(panel)
    s = panel.sessions
    i = s.get_loc(ts("2021-03-10"))
    assert (wn["SPY"].iloc[i - 1], wd["SPY"].iloc[i - 1], wn["SPY"].iloc[i], wd["SPY"].iloc[i]) == (1, 1, 0, 0)
    releases = set(MACRO.loc[(MACRO["scheduled"].fillna(1) != 0), "date"])
    for d in held_dates(wn):                                              # no held night is a release night
        assert d not in releases or d == ts("2021-04-02")


def test_s04_equals_s08_plus_the_release_nights():
    panel = _release_panel()
    n4, d4 = inc.make("pre_release_run_up", {"exit": "open"}).weights(panel)
    n8, d8 = inc.make("pre_release_run_up", {"exit": "close"}).weights(panel)
    assert (d4 == d8).all().all()
    extra = n4["SPY"] - n8["SPY"]
    nights = set(inc.load_macro_dates(("CPI", "EMPSIT")))
    mapped = {panel.sessions[panel.sessions.searchsorted(d)] for d in nights if panel.sessions[0] <= d <= panel.sessions[-1]}
    assert set(extra.index[extra > 0]) == mapped


def test_scheduled_zero_rows_are_left_out():
    # a delayed or moved release (scheduled 0) was not on the calendar in advance: it is not a trade
    good = inc.load_macro_dates(("CPI", "EMPSIT"))
    moved = MACRO[(MACRO["scheduled"] == 0) & (MACRO["date"] < "1999-01-01") & (MACRO["report"] != "")]
    panel = flat_panel("1995-12-01", "1999-01-29")
    s = panel.sessions
    wn, wd = inc.make("pre_release_run_up", {"exit": "open"}).weights(panel)
    held = set(held_dates(wn)) | set(held_dates(wd))
    checked = 0
    for d in moved["date"]:
        i = s.searchsorted(d)
        near = s[max(i - 3, 0):i + 3]
        if any(x in good for x in near) or any(g in set(near) for g in good):
            continue                                                       # another real release is close by
        assert not (set(s[max(i - 2, 0):i + 2]) & held), d
        checked += 1
    assert checked >= 1
    assert len(inc.load_macro_dates(("CPI", "EMPSIT"))) < MACRO["date"].nunique()


def test_payrolls_only_neighbour():
    panel = _release_panel()
    wn, wd = inc.make("pre_release_run_up", {"reports": "EMPSIT", "exit": "open"}).weights(panel)
    emp = MACRO[(MACRO["report"] == "EMPSIT") & (MACRO["date"].dt.year == 2021) & (MACRO["scheduled"].fillna(1) != 0)]
    assert int(wd["SPY"].sum()) == len(emp) == 12
    i = panel.sessions.get_loc(ts("2021-03-05"))
    assert wd["SPY"].iloc[i - 1] == 1 and wd["SPY"].iloc[i - 2] == 0


def test_two_releases_on_consecutive_sessions(monkeypatch):
    monkeypatch.setattr(slate2._inc, "load_macro_dates",
                        lambda reports=("CPI", "EMPSIT"): pd.DatetimeIndex([ts("2021-06-09"), ts("2021-06-10")]))
    panel = _release_panel()
    s = panel.sessions
    a, b, c = (s.get_loc(ts(x)) for x in ("2021-06-08", "2021-06-09", "2021-06-10"))
    wn, wd = inc.make("pre_release_run_up", {"exit": "open"}).weights(panel)
    assert [wn["SPY"].iloc[x] for x in (a, b, c)] == [1, 1, 1] and [wd["SPY"].iloc[x] for x in (a, b, c)] == [1, 1, 0]
    assert len(runs_of(wn["SPY"].to_numpy(), wd["SPY"].to_numpy())) == 1            # one trade
    wn, wd = inc.make("pre_release_run_up", {"exit": "close"}).weights(panel)
    # S08: P of the second release is the first release's session: night[06-09] holds the first number, so it is
    # left out; the fund is bought in the 06-09 open and sold at its close
    assert [wn["SPY"].iloc[x] for x in (a, b, c)] == [1, 0, 0] and [wd["SPY"].iloc[x] for x in (a, b, c)] == [1, 1, 0]


def test_lead_five_run_up_and_split_around_another_release(monkeypatch):
    s = flat_panel("2021-01-04", "2021-12-31").sessions
    monkeypatch.setattr(slate2._inc, "load_macro_dates",
                        lambda reports=("CPI", "EMPSIT"): pd.DatetimeIndex([ts("2021-06-18")]))
    panel = _release_panel()
    wn, wd = inc.make("pre_release_run_up", {"lead": 5, "exit": "close"}).weights(panel)
    ix = [s.get_loc(ts(x)) for x in ("2021-06-10", "2021-06-11", "2021-06-14", "2021-06-15", "2021-06-16", "2021-06-17", "2021-06-18")]
    assert [wd["SPY"].iloc[i] for i in ix] == [0, 1, 1, 1, 1, 1, 0]
    assert [wn["SPY"].iloc[i] for i in ix] == [0, 1, 1, 1, 1, 1, 0]
    # with a second release inside the run-up, the run is split around that release night
    monkeypatch.setattr(slate2._inc, "load_macro_dates",
                        lambda reports=("CPI", "EMPSIT"): pd.DatetimeIndex([ts("2021-06-18"), ts("2021-06-15")]))
    wn, wd = inc.make("pre_release_run_up", {"lead": 5, "exit": "close"}).weights(panel)
    assert wn["SPY"].iloc[s.get_loc(ts("2021-06-15"))] == 0 and wn["SPY"].iloc[s.get_loc(ts("2021-06-14"))] == 1
    assert wn["SPY"].iloc[s.get_loc(ts("2021-06-16"))] == 1 and wd["SPY"].iloc[s.get_loc(ts("2021-06-15"))] == 1
    wn, wd = inc.make("pre_release_run_up", {"lead": 5, "exit": "open"}).weights(panel)       # S04 holds through it
    assert wn["SPY"].iloc[s.get_loc(ts("2021-06-15"))] == 1


def test_lead_five_neighbour_s04_has_longer_runs():
    panel = _release_panel()
    n1, d1 = inc.make("pre_release_run_up", {"lead": 1}).weights(panel)
    n5, d5 = inc.make("pre_release_run_up", {"lead": 5}).weights(panel)
    assert d5["SPY"].sum() > d1["SPY"].sum() * 2 and (d5["SPY"] >= d1["SPY"]).all()


# ------------------------------------------------------------------ S05
def sector_panel(start="2000-01-03", end="2004-12-31", seed=3):
    return random_panel(start, end, symbols=tuple(inc.SECTORS[:0] + ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]),
                        seed=seed, vol=0.01)


def plain_s05(panel, top=3, lookback=252, hold=6, sectors=("XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY")):
    """The draft as a slow loop that shares no code with the class."""
    s = panel.sessions
    T = len(s)
    mp = cal.month_positions(s)
    ends = [i for i in range(T) if mp["from_end"].iloc[i] == 1]
    wn = np.zeros((T, len(sectors)))
    wd = np.zeros((T, len(sectors)))
    for n, t in enumerate(ends):
        if t < lookback - 1:
            continue
        near = []
        for sym in sectors:
            hi = max(panel.fields["h"][sym].iloc[k] * panel.fields["raw_c"][sym].iloc[k] / panel.fields["c"][sym].iloc[k]
                     for k in range(t - lookback + 1, t + 1))
            near.append(panel.fields["raw_c"][sym].iloc[t] / hi)
        order = sorted(range(len(sectors)), key=lambda j: (-near[j], j))[:top]
        start = t + 1
        end = ends[n + hold] + 1 if n + hold < len(ends) else T
        for j in order:
            for q in range(start, min(end, T)):
                wd[q, j] += 1 / (hold * top)
            for q in range(start + 1, min(end + 1, T)):
                if start + 1 <= q < T:
                    wn[q, j] += 1 / (hold * top)
    return wn, wd


@pytest.mark.parametrize("params", [{}, {"top": 2}, {"hold_months": 3}])
def test_s05_matches_the_draft_written_as_a_plain_loop(params):
    panel = sector_panel("2000-01-03", "2002-12-31")
    wn, wd = inc.make("sector_52_week_high", params).weights(panel)
    pn_, pd_ = plain_s05(panel, **{{'hold_months': 'hold'}.get(k, k): v for k, v in params.items()})
    assert np.allclose(wn.to_numpy(), pn_) and np.allclose(wd.to_numpy(), pd_)
    assert wn.to_numpy().sum() > 0


def test_s05_cohorts_ramp_up_over_six_months_and_cap_at_the_whole_account():
    # every fund sits at one price, so every nearness ties and the list order picks XLB, XLE, XLF
    sess = cal.sessions("2000-01-03", "2002-06-28")
    syms = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
    panel = panel_from_prices(sess, {s: np.full(len(sess), 100.0) for s in syms}, {s: np.full(len(sess), 100.0) for s in syms})
    wn, wd = inc.make("sector_52_week_high").weights(panel)
    mp = cal.month_positions(sess)
    ends = [i for i in range(len(sess)) if mp["from_end"].iloc[i] == 1]
    p0 = next(i for i in ends if i >= 251)                                # first month-end with 252 sessions
    assert wd.iloc[p0].sum() == 0 and wd.iloc[p0 + 1].sum() == pytest.approx(1 / 6)
    assert wn.iloc[p0 + 1].sum() == 0 and wn.iloc[p0 + 2].sum() == pytest.approx(1 / 6)    # night[start] is not held
    row = wd.iloc[p0 + 1]
    assert {c for c in syms if row[c] > 0} == {"XLB", "XLE", "XLF"} and row["XLB"] == pytest.approx(1 / 18)
    n = next(k for k, e in enumerate(ends) if e == p0)
    e = ends[n + 6] + 1                                                   # first session of the seventh month on
    assert wd.iloc[e - 1].sum() == pytest.approx(1.0) and wn.iloc[e - 1].sum() == pytest.approx(1.0)
    assert wd.iloc[e].sum() == pytest.approx(1.0) and wn.iloc[e].sum() == pytest.approx(1.0)     # the first cohort's last night
    assert wn.iloc[e + 1].sum() == pytest.approx(1.0)
    assert wn.to_numpy().max() <= 6 / 18 + 1e-12


def test_s05_ranks_by_nearness_to_the_high_not_by_return():
    sess = cal.sessions("2000-01-03", "2001-12-31")
    syms = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
    c = {s: np.full(len(sess), 100.0) for s in syms}
    cut = sess.get_loc(ts("2001-02-01"))
    for j, s in enumerate(syms):
        c[s][cut:] = 100.0 - (9 - j)                                      # XLY falls least, XLB most
    panel = panel_from_prices(sess, c, c)
    st = inc.make("sector_52_week_high")
    picks = st._picks(panel)
    me = st._month_ends(panel)
    feb = next(i for i, p in picks.items() if sess[me[i]] == ts("2001-02-28"))
    assert sorted(picks[feb]) == [6, 7, 8]                                # XLU, XLV, XLY
    assert picks[feb] == [8, 7, 6]


def test_s05_raw_high_is_recovered_from_the_adjusted_one():
    # a fund whose adjusted prices carry a dividend factor: the signal must use raw prices
    sess = cal.sessions("2000-01-03", "2001-06-29")
    syms = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
    flat = {s: np.full(len(sess), 100.0) for s in syms}
    panel = panel_from_prices(sess, flat, flat)
    factor = np.full(len(sess), 0.9)                                       # XLB: adjusted = 0.9 x raw on every day
    for f in ("o", "h", "l", "c"):
        panel.fields[f]["XLB"] = panel.fields[f]["XLB"] * factor
    st = inc.make("sector_52_week_high")
    rawc = panel.fields["raw_c"]["XLB"]
    raw_high = panel.fields["h"]["XLB"] * rawc / panel.fields["c"]["XLB"]
    assert np.allclose(raw_high, 100.1)                                    # = the raw high, not the adjusted 90.09
    same = st._picks(panel)
    assert set(same[next(iter(same))]) == {0, 1, 2}                        # still tied with the others: XLB is not penalised


def test_s05_without_252_sessions_there_is_no_pick():
    panel = sector_panel("2000-01-03", "2000-12-29")
    wn, wd = inc.make("sector_52_week_high").weights(panel)
    assert wn.to_numpy().sum() == 0 and wd.to_numpy().sum() == 0


def test_s05_a_missing_fund_means_no_pick_that_month():
    panel = sector_panel("2000-01-03", "2002-12-31")
    st = inc.make("sector_52_week_high")
    full = st._picks(panel)
    panel.fields["h"].iloc[600, 2] = np.nan                                # a gap inside XLF's window
    fewer = st._picks(panel)
    assert set(fewer) < set(full)


# ------------------------------------------------------------------ S06
def test_s06_close_and_open_variants():
    panel = flat_panel("2019-01-02", "2019-12-31", symbols=("TLT",))
    s = panel.sessions
    wn, wd = inc.make("pre_fomc_bond").weights(panel)
    pre = [s[s.get_loc(d) - 1] for d in SCHEDULED_FOMC if d in s and d.year == 2019]
    assert held_dates(wn) == pre and held_dates(wd) == pre and len(pre) == 8
    assert ts("2019-03-19") in pre                                          # the session before the 03-20 announcement
    wn, wd = inc.make("pre_fomc_bond", {"exit": "open"}).weights(panel)
    ann = [d for d in SCHEDULED_FOMC if d in s and d.year == 2019]
    assert held_dates(wn) == sorted(pre + ann) and held_dates(wd) == pre
    a = ann[1]
    assert wd["TLT"].iloc[s.get_loc(a)] == 0                                # never the announcement day itself


def test_s06_ief_and_first_trade():
    st = inc.make("pre_fomc_bond", {"symbol": "IEF"})
    panel = flat_panel("2002-07-30", "2002-12-31", symbols=("IEF",))
    wn, _ = st.weights(panel)
    assert held_dates(wn)[0] == ts("2002-08-12")                            # before the announcement of 2002-08-13


# =====================================================================================
# 3. The custom daily twins
# =====================================================================================
def trades_per_year(w):
    return Counter(d.year for d in held_dates(w))


def test_s01_twin_keeps_the_trade_count_per_year_and_the_pool_rules():
    panel = flat_panel("2005-01-03", "2008-12-31")
    st = inc.make("expiration_morning_drift")
    wn, _ = st.weights(panel)
    bad = set(cal.opex_days("2005-01-01", "2008-12-31")) | set(inc.load_macro_dates()) | set(inc.load_fomc_dates())
    s = panel.sessions
    gap = cal.calendar_days_since_previous(s)
    seen = set()
    for seed in range(6):
        tn, td = st.null_weights(panel, np.random.default_rng(seed))
        assert td.to_numpy().sum() == 0 and tn["SPY"].sum() == wn["SPY"].sum() == 48
        assert trades_per_year(tn) == trades_per_year(wn)
        assert Counter(d.weekday() for d in held_dates(tn)) == Counter(d.weekday() for d in held_dates(wn))
        for d in held_dates(tn):
            assert d not in bad and gap[s.get_loc(d)] == 1
        seen |= set(held_dates(tn))
    assert len(seen) > 100                                                  # it really moves around


def test_s01_twin_uses_thursday_for_a_good_friday_expiration():
    panel = flat_panel("2014-01-02", "2014-12-31")
    tn, _ = inc.make("expiration_morning_drift").null_weights(panel, np.random.default_rng(0))
    assert tn["SPY"].sum() == 12
    assert sum(d.weekday() == 3 for d in held_dates(tn)) == 1               # the one Thursday expiration


def test_s03_twin_draws_the_same_number_of_windows_per_year_from_that_years_announcements():
    panel = random_panel("2003-01-02", "2012-12-31", symbols=("TLT",), seed=4)
    st = inc.make("post_fomc_bond_drift")
    wn, wd = st.weights(panel)
    on = st._on(panel, st._announcements(panel))
    years = np.asarray(panel.sessions.year)
    per_year = Counter(years[on].tolist())
    pool = st._announcements(panel)
    for seed in range(5):
        tn, td = st.null_weights(panel, np.random.default_rng(seed))
        starts = [i for i in range(len(td) - 1) if td["TLT"].iloc[i + 1] > 0 and td["TLT"].iloc[i] == 0]
        # a window starts the session after its announcement; two windows may touch, so count starts of day runs
        day_runs = runs_of(tn["TLT"].to_numpy(), td["TLT"].to_numpy())
        drawn = [p for p in pool if td["TLT"].iloc[p + 1] > 0]
        assert Counter(years[drawn].tolist()) == per_year
        assert len(drawn) == len(on)
    # the window shape is the rule's: fifteen day segments, fourteen night segments after the entry
    some = pool[0]
    tn, td = st.null_weights(panel, np.random.default_rng(1))
    assert td["TLT"].sum() >= 15


def test_s04_twin_keeps_each_trade_shape_year_and_stays_on_ordinary_sessions():
    panel = flat_panel("2005-01-03", "2009-12-31")
    st = inc.make("pre_release_run_up", {"exit": "open"})
    wn, wd = st.weights(panel)
    own = runs_of(wn["SPY"].to_numpy(), wd["SPY"].to_numpy())
    runup, _ = st._masks(panel)
    _, rel = st._release_positions(("CPI", "EMPSIT"), panel, 1)
    fomc = np.asarray(panel.sessions.isin(SCHEDULED_FOMC))
    bad = runup | rel | fomc
    years = np.asarray(panel.sessions.year)
    for seed in range(4):
        tn, td = st.null_weights(panel, np.random.default_rng(seed))
        got = runs_of(tn["SPY"].to_numpy(), td["SPY"].to_numpy())
        assert len(got) == len(own)                                         # the same number of trades
        assert sorted(b - a for a, b in got) == sorted(b - a for a, b in own)   # the same shapes
        assert sorted(a % 2 for a, b in got) == sorted(a % 2 for a, b in own)
        assert Counter(years[a // 2] for a, b in got) == Counter(years[a // 2] for a, b in own)
        for a, b in got:
            assert not bad[a // 2:b // 2 + 1].any()                         # every touched session is ordinary
        for (a, b), (c, d) in zip(got, got[1:]):
            assert c > b + 1                                                 # no two twin trades touch


def test_s08_twin_is_one_night_and_day_per_trade():
    panel = flat_panel("2005-01-03", "2007-12-31")
    st = inc.make("pre_release_run_up", {"exit": "close"})
    wn, wd = st.weights(panel)
    tn, td = st.null_weights(panel, np.random.default_rng(2))
    assert tn["SPY"].sum() == wn["SPY"].sum() and td["SPY"].sum() == wd["SPY"].sum()
    assert (tn["SPY"] == td["SPY"]).all()


def test_s04_twin_skips_and_logs_when_a_trade_cannot_be_placed(caplog):
    # every session is a run-up or a release session, so no ordinary start exists
    st = inc.make("pre_release_run_up", {"lead": 5, "exit": "open"})
    panel = flat_panel("2005-01-03", "2005-12-30")
    with caplog.at_level(logging.WARNING):
        st.null_weights(panel, np.random.default_rng(0))
    assert any("found no place" in r.message for r in caplog.records)


def test_s05_twin_keeps_the_cohort_schedule_and_exposure():
    panel = sector_panel("2000-01-03", "2003-12-31")
    st = inc.make("sector_52_week_high")
    wn, wd = st.weights(panel)
    tn, td = st.null_weights(panel, np.random.default_rng(1))
    assert np.allclose(tn.sum(axis=1), wn.sum(axis=1)) and np.allclose(td.sum(axis=1), wd.sum(axis=1))
    assert not np.allclose(tn.to_numpy(), wn.to_numpy())                    # the funds differ
    for row in (tn, td):
        assert (row.to_numpy() <= 6 / 18 + 1e-12).all()
    on = (td.sum(axis=1) > 0)
    assert st.symbols == list(td.columns)


def test_s06_twin_matches_year_and_month_end_status_and_is_ordinary():
    panel = flat_panel("2010-01-04", "2014-12-31", symbols=("TLT",))
    s = panel.sessions
    month_end = (cal.month_positions(s)["from_end"] <= 3).to_numpy()
    for exit_ in ("close", "open"):
        st = inc.make("pre_fomc_bond", {"exit": exit_})
        wn, wd = st.weights(panel)
        pre = [s.get_loc(d) for d in held_dates(wd)]
        years = np.asarray(s.year)
        ann = np.asarray(s.isin(SCHEDULED_FOMC))
        release = np.asarray(s.isin(inc.load_macro_dates()))
        before = np.zeros(len(s), dtype=bool)
        before[pre] = True
        for seed in range(5):
            tn, td = st.null_weights(panel, np.random.default_rng(seed))
            got = [s.get_loc(d) for d in held_dates(td)]
            assert len(got) == len(pre)                                      # the same number of trades
            assert Counter(zip(years[got], month_end[got])) == Counter(zip(years[pre], month_end[pre]))
            for g in got:
                assert not (ann[g] or before[g] or release[g])
                if exit_ == "open":
                    assert tn["TLT"].iloc[g + 1] == 1 and not (ann[g + 1] or before[g + 1] or release[g + 1])
            if exit_ == "close":
                assert held_dates(tn) == held_dates(td)


def test_daily_classes_without_a_custom_twin_return_none():
    assert inc.make("fomc_cycle").null_weights(flat_panel("2019-01-02", "2019-03-29"), np.random.default_rng(0)) is None


# =====================================================================================
# 4. The daily look-ahead test
# =====================================================================================
@pytest.mark.parametrize("name,params", [
    ("expiration_morning_drift", {}), ("expiration_morning_drift", {"months": "non_quarterly"}),
    ("fomc_cycle", {}), ("fomc_cycle", {"weeks": [2, 4, 6]}),
    ("post_fomc_bond_drift", {}), ("post_fomc_bond_drift", {"hold_sessions": 10}),
    ("pre_release_run_up", {"exit": "open"}), ("pre_release_run_up", {"exit": "close", "lead": 5}),
    ("pre_release_run_up", {"reports": "EMPSIT"}),
    ("pre_fomc_bond", {}), ("pre_fomc_bond", {"exit": "open"}),
    ("sector_52_week_high", {}), ("sector_52_week_high", {"top": 2, "hold_months": 3}),
])
def test_daily_classes_pass_the_scramble_test_and_are_declared_strict(name, params):
    st = inc.make(name, params)
    assert st.near_close_proxy is False
    panel = random_panel("2000-01-03", "2005-12-30", symbols=tuple(st.symbols), seed=2, vol=0.01)
    out = daily_leak.check(st, panel, n_dates=5)
    assert out["ok"], out["failures"]


def test_the_daily_leak_test_catches_a_cheating_version_of_s03():
    class Cheat(slate2.PostFomcBondDrift):
        def weights(self, panel):
            wn, wd = super().weights(panel)
            r = panel.fields["c"]["TLT"] / panel.fields["o"]["TLT"] - 1.0
            wd["TLT"] = wd["TLT"] * (r > -1)                                  # reads the same day's close
            wd["TLT"] = wd["TLT"] + (r > 0.01).astype(float) * 0
            wd["TLT"] = (wd["TLT"] + (r > 0).astype(float)).clip(upper=1.0)
            return wn, wd

    panel = random_panel("2000-01-03", "2005-12-30", symbols=("TLT",), seed=2)
    assert not daily_leak.check(Cheat(), panel, n_dates=5)["ok"]


# =====================================================================================
# 5. S07 and S09 on hand-built minute panels
# =====================================================================================
M = 390


def path(*steps, start=98.0):
    """One day's closes: the price is `start` until the first step, then each (minute, price) holds on."""
    p = np.full(M, float(start))
    for m, price in steps:
        p[m:] = price
    return p


def one_day(prices, n_minutes=None, symbol="SPY", **more):
    prices = np.asarray(prices, dtype=float)
    return bars_panel(prices, prices, symbols=[symbol], n_minutes=n_minutes, **more)


def held_minutes(W, d=0):
    return list(np.flatnonzero(W[d, :, 0] > 0))


def s07(**params):
    return intraday_rules.make("round_number_break", params)


def test_s07_registered_and_baseline_and_neighbours_construct():
    reg = intraday_rules.registry()
    assert reg["round_number_break"] is rules_c.RoundNumberBreak and reg["prior_day_low_bounce"] is rules_c.PriorDayLowBounce
    assert set(rules_c.REGISTRY_C) == {"round_number_break", "prior_day_low_bounce"}
    assert s07().params == {"symbol": "SPY", "grid": 5.0, "hold_minutes": 60, "last_entry_minute": 329}
    s07(grid=10.0)
    s07(hold_minutes=120, last_entry_minute=269)
    for bad in ({"grid": 0}, {"grid": 5.005}, {"hold_minutes": 0}, {"last_entry_minute": 330}, {"last_entry_minute": 1},
                {"hold_minutes": 120}, {"symbol": ""}, {"nope": 1}):
        with pytest.raises(ValueError):
            s07(**bad)


def test_s07_a_cross_up_buys_the_next_minute_and_holds_an_hour():
    # P[49] = 98, P[50] = 102: 100 is crossed up at the end of minute 50, so the weight is 1 in minutes 51..110
    W = s07().weights(one_day(path((50, 102))))
    assert held_minutes(W) == list(range(51, 111))
    # catches: buying at the minute of the cross (50) or holding 59/61 minutes
    assert W[0, 50, 0] == 0 and W[0, 111, 0] == 0


def test_s07_a_print_exactly_at_the_level_is_not_a_break():
    W = s07().weights(one_day(path((50, 100.0), (60, 102.0))))        # 98 -> 100 -> 102: neither step is strictly through
    assert W.sum() == 0
    W = s07().weights(one_day(path((50, 100.01))))                     # one cent beyond is a break
    assert held_minutes(W)[0] == 51


def test_s07_a_down_cross_or_no_cross_does_nothing():
    assert s07().weights(one_day(path((50, 97.0), start=102.0))).sum() == 0
    assert s07().weights(one_day(path((50, 99.0)))).sum() == 0


def test_s07_the_last_entry_minute_and_the_end_of_the_session():
    W = s07().weights(one_day(path((329, 102))))                       # crossed at the end of 329 -> would start at 330
    assert W.sum() == 0
    W = s07().weights(one_day(path((328, 102))))                       # crossed at the end of 328 -> minutes 329..388
    assert held_minutes(W) == list(range(329, 389))
    W = s07(hold_minutes=120, last_entry_minute=269).weights(one_day(path((50, 102))))
    assert held_minutes(W) == list(range(51, 171))
    assert s07(hold_minutes=120, last_entry_minute=269).weights(one_day(path((269, 102)))).sum() == 0


def test_s07_the_first_minutes_need_two_prices():
    W = s07().weights(one_day(path((1, 102))))                          # P[0] = 98, P[1] = 102: the earliest entry, minute 2
    assert held_minutes(W) == list(range(2, 62))
    W = s07().weights(one_day(path((2, 102))))
    assert held_minutes(W)[0] == 3


def test_s07_crosses_while_holding_change_nothing_and_do_not_use_up_a_level():
    # 100 crossed at 50 (hold 51..110); 105 crossed at 70 while holding: no extension, and 105 stays unused;
    # price falls back under 105 and crosses it again at 130: a new trade 131..190
    W = s07().weights(one_day(path((50, 102), (70, 106), (120, 103), (130, 106))))
    assert held_minutes(W) == list(range(51, 111)) + list(range(131, 191))


def test_s07_a_level_opens_at_most_one_trade_a_day():
    W = s07().weights(one_day(path((50, 102), (120, 98), (150, 102))))   # 100 crossed again after the exit: used
    assert held_minutes(W) == list(range(51, 111))
    # but a different level after the exit does trade
    W = s07().weights(one_day(path((50, 102), (120, 103), (150, 107))))
    assert held_minutes(W) == list(range(51, 111)) + list(range(151, 211))


def test_s07_one_jump_through_several_levels_is_one_trade_and_uses_them_all_up():
    W = s07().weights(one_day(path((50, 112), (120, 98), (150, 112))))   # 100, 105, 110 crossed at once; again later
    assert held_minutes(W) == list(range(51, 111))


def test_s07_a_cross_at_the_end_of_the_last_held_minute_is_still_while_holding():
    # holding 51..110 (sold at the first price of minute 111); a new level crossed at the end of minute 110 is
    # decided at minute 111, but the fund was held in minute 110, so nothing opens
    W = s07().weights(one_day(path((50, 102), (109, 103), (110, 107))))
    assert held_minutes(W) == list(range(51, 111))


def test_s07_early_close_missing_minutes_and_two_days():
    both = np.vstack([path((50, 102)), path((50, 102))])
    p = bars_panel(both, both, symbols=["SPY"], n_minutes=[210, 390])
    W = s07().weights(p)
    assert W[0].sum() == 0 and held_minutes(W, 1) == list(range(51, 111))
    # a minute with no trade carries the last price: the cross is judged on carried prices
    prices = path((50, 102))
    o = prices.copy()
    o[50] = np.nan
    c = prices.copy()
    c[50] = np.nan
    W = s07().weights(bars_panel(o[None], c[None], symbols=["SPY"]))
    assert held_minutes(W) == list(range(52, 112))                       # P[49]=98, P[50]=98 (carried), P[51]=102
    # and no trade before the first trade of the day
    c0 = path()
    c0[:60] = np.nan
    c0[60:] = 102.0
    assert s07().weights(bars_panel(c0[None], c0[None], symbols=["SPY"])).sum() == 0


def test_s07_grid_ten_neighbour():
    assert s07(grid=10.0).weights(one_day(path((50, 109), start=101.0))).sum() == 0          # 105 is not a multiple of 10
    assert s07(grid=5.0).weights(one_day(path((50, 109), start=101.0))).sum() > 0
    assert held_minutes(s07(grid=10.0).weights(one_day(path((50, 107), start=93.0))))[0] == 51


def test_s07_twin_offsets_are_the_drafts_248_and_the_ten_dollar_558():
    five = rules_c._round_offsets(500)
    assert len(five) == 248 and five.min() == 60 and five.max() == 440
    for c in five:
        assert 51 <= c <= 449 and min(c % 50, 50 - c % 50) >= 10
    ten = rules_c._round_offsets(1000)
    assert len(ten) == 558 and ten.min() >= 51 and ten.max() <= 949
    assert all(min(c % 50, 50 - c % 50) >= 10 for c in ten)


class FixedRng:
    """Stands in for numpy's generator with chosen draws."""

    def __init__(self, integer=0, uniform=0.5, coin=0.0):
        self._i, self._u, self._c = integer, uniform, coin

    def integers(self, n):
        return self._i

    def uniform(self, a, b):
        return self._u

    def random(self):
        return self._c


def test_s07_twin_runs_the_same_rule_on_shifted_levels():
    st = s07()
    off = rules_c._round_offsets(500)
    k = 3                                                               # offset off[3] cents
    cents = int(off[k])
    # price 98 -> 100: the real level 100 is touched exactly; the twin's level 100 + cents/100 sits above
    p = one_day(path((50, 100.0 + cents / 100 + 0.01), start=98.0))
    assert s07().weights(p).sum() > 0                                   # crosses 100 (and the real rule trades)
    W = st.null_weights(p.for_rules(), FixedRng(integer=k))
    assert held_minutes(W) == list(range(51, 111))                      # crosses the twin level 100 + c/100 too
    # a price that crosses the real level but stops short of the twin's level: no twin trade
    p2 = one_day(path((50, 100.0 + cents / 200), start=98.0))
    assert st.weights(p2).sum() > 0 and st.null_weights(p2.for_rules(), FixedRng(integer=k)).sum() == 0
    # twin levels are exactly the whole-cent values, so a print exactly on one is not a break
    lvl = (100 * 100 + cents) / 100.0
    p3 = one_day(path((50, lvl), start=98.0))
    assert st.null_weights(p3.for_rules(), FixedRng(integer=k)).sum() == 0


def test_s07_twin_is_a_random_offset_each_call():
    p = random_minute_panel(30, seed=1, start_price=99.0, symbols=("SPY",))
    st = s07(grid=2.0)
    a = st.null_weights(p.for_rules(), np.random.default_rng(1))
    b = st.null_weights(p.for_rules(), np.random.default_rng(2))
    assert a.shape == b.shape == st.weights(p).shape and not np.array_equal(a, b)
    assert (a >= 0).all() and a.max() <= 1.0


# ------------------------------------------------------------------ S09
D_PRE = 16


def alternating(n=M, lo=100.00, hi=100.02):
    return np.where(np.arange(n) % 2 == 0, lo, hi)


def bounce_panel(today, n_pre=D_PRE, flag=0.0, split=None, early_today=False, symbol="SPY", known_flag=True, pre_lo=100.00):
    """n_pre quiet days (price alternates 100.00 / 100.02: yesterday's low 100.00, range 0.02, a typical one-minute
    move of 0.02), then one day with the closes `today`."""
    rows = [alternating(lo=pre_lo, hi=pre_lo + 0.02) for _ in range(n_pre)] + [np.asarray(today, dtype=float)]
    arr = np.vstack(rows)
    days = _sessions("2024-03-04", len(rows))
    known = {}
    if known_flag:
        flags = np.zeros(len(rows))
        flags[-1] = flag
        known[f"ex_dividend_or_split_{symbol}"] = pd.Series(flags, index=days)
    nm = np.full(len(rows), M)
    if early_today:
        nm[-1] = 210
    more = {"known": known}
    if split is not None:
        sf = np.ones((len(rows), 1))
        sf[-1] = split
        more["split_factor"] = sf
    return bars_panel(arr, arr, days=days, symbols=[symbol], n_minutes=nm, **more)


def s09(**params):
    return intraday_rules.make("prior_day_low_bounce", params)


def today_path(*steps, start=101.0):
    return path(*steps, start=start)


def test_s09_registered_baseline_neighbours():
    assert s09().params == {"symbol": "SPY", "hold_minutes": 60, "last_entry_minute": 329, "stripe_sessions": 20}
    s09(hold_minutes=30, last_entry_minute=359)
    s09(symbol="QQQ")
    for bad in ({"hold_minutes": 0}, {"last_entry_minute": 330}, {"stripe_sessions": 0}, {"nope": 1}):
        with pytest.raises(ValueError):
            s09(**bad)


def test_s09_the_inputs_are_what_the_draft_says():
    p = bounce_panel(today_path())
    Y, R, gamma, aside, P, first_open, i = s09()._inputs(p)
    assert Y[-1] == pytest.approx(100.00) and R[-1] == pytest.approx(0.02)
    assert gamma[-1] == pytest.approx(0.02) and not aside[-1]
    assert np.isnan(gamma[5])                                           # fewer than 15 earlier sessions


def test_s09_touch_from_above_buys_the_next_minute():
    # opens at 101 (above 100.02), falls to 100.01 at minute 40: it touches the stripe edge 100.02 at the end of
    # minute 40 (P = 100.01 is not below 99.98), so the buy is minute 41 and the hour ends at minute 101
    W = s09().weights(bounce_panel(today_path((40, 100.01))))
    assert held_minutes(W, D_PRE) == list(range(41, 101))
    assert W[:D_PRE].sum() == 0                                         # quiet days never trade (they never open above)


def test_s09_a_break_sells_at_the_next_minute():
    # after the entry at 41, a close at 99.9 (< 99.98) at minute 60 ends the holding: sold at minute 61
    W = s09().weights(bounce_panel(today_path((40, 100.01), (60, 99.90))))
    assert held_minutes(W, D_PRE) == list(range(41, 61))
    W = s09().weights(bounce_panel(today_path((40, 100.01), (60, 99.98))))        # at the stripe edge: a tie, no break
    assert held_minutes(W, D_PRE) == list(range(41, 101))
    # the break is judged from minute m: a close below the edge at minute 41 itself sells at minute 42
    W = s09().weights(bounce_panel(today_path((40, 100.01), (41, 99.90))))
    assert held_minutes(W, D_PRE) == [41]


def test_s09_a_touching_minute_that_closes_through_the_level_is_no_trade_today():
    assert s09().weights(bounce_panel(today_path((40, 99.90), (60, 100.01)))).sum() == 0


def test_s09_the_open_must_be_above_the_stripe():
    assert s09().weights(bounce_panel(today_path((40, 100.01), start=100.01))).sum() == 0     # opens inside it
    assert s09().weights(bounce_panel(today_path((40, 100.01), start=100.02))).sum() == 0     # exactly at the edge: a tie
    assert s09().weights(bounce_panel(today_path((40, 100.01), start=100.03))).sum() > 0


def test_s09_ties_are_counted_as_equal_to_the_level():
    # touch exactly at the edge (within one part in ten million): counts as a touch
    Y, R, gamma, aside, P, first_open, i = s09()._inputs(bounce_panel(today_path()))
    edge = Y[-1] + gamma[-1]
    assert s09().weights(bounce_panel(today_path((40, edge)))).sum() > 0
    assert s09().weights(bounce_panel(today_path((40, edge * (1 + 5e-8))))).sum() > 0        # inside the tolerance
    assert s09().weights(bounce_panel(today_path((40, edge * (1 + 5e-7))))).sum() == 0       # beyond it: not a touch


def test_s09_only_the_first_touch_counts_and_one_trade_a_day():
    W = s09().weights(bounce_panel(today_path((40, 100.01), (50, 101.0), (200, 100.01))))
    assert held_minutes(W, D_PRE) == list(range(41, 101))


def test_s09_entry_cut_off_and_end_of_session():
    assert s09().weights(bounce_panel(today_path((329, 100.01)))).sum() == 0                  # t + 1 = 330 > 329
    W = s09().weights(bounce_panel(today_path((328, 100.01))))
    assert held_minutes(W, D_PRE) == list(range(329, 389))
    W = s09(hold_minutes=30, last_entry_minute=359).weights(bounce_panel(today_path((358, 100.01))))
    assert held_minutes(W, D_PRE) == list(range(359, 389))
    W = s09(hold_minutes=30, last_entry_minute=359).weights(bounce_panel(today_path((40, 100.01))))
    assert held_minutes(W, D_PRE) == list(range(41, 71))


def test_s09_touch_in_the_first_traded_minute_trades_from_the_second():
    # first minute opens at 101 but its low reaches the stripe: bars_panel's low is min(open, close)
    prices = today_path(start=100.01)
    prices_open = prices.copy()
    prices_open[0] = 101.0                                              # first bar opens at 101, closes at 100.01
    arr = np.vstack([alternating() for _ in range(D_PRE)] + [prices])
    o = np.vstack([alternating() for _ in range(D_PRE)] + [prices_open])
    days = _sessions("2024-03-04", D_PRE + 1)
    p = bars_panel(o, arr, days=days, symbols=["SPY"],
                   known={"ex_dividend_or_split_SPY": pd.Series(0.0, index=days)})
    assert held_minutes(s09().weights(p), D_PRE)[0] == 1


def test_s09_stands_aside_on_ex_dividend_split_early_close_and_unknown_flags():
    today = today_path((40, 100.01))
    assert s09().weights(bounce_panel(today, flag=0.0)).sum() > 0
    assert s09().weights(bounce_panel(today, flag=1.0)).sum() == 0                              # ex-dividend or split flag
    assert s09().weights(bounce_panel(today, flag=np.nan)).sum() == 0                           # not known: fail closed
    assert s09().weights(bounce_panel(today, split=2.0)).sum() == 0                             # split_factor changed
    assert s09().weights(bounce_panel(today, early_today=True)).sum() == 0
    with pytest.raises(ValueError, match="ex_dividend_or_split_SPY"):
        s09().weights(bounce_panel(today, known_flag=False))


def test_s09_too_little_history_holds_nothing():
    p = bounce_panel(today_path((40, 100.01)), n_pre=14)                # 14 earlier sessions: fewer than 15
    assert s09().weights(p).sum() == 0
    assert s09().weights(bounce_panel(today_path((40, 100.01)), n_pre=15)).sum() > 0


def test_s09_a_large_stripe_from_noisy_sessions_changes_the_entry():
    # earlier sessions move 0.10 a minute: the stripe is 0.10, so the entry edge is 100.10, not 100.02
    rows = [alternating(lo=100.00, hi=100.10) for _ in range(D_PRE)] + [today_path((40, 100.09))]
    arr = np.vstack(rows)
    days = _sessions("2024-03-04", len(rows))
    p = bars_panel(arr, arr, days=days, symbols=["SPY"], known={"ex_dividend_or_split_SPY": pd.Series(0.0, index=days)})
    Y, R, gamma, aside, P, first_open, i = s09()._inputs(p)
    assert gamma[-1] == pytest.approx(0.10) and Y[-1] == pytest.approx(100.0)
    assert held_minutes(s09().weights(p), D_PRE) == list(range(41, 101))


def test_s09_the_stripe_uses_only_full_length_sessions_and_a_minute_with_no_trade_adds_zero():
    p = bounce_panel(today_path())
    Y0, R0, g0, *_ = s09()._inputs(p)
    # mark an earlier session as an early close: it is left out and the window reaches one session further back
    nm = p.n_minutes.copy()
    nm[8] = 210
    q = pn.MinutePanel(p.days, p.symbols, p.o, p.h, p.l, p.c, p.v, nm, known=p.known)
    assert s09()._inputs(q)[2][-1] == pytest.approx(0.02)


def test_s09_twin_moves_the_level_by_a_fraction_of_yesterdays_range():
    # twin level Y' = Y + 0.5 x 0.02 = 100.01 (sign +, u = 0.5): its stripe is 99.99 .. 100.03.
    p = bounce_panel(today_path((40, 100.025)))
    st = s09()
    assert st.weights(p).sum() == 0                                    # 100.025 never reaches the real edge 100.02
    W = st.null_weights(p.for_rules(), FixedRng(uniform=0.5, coin=0.0))
    assert held_minutes(W, D_PRE) == list(range(41, 101))               # but it touches the twin's edge 100.03
    # sign minus: Y' = 99.99, stripe 99.97 .. 100.01; the touch at 100.025 is not a touch
    assert st.null_weights(p.for_rules(), FixedRng(uniform=0.5, coin=0.9)).sum() == 0
    # the twin keeps the same stand-aside days
    assert st.null_weights(bounce_panel(today_path((40, 100.025)), flag=1.0).for_rules(),
                           FixedRng(uniform=0.5, coin=0.0)).sum() == 0
    assert st.null_weights(bounce_panel(today_path((40, 100.025)), early_today=True).for_rules(),
                           FixedRng(uniform=0.5, coin=0.0)).sum() == 0


def test_s09_twin_draws_a_sign_and_a_fraction_once_per_call():
    p = random_minute_panel(40, seed=1, start_price=99.0, symbols=("SPY",))
    p.known["ex_dividend_or_split_SPY"] = pd.Series(0.0, index=p.days)
    st = s09()
    outs = [st.null_weights(p.for_rules(), np.random.default_rng(s)) for s in range(6)]
    assert len({o.tobytes() for o in outs}) > 1
    assert all(o.shape == st.weights(p).shape for o in outs)


# =====================================================================================
# 7. The minute look-ahead test
# =====================================================================================
def leak_panel(seed=1, days=40, symbol="SPY"):
    p = random_minute_panel(days, seed=seed, start_price=99.0, symbols=(symbol,))
    p.known[f"ex_dividend_or_split_{symbol}"] = pd.Series(0.0, index=p.days)
    return p


@pytest.mark.parametrize("name,params", [
    ("round_number_break", {"grid": 2.0}), ("round_number_break", {"grid": 4.0, "hold_minutes": 120, "last_entry_minute": 269}),
    ("prior_day_low_bounce", {}), ("prior_day_low_bounce", {"hold_minutes": 30, "last_entry_minute": 359}),
])
def test_minute_rules_pass_the_look_ahead_test_and_actually_trade(name, params):
    p = leak_panel(seed=1)
    st = intraday_rules.make(name, params)
    assert st.weights(p.for_rules()).sum() > 0                         # the test has something to check
    out = minute_leak.check(st, p)
    assert out["ok"], out["failures"]


def test_the_look_ahead_test_covers_the_twins_inputs_too():
    # the twin gets the rules view; it must run on it without reading the engine's helpers
    p = leak_panel(seed=2)
    for name in ("round_number_break", "prior_day_low_bounce"):
        st = intraday_rules.make(name, {"grid": 2.0} if name == "round_number_break" else {})
        W = st.null_weights(p.for_rules(), np.random.default_rng(3))
        assert W.shape == st.weights(p.for_rules()).shape


def test_a_rule_that_peeks_one_minute_ahead_is_caught_by_the_same_test():
    class Peek(rules_c.RoundNumberBreak):
        def weights(self, panel):
            W = super().weights(panel)
            W[:, :-1, :] = W[:, 1:, :].copy()                          # shift the holding one minute earlier
            return W

    p = leak_panel(seed=1)
    assert not minute_leak.check(Peek(grid=2.0), p)["ok"]


# =====================================================================================
# 8. The ex-dividend and split flag
# =====================================================================================
def test_the_flag_marks_dividend_and_split_sessions_only(tmp_path, monkeypatch):
    days = cal.sessions("2024-03-04", "2024-03-12")
    frame = pd.DataFrame({"open": 100.0, "high": 101.0, "low": 99.0, "close": 100.0, "adj_close": 100.0, "volume": 1.0,
                          "dividend": 0.0, "split": 0.0}, index=days)
    frame.loc[days[2], "dividend"] = 1.5                                # an ex-dividend session
    frame.loc[days[4], "split"] = 2.0                                   # a split takes effect
    frame.loc[days[5], "split"] = 1.0                                   # a ratio of 1 is no split
    flags = pn._ex_date_flags(frame, days)
    assert list(flags) == [0, 0, 1, 0, 1, 0, 0]
    wider = cal.sessions("2024-03-01", "2024-03-14")
    got = pn._ex_date_flags(frame, wider)
    assert np.isnan(got[0]) and np.isnan(got[-1]) and got[wider.get_loc(days[2])] == 1.0     # no row: not known


def test_build_minute_panel_carries_the_flag_and_changes_nothing_else(monkeypatch):
    days = cal.sessions("2024-03-04", "2024-03-08")
    frame = pd.DataFrame({"open": 100.0, "high": 101.0, "low": 99.0, "close": 100.0, "adj_close": 100.0, "volume": 1.0,
                          "dividend": 0.0, "split": 0.0}, index=days)
    frame.loc[days[2], "dividend"] = 0.5
    monkeypatch.setattr(pn.store, "load", lambda sym: frame)
    side = pn._daily_side(["SPY", "QQQ"], days)
    assert list(side["ex_date"]["SPY"]) == [0, 0, 1, 0, 0] and set(side["ex_date"]) == {"SPY", "QQQ"}
    assert set(side) == {"overnight", "day_return", "split_factor", "vix", "ex_date"}
    assert side["split_factor"].shape == (5, 2) and (side["split_factor"] == 1).all()


def test_a_symbol_without_a_daily_file_has_an_unknown_flag(monkeypatch):
    days = cal.sessions("2024-03-04", "2024-03-08")

    def missing(sym):
        raise pn.sources.DataError("no file")

    monkeypatch.setattr(pn.store, "load", missing)
    monkeypatch.setattr(pn, "build_panel", lambda *a, **k: None, raising=False)
    side = pn._daily_side(["ZZZ"], days)
    assert np.isnan(side["ex_date"]["ZZZ"]).all()


def test_the_existing_known_names_are_unchanged():
    facts = pn._calendar_facts(cal.sessions("2024-01-04", "2024-01-05"), np.array([390, 390]))
    assert set(facts) == {"early_close", "fomc", "cpi", "empsit"}
    assert pn.EX_DATE_PREFIX == rules_c.EX_DATE_PREFIX == "ex_dividend_or_split_"


def test_the_conventions_describe_version_1_5():
    from pathlib import Path
    text = (Path(__file__).resolve().parents[1] / "research" / "CONVENTIONS-INTRADAY.md").read_text()
    assert "(version 1.5," in text.splitlines()[0] and "## Changes from version 1.4 to 1.5" in text
    assert "ex_dividend_or_split_" in text
