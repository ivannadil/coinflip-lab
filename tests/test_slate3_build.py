"""Slate 3 as code: the eight daily classes of qlab/strategies/slate3.py (drafts T01 to T08). PAPER research only.

Synthetic prices on the real exchange calendar prove the software, never the market. Nothing here reads a
price file or the cache. The FOMC dates and the CPI and payrolls dates are public and are read from
data/reference, as the rules do.

Parts: 1 contract and registry; 2 the calendars (payday, tax dates and settlement, VIX settlement, mean new
moons); 3 the rules on hand-built cases and against plain loops, with each neighbour; 4 the custom twins;
5 the daily look-ahead test, and the planted look-ahead of T08.
"""
from __future__ import annotations

import logging
import math
import subprocess
import sys
from collections import Counter

import numpy as np
import pandas as pd
import pytest

from qlab import cal
from qlab.backtest import leak as daily_leak
from qlab.backtest.engine import CostModel, run_backtest
from qlab.strategies import incubator as inc
from qlab.strategies import slate2, slate3

from .synth import panel_from_prices, random_panel

SECTORS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
MACRO = pd.read_csv(inc.config.REFERENCE / "macro_release_dates.csv", parse_dates=["date"])


def ts(s):
    return pd.Timestamp(s)


def flat_panel(start, end, symbols=("SPY",), price=100.0):
    sess = cal.sessions(start, end)
    return panel_from_prices(sess, {s: np.full(len(sess), price) for s in symbols},
                             {s: np.full(len(sess), price) for s in symbols})


def held_dates(w, col=0):
    return list(w.index[(w.iloc[:, col] > 0).to_numpy()])


def runs_of(wn, wd):
    seg = np.empty(2 * len(wn))
    seg[0::2], seg[1::2] = wn, wd
    return slate2._runs(seg > 0)


def make_panel_sym(syms, start, end, seed=1, vol=0.01, rf=0.0):
    return random_panel(start, end, symbols=tuple(syms), seed=seed, vol=vol, rf=rf)


def shocky_panel(start="2000-01-03", end="2004-12-31", seed=5, vol=0.008, shock=0.06, p=0.012):
    """A random walk with now and then a large one-day move, so that old shocks leave the volatility windows."""
    sess = cal.sessions(start, end)
    rng = np.random.default_rng(seed)
    r = rng.normal(0.0003, vol, len(sess)) + (rng.random(len(sess)) < p) * rng.normal(0, shock, len(sess))
    c = 100.0 * np.cumprod(1.0 + r)
    o = np.r_[c[0], c[:-1]]
    return panel_from_prices(sess, {"SPY": o}, {"SPY": c})


# =====================================================================================
# 1. Contract and registry
# =====================================================================================
NAMES = {"risk_control_relevering": slate3.RiskControlRelevering,
         "foreign_night_after_us_fall": slate3.ForeignNightAfterUsFall,
         "mid_month_payday": slate3.MidMonthPayday,
         "tax_date_settlement_window": slate3.TaxDateSettlementWindow,
         "vix_settlement_day": slate3.VixSettlementDay,
         "lunar_new_moon_window": slate3.LunarNewMoonWindow,
         "cross_asset_vote": slate3.CrossAssetVote,
         "sector_combination_forecast": slate3.SectorCombinationForecast}

# every setting in a draft's header, baseline and neighbours
HEADER_SETTINGS = [
    ("risk_control_relevering", {"symbol": "SPY", "target_vol": 0.10, "cap": 1.25, "windows": [20, 40], "lag": 1, "threshold": 0.05}),
    ("risk_control_relevering", {"threshold": 0.10}),
    ("risk_control_relevering", {"lag": 2}),
    ("foreign_night_after_us_fall", {"foreign": "EFA", "us": "SPY", "z_entry": -1.0, "lookback": 60}),
    ("foreign_night_after_us_fall", {"foreign": "EEM"}),
    ("foreign_night_after_us_fall", {"z_entry": -2.0}),
    ("mid_month_payday", {"symbol": "SPY", "hold_sessions": 1}),
    ("mid_month_payday", {"hold_sessions": 2}),
    ("tax_date_settlement_window", {"symbol": "SPY", "dates": "individual_and_corporate", "extra_sessions": 0}),
    ("tax_date_settlement_window", {"extra_sessions": 1}),
    ("tax_date_settlement_window", {"dates": "corporate"}),
    ("vix_settlement_day", {"symbol": "SPY", "first_year": 2007, "hold_sessions": 1}),
    ("vix_settlement_day", {"hold_sessions": 2}),
    ("lunar_new_moon_window", {"symbol": "SPY", "half_width_days": 7}),
    ("lunar_new_moon_window", {"symbol": "EEM"}),
    ("lunar_new_moon_window", {"half_width_days": 2}),
    ("cross_asset_vote", {"stock": "SPY", "bond": "IEF", "credit": "LQD", "bill_months": 12, "alternative": "bond"}),
    ("cross_asset_vote", {"alternative": "cash"}),
    ("sector_combination_forecast", {"sectors": SECTORS, "top": 3, "training": "expanding", "first_refit_year": 2003}),
    ("sector_combination_forecast", {"top": 2}),
    ("sector_combination_forecast", {"training": "rolling60"}),
]


def test_names_are_registered_exactly():
    for name, cls in NAMES.items():
        assert cls.name == name and inc.REGISTRY[name] is cls
    assert isinstance(inc.make("mid_month_payday"), slate3.MidMonthPayday)
    assert len(slate3.SLATE3) == 8


def test_the_older_registry_entries_are_untouched():
    for old in ("overnight_hold", "macro_event_day", "high_volume_down_day", "pre_fomc_bond", "sector_52_week_high"):
        assert old in inc.REGISTRY


def test_slate3_imports_in_every_order():
    for first in ("qlab.strategies.slate3", "qlab.strategies.slate2", "qlab.strategies.incubator"):
        code = f"import {first}; from qlab.strategies import incubator as i; assert 'cross_asset_vote' in i.REGISTRY and 'pre_fomc_bond' in i.REGISTRY"
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr


@pytest.mark.parametrize("name,params", HEADER_SETTINGS)
def test_every_header_setting_constructs_and_runs(name, params):
    st = inc.make(name, params)
    panel = flat_panel("2019-01-02", "2019-12-31", symbols=tuple(st.symbols))
    wn, wd = st.weights(panel)
    assert list(wn.columns) == st.symbols == list(wd.columns)
    assert (wn.to_numpy() >= 0).all() and (wd.to_numpy() >= 0).all()
    assert (wn.sum(axis=1) <= 1 + 1e-9).all() and (wd.sum(axis=1) <= 1 + 1e-9).all()


@pytest.mark.parametrize("name,params", HEADER_SETTINGS)
def test_every_header_setting_has_a_working_twin_or_none(name, params):
    st = inc.make(name, params)
    start = "2008-01-02" if name != "sector_combination_forecast" else "2004-01-02"
    panel = make_panel_sym(st.symbols, start, "2012-12-31", seed=4)
    twin = st.null_weights(panel, np.random.default_rng(1))
    if name == "lunar_new_moon_window":
        assert twin is None                                           # the draft says shift
    else:
        wn, wd = twin
        assert list(wn.columns) == st.symbols and wn.shape == (len(panel.sessions), len(st.symbols))
        assert (wn.sum(axis=1) <= 1 + 1e-9).all() and (wd.sum(axis=1) <= 1 + 1e-9).all()


@pytest.mark.parametrize("name,params", [
    ("risk_control_relevering", {"windows": []}), ("risk_control_relevering", {"windows": [20, 20]}),
    ("risk_control_relevering", {"lag": 0}), ("risk_control_relevering", {"threshold": 0}),
    ("risk_control_relevering", {"cap": -1}), ("risk_control_relevering", {"symbol": ""}),
    ("foreign_night_after_us_fall", {"z_entry": 1.0}), ("foreign_night_after_us_fall", {"foreign": "SPY"}),
    ("foreign_night_after_us_fall", {"lookback": 1}),
    ("mid_month_payday", {"hold_sessions": 0}), ("mid_month_payday", {"hold_sessions": 1.5}),
    ("tax_date_settlement_window", {"dates": "all"}), ("tax_date_settlement_window", {"extra_sessions": -1}),
    ("vix_settlement_day", {"hold_sessions": 3}), ("vix_settlement_day", {"first_year": 2007.5}),
    ("lunar_new_moon_window", {"half_width_days": -1}), ("lunar_new_moon_window", {"half_width_days": 2.5}),
    ("cross_asset_vote", {"alternative": "gold"}), ("cross_asset_vote", {"credit": "SPY"}),
    ("cross_asset_vote", {"bill_months": 0}),
    ("sector_combination_forecast", {"top": 10}), ("sector_combination_forecast", {"training": "rolling12"}),
    ("sector_combination_forecast", {"sectors": "XLK"}), ("sector_combination_forecast", {"top": 0}),
    ("mid_month_payday", {"unknown": 1}),
])
def test_bad_settings_are_refused(name, params):
    with pytest.raises(ValueError):
        inc.make(name, params)


# =====================================================================================
# 2. The calendars
# =====================================================================================
FULL = slate2._all_sessions()


