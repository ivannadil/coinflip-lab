"""The options bot's pure part (research/drafts/options-1/SPEC.md sections 4 and 14.1 to 14.3): every function on
hand-made inputs, each card's steps on hand-made chains, and the look-ahead scramble test. No network, no files."""
from __future__ import annotations

import math
from datetime import date

import numpy as np
import pandas as pd
import pytest

from qlab import cal
from qlab.optionsbot import engine as e
from qlab.optionsbot.config import load

CONFIG = __import__("pathlib").Path(__file__).resolve().parents[1] / "config" / "optionsbot.yaml"

NY = "America/New_York"


def ny(text: str) -> pd.Timestamp:
    return pd.Timestamp(text, tz=NY)


def listed(start: str, end: str) -> list[date]:
    return [d.date() for d in cal.sessions(start, end)]


# =====================================================================================================================
# 14.1 the engine's functions
# =====================================================================================================================
def test_occ_symbols_parse_and_build_and_anything_else_is_refused():
    assert e.parse_occ("SPY261211P00725000") == e.Occ("SPY", date(2026, 12, 11), "P", 725.0)
    assert e.parse_occ("AAPL240119C00100500") == e.Occ("AAPL", date(2024, 1, 19), "C", 100.5)
    assert e.parse_occ("A270115P00000500").strike == 0.5
    assert e.occ_symbol("SPY", date(2026, 12, 11), "P", 725.0) == "SPY261211P00725000"
    assert e.occ_symbol("SPY", "2026-12-11", "P", 725) == "SPY261211P00725000"
    assert e.occ_symbol("SPY", pd.Timestamp("2026-12-11"), "C", 728.5) == "SPY261211C00728500"
    assert e.occ_symbol("SPY", "2026-12-11", "P", 725.0004) == "SPY261211P00725000"     # the nearest 0.001
    assert e.occ_symbol("SPY", "2026-12-11", "P", 725.0005) == "SPY261211P00725001"
    for sym in ("SPY261211P00725000", "SPY261224P00701500", "QQQ270115C00512000"):
        o = e.parse_occ(sym)
        assert e.occ_symbol(o.root, o.expiry, o.kind, o.strike) == sym
    for bad in ("spy261211P00725000", "SPY261211X00725000", "SPY261211P0072500", "SPY261311P00725000",
                "SPY260230P00725000", "SPY261211P00725000X", "SPY1261211P00725000", "TOOLONG261211P00725000",
                "SPY 261211P00725000", "261211P00725000", "", None, 725, "SPY261211P-0725000"):
        with pytest.raises(ValueError):
            e.parse_occ(bad)
    for args in (("spy", "2026-12-11", "P", 725), ("SPY1", "2026-12-11", "P", 725), ("SPY", "2026-12-11", "X", 725),
                 ("SPY", "2026-12-11", "P", -1), ("SPY", "2026-12-11", "P", 100000.0), ("SPY", "1999-12-31", "P", 1)):
        with pytest.raises(ValueError):
            e.occ_symbol(*args)


def test_standard_monthly_expiry_is_the_third_friday_or_the_session_before():
    assert e.standard_monthly_expiry(2026, 12) == date(2026, 12, 18)
    assert e.standard_monthly_expiry(2027, 1) == date(2027, 1, 15)          # 1 January (a holiday) still counts
    assert e.standard_monthly_expiry(2027, 3) == date(2027, 3, 19)
    assert e.standard_monthly_expiry(2022, 4) == date(2022, 4, 14)          # Good Friday 2022-04-15: Thursday


def test_sale_sessions_on_the_exchange_calendar():
    wl = lambda d: e.is_sale_session("week_last", d)                       # noqa: E731
    assert wl("2026-12-11") and not wl("2026-12-10") and not wl("2026-12-07")
    assert wl("2026-12-24")                                                   # Christmas on a Friday: Thursday
    assert wl("2026-12-31")                                                   # New Year's Day on a Friday
    assert wl("2027-03-25") and not wl("2027-03-26")                          # Good Friday 2027
    assert wl("2026-11-27") and not wl("2026-11-25")                          # the early close after Thanksgiving
    me = lambda d: e.is_sale_session("monthly_expiry", d)                  # noqa: E731
    assert me("2026-12-18") and not me("2026-12-11") and me("2022-04-14") and not me("2022-04-13")
    sn = lambda d: e.is_sale_session("single_night", d)                    # noqa: E731
    assert sn("2026-12-08") and sn("2026-12-10")
    assert not sn("2026-12-11") and not sn("2026-11-25") and not sn("2026-12-24") and not sn("2026-12-31")
    assert all(e.is_sale_session("every", d) for d in ("2026-12-07", "2026-12-24", "2026-11-27"))
    assert not e.is_sale_session("every", "2026-12-25") and not wl("2026-12-26")
    with pytest.raises(ValueError):
        e.is_sale_session("fortnightly", "2026-12-07")


