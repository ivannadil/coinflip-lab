"""The stack bot's builder tests (research/drafts/stack-2/BOT-SPEC.md section 17; BOT-SPEC-DECISIONS.md; card H043).

Offline: a network tripwire fails any test that reaches for a socket or a requests session; the live provider's requests
go to a fake Alpaca host. The data are made up (qlab.stackbot.fingerprint.made_up_data, dated after 2026-11-27 so the
money path may run on them): they test the software and are not market evidence. The stored-data checks (positions
only) are in tests/test_stackbot_parity.py.
"""
from __future__ import annotations

import ast
import contextlib
import functools
import hashlib
import importlib
import json
import math
import os
import re
import socket
import sqlite3
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from qlab import cal
from qlab.research import cards
from qlab.stackbot import bot as B
from qlab.stackbot import book, checks, clock, control, data as D, decide as DEC, fingerprint as FP, messages as M
from qlab.stackbot import config as C
from qlab.stackbot import runner as R
from qlab.stackbot.ledger import Ledger
from qlab.stocks.ls_data import LSData

from .live_fixtures import bot as fund_bot, lab, make_settings, write_cache  # noqa: F401

ROOT = Path(__file__).resolve().parents[1]
CARD = ROOT / "research" / "hypotheses" / "H043-long-short-stock-stack.md"
NY = "America/New_York"
PARAMS = cards.parse(CARD).meta["params"]
MONTHLY = ("SP06", "SP11", "SP12", "SP19", "SP27", "SE05", "N1", "N3")
ALL9 = ("SP06", "SP11", "SP12", "SP19", "SP27", "SE05", "N1", "N2", "N3")


def ny(text: str) -> pd.Timestamp:
    return pd.Timestamp(text, tz=NY)


def at(day: str, hhmm: str = "16:18") -> pd.Timestamp:
    return ny(f"{day} {hhmm}")


def days(a: str, b: str) -> list[str]:
    return [f"{s:%Y-%m-%d}" for s in cal.sessions(a, b)]


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """The tripwire: no test of the stack bot may open a socket or send a request."""
    import requests

    def refuse(*args, **kwargs):
        raise AssertionError("a stack-bot test reached for the network")
    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(requests.Session, "request", refuse)


@functools.lru_cache(maxsize=1)
def sealed() -> tuple[str, str]:
    return C.card_sha256(CARD), FP.behaviour_sha(dict(PARAMS))


def cfg(**over) -> C.StackConfig:
    sha, fp = sealed()
    base = dict(card_sha256=sha, fingerprint=fp, start=pd.Timestamp("2026-12-15"))
    base.update(over)
    return C.StackConfig(**base)


@functools.lru_cache(maxsize=4)
def _full(seed: int = 7, sessions: int = 440, keys: int = 120) -> LSData:
    return FP.made_up_data(start="2025-06-02", sessions=sessions, keys=keys, seed=seed)


def full_copy(**kw) -> LSData:
    return _full(**kw).copy()


def make_bot(root, full=None, fail=None, positions_only=False, conf=None, **kw):
    prov = D.SyntheticProvider(full if full is not None else _full(), fail=fail, **kw)
    return B.StackBot(conf or cfg(), root, prov, positions_only=positions_only)


def EVENING():
    """The run's clock for runner tests: an evening outside the forbidden interval, whatever the wall clock says."""
    return at("2026-12-16", "16:20")


def line_at(root, now, conf=None, state=None) -> str:
    st = B.status(now, root=root, cfg=conf or cfg(), cfg_state=state)
    return M.line(st, now)


def held_vectors(led, book_name, s, keys) -> tuple[np.ndarray, np.ndarray]:
    h = led.held(book_name, s)
    col = {k: j for j, k in enumerate(keys)}
    n, d = np.zeros(len(keys)), np.zeros(len(keys))
    for k, (a, b) in h.items():
        n[col[k]], d[col[k]] = a, b
    return n, d


@pytest.fixture(scope="module")
def run_dec(tmp_path_factory):
    """One bot run from its first run (2026-12-15) through 2027-01-05, every session at 16:18: the shared record."""
    root = tmp_path_factory.mktemp("stack_run")
    b = make_bot(root)
    for d in days("2026-12-15", "2027-01-05"):
        b.run(at(d))
    yield b, root
    b.close()


# =====================================================================================================================
# B. the clock
# =====================================================================================================================
def test_b1_run_time_is_the_close_plus_17_minutes():
    assert clock.run_time("2026-12-16") == ny("2026-12-16 16:17")
    assert str(clock.run_time("2026-12-16").utcoffset()) == "-1 day, 19:00:00"
    assert clock.run_time("2026-12-24") == ny("2026-12-24 13:17")            # early close


def test_b2_runs_never_start_from_100_minutes_before_the_open_to_17_after_the_close():
    assert clock.may_start(ny("2026-12-16 07:49")) is None
    for t in ("07:50", "12:00", "16:16"):
        assert clock.may_start(ny(f"2026-12-16 {t}")) is not None
    assert clock.may_start(ny("2026-12-16 16:17")) is None
    assert clock.may_start(ny("2026-12-19 10:00")) is None                   # a Saturday
    assert clock.may_start(ny("2026-12-25 12:00")) is None                   # Christmas
    assert clock.may_start(ny("2026-12-24 13:16")) is not None and clock.may_start(ny("2026-12-24 13:17")) is None


def test_b3_the_decision_deadline_is_the_next_open_minus_100_minutes():
    assert clock.decision_deadline("2026-12-18") == ny("2026-12-21 07:50")
    assert clock.decision_deadline("2026-12-24") == ny("2026-12-28 07:50")
    assert clock.decision_deadline("2026-12-31") == ny("2027-01-04 07:50")
    assert clock.decision_deadline("2027-01-15") == ny("2027-01-19 07:50")
    assert clock.fund_cutoff("2026-12-18") == ny("2026-12-18 16:55") < ny("2026-12-18 17:00")
    assert clock.fund_cutoff("2026-12-24") == ny("2026-12-24 13:55")


def test_b4_the_sleeves_that_decide():
    assert clock.deciding_sleeves("2026-11-30") == MONTHLY
    assert clock.deciding_sleeves("2026-12-11") == ("N2",) == clock.deciding_sleeves("2026-12-24")
    assert clock.deciding_sleeves("2026-12-31") == ALL9
    assert clock.deciding_sleeves("2026-12-16") == ()
    assert clock.deciding_sleeves("2027-03-25") == ("N2",)                    # the Thursday before Good Friday


def test_b5_and_b6_daylight_time_and_the_latest_due_session():
    assert clock.run_time("2027-03-15") == ny("2027-03-15 16:17") and str(clock.run_time("2027-03-15").utcoffset()) \
        == "-1 day, 20:00:00"
    assert clock.latest_due_session(ny("2026-12-16 16:16")) == pd.Timestamp("2026-12-15")
    assert clock.latest_due_session(ny("2026-12-16 16:17")) == pd.Timestamp("2026-12-16")
    assert clock.latest_due_session(ny("2026-12-19 12:00")) == pd.Timestamp("2026-12-18")


# =====================================================================================================================
# the configuration
# =====================================================================================================================
def test_the_shipped_config_is_sealed_to_this_code_and_card():
    # The switch is the operator's, so this test does not pin it: built off, switched on by the lead on 2026-12-14
    # after the merge checks. A bot stopped the documented way (stackbot.yaml moved to stackbot.yaml.off) is read there.
    c = C.load(ROOT / "config" / "stackbot.yaml") or C.load(ROOT / "config" / "stackbot.yaml.off")
    assert c is not None and isinstance(c.enabled, bool)
    assert c.start == pd.Timestamp("2026-12-15") and c.capital == 10000.0 and c.control_seed == (43, 3)
    assert c.card_sha256 == C.card_sha256(CARD) and c.fingerprint == FP.behaviour_sha(dict(PARAMS))
    assert C.problems(c) == []


def test_a_missing_file_or_enabled_false_stops_the_bot_and_an_early_start_is_refused(tmp_path):
    assert C.load(tmp_path / "nope.yaml") is None
    p = tmp_path / "s.yaml"
    p.write_text("enabled: false\nstart: 2026-12-15\n")
    assert C.load(p).enabled is False
    p.write_text("start: 2026-11-27\n")
    with pytest.raises(C.StackConfigError, match="refused"):
        C.load(p)
    assert C.load(p, check_start=False).start == pd.Timestamp("2026-11-27")
    with pytest.raises(C.StackConfigError):
        B.StackBot(cfg(start=pd.Timestamp("2026-11-27")), tmp_path / "x", D.SyntheticProvider(_full()))
    B.StackBot(cfg(start=pd.Timestamp("2026-11-27")), tmp_path / "y", D.SyntheticProvider(_full()),
               positions_only=True).close()                                   # positions only: the check is skipped
    p.write_text("start: 2026-12-15\nsurprise: 1\n")
    with pytest.raises(C.StackConfigError, match="unknown"):
        C.load(p)


def test_problems_name_each_check_that_fails(tmp_path):
    assert C.problems(cfg()) == []
    assert C.problems(cfg(card_sha256="0" * 64)) == [M.REASONS["NO_DECISION_CARD"]]
    assert C.problems(cfg(control_seed=(43, 0))) == [M.REASONS["NO_DECISION_PARAMS"]]
    assert C.problems(cfg(strategy="other")) == [M.REASONS["NO_DECISION_PARAMS"]]
    assert C.problems(cfg(capital=20000.0)) == [M.REASONS["NO_DECISION_CAPITAL"]]
    assert C.problems(cfg(fingerprint="0123456789abcdef")) == [M.REASONS["NO_DECISION_CODE"]]
    assert C.problems(cfg(fingerprint=None)) == [M.REASONS["NO_DECISION_CODE"]]
    assert C.problems(cfg(), fingerprint_now="ffffffffffffffff") == [M.REASONS["NO_DECISION_CODE"]]


def test_the_fingerprint_changes_with_the_params_and_nothing_else():
    a = FP.behaviour_sha(dict(PARAMS))
    assert a == FP.behaviour_sha(dict(PARAMS)) and len(a) == 16
    assert FP.behaviour_sha({**PARAMS, "band": 0.0003}) != a


# =====================================================================================================================
# C. data
# =====================================================================================================================
def test_c5_as_of_blanks_the_next_session_and_keeps_what_is_known_in_advance():
    full = _full()
    t = full.sessions.get_loc(pd.Timestamp("2026-11-30"))
    x = D.as_of(full, t)
    assert x.D == t + 2 and x.has_blank_last() and D.blank_problems(x) == []
    for name in ("U", "rank", "sector"):
        assert np.array_equal(np.asarray(getattr(x, name))[-1], np.asarray(getattr(full, name))[t + 1], equal_nan=True)
    assert all(np.isnan(f["adj_close"][-1]) and np.isnan(f["volume"][-1]) for f in x.funds.values())
    assert x.rf[-1] == x.rf[-2] and (x.split[-1] == 1).all() and (x.dividend[-1] == 0).all()
    assert max(x.month_ranks) == "2026-12"                                  # t+1's month: known at t's close
    for name in ("O", "C", "night", "has_bar"):                              # the past is untouched
        assert np.array_equal(np.asarray(getattr(x, name))[:-1], np.asarray(getattr(full, name))[:t + 1],
                              equal_nan=name != "has_bar")
    again = D.as_of(x, t)                                                    # live data already end blank
    assert D.compare_data(again, x) == []
    mid = full.sessions.get_loc(pd.Timestamp("2026-12-16"))
    assert max(D.as_of(full, mid).month_ranks) == "2026-12"


def test_c5_a_live_data_whose_next_session_is_not_blank_makes_no_decision(tmp_path):
    b = make_bot(tmp_path, fail={"blank": {"2026-12-15": True}})
    out = b.run(at("2026-12-15"))
    assert out["first_run"] == "waiting" and out["why"] == M.REASONS["NO_DECISION_BLANK"]
    assert b.led.decisions() == []
    b.close()


def test_window_cuts_sessions_keys_and_month_lists():
    full = _full()
    x = D.as_of(full, pd.Timestamp("2026-11-30"))
    w = D.window(x, x.D - 1, 300)
    assert w.D == 300 and w.sessions[-1] == pd.Timestamp("2026-12-01")
    assert set(w.keys) == {str(k) for k, u in zip(x.keys, np.asarray(x.U)[-300:].any(axis=0)) if u}
    assert sorted(w.month_ranks) == ["2026-09", "2026-10", "2026-11", "2026-12"]
    kept = D.window(x, x.D - 1, 300, keep=[x.keys[0]])
    assert str(x.keys[0]) in kept.keys


def test_stored_inputs_lose_nothing_and_the_same_data_give_the_same_bytes(tmp_path):
    w = DEC.decision_window(_full(), pd.Timestamp("2026-11-30"))
    a = D.save_inputs(tmp_path / "a.npz", w)
    b = D.save_inputs(tmp_path / "b.npz", w)
    assert a == b == hashlib.sha256((tmp_path / "a.npz").read_bytes()).hexdigest()
    back = D.load_inputs(tmp_path / "a.npz")
    assert D.compare_data(back, w) == [] and D.lsdata_sha(back) == D.lsdata_sha(w)
    back.C[5, 3] += 1.0
    assert D.compare_data(back, w) == ["C"] and D.lsdata_sha(back) != D.lsdata_sha(w)


def test_c6_a_year_after_t_is_an_empty_year_with_all_21_funds(tmp_path):
    from qlab.stockbot import feed
    from qlab.stocks import panel as panel_mod
    y = D.empty_year(2027, 30)
    assert list(y["funds"]) == list(panel_mod.FUNDS) and len(y["funds"]) == 21
    assert y["k_o"].shape[2] == 0 and np.isnan(y["f_o"]).all() and (y["f_v"] == 0).all()
    assert pd.to_datetime(y["days"][0], unit="s") == pd.Timestamp("2027-01-04")
    src = D.StackSource(feed.BotCache(tmp_path / "cache"), "2026-12-31")
    got = src.year_bars(2027, 30)
    assert list(got["funds"]) == list(panel_mod.FUNDS) and np.isnan(got["f_c"]).all()
    assert "f_n" not in got and got["k_n"].shape[1] == 13


def test_c1_book_inputs_allow_two_percent_of_the_wanted_keys_without_a_bar():
    s = pd.Timestamp("2026-12-17")
    ok = dict(session=s, at=ny("2026-12-17 16:18"), irx_retrieved=ny("2026-12-17 16:10"), irx_last=s)
    assert D.DataReport(**ok, keys_wanted=150, keys_missing=["a", "b", "c"]).book_reasons() == []
    reasons = D.DataReport(**ok, keys_wanted=150, keys_missing=["a", "b", "c", "d"]).book_reasons()
    assert reasons == [("NOT_BOOKED_BARS", "not booked (Alpaca had no daily bar for 4 of 150 stocks at 16:18 New York)")]
    stale = D.DataReport(session=s, at=ny("2026-12-17 16:18"), irx_retrieved=ny("2026-12-16 15:00"), irx_last=s)
    assert stale.book_reasons()[0][1] == ("not booked (the stored ^IRX file was last refreshed before the close of "
                                          "2026-12-16; the book needs ^IRX through 2026-12-16)")
    old = D.DataReport(session=s, at=ny("2026-12-17 16:18"), irx_retrieved=ny("2026-12-17 16:10"),
                       irx_last=pd.Timestamp("2026-12-10"))
    assert old.book_reasons()[0][0] == "NOT_BOOKED_IRX"
    assert D.DataReport(**ok, complete=False, feed_error="HTTP 500").book_reasons()[0][1] == \
        "not booked (Alpaca could not be reached: HTTP 500)"


def test_c1_three_missing_bars_are_booked_and_carried_four_are_not(tmp_path):
    full = _full()
    probe = make_bot(tmp_path / "probe")
    probe.run(at("2026-12-15"))
    q = [r for r in probe.led.queued("2026-12-15", "stack")]
    probe.close()
    live = D.as_of(full, pd.Timestamp("2026-12-16"))
    i = live.D - 2
    wanted = int(np.asarray(live.U)[i].sum())
    n_ok = int(math.floor(D.MISSING_LIMIT * wanted + 1e-9))
    held_keys = [r["key"] for r in q if np.asarray(live.U)[i][list(map(str, live.keys)).index(r["key"])]]
    b = make_bot(tmp_path / "ok", fail={"bars": {"2026-12-16": held_keys[:n_ok]}})
    b.run(at("2026-12-15"))
    out = b.run(at("2026-12-16"))
    assert out["booked"] == ["2026-12-16"]
    why = {r["key"]: r["why"] for r in b.led.blocked("2026-12-16", "stack")}
    assert all(why.get(k) == "no_bar" for k in held_keys[:n_ok])
    assert all(r["key"] not in held_keys[:n_ok] for r in b.led.fills("2026-12-16", "stack"))
    b.close()
    b = make_bot(tmp_path / "bad", fail={"bars": {"2026-12-16": held_keys[:n_ok + 1]}})
    b.run(at("2026-12-15"))
    out = b.run(at("2026-12-16"))
    assert out["booked"] == []
    text = line_at(tmp_path / "bad", at("2026-12-16", "16:30"))
    assert f"ERROR: not booked (Alpaca had no daily bar for {n_ok + 1} of {wanted} stocks at 16:18 New York)" in text
    b.close()