def test_vix_settlement_exception_cases_from_the_readme_addendum():
    w = slate3.vix_settlement_dates(FULL)
    assert ts("2019-03-19") in w                    # the April 2019 expiration moved to Thursday 18 April (Good Friday)
    assert ts("2019-03-20") not in w
    assert ts("2024-06-18") in w                    # Juneteenth fell on the Wednesday
    assert ts("2024-06-19") not in w and ts("2024-06-18").weekday() == 1


def test_vix_settlement_steps_one_to_four_by_hand():
    # step 1: third Friday of M+1; step 2: closed -> the session before; step 3: 30 days before; step 4: closed -> before
    assert slate3.third_friday(2019, 4) == ts("2019-04-19")           # Good Friday, closed
    assert ts("2019-04-19") not in FULL and ts("2019-04-18") in FULL
    assert ts("2019-04-18") - pd.Timedelta(days=30) == ts("2019-03-19")
    assert slate3.third_friday(2024, 7) == ts("2024-07-19") and ts("2024-07-19") - pd.Timedelta(days=30) == ts("2024-06-19")
    assert ts("2024-06-19") not in FULL                                # Juneteenth, closed: the session before
    # an ordinary month: February 2020's third Friday is the 21st, so W = Wednesday 22 January
    assert ts("2020-01-22") in slate3.vix_settlement_dates(FULL)


def test_vix_settlement_2021_list_and_shape():
    w = slate3.vix_settlement_dates(FULL)
    got = [d.strftime("%m-%d") for d in w[w.year == 2021]]
    assert got == ["01-20", "02-17", "03-17", "04-21", "05-19", "06-16", "07-21", "08-18", "09-15", "10-20", "11-17", "12-22"]
    for y in range(1995, 2025):
        assert (w.year == y).sum() == 12, y
    assert set(w.weekday) <= {1, 2, 3}                                 # Wednesday, or the session before it
    assert (w.weekday == 2).mean() > 0.9
    assert all(d in FULL for d in w)


def test_mean_new_moons_k0_and_k259_from_the_readme_addendum():
    assert slate3.mean_new_moon_jde(0) == pytest.approx(2451550.09766, abs=1e-9)
    assert slate3.mean_new_moon_jde(259) == pytest.approx(2459198.520, abs=5e-4)
    a, b = slate3.mean_new_moon_utc(0), slate3.mean_new_moon_utc(259)
    assert (a.year, a.month, a.day, a.hour, a.minute) == (2000, 1, 6, 14, 20)
    assert (b.year, b.month, b.day, b.hour, b.minute) == (2020, 12, 15, 0, 29)
    assert slate3.new_moon_date(0) == ts("2000-01-06")
    assert slate3.new_moon_date(259) == ts("2020-12-14")               # New York date, a day before the UTC date


def test_new_moons_are_about_29_and_a_half_days_apart_and_windows_never_touch():
    d = slate3._new_moon_dates()
    gap = np.diff(d.values).astype("timedelta64[D]").astype(int)
    assert set(gap) <= {29, 30} and abs(gap.mean() - 29.5306) < 0.01
    assert gap.min() - 2 * 7 >= 15                                      # 15-day windows leave a gap of at least 15 days


def test_payday_examples_from_the_draft():
    P, I = slate3.payday_sessions(FULL)
    pair = {FULL[p]: FULL[i] for p, i in zip(P, I)}
    assert pair[ts("2021-05-14")] == ts("2021-05-17")                   # 15th on a Saturday: P Friday 14th, I Monday 17th
    assert pair[ts("2021-02-12")] == ts("2021-02-16")                   # 15th a Monday holiday: P Friday 12th, I Tuesday 16th
    assert pair[ts("2021-09-15")] == ts("2021-09-16")                   # the 15th is a session
    assert pair[ts("2021-08-13")] == ts("2021-08-16")                   # 15th on a Sunday
    assert pair[ts("2021-10-15")] == ts("2021-10-18")                   # 15th on a Friday: I is the Monday
    assert len([p for p in P if FULL[p].year == 2021]) == 12


@pytest.mark.parametrize("day,lag", [("2017-09-04", 3), ("2017-09-05", 2), ("2024-05-27", 2), ("2024-05-28", 1),
                                     ("1993-04-15", 3), ("2030-01-02", 1)])
def test_settlement_cycle_by_date(day, lag):
    assert slate3.settlement_lag(day) == lag


def test_tax_dates_and_the_next_session_rule():
    full_dates = {FULL[p] for p in slate3.tax_dates(FULL, "individual_and_corporate")}
    assert ts("2017-04-17") in full_dates and ts("2017-04-15") not in full_dates      # Saturday: the next session
    assert ts("2018-01-16") in full_dates                                             # 15 January 2018 was a holiday
    assert ts("2021-09-15") in full_dates and ts("2021-12-15") in full_dates
    corp = {FULL[p] for p in slate3.tax_dates(FULL, "corporate")}
    assert ts("2018-01-16") not in corp and ts("2018-04-16") in corp                  # 15 April 2018 was a Sunday
    for y in (1995, 2005, 2015):
        assert sum(d.year == y for d in full_dates) == 5 and sum(d.year == y for d in corp) == 4
    assert {d.month for d in full_dates} == {1, 4, 6, 9, 12} and {d.month for d in corp} == {4, 6, 9, 12}


# =====================================================================================
# 3. The rules, case by case
# =====================================================================================
# ------------------------------------------------------------------ T01
def plain_t01(panel, sym="SPY", target=0.10, cap=1.25, windows=(20, 40), lag=1, thr=0.05):
    """The draft as a slow loop that shares no code with the class."""
    c = list(panel.fields["c"][sym])
    T = len(c)
    l = [None] + [math.log(c[i] / c[i - 1]) for i in range(1, T)]

    def sigma(t):
        vals = []
        for n in windows:
            first = t - (lag + n - 1)
            if first < 1:
                return None
            vals.append(math.sqrt(252.0 / n * sum(l[t - k] ** 2 for k in range(lag, lag + n))))
        return max(vals)

    def E(t):
        s = sigma(t)
        if s is None:
            return None
        return cap if s == 0 else min(cap, target / s)

    on = []
    for t in range(T):
        a, b = (E(t), E(t - 1)) if t >= 1 else (None, None)
        on.append(a is not None and b is not None and a - b >= thr)
    return on


def shock_panel(j=50, l=0.15, n=220, start="2019-01-02"):
    """SPY flat at 100 except a one-off level shift of log size l on session j: exactly one non-zero return."""
    sess = cal.sessions(start, "2020-12-31")[:n]
    c = np.full(len(sess), 100.0)
    c[j:] = 100.0 * math.exp(l)
    return panel_from_prices(sess, {"SPY": c}, {"SPY": c})


def test_t01_one_old_shock_leaving_each_window_is_the_only_flow():
    # shock size 0.15: it leaves the 20-day window (t = j + 21: E 0.1877 -> 0.2656, F = 0.0779) and then the 40-day
    # window (t = j + 41: E -> the 125% cap, F = 0.98). Hand arithmetic, see the draft's own examples.
    panel = shock_panel(j=50, l=0.15)
    s = panel.sessions
    wn, wd = inc.make("risk_control_relevering").weights(panel)
    assert held_dates(wd) == [s[71], s[91]] and wn.to_numpy().sum() == 0
    sigma, F = inc.make("risk_control_relevering")._model(panel)
    assert sigma[51] == pytest.approx(math.sqrt(252 / 20) * 0.15) and sigma[71] == pytest.approx(math.sqrt(252 / 40) * 0.15)
    assert F[71] == pytest.approx(0.10 / sigma[71] - 0.10 / sigma[70]) and 0.05 <= F[71] < 0.10
    assert F[91] == pytest.approx(1.25 - 0.10 / sigma[90]) and F[51] < 0
    assert np.isnan(sigma[40]) and np.isfinite(sigma[41])                 # 40 returns exist before session 41


def test_t01_neighbours_threshold_ten_percent_and_lag_two():
    panel = shock_panel(j=50, l=0.15)
    s = panel.sessions
    _, wd = inc.make("risk_control_relevering", {"threshold": 0.10}).weights(panel)
    assert held_dates(wd) == [s[91]]                                      # the 0.078 purchase is below 10%
    _, wd = inc.make("risk_control_relevering", {"lag": 2}).weights(panel)
    assert held_dates(wd) == [s[72], s[92]]                               # one session later with a two-session lag
    # lag 2: sigma(t) uses returns t-2 .. t-n-1
    sigma, _ = inc.make("risk_control_relevering", {"lag": 2})._model(panel)
    assert sigma[52] == pytest.approx(math.sqrt(252 / 20) * 0.15) and sigma[51] == 0 and np.isnan(sigma[41])
    assert np.isfinite(sigma[42])


def test_t01_boundary_is_at_or_above_the_threshold():
    panel = shock_panel(j=50, l=0.15)
    _, F = inc.make("risk_control_relevering")._model(panel)
    exactly = float(F[71])
    s = panel.sessions
    _, wd = inc.make("risk_control_relevering", {"threshold": exactly}).weights(panel)
    assert s[71] in held_dates(wd)                                        # F >= threshold, with equality
    _, wd = inc.make("risk_control_relevering", {"threshold": exactly + 1e-9}).weights(panel)
    assert s[71] not in held_dates(wd)


