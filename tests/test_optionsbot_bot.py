"""The options bot's day (research/drafts/options-1/SPEC.md sections 2, 3 and 5 to 11; tests 14.4 to 14.8 and 14.11):
bookkeeping, the controls, cycles, phases and catch-up, failing closed, the self-check, the kill rules and the
messages. Paper only, and offline: a fake market answers every read, a fake notifier records every message, and each
bot lives in a tmp folder."""
from __future__ import annotations

import gzip
import json
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from qlab import cal
from qlab.optionsbot import bot as ob
from qlab.optionsbot import clock, engine, messages

from .optionsbot_fixtures import (FakeMarket, FakeNotifier, make_bot, ny, real_config, run_days, run_phase,
                                  run_session)


def _symbol(day: str, strike: float) -> str:
    return engine.occ_symbol("SPY", day, "P", strike)


def _quote(market: FakeMarket, symbol: str, at) -> dict:
    """What the fake market quoted for `symbol` at `at`, as the engine reads it."""
    q = market.quote(symbol, at=at)
    return {"bid": q["bp"], "ask": q["ap"], "t": pd.Timestamp(q["t"])}


# =====================================================================================================================
# 14.4 bookkeeping: expiry, the next open's sale, marks, interest, dividends, the control, cycles and leads
# =====================================================================================================================
def test_a_put_held_through_its_expiry_is_assigned_and_its_shares_sold_at_the_next_open(tmp_path):
    m = FakeMarket(prices={"2026-12-07": 700.40, "2026-12-08": 690.00, "2026-12-09": 692.00})
    bot, m, note = make_bot(tmp_path, m)
    try:
        run_session(bot, m, "2026-12-07")
        sold = _symbol("2026-12-08", 700)
        assert bot.book_state("O02")["put"]["symbol"] == sold
        run_phase(bot, m, "2026-12-08", "OPEN_BOOK")
        m.now = ny("2026-12-08 16:00")
        assert bot.run_due(m.now)["skipped"] == ["2026-12-08:DECIDE"]            # the Mac was asleep at 15:45
        assert bot.run_phase("2026-12-08", "DECIDE", ny("2026-12-08 16:00"))["status"] == "DONE"   # final: skipped
        assert bot.phase_status("2026-12-08", "DECIDE") == "SKIPPED"
        before = bot.book_state("O02")
        run_phase(bot, m, "2026-12-08", "CLOSE_BOOK")
        close = 690.25                                                           # the fake's official close
        after = bot.book_state("O02")
        assert after["put"] is None and after["shares"] == 100.0
        rate_night = 0.04 / 360
        cash_end_1207 = before["cash"]                                           # nothing else happened on 12-08
        assert after["cash"] == pytest.approx(cash_end_1207 - 700 * 100 + cash_end_1207 * rate_night, abs=1e-6)
        f = [x for x in bot.fills("2026-12-08") if x["book"] == "O02"]
        assert [(x["phase"], x["step"], x["symbol"], x["n"], x["price"], x["fees"]) for x in f] == [
            ("CLOSE_BOOK", "assigned", sold, 1, 700.0, 0.0)]
        mark = bot.ledger.mark("2026-12-08", "O02")
        assert mark["value"] == pytest.approx(after["cash"] + 100 * close)
        assert bot.session_clean("2026-12-08") is False                           # the decision was missed
        # the control holds the assigned shares too
        ctl = bot._fold("O02.control")
        assert ctl["shares"] == pytest.approx(100.0) and ctl["put_shares"] == 0.0
        run_phase(bot, m, "2026-12-08", "CHECK")
        run_phase(bot, m, "2026-12-09", "OPEN_BOOK")
        o = 692.00 - 0.5
        sale = [x for x in bot.fills("2026-12-09") if x["book"] == "O02"]
        assert [(x["phase"], x["step"], x["symbol"], x["side"], x["n"], x["price"]) for x in sale] == [
            ("OPEN_BOOK", "shares_sold", "SPY", "sell", 100.0, o)]
        assert sale[0]["fees"] == pytest.approx(100 * o * 1.5e-4)
        now = bot.book_state("O02")
        assert now["shares"] == 0.0 and now["cash"] == pytest.approx(after["cash"] + 100 * o * (1 - 1.5e-4))
        ctl2 = bot._fold("O02.control")
        assert ctl2["shares"] == pytest.approx(0.0) and ctl2["cash"] == pytest.approx(ctl["cash"] + 100 * o - 0.5)
        assert any("assigned shares sold at the open" in t for _, t, _ in note.sent)
    finally:
        bot.close()


def test_a_put_held_through_its_expiry_above_the_strike_expires_worthless(tmp_path):
    m = FakeMarket(prices={"2026-12-07": 700.40, "2026-12-08": 705.00})
    bot, m, note = make_bot(tmp_path, m)
    try:
        run_session(bot, m, "2026-12-07")
        run_phase(bot, m, "2026-12-08", "OPEN_BOOK")
        bot.run_due(ny("2026-12-08 16:00"))
        cash = bot.book_state("O02")["cash"]
        run_phase(bot, m, "2026-12-08", "CLOSE_BOOK")
        st = bot.book_state("O02")
        assert st["put"] is None and st["shares"] == 0.0
        assert st["cash"] == pytest.approx(cash * (1 + 0.04 / 360))              # only the night's interest
        assert [(x["step"], x["price"]) for x in bot.fills("2026-12-08") if x["book"] == "O02"] == [("expired", 0.0)]
    finally:
        bot.close()


def test_marks_use_the_close_quote_and_are_carried_without_one(tmp_path):
    m = FakeMarket(prices={"2026-12-07": 700.40})
    bot, m, note = make_bot(tmp_path, m)
    try:
        sym = _symbol("2026-12-08", 700)
        m.overrides[sym] = {"bp": 1.80, "ap": 1.84, "bs": 10, "as": 10, "t": "2026-12-07T20:45:00Z"}   # 15:45
        run_phase(bot, m, "2026-12-07", "OPEN_BOOK")
        run_phase(bot, m, "2026-12-07", "DECIDE")
        assert bot.book_state("O02")["put"]["sale_price"] == 1.80
        run_phase(bot, m, "2026-12-07", "CLOSE_BOOK")                           # the only quote is from 15:45
        mk = bot.ledger.mark("2026-12-07", "O02")
        assert mk["carried"] == 1 and mk["mark"] == 1.80                         # sold today: its sale price
        assert bot.session_clean("2026-12-07") is False
        assert any("mark" in w and "carried" in w for w in bot.ledger.session_record("2026-12-07")["why"])
        # a usable close quote is its mid
        bot2, m2, _ = make_bot(tmp_path / "b", FakeMarket(prices={"2026-12-07": 700.40}))
        run_session(bot2, m2, "2026-12-07")
        mk2 = bot2.ledger.mark("2026-12-07", "O02")
        q = _quote(m2, sym, clock.times("2026-12-07")["CLOSE_BOOK"] + pd.Timedelta(minutes=1))
        assert mk2["carried"] == 0 and mk2["mark"] == pytest.approx((q["bid"] + q["ask"]) / 2)
        st = bot2.book_state("O02")
        assert mk2["value"] == pytest.approx(st["cash"] - 100 * mk2["mark"])
        bot2.close()
    finally:
        bot.close()


def test_the_cash_earns_t_bill_interest_from_the_second_session_and_the_control_gets_spys_dividends(tmp_path):
    m = FakeMarket(dividends={"2026-12-09": 1.90})
    bot, m, note = make_bot(tmp_path, m)
    try:
        run_session(bot, m, "2026-12-07")
        assert not [e for e in bot.ledger.events() if e["kind"] in ("interest", "dividend")]   # the first session
        o01_1207 = bot.book_state("O01")["cash"]
        assert o01_1207 == 100000.0
        run_session(bot, m, "2026-12-08")
        interest = [e for e in bot.ledger.events("O01") if e["kind"] == "interest"]
        assert len(interest) == 1 and interest[0]["cash"] == pytest.approx(100000.0 * 0.04 * 1 / 360)
        ctl_shares = bot._end_of("O02.control", "2026-12-08")["shares"]
        assert ctl_shares > 10                                                   # the control holds the put's delta
        run_session(bot, m, "2026-12-09")
        div = [e for e in bot.ledger.events("O02.control") if e["kind"] == "dividend"]
        assert len(div) == 1 and div[0]["cash"] == pytest.approx(1.90 * ctl_shares)
        assert not [e for e in bot.ledger.events("O02") if e["kind"] == "dividend"]   # the book holds no shares
        run_days(bot, m, ["2026-12-10", "2026-12-11", "2026-12-14"])
        weekend = [e for e in bot.ledger.events("O01") if e["kind"] == "interest" and e["session"] == "2026-12-14"]
        base = bot._end_of("O01", "2026-12-11")["cash"]
        assert weekend[0]["cash"] == pytest.approx(base * 0.04 * 3 / 360) and weekend[0]["data"]["days"] == 3
    finally:
        bot.close()