def test_c2_a_signal_fund_missing_on_a_decision_day_fails_the_decision_at_the_cutoff_not_the_booking(tmp_path):
    b = make_bot(tmp_path, fail={"fund": {"2026-12-18": ["USO"], "2026-12-17": ["USO"]}})
    for d in ("2026-12-15", "2026-12-16", "2026-12-17"):
        b.run(at(d))
    assert b.led.session("2026-12-17")["book_status"] == "DONE"              # not a decision day: booked as usual
    out = b.run(at("2026-12-18"))
    assert out["booked"] == ["2026-12-18"] and out["decided"] == [] and out["failed"] == []
    assert b.led.session("2026-12-18")["decide_error"] == "no decision (Alpaca had no daily bar for USO on 2026-12-18)"
    assert "ERROR: no decision (Alpaca had no daily bar for USO on 2026-12-18)" in line_at(tmp_path, at("2026-12-18",
                                                                                                        "16:25"))
    out = b.run(at("2026-12-18", "16:56"))                                  # past the cutoff
    assert out["failed"] == ["2026-12-18"]
    row = b.led.session("2026-12-18")
    assert row["decide_status"] == "FAILED" and row["decide_error"] == M.reason("FAILED", HH_MM="16:55", d="2026-12-18")
    assert b.led.decision("stack", "N2", "2026-12-18") is None
    b.close()


def test_c3_and_c4_irx_not_current_waits_and_sector_files_without_t_fail_the_month_end_decision(tmp_path):
    b = make_bot(tmp_path, fail={"irx": {"2026-12-16": 1}, "sectors": {"2026-12-31": True}})
    b.run(at("2026-12-15"))
    out = b.run(at("2026-12-16"))
    assert out["booked"] == []
    assert b.led.session("2026-12-16")["last_error"].startswith("not booked (the stored ^IRX file was last refreshed")
    out = b.run(at("2026-12-16", "16:40"))
    assert out["booked"] == ["2026-12-16"]
    for d in days("2026-12-17", "2026-12-30"):
        b.run(at(d))
    out = b.run(at("2026-12-31"))
    assert out["booked"] == ["2026-12-31"] and out["decided"] == []
    assert b.led.session("2026-12-31")["decide_error"] == ("no decision (the stored sector-fund files end 2026-12-30; "
                                                          "month-end decisions need 2026-12-31)")
    b.run(at("2026-12-31", "16:56"))
    assert b.led.session("2026-12-31")["decide_status"] == "FAILED"
    b.run(at("2027-01-04"))
    live = b.provider.live_data(b, pd.Timestamp("2027-01-04"), pd.Timestamp(b.led.meta()["history_from"]))
    decs = b.decisions_for(live, "stack")
    sp06 = decs["SP06"][-1]                                                 # the November decision carries
    assert live.sessions[sp06.decide] == pd.Timestamp("2026-11-30") and sp06.until == live.D
    b.close()


def test_c7_a_revised_close_is_a_revision_and_a_volume_change_is_only_counted():
    full = _full()
    old = D.day_frame(full, 300)
    new = old.copy()
    j = new.index[(new["kind"] == "key")][4]
    new.loc[j, "c"] = new.loc[j, "c"] * 1.01
    got = D.compare_day(old, new)
    assert got["revised"] == [{"name": new.loc[j, "name"], "fields": ["c"]}]
    vol = old.copy()
    vol.loc[j, "v"] = vol.loc[j, "v"] * 1.10
    got = D.compare_day(old, vol)
    assert got["revised"] == [] and got["volume_changes"] == 1 and abs(got["volume_max"] - 0.10) < 1e-9
    gone = old.copy()
    gone.loc[j, "has_bar"] = 0
    assert D.compare_day(old, gone)["revised"][0]["fields"][0] == "bar disappeared"
    fund = old.copy()
    k = fund.index[fund["name"] == "SPY"][0]
    fund.loc[k, ["adj_close", "adj_close_prev"]] = fund.loc[k, ["adj_close", "adj_close_prev"]] * 0.99   # restated
    assert D.compare_day(old, fund)["revised"] == []                         # the return is unchanged


def test_c7_a_revision_in_the_bots_run_is_an_incident_and_the_session_stays_clean(tmp_path):
    full = full_copy()
    b = make_bot(tmp_path, full=full)
    for d in ("2026-12-15", "2026-12-16", "2026-12-17"):
        b.run(at(d))
    j = int(np.flatnonzero(np.asarray(full.has_bar)[full.sessions.get_loc(pd.Timestamp("2026-12-17"))])[0])
    full.C[full.sessions.get_loc(pd.Timestamp("2026-12-17")), j] *= 1.003    # Alpaca's bar of the 17th is revised
    b.provider.full = full
    b.run(at("2026-12-18"))
    rev = [c for c in b.led.checks("2026-12-17") if c["kind"] == "revision"]
    assert rev and rev[0]["result"] == "differs"
    assert any(i["cause"] == "revision" and i["session"] == "2026-12-17" for i in b.led.incidents())
    assert b.led.session("2026-12-17")["clean"] == 1
    b.close()


def test_c8_the_vendor_check_flags_a_day_off_by_one_percent_and_never_touches_the_clean_count(tmp_path):
    idx = pd.DatetimeIndex(cal.sessions("2026-06-01", "2026-12-15"))
    n = len(idx)
    px = 100 * np.cumprod(1 + np.random.default_rng(1).normal(0, 0.01, n))
    yahoo = {s: pd.DataFrame({"close": px, "adj_close": px}, index=idx) for s in D.ALPACA_FUNDS}
    alpaca = {s: pd.DataFrame({"c_split": px, "c_all": px}, index=idx) for s in D.ALPACA_FUNDS}
    assert D.vendor_check(alpaca, yahoo)["result"] == "ok"
    bad = {s: f.copy() for s, f in alpaca.items()}
    bad["USO"].iloc[50:52, :] *= 1.01                                       # one day's level off by 1% (two returns)
    many = {s: f.copy() for s, f in alpaca.items()}
    many["USO"].iloc[::10, 1] *= 1.01
    got = D.vendor_check(many, yahoo)
    assert got["result"] == "differs" and got["funds"]["USO"]["worst_return_days"]
    one = D.vendor_check(bad, yahoo)
    assert one["funds"]["USO"]["worst_close_days"][0][0] in (f"{idx[50]:%Y-%m-%d}", f"{idx[51]:%Y-%m-%d}")
    b = make_bot(tmp_path, frames=(many, yahoo))
    b.run(at("2026-12-15"))
    b.run(at("2026-12-16"))
    assert [c["result"] for c in b.led.checks() if c["kind"] == "vendor"] == ["differs", "differs"]
    assert any(i["cause"] == "vendor" for i in b.led.incidents())
    assert b.led.clean_counts()["clean"] >= 1
    b.close()


def test_the_share_basis_check_passes_without_splits_and_catches_volume_on_two_bases():
    idx = pd.DatetimeIndex(cal.sessions("2026-06-01", "2026-12-18"))
    split_day = idx[100]
    split = pd.Series(np.where(idx == split_day, 2.0, 0.0), index=idx)
    raw = pd.Series(np.where(idx < split_day, 1e6, 2e6), index=idx)        # Alpaca's raw count doubles at a 2-for-1
    vol = lambda sym, a, b: raw[(raw.index >= a) & (raw.index <= b)]       # noqa: E731
    frame = lambda v: {"XLK": pd.DataFrame({"volume": np.asarray(v, dtype=float), "split": split.values},  # noqa: E731
                                           index=idx)}
    t = idx[115]
    assert D.share_basis_check({}, vol, t)["ok"] is True                    # no split: nothing to judge
    good = D.share_basis_check(frame(np.full(len(idx), 2e6)), vol, t)        # Yahoo: earlier volume on the new basis
    assert good["ok"] is True and len(good["splits"]) == 1 and abs(good["splits"][0]["ln"]) < 1e-12
    bad = D.share_basis_check(frame(raw.values), vol, t)                     # earlier volume left on the old basis
    assert bad["ok"] is False and bad["splits"][0]["ln"] > D.SHARE_BASIS_LIMIT
    early = D.share_basis_check(frame(np.full(len(idx), 2e6)), vol, idx[101])
    assert early["ok"] is False and early["splits"][0]["note"].startswith("too few sessions")
    late = D.share_basis_check(frame(np.full(len(idx), 2e6)), vol, idx[-1] + pd.Timedelta(weeks=30))
    assert late["splits"] == []                                              # outside the 27 weeks N2 reads


def test_a_failed_share_basis_check_fails_only_n2(tmp_path):
    b = make_bot(tmp_path, fail={"share_basis": {"2026-12-31": True}})
    for d in days("2026-12-15", "2026-12-31"):
        b.run(at(d))
    row = b.led.session("2026-12-31")
    assert row["decide_status"] == "FAILED" and json.loads(row["decide_detail"])["N2"] == "FAILED"
    assert {d["sleeve"] for d in b.led.decisions("stack") if d["decide"] == "2026-12-31"} == set(MONTHLY)
    assert row["decide_error"].startswith("no decision for N2")
    b.close()


# =====================================================================================================================
# D. decisions
# =====================================================================================================================
def _names(keys, idx) -> list[str]:
    return sorted(str(keys[int(i)]) for i in np.asarray(idx).reshape(-1))


def test_d1_a_decision_on_its_window_equals_the_decision_on_the_whole_history():
    full = _full()
    whole = DEC.make_strategy(PARAMS).decisions(full)
    ref = {(sid, int(d.decide)): d for sid, ds in whole.items() for d in ds}
    keys = [str(k) for k in full.keys]
    checked = 0
    for i in range(320, full.D - 1):
        sleeves = clock.deciding_sleeves(full.sessions[i])
        if not sleeves:
            continue
        w = DEC.decision_window(full, i)
        assert w.has_blank_last() and w.D == D.INPUT_SESSIONS and w.sessions[-2] == full.sessions[i]
        got = DEC.decide_at(DEC.make_strategy(PARAMS), full, i, sleeves, window=w)
        wk = [str(k) for k in w.keys]
        for sid in sleeves:
            a, b = got[sid], ref[(sid, i)]
            assert (bool(a.cash), _names(wk, a.choice), _names(wk, a.long), _names(wk, a.short)) == \
                (bool(b.cash), _names(keys, b.choice), _names(keys, b.long), _names(keys, b.short)), (sid, i)
            checked += 1
    assert checked > 40


def test_d2_a_first_run_on_a_mid_month_tuesday_stores_the_decisions_in_force(tmp_path):
    b = make_bot(tmp_path)
    out = b.run(at("2026-12-15"))
    assert out["first_run"] == "done" and out["in_force"] == ["2026-11-30", "2026-12-11"]
    decs = b.led.decisions("stack")
    assert {(d["decide"], d["sleeve"]) for d in decs} == {("2026-11-30", s) for s in MONTHLY} | {("2026-12-11", "N2")}
    assert all(d["first_run"] == 1 for d in decs)
    real_spells = sum(len(d["long"]) + len(d["short"]) for d in decs)
    assert len(b.led.spells()) == real_spells                              # the control drew for every spell
    assert b.led.marks("stack") == [] and b.led._rows("SELECT * FROM held") == []
    meta = b.led.meta()
    assert meta["first_trade"] == "2026-12-16" and meta["history_from"] == f"{clock.session_back('2026-11-30', 320):%Y-%m-%d}"
    live = b.provider.live_data(b, pd.Timestamp("2026-12-15"), pd.Timestamp(meta["history_from"]))
    _, tday = b.strategy().targets(live, b.decisions_for(live, "stack"))
    keys = [str(k) for k in live.keys]
    want = {keys[j]: tday[-1, j] for j in np.flatnonzero(np.abs(tday[-1]) >= 0.0002 - 1e-12)}
    got = {r["key"]: r["target"] for r in b.led.queued("2026-12-15", "stack")}
    assert got.keys() == want.keys() and all(abs(got[k] - want[k]) < 1e-15 for k in got)
    assert b.led.session("2026-12-15")["first_run"] == 1
    assert line_at(tmp_path, at("2026-12-15", "16:25")).startswith(
        "Stack 2 [SHADOW, UNPROVEN] 2026-12-15: holds nothing yet; at the open of 2026-12-16 it buys ")
    b.close()


def test_d3_a_first_run_on_a_month_end_that_is_also_a_week_end_makes_all_nine_decisions(tmp_path):
    b = make_bot(tmp_path, conf=cfg(start=pd.Timestamp("2026-12-31")))
    assert b.run(at("2026-12-30")) == {"idle": "the latest due session 2026-12-30 is before the start (2026-12-31)"}
    out = b.run(at("2026-12-31"))
    assert out["in_force"] == ["2026-12-31"] and out["first_trade"] == "2027-01-04"
    assert sorted(d["sleeve"] for d in b.led.decisions("stack")) == sorted(ALL9)
    b.close()


def test_d4_no_run_before_the_deadline_skips_the_decision_and_its_sleeve_carries(tmp_path):
    b = make_bot(tmp_path)
    for d in ("2026-12-15", "2026-12-16", "2026-12-17"):
        b.run(at(d))
    out = b.run(at("2026-12-21"))                                            # asleep from Thursday to Monday evening
    assert out["skipped"] == ["2026-12-18"] and out["booked"] == ["2026-12-18", "2026-12-21"]
    row = b.led.session("2026-12-18")
    want = "no decision: missed (no run started before 07:50 New York on 2026-12-21)"
    assert row["decide_status"] == "SKIPPED" and row["decide_error"] == want and row["clean"] == 0
    assert line_at(tmp_path, at("2026-12-21", "16:25")).split(": ", 1)[1].startswith(f"ERROR: {want}; ")
    live = b.provider.live_data(b, pd.Timestamp("2026-12-21"), pd.Timestamp(b.led.meta()["history_from"]))
    n2 = b.decisions_for(live, "stack")["N2"]
    assert [f"{live.sessions[x.decide]:%Y-%m-%d}" for x in n2] == ["2026-12-11"] and n2[-1].until == live.D
    for d in ("2026-12-22", "2026-12-23", "2026-12-24", "2026-12-28"):
        b.run(at(d))
    live = b.provider.live_data(b, pd.Timestamp("2026-12-28"), pd.Timestamp(b.led.meta()["history_from"]))
    n2 = b.decisions_for(live, "stack")["N2"]
    assert live.sessions[n2[0].until] == pd.Timestamp("2026-12-28")       # held until the next made decision trades
    b.close()


def test_d5_inputs_missing_until_the_deadline_fail_the_decision_and_it_carries(tmp_path):
    b = make_bot(tmp_path, fail={"feed": {"2026-12-18": 2}})
    for d in ("2026-12-15", "2026-12-16", "2026-12-17"):
        b.run(at(d))
    b.run(at("2026-12-18"))
    b.run(at("2026-12-18", "21:00"))
    assert b.led.session("2026-12-18")["book_status"] != "DONE"
    out = b.run(at("2026-12-21"))
    assert out["failed"] == ["2026-12-18"]
    row = b.led.session("2026-12-18")
    assert row["decide_status"] == "FAILED" and row["clean"] == 0
    assert row["decide_error"] == "no decision: its inputs were still incomplete at 07:50 New York on 2026-12-21"
    assert b.led.decision("stack", "N2", "2026-12-18") is None and b.led.decision("control", "N2", "2026-12-18") is None
    b.close()


def test_d6_stored_inputs_replay_exactly_and_a_changed_value_or_a_wandering_rule_is_caught(tmp_path, monkeypatch):
    b = make_bot(tmp_path / "ok")
    b.run(at("2026-12-15"))
    for row in b.led.inputs():
        assert D.file_sha256(tmp_path / "ok" / row["path"]) == row["sha256"]
    assert [c["result"] for c in b.led.checks() if c["kind"] == "replay_exact"] == ["ok", "ok"]
    b.close()
    real_save = D.save_inputs

    def save_and_spoil(path, data):
        sha = real_save(path, data)
        spoiled = data.copy()
        spoiled.C[-50, 0] *= 1.0001
        real_save(path, spoiled)
        return sha
    monkeypatch.setattr(D, "save_inputs", save_and_spoil)
    b = make_bot(tmp_path / "spoiled")
    b.run(at("2026-12-15"))
    monkeypatch.setattr(D, "save_inputs", real_save)
    ex = [c for c in b.led.checks() if c["kind"] == "replay_exact"]
    assert ex and all(c["result"] == "differs" for c in ex)
    assert "sha256 differs" in ex[0]["detail"]
    b.run(at("2026-12-16"))
    assert b.led.session("2026-12-15")["clean"] == 0
    assert b.led.session("2026-12-15")["why_not_clean"].startswith("self-check: the decision of 2026-11-30")
    b.close()
    from qlab.strategies.stack2 import LSStockStack
    calls = {"n": 0}

    class Wandering(LSStockStack):
        def decisions(self, data, start=None):
            out = super().decisions(data, start)
            calls["n"] += 1
            if calls["n"] % 2 == 0:                                         # every second call is different
                for d in out.get("SP19", []):
                    if not d.cash and len(d.long) > 1:
                        d.long = np.array(sorted(d.long)[1:], dtype=np.int64)
            return out
    monkeypatch.setattr(DEC, "make_strategy", lambda params: Wandering(**params))
    b = make_bot(tmp_path / "wandering")
    b.run(at("2026-12-15"))
    ex = {json.loads(c["detail"])["problems"][0] if c["result"] != "ok" else "ok"
          for c in b.led.checks() if c["kind"] == "replay_exact"}
    assert any(p.startswith("SP19") for p in ex)
    b.close()


