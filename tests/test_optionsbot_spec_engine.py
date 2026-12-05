"""Spec tests for the options bot's pure engine (research/drafts/options-1/SPEC.md section 4).

Written blind: from SPEC.md, the cards O01 and O02 and APPROVED.md only, never from the code under test, so that the
code and these tests check each other. PAPER and SHADOW only: nothing here sends an order or touches the network.

Where the SPEC and a card disagree the card wins; those places say CARD. Where the SPEC leaves a detail open, the test
says ASSUMPTION and checks only what both readings share. Every expected number is worked out here by hand (or by an
independent formula in this file), never by calling another engine function.
"""
from __future__ import annotations

import copy
import math
import random
from datetime import date
from decimal import ROUND_CEILING, Decimal
from pathlib import Path
from statistics import NormalDist

import pandas as pd
import pytest
import yaml

from qlab import cal
from qlab.optionsbot import engine as E

NY = "America/New_York"
CARDS = Path(__file__).resolve().parents[1] / "research" / "drafts" / "options-1"

# The cards' own params (front matter of O01 and O02, committed 02eb45f); test_the_params_here_are_the_cards_own
# checks they have not drifted from the card files.
O01_PARAMS = {"underlying": "SPY", "moneyness": 0.0, "expiry": "next_week_last", "sale_sessions": "week_last",
              "take_profit": None, "stop_multiple": None, "decision_before_close_min": 15,
              "deadline_before_close_min": 5, "reference_bar_end_before_close_min": 30, "quote_max_age_min": 20,
              "capital": 100000, "dividend_yield": 0.010, "control_cost_per_share": 0.005, "feed": "indicative"}
O02_PARAMS = {"underlying": "SPY", "moneyness": 0.0, "expiry": "next_session", "max_expiry_calendar_days": 5,
              "sale_sessions": "every", "take_profit": None, "stop_multiple": None, "decision_before_close_min": 15,
              "deadline_before_close_min": 5, "reference_bar_end_before_close_min": 30, "quote_max_age_min": 20,
              "capital": 100000, "dividend_yield": 0.010, "control_cost_per_share": 0.005, "feed": "indicative"}
NEIGHBOURS = {
    "O01.n1": {"moneyness": 0.02},
    "O01.n2": {"moneyness": 0.05},
    "O01.n3": {"expiry": "next_monthly", "sale_sessions": "monthly_expiry"},
    "O01.n4": {"take_profit": 0.5, "stop_multiple": 2.0},
    "O02.n1": {"moneyness": 0.01},
    "O02.n2": {"moneyness": 0.02},
    "O02.n3": {"expiry": "second_session", "max_expiry_calendar_days": 7},
    "O02.n4": {"sale_sessions": "single_night"},
}
BOOKS = ("O01", "O01.n1", "O01.n2", "O01.n3", "O01.n4", "O02", "O02.n1", "O02.n2", "O02.n3", "O02.n4")
REF = 728.08                                     # SPY's close of 2026-12-04, the cards' worked price
STRIKES = [float(k) for k in range(690, 736)]    # a dollar apart, as SPY's are near the money


# =====================================================================================================================
# helpers (independent of the engine)
# =====================================================================================================================
def _d(x) -> date:
    return pd.Timestamp(x).date()


def ny(text) -> pd.Timestamp:
    return pd.Timestamp(text, tz=NY)


def sym(expiry, strike, root="SPY", kind="P") -> str:
    return f"{root}{pd.Timestamp(expiry):%y%m%d}{kind}{int(round(strike * 1000)):08d}"


def quote(bid, ask, t, bid_size=10, ask_size=10) -> dict:
    """A quote as SPEC section 3 defines it, with t a UTC timestamp."""
    return {"bid": bid, "ask": ask, "bid_size": bid_size, "ask_size": ask_size, "t": pd.Timestamp(t).tz_convert("UTC")}


def sec_fee(price, n=1) -> float:
    """SEC fee of one day's sales at one price, rounded up to the cent, in exact decimal arithmetic."""
    return float((Decimal("0.0000206") * Decimal(str(price)) * 100 * n).quantize(Decimal("0.01"), rounding=ROUND_CEILING))


def params(book: str) -> dict:
    base = dict(O01_PARAMS if book.startswith("O01") else O02_PARAMS)
    base.update(NEIGHBOURS.get(book, {}))
    return base


def spec(book: str):
    return E.BookSpec(book=book, card=book[:3], params=params(book), kill_rules_apply=book in ("O01", "O02"))


def moment_of(session) -> pd.Timestamp:
    """The decision moment: 15 minutes before the session's close (12:45 on a 13:00 early close)."""
    return cal.session_close(pd.Timestamp(session)) - pd.Timedelta(minutes=15)


def price(session, expiry, strike) -> float:
    """A made-up bid, different for every contract, so a test can tell which quote a fill used."""
    days = (pd.Timestamp(expiry) - pd.Timestamp(session)).days
    return round(1.00 + 0.05 * (strike - 690) + 0.37 * days, 2)


def chain(session, expiries=None, strikes=STRIKES, age=pd.Timedelta(minutes=1), size=10) -> tuple:
    """(moment, quotes): every listed SPY put of the session's chain (expiries: every session up to 45 days on),
    each quote stamped `age` before the decision moment, ask = bid + 0.02."""
    s = pd.Timestamp(session)
    m = moment_of(s)
    if expiries is None:
        expiries = [x.date() for x in cal.sessions(s, s + pd.Timedelta(days=45))]
    out = {}
    for e in expiries:
        for k in strikes:
            b = price(s, e, k)
            out[sym(e, k)] = quote(b, round(b + 0.02, 2), m - age, size, size)
    return m, out


def put(expiry, strike, sale_price, sale_session, n=1) -> dict:
    return {"symbol": sym(expiry, strike), "strike": float(strike), "expiry": _d(expiry), "n": n,
            "sale_price": sale_price, "sale_session": _d(sale_session)}


def run(book, session, quotes, reference=REF, cash=100000.0, open_put=None, suspended=False, moment=None,
        rate=0.036, shares=0):
    st = E.BookState(cash=cash, put=open_put, shares=shares, suspended=suspended)
    inp = E.DecisionInputs(session=pd.Timestamp(session), moment=moment if moment is not None else moment_of(session),
                           reference=reference, quotes=quotes, rate=rate)
    return E.decide(spec(book), st, inp)


def acts(decision) -> list:
    return [(a["step"], a["symbol"], a["side"], int(a["n"]), round(float(a["price"]), 6)) for a in decision.actions]


def norm_put(p):
    if p is None:
        return None
    return {"symbol": p["symbol"], "strike": float(p["strike"]), "expiry": _d(p["expiry"]), "n": int(p["n"]),
            "sale_price": round(float(p["sale_price"]), 6), "sale_session": _d(p["sale_session"])}


def fees_of(decision) -> dict:
    return {k: round(float(decision.fees[k]), 6) for k in ("orf", "occ", "cat", "sec", "taf", "total")}


def nothing_happened(decision, cash, open_put):
    assert decision.actions == []
    assert float(decision.fees["total"]) == pytest.approx(0.0, abs=1e-12)
    assert float(decision.cash_after) == pytest.approx(cash, abs=1e-9)
    assert norm_put(decision.put_after) == norm_put(open_put)


# =====================================================================================================================
# the constants and the cards' params
# =====================================================================================================================
def test_the_constants_are_the_specs():
    assert (E.FEE_ORF, E.FEE_OCC, E.FEE_CAT, E.SEC_RATE) == (0.015, 0.025, 0.0003, 0.0000206)
    assert _d(E.TAF_FROM) == date(2027, 1, 1) and E.TAF_PER_CONTRACT == 0.00329
    assert (E.SHARES_COST_BP, E.MULTIPLIER, E.STRIKE_SLACK) == (1.5, 100, 0.01)
    assert (E.IV_LOW, E.IV_HIGH, E.IV_TOL) == (0.01, 5.0, 0.0001)


def test_the_params_here_are_the_cards_own():
    for card, path, base in (("O01", "O01-weekly-cash-secured-put.md", O01_PARAMS),
                             ("O02", "O02-one-session-put.md", O02_PARAMS)):
        meta = yaml.safe_load((CARDS / path).read_text().split("---", 2)[1])
        assert meta["params"] == base
        assert [nb["params"] for nb in meta["neighbors"]] == [NEIGHBOURS[f"{card}.n{i}"] for i in range(1, 5)]


