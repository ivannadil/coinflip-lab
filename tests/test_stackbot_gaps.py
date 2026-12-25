"""The stack bot and prices that are not there (bank B049 to B051; the owner's yes of 2026-12-25).

Until then the bot looked for its 15 signal funds on the decision day only, so a price missing on an earlier day
changed its choices in silence; a price that disappeared was written into the ledger and nowhere else; and its line
said "restated" for changes far below a cent. Three things are pinned here:

1. A decision is refused when a price its rules read on an earlier day is missing, and the refusal names the fund and
   the day. A gap in something the day's rules do not read refuses nothing.
2. A price that is missing or has disappeared shows as a WARNING on the line until it is back.
3. "restated" is said from one cent up. The ledger keeps every restatement, and one that cannot be explained is still
   an ERROR.

Made-up data only (qlab.stackbot.fingerprint.made_up_data), dated after 2026-11-27; the network tripwire of
tests/test_stackbot_build.py fails any test that reaches for a socket.
"""
from __future__ import annotations

import functools
import json
import shutil
import time

import numpy as np
import pandas as pd
import pytest

from qlab import cal
from qlab.stackbot import bot as B
from qlab.stackbot import clock, data as D, decide as DEC, fingerprint as FP, messages as M
from qlab.stackbot.ledger import Ledger

from .test_stackbot_build import (PARAMS, _enabled_config, _full, at, cfg, days, full_copy, home, line_at,  # noqa: F401
                                  no_network)

MONTH_AND_WEEK = "2026-12-31"        # the month's and the week's last session (1 January is a holiday)
WEEK_ONLY = "2026-12-18"
MONTH_ONLY = "2026-11-30"            # a Monday
STOCK_FIELDS = ("O", "H", "L", "C", "V", "night", "day")


class Holed(D.SyntheticProvider):
    """The made-up provider with holes in what it serves while they are listed: `gaps` [(fund, day, field or None for
    the whole row)], `bars` {day: [keys]}. A test empties them to bring the prices back. `gap` is what stands in a
    hole: yfinance puts 0 where it has no volume."""
    gap = np.nan

    def __init__(self, full, gaps=(), bars=None, **kw):
        super().__init__(full, **kw)
        self.gaps, self.bars = list(gaps), dict(bars or {})

    def live_data(self, bot, t, history_from):
        out = super().live_data(bot, t, history_from)
        sess = pd.DatetimeIndex(out.sessions)
        for fund, day, field in self.gaps:
            for f in ((field,) if field else ("adj_close", "volume")):
                if pd.Timestamp(day) in sess:
                    out.funds[fund][f][sess.get_loc(pd.Timestamp(day))] = self.gap
        col = {str(k): j for j, k in enumerate(out.keys)}
        for day, keys in self.bars.items():
            if pd.Timestamp(day) not in sess:
                continue
            i = sess.get_loc(pd.Timestamp(day))
            for k in keys:
                for name in STOCK_FIELDS:
                    getattr(out, name)[i, col[k]] = np.nan
                out.has_bar[i, col[k]] = False
        return out


def holed_bot(root, gaps=(), bars=None, full=None):
    return B.StackBot(cfg(), root, Holed(full if full is not None else _full(), gaps, bars))


@pytest.fixture(scope="module")
def to_30_dec(tmp_path_factory):
    """One bot run from its first run (2026-12-15) through 2026-12-30: the record the month-end tests start from."""
    root = tmp_path_factory.mktemp("gaps") / "run"
    b = holed_bot(root)
    for d in days("2026-12-15", "2026-12-30"):
        b.run(at(d))
    b.close()
    return root


def start_from(shared, tmp_path, name="bot", **kw):
    root = tmp_path / name
    shutil.copytree(shared, root)
    return holed_bot(root, **kw)


def _index(data, day):
    return int(pd.DatetimeIndex(data.sessions).get_loc(pd.Timestamp(day)))


def _choices(led, day, book="stack"):
    return {d["sleeve"]: (d["cash"], d["choice"], d["long"], d["short"])
            for d in led.decisions() if d["decide"] == day and d["book"] == book}


def _booked_names(b, day, n):
    f = D.read_day_file(b.days_dir / f"{day}.csv.gz")
    return list(f.loc[(f["kind"] == "key") & (f["has_bar"] == 1), "name"])[:n]


def _facts(data, day, sleeves):
    """The decisions of a day by name, with their betas and weights."""
    strategy = DEC.make_strategy(PARAMS)
    w = DEC.decision_window(data, pd.Timestamp(day))
    decs = DEC.decide_at(strategy, data, pd.Timestamp(day), sleeves, window=w)
    facts = DEC.leg_facts(strategy, w, decs)
    return {s: DEC.by_name(w, decs[s], facts[s]) for s in sleeves}


# =====================================================================================================================
# 1. What the check covers is what the rules read
# =====================================================================================================================
def test_the_stretch_the_check_covers_is_the_cards_own():
    assert D.READ_SESSIONS == PARAMS["beta"]["sessions"]
    sleeves = {s["id"]: s for s in PARAMS["sleeves"]}
    assert D.READ_SESSIONS == sleeves["SP12"]["regression_sessions"] == sleeves["N1"]["regression_sessions"]
    assert D.VOLUME_WEEKS == sleeves["N2"]["volume_weeks"]
    assert set(sleeves["N1"]["regressors"]) | set(sleeves["N2"]["funds"]) == set(D.SIGNAL_FUNDS)
    assert D.INPUT_SESSIONS >= D.READ_SESSIONS + 2                    # the stored window holds all of it


def _covered(data, day):
    """{(fund, field): set of session indexes} the check looks at for that day's decisions: with every earlier value
    of every fund taken away, it names each one it looks at."""
    i = _index(data, day)
    bare = data.copy()
    for f in bare.funds.values():
        for name in ("adj_close", "volume"):
            f[name][:i] = np.nan
    dec = clock.deciding_sleeves(day)
    monthly, weekly = "SP06" in dec, "N2" in dec
    out = {}
    for fund, ds in D.price_gaps(bare, i, monthly, weekly).items():
        out[(fund, "adj_close")] = {_index(data, d) for d in ds}
    if weekly:
        for fund, ds in D.volume_gaps(bare, i).items():
            out[(fund, "volume")] = {_index(data, d) for d in ds}
    return out