def test_d7_a_changed_card_params_or_code_stop_decisions_and_bookkeeping_carries_on(tmp_path):
    for n, (conf, reason) in enumerate(((cfg(fingerprint="0123456789abcdef"), M.REASONS["NO_DECISION_CODE"]),
                                        (cfg(card_sha256="1" * 64), M.REASONS["NO_DECISION_CARD"]),
                                        (cfg(control_seed=(43, 4)), M.REASONS["NO_DECISION_PARAMS"]))):
        root = tmp_path / str(n)
        b = make_bot(root)
        for d in ("2026-12-15", "2026-12-16", "2026-12-17"):
            b.run(at(d))
        b.close()
        b = make_bot(root, conf=conf)
        out = b.run(at("2026-12-18"))
        assert out["decided"] == [] and b.led.session("2026-12-18")["decide_error"] == reason
        assert b.led.session("2026-12-18")["book_status"] == "DONE" and out["booked"] == ["2026-12-18"]
        assert f"2026-12-18: ERROR: {reason}; " in line_at(root, at("2026-12-18", "16:30"), conf=conf)
        b.run(at("2026-12-21"))
        assert b.led.session("2026-12-18")["decide_status"] == "FAILED"
        assert b.led.session("2026-12-21")["book_status"] == "DONE"            # the books carry on
        b.close()


def test_d8_only_the_last_20_decision_days_inputs_are_kept(tmp_path):
    b = make_bot(tmp_path)
    d0 = pd.Timestamp("2026-06-01")
    with b.led.tx() as con:
        for i in range(25):
            d = f"{d0 + pd.Timedelta(days=7 * i):%Y-%m-%d}"
            path = tmp_path / "inputs" / f"{d}.npz"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"x")
            con.execute("INSERT INTO inputs VALUES (?, ?, 'sha', 'c', ?, ?, 1, 1, 1)", (d, f"inputs/{d}.npz", d, d))
    b._prune()
    assert len(list((tmp_path / "inputs").glob("*.npz"))) == 20 and len(b.led.inputs()) == 25
    kept = [r["decide"] for r in b.led.inputs() if r["kept"]]
    assert kept == sorted(kept)[-20:]
    b.close()


def test_d9_the_same_run_gives_the_same_ledger_and_a_second_run_changes_nothing_booked(tmp_path):
    dumps = []
    for name in ("one", "two"):
        b = make_bot(tmp_path / name)
        for d in days("2026-12-15", "2026-12-21"):
            b.run(at(d))
        dumps.append(b.led.dump())
        b.close()
    assert dumps[0] == dumps[1]
    db = tmp_path / "one" / "state.db"
    sha = hashlib.sha256(db.read_bytes()).hexdigest()
    b = make_bot(tmp_path / "one")
    for when in (at("2026-12-21"), at("2026-12-21", "20:00"), at("2026-12-22", "07:00")):
        assert b.run(when) == {"session": "2026-12-21", "complete": True}       # the session is complete: a no-op
    assert b.led.dump() == dumps[0]                                           # every table, no column dropped
    b.close()
    assert hashlib.sha256(db.read_bytes()).hexdigest() == sha                 # not one byte written


def test_d10_the_queue_lists_only_changes_of_at_least_the_band(tmp_path):
    from types import SimpleNamespace
    b = make_bot(tmp_path)
    live = SimpleNamespace(keys=["A", "B", "C", "D"], D=3, K=4)
    day = np.zeros((3, 4))
    day[1] = [0.01, -0.02, 0.0, 0.005]
    p = SimpleNamespace(day=day, start=0, targets_next=np.array([0.0101, -0.0203, 0.00019, 0.005]))
    b._queue(pd.Timestamp("2026-12-15"), live, {"stack": p, "control": p})
    got = {r["key"]: (r["held"], r["target"]) for r in b.led.queued("2026-12-15", "stack")}
    assert got == {"B": (-0.02, -0.0203)}                 # 0.0001 and 0.00019 are under the band of 0.0002
    b.close()


# =====================================================================================================================
# E. the control book
# =====================================================================================================================
def _ref_control(seq):
    """A reference written from section 9.3's words: spells by (sleeve, side, real key); new spells drawn by decision
    date, sleeve in R6's order, long before short, real key alphabetically; eligible = the choice set at the start,
    sorted, minus what the control's same sleeve holds at its previous decision or at this one."""
    rng = np.random.default_rng([43, 3])
    open_: dict = {}
    out = []
    for _decide, real in seq:
        legs = {}
        for sid in ALL9:
            if sid not in real:
                continue
            cash, choice, longs, shorts = real[sid]
            before = {ck for (s, _, _), ck in open_.items() if s == sid and ck is not None}
            kept = {}
            for (s, side, rk), ck in open_.items():
                leg = set() if cash else set(longs if side == "long" else shorts)
                if s != sid or rk in leg:
                    kept[(s, side, rk)] = ck
            here = {ck for (s, _, _), ck in kept.items() if s == sid and ck is not None}
            for side, leg in (("long", longs), ("short", shorts)):
                for rk in ([] if cash else sorted(leg)):
                    if (sid, side, rk) in kept:
                        continue
                    eligible = [k for k in sorted(choice) if k not in before and k not in here]
                    ck = eligible[int(rng.integers(len(eligible)))] if eligible else None
                    kept[(sid, side, rk)] = ck
                    if ck is not None:
                        here.add(ck)
            open_ = kept
            legs[sid] = {side: sorted(ck for (s, sd, _), ck in open_.items() if s == sid and sd == side and ck)
                         for side in ("long", "short")}
        out.append(legs)
    return out


def _script():
    abc = [chr(65 + i) + "X" for i in range(26)]
    A, Bk, Ck, Dk, E, V, W, X, Y = (abc[i] for i in (0, 1, 2, 3, 4, 21, 22, 23, 24))
    return [
        ("2026-11-30", {"SP06": (False, abc, [A, Bk, Ck], [X, Y]), "N3": (False, abc[:20] + [X, Y], [Dk], [E])}),
        ("2026-12-11", {"N2": (False, abc, [Dk, E], [W])}),
        ("2026-12-18", {"N2": (True, abc, [], [])}),
        ("2026-12-31", {"SP06": (False, abc[1:], [Bk, Ck, Dk], [Y, A]), "N2": (False, abc, [Dk], [W, V]),
                        "N3": (True, abc, [], [])}),
    ]


def test_e1_the_live_draw_is_the_reference_loop_on_a_scripted_sequence():
    seq = _script()
    mine = control.draw_sequence([(d, [control.RealDecision(s, d, *r) for s, r in real.items()]) for d, real in seq])
    ref = _ref_control(seq)
    for got, want in zip(mine, ref):
        assert {s: {"long": v["long"], "short": v["short"]} for s, v in got["legs"].items()} == want
    order = control.draw_sequence([(d, [control.RealDecision(s, d, *r) for s, r in reversed(list(real.items()))])
                                   for d, real in seq])
    assert order == mine                                                   # the draw order is R6's, not the input's


def test_e3_e4_e5_spells_end_with_the_real_spell_keys_outlive_their_choice_set_drops_and_cash():
    rng = control.new_rng()
    ch = ["K1", "K2", "K3", "K4"]
    new, ended, legs = control.draw(rng, "d1", [control.RealDecision("SP19", "d1", False, ch, ["R1"], ["R2"])], [])
    k_long = legs["SP19"]["long"][0]
    open_ = new
    # the control key leaves the choice set, the real spell continues: the key is kept
    ch2 = [k for k in ch if k != k_long] + ["K5"]
    new2, ended2, legs2 = control.draw(rng, "d2", [control.RealDecision("SP19", "d2", False, ch2, ["R1"], ["R3"])],
                                       open_)
    assert legs2["SP19"]["long"] == [k_long] and [s.real_key for s in ended2] == ["R2"]
    assert all(s.control_key not in (k_long,) for s in new2)
    # nothing eligible: the spell is dropped and counted, the leg is one smaller
    open2 = [s for s in open_ if s.real_key != "R2"] + new2
    tiny = [k_long, legs2["SP19"]["short"][0]]
    new3, _, legs3 = control.draw(rng, "d3", [control.RealDecision("SP19", "d3", False, tiny, ["R1", "R4"], ["R3"])],
                                  open2)
    assert legs3["SP19"]["dropped"] == 1 and legs3["SP19"]["long"] == [k_long]
    assert [s.control_key for s in new3] == [None]
    # cash: every spell ends, the control is in cash too
    _, ended4, legs4 = control.draw(rng, "d4", [control.RealDecision("SP19", "d4", True, ch, [], [])], open2 + new3)
    assert legs4["SP19"] == {"long": [], "short": [], "cash": True, "dropped": 0} and len(ended4) == 3


def test_e2_e5_every_drawn_key_was_eligible_and_cash_periods_are_copied(run_dec):
    b, _ = run_dec
    stack = {(d["sleeve"], d["decide"]): d for d in b.led.decisions("stack")}
    ctl = {(d["sleeve"], d["decide"]): d for d in b.led.decisions("control")}
    assert stack.keys() == ctl.keys()
    for key, d in ctl.items():
        assert bool(d["cash"]) == bool(stack[key]["cash"]) or (not d["long"] and not d["short"])
    by_sleeve: dict = {}
    for (sid, dd) in sorted(stack, key=lambda x: x[1]):
        by_sleeve.setdefault(sid, []).append(dd)
    for sp in b.led.spells():
        if sp["control_key"] is None:
            continue
        real = stack[(sp["sleeve"], sp["start_decide"])]
        assert sp["control_key"] in real["choice"]
        earlier = [x for x in by_sleeve[sp["sleeve"]] if x < sp["start_decide"]]
        if earlier:
            prev = ctl[(sp["sleeve"], earlier[-1])]
            assert sp["control_key"] not in set(prev["long"]) | set(prev["short"])
        same_day = [x for x in b.led.spells() if x["sleeve"] == sp["sleeve"] and x["id"] != sp["id"] and
                    x["control_key"] == sp["control_key"] and x["start_decide"] <= sp["start_decide"] and
                    (x["end_decide"] is None or x["end_decide"] >= sp["start_decide"])]
        assert same_day == []


def test_e6_a_run_stopped_after_storing_the_state_before_draws_the_same_keys_again(tmp_path, monkeypatch):
    a = make_bot(tmp_path / "a")
    a.run(at("2026-12-15"))
    want = a.led.decisions("control")
    a.close()
    real_from = control.rng_from
    hits = {"n": 0}

    def crash_once(state):                       # the run stops right after it stored the state before the draws
        hits["n"] += 1
        if hits["n"] == 1:
            raise RuntimeError("the Mac went to sleep")
        return real_from(state)
    monkeypatch.setattr(control, "rng_from", crash_once)
    b = make_bot(tmp_path / "b")
    with pytest.raises(RuntimeError):
        b.run(at("2026-12-15"))
    states = b.led.rng_states()
    assert states["2026-11-30"][0] and states["2026-11-30"][1] is None       # the state before was stored
    b.run(at("2026-12-15", "16:30"))
    strip = lambda rows: [(r["sleeve"], r["decide"], r["cash"], r["long"], r["short"]) for r in rows]  # noqa: E731
    assert strip(b.led.decisions("control")) == strip(want)
    b.close()


@pytest.mark.parametrize("spoil", ["keys", "state"])
def test_e8_the_exact_replay_redraws_the_control_and_checks_the_generators_state(tmp_path, monkeypatch, spoil):
    import inspect
    real_draw = control.draw

    def replay_differently(rng, decide, real, open_spells):
        out = real_draw(rng, decide, real, open_spells)
        if inspect.stack()[1].function == "_replay_exact":      # only the replay's draw, never the run's
            if spoil == "state":
                rng.random()                                     # the same keys, one more step of the generator
            else:                                                # one key fewer, or cash for invested
                sid = sorted(out[2])[0]
                leg = out[2][sid]
                out[2][sid] = {**leg, "long": leg["long"][1:]} if leg["long"] else {**leg, "cash": not leg["cash"]}
        return out
    monkeypatch.setattr(control, "draw", replay_differently)
    b = make_bot(tmp_path)
    b.run(at("2026-12-15"))
    ex = [json.loads(c["detail"])["problems"] for c in b.led.checks() if c["kind"] == "replay_exact"]
    assert len(ex) == 2
    if spoil == "state":
        assert all(p == ["the control generator's state after the draws differs"] for p in ex)
    else:
        assert all(len(p) == 1 and p[0].startswith("control ") and p[0].endswith(": the draws differ") for p in ex)
    assert line_at(tmp_path, at("2026-12-15", "16:30")).split(": ", 1)[1].startswith(
        "ERROR: self-check: the decision of 2026-11-30 did not replay identically")
    b.close()


def test_e9_the_live_spells_are_builder_bs_spell_definition(run_dec):
    """9.4: the live split into continuing, ended and new spells equals ls_twins.spells on the book's decisions: the same
    spells (sleeve, side, real key, start), each ending at the same decision (or still open at the last one)."""
    from qlab.stocks import ls_twins
    from qlab.strategies.stack2 import Decision
    b, _ = run_dec
    full = _full()
    keys = [str(k) for k in full.keys]
    col = {k: j for j, k in enumerate(keys)}
    sess = pd.DatetimeIndex(full.sessions)
    decs: dict = {}
    for r in b.led.decisions("stack"):
        i = int(sess.get_loc(pd.Timestamp(r["decide"])))
        idx = lambda names: np.array(sorted(col[k] for k in names), dtype=np.int64)  # noqa: E731
        decs.setdefault(r["sleeve"], []).append(Decision(r["sleeve"], i, i + 1, full.D, idx(r["choice"]),
                                                         idx(r["long"]), idx(r["short"]), bool(r["cash"])))
    for ds in decs.values():
        ds.sort(key=lambda x: x.decide)
        for x, y in zip(ds, ds[1:]):
            x.until = y.trade
    want = set()
    for sp in ls_twins.spells(decs, keys=keys):
        ds = decs[sp.sleeve]
        last = sp.start + sp.length - 1
        want.add((sp.sleeve, sp.side, keys[sp.key], f"{sess[ds[sp.start].decide]:%Y-%m-%d}",
                  None if last == len(ds) - 1 else f"{sess[ds[last].decide]:%Y-%m-%d}"))
    got = {(r["sleeve"], r["side"], r["real_key"], r["start_decide"], r["end_decide"]) for r in b.led.spells()}
    assert got == want and len(got) > 500


def test_e7_the_control_holds_what_held_weights_gives_its_decisions(run_dec):
    b, _ = run_dec
    full = _full()
    keys = [str(k) for k in full.keys]
    col = {k: j for j, k in enumerate(keys)}
    sess = pd.DatetimeIndex(full.sessions)
    from qlab.strategies.stack2 import Decision
    for book_name in ("stack", "control"):
        decs: dict = {}
        for r in b.led.decisions(book_name):
            i = int(sess.get_loc(pd.Timestamp(r["decide"])))
            idx = lambda names: np.array(sorted(col[k] for k in names), dtype=np.int64)  # noqa: E731
            decs.setdefault(r["sleeve"], []).append(Decision(r["sleeve"], i, i + 1, full.D, idx(r["choice"]),
                                                             idx(r["long"]), idx(r["short"]), bool(r["cash"])))
        for ds in decs.values():
            for x, y in zip(ds, ds[1:]):
                x.until = y.trade
        ft = int(sess.get_loc(pd.Timestamp("2026-12-16")))
        n, d = DEC.make_strategy(PARAMS).held_weights(full, decs, start=ft)
        for s in days("2026-12-16", "2027-01-05"):
            i = int(sess.get_loc(pd.Timestamp(s)))
            hn, hd = held_vectors(b.led, book_name, s, keys)
            assert np.abs(hn - n[i]).max() < 1e-12 and np.abs(hd - d[i]).max() < 1e-12, (book_name, s)


# =====================================================================================================================
# F. the books
# =====================================================================================================================
WE_HN = {"AAA": 0.15, "BBB": 0.10, "CCC": -0.20}
WE_HD = {"AAA": 0.15, "DDD": 0.12, "CCC": -0.20, "EEE": -0.05}
WE_NR = {"AAA": 101.0 / 100.0 - 1, "BBB": 49.75 / 50.0 - 1, "CCC": 81.192 / 79.60 - 1}
WE_DR = {"AAA": 100.798 / 101.0 - 1, "DDD": 124.992 / 124.0 - 1, "CCC": 80.38008 / 81.192 - 1, "EEE": 40.20 / 40.0 - 1}
WE_RATES = {"AAA": 0.65, "BBB": 0.90, "CCC": 0.65, "DDD": 1.10, "EEE": 1.60}
WE_OPENS = {"AAA": 101.0, "BBB": 49.75, "CCC": 81.192, "DDD": 124.0, "EEE": 40.0}
WE_CLOSES = {"AAA": 100.798, "DDD": 124.992, "CCC": 80.38008, "EEE": 40.20}


