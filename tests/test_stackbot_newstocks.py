"""B053: what a stock that is new on the month's list gets from the live provider. Everything here is made up: a fake
market-data host, no stored market data, and a member list of two or three names."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from qlab import cal
from qlab.data import minute
from qlab.stackbot import data as D

from .test_stackbot_build import FakeAlpaca, _feed_bot, at, home, no_network  # noqa: F401
from .test_stackbot_gaps import _index

ME, HALF_DAY = "2026-12-31", "2026-12-24"
DECEMBER, JANUARY = ["AAPL", "MSFT"], ["AAPL", "MSFT", "KO"]          # KO is new
NY = "America/New_York"


class Host(FakeAlpaca):
    """2026-12-24 closed at 13:00 and traded 31% of a usual day, as the bot's own 200 stocks did (the median).
    `fail`: the start day of a 15-minute request for KO that gets no answer while it is set."""
    fail: str | None = None

    def __call__(self, path, params):
        alone = params.get("symbols") or path.split("/")[3]                 # the feed asks again for one name by itself
        if params["timeframe"] == "15Min" and alone == "KO" and self.fail and \
                f"{pd.Timestamp(params['start']).tz_convert(NY):%Y-%m-%d}" == self.fail:
            self.calls.append((path, dict(params)))
            raise minute.MinuteDataError("planted: no answer")
        out = super().__call__(path, params)
        for rows in out["bars"].values():
            for r in rows:
                if f"{pd.Timestamp(r['t']).tz_convert(NY):%Y-%m-%d}" == HALF_DAY:
                    r["v"] *= 0.31
        return out


@pytest.fixture
def month_end(tmp_path, monkeypatch):
    """The live path as it stands on the evening of 2026-12-31: December's two stocks stored day by day, January's list
    still to be made. Gives (bot, host)."""
    from qlab.data import stocks, store
    from qlab.stockbot import feed, universe
    from qlab.stocks import panel as panel_mod

    def rows(month, keys):
        return pd.DataFrame({"month": month, "first_session": f"{cal.sessions(month + '-01', month + '-28')[0]:%Y-%m-%d}",
                             "rank": range(1, len(keys) + 1), "key": keys, "ticker": keys, "median_dollar_volume": 1})
    monkeypatch.setattr(stocks, "DAILY_DIR", tmp_path / "no-research")
    monkeypatch.setattr(stocks, "BARS15_DIR", tmp_path / "no-research")
    monkeypatch.setattr(stocks, "_manifest", lambda: {})
    monkeypatch.setattr(stocks, "top200", lambda: rows("2026-12", DECEMBER))
    monkeypatch.setattr(stocks, "members_on", lambda day, table=None: list(JANUARY))
    monkeypatch.setattr(universe, "ensure_month", lambda month, cache, path, table=None:
                        rows(month, JANUARY).to_csv(path, index=False))
    monkeypatch.setattr(panel_mod, "_year_inputs", lambda year, m: ({"keys": [], "funds": []}, f"none-{year}-{m}"))
    fund = pd.DataFrame({"open": 100.0, "high": 101.0, "low": 99.0, "close": 100.5, "adj_close": 100.5, "volume": 1e6,
                         "dividend": 0.0, "split": 0.0}, index=cal.sessions("2026-01-02", ME))
    monkeypatch.setattr(store, "load", lambda name: fund.copy())
    b, _ = _feed_bot(tmp_path, monkeypatch, DECEMBER)
    host = Host()
    b.provider = D.AlpacaProvider(get=host)
    first, eve = pd.Timestamp(cal.next_session(feed.RESEARCH_END)), pd.Timestamp("2026-12-30")
    b.provider._store(b, eve, DECEMBER, at("2026-12-30"), bars_from=first)
    b.provider._fund_bars(b, eve, at("2026-12-30"), first)
    for s in cal.sessions(first, eve):
        b.cache.note_session(f"{s:%Y-%m-%d}", DECEMBER, list(feed.FUNDS), complete=True)
    host.calls.clear()
    yield b, host
    b.close()


def _days(b, key, year=2026):
    path = b.cache.bars_path(key, year)
    if not path.exists():
        return []
    t = pd.to_datetime(pd.read_csv(path)["t"], utc=True, format="ISO8601").dt.tz_convert(NY)
    return sorted(set(t.dt.strftime("%Y-%m-%d")))


def _asked(host, key):
    """The first day of each 15-minute request that named the stock."""
    return [f"{pd.Timestamp(p['start']).tz_convert(NY):%Y-%m-%d}" for _, p in host.calls
            if p["timeframe"] == "15Min" and key in p.get("symbols", "").split(",") and "page_token" not in p]


def test_a_stock_new_on_the_months_list_keeps_its_price_of_the_half_day(month_end):
    b, host = month_end
    assert b.provider.refresh(b, pd.Timestamp(ME), at(ME))["errors"] == []
    live = b.provider.live_data(b, pd.Timestamp(ME), pd.Timestamp("2026-12-01"))
    r, ko = _index(live, HALF_DAY), [str(k) for k in live.keys].index("KO")
    assert b.cache.daily("KO").loc[HALF_DAY]["v"] == pytest.approx(0.31e6)               # as quiet as the real one
    assert np.asarray(live.has_bar)[r].all() and np.asarray(live.has_bar)[r, ko]
    assert D.thin_days(live, live.D - 2) == {}                                           # so the month-end decides


def test_a_new_stocks_bars_start_the_day_after_the_research_files_end(month_end):
    from qlab.stockbot import feed
    b, host = month_end
    b.provider.refresh(b, pd.Timestamp(ME), at(ME))
    first = f"{cal.next_session(feed.RESEARCH_END):%Y-%m-%d}"
    assert first in _asked(host, "KO")
    assert first not in _asked(host, "AAPL") and ME in _asked(host, "AAPL")              # the others have them already
    for key in JANUARY:
        assert [d for d in _days(b, key) if d >= first] == [f"{s:%Y-%m-%d}" for s in cal.sessions(first, ME)], key


def test_a_stock_without_a_research_file_gets_the_whole_year_even_after_a_failed_try(month_end):
    """The nightly download writes the same file as the backfill. When the backfill's request failed once, the file was
    there from the download alone, and the year before it was never asked for again."""
    b, host = month_end
    host.fail = "2026-01-02"
    errors = b.provider.refresh(b, pd.Timestamp(ME), at(ME))["errors"]
    assert len(errors) == 1 and "history backfill KO 2026" in errors[0]
    assert _days(b, "KO")[0] == "2026-11-30"
    host.fail = None
    assert b.provider.refresh(b, pd.Timestamp(ME), at(ME, "18:30"))["errors"] == []
    assert _days(b, "KO") == [f"{s:%Y-%m-%d}" for s in cal.sessions("2026-01-02", ME)]


def _all_sessions(b, key, last=ME):
    """Whether the stock holds every session after the research files."""
    return [d for d in _days(b, key) if d >= "2026-11-30"] == [f"{s:%Y-%m-%d}" for s in cal.sessions("2026-11-30", last)]


def test_a_new_stock_without_an_answer_keeps_the_month_end_open(month_end):
    """Its error counts like any listed stock's: the session is not complete, so nothing is decided on it, and the next
    run asks for all of its sessions again."""
    b, host = month_end
    host.fail = "2026-11-30"
    errors = b.provider.refresh(b, pd.Timestamp(ME), at(ME))["errors"]
    assert "KO: a multi-symbol request failed after retries" in errors and not b.provider.complete(b, ME)[0]
    b.wanted_keys = type(b).wanted_keys.__get__(b)                          # KO is on the bot's own list by now
    b.reset_top()
    host.fail = None
    assert b.provider.refresh(b, pd.Timestamp(ME), at(ME, "18:30"))["errors"] == []
    assert _all_sessions(b, "KO") and b.provider.complete(b, ME)[0]


def test_a_month_end_that_runs_late_leaves_no_stock_without_a_session(month_end):
    """The Mac slept from 2026-12-28 on and wakes on Saturday 2027-01-02: that run still does 2026-12-31, and the evenings
    it slept through belong to the stocks that were listed already as much as to the new one."""
    import json
    from qlab.stockbot import feed
    b, _ = month_end
    slept, m = ("2026-12-29", "2026-12-30"), b.cache.manifest()
    for d in slept:
        m["sessions"].pop(d)
        for key in [*DECEMBER, *feed.FUNDS]:
            p = b.cache.bars_path(key, 2026)
            t = pd.read_csv(p)
            t[t["t"].str[:10] != d].to_csv(p, index=False)
    b.cache.manifest_path.write_text(json.dumps(m))
    assert not _all_sessions(b, "AAPL")
    assert b.provider.refresh(b, pd.Timestamp(ME), pd.Timestamp("2027-01-02 12:00", tz=NY))["errors"] == []
    for key in [*JANUARY, "SPY"]:
        assert _all_sessions(b, key), key
    assert all(b.provider.complete(b, d)[0] for d in (*slept, ME))


def test_a_year_that_is_there_is_not_asked_for_again(month_end):
    b, host = month_end
    b.provider.refresh(b, pd.Timestamp(ME), at(ME))
    assert "2026-01-02" in _asked(host, "KO")
    host.calls.clear()
    b.provider.refresh(b, pd.Timestamp(ME), at(ME, "18:30"))
    assert "2026-01-02" not in _asked(host, "KO")


def _joined_the_old_way(b, research_file: bool, tmp_path):
    """2026-12-31 as it ran before the repair: January's list is made, and the new stock has its bars of that day only."""
    from qlab.stockbot import feed, universe
    if research_file:                                                       # as all seven of January's new stocks have
        (tmp_path / "no-research" / "KO").mkdir(parents=True)
        pd.DataFrame({"t": ["2026-11-27T14:30:00Z"], "o": [1.0]}).to_csv(tmp_path / "no-research/KO/2026.csv.gz", index=False)
    T = pd.Timestamp(ME)
    b.wanted_keys = type(b).wanted_keys.__get__(b)                          # from here on the bot reads its own lists
    universe.ensure_month("2027-01", b.cache, b.top200_live)
    b.reset_top()
    assert b.provider._store(b, T, set(JANUARY), at(ME), bars_from=T) == b.provider._fund_bars(b, T, at(ME), T) == []
    b.cache.note_session(ME, JANUARY, list(feed.FUNDS), complete=True)