def test_choose_expiry_by_each_rule_with_holidays_and_limits():
    L = listed("2026-11-20", "2027-01-31")
    # next_week_last: the latest listed date of the next calendar week
    assert e.choose_expiry("next_week_last", "2026-12-11", L, None) == date(2026, 12, 18)
    assert e.choose_expiry("next_week_last", "2026-12-18", L, None) == date(2026, 12, 24)     # Christmas Friday
    assert e.choose_expiry("next_week_last", "2026-12-24", L, None) == date(2026, 12, 31)     # New Year's Friday
    assert e.choose_expiry("next_week_last", "2026-12-31", L, None) == date(2027, 1, 8)
    assert e.choose_expiry("next_week_last", "2027-03-19", listed("2027-03-15", "2027-04-09"), None) == date(2027, 3, 25)
    assert e.choose_expiry("next_week_last", "2026-11-20", L, None) == date(2026, 11, 27)     # Thanksgiving week
    assert e.choose_expiry("next_week_last", "2026-12-11", [date(2026, 12, 14)], None) == date(2026, 12, 14)
    assert e.choose_expiry("next_week_last", "2026-12-11", [date(2026, 12, 11), date(2026, 12, 21)], None) is None
    # next_session: the earliest listed date after the session, within max_days
    assert e.choose_expiry("next_session", "2026-12-07", L, 5) == date(2026, 12, 8)
    assert e.choose_expiry("next_session", "2026-12-11", L, 5) == date(2026, 12, 14)          # Friday: Monday
    assert e.choose_expiry("next_session", "2026-11-25", L, 5) == date(2026, 11, 27)          # Thanksgiving
    assert e.choose_expiry("next_session", "2026-12-24", L, 5) == date(2026, 12, 28)          # four days
    assert e.choose_expiry("next_session", "2026-12-07", [date(2026, 12, 10)], 5) == date(2026, 12, 10)
    assert e.choose_expiry("next_session", "2026-12-07", [date(2026, 12, 12)], 5) == date(2026, 12, 12)  # 5 days
    assert e.choose_expiry("next_session", "2026-12-07", [date(2026, 12, 13)], 5) is None     # the 5-day limit
    assert e.choose_expiry("next_session", "2026-12-07", [date(2026, 12, 13)], None) == date(2026, 12, 13)
    assert e.choose_expiry("next_session", "2026-12-07", [date(2026, 12, 7)], 5) is None      # today is not after
    # second_session
    assert e.choose_expiry("second_session", "2026-12-07", L, 7) == date(2026, 12, 9)
    assert e.choose_expiry("second_session", "2026-12-11", L, 7) == date(2026, 12, 15)
    assert e.choose_expiry("second_session", "2026-12-24", L, 7) == date(2026, 12, 29)
    assert e.choose_expiry("second_session", "2026-12-07", [date(2026, 12, 8)], 7) is None
    assert e.choose_expiry("second_session", "2026-12-07", [date(2026, 12, 8), date(2026, 12, 15)], 7) is None
    # next_monthly
    assert e.choose_expiry("next_monthly", "2026-12-18", L, None) == date(2027, 1, 15)
    assert e.choose_expiry("next_monthly", "2026-11-20", L, None) == date(2026, 12, 18)
    assert e.choose_expiry("next_monthly", "2026-12-18", [date(2027, 1, 14)], None) is None
    assert e.choose_expiry("next_week_last", "2026-12-11", [], None) is None
    with pytest.raises(ValueError):
        e.choose_expiry("next_year", "2026-12-07", L, None)


def test_choose_strike_takes_the_highest_at_or_below_the_target_within_the_slack():
    assert e.choose_strike(728.08, [726, 727, 728, 729, 730]) == 728
    assert e.choose_strike(728.0, [727, 728, 729]) == 728                    # exactly at the target
    assert e.choose_strike(728.08, [728, 728.0, 727]) == 728                 # a repeated strike is one strike
    assert e.choose_strike(728.08, [729, 730]) is None                       # none at or below
    assert e.choose_strike(728.08, [720.0, 729]) is None                     # 720 < 728.08 x 0.99 = 720.7992
    assert e.choose_strike(728.08, [720.8]) == 720.8
    assert e.choose_strike(700, [693.0]) == 693.0 and e.choose_strike(700, [692.99]) is None
    assert e.choose_strike(700, []) is None


def _q(bid=6.0, ask=6.1, bs=5, as_=5, t=None, moment=ny("2026-12-11 15:45")):
    return {"bid": bid, "ask": ask, "bid_size": bs, "ask_size": as_,
            "t": (moment - pd.Timedelta(minutes=2)) if t is None else t}