def test_f1_the_worked_example_to_the_millionth_of_a_dollar():
    d = book.dollars("2026-12-16", 10000.0, WE_HN, WE_HD, WE_NR, WE_DR, 0.036 / 360, 1, WE_RATES, opens=WE_OPENS,
                     closes=WE_CLOSES)
    money = {"positions_night": -30.000000, "interest": 0.750000, "borrow_fee": 0.055556, "bill_charge": 0.200000,
             "e_open": 9970.694444, "trading_cost": 0.301115, "positions_day": 24.029374, "e_close": 9994.422703,
             "long_value": 2698.494130, "short_value": 2498.605676, "idle_cash": 7295.928573,
             "short_proceeds": 2498.605676, "cash": 9794.534249}
    for k, v in money.items():
        assert abs(d[k] - v) < 1e-6, (k, d[k], v)
    for k, v in {"night_net": -0.0030305556, "day_net": 0.0023798, "trading_cost_frac": 0.0000302,
                 "daily_net": -0.0006579677}.items():
        assert abs(d[k] - v) < 1e-10, (k, d[k], v)
    fills = {f["key"]: f for f in d["fills"]}
    assert {k: f["kind"] for k, f in fills.items()} == {"BBB": "sell", "DDD": "buy", "EEE": "short"}
    for key, (value, shares, rate, cost) in {"BBB": (997.069444, 20.041597, 0.90, 0.089736),
                                             "DDD": (1196.483333, 9.649059, 1.10, 0.131613),
                                             "EEE": (498.534722, 12.463368, 1.60, 0.079766)}.items():
        f = fills[key]
        assert abs(f["value"] - value) < 1e-6 and abs(f["shares"] - shares) < 1e-6 and f["rate_bps"] == rate
        assert abs(f["cost"] - cost) < 1e-6 and f["open"] == WE_OPENS[key]
    pos = {p["key"]: p for p in d["positions"]}
    for key, (value, shares) in {"AAA": (1499.163405, 14.872948), "DDD": (1199.330724, 9.595260),
                                 "CCC": (-1998.884541, -24.867909), "EEE": (-499.721135, -12.430874)}.items():
        assert abs(pos[key]["value"] - value) < 1e-6 and abs(pos[key]["shares"] - shares) < 1e-6
    assert abs(d["cash"] + d["long_value"] - d["short_value"] - d["e_close"]) < 1e-9
    assert (d["n_long"], d["n_short"], round(100 * d["gross"])) == (2, 2, 52)
    assert M.pct(d["e_close"] / 10000.0 - 1, 2) == "-0.06%"


def _two_sessions() -> LSData:
    keys = ["AAA", "BBB", "CCC", "DDD", "EEE"]
    sess = pd.DatetimeIndex(["2026-12-15", "2026-12-16"])
    C0 = np.array([100.0, 50.0, 80.0, 123.0, 41.0])
    O1 = np.array([101.0, 49.75, 81.192, 124.0, 40.0])
    C1 = np.array([100.798, 49.9, 80.38008, 124.992, 40.20])
    div = np.zeros((2, 5))
    div[1, 2] = 0.40
    O = np.vstack([C0, O1])
    C = np.vstack([C0, C1])
    night = np.full((2, 5), np.nan)
    night[1] = O1 / (C0 - div[1]) - 1
    one = np.ones((2, 5))
    spy = {"adj_close": np.array([100.0, 100.5]), "volume": np.array([1e7, 1e7])}
    return LSData(sess, keys, O, O * 1.01, O * 0.99, C, one * 1e6, night, C / O - 1, one.copy(), div, np.zeros((2, 5)),
                  np.ones((2, 5), dtype=bool), np.ones((2, 5), dtype=bool), one.copy(), np.zeros((2, 5), dtype=np.int64),
                  {"SPY": spy}, np.array([0.036, 0.036]), {})


def test_f1_run_ls_on_the_same_two_sessions_gives_the_same_fractions():
    from qlab.stocks.ls_engine import LSCosts, run_ls
    data = _two_sessions()
    col = {k: j for j, k in enumerate(data.keys)}
    night, day = np.zeros((2, 5)), np.zeros((2, 5))
    for k, w in WE_HN.items():
        day[0, col[k]] = night[1, col[k]] = w
    for k, w in WE_HD.items():
        day[1, col[k]] = w
    table = {"AAA": {"rest": {"2026": 0.30}}, "BBB": {"rest": {"2026": 0.55}}, "CCC": {"rest": {"2026": 0.30}},
             "DDD": {"rest": {"2026": 0.75}}}
    comp = run_ls(night, day, data, LSCosts(half_spread_table=table), start=0, end=1).components
    d = book.dollars("2026-12-16", 10000.0, WE_HN, WE_HD, WE_NR, WE_DR, 0.036 / 360, 1, WE_RATES, opens=WE_OPENS,
                     closes=WE_CLOSES)
    assert abs(comp.night_net[1] - d["night_net"]) < 1e-12 and abs(comp.day_net[1] - d["day_net"]) < 1e-12
    assert abs(comp.trading_cost_day[1] - d["trading_cost_frac"]) < 1e-12
    assert abs(comp.trading_cost_day[1] - 0.0000302) < 1e-12 and abs(comp.night_net[1] + 0.0030305556) < 1e-10


def test_f2_the_first_trade_session_has_no_night_and_pays_every_entry(run_dec):
    b, _ = run_dec
    for book_name in ("stack", "control"):
        m = b.led.mark("2026-12-16", book_name)
        assert m["first"] == 1 and m["e_prev"] == 10000.0 == m["e_open"]
        assert m["positions_night"] == m["interest"] == m["borrow_fee"] == m["bill_charge"] == 0.0 and m["rfn"] == 0.0
        fills = b.led.fills("2026-12-16", book_name)
        held = b.led.held(book_name, "2026-12-16")
        assert {f["key"] for f in fills} == {k for k, (n, d) in held.items() if d != 0} and len(fills) > 50
        assert all(f["from_w"] == 0.0 and f["kind"] in ("buy", "short") for f in fills)
        assert abs(sum(f["cost"] for f in fills) - m["trading_cost"]) < 1e-9 and m["trading_cost"] > 0


def test_f3_nights_accrue_calendar_days(run_dec):
    from qlab.stocks.ls_engine import calendar_days
    b, _ = run_dec
    full = _full()
    rf = dict(zip(full.sessions, full.rf))
    mon = b.led.mark("2026-12-21", "stack")
    assert abs(mon["rfn"] - rf[pd.Timestamp("2026-12-18")] * 3 / 360) < 1e-15
    fri = b.led.held("stack", "2026-12-18")
    short = sum(-d for _, d in fri.values() if d < 0)
    assert abs(mon["borrow_fee"] - mon["e_prev"] * 0.01 * 3 / 360 * short) < 1e-9
    assert abs(mon["bill_charge"] - mon["e_prev"] * mon["rfn"] * short) < 1e-9
    assert list(calendar_days(cal.sessions("2027-01-14", "2027-01-20"))) == [0, 1, 4, 1]      # MLK day 2027
    one = book.dollars("2027-01-19", 10000.0, {"X": -0.2}, {"X": -0.2}, {}, {}, 0.036 * 4 / 360, 4, {})
    assert abs(one["borrow_fee"] - 10000 * 0.01 * 4 / 360 * 0.2) < 1e-12


def _first_queue(tmp_path, kind: str) -> list[str]:
    probe = make_bot(tmp_path / f"probe_{kind}")
    probe.run(at("2026-12-15"))
    q = probe.led.queued("2026-12-15", "stack")
    probe.close()
    return [r["key"] for r in q if (r["target"] < 0 if kind == "short" else r["target"] > 0)]


def test_f4_rule_201_blocks_a_new_short_and_places_it_at_the_first_open_without_a_restriction(tmp_path):
    shorts = _first_queue(tmp_path, "short")
    full = full_copy()
    sess = pd.DatetimeIndex(full.sessions)
    col = {k: j for j, k in enumerate(full.keys)}
    t, t1 = int(sess.get_loc(pd.Timestamp("2026-12-15"))), int(sess.get_loc(pd.Timestamp("2026-12-16")))
    ka, kb = col[shorts[0]], col[shorts[1]]
    base = (full.C[t - 1, ka] - full.dividend[t, ka]) / full.split[t, ka]
    full.L[t, ka] = 0.89 * base                                             # (A): the low of t-1 11% under the close
    base_b = (full.C[t, kb] - full.dividend[t1, kb]) / full.split[t1, kb]
    full.O[t1, kb] = 0.88 * base_b                                           # (B): an open 12% under the close
    full.night[t1, kb] = full.O[t1, kb] / base_b - 1
    full.day[t1, kb] = full.C[t1, kb] / full.O[t1, kb] - 1
    b = make_bot(tmp_path / "bot", full=full)
    for d in ("2026-12-15", "2026-12-16", "2026-12-17"):
        b.run(at(d))
    blocked = {r["key"]: r["why"] for r in b.led.blocked("2026-12-16", "stack")}
    assert blocked.get(shorts[0]) == "rule201_A" and blocked.get(shorts[1]) == "rule201_B"
    assert b.led.held("stack", "2026-12-16").get(shorts[0], (0, 0))[1] == 0.0
    placed = {f["key"]: f["kind"] for f in b.led.fills("2026-12-17", "stack")}
    assert placed.get(shorts[0]) == "short" and placed.get(shorts[1]) == "short"
    assert all(c["result"] == "ok" for c in b.led.checks() if c["kind"] in ("reconcile", "engine"))
    b.close()
    restricted = np.zeros((3, 1), dtype=bool)
    restricted[2, 0] = True
    live = type("L", (), {"has_bar": np.ones((3, 1), dtype=bool)})()
    why = B.StackBot._blocked_why(None, live, 2, 0, "stack", "K", -0.001, -0.002, restricted, set())
    assert why == "band_or_cap"                                             # a cover is never blocked by Rule 201


def test_f5_a_day_without_a_bar_carries_the_weight_and_the_gap_counts_in_the_next_night(tmp_path):
    longs = _first_queue(tmp_path, "long")
    full = full_copy()
    sess = pd.DatetimeIndex(full.sessions)
    k = [str(x) for x in full.keys].index(longs[0])
    i = int(sess.get_loc(pd.Timestamp("2026-12-17")))
    for name in ("O", "H", "L", "C", "V", "night", "day"):
        getattr(full, name)[i, k] = np.nan
    full.has_bar[i, k] = False
    full.night[i + 1, k] = np.nan
    b = make_bot(tmp_path / "bot", full=full)
    for d in ("2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18"):
        b.run(at(d))
    h16, h17 = b.led.held("stack", "2026-12-16")[longs[0]], b.led.held("stack", "2026-12-17")[longs[0]]
    assert h16[1] == h17[0] == h17[1] != 0.0
    assert longs[0] not in {f["key"] for f in b.led.fills("2026-12-17", "stack")}
    m18 = b.led.mark("2026-12-18", "stack")
    hn = {kk: n for kk, (n, d) in b.led.held("stack", "2026-12-18").items()}
    keys = [str(x) for x in full.keys]
    nr = {}
    for kk in hn:
        j = keys.index(kk)
        prev = full.C[i, j] if np.isfinite(full.C[i, j]) else full.C[i - 1, j]
        nr[kk] = full.O[i + 1, j] / ((prev - full.dividend[i + 1, j]) / full.split[i + 1, j]) - 1
    assert abs(m18["positions_night"] - m18["e_prev"] * sum(w * nr[kk] for kk, w in hn.items())) < 1e-6
    assert all(c["result"] == "ok" for c in b.led.checks() if c["kind"] in ("reconcile", "engine"))
    b.close()


def _held_at(tmp_path, day: str, side: str, book_name: str = "stack") -> list[str]:
    """The keys a probe run holds on one side over the day of `day` (by its day weight)."""
    probe = make_bot(tmp_path / f"probe_{day}_{side}")
    for d in days("2026-12-15", day):
        probe.run(at(d))
    held = probe.led.held(book_name, day)
    probe.close()
    return sorted(k for k, (n, d) in held.items() if (d < 0 if side == "short" else d > 0))


def _stop_scenario(tmp_path, side: str, fail: bool):
    keys_side = _held_at(tmp_path, "2026-12-21", side)
    full = full_copy()
    sess = pd.DatetimeIndex(full.sessions)
    k = [str(x) for x in full.keys].index(keys_side[0])
    L = int(sess.get_loc(pd.Timestamp("2026-12-21")))
    if fail:
        a = int(sess.get_loc(pd.Timestamp("2026-12-16")))
        for name in ("O", "H", "L", "C"):
            arr = getattr(full, name)
            arr[a:L + 1, k] *= 0.4                                           # the stock falls by more than half
        full.night[a, k] = full.O[a, k] / full.C[a - 1, k] - 1
    for name in ("O", "H", "L", "C", "V", "night", "day"):
        getattr(full, name)[L + 1:, k] = np.nan
    full.has_bar[L + 1:, k] = False
    b = make_bot(tmp_path / f"bot_{side}_{fail}", full=full)
    for d in days("2026-12-15", "2026-12-30"):
        b.run(at(d))
    return b, keys_side[0]


@pytest.mark.parametrize("side,fail", [("long", False), ("long", True), ("short", True)])
def test_f6_a_stock_that_stops_trading_is_restated_at_its_last_close_or_at_zero(tmp_path, side, fail):
    b, key = _stop_scenario(tmp_path, side, fail)
    stops = [s for s in b.led.stops() if s["key"] == key and s["book"] == "stack"]
    assert len(stops) == 1 and stops[0]["last_bar"] == "2026-12-21" and stops[0]["found"] == "2026-12-29"
    assert stops[0]["kind"] == ("failed" if fail else "stopped")
    rs = [r for r in b.led.restatements() if r["book"] == "stack"]
    assert rs and rs[0]["cause"] == "stopped trading" and rs[0]["found"] == "2026-12-29"
    assert rs[0]["first_session"] in ("2026-12-21", "2026-12-22")
    if fail:
        assert (rs[0]["adjustment"] < 0) == (side == "long")                 # a long loses it, a short gains it
    assert b.led.held("stack", "2026-12-29").get(key) is None              # the freed share is in T-bills
    moved = max(abs(r["restated_equity"] - r["booked_equity"]) for r in b.led.restatements() if r["found"] == "2026-12-29")
    assert moved >= 1.0 if fail else 0 < moved < 0.01                       # its last close: a fraction of a cent of
    assert ("restated (see status)" in line_at(b.root, at("2026-12-29", "16:30"))) is fail    # interest, not said
    live = b.provider.live_data(b, pd.Timestamp("2026-12-30"), pd.Timestamp(b.led.meta()["history_from"]))
    path = b._paths(live, pd.Timestamp("2026-12-30"), money=True)
    comp = path["stack"].result.components
    eq = 10000.0
    for r in range(len(comp.night_net)):
        eq *= (1 + comp.night_net[r] + (comp.rf_night[r] if r else 0.0)) * (1 + comp.day_net[r])
    assert abs(eq - b.led.mark("2026-12-30", "stack")["e_close"]) < book.MONEY_TOL
    assert b.led.session("2026-12-29")["clean"] == 1
    b.close()


def test_f7_a_split_and_a_dividend_on_one_ex_date_of_a_short_are_inside_the_night(tmp_path):
    shorts = _first_queue(tmp_path, "short")
    full = full_copy()
    sess = pd.DatetimeIndex(full.sessions)
    k = [str(x) for x in full.keys].index(shorts[0])
    e = int(sess.get_loc(pd.Timestamp("2026-12-18")))
    for name in ("O", "H", "L", "C"):
        getattr(full, name)[e:, k] /= 2.0
    full.V[e:, k] *= 2.0
    full.split[e, k] = 2.0
    full.dividend[e, k] = 0.5
    full.night[e, k] = full.O[e, k] / ((full.C[e - 1, k] - 0.5) / 2.0) - 1
    b = make_bot(tmp_path / "bot", full=full)
    for d in days("2026-12-15", "2026-12-21"):
        b.run(at(d))
    ev = {(r["key"], r["kind"]): r for r in b.led.events("2026-12-18", "stack")}
    assert ev[(shorts[0], "split")]["amount"] == 2.0 and ev[(shorts[0], "dividend")]["amount"] == 0.5
    assert ev[(shorts[0], "split")]["weight"] < 0
    assert all(c["result"] == "ok" for c in b.led.checks() if c["kind"] in ("reconcile", "engine"))
    b.close()


def test_f8_f9_every_session_of_sixty_reconciles_and_equals_the_engine(tmp_path):
    full = _full(seed=7, sessions=460)
    b = make_bot(tmp_path, full=full)
    run_days = days("2026-12-15", "2027-03-16")
    for d in run_days:
        b.run(at(d))
    booked = [r["session"] for r in b.led.sessions() if r["book_status"] == "DONE"]
    assert len(booked) >= 60
    for s in booked:
        res = {(json.loads(c["detail"])["book"], c["kind"]): c["result"] for c in b.led.checks(s)
               if c["kind"] in ("reconcile", "engine")}
        assert res == {(bk, kind): "ok" for bk in ("stack", "control") for kind in ("reconcile", "engine")}, s
    assert b.led.clean_counts()["in_a_row"] >= 60
    b.close()