@pytest.mark.parametrize("day", [MONTH_AND_WEEK, WEEK_ONLY, MONTH_ONLY])
def test_nothing_the_check_does_not_look_at_can_change_a_decision(day):
    """Everything outside the stretch the check covers is taken away at once, and the day's decisions, betas and
    weights stay exactly the same: the check looks at all the rules read."""
    full = _full()
    i = _index(full, day)
    covered = _covered(full, day)
    bare = full.copy()
    taken = 0
    for fund, f in bare.funds.items():
        for name in ("adj_close", "volume"):
            keep = covered.get((fund, name), set()) | {i}
            gone = [r for r in range(i) if r not in keep]
            f[name][gone] = np.nan
            taken += len(gone)
    assert taken > 1000
    dec = clock.deciding_sleeves(day)
    assert _facts(bare, day, dec) == _facts(full, day, dec)


@pytest.mark.parametrize("day,fund,field,earlier", [
    (MONTH_AND_WEEK, "SPY", "adj_close", 252), (MONTH_AND_WEEK, "SPY", "adj_close", 1),
    (MONTH_AND_WEEK, "USO", "adj_close", 100), (MONTH_AND_WEEK, "XLK", "volume", 10),
    (WEEK_ONLY, "SPY", "adj_close", 200), (WEEK_ONLY, "XLK", "adj_close", 5),       # the week-end before
    (WEEK_ONLY, "XLE", "volume", 2), (MONTH_ONLY, "XLF", "adj_close", 20)])
def test_one_value_taken_away_is_found_and_named(day, fund, field, earlier):
    data = full_copy()
    i = _index(data, day)
    data.funds[fund][field][i - earlier] = np.nan
    dec = clock.deciding_sleeves(day)
    want = {fund: [f"{data.sessions[i - earlier]:%Y-%m-%d}"]}
    if field == "volume":
        assert D.volume_gaps(data, i) == want and D.price_gaps(data, i, "SP06" in dec, "N2" in dec) == {}
    else:
        assert D.price_gaps(data, i, "SP06" in dec, "N2" in dec) == want


@pytest.mark.parametrize("day,fund,field,earlier", [
    (MONTH_AND_WEEK, "SPY", "adj_close", 253),                                      # one session too old to be read
    (WEEK_ONLY, "HYG", "adj_close", 3), (WEEK_ONLY, "XLK", "adj_close", 2),         # N2 reads neither
    (MONTH_ONLY, "XLK", "volume", 3)])                                              # no monthly rule reads a volume
def test_a_gap_the_days_rules_do_not_read_is_not_reported(day, fund, field, earlier):
    data = full_copy()
    i = _index(data, day)
    data.funds[fund][field][i - earlier] = np.nan
    dec = clock.deciding_sleeves(day)
    monthly, weekly = "SP06" in dec, "N2" in dec
    assert D.price_gaps(data, i, monthly, weekly) == {}
    if weekly:
        assert D.volume_gaps(data, i) == {}
    assert _facts(data, day, dec) == _facts(_full(), day, dec)


@pytest.mark.parametrize("bad", [0.0, -1.0, np.inf, np.nan])
def test_a_price_that_is_no_price_counts_as_missing(bad):
    data = full_copy()
    i = _index(data, MONTH_AND_WEEK)
    data.funds["GLD"]["adj_close"][i - 30] = bad
    data.funds["XLE"]["volume"][i - 30] = bad                            # Yahoo's data say 0 where they have no volume
    assert list(D.price_gaps(data, i, True, True)) == ["GLD"] and list(D.volume_gaps(data, i)) == ["XLE"]


def test_the_days_own_volume_counts_when_its_price_is_there():
    data = full_copy()
    i = _index(data, WEEK_ONLY)
    data.funds["XLK"]["volume"][i] = 0.0
    assert D.volume_gaps(data, i) == {"XLK": [WEEK_ONLY]}
    data.funds["XLK"]["adj_close"][i] = np.nan                           # the whole row: funds_missing names it
    data.funds["XLK"]["volume"][i] = np.nan
    assert D.volume_gaps(data, i) == {} and D.funds_missing(data, i) == ["XLK"]


def test_a_thin_earlier_session_is_found_by_the_same_two_percent_as_the_day_itself():
    data = full_copy()
    i = _index(data, MONTH_AND_WEEK)
    r = i - 40
    assert D.thin_days(data, i) == {}
    wanted = np.flatnonzero(np.asarray(data.U)[r] & np.asarray(data.has_bar)[r])
    n = int(np.asarray(data.U)[r].sum())
    already = n - len(wanted)
    allowed = int(np.floor(D.MISSING_LIMIT * n + 1e-9))
    for j in wanted[:allowed - already]:
        data.has_bar[r, j] = False
    assert D.thin_days(data, i) == {}                                    # at the limit: as on the day itself
    data.has_bar[r, wanted[allowed - already]] = False
    assert D.thin_days(data, i) == {f"{data.sessions[r]:%Y-%m-%d}": (allowed + 1, n)}
    assert D.thin_days(data, r) == {}                                    # only sessions before the one asked about
    assert D.thin_days(data, r + 1) == D.thin_days(data, i)              # and yesterday is one of them


def test_stocks_that_have_left_the_list_since_still_count_on_their_own_day():
    """The rules measure an earlier day against all the stocks listed on it, so those that have left since count too."""
    data = full_copy()
    i, r = _index(data, MONTH_AND_WEEK), _index(data, "2026-08-14")
    U, has = np.asarray(data.U).astype(bool), np.asarray(data.has_bar).astype(bool)
    left = np.flatnonzero(U[r] & ~U[i + 1] & has[r])
    allowed = int(np.floor(D.MISSING_LIMIT * U[r].sum() + 1e-9)) - int((U[r] & ~has[r]).sum())
    assert len(left) > allowed >= 0 and "2026-08-14" not in D.thin_days(data, i)
    data.has_bar[r, left[:allowed + 1]] = False
    assert D.thin_days(data, i)["2026-08-14"] == (allowed + 1 + int((U[r] & ~has[r]).sum()), int(U[r].sum()))