@pytest.mark.parametrize("params", [{}, {"threshold": 0.10}, {"lag": 2}, {"threshold": 0.02}])
def test_t01_matches_the_draft_written_as_a_plain_loop(params):
    panel = shocky_panel()
    _, wd = inc.make("risk_control_relevering", params).weights(panel)
    want = plain_t01(panel, thr=params.get("threshold", 0.05), lag=params.get("lag", 1))
    assert list(wd["SPY"] > 0) == want
    assert sum(want) >= 5
    if params.get("threshold", 0.05) > 0.05:
        assert sum(want) < sum(plain_t01(panel))                         # a higher bar drops signals


def test_t01_every_signal_is_its_own_trade_and_no_night_is_held():
    panel = shocky_panel()
    wn, wd = inc.make("risk_control_relevering", {"threshold": 0.02}).weights(panel)
    runs = runs_of(wn["SPY"].to_numpy(), wd["SPY"].to_numpy())
    assert len(runs) == int(wd["SPY"].sum()) > 5 and all(a == b and a % 2 == 1 for a, b in runs)
    assert wn["SPY"].sum() == 0


def test_t01_a_missing_return_blanks_every_window_that_holds_it():
    panel = shock_panel(j=50, l=0.15)
    c = panel.fields["c"]["SPY"].copy()
    c.iloc[60] = np.nan                                                    # returns 60 and 61 are missing
    panel.fields["c"]["SPY"] = c
    sigma, _ = inc.make("risk_control_relevering")._model(panel)
    assert np.isnan(sigma[61:102]).all()          # sigma(t) holds returns t-1 .. t-40: 60 and 61 are in it for t = 61 .. 101
    assert np.isfinite(sigma[102]) and np.isfinite(sigma[60])


# ------------------------------------------------------------------ T02
def efa_spy_panel(days, n=260, start="2019-01-02", foreign="EFA"):
    """SPY opens at 100 and closes at 100 x (1 + days[t]); the foreign fund is flat."""
    sess = cal.sessions(start, "2021-12-31")[:n]
    d = np.zeros(len(sess))
    for i, v in days.items():
        d[i] = v
    spy_c = 100.0 * (1 + d)
    return panel_from_prices(sess, {foreign: np.full(len(sess), 50.0), "SPY": np.full(len(sess), 100.0)},
                             {foreign: np.full(len(sess), 50.0), "SPY": spy_c})


def alternating(n=260):
    """A calm history: day returns cycling through six values, none below -0.0015 (spread 0.0025 over 60 sessions),
    so that a day of -0.004 has z about -1.6 and no ordinary day is a signal."""
    cycle = [0.006, 0.0, 0.003, -0.0015, 0.004, 0.001]
    return {i: cycle[i % 6] for i in range(n)}


def plain_t02(panel, z_entry=-1.0, lookback=60):
    o, c = list(panel.fields["o"]["SPY"]), list(panel.fields["c"]["SPY"])
    d = [cc / oo - 1 for oo, cc in zip(o, c)]
    on = [False] * len(d)
    for t in range(lookback, len(d)):
        w = d[t - lookback:t]
        if any(math.isnan(x) for x in w) or math.isnan(d[t]):
            continue
        m = sum(w) / lookback
        s = math.sqrt(sum((x - m) ** 2 for x in w) / lookback)
        if s > 0 and d[t] / s <= z_entry:
            on[t] = True
    return on


def test_t02_a_fall_of_more_than_one_deviation_buys_the_foreign_fund_for_the_next_night():
    days = alternating()
    days[100] = -0.004                                      # z about -1.6 against the 0.0025 spread of the last 60 sessions
    panel = efa_spy_panel(days)
    s = panel.sessions
    st = inc.make("foreign_night_after_us_fall")
    wn, wd = st.weights(panel)
    assert st.symbols == ["EFA", "SPY"] and st.near_close_proxy is True
    assert held_dates(wn, col=0) == [s[101]] and wn["SPY"].sum() == 0 and wd.to_numpy().sum() == 0
    assert (wn["EFA"].iloc[101], wd["EFA"].iloc[101], wn["EFA"].iloc[100]) == (1.0, 0.0, 0.0)


def test_t02_two_deviation_neighbour_and_eem_neighbour():
    days = alternating()
    days[100] = -0.004                                      # z about -1.6: baseline yes, two deviations no
    days[150] = -0.04                                       # z about -15: both
    panel = efa_spy_panel(days)
    s = panel.sessions
    wn1, _ = inc.make("foreign_night_after_us_fall").weights(panel)
    wn2, _ = inc.make("foreign_night_after_us_fall", {"z_entry": -2.0}).weights(panel)
    assert held_dates(wn1) == [s[101], s[151]] and held_dates(wn2) == [s[151]]
    eem = efa_spy_panel(days, foreign="EEM")
    st = inc.make("foreign_night_after_us_fall", {"foreign": "EEM"})
    wn3, _ = st.weights(eem)
    assert st.symbols == ["EEM", "SPY"] and held_dates(wn3, col=0) == [s[101], s[151]]


def test_t02_matches_a_plain_loop_and_z_uses_the_sixty_sessions_before():
    panel = make_panel_sym(["EFA", "SPY"], "2005-01-03", "2008-12-31", seed=3, vol=0.01)
    wn, _ = inc.make("foreign_night_after_us_fall").weights(panel)
    on = plain_t02(panel)
    want = [False] + on[:-1]
    assert list(wn["EFA"] > 0) == want and sum(want) > 50
    # exactly 60 sessions are needed: the first 60 sessions never signal
    assert not any(on[:60])


def test_t02_flat_history_has_no_spread_so_no_signal():
    panel = efa_spy_panel({100: -0.03})                    # all earlier days are exactly zero: s = 0, z undefined
    wn, _ = inc.make("foreign_night_after_us_fall").weights(panel)
    assert wn.to_numpy().sum() == 0


def test_t02_a_missing_value_blocks_signals_until_it_leaves_the_window():
    days = alternating()
    days[110] = -0.04                                      # would signal
    days[150] = -0.04                                      # would signal
    days[170] = -0.04
    panel = efa_spy_panel(days)
    c = panel.fields["c"]["SPY"].copy()
    c.iloc[100] = np.nan                                   # d(100) missing: sessions 101 .. 160 have it in their window
    panel.fields["c"]["SPY"] = c
    s = panel.sessions
    wn, _ = inc.make("foreign_night_after_us_fall").weights(panel)
    assert held_dates(wn) == [s[171]]                      # 110 and 150 are inside 101 .. 160; 170 is past it


def test_t02_the_last_session_has_no_next_night():
    days = alternating()
    days[259] = -0.04
    panel = efa_spy_panel(days)
    wn, _ = inc.make("foreign_night_after_us_fall").weights(panel)
    assert wn.to_numpy().sum() == 0


# ------------------------------------------------------------------ T03
def test_t03_held_sessions_for_a_year_and_the_examples():
    panel = flat_panel("2021-01-04", "2021-12-31")
    wn, wd = inc.make("mid_month_payday").weights(panel)
    held = held_dates(wn)
    assert held == held_dates(wd) and len(held) == 12
    assert held == [ts(x) for x in ("2021-01-19", "2021-02-16", "2021-03-16", "2021-04-16", "2021-05-17", "2021-06-16",
                                    "2021-07-16", "2021-08-16", "2021-09-16", "2021-10-18", "2021-11-16", "2021-12-16")]
    # January 15 2021 was a Friday session: P = 15th, I = Tuesday 19th (Monday 18th was Martin Luther King Day)
    runs = runs_of(wn["SPY"].to_numpy(), wd["SPY"].to_numpy())
    assert len(runs) == 12 and all(b - a == 1 for a, b in runs)           # night and day of I: one trade of two segments
    i = panel.sessions.get_loc(ts("2021-05-17"))
    assert wn["SPY"].iloc[i - 1] == 0 and wd["SPY"].iloc[i - 1] == 0      # the payday itself is not held: bought at its close


def test_t03_two_session_neighbour_is_one_trade_of_four_segments():
    panel = flat_panel("2021-01-04", "2021-12-31")
    wn, wd = inc.make("mid_month_payday", {"hold_sessions": 2}).weights(panel)
    s = panel.sessions
    assert held_dates(wn) == held_dates(wd) and len(held_dates(wn)) == 24
    i = s.get_loc(ts("2021-05-17"))
    assert [wn["SPY"].iloc[i + k] for k in (-1, 0, 1, 2)] == [0, 1, 1, 0]
    runs = runs_of(wn["SPY"].to_numpy(), wd["SPY"].to_numpy())
    assert len(runs) == 12 and all(b - a == 3 for a, b in runs)


def test_t03_first_and_last_months_of_a_short_panel():
    panel = flat_panel("2021-05-17", "2021-06-16")                         # starts on I of May, ends on I of June
    wn, wd = inc.make("mid_month_payday").weights(panel)
    assert held_dates(wn) == [ts("2021-05-17"), ts("2021-06-16")]
    panel = flat_panel("2021-05-17", "2021-06-15")                         # the June payday is the last session: nothing yet
    wn, _ = inc.make("mid_month_payday").weights(panel)
    assert held_dates(wn) == [ts("2021-05-17")]


# ------------------------------------------------------------------ T04
def window_dates(panel, st):
    wn, wd = st.weights(panel)
    assert held_dates(wn) == held_dates(wd)
    return held_dates(wn)