def _dividend_events(bot, day: str) -> dict:
    """book -> [amount] of the dividend events dated `day`, every book and control."""
    out: dict = {}
    for e in bot.ledger.events(session=day):
        if e["kind"] == "dividend":
            out.setdefault(e["book"], []).append(float(e["cash"]))
    return out


def test_spys_dividend_is_credited_on_time_from_the_daily_file_and_counts_in_its_ex_dates_boundary(tmp_path):
    """The record is the lab's daily SPY file. When it already holds the ex-date at that session's close (the fund
    tick's POST_CLOSE refreshes it 10 minutes after the close), the dividend is booked at that close, nothing waits and
    nothing is said; the cycle that ends on the ex-date counts it, since SPY's price went ex that morning."""
    m = FakeMarket(dividends={"2026-12-09": 1.90})
    bot, m, note = make_bot(tmp_path, m)
    try:
        run_days(bot, m, ["2026-12-07", "2026-12-08", "2026-12-09"])
        shares = {b: bot._end_of(b, "2026-12-08")["shares"] for b in bot.books()}
        got = _dividend_events(bot, "2026-12-09")
        assert got and set(got) == {b for b, n in shares.items() if n > 1e-9}
        for b, amounts in got.items():
            assert amounts == [pytest.approx(1.90 * shares[b])]
        assert bot.ledger.flags("dividend_pending:") == {} and bot.ledger.price("dividend:2026-12-09") == (True, 1.90)
        assert not [a for a in bot.alerts() if a["cause"].startswith("dividend:")]
        (cyc,) = [c for c in bot.cycles("O02") if c["end"] == "2026-12-09"]
        ctl = bot._before("O02.control", "2026-12-09", "CLOSE_BOOK")
        S = m.price("2026-12-09")                                                # SPY at the buy-back quote's minute
        V2 = ctl["cash"] + 1.90 * shares["O02.control"] + ctl["shares"] * S
        V1 = bot.ledger.last_boundary("O02", "2026-12-09")["control_value"]
        assert cyc["control_ret"] == pytest.approx(V2 / V1 - 1, abs=1e-12)     # the dividend is in it
        # a covered session with no dividend is 0 for good: never looked at again
        assert bot.ledger.price("dividend:2026-12-08") == (True, 0.0)
    finally:
        bot.close()


def test_a_dividend_the_daily_file_did_not_have_at_the_close_is_booked_late_as_of_its_ex_date_and_said_once(tmp_path):
    on_time, _m0, _ = make_bot(tmp_path / "a", FakeMarket(dividends={"2026-12-09": 1.90}))
    m = FakeMarket(dividends={"2026-12-09": 1.90})
    late, m, note = make_bot(tmp_path / "b", m)
    try:
        run_days(on_time, _m0, ["2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10"])
        run_days(late, m, ["2026-12-07", "2026-12-08"])
        m.file_last = "2026-12-08"                                               # POST_CLOSE has not refreshed yet
        for ph in ("OPEN_BOOK", "DECIDE", "CLOSE_BOOK"):
            assert run_phase(late, m, "2026-12-09", ph)["status"] == "DONE"
        assert _dividend_events(late, "2026-12-09") == {}                       # unknown, not 0 for good
        assert set(late.ledger.flags("dividend_pending:")) == {"dividend_pending:2026-12-09"}
        res = run_phase(late, m, "2026-12-09", "CHECK")
        assert res["status"] == "RETRY" and "not in the lab's daily file yet" in res["why"]
        assert late.ledger.phase_status("2026-12-09", "CHECK") is None
        m.file_last = None                                                       # the next morning's refresh
        run_session(late, m, "2026-12-10")                                       # resolved at OPEN_BOOK of 12-10
        assert late.ledger.flags("dividend_pending:") == {"dividend_pending:2026-12-09": None}
        assert run_phase(late, m, "2026-12-09", "CHECK", minutes=1000)["status"] == "DONE"
        run_phase(late, m, "2026-12-10", "CHECK", minutes=1000)
        want = _dividend_events(on_time, "2026-12-09")
        got = _dividend_events(late, "2026-12-09")
        assert set(got) == set(want) and all(got[b] == [pytest.approx(want[b][0])] for b in want)
        late_events = [e for e in late.ledger.events(session="2026-12-09") if e["kind"] == "dividend"]
        assert all(e["data"]["late"] and e["ord"] == 2 for e in late_events)       # dated at the ex-date's close
        # the same books, values and cycles as if it had been on time
        for b in on_time.books():
            for d in ("2026-12-09", "2026-12-10"):
                assert late.ledger.mark(d, b)["value"] == pytest.approx(on_time.ledger.mark(d, b)["value"], abs=0.02)
            assert late.book_state(b)["cash"] == pytest.approx(on_time.book_state(b)["cash"], abs=0.02)
        for b in ("O02", "O02.n1", "O01"):
            assert [round(c["lead"], 9) for c in late.cycles(b)] == [round(c["lead"], 9) for c in on_time.cycles(b)]
        assert [a["cause"] for a in late.alerts() if a["cause"].startswith("dividend:")] == ["dividend:late"]
        assert sum("was booked late" in t for _, t, _ in note.sent) == 1
    finally:
        on_time.close()
        late.close()


def test_a_dividend_is_never_credited_twice(tmp_path):
    m = FakeMarket(dividends={"2026-12-09": 1.90, "2026-12-14": 1.95})
    bot, m, note = make_bot(tmp_path, m)
    try:
        run_days(bot, m, ["2026-12-07", "2026-12-08"])
        m.file_last = "2026-12-08"
        for ph in ("OPEN_BOOK", "DECIDE", "CLOSE_BOOK"):
            run_phase(bot, m, "2026-12-09", ph)
        m.file_last = None
        for _ in range(3):                                                       # every later phase looks again
            run_phase(bot, m, "2026-12-09", "CHECK", minutes=5)
            bot._resolve_dividends()
        run_days(bot, m, ["2026-12-10", "2026-12-11", "2026-12-14"])
        run_days(bot, m, ["2026-12-09", "2026-12-10", "2026-12-11", "2026-12-14"])     # each phase again: no change
        for day in ("2026-12-09", "2026-12-14"):
            for book, amounts in _dividend_events(bot, day).items():
                assert len(amounts) == 1, (day, book, amounts)
        assert sum(a["cause"] == "dividend:late" for a in bot.alerts()) == 1
    finally:
        bot.close()


def test_when_alpaca_and_the_daily_file_disagree_the_file_is_booked_and_it_is_said_once(tmp_path):
    m = FakeMarket(dividends={"2026-12-09": 1.90})
    m.guess = {"2026-12-09": 1.50}                                               # Alpaca's corporate actions
    bot, m, note = make_bot(tmp_path, m)
    try:
        run_days(bot, m, ["2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10"])
        shares = bot._end_of("O02.control", "2026-12-08")["shares"]
        assert _dividend_events(bot, "2026-12-09")["O02.control"] == [pytest.approx(1.90 * shares)]
        (a,) = [x for x in bot.alerts() if x["cause"] == "dividend:disagree"]
        assert a["session"] == "2026-12-09"
        body = next(b for _, t, b in note.sent if "two sources differ" in t)
        assert "$1.50" in body and "$1.90" in body and "The file's amount is the one booked." in body
        # Alpaca seeing a dividend the file does not have: also said, and nothing booked
        m2 = FakeMarket()
        m2.guess = {"2026-12-08": 1.0}
        bot2, m2, _ = make_bot(tmp_path / "b", m2)
        run_days(bot2, m2, ["2026-12-07", "2026-12-08"])
        assert _dividend_events(bot2, "2026-12-08") == {}
        assert [x["cause"] for x in bot2.alerts() if x["cause"].startswith("dividend")] == ["dividend:disagree"]
        bot2.close()
    finally:
        bot.close()


def test_the_control_holds_the_puts_black_scholes_exposure_bought_at_spys_bar_and_its_value(tmp_path):
    m = FakeMarket(prices={"2026-12-07": 700.40})
    bot, m, note = make_bot(tmp_path, m)
    try:
        run_session(bot, m, "2026-12-07")
        rec = bot._record("2026-12-07")
        inputs = engine.inputs_from_record(rec)
        put = bot.book_state("O02")["put"]
        q = inputs.quotes[put["symbol"]]
        S = 700.40                                                               # the fake's bar at the quote's minute
        T = engine.time_to_expiry(q["t"], put["expiry"])
        sigma = engine.implied_vol((q["bid"] + q["ask"]) / 2, S, put["strike"], T, 0.04, 0.010)
        want = engine.put_exposure(S, put["strike"], T, 0.04, 0.010, sigma) * 100
        ctl = bot._fold("O02.control")
        assert ctl["shares"] == pytest.approx(want, rel=1e-12) and 30 < want < 70
        assert ctl["cash"] == pytest.approx(100000.0 - want * S - 0.005 * want, rel=1e-12)
        mk = bot.ledger.mark("2026-12-07", "O02.control")
        assert mk["value"] == pytest.approx(ctl["cash"] + want * (700.40 + 0.25))   # at the official close
        # a book with no put: its control holds nothing (O01 sells only on the week's last session)
        assert bot._fold("O01.control")["shares"] == 0.0
        # the next decision re-sets it to the new put's exposure, trading only the difference
        run_session(bot, m, "2026-12-08")
        trades = [e for e in bot.ledger.events("O02.control") if e["kind"] == "control_trade"]
        assert len(trades) == 2 and trades[1]["data"]["part"] == "put"
        assert bot._fold("O02.control")["shares"] == pytest.approx(trades[1]["data"]["put_shares"])
    finally:
        bot.close()