def test_quote_problem_says_why_a_quote_cannot_be_filled():
    m = ny("2026-12-11 15:45")
    assert e.quote_problem(_q(), m, "sell", 1, 20) is None
    assert e.quote_problem(_q(), m, "buy", 5, 20) is None
    assert e.quote_problem(None, m, "sell", 1, 20) == "no quote"
    assert e.quote_problem(_q(bid=None), m, "buy", 1, 20) == "no bid or no ask"
    assert e.quote_problem(_q(ask=float("nan")), m, "buy", 1, 20) == "no bid or no ask"
    assert "not a usable quote" in e.quote_problem(_q(bid=6.2, ask=6.1), m, "buy", 1, 20)
    assert "not a usable quote" in e.quote_problem(_q(bid=0.0, ask=0.0), m, "buy", 1, 20)
    assert "not a usable quote" in e.quote_problem(_q(bid=-0.01, ask=0.05), m, "buy", 1, 20)
    assert e.quote_problem(_q(t=m), m, "sell", 1, 20) is None                                  # at the moment
    assert e.quote_problem(_q(t=m + pd.Timedelta(seconds=5)), m, "sell", 1, 20) is None    # the 5 s clock allowance
    assert e.quote_problem(_q(t=m + pd.Timedelta(seconds=6)), m, "sell", 1, 20) == "stamped after the decision moment"
    assert e.quote_problem(_q(t=m - pd.Timedelta(minutes=20)), m, "sell", 1, 20) is None
    assert e.quote_problem(_q(t=m - pd.Timedelta(minutes=20, seconds=1)), m, "sell", 1, 20) == "older than 20 minutes"
    assert e.quote_problem(_q(t=(m - pd.Timedelta(minutes=3)).tz_convert("UTC")), m, "sell", 1, 20) is None
    assert e.quote_problem({**_q(), "t": None}, m, "sell", 1, 20) == "no quote time"
    assert e.quote_problem(_q(bs=0), m, "sell", 1, 20) == "only 0 on the bid"
    assert e.quote_problem(_q(bs=0), m, "buy", 1, 20) is None                                  # the ask is used
    assert e.quote_problem(_q(as_=2), m, "buy", 3, 20) == "only 2 on the ask"
    assert e.quote_problem(_q(as_=None), m, "buy", 1, 20) == "no size on the ask"
    assert e.quote_problem(_q(as_=None, bs=None), m, "buy", 0, 20) is None             # n = 0: any size will do
    assert e.quote_problem(_q(bid=0.0, ask=0.05), m, "sell", 1, 20) == "bid below $0.01"
    assert e.quote_problem(_q(bid=0.0, ask=0.05), m, "buy", 1, 20) is None
    with pytest.raises(ValueError):
        e.quote_problem(_q(), m, "hold", 1, 20)


def test_contracts_fit_whole_in_the_cash():
    assert e.contracts_for(100000, 728) == 1
    assert e.contracts_for(145600, 728) == 2 and e.contracts_for(145599.99, 728) == 1
    assert e.contracts_for(72800, 728) == 1 and e.contracts_for(72799.99, 728) == 0
    assert e.contracts_for(0, 728) == 0 and e.contracts_for(-5, 728) == 0 and e.contracts_for(1e5, 0) == 0


def test_day_fees_sum_each_type_and_round_up_to_the_cent():
    roll = [{"side": "buy", "n": 1, "price": 0.4}, {"side": "sell", "n": 1, "price": 6.0}]
    assert e.day_fees(roll, "2026-12-11") == {"orf": 0.03, "occ": 0.05, "cat": 0.01, "sec": 0.02, "taf": 0.0,
                                              "total": 0.11}                               # O01's example
    assert e.day_fees(roll, "2027-01-08")["total"] == 0.12 and e.day_fees(roll, "2027-01-08")["taf"] == 0.01
    o02 = [{"side": "buy", "n": 1, "price": 0.1}, {"side": "sell", "n": 1, "price": 2.75}]
    assert e.day_fees(o02, "2026-12-11")["total"] == 0.10 and e.day_fees(o02, "2027-01-04")["total"] == 0.11
    assert e.day_fees([{"side": "buy", "n": 1, "price": 5.0}], "2026-12-11") == {
        "orf": 0.02, "occ": 0.03, "cat": 0.01, "sec": 0.0, "taf": 0.0, "total": 0.06}       # each rounded up
    three = e.day_fees([{"side": "sell", "n": 3, "price": 10.0}], "2027-01-04")
    assert three == {"orf": 0.05, "occ": 0.08, "cat": 0.01, "sec": 0.07, "taf": 0.01, "total": 0.22}
    assert e.day_fees([{"side": "sell", "n": 1, "price": 1.0}], "2026-12-31")["taf"] == 0.0   # the TAF's first day
    assert e.day_fees([{"side": "sell", "n": 1, "price": 1.0}], date(2027, 1, 1))["taf"] == 0.01
    assert e.day_fees([], "2026-12-11")["total"] == 0.0
    with pytest.raises(ValueError):
        e.day_fees([{"side": "short", "n": 1, "price": 1.0}], "2026-12-11")


def test_exits_expiry_and_interest():
    assert e.exit_signal(0.5, 2.0, 6.0, 3.0) == "take_profit"
    assert e.exit_signal(0.5, 2.0, 6.0, 3.01) is None
    assert e.exit_signal(0.5, 2.0, 6.0, 12.0) == "stop" and e.exit_signal(0.5, 2.0, 6.0, 11.99) is None
    assert e.exit_signal(None, None, 6.0, 0.01) is None
    assert e.exit_signal(0.5, None, 6.0, 20.0) is None and e.exit_signal(None, 2.0, 6.0, 0.5) is None
    assert e.expiry_outcome(725, 724.99) == "assigned"
    assert e.expiry_outcome(725, 724.991) == "expired" and e.expiry_outcome(725, 725) == "expired"
    assert e.expiry_outcome(725.5, 725.49) == "assigned" and e.expiry_outcome(725, 900) == "expired"
    assert e.night_interest(100000, 0.04, 3) == pytest.approx(100000 * 0.04 * 3 / 360)
    assert e.night_interest(100000, 0.0, 1) == 0.0