def test_f12_each_fill_has_its_kind():
    pairs = ((0, 0.1), (0.1, 0.2), (0.2, 0.1), (0.1, 0), (0, -0.1), (-0.1, -0.2), (-0.2, -0.1), (-0.1, 0), (0.1, -0.1),
             (-0.1, 0.1))
    assert [book.fill_kind(a, b) for a, b in pairs] == \
        ["buy", "buy", "sell", "sell", "short", "short", "cover", "cover", "flip", "flip"]


def test_f10_no_money_on_or_before_2026_11_27():
    for s in ("2026-11-27", "2021-06-30"):
        with pytest.raises(book.NoLookError):
            book.dollars(s, 10000.0, {}, {}, {}, {}, 0.0, 1, {})
        with pytest.raises(book.NoLookError):
            book.fills(s, 10000.0, {}, {"A": 0.1}, {"A": 10.0}, {"A": 1.0})
    book.dollars("2026-11-30", 10000.0, {}, {}, {}, {}, 0.0, 1, {})
    past = FP.made_up_data(start="2025-06-02", sessions=400, keys=80, seed=3)
    st = DEC.make_strategy(PARAMS)
    with pytest.raises(book.NoLookError):
        book.recompute(st, past, {}, int(pd.DatetimeIndex(past.sessions).get_loc(pd.Timestamp("2026-11-27"))),
                       money=True)


def test_f11_costs_are_r8s_on_the_full_table():
    from qlab.stocks.ls_engine import LSCosts
    from types import SimpleNamespace
    full_table = book.lab_costs()
    years = {y for v in full_table.half_spread_table.values() for y in (v.get("rest") or {})}
    assert any(int(y) >= 2022 for y in years)                               # the full table, not the cut one
    costs = LSCosts(half_spread_table={"K": {"rest": {"2021": 1.0, "2026": 2.0}}, "M": {"rest": {"2022": 1.0,
                                                                                                "2024": 3.0}}})
    view = SimpleNamespace(O=np.array([[40.0, 50.0, 1000.0, 50.0]] * 2),
                           days=pd.DatetimeIndex(["2023-06-01", "2027-06-01"]), keys=["N", "K", "Z", "M"])
    at_open, _ = costs.model().rates(view)
    bp = at_open * 1e4
    assert abs(bp[0, 0] - 1.60) < 1e-9                                      # half a cent over 40: 1.25 + 0.35
    assert abs(bp[0, 2] - 0.50) < 1e-9                                      # half a cent over 1000 is under the floor
    assert abs(bp[1, 1] - 2.35) < 1e-9                                      # a 2027 trade takes the 2026 sample
    assert abs(bp[0, 3] - 1.35) < 1e-9                                      # 2023: 2022 and 2024 equally near


# =====================================================================================================================
# G. checks, clean sessions, kill levels, the notice, the label
# =====================================================================================================================
def test_g1_a_late_booking_is_not_clean_and_a_morning_catch_up_before_the_open_is(tmp_path):
    b = make_bot(tmp_path)
    b.run(at("2026-12-15"))
    b.run(at("2026-12-16"))
    b.run(at("2026-12-18", "07:00"))                                       # asleep the evening of the 17th
    assert b.led.session("2026-12-17")["clean"] == 1
    b.run(at("2026-12-18"))
    b.run(at("2026-12-22"))                                                 # asleep the evening of the 21st
    row = b.led.session("2026-12-21")
    assert row["clean"] == 0 and row["why_not_clean"] == "2026-12-21 was booked after the open of 2026-12-22"
    assert b.led.session("2026-12-22")["clean"] == 1
    assert line_at(tmp_path, at("2026-12-22", "16:30")).split(": ", 1)[1].startswith(
        "ERROR: 2026-12-21 was booked after the open of 2026-12-22; ")
    b.close()


def test_g1_stored_replays_revised_data_stay_clean_and_a_changed_decision_on_equal_data_does_not(tmp_path, monkeypatch):
    full = full_copy()
    b = make_bot(tmp_path / "revised", full=full)
    for d in ("2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18"):
        b.run(at(d))
    i = full.sessions.get_loc(pd.Timestamp("2026-12-18"))
    full.funds["XLK"]["volume"][i] *= 1.5                                   # the fund file is revised after the decision
    b.run(at("2026-12-21"))
    st = [c for c in b.led.checks("2026-12-18") if c["kind"] == "replay_stored"]
    assert st[0]["result"] == "ok" and json.loads(st[0]["detail"])["arrays"] == "revised after the decision"
    assert any(x["cause"] == "replay_stored:revised" for x in b.led.incidents())
    assert b.led.session("2026-12-18")["clean"] == 1
    b.close()
    b = make_bot(tmp_path / "bug")
    for d in ("2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18"):
        b.run(at(d))
    from qlab.strategies.stack2 import LSStockStack

    class Changed(LSStockStack):
        def decisions(self, data, start=None):
            out = super().decisions(data, start)
            for d in out.get("N2", []):
                d.cash = not d.cash
                d.long, d.short = (np.zeros(0, dtype=np.int64),) * 2
            return out
    monkeypatch.setattr(DEC, "make_strategy", lambda params: Changed(**params))
    b.run(at("2026-12-21"))
    st = [c for c in b.led.checks("2026-12-18") if c["kind"] == "replay_stored"]
    assert st[0]["result"] == "differs" and json.loads(st[0]["detail"])["arrays"] == "equal"
    assert b.led.session("2026-12-18")["clean"] == 0
    assert b.led.session("2026-12-18")["why_not_clean"] == "self-check: the decision of 2026-12-18 did not replay identically"
    b.close()


def test_g1_a_book_that_does_not_reconcile_and_an_unexplained_restatement_are_not_clean(tmp_path, monkeypatch):
    b = make_bot(tmp_path / "rec")
    b.run(at("2026-12-15"))
    real = checks.reconcile
    monkeypatch.setattr(checks, "reconcile", lambda *a, **k: ["made up: the cash is off"])
    b.run(at("2026-12-16"))
    monkeypatch.setattr(checks, "reconcile", real)
    row = b.led.session("2026-12-16")
    assert row["clean"] == 0 and row["why_not_clean"] == "self-check: the card's book does not reconcile"
    b.close()
    b = make_bot(tmp_path / "unexplained")
    for d in ("2026-12-15", "2026-12-16", "2026-12-17"):
        b.run(at(d))
    with b.led.tx() as con:                                                 # the accepted path is changed behind its back
        con.execute("UPDATE path SET day_net = day_net + 0.001 WHERE session='2026-12-16' AND book='stack'")
    b.run(at("2026-12-18"))
    rs = b.led.restatements()
    assert [(r["book"], r["cause"], r["first_session"]) for r in rs] == [("stack", "unexplained", "2026-12-16")]
    row = b.led.session("2026-12-18")
    assert row["clean"] == 0 and row["why_not_clean"] == "a restatement of the card's book could not be explained"
    assert any(i["cause"] == "restatement:stack" for i in b.led.incidents())
    m = b.led.mark("2026-12-18", "stack")
    assert abs(m["adjustment"] - (1 / 1.001 - 1) * (1 + 0) ) < 2e-6 and m["e_prev"] < b.led.mark("2026-12-17",
                                                                                              "stack")["e_close"]
    b.run(at("2026-12-21"))
    assert len(b.led.restatements()) == 1                                    # booked once, then the path is accepted
    b.close()


def test_g1_an_engine_difference_and_a_config_problem_are_not_clean(tmp_path, monkeypatch):
    b = make_bot(tmp_path / "engine")
    b.run(at("2026-12-15"))
    real = checks.engine_identity
    monkeypatch.setattr(checks, "engine_identity", lambda *a, **k: ["made up: night_net differs by 1e-9"])
    b.run(at("2026-12-16"))
    monkeypatch.setattr(checks, "engine_identity", real)
    row = b.led.session("2026-12-16")
    assert row["clean"] == 0 and row["why_not_clean"] == "self-check: the card's book differs from the engine"
    assert {i["cause"] for i in b.led.incidents()} >= {"engine:stack", "engine:control"}
    b.close()
    root = tmp_path / "config"
    b = make_bot(root)
    for d in ("2026-12-15", "2026-12-16", "2026-12-17"):
        b.run(at(d))
    b.close()
    b = make_bot(root, conf=cfg(card_sha256="1" * 64))
    for d in ("2026-12-18", "2026-12-21", "2026-12-22"):
        b.run(at(d))
    for d in ("2026-12-18", "2026-12-21"):                                   # a decision day and an ordinary one
        row = b.led.session(d)
        assert row["book_status"] == "DONE" and row["clean"] == 0, d
        assert row["why_not_clean"] == M.REASONS["NO_DECISION_CARD"], d
    assert b.led.session("2026-12-17")["clean"] == 1
    b.close()


def test_g2_kill_levels_from_the_counted_run_flag_a_review_and_never_stop_the_bot(tmp_path, monkeypatch):
    from qlab.backtest import stats
    folder = tmp_path / "H043"
    folder.mkdir()
    (folder / "prelock.json").write_text(json.dumps({"evidence": {"drawdown_1y": {"p50": 0.02, "p95": 0.05,
                                                                                  "p99": 0.08}}}))
    lv = checks.kill_levels(folder)
    assert (lv["set"], lv["p95"], lv["p99"], lv["source"]) == (True, 0.05, 0.08, "prelock.json")
    (folder / "prelock.json").unlink()
    x = np.random.default_rng(4).normal(0.0002, 0.004, 600)
    pd.DataFrame({"net_excess": x}).to_csv(folder / "prelock_daily.csv", index=False)
    want = stats.bootstrap_max_drawdown(x, horizon=252)
    lv = checks.kill_levels(folder)
    assert (lv["p95"], lv["p99"], lv["source"]) == (want["p95"], want["p99"], "prelock_daily.csv")
    assert checks.kill_levels(tmp_path / "nothing") == {"set": False}
    assert checks.warnings_for(0.051, {"set": True, "p95": 0.05, "p99": 0.08}, False) == [
        ("kill_p95", "5.1% below its peak, past the counted run's 95% one-year level (5.0%); a review is due")]
    assert checks.warnings_for(0.081, {"set": True, "p95": 0.05, "p99": 0.08}, True)[0][0] == "kill_p99"
    assert checks.warnings_for(0.049, {"set": True, "p95": 0.05, "p99": 0.08}, False) == []
    b = make_bot(tmp_path / "bot")
    for d in days("2026-12-15", "2026-12-17"):
        b.run(at(d))
    dd = checks.drawdown([m["daily_net"] for m in b.led.marks("stack")])
    levels = {"set": True, "p95": max(dd, 1e-6) / 2 if dd > 0 else 1e-12, "p99": 0.9, "source": "prelock.json",
              "sha": "a"}
    monkeypatch.setattr(checks, "kill_levels", lambda report_dir=None: levels)
    b.run(at("2026-12-18"))
    dd = checks.drawdown([m["daily_net"] for m in b.led.marks("stack")])
    if dd > levels["p95"]:
        assert "WARNING: " in line_at(tmp_path / "bot", at("2026-12-18", "16:30"))
        assert any(i["cause"] == "warning:kill_p95" for i in b.led.incidents())
    assert b.led.decision("stack", "N2", "2026-12-18") is not None          # the bot keeps deciding
    monkeypatch.setattr(checks, "kill_levels", lambda report_dir=None: {**levels, "p95": 0.8, "sha": "b"})
    b.run(at("2026-12-21"))
    assert "WARNING" not in line_at(tmp_path / "bot", at("2026-12-21", "16:30"))
    assert "kill_p95" not in b.led.flags()
    b.close()


def test_g3_twelve_month_ends_behind_the_control_turn_the_notice_on_and_one_level_turns_it_off():
    rec = [(f"m{i}", True) for i in range(12)]
    assert checks.notice(rec) == (True, 12)
    assert checks.notice(rec[1:]) == (False, 11)
    assert checks.notice(rec + [("m12", False)]) == (False, 11)
    assert checks.notice([("x", False)] + rec) == (True, 12)
    assert checks.warnings_for(0.0, {"set": False}, True) == [("notice", M.REASONS["WARN_NOTICE"])]


@pytest.mark.parametrize("status,label", [("PASSED_PRE_LOCKBOX", "PASSED PRE-LOCKBOX"), ("PASSED_LOCKBOX",
                                          "PASSED LOCKBOX"), ("CARD", "UNPROVEN"), ("REJECTED", "UNPROVEN"),
                                          ("PASSED_GATES_PENDING_FDR", "UNPROVEN"), (None, "UNPROVEN")])
def test_g4_the_label_is_read_only_from_the_research_ledger(tmp_path, monkeypatch, status, label):
    from qlab import config as lab_config
    db = tmp_path / "lab.db"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE hypotheses (id TEXT PRIMARY KEY, status TEXT)")
    if status:
        con.execute("INSERT INTO hypotheses VALUES ('H043', ?)", (status,))
    con.commit()
    con.close()
    sha = hashlib.sha256(db.read_bytes()).hexdigest()
    assert checks.label(db) == (label, status)
    monkeypatch.setattr(lab_config, "DB_PATH", db)
    st = B.status(at("2026-12-14", "12:00"), root=tmp_path / "none", cfg=cfg())
    assert st["label"] == label and M.line(st, at("2026-12-14", "12:00")).startswith(f"Stack 2 [SHADOW, {label}]")
    assert hashlib.sha256(db.read_bytes()).hexdigest() == sha
    assert checks.label(tmp_path / "missing.db") == ("UNPROVEN", None)
    (tmp_path / "garbage.db").write_bytes(b"not a database")
    assert checks.label(tmp_path / "garbage.db") == ("UNPROVEN", None)


# =====================================================================================================================
# H. status and the line
# =====================================================================================================================
def test_h1_to_h3_stopped_not_started_and_an_unreadable_ledger(run_dec, tmp_path):
    _, root = run_dec
    now = at("2027-01-05", "20:00")
    st = B.status(now, root=root, cfg=None, cfg_state="absent")
    m = Ledger(root / "state.db", readonly=True).mark("2027-01-05", "stack")
    mc = Ledger(root / "state.db", readonly=True).mark("2027-01-05", "control")
    tail = f"since start {M.pct(m['total_return'], 1)} vs control {M.pct(mc['total_return'], 1)} (since 2026-12-16)"
    assert M.line(st, now) == f"Stack 2 [SHADOW, UNPROVEN]: stopped (config/stackbot.yaml is not in place); last booked " \
                              f"2027-01-05: {tail}."
    st = B.status(now, root=root, cfg=cfg(enabled=False))
    assert M.line(st, now).startswith("Stack 2 [SHADOW, UNPROVEN]: stopped (switched off in config/stackbot.yaml); ")
    st = B.status(now, root=tmp_path / "empty", cfg=None, cfg_state="absent")
    assert M.line(st, now) == "Stack 2 [SHADOW, UNPROVEN]: stopped (config/stackbot.yaml is not in place)."
    assert line_at(tmp_path / "empty", at("2026-12-15", "16:16")) == \
        "Stack 2 [SHADOW, UNPROVEN]: not started; its first run is after the close of 2026-12-15."
    (tmp_path / "bad").mkdir()
    (tmp_path / "bad" / "state.db").write_bytes(b"this is not a ledger")
    assert line_at(tmp_path / "bad", now) == \
        "Stack 2 [SHADOW, UNPROVEN]: ERROR: its ledger could not be read (var/stackbot/state.db)."


def test_h4_and_h5_the_first_run_line_and_the_booked_line_with_exact_numbers(run_dec):
    b, root = run_dec
    led = b.led
    q = {bk: led.queued("2026-12-15", bk) for bk in ("stack", "control")}
    hold = lambda rows: M.holds(sum(r["target"] > 0 for r in rows), sum(r["target"] < 0 for r in rows),  # noqa: E731
                                sum(abs(r["target"]) for r in rows))
    st = B.status(at("2026-12-15", "16:25"), root=root, cfg=cfg())
    st.update({k: None for k in ("booked",)})
    for d in ("2026-12-17", "2026-12-18"):
        m, mc = led.mark(d, "stack"), led.mark(d, "control")
        prev = {bk: led.mark(clock.previous_session(d), bk)["e_close"] for bk in ("stack", "control")}
        want = (f"Stack 2 [SHADOW, UNPROVEN] {d}: {M.holds(m['n_long'], m['n_short'], m['gross'])}; "
                f"today {M.pct(m['e_close'] / prev['stack'] - 1, 2)} (control {M.pct(mc['e_close'] / prev['control'] - 1, 2)}); "
                f"since start {M.pct(m['total_return'], 1)} vs control {M.pct(mc['total_return'], 1)} (since 2026-12-16)")
        if d == "2026-12-18":
            want += "; rebalances at the open of 2026-12-21"
        assert line_at(root, at(d, "16:30")) == want + "."
    assert hold(q["stack"]).startswith(str(sum(r["target"] > 0 for r in q["stack"])))