def test_cycles_and_leads_from_the_boundaries(tmp_path):
    m = FakeMarket(prices={"2026-12-07": 700.40, "2026-12-08": 701.10})
    bot, m, note = make_bot(tmp_path, m)
    try:
        run_days(bot, m, ["2026-12-07", "2026-12-08"])
        cyc = bot.cycles("O02")
        assert len(cyc) == 1 and cyc[0]["start"] == "2026-12-07" and cyc[0]["end"] == "2026-12-08"
        f7 = {x["step"]: x for x in bot.fills("2026-12-07") if x["book"] == "O02"}
        f8 = {x["step"]: x for x in bot.fills("2026-12-08") if x["book"] == "O02"}
        sale, buy = f7["sale"], f8["close_out"]
        B1 = 100000.0
        B2 = B1 + 100 * sale["price"] - sale["fees"] - 100 * buy["price"] - buy["fees"]
        assert cyc[0]["book_ret"] == pytest.approx(B2 / B1 - 1, abs=1e-12)
        ctl = bot._end_of("O02.control", "2026-12-07")
        V2 = ctl["cash"] + ctl["shares"] * 701.10                                # SPY at the buy-back quote's minute
        assert cyc[0]["control_ret"] == pytest.approx(V2 / 100000.0 - 1, abs=1e-12)
        assert cyc[0]["lead"] == pytest.approx(cyc[0]["book_ret"] - cyc[0]["control_ret"], abs=1e-15)
        rec7, rec8 = engine.inputs_from_record(bot._record("2026-12-07")), engine.inputs_from_record(bot._record("2026-12-08"))
        qs, qb = rec7.quotes[sale["symbol"]], rec8.quotes[sale["symbol"]]
        cost = ((qs["ask"] - qs["bid"]) / 2 + (qb["ask"] - qb["bid"]) / 2) * 100 + sale["fees"] + buy["fees"]
        assert cyc[0]["cost"] == pytest.approx(cost / (700 * 100))
        assert bot.cycles("O01") == []                                          # O01 has no boundary yet
        assert set(bot.cycles("O02")[0]) == {"start", "end", "book_ret", "control_ret", "lead", "cost"}
    finally:
        bot.close()


def test_a_missed_boundary_is_dropped_and_the_cycle_runs_on(tmp_path):
    bot, m, note = make_bot(tmp_path)
    try:
        run_session(bot, m, "2026-12-07")
        run_phase(bot, m, "2026-12-08", "OPEN_BOOK")
        bot.run_due(ny("2026-12-08 16:00"))                                       # 12-08's decision skipped
        for ph in ("CLOSE_BOOK", "CHECK"):
            run_phase(bot, m, "2026-12-08", ph)
        run_session(bot, m, "2026-12-09")
        assert [(c["start"], c["end"]) for c in bot.cycles("O02")] == [("2026-12-07", "2026-12-09")]
    finally:
        bot.close()


# =====================================================================================================================
# 14.5 phases: times, missed decisions, catch-up, idempotency, quiet windows
# =====================================================================================================================
def test_phase_times_on_full_days_early_closes_after_holidays_and_across_daylight_saving():
    t = clock.times("2026-12-11")
    assert [t[p].strftime("%H:%M") for p in ("open", "OPEN_BOOK", "DECIDE", "DECIDE_LAST", "CLOSE_BOOK", "CHECK",
                                             "close")] == ["09:30", "09:50", "15:45", "15:55", "16:20", "16:50", "16:00"]
    e = clock.times("2026-12-24")                                                 # Christmas Eve, 13:00
    assert [e[p].strftime("%H:%M") for p in ("OPEN_BOOK", "DECIDE", "DECIDE_LAST", "CLOSE_BOOK", "CHECK")] == \
        ["09:50", "12:45", "12:55", "13:20", "13:50"]
    a = clock.times("2026-11-27")                                                 # the day after Thanksgiving
    assert [a[p].strftime("%H:%M") for p in ("DECIDE", "CLOSE_BOOK")] == ["12:45", "13:20"]
    assert clock.times("2026-10-30")["DECIDE"].tz_convert("UTC").strftime("%H:%M") == "19:45"
    assert clock.times("2026-11-02")["DECIDE"].tz_convert("UTC").strftime("%H:%M") == "20:45"
    assert clock.times("2027-03-12")["OPEN_BOOK"].tz_convert("UTC").strftime("%H:%M") == "14:50"
    assert clock.times("2027-03-15")["OPEN_BOOK"].tz_convert("UTC").strftime("%H:%M") == "13:50"
    assert clock.PHASES == ("OPEN_BOOK", "DECIDE", "CLOSE_BOOK", "CHECK")
    assert set(t) == {"open", "close", "OPEN_BOOK", "DECIDE", "DECIDE_LAST", "CLOSE_BOOK", "CHECK"}


def test_what_is_due_and_the_windows():
    def status_done_before(day):
        return lambda s, p: "DONE" if s < pd.Timestamp(day) else None
    sess = [pd.Timestamp("2026-12-11")]
    assert clock.due(ny("2026-12-11 09:40"), status_done_before("2026-12-11"), sess) == []
    assert [(p, a) for _, p, a in clock.due(ny("2026-12-11 15:46"), status_done_before("2026-12-11"), sess)] == \
        [("OPEN_BOOK", "run"), ("DECIDE", "run")]
    assert [(p, a) for _, p, a in clock.due(ny("2026-12-11 15:56"), status_done_before("2026-12-11"), sess)] == \
        [("OPEN_BOOK", "run"), ("DECIDE", "skip")]
    after = clock.due(ny("2026-11-30 09:55"), status_done_before("2026-11-25"),
                      [pd.Timestamp(d) for d in ("2026-11-25", "2026-11-27", "2026-11-30")])
    assert [(f"{s:%m-%d}", p, a) for s, p, a in after] == [
        ("11-25", "OPEN_BOOK", "run"), ("11-25", "DECIDE", "skip"), ("11-25", "CLOSE_BOOK", "run"),
        ("11-25", "CHECK", "run"), ("11-27", "OPEN_BOOK", "run"), ("11-27", "DECIDE", "skip"),
        ("11-27", "CLOSE_BOOK", "run"), ("11-27", "CHECK", "run"), ("11-30", "OPEN_BOOK", "run")]
    assert clock.window_check("2026-12-11", "DECIDE", ny("2026-12-11 15:45")) is None
    assert clock.window_check("2026-12-11", "DECIDE", ny("2026-12-11 15:55")) is None
    assert "closed at 15:55" in clock.window_check("2026-12-11", "DECIDE", ny("2026-12-11 15:55:01"))
    assert "opens at 15:45" in clock.window_check("2026-12-11", "DECIDE", ny("2026-12-11 15:44"))
    assert "own day" in clock.window_check("2026-12-11", "DECIDE", ny("2026-12-14 15:46"))
    assert "not before" in clock.window_check("2026-12-11", "CLOSE_BOOK", ny("2026-12-11 16:19"))
    assert clock.window_check("2026-12-11", "CHECK", ny("2026-12-14 10:00")) is None
    assert "not a session" in clock.window_check("2026-12-25", "OPEN_BOOK", ny("2026-12-25 10:00"))


def test_quiet_windows_hold_bookkeeping():
    assert "pre-open" in clock.quiet(ny("2026-12-11 08:45"))                    # the fund bots' pre-open window
    assert clock.quiet(ny("2026-12-11 09:50")) is None and clock.quiet(ny("2026-12-11 12:00")) is None
    assert "pre-close" in clock.quiet(ny("2026-12-11 15:25"))
    assert clock.quiet(ny("2026-12-11 15:31")) is not None                       # the options bot's run-up
    assert clock.quiet(ny("2026-12-11 15:50")) is not None
    assert clock.quiet(ny("2026-12-11 15:57")) is not None                       # the stock bot's window
    assert clock.quiet(ny("2026-12-11 16:00")) is None and clock.quiet(ny("2026-12-11 16:20")) is None
    assert clock.quiet(ny("2026-12-24 12:40")) is not None and clock.quiet(ny("2026-12-24 13:20")) is None
    assert clock.quiet(ny("2026-12-25 15:45")) is None                           # a holiday