def test_t04_window_lengths_follow_the_settlement_cycle():
    st = inc.make("tax_date_settlement_window")
    expect = {  # tax date: the held sessions (S* is the session before the first)
        "2017-04-17": ["2017-04-12", "2017-04-13", "2017-04-17"],                 # T+3, Good Friday closed
        "2017-06-15": ["2017-06-13", "2017-06-14", "2017-06-15"],
        "2017-09-15": ["2017-09-14", "2017-09-15"],                                # T+2 from 2017-09-05
        "2017-12-15": ["2017-12-14", "2017-12-15"],
        "2018-01-16": ["2018-01-12", "2018-01-16"],                                # 15th a holiday: T the 16th
        "2024-04-15": ["2024-04-12", "2024-04-15"],
        "2024-06-17": ["2024-06-17"],                                              # T+1 from 2024-05-28
        "2024-09-16": ["2024-09-16"],
    }
    for t, want in expect.items():
        y = int(t[:4])
        panel = flat_panel(f"{y}-01-02", f"{y}-12-29")
        held = window_dates(panel, st)
        assert [d for d in held if d.strftime("%Y-%m-%d") in want or abs((d - ts(t)).days) <= 4] == [ts(x) for x in want], t


def test_t04_runs_are_contiguous_trades_and_counts_by_setting():
    panel = flat_panel("2021-01-04", "2021-12-31")
    for params, n_runs, n_sessions in (({}, 5, 10), ({"dates": "corporate"}, 4, 8), ({"extra_sessions": 1}, 5, 15)):
        wn, wd = inc.make("tax_date_settlement_window", params).weights(panel)
        runs = runs_of(wn["SPY"].to_numpy(), wd["SPY"].to_numpy())
        assert len(runs) == n_runs and int(wd["SPY"].sum()) == n_sessions, params


def test_t04_extra_session_is_held_after_the_tax_date():
    panel = flat_panel("2017-01-03", "2017-12-29")
    held = window_dates(panel, inc.make("tax_date_settlement_window", {"extra_sessions": 1}))
    assert ts("2017-09-14") in held and ts("2017-09-15") in held and ts("2017-09-18") in held and ts("2017-09-19") not in held


def test_t04_corporate_neighbour_drops_january_only():
    panel = flat_panel("2021-01-04", "2021-12-31")
    base = set(window_dates(panel, inc.make("tax_date_settlement_window")))
    corp = set(window_dates(panel, inc.make("tax_date_settlement_window", {"dates": "corporate"})))
    assert corp < base and {d.month for d in base - corp} == {1} and {d.month for d in corp} == {4, 6, 9, 12}


def test_t04_a_window_that_starts_before_the_panel_is_cut_not_dropped():
    panel = flat_panel("2021-06-15", "2021-06-30")
    assert window_dates(panel, inc.make("tax_date_settlement_window")) == [ts("2021-06-15")]   # S* = 06-11 is not in the panel; 06-14 is not either


# ------------------------------------------------------------------ T05
def test_t05_holds_the_day_segment_on_settlement_wednesdays_from_2007():
    panel = flat_panel("2005-01-03", "2009-12-31")
    wn, wd = inc.make("vix_settlement_day").weights(panel)
    held = held_dates(wd)
    assert wn.to_numpy().sum() == 0
    assert held[0] == ts("2007-01-17") and not any(d.year < 2007 for d in held)
    assert len(held) == 36 and all(d.year >= 2007 for d in held)
    runs = runs_of(wn["SPY"].to_numpy(), wd["SPY"].to_numpy())
    assert len(runs) == 36 and all(a == b for a, b in runs)                  # day segments only: one trade each
    w = slate3.vix_settlement_dates(FULL)
    assert held == [d for d in w if ts("2007-01-01") <= d <= ts("2009-12-31")]


def test_t05_2021_dates_and_the_exception_days():
    panel = flat_panel("2019-01-02", "2024-12-31")
    held = held_dates(inc.make("vix_settlement_day").weights(panel)[1])
    assert ts("2019-03-19") in held and ts("2024-06-18") in held and ts("2019-03-20") not in held
    assert [d.strftime("%m-%d") for d in held if d.year == 2021] == [
        "01-20", "02-17", "03-17", "04-21", "05-19", "06-16", "07-21", "08-18", "09-15", "10-20", "11-17", "12-22"]


def test_t05_neighbour_holds_the_next_night_and_day_and_first_year_moves():
    panel = flat_panel("2007-01-03", "2008-12-31")
    wn, wd = inc.make("vix_settlement_day", {"hold_sessions": 2}).weights(panel)
    s = panel.sessions
    i = s.get_loc(ts("2007-01-17"))
    assert [wn["SPY"].iloc[i + k] for k in (0, 1, 2)] == [0, 1, 0] and [wd["SPY"].iloc[i + k] for k in (0, 1, 2)] == [1, 1, 0]
    runs = runs_of(wn["SPY"].to_numpy(), wd["SPY"].to_numpy())
    assert len(runs) == 24 and all(b - a == 2 for a, b in runs)             # day, night, day: one trade
    _, wd = inc.make("vix_settlement_day", {"first_year": 2008}).weights(panel)
    assert min(held_dates(wd)).year == 2008 and wd["SPY"].sum() == 12


# ------------------------------------------------------------------ T06
def test_t06_windows_around_the_december_2020_new_moon():
    panel = flat_panel("2020-11-02", "2021-02-26")
    wn, wd = inc.make("lunar_new_moon_window").weights(panel)
    held = held_dates(wn)
    assert held == held_dates(wd)
    dec = [d for d in held if ts("2020-12-01") <= d <= ts("2020-12-31")]
    assert dec == [d for d in panel.sessions if ts("2020-12-07") <= d <= ts("2020-12-21")]   # N = 14 Dec, +-7 days
    assert ts("2020-12-04") not in held and ts("2020-12-22") not in held
    assert slate3.new_moon_date(260) == ts("2021-01-13")
    assert [d for d in held if d.month == 1] == [d for d in panel.sessions if ts("2021-01-06") <= d <= ts("2021-01-20")]
    runs = runs_of(wn["SPY"].to_numpy(), wd["SPY"].to_numpy())
    assert len(runs) == 4 and all(b - a >= 19 for a, b in runs)             # each window is one long trade


def test_t06_short_window_neighbour_and_eem_neighbour():
    panel = flat_panel("2020-11-02", "2021-02-26", symbols=("EEM",))
    st = inc.make("lunar_new_moon_window", {"symbol": "EEM", "half_width_days": 2})
    assert st.symbols == ["EEM"]
    held = held_dates(st.weights(panel)[0])
    assert [d for d in held if d.month == 12] == [ts("2020-12-14"), ts("2020-12-15"), ts("2020-12-16")]   # 12 and 13 Dec: weekend


def test_t06_exposure_is_about_half_and_the_window_is_fifteen_days_wide():
    panel = flat_panel("2005-01-03", "2015-12-31")
    wn, _ = inc.make("lunar_new_moon_window").weights(panel)
    assert 0.46 < wn["SPY"].mean() < 0.54
    runs = runs_of(wn["SPY"].to_numpy(), wn["SPY"].to_numpy())
    assert 125 <= len(runs) <= 140                                            # about 12.4 windows a year


# ------------------------------------------------------------------ T07
def vote_panel(lqd_up, rf, start="2002-07-30"):
    """SPY, IEF and LQD flat except LQD, whose closes are constant inside each calendar month (so its month return
    is level[m] / level[m-1] - 1) and a RF series that is constant inside each month. Month 0 is July 2002."""
    sess = cal.sessions(start, pd.Timestamp(2002, 7, 1) + pd.offsets.MonthEnd(len(lqd_up)))
    ym = (np.asarray(sess.year) - 2002) * 12 + np.asarray(sess.month) - 7
    level = [100.0]
    for up in lqd_up[1:]:
        level.append(level[-1] * (1.01 if up else 0.99))
    lqd = np.array([level[m] for m in ym])
    flat = np.full(len(sess), 100.0)
    panel = panel_from_prices(sess, {"SPY": flat, "IEF": flat, "LQD": lqd}, {"SPY": flat, "IEF": flat, "LQD": lqd})
    panel.aux["RF"] = pd.Series([rf[m] for m in ym], index=sess, dtype=float)
    return panel


def plain_t07(panel, alternative="bond", k=12):
    """The draft as a slow loop that shares no code with the class: (day weights, night weights) of the stock."""
    s = panel.sessions
    T = len(s)
    ends = [i for i in range(T) if (i < T - 1 and s[i + 1].month != s[i].month)]   # panel ends in a complete month
    c = panel.fields["c"]["LQD"].to_numpy()
    rf = panel.aux["RF"].to_numpy()
    day = np.zeros(T)
    night = np.zeros(T)
    for n in range(1, len(ends)):
        r = c[ends[n]] / c[ends[n - 1]] - 1
        s1 = 1 if (not math.isnan(r) and r > 0) else 0
        s2 = 0
        if n >= k:
            prev = [rf[ends[q]] for q in range(n - k, n)]
            if not any(math.isnan(x) for x in prev + [rf[ends[n]]]):
                s2 = 1 if rf[ends[n]] <= sum(prev) / k else 0
        w = (s1 + s2) / 2
        a = ends[n] + 1
        e = ends[n + 1] + 1 if n + 1 < len(ends) else T
        for q in range(a, min(e, T)):
            day[q] = w
        for q in range(a + 1, min(e + 1, T)):
            night[q] = w
    return night, day