@pytest.mark.parametrize("research_file", [True, False])
def test_a_stock_that_joined_before_the_repair_is_caught_up_on_the_next_evening(month_end, tmp_path, research_file):
    """It is new no more, so the month-end's own way would never ask for its earlier sessions."""
    b, host = month_end
    _joined_the_old_way(b, research_file, tmp_path)
    assert [d for d in _days(b, "KO") if d > "2026-11-27"] == [ME]
    host.calls.clear()
    assert b.provider.refresh(b, pd.Timestamp("2027-01-04"), at("2027-01-04"))["errors"] == []
    assert [d for d in _days(b, "KO") if d > "2026-11-27"] == [f"{s:%Y-%m-%d}" for s in cal.sessions("2026-11-30", ME)]
    assert _days(b, "KO", 2027) == _days(b, "AAPL", 2027) == ["2027-01-04"]
    assert _asked(host, "KO") == ["2026-11-30"] and _asked(host, "AAPL") == ["2027-01-04"]
    host.calls.clear()
    b.provider.refresh(b, pd.Timestamp("2027-01-05"), at("2027-01-05"))
    assert _asked(host, "KO") == ["2027-01-05"]                                              # once


def test_a_failed_catch_up_is_tried_again(month_end, tmp_path):
    b, host = month_end
    _joined_the_old_way(b, True, tmp_path)
    host.fail = "2026-11-30"
    assert b.provider.refresh(b, pd.Timestamp("2027-01-04"), at("2027-01-04"))["errors"] == [
        "KO: a multi-symbol request failed after retries"]
    assert b.provider.complete(b, "2027-01-04")[0] is False                                  # nothing is decided on it
    host.fail = None
    assert b.provider.refresh(b, pd.Timestamp("2027-01-04"), at("2027-01-04", "18:30"))["errors"] == []
    assert HALF_DAY in _days(b, "KO") and b.provider.complete(b, "2027-01-04")[0]


def test_when_a_file_holds_a_year(tmp_path):
    path = tmp_path / "2026.csv.gz"
    assert D._has_year(path, 2026) is False
    for stamps, want in ((["2026-11-30T14:30:00Z", "2026-12-24T14:30:00Z"], False), ([], False),
                         (["2026-11-27T14:30:00Z"], True), (["2026-01-02T14:30:00Z", "2026-12-24T14:30:00Z"], True)):
        pd.DataFrame({"t": stamps, "o": 1.0}).to_csv(path, index=False)
        assert D._has_year(path, 2026) is want, stamps
    assert D._has_year(path, 2024) is True                        # an earlier year is written by the backfill alone