def _new_in_january(data, day):
    """The stocks on the list of the first January session that are neither on December's list nor on that of `day`,
    and have a bar on `day`."""
    U = np.asarray(data.U).astype(bool)
    i, r = _index(data, MONTH_AND_WEEK), _index(data, day)
    return np.flatnonzero(U[i + 1] & ~U[i] & ~U[r] & np.asarray(data.has_bar)[r].astype(bool))


def test_the_list_the_decision_chooses_from_counts_too():
    """A month-end's decision chooses from the new month's list. Its new stocks can lack a day that every stock of the
    old list has: the bot fetches their 15-minute bars from the month-end on, and a quiet day without them (24 December
    2026) counts as no price."""
    data = full_copy()
    i, r = _index(data, MONTH_AND_WEEK), _index(data, "2026-11-30")
    new = _new_in_january(data, "2026-11-30")
    n = int(np.asarray(data.U)[i + 1].sum())
    lacking = int((np.asarray(data.U)[i + 1] & ~np.asarray(data.has_bar)[r]).sum())
    allowed = int(np.floor(D.MISSING_LIMIT * n + 1e-9)) - lacking
    assert len(new) > allowed + 1
    data.has_bar[r, new[:allowed]] = False
    assert D.thin_days(data, i) == {}
    data.has_bar[r, new[allowed]] = False
    assert D.thin_days(data, i) == {"2026-11-30": (allowed + lacking + 1, n)}
    assert D.thin_days(data, i - 1) == {}                                # the evening before, the old list still counts
    data.has_bar[: r + 1, new] = data.U[: r + 1, new] = False            # not trading yet: nothing is missing that day
    assert "2026-11-30" not in D.thin_days(data, i)


@pytest.mark.parametrize("back,found", [(D.READ_SESSIONS, True), (D.READ_SESSIONS + 1, False)])
def test_the_far_edge_of_the_stretch_for_the_stocks(back, found):
    data = full_copy()
    i = _index(data, MONTH_AND_WEEK)
    data.has_bar[i - back] = False
    assert bool(D.thin_days(data, i)) is found


# =====================================================================================================================
# 2. The bot refuses, names what is missing, and decides again when it is back
# =====================================================================================================================
def test_a_planted_earlier_gap_stops_the_month_end_decision_and_is_named(to_30_dec, tmp_path):
    b = start_from(to_30_dec, tmp_path, gaps=[("XLK", "2026-10-14", None)])
    draws = len(b.led.rng_states())
    out = b.run(at(MONTH_AND_WEEK))
    assert out["booked"] == [MONTH_AND_WEEK] and out["decided"] == []            # the books carry on
    row = b.led.session(MONTH_AND_WEEK)
    assert row["decide_status"] == "NONE" and row["fund_wait"] == 1
    assert row["decide_error"] == "no decision (missing price: XLK on 2026-10-14)"
    text = line_at(b.root, at(MONTH_AND_WEEK, "16:30"))
    assert "ERROR: no decision (missing price: XLK on 2026-10-14); " in text
    assert text.count("XLK") == 1                                                # said once, not twice
    out = b.run(at(MONTH_AND_WEEK, "16:56"))
    assert out["failed"] == [MONTH_AND_WEEK]
    row = b.led.session(MONTH_AND_WEEK)
    assert row["decide_status"] == "FAILED"
    assert row["decide_error"] == ("no decision: its inputs were still incomplete at 16:55 New York on 2026-12-31 "
                                   "(missing price: XLK on 2026-10-14)")
    assert not [d for d in b.led.decisions() if d["decide"] == MONTH_AND_WEEK]
    assert len(b.led.rng_states()) == draws                                      # the control drew nothing
    b.run(at("2027-01-04"))
    live = b.provider.live_data(b, pd.Timestamp("2027-01-04"), pd.Timestamp(b.led.meta()["history_from"]))
    last = b.decisions_for(live, "stack")["SP06"][-1]
    assert live.sessions[last.decide] == pd.Timestamp("2026-11-30") and last.until == live.D     # November's carries
    assert b.led.session(MONTH_AND_WEEK)["clean"] == 0 and "XLK on 2026-10-14" in \
        b.led.session(MONTH_AND_WEEK)["why_not_clean"]
    b.close()


def test_the_gap_filled_before_the_cutoff_gives_the_decision_the_whole_data_give(to_30_dec, tmp_path):
    whole = start_from(to_30_dec, tmp_path, "whole")
    whole.run(at(MONTH_AND_WEEK))
    b = start_from(to_30_dec, tmp_path, gaps=[("SPY", "2026-03-10", "adj_close")])
    assert b.run(at(MONTH_AND_WEEK))["decided"] == []
    b.provider.gaps = []
    out = b.run(at(MONTH_AND_WEEK, "16:40"))
    assert [d["session"] for d in out["decided"]] == [MONTH_AND_WEEK]
    pick = lambda led: [(d["book"], d["sleeve"], d["cash"], d["choice"], d["long"], d["short"])   # noqa: E731
                        for d in led.decisions() if d["decide"] == MONTH_AND_WEEK]
    assert pick(b.led) == pick(whole.led) and len(pick(b.led)) == 18
    assert b.led.flags().get("prices_missing") is None
    whole.close()
    b.close()


def test_a_gap_seen_and_filled_only_after_the_cutoff_is_no_decision(to_30_dec, tmp_path):
    b = start_from(to_30_dec, tmp_path, gaps=[("SPY", "2026-03-10", "adj_close")])
    b.run(at(MONTH_AND_WEEK))
    b.provider.gaps = []
    assert b.run(at(MONTH_AND_WEEK, "17:05"))["failed"] == [MONTH_AND_WEEK]
    assert b.led.session(MONTH_AND_WEEK)["decide_error"].endswith("(missing price: SPY on 2026-03-10)")
    b.close()


