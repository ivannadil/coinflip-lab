"""The live bots' S&P 500 members (qlab/stockbot/members.py, bank W003): the changes since the research's list ends reach
the two bots' month lists, their panels and their downloads, on the evening the file names and not before, and never the
research. The first part reads the lab's real files; the rest is made up (five stocks, a fake market-data host)."""
from __future__ import annotations

import hashlib

import numpy as np
import pandas as pd
import pytest

from qlab import cal
from qlab.data import minute, stocks, store
from qlab.stackbot import clock as stack_clock
from qlab.stackbot import data as D
from qlab.stockbot import bot as sb
from qlab.stockbot import clock, feed, members, universe
from qlab.stocks import panel as panel_mod

from .test_stackbot_build import FakeAlpaca, _feed_bot, at, home, no_network  # noqa: F401
from .test_stockbot import FakeNotifier, _config

NY = "America/New_York"
ME, JANUARY = "2026-12-31", "2027-01-04"
# {the first session of a new month's list: (members, sha256)} of the copy of the source its rows came from
# (data/reference/sp500/README.md): the last row's tickers in order, joined by commas
SOURCE = {JANUARY: (503, "bd59caeb73f0a3a19ec6a9b15e87729ccd2cc35aae3893fbc7b4fbee545edf0a")}


# =====================================================================================================================
# the lab's real files
# =====================================================================================================================
@pytest.mark.parametrize("day", SOURCE)
def test_the_real_changes_give_the_sources_own_member_list(day):
    now = sorted(members.spells().set_index("key")["ticker"][members.members_on(day)])
    assert (len(now), hashlib.sha256(",".join(now).encode()).hexdigest()) == SOURCE[day]


def test_every_month_that_first_uses_a_row_is_held_against_the_source():
    firsts = {f"{cal.next_session(day):%Y-%m-%d}" for day in members.changes()["used_from"].unique()}
    assert firsts == set(SOURCE)


@pytest.fixture(params=["the file", "the file a month on"])
def real(request, tmp_path, monkeypatch):
    """The lab's own file, and the same with a next update on it (made up): the tests of it must outlive an update."""
    if request.param == "the file a month on":
        rows = members.changes()
        first = cal.next_session(rows["used_from"].max())
        evening = [s for s in cal.sessions(first, first + pd.Timedelta(days=31)) if s.month == first.month][-1]
        gone = next(t for t in rows.loc[rows["change"] == "joined", "ticker"] if t in members.members_on(first))
        path = tmp_path / "live_changes.csv"
        path.write_text(members.CHANGES.read_text() + f"{first:%Y-%m-%d},{gone},left,{evening:%Y-%m-%d}\n"
                                                      f"{first:%Y-%m-%d},ZZZZ,joined,{evening:%Y-%m-%d}\n")
        monkeypatch.setattr(members, "CHANGES", path)
        assert len(members.changes()) == len(rows) + 2
    return members.changes()


def test_until_the_evening_of_the_new_list_the_members_are_the_researchs(real):
    old, new, rows = stocks.spells(), members.spells(), real
    first = rows["used_from"].min()
    assert first == pd.Timestamp(ME)                       # the first evening that had the file: no older list may change
    for s in cal.sessions("2026-06-01", first - pd.Timedelta(days=1)):
        assert stocks.members_on(s, new) == stocks.members_on(s, old), s
    a, b = set(stocks.members_on(first, old)), set(stocks.members_on(first, new))
    assert a <= b and b - a == set(rows.loc[(rows["used_from"] == first) & (rows["change"] == "joined"), "ticker"])


def test_a_stock_that_left_keeps_its_key_and_its_past(real):
    old, new = stocks.spells().set_index("key"), members.spells().set_index("key")
    gone = list(real.loc[real["change"] == "left", "ticker"])
    left = [t for t in gone if t in old.index]                          # any other had joined through the file itself
    assert len(left) >= 11 and old.loc[left, "end"].isna().all() and new.loc[gone, "end"].notna().all()
    pd.testing.assert_frame_equal(new.loc[left, ["ticker", "start", "asof"]], old.loc[left, ["ticker", "start", "asof"]])
    rest = old.index.difference(left)
    pd.testing.assert_frame_equal(new.loc[rest], old.loc[rest])                      # nobody else changes


