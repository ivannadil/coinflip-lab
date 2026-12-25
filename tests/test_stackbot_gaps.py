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

import json
import shutil

import numpy as np
import pandas as pd
import pytest

from qlab import cal
from qlab.stackbot import bot as B
from qlab.stackbot import clock, data as D, decide as DEC, messages as M
from qlab.stackbot.ledger import Ledger

from .test_stackbot_build import (PARAMS, _enabled_config, _full, at, cfg, days, full_copy, home, line_at,  # noqa: F401
                                  no_network)

MONTH_AND_WEEK = "2026-12-31"        # the month's and the week's last session (1 January is a holiday)
WEEK_ONLY = "2026-12-18"
MONTH_ONLY = "2026-11-30"            # a Monday
STOCK_FIELDS = ("O", "H", "L", "C", "V", "night", "day")


class Holed(D.SyntheticProvider):
    """The made-up provider with holes in what it serves while they are listed: `gaps` [(fund, day, field or None for
    the whole row)], `bars` {day: [keys]}. A test empties them to bring the prices back."""

    def __init__(self, full, gaps=(), bars=None, **kw):
        super().__init__(full, **kw)
        self.gaps, self.bars = list(gaps), dict(bars or {})

    def live_data(self, bot, t, history_from):
        out = super().live_data(bot, t, history_from)
        sess = pd.DatetimeIndex(out.sessions)
        for fund, day, field in self.gaps:
            for f in ((field,) if field else ("adj_close", "volume")):
                out.funds[fund][f][sess.get_loc(pd.Timestamp(day))] = np.nan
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
    assert list(D.price_gaps(data, i, True, True)) == ["GLD"]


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
    ({"SPY": ["2026-12-21"], "XLB": ["2026-12-22"], "XLE": ["2026-12-22"], "XLF": ["2026-12-22"]},
     "missing prices: 4 funds on 2026-12-21 and 2026-12-22 (SPY, XLB, XLE and XLF)")])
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