def test_a_missing_volume_stops_only_n2(to_30_dec, tmp_path):
    """No monthly rule reads a volume: on a day that ends a month and a week, the eight monthly sleeves decide and N2
    alone does not, as with a volume that is on two share bases."""
    b = start_from(to_30_dec, tmp_path, gaps=[("XLE", "2026-12-29", "volume")])
    out = b.run(at(MONTH_AND_WEEK))
    assert out["decided"][0]["n2_failed"] is True and len(out["decided"][0]["sleeves"]) == 8
    row = b.led.session(MONTH_AND_WEEK)
    assert row["decide_status"] == "FAILED" and json.loads(row["decide_detail"])["N2"] == "FAILED"
    assert json.loads(row["decide_detail"])["SP06"] == "DONE"
    assert row["decide_error"] == "no decision for N2 (missing volume: XLE on 2026-12-29)"
    assert {d["sleeve"] for d in b.led.decisions("stack") if d["decide"] == MONTH_AND_WEEK} == set(clock.MONTHLY)
    assert "ERROR: no decision for N2 (missing volume: XLE on 2026-12-29); " in line_at(b.root, at(MONTH_AND_WEEK,
                                                                                                  "16:30"))
    b.close()


@pytest.mark.parametrize("day", ["2026-12-16", WEEK_ONLY])
def test_a_volume_of_zero_is_a_missing_volume(tmp_path, day):
    """yfinance fills a volume it does not have with 0, and N2's week-end choice changed in silence."""
    b = holed_bot(tmp_path)
    for d in days("2026-12-15", "2026-12-17"):
        b.run(at(d))
    b.provider.gap, b.provider.gaps = 0.0, [("XLK", day, "volume")]
    out = b.run(at(WEEK_ONLY))
    assert out["booked"] == [WEEK_ONLY] and out["decided"][0]["n2_failed"] is True
    assert b.led.session(WEEK_ONLY)["decide_error"] == f"no decision for N2 (missing volume: XLK on {day})"
    assert _choices(b.led, WEEK_ONLY) == {}
    b.close()


def test_new_stocks_that_lack_a_day_stop_the_month_end_and_are_said(to_30_dec, tmp_path):
    """The stocks new on January's list have no bar on 2026-11-30. The bot used to decide without them and without a
    word. The evenings before cannot say it: January's list is made on the month-end."""
    data = _full()
    listed = np.asarray(data.U)[_index(data, MONTH_AND_WEEK) + 1].astype(bool)
    new = [str(data.keys[j]) for j in _new_in_january(data, "2026-11-30")]
    whole, b = (start_from(to_30_dec, tmp_path, name, bars=bars) for name, bars in
                (("whole", None), ("holed", {"2026-11-30": new})))
    assert whole.run(at(MONTH_AND_WEEK))["decided"] and len(_choices(whole.led, MONTH_AND_WEEK)) == 9
    out = b.run(at(MONTH_AND_WEEK))
    assert out["booked"] == [MONTH_AND_WEEK] and out["decided"] == []
    already = int((listed & ~np.asarray(data.has_bar)[_index(data, "2026-11-30")].astype(bool)).sum())
    words = f"missing prices: {len(new) + already} of {int(listed.sum())} stocks on 2026-11-30"
    assert f"ERROR: no decision ({words}); " in line_at(b.root, at(MONTH_AND_WEEK, "16:30"))
    b.provider.bars = {}                                                        # back before the open: it decides
    assert b.run(at(MONTH_AND_WEEK, "18:00"))["decided"]
    assert _choices(b.led, MONTH_AND_WEEK) == _choices(whole.led, MONTH_AND_WEEK)
    whole.close()
    b.close()


def test_an_early_close_waits_for_an_earlier_gap_until_its_own_cutoff(tmp_path):
    """2026-12-24 closes at 13:00 and is the week's last session: the cutoff is 13:55, and a price that comes back later
    makes no decision."""
    b = holed_bot(tmp_path)
    for d in days("2026-12-15", "2026-12-23"):
        b.run(at(d))
    b.provider.gaps = [("XLK", "2026-12-18", "adj_close")]                      # the week-end before
    for t in ("13:18", "13:54"):
        out = b.run(at("2026-12-24", t))
        assert out["decided"] == [] and b.led.session("2026-12-24")["decide_status"] == "NONE", t
    assert b.led.session("2026-12-24")["book_status"] == "DONE"
    assert b.run(at("2026-12-24", "13:56"))["failed"] == ["2026-12-24"]
    b.provider.gaps = []
    b.run(at("2026-12-24", "14:10"))
    row = b.led.session("2026-12-24")
    assert row["decide_status"] == "FAILED" and _choices(b.led, "2026-12-24") == {}
    assert row["decide_error"].endswith("at 13:55 New York on 2026-12-24 (missing price: XLK on 2026-12-18)")
    b.close()


def test_a_look_at_the_prices_that_fails_stops_no_decision_and_no_booking(tmp_path, monkeypatch):
    def broken(*a, **k):
        raise RuntimeError("planted")
    monkeypatch.setattr(B.data_mod, "gone_bars", broken)
    b = holed_bot(tmp_path)
    for d in days("2026-12-15", WEEK_ONLY):
        b.run(at(d))
    row = b.led.session(WEEK_ONLY)
    assert row["decide_status"] == "DONE" and row["book_status"] == "DONE"
    b.close()


def test_a_gap_n2_does_not_read_lets_its_week_end_decide_but_is_said(tmp_path):
    b = holed_bot(tmp_path, gaps=[])
    for d in ("2026-12-15", "2026-12-16", "2026-12-17"):
        b.run(at(d))
    b.provider.gaps = [("HYG", "2026-10-14", "adj_close")]
    out = b.run(at(WEEK_ONLY))
    assert [d["session"] for d in out["decided"]] == [WEEK_ONLY]
    text = line_at(tmp_path, at(WEEK_ONLY, "16:30"))
    assert "ERROR" not in text and text.endswith("; WARNING: missing price: HYG on 2026-10-14.")
    b.close()