def test_t07_votes_weights_and_holding_dates():
    n_months = 42
    lqd_up = [True] * n_months                             # LQD up every month: s1 = 1
    rf = [0.0] * n_months                                  # a flat zero rate: at or below its average once 12 months exist
    panel = vote_panel(lqd_up, rf)
    s = panel.sessions
    wn, wd = inc.make("cross_asset_vote").weights(panel)
    assert list(wn.columns) == ["SPY", "IEF", "LQD"] and wn["LQD"].sum() == 0 and wd["LQD"].sum() == 0
    me = np.flatnonzero((cal.month_positions(s)["from_end"] == 1).to_numpy())
    # nothing before the first full month's decision: July 2002 is the panel's first month, August the first decision
    assert wd.iloc[:me[1] + 1].to_numpy().sum() == 0 and wn.iloc[:me[1] + 2].to_numpy().sum() == 0
    # decisions 1 .. 11 cannot compute the rate member (no 12 earlier month-ends in the panel): w = 0.5
    a = me[1] + 1                                          # first session of September 2002
    assert (wd["SPY"].iloc[a], wd["IEF"].iloc[a]) == (0.5, 0.5) and (wn["SPY"].iloc[a], wn["IEF"].iloc[a]) == (0, 0)
    assert (wn["SPY"].iloc[a + 1], wn["IEF"].iloc[a + 1]) == (0.5, 0.5)
    # the decision at the 12th earlier month-end exists from month index 12: full stock weight
    b = me[12] + 1
    assert wd["SPY"].iloc[b] == 1.0 and wd["IEF"].iloc[b] == 0.0 and wn["SPY"].iloc[b] == 0.5     # night[b] still the old 0.5
    assert wn["SPY"].iloc[b + 1] == 1.0
    # held to the opening auction after the next month-end: night[first of M+2] carries month M's weight
    e = me[13] + 1
    assert wn["SPY"].iloc[e] == 1.0 and wd["SPY"].iloc[e] == 1.0


@pytest.mark.parametrize("alt", ["bond", "cash"])
def test_t07_matches_a_plain_loop_on_random_votes(alt):
    rng = np.random.default_rng(11)
    n_months = 42
    lqd_up = list(rng.random(n_months) < 0.55)
    rf = list(np.round(np.cumsum(rng.normal(0, 0.002, n_months)) + 0.03, 4))
    panel = vote_panel(lqd_up, rf)
    st = inc.make("cross_asset_vote", {"alternative": alt})
    wn, wd = st.weights(panel)
    night, day = plain_t07(panel, alt)
    assert np.allclose(wn["SPY"], night) and np.allclose(wd["SPY"], day)
    stock_days = wd["SPY"].to_numpy()
    assert set(np.unique(stock_days)) <= {0.0, 0.5, 1.0} and len(set(np.unique(stock_days))) == 3
    if alt == "bond":
        held = (wd["SPY"] + wd["IEF"]).to_numpy()
        assert set(np.unique(held[held > 0])) == {1.0}
    else:
        assert wd["IEF"].sum() == 0


def test_t07_rate_member_is_at_or_below_and_uses_the_last_twelve_month_ends():
    n_months = 30
    lqd_up = [False] * n_months                            # s1 = 0 throughout: the weight is the rate member alone
    rising = [0.01 * m for m in range(n_months)]           # above its trailing average every month
    falling = [0.5 - 0.01 * m for m in range(n_months)]    # below its trailing average every month
    for rf, expect in ((rising, 0.0), (falling, 0.5), ([0.0] * n_months, 0.5)):
        panel = vote_panel(lqd_up, rf)
        s = panel.sessions
        _, wd = inc.make("cross_asset_vote").weights(panel)
        me = np.flatnonzero((cal.month_positions(s)["from_end"] == 1).to_numpy())
        assert wd["SPY"].iloc[me[14] + 1] == expect          # month 14 has twelve earlier month-ends: the member counts
        assert wd["SPY"].iloc[me[5] + 1] == 0.0              # month 5 does not: the member counts as 0
    # the average excludes the month itself: rate equal to its twelve-month average is "at or below"
    rf = [0.5] * 18                                        # 0.5 is exact in binary, so the mean of twelve of them is 0.5
    panel = vote_panel([False] * 18, rf)
    _, wd = inc.make("cross_asset_vote").weights(panel)
    me = np.flatnonzero((cal.month_positions(panel.sessions)["from_end"] == 1).to_numpy())
    assert wd["SPY"].iloc[me[13] + 1] == 0.5


def test_t07_a_missing_member_counts_as_zero_and_a_flat_credit_month_is_not_above_zero():
    n_months = 20
    panel = vote_panel([True] * n_months, [0.0] * n_months)
    s = panel.sessions
    me = np.flatnonzero((cal.month_positions(s)["from_end"] == 1).to_numpy())
    c = panel.fields["c"]["LQD"].copy()
    c.iloc[me[14]] = np.nan                                # LQD's close at month-end 14 is missing: s1 = 0 for months 14 and 15
    panel.fields["c"]["LQD"] = c
    _, wd = inc.make("cross_asset_vote").weights(panel)
    assert wd["SPY"].iloc[me[14] + 1] == 0.5 and wd["SPY"].iloc[me[15] + 1] == 0.5 and wd["SPY"].iloc[me[16] + 1] == 1.0
    flat = vote_panel([True] + [False] * 3, [0.0] * 4)
    flat.fields["c"]["LQD"] = pd.Series(100.0, index=flat.sessions)
    _, wd = inc.make("cross_asset_vote").weights(flat)
    assert wd["SPY"].to_numpy().max() == 0.0               # a return of exactly zero is not above 0; and no twelve months of rate yet


def test_t07_unchanged_weight_does_not_trade():
    panel = vote_panel([True] * 20, [0.0] * 20)
    wn, wd = inc.make("cross_asset_vote").weights(panel)
    res = run_backtest(wn, wd, panel, CostModel())
    me = np.flatnonzero((cal.month_positions(panel.sessions)["from_end"] == 1).to_numpy())
    turn = res.turnover.to_numpy()
    assert turn[me[3] + 2] == 0 and turn[me[4] + 2] == 0     # w is 0.5 in both months: nothing at the month boundary
    assert turn[me[12] + 1] > 0                              # the first full-vote month changes 0.5 to 1.0 at the open


# ------------------------------------------------------------------ T08
def sector_panel(start="1998-12-22", end="2007-12-31", seed=3, vol=0.01):
    return make_panel_sym(SECTORS, start, end, seed=seed, vol=vol)


def plain_t08(panel, top=3, training="expanding", first=2003):
    """The draft as a slow loop with numpy.polyfit: (night, day) weights of the nine sectors."""
    s = panel.sessions
    T = len(s)
    c = panel.fields["c"][SECTORS].to_numpy()
    ends = [i for i in range(T) if i < T - 1 and s[i + 1].month != s[i].month]
    R = np.full((len(ends), 9), np.nan)
    for k in range(1, len(ends)):
        R[k] = c[ends[k]] / c[ends[k - 1]] - 1
    night, day = np.zeros((T, 9)), np.zeros((T, 9))
    for k in range(len(ends)):
        Y = s[ends[k]].year - 1
        dec = [q for q in range(len(ends)) if s[ends[q]].year == Y and s[ends[q]].month == 12]
        if Y < first or not dec:
            continue
        kY = dec[0]
        lo = 1 if training == "expanding" else max(1, kY - 59)
        f = np.zeros(9)
        for i in range(9):
            terms = []
            for j in range(9):
                x, y = R[lo - 1:kY, j], R[lo:kY + 1, i]
                ok = np.isfinite(x) & np.isfinite(y)
                b, a = np.polyfit(x[ok], y[ok], 1)
                terms.append(a + b * R[k, j])
            f[i] = np.mean(terms)
        order = sorted(range(9), key=lambda i: (-f[i], i))[:top]
        a0 = ends[k] + 1
        e = ends[k + 1] + 1 if k + 1 < len(ends) else T
        for i in order:
            day[a0:min(e, T), i] = 1 / top
            night[a0 + 1:min(e + 1, T), i] = 1 / top
    return night, day


@pytest.mark.parametrize("params", [{}, {"top": 2}, {"training": "rolling60"}, {"first_refit_year": 2005}])
def test_t08_matches_the_draft_written_as_a_plain_loop(params):
    panel = sector_panel()
    wn, wd = inc.make("sector_combination_forecast", params).weights(panel)
    night, day = plain_t08(panel, **{{"first_refit_year": "first"}.get(k, k): v for k, v in params.items()})
    assert np.allclose(wn.to_numpy(), night) and np.allclose(wd.to_numpy(), day)
    assert wd.to_numpy().sum() > 100


def test_t08_first_holding_is_february_of_the_year_after_the_first_refit():
    panel = sector_panel()
    s = panel.sessions
    wn, wd = inc.make("sector_combination_forecast").weights(panel)
    held = wd.index[(wd.sum(axis=1) > 0).to_numpy()]
    assert held[0] == ts("2004-02-02")                       # the forecast at the end of January 2004 buys at the 2 Feb open
    assert wd.loc["2004-02-02"].sum() == pytest.approx(1.0) and (wd.loc["2004-02-02"] > 0).sum() == 3
    assert wn.loc["2004-02-02"].sum() == 0 and wn.loc["2004-02-03"].sum() == pytest.approx(1.0)
    assert wd.loc[:"2004-01-30"].to_numpy().sum() == 0 and wn.loc[:"2004-02-02"].to_numpy().sum() == 0
    # a later first refit year moves the first holding
    _, wd5 = inc.make("sector_combination_forecast", {"first_refit_year": 2005}).weights(panel)
    assert wd5.index[(wd5.sum(axis=1) > 0).to_numpy()][0] == ts("2006-02-01")
    # the weights are 1/top each; top 2
    _, wd2 = inc.make("sector_combination_forecast", {"top": 2}).weights(panel)
    assert set(np.round(wd2.to_numpy()[wd2.to_numpy() > 0], 12)) == {0.5}