def test_a_missed_decision_is_skipped_never_chased_and_nothing_before_the_first_session_is_due(tmp_path):
    bot, m, note = make_bot(tmp_path)
    try:
        assert bot.plan(ny("2026-12-04 15:50")) == []                             # before the first session
        assert bot.run_phase("2026-12-04", "OPEN_BOOK", ny("2026-12-04 10:00"))["status"] == "REFUSED"
        res = bot.run_phase("2026-12-07", "DECIDE", ny("2026-12-07 15:56"))
        assert res["status"] == "REFUSED" and "never made late" in res["why"]
        assert bot.run_phase("2026-12-07", "DECIDE", ny("2026-12-07 15:40"))["status"] == "REFUSED"
        out = bot.run_due(ny("2026-12-07 16:30"))
        assert out["skipped"] == ["2026-12-07:DECIDE"] and "2026-12-07:CLOSE_BOOK" in out["ran"]
        assert bot.phase_status("2026-12-07", "DECIDE") == "SKIPPED" and bot.session_clean("2026-12-07") is False
        assert bot.fills("2026-12-07") == [] and bot.book_state("O02")["put"] is None
        assert [a["cause"] for a in bot.alerts("2026-12-07")] == ["skip:DECIDE"]
        bot.run_due(ny("2026-12-07 16:40"))                                       # never chased, never said twice
        assert [a["cause"] for a in bot.alerts("2026-12-07")] == ["skip:DECIDE"]
        assert bot.run_phase("2026-12-07", "DECIDE", ny("2026-12-07 15:50"))["status"] == "DONE"   # already final
        assert bot.fills("2026-12-07") == []
    finally:
        bot.close()


def test_a_long_sleep_is_caught_up_in_full_with_one_summary(tmp_path):
    bot, m, note = make_bot(tmp_path)
    try:
        run_session(bot, m, "2026-12-07")
        sent = len(note.sent)
        m.now = ny("2026-12-21 10:05")
        out = bot.run_due(m.now)
        days = [f"{d:%Y-%m-%d}" for d in cal.sessions("2026-12-08", "2026-12-18")]
        assert out["skipped"] == [f"{d}:DECIDE" for d in days] and out["failed"] == []
        for d in days:
            assert [bot.phase_status(d, p) for p in clock.PHASES] == ["DONE", "SKIPPED", "DONE", "DONE"]
        assert bot.phase_status("2026-12-21", "OPEN_BOOK") == "DONE"
        new = note.sent[sent:]
        assert len(new) == 1 and new[0][1] == "Options bot [SHADOW]: caught up 9 session(s)"
        assert "2026-12-08 to 2026-12-18" in new[0][2] and "UNPROVEN" in new[0][2]
        assert bot.book_state("O02")["put"] is None                              # 12-08's put expired or was assigned
        assert bot.ledger.mark("2026-12-18", "O01") is not None
    finally:
        bot.close()


def test_running_each_phase_twice_changes_nothing_and_sends_once(tmp_path):
    bot, m, note = make_bot(tmp_path)
    try:
        days = ["2026-12-07", "2026-12-08"]
        run_days(bot, m, days)
        first, sent = bot.ledger.dump(), list(note.sent)
        run_days(bot, m, days)
        for d in days:
            for phase in clock.PHASES:
                m.now = clock.times(d)[phase] + pd.Timedelta(minutes=2)
                bot.run_due(m.now)
        again = bot.ledger.dump()
        again["flags"] = [f for f in again["flags"] if f["name"] != "first_run"]
        assert again == first and note.sent == sent
        titles = [t for _, t, _ in sent]
        assert len(titles) == len(set(titles))
    finally:
        bot.close()


def test_todays_decision_comes_first_and_a_live_run_holds_bookkeeping_in_quiet_windows(tmp_path):
    bot, m, note = make_bot(tmp_path)
    try:
        run_session(bot, m, "2026-12-07")
        m.now = ny("2026-12-08 15:47")
        plan = bot.plan(m.now, live=True)
        assert plan == [(pd.Timestamp("2026-12-08"), "DECIDE", "run")]           # the open waits: a quiet window
        out = bot.run_due(m.now, live_clock=lambda: m.now)
        assert out["ran"] == ["2026-12-08:DECIDE"] and bot.phase_status("2026-12-08", "OPEN_BOOK") is None
        m.now = ny("2026-12-08 16:25")
        out = bot.run_due(m.now, live_clock=lambda: m.now)
        assert out["ran"] == ["2026-12-08:OPEN_BOOK", "2026-12-08:CLOSE_BOOK"]
    finally:
        bot.close()


def test_a_decision_made_before_the_previous_close_was_booked_closes_out_but_sells_nothing(tmp_path):
    bot, m, note = make_bot(tmp_path)
    try:
        run_session(bot, m, "2026-12-07")
        run_phase(bot, m, "2026-12-08", "OPEN_BOOK")
        run_phase(bot, m, "2026-12-08", "DECIDE")
        # asleep through 12-08's close; awake at 15:46 on 12-09: today's decision first
        m.now = ny("2026-12-09 15:46")
        out = bot.run_due(m.now)
        assert out["ran"][0] == "2026-12-09:DECIDE"
        steps = [(x["book"], x["step"]) for x in bot.fills("2026-12-09") if x["phase"] == "DECIDE"]
        assert ("O02", "close_out") in steps and ("O02", "sale") not in steps
        d = bot.ledger.decision("2026-12-09", "O02")["decision"]
        assert d["problems"] == ["the close of 2026-12-08 is not booked yet, so the book's value and kill rules are not "
                                 "known"]
        assert bot.phase_status("2026-12-08", "CLOSE_BOOK") == "DONE"            # caught up afterwards, in order
        run_phase(bot, m, "2026-12-09", "CHECK", minutes=60)
        assert bot.self_check("2026-12-09")["differences"] == []
        assert bot.book_state("O02")["put"] is None
    finally:
        bot.close()


# =====================================================================================================================
# 14.6 fail closed: each cause of the cards' rule 11 means no sale, one logged reason and one alert
# =====================================================================================================================
def _friday(tmp_path, market):
    """Friday 2026-12-11 as the first session: O01 and O02 both sell."""
    cfg = real_config("2026-12-11")
    bot, m, note = make_bot(tmp_path, market, cfg=cfg)
    run_phase(bot, m, "2026-12-11", "OPEN_BOOK")
    run_phase(bot, m, "2026-12-11", "DECIDE")
    return bot, m, note


def _sold(bot, day="2026-12-11"):
    return sorted({x["book"] for x in bot.fills(day) if x["step"] == "sale"})


def _one_alert(bot, m, day="2026-12-11"):
    """The rest of the day; then the day's fail-closed alerts (there must be exactly one when anything failed)."""
    for phase in ("CLOSE_BOOK", "CHECK"):
        run_phase(bot, m, day, phase)
    return [a for a in bot.alerts(day) if a["cause"] == "fail_closed"]


def test_with_every_input_good_every_book_sells_and_the_session_is_clean(tmp_path):
    bot, m, note = _friday(tmp_path, FakeMarket())
    try:
        # all but the monthly put (O01.n3, sold on the monthly expiry) and the single-night put (O02.n4: not on Fridays)
        assert _sold(bot) == sorted(b.book for b in bot.cfg.books if b.book not in ("O01.n3", "O02.n4"))
        assert _one_alert(bot, m) == [] and bot.session_clean("2026-12-11") is True
    finally:
        bot.close()


def test_fail_closed_when_the_reference_bar_is_missing(tmp_path):
    m = FakeMarket()
    m.no_bars_after = ny("2026-12-11 15:20")
    bot, m, note = _friday(tmp_path, m)
    try:
        assert _sold(bot) == []
        d = bot.ledger.decision("2026-12-11", "O01")["decision"]
        assert d["problems"] == ["no reference price (no SPY bar ending 30 to 40 minutes before the close)"]
        assert len(_one_alert(bot, m)) == 1 and bot.session_clean("2026-12-11") is False
        assert not any(c[0] == "chain" for c in m.calls if isinstance(c, tuple))     # nothing to bound the chain
    finally:
        bot.close()


def test_fail_closed_when_the_chain_fails_three_times_and_not_when_the_third_try_works(tmp_path):
    m = FakeMarket()
    m.fail_times["chain"] = 3
    bot, m, note = _friday(tmp_path, m)
    try:
        assert m.calls.count("chain") == 3 and _sold(bot) == []
        assert "the chain request failed after 3 tries" in bot.ledger.decision("2026-12-11", "O02")["decision"]["problems"][0]
        assert len(_one_alert(bot, m)) == 1 and bot.session_clean("2026-12-11") is False
    finally:
        bot.close()
    m2 = FakeMarket()
    m2.fail_times["chain"] = 2
    bot2, m2, _ = _friday(tmp_path / "b", m2)
    try:
        assert m2.calls.count("chain") == 3 and "O01" in _sold(bot2) and "O02" in _sold(bot2)
    finally:
        bot2.close()


def test_fail_closed_when_no_expiry_or_strike_fits(tmp_path):
    m = FakeMarket()
    m.hide = {engine.occ_symbol("SPY", d.date(), "P", k) for d in cal.sessions("2026-12-14", "2026-12-18")
              for k in range(600, 800)}
    bot, m, note = _friday(tmp_path, m)
    try:
        assert _sold(bot) == []
        assert bot.ledger.decision("2026-12-11", "O01")["decision"]["problems"] == [
            "no listed expiry fits its rule (next_week_last)"]
        assert bot.ledger.decision("2026-12-11", "O02")["decision"]["problems"] == [
            "no listed expiry fits its rule (next_session)"]                         # 12-21: past the 5-day limit
        assert len(_one_alert(bot, m)) == 1
    finally:
        bot.close()