# =====================================================================================================================
# OCC symbols
# =====================================================================================================================
@pytest.mark.parametrize("text, root, expiry, kind, strike", [
    ("SPY261211P00725000", "SPY", date(2026, 12, 11), "P", 725.0),      # the SPEC's own example
    ("SPY270115C00728500", "SPY", date(2027, 1, 15), "C", 728.5),
    ("F270319P00012500", "F", date(2027, 3, 19), "P", 12.5),             # a one-letter root
    ("ABCDEF261231P00000001", "ABCDEF", date(2026, 12, 31), "P", 0.001),  # a six-letter root, the smallest strike
    ("SPY261211P12345678", "SPY", date(2026, 12, 11), "P", 12345.678),
])
def test_parse_occ_reads_good_symbols(text, root, expiry, kind, strike):
    o = E.parse_occ(text)
    assert (o.root, _d(o.expiry), o.kind) == (root, expiry, kind)
    assert float(o.strike) == pytest.approx(strike, abs=1e-9)


@pytest.mark.parametrize("bad", [
    "", "SPY", "261211P00725000",                       # no root at all
    "SPYSPYS261211P00725000",                           # a seven-letter root
    "spy261211P00725000", "SPY1261211P00725000",        # a root must be 1 to 6 capital letters
    "SPY 261211P00725000", "SPY   261211P00725000",     # spaces (the padded OSI form)
    " SPY261211P00725000", "SPY261211P00725000 ", "SPY261211P00725000\n",
    "SPY261211X00725000", "SPY261211p00725000",         # C or P only
    "SPY261211P0072500", "SPY261211P007250000",         # 8 strike digits exactly
    "SPY261211P0072500O", "SPY26121AP00725000",         # letters where digits go
    "SPY261211P 0725000", "SPY261211P+0725000", "SPY261211P00_25000", "SPY2612_1P00725000",  # int() would take these
    "SPY261311P00725000", "SPY260230P00725000", "SPY261200P00725000",                         # no such date
])
def test_parse_occ_refuses_anything_else(bad):
    with pytest.raises(ValueError):
        E.parse_occ(bad)


def test_occ_symbol_is_the_inverse_and_rounds_the_strike_to_the_nearest_thousandth():
    assert E.occ_symbol("SPY", date(2026, 12, 11), "P", 725.0) == "SPY261211P00725000"
    assert E.occ_symbol("SPY", "2026-12-11", "P", 725) == "SPY261211P00725000"           # anything pandas accepts
    assert E.occ_symbol("SPY", pd.Timestamp("2027-01-15"), "C", 728.5) == "SPY270115C00728500"
    assert E.occ_symbol("F", date(2027, 3, 19), "P", 12.5) == "F270319P00012500"
    assert E.occ_symbol("SPY", date(2026, 12, 11), "P", 1.005) == "SPY261211P00001005"   # 1.005 x 1000 is 1004.999...
    assert E.occ_symbol("SPY", date(2026, 12, 11), "P", 725.0004) == "SPY261211P00725000"
    assert E.occ_symbol("SPY", date(2026, 12, 11), "P", 725.0006) == "SPY261211P00725001"
    for text in ("SPY261211P00725000", "SPY270115C00728500", "ABCDEF261231P00000001", "SPY261211P12345678"):
        o = E.parse_occ(text)
        assert E.occ_symbol(o.root, o.expiry, o.kind, o.strike) == text


# =====================================================================================================================
# sessions, expiries and strikes (the exchange calendar, 2025-2027)
# =====================================================================================================================
@pytest.mark.parametrize("year, month, want", [
    (2026, 12, date(2026, 12, 18)),      # O01 neighbour 3's first sale (the card)
    (2027, 1, date(2027, 1, 15)),        # 1 January 2027 is a Friday and a holiday; Fridays 1, 8, 15
    (2027, 2, date(2027, 2, 19)),
    (2027, 3, date(2027, 3, 19)),        # Good Friday 2027-03-26 is the fourth Friday: no effect
    (2026, 4, date(2026, 4, 17)),        # Good Friday 2026-04-03 is the first Friday: no effect
    (2025, 4, date(2025, 4, 17)),        # Good Friday 2025-04-18 IS the third Friday: the Thursday before
    (2026, 6, date(2026, 6, 18)),        # Juneteenth, Friday 2026-06-19, is the third Friday: Thursday
    (2027, 6, date(2027, 6, 17)),        # Juneteenth observed Friday 2027-06-18 is the third Friday: Thursday
    (2026, 5, date(2026, 5, 15)),        # 1 May 2026 is a Friday: 1, 8, 15
    (2026, 11, date(2026, 11, 20)),
    (2027, 9, date(2027, 9, 17)),
])
def test_standard_monthly_expiry_is_the_third_friday_or_the_session_before(year, month, want):
    assert _d(E.standard_monthly_expiry(year, month)) == want


def test_standard_monthly_expiry_agrees_with_the_labs_calendar_every_month():
    want = [x.date() for x in cal.opex_days("2025-01-01", "2027-09-30")]
    got = [_d(E.standard_monthly_expiry(y, m)) for y in (2025, 2026, 2027) for m in range(1, 13) if (y, m) <= (2027, 9)]
    assert got == want


@pytest.mark.parametrize("day, want", [
    ("2026-12-11", True), ("2026-12-10", False), ("2026-12-07", False), ("2026-12-18", True),
    ("2026-11-27", True), ("2026-11-25", False),     # Thanksgiving week: Friday the 27th is an early close
    ("2026-12-24", True), ("2026-12-23", False),     # Christmas Friday is a holiday: Thursday the 24th
    ("2026-12-31", True), ("2026-12-30", False),     # New Year's Day 2027 is a Friday
    ("2027-03-25", True), ("2027-03-24", False),     # Good Friday 2027-03-26
    ("2026-07-02", True), ("2026-06-18", True),      # Independence Day observed Fri 07-03; Juneteenth Fri 06-19
    ("2027-01-22", True), ("2027-01-19", False),     # a week whose Monday is a holiday (MLK day)
    ("2027-01-15", True), ("2026-09-04", True), ("2027-02-12", True),   # the next session is a Tuesday
])
def test_week_last_is_the_last_session_of_its_monday_to_friday_week(day, want):
    assert E.is_sale_session("week_last", pd.Timestamp(day)) is want


@pytest.mark.parametrize("day, want", [
    ("2026-12-07", True), ("2026-12-08", True), ("2026-12-10", True), ("2026-11-24", True), ("2026-12-23", True),
    ("2026-12-30", True), ("2027-03-24", True),
    ("2026-12-11", False), ("2026-11-25", False), ("2026-11-27", False), ("2026-12-24", False),
    ("2026-12-31", False), ("2027-03-25", False), ("2026-07-02", False), ("2027-01-15", False),
])
def test_single_night_means_the_next_session_is_the_next_calendar_day(day, want):
    assert E.is_sale_session("single_night", pd.Timestamp(day)) is want


@pytest.mark.parametrize("day, want", [
    ("2026-12-18", True), ("2027-01-15", True), ("2025-04-17", True), ("2026-06-18", True), ("2027-06-17", True),
    ("2026-12-17", False), ("2026-12-11", False), ("2027-01-14", False), ("2027-01-22", False), ("2026-06-17", False),
])
def test_monthly_expiry_sessions(day, want):
    assert E.is_sale_session("monthly_expiry", pd.Timestamp(day)) is want


def test_every_session_is_a_sale_session_for_every():
    for day in ("2026-12-07", "2026-12-11", "2026-11-27", "2026-12-24", "2026-12-31", "2027-03-25"):
        assert E.is_sale_session("every", pd.Timestamp(day)) is True
    assert E.is_sale_session("week_last", date(2026, 12, 11)) is True          # a datetime.date works too


def L(*days) -> list:
    return [date.fromisoformat(x) for x in days]


def sessions_from(day, days=45) -> list:
    s = pd.Timestamp(day)
    return [x.date() for x in cal.sessions(s, s + pd.Timedelta(days=days))]