def test_t08_a_pick_that_stays_keeps_its_weight_across_the_month_boundary():
    panel = sector_panel()
    wn, wd = inc.make("sector_combination_forecast").weights(panel)
    res = run_backtest(wn, wd, panel, CostModel())
    me = np.flatnonzero((cal.month_positions(panel.sessions)["from_end"] == 1).to_numpy())
    changed = 0
    for k in range(60, 100):
        a = me[k] + 1                                          # first session of the new month: night old, day new
        old, new = wn.iloc[a].to_numpy(), wd.iloc[a].to_numpy()
        assert res.turnover.iloc[a] == pytest.approx(np.abs(new - old).sum(), abs=1e-12)
        changed += int((np.abs(new - old) > 0).any())
    assert changed > 0


def test_t08_refit_recovers_an_exact_line_and_uses_the_window_it_is_told():
    rng = np.random.default_rng(0)
    K = 100
    R = rng.normal(0, 0.05, (K, 9))
    R[0] = np.nan
    st = inc.make("sector_combination_forecast")
    # a planted exact relation for the pair (target 3, predictor 5): y(m+1) = 0.01 + 0.5 x(m) in every month
    R[1:, 3] = 0.01 + 0.5 * R[:-1, 5]
    a, b = st._refit(R, 99)
    assert a[3, 5] == pytest.approx(0.01) and b[3, 5] == pytest.approx(0.5)
    assert abs(b[3, 2]) < 0.5                                  # other predictors do not carry the planted slope
    # rolling60 uses only the last 60 target months: change the relation before them
    R2 = R.copy()
    R2[1:40, 3] = -0.02 + 2.0 * R2[0:39, 5]
    a1, b1 = st._refit(R2, 99)
    assert b1[3, 5] != pytest.approx(0.5, abs=1e-3)
    a2, b2 = inc.make("sector_combination_forecast", {"training": "rolling60"})._refit(R2, 99)
    assert a2[3, 5] == pytest.approx(0.01) and b2[3, 5] == pytest.approx(0.5)
    # the first refit's count: January 1999 is the first full month, so target months February 1999 .. December 2003 = 59
    panel = sector_panel()
    me = np.flatnonzero((cal.month_positions(panel.sessions)["from_end"] == 1).to_numpy())
    dec03 = next(k for k, p in enumerate(me) if panel.sessions[p] == ts("2003-12-31"))
    assert panel.sessions[me[0]] == ts("1998-12-31") and dec03 - 1 == 59            # targets 2 .. dec03 -> 59 pairs


def test_t08_a_pair_with_a_missing_return_is_left_out_of_its_own_regression_only():
    rng = np.random.default_rng(1)
    R = rng.normal(0, 0.05, (60, 9))
    R[0] = np.nan
    R[30, 4] = np.nan                                          # sector 4's return in one month is missing
    st = inc.make("sector_combination_forecast")
    a, b = st._refit(R, 59)
    # pair (i=1, j=4): the target month whose predictor R[30, 4] is missing (month 31) is left out of this line only
    x, y = R[:-1, 4], R[1:, 1]
    ok = np.isfinite(x) & np.isfinite(y)
    slope, icpt = np.polyfit(x[ok], y[ok], 1)
    assert b[1, 4] == pytest.approx(slope) and a[1, 4] == pytest.approx(icpt)
    x, y = R[:-1, 2], R[1:, 1]                                 # a pair that does not touch sector 4's gap in x
    ok = np.isfinite(x) & np.isfinite(y)
    slope, icpt = np.polyfit(x[ok], y[ok], 1)
    assert b[1, 2] == pytest.approx(slope)
    # a line with fewer than two pairs cannot be fitted
    R3 = R.copy()
    R3[:, 6] = np.nan
    a3, b3 = st._refit(R3, 59)
    assert np.isnan(a3[:, 6]).all() and np.isnan(b3[6, :]).all() and np.isfinite(a3[1, 2])


def test_t08_a_missing_predictor_return_leaves_the_month_in_cash_and_a_sector_without_forecast_is_not_picked():
    panel = sector_panel()
    s = panel.sessions
    me = np.flatnonzero((cal.month_positions(s)["from_end"] == 1).to_numpy())
    jan04 = next(k for k, p in enumerate(me) if s[p] == ts("2004-01-30"))
    c = panel.fields["c"]["XLB"].copy()
    c.iloc[me[jan04]] = np.nan                                 # R_XLB(January 2004) is missing: all nine terms are needed
    panel.fields["c"]["XLB"] = c
    st = inc.make("sector_combination_forecast")
    picks = st._picks(panel)
    assert picks[jan04] == [] and picks[jan04 + 1] == []       # February's return of XLB is missing too (needs January's close)
    assert len(picks[jan04 + 2]) == 3
    _, wd = st.weights(panel)
    assert wd.iloc[me[jan04] + 1].sum() == 0 and wd.iloc[me[jan04 + 2] + 1].sum() == pytest.approx(1.0)


def test_t08_ties_go_to_the_order_of_the_sectors():
    st = inc.make("sector_combination_forecast")
    panel = flat_panel("1998-12-22", "2005-12-30", symbols=tuple(SECTORS))
    # flat prices: every return is zero, every fit has no spread, no forecast exists at all
    assert all(v == [] for v in st._picks(panel).values())
    # with random prices one can force exact ties by giving every sector the same prices
    sess = cal.sessions("1998-12-22", "2005-12-30")
    rng = np.random.default_rng(0)
    c = 100 * np.cumprod(1 + rng.normal(0, 0.01, len(sess)))
    same = panel_from_prices(sess, {s: c for s in SECTORS}, {s: c for s in SECTORS})
    picks = st._picks(same)
    assert all(v == [0, 1, 2] for v in picks.values())          # identical forecasts: XLB, XLE, XLF


def test_t08_decisions_before_a_dec_refit_exist_use_nothing():
    # the data is only as long as 2003: no refit year is complete before the end of 2003, so there are no decisions in 2003
    panel = sector_panel(end="2003-12-31")
    _, wd = inc.make("sector_combination_forecast").weights(panel)
    assert wd.to_numpy().sum() == 0
    panel = sector_panel(end="2004-06-30")
    _, wd = inc.make("sector_combination_forecast").weights(panel)
    assert wd.index[(wd.sum(axis=1) > 0).to_numpy()][0] == ts("2004-02-02")


def test_t08_walk_forward_every_weight_through_a_year_end_is_blind_to_the_following_year():
    panel = sector_panel()
    s = panel.sessions
    st = inc.make("sector_combination_forecast")
    p = int(s.searchsorted(ts("2005-01-03")))                   # first session of 2005
    garbage = panel.copy()
    rng = np.random.default_rng(9)
    for name, df in garbage.fields.items():
        vals = df.to_numpy(dtype=float, copy=True)
        vals[p:] = vals[p:] * rng.uniform(0.3, 3.0, vals[p:].shape)
        garbage.fields[name] = pd.DataFrame(vals, index=df.index, columns=df.columns)
    a = st.weights(panel)
    b = st.weights(garbage)
    for x, y in zip(a, b):
        assert np.allclose(x.iloc[:p + 1].to_numpy(), y.iloc[:p + 1].to_numpy())     # through day[first session of 2005]
    # and the later year does change (the garbage is not a no-op)
    assert not np.allclose(a[1].iloc[p + 30:].to_numpy(), b[1].iloc[p + 30:].to_numpy())


# =====================================================================================
# 4. The custom twins
# =====================================================================================
def test_t01_twin_keeps_the_trade_count_per_year_and_the_pool_rules():
    panel = shocky_panel("2000-01-03", "2005-12-30")
    st = inc.make("risk_control_relevering", {"threshold": 0.03})
    _, wd = st.weights(panel)
    sigma, F = st._model(panel)
    trades = np.flatnonzero(wd["SPY"].to_numpy() > 0)
    years = np.asarray(panel.sessions.year)
    for seed in range(3):
        wn2, wd2 = st.null_weights(panel, np.random.default_rng(seed))
        twin = np.flatnonzero(wd2["SPY"].to_numpy() > 0)
        assert wn2.to_numpy().sum() == 0 and len(twin) == len(trades) > 10
        assert Counter(years[twin]) == Counter(years[trades])                         # same year
        assert len(set(twin)) == len(twin) and not set(twin) & set(trades)            # without replacement, no trade session
        assert (np.abs(F[twin]) < 0.01).all()