def test_black_scholes_a_known_value_the_implied_vol_and_its_clamps():
    p = e.bs_put(100, 100, 1.0, 0.05, 0.0, 0.2)
    assert p == pytest.approx(5.573526, abs=1e-6)                          # the textbook value (call 10.4506)
    call = 100 * 0.6368307 - 100 * math.exp(-0.05) * 0.5596177            # N(0.35), N(0.15)
    assert p == pytest.approx(call - 100 + 100 * math.exp(-0.05), abs=1e-5)   # put-call parity
    sigma = e.implied_vol(p, 100, 100, 1.0, 0.05, 0.0)
    assert abs(e.bs_put(100, 100, 1.0, 0.05, 0.0, sigma) - p) <= e.IV_TOL and sigma == pytest.approx(0.2, abs=1e-4)
    assert e.implied_vol(0.0, 100, 100, 1.0, 0.05, 0.0) == e.IV_LOW          # below the price at 0.01
    assert e.implied_vol(99.0, 100, 100, 1.0, 0.05, 0.0) == e.IV_HIGH        # above the price at 5.00
    d1 = (0.05 + 0.02) / 0.2
    assert e.put_exposure(100, 100, 1.0, 0.05, 0.0, 0.2) == pytest.approx(0.5 * (1 + math.erf(-d1 / math.sqrt(2))))
    assert e.put_exposure(100, 100, 1.0, 0.05, 0.0, 0.2) == pytest.approx(0.363169, abs=1e-6)
    q = e.put_exposure(100, 100, 1.0, 0.05, 0.01, 0.2)
    d1q = (0.05 - 0.01 + 0.02) / 0.2
    assert q == pytest.approx(math.exp(-0.01) * 0.5 * (1 + math.erf(-d1q / math.sqrt(2))))
    assert 0 < e.put_exposure(728, 728, 7 / 365, 0.04, 0.01, 0.15) < 1
    assert e.put_exposure(700, 728, 0.0, 0.04, 0.01, 0.15) == 1.0 and e.put_exposure(750, 728, 0.0, 0.04, 0.01, 0.15) == 0.0


def test_time_to_expiry_runs_to_the_expiry_sessions_official_close():
    assert e.time_to_expiry(ny("2026-12-11 15:45"), "2026-12-18") * 365 == pytest.approx(7 + 15 / 1440)
    assert e.time_to_expiry(ny("2026-12-18 12:30"), date(2026, 12, 24)) * 365 == pytest.approx(6 + 30 / 1440)  # 13:00
    assert e.time_to_expiry(pd.Timestamp("2026-12-11 20:45", tz="UTC"), "2026-12-14") * 365 == pytest.approx(3 + 15 / 1440)


def _bars(session: str, until: str, price: float = 700.0, skip=()):
    start = cal.session_open(pd.Timestamp(session))
    out = []
    t = start
    while t < ny(f"{session} {until}"):
        if f"{t:%H:%M}" not in skip:
            out.append({"t": t.tz_convert("UTC").isoformat(), "o": price, "h": price, "l": price,
                        "c": round(price + (t - start).total_seconds() / 60000, 4), "v": 100})
        t += pd.Timedelta(minutes=1)
    return out


def test_the_reference_price_reads_the_bar_ending_30_minutes_before_the_close():
    s = "2026-12-11"
    close = cal.session_close(pd.Timestamp(s))
    bars = _bars(s, "15:45")                                               # even bars after 15:30 were handed in
    want = next(b["c"] for b in bars if b["t"].startswith("2026-12-11T20:29"))
    assert e.reference_price(bars, close) == want                          # the bar 15:29-15:30, nothing later
    no_1529 = _bars(s, "15:30", skip=("15:29",))
    assert e.reference_price(no_1529, close) == next(b["c"] for b in no_1529 if b["t"].startswith("2026-12-11T20:28"))
    early = _bars(s, "15:21", skip=())                                     # the latest bar ends at 15:21
    assert e.reference_price(early, close) == early[-1]["c"]
    assert e.reference_price(_bars(s, "15:20"), close) is None             # nothing ends after 15:20: fail closed
    assert e.reference_price([], close) is None
    ec = "2026-12-24"                                                      # an early close: the bar ending 12:30
    bars = _bars(ec, "12:45")
    assert e.reference_price(bars, cal.session_close(pd.Timestamp(ec))) == \
        next(b["c"] for b in bars if b["t"].startswith("2026-12-24T17:29"))


def test_quotes_from_snapshots_keep_only_standard_spy_puts_and_adjusted_roots_are_seen():
    t = "2026-12-11T20:43:10.123456789Z"
    snaps = {"SPY261218P00728000": {"latestQuote": {"bp": 6.0, "ap": 6.1, "bs": 3, "as": 4, "t": t}},
             "SPY261218C00728000": {"latestQuote": {"bp": 6.0, "ap": 6.1, "bs": 3, "as": 4, "t": t}},
             "SPY1261218P00728000": {"latestQuote": {"bp": 6.0, "ap": 6.1, "bs": 3, "as": 4, "t": t}},
             "QQQ261218P00500000": {"latestQuote": {"bp": 6.0, "ap": 6.1, "bs": 3, "as": 4, "t": t}},
             "SPY261218P00727000": {"greeks": {}}, "garbage": {}}
    q = e.listed_quotes(snaps)
    assert set(q) == {"SPY261218P00728000", "SPY261218P00727000"}
    assert q["SPY261218P00727000"] is None
    assert q["SPY261218P00728000"] == {"bid": 6.0, "ask": 6.1, "bid_size": 3.0, "ask_size": 4.0,
                                       "t": pd.Timestamp(t)}
    assert e.adjusted_roots(snaps) == ("SPY1",)
    assert e.adjusted_roots(["SPY261218P00728000", "QQQ261218P00500000"]) == ()


# =====================================================================================================================
# 14.2 decide, each card's steps on hand-made chains
# =====================================================================================================================
CFG = load(CONFIG)
SPECS = {b.book: b for b in CFG.books}