def test_a_thin_earlier_session_waits_until_the_deadline_and_is_then_named(to_30_dec, tmp_path):
    data = _full()
    r = _index(data, "2026-10-14")
    keys = [str(k) for k in np.asarray(data.keys)[np.asarray(data.U)[r] & np.asarray(data.has_bar)[r]][:6]]
    n = int(np.asarray(data.U)[r].sum())
    missing = n - int((np.asarray(data.U)[r] & np.asarray(data.has_bar)[r]).sum()) + 6
    b = start_from(to_30_dec, tmp_path, bars={"2026-10-14": keys})
    out = b.run(at(MONTH_AND_WEEK))
    words = f"missing prices: {missing} of {n} stocks on 2026-10-14"
    assert out["decided"] == [] and b.led.session(MONTH_AND_WEEK)["decide_error"] == f"no decision ({words})"
    assert b.led.session(MONTH_AND_WEEK)["fund_wait"] == 0                        # not a fund: no 16:55 cutoff
    assert b.run(at(MONTH_AND_WEEK, "17:30"))["failed"] == []
    b.run(at("2027-01-04"))
    row = b.led.session(MONTH_AND_WEEK)
    assert row["decide_status"] == "FAILED"
    assert row["decide_error"] == f"no decision: its inputs were still incomplete at 07:50 New York on 2027-01-04 ({words})"
    b.close()


def test_the_first_run_waits_for_an_earlier_gap_too(tmp_path):
    b = holed_bot(tmp_path, gaps=[("UUP", "2026-09-02", None)])
    out = b.run(at("2026-12-15"))
    assert out["first_run"] == "waiting" and out["why"] == "no decision (missing price: UUP on 2026-09-02)"
    b.provider.gaps = [("XLP", "2026-11-04", "volume")]
    out = b.run(at("2026-12-15", "16:30"))
    assert out["first_run"] == "waiting" and out["why"] == "no decision for N2 (missing volume: XLP on 2026-11-04)"
    b.provider.gaps = []
    assert b.run(at("2026-12-15", "16:40"))["first_run"] == "done"
    b.close()


class Unlisted(D.SyntheticProvider):
    """The made-up provider without the list of a month: the Mac slept through the month-end, and the list is made in
    the run of that evening only."""
    month, kept = "2027-01", 0                                      # how many of its stocks are listed; -1: all but one

    def live_data(self, bot, t, history_from):
        out = super().live_data(bot, t, history_from)
        names = list(out.month_ranks.get(self.month, {}))[:self.kept]
        out.month_ranks.pop(self.month, None)
        if names:
            out.month_ranks[self.month] = {k: n + 1 for n, k in enumerate(names)}
        rows = pd.DatetimeIndex(out.sessions).to_period("M") == pd.Period(self.month)
        out.U[rows] &= np.isin([str(k) for k in out.keys], names)
        return out


@pytest.mark.parametrize("kept", [0, -1])
def test_a_week_end_without_the_months_list_decides_nothing(to_30_dec, tmp_path, monkeypatch, kept):
    """N2 chooses from the list of the month it trades in. Before B054, without one it would see no stock at all, sell
    what it held and call that a decision; the monthly decisions were refused already."""
    monkeypatch.setattr(Unlisted, "kept", kept)
    root = tmp_path / "bot"
    shutil.copytree(to_30_dec, root)
    b = B.StackBot(cfg(), root, Unlisted(_full()))
    for d in days("2027-01-04", "2027-01-08"):
        out = b.run(at(d))
        assert out["decided"] == []
    why = "it is not in the live data" if kept == 0 else f"it has {b.provider.list_size - 1} keys"
    no = f"no decision (the top-200 list of 2027-01 could not be made: {why})"
    assert b.led.session("2027-01-08")["decide_error"] == no
    assert f"ERROR: {no}; " in line_at(root, at("2027-01-08", "16:30"))
    b.run(at("2027-01-11"))
    assert b.led.session("2027-01-08")["decide_status"] == "FAILED"
    assert not [d for d in b.led.decisions() if d["decide"] > "2026-12-24"]                 # it keeps what it holds
    b.close()


@pytest.mark.parametrize("kept", [0, -1])
def test_a_month_end_without_the_next_months_list_decides_nothing(to_30_dec, tmp_path, monkeypatch, kept):
    """What counts is the list of the month the decision trades in. December's is there, and does not help."""
    monkeypatch.setattr(Unlisted, "kept", kept)
    root = tmp_path / "bot"
    shutil.copytree(to_30_dec, root)
    b = B.StackBot(cfg(), root, Unlisted(_full()))
    out = b.run(at(MONTH_AND_WEEK))
    why = "it is not in the live data" if kept == 0 else f"it has {b.provider.list_size - 1} keys"
    no = f"no decision (the top-200 list of 2027-01 could not be made: {why})"
    assert out["booked"] == [MONTH_AND_WEEK] and out["decided"] == []
    assert b.led.session(MONTH_AND_WEEK)["decide_error"] == no
    assert f"ERROR: {no}; " in line_at(root, at(MONTH_AND_WEEK, "16:30"))
    b.close()


def test_the_months_list_is_asked_for_on_every_decision_day_and_on_no_other():
    """Also on a month-end that ends no week, such as Monday 2026-11-30."""
    rep = D.DataReport(session=pd.Timestamp(MONTH_ONLY), at=at(MONTH_ONLY), list_month="2026-12", list_size=D.LIST_SIZE - 1)
    asked = {(monthly, weekly): [name for name, _ in rep.decision_reasons(monthly, weekly)]
             for monthly in (True, False) for weekly in (True, False)}
    assert asked == {(True, True): ["NO_DECISION_LIST"], (True, False): ["NO_DECISION_LIST"],
                     (False, True): ["NO_DECISION_LIST"], (False, False): []}


def test_whole_data_change_nothing(tmp_path):
    """Without a gap the bot's ledger is what it was before the check existed: every decision made, no warning."""
    b = holed_bot(tmp_path)
    for d in days("2026-12-15", "2026-12-21"):
        b.run(at(d))
    assert [r["decide_status"] for r in b.led.sessions() if r["weekly"]] == ["DONE"]
    assert b.led.flags() == {} and all("WARNING" not in line_at(tmp_path, at(d, "16:30"))
                                       for d in days("2026-12-16", "2026-12-21"))
    detail = json.loads(b.led.data_day("2026-12-21")["detail"])
    assert detail["earlier"] == {"month_end": {}, "week_end": {}, "volume": {}, "thin": {}}
    b.close()


