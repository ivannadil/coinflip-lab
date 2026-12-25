"""The faults the full review of 2026-12-24 found in the live side, each replayed on made-up data.

A price download that lost a day (12-23), a hole inside the month, a message Discord never took (12-17), a dividend the
price file showed a day late (12-18) or paid to a bot that had already sold, a day with the Mac off, a download cut off
half way, raw closes written over adjusted ones, a program file that does not load, and texts that left something out.

No network and no real price anywhere. Made-up prices are for testing the software. They are not market evidence.
"""
import hashlib
import json
import math
import sys
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from qlab import cal
from qlab.data import sources, stocks, store
from qlab.live import quotes as qmod
from qlab.live import tick as tick_mod
from qlab.notify import discord
from qlab.notify.discord import Notifier
from qlab.reports import daily as daily_report
from qlab.stockbot import bot as sb            # imported here, not inside a test: its paths are fixed at import
from qlab.stockbot.feed import BotCache
from qlab.stocks import panel as panel_mod

from .live_fixtures import bot, lab, make_settings, ny, write_cache  # noqa: F401

T, T2 = "2026-11-23", "2026-11-24"          # a Monday and Tuesday; the 26th is Thanksgiving
URL = "https://discord.com/api/webhooks/123456/SECRET-TOKEN-VALUE"


def month_end(bot_id="mew", sym="SPY", **kw):
    return bot(bot_id, "month_end_window", params={"symbol": sym, "window": 8}, **kw)       # 18 to 30 November 2026


def spy_file() -> pd.DataFrame:
    return store.load("SPY")


def drop_days(symbol: str, *days: str) -> None:
    """Take whole sessions out of a stored file, as the download of 2026-12-23 did."""
    path = store._path(symbol)
    df = pd.read_csv(path, index_col=0, parse_dates=True)
    df.drop(pd.DatetimeIndex(days)).to_csv(path, compression="gzip", float_format="%.8f")


def set_dividend(symbol: str, day: str, amount: float) -> None:
    path = store._path(symbol)
    df = pd.read_csv(path, index_col=0, parse_dates=True)
    df.loc[pd.Timestamp(day), "dividend"] = amount
    df.to_csv(path, compression="gzip", float_format="%.8f")


@pytest.fixture(autouse=True)
def download_clock(monkeypatch):
    """Downloads happen on a Sunday after every made-up day, whatever the real date is; a test can set the time."""
    clock = SimpleNamespace(now=ny("2027-01-31 12:00"))
    monkeypatch.setattr(store, "_now", lambda: clock.now)
    return clock


# ===================================================================== a worse download never replaces a good file
def same(a: pd.DataFrame, b: pd.DataFrame) -> bool:
    return a.index.equals(b.index) and np.allclose(a.to_numpy(float), b[a.columns].to_numpy(float), rtol=2e-6, atol=2e-6)


@pytest.mark.parametrize("lost", [["2026-12-22"], ["2026-12-30", "2026-12-31"], ["2026-12-15", "2026-12-22"]])
def test_sessions_a_download_lost_are_put_back_and_named(lab, lost):  # noqa: F811
    write_cache()
    full = spy_file()
    entry = store._store("SPY", full.drop(pd.DatetimeIndex(lost)), "test")
    assert entry["kept_sessions"] == lost and same(full, spy_file())
    assert store._store("SPY", full, "test").get("kept_sessions") is None             # a whole download: nothing to say


def test_a_blank_row_counts_as_lost_and_a_newer_dividend_rescales_the_kept_one(lab):  # noqa: F811
    write_cache(dividends={("SPY", "2026-12-23"): 2.0})
    full, day = spy_file(), pd.Timestamp("2026-12-22")
    blank = full.copy()
    blank.loc[day, ["open", "close"]] = np.nan
    assert store._store("SPY", blank, "test")["kept_sessions"] == ["2026-12-22"] and same(full, spy_file())
    # the stored file is from before the dividend: its adjusted closes are on the older scale
    old = full[full.index <= day].copy()
    old["adj_close"] *= old["close"].iloc[-1] / old["adj_close"].iloc[-1]
    store._write("SPY", old, "test")
    assert store._store("SPY", full.drop(day), "test")["kept_sessions"] == ["2026-12-22"] and same(full, spy_file())


def lost_by_the_library(df: pd.DataFrame, day: str) -> pd.DataFrame:
    """An answer without `day`, as the library hands it over: that day's dividend and split sit on the row before."""
    i = df.index.get_loc(pd.Timestamp(day))
    out = df.drop(df.index[i])
    for c in ("dividend", "split"):
        out.loc[df.index[i - 1], c] += df[c].iloc[i]
    return out


def test_a_lost_ex_date_gets_its_dividend_back_and_the_day_before_does_not_keep_it_too(lab):  # noqa: F811
    write_cache(dividends={("SPY", T2): 1.25})
    full = spy_file()
    lost = lost_by_the_library(full, T2)
    assert lost.at[pd.Timestamp(T), "dividend"] == 1.25                                # the trap: the wrong day has it
    assert store._store("SPY", lost, "test")["kept_sessions"] == [T2] and same(full, spy_file())
    # a session the stored file never had cannot be put back, but its dividend is not given to the day before either
    store._write("SPY", full[full.index <= T], "test")
    assert store._store("SPY", lost, "test").get("kept_sessions") is None
    assert spy_file().loc[T:"2026-11-27", "dividend"].sum() == 0 and pd.Timestamp(T2) not in spy_file().index
    store._store("SPY", full, "test")
    assert same(full, spy_file())                                                      # the source has healed
    # on another scale (a split in between) the stored amounts are not the download's: then the download's stand
    store._write("SPY", full[full.index <= T] * [0.5, 0.5, 0.5, 0.5, 0.5, 1, 1, 1], "test")
    store._store("SPY", lost, "test")
    assert spy_file().at[pd.Timestamp(T), "dividend"] == 1.25


def test_a_lost_ex_date_pays_a_bot_once_and_never_one_that_had_sold(lab, monkeypatch):  # noqa: F811
    write_cache(dividends={("SPY", T2): 1.25})
    s, full = make_settings([month_end()]), {x: store.load(x) for x in ("SPY", "TLT", "IEF")}
    lab.day(T, s)
    lab.day(T2, s)
    b = lab.broker()
    held = b.positions("mew")["SPY"].qty
    b.close()
    assert paid(lab) == [(T2, "mew", "SPY", round(held * 1.25, 6))]
    monkeypatch.setattr(sources, "yahoo_daily", lambda x: lost_by_the_library(full["SPY"], T2) if x == "SPY" else full[x])
    for when in ("08:45", "09:36", "15:30", "16:11"):
        tick_mod.tick(ny(f"2026-11-25 {when}"), paths=lab.paths, settings=s, notifier=Notifier(lab.paths, env={}),
                      quotes=qmod.ReplayQuotes(pd.Timestamp("2026-11-25")),
                      refresh=lambda: store.refresh(["SPY", "TLT", "IEF"], verbose=False))
    assert len(paid(lab)) == 1 and not [x for x in lab.notifications() if "booked late" in x["title"]]