def test_the_research_never_sees_the_changes(real):
    joined = set(real.loc[real["change"] == "joined", "ticker"])
    for t in (stocks.spells(), panel_mod.PanelSource().spells()):
        assert not joined & set(t["key"])
    for day, rows in real.groupby("used_from"):
        by = {c: set(g["ticker"]) for c, g in rows.groupby("change")}
        first = cal.next_session(day)                                   # of the first month whose list has these rows
        assert not joined & set(stocks.members_on(first))
        assert by["joined"] - by.get("left", set()) <= set(members.members_on(first))


# =====================================================================================================================
# what a row does, and which rows are refused
# =====================================================================================================================
def table(**end) -> pd.DataFrame:
    """Members AAA to DDD since 2016 (`end`: when one left), as stocks.spells() gives them."""
    return pd.DataFrame([{"key": k, "ticker": k, "start": pd.Timestamp("2016-01-04"), "end": pd.Timestamp(end[k]) if k in end
                          else pd.NaT, "asof": None} for k in ("AAA", "BBB", "CCC", "DDD")])


def rows(tmp_path, *lines) -> pd.DataFrame:
    path = tmp_path / "live_changes.csv"
    path.write_text("\n".join(["date,ticker,change,used_from", *lines]) + "\n")
    return members.changes(path)


def on(t, day) -> list[str]:
    return stocks.members_on(day, t)


def test_a_change_counts_from_the_evening_of_the_new_list(tmp_path):
    t = members.with_changes(table(), rows(tmp_path, "2026-10-05,NEW,joined,2026-12-31", "2026-10-05,CCC,left,2026-12-31"))
    assert on(t, "2026-12-30") == ["AAA", "BBB", "CCC", "DDD"]
    assert on(t, ME) == ["AAA", "BBB", "CCC", "DDD", "NEW"]                      # both: the prices of that day are fetched
    assert on(t, JANUARY) == ["AAA", "BBB", "DDD", "NEW"]
    new = t.set_index("key").loc["NEW"]
    assert new["ticker"] == "NEW" and pd.isna(new["end"]) and pd.isna(new["asof"])
    assert t.dtypes.equals(table().dtypes)


def test_no_change_gives_the_same_table(tmp_path):
    none = rows(tmp_path, "2026-10-05,NEW,joined,2026-12-31").iloc[:0]
    pd.testing.assert_frame_equal(members.with_changes(table(), none), table())


def test_a_stock_can_join_and_leave_later(tmp_path):
    t = members.with_changes(table(), rows(tmp_path, "2027-03-10,NEW,left,2027-03-31", "2026-10-05,NEW,joined,2026-12-31"))
    assert "NEW" in on(t, "2027-03-31") and "NEW" not in on(t, "2027-04-01") and len(t) == 5


def test_a_change_on_the_new_months_first_session_is_in_time(tmp_path):
    t = members.with_changes(table(), rows(tmp_path, f"{JANUARY},NEW,joined,{ME}", f"{JANUARY},CCC,left,{ME}"))
    assert on(t, JANUARY) == ["AAA", "BBB", "DDD", "NEW"]


@pytest.mark.parametrize("line, why", [
    ("2026-10-05,AAA,joined,2026-12-31", "AAA is a key already"),
    ("2026-10-05,EEE,left,2026-12-31", "EEE is not a running member"),
    ("2026-10-05,DDD,left,2026-12-31", "DDD is not a running member"),            # it left in 2020
    ("2026-10-05,NEW,added,2026-12-31", "'joined' or 'left'"),
    ("2026-10-05,NEW,joined,2026-12-30", "not the last session of a month"),
    ("2026-10-05,NEW,joined,2027-01-31", "not the last session of a month"),      # a Sunday
    ("2027-01-05,NEW,joined,2026-12-31", "later than 2027-01-04"),
    ("2026-08-18,NEW,joined,2026-12-31", "the member list, which runs to 2026-08-18, has it already"),
    ("2026-10-05,new,joined,2026-12-31", "not a stock key"),
    (",NEW,joined,2026-12-31", "a date is not a date"),
    ("2026-10-05,NEW,joined,", "a used_from is not a date"),
    ("05/10/2026,NEW,joined,2026-12-31", "a date is not a date"),
])
def test_a_row_that_does_not_fit_is_refused(tmp_path, line, why):
    with pytest.raises(stocks.StockDataError, match=why):
        members.with_changes(table(DDD="2020-01-02"), rows(tmp_path, line), "2026-08-18")