@pytest.mark.parametrize("session, listed, want", [
    ("2026-12-11", sessions_from("2026-12-11"), "2026-12-18"),
    ("2026-12-07", sessions_from("2026-12-07"), "2026-12-18"),           # a Monday: still the week after its own
    ("2026-12-18", sessions_from("2026-12-18"), "2026-12-24"),           # Christmas Friday: the Thursday before
    ("2026-12-24", sessions_from("2026-12-24"), "2026-12-31"),
    ("2026-12-31", sessions_from("2026-12-31"), "2027-01-08"),
    ("2027-03-25", sessions_from("2027-03-25"), "2027-04-02"),
    ("2026-11-27", sessions_from("2026-11-27"), "2026-12-04"),
    ("2026-12-11", L("2026-12-14", "2026-12-16"), "2026-12-16"),          # the latest listed, not Friday
    ("2026-12-11", L("2026-12-16", "2026-12-14", "2026-12-21", "2026-12-11"), "2026-12-16"),  # in any order
    ("2026-12-11", L("2026-12-14", "2026-12-18", "2026-12-19", "2026-12-20"), "2026-12-18"),  # Monday to Friday
    ("2026-12-11", L("2026-12-11", "2026-12-21", "2026-12-22"), None),    # nothing in the next week
    ("2026-12-11", [], None),
])
def test_choose_expiry_next_week_last(session, listed, want):
    got = E.choose_expiry("next_week_last", pd.Timestamp(session), listed, None)
    assert (None if got is None else _d(got)) == (None if want is None else date.fromisoformat(want))


@pytest.mark.parametrize("rule, session, listed, max_days, want", [
    ("next_session", "2026-12-11", L("2026-12-11", "2026-12-14", "2026-12-15"), 5, "2026-12-14"),  # Friday: Monday
    ("next_session", "2026-11-25", L("2026-11-25", "2026-11-27", "2026-11-30"), 5, "2026-11-27"),  # Thanksgiving
    ("next_session", "2026-12-24", L("2026-12-24", "2026-12-28"), 5, "2026-12-28"),
    ("next_session", "2026-12-31", L("2026-12-31", "2027-01-04"), 5, "2027-01-04"),
    ("next_session", "2026-12-11", L("2026-12-16"), 5, "2026-12-16"),       # 5 calendar days: allowed
    ("next_session", "2026-12-11", L("2026-12-17"), 5, None),               # 6: fail closed
    ("next_session", "2026-12-11", L("2026-12-17"), None, "2026-12-17"),    # no limit given
    ("next_session", "2026-12-11", L("2026-12-10", "2026-12-11"), 5, None),  # nothing after the session
    ("next_session", "2026-12-14", L("2026-12-16", "2026-12-17"), 5, "2026-12-16"),  # Tuesday's expiry missing
    ("next_session", "2026-12-11", L("2026-12-15", "2026-12-14", "2026-12-11"), 5, "2026-12-14"),
    ("second_session", "2026-12-07", L("2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10"), 7, "2026-12-09"),
    ("second_session", "2026-12-11", L("2026-12-11", "2026-12-14", "2026-12-15"), 7, "2026-12-15"),
    ("second_session", "2026-12-23", L("2026-12-23", "2026-12-24", "2026-12-28", "2026-12-29"), 7, "2026-12-28"),
    ("second_session", "2026-12-11", L("2026-12-14", "2026-12-18"), 7, "2026-12-18"),   # 7 days: allowed
    ("second_session", "2026-12-11", L("2026-12-14", "2026-12-21"), 7, None),           # 10 days
    ("second_session", "2026-12-24", L("2026-12-28", "2027-01-04"), 7, None),           # 11 days
    ("second_session", "2026-12-11", L("2026-12-14"), 7, None),                         # only one listed after
    ("next_monthly", "2026-12-18", L("2026-12-24", "2027-01-15", "2027-02-19"), None, "2027-01-15"),
    ("next_monthly", "2026-11-20", L("2026-11-27", "2026-12-18", "2027-01-15"), None, "2026-12-18"),
    ("next_monthly", "2026-05-15", L("2026-06-12", "2026-06-18"), None, "2026-06-18"),   # Juneteenth Friday
    ("next_monthly", "2026-12-18", L("2027-01-14", "2027-01-22"), None, None),           # the standard one is not listed
])
def test_choose_expiry_other_rules(rule, session, listed, max_days, want):
    got = E.choose_expiry(rule, pd.Timestamp(session), listed, max_days)
    assert (None if got is None else _d(got)) == (None if want is None else date.fromisoformat(want))


@pytest.mark.parametrize("target, strikes, want", [
    (728.08, [720, 725, 728, 729, 730], 728),
    (728.0, [727, 728, 729], 728),              # a strike equal to the target counts
    (728.08, [728, 690, 735, 727], 728),         # in any order
    (728.08, [729, 730], None),                  # none at or below
    (728.08, [], None),
    (728.08, [700, 720], None),                  # 720 is more than 1% below 728.08 (720.7992)
    (728.08, [700, 721], 721),
    (100.0, [99.0, 50.0], 99.0),                 # exactly 1% below: still allowed
    (100.0, [98.99], None),
    (713.5184, STRIKES, 713),                    # O01 neighbour 1's target
])
def test_choose_strike_takes_the_highest_strike_at_or_below_the_target_within_one_percent(target, strikes, want):
    got = E.choose_strike(target, [float(k) for k in strikes])
    assert got == (None if want is None else pytest.approx(float(want), abs=1e-12))


# =====================================================================================================================
# quotes, size, fees, exits, expiry, interest
# =====================================================================================================================
M = ny("2026-12-11 15:45:00")


def good(**kw) -> dict:
    base = {"bid": 5.00, "ask": 5.02, "bid_size": 3, "ask_size": 4, "t": (M - pd.Timedelta(minutes=1)).tz_convert("UTC")}
    base.update(kw)
    return base


def test_a_good_quote_is_usable_on_its_own_side():
    assert E.quote_problem(good(), M, "sell", 3, 20) is None
    assert E.quote_problem(good(), M, "buy", 4, 20) is None
    assert E.quote_problem(good(bid=5.02), M, "sell", 1, 20) is None                         # bid equal to ask
    assert E.quote_problem(good(t=M.tz_convert("UTC")), M, "buy", 1, 20) is None             # stamped at the moment
    assert E.quote_problem(good(t=(M - pd.Timedelta(minutes=20)).tz_convert("UTC")), M, "sell", 1, 20) is None
    assert E.quote_problem(good(bid=0.01, ask=0.03), M, "sell", 1, 20) is None              # the one-cent floor
    assert E.quote_problem(good(bid=0.0, ask=0.05), M, "buy", 1, 20) is None                # a zero bid is fine to buy
    assert E.quote_problem(good(bid_size=0), M, "buy", 4, 20) is None                       # buys read ask_size
    assert E.quote_problem(good(ask_size=0), M, "sell", 3, 20) is None                      # sales read bid_size
    assert E.quote_problem(good(t=(M - pd.Timedelta(minutes=25)).tz_convert("UTC")), M, "sell", 1, 30) is None


@pytest.mark.parametrize("q, side, n", [
    (None, "buy", 1), (None, "sell", 1),
    (good(bid=None), "buy", 1), (good(ask=None), "sell", 1),
    (good(bid=5.03), "buy", 1), (good(bid=5.03), "sell", 1),            # bid above ask
    (good(bid=-0.01), "buy", 1),                                         # a negative bid
    (good(bid=0.0, ask=0.0), "buy", 1),                                  # ask must be above zero
    (good(t=(M + pd.Timedelta(seconds=6)).tz_convert("UTC")), "buy", 1),  # after the moment + the 5 s allowance
    (good(t=(M + pd.Timedelta(minutes=3)).tz_convert("UTC")), "sell", 1),
    (good(t=(M - pd.Timedelta(minutes=20, seconds=1)).tz_convert("UTC")), "sell", 1),  # 20 min 1 s old
    (good(t=(M - pd.Timedelta(minutes=25)).tz_convert("UTC")), "buy", 1),
    (good(t=None), "buy", 1),                                            # ASSUMPTION: no timestamp, no use
    (good(), "sell", 4), (good(), "buy", 5),                             # too few on the side used
    (good(bid_size=0), "sell", 1), (good(ask_size=0), "buy", 1),
    (good(bid=0.0, ask=0.05), "sell", 1), (good(bid=0.009, ask=0.05), "sell", 1),  # a sale needs a bid of 0.01
])
def test_an_unusable_quote_gives_a_reason(q, side, n):
    why = E.quote_problem(q, M, side, n, 20)
    assert isinstance(why, str) and why


@pytest.mark.parametrize("cash, strike, want", [
    (100000, 728, 1), (145600, 728, 2), (145599.99, 728, 1), (72800, 728, 1), (72799.99, 728, 0),
    (109200, 728, 1), (100000, 500, 2), (100000, 99.5, 10), (1e6, 33.33, 300), (0, 728, 0), (-500.0, 728, 0),
])
def test_contracts_for_is_the_whole_number_of_cash_secured_contracts(cash, strike, want):
    got = E.contracts_for(cash, strike)
    assert got == want and int(got) == got