def test_a_price_of_the_middle_of_a_day_is_never_stored_as_its_close(lab, monkeypatch, download_clock):  # noqa: F811
    write_cache()
    full = spy_file()
    midday = full[full.index <= T2].copy()
    midday.loc[pd.Timestamp(T2), ["low", "close", "adj_close"]] *= 0.985               # down at eleven, back by the close
    monkeypatch.setattr(store, "UNIVERSE", ["SPY"])
    store._write("SPY", full[full.index < T], "test")
    download_clock.now = ny(f"{T2} 11:00")
    store._store("SPY", midday, "test")
    assert same(full[full.index <= T], spy_file()) and store.behind(T2) == ["SPY"]
    # the evening's answer does not have the day yet: it is waited for
    download_clock.now = ny(f"{T2} 16:12")
    assert store._store("SPY", full[full.index < T2], "test").get("kept_sessions") is None and store.behind(T2) == ["SPY"]
    # then it has the day and lacks the one before: that one is put back
    assert store._store("SPY", full[full.index <= T2].drop(pd.Timestamp(T)), "test")["kept_sessions"] == [T]
    assert same(full[full.index <= T2], spy_file()) and store.behind(T2) == []
    # an early close, minute by minute, and a day without a session
    early = full[full.index <= "2026-11-27"]
    for when, last in (("2026-11-27 12:59", "2026-11-25"), ("2026-11-27 13:09", "2026-11-25"), ("2026-11-27 13:10", "2026-11-27"),
                       ("2026-11-28 11:00", "2026-11-27")):
        store._write("SPY", full[full.index < T], "test")
        download_clock.now = ny(when)
        store._store("SPY", early, "test")
        assert spy_file().index[-1] == pd.Timestamp(last), when


@pytest.mark.parametrize("evening", ["refused", "late", "whole"])
def test_a_close_is_never_booked_at_a_price_of_the_middle_of_the_day(lab, monkeypatch, download_clock, evening):  # noqa: F811
    """The lid closes before T's close. On T2 the Mac wakes at eleven and books T: that download shows T2 at eleven's price."""
    write_cache()
    full, s = {x: store.load(x) for x in ("SPY", "TLT", "IEF")}, make_settings([month_end()])
    lab.day(T, s, times=("08:45", "09:36", "15:30"))
    for x in full:
        store._write(x, full[x][full[x].index < T], "test")                            # what was stored that far

    def answer(sym):
        df, now = full[sym][full[sym].index <= T2].copy(), download_clock.now
        if now < ny(f"{T2} 16:00"):
            df.loc[pd.Timestamp(T2), ["low", "close", "adj_close"]] *= 0.985
        elif now < ny(f"{T2} 16:40") and evening == "late":
            df = df[df.index < T2]
        elif now < ny(f"{T2} 16:40") and evening == "refused":
            df = df.drop(df.index[-30:-20])
        return df
    monkeypatch.setattr(sources, "yahoo_daily", answer)
    for when in ("11:00", "15:30", "16:11", "16:13", "16:41"):
        download_clock.now = ny(f"{T2} {when}")
        tick_mod.tick(download_clock.now, paths=lab.paths, settings=s, notifier=Notifier(lab.paths, env={}),
                      quotes=qmod.ReplayQuotes(pd.Timestamp(T2)),
                      refresh=lambda: store.refresh(["SPY", "TLT", "IEF"], verbose=False))
        st = lab.state()
        booked = st.phase_status(T2, "POST_CLOSE") == "DONE"
        st.close()
        assert booked == (when == "16:41" or (when in ("16:11", "16:13") and evening == "whole")), when
    b = lab.broker()
    price = b.conn.execute("SELECT price FROM positions_eod WHERE session=? AND symbol='SPY'", (T2,)).fetchone()[0]
    b.close()
    assert math.isclose(price, full["SPY"].at[pd.Timestamp(T2), "close"], rel_tol=1e-6)


def test_a_clearly_worse_download_is_refused_and_the_stored_file_stays(lab):  # noqa: F811
    write_cache()
    full = spy_file()
    before = store._path("SPY").read_bytes()
    with pytest.raises(store.Refused, match="lacks 9 sessions.*the stored file was kept"):
        store._store("SPY", full.iloc[:-9], "test")
    halved = full.drop(pd.Timestamp("2026-12-22")) * [0.5, 0.5, 0.5, 0.5, 0.5, 1, 1, 1]
    with pytest.raises(store.Refused, match="another scale; the stored file was kept"):
        store._store("SPY", halved, "test")
    with pytest.raises(store.Refused, match="no rows"):
        store._store("SPY", full.iloc[:0], "test")
    assert store._path("SPY").read_bytes() == before