@pytest.mark.parametrize("change", ["joined", "left"])
def test_the_same_change_twice_is_refused(tmp_path, change):
    ticker = {"joined": "NEW", "left": "CCC"}[change]
    twice = [f"2026-10-05,{ticker},{change},2026-12-31", f"2026-11-05,{ticker},{change},2026-12-31"]
    with pytest.raises(members.MembersError, match=ticker):
        members.with_changes(table(), rows(tmp_path, *twice))


def test_the_bots_refuse_a_missing_an_empty_an_odd_and_an_outdated_file(tmp_path, monkeypatch):
    """Outdated: the research's own list has been renewed since and has the change itself."""
    monkeypatch.setattr(members, "CHANGES", tmp_path / "changes.csv")
    with pytest.raises(members.MembersError, match="is missing"):
        members.spells()
    members.CHANGES.write_text("date,ticker,change,used_from\n")
    with pytest.raises(members.MembersError, match="has no row"):
        members.members_on(JANUARY)
    members.CHANGES.write_text("date,ticker,change\n2026-10-05,NEW,joined\n")
    with pytest.raises(members.MembersError, match="must have the columns"):
        members.members_on(JANUARY)
    members.CHANGES.write_text("date,ticker,change,used_from\n2026-08-18,NEW,joined,2026-12-31\n")
    with pytest.raises(members.MembersError, match="which runs to 2026-08-18, has it already"):
        members.members_on(JANUARY)


# =====================================================================================================================
# a made-up world: both bots' own month-end, with one stock that joined and one that left
# =====================================================================================================================
VOLUME = {"AAA": 5.0, "NEW": 4.5, "BBB": 4.0, "CCC": 3.0, "DDD": 2.0}       # millions a day: the three most traded are listed
DECEMBER = ["AAA", "BBB", "CCC"]


class Host(FakeAlpaca):
    down = blank = ""                          # a stock whose every request fails; one the host has no price of

    def __call__(self, path, params):
        one = None if path == "/v2/stocks/bars" else path.split("/")[3]          # asked for by itself
        if self.down and self.down in (one or params["symbols"]).split(","):
            raise minute.MinuteDataError("network error")
        out = super().__call__("/v2/stocks/bars", {**params, "symbols": one or params["symbols"]})
        out["bars"].pop(self.blank, None)
        for sym, bars in out["bars"].items():
            for b in bars:
                b["v"] = VOLUME.get(sym, 1.0) * 1e6
        return {**out, "bars": out["bars"].get(one, [])} if one else out

    def asked(self, sym, timeframe="1Day", adjustment="raw"):
        """The first day of each request that named the stock."""
        return [f"{pd.Timestamp(p['start']).tz_convert(NY):%Y-%m-%d}" for _, p in self.calls if p["timeframe"] == timeframe
                and p["adjustment"] == adjustment and "page_token" not in p and sym in p["symbols"].split(",")]