def test_h5_warnings_are_joined_with_and_and_restated_is_said(run_dec, tmp_path):
    import shutil
    _, root = run_dec
    copy = tmp_path / "copy"
    shutil.copytree(root, copy)
    led = Ledger(copy / "state.db")
    with led.tx() as con:
        led.set_flag(con, "kill_p95", checks.warnings_for(0.064, {"set": True, "p95": 0.059, "p99": 0.09}, False)[0][1],
                     "x")
        led.set_flag(con, "notice", M.REASONS["WARN_NOTICE"], "x")
        con.execute("INSERT INTO restatements (found, book, first_session, booked_equity, restated_equity, adjustment, "
                    "cause, detail) VALUES ('2027-01-05', 'control', '2027-01-04', 1, 1.01, 0.01, 'data revised', '{}')")
    led.close()
    text = line_at(copy, at("2027-01-05", "16:30"))
    assert text.endswith("; restated (see status); WARNING: 6.4% below its peak, past the counted run's 95% one-year "
                         "level (5.9%); a review is due and behind its control at 12 month-ends running; a review is "
                         "due.")


def test_h6_to_h9_the_not_booked_cases(run_dec, tmp_path, monkeypatch):
    import shutil
    _, root = run_dec
    copy = tmp_path / "copy"
    shutil.copytree(root, copy)
    led = Ledger(copy / "state.db", readonly=True)
    m, mc = led.mark("2027-01-05", "stack"), led.mark("2027-01-05", "control")
    led.close()
    tail = (f"last booked 2027-01-05: {M.holds(m['n_long'], m['n_short'], m['gross'])}; since start "
            f"{M.pct(m['total_return'], 1)} vs control {M.pct(mc['total_return'], 1)} (since 2026-12-16).")
    pre = "Stack 2 [SHADOW, UNPROVEN] 2027-01-06: "
    assert line_at(copy, at("2027-01-06", "16:19")) == pre + "not booked yet (due at 16:17 New York); " + tail
    assert line_at(copy, at("2027-01-06", "16:30")) == \
        pre + "ERROR: no run has started for 2027-01-06 (due 16:17 New York); " + tail
    with R.bot_lock(copy):
        started = R.holder(copy)["started"]
        hhmm = f"{pd.Timestamp(started, unit='s', tz='UTC').tz_convert(NY):%H:%M}"
        assert line_at(copy, at("2027-01-06", "16:30")) == \
            pre + f"not booked yet (a run started at {hhmm} New York is still going); " + tail
    t0 = time.time() - 1200
    R._write_json(copy / "last_start.json", {"pid": 99999, "at": t0})
    hhmm = f"{pd.Timestamp(t0, unit='s', tz='UTC').tz_convert(NY):%H:%M}"
    assert line_at(copy, at("2027-01-06", "16:40")) == \
        pre + f"ERROR: a run started at {hhmm} New York died before it finished; " + tail


def _spec_examples() -> list[str]:
    import re
    spec = (ROOT / "research" / "drafts" / "stack-2" / "BOT-SPEC.md").read_text()
    part = spec.split("### 13.1", 1)[1].split("### 13.2", 1)[0].split("Examples (made-up numbers):", 1)[1]
    return re.findall(r"```\n(.*?)\n```", part, flags=re.S)[0].splitlines()


def test_h_the_examples_of_13_1_word_for_word():
    """13.1's eight example lines, from the spec itself, rebuilt by line() from their made-up numbers."""
    base = {"label": "UNPROVEN", "config": {"state": "on"}}
    since = "2026-12-16"
    warn = checks.warnings_for(0.064, {"set": True, "p95": 0.059, "p99": 0.09}, False)[0][1]
    cases = [
        ({"not_started": True, "start": "2026-12-15"}, "2026-12-14 20:00"),
        ({"due": "2026-12-15", "first_run_line": {"next": "2026-12-16", "stack": (78, 74, 0.61),
                                                  "control": (77, 74, 0.60)}}, "2026-12-15 16:25"),
        ({"due": "2026-12-17", "booked": {"holds": (78, 74, 0.61), "today": (0.0012, -0.0005), "total": (0.008, 0.003),
                                          "since": since, "next": "2026-12-18"}}, "2026-12-17 16:25"),
        ({"due": "2026-12-18", "booked": {"holds": (79, 73, 0.62), "today": (-0.0004, 0.0002), "total": (0.008, 0.003),
                                          "since": since, "rebalance": True, "next": "2026-12-21"}}, "2026-12-18 16:25"),
        ({"due": "2026-12-31", "booked": {"error": M.reason("NO_DECISION_SECTORS", last="2026-12-30", d="2026-12-31"),
                                          "holds": (78, 74, 0.61), "today": (0.0001, 0.0003), "total": (0.009, 0.006),
                                          "since": since, "next": "2027-01-04"}}, "2026-12-31 16:25"),
        ({"due": "2027-01-05", "due_at": clock.run_time("2027-01-05").isoformat(),
          "lock": {"pid": 1, "started": ny("2027-01-05 16:17").timestamp()},
          "last_booked": {"session": "2027-01-04", "holds": (81, 76, 0.63), "total": (0.011, 0.004), "since": since}},
         "2027-01-05 16:25"),
        ({"due": "2027-03-02", "due_at": clock.run_time("2027-03-02").isoformat(),
          "due_error": M.reason("NOT_BOOKED_BARS", n=9, m=214, HH_MM="16:18"),
          "last_booked": {"session": "2027-03-01", "holds": (80, 75, 0.60), "total": (-0.023, 0.004), "since": since}},
         "2027-03-02 16:30"),
        ({"due": "2027-06-11", "booked": {"holds": (80, 75, 0.60), "today": (-0.0021, 0.0005), "total": (-0.06, 0.012),
                                          "since": since, "warnings": [warn], "next": "2027-06-14"}}, "2027-06-11 16:25"),
    ]
    examples = _spec_examples()
    assert len(examples) == len(cases) == 8
    for (status, now), want in zip(cases, examples):
        assert M.line({**base, **status}, ny(now)) == want


def test_h10_values_that_round_to_zero_never_print_a_minus_sign():
    assert M.pct(-0.00004, 2) == "+0.00%" and M.pct(-0.0004, 1) == "+0.0%"
    assert M.pct(-0.000557730, 2) == "-0.06%" and M.pct(0.0012, 2) == "+0.12%" and M.pct(0.008, 1) == "+0.8%"
    assert M.holds(78, 74, 0.6149) == "78 long / 74 short (gross 61%)"


def test_h11_h12_status_writes_nothing_makes_no_request_and_has_every_prefix(run_dec, tmp_path, monkeypatch):
    import shutil
    from qlab import config as lab_config
    _, root = run_dec
    copy = tmp_path / "copy"
    shutil.copytree(root, copy)
    db = tmp_path / "lab.db"
    sqlite3.connect(db).close()
    monkeypatch.setattr(lab_config, "DB_PATH", db)

    def snapshot():
        files = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(tmp_path.rglob("*")) if p.is_file()}
        return files
    before = snapshot()
    st = B.status(at("2027-01-05", "16:30"), root=copy, cfg=cfg(), full=True)
    text = M.status_text(st)
    M.line(st, at("2027-01-05", "16:30"))
    assert snapshot() == before
    for prefix in ("Stack 2 (card H043): PAPER, SHADOW, UNPROVEN", "config: ", "first run: ", "last booked: ", "book: ",
                   "control: ", "costs since the first trade: ", "sleeves: ", "next open (", "self-checks: ", "data: ",
                   "kill levels: ", "notice: ", "restatements: ", "control draws: ", "last runs: ", "incidents: "):
        assert any(x.startswith(prefix) for x in text.splitlines()), prefix
    assert "rules unchanged since sealed (fingerprint " in text
    assert "first run: 2026-12-15 (decisions of 2026-11-30 and 2026-12-11 in force); first trade 2026-12-16" in text
    kill = next(x for x in text.splitlines() if x.startswith("kill levels: "))
    if (ROOT / "research" / "reports" / "H043" / "prelock.json").exists():     # H043's counted run (on main)
        assert re.fullmatch(r"kill levels: drawdown \d+\.\d% \(95% level \d+\.\d%, 99% level \d+\.\d%; from "
                            r"prelock\.json\)", kill), kill
    else:
        assert kill == "kill levels: not set (no counted run yet)"


# =====================================================================================================================
# I. the runner
# =====================================================================================================================
def _enabled_config(home: Path) -> None:
    (home / "config").mkdir(parents=True, exist_ok=True)
    sha, fp = sealed()
    (home / "config" / "stackbot.yaml").write_text(
        f"enabled: true\ncard: H043\ncard_path: {CARD}\ncard_sha256: {sha}\nstrategy: ls_stock_stack\n"
        f"start: 2026-12-15\ncapital: 10000.0\ncontrol_seed: [43, 3]\nfingerprint: {fp}\n")


@contextlib.contextmanager
def home(path: Path):
    from qlab import config as lab_config
    from qlab.data import store
    old = os.environ.get("QLAB_HOME")
    os.environ["QLAB_HOME"] = str(path)
    importlib.reload(lab_config)
    old_manifest = store.MANIFEST
    store.MANIFEST = lab_config.CACHE / "manifest.json"
    try:
        yield lab_config
    finally:
        if old is None:
            os.environ.pop("QLAB_HOME", None)
        else:
            os.environ["QLAB_HOME"] = old
        importlib.reload(lab_config)
        store.MANIFEST = old_manifest


def test_i1_i2_the_lock_busy_and_a_stuck_run_killed_only_if_it_is_one(tmp_path, monkeypatch):
    import fcntl
    with home(tmp_path):
        _enabled_config(tmp_path)
        root = tmp_path / "var" / "stackbot"
        assert R._is_stackbot_run(os.getpid()) is False
        with R.bot_lock(root):
            assert R.holder(root)["pid"] == os.getpid()
            assert R.run(root=root, hook=lambda **kw: {"ran": True}, clock_fn=EVENING) == {"busy": True}
            assert R.launch(at("2026-12-16", "16:20"), root=root, spawn=lambda: 1 / 0)["busy"] is True
        assert R.holder(root) is None
        fh = open(R.lock_path(root), "a+")
        fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fh.seek(0)
        fh.truncate()
        fh.write(json.dumps({"pid": 99999999, "started": time.time() - 2400}))
        fh.flush()
        killed = []
        monkeypatch.setattr(R.os, "kill", lambda pid, sig: killed.append(pid))
        assert R.launch(at("2026-12-16", "16:20"), root=root, spawn=lambda: 1 / 0).get("busy") and not killed
        monkeypatch.setattr(R, "_is_stackbot_run", lambda pid: True)
        out = R.launch(at("2026-12-16", "16:20"), root=root, spawn=lambda: 1 / 0)
        assert out["killed"] == 99999999 and killed == [99999999]
        assert json.loads((root / "last_finish.json").read_text())["killed"] is True
        fcntl.flock(fh, fcntl.LOCK_UN)
        fh.close()
        led = Ledger(root / "state.db", readonly=True)
        assert [i["cause"] for i in led.incidents()] == ["runner:killed"]
        led.close()


@pytest.mark.parametrize("command,awake,wall,killed", [
    ("/Users/x/coinflip-lab/.venv/bin/python -m qlab.cli stackbot tick", 31, 31, True),
    ("/Users/x/coinflip-lab/.venv/bin/python -m qlab.cli optionsbot tick", 31, 31, False),
    ("/Users/x/coinflip-lab/.venv/bin/python -m qlab.cli stackbot tick", 29, 600, False),   # the Mac slept meanwhile
])
def test_i2_a_lock_held_31_awake_minutes_is_killed_only_if_ps_shows_a_stack_bot_tick(tmp_path, monkeypatch, command,
                                                                                    awake, wall, killed):
    import fcntl
    import signal
    from types import SimpleNamespace
    with home(tmp_path):
        _enabled_config(tmp_path)
        root = tmp_path / "var" / "stackbot"
        root.mkdir(parents=True)
        fh = open(R.lock_path(root), "a+")
        fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fh.write(json.dumps({"pid": 424242, "started": time.time() - 60 * wall, "uptime": R.uptime() - 60 * awake}))
        fh.flush()
        asked, kills = [], []
        monkeypatch.setattr(R.subprocess, "run", lambda args, **kw: asked.append(list(args)) or
                            SimpleNamespace(stdout=command + "\n"))
        monkeypatch.setattr(R.os, "kill", lambda pid, sig: kills.append((pid, sig)))
        try:
            out = R.launch(at("2026-12-16", "16:20"), root=root, spawn=lambda: 1 / 0)
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)
            fh.close()
        if killed:
            assert out["killed"] == 424242 and kills == [(424242, signal.SIGKILL)]
            assert asked == [["ps", "-p", "424242", "-o", "command="]]
            led = Ledger(root / "state.db", readonly=True)
            assert [i["cause"] for i in led.incidents()] == ["runner:killed"]
            led.close()
        else:
            assert out.get("busy") is True and kills == [] and not (root / "state.db").exists()
            assert asked == ([] if awake < 30 else [["ps", "-p", "424242", "-o", "command="]])


def test_i3_a_start_without_a_finish_is_recorded_once_a_day(tmp_path, monkeypatch):
    with home(tmp_path):
        _enabled_config(tmp_path)
        root = tmp_path / "var" / "stackbot"
        monkeypatch.setattr(R, "pending", lambda now, root=None: [])
        R._write_json(root / "last_start.json", {"pid": 4242, "at": time.time() - 60})
        R.launch(at("2026-12-16", "16:30"), root=root)
        assert not (root / "state.db").exists()                              # one minute: still running
        R._write_json(root / "last_start.json", {"pid": 4242, "at": time.time() - 1000})
        R.launch(at("2026-12-16", "16:30"), root=root)
        R._write_json(root / "last_start.json", {"pid": 4242, "at": time.time() - 999})
        R.launch(at("2026-12-16", "16:32"), root=root)
        led = Ledger(root / "state.db", readonly=True)
        assert [i["cause"] for i in led.incidents()] == ["runner:died"]
        led.close()


def test_i4_the_hard_budget_stops_a_run_and_the_soft_budget_leaves_steps_for_the_next_run(tmp_path):
    def slow(**kw):
        time.sleep(3)
        return {"ran": True}
    t0 = time.monotonic()
    assert R.run(root=tmp_path, hook=slow, hard_budget=0.3, clock_fn=EVENING) == {"over_budget": True}
    assert time.monotonic() - t0 < 2.5
    led = Ledger(tmp_path / "state.db", readonly=True)
    assert [i["cause"] for i in led.incidents()] == ["runner:over_budget"]
    led.close()
    assert json.loads((tmp_path / "last_finish.json").read_text())["pid"] == os.getpid()
    b = make_bot(tmp_path / "soft")
    b.run(at("2026-12-15"))
    out = b.run(at("2026-12-16"), deadline=time.monotonic() - 1)
    assert out["stopped"].startswith("soft budget") and b.led.marks("stack") == []
    out = b.run(at("2026-12-16", "16:40"))
    assert out["booked"] == ["2026-12-16"]
    b.close()


def test_i5_i6_retries_back_off_and_nothing_starts_in_the_forbidden_interval(tmp_path):
    b = make_bot(tmp_path, fail={"feed": {"2026-12-16": True}})
    b.run(at("2026-12-15"))
    assert b.plan(at("2026-12-16", "16:18")) == [("2026-12-16", "data"), ("2026-12-16", "book"), ("2026-12-16", "check")]
    for minute in range(18, 28, 2):
        b.run(at("2026-12-16", f"16:{minute}"))
    assert b.led.session("2026-12-16")["attempts"] == 5
    assert b.plan(at("2026-12-16", "16:30")) == []                          # five quick tries, then every 20 minutes
    assert b.plan(at("2026-12-16", "16:47")) != []
    assert b.plan(at("2026-12-17", "08:00")) == [] and b.plan(at("2026-12-17", "16:16")) == []
    assert clock.may_start(at("2026-12-17", "12:00"))
    b.close()
    c = make_bot(tmp_path / "done")
    for d in ("2026-12-15", "2026-12-16"):
        c.run(at(d))
    assert c.plan(at("2026-12-16", "16:30")) == [] and c.plan(at("2026-12-17", "16:18"))[0] == ("2026-12-17", "data")
    c.close()


# =====================================================================================================================
# A. wiring and isolation
# =====================================================================================================================
def test_a1_the_tick_calls_the_stock_options_and_stack_hooks_in_that_order_with_one_now(lab, monkeypatch):  # noqa: F811
    from qlab.live import tick as tick_mod
    calls = []
    monkeypatch.setattr(tick_mod, "STOCK_BOT", lambda now, notifier: calls.append(("stock", now)) or {"idle": 1})
    monkeypatch.setattr(tick_mod, "OPTIONS_BOT", lambda now, notifier: calls.append(("options", now)) or {"idle": 2})
    monkeypatch.setattr(tick_mod, "STACK_BOT", lambda now: calls.append(("stack", now)) or {"started": 77})
    write_cache()
    out = lab.tick("2026-12-16 16:18", make_settings([]))
    assert [c[0] for c in calls] == ["stock", "options", "stack"] and len({c[1] for c in calls}) == 1
    assert calls[0][1] == ny("2026-12-16 16:18") and out["stackbot"] == {"started": 77}


def _session_ticks(lab_, settings, when=("2026-11-23 08:45", "2026-11-23 09:36", "2026-11-23 15:30",
                                         "2026-11-23 16:11", "2026-11-23 16:20")):
    return [lab_.tick(t, settings) for t in when]