def chain(session: str, reference: float, expiries, strikes, moment, lag_min: float = 2.0, price=None) -> dict:
    """Quotes for every expiry x strike: bid 6.00 at the money, a little less per dollar below it, ask bid + 0.10."""
    out = {}
    for exp in expiries:
        for k in strikes:
            bid = round(max(6.0 - 0.4 * (reference - k), 0.05), 2) if price is None else price(exp, k)
            out[e.occ_symbol("SPY", exp, "P", k)] = {"bid": bid, "ask": round(bid + 0.10, 2), "bid_size": 10,
                                                     "ask_size": 10, "t": moment - pd.Timedelta(minutes=lag_min)}
    return out


def inputs(session: str, reference, quotes: dict, moment=None) -> e.DecisionInputs:
    m = moment if moment is not None else ny(f"{session} 15:45") if not cal.is_early_close(session) else \
        ny(f"{session} 12:45")
    return e.DecisionInputs(session=session, moment=m, reference=reference, quotes=quotes, rate=0.04)


def put(symbol: str, sale_price: float = 6.0, n: int = 1, sale_session="2026-12-11") -> dict:
    o = e.parse_occ(symbol)
    return {"symbol": symbol, "strike": o.strike, "expiry": o.expiry, "n": n, "sale_price": sale_price,
            "sale_session": sale_session}


def test_o01_roll_day_buys_back_the_expiring_put_then_sells_next_weeks():
    s = "2026-12-18"
    m = ny(f"{s} 15:45")
    q = chain(s, 728.4, [date(2026, 12, 18), date(2026, 12, 24)], range(720, 731), m)
    old = "SPY261218P00725000"
    q[old] = {**q[old], "bid": 0.35, "ask": 0.40}
    state = e.BookState(cash=100594.89, put=put(old))
    d = e.decide(SPECS["O01"], state, inputs(s, 728.4, q, m))
    assert [(a["step"], a["symbol"], a["side"], a["n"], a["price"]) for a in d.actions] == [
        ("close_out", old, "buy", 1, 0.40), ("sale", "SPY261224P00728000", "sell", 1, q["SPY261224P00728000"]["bid"])]
    assert all(a["quote_t"] == m - pd.Timedelta(minutes=2) for a in d.actions)
    assert set(d.actions[0]) == {"step", "symbol", "side", "n", "price", "quote_t"}
    sale_bid = q["SPY261224P00728000"]["bid"]
    assert d.fees == e.day_fees([{"side": "buy", "n": 1, "price": 0.40}, {"side": "sell", "n": 1, "price": sale_bid}], s)
    assert d.cash_after == pytest.approx(100594.89 - 40.0 + sale_bid * 100 - d.fees["total"])
    assert d.put_after == {"symbol": "SPY261224P00728000", "strike": 728.0, "expiry": date(2026, 12, 24), "n": 1,
                           "sale_price": sale_bid, "sale_session": date(2026, 12, 18)}
    assert d.problems == [] and d.notes == []


def test_hold_days_change_nothing_and_a_non_sale_session_sells_nothing():
    s = "2026-12-16"
    m = ny(f"{s} 15:45")
    q = chain(s, 728.0, [date(2026, 12, 18)], range(720, 731), m)
    held = e.decide(SPECS["O01"], e.BookState(100600.0, put("SPY261218P00728000")), inputs(s, 728.0, q, m))
    assert held.actions == [] and held.problems == [] and held.cash_after == 100600.0
    assert held.put_after["symbol"] == "SPY261218P00728000" and held.fees["total"] == 0.0
    flat = e.decide(SPECS["O01"], e.BookState(100000.0), inputs(s, 728.0, q, m))
    assert flat.actions == [] and flat.problems == [] and flat.put_after is None


def test_a_sale_session_with_no_usable_quote_sells_nothing_and_says_why():
    s = "2026-12-11"
    m = ny(f"{s} 15:45")
    q = chain(s, 728.4, [date(2026, 12, 18)], range(720, 731), m, lag_min=25)          # every quote 25 minutes old
    d = e.decide(SPECS["O01"], e.BookState(100000.0), inputs(s, 728.4, q, m))
    assert d.actions == [] and d.cash_after == 100000.0 and d.put_after is None
    assert d.problems == ["the quote of SPY261218P00728000 cannot be sold into (older than 20 minutes)"]


def test_a_close_out_with_no_usable_quote_keeps_the_put_and_sells_nothing():
    s = "2026-12-18"
    m = ny(f"{s} 15:45")
    q = chain(s, 728.4, [date(2026, 12, 24)], range(720, 731), m)                       # the expiring put is not listed
    old = "SPY261218P00725000"
    d = e.decide(SPECS["O01"], e.BookState(100594.89, put(old)), inputs(s, 728.4, q, m))
    assert d.actions == [] and d.put_after["symbol"] == old and d.cash_after == 100594.89
    assert d.problems == [f"the expiring put {old} could not be bought back (no quote): it is kept and nothing is sold"]
    q[old] = {"bid": 0.3, "ask": 0.4, "bid_size": 10, "ask_size": 0, "t": m - pd.Timedelta(minutes=1)}
    d = e.decide(SPECS["O01"], e.BookState(100594.89, put(old)), inputs(s, 728.4, q, m))
    assert d.actions == [] and "only 0 on the ask" in d.problems[0]