# =====================================================================================================================
# 3. A price that disappears is said until it is back
# =====================================================================================================================
def test_a_price_that_disappears_is_a_warning_until_it_is_back(tmp_path):
    """What happened on 2026-12-23: the stored files of 13 funds came back without 2026-12-22. The ledger had it, the
    line said nothing."""
    b = holed_bot(tmp_path)
    for d in days("2026-12-15", "2026-12-22"):
        b.run(at(d))
    gone = ["GLD", "HYG", "IEF", "SPY", *D.SECTOR_FUNDS]
    b.provider.gaps = [(f, "2026-12-22", None) for f in gone]
    b.run(at("2026-12-23"))
    text = line_at(tmp_path, at("2026-12-23", "16:30"))
    assert text.endswith("; WARNING: missing prices: 13 funds on 2026-12-22 (GLD, HYG, IEF and 10 more).")
    assert "ERROR" not in text
    assert [i["session"] for i in b.led.incidents() if i["cause"] == "prices_missing"] == ["2026-12-23"]
    b.provider.gaps = []
    b.run(at("2026-12-24", "13:18"))
    assert "WARNING" not in line_at(tmp_path, at("2026-12-24", "13:30")) and "prices_missing" not in b.led.flags()
    assert len([i for i in b.led.incidents() if i["cause"] == "prices_missing"]) == 1
    b.close()


def test_a_stock_price_the_bot_booked_that_is_gone_is_said_once_and_kept_in_the_status(tmp_path):
    """No decision waits for a single stock's bar (the rules go on without it), and one the provider took back for good
    would otherwise be a warning every evening for a year."""
    b = holed_bot(tmp_path)
    for d in days("2026-12-15", "2026-12-18"):
        b.run(at(d))
    day = D.read_day_file(b.days_dir / "2026-12-17.csv.gz")
    names = list(day.loc[(day["kind"] == "key") & (day["has_bar"] == 1), "name"])[:2]
    said = [f"missing price: {b.ticker(n)} on 2026-12-17" for n in names]
    status_line = lambda d: next(x for x in M.status_text(B.status(at(d, "16:30"), root=tmp_path, cfg=cfg()))  # noqa: E731
                                 .splitlines() if x.startswith("data: "))
    b.provider.bars = {"2026-12-17": names[:1]}   # compared with its day file by the run of the 18th: whole then
    b.run(at("2026-12-21"))
    b.run(at("2026-12-21", "16:40"))
    assert line_at(tmp_path, at("2026-12-21", "16:45")).endswith(f"; WARNING: {said[0]}.")
    assert not [c for c in b.led.checks("2026-12-17") if c["kind"] == "revision" and c["result"] == "differs"]
    b.run(at("2026-12-22"))                                                     # still gone: not said again
    assert "WARNING" not in line_at(tmp_path, at("2026-12-22", "16:30")) and said[0] in status_line("2026-12-22")
    b.provider.bars = {"2026-12-17": names}                                     # a second one goes: only that one is said
    b.run(at("2026-12-23"))
    assert line_at(tmp_path, at("2026-12-23", "16:30")).endswith(f"; WARNING: {said[1]}.")
    b.provider.bars = {}
    b.run(at("2026-12-24", "13:18"))
    assert "WARNING" not in line_at(tmp_path, at("2026-12-24", "13:30"))
    assert "no price missing" in status_line("2026-12-24") and "prices_gone" not in b.led.flags()
    b.provider.bars = {"2026-12-17": names[:1]}                                 # gone again: said again
    b.run(at("2026-12-28"))
    assert line_at(tmp_path, at("2026-12-28", "16:30")).endswith(f"; WARNING: {said[0]}.")
    b.close()


def test_a_second_stock_price_gone_the_same_evening_is_said_the_next(tmp_path):
    """One incident per session: what a later run of the evening finds is kept for the next evening, not lost."""
    b = holed_bot(tmp_path)
    for d in days("2026-12-15", "2026-12-18"):
        b.run(at(d))
    day = D.read_day_file(b.days_dir / "2026-12-17.csv.gz")
    names = list(day.loc[(day["kind"] == "key") & (day["has_bar"] == 1), "name"])[:2]
    b.provider.bars = {"2026-12-17": names[:1]}
    b.run(at("2026-12-21"))
    b.provider.bars = {"2026-12-17": names}
    b.run(at("2026-12-21", "16:40"))
    assert b.ticker(names[1]) + " on" not in line_at(tmp_path, at("2026-12-21", "16:45"))
    b.run(at("2026-12-22"))
    assert line_at(tmp_path, at("2026-12-22", "16:30")).endswith(f"; WARNING: missing price: {b.ticker(names[1])} on "
                                                                 "2026-12-17.")
    b.close()


def test_a_stock_price_found_gone_on_an_evening_that_is_not_booked_is_said_when_it_is(tmp_path):
    """^IRX fails on 2026-12-21, so that evening's line has no room for a warning, and the next evening's used to say
    only what was filed under its own date."""
    b = B.StackBot(cfg(), tmp_path, Holed(_full(), fail={"irx": {"2026-12-21": 1}}))
    for d in days("2026-12-15", "2026-12-18"):
        b.run(at(d))
    k = _booked_names(b, "2026-12-17", 1)
    b.provider.bars = {"2026-12-17": k}
    assert b.run(at("2026-12-21"))["booked"] == []
    said = [line_at(tmp_path, at("2026-12-21", "16:30"))]
    for d in ("2026-12-22", "2026-12-23"):
        b.run(at(d))
        said.append(line_at(tmp_path, at(d, "16:30")))
    words = f"missing price: {b.ticker(k[0])} on 2026-12-17"
    assert [words in x for x in said] == [False, True, False], said
    b.close()


def test_a_bar_gone_on_a_thin_day_is_said_once_the_others_are_back(tmp_path):
    """While the whole day is thin the line names the day. When all but one stock come back, that one is news."""
    b = holed_bot(tmp_path)
    for d in days("2026-12-15", "2026-12-18"):
        b.run(at(d))
    names = _booked_names(b, "2026-12-17", 40)
    b.provider.bars = {"2026-12-17": names}
    b.run(at("2026-12-21"))
    assert "stocks on 2026-12-17." in line_at(tmp_path, at("2026-12-21", "16:30"))
    b.provider.bars = {"2026-12-17": names[:1]}
    b.run(at("2026-12-22"))
    assert line_at(tmp_path, at("2026-12-22", "16:30")).endswith(
        f"; WARNING: missing price: {b.ticker(names[0])} on 2026-12-17.")
    b.run(at("2026-12-23"))
    assert "WARNING" not in line_at(tmp_path, at("2026-12-23", "16:30"))
    b.close()