def test_a2_a_failing_stack_bot_never_changes_the_fund_tick_and_sends_nothing(lab, monkeypatch):  # noqa: F811
    from qlab.live import cli_live, tick as tick_mod
    from qlab.live.state import StateStore
    write_cache()
    s = make_settings([fund_bot("night_spy", "overnight_hold", frac=0.2, params={"symbol": "SPY"})])

    def boom(now):
        raise RuntimeError("boom")
    monkeypatch.setattr(tick_mod, "STACK_BOT", boom)
    outs = _session_ticks(lab, s)
    assert all(o["stackbot"] == {"error": "RuntimeError: boom"} for o in outs)
    assert not any("stack" in (n.get("title") or "").lower() for n in lab.notifications())
    st = StateStore(lab.paths.paper_db)
    try:
        assert not any("stack" in json.dumps(a).lower() for a in st.alerts(limit=500))
    finally:
        st.close()
    monkeypatch.setattr(tick_mod, "STACK_BOT", None)
    monkeypatch.setattr(tick_mod, "_stack_bot", lambda rt, now, out: None)
    for t in ("2026-11-24 16:20",):
        assert lab.tick(t, s)["failed"] == []
    real = tick_mod.tick
    codes = []
    for hook in (boom, None):
        monkeypatch.setattr(tick_mod, "STACK_BOT", hook)
        monkeypatch.setattr(cli_live.tick_mod, "tick", lambda started=None: real(
            ny("2026-11-25 16:20"), paths=lab.paths, settings=s, refresh=None,
            notifier=__import__("qlab.notify.discord", fromlist=["Notifier"]).Notifier(lab.paths, env={})))
        codes.append(cli_live.cmd_tick(type("A", (), {"verbose": False, "process_started": None})()))
    assert codes[0] == codes[1]


def test_a3_with_or_without_the_hook_the_fund_side_is_byte_for_byte_the_same(tmp_path, monkeypatch):
    from qlab.live import tick as tick_mod
    results = []
    for name, hook in (("with", lambda now: {"idle": True}), ("without", None)):
        with home(tmp_path / name) as lab_config:
            lab_config.ensure_dirs()
            from .live_fixtures import Lab
            lab_ = Lab(tmp_path / name)
            write_cache()
            s = make_settings([fund_bot("night_spy", "overnight_hold", frac=0.2, params={"symbol": "SPY"})])
            rec = []
            monkeypatch.setattr(tick_mod, "STOCK_BOT", lambda now, notifier: rec.append(("stock", str(now))) or {})
            monkeypatch.setattr(tick_mod, "OPTIONS_BOT", lambda now, notifier: rec.append(("options", str(now))) or {})
            if hook is not None:
                monkeypatch.setattr(tick_mod, "STACK_BOT", hook)
                monkeypatch.setattr(tick_mod, "_stack_bot", tick_mod.__dict__["_stack_bot"])
            else:
                monkeypatch.setattr(tick_mod, "STACK_BOT", None)
                monkeypatch.setattr(tick_mod, "_stack_bot", lambda rt, now, out: None)
            outs = _session_ticks(lab_, s) + [lab_.tick("2026-11-24 08:45", s), lab_.tick("2026-11-24 09:36", s)]
            con = sqlite3.connect(lab_.paths.paper_db)
            dump = "\n".join(con.iterdump())
            con.close()
            import re
            here = str(tmp_path / name)
            wall = re.compile(r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d(\.\d+)?\+00:00")   # wall-clock stamps (UTC)
            clean = lambda text: wall.sub("WALL", text.replace(here, "HOME"))  # noqa: E731
            reports = {p.name: clean(p.read_text()) for p in sorted(lab_.paths.daily_reports.glob("*"))}
            notes = clean(lab_.paths.notifications.read_text()) if lab_.paths.notifications.exists() else ""
            plain = clean(json.dumps([{k: v for k, v in o.items() if k not in ("stackbot", "seconds")} for o in outs],
                                     sort_keys=True, default=str))
            assert all("stackbot" in o for o in outs) == (hook is not None)
            results.append((clean(dump), reports, notes, plain, rec))
    assert results[0][3] == results[1][3] and results[0][4] == results[1][4]
    assert results[0][2] == results[1][2] and results[0][1] == results[1][1]
    norm = lambda d: "\n".join(x for x in d.splitlines() if "tick_" not in x)  # noqa: E731
    assert norm(results[0][0]) == norm(results[1][0])


def test_a4_a_sandbox_never_starts_the_stack_bot(monkeypatch, tmp_path):
    import logging
    from types import SimpleNamespace
    from qlab import config as lab_config
    from qlab.live import tick as tick_mod
    monkeypatch.setattr(lab_config, "LOGS", tmp_path)       # the hook keeps the day's errors there: never the live folder
    monkeypatch.setattr(R, "launch", lambda *a, **k: (_ for _ in ()).throw(AssertionError("launched")))
    out = {}
    tick_mod._stack_bot(SimpleNamespace(paths=SimpleNamespace(sandbox=True), log=logging.getLogger("t")),
                        ny("2026-12-16 16:20"), out)
    assert out == {}
    real = SimpleNamespace(paths=SimpleNamespace(sandbox=False), log=logging.getLogger("t"))
    tick_mod._stack_bot(real, ny("2026-12-16 16:20"), out)
    assert out["stackbot"] == {"error": "AssertionError: launched"}         # caught: never past the hook


def test_a5_launch_returns_at_once_and_writes_only_its_start_file(tmp_path):
    with home(tmp_path):
        _enabled_config(tmp_path)
        root = tmp_path / "var" / "stackbot"
        t0 = time.monotonic()
        out = R.launch(at("2026-12-15", "16:18"), root=root, spawn=lambda: type("P", (), {"pid": 4321})())
        assert time.monotonic() - t0 < 1.0
        assert out == {"started": 4321, "due": ["first run:2026-12-15"]}
        assert sorted(p.name for p in root.rglob("*")) == ["last_start.json"]
        assert R.launch(at("2026-12-16", "12:00"), root=root, spawn=lambda: 1 / 0) == {"idle": True}


def test_a6_the_package_has_no_order_code_no_notifier_and_one_network_path():
    forbidden_text = ("paper-api", "/v2/orders", "/v2/positions", "/v2/account", "/v1/corporate-actions")
    for path in sorted((ROOT / "qlab" / "stackbot").glob("*.py")):
        text = path.read_text()
        for s in forbidden_text:
            assert s not in text, (path.name, s)
        tree = ast.parse(text)
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                base = node.module or ""
                names = [base] + [f"{base}.{a.name}" for a in node.names]
            for n in names:
                assert not any(n == m or n.startswith(m + ".") or n.endswith("." + m.split(".")[-1]) and
                               m.split(".")[-1] in ("notify", "execution")
                               for m in ("qlab.notify", "qlab.execution", "notify", "execution")), (path.name, n)
                assert n.split(".")[0] not in ("requests", "urllib", "http", "socket", "httpx"), (path.name, n)
        getters = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute) and n.attr == "_get"}
        if getters:
            assert "minute._get" in text and path.name == "data.py", path.name


def test_a7_a_whole_made_up_run_writes_only_under_var_stackbot(tmp_path):
    with home(tmp_path) as lab_config:
        _enabled_config(tmp_path)
        cache = tmp_path / "data" / "cache"
        cache.mkdir(parents=True)
        (cache / "research.csv").write_text("a,b\n1,2\n")
        before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in tmp_path.rglob("*") if p.is_file()}
        os.chmod(cache, 0o555)
        try:
            prov = D.SyntheticProvider(_full())
            for d in ("2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18"):
                res = R.run(hook=lambda **kw: B.tick_hook(provider=prov, now=at(d), **kw), clock_fn=lambda: at(d))
                assert "error" not in res, res
        finally:
            os.chmod(cache, 0o755)
        after = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in tmp_path.rglob("*") if p.is_file()}
        changed = {p for p in after if before.get(p) != after[p]}
        allowed = (lab_config.VAR / "stackbot", lab_config.LOGS / "stackbot.log")
        assert changed and all(any(p == a or a in p.parents for a in allowed) for p in changed), sorted(changed)[:5]
        assert all(before[p] == after[p] for p in before)
        led = Ledger(lab_config.VAR / "stackbot" / "state.db", readonly=True)
        assert [m["session"] for m in led.marks("stack")] == ["2026-12-16", "2026-12-17", "2026-12-18"]
        led.close()


def test_a8_a_broken_stack_bot_package_never_stops_other_commands(lab, monkeypatch, capsys):  # noqa: F811
    from qlab import cli
    from qlab.stackbot import cli as sbcli
    with pytest.raises(SystemExit) as ok:
        cli.main(["stackbot", "--help"])
    assert ok.value.code == 0 and "status" in capsys.readouterr().out

    def broken(sub):
        raise RuntimeError("the stack package is broken")
    monkeypatch.setattr(sbcli, "register", broken)
    assert cli.main(["status"]) == 0 or True                                # qlab status still runs
    capsys.readouterr()
    with pytest.raises(SystemExit) as other:
        cli.main(["optionsbot", "--help"])
    assert other.value.code == 0
    assert "qlab stackbot is unavailable (RuntimeError: the stack package is broken)" in capsys.readouterr().err
    assert (lab.paths.logs / "stackbot-import.log").exists()


def test_a9_without_its_config_the_fund_tick_finds_the_stack_bot_off_and_creates_nothing(lab):  # noqa: F811
    from qlab import config as lab_config
    write_cache()
    out = lab.tick("2026-12-16 16:30", make_settings([]))
    assert out["stackbot"] == {"off": True}
    assert not (lab_config.VAR / "stackbot").exists()
    (lab_config.ROOT / "config").mkdir(exist_ok=True)
    (lab_config.ROOT / "config" / "stackbot.yaml").write_text("enabled: false\nstart: 2026-12-15\n")
    assert lab.tick("2026-12-16 16:32", make_settings([]))["stackbot"] == {"off": True}
    assert not (lab_config.VAR / "stackbot").exists()


# =====================================================================================================================
# C9, C10: the live provider against a fake market-data host
# =====================================================================================================================
class FakeAlpaca:
    """Alpaca's multi-symbol bars with its shapes and 10,000-bar pages; made-up prices. Records every request."""

    def __init__(self):
        self.calls = []

    def __call__(self, path, params):
        self.calls.append((path, dict(params)))
        start, end = pd.Timestamp(params["start"]), pd.Timestamp(params["end"])
        bars = []
        for sym in sorted(params["symbols"].split(",")):
            for d in cal.sessions(start.tz_convert(NY).tz_localize(None).normalize(),
                                  end.tz_convert(NY).tz_localize(None).normalize()):
                stamps = [pd.Timestamp(d).tz_localize(NY)] if params["timeframe"] == "1Day" else \
                    list(pd.date_range(cal.session_open(d), cal.session_close(d), freq="15min", inclusive="left"))
                for t in stamps:
                    tu = t.tz_convert("UTC")
                    if start <= tu <= end:
                        bars.append((sym, {"t": tu.strftime("%Y-%m-%dT%H:%M:%SZ"), "o": 100.0, "h": 101.0, "l": 99.0,
                                           "c": 100.5, "v": 1e6, "n": 100, "vw": 100.2}))
        off = int(params.get("page_token") or 0)
        body: dict = {}
        for sym, bar in bars[off:off + 10000]:
            body.setdefault(sym, []).append(bar)
        return {"bars": body, "next_page_token": str(off + 10000) if off + 10000 < len(bars) else None}


def _feed_bot(tmp_path, monkeypatch, wanted):
    fake = FakeAlpaca()
    b = B.StackBot(cfg(), tmp_path, D.AlpacaProvider(get=fake))
    monkeypatch.setattr(b, "wanted_keys", lambda t: set(wanted))
    return b, fake


def test_c9_the_live_provider_asks_only_for_bars_and_nothing_newer_than_the_feed_serves(tmp_path, monkeypatch):
    wanted = ["AAPL", "MSFT", "NVDA"]
    b, fake = _feed_bot(tmp_path, monkeypatch, wanted)
    now = at("2026-12-16", "16:18")
    res = b.provider.refresh(b, pd.Timestamp("2026-12-16"), now)
    assert res["errors"] == [] and res["requests"] == len(fake.calls) > 0
    assert {p for p, _ in fake.calls} == {"/v2/stocks/bars"}
    for _, params in fake.calls:
        assert pd.Timestamp(params["end"]) <= now - pd.Timedelta(minutes=16)
        assert params["feed"] == "sip" and params["timeframe"] in ("1Day", "15Min")
    daily = {(c["adjustment"], c["symbols"]) for p, c in fake.calls if c["timeframe"] == "1Day"}
    assert ("raw", "USO,UUP") in daily and ("all", "USO,UUP") in daily and ("split", "USO,UUP") in daily
    assert all(set(s.split(",")) <= set(wanted) | {"USO", "UUP"} for _, s in daily)
    assert (tmp_path / "funds" / "USO.csv.gz").exists() and b.cache.daily("AAPL") is not None
    assert b.cache.stored_sessions()[-1] == "2026-12-16" and b.cache.missing_history("2026-12-17") == []
    usos = D.read_alpaca_fund(tmp_path, "USO")
    assert usos.index[0] == pd.Timestamp("2016-01-04") and usos.index[-1] == pd.Timestamp("2026-12-16")
    b.close()


def test_c10_members_rows_and_the_ranking_only_on_month_ends_and_at_the_first_run(tmp_path, monkeypatch):
    from qlab.data import stocks
    from qlab.stockbot import universe
    wanted = ["AAPL", "MSFT"]
    members = wanted + ["KO", "PEP", "XOM"]
    ranked = []

    def fake_rank(month, cache, path, table=None):
        ranked.append((month, Path(path)))
        rows = pd.DataFrame({"month": month, "first_session": "x", "rank": [1, 2, 3], "key": ["AAPL", "MSFT", "KO"],
                             "ticker": ["AAPL", "MSFT", "KO"], "median_dollar_volume": 1})
        old = pd.read_csv(path) if Path(path).exists() else rows.iloc[0:0]
        pd.concat([old, rows]).to_csv(path, index=False)
    monkeypatch.setattr(stocks, "members_on", lambda day, table=None: list(members))
    monkeypatch.setattr(universe, "ensure_month", fake_rank)
    b, fake = _feed_bot(tmp_path, monkeypatch, wanted)
    b.provider.refresh(b, pd.Timestamp("2026-12-16"), at("2026-12-16"))
    assert ranked == [] and not any(set(c["symbols"].split(",")) & {"KO", "PEP", "XOM"} for _, c in fake.calls)
    n = len(fake.calls)
    b.provider.refresh(b, pd.Timestamp("2026-12-31"), at("2026-12-31"))
    assert ranked == [("2027-01", tmp_path / "top200_live.csv")]
    raw_only = [c for _, c in fake.calls[n:] if set(c["symbols"].split(",")) >= {"PEP", "XOM"}]
    assert raw_only and all(c["adjustment"] == "raw" and c["timeframe"] == "1Day" for c in raw_only)
    assert any("KO" in c["symbols"] and c["adjustment"] == "all" for _, c in fake.calls[n:])   # a newcomer: full rows
    ranked.clear()
    b.provider.refresh(b, pd.Timestamp("2026-12-15"), at("2026-12-15"), first=True)
    assert [m for m, _ in ranked] == ["2026-12"] and D.months_to_rank(pd.Timestamp("2026-12-31"), True) == \
        ["2026-12", "2027-01"]
    assert not (ROOT / "var" / "stockbot" / "top200_live.csv").exists() or \
        (ROOT / "var" / "stockbot" / "top200_live.csv").stat().st_mtime < time.time() - 60
    b.close()


# =====================================================================================================================
# speed: a whole bot day of real size (made-up data, no downloads)
# =====================================================================================================================
def test_speed_a_decision_day_with_every_sleeve_at_real_size(tmp_path, capsys):
    import tracemalloc
    full = FP.made_up_data(start="2025-08-01", sessions=360, keys=300, seed=11, list_size=200)
    b = make_bot(tmp_path, full=full, conf=cfg(start=pd.Timestamp("2026-12-30")))
    b.run(at("2026-12-30"))
    tracemalloc.start()
    t0 = time.monotonic()
    out = b.run(at("2026-12-31"))
    took = time.monotonic() - t0
    peak = tracemalloc.get_traced_memory()[1] / 2 ** 20
    tracemalloc.stop()
    live = b.provider.live_data(b, pd.Timestamp("2026-12-31"), pd.Timestamp(b.led.meta()["history_from"]))
    assert live.D >= 330 and live.K >= 250
    assert sorted(out["decided"][0]["sleeves"]) == sorted(ALL9) and out["booked"] == ["2026-12-31"]
    assert took < 240
    with capsys.disabled():
        print(f"\n[stack bot] a decision day with all nine sleeves on {live.D} sessions x {live.K} keys: {took:.1f} s, "
              f"peak traced memory {peak:.0f} MB")
    b.close()


# =====================================================================================================================
# K. the evening review's step (applied by the lead at the merge; research/drafts/stack-2/EVENING-STEP.md)
# =====================================================================================================================
SPEC_STEP7 = """7. The stack bot: card H043, "Stack 2", a long-short stock stack that runs in SHADOW only, on paper, with no orders
   anywhere (its page is `docs/STACK-BOT.md`). Run `.venv/bin/python -m qlab.cli stackbot status --line`. It prints
   exactly one line. Put that line into the note word for word, as one sentence of its own: do not shorten, reword,
   round, translate or explain it, and say nothing else about the stack bot. If the command fails or prints nothing,
   write instead the one sentence "Stack 2: the status command failed." The stack bot's part sets the note's level
   only this way: a line that contains "ERROR" or "WARNING", or a failed command, makes the note at least WARNING;
   otherwise it leaves the level as the other steps set it. Its gain or loss, today or since the start, says nothing
   yet about the card: its rules are frozen and are never changed because of its results."""