@pytest.fixture
def world(tmp_path, monkeypatch):
    """No research file at all; December's list is AAA, BBB, CCC; NEW joined and CCC left on 2026-10-05."""
    ref, none = tmp_path / "ref", tmp_path / "no-research"
    ref.mkdir()
    (ref / "components.csv").write_text('date,tickers\n2016-01-04,"AAA,BBB,CCC,DDD"\n2026-08-18,"AAA,BBB,CCC,DDD"\n')
    (ref / "live_changes.csv").write_text("date,ticker,change,used_from\n2026-10-05,NEW,joined,2026-12-31\n"
                                          "2026-10-05,CCC,left,2026-12-31\n")
    monkeypatch.setattr(stocks, "COMPONENTS", ref / "components.csv")
    monkeypatch.setattr(members, "CHANGES", ref / "live_changes.csv")
    monkeypatch.setattr(stocks, "TOP", 3)
    monkeypatch.setattr(stocks, "DAILY_FROM", "2026-06-01")
    for name in ("DAILY_DIR", "ALL_DIR", "BARS15_DIR"):
        monkeypatch.setattr(stocks, name, none)
    monkeypatch.setattr(stocks, "_manifest", lambda: {})
    monkeypatch.setattr(stocks, "top200", lambda: pd.DataFrame(
        {"month": "2026-12", "first_session": "2026-12-01", "rank": [1, 2, 3], "key": DECEMBER, "ticker": DECEMBER,
         "median_dollar_volume": 1}))
    monkeypatch.setattr(panel_mod, "_year_inputs", lambda year, m: ({"keys": [], "funds": []}, f"none-{year}-{m}"))
    fund = pd.DataFrame({"open": 100.0, "high": 101.0, "low": 99.0, "close": 100.5, "adj_close": 100.5, "volume": 1e6,
                         "dividend": 0.0, "split": 0.0}, index=cal.sessions("2026-01-02", ME))
    monkeypatch.setattr(store, "load", lambda name: fund.copy())
    return tmp_path


class Bot:
    """One of the two bots, its live provider and its fake host."""

    def __init__(self, name, root, monkeypatch):
        self.name, self.host, self.plans = name, Host(), []
        if name == "D09":
            self.bot = sb.StockBot(_config(("D09",)), sb.BotPaths(root), FakeNotifier(), sb.AlpacaProvider(get=self.host))
            self.top = self.bot.paths.top200_live
            monkeypatch.setattr(stocks, "download_bars15", lambda plan, verbose=True: self.plans.append(plan) or {})
        else:
            self.bot, _ = _feed_bot(root, monkeypatch, DECEMBER)
            self.bot.provider = D.AlpacaProvider(get=self.host)
            self.top = self.bot.top200_live

    def evening(self, day):
        self.host.calls.clear()
        out = self.bot.provider.refresh(self.bot, pd.Timestamp(day), at(day, "16:45"))
        assert not out["errors"], out
        return out

    def finish(self, day, when=None, hour="16:45"):
        """D09's whole REFRESH of `day`, at that hour of `when` (the same day by default): how it ended."""
        return self.bot.refresh(pd.Timestamp(day), at(when or day, hour))["status"]

    def listed(self): return list(pd.read_csv(self.top)["key"]) if self.top.exists() else None

    def said(self): return [title.split(": ", 1)[1] for _, title, _ in self.bot.notifier.sent]

    def panel(self, first="2026-12-01", last="2027-01-08"):
        source = feed.LiveSource(self.bot.cache, live_top=feed.load_live_top(self.top))
        return panel_mod.build_stock_panel(first, last, history_from=first, source=source)


@pytest.fixture(params=["D09", "Stack 2"])
def live(request, world, monkeypatch):
    b = Bot(request.param, world, monkeypatch)
    yield b
    b.bot.close()


def test_the_new_months_list_has_the_stock_that_joined_and_not_the_one_that_left(live):
    live.evening(ME)
    top = pd.read_csv(live.top)
    assert list(top["month"].unique()) == ["2027-01"]
    assert list(zip(top["rank"], top["key"], top["ticker"])) == [(1, "AAA", "AAA"), (2, "NEW", "NEW"), (3, "BBB", "BBB")]


def test_the_stock_that_joined_gets_its_prices_that_evening(live):
    """All of its daily rows, raw to be ranked and then adjusted, since no research file has them; and its bars."""
    live.evening(ME)
    assert live.host.asked("NEW") == ["2026-06-01"] * 2
    assert all(live.host.asked("NEW", adjustment=a) == ["2026-06-01"] for a in ("split", "dividend", "all"))
    kept = live.bot.cache.daily("NEW")
    assert len(kept) == len(cal.sessions("2026-06-01", ME)) and set(kept) >= {"o", "h", "l", "c", "v", "c_split", "c_div"}
    assert len(live.bot.cache.c_all("NEW")) == len(kept)
    assert live.host.asked("NEW", "15Min")