BROKEN = {"empty": lambda p: p.write_bytes(b""),
          "cut off": lambda p: p.write_bytes(p.read_bytes()[: len(p.read_bytes()) // 2]),
          "not a gzip file": lambda p: p.write_bytes(b"something else"),
          "a column is gone": lambda p: pd.read_csv(p, index_col=0).drop(columns="adj_close").to_csv(p, compression="gzip")}


@pytest.mark.parametrize("how", list(BROKEN))
def test_a_stored_file_nobody_can_read_is_replaced_by_the_next_download_and_said_once(lab, monkeypatch, how):  # noqa: F811
    write_cache()
    full = {s: store.load(s) for s in ("SPY", "TLT", "IEF")}
    BROKEN[how](store._path("SPY"))
    monkeypatch.setattr(store, "UNIVERSE", ["SPY", "TLT"])
    assert how == "a column is gone" or store.behind(T) == ["SPY"]                      # asked for again, never an error
    monkeypatch.setattr(sources, "yahoo_daily", lambda s: full[s])
    for when in ("08:45", "09:36"):
        out = tick_mod.tick(ny(f"{T} {when}"), paths=lab.paths, notifier=Notifier(lab.paths, env={}),
                            quotes=qmod.ReplayQuotes(pd.Timestamp(T)), settings=make_settings([month_end()]),
                            refresh=lambda: store.refresh(["SPY", "TLT", "IEF"], verbose=False))
        assert out["failed"] == []
    assert set(held(lab, T)) == {"mew"} and same(full["SPY"], spy_file())
    (said,) = [x for x in lab.notifications() if "could not be read" in x["title"]]
    assert said["severity"] == "WARNING" and said["title"].endswith("could not be read: SPY")


@pytest.mark.parametrize("stored_is_whole", [True, False])
def test_a_refused_download_stops_only_a_bot_that_needs_the_day_its_file_lacks(lab, monkeypatch, stored_is_whole):  # noqa: F811
    write_cache()
    full = {s: store.load(s) for s in ("SPY", "TLT", "IEF")}
    monkeypatch.setattr(sources, "yahoo_daily", lambda s: full[s].iloc[:-60] if s == "TLT" else full[s])
    if not stored_is_whole:
        drop_days("TLT", "2026-11-20")                   # the day before T: this bot must not trade without it
    before, n = store._path("TLT").read_bytes(), Notifier(lab.paths, env={})
    out = tick_mod.tick(ny(f"{T} 08:45"), paths=lab.paths, notifier=n, quotes=qmod.ReplayQuotes(pd.Timestamp(T)),
                        settings=make_settings([month_end(), month_end("tlt", "TLT")]),
                        refresh=lambda: store.refresh(["TLT", "SPY", "IEF"], verbose=False))
    assert out["ran"] == [f"{T}:PRE_OPEN"] and store._path("TLT").read_bytes() == before
    assert set(held(lab, T)) == ({"mew", "tlt"} if stored_is_whole else {"mew"})
    said = [x for x in lab.notifications() if "refused" in x["title"]]
    assert [x["title"] for x in said] == ["The price download was refused for TLT"]
    assert "the stored file was kept" in said[0]["payload"]["embeds"][0]["description"]


def test_a_write_that_dies_leaves_the_old_file_and_an_unreadable_record_never_blocks_a_refresh(lab, monkeypatch):  # noqa: F811
    write_cache()
    before = store._path("SPY").read_bytes()

    def dies(self, path, **kw):
        path.write_bytes(b"half a file")
        raise OSError("disk full")
    with monkeypatch.context() as m:
        m.setattr(pd.DataFrame, "to_csv", dies)
        with pytest.raises(OSError):
            store._write("SPY", spy_file(), "test")
    assert store._path("SPY").read_bytes() == before
    assert not [p for p in store._path("SPY").parent.iterdir() if p.name.endswith(".tmp")]
    store.MANIFEST.write_text('{"SPY": {"rows": 1')                                    # cut off half way
    store._write("SPY", spy_file(), "test")
    assert set(json.loads(store.MANIFEST.read_text())) == {"SPY"}


def test_refresh_reports_what_it_kept_and_the_tick_says_so_once(lab, monkeypatch):  # noqa: F811
    write_cache()
    full = {s: store.load(s) for s in ("SPY", "TLT", "IEF")}
    monkeypatch.setattr(sources, "yahoo_daily", lambda s: full[s].drop(pd.Timestamp("2026-11-19")))
    n = Notifier(lab.paths, env={})
    for when in ("08:45", "09:36", "15:30", "16:11"):
        tick_mod.tick(ny(f"{T} {when}"), paths=lab.paths, settings=make_settings([month_end()]), notifier=n,
                      quotes=qmod.ReplayQuotes(pd.Timestamp(T)),
                      refresh=lambda: store.refresh(["SPY", "TLT", "IEF"], verbose=False))
    said = [x for x in lab.notifications() if "price download is missing" in x["title"]]
    assert len(said) == 1 and said[0]["severity"] == "WARNING" and "2026-11-19" in said[0]["title"]
    assert "2026-11-19: IEF, SPY, TLT" in said[0]["payload"]["embeds"][0]["description"]
    assert same(full["SPY"], spy_file())


def test_a_fund_that_joins_later_the_same_day_is_named_too_and_a_shorter_list_is_no_news(lab):  # noqa: F811
    n = Notifier(lab.paths, env={})
    rt = tick_mod.build_runtime(lab.paths, make_settings([month_end()]), refresh=None, notifier=n)
    why, kept = {"refused": "too many days lost"}, {"kept_sessions": ["2026-11-19"]}
    cut = {"unreadable": "EOFError: cut off"}
    for now_ in ({"TLT": why}, {"TLT": why}, {"TLT": why, "IEF": why}, {"IEF": why}, {"SPY": kept}, {"SPY": kept, "IEF": kept},
                 {"IEF": kept}, {"SPY": cut}, {"TLT": cut}, {"SPY": {}}):
        tick_mod._say_kept(rt, T, now_)
    rt.close()
    said = [(x["title"], x["payload"]["embeds"][0]["description"].split(". ")[0]) for x in lab.notifications()]
    assert [t for t, _ in said] == ["The price download was refused for TLT", "The price download was refused for IEF, TLT",
                                    "The price download is missing 2026-11-19", "The price download is missing 2026-11-19",
                                    "A stored price file could not be read: SPY", "A stored price file could not be read: TLT"]
    assert [d for _, d in said][2:4] == ["2026-11-19: SPY", "2026-11-19: IEF, SPY"]


# ================================================================ a hole inside the month, and the true reason for it
def drift(bot_id="h4", **kw):
    """H004's rule: hold SPY or IEF over a month's last five sessions, by which of them has fallen behind this month."""
    return bot(bot_id, "rebalance_flow", **kw)                                          # the window opens on 11-23


def held(lab_, session) -> dict:
    """What each bot decided that session, by segment and fund (nothing decided: the bot is not in it)."""
    st, out = lab_.state(), {}
    for d in st.decisions(session):
        out.setdefault(d["bot_id"], {})[(d["segment"], d["symbol"])] = d["strategy_weight"]
    st.close()
    return out


HOLE = "2026-11-17"
FELL_THEN_ROSE = {("SPY", "2026-11-05"): -0.08, ("SPY", "2026-11-19"): 0.04}            # behind for the month, ahead since the hole
ONLY_ROSE = {("SPY", "2026-11-05"): 0.05, ("SPY", "2026-11-19"): 0.04}                  # ahead whichever way it is counted


def test_a_missing_day_that_changes_the_choice_stands_the_bot_aside_and_says_which(lab):  # noqa: F811
    write_cache(shocks=FELL_THEN_ROSE)
    drop_days("SPY", HOLE)                               # the last row is there: only an earlier one is missing
    s = make_settings([drift(), month_end("tlt", "TLT")])
    for when in ("08:45", "09:36", "15:30"):
        lab.tick(f"{T} {when}", s)
    assert set(held(lab, T)) == {"tlt"}                                                # the other bot's fund is whole
    aside = [x["payload"]["embeds"][0]["description"] for x in lab.notifications() if "stood aside" in x["title"]]
    assert aside == [f"h4: the stored prices lack {HOLE}, and that can change what it would hold"] * 2   # open and close
    checked, = [x["payload"]["embeds"][0]["description"] for x in lab.notifications() if "Pre-open check" in x["title"]]
    assert checked.startswith("Data is current through 2026-11-20, except for h4, which stood aside. Bots: ")


def test_a_missing_month_end_is_no_starting_point_to_guess_from(lab):  # noqa: F811
    """The month is counted from the price nobody has. Left out or carried over from the day before, that day gives the
    same choice here, and it is the wrong one: only a price a few per cent higher shows it."""
    from qlab.strategies import incubator

    ends = "2026-10-30"
    write_cache(shocks={("SPY", ends): 0.045, ("SPY", "2026-11-02"): -0.045, ("SPY", "2026-11-19"): 0.04})
    strat, prev = incubator.make("rebalance_flow", {}), pd.Timestamp("2026-11-20")
    ahead = lambda panel: float(strat.drift_signal(panel).iloc[-1]) > 0  # noqa: E731
    whole, _ = tick_mod._base_panel(strat, prev)
    drop_days("SPY", ends)
    holed, _ = tick_mod._base_panel(strat, prev)
    assert ahead(holed) and ahead(tick_mod._carried(holed)) and not ahead(whole)
    lab.tick(f"{T} 08:45", make_settings([drift(), month_end("tlt", "TLT")]))
    assert set(held(lab, T)) == {"tlt"}
    aside, = [x["payload"]["embeds"][0]["description"] for x in lab.notifications() if "stood aside" in x["title"]]
    assert aside == f"h4: the stored prices lack {ends}, and that can change what it would hold"


@pytest.mark.parametrize("day,why", [
    (HOLE, f"h4: the stored prices lack {HOLE}, and that can change what it would hold"),
    ("2026-11-20", "h4: last bar is not 2026-11-20 (data is stale)")])
def test_a_day_with_a_close_but_no_adjusted_close_is_a_missing_day(lab, day, why):  # noqa: F811
    write_cache(shocks=FELL_THEN_ROSE)
    df = spy_file()
    df.loc[pd.Timestamp(day), "adj_close"] = np.nan                                    # the column the rules read
    store._write("SPY", df, "test")
    lab.tick(f"{T} 08:45", make_settings([drift(), month_end("tlt", "TLT")]))
    assert set(held(lab, T)) == {"tlt"}
    aside, = [x["payload"]["embeds"][0]["description"] for x in lab.notifications() if "stood aside" in x["title"]]
    assert aside == why


@pytest.mark.parametrize("how", ["the kill switch", "its own suspension"])
def test_a_bot_that_may_only_sell_sells_at_the_open_whatever_day_is_missing(lab, how):  # noqa: F811
    write_cache(shocks=FELL_THEN_ROSE)
    s, watched = make_settings([drift(), drift("h4shadow", stage="shadow")]), "2026-11-24"
    lab.day(T, s)                                                                      # it buys SPY at the open
    b = lab.broker()
    assert {x for x, _ in b.positions()} == {"h4"}
    b.close()
    drop_days("SPY", HOLE)
    if how == "the kill switch":
        lab.paths.kill_file.write_text("stop")
    else:
        st = lab.state()
        st.set_bot_risk("h4", "suspended", 0.0, True, -0.2, "test")
        st.close()
    for when in ("08:45", "09:36"):
        lab.tick(f"{watched} {when}", s)
    b = lab.broker()
    assert not b.positions()                                                           # sold at the next auction
    b.close()
    assert "h4shadow" not in held(lab, watched)                                        # it sells nothing: it still stands aside


def test_a_missing_day_that_changes_nothing_stops_nobody(lab):  # noqa: F811
    write_cache(shocks=ONLY_ROSE)
    drop_days("SPY", HOLE)
    s = make_settings([drift(), month_end()])            # month_end reads the calendar and never the prices
    lab.day(T, s)
    got = held(lab, T)
    assert got["h4"] == {("day", "IEF"): 1.0, ("day", "SPY"): 0.0, ("night", "IEF"): 1.0, ("night", "SPY"): 0.0}
    assert got["mew"] == {("day", "SPY"): 1.0, ("night", "SPY"): 1.0}
    assert not [x for x in lab.notifications() if "stood aside" in x["title"] or "differ" in x["title"]]
    assert "Data is current through 2026-11-20. Bots: " in str(lab.notifications())


@pytest.mark.parametrize("blank", [False, True])
def test_the_choice_with_the_missing_day_filled_is_the_whole_files_own(lab, blank):  # noqa: F811
    """Inside a month the filled version gives exactly the month's return, whatever the missing day did."""
    from qlab.strategies import incubator

    write_cache(shocks={**FELL_THEN_ROSE, ("SPY", HOLE): -0.03})
    strat, prev = incubator.make("rebalance_flow", {}), pd.Timestamp("2026-11-20")
    whole, _ = tick_mod._base_panel(strat, prev)
    if blank:                                            # the row is there without its prices, as on the morning of 12-23
        path = store._path("SPY")
        df = pd.read_csv(path, index_col=0, parse_dates=True)
        df.loc[pd.Timestamp(HOLE)] = np.nan
        df.to_csv(path, compression="gzip", float_format="%.8f")
    else:
        drop_days("SPY", HOLE)
    holed, _ = tick_mod._base_panel(strat, prev)
    last = lambda panel: float(strat.drift_signal(panel).iloc[-1])  # noqa: E731
    assert last(tick_mod._carried(holed)) == pytest.approx(last(whole), abs=1e-9) and last(whole) < 0 < last(holed)
    assert np.isnan(holed.fields["c"].loc[HOLE, "SPY"])                                # the hole itself is left as it is


def test_a_sale_the_calendar_asks_for_goes_through_a_missing_day(lab):  # noqa: F811
    write_cache(shocks=FELL_THEN_ROSE)
    s = make_settings([drift(), month_end()])
    for day in cal.sessions("2026-11-23", "2026-11-27"):
        lab.day(f"{day:%Y-%m-%d}", s, times=("08:45", "09:36", "12:30", "13:11") if day.day == 27 else
                ("08:45", "09:36", "15:30", "16:11"))
    b = lab.broker()
    assert {x for x, _ in b.positions()} == {"h4", "mew"}
    b.close()
    drop_days("SPY", "2026-11-24")
    lab.day("2026-11-30", s)                             # the month's last close: both rules go to cash
    b = lab.broker()
    assert not b.positions()
    b.close()


@pytest.mark.parametrize("blank", [[], ["open", "high", "low", "close", "adj_close"], ["adj_close"]])
def test_the_status_line_reads_prices_and_not_only_dates(lab, blank):  # noqa: F811
    from qlab.live import cli_live

    write_cache(end="2026-12-22")
    s, day = make_settings([month_end()]), pd.Timestamp("2026-12-22")
    assert cli_live._data_line(s, day).endswith("2026-12-22 for SPY (current)")
    path = store._path("SPY")
    df = pd.read_csv(path, index_col=0, parse_dates=True)
    if blank:                                            # the morning of 12-23: a row for the 22nd with no price in it
        df.loc[day, blank] = np.nan                      # (or without the one the rules read)
    else:
        df = df.drop(day)
    df.to_csv(path, compression="gzip", float_format="%.8f")
    assert "2026-12-21 for SPY (BEHIND: the last completed session is 2026-12-22)" in cli_live._data_line(s, day)
    df.loc[day] = df.loc[pd.Timestamp("2026-12-21")]     # that evening: the 23rd is there and the 22nd is not
    df.loc[pd.Timestamp("2026-12-23")] = df.loc[day]
    df.drop(day).sort_index().to_csv(path, compression="gzip", float_format="%.8f")
    line = cli_live._data_line(s, pd.Timestamp("2026-12-23"))
    assert "2026-12-23 for SPY (NOT WHOLE; no price for 2026-12-22)" in line and "current" not in line


def test_the_close_names_a_stale_file_and_not_the_quotes(lab):  # noqa: F811
    write_cache()
    drop_days("SPY", "2026-11-20")                       # yesterday's row, as on 2026-12-23
    lab.tick(f"{T} 15:30", make_settings([month_end()]))
    (said,) = [x for x in lab.notifications() if "PRE_CLOSE waiting" in x["title"]]
    assert "last bar is not 2026-11-20 (data is stale)" in said["title"] and "quotes" not in said["title"]


def test_a_failed_download_is_named_with_its_error(lab):  # noqa: F811
    def broken():
        raise sources.DataError("yahoo returned no rows for XLF")
    write_cache()
    s = make_settings([month_end()])
    for when in ("08:45", "16:11"):
        tick_mod.tick(ny(f"{T} {when}"), paths=lab.paths, settings=s, quotes=qmod.ReplayQuotes(pd.Timestamp(T)),
                      refresh=broken, notifier=Notifier(lab.paths, env={}))
    opening, closing = [x["payload"]["embeds"][0] for x in lab.notifications() if "waiting" in x["title"]]
    for e in (opening, closing):
        assert "data refresh failed (DataError): yahoo returned no rows for XLF" in e["title"]
    assert opening["description"] == "No orders are sent until this clears."
    assert "books are not closed" in closing["description"]                            # the close sends no order


# ============================================================================== a message Discord did not take
class Answer:
    def __init__(self, status):
        self.status_code, self.headers = status, {}

    def json(self):
        return {}


class Line:
    """A Discord that answers in turn: a number is a status, an exception is raised."""

    def __init__(self, *answers):
        self.answers, self.sent = list(answers), []

    def __call__(self, url, json=None, params=None, timeout=None):
        a = self.answers.pop(0) if self.answers else 204
        if isinstance(a, BaseException):
            raise a
        if a < 300:
            self.sent.append(json["content"])
        return Answer(a)


def waiting(lab_) -> list[dict]:
    path = lab_.paths.logs / "unsent.jsonl"
    return [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []


def test_a_message_that_failed_is_kept_and_sent_on_a_later_run_marked_late(lab):  # noqa: F811
    line = Line(ConnectionError("no route"), 503, ConnectionError("no route"))
    n = Notifier(lab.paths, env={discord.ENV_NAME: URL}, post=line, sleep=lambda s: None)
    assert not n.send("WARNING", "first")["delivered"] and not n.send("ERROR", "second")["delivered"]
    assert [x["title"] for x in waiting(lab)] == ["first", "second"] and line.sent == []
    assert n.resend() == {"sent": 0, "left": 2, "given_up": 0}                         # still down: it stops at once
    assert n.resend() == {"sent": 2, "left": 0, "given_up": 0} and waiting(lab) == []
    assert line.sent[0].startswith("[PAPER] WARNING: first (sent late: first tried 20") and "second" in line.sent[1]
    assert "New York time)" in line.sent[0] and n.resend() == {"sent": 0, "left": 0, "given_up": 0}
    log = lab.paths.notifications.read_text()
    assert [json.loads(x)["delivered"] for x in log.splitlines()] == [False, False, True, True]
    assert "SECRET-TOKEN-VALUE" not in log and "SECRET" not in json.dumps(waiting(lab))


def test_what_can_never_be_delivered_is_not_kept(lab):  # noqa: F811
    n = Notifier(lab.paths, env={discord.ENV_NAME: URL}, post=Line(404, ConnectionError()), sleep=lambda s: None)
    n.send("ERROR", "the webhook is gone")
    assert waiting(lab) == []
    Notifier(lab.paths, env={}).send("ERROR", "no webhook is set")
    assert waiting(lab) == []
    n.send("WARNING", "old news")
    late = datetime.now(timezone.utc) + timedelta(hours=discord.UNSENT_HOURS + 1)
    assert n.resend(now=late) == {"sent": 0, "left": 0, "given_up": 1} and waiting(lab) == []


def test_a_half_written_line_never_holds_up_the_messages_after_it(lab):  # noqa: F811
    line = Line(ConnectionError("no route"))
    n = Notifier(lab.paths, env={discord.ENV_NAME: URL}, post=line, sleep=lambda s: None)
    n.send("WARNING", "whole")
    path = lab.paths.logs / "unsent.jsonl"
    path.write_text('{"first_tried": "2026-12-\n{"title": "no date", "payload": {}}\n[]\n' + path.read_text())
    assert n.resend() == {"sent": 1, "left": 0, "given_up": 3} and len(line.sent) == 1 and waiting(lab) == []


def test_one_message_discord_refuses_never_holds_up_the_others_but_a_missing_webhook_does(lab):  # noqa: F811
    line = Line(*[ConnectionError("no route")] * 3, 404, 400)
    n = Notifier(lab.paths, env={discord.ENV_NAME: URL}, post=line, sleep=lambda s: None)
    for title in ("refused", "good", "also good"):
        n.send("ERROR", title)
    assert n.resend() == {"sent": 0, "left": 3, "given_up": 0}                          # 404: nothing can go through
    assert n.resend() == {"sent": 2, "left": 0, "given_up": 1} and waiting(lab) == []   # 400: only that one is dropped
    assert ["good" in x for x in line.sent] == [True, True]


def test_a_run_that_dies_while_sending_does_not_repeat_what_went_out(lab):  # noqa: F811
    line = Line(*[ConnectionError("no route")] * 3, 204, KeyboardInterrupt())
    n = Notifier(lab.paths, env={discord.ENV_NAME: URL}, post=line, sleep=lambda s: None)
    for title in ("one", "two", "three"):
        n.send("ERROR", title)
    with pytest.raises(KeyboardInterrupt):
        n.resend()
    assert [x["title"] for x in waiting(lab)] == ["two", "three"] and len(line.sent) == 1
    assert n.resend() == {"sent": 2, "left": 0, "given_up": 0} and len(line.sent) == 3


def test_the_next_tick_sends_what_an_earlier_one_could_not(lab):  # noqa: F811
    write_cache(end="2026-11-19")                                                      # stale: the open fails closed
    line = Line(ConnectionError("no route"))
    n = Notifier(lab.paths, env={discord.ENV_NAME: URL}, post=line, sleep=lambda s: None)
    n.resend, real = lambda: {"sent": 0, "left": 1, "given_up": 0}, n.resend           # the network stays down this run
    s, q = make_settings([month_end()]), qmod.ReplayQuotes(pd.Timestamp(T))
    tick_mod.tick(ny(f"{T} 08:45"), paths=lab.paths, settings=s, quotes=q, refresh=None, notifier=n)
    assert [x["title"] for x in waiting(lab)] and line.sent == []
    n.resend = real
    tick_mod.tick(ny(f"{T} 08:47"), paths=lab.paths, settings=s, quotes=q, refresh=None, notifier=n)
    assert len(line.sent) == 1 and "PRE_OPEN waiting" in line.sent[0] and "sent late" in line.sent[0]
    n.resend = lambda: 1 / 0                                                           # it can never stop a tick
    assert tick_mod.tick(ny(f"{T} 08:49"), paths=lab.paths, settings=s, quotes=q, refresh=None, notifier=n)["pending"]


# =================================================================================== the daily message, whole
def test_the_daily_message_shows_every_bots_line_whole_and_warns_when_a_phase_failed(lab):  # noqa: F811
    row = {"stage": "shadow", "since": "2026-11-22", "through": "2026-12-24", "sessions": 23, "realised": 0.0102,
           "expected_p5": -0.024, "expected_p95": 0.039, "percentile_vs_shift_twins": 70.0,
           "status": "above the 95th percentile of its own history for a window this long: suspect a bug or luck "
                     "before reading anything into it"}
    names = ["h004_month_end_rebalancing_flow_v1", "h004_month_end_rebalancing_flow_v1_coin",
             "h007_month_end_treasuries_tlt_v1", "h007_month_end_treasuries_tlt_v1_coin"]
    rows = [{**row, "id": x} for x in names]
    base = {"session": "2026-12-24", "portfolio": {}, "bots": [], "controls": [], "forward": rows,
            "system": {"phases": {"PRE_OPEN": "DONE", "PRE_CLOSE": "DONE"}}}
    n = Notifier(lab.paths, env={})
    sent = n.digest(base)
    fields = [f for f in sent["payload"]["embeds"][0]["fields"] if f["name"].startswith("Each bot as if")]
    assert len(fields) == 2 and fields[1]["name"].endswith("(continued)") and all(len(f["value"]) <= 1024 for f in fields)
    assert "\n".join(f["value"] for f in fields) == "\n".join(daily_report.forward_line(x) for x in rows)
    n.digest({**base, "system": {"phases": {"PRE_OPEN": "FAILED", "PRE_CLOSE": "DONE"}}})
    assert [x["severity"] for x in lab.notifications()] == ["INFO", "WARNING"]


def test_the_market_line_never_spans_a_missing_day(lab):  # noqa: F811
    write_cache()
    whole = daily_report.market_conditions(T)
    assert math.isclose(whole["spy_close_to_close"], lab.raw("SPY", T, "close") / lab.raw("SPY", "2026-11-20", "close") - 1)
    drop_days("SPY", "2026-11-20")
    holed = daily_report.market_conditions(T)
    assert holed["spy_missing"] == "2026-11-20" and "spy_close_to_close" not in holed
    assert math.isclose(holed["spy_day_return"], whole["spy_day_return"])


# ================================================================================ dividends in the fund account
def paid(lab_) -> list[tuple]:
    b = lab_.broker()
    try:
        return [(r["session"], r["bot_id"], r["symbol"], round(r["amount"], 6)) for r in b.conn.execute("SELECT * FROM dividends")]
    finally:
        b.close()


def test_a_dividend_the_file_shows_a_day_late_is_booked_once_and_said(lab):  # noqa: F811
    write_cache()                                        # on the evening of the ex-date the file has no dividend yet
    s = make_settings([month_end()])
    lab.day(T, s)
    b = lab.broker()
    held = b.positions("mew")["SPY"].qty
    b.close()
    lab.day(T2, s)
    assert paid(lab) == []
    set_dividend("SPY", T2, 1.25)
    lab.day("2026-11-25", s)
    lab.day("2026-11-27", s, times=("08:45", "09:36", "12:30", "13:11"))
    assert paid(lab) == [(T2, "mew", "SPY", round(held * 1.25, 6))]
    (said,) = [x for x in lab.notifications() if "booked late" in x["title"]]
    assert f"SPY of {T2}: ${held * 1.25:,.2f} to mew" in said["payload"]["embeds"][0]["description"]
    b = lab.broker()
    assert math.isclose(b.cash("mew") + b.positions("mew")["SPY"].qty * lab.raw("SPY", "2026-11-27", "close"),
                        b.snapshot("2026-11-27", "mew")["equity"])
    b.close()


def test_a_dividend_never_goes_to_a_bot_that_sold_before_it(lab):  # noqa: F811
    """The broker looks back to the last session anything was held, however long ago. IEF's dividends of 2026-12-01 and
    2026-12-18 would have gone to a coin that sold on 2026-11-30, had the price file shown them on the day."""
    write_cache(dividends={("SPY", "2026-12-02"): 1.25})
    s = make_settings([month_end()])
    for day in ("2026-11-23", "2026-11-24", "2026-11-25", "2026-11-30", "2026-12-01", "2026-12-02", "2026-12-03"):
        lab.day(day, s)
    b = lab.broker()
    assert b.positions("mew") == {} and b.last_snapshot("mew") is not None             # sold by the month's end
    b.close()
    assert paid(lab) == []


# =========================================================================================== a day with the Mac off
def test_a_day_no_run_touched_is_booked_from_the_calendar_and_said(lab):  # noqa: F811
    write_cache(dividends={("SPY", T2): 1.25})
    s = make_settings([month_end()])
    lab.day(T, s)
    out = lab.tick("2026-11-25 08:45", s)                # nothing ran on the 24th at all
    assert out["ran"] == [f"{T2}:POST_CLOSE", "2026-11-25:PRE_OPEN"]
    st, b = lab.state(), lab.broker()
    assert {p: v["status"] for p, v in st.phases_for(T2).items()} == {
        "PRE_OPEN": "SKIPPED", "POST_OPEN": "DONE", "PRE_CLOSE": "SKIPPED", "POST_CLOSE": "DONE"}
    assert b.snapshot(T2) is not None and [x[0] for x in paid(lab)] == [T2]            # its dividend is not lost either
    b.close()
    st.close()
    (said,) = [x for x in lab.notifications() if x["title"] == f"No run at all on {T2}"]
    assert said["severity"] == "WARNING"
    assert lab.tick("2026-11-25 08:47", s)["ran"] == []


def test_a_week_with_the_mac_off_is_booked_day_by_day_before_any_new_order(lab):  # noqa: F811
    """Over Thanksgiving, an early close, a month's end and the year's: only trading days, oldest first, each once."""
    write_cache(end="2027-01-08")
    s = make_settings([month_end()])
    lab.day(T, s)
    out = lab.tick("2026-11-30 08:45", s)
    assert out["ran"] == [f"{d}:POST_CLOSE" for d in ("2026-11-24", "2026-11-25", "2026-11-27")] + ["2026-11-30:PRE_OPEN"]
    lab.day("2026-11-30", s, times=("09:36", "15:30", "16:11"))
    lab.day("2026-12-23", s)                             # and then nothing until the 28th: the 24th closes early
    before = [x["title"] for x in lab.notifications()]
    out = lab.tick("2026-12-28 08:45", s)
    assert out["ran"][0] == "2026-12-24:POST_CLOSE" and "2026-12-28:PRE_OPEN" in out["ran"]
    said = [x["title"] for x in lab.notifications()][len(before):]
    assert [x for x in said if x.startswith("No run")] == ["No run at all on 2026-12-24"]
    lab.day("2026-12-28", s, times=("09:36", "15:30", "16:11"))
    out = lab.tick("2027-01-04 08:45", s)                # the last three trading days of the year, New Year's Day left out
    assert out["ran"] == [f"2026-12-{d}:POST_CLOSE" for d in (29, 30, 31)] + ["2027-01-04:PRE_OPEN"]


def test_a_new_lab_and_a_lab_without_bots_book_nothing_from_the_past(lab):  # noqa: F811
    write_cache()
    assert lab.tick(f"{T} 08:45", make_settings([month_end()]))["ran"] == [f"{T}:PRE_OPEN"]
    lab.day(T, make_settings([month_end()]), times=("09:36", "15:30", "16:11"))
    b = lab.broker()
    assert b.positions()                                 # a book that holds something is always caught up, bots or not
    b.close()
    assert lab.tick("2026-11-25 08:45", make_settings([]))["ran"][0] == f"{T2}:POST_CLOSE"


# ======================================================== prices the other bots wait for after the fund bots' close
@pytest.mark.parametrize("day,close", [(T, 16), ("2026-11-27", 13)])                    # a full day and an early close
def test_funds_still_behind_after_the_close_are_asked_for_until_ten_to_five(lab, monkeypatch, day, close):  # noqa: F811
    write_cache()
    monkeypatch.setattr(store, "UNIVERSE", ["SPY", "TLT", "IEF"])
    s = make_settings([month_end()])
    lab.day(day, s, times=("08:45", "09:36", f"{close - 1}:30", f"{close}:11"))
    full = store.load("IEF")
    drop_days("IEF", *[f"{d:%Y-%m-%d}" for d in full.index[full.index >= pd.Timestamp(day)]])
    asked = []

    def fetch(symbols):
        asked.append(list(symbols))
        if len(asked) == 2:
            store._write("IEF", full, "test")
        return {}
    real = tick_mod.build_runtime

    def build(*a, **k):
        rt = real(*a, **k)
        rt.fetch = fetch
        return rt
    monkeypatch.setattr(tick_mod, "build_runtime", build)
    for minute in (12, 14, 16, 18):
        lab.tick(f"{day} {close}:{minute}", s)
    assert asked == [["IEF"], ["IEF"]]                   # only what is behind, and no more once it is in
    drop_days("IEF", day)
    lab.tick(f"{day} {close}:50", s)
    lab.tick(f"{day} {close}:51", s)
    assert len(asked) == 3                               # never past fifty minutes after the close
    monkeypatch.setattr(store, "behind", lambda session: 1 / 0)
    out = lab.tick(f"{day} {close}:40", s)               # a file it cannot read never stops the tick, or a bot after it
    assert out["ran"] == [] and "late prices: ZeroDivisionError" in lab.paths.tick_log.read_text()


def test_a_close_that_keeps_failing_is_tried_every_five_minutes_while_others_wait(lab):  # noqa: F811
    write_cache()
    s = make_settings([month_end()])
    lab.day(T, s, times=("08:45", "09:36", "15:30"))     # it holds SPY, so the close needs SPY's bar of the day
    full = spy_file()
    drop_days("SPY", *[f"{d:%Y-%m-%d}" for d in full.index[full.index >= pd.Timestamp(T)]])
    tries, seen = [], 0
    for minute in range(11, 120, 2):
        lab.tick(f"{T} {16 + minute // 60}:{minute % 60:02d}", s)
        st = lab.state()
        n = st.phase(T, "POST_CLOSE")["attempts"]
        st.close()
        if n > seen:
            tries.append(minute)
            seen = n
    early, late = [m for m in tries if m <= 50], [m for m in tries if m > 50]
    assert early[:3] == [11, 13, 15] and [b - a for a, b in zip(early[2:], early[3:])] == [6] * (len(early) - 3)
    assert len(early) == 8 and len(late) == 2 and late[1] - late[0] >= tick_mod.RETRY_BACKOFF_MIN      # then as before


# ================================================================== a program file that does not load
def test_a_broken_live_package_is_said_once_a_day_and_the_command_fails(lab, monkeypatch, capsys):  # noqa: F811
    from qlab import cli
    said = []
    monkeypatch.setattr(Notifier, "send", lambda self, sev, title, body="", fields=None: said.append((sev, title, body)))
    monkeypatch.setitem(sys.modules, "qlab.live.cli_live", None)          # `from .live import cli_live` now fails
    monkeypatch.delattr("qlab.live.cli_live", raising=False)
    for _ in range(3):
        with pytest.raises(SystemExit) as stop:
            cli.main(["tick"])
        assert stop.value.code not in (0, None)
    assert len(said) == 1 and said[0][0] == "ERROR" and "No bot can run" in said[0][1]
    assert "no bot runs until it is fixed" in said[0][2] and "ModuleNotFoundError" in said[0][2] or "ImportError" in said[0][2]
    assert len((lab.paths.logs / "live-import.log").read_text().splitlines()) == 3
    assert "unavailable" in capsys.readouterr().err


# ================================================================= D09's month-change download, cut off half way
@pytest.fixture
def bars15(tmp_path, monkeypatch):
    monkeypatch.setattr(stocks, "BARS15_DIR", tmp_path / "bars15")
    monkeypatch.setattr(stocks, "MANIFEST15", tmp_path / "manifest15.json")
    monkeypatch.setattr(stocks, "_guard", lambda: None)
    calls = []

    def fake(ticker, asof, timeframe, start, end, adjustment, session):
        calls.append(start[:4])
        return pd.DataFrame({"t": [f"{start[:4]}-03-02T14:30:00Z", f"{start[:4]}-03-02T14:45:00Z"], "o": 1.0, "h": 1.0,
                             "l": 1.0, "c": 1.0, "v": 5, "n": 1, "vw": 1.0})
    monkeypatch.setattr(stocks, "_bars", fake)
    plan = pd.DataFrame([{"key": "XEL", "ticker": "XEL", "asof": None, "years": [2024, 2025, 2026]}])
    return SimpleNamespace(calls=calls, plan=plan, root=tmp_path)


@pytest.mark.parametrize("dies_at", ["the record of 2025", "the file of 2025"])
def test_a_history_download_cut_off_anywhere_repairs_itself(bars15, monkeypatch, dies_at):
    real = stocks.os.replace

    def replace(a, b):
        name = str(b)
        if dies_at == "the file of 2025" and name.endswith("2025.csv.gz") or \
                dies_at == "the record of 2025" and name.endswith("manifest15.json") and len(bars15.calls) == 2:
            raise KeyboardInterrupt                      # the run is killed here
        real(a, b)
    with monkeypatch.context() as m:
        m.setattr(stocks.os, "replace", replace)
        with pytest.raises(KeyboardInterrupt):
            stocks.download_bars15(bars15.plan, verbose=False)
    seen = lambda y: (stocks.BARS15_DIR / "XEL" / f"{y}.csv.gz").exists()  # noqa: E731
    assert seen(2024) and not seen(2025) and not seen(2026)
    assert "XEL/2024" in panel_mod._recorded15()                                       # no file is ever without its record
    assert stocks.download_bars15(bars15.plan, verbose=False) == {"jobs": 3, "refused": []}
    assert bars15.calls == ["2024", "2025", "2025", "2026"]                            # what was stored is not asked again
    assert all(seen(y) for y in (2024, 2025, 2026)) and set(panel_mod._recorded15()) == {f"XEL/{y}" for y in (2024, 2025, 2026)}
    for name, rec in panel_mod._recorded15().items():
        assert rec["sha256"] == hashlib.sha256((stocks.BARS15_DIR / f"{name}.csv.gz").read_bytes()).hexdigest()
    assert not [p for p in bars15.root.rglob("*.tmp")]


# ============================================================ a stock that leaves the month's list keeps its history
def rows(closes: dict) -> pd.DataFrame:
    return pd.DataFrame([{"t": f"{d}T05:00:00Z", "o": c, "h": c, "l": c, "c": c, "v": 10, "n": 1, "vw": c}
                         for d, c in closes.items()])


def test_raw_rows_never_replace_the_adjusted_closes_already_stored(tmp_path):
    cache = BotCache(tmp_path)
    raw = rows({"2026-12-28": 100.0, "2026-12-29": 99.0, "2026-12-30": 99.5})
    adj = rows({"2026-12-28": 98.5, "2026-12-29": 99.0, "2026-12-30": 99.5})           # $1.50 went ex on the 29th
    cache.store_daily("KO", raw, raw, adj, adj)
    longer = pd.concat([raw, rows({"2026-12-31": 101.0})], ignore_index=True)
    cache.store_raw("KO", longer)                                                      # off the list since the 31st
    df = cache.daily("KO")
    assert list(df["c"]) == [100.0, 99.0, 99.5, 101.0]
    assert list(df["c_div"]) == list(cache.c_all("KO")) == [98.5, 99.0, 99.5, 101.0]
    assert list(df["c_split"]) == [100.0, 99.0, 99.5, 101.0]
    cache.store_raw("NEW", longer)                                                     # never stored before: as it was
    assert list(cache.daily("NEW")["c_div"]) == [100.0, 99.0, 99.5, 101.0]


def test_an_empty_answer_never_wipes_a_stored_stock(tmp_path, caplog):
    cache = BotCache(tmp_path)
    full = rows({"2026-12-28": 100.0, "2026-12-29": 99.0})
    cache.store_daily("KO", full, full, full, full)
    none = full.iloc[0:0]
    with caplog.at_level("WARNING", logger="qlab.stockbot"):
        cache.store_daily("KO", none, none, none, none)
        cache.store_raw("KO", none)
    assert len(cache.daily("KO")) == 2 and len(cache.c_all("KO")) == 2
    assert [r.message for r in caplog.records] == ["KO: no daily rows came back; the stored ones were kept"] * 2
    cache.store_daily("GONE", none, none, none, none)                                  # nothing stored: an empty file, as before
    assert cache.daily("GONE").empty


def test_the_nightly_download_of_members_off_the_list_uses_the_raw_writer(tmp_path):
    asked = []

    def get(path, params):
        asked.append(params["adjustment"])
        return {"bars": {s: [{"t": "2026-12-30T05:00:00Z", "o": 1, "h": 1, "l": 1, "c": 50.0, "v": 1, "n": 1, "vw": 1}]
                         for s in params["symbols"].split(",")}, "next_page_token": None}
    provider = sb.AlpacaProvider(get=get)
    cache = BotCache(tmp_path)
    before = rows({"2026-12-30": 50.0})
    cache.store_daily("MMM", before, before, rows({"2026-12-30": 48.0}), rows({"2026-12-30": 47.0}))
    fake = SimpleNamespace(cache=cache)
    assert provider.store_session(fake, pd.Timestamp("2026-12-30"), ["MMM"], [], with_adjusted=False,
                                  now=ny("2026-12-30 16:41"), with_bars=False) == []
    assert set(asked) == {"raw"} and list(cache.daily("MMM")["c_div"]) == [48.0] and list(cache.c_all("MMM")) == [47.0]
    assert provider.store_session(fake, pd.Timestamp("2026-12-30"), ["MMM"], [], now=ny("2026-12-30 16:41"),
                                  with_bars=False) == []
    assert list(cache.daily("MMM")["c_div"]) == [50.0]                                 # back on the list: read in full


# ==================================================================================== words that left something out
def test_the_live_run_reads_the_fund_account_for_the_portfolio_message(tmp_path, monkeypatch):
    seen = []

    class Bot:
        def __init__(self, cfg, paths, notifier, provider):
            seen.append(paths)

        def run_due(self, now, **kw):
            return {}

        def close(self):
            pass
    monkeypatch.setattr(sb, "StockBot", Bot)
    monkeypatch.setattr("qlab.stockbot.config.load", lambda *a, **k: SimpleNamespace(rules=["any"]))   # whatever runs today
    live = sb.BotPaths.live()
    sb.tick_hook(ny("2026-12-28 16:20"), None, root=live.root)
    assert seen[-1].fund_reports == live.fund_reports is not None and seen[-1].kill_file == live.kill_file
    sb.tick_hook(ny("2026-12-28 16:20"), None, root=tmp_path)
    assert seen[-1].fund_reports is None and seen[-1].kill_file is None                # a copy elsewhere reads neither


@pytest.mark.parametrize("stage", ["paper", "shadow"])
def test_the_critic_says_the_stock_bots_real_stage(stage):
    from qlab.research import critic
    row = {"id": "D09", "kind": "stock bot", "status": "no booked session yet", "stage": stage}
    assert critic.line(row).startswith(f"D09 [stock bot, {stage}]")
    row.pop("stage")
    assert critic.line(row).startswith("D09 [stock bot, shadow]")