def test_fail_closed_when_the_chosen_quote_is_not_usable(tmp_path):
    m = FakeMarket()
    ref = m.price("2026-12-11")
    for exp in ("2026-12-14", "2026-12-18"):
        sym = _symbol(exp, float(int(ref)))
        m.overrides[sym] = {"bp": 5.0, "ap": 5.1, "bs": 10, "as": 10, "t": "2026-12-11T20:10:00Z"}    # 15:10: stale
    bot, m, note = _friday(tmp_path, m)
    try:
        assert "O01" not in _sold(bot) and "O02" not in _sold(bot) and "O01.n1" in _sold(bot)
        assert "older than 20 minutes" in bot.ledger.decision("2026-12-11", "O01")["decision"]["problems"][0]
        alerts = _one_alert(bot, m)
        assert len(alerts) == 1 and bot.session_clean("2026-12-11") is False
    finally:
        bot.close()


def test_fail_closed_when_the_calendar_and_the_chain_disagree_about_an_expiry(tmp_path):
    m = FakeMarket()
    ref = m.price("2026-12-18")
    for k in range(int(ref) - 10, int(ref) + 3):                                 # puts listed on Christmas Day
        sym = _symbol("2026-12-25", k)
        m.extra_symbols[sym] = {"latestQuote": {"bp": 5.0, "ap": 5.1, "bs": 10, "as": 10, "t": "2026-12-18T20:44:00Z"}}
    cfg = real_config("2026-12-18")
    bot, m, note = make_bot(tmp_path, m, cfg=cfg)
    try:
        run_phase(bot, m, "2026-12-18", "OPEN_BOOK")
        run_phase(bot, m, "2026-12-18", "DECIDE")
        assert "O01" not in _sold(bot, "2026-12-18") and "O02" in _sold(bot, "2026-12-18")
        assert bot.ledger.decision("2026-12-18", "O01")["decision"]["problems"] == [
            "the exchange calendar and the chain disagree: 2026-12-25 is listed as an expiry but is not a session"]
        assert len(_one_alert(bot, m, "2026-12-18")) == 1
    finally:
        bot.close()


def test_fail_closed_when_the_ledger_cannot_be_read(tmp_path, monkeypatch):
    from qlab.optionsbot import runner
    (tmp_path / "state.db").write_bytes(b"this is not a database" * 100)
    note, m = FakeNotifier(), FakeMarket()

    def hook(now, notifier, live_clock=None, deadline=None, root=None):
        bot = ob.OptionsBot(real_config(), ob.BotPaths(root), notifier, m)
        try:
            return bot.run_due(ny("2026-12-11 15:46"))
        finally:
            bot.close()
    out = runner.run(notifier=note, root=tmp_path, hook=hook)
    assert out["error"].startswith("DatabaseError") and m.calls == []           # nothing read, nothing decided
    assert len(note.sent) == 1 and "ledger could not be read" in note.sent[0][2] and "UNPROVEN" in note.sent[0][2]
    runner.run(notifier=note, root=tmp_path, hook=hook)
    assert len(note.sent) == 1                                                   # once a day


def test_a_changed_configuration_or_decision_code_sells_nothing_new_and_alerts_once(tmp_path, monkeypatch):
    cfg = real_config("2026-12-11")
    card = cfg.cards[0]
    changed = replace(card, matches=False, mismatch="params differ from the card's (moneyness)")
    bot, m, note = make_bot(tmp_path, cfg=replace(cfg, cards=(changed, cfg.cards[1])))
    try:
        run_phase(bot, m, "2026-12-11", "OPEN_BOOK")
        run_phase(bot, m, "2026-12-11", "DECIDE")
        sold = _sold(bot)
        assert not any(b.startswith("O01") for b in sold) and "O02" in sold
        assert [a["cause"] for a in bot.alerts("2026-12-11") if a["cause"].startswith("config")] == ["config:O01"]
        assert bot.alerts("2026-12-11") and not [a for a in bot.alerts("2026-12-11") if a["cause"] == "fail_closed"]
    finally:
        bot.close()
    from qlab.optionsbot import fingerprint
    real_decide = engine.decide

    def drifted(spec, state, inputs):                                           # a behaviour change in decide
        d = real_decide(spec, state, inputs)
        d.notes = d.notes + ["drift"]
        return d
    monkeypatch.setattr(engine, "decide", drifted)
    monkeypatch.setattr(fingerprint, "_CACHE", {})
    bot2, m2, note2 = make_bot(tmp_path / "b", cfg=real_config("2026-12-11"))
    try:
        assert bot2.fingerprint_state(bot2.cfg.cards[0]) == "CHANGED"
        run_phase(bot2, m2, "2026-12-11", "OPEN_BOOK")
        run_phase(bot2, m2, "2026-12-11", "DECIDE")
        assert _sold(bot2) == []
        assert sorted(a["cause"] for a in bot2.alerts("2026-12-11")) == ["fingerprint:O01", "fingerprint:O02"]
    finally:
        bot2.close()


def test_one_contract_that_does_not_fit_is_said_once_when_it_starts(tmp_path):
    bot, m, note = make_bot(tmp_path)
    try:
        with bot.ledger.tx() as con:                                            # O02.n2 has lost most of its cash
            bot.ledger.add_events(con, "2026-12-04", 0, "OPEN_BOOK", "O02.n2", [("interest", -40000.0, {})])
        run_days(bot, m, ["2026-12-07", "2026-12-08"])
        assert [a["cause"] for a in bot.alerts() if a["cause"].startswith("nofit")] == ["nofit:O02.n2"]
        assert "one contract does not fit" in bot.ledger.decision("2026-12-08", "O02.n2")["decision"]["problems"]
    finally:
        bot.close()


# =====================================================================================================================
# 14.7 the nightly self-check
# =====================================================================================================================
def test_a_matching_replay_passes(tmp_path):
    bot, m, note = make_bot(tmp_path)
    try:
        run_days(bot, m, ["2026-12-07", "2026-12-08"])
        for d in ("2026-12-07", "2026-12-08"):
            sc = bot.self_check(d)
            assert sc["compared"] and sc["differences"] == []
            assert json.loads(bot.ledger.phase(d, "CHECK")["detail"])["self_check"]["differences"] == []
        assert not [a for a in bot.alerts() if a["cause"] == "check:mismatch"]
    finally:
        bot.close()


def _until_close(bot, m, day):
    for ph in ("OPEN_BOOK", "DECIDE", "CLOSE_BOOK"):
        run_phase(bot, m, day, ph)


@pytest.mark.parametrize("plant", ["fill_price", "inputs_file", "decide_changed"])
def test_a_planted_difference_is_caught(tmp_path, monkeypatch, plant):
    bot, m, note = make_bot(tmp_path)
    try:
        _until_close(bot, m, "2026-12-07")
        if plant == "fill_price":
            row = bot.ledger.con.execute("SELECT rowid, data FROM events WHERE book='O02' AND kind='sale'").fetchone()
            data = json.loads(row["data"])
            data["price"] = data["price"] + 0.05
            with bot.ledger.tx() as con:
                con.execute("UPDATE events SET data=? WHERE rowid=?", (json.dumps(data), row["rowid"]))
        elif plant == "inputs_file":
            path = bot.paths.inputs / "2026-12-07.json.gz"
            rec = json.loads(gzip.decompress(path.read_bytes()))
            rec["reference"] = 1.0
            path.write_bytes(gzip.compress(json.dumps(rec).encode(), mtime=0))
            bot._records.clear()
        else:
            real = engine.decide

            def other(spec, state, inputs):
                d = real(spec, state, inputs)
                for a in d.actions:
                    a["price"] = a["price"] + 0.01
                return d
            monkeypatch.setattr(engine, "decide", other)
        run_phase(bot, m, "2026-12-07", "CHECK")
        sc = json.loads(bot.ledger.phase("2026-12-07", "CHECK")["detail"])["self_check"]
        assert sc["differences"]
        assert bot.session_clean("2026-12-07") is False
        assert [a["cause"] for a in bot.alerts("2026-12-07") if a["cause"] == "check:mismatch"] == ["check:mismatch"]
        assert any(i["cause"] == "check:mismatch" for i in bot.ledger.incidents())
        assert any("self-check" in t for _, t, _ in note.sent)
    finally:
        bot.close()