def test_t01_twin_band_and_nearest_five_fallback():
    st = inc.make("risk_control_relevering")
    panel = shocky_panel("2000-01-03", "2002-12-31", seed=8)
    sigma, F = st._model(panel)
    _, wd = st.weights(panel)
    trades = np.flatnonzero(wd["SPY"].to_numpy() > 0)
    _, wd2 = st.null_weights(panel, np.random.default_rng(2))
    twin = np.flatnonzero(wd2["SPY"].to_numpy() > 0)
    assert len(twin) == len(trades) > 3
    # every twin session is in the band of a trade of its own year, or (the fallback) among the nearest five of one
    for u in twin:
        mates = [t for t in trades if panel.sessions.year[t] == panel.sessions.year[u]]
        in_band = any(sigma[t] / 1.25 <= sigma[u] <= 1.25 * sigma[t] for t in mates)
        year_quiet = np.flatnonzero((np.abs(F) < 0.01) & np.isfinite(sigma) & (panel.sessions.year == panel.sessions.year[u]))
        nearest = any(u in year_quiet[np.argsort(np.abs(sigma[year_quiet] - sigma[t]), kind="stable")[:5]] for t in mates)
        assert in_band or nearest
    # a forced fallback: the shock panel ends on its only trade; the year's other quiet sessions all sit far from its sigma
    sp = shock_panel(j=50, l=0.15, n=72)
    st = inc.make("risk_control_relevering")
    _, wd = st.weights(sp)
    assert held_dates(wd) == [sp.sessions[71]]
    sg, F = st._model(sp)
    band = (np.abs(F) < 0.01) & np.isfinite(sg) & (sg >= sg[71] / 1.25) & (sg <= 1.25 * sg[71])
    assert not band.any()                                          # the band pool is empty: the fallback is used
    for seed in range(8):
        _, wd2 = st.null_weights(sp, np.random.default_rng(seed))
        u = np.flatnonzero(wd2["SPY"].to_numpy() > 0)
        assert len(u) == 1 and 52 <= u[0] <= 56                    # nearest five by sigma: sessions 52 .. 56 (ties by date)


def test_t01_twin_with_no_candidate_is_skipped_and_logged(caplog):
    sp = shock_panel(j=50, l=0.15, n=72)
    sp2 = sp.copy()
    st = inc.make("risk_control_relevering")
    # every session but the trade has |F| >= 0.01 or an undefined sigma: no twin session exists
    monkey = st._model

    def model(panel):
        sigma, F = monkey(panel)
        F = np.where(np.arange(len(F)) == 71, F, np.where(np.isfinite(F), 0.5, F))
        return sigma, F
    st._model = model
    with caplog.at_level(logging.WARNING):
        _, wd = st.null_weights(sp2, np.random.default_rng(0))
    assert wd["SPY"].sum() == 0 and "skipped" in caplog.text


def test_t02_twin_holds_efa_or_spy_on_exactly_the_same_nights():
    panel = make_panel_sym(["EFA", "SPY"], "2005-01-03", "2008-12-31", seed=3, vol=0.01)
    st = inc.make("foreign_night_after_us_fall")
    wn, _ = st.weights(panel)
    nights = set(np.flatnonzero(wn["EFA"].to_numpy() > 0))
    frac = []
    for seed in range(20):
        tn, td = st.null_weights(panel, np.random.default_rng(seed))
        e, u = tn["EFA"].to_numpy() > 0, tn["SPY"].to_numpy() > 0
        assert set(np.flatnonzero(e | u)) == nights and not (e & u).any() and td.to_numpy().sum() == 0
        frac.append(e.sum() / len(nights))
    assert 0.42 < np.mean(frac) < 0.58 and len(set(frac)) > 3          # a fair coin per trade
    a = st.null_weights(panel, np.random.default_rng(0))[0]["EFA"]
    b = st.null_weights(panel, np.random.default_rng(0))[0]["EFA"]
    assert (a == b).all()                                              # the seed fixes it


def test_t03_twin_matches_year_and_weekday_and_avoids_turn_events_expiry_and_i():
    panel = flat_panel("2005-01-03", "2012-12-31")
    sess = panel.sessions
    st = inc.make("mid_month_payday")
    i_pos = np.flatnonzero(slate3._on_panel(panel, st._i_positions()))
    year, wday = np.asarray(sess.year), np.asarray(sess.weekday)
    mp = cal.month_positions(sess)
    events = slate3._event_mask(sess) | slate3._mask(sess, cal.opex_days(sess[0], sess[-1]))
    for seed in range(3):
        tn, td = st.null_weights(panel, np.random.default_rng(seed))
        night = tn["SPY"].to_numpy() > 0
        assert (night == (td["SPY"].to_numpy() > 0)).all()
        drawn = np.flatnonzero(night)
        assert len(drawn) == len(i_pos) == 96                                         # 12 a year over 8 years
        assert Counter(zip(year[drawn], wday[drawn])) == Counter(zip(year[i_pos], wday[i_pos]))
        for u in drawn:
            assert mp["from_start"].iloc[u] > 3 and mp["from_end"].iloc[u] > 3 and not events[u] and u not in set(i_pos)
    a = st.null_weights(panel, np.random.default_rng(0))[0]["SPY"]
    assert (a == st.null_weights(panel, np.random.default_rng(0))[0]["SPY"]).all()
    assert not (a == st.null_weights(panel, np.random.default_rng(1))[0]["SPY"]).all()


def test_t03_twin_two_session_neighbour_holds_the_drawn_session_and_the_next():
    panel = flat_panel("2005-01-03", "2012-12-31")
    st = inc.make("mid_month_payday", {"hold_sessions": 2})
    n_trades = int(slate3._on_panel(panel, st._i_positions()).sum())
    tn, _ = st.null_weights(panel, np.random.default_rng(4))
    night = tn["SPY"].to_numpy() > 0
    runs = runs_of(tn["SPY"].to_numpy(), tn["SPY"].to_numpy())
    assert n_trades == 96 and 2 * n_trades - 8 <= night.sum() <= 2 * n_trades        # pairs, less the few that touch
    assert all((b - a + 1) % 2 == 0 and b - a + 1 >= 4 for a, b in runs)            # whole sessions, at least two each


def test_t04_twin_keeps_length_month_and_stays_inside_the_month(caplog):
    panel = flat_panel("2005-01-03", "2012-12-31")
    sess = panel.sessions
    st = inc.make("tax_date_settlement_window")
    wn, _ = st.weights(panel)
    rule = wn["SPY"].to_numpy() > 0
    mp = cal.month_positions(sess)
    events = slate3._event_mask(sess) | slate3._mask(sess, cal.opex_days(sess[0], sess[-1]))
    ym = np.asarray(sess.year) * 100 + np.asarray(sess.month)
    for seed in range(3):
        with caplog.at_level(logging.WARNING):
            tn, td = st.null_weights(panel, np.random.default_rng(seed))
        tw = tn["SPY"].to_numpy() > 0
        assert (tw == (td["SPY"].to_numpy() > 0)).all() and tw.sum() == rule.sum()
        assert not (tw & rule).any()
        for month in np.unique(ym[rule]):
            sel = ym == month
            assert tw[sel].sum() == rule[sel].sum()                              # same length, same calendar month
            idx = np.flatnonzero(tw & sel)
            assert idx[-1] - idx[0] + 1 == len(idx)                              # consecutive sessions
            assert mp["from_start"].iloc[idx[0]] >= 5 and mp["from_end"].iloc[idx[-1]] >= 5
        if "event condition dropped" not in caplog.text:
            assert not (tw & events).any()


def test_t04_twin_drops_the_event_condition_when_nothing_qualifies_and_counts_it(monkeypatch, caplog):
    panel = flat_panel("2019-01-02", "2019-12-31")
    st = inc.make("tax_date_settlement_window")
    monkeypatch.setattr(slate3, "_event_mask", lambda sess: np.ones(len(sess), dtype=bool))
    with caplog.at_level(logging.WARNING):
        tn, _ = st.null_weights(panel, np.random.default_rng(0))
    assert "event condition dropped for 5 trades" in caplog.text
    assert tn["SPY"].sum() == st.weights(panel)[0]["SPY"].sum()


def test_t05_twin_same_year_weekday_and_not_settlement_expiry_or_event():
    panel = flat_panel("2007-01-03", "2012-12-31")
    sess = panel.sessions
    year, wday = np.asarray(sess.year), np.asarray(sess.weekday)
    bad = slate3._mask(sess, slate3.vix_settlement_dates(FULL)) | slate3._mask(sess, cal.opex_days(sess[0], sess[-1])) \
        | slate3._event_mask(sess)
    st = inc.make("vix_settlement_day")
    w = np.flatnonzero(slate3._mask(sess, st._w()))
    assert len(w) == 72
    for seed in range(3):
        tn, td = st.null_weights(panel, np.random.default_rng(seed))
        drawn = np.flatnonzero(td["SPY"].to_numpy() > 0)
        assert tn.to_numpy().sum() == 0 and len(drawn) == len(w)
        assert Counter(zip(year[drawn], wday[drawn])) == Counter(zip(year[w], wday[w]))
        assert not bad[drawn].any() and not (set(drawn) & set(w))
    assert not (st.null_weights(panel, np.random.default_rng(0))[1].to_numpy() == st.null_weights(panel, np.random.default_rng(1))[1].to_numpy()).all()