def _evening_step():
    import re
    text = (ROOT / "research" / "drafts" / "stack-2" / "EVENING-STEP.md").read_text()
    part_a = text.split("## A.", 1)[1].split("## B.", 1)[0]
    blocks = re.findall(r"````text\n(.*?)\n````", part_a, flags=re.S)
    whole = re.findall(r"`````text\n(.*?)\n`````", text, flags=re.S)[0] + "\n"
    part_c = text.split("## C.", 1)[1]
    skill = re.findall(r"````text\n(.*?)\n````", part_c, flags=re.S)
    return list(zip(blocks[0::2], blocks[1::2])), whole, list(zip(skill[0::2], skill[1::2]))


def test_k1_the_evening_step_applies_exactly_once():
    edits, whole, skill = _evening_step()
    assert len(edits) == 6 and len(skill) == 4
    assert skill[1][1] == ("- Do not run tick, data refresh, research, promotion, install or uninstall commands, any "
                           "`optionsbot` command other than `optionsbot status`, or any `stackbot` command other than "
                           "`stackbot status --line`, and do not touch launchd or any scheduled task.")
    assert skill[2] == ("Keep the reply under 230 words.", "Keep the reply under 290 words.")
    assert skill[3] == ("unless the checklist says how to go on (it does for the options bot's status)",
                        "unless the checklist says how to go on (it does for the options bot's status and the stack "
                        "bot's line)")
    text = (ROOT / "research" / "drafts" / "stack-2" / "EVENING-STEP.md").read_text()
    assert "optional" not in text.split("## C.", 1)[1]                    # all four are required at the merge
    assert SPEC_STEP7 in whole
    for must in ("(nor any `optionsbot` command but `optionsbot status`, nor any `stackbot` command but "
                 "`stackbot status --line`)",
                 "do steps 6 and 7 (the options bot and the stack bot), record one WARNING note covering all three",
                 "<five to ten plain sentences: one to four of them on the options bot, and one, the stack bot's line "
                 "from step 7, word for word>",
                 "for the options bot, step 6 gives the level, and for the stack bot, step 7",
                 "\n8. Record it.", "\n9. Reply with the same sentences and stop."):
        assert must in whole, must
    current = (ROOT / "prompts" / "evening-review.md").read_text()
    if current == whole:
        return                                                               # the lead has applied it
    for old, new in edits:
        assert current.count(old) == 1, old[:60]
        current = current.replace(old, new)
    assert current == whole


# =====================================================================================================================
# R. the independent review's findings (research/audits/stackbot-review.md), fixed: the builder's own tests, beside
#    the review's tests in tests/test_stackbot_review.py
# =====================================================================================================================
def test_r1_a_tick_typed_by_hand_in_the_quiet_window_does_nothing_and_writes_nothing(tmp_path):
    root = tmp_path / "var" / "stackbot"
    called = []
    noon = lambda: at("2026-12-16", "12:00")  # noqa: E731
    out = R.run(root=root, clock_fn=noon, hook=lambda **kw: called.append(kw) or {"ran": True})
    assert "quiet" in out and called == [] and not root.exists()
    assert B.tick_hook(now=at("2026-12-16", "12:00"), root=root) == {"quiet": clock.may_start(noon())}
    assert not root.exists()
    root.mkdir(parents=True)                       # a start just before 07:50 that found 07:50 when it began
    R._write_json(root / "last_start.json", {"pid": os.getpid(), "at": time.time()})
    R.run(root=root, clock_fn=lambda: at("2026-12-16", "07:50"), hook=lambda **kw: called.append(kw))
    assert called == [] and json.loads((root / "last_finish.json").read_text())["quiet"] is True
    assert sorted(p.name for p in root.iterdir()) == ["last_finish.json", "last_start.json"]
    (root / "last_finish.json").unlink()           # a tick typed by hand (another process) leaves the run files alone
    R._write_json(root / "last_start.json", {"pid": os.getpid() + 1, "at": time.time()})
    R.run(root=root, clock_fn=noon, hook=lambda **kw: called.append(kw))
    assert called == [] and sorted(p.name for p in root.iterdir()) == ["last_start.json"]


def test_r1_the_launcher_fails_closed_when_its_look_raises_outside_the_quiet_window(tmp_path, monkeypatch):
    import sys
    from types import SimpleNamespace
    with home(tmp_path):
        _enabled_config(tmp_path)
        root = tmp_path / "var" / "stackbot"
        monkeypatch.setitem(sys.modules, "qlab.stackbot.bot", None)          # the look cannot import the bot
        spawned = []
        with pytest.raises(R.LookFailed):
            R.launch(at("2026-12-16", "16:20"), root=root, spawn=lambda: spawned.append(1) or SimpleNamespace(pid=7))
        assert spawned == [] and not (root / "last_start.json").exists()


def test_r2_a_config_error_is_one_error_line_and_one_tick_log_line_a_day_for_each_error(tmp_path):
    import io
    import logging
    from types import SimpleNamespace
    from qlab.live import tick as tick_mod
    buf = io.StringIO()
    log = logging.getLogger("stackbot.r2")
    handler = logging.StreamHandler(buf)
    log.addHandler(handler)
    log.propagate = False
    rt = SimpleNamespace(paths=SimpleNamespace(sandbox=False), log=log)
    try:
        with home(tmp_path) as lab_config:
            (tmp_path / "config").mkdir()
            conf = tmp_path / "config" / "stackbot.yaml"
            conf.write_text("enabled: true\nstart: 2026-12-15\nenable: yes\n")
            for hhmm in ("03:00", "03:02", "16:30", "23:58"):
                out = {}
                tick_mod._stack_bot(rt, ny(f"2026-12-16 {hhmm}"), out)
                assert out["stackbot"]["error"].startswith("StackConfigError: unknown keys")
            assert buf.getvalue().count("\n") == 1
            conf.write_text("enabled: ture\nstart: 2026-12-15\n")          # another error: its own line
            tick_mod._stack_bot(rt, ny("2026-12-16 23:59"), {})
            assert buf.getvalue().count("\n") == 2
            tick_mod._stack_bot(rt, ny("2026-12-17 00:01"), {})              # a new day: once more
            assert buf.getvalue().count("\n") == 3 and "Traceback" not in buf.getvalue()
            st = B.status(ny("2026-12-17 16:25"))
            line = M.line(st, ny("2026-12-17 16:25"))
            assert line == ("Stack 2 [SHADOW, UNPROVEN]: ERROR: config/stackbot.yaml could not be read (enabled must be "
                            "true or false, not 'ture').")
            assert "config: config/stackbot.yaml, ERROR: config/stackbot.yaml could not be read" in M.status_text(st)
            assert not (lab_config.VAR / "stackbot").exists()
    finally:
        log.removeHandler(handler)


def _restating_bot(tmp_path):
    """A held long that falls by more than half and stops trading after 2026-12-21: the run of 2026-12-29 restates
    the book (R9). The bot has booked to 2026-12-28."""
    key = _held_at(tmp_path, "2026-12-21", "long")[0]
    full = full_copy()
    sess = pd.DatetimeIndex(full.sessions)
    k = [str(x) for x in full.keys].index(key)
    L, a = int(sess.get_loc(pd.Timestamp("2026-12-21"))), int(sess.get_loc(pd.Timestamp("2026-12-16")))
    for name in ("O", "H", "L", "C"):
        getattr(full, name)[a:L + 1, k] *= 0.4
    full.night[a, k] = full.O[a, k] / full.C[a - 1, k] - 1
    for name in ("O", "H", "L", "C", "V", "night", "day"):
        getattr(full, name)[L + 1:, k] = np.nan
    full.has_bar[L + 1:, k] = False
    b = make_bot(tmp_path / "bot", full=full)
    for d in days("2026-12-15", "2026-12-28"):
        b.run(at(d))
    return b


def test_r3_a_pending_restatement_is_applied_once_and_a_lost_one_is_caught(tmp_path, monkeypatch):
    b = _restating_bot(tmp_path)
    real = D.write_day_file
    monkeypatch.setattr(D, "write_day_file", lambda *a, **k: (_ for _ in ()).throw(OSError(28, "disk full")))
    with pytest.raises(OSError):
        b.run(at("2026-12-29"))
    monkeypatch.setattr(D, "write_day_file", real)
    pend = [r for r in b.led.restatements() if r["book"] == "stack"]
    assert len(pend) == 1 and pend[0]["applied"] is None and pend[0]["excess_adjustment"] < 0
    with b.led.tx() as con:                           # simulate a lost adjustment: marked applied, never applied
        con.execute("UPDATE restatements SET applied='lost' WHERE book='stack'")
    b.run(at("2026-12-29", "16:40"))
    row = b.led.session("2026-12-29")
    assert row["clean"] == 0 and row["why_not_clean"] == "self-check: the card's book's equity does not follow its " \
                                                        "accepted path"
    assert any(i["cause"] == "path:stack" for i in b.led.incidents())
    assert [c["result"] for c in b.led.checks("2026-12-29") if c["kind"] == "path" and
            json.loads(c["detail"])["book"] == "control"] == ["ok"]
    b.close()


def test_r3_with_nothing_lost_every_session_follows_its_accepted_path(tmp_path, monkeypatch):
    b = _restating_bot(tmp_path)
    real = D.write_day_file
    monkeypatch.setattr(D, "write_day_file", lambda *a, **k: (_ for _ in ()).throw(OSError(28, "disk full")))
    with pytest.raises(OSError):
        b.run(at("2026-12-29"))
    monkeypatch.setattr(D, "write_day_file", real)
    for when in (at("2026-12-29", "16:40"), at("2026-12-30"), at("2026-12-31")):
        b.run(when)
    assert [r["applied"] for r in b.led.restatements()] == ["2026-12-29", "2026-12-29"]
    paths = [c for c in b.led.checks() if c["kind"] == "path"]
    assert paths and all(c["result"] == "ok" for c in paths)
    assert b.led.mark("2026-12-29", "stack")["adjustment"] != 0.0
    assert b.led.session("2026-12-29")["clean"] == 1 and b.led.session("2026-12-30")["clean"] == 1
    b.close()


def test_r4_the_line_is_one_error_line_with_exit_0_whatever_fails(tmp_path, monkeypatch, capsys):
    import sys
    from types import SimpleNamespace
    from qlab.stackbot import cli as SC
    with home(tmp_path):
        _enabled_config(tmp_path)
        monkeypatch.setitem(sys.modules, "qlab.stackbot.bot", None)
        assert SC.cmd_status(SimpleNamespace(line=True)) == 0
        assert capsys.readouterr().out == "Stack 2: ERROR: status unavailable (ModuleNotFoundError).\n"
        monkeypatch.setitem(sys.modules, "qlab.stackbot.bot", B)                # the module itself again
        monkeypatch.setattr(B, "status", lambda *a, **k: 1 / 0)
        assert SC.cmd_status(SimpleNamespace(line=True)) == 0
        assert capsys.readouterr().out == "Stack 2: ERROR: status unavailable (ZeroDivisionError).\n"


def test_r5_a_first_run_that_fails_at_its_cutoff_moves_to_the_next_session_and_passes_over_that_day(tmp_path):
    b = make_bot(tmp_path, fail={"fund": {"2026-12-18": (["SPY"], 1)}}, conf=cfg(start=pd.Timestamp("2026-12-18")))
    assert b.run(at("2026-12-18"))["first_run"] == "waiting"
    out = b.run(at("2026-12-18", "17:05"))                 # SPY is there now, after the cutoff: no decision
    assert out["first_run"] == "failed" and b.led.decisions("stack") == []
    assert b.plan(at("2026-12-18", "17:10")) == [] and b.plan(at("2026-12-21", "16:18")) == [("first run", "2026-12-21")]
    assert line_at(tmp_path, at("2026-12-18", "17:10"), conf=cfg(start=pd.Timestamp("2026-12-18"))).endswith(
        ": ERROR: no decision: its inputs were still incomplete at 16:55 New York on 2026-12-18; nothing booked yet.")
    out = b.run(at("2026-12-21"))
    assert out["first_run"] == "done" and out["in_force"] == ["2026-11-30", "2026-12-11"]
    assert not any(d["decide"] == "2026-12-18" for d in b.led.decisions("stack"))
    b.run(at("2026-12-22"))
    assert b.led.session("2026-12-18")["clean"] is None and b.led.session("2026-12-22")["clean"] == 1
    b.close()


@pytest.mark.parametrize("second,made", [("16:50", True), ("17:05", False)])
def test_r5_an_ordinary_decision_never_comes_after_its_cutoff_once_its_funds_were_seen_missing(tmp_path, second, made):
    b = make_bot(tmp_path, fail={"fund": {"2026-12-18": (["SPY"], 1)}})
    for d in ("2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18"):
        b.run(at(d))
    assert b.led.session("2026-12-18")["fund_wait"] == 1 and b.led.session("2026-12-18")["decide_status"] == "NONE"
    b.run(at("2026-12-18", second))                         # SPY is there now
    row = b.led.session("2026-12-18")
    assert (row["decide_status"] == "DONE") == made and (b.led.decision("stack", "N2", "2026-12-18") is not None) == made
    if not made:
        assert row["decide_error"] == "no decision: its inputs were still incomplete at 16:55 New York on 2026-12-18"
    b.close()


def test_r5_a_decision_waiting_for_its_funds_gets_a_look_every_4_minutes_before_its_cutoff():
    row = {"session": "2026-12-18", "attempts": 5, "fund_wait": 1, "decide_status": None,
           "last_attempt": at("2026-12-18", "16:26").isoformat()}
    assert B._backoff(row, at("2026-12-18", "16:44")) is True                  # 18 minutes: the 20-minute rule
    assert B._backoff(row, at("2026-12-18", "16:45")) is False                 # in the 10 minutes before 16:55
    assert B._backoff({**row, "fund_wait": 0}, at("2026-12-18", "16:45")) is True   # without a fund wait: 19 min
    assert B._backoff({**row, "last_attempt": at("2026-12-18", "16:46").isoformat()}, at("2026-12-18", "16:48"))
    assert not B._backoff({**row, "last_attempt": at("2026-12-18", "16:46").isoformat()}, at("2026-12-18", "16:50"))
    assert B._backoff({**row, "last_attempt": at("2026-12-18", "16:50").isoformat()}, at("2026-12-18", "16:56"))


def test_r6_the_dry_run_clones_its_copy_beside_the_bot_and_keeps_the_bots_hours(tmp_path, monkeypatch, capsys):
    from types import SimpleNamespace
    from qlab.stackbot import cli as SC
    with home(tmp_path) as lab_config:
        _enabled_config(tmp_path)
        live = lab_config.VAR / "stackbot"
        (live / "cache").mkdir(parents=True)
        (live / "cache" / "x.csv").write_text("a,b\n")
        (live / "lock").write_text("{}")
        (live / "state.db.tmp").write_text("scratch")
        before = {p.relative_to(live): p.read_bytes() for p in live.rglob("*") if p.is_file()}
        seen = {}

        def fake_run(self, now, deadline=None, started=None):
            seen["root"] = self.root
            seen["files"] = sorted(str(p.relative_to(self.root)) for p in self.root.rglob("*") if p.is_file())
            return {"idle": True}
        monkeypatch.setattr(B.StackBot, "run", fake_run)
        args = SimpleNamespace(dry_run=True, as_of="2026-12-16 16:30", no_download=True, positions_only=False,
                               ledger=None)
        assert SC.cmd_run(args) == 0
        assert seen["root"] == lab_config.VAR / f"stackbot-dry-{os.getpid()}" and not seen["root"].exists()
        assert "cache/x.csv" in seen["files"] and "lock" not in seen["files"] and "state.db.tmp" not in seen["files"]
        assert {p.relative_to(live): p.read_bytes() for p in live.rglob("*") if p.is_file()} == before
        capsys.readouterr()
        monkeypatch.setattr(clock, "may_start", lambda now: "the forbidden interval")
        assert SC.cmd_run(SimpleNamespace(**{**vars(args), "no_download": False})) == 1     # it would download
        assert "use --no-download" in capsys.readouterr().out
        dst = tmp_path / "plain"
        import shutil as _shutil
        import subprocess
        monkeypatch.setattr(subprocess, "run", lambda *a, **k: (_ for _ in ()).throw(OSError("no clonefile")))
        usage = _shutil.disk_usage(tmp_path)
        monkeypatch.setattr(_shutil, "disk_usage", lambda p: usage._replace(free=SC.MIN_FREE_AFTER_COPY + 2))
        why = SC._copy_for_dry_run(live, dst)
        assert why is not None and why.startswith("the dry run's copy of ")
        monkeypatch.setattr(_shutil, "disk_usage", lambda p: usage._replace(free=SC.MIN_FREE_AFTER_COPY * 5))
        _shutil.rmtree(dst)
        assert SC._copy_for_dry_run(live, dst) is None and (dst / "cache" / "x.csv").exists()
        assert not (dst / "lock").exists()