def test_the_inputs_file_holds_what_the_decision_read_and_its_sha_is_in_the_ledger(tmp_path):
    import hashlib
    bot, m, note = make_bot(tmp_path)
    try:
        run_phase(bot, m, "2026-12-07", "OPEN_BOOK")
        run_phase(bot, m, "2026-12-07", "DECIDE")
        path = bot.paths.inputs / "2026-12-07.json.gz"
        row = bot.ledger.inputs("2026-12-07")
        assert hashlib.sha256(path.read_bytes()).hexdigest() == row["sha256"]
        rec = json.loads(gzip.decompress(path.read_bytes()))
        assert rec["moment"] == "2026-12-07T15:46:00-05:00" and rec["rate"] == 0.04
        assert rec["reference"] == m.price("2026-12-07") and rec["bars_end"] == "2026-12-07T15:30:00-05:00"
        assert all(pd.Timestamp(b["t"]) + pd.Timedelta(minutes=1) <= ny("2026-12-07 15:30") for b in rec["bars"])
        chain = [c for c in m.calls if isinstance(c, tuple) and c[0] == "chain"]
        ref = rec["reference"]
        assert chain == [("chain", pytest.approx(0.93 * ref), pytest.approx(1.01 * ref), "2026-12-07", "2027-01-21")]
        assert rec["chain"] and set(rec["extra"]) == set()
        assert rec["requests"][0]["what"] == "spy_minute_bars"
        # every open put the chain does not return (here: SPY jumps, so all of them are outside the strike band) is
        # read by its symbol
        for ph in ("CLOSE_BOOK", "CHECK"):
            run_phase(bot, m, "2026-12-07", ph)
        held = {bot.book_state(b.book)["put"]["symbol"] for b in bot.cfg.books if bot.book_state(b.book)["put"]}
        assert held
        m.prices[pd.Timestamp("2026-12-08")] = 760.0
        run_phase(bot, m, "2026-12-08", "OPEN_BOOK")
        run_phase(bot, m, "2026-12-08", "DECIDE")
        rec8 = json.loads(gzip.decompress((bot.paths.inputs / "2026-12-08.json.gz").read_bytes()))
        assert set(rec8["extra"]) == held and not held & set(rec8["chain"])
        assert ("snapshots", tuple(sorted(held))) in m.calls
    finally:
        bot.close()


# =====================================================================================================================
# 14.8 kill rules
# =====================================================================================================================
def _set_excess(bot, book: str, values: dict) -> None:
    with bot.ledger.tx() as con:
        for day, x in values.items():
            con.execute("UPDATE marks SET excess=? WHERE session=? AND book=?", (x, day, book))


def test_kill_rule_a_flags_asks_and_suspends_once_each_and_resume_restarts_its_peak(tmp_path):
    bot, m, note = make_bot(tmp_path)
    try:
        days = [f"{d:%Y-%m-%d}" for d in cal.sessions("2026-12-07", "2026-12-11")]
        run_days(bot, m, days)
        spec = bot.cfg.book("O01")
        _set_excess(bot, "O01", {days[0]: 0.0, days[1]: -0.05, days[2]: -0.05, days[3]: 0.0, days[4]: 0.0})
        assert bot.rule_a_fall("O01") == pytest.approx(1 - 0.95 * 0.95)          # 9.75%
        bot._rule_a(spec, days[4])
        bot._rule_a(spec, days[4])
        assert [a["cause"] for a in bot.alerts(days[4]) if a["cause"].startswith("kill:O01:A")] == ["kill:O01:A:flag"]
        _set_excess(bot, "O01", {days[3]: -0.10})
        bot._rule_a(spec, days[4])
        assert "kill:O01:A:review" in [a["cause"] for a in bot.alerts(days[4])]
        assert not bot.ledger.get_flag("suspended:O01")
        _set_excess(bot, "O01", {days[4]: -0.12})
        bot._rule_a(spec, days[4])
        assert bot.ledger.get_flag("suspended:O01")["why"].startswith("kill rule A")
        assert bot.book_state("O01")["suspended"] is True and bot.book_state("O02")["suspended"] is False
        assert sum(a["cause"] == "suspend:O01" for a in bot.alerts()) == 1
        # suspended: the next decision buys back the open put and sells nothing; its neighbours carry on
        assert bot.book_state("O01")["put"] is not None
        run_phase(bot, m, "2026-12-14", "OPEN_BOOK")
        run_phase(bot, m, "2026-12-14", "DECIDE")
        steps = [(x["book"], x["step"]) for x in bot.fills("2026-12-14")]
        assert ("O01", "close_out") in steps and ("O01", "sale") not in steps
        assert bot.book_state("O01")["put"] is None and bot.book_state("O01.n1")["put"] is not None
        for ph in ("CLOSE_BOOK", "CHECK"):
            run_phase(bot, m, "2026-12-14", ph)
        assert bot._fold("O01.control")["shares"] == pytest.approx(0.0)          # its control holds no shares
        ok, text = bot.resume("O01", owner_yes=False)
        assert not ok and "refused" in text
        assert bot.resume("O01.n1", owner_yes=True)[0] is False
        ok, text = bot.resume("O01", owner_yes=True)
        assert ok and "2026-12-14" in text
        assert not bot.ledger.get_flag("suspended:O01") and bot.rule_a_fall("O01") == 0.0
        assert bot.resume("O01", owner_yes=True)[0] is False                     # not suspended any more
    finally:
        bot.close()


def test_kill_rules_c_k_and_x_flag_then_ask_the_owner_once_each(tmp_path):
    bot, m, note = make_bot(tmp_path)
    try:
        run_days(bot, m, ["2026-12-07", "2026-12-08"])
        spec, T = bot.cfg.book("O02"), "2026-12-08"
        prior = [f"{d:%Y-%m-%d}" for d in cal.sessions("2026-09-01", "2026-12-04")][-50:]
        with bot.ledger.tx() as con:
            con.execute("DELETE FROM cycles")
            for i, d in enumerate(prior):                                         # 50 cycles, costs above the flag
                bot.ledger.put_cycle(con, "O02", d, d, 0.0, 0.0, 0.0, 0.00006, {})
            bot.ledger.put_cycle(con, "O02", "2026-12-07", "2026-12-08", -0.02, 0.025, -0.045, 0.00006, {})
        st = bot._kill_rules(spec, T)
        assert st["C"][60] == pytest.approx(-0.045) and st["K"] == pytest.approx(0.00006)
        causes = [a["cause"] for a in bot.alerts(T)]
        assert "kill:O02:C60:flag" in causes and "kill:O02:K:flag" in causes
        assert "kill:O02:C60:review" not in causes and "kill:O02:K:review" not in causes
        with bot.ledger.tx() as con:                                            # X: 11 of the latest 100 fail
            for i in range(100):
                bot.ledger.put_fill_check(con, "2026-12-08", "O02", f"SPY261201P00{i:03d}000", "sell", 1.0,
                                          "fail" if i >= 89 else "pass", 0.9, 1.1, 3)
        bot._kill_rules(spec, T)
        assert "kill:O02:X:flag" in [a["cause"] for a in bot.alerts(T)]
        assert bot.kill_state(spec, T)["X"] == {"checked": 100, "failed": 11}
        with bot.ledger.tx() as con:
            con.execute("UPDATE cycles SET lead=-0.07, cost=0.0001 WHERE book='O02' AND end='2026-12-08'")
            con.execute("UPDATE cycles SET cost=0.0001 WHERE book='O02'")
            for i in range(100):                                                  # X: 26 of 100 checked fills fail
                bot.ledger.put_fill_check(con, "2026-12-08", "O02", f"SPY261201P00{i:03d}000", "sell", 1.0,
                                          "fail" if i >= 74 else "pass", 0.9, 1.1, 3)
        bot._kill_rules(spec, T)
        bot._kill_rules(spec, T)
        causes = [a["cause"] for a in bot.alerts(T)]
        for c in ("kill:O02:C60:review", "kill:O02:K:review", "kill:O02:X:review", "kill:O02:X:flag"):
            assert causes.count(c) == 1                                          # each said once, when it started
        assert not bot.ledger.get_flag("suspended:O02")                         # C, K and X never suspend
        assert bot.cfg.card("O01").kill["K"] == {"cycles": 50.0, "flag": 0.00024, "review": 0.00048}
        assert bot.cfg.card("O02").kill["K"] == {"cycles": 50.0, "flag": 0.000048, "review": 0.000095}
    finally:
        bot.close()


def test_a_checkpoint_with_t_at_or_below_minus_two_suspends_by_rule_f(tmp_path):
    T = "2026-12-18"
    first = cal.sessions("2025-11-01", T)[-252]
    cfg = real_config(f"{first:%Y-%m-%d}")
    bot, m, note = make_bot(tmp_path, cfg=cfg)
    try:
        prev = f"{cal.previous_session(pd.Timestamp(T)):%Y-%m-%d}"
        for ph in clock.PHASES:
            bot.ledger.set_phase(prev, ph, "DONE", {})
        rng = np.random.default_rng(1)
        ends = [f"{d:%Y-%m-%d}" for d in cal.sessions("2026-01-01", "2026-12-17")][::5][:40]
        with bot.ledger.tx() as con:
            for d in ends:
                bot.ledger.put_cycle(con, "O01", d, d, 0.0, 0.0, -0.002 + 0.0005 * float(rng.normal()), None, {})
        run_phase(bot, m, T, "OPEN_BOOK")
        bot.run_due(ny(f"{T} 16:00"))                                             # the decision skipped
        run_phase(bot, m, T, "CLOSE_BOOK")
        run_phase(bot, m, T, "CHECK")
        (cp,) = bot.ledger.checkpoints("O01")
        assert cp["number"] == 1 and cp["result"] == "retire" and cp["t"] <= -2.0
        assert bot.ledger.get_flag("suspended:O01")["why"].startswith("kill rule F")
        assert any("forward-test checkpoint 1, O01" in t for _, t, _ in note.sent)
        (cp2,) = bot.ledger.checkpoints("O02")
        assert cp2["result"] == "running" and cp2["t"] is None                    # no cycles: nothing to say yet
    finally:
        bot.close()