@functools.lru_cache(maxsize=1)
def _wide():
    return FP.made_up_data(start="2025-06-02", sessions=440, keys=240, seed=7, list_size=200)          # as live: 200 listed


def test_a_price_gone_on_a_day_only_the_next_list_finds_thin_is_said(tmp_path):
    """January's new stocks lack 2026-12-24, so the line names that day every evening. It is whole for the stocks that
    were listed on it: one of those that loses its stored price there is news of its own."""
    full = _wide()
    U, has = np.asarray(full.U).astype(bool), np.asarray(full.has_bar).astype(bool)
    i, r = _index(full, MONTH_AND_WEEK), _index(full, "2026-12-24")
    new = [str(full.keys[k]) for k in np.flatnonzero(U[i + 1] & ~U[r] & has[r])]
    b = holed_bot(tmp_path, full=full)
    for d in days("2026-12-15", "2027-01-04"):
        b.provider.bars = {"2026-12-24": new} if d >= MONTH_AND_WEEK else {}
        b.run(at(d))
    gone = _booked_names(b, "2026-12-24", 1)
    b.provider.bars = {"2026-12-24": new + gone}
    b.run(at("2027-01-05"))
    assert [x for x in b.led.incidents() if x["cause"] == "price_gone" and b.ticker(gone[0]) in x["detail"]]
    b.close()


def test_many_prices_gone_at_once_do_not_break_the_line(tmp_path):
    """Three stocks lose their stored history on one evening, after about 130 booked sessions. The incident's detail was
    cut in the middle, and the line became "status unavailable", hiding whatever else the evening had to say."""
    full = _wide()
    b = holed_bot(tmp_path, full=full)
    for d in days("2026-12-15", "2026-12-18"):
        b.run(at(d))
    j, i = _index(full, "2026-12-15"), _index(full, "2026-12-18")
    for r in range(j - 130, j):                         # what days/ holds 130 sessions on, here for earlier sessions
        D.write_day_file(b.days_dir / f"{full.sessions[r]:%Y-%m-%d}.csv.gz", D.day_frame(full, r))
    U, has = np.asarray(full.U), np.asarray(full.has_bar)
    keys = [str(full.keys[k]) for k in range(full.K) if (U[j - 130:i + 1, k] & has[j - 130:i + 1, k]).all()][:3]
    b.provider.bars = {f"{full.sessions[r]:%Y-%m-%d}": keys for r in range(j - 130, i)}
    assert b.run(at("2026-12-21"))["booked"] == ["2026-12-21"]
    text = line_at(tmp_path, at("2026-12-21", "16:30"))
    assert "; WARNING: " in text and "missing prices: 3 stocks on " in text and "status unavailable" not in text
    detail = json.loads(next(x["detail"] for x in b.led.incidents() if x["cause"] == "price_gone"))
    assert detail["stocks"] == sorted(keys)
    b.close()


def test_an_incident_too_long_to_keep_is_still_readable(tmp_path):
    led = Ledger(tmp_path / "state.db")
    for n, detail in enumerate([{"text": "what is said", "rows": ["x" * 50] * 200}, ["x" * 50] * 200, {"text": "short"}]):
        with led.tx() as con:
            assert led.incident(con, f"2026-12-{n + 1:02d}", "price_gone", detail, "2026-12-01T00:00:00") is True
    kept = [json.loads(x["detail"]) for x in led.incidents()]
    assert kept[0]["text"] == "what is said" and kept[1]["text"] is None and kept[2] == {"text": "short"}
    assert all(len(x["detail"]) < 6000 for x in led.incidents())
    led.close()


def test_the_line_names_the_session_that_waits(tmp_path):
    """More than 2% of the listed stocks have no bar on 2026-12-21, so it is not booked, nor is any later session. The
    evenings after it said "no run has started", although the run had started and ended."""
    b = holed_bot(tmp_path)
    for d in days("2026-12-15", "2026-12-18"):
        b.run(at(d))
    b.provider.bars = {"2026-12-21": _booked_names(b, "2026-12-18", 6)}
    for d in ("2026-12-21", "2026-12-22"):
        b.run(at(d))
    assert "no run has started for 2026-12-22 (due 16:17 New York)" in line_at(tmp_path, at("2026-12-22", "16:30"))
    for name in ("last_start.json", "last_finish.json"):                        # the runner's own record: it ran and ended
        (tmp_path / name).write_text(json.dumps({"pid": 1, "at": time.time()}))
    text = line_at(tmp_path, at("2026-12-22", "16:30"))
    assert ": ERROR: not booked (it waits for 2026-12-21: Alpaca had no daily bar for " in text and "started" not in text
    b.provider.bars = {}
    assert b.run(at("2026-12-23"))["booked"] == ["2026-12-21", "2026-12-22", "2026-12-23"]
    b.close()


def test_a_day_file_that_cannot_be_read_is_said_and_stops_nothing(tmp_path):
    b = holed_bot(tmp_path)
    for d in days("2026-12-15", "2026-12-18"):
        b.run(at(d))
    (b.days_dir / "2026-12-16.csv.gz").write_bytes(b"not a gzip file")
    out = b.run(at("2026-12-21"))
    assert out["booked"] == ["2026-12-21"]
    assert line_at(tmp_path, at("2026-12-21", "16:30")).endswith("; WARNING: the stored day 2026-12-16 could not be "
                                                                 "read.")
    b.close()


def test_the_status_page_shows_what_is_missing(tmp_path):
    b = holed_bot(tmp_path)
    for d in days("2026-12-15", "2026-12-17"):
        b.run(at(d))
    b.provider.gaps = [("GLD", "2026-12-16", None)]
    b.run(at("2026-12-18"))
    st = B.status(at("2026-12-18", "16:30"), root=tmp_path, cfg=cfg())
    assert "missing price: GLD on 2026-12-16" in next(x for x in M.status_text(st).splitlines()
                                                     if x.startswith("data: "))
    b.close()