def test_the_years_of_bars_the_panel_wants_for_it_are_asked_for(live):
    live.evening(ME)
    if live.name == "D09":                                        # by the research download, into the research cache
        plan, = live.plans
        assert [(r.key, r.ticker, r.years) for r in plan.itertuples() if r.key == "NEW"] == [("NEW", "NEW", [2026])]
    else:
        plan = feed.missing_history(feed.load_live_top(live.top))
        assert [(r.key, r.ticker, r.years) for r in plan.itertuples() if r.key == "NEW"] == [("NEW", "NEW", [2026])]


def test_the_panel_takes_the_list_as_it_was_in_each_month(live):
    live.evening(ME)
    p = live.panel()
    listed = pd.DataFrame(np.asarray(p.U), index=p.days, columns=p.keys).astype(bool)
    assert sorted(p.keys) == ["AAA", "BBB", "CCC", "NEW"]
    december, january = listed.loc[:ME], listed.loc[JANUARY:]
    assert december[DECEMBER].all().all() and not december["NEW"].any()
    assert january[["AAA", "BBB", "NEW"]].all().all() and not january["CCC"].any()


def test_a_new_stock_whose_first_download_fails_is_waited_for(live):
    """Nothing is stored of it yet, so a list made without it would lack it for the whole month."""
    live.host.down = "NEW"
    out = live.bot.provider.refresh(live.bot, pd.Timestamp(ME), at(ME, "16:45"))
    said = out["errors"] if live.name == "D09" else [out["list_error"]]
    assert said == ["NEW: a multi-symbol request failed after retries"] and not live.top.exists()
    live.host.down = ""
    live.evening(ME)
    assert list(pd.read_csv(live.top)["key"]) == ["AAA", "NEW", "BBB"]


def test_an_old_members_failed_download_holds_only_the_stack_bot_back(live):
    """D09 ranks it on what is stored, as it always has."""
    live.evening("2026-12-30")
    live.host.down = "DDD"
    out = live.bot.provider.refresh(live.bot, pd.Timestamp(ME), at(ME, "16:45"))
    if live.name == "D09":
        assert out["errors"] == [] and out["member_errors"] == 1
        assert list(pd.read_csv(live.top)["key"]) == ["AAA", "NEW", "BBB"]
    else:
        assert out["list_error"].startswith("DDD: ") and not live.top.exists()


def market_open(plan, verbose=True):
    """The history download refuses while the market is open."""
    raise stocks.StockDataError("the market is open: bars are downloaded only when it is closed")


INCOMPLETE, WITHOUT = "REFRESH of 2026-12-31 incomplete", "the list of 2027-01 was made without NEW"
d09 = pytest.mark.parametrize("live", ["D09"], indirect=True)


@d09
def test_the_wait_for_a_new_stock_ends_before_the_months_first_session(live):
    """That day's decision needs a list: from 07:50 on, when the stack bot ends its own wait, it is made without it."""
    assert clock.NEW_MEMBER_WAIT_ENDS == stack_clock.LAST_START_BEFORE_OPEN
    live.host.down = "NEW"
    for when, hour in ((ME, "16:45"), ("2027-01-02", "12:00"), (JANUARY, "07:49")):
        assert live.finish(ME, when, hour) == "RETRY" and live.listed() is None
    assert live.said() == [INCOMPLETE]
    assert live.finish(ME, JANUARY, "07:50") == "DONE" and live.listed() == ["AAA", "BBB", "DDD"]
    assert live.said() == [INCOMPLETE, WITHOUT] and ME not in live.bot.cache.missing_history(JANUARY)
    assert live.finish(JANUARY) == "DONE" and live.said() == [INCOMPLETE, WITHOUT]