def _fees(*fills, session=date(2026, 12, 11)) -> dict:
    out = E.day_fees([{"side": s, "n": n, "price": p} for s, n, p in fills], session)
    return {k: round(float(out[k]), 6) for k in ("orf", "occ", "cat", "sec", "taf", "total")}


def test_day_fees_reproduce_card_O01s_worked_example():
    # "a roll day that buys back one put and sells one at $6.00 pays $0.03 + $0.05 + $0.01 + $0.02 + $0 = $0.11 in
    # 2026, and $0.12 in 2027"
    assert _fees(("buy", 1, 0.35), ("sell", 1, 6.00)) == \
        {"orf": 0.03, "occ": 0.05, "cat": 0.01, "sec": 0.02, "taf": 0.0, "total": 0.11}
    assert _fees(("buy", 1, 0.35), ("sell", 1, 6.00), session=date(2027, 1, 8)) == \
        {"orf": 0.03, "occ": 0.05, "cat": 0.01, "sec": 0.02, "taf": 0.01, "total": 0.12}


def test_day_fees_reproduce_card_O02s_worked_example():
    # "buying back one put and selling one at $2.75 pays $0.03 + $0.05 + $0.01 + $0.01 + $0 = $0.10 in 2026"
    assert _fees(("buy", 1, 1.10), ("sell", 1, 2.75)) == \
        {"orf": 0.03, "occ": 0.05, "cat": 0.01, "sec": 0.01, "taf": 0.0, "total": 0.10}
    assert _fees(("buy", 1, 1.10), ("sell", 1, 2.75), session="2027-01-04")["total"] == 0.11


def test_each_fee_type_is_summed_over_the_day_and_then_rounded_up_once():
    # two separate one-contract sales at $6.00: CAT 0.0006 -> 0.01 (not 0.02), SEC 0.02472 -> 0.03 (not 0.04)
    assert _fees(("sell", 1, 6.00), ("sell", 1, 6.00)) == \
        {"orf": 0.03, "occ": 0.05, "cat": 0.01, "sec": 0.03, "taf": 0.0, "total": 0.12}
    # rounded per type, then added: 0.03 + 0.05 + 0.01 + 0.02, not the unrounded sum 0.09296 rounded (0.10)
    assert _fees(("buy", 1, 9.0), ("sell", 1, 6.00))["total"] == 0.11


def test_fees_are_rounded_up_never_to_the_nearest_cent():
    assert _fees(("buy", 1, 3.0)) == {"orf": 0.02, "occ": 0.03, "cat": 0.01, "sec": 0.0, "taf": 0.0, "total": 0.06}
    assert _fees(("sell", 1, 0.40))["sec"] == 0.01                      # 0.000824
    assert _fees(("sell", 1, 48.55))["sec"] == 0.11                     # 0.100013
    assert _fees(("sell", 3, 6.00), session=date(2027, 1, 4))["taf"] == 0.01      # 0.00987
    assert _fees(("sell", 4, 6.00), session=date(2027, 1, 4))["taf"] == 0.02      # 0.01316


def test_an_amount_already_on_a_cent_stays_on_it():
    # in exact arithmetic; 0.025 x 6 is 0.15000000000000002 in floating point, which a careless ceil makes 0.16
    assert _fees(("buy", 6, 2.0)) == {"orf": 0.09, "occ": 0.15, "cat": 0.01, "sec": 0.0, "taf": 0.0, "total": 0.25}
    assert _fees(("buy", 2, 2.0), ("buy", 2, 2.1), ("buy", 2, 2.2))["occ"] == 0.15
    assert _fees(("buy", 12, 2.0))["occ"] == 0.30
    assert _fees(("sell", 100, 5.00))["sec"] == 1.03                    # 0.0000206 x 5.00 x 100 x 100
    assert _fees(("sell", 1000, 0.50), session=date(2027, 1, 4))["taf"] == 3.29


def test_taf_is_charged_on_sales_from_2027_01_01_and_never_before_or_on_buys():
    assert _fees(("sell", 1, 6.0), session=date(2026, 12, 31))["taf"] == 0.0
    assert _fees(("sell", 1, 6.0), session=date(2027, 1, 1))["taf"] == 0.01      # from TAF_FROM itself
    assert _fees(("sell", 1, 6.0), session=pd.Timestamp("2027-01-04"))["taf"] == 0.01
    assert _fees(("buy", 5, 6.0), session=date(2027, 1, 4))["taf"] == 0.0
    assert _fees(("buy", 1, 6.0))["sec"] == 0.0                                    # SEC: sales only
    assert _fees(("sell", 2, 6.0))["sec"] == 0.03                                  # 0.02472


def test_a_day_without_fills_costs_nothing():
    assert _fees() == {"orf": 0.0, "occ": 0.0, "cat": 0.0, "sec": 0.0, "taf": 0.0, "total": 0.0}


@pytest.mark.parametrize("tp, stop, sale, ask, want", [
    (None, None, 6.0, 1.0, None), (None, None, 6.0, 20.0, None),
    (0.5, 2.0, 6.0, 3.0, "take_profit"),      # at half the credit
    (0.5, 2.0, 6.0, 2.0, "take_profit"),
    (0.5, 2.0, 6.0, 3.01, None),
    (0.5, 2.0, 6.0, 12.0, "stop"),            # at twice the credit
    (0.5, 2.0, 6.0, 15.0, "stop"),
    (0.5, 2.0, 6.0, 11.99, None),
    (0.5, None, 6.0, 12.0, None), (None, 2.0, 6.0, 1.0, None),
    (None, 2.0, 6.0, 12.0, "stop"), (0.5, None, 6.0, 3.0, "take_profit"),
    (3.0, 2.0, 1.0, 2.5, "take_profit"),      # both would fire: take profit is checked first
])
def test_exit_signal(tp, stop, sale, ask, want):
    assert E.exit_signal(tp, stop, sale, ask) == want


@pytest.mark.parametrize("strike, close, want", [
    (725.0, 724.99, "assigned"),      # below the strike by exactly $0.01: Alpaca's automatic exercise
    (725.0, 724.98, "assigned"), (725.0, 700.0, "assigned"),
    (725.0, 724.991, "expired"), (725.0, 724.995, "expired"), (725.0, 725.0, "expired"), (725.0, 731.0, "expired"),
    (725.5, 725.49, "assigned"), (725.5, 725.495, "expired"),
])
def test_expiry_outcome_at_the_one_cent_threshold(strike, close, want):
    assert E.expiry_outcome(strike, close) == want


def test_night_interest_is_cash_times_rate_times_days_over_360():
    assert E.night_interest(100000.0, 0.036, 1) == pytest.approx(10.0, abs=1e-9)
    assert E.night_interest(100000.0, 0.036, 3) == pytest.approx(30.0, abs=1e-9)          # a weekend
    assert E.night_interest(72800.0, 0.0365, 4) == pytest.approx(72800 * 0.0365 * 4 / 360, abs=1e-9)
    assert E.night_interest(0.0, 0.05, 3) == 0


# =====================================================================================================================
# the control's delta: Black-Scholes, by hand
# =====================================================================================================================
_N = NormalDist().cdf