def test_t05_twin_two_session_neighbour_is_day_night_day_from_an_ordinary_session():
    panel = flat_panel("2007-01-03", "2012-12-31")
    sess = panel.sessions
    bad = slate3._mask(sess, slate3.vix_settlement_dates(FULL)) | slate3._mask(sess, cal.opex_days(sess[0], sess[-1])) \
        | slate3._event_mask(sess)
    st = inc.make("vix_settlement_day", {"hold_sessions": 2})
    tn, td = st.null_weights(panel, np.random.default_rng(2))
    runs = runs_of(tn["SPY"].to_numpy(), td["SPY"].to_numpy())
    assert len(runs) >= 68 and all((b - a + 1) % 3 == 0 and a % 2 == 1 for a, b in runs)
    assert not any(bad[(a - 1) // 2] for a, b in runs)                              # each run starts on an ordinary day segment


def test_t07_twin_deals_each_years_weights_to_that_years_months():
    n_months = 42
    rng = np.random.default_rng(11)
    panel = vote_panel(list(rng.random(n_months) < 0.55), list(np.round(np.cumsum(rng.normal(0, 0.002, n_months)) + 0.03, 4)))
    s = panel.sessions
    st = inc.make("cross_asset_vote")
    me = np.flatnonzero((cal.month_positions(s)["from_end"] == 1).to_numpy())
    years = np.asarray(s.year)[me]

    def by_decision(w):
        return {i: float(w["SPY"].iloc[me[i] + 1]) for i in range(1, len(me) - 1)}
    real = by_decision(st.weights(panel)[1])
    differs = 0
    for seed in range(10):
        tw = by_decision(st.null_weights(panel, np.random.default_rng(seed))[1])
        for y in set(years[1:-1]):
            idx = [i for i in real if years[i] == y]
            assert sorted(real[i] for i in idx) == sorted(tw[i] for i in idx)          # same weights, same year
        differs += real != tw
    assert differs >= 8                                                                 # and the order does change
    assert st.null_weights(panel, np.random.default_rng(0))[0].shape == panel.fields["c"][st.symbols].shape


def test_t07_twin_cash_neighbour_keeps_bond_at_zero():
    panel = vote_panel([True] * 30, [0.0] * 30)
    st = inc.make("cross_asset_vote", {"alternative": "cash"})
    tn, td = st.null_weights(panel, np.random.default_rng(1))
    assert td["IEF"].sum() == 0 and tn["IEF"].sum() == 0 and tn["LQD"].sum() == 0


def test_t08_twin_picks_random_sectors_in_the_same_months_with_the_same_weights():
    panel = sector_panel()
    st = inc.make("sector_combination_forecast")
    wn, wd = st.weights(panel)
    real_months = (wd.sum(axis=1) > 0).to_numpy()
    different = 0
    for seed in range(5):
        tn, td = st.null_weights(panel, np.random.default_rng(seed))
        assert ((td.sum(axis=1) > 0).to_numpy() == real_months).all()                       # same holding dates
        assert np.allclose(tn.sum(axis=1), wn.sum(axis=1)) and np.allclose(td.sum(axis=1), wd.sum(axis=1))
        assert set(np.round(td.to_numpy()[td.to_numpy() > 0], 12)) == {round(1 / 3, 12)}
        assert (td > 0).sum(axis=1).max() == 3
        different += int(not np.allclose(td.to_numpy(), wd.to_numpy()))
    assert different == 5
    # drawn uniformly: over many months every sector is picked about a third of the time
    share = (td > 0).to_numpy().mean(axis=0) / ((td > 0).to_numpy().sum(axis=1).mean())
    assert (np.abs(share - 1 / 9) < 0.05).all()


# =====================================================================================
# 5. The daily look-ahead test
# =====================================================================================
LEAK_CASES = [
    ("risk_control_relevering", {}, 4), ("risk_control_relevering", {"threshold": 0.10}, 4),
    ("risk_control_relevering", {"lag": 2}, 4),
    ("foreign_night_after_us_fall", {}, 4), ("foreign_night_after_us_fall", {"foreign": "EEM"}, 4),
    ("foreign_night_after_us_fall", {"z_entry": -2.0}, 4),
    ("mid_month_payday", {}, 4), ("mid_month_payday", {"hold_sessions": 2}, 4),
    ("tax_date_settlement_window", {}, 4), ("tax_date_settlement_window", {"extra_sessions": 1}, 4),
    ("tax_date_settlement_window", {"dates": "corporate"}, 4),
    ("vix_settlement_day", {}, 4), ("vix_settlement_day", {"hold_sessions": 2}, 4),
    ("lunar_new_moon_window", {}, 4), ("lunar_new_moon_window", {"symbol": "EEM"}, 4),
    ("lunar_new_moon_window", {"half_width_days": 2}, 4),
    ("cross_asset_vote", {}, 4), ("cross_asset_vote", {"alternative": "cash"}, 4),
    ("sector_combination_forecast", {}, 8), ("sector_combination_forecast", {"top": 2}, 8),
    ("sector_combination_forecast", {"training": "rolling60"}, 8),
]


def leak_panel(name, st):
    if name == "sector_combination_forecast":
        return sector_panel(seed=2)
    if name == "cross_asset_vote":
        return make_panel_sym(st.symbols, "2002-07-30", "2007-12-31", seed=2, vol=0.01)
    if name == "vix_settlement_day":
        return make_panel_sym(st.symbols, "2005-01-03", "2010-12-31", seed=2)
    if name == "risk_control_relevering":
        return shocky_panel("2000-01-03", "2005-12-30", seed=2)
    return make_panel_sym(st.symbols, "2000-01-03", "2005-12-30", seed=2, vol=0.01)


@pytest.mark.parametrize("name,params,n_dates", LEAK_CASES)
def test_daily_classes_pass_the_scramble_test(name, params, n_dates):
    st = inc.make(name, params)
    assert st.near_close_proxy is (name == "foreign_night_after_us_fall")
    panel = leak_panel(name, st)
    out = daily_leak.check(st, panel, n_dates=n_dates)
    assert out["ok"], out["failures"]
    assert out["strict"] is (name != "foreign_night_after_us_fall")
    wn, wd = st.weights(panel)
    assert wn.to_numpy().sum() + wd.to_numpy().sum() > 0                  # the test is not passing on an empty rule


def test_the_rules_actually_trade_on_the_leak_panels():
    for name, params, _ in LEAK_CASES:
        st = inc.make(name, params)
        wn, wd = st.weights(leak_panel(name, st))
        assert (wn.to_numpy() > 0).sum() + (wd.to_numpy() > 0).sum() >= 5, (name, params)


def test_t02_declared_strict_would_fail_so_the_near_close_declaration_is_needed():
    class Strict(slate3.ForeignNightAfterUsFall):
        near_close_proxy = False

    panel = make_panel_sym(["EFA", "SPY"], "2000-01-03", "2005-12-30", seed=2, vol=0.01)
    out = daily_leak.check(Strict(), panel, n_dates=6)
    assert not out["ok"] and any("previous close" in f for f in out["failures"])


def test_the_daily_leak_test_catches_cheating_versions_of_t01_and_t07():
    class CheatT01(slate3.RiskControlRelevering):
        def weights(self, panel):
            wn, wd = super().weights(panel)
            wd["SPY"] = ((panel.fields["c"]["SPY"] / panel.fields["o"]["SPY"] - 1.0) > 0).astype(float)   # today's close
            return wn, wd

    panel = shocky_panel("2000-01-03", "2005-12-30", seed=2)
    assert not daily_leak.check(CheatT01(), panel, n_dates=4)["ok"]

    class CheatT07(slate3.CrossAssetVote):
        def _decisions(self, panel):                    # reads one month-end too late
            dec = super()._decisions(panel)
            return {i: dec[i + 1] for i in dec if i + 1 in dec}

    panel = make_panel_sym(["SPY", "IEF", "LQD"], "2002-07-30", "2007-12-31", seed=2, vol=0.01)
    assert not daily_leak.check(CheatT07(), panel, n_dates=6)["ok"]


class WholeSampleT08(slate3.SectorCombinationForecast):
    """Planted look-ahead: the same model fitted once on the whole sample, and used for every forecast."""
    name = "sector_combination_forecast_planted_leak"

    def _refit(self, R, k_end):
        return super()._refit(R, len(R) - 1)


@pytest.mark.parametrize("training", ["expanding", "rolling60"])
def test_t08_planted_whole_sample_fit_fails_the_look_ahead_test_and_the_real_class_passes(training):
    panel = sector_panel(seed=2)
    real = inc.make("sector_combination_forecast", {"training": training})
    leaky = WholeSampleT08(training=training)
    assert daily_leak.check(real, panel, n_dates=12)["ok"]
    out = daily_leak.check(leaky, panel, n_dates=12)
    assert not out["ok"] and any("depend on data from that session or later" in f for f in out["failures"])
    # the plant is a real change to the picks, not a no-op: both fit the same way and differ only in what they saw
    wn_r, wd_r = real.weights(panel)
    wn_l, wd_l = leaky.weights(panel)
    assert not np.allclose(wd_r.to_numpy(), wd_l.to_numpy())
    assert wd_l.to_numpy().sum() == pytest.approx(wd_r.to_numpy().sum(), rel=0.2)


def test_t08_the_real_model_is_unchanged_by_the_future_but_the_planted_one_is():
    panel = sector_panel(seed=2)
    s = panel.sessions
    p = int(s.searchsorted(ts("2006-01-03")))
    changed = panel.copy()
    for name, df in changed.fields.items():
        vals = df.to_numpy(dtype=float, copy=True)
        vals[p:] = np.nan
        changed.fields[name] = pd.DataFrame(vals, index=df.index, columns=df.columns)
    real = inc.make("sector_combination_forecast")
    leaky = WholeSampleT08()
    for st, same in ((real, True), (leaky, False)):
        a, b = st.weights(panel)[1], st.weights(changed)[1]
        assert np.allclose(a.iloc[:p].to_numpy(), b.iloc[:p].to_numpy()) == same