@d09
def test_an_evening_finished_late_keeps_the_later_days(live, monkeypatch):
    """B055. Each try replaces the daily files. They used to end on the late evening's own day then, and the next
    decision found no price of the days since: it bought nothing and said nothing."""
    with monkeypatch.context() as m:
        m.setattr(stocks, "download_bars15", market_open)
        assert live.finish(ME) == "RETRY" and live.listed() == ["AAA", "NEW", "BBB"]
        assert [live.finish(day) for day in (JANUARY, "2027-01-05")] == ["DONE", "DONE"]
    kept = {k: (live.bot.cache.daily(k), live.bot.cache.c_all(k)) for k in ("AAA", "BBB", "CCC", "DDD", "NEW")}
    assert live.finish(ME, "2027-01-05", "19:00") == "DONE"
    assert not set(live.bot.cache.missing_history("2027-01-06")) & {ME, JANUARY, "2027-01-05"}
    for k, (daily, c_all) in kept.items():
        assert daily.index[-1] == pd.Timestamp("2027-01-05" if k != "CCC" else ME)       # it left: not asked for since
        now, now_all = live.bot.cache.daily(k), live.bot.cache.c_all(k)
        assert now.index[-1] == now_all.index[-1] == pd.Timestamp("2027-01-05"), k
        pd.testing.assert_frame_equal(now.loc[daily.index], daily)
        pd.testing.assert_series_equal(now_all.loc[c_all.index], c_all)


@d09
def test_a_new_stock_without_any_price_is_named_once(live):
    """The host answers, but has nothing for it. The list is made without it, and the owner is told: that evening, not
    every evening of the month."""
    live.host.blank = "NEW"
    for day in (ME, ME, JANUARY):
        assert live.finish(day) == "DONE"
    assert live.listed() == ["AAA", "BBB", "DDD"]
    (severity, title, body), = live.bot.notifier.sent
    assert severity == "WARNING" and title.endswith(WITHOUT)
    assert body.startswith("Alpaca sent no daily price for NEW, and")


@d09
def test_a_list_without_a_new_stock_is_told_of_whatever_fails_after_it(live, monkeypatch):
    """The next try may well find the stock's prices, but the list stays as it was made."""
    live.host.blank = "NEW"
    with monkeypatch.context() as m:
        m.setattr(stocks, "download_bars15", market_open)
        assert live.finish(ME) == "RETRY"
    live.host.blank = ""
    assert live.finish(ME, hour="17:10") == "DONE" and live.listed() == ["AAA", "BBB", "DDD"]
    assert live.said() == [WITHOUT, INCOMPLETE]


@d09
def test_a_list_that_was_not_made_is_not_spoken_of(live):
    """One of December's own stocks fails: no list then, nor when the wait for the new one is over."""
    live.host.blank, live.host.down = "NEW", "AAA"
    for when, hour in ((ME, "16:45"), (JANUARY, "08:00")):
        assert live.finish(ME, when, hour) == "RETRY" and live.listed() is None and live.said() == [INCOMPLETE]


@d09
@pytest.mark.parametrize("trouble", ["down", "blank"])
def test_a_stock_that_joined_and_left_between_two_updates_is_not_waited_for(live, trouble):
    """It is a member on the evening of the new list, as all that leave are, but not of the new month."""
    members.CHANGES.write_text(members.CHANGES.read_text() + f"2026-11-02,GONE,joined,{ME}\n2026-12-01,GONE,left,{ME}\n")
    assert "GONE" in members.members_on(ME) and "GONE" not in members.members_on(JANUARY)
    setattr(live.host, trouble, "GONE")
    assert live.finish(ME) == "DONE" and live.listed() == ["AAA", "NEW", "BBB"] and live.said() == []


@d09
def test_a_good_month_end_says_nothing(live):
    assert live.finish(ME) == "DONE" and live.said() == []


def test_an_evening_before_the_change_asks_for_the_old_members_only(live):
    live.evening("2026-12-30")
    named = {s for _, p in live.host.calls for s in p["symbols"].split(",")}
    assert "NEW" not in named and set(DECEMBER) <= named and not live.top.exists()