def test_a_checkpoint_counts_the_cycle_that_ends_on_its_own_session(tmp_path):
    T = "2026-12-08"
    first = cal.sessions("2025-11-01", T)[-252]
    bot, m, note = make_bot(tmp_path, cfg=real_config(f"{first:%Y-%m-%d}"))
    try:
        for ph in clock.PHASES:
            bot.ledger.set_phase("2026-12-04", ph, "DONE", {})
        run_days(bot, m, ["2026-12-07", T])
        (cp,) = bot.ledger.checkpoints("O02")
        assert cp["session"] == T and cp["cycles"] == 1 == len(bot.cycles("O02"))
        assert cp["result"] == "running" and cp["t"] is None                     # fewer than ten cycles: no t yet
    finally:
        bot.close()


def test_the_week_reports_the_control_at_other_costs_and_the_bids_below_intrinsic(tmp_path):
    bot, m, note = make_bot(tmp_path)
    try:
        run_days(bot, m, [f"{d:%Y-%m-%d}" for d in cal.sessions("2026-12-07", "2026-12-11")])
        cc = bot.control_costs("O02")
        trades = [e for e in bot.ledger.events("O02.control") if e["kind"] == "control_trade"]
        assert cc["half_cent"] == pytest.approx(sum(0.005 * abs(e["data"]["delta"]) for e in trades))
        assert cc["bp_1_5"] == pytest.approx(sum(1.5e-4 * abs(e["data"]["delta"]) * e["data"]["price"] for e in trades))
        week = next(b for _, t, b in note.sent if t.endswith("the week to 2026-12-11"))
        assert "O02 against its control at other control costs (description only)" in week
        assert "bids below intrinsic value at a decision so far: 0" in week
        with bot.ledger.tx() as con:                                            # a decision that saw one
            row = bot.ledger.decision("2026-12-11", "O02")
            row["decision"]["notes"] = ["bid below intrinsic"]
            bot.ledger.put_decision(con, "2026-12-11", "O02", row["spec"], row["state"], row["decision"])
        assert bot.below_intrinsic("O02") == 1 and bot.below_intrinsic("O01") == 0
        assert "bids below intrinsic 1" in ob.format_status(bot.status())
    finally:
        bot.close()


def test_a_suspended_books_control_holds_no_shares_even_while_its_buy_back_keeps_failing(tmp_path):
    """Card O01, "Suspension": the open put is bought back at the next usable quote, nothing new is sold, and the
    control holds no shares, until the owner's resume."""
    bot, m, note = make_bot(tmp_path)
    try:
        run_days(bot, m, [f"{d:%Y-%m-%d}" for d in cal.sessions("2026-12-07", "2026-12-11")])
        held = bot.book_state("O01")["put"]["symbol"]
        assert bot._fold("O01.control")["shares"] > 30
        bot.ledger.set_flag("suspended:O01", {"session": "2026-12-11", "why": "kill rule A: made up"})
        m.hide = {held}                                                          # its quote is gone: no buy-back
        run_session(bot, m, "2026-12-14")
        assert bot.book_state("O01")["put"]["symbol"] == held                   # still open
        assert "could not be bought back" in bot.ledger.decision("2026-12-14", "O01")["decision"]["problems"][0]
        assert bot._fold("O01.control")["shares"] == pytest.approx(0.0)         # yet the control holds nothing
        assert bot._fold("O01.n4.control")["shares"] > 30                       # neighbours are never suspended
        ok, _ = bot.resume("O01", owner_yes=True)
        m.hide = set()
        run_session(bot, m, "2026-12-15")                                        # resumed: the delta again
        assert bot._fold("O01.control")["shares"] > 30
    finally:
        bot.close()


def test_spys_bars_get_three_tries_like_the_chain(tmp_path):
    m = FakeMarket()
    m.fail_times["spy_minute_bars"] = 2
    bot, m, note = make_bot(tmp_path, m, cfg=real_config("2026-12-11"))
    try:
        run_phase(bot, m, "2026-12-11", "OPEN_BOOK")
        run_phase(bot, m, "2026-12-11", "DECIDE")
        assert m.calls.count("spy_minute_bars") == 3
        assert {"O01", "O02"} <= {f["book"] for f in bot.fills("2026-12-11") if f["step"] == "sale"}
    finally:
        bot.close()
    m2 = FakeMarket()
    m2.fail_times["spy_minute_bars"] = 3
    bot2, m2, _ = make_bot(tmp_path / "b", m2, cfg=real_config("2026-12-11"))
    try:
        run_phase(bot2, m2, "2026-12-11", "OPEN_BOOK")
        run_phase(bot2, m2, "2026-12-11", "DECIDE")
        assert m2.calls.count("spy_minute_bars") == 3 and not bot2.fills("2026-12-11")
        assert "after 3 tries" in json.loads(bot2.ledger.phase("2026-12-11", "DECIDE")["detail"])["problems"][0]
    finally:
        bot2.close()


def test_check_waits_for_the_previous_sessions_check(tmp_path):
    bot, m, note = make_bot(tmp_path)
    try:
        for d in ("2026-12-07", "2026-12-08"):
            for ph in ("OPEN_BOOK", "DECIDE", "CLOSE_BOOK"):
                run_phase(bot, m, d, ph)
        res = run_phase(bot, m, "2026-12-08", "CHECK")
        assert res["status"] == "RETRY" and "CHECK of 2026-12-07 is not done yet" in res["why"]
        assert run_phase(bot, m, "2026-12-07", "CHECK", minutes=60)["status"] == "DONE"
        assert run_phase(bot, m, "2026-12-08", "CHECK")["status"] == "DONE"
        assert [(c["start"], c["end"]) for c in bot.cycles("O02")] == [("2026-12-07", "2026-12-08")]
    finally:
        bot.close()


def test_kill_rule_fs_suspension_commits_with_the_check_so_a_crash_after_it_cannot_lose_it(tmp_path, monkeypatch):
    T = "2026-12-18"
    first = cal.sessions("2025-11-01", T)[-252]
    bot, m, note = make_bot(tmp_path, cfg=real_config(f"{first:%Y-%m-%d}"))
    try:
        prev = f"{cal.previous_session(pd.Timestamp(T)):%Y-%m-%d}"
        for ph in clock.PHASES:
            bot.ledger.set_phase(prev, ph, "DONE", {})
        ends = [f"{d:%Y-%m-%d}" for d in cal.sessions("2026-01-01", "2026-12-17")][::5][:40]
        rng = np.random.default_rng(2)
        with bot.ledger.tx() as con:
            for d in ends:
                bot.ledger.put_cycle(con, "O01", d, d, 0.0, 0.0, -0.002 + 0.0005 * float(rng.normal()), None, {})
        run_phase(bot, m, T, "OPEN_BOOK")
        bot.run_due(ny(f"{T} 16:00"))
        run_phase(bot, m, T, "CLOSE_BOOK")
        real_alert = bot.alert

        def crash(session, cause, *a, **k):                                     # the run dies right after the commit
            if cause.startswith("suspend:"):
                raise RuntimeError("stopped")
            return real_alert(session, cause, *a, **k)
        monkeypatch.setattr(bot, "alert", crash)
        with pytest.raises(RuntimeError):
            run_phase(bot, m, T, "CHECK")
        assert bot.phase_status(T, "CHECK") == "DONE"
        assert bot.ledger.get_flag("suspended:O01")["why"].startswith("kill rule F")
        assert bot.ledger.checkpoints("O01")[0]["result"] == "retire"
    finally:
        bot.close()


def test_the_week_says_how_spy_did(tmp_path):
    m = FakeMarket(prices={"2026-12-04": 699.0, "2026-12-07": 700.0, "2026-12-11": 707.0, "2026-12-14": 705.0,
                           "2026-12-18": 714.0})
    bot, m, note = make_bot(tmp_path, m)
    try:
        run_days(bot, m, [f"{d:%Y-%m-%d}" for d in cal.sessions("2026-12-07", "2026-12-18")])
        weeks = {t: b for _, t, b in note.sent if "the week to" in t}
        first = weeks["Options bot [SHADOW]: the week to 2026-12-11"].splitlines()[0]
        assert first == "SPY: $707.25 at the close, +1.00% this week, +1.00% since the bot's first close ($700.25 on " \
                        "2026-12-07; the price alone)."
        second = weeks["Options bot [SHADOW]: the week to 2026-12-18"].splitlines()[0]
        assert second == f"SPY: $714.25 at the close, {714.25 / 707.25 - 1:+.2%} this week, " \
                         f"{714.25 / 700.25 - 1:+.2%} since the bot's first close ($700.25 on 2026-12-07; the price alone)."
    finally:
        bot.close()