def test_one_contract_that_does_not_fit_sells_nothing():
    s = "2026-12-11"
    m = ny(f"{s} 15:45")
    q = chain(s, 728.4, [date(2026, 12, 18)], range(720, 731), m)
    d = e.decide(SPECS["O01"], e.BookState(72799.0), inputs(s, 728.4, q, m))
    assert d.actions == [] and d.problems == ["one contract does not fit"]
    two = e.decide(SPECS["O01"], e.BookState(150000.0), inputs(s, 728.4, q, m))
    assert two.actions[0]["n"] == 2 and two.put_after["n"] == 2
    # the cash is measured after the close-out, before the new premium
    s2 = "2026-12-18"
    m2 = ny(f"{s2} 15:45")
    q2 = chain(s2, 728.4, [date(2026, 12, 18), date(2026, 12, 24)], range(720, 731), m2)
    old = "SPY261218P00728000"
    q2[old] = {**q2[old], "ask": 20.0, "bid": 19.9}
    d = e.decide(SPECS["O01"], e.BookState(72810.0, put(old)), inputs(s2, 728.4, q2, m2))
    assert [a["step"] for a in d.actions] == ["close_out"] and d.problems == ["one contract does not fit"]


def test_a_suspended_book_only_buys_back_and_never_sells():
    s = "2026-12-11"
    m = ny(f"{s} 15:45")
    q = chain(s, 728.4, [date(2026, 12, 18), date(2026, 12, 24)], range(720, 731), m)
    held = "SPY261224P00728000"                                               # not expiring today
    d = e.decide(SPECS["O01"], e.BookState(100600.0, put(held), suspended=True), inputs(s, 728.4, q, m))
    assert [(a["step"], a["symbol"], a["side"]) for a in d.actions] == [("close_out", held, "buy")]
    assert d.put_after is None and d.problems == []
    flat = e.decide(SPECS["O01"], e.BookState(100000.0, suspended=True), inputs(s, 728.4, q, m))
    assert flat.actions == [] and flat.problems == []                          # a sale session: still nothing sold
    q.pop(held)
    stuck = e.decide(SPECS["O01"], e.BookState(100600.0, put(held), suspended=True), inputs(s, 728.4, q, m))
    assert stuck.actions == [] and stuck.put_after["symbol"] == held
    assert stuck.problems == [f"the open put {held} could not be bought back (no quote): it is kept"]


def test_the_owners_exits_neighbour_takes_profit_and_stops_and_then_waits_for_the_next_sale_session():
    n4 = SPECS["O01.n4"]
    assert n4.params["take_profit"] == 0.5 and n4.params["stop_multiple"] == 2.0
    held = "SPY261218P00728000"
    for s in ("2026-12-15", "2026-12-11"):                                    # mid-week, and a sale session
        m = ny(f"{s} 15:45")
        q = chain(s, 728.4, [date(2026, 12, 18), date(2026, 12, 24)], range(720, 731), m)
        q[held] = {**q[held], "bid": 2.9, "ask": 3.0}
        d = e.decide(n4, e.BookState(100600.0, put(held, 6.0)), inputs(s, 728.4, q, m))
        assert [(a["step"], a["price"]) for a in d.actions] == [("take_profit", 3.0)] and d.put_after is None
        q[held] = {**q[held], "bid": 11.9, "ask": 12.0}
        d = e.decide(n4, e.BookState(100600.0, put(held, 6.0)), inputs(s, 728.4, q, m))
        assert [(a["step"], a["price"]) for a in d.actions] == [("stop", 12.0)] and d.put_after is None
        q[held] = {**q[held], "bid": 3.9, "ask": 4.0}
        d = e.decide(n4, e.BookState(100600.0, put(held, 6.0)), inputs(s, 728.4, q, m))
        assert d.actions == []
        # the baseline has no exits at all
        q[held] = {**q[held], "bid": 2.9, "ask": 3.0}
        assert e.decide(SPECS["O01"], e.BookState(100600.0, put(held, 6.0)), inputs(s, 728.4, q, m)).actions == []
    # on the expiry day the close-out runs, never an exit; after the exit the next sale session sells again
    s = "2026-12-18"
    m = ny(f"{s} 15:45")
    q = chain(s, 728.4, [date(2026, 12, 18), date(2026, 12, 24)], range(720, 731), m)
    q[held] = {**q[held], "bid": 0.9, "ask": 1.0}
    d = e.decide(n4, e.BookState(100600.0, put(held, 6.0)), inputs(s, 728.4, q, m))
    assert [a["step"] for a in d.actions] == ["close_out", "sale"]
    d = e.decide(n4, e.BookState(100300.0), inputs(s, 728.4, q, m))
    assert [a["step"] for a in d.actions] == ["sale"]