def test_a_list_made_again_for_december_is_the_same(live, world):
    """December's list was made from the research's members. The bots must be able to make it again (a lost file)."""
    live.evening(ME)                                              # NEW has prices now, and would be second
    again = universe.rank_month("2026-12", live.bot.cache)
    assert list(again["key"]) == DECEMBER
    pd.testing.assert_frame_equal(again, universe.rank_month("2026-12", live.bot.cache, stocks.spells()))


def test_a_bad_file_stops_the_new_list_and_makes_no_old_one(live, world):
    """The bots then find no list for January and refuse, instead of ranking the members of August unnoticed."""
    members.CHANGES.write_text("date,ticker,change,used_from\n2026-10-05,EEE,left,2026-12-31\n")
    with pytest.raises(members.MembersError, match="EEE is not a running member"):
        live.bot.provider.refresh(live.bot, pd.Timestamp(ME), at(ME, "16:45"))
    assert not live.top.exists()


# =====================================================================================================================
# the next rows, from a newer copy of the source
# =====================================================================================================================
@pytest.fixture
def newer(world, tmp_path):
    """A copy of the source as it might look at the end of January."""
    path = tmp_path / "S&P 500 Historical Components.csv"

    def write(*lines):
        path.write_text("\n".join(["date,tickers", '2016-01-04,"AAA,BBB,CCC,DDD"', *lines]) + "\n")
        return str(path)
    return write


GOOD = ('2026-10-05,"AAA,BBB,DDD,NEW"', '2027-01-20,"AAA,BBB,NEW,ZZZ"')


def test_the_tool_prints_the_file_with_the_new_rows_and_writes_nothing(newer, capsys):
    before = members.CHANGES.read_text()
    assert members.main([newer(*GOOD), "--from", "2027-01-29"]) == 0
    printed = capsys.readouterr().out
    assert printed == ("date,ticker,change,used_from\n2026-10-05,CCC,left,2026-12-31\n2026-10-05,NEW,joined,2026-12-31\n"
                       "2027-01-20,DDD,left,2027-01-29\n2027-01-20,ZZZ,joined,2027-01-29\n")
    assert members.CHANGES.read_text() == before
    members.CHANGES.write_text(printed)                           # what it prints is what the bots read
    assert members.members_on("2027-01-28") == ["AAA", "BBB", "DDD", "NEW"]
    assert members.members_on("2027-02-01") == ["AAA", "BBB", "NEW", "ZZZ"]


def test_the_tool_can_start_from_a_file_without_rows(newer, capsys):
    """For rows that missed their evening: they are made again for the next one."""
    members.CHANGES.write_text("date,ticker,change,used_from\n")
    assert members.main([newer(*GOOD), "--from", "2027-01-29"]) == 0
    assert [x.split(",")[-1] for x in capsys.readouterr().out.split()[1:]] == ["2027-01-29"] * 4


@pytest.mark.parametrize("lines, used_from, why", [
    (('2026-08-18,"AAA,BBB,CCC"', *GOOD), "2027-01-29", "on 2026-08-18 it differs from the lab's list: ['DDD']"),
    (GOOD[1:], "2027-01-29", "it no longer has what the lab uses: ['CCC left 2026-10-05', 'NEW joined 2026-10-05']"),
    (GOOD, "2027-01-28", "is not the last session of a month"),
    (GOOD, "2026-12-31", "later than 2027-01-04"),
])
def test_the_tool_refuses_what_does_not_agree(newer, capsys, lines, used_from, why):
    assert members.main([newer(*lines), "--from", used_from]) == 1
    out = capsys.readouterr().out
    assert out.startswith("refused: ") and why in out and "used_from\n" not in out


def test_the_tool_refuses_a_copy_that_starts_later(newer, tmp_path, capsys):
    path = tmp_path / "short.csv"
    path.write_text('date,tickers\n2026-12-01,"AAA,BBB"\n')
    assert members.main([str(path), "--from", "2027-01-29"]) == 1
    assert "it has no row that old" in capsys.readouterr().out