def test_the_offline_dry_run_reads_uso_and_uup_as_the_bot_does(tmp_path, monkeypatch):
    """The lab's own files of the two end on 2026-12-11, so a dry run that read them would call every later day missing."""
    from types import SimpleNamespace
    from qlab.stackbot import cli as SC
    seen = []

    class Seen(D.StoredProvider):
        def __init__(self, own_funds=False):
            seen.append(own_funds)
            super().__init__(own_funds)
    monkeypatch.setattr(D, "StoredProvider", Seen)
    monkeypatch.setattr(B.StackBot, "run", lambda self, now, **kw: {"idle": True})
    args = SimpleNamespace(dry_run=True, as_of="2026-12-16 16:30", no_download=True, positions_only=False, ledger=None)
    with home(tmp_path) as lab_config:
        _enabled_config(tmp_path)
        funds = lab_config.VAR / "stackbot" / "funds"
        funds.mkdir(parents=True)
        (funds / "USO.csv.gz").write_bytes(b"")
        assert SC.cmd_run(args) == 0
        (funds / "UUP.csv.gz").write_bytes(b"")
        assert SC.cmd_run(args) == 0
    assert seen == [False, True]


# =====================================================================================================================
# 4. The words
# =====================================================================================================================
@pytest.mark.parametrize("gaps,want", [
    ({}, None),
    ({"XLK": ["2026-12-16"]}, "missing price: XLK on 2026-12-16"),
    ({"XLK": ["2026-12-14", "2026-12-15", "2026-12-16"]}, "missing prices: XLK on 2026-12-14 and 2 more days"),
    ({"XLK": ["2026-12-14", "2026-12-15"]}, "missing prices: XLK on 2026-12-14 and 2026-12-15"),
    ({"XLB": ["2026-12-22"], "XLE": ["2026-12-22"]}, "missing prices: XLB and XLE on 2026-12-22"),
    ({f: ["2026-12-22"] for f in D.SECTOR_FUNDS}, "missing prices: 9 funds on 2026-12-22 (XLB, XLE, XLF and 6 more)"),
    ({"GLD": ["2026-11-10"], "SPY": ["2026-03-02"]}, "missing prices: GLD on 2026-11-10 and SPY on 2026-03-02"),
    ({"SPY": ["2026-12-21"], "XLB": ["2026-12-22"], "XLE": ["2026-12-22"], "XLF": ["2026-12-22"]},
     "missing prices: 4 funds, not all on the same day: 2026-12-21 and 2026-12-22 (SPY, XLB, XLE and XLF)")])
def test_missing_prices_are_named_in_a_few_words(gaps, want):
    assert M.missing("price", gaps, "funds") == want


# =====================================================================================================================
# 5. "restated" from one cent up
# =====================================================================================================================
@pytest.mark.parametrize("change,said", [(0.0, False), (0.0099, False), (-0.0099, False), (0.01, True), (-0.01, True),
                                         (5.0, True), (None, True)])
def test_restated_is_said_from_one_cent_up(tmp_path, change, said):
    b = holed_bot(tmp_path)
    for d in days("2026-12-15", "2026-12-17"):
        b.run(at(d))
    booked = 10000.0
    with b.led.tx() as con:
        con.execute("INSERT INTO restatements (found, book, first_session, booked_equity, restated_equity, adjustment, "
                    "cause, detail) VALUES ('2026-12-17', 'control', '2026-12-16', ?, ?, 0.0, 'data revised', '{}')",
                    (None if change is None else booked, None if change is None else booked + change))
    assert ("restated (see status)" in line_at(tmp_path, at("2026-12-17", "16:30"))) is said
    assert len(b.led.restatements()) == 1                                        # the ledger keeps it either way
    b.close()


def test_a_tiny_revision_is_restated_in_the_ledger_and_not_on_the_line(tmp_path):
    """What happened every evening from 2026-12-17: a price revised in its last digits moved the books by a fraction of
    a cent and the line said "restated"."""
    full = full_copy()
    b = holed_bot(tmp_path, full=full)
    for d in days("2026-12-15", "2026-12-17"):
        b.run(at(d))
    held = sorted(b.led.held("stack", "2026-12-17"))
    k = [str(x) for x in full.keys].index(held[0])
    i = _index(full, "2026-12-17")
    full.C[i, k] *= 1 + 2e-6
    full.day[i, k] = full.C[i, k] / full.O[i, k] - 1.0
    b.run(at("2026-12-18"))
    rows = b.led.restatements()
    assert rows and all(0 < abs(r["restated_equity"] - r["booked_equity"]) < 0.01 for r in rows)
    assert "restated" not in line_at(tmp_path, at("2026-12-18", "16:30"))
    st = B.status(at("2026-12-18", "16:30"), root=tmp_path, cfg=cfg())
    assert f"restatements: {len(rows)} " in M.status_text(st)                    # the full status still counts it
    b.close()


def test_an_unexplained_restatement_is_an_error_whatever_its_size(tmp_path):
    b = holed_bot(tmp_path)
    for d in days("2026-12-15", "2026-12-17"):
        b.run(at(d))
    with b.led.tx() as con:
        con.execute("INSERT INTO restatements (found, book, first_session, booked_equity, restated_equity, adjustment, "
                    "cause, detail) VALUES ('2026-12-17', 'stack', '2026-12-16', 10000.0, 10000.001, 1e-7, "
                    "'unexplained', '{}')")
        con.execute("UPDATE sessions SET clean=NULL, why_not_clean=NULL WHERE session='2026-12-17'")
    assert "ERROR: a restatement of the card's book could not be explained" in line_at(tmp_path, at("2026-12-17",
                                                                                                    "16:30"))
    b.close()


def test_the_ledger_is_still_readable_by_the_code_before_this_change(to_30_dec):
    """No table or column was added: an older checkout can open the ledger, and this one opens an older ledger."""
    led = Ledger(to_30_dec / "state.db", readonly=True)
    assert led.meta()["schema"] == "1"
    led.close()
    assert cal.is_session(pd.Timestamp(MONTH_AND_WEEK))