def bs_by_hand(S, K, T, r, q, sigma):
    d1 = (math.log(S / K) + (r - q + sigma ** 2 / 2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    return K * math.exp(-r * T) * _N(-d2) - S * math.exp(-q * T) * _N(-d1), math.exp(-q * T) * _N(-d1)


def test_bs_put_on_known_cases():
    # the textbook case: S = K = 100, T = 1, r = 5%, sigma = 20%: d1 = 0.35, d2 = 0.15
    want = 100 * math.exp(-0.05) * _N(-0.15) - 100 * _N(-0.35)
    assert want == pytest.approx(5.573526022256971, abs=1e-12)
    assert E.bs_put(100, 100, 1.0, 0.05, 0.0, 0.2) == pytest.approx(want, abs=1e-9)
    assert E.bs_put(42, 40, 0.5, 0.10, 0.0, 0.2) == pytest.approx(0.8085993729000975, abs=1e-9)   # Hull's example
    for args in ((100, 95, 0.5, 0.03, 0.01, 0.25), (728.08, 728, 7 / 365, 0.036, 0.01, 0.15),
                 (728.08, 700, 7 / 365, 0.036, 0.01, 0.25), (650.0, 700, 1 / 365, 0.036, 0.01, 0.30)):
        assert E.bs_put(*args) == pytest.approx(bs_by_hand(*args)[0], abs=1e-9)


def test_put_exposure_is_exp_minus_qT_times_N_minus_d1():
    assert E.put_exposure(100, 100, 1.0, 0.05, 0.0, 0.2) == pytest.approx(_N(-0.35), abs=1e-12)
    assert E.put_exposure(100, 95, 0.5, 0.03, 0.01, 0.25) == pytest.approx(0.3300847108953797, abs=1e-12)
    assert E.put_exposure(728.08, 728, 7 / 365, 0.036, 0.01, 0.15) == pytest.approx(0.4840811773385038, abs=1e-12)
    deep_in = E.put_exposure(50, 100, 0.1, 0.03, 0.02, 0.2)
    assert deep_in == pytest.approx(math.exp(-0.02 * 0.1), abs=1e-9) and deep_in <= 1.0
    deep_out = E.put_exposure(200, 100, 0.1, 0.03, 0.02, 0.2)
    assert 0.0 <= deep_out < 1e-9
    xs = [E.put_exposure(S, 728, 7 / 365, 0.036, 0.01, 0.15) for S in (650, 700, 720, 728, 740, 800)]
    assert all(0.0 <= x <= 1.0 for x in xs) and xs == sorted(xs, reverse=True)


@pytest.mark.parametrize("args, sigma", [
    ((100, 100, 1.0, 0.05, 0.0), 0.2),
    ((728.08, 728, 7 / 365, 0.036, 0.01), 0.15),
    ((728.08, 728, (1 + 15 / 1440) / 365, 0.036, 0.01), 0.12),
    ((100, 95, 0.5, 0.03, 0.01), 0.6),
    ((728.08, 700, 7 / 365, 0.036, 0.01), 0.25),
    ((5000, 5000, 1.0, 0.03, 0.01), 0.2),       # a large vega: only a price tolerance keeps this within $0.0001
])
def test_implied_vol_round_trips_to_the_price_within_the_tolerance(args, sigma):
    p = bs_by_hand(*args, sigma)[0]
    iv = E.implied_vol(p, *args)
    assert E.IV_LOW <= iv <= E.IV_HIGH
    assert abs(bs_by_hand(*args, iv)[0] - p) <= E.IV_TOL + 1e-9
    assert iv == pytest.approx(sigma, abs=2e-3)


def test_implied_vol_is_clamped_to_its_bounds():
    args = (100, 100, 1.0, 0.0, 0.0)          # at sigma 0.01 this put is worth about 0.399; at 5.0 about 98.76
    low, high = bs_by_hand(*args, 0.01)[0], bs_by_hand(*args, 5.0)[0]
    assert 0.39 < low < 0.40 and 98.7 < high < 98.8
    assert E.implied_vol(0.0, *args) == E.IV_LOW
    assert E.implied_vol(0.2, *args) == E.IV_LOW
    assert E.implied_vol(low - 0.001, *args) == E.IV_LOW
    assert E.implied_vol(99.0, *args) == E.IV_HIGH
    assert E.implied_vol(high + 0.001, *args) == E.IV_HIGH


def test_time_to_expiry_runs_to_the_official_close_of_the_expiry_session():
    t = ny("2026-12-11 15:44:30").tz_convert("UTC")
    assert E.time_to_expiry(t, date(2026, 12, 18)) == pytest.approx((7 + 15.5 / 1440) / 365, abs=1e-12)
    assert E.time_to_expiry(t, "2026-12-14") == pytest.approx((3 + 15.5 / 1440) / 365, abs=1e-12)
    # an early close: the expiry session ends at 13:00
    t = ny("2026-12-24 12:44:00").tz_convert("UTC")
    assert E.time_to_expiry(t, pd.Timestamp("2026-12-24")) == pytest.approx((16 / 1440) / 365, abs=1e-12)
    t = ny("2026-11-25 15:45:00").tz_convert("UTC")
    assert E.time_to_expiry(t, date(2026, 11, 27)) == pytest.approx((1 + 21.25 / 24) / 365, abs=1e-12)


# =====================================================================================================================
# decide: O01 and its neighbours
# =====================================================================================================================
def test_O01_sells_on_the_weeks_last_session_for_next_weeks_last_expiry():
    s = "2026-12-11"
    _, quotes = chain(s)
    d = run("O01", s, quotes)
    new = sym("2026-12-18", 728)
    bid = quotes[new]["bid"]
    assert acts(d) == [("sale", new, "sell", 1, bid)]
    assert pd.Timestamp(d.actions[0]["quote_t"]) == quotes[new]["t"]
    want_fees = {"orf": 0.02, "occ": 0.03, "cat": 0.01, "sec": sec_fee(bid), "taf": 0.0}
    want_fees["total"] = round(sum(want_fees.values()), 2)
    assert fees_of(d) == want_fees
    assert float(d.cash_after) == pytest.approx(100000.0 + 100 * bid - want_fees["total"], abs=1e-6)
    assert norm_put(d.put_after) == norm_put(put("2026-12-18", 728, bid, s))
    assert d.problems == [] and d.notes == []


def test_O01_roll_day_closes_out_then_sells_and_the_cash_adds_up():
    s = "2026-12-18"                                          # Christmas Friday next week: expiry Thursday the 24th
    _, quotes = chain(s)
    old = put("2026-12-18", 720, 6.10, "2026-12-11")
    cash = 100604.0
    d = run("O01", s, quotes, cash=cash, open_put=old)
    new = sym("2026-12-24", 728)
    ask, bid = quotes[old["symbol"]]["ask"], quotes[new]["bid"]
    assert acts(d) == [("close_out", old["symbol"], "buy", 1, ask), ("sale", new, "sell", 1, bid)]
    assert [pd.Timestamp(a["quote_t"]) for a in d.actions] == [quotes[old["symbol"]]["t"], quotes[new]["t"]]
    want_fees = {"orf": 0.03, "occ": 0.05, "cat": 0.01, "sec": sec_fee(bid), "taf": 0.0}
    want_fees["total"] = round(sum(want_fees.values()), 2)
    assert fees_of(d) == want_fees
    assert float(d.cash_after) == pytest.approx(cash - 100 * ask + 100 * bid - want_fees["total"], abs=1e-6)
    assert norm_put(d.put_after) == norm_put(put("2026-12-24", 728, bid, s))
    assert d.problems == []


@pytest.mark.parametrize("session, expiry", [("2026-12-24", "2026-12-31"), ("2026-12-31", "2027-01-08"),
                                             ("2026-11-27", "2026-12-04"), ("2027-03-25", "2027-04-02")])
def test_O01_rolls_on_holiday_weeks_and_early_closes(session, expiry):
    _, quotes = chain(session)
    old = put(session, 725, 5.00, "2026-11-20")
    d = run("O01", session, quotes, open_put=old)
    new = sym(expiry, 728)
    assert acts(d) == [("close_out", old["symbol"], "buy", 1, quotes[old["symbol"]]["ask"]),
                       ("sale", new, "sell", 1, quotes[new]["bid"])]
    assert d.problems == []


@pytest.mark.parametrize("session", ["2026-12-14", "2026-12-15", "2026-12-16", "2026-12-17"])
def test_O01_holds_on_the_other_sessions_of_the_week(session):
    _, quotes = chain(session)
    held = put("2026-12-18", 728, 6.10, "2026-12-11")
    d = run("O01", session, quotes, cash=100609.0, open_put=held)
    nothing_happened(d, 100609.0, held)
    assert d.problems == []


@pytest.mark.parametrize("book, session", [("O01", "2026-12-09"), ("O01.n3", "2026-12-11"), ("O02.n4", "2026-12-11"),
                                           ("O02.n4", "2026-11-25"), ("O01", "2026-12-23")])
def test_no_put_and_no_sale_session_means_nothing_at_all(book, session):
    _, quotes = chain(session)
    d = run(book, session, quotes)
    nothing_happened(d, 100000.0, None)
    assert d.problems == []


def test_two_contracts_when_the_cash_holds_two():
    s = "2026-12-11"
    _, quotes = chain(s)
    d = run("O01", s, quotes, cash=200000.0)
    new = sym("2026-12-18", 728)
    bid = quotes[new]["bid"]
    assert acts(d) == [("sale", new, "sell", 2, bid)]
    want_fees = {"orf": 0.03, "occ": 0.05, "cat": 0.01, "sec": sec_fee(bid, 2), "taf": 0.0}
    want_fees["total"] = round(sum(want_fees.values()), 2)
    assert fees_of(d) == want_fees
    assert float(d.cash_after) == pytest.approx(200000.0 + 200 * bid - want_fees["total"], abs=1e-6)
    assert int(d.put_after["n"]) == 2


def test_the_roll_in_2027_pays_finras_taf():
    s = "2027-01-08"
    _, quotes = chain(s)
    old = put(s, 727, 5.50, "2026-12-31")
    d = run("O01", s, quotes, open_put=old)
    bid = quotes[sym("2027-01-15", 728)]["bid"]
    assert fees_of(d) == {"orf": 0.03, "occ": 0.05, "cat": 0.01, "sec": sec_fee(bid), "taf": 0.01,
                          "total": round(0.10 + sec_fee(bid), 2)}


@pytest.mark.parametrize("book, strike", [("O01.n1", 713), ("O01.n2", 691)])
def test_O01_neighbours_1_and_2_sell_below_the_money(book, strike):
    s = "2026-12-11"
    _, quotes = chain(s)
    d = run(book, s, quotes)
    new = sym("2026-12-18", strike)                     # 728.08 x 0.98 = 713.52; x 0.95 = 691.68
    assert acts(d) == [("sale", new, "sell", 1, quotes[new]["bid"])]


def test_O01_neighbour_3_sells_the_next_standard_monthly_on_the_monthly_expiry_session():
    s = "2026-12-18"
    _, quotes = chain(s)
    d = run("O01.n3", s, quotes)
    new = sym("2027-01-15", 728)
    assert acts(d) == [("sale", new, "sell", 1, quotes[new]["bid"])]
    s = "2027-01-15"
    _, quotes = chain(s)
    old = put("2027-01-15", 728, 12.0, "2026-12-18")
    d = run("O01.n3", s, quotes, open_put=old)
    new = sym("2027-02-19", 728)
    assert acts(d) == [("close_out", old["symbol"], "buy", 1, quotes[old["symbol"]]["ask"]),
                       ("sale", new, "sell", 1, quotes[new]["bid"])]


def test_only_puts_with_the_root_exactly_SPY_are_listed():
    s = "2026-12-11"
    m, quotes = chain(s, expiries=[date(2026, 12, 11), date(2026, 12, 18)], strikes=[float(k) for k in range(700, 726)])
    t = m - pd.Timedelta(minutes=1)
    quotes[sym("2026-12-18", 728, root="SPYX")] = quote(9.00, 9.02, t)      # another root (an adjusted contract)
    quotes[sym("2026-12-18", 728, kind="C")] = quote(9.00, 9.02, t)         # a call
    quotes[sym("2026-12-21", 728, root="SPYX")] = quote(9.00, 9.02, t)      # a later expiry, other root only
    d = run("O01", s, quotes)
    new = sym("2026-12-18", 725)
    assert acts(d) == [("sale", new, "sell", 1, quotes[new]["bid"])]


def test_sizing_uses_the_cash_after_the_close_out_and_before_any_fee():
    s = "2026-12-18"
    _, quotes = chain(s)
    old = put("2026-12-18", 720, 6.10, "2026-12-11")
    ask = 2.50                                                 # exact in binary, so the cash below is exact too
    quotes = _replace(quotes, old["symbol"], dict(quotes[old["symbol"]], bid=2.48, ask=ask))
    # after the buy-back exactly 72,800 is left: one contract at 728 fits (the day's fees come off afterwards)
    d = run("O01", s, quotes, cash=72800.0 + 100 * ask, open_put=old)
    assert [a[0] for a in acts(d)] == ["close_out", "sale"] and int(d.actions[1]["n"]) == 1
    # one cent short after the buy-back: none fits, though the cash before it would have held one
    d = run("O01", s, quotes, cash=72799.99 + 100 * ask, open_put=old)
    assert [a[0] for a in acts(d)] == ["close_out"]
    assert any("one contract does not fit" in p for p in d.problems)
    assert d.put_after is None


def test_n_zero_sells_nothing_and_says_one_contract_does_not_fit():
    s = "2026-12-11"
    _, quotes = chain(s)
    d = run("O01", s, quotes, cash=50000.0)
    nothing_happened(d, 50000.0, None)
    assert any("one contract does not fit" in p for p in d.problems)


# =====================================================================================================================
# decide: the owner's exits (O01 neighbour 4)
# =====================================================================================================================
def _with_ask(quotes, symbol, ask, **kw):
    q = dict(quotes[symbol])
    q.update(ask=ask, bid=round(ask - 0.02, 2), **kw)
    out = dict(quotes)
    out[symbol] = q
    return out


@pytest.mark.parametrize("ask, step", [(3.00, "take_profit"), (2.40, "take_profit"), (12.00, "stop"), (13.50, "stop"),
                                       (3.01, None), (11.99, None), (6.00, None)])
def test_O01_neighbour_4_exits_on_a_hold_day(ask, step):
    s = "2026-12-15"
    _, quotes = chain(s)
    held = put("2026-12-18", 728, 6.00, "2026-12-11")
    quotes = _with_ask(quotes, held["symbol"], ask)
    d = run("O01.n4", s, quotes, cash=100599.94, open_put=held)
    if step is None:
        nothing_happened(d, 100599.94, held)
        return
    assert acts(d) == [(step, held["symbol"], "buy", 1, ask)]
    assert fees_of(d) == {"orf": 0.02, "occ": 0.03, "cat": 0.01, "sec": 0.0, "taf": 0.0, "total": 0.06}
    assert float(d.cash_after) == pytest.approx(100599.94 - 100 * ask - 0.06, abs=1e-6)
    assert d.put_after is None and d.problems == []


def test_the_baseline_never_exits_early():
    s = "2026-12-15"
    _, quotes = chain(s)
    held = put("2026-12-18", 728, 6.00, "2026-12-11")
    for ask in (1.00, 20.00):
        d = run("O01", s, _with_ask(quotes, held["symbol"], ask), cash=100599.94, open_put=held)
        nothing_happened(d, 100599.94, held)


def test_on_the_expiry_session_it_is_a_close_out_not_an_exit_and_the_roll_goes_on():
    s = "2026-12-18"
    _, quotes = chain(s)
    held = put("2026-12-18", 728, 6.00, "2026-12-11")
    quotes = _with_ask(quotes, held["symbol"], 1.00)
    d = run("O01.n4", s, quotes, open_put=held)
    new = sym("2026-12-24", 728)
    assert acts(d) == [("close_out", held["symbol"], "buy", 1, 1.00), ("sale", new, "sell", 1, quotes[new]["bid"])]


def test_after_an_exit_nothing_is_sold_that_session_even_on_a_sale_session():
    # SPEC section 4 step 2: "a book that exited earlier the same session does not sell that session"
    s = "2026-12-18"
    _, quotes = chain(s)
    held = put("2026-12-24", 728, 6.00, "2026-12-11")         # a put whose expiry is after this sale session
    quotes = _with_ask(quotes, held["symbol"], 2.50)
    d = run("O01.n4", s, quotes, open_put=held)
    assert acts(d) == [("take_profit", held["symbol"], "buy", 1, 2.50)]
    assert d.put_after is None


@pytest.mark.parametrize("kw", [{"t": (ny("2026-12-15 15:45") - pd.Timedelta(minutes=21)).tz_convert("UTC")},
                                {"t": (ny("2026-12-15 15:45") + pd.Timedelta(seconds=6)).tz_convert("UTC")},
                                {"ask_size": 0}])
def test_no_exit_on_an_unusable_quote(kw):
    s = "2026-12-15"
    _, quotes = chain(s)
    held = put("2026-12-18", 728, 6.00, "2026-12-11")
    d = run("O01.n4", s, _with_ask(quotes, held["symbol"], 2.00, **kw), cash=100599.94, open_put=held)
    nothing_happened(d, 100599.94, held)


# =====================================================================================================================
# decide: O02 and its neighbours
# =====================================================================================================================
@pytest.mark.parametrize("session, expiry", [
    ("2026-12-07", "2026-12-08"),
    ("2026-12-11", "2026-12-14"),       # Friday's sale expires on Monday
    ("2026-11-25", "2026-11-27"),       # over Thanksgiving, to the early close
    ("2026-11-27", "2026-11-30"),       # sold at the early close (12:45)
    ("2026-12-24", "2026-12-28"),       # 4 calendar days
    ("2026-12-31", "2027-01-04"),
    ("2027-03-25", "2027-03-29"),       # over Good Friday
])
def test_O02_sells_the_put_expiring_at_the_next_listed_session(session, expiry):
    _, quotes = chain(session)
    d = run("O02", session, quotes)
    new = sym(expiry, 728)
    assert acts(d) == [("sale", new, "sell", 1, quotes[new]["bid"])]
    assert norm_put(d.put_after) == norm_put(put(expiry, 728, quotes[new]["bid"], session))


def test_O02_rolls_every_session():
    s = "2026-12-11"
    _, quotes = chain(s)
    old = put("2026-12-11", 726, 2.75, "2026-12-10")
    d = run("O02", s, quotes, cash=100274.90, open_put=old)
    new = sym("2026-12-14", 728)
    ask, bid = quotes[old["symbol"]]["ask"], quotes[new]["bid"]
    assert acts(d) == [("close_out", old["symbol"], "buy", 1, ask), ("sale", new, "sell", 1, bid)]
    total = round(0.09 + sec_fee(bid), 2)
    assert float(d.cash_after) == pytest.approx(100274.90 - 100 * ask + 100 * bid - total, abs=1e-6)


def test_O02_five_calendar_day_limit():
    s = "2026-12-24"
    exps = [date(2026, 12, 24)] + [x.date() for x in cal.sessions("2026-12-30", "2027-01-20")]   # no 28th or 29th
    _, quotes = chain(s, expiries=exps)
    d = run("O02", s, quotes)
    nothing_happened(d, 100000.0, None)
    assert d.problems
    exps = [date(2026, 12, 24), date(2026, 12, 29), date(2026, 12, 30)]                            # 5 days: fine
    _, quotes = chain(s, expiries=exps)
    d = run("O02", s, quotes)
    assert acts(d) == [("sale", sym("2026-12-29", 728), "sell", 1, quotes[sym("2026-12-29", 728)]["bid"])]


def test_O02_a_missing_next_expiry_is_held_through_the_session_between():
    exps = [date(2026, 12, 14), date(2026, 12, 16), date(2026, 12, 17)]          # no Tuesday expiry
    _, quotes = chain("2026-12-14", expiries=exps)
    d = run("O02", "2026-12-14", quotes)
    assert acts(d)[0][1] == sym("2026-12-16", 728)
    held = put("2026-12-16", 728, 4.10, "2026-12-14")
    _, quotes = chain("2026-12-15")
    d = run("O02", "2026-12-15", quotes, cash=100409.9, open_put=held)           # held, not closed, nothing sold
    nothing_happened(d, 100409.9, held)


@pytest.mark.parametrize("book, strike", [("O02.n1", 720), ("O02.n2", 713)])
def test_O02_neighbours_1_and_2(book, strike):
    _, quotes = chain("2026-12-08")
    d = run(book, "2026-12-08", quotes)
    new = sym("2026-12-09", strike)
    assert acts(d) == [("sale", new, "sell", 1, quotes[new]["bid"])]


def test_O02_neighbour_3_sells_the_second_expiry_every_other_session():
    _, quotes = chain("2026-12-07")
    d = run("O02.n3", "2026-12-07", quotes)
    assert acts(d) == [("sale", sym("2026-12-09", 728), "sell", 1, quotes[sym("2026-12-09", 728)]["bid"])]
    held = put("2026-12-09", 728, 5.0, "2026-12-07")
    _, quotes = chain("2026-12-08")
    nothing_happened(run("O02.n3", "2026-12-08", quotes, cash=100499.9, open_put=held), 100499.9, held)
    _, quotes = chain("2026-12-09")
    d = run("O02.n3", "2026-12-09", quotes, cash=100499.9, open_put=held)
    assert acts(d) == [("close_out", held["symbol"], "buy", 1, quotes[held["symbol"]]["ask"]),
                       ("sale", sym("2026-12-11", 728), "sell", 1, quotes[sym("2026-12-11", 728)]["bid"])]


def test_O02_neighbour_4_closes_out_on_friday_but_sells_only_before_a_single_night():
    _, quotes = chain("2026-12-11")
    held = put("2026-12-11", 728, 2.0, "2026-12-10")
    d = run("O02.n4", "2026-12-11", quotes, cash=100199.9, open_put=held)
    assert acts(d) == [("close_out", held["symbol"], "buy", 1, quotes[held["symbol"]]["ask"])]
    assert d.put_after is None and d.problems == []
    _, quotes = chain("2026-12-10")
    d = run("O02.n4", "2026-12-10", quotes)
    assert acts(d) == [("sale", sym("2026-12-11", 728), "sell", 1, quotes[sym("2026-12-11", 728)]["bid"])]


# =====================================================================================================================
# decide: failing closed (cards' rule 11)
# =====================================================================================================================
def _replace(quotes, symbol, q):
    out = dict(quotes)
    out[symbol] = q
    return out


def _bad_sale_quotes(session):
    m, quotes = chain(session)
    target = sym("2026-12-18", 728)
    base = quotes[target]
    t_ok = base["t"]
    return target, quotes, [
        None,
        dict(base, t=(m - pd.Timedelta(minutes=20, seconds=1)).tz_convert("UTC")),     # stale
        dict(base, t=(m + pd.Timedelta(seconds=6)).tz_convert("UTC")),                 # after the moment + 5 s
        dict(base, bid=0.0),
        dict(base, bid=0.009),
        dict(base, bid_size=0),
        dict(base, bid=base["ask"] + 0.01),
        dict(base, bid=None),
        dict(base, ask=None, t=t_ok),
    ]


def test_each_unusable_sale_quote_fails_closed_with_a_reason():
    s = "2026-12-11"
    target, quotes, bads = _bad_sale_quotes(s)
    for bad in bads:
        d = run("O01", s, _replace(quotes, target, bad))
        nothing_happened(d, 100000.0, None)
        assert d.problems and all(isinstance(p, str) and p for p in d.problems)


def test_the_age_limit_is_inclusive_at_twenty_minutes():
    s = "2026-12-11"
    m, quotes = chain(s)
    target = sym("2026-12-18", 728)
    d = run("O01", s, _replace(quotes, target, dict(quotes[target], t=(m - pd.Timedelta(minutes=20)).tz_convert("UTC"))))
    assert [a[0] for a in acts(d)] == ["sale"]
    d = run("O01", s, _replace(quotes, target, dict(quotes[target], t=m.tz_convert("UTC"))))
    assert [a[0] for a in acts(d)] == ["sale"]


@pytest.mark.parametrize("book", ["O01", "O02"])
def test_no_reference_price_means_no_sale(book):
    s = "2026-12-11"
    _, quotes = chain(s)
    d = run(book, s, quotes, reference=None)
    nothing_happened(d, 100000.0, None)
    assert d.problems
    # on a roll day the close-out still happens: it needs no reference price
    old = put(s, 726, 2.0, "2026-12-10")
    d = run(book, s, quotes, reference=None, open_put=old)
    assert acts(d) == [("close_out", old["symbol"], "buy", 1, quotes[old["symbol"]]["ask"])]
    assert d.put_after is None and d.problems


def test_no_listed_expiry_or_no_strike_in_reach_fails_closed():
    s = "2026-12-11"
    _, quotes = chain(s, expiries=[date(2026, 12, 11), date(2026, 12, 21), date(2026, 12, 22)])
    d = run("O01", s, quotes)                                   # nothing listed in the next week
    nothing_happened(d, 100000.0, None)
    assert d.problems
    _, quotes = chain(s, strikes=[700.0, 710.0, 720.0, 730.0])  # 720 is more than 1% below 728.08
    d = run("O01", s, quotes)
    nothing_happened(d, 100000.0, None)
    assert d.problems
    _, quotes = chain(s, strikes=[700.0, 721.0, 730.0])
    assert [a[1] for a in acts(run("O01", s, quotes))] == [sym("2026-12-18", 721)]
    d = run("O02", s, {})                                       # an empty chain
    nothing_happened(d, 100000.0, None)
    assert d.problems


@pytest.mark.parametrize("book, session, holiday", [("O01", "2027-03-19", "2027-03-26"),
                                                    ("O02", "2027-03-25", "2027-03-26")])
def test_the_calendar_and_the_chain_disagreeing_about_an_expiry_fails_closed(book, session, holiday):
    # CARD rule 11: "the exchange calendar and the chain disagree about an expiry date" fails closed. Here the chain
    # lists Good Friday 2027 (no session) as an expiry and the book's rule would pick it.
    exps = sessions_from(session) + [date.fromisoformat(holiday)]
    _, quotes = chain(session, expiries=sorted(exps))
    d = run(book, session, quotes)
    nothing_happened(d, 100000.0, None)
    assert d.problems


@pytest.mark.parametrize("book", ["O01", "O02", "O01.n4"])
def test_a_close_out_that_cannot_be_done_keeps_the_put_and_blocks_the_sale(book):
    s = "2026-12-11"
    m, quotes = chain(s)
    old = put(s, 726, 2.0, "2026-12-04")
    stale = dict(quotes[old["symbol"]], t=(m - pd.Timedelta(minutes=30)).tz_convert("UTC"))
    for bad in (_replace(quotes, old["symbol"], stale), _replace(quotes, old["symbol"], None),
                {k: v for k, v in quotes.items() if k != old["symbol"]},
                _replace(quotes, old["symbol"], dict(quotes[old["symbol"]], ask_size=0))):
        d = run(book, s, bad, cash=100199.9, open_put=old)
        nothing_happened(d, 100199.9, old)                      # the put is kept; nothing new is sold
        assert d.problems


# =====================================================================================================================
# decide: suspension (kill rules) and the notes
# =====================================================================================================================
def test_a_suspended_book_only_buys_back():
    s = "2026-12-15"
    _, quotes = chain(s)
    held = put("2026-12-18", 728, 6.0, "2026-12-11")
    d = run("O01", s, quotes, cash=100599.94, open_put=held, suspended=True)       # a hold day: bought back now
    ask = quotes[held["symbol"]]["ask"]
    assert [(a[1], a[2], a[3], a[4]) for a in acts(d)] == [(held["symbol"], "buy", 1, ask)]
    assert float(d.cash_after) == pytest.approx(100599.94 - 100 * ask - 0.06, abs=1e-6)
    assert d.put_after is None
    s = "2026-12-11"                                                                # a sale session: no sale
    _, quotes = chain(s)
    nothing_happened(run("O01", s, quotes, suspended=True), 100000.0, None)
    nothing_happened(run("O02", s, quotes, suspended=True), 100000.0, None)
    old = put(s, 726, 2.0, "2026-12-10")                                            # a roll day: close-out only
    d = run("O02", s, quotes, cash=100199.9, open_put=old, suspended=True)
    assert [(a[1], a[2]) for a in acts(d)] == [(old["symbol"], "buy")] and d.put_after is None


def test_bid_below_intrinsic_is_noted_for_the_put_left_open():
    s = "2026-12-15"
    _, quotes = chain(s)
    held = put("2026-12-18", 728, 6.0, "2026-12-11")
    q = quotes[held["symbol"]]
    d = run("O01", s, _replace(quotes, held["symbol"], dict(q, bid=27.90, ask=28.40)), reference=700.0,
            cash=100599.94, open_put=held)
    assert any("bid below intrinsic" in n for n in d.notes)                          # 27.90 < 728 - 700
    d = run("O01", s, _replace(quotes, held["symbol"], dict(q, bid=28.10, ask=28.60)), reference=700.0,
            cash=100599.94, open_put=held)
    assert not any("bid below intrinsic" in n for n in d.notes)
    d = run("O01", s, quotes, cash=100599.94, open_put=held)                         # out of the money: no note
    assert d.notes == []


# =====================================================================================================================
# look-ahead: nothing stamped after the decision moment can change a decision
# =====================================================================================================================
def _scenarios():
    yield "O01", "2026-12-11", None
    yield "O01", "2026-12-18", put("2026-12-18", 726, 6.0, "2026-12-11")
    yield "O01", "2026-12-15", put("2026-12-18", 726, 6.0, "2026-12-11")
    yield "O01.n4", "2026-12-15", put("2026-12-18", 728, 9.0, "2026-12-11")
    yield "O01.n3", "2026-12-18", None
    yield "O02", "2026-12-11", put("2026-12-11", 726, 2.0, "2026-12-10")
    yield "O02.n3", "2026-12-08", put("2026-12-09", 726, 2.0, "2026-12-07")
    yield "O02.n4", "2026-12-10", None


def _same(a, b):
    assert acts(a) == acts(b)
    assert [pd.Timestamp(x["quote_t"]) for x in a.actions] == [pd.Timestamp(x["quote_t"]) for x in b.actions]
    assert fees_of(a) == fees_of(b)
    assert float(a.cash_after) == pytest.approx(float(b.cash_after), abs=1e-9)
    assert norm_put(a.put_after) == norm_put(b.put_after)
    assert bool(a.problems) == bool(b.problems)
    assert list(a.notes) == list(b.notes)


@pytest.mark.parametrize("flavour", ["a random third", "the contracts the rules use"])
@pytest.mark.parametrize("book, session, open_put", list(_scenarios()))
def test_scrambling_every_quote_stamped_after_the_moment_never_changes_the_decision(book, session, open_put, flavour):
    rng = random.Random(f"{book}{session}{flavour}")
    m, quotes = chain(session)
    # beyond the 5-second clock allowance of the cards' clarification of 2026-12-05 (inside it a quote is "at" the moment)
    after = lambda: (m + pd.Timedelta(seconds=rng.randint(6, 1800))).tz_convert("UTC")  # noqa: E731
    # stamp after the moment either a random third of the chain, or the contracts the rule would sell and the open put
    if flavour == "a random third":
        targets = {k for k in quotes if rng.random() < 0.33}
    else:
        targets = {sym(e, k) for e in ("2026-12-14", "2026-12-18", "2026-12-24", "2027-01-15", "2026-12-09",
                                       "2026-12-11") for k in (713, 720, 726, 728)}
        if open_put:
            targets.add(open_put["symbol"])
    base_quotes = {k: (dict(v, t=after()) if k in targets else v) for k, v in quotes.items()}
    cash = 100000.0 + (100 * open_put["sale_price"] if open_put else 0.0)
    base = run(book, session, base_quotes, cash=cash, open_put=open_put, reference=REF if open_put is None else 700.0)
    for _ in range(6):
        scrambled = {}
        for k, v in base_quotes.items():
            if k in targets:
                bid = round(rng.uniform(0.0, 40.0), 2)
                v = {"bid": bid, "ask": round(bid + rng.uniform(0.0, 0.5), 2), "bid_size": rng.randint(0, 50),
                     "ask_size": rng.randint(0, 50), "t": after()}
            scrambled[k] = v
        _same(run(book, session, scrambled, cash=cash, open_put=open_put,
                  reference=REF if open_put is None else 700.0), base)


def test_the_scramble_bites_on_quotes_stamped_before_the_moment():
    """The control experiment: the same change to quotes stamped BEFORE the moment does change the decision, so the
    scramble test above is not passing for want of a decision to change."""
    s = "2026-12-11"
    _, quotes = chain(s)
    target = sym("2026-12-18", 728)
    a = run("O01", s, quotes)
    b = run("O01", s, _replace(quotes, target, dict(quotes[target], bid=quotes[target]["bid"] + 1.0,
                                                    ask=quotes[target]["ask"] + 1.0)))
    assert acts(a) != acts(b)


def test_decide_accepts_plain_dates():
    """Dates are datetime.date or anything pandas.Timestamp accepts (SPEC section 4)."""
    s = date(2026, 12, 18)
    _, quotes = chain(s)
    old = put(s, 720, 6.10, date(2026, 12, 11))
    st = E.BookState(cash=100604.0, put=old, shares=0, suspended=False)
    inp = E.DecisionInputs(session=s, moment=moment_of(s), reference=REF, quotes=quotes, rate=0.036)
    d = E.decide(spec("O01"), st, inp)
    assert [a[0] for a in acts(d)] == ["close_out", "sale"]


def test_decide_is_pure_it_changes_none_of_its_inputs():
    s = "2026-12-18"
    _, quotes = chain(s)
    old = put(s, 720, 6.10, "2026-12-11")
    st = E.BookState(cash=100604.0, put=copy.deepcopy(old), shares=0, suspended=False)
    inp = E.DecisionInputs(session=pd.Timestamp(s), moment=moment_of(s), reference=REF, quotes=copy.deepcopy(quotes),
                           rate=0.036)
    first = E.decide(spec("O01"), st, inp)
    assert st.put == old and st.cash == 100604.0 and inp.quotes == quotes and inp.reference == REF
    _same(E.decide(spec("O01"), st, inp), first)                    # and the same inputs give the same decision
    for attr in ("actions", "fees", "cash_after", "put_after", "problems", "notes"):
        assert hasattr(first, attr)


# ---------------------------------------------------------------------------------------------------------------------
# the cards' clarification of 2026-12-05 (added by the lead when the blind tests were merged): the decision moment is
# when the reads have returned, and a quote stamped up to 5 seconds after it counts as stamped at it (the two clocks)

def test_a_quote_stamped_up_to_five_seconds_after_the_moment_is_usable_and_not_one_later():
    assert E.CLOCK_ALLOWANCE == pd.Timedelta(seconds=5)
    assert E.quote_problem(good(t=(M + pd.Timedelta(seconds=5)).tz_convert("UTC")), M, "sell", 1, 20) is None
    late = E.quote_problem(good(t=(M + pd.Timedelta(seconds=5, milliseconds=1)).tz_convert("UTC")), M, "sell", 1, 20)
    assert late is not None