def test_o02_sells_every_session_friday_into_monday_and_never_past_five_days():
    s = "2026-12-11"
    m = ny(f"{s} 15:45")
    q = chain(s, 700.3, listed("2026-12-11", "2026-12-18"), range(690, 708), m)
    d = e.decide(SPECS["O02"], e.BookState(100000.0), inputs(s, 700.3, q, m))
    assert [(a["step"], a["symbol"]) for a in d.actions] == [("sale", "SPY261214P00700000")]
    # the 5-day limit: only an expiry 7 days out is listed
    q7 = chain(s, 700.3, [date(2026, 12, 18)], range(690, 708), m)
    d = e.decide(SPECS["O02"], e.BookState(100000.0), inputs(s, 700.3, q7, m))
    assert d.actions == [] and d.problems == ["no listed expiry fits its rule (next_session)"]
    # the two-session neighbour holds through a session and is closed out on its own expiry
    n3 = SPECS["O02.n3"]
    d = e.decide(n3, e.BookState(100000.0), inputs(s, 700.3, q, m))
    assert d.actions[0]["symbol"] == "SPY261215P00700000"
    s2 = "2026-12-14"
    m2 = ny(f"{s2} 15:45")
    q2 = chain(s2, 701.0, listed("2026-12-14", "2026-12-21"), range(690, 708), m2)
    d2 = e.decide(n3, e.BookState(100600.0, put("SPY261215P00700000")), inputs(s2, 701.0, q2, m2))
    assert d2.actions == [] and d2.problems == []                              # a put is open: no sale
    # the single-night neighbour sells Monday to Thursday, never on a Friday or before a holiday
    n4 = SPECS["O02.n4"]
    assert e.decide(n4, e.BookState(100000.0), inputs(s, 700.3, q, m)).actions == []
    assert e.decide(n4, e.BookState(100000.0), inputs(s2, 701.0, q2, m2)).actions[0]["symbol"] == "SPY261215P00701000"


def test_neighbours_moneyness_and_the_monthly_put():
    s = "2026-12-18"
    m = ny(f"{s} 15:45")
    q = chain(s, 700.0, [date(2026, 12, 24), date(2027, 1, 15)], range(650, 710), m)
    assert e.decide(SPECS["O01.n1"], e.BookState(100000.0), inputs(s, 700.0, q, m)).actions[0]["symbol"] == \
        "SPY261224P00686000"                                                    # 2% below: 686
    assert e.decide(SPECS["O01.n2"], e.BookState(100000.0), inputs(s, 700.0, q, m)).actions[0]["symbol"] == \
        "SPY261224P00665000"                                                    # 5% below: 665
    assert e.decide(SPECS["O01.n3"], e.BookState(100000.0), inputs(s, 700.0, q, m)).actions[0]["symbol"] == \
        "SPY270115P00700000"                                                    # the monthly
    assert e.decide(SPECS["O01.n3"], e.BookState(100000.0), inputs("2026-12-11", 700.0, q, m)).actions == []


def test_other_fail_closed_causes_inside_decide():
    s = "2026-12-11"
    m = ny(f"{s} 15:45")
    q = chain(s, 728.4, [date(2026, 12, 18)], range(720, 731), m)
    d = e.decide(SPECS["O01"], e.BookState(100000.0), inputs(s, None, q, m))
    assert d.actions == [] and d.problems == ["no reference price (no SPY bar ending 30 to 40 minutes before the close)"]
    d = e.decide(SPECS["O01"], e.BookState(100000.0, no_sale="the chain request failed after 3 tries"),
                 inputs(s, 728.4, q, m))
    assert d.actions == [] and d.problems == ["the chain request failed after 3 tries"]
    far = chain(s, 728.4, [date(2026, 12, 18)], range(700, 720), m)              # nothing within 1% below 728.40
    assert e.decide(SPECS["O01"], e.BookState(100000.0), inputs(s, 728.4, far, m)).problems == [
        "no listed strike within 1% below the target 728.40 at the 2026-12-18 expiry"]
    # the calendar and the chain disagree: an expiry listed on Christmas Day
    s2 = "2026-12-18"
    m2 = ny(f"{s2} 15:45")
    xmas = chain(s2, 728.4, [date(2026, 12, 24), date(2026, 12, 25)], range(720, 731), m2)
    assert e.decide(SPECS["O01"], e.BookState(100000.0), inputs(s2, 728.4, xmas, m2)).problems == [
        "the exchange calendar and the chain disagree: 2026-12-25 is listed as an expiry but is not a session"]
    # SPY's options adjusted: exits only, and the reason
    adj = e.DecisionInputs(s, m, 728.4, q, 0.04, adjusted=("SPY1",))
    held = "SPY261218P00728000"
    d = e.decide(SPECS["O02"], e.BookState(100600.0, put(held)), adj)
    assert [(a["step"], a["symbol"]) for a in d.actions] == [("close_out", held)] and d.put_after is None
    assert d.problems == ["SPY's options look adjusted (SPY1 listed): nothing new is sold and an open put is bought back"]
    # a close-out still runs when the book may not sell
    s3 = "2026-12-18"
    m3 = ny(f"{s3} 15:45")
    q3 = chain(s3, 728.4, [date(2026, 12, 18), date(2026, 12, 24)], range(720, 731), m3)
    d = e.decide(SPECS["O01"], e.BookState(100600.0, put("SPY261218P00728000"), no_sale="the close is not booked"),
                 inputs(s3, 728.4, q3, m3))
    assert [a["step"] for a in d.actions] == ["close_out"] and d.problems == ["the close is not booked"]


def test_a_bid_below_intrinsic_value_is_noted():
    s = "2026-12-15"
    m = ny(f"{s} 15:45")
    held = "SPY261218P00740000"
    q = {held: {"bid": 11.5, "ask": 11.7, "bid_size": 1, "ask_size": 1, "t": m - pd.Timedelta(minutes=1)}}
    d = e.decide(SPECS["O01"], e.BookState(100600.0, put(held)), inputs(s, 728.0, q, m))
    assert d.notes == ["bid below intrinsic"] and d.actions == []
    q[held]["bid"] = 12.5
    assert e.decide(SPECS["O01"], e.BookState(100600.0, put(held)), inputs(s, 728.0, q, m)).notes == []