# =====================================================================================================================
# 14.11 messages: fixed texts, and every message says SHADOW and UNPROVEN
# =====================================================================================================================
def test_the_messages_of_a_day_have_fixed_texts(tmp_path):
    m = FakeMarket(prices={"2026-12-11": 700.40})
    o01, o02 = _symbol("2026-12-18", 700), _symbol("2026-12-14", 700)
    m.overrides[o01] = {"bp": 5.10, "ap": 5.20, "bs": 10, "as": 10, "t": "2026-12-11T20:44:00Z"}
    m.overrides[o02] = {"bp": 2.05, "ap": 2.10, "bs": 10, "as": 10, "t": "2026-12-11T20:44:00Z"}
    cfg = real_config("2026-12-11")
    bot, m, note = make_bot(tmp_path, m, cfg=cfg)
    try:
        run_phase(bot, m, "2026-12-11", "OPEN_BOOK")
        run_phase(bot, m, "2026-12-11", "DECIDE")
        (msg,) = [x for x in note.sent if "decisions" in x[1]]
        assert msg == ("INFO", "Options bot [SHADOW]: decisions at 15:45, 2026-12-11", (
            "O01 UNPROVEN, the weekly put:\n"
            "  sold 1 SPY put, strike 700, expiring Fri 18 Dec, at $5.10 (the bid): a credit of $510.00 (the week's "
            "last session)\n"
            "  fees $0.08\n"
            "O02 UNPROVEN, the one-session put:\n"
            "  sold 1 SPY put, strike 700, expiring Mon 14 Dec, at $2.05 (the bid): a credit of $205.00 (every "
            "session is a sale session)\n"
            "  fees $0.07\n"
            "\n"
            "PAPER trading, SHADOW stage: no order was sent anywhere.\n"
            "O01 and O02 are UNPROVEN: judged only forward, in shadow, against a control."))
        m.overrides[o01] = {"bp": 5.00, "ap": 5.04, "bs": 10, "as": 10, "t": "2026-12-11T21:19:00Z"}
        m.overrides[o02] = {"bp": 2.00, "ap": 2.04, "bs": 10, "as": 10, "t": "2026-12-11T21:19:00Z"}
        run_phase(bot, m, "2026-12-11", "CLOSE_BOOK")
        (close,) = [x for x in note.sent if "the close" in x[1]]
        o01_ctl = bot.ledger.mark("2026-12-11", "O01.control")["value"]
        o02_ctl = bot.ledger.mark("2026-12-11", "O02.control")["value"]
        o01_val = 100000 + 510 - 0.08 - 502.0
        o02_val = 100000 + 205 - 0.07 - 202.0
        assert close[0] == "INFO" and close[1] == "Options bot [SHADOW]: the close, 2026-12-11"
        assert close[2] == (
            "SPY's official close: $700.65.\n"
            "O01 UNPROVEN:\n"
            "  holding 1 SPY put, strike 700, expiring Fri 18 Dec, marked at $5.02\n"
            f"  the book {messages.money(o01_val)} ({messages.signed(o01_val - 100000)} today); its control "
            f"{messages.money(o01_ctl)} ({messages.signed(o01_ctl - 100000)} today)\n"
            f"  {messages.money(abs(o01_val - o01_ctl))} {'ahead of' if o01_val > o01_ctl else 'behind'} its control "
            "since the start\n"
            "O02 UNPROVEN:\n"
            "  holding 1 SPY put, strike 700, expiring Mon 14 Dec, marked at $2.02\n"
            f"  the book {messages.money(o02_val)} ({messages.signed(o02_val - 100000)} today); its control "
            f"{messages.money(o02_ctl)} ({messages.signed(o02_ctl - 100000)} today)\n"
            f"  {messages.money(abs(o02_val - o02_ctl))} {'ahead of' if o02_val > o02_ctl else 'behind'} its control "
            "since the start\n"
            "\n"
            "PAPER trading, SHADOW stage: no order was sent anywhere.\n"
            "O01 and O02 are UNPROVEN: judged only forward, in shadow, against a control.")
        assert o01_val == pytest.approx(bot.ledger.mark("2026-12-11", "O01")["value"])
    finally:
        bot.close()


def test_message_builders_have_fixed_texts():
    cfg = real_config()
    cards = cfg.cards
    o01 = cfg.card("O01")
    sev, title, body = messages.decide("2026-12-18", "15:45", [{
        "card": o01, "actions": [{"step": "close_out", "symbol": "SPY261218P00725000", "side": "buy", "n": 1,
                                  "price": 0.45},
                                 {"step": "sale", "symbol": "SPY261224P00728000", "side": "sell", "n": 1, "price": 6.0}],
        "fees": 0.11, "problems": [], "notes": ["bid below intrinsic"], "put_after": None,
        "reasons": {"sale": "the week's last session"}}], cards)
    assert (sev, title) == ("INFO", "Options bot [SHADOW]: decisions at 15:45, 2026-12-18")
    assert body == (
        "O01 UNPROVEN, the weekly put:\n"
        "  bought back 1 SPY put, strike 725, expiring Fri 18 Dec, at $0.45 (the ask): a debit of $45.00 (its expiry "
        "day)\n"
        "  sold 1 SPY put, strike 728, expiring Thu 24 Dec, at $6.00 (the bid): a credit of $600.00 (the week's last "
        "session)\n"
        "  fees $0.11\n"
        "  note: its put's bid is below the put's value if exercised now (an early assignment the shadow book does not "
        "simulate; counted)\n"
        "\n"
        "PAPER trading, SHADOW stage: no order was sent anywhere.\n"
        "O01 and O02 are UNPROVEN: judged only forward, in shadow, against a control.")
    sev, title, body = messages.decide("2026-12-16", "15:45", [{
        "card": o01, "actions": [], "fees": 0.0, "problems": ["one contract does not fit"], "notes": [],
        "put_after": {"symbol": "SPY261218P00728000", "n": 1}}], cards)
    assert sev == "WARNING" and body.splitlines()[:3] == [
        "O01 UNPROVEN, the weekly put:", "  no change: holding 1 SPY put, strike 728, expiring Fri 18 Dec",
        "  fail closed: one contract does not fit"]
    assert messages.open_book("2026-12-09", [], cards) is None
    sev, title, body = messages.open_book("2026-12-09", [{"card": o01, "shares": 100.0, "price": 691.5,
                                                          "cost": 10.37}], cards)
    assert title == "Options bot [SHADOW]: assigned shares sold at the open, 2026-12-09"
    assert body.splitlines()[0] == ("O01 UNPROVEN: sold the 100 shares its put's assignment left, at the official open "
                                    "$691.50 ($69,150.00, cost $10.37)")
    sev, title, body = messages.close_book("2026-12-08", 690.25, [{
        "card": o01, "put": None, "mark": None, "carried": False, "value": 99000.0, "change": -1000.0,
        "control_value": 99500.0, "control_change": -500.0, "lead": -500.0, "shares": 100.0,
        "expiry": ("assigned", {"symbol": "SPY261208P00700000", "n": 1, "strike": 700.0})}], cards)
    assert body.splitlines()[:6] == [
        "SPY's official close: $690.25.", "O01 UNPROVEN:",
        "  its SPY put, strike 700, expiring Tue 8 Dec was held to its expiry and assigned: 100 shares bought at "
        "$700.00, sold at the next open",
        "  holding 100 assigned shares until the next open",
        "  the book $99,000.00 (-$1,000.00 today); its control $99,500.00 (-$500.00 today)",
        "  $500.00 behind its control since the start"]
    sev, title, body = messages.alert("WARNING", "x happened", "Because.", cards)
    assert title == "Options bot [SHADOW]: x happened" and body == (
        "Because.\n\nPAPER trading, SHADOW stage: no order was sent anywhere.\n"
        "O01 and O02 are UNPROVEN: judged only forward, in shadow, against a control.")
    assert messages.contract("SPY261211P00725000") == "SPY put, strike 725, expiring Fri 11 Dec"
    assert messages.contract("SPY270115P00701500") == "SPY put, strike 701.5, expiring Fri 15 Jan"


def test_every_message_of_two_weeks_says_shadow_and_unproven(tmp_path):
    bot, m, note = make_bot(tmp_path)
    try:
        run_days(bot, m, [f"{d:%Y-%m-%d}" for d in cal.sessions("2026-12-07", "2026-12-18")])
        assert len(note.sent) >= 22                                             # 10 decisions, 10 closes, 2 weeks
        for sev, title, body in note.sent:
            assert title.startswith("Options bot [SHADOW]")
            assert "UNPROVEN" in body
        titles = [t for _, t, _ in note.sent]
        assert "Options bot [SHADOW]: the week to 2026-12-11" in titles
        assert "Options bot [SHADOW]: the week to 2026-12-18" in titles
        week = next(b for _, t, b in note.sent if t.endswith("the week to 2026-12-18"))
        assert "O01.n4 neighbour 4 (the owner's exits" in week and "Clean sessions:" in week
        assert all(m_["title"].startswith("Options bot [SHADOW]") for m_ in bot.ledger.messages())
        assert "Options bot: stage SHADOW (PAPER: no orders)" in ob.format_status(bot.status())
    finally:
        bot.close()
