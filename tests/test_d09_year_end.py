"""D09 at the year end (research/drafts/d09-year-end/NOTE.md). PAPER ONLY: no network (a fence fails any connect), no
keys, no Discord.

A decision panel reaches five sessions past the decision day (qlab.stockbot.bot.FUTURE_SESSIONS), so the decisions of
2026-12-24 to 2026-12-31 build panels that reach into 2027, and the decision and the close panel of 2027-01-04 (the
year's first session) are built before any session of 2027 is stored. The panel builder asks every fund for a file of
every year on the panel, and the bot's cache gets a year's first fund files only at that year's first REFRESH, so
until this fix all six decisions failed closed (MissingStockData) and the close of 2027-01-04 raised. These tests pin
down that such a year now holds every fund with no bars, and that nothing changes on any other day.
"""
from __future__ import annotations

import socket

import numpy as np
import pandas as pd
import pytest

from qlab import cal
from qlab.data import minute, stocks
from qlab.stockbot import bot as sb
from qlab.stockbot import feed
from qlab.stocks import panel as panel_mod


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def tripped(*args, **kwargs):
        pytest.fail("a test touched the network")
    monkeypatch.setattr(socket.socket, "connect", tripped)
    try:
        import requests
        monkeypatch.setattr(requests.Session, "request", tripped)
    except ImportError:
        pass