def test_an_early_close_decides_at_12_45_with_the_same_rules():
    s = "2026-12-24"                                                           # Christmas Eve: 13:00 close
    m = ny(f"{s} 12:45")
    q = chain(s, 701.2, listed("2026-12-24", "2027-01-08"), range(690, 710), m)
    d = e.decide(SPECS["O01"], e.BookState(100000.0), inputs(s, 701.2, q, m))
    assert d.actions[0]["symbol"] == "SPY261231P00701000"                     # next week's last: Thursday 31 Dec
    late = chain(s, 701.2, listed("2026-12-24", "2027-01-08"), range(690, 710), ny(f"{s} 15:45"))
    assert e.decide(SPECS["O01"], e.BookState(100000.0), inputs(s, 701.2, late, m)).actions == []   # stamped later


# =====================================================================================================================
# 14.3 the look-ahead scramble test
# =====================================================================================================================
def _scramble(quotes: dict, moment, rng) -> dict:
    """Every quote stamped after the moment gets random prices, sizes and another time after the moment. (Which
    contracts are listed is known at the moment: only what is stamped after it is scrambled.)"""
    out = {}
    for sym, q in quotes.items():
        if q is not None and e.as_utc(q["t"]) > e.as_utc(moment):
            bid = float(rng.uniform(0, 30))
            q = {**q, "bid": round(bid, 2), "ask": round(bid + float(rng.uniform(0, 2)), 2),
                 "bid_size": int(rng.integers(0, 50)), "ask_size": int(rng.integers(0, 50)),
                 "t": e.as_utc(moment) + pd.Timedelta(seconds=int(rng.integers(1, 900)))}
        out[sym] = q
    return out


def _decisions(inputs_, states) -> list:
    out = []
    for spec in CFG.books:
        for st in states:
            d = e.decide(spec, st, inputs_)
            out.append((spec.book, e.decision_to_json(d)))
    return out


def _scramble_case(session: str, reference_bars_extra: bool = True):
    m = ny(f"{session} 15:45")
    rng = np.random.default_rng(7)
    exps = listed(session, (pd.Timestamp(session) + pd.Timedelta(days=40)).strftime("%Y-%m-%d"))
    q = chain(session, 728.4, exps, range(675, 736), m)
    for i, sym in enumerate(sorted(q)):                                   # a third of the chain stamped after m
        if i % 3 == 0:
            q[sym] = {**q[sym], "t": m + pd.Timedelta(seconds=6 + i)}         # beyond the 5 s clock allowance
    held = sorted(s for s in q if e.parse_occ(s).expiry == exps[0])[40]
    states = [e.BookState(100000.0), e.BookState(100600.0, put(held)),
              e.BookState(100600.0, put(sorted(q)[100], 6.0)), e.BookState(100600.0, put(held), suspended=True)]
    return m, rng, q, states


@pytest.mark.parametrize("session", ["2026-12-11", "2026-12-16", "2026-12-18"])
def test_changing_anything_stamped_after_the_decision_moment_never_changes_a_decision(session):
    m, rng, q, states = _scramble_case(session)
    close = cal.session_close(pd.Timestamp(session))
    bars = _bars(session, "16:00", price=728.0)                           # bars after 15:30 were handed in too
    rec = {"session": session, "moment": m.isoformat(), "close": close.isoformat(), "bars": bars, "rate": 0.04,
           "chain": {s: {"latestQuote": {"bp": v["bid"], "ap": v["ask"], "bs": v["bid_size"], "as": v["ask_size"],
                                         "t": e.as_utc(v["t"]).isoformat()}} for s, v in q.items()}}
    base = _decisions(e.inputs_from_record(rec), states)
    assert any(d["actions"] for _, d in base)                             # the case trades: it is a real test
    for trial in range(6):
        sq = _scramble(q, m, rng)
        late = [dict(b) for b in bars]
        for b in late:                                                    # bars ending after 15:30 scrambled
            if e.as_utc(b["t"]) + pd.Timedelta(minutes=1) > close - pd.Timedelta(minutes=30):
                b["c"] = float(rng.uniform(500, 900))
        srec = {**rec, "bars": late, "chain": {s: {"latestQuote": {"bp": v["bid"], "ap": v["ask"], "bs": v["bid_size"],
                                                                   "as": v["ask_size"],
                                                                   "t": e.as_utc(v["t"]).isoformat()}}
                                               for s, v in sq.items()}}
        assert _decisions(e.inputs_from_record(srec), states) == base, trial


def test_the_scramble_test_catches_a_planted_look_ahead(monkeypatch):
    """A decide that ignored the quote's time stamp would read the future: the same scramble must catch it."""
    session = "2026-12-11"
    m, rng, q, states = _scramble_case(session)
    real = e.quote_problem

    def leaky(quote, moment, side, n, max_age_min):                       # planted: quotes after the moment allowed
        return real(quote, pd.Timestamp("2100-01-01", tz="UTC"), side, n, 1e9)
    monkeypatch.setattr(e, "quote_problem", leaky)
    base = _decisions(e.DecisionInputs(session, m, 728.4, q, 0.04), states)
    changed = any(_decisions(e.DecisionInputs(session, m, 728.4, _scramble(q, m, rng), 0.04), states) != base
                  for _ in range(6))
    assert changed