def _bars(day, price: float, n: int) -> pd.DataFrame:
    """n 15-minute bars from the session's open, all at one price."""
    opening = cal.session_open(pd.Timestamp(day))
    t = [(opening + pd.Timedelta(minutes=15 * b)).tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ") for b in range(n)]
    return pd.DataFrame({"t": t, "o": price, "h": price, "l": price, "c": price, "v": 1000.0, "n": 10.0, "vw": price})


# =====================================================================================================================
# the year with nothing stored, on its own (no research caches needed)
# =====================================================================================================================
@pytest.fixture
def no_research_files(monkeypatch):
    """No research file for any year: what qlab.stocks.panel._year_inputs finds for 2027 on the live machine."""
    monkeypatch.setattr(panel_mod, "_year_inputs",
                        lambda year, bar_minutes: ({"keys": [], "funds": []}, f"nothing-{year}-{bar_minutes}"))


def test_a_year_with_no_fund_stored_holds_every_fund_with_no_bars(tmp_path, no_research_files):
    data = feed.LiveSource(feed.BotCache(tmp_path)).year_bars(2027, 30)
    days = cal.sessions("2027-01-01", "2027-12-31")
    assert list(data["funds"]) == list(panel_mod.FUNDS)
    for f in ("o", "h", "l", "c", "vw"):
        assert data["f_" + f].shape == (len(days), 13, len(panel_mod.FUNDS))
        assert np.isnan(data["f_" + f]).all()
    assert (data["f_v"] == 0.0).all() and "f_n" not in data
    # the bot's own year file still lists only what is stored (nothing): the funds are added on reading it
    assert list(feed.BotCache(tmp_path).year_bars(2027, 30)["funds"]) == []


def test_the_years_first_decision_keeps_todays_sector_bars(tmp_path, no_research_files):
    T = pd.Timestamp("2027-01-04")
    src = feed.LiveSource(feed.BotCache(tmp_path), session=T, fund_bars={"XLK": _bars(T, 250.0, 24)})
    data = src.year_bars(2027, 30)
    assert list(data["funds"]) == list(panel_mod.FUNDS)
    d = int(np.searchsorted(data["days"], T.value // 10**9))
    j = list(data["funds"]).index("XLK")
    assert (data["f_c"][d, :12, j] == 250.0).all() and np.isnan(data["f_c"][d, 12:, j]).all()
    others = [i for i, f in enumerate(data["funds"]) if f != "XLK"]
    assert np.isnan(data["f_c"][:, :, others]).all()


def test_a_year_with_any_fund_stored_is_left_as_it_is(tmp_path, no_research_files):
    cache = feed.BotCache(tmp_path)
    cache.store_bars("SPY", _bars("2027-01-04", 600.0, 26))
    data = feed.LiveSource(cache).year_bars(2027, 30)
    assert list(data["funds"]) == ["SPY"]          # a fund missing now is really missing: the panel still refuses it


@pytest.mark.parametrize("year", [2025, 2026])
def test_years_up_to_the_research_caches_end_are_never_filled_in(tmp_path, no_research_files, year):
    data = feed.BotCache(tmp_path).year_bars(year, 30)
    assert list(data["funds"]) == []
    assert feed._year_not_stored_yet(data, year) is data


# =====================================================================================================================
# the panels themselves, on the research caches (skipped where they are not stored)
# =====================================================================================================================
@pytest.fixture(scope="module")
def cache(tmp_path_factory):
    """An empty bot cache (shared by these tests, so the 2026 bar file is built once) and twenty keys of November."""
    try:
        top = stocks.top200()
        stocks.spells()
    except (FileNotFoundError, OSError) as exc:
        pytest.skip(f"the research reference files are not stored: {exc}")
    stored = (stocks.BARS15_DIR / "AAPL" / "2026.csv.gz", minute.MINUTE_DIR / "SPY" / "2026.csv.gz")
    if not all(p.exists() for p in stored):
        pytest.skip("the research caches are not stored")
    keys = sorted(set(top.loc[top["month"] == "2026-11", "key"]))[:20]
    return feed.BotCache(tmp_path_factory.mktemp("year-end-cache")), keys


def _decision_panel(cache, keys, T, **live):
    T = pd.Timestamp(T)
    return panel_mod.build_stock_panel(T, sb._future_end(T), history_from="2026-09-01", keys=keys,
                                       source=feed.LiveSource(cache, session=T, **live), decision_day=T)


def test_without_the_fix_the_decision_of_12_24_is_refused(cache, monkeypatch):
    """The failure itself: the panel builder refuses 2027 for lack of the funds' files."""
    monkeypatch.setattr(feed, "_year_not_stored_yet", lambda data, year: data)
    with pytest.raises(panel_mod.MissingStockData, match="fund SPY for 2027"):
        _decision_panel(*cache, "2026-12-24")


@pytest.mark.parametrize("day", ["2026-12-24", "2026-12-31"])
def test_the_decisions_whose_five_sessions_ahead_reach_2027_build(cache, day):
    p = _decision_panel(*cache, day)
    T = pd.Timestamp(day)
    d = int(p.days.get_loc(T))
    assert p.days[-1] == sb._future_end(T) and p.days[-1].year == 2027 and len(p.days) - 1 - d == sb.FUTURE_SESSIONS
    for f in panel_mod.FUNDS:                      # ahead of the decision there is nothing, as on any other day
        assert np.isnan(p.ref[f].c[d + 1:]).all() and np.isnan(p.ref[f].C[d + 1:]).all()
    assert np.isnan(p.c[d + 1:]).all() and np.isnan(p.C[d:]).all()


def test_the_years_first_decision_and_close_panel_build(cache):
    keys = cache[1]
    T = pd.Timestamp("2027-01-04")
    sector = {f: _bars(T, 100.0 + i, 24) for i, f in enumerate(panel_mod.SECTOR_FUNDS)}
    p = _decision_panel(*cache, T, fund_bars=sector)
    d = int(p.days.get_loc(T))
    for i, f in enumerate(panel_mod.SECTOR_FUNDS):     # today's sector bars to 15:30, as read at 15:47
        assert (p.ref[f].c[d, :12] == 100.0 + i).all() and np.isnan(p.ref[f].c[d, 12:]).all()
    for f in set(panel_mod.FUNDS) - set(panel_mod.SECTOR_FUNDS):   # never read at DECIDE, on any day
        assert np.isnan(p.ref[f].c[d]).all()
    # CLOSE_BOOK on 2027-01-04 stores the held keys' session first, then builds a ten-session close panel; the funds'
    # bars of the day come only at REFRESH, later (the last test here, as it stores a 2027 file in the shared cache)
    bot_cache = cache[0]
    bot_cache.store_bars(keys[0], _bars(T, 50.0, 26))
    start = sb._window_start(T)
    close = panel_mod.build_stock_panel(start, T, keys=[keys[0]], history_from=start,
                                        source=feed.LiveSource(bot_cache))
    assert close.days[-1] == T and close.days[0].year == 2026 and close.meta["missing"] == []
    assert all(np.isnan(close.ref[f].c[-1]).all() for f in panel_mod.FUNDS)


def test_on_any_other_day_nothing_changes(cache, monkeypatch):
    """The decision of 2026-12-23 (five sessions ahead: 2026-12-31) never fills a year in: every year comes back as
    the very object it was."""
    calls = []
    real = feed._year_not_stored_yet

    def spy(data, year):
        out = real(data, year)
        calls.append((year, out is data))
        return out

    monkeypatch.setattr(feed, "_year_not_stored_yet", spy)
    p = _decision_panel(*cache, "2026-12-23")
    assert p.days[-1] == pd.Timestamp("2026-12-31")
    assert calls == [(2026, True)]
