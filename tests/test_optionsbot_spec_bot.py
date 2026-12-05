"""Spec tests for the options bot as a whole (research/drafts/options-1/SPEC.md sections 5 to 12a): the ledger, the
four phases, the controls, cycles and leads, catch-up, idempotency, the nightly self-check, kill rules and messages.

Written blind, from the SPEC and the cards O01 and O02 only, before the bot existed, so they could not be run against it
when written. PAPER and SHADOW only: a made-up market (FakeMarket, the provider interface of SPEC section 12a) answers
every read, a fake notifier records every message, and every file lives in a temporary folder. No network.

ASSUMPTIONS the SPEC leaves open are marked in place. The main ones:
- the decision moment is the `now` given to run_phase / run_due (no wall clock in a replay);
- `book_state("<book>.control")` reads a book's control (section 1 names controls `<book>.control`);
- the day's fees of a book are carried by its option fills so that they add up to `day_fees(...)["total"]`;
- run_phase outside its window either raises or returns a dict whose status is not "DONE", and books nothing;
- every read goes through the provider (section 12a), the T-bill rate and SPY's dividends included.
The made-up market stamps every quote 30 seconds before the request and the decision runs at 15:46:40, so the decision
moment, the sale quote and the buy-back quote all fall in the one-minute bar of 15:46: every reading of "the bar that
contains the quote's timestamp" gives the same price.
"""
from __future__ import annotations

import copy
import gzip
import hashlib
import json
import math
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import pytest
import yaml

from qlab import cal
from qlab.optionsbot import bot as ob
from qlab.optionsbot import clock
from qlab.optionsbot import config as ocfg
from qlab.optionsbot import engine as E
from qlab.optionsbot.feed import FeedError

NY = "America/New_York"
RATE = 0.036                       # the made-up T-bill rate, plus a hundredth of a percent a day (FakeMarket.rate)
SIGMA = 0.15                       # the made-up implied volatility of every put
Q = 0.010                          # the cards' dividend_yield
CONTROL_COST = 0.005               # the cards' control_cost_per_share
CARDS = Path(__file__).resolve().parents[1] / "research" / "drafts" / "options-1"
BOOKS = ("O01", "O01.n1", "O01.n2", "O01.n3", "O01.n4", "O02", "O02.n1", "O02.n2", "O02.n3", "O02.n4")
CARD_FILES = {"O01": "O01-weekly-cash-secured-put.md", "O02": "O02-one-session-put.md"}
FORTNIGHT = [x.normalize() for x in cal.sessions("2026-12-07", "2026-12-18")]
DECIDE_AFTER = pd.Timedelta(minutes=1, seconds=40)          # the replay decides at 15:46:40 (12:46:40)
RUN_AFTER = {"OPEN_BOOK": pd.Timedelta(minutes=1), "DECIDE": DECIDE_AFTER, "CLOSE_BOOK": pd.Timedelta(minutes=1),
             "CHECK": pd.Timedelta(minutes=1)}


# =====================================================================================================================
# helpers
# =====================================================================================================================
def S_(x) -> pd.Timestamp:
    ts = pd.Timestamp(x)
    if ts.tzinfo is not None:
        ts = ts.tz_convert(NY).tz_localize(None)
    return ts.normalize()


def day(x) -> str:
    return f"{S_(x):%Y-%m-%d}"


def ny(text) -> pd.Timestamp:
    return pd.Timestamp(text, tz=NY)


def utc(x) -> pd.Timestamp:
    ts = pd.Timestamp(x)
    return ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")


def iso(ts) -> str:
    return utc(ts).strftime("%Y-%m-%dT%H:%M:%SZ")


def occ(expiry, strike, kind="P") -> str:
    return f"SPY{S_(expiry):%y%m%d}{kind}{int(round(strike * 1000)):08d}"


def parse(symbol: str):
    tail = symbol[-15:]
    return date(2000 + int(tail[:2]), int(tail[2:4]), int(tail[4:6])), int(tail[7:]) / 1000.0


def _N(x):
    return 0.5 * math.erfc(-x / math.sqrt(2.0))


def bs_put(S, K, T, r=RATE, q=Q, sigma=SIGMA):
    d1 = (math.log(S / K) + (r - q + sigma * sigma / 2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    return K * math.exp(-r * T) * _N(-d2) - S * math.exp(-q * T) * _N(-d1)


def card_params(book: str) -> dict:
    meta = yaml.safe_load((CARDS / CARD_FILES[book[:3]]).read_text().split("---", 2)[1])
    p = dict(meta["params"])
    if ".n" in book:
        p.update(meta["neighbors"][int(book[-1]) - 1]["params"])
    return p


def field(obj, name):
    return obj[name] if isinstance(obj, dict) else getattr(obj, name)


class FakeNotifier:
    def __init__(self):
        self.sent = []

    def send(self, severity, title, body="", fields=None):
        self.sent.append((severity, title, body or ""))
        return {"delivered": False}


# =====================================================================================================================
# the made-up market (the provider interface of SPEC section 12a)
# =====================================================================================================================
class FakeMarket:
    """SPY's one-minute closes rise a cent a minute and pass through REF[session] at the reference bar (the bar that
    starts at close - 31 min, 15:29); the official open is the 09:30 bar's close less 10 cents and the official close
    the last bar's close. Every SPY put of every session up to 45 days ahead is listed at whole-dollar strikes; its quote
    is the Black-Scholes price at 15% volatility (on the SPY level of the minute it is stamped in, or the official close
    after the close; at least $0.05 while the put lives) a cent either side, 25 contracts a side, stamped 30 seconds
    before the request (or 16:14:30 after the close). Option trades sit at the quote's mid, so every fill passes the
    fill check."""

    def __init__(self, refs: dict):
        self.ref = {S_(k): float(v) for k, v in refs.items()}
        self.now = None
        self.calls = defaultdict(list)
        self.missing_bars = set()            # (YYYY-MM-DD, "HH:MM") bars that never arrive
        self.late_shift = 0.0                # added to every bar that starts at or after close - 30 min
        self.official_override = {}          # session -> {"o": .., "c": ..}
        self.chain_raises = 0                # how many chain() calls raise FeedError from now on
        self.trades_raise = False

    # ---- SPY
    def level(self, s, start) -> float:
        s = S_(s)
        k = (start - (cal.session_close(s) - pd.Timedelta(minutes=31))) / pd.Timedelta(minutes=1)
        return round(self.ref[s] + 0.01 * k, 2)

    def bar(self, s, start) -> float:
        c = self.level(s, start)
        if start >= cal.session_close(S_(s)) - pd.Timedelta(minutes=30):
            c = round(c + self.late_shift, 2)
        return c

    def official(self, s) -> dict:
        s = S_(s)
        if s in self.official_override:
            return dict(self.official_override[s])
        return {"o": round(self.bar(s, cal.session_open(s)) - 0.10, 2),
                "c": self.bar(s, cal.session_close(s) - pd.Timedelta(minutes=1))}

    def spy_minute_bars(self, session, end):
        s = S_(session)
        end = pd.Timestamp(end)
        end = end.tz_localize(NY) if end.tzinfo is None else end
        self.calls["spy_minute_bars"].append((s, end, self.now))
        out, t, close = [], cal.session_open(s), cal.session_close(s)
        while t < close and t < end:                 # bars that START before `end`: either reading of "end"
            if (day(s), t.strftime("%H:%M")) not in self.missing_bars:
                c = self.bar(s, t)
                out.append({"t": iso(t), "o": c, "h": round(c + 0.02, 2), "l": round(c - 0.02, 2), "c": c, "v": 1000})
            t += pd.Timedelta(minutes=1)
        return out

    def spy_bar_close_at(self, ts):
        ts = utc(ts).tz_convert(NY)
        self.calls["spy_bar_close_at"].append(ts)
        s = S_(ts)
        if not cal.is_session(s):
            return None
        start = ts.floor("min")
        if start < cal.session_open(s) or start >= cal.session_close(s):
            return None
        if (day(s), start.strftime("%H:%M")) in self.missing_bars:
            return None
        return self.bar(s, start)

    def spy_official(self, session):
        self.calls["spy_official"].append(S_(session))
        return self.official(session)

    # ---- options
    def session_at(self, at) -> pd.Timestamp:
        d = S_(at)
        if cal.is_session(d) and at >= cal.session_open(d):
            return d
        return S_(cal.previous_session(d))

    def stamp(self, at) -> pd.Timestamp:
        s = self.session_at(at)
        return min(at, cal.session_close(s) + pd.Timedelta(minutes=15)) - pd.Timedelta(seconds=30)

    def quote(self, symbol, at) -> dict:
        """The raw snapshot of `symbol` as a request at `at` would see it."""
        at = pd.Timestamp(at).tz_convert(NY)
        s = self.session_at(at)
        st = self.stamp(at)
        S = self.official(s)["c"] if st >= cal.session_close(s) else self.level(s, st.floor("min"))
        expiry, K = parse(symbol)
        T = (cal.session_close(pd.Timestamp(expiry)) - st).total_seconds() / 86400 / 365
        mid = max(bs_put(S, K, T), 0.05) if T > 0 else max(K - S, 0.0)      # no live put quotes below a nickel
        bid, ask = round(max(mid - 0.01, 0.0), 2), max(round(mid + 0.01, 2), 0.01)
        return {"latestQuote": {"bp": bid, "ap": ask, "bs": 25, "as": 25, "t": iso(st), "bx": "C", "ax": "C"},
                "latestTrade": {"p": round(mid, 2), "s": 1, "t": iso(st)}}

    def q(self, symbol, at) -> dict:
        """The quote as SPEC section 3 parses it."""
        lq = self.quote(symbol, at)["latestQuote"]
        return {"bid": lq["bp"], "ask": lq["ap"], "bid_size": lq["bs"], "ask_size": lq["as"], "t": utc(lq["t"])}

    def chain(self, session, strike_gte, strike_lte, exp_gte, exp_lte):
        self.calls["chain"].append((S_(session), float(strike_gte), float(strike_lte), S_(exp_gte), S_(exp_lte),
                                    self.now))
        if self.chain_raises > 0:
            self.chain_raises -= 1
            raise FeedError("made-up failure of the chain request")
        out = {}
        for e in cal.sessions(S_(exp_gte), S_(exp_lte)):
            for k in range(math.ceil(float(strike_gte)), math.floor(float(strike_lte)) + 1):
                out[occ(e, k)] = self.quote(occ(e, k), self.now)
        return out

    def snapshots(self, symbols):
        symbols = list(symbols)
        self.calls["snapshots"].append((symbols, self.now))
        return {x: self.quote(x, self.now) for x in symbols}

    def option_trades(self, symbol, start, end):
        start, end = utc(start), utc(end)
        self.calls["option_trades"].append((symbol, start, end))
        if self.trades_raise:
            raise FeedError("made-up failure of the trades request")
        mid_t = start + (end - start) / 2
        lq = self.quote(symbol, mid_t + pd.Timedelta(seconds=30))["latestQuote"]
        return [{"t": iso(mid_t), "p": round((lq["bp"] + lq["ap"]) / 2, 4), "s": 1}]

    def rate(self, session) -> float:
        """A T-bill rate that differs from one session to the next, so today's rate cannot pass for yesterday's."""
        return round(RATE + 0.0001 * (S_(session).day % 4), 6)

    def tbill(self, session):
        self.calls["tbill"].append(S_(session))
        return self.rate(session)

    def spy_dividend(self, session):
        return 0.0


def calm_refs(first="2026-12-01", last="2026-12-31", start=728.08, step=0.30) -> dict:
    return {s: round(start + step * i, 2) for i, s in enumerate(cal.sessions(first, last))}


# =====================================================================================================================
# running the bot
# =====================================================================================================================
def new_bot(root: Path, market: FakeMarket):
    note = FakeNotifier()
    bot = ob.OptionsBot(ocfg.load(), ob.BotPaths(root), note, market)
    return bot, note


def at(s, phase) -> pd.Timestamp:
    return clock.times(S_(s))[phase] + RUN_AFTER[phase]


def run(bot, market, s, phase, now=None):
    now = now if now is not None else at(s, phase)
    market.now = now
    return bot.run_phase(S_(s), phase, now)


def run_session(bot, market, s, phases=clock.PHASES, log=None):
    for phase in phases:
        before = len(log["note"].sent) if log else 0
        run(bot, market, s, phase)
        assert bot.phase_status(S_(s), phase) == "DONE", (day(s), phase)
        if log is not None:
            log["messages"][(day(s), phase)] = log["note"].sent[before:]
            if phase == "CLOSE_BOOK":
                log["states"][day(s)] = {b: copy.deepcopy(bot.book_state(b)) for b in log["books"]}


def run_due(bot, market, now):
    market.now = now
    return bot.run_due(now)


def option_fills(bot, session=None, book=None, phase="DECIDE"):
    out = []
    for f in bot.fills(session if session is None else S_(session)):
        if (book is None or f["book"] == book) and (phase is None or f["phase"] == phase):
            out.append(f)
    return out


def fill_key(f) -> tuple:
    return (day(f["session"]), f["book"], f["step"], f["symbol"], f["side"], int(f["n"]), round(float(f["price"]), 6))


# =====================================================================================================================
# the expected ledger of a calm market, worked out independently of the bot (and of decide)
# =====================================================================================================================
def _monday(d: date) -> date:
    return d - timedelta(days=d.weekday())


def is_sale(rule, s) -> bool:
    d, nxt = S_(s).date(), S_(cal.next_session(S_(s))).date()
    return {"every": True, "week_last": _monday(nxt) != _monday(d), "single_night": nxt == d + timedelta(days=1),
            "monthly_expiry": d in {x.date() for x in cal.opex_days(f"{d:%Y-%m}-01", f"{d:%Y-%m}-28")}}[rule]


def pick_expiry(rule, s, max_days):
    d = S_(s).date()
    listed = [x.date() for x in cal.sessions(S_(s), S_(s) + pd.Timedelta(days=45))]
    after = [x for x in listed if x > d]
    if rule == "next_week_last":
        week = [x for x in after if _monday(d) + timedelta(days=7) <= x <= _monday(d) + timedelta(days=11)]
        return week[-1] if week else None
    if rule == "next_monthly":
        nxt = (d.replace(day=1) + timedelta(days=32)).replace(day=1)
        e = [x.date() for x in cal.opex_days(nxt, nxt + timedelta(days=27))][0]
        return e if e in listed else None
    e = after[0] if rule == "next_session" else after[1]
    return None if max_days is not None and (e - d).days > max_days else e


def fees_of(fills) -> float:
    """Card O01 rule 7, by hand, for a December 2026 day (no TAF): each type summed, then rounded up to the cent."""
    up = lambda x: math.ceil(round(x * 100, 9)) / 100  # noqa: E731
    n_all = sum(f[3] for f in fills)
    sec = sum(0.0000206 * f[4] * 100 * f[3] for f in fills if f[2] == "sell")
    return round(up(0.015 * n_all) + up(0.025 * n_all) + up(0.0003 * n_all) + up(sec), 2)


def simulate(market: FakeMarket, sessions, books=BOOKS) -> dict:
    """What every book and its control should hold after each session of an untroubled replay (every quote usable,
    every phase on time): fills, fees, cash, puts, marks, values, the controls, and each cycle boundary."""
    st = {b: {"cash": 100000.0, "put": None, "c_cash": 100000.0, "c_shares": 0.0} for b in books}
    out = {b: {"days": {}, "boundaries": []} for b in books}
    prev = None
    for s in sessions:
        m = at(s, "DECIDE")
        ref = market.ref[S_(s)]
        for b in books:
            p, x, fills, row = card_params(b), st[b], [], {}
            cash_open = x["cash"]
            closed_q = None
            if x["put"] and x["put"]["expiry"] == S_(s).date():
                qt = market.q(x["put"]["symbol"], m)
                fills.append(("close_out", x["put"]["symbol"], "buy", x["put"]["n"], qt["ask"]))
                x["cash"] -= qt["ask"] * 100 * x["put"]["n"]
                closed_q, x["put"] = (qt, x["put"]), None
            exited = False
            if x["put"] and (p["take_profit"] is not None or p["stop_multiple"] is not None):
                qt = market.q(x["put"]["symbol"], m)
                step = ("take_profit" if p["take_profit"] is not None and qt["ask"] <= p["take_profit"] * x["put"]["sale"]
                        else "stop" if p["stop_multiple"] is not None and qt["ask"] >= p["stop_multiple"] * x["put"]["sale"]
                        else None)
                if step:
                    fills.append((step, x["put"]["symbol"], "buy", x["put"]["n"], qt["ask"]))
                    x["cash"] -= qt["ask"] * 100 * x["put"]["n"]
                    closed_q, x["put"], exited = (qt, x["put"]), None, True
            boundary = None
            if x["put"] is None and not exited and is_sale(p["sale_sessions"], s):
                boundary = {"session": day(s), "cash": x["cash"], "closed": closed_q}
                e = pick_expiry(p["expiry"], s, p.get("max_expiry_calendar_days"))
                k = math.floor(ref * (1 - p["moneyness"]))
                n = math.floor(x["cash"] / (100 * k))
                sym = occ(e, k)
                qt = market.q(sym, m)
                fills.append(("sale", sym, "sell", n, qt["bid"]))
                x["cash"] += qt["bid"] * 100 * n
                x["put"] = {"symbol": sym, "strike": float(k), "expiry": e, "n": n, "sale": qt["bid"], "q": qt}
                boundary["sale_q"] = qt
            fee = fees_of(fills)
            x["cash"] -= fee
            # CLOSE_BOOK: the control's re-set, interest, the mark and the values
            close = market.official(s)["c"]
            r_prev = market.rate(cal.previous_session(S_(s)))          # the previous session's rate
            interest = 0.0 if prev is None else x["end_cash"] * r_prev * (S_(s) - S_(prev)).days / 360
            c_interest = 0.0 if prev is None else x["c_end_cash"] * r_prev * (S_(s) - S_(prev)).days / 360
            S = market.bar(s, m.floor("min"))
            if x["put"]:
                qt = market.q(x["put"]["symbol"], m)
                S_q = market.bar(s, qt["t"].tz_convert(NY).floor("min"))
                T = E.time_to_expiry(qt["t"], x["put"]["expiry"])
                sigma = E.implied_vol((qt["bid"] + qt["ask"]) / 2, S_q, x["put"]["strike"], T, r_prev, Q)
                target = E.put_exposure(S_q, x["put"]["strike"], T, r_prev, Q, sigma) * 100 * x["put"]["n"]
                S = S_q
            else:
                target = 0.0
            delta = target - x["c_shares"]
            x["c_cash"] -= delta * S + CONTROL_COST * abs(delta)
            x["c_shares"] = target
            x["cash"] += interest
            x["c_cash"] += c_interest
            mark = None
            if x["put"]:
                mq = market.q(x["put"]["symbol"], at(s, "CLOSE_BOOK"))
                mark = (mq["bid"] + mq["ask"]) / 2
            value = x["cash"] - (100 * x["put"]["n"] * mark if x["put"] else 0.0)
            x["end_cash"], x["c_end_cash"] = x["cash"], x["c_cash"]
            row.update(fills=fills, fees=fee, cash=x["cash"], value=value, put=x["put"]["symbol"] if x["put"] else None,
                       mark=mark, c_shares=x["c_shares"], c_cash=x["c_cash"], c_value=x["c_cash"] + x["c_shares"] * close,
                       cash_open=cash_open)
            out[b]["days"][day(s)] = row
            if boundary is not None:
                boundary["c_value"] = None           # filled in below, from the control before this session's re-set
                out[b]["boundaries"].append(boundary)
        prev = s
    # each boundary's control value: the control as it stood after the previous CLOSE_BOOK, its shares at the 15:46 bar
    for b in books:
        for bd in out[b]["boundaries"]:
            s = S_(bd["session"])
            prev_day = [d for d in out[b]["days"] if d < bd["session"]]
            if not prev_day:
                bd["c_value"] = 100000.0
            else:
                r = out[b]["days"][prev_day[-1]]
                bd["c_value"] = r["c_cash"] + r["c_shares"] * market.bar(s, at(s, "DECIDE").floor("min"))
    return out


# =====================================================================================================================
# the configuration
# =====================================================================================================================
def test_the_configuration_lists_the_books_in_order_with_the_cards_params():
    cfg = ocfg.load()
    assert str(cfg.stage).lower() == "shadow"
    assert day(cfg.first_session) == "2026-12-07"
    assert [field(b, "book") for b in cfg.books] == list(BOOKS)
    for b in cfg.books:
        name = field(b, "book")
        assert field(b, "card") == name[:3]
        assert dict(field(b, "params")) == card_params(name)
        assert bool(field(b, "kill_rules_apply")) is (name in ("O01", "O02"))
    if isinstance(cfg.cards, dict):
        t = {k: float(field(v, "checkpoint_t")) for k, v in cfg.cards.items()}
    else:
        t = {field(c, "id"): float(field(c, "checkpoint_t")) for c in cfg.cards}
    assert t == {"O01": 2.84, "O02": 3.64}


def test_a_configuration_for_any_stage_but_shadow_is_refused(tmp_path):
    # ASSUMPTION (as the stock bot's config): a stage other than shadow is a bad file. Constitution rule 1: paper only.
    real = Path(__file__).resolve().parents[1] / "config" / "optionsbot.yaml"
    doc = yaml.safe_load(real.read_text())
    doc["stage"] = "live"
    bad = tmp_path / "optionsbot.yaml"
    bad.write_text(yaml.safe_dump(doc))
    with pytest.raises(ocfg.OptionsBotConfigError):
        ocfg.load(bad)


# =====================================================================================================================
# a replayed fortnight: 7 to 18 December 2026, every phase on time, a calm market
# =====================================================================================================================
@pytest.fixture(scope="module")
def fortnight(tmp_path_factory):
    root = tmp_path_factory.mktemp("optionsbot-fortnight")
    market = FakeMarket(calm_refs())
    bot, note = new_bot(root, market)
    books = list(BOOKS) + [f"{b}.control" for b in BOOKS]
    log = {"note": note, "messages": {}, "states": {}, "books": books}
    try:
        for s in FORTNIGHT:
            run_session(bot, market, s, log=log)
        result = {"bot": bot, "market": market, "note": note, "log": log, "root": root,
                  "want": simulate(market, FORTNIGHT)}
        yield result
    finally:
        bot.close()


def test_every_phase_of_the_fortnight_is_done_and_every_session_clean(fortnight):
    bot = fortnight["bot"]
    for s in FORTNIGHT:
        assert [bot.phase_status(s, p) for p in clock.PHASES] == ["DONE"] * 4
        assert bot.session_clean(s) is True, day(s)
    assert bot.alerts() == []


def test_the_fortnights_fills_are_the_cards_fills(fortnight):
    """O02 sells every session and buys back the next day; O01 sells on Friday the 11th for the 18th and rolls on the
    18th into the put expiring Thursday the 24th (Christmas Friday is a holiday); its monthly neighbour sells on the
    18th for 15 January; O02.n4 sells Monday to Thursday only; O01.n4 takes its profit once the ask halves."""
    bot, want = fortnight["bot"], fortnight["want"]
    got = sorted(fill_key(f) for f in option_fills(bot))
    expected = sorted((d, b, step, sym, side, n, round(price, 6)) for b in BOOKS for d, row in want[b]["days"].items()
                      for step, sym, side, n, price in row["fills"])
    assert got == expected
    # spot checks of the cards' calendar, independent of the simulator
    o01 = [(day(f["session"]), f["step"], f["symbol"][3:9]) for f in option_fills(bot, book="O01")]
    assert [x for x in o01 if x[1] == "sale"] == [("2026-12-11", "sale", "261218"), ("2026-12-18", "sale", "261224")]
    assert ("2026-12-18", "close_out", "261218") in o01
    assert [f["symbol"][3:9] for f in option_fills(bot, book="O01.n3")] == ["270115"]
    assert {day(f["session"]) for f in option_fills(bot, book="O02.n4") if f["step"] == "sale"} == \
        {"2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10", "2026-12-14", "2026-12-15", "2026-12-16", "2026-12-17"}
    fri = [f for f in option_fills(bot, book="O02", session="2026-12-11") if f["step"] == "sale"]
    assert len(fri) == 1 and fri[0]["symbol"][3:9] == "261214"           # Friday's sale expires on Monday


def test_each_books_fees_add_up_to_the_days_rounded_fees(fortnight):
    bot, want = fortnight["bot"], fortnight["want"]
    for b in BOOKS:
        for d, row in want[b]["days"].items():
            got = sum(float(f["fees"] or 0.0) for f in option_fills(bot, session=d, book=b))
            assert got == pytest.approx(row["fees"], abs=1e-9), (b, d)


def test_cash_puts_marks_and_values_after_every_close(fortnight):
    """Cash: premiums at the bid, buy-backs at the ask, the day's fees once, and the T-bill rate on the previous
    session's closing cash over the calendar days between (none on the first session). Value: cash less 100 x n x the
    16:20 mid."""
    states, want = fortnight["log"]["states"], fortnight["want"]
    for b in BOOKS:
        for d, row in want[b]["days"].items():
            got = states[d][b]
            assert float(got["cash"]) == pytest.approx(row["cash"], abs=0.02), (b, d)
            assert float(got["value"]) == pytest.approx(row["value"], abs=0.02), (b, d)
            assert (got["put"]["symbol"] if got["put"] else None) == row["put"], (b, d)
            assert float(got["shares"] or 0) == 0 and not got["suspended"]


def test_interest_is_earned_from_the_second_session_on(fortnight):
    states, market = fortnight["log"]["states"], fortnight["market"]
    # O01 holds nothing from the 7th to the 10th: its cash grows only by the previous session's T-bill rate, one
    # night at a time
    days = ("2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10")
    c = [float(states[d]["O01"]["cash"]) for d in days]
    assert c[0] == pytest.approx(100000.0, abs=1e-9)
    for prev, a, b in zip(days, c, c[1:]):
        assert b == pytest.approx(a * (1 + market.rate(prev) / 360), abs=1e-6)


def test_the_controls_hold_the_puts_delta_and_trade_at_the_bar_price(fortnight):
    """SPEC section 5: shares = exp(-qT) N(-d1) x 100 x n of the open put, sigma implied from its stored quote's mid, S
    the close of the bar that contains the quote's timestamp; none without a put; half a cent a share each way; cash
    at the T-bill rate; value = cash + shares x the official close."""
    states, want = fortnight["log"]["states"], fortnight["want"]
    for b in BOOKS:
        for d, row in want[b]["days"].items():
            got = states[d][f"{b}.control"]
            assert float(got["shares"]) == pytest.approx(row["c_shares"], abs=1e-6), (b, d)
            assert float(got["cash"]) == pytest.approx(row["c_cash"], abs=0.02), (b, d)
            assert float(got["value"]) == pytest.approx(row["c_value"], abs=0.02), (b, d)
            assert got["put"] is None
    # a sold at-the-money one-week put is short about half its 100 shares
    assert 35 < float(states["2026-12-11"]["O01.control"]["shares"]) < 65
    assert float(states["2026-12-10"]["O01.control"]["shares"]) == 0.0


def test_cycles_and_leads_of_the_baselines(fortnight):
    """SPEC section 7: a cycle runs from one sale-session decision to the next; book return = cash at this boundary
    (after the close-out, before the sale) / cash at the previous one - 1; the control's from its value at the same
    moments; lead = book - control. ASSUMPTION: whether the close-out's share of the day's fees is in the boundary
    cash is open, so the returns are checked to 3e-6 (30 cents on $100,000)."""
    bot, want = fortnight["bot"], fortnight["want"]
    for b, n_cycles in (("O01", 1), ("O02", 9)):
        cyc = bot.cycles(b)
        bds = want[b]["boundaries"]
        assert len(cyc) == n_cycles == len(bds) - 1
        for c, a, z in zip(cyc, bds, bds[1:]):
            assert (day(c["start"]), day(c["end"])) == (a["session"], z["session"])
            assert float(c["book_ret"]) == pytest.approx(z["cash"] / a["cash"] - 1, abs=3e-6)
            assert float(c["control_ret"]) == pytest.approx(z["c_value"] / a["c_value"] - 1, abs=3e-6)
            assert float(c["lead"]) == pytest.approx(float(c["book_ret"]) - float(c["control_ret"]), abs=1e-12)
            # costs: half the quoted spread at the sale and at the buy-back, plus both fees, over the notional
            sq, (bq, put) = a["sale_q"], z["closed"]
            notional = put["strike"] * 100 * put["n"]
            half = ((sq["ask"] - sq["bid"]) / 2 + (bq["ask"] - bq["bid"]) / 2) * 100 * put["n"]
            assert half / notional <= float(c["cost"]) <= (half + 0.25) / notional


def test_the_inputs_are_stored_once_per_decision(fortnight):
    root = Path(fortnight["root"])
    paths = ob.BotPaths(root)
    for s in FORTNIGHT:
        f = Path(paths.inputs) / f"{day(s)}.json.gz"
        assert f.exists(), f
        json.loads(gzip.decompress(f.read_bytes()))


def test_the_decision_reads_what_the_spec_says_and_nothing_later(fortnight):
    market = fortnight["market"]
    for s in FORTNIGHT:
        close = cal.session_close(s)
        # one chain a session: strikes 0.93 to 1.01 x the reference, expiries from the session to 45 days on
        chains = [c for c in market.calls["chain"] if c[0] == s]
        assert len(chains) == 1
        _, lo, hi, e0, e1, when = chains[0]
        assert lo == pytest.approx(0.93 * market.ref[s], abs=0.011) and hi == pytest.approx(1.01 * market.ref[s], abs=0.011)
        assert (e0, e1) == (s, s + pd.Timedelta(days=45))
        assert clock.times(s)["DECIDE"] <= when <= clock.times(s)["DECIDE_LAST"]
        # the reference bars: the decision asks for nothing that ends after close - 30 min (requested with end
        # 15:29:59); reads at other phases (the control's price, say) are not the decision's
        window = (clock.times(s)["DECIDE"], clock.times(s)["DECIDE_LAST"])
        ends = [e for d, e, now in market.calls["spy_minute_bars"] if d == s and window[0] <= now <= window[1]]
        assert ends and all(e <= close - pd.Timedelta(minutes=30) for e in ends)
        assert all(e >= close - pd.Timedelta(minutes=30, seconds=1) for e in ends)
    assert set(market.calls["tbill"]) <= {S_(cal.previous_session(s)) for s in FORTNIGHT} | set(FORTNIGHT)


def test_every_fill_is_checked_against_trades_five_minutes_either_side(fortnight):
    bot, market = fortnight["bot"], fortnight["market"]
    asked = {(sym, start, end) for sym, start, end in market.calls["option_trades"]}
    for f in option_fills(bot):
        t = market.q(f["symbol"], at(f["session"], "DECIDE"))["t"]
        assert (f["symbol"], t - pd.Timedelta(minutes=5), t + pd.Timedelta(minutes=5)) in asked, fill_key(f)


def test_the_messages_of_each_phase(fortnight):
    """SPEC section 11: one message after each DECIDE (a hold day says "no change"), one after each CLOSE_BOOK, the
    weekly summary after CHECK on the week's last session, nothing at OPEN_BOOK when no shares are sold, and no alert in
    an untroubled fortnight."""
    msgs = fortnight["log"]["messages"]
    for s in FORTNIGHT:
        d = day(s)
        assert msgs[(d, "OPEN_BOOK")] == []
        assert len(msgs[(d, "DECIDE")]) == 1
        assert len(msgs[(d, "CLOSE_BOOK")]) == 1
        if d in ("2026-12-11", "2026-12-18"):
            assert len(msgs[(d, "CHECK")]) >= 1
        else:
            assert msgs[(d, "CHECK")] == []


def test_every_message_is_labelled_paper_shadow_and_unproven(fortnight):
    sent = fortnight["note"].sent
    assert sent
    for severity, title, body in sent:
        assert "Options bot [SHADOW]" in title
        assert "UNPROVEN" in title + body
        assert "PAPER" in title + body                # CARD O01 rule 12: "Every message says PAPER, SHADOW and UNPROVEN"
    decide = fortnight["log"]["messages"][("2026-12-11", "DECIDE")][0]
    assert "O01" in decide[1] + decide[2] and "O02" in decide[1] + decide[2]


# =====================================================================================================================
# a missed decision: skipped, never chased; the put expires and is assigned; the shares go at the next open
# =====================================================================================================================
def refused(bot, market, s, phase, now):
    """ASSUMPTION: a refusal may raise or return a dict (a phase already SKIPPED may even answer "already done"); what
    counts is that the phase is not run: it does not become DONE and books nothing."""
    before, status = len(bot.fills()), bot.phase_status(S_(s), phase)
    try:
        res = run(bot, market, s, phase, now)
    except Exception:  # noqa: BLE001
        res = None
    assert bot.phase_status(S_(s), phase) == status != "DONE"
    assert len(bot.fills()) == before
    if isinstance(res, dict) and status is None:
        assert res.get("status") != "DONE"


def test_a_missed_decision_is_skipped_never_chased_and_the_expiring_puts_are_assigned(tmp_path):
    market = FakeMarket(calm_refs())
    market.official_override[S_("2026-12-11")] = {"o": 700.10, "c": 700.00}      # far below every O02 strike
    market.official_override[S_("2026-12-14")] = {"o": 703.00, "c": 731.00}
    bot, note = new_bot(tmp_path, market)
    try:
        for s in FORTNIGHT[:4]:
            run_session(bot, market, s)
        before = {b: copy.deepcopy(bot.book_state(b)) for b in BOOKS}
        thu = {b: before[b]["put"] for b in BOOKS}
        run(bot, market, "2026-12-11", "OPEN_BOOK")
        refused(bot, market, "2026-12-11", "DECIDE", ny("2026-12-11 15:44"))        # not yet
        # the Mac sleeps through the window; it wakes at 15:56
        run_due(bot, market, ny("2026-12-11 15:56"))
        assert bot.phase_status(S_("2026-12-11"), "DECIDE") == "SKIPPED"
        refused(bot, market, "2026-12-11", "DECIDE", ny("2026-12-11 15:57"))        # never made late
        run_due(bot, market, ny("2026-12-11 16:21"))
        run_due(bot, market, ny("2026-12-11 16:51"))
        assert bot.phase_status(S_("2026-12-11"), "CLOSE_BOOK") == "DONE"
        assert bot.phase_status(S_("2026-12-11"), "CHECK") == "DONE"
        assert option_fills(bot, session="2026-12-11") == []
        assert bot.session_clean(S_("2026-12-11")) is False
        assert any(day(a["session"]) == "2026-12-11" for a in bot.alerts())
        # every put expiring on the 11th was still open: each is assigned at its strike (the close is 700.00)
        assigned = {f["book"]: f for f in bot.fills(S_("2026-12-11")) if f["step"] == "assigned"}
        for b in BOOKS:
            p = thu[b]
            if p and day(p["expiry"]) == "2026-12-11":
                assert assigned[b]["symbol"] == p["symbol"]
                assert float(assigned[b]["price"]) == pytest.approx(float(p["strike"]), abs=1e-9)
                st = bot.book_state(b)
                assert st["put"] is None and float(st["shares"]) == pytest.approx(100 * p["n"])
                interest = float(before[b]["cash"]) * market.rate("2026-12-10") * 1 / 360
                assert float(st["cash"]) == pytest.approx(float(before[b]["cash"]) - 100 * p["n"] * float(p["strike"])
                                                          + interest, abs=0.02)
                assert float(st["value"]) == pytest.approx(float(st["cash"]) + 100 * p["n"] * 700.00, abs=0.02)
        assert set(assigned) >= {"O02", "O02.n1", "O02.n2", "O02.n3", "O02.n4"}
        # Monday: the shares go at the official open, less 1.5 bp; then O02 sells as usual and O01 does not
        # (its missed Friday sale is never made later)
        cash_fri = {b: float(bot.book_state(b)["cash"]) for b in assigned}
        run(bot, market, "2026-12-14", "OPEN_BOOK")
        sold = {f["book"] for f in bot.fills(S_("2026-12-14")) if f["step"] == "shares_sold"}
        assert sold == set(assigned)
        for b in assigned:
            st = bot.book_state(b)
            assert float(st["shares"]) == 0
            assert float(st["cash"]) == pytest.approx(cash_fri[b] + 100 * thu[b]["n"] * 703.00 * (1 - 1.5e-4), abs=0.02)
        run(bot, market, "2026-12-14", "DECIDE")
        steps = {(f["book"], f["step"]) for f in option_fills(bot, session="2026-12-14")}
        assert ("O02", "sale") in steps and not any(b.startswith("O01") for b, _ in steps)
        run_due(bot, market, ny("2026-12-14 16:51"))
        assert option_fills(bot, session="2026-12-11") == []                         # still never chased
    finally:
        bot.close()


def test_the_plan_skips_old_decisions_first_then_todays_then_bookkeeping(tmp_path):
    market = FakeMarket(calm_refs())
    bot, _ = new_bot(tmp_path, market)
    try:
        run_session(bot, market, "2026-12-07")
        market.now = ny("2026-12-09 15:47")
        plan = [(day(s), p, a) for s, p, a in bot.plan(ny("2026-12-09 15:47"))]
        assert plan[:2] == [("2026-12-08", "DECIDE", "skip"), ("2026-12-09", "DECIDE", "run")]
        rest = plan[2:]
        assert all(p in ("OPEN_BOOK", "CLOSE_BOOK", "CHECK") and a == "run" for _, p, a in rest)
        assert [d for d, _, _ in rest] == sorted(d for d, _, _ in rest)
        assert ("2026-12-08", "DECIDE", "run") not in plan
        # nothing before the first session (2026-12-07) is ever due
        assert all(d >= "2026-12-07" for d, _, _ in plan)
    finally:
        bot.close()


def test_run_phase_refuses_outside_its_window(tmp_path):
    market = FakeMarket(calm_refs())
    bot, _ = new_bot(tmp_path, market)
    try:
        refused(bot, market, "2026-12-07", "OPEN_BOOK", ny("2026-12-07 09:40"))
        run(bot, market, "2026-12-07", "OPEN_BOOK")
        refused(bot, market, "2026-12-07", "DECIDE", ny("2026-12-07 15:40"))
        refused(bot, market, "2026-12-07", "DECIDE", ny("2026-12-07 15:56"))
        refused(bot, market, "2026-12-07", "DECIDE", ny("2026-12-08 15:50"))
        refused(bot, market, "2026-12-07", "CLOSE_BOOK", ny("2026-12-07 16:10"))
    finally:
        bot.close()


# =====================================================================================================================
# catch-up after a long sleep
# =====================================================================================================================
def test_a_long_sleep_is_caught_up_with_carried_marks_and_one_summary(tmp_path):
    market = FakeMarket(calm_refs())
    bot, note = new_bot(tmp_path, market)
    try:
        for s in FORTNIGHT[:5]:                                       # the 7th to Friday the 11th, on time
            run_session(bot, market, s)
        o01 = copy.deepcopy(bot.book_state("O01"))
        assert o01["put"] and day(o01["put"]["expiry"]) == "2026-12-18"
        mark_fri = (float(o01["cash"]) - float(o01["value"])) / (100 * o01["put"]["n"])
        ctl_fri = float(bot.book_state("O01.control")["shares"])
        o02_put = bot.book_state("O02")["put"]
        assert day(o02_put["expiry"]) == "2026-12-14"
        sent = len(note.sent)
        # the lid closes on Friday evening and opens on Wednesday the 16th at 10:00
        run_due(bot, market, ny("2026-12-16 10:00"))
        for d in ("2026-12-14", "2026-12-15"):
            assert bot.phase_status(S_(d), "DECIDE") == "SKIPPED"
            for p in ("OPEN_BOOK", "CLOSE_BOOK", "CHECK"):
                assert bot.phase_status(S_(d), p) == "DONE", (d, p)
            assert option_fills(bot, session=d) == []
            assert bot.session_clean(S_(d)) is False
        assert bot.phase_status(S_("2026-12-16"), "OPEN_BOOK") == "DONE"
        assert bot.phase_status(S_("2026-12-16"), "DECIDE") is None
        # O02's put expired on Monday (the close was above its strike): removed at no cost
        exp = [f for f in bot.fills(S_("2026-12-14")) if f["book"] == "O02" and f["step"] == "expired"]
        assert len(exp) == 1 and exp[0]["symbol"] == o02_put["symbol"] and float(exp[0]["price"]) == 0.0
        assert bot.book_state("O02")["put"] is None
        # O01 still holds its put; a catch-up never uses a quote stamped after close + 20 min, so the mark is carried
        st = bot.book_state("O01")
        assert st["put"]["symbol"] == o01["put"]["symbol"]
        assert float(st["value"]) == pytest.approx(float(st["cash"]) - 100 * o01["put"]["n"] * mark_fri, abs=0.02)
        # a skipped decision leaves the control as it was
        assert float(bot.book_state("O01.control")["shares"]) == pytest.approx(ctl_fri, abs=1e-9)
        # the caught-up sessions' messages go out as one summary (nothing else is due at 10:00 on the 16th)
        assert len(note.sent) - sent == 1
        assert "Options bot [SHADOW]" in note.sent[-1][1]
    finally:
        bot.close()


# =====================================================================================================================
# idempotency
# =====================================================================================================================
def _snapshot(bot, root, sessions):
    books = list(BOOKS) + [f"{b}.control" for b in BOOKS]
    files = sorted(Path(ob.BotPaths(root).inputs).glob("*.json.gz"))
    return {"fills": sorted(fill_key(f) + (round(float(f["fees"] or 0), 6), f["phase"]) for f in bot.fills()),
            "states": {b: json.dumps(bot.book_state(b), sort_keys=True, default=str) for b in books},
            "status": [(day(s), p, bot.phase_status(s, p)) for s in sessions for p in clock.PHASES],
            "clean": [bot.session_clean(s) for s in sessions],
            "alerts": sorted(json.dumps(a, sort_keys=True, default=str) for a in bot.alerts()),
            "cycles": json.dumps([bot.cycles(b) for b in BOOKS], sort_keys=True, default=str),
            "inputs": {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}


def test_running_each_phase_twice_changes_nothing_and_sends_nothing_twice(tmp_path):
    market = FakeMarket(calm_refs())
    bot, note = new_bot(tmp_path, market)
    try:
        days = FORTNIGHT[:2]
        for s in days:
            run_session(bot, market, s)
        first, sent = _snapshot(bot, tmp_path, days), list(note.sent)
        for s in days:
            for phase in clock.PHASES:
                run(bot, market, s, phase)
        for now in ("2026-12-08 16:55", "2026-12-08 21:00", "2026-12-09 09:40"):
            run_due(bot, market, ny(now))
        assert _snapshot(bot, tmp_path, days) == first
        assert note.sent == sent
    finally:
        bot.close()


# =====================================================================================================================
# the nightly self-check
# =====================================================================================================================
def _decide_monday(tmp_path):
    market = FakeMarket(calm_refs())
    bot, note = new_bot(tmp_path, market)
    run_session(bot, market, "2026-12-07", phases=("OPEN_BOOK", "DECIDE", "CLOSE_BOOK"))
    return bot, market, note


def test_a_matching_replay_passes(tmp_path):
    bot, market, _ = _decide_monday(tmp_path)
    try:
        run(bot, market, "2026-12-07", "CHECK")
        assert bot.alerts() == [] and bot.session_clean(S_("2026-12-07")) is True
    finally:
        bot.close()


def _bumped(d):
    import dataclasses
    actions = [dict(a) for a in d.actions]
    if actions:
        actions[0]["price"] = float(actions[0]["price"]) + 0.01
    changes = {"actions": actions, "cash_after": float(d.cash_after) + 1.0}
    if dataclasses.is_dataclass(d):
        return dataclasses.replace(d, **changes)
    if hasattr(d, "_replace"):
        return d._replace(**changes)
    d2 = copy.copy(d)
    for k, v in changes.items():
        setattr(d2, k, v)
    return d2


def test_the_self_check_catches_a_replay_that_differs(tmp_path, monkeypatch):
    bot, market, _ = _decide_monday(tmp_path)
    try:
        booked = sorted(fill_key(f) for f in bot.fills())
        original = E.decide

        def planted(spec, state, inputs):
            return _bumped(original(spec, state, inputs))
        for name, mod in list(sys.modules.items()):                 # wherever decide was imported from
            if name.startswith("qlab.optionsbot") and mod is not None:
                for attr, value in list(vars(mod).items()):
                    if value is original:
                        monkeypatch.setattr(mod, attr, planted)
        run(bot, market, "2026-12-07", "CHECK")
        assert bot.session_clean(S_("2026-12-07")) is False
        assert any(day(a["session"]) == "2026-12-07" for a in bot.alerts())
        assert sorted(fill_key(f) for f in bot.fills()) == booked      # the check never changes the book
    finally:
        bot.close()


def test_the_self_check_catches_a_changed_inputs_file(tmp_path):
    bot, market, _ = _decide_monday(tmp_path)
    try:
        f = Path(ob.BotPaths(tmp_path).inputs) / "2026-12-07.json.gz"
        assert f.exists()
        doc = json.loads(gzip.decompress(f.read_bytes()))

        def bump(x):                                                 # raise the first bid found by a cent
            if isinstance(x, dict):
                for k in list(x):
                    if k == "bp" and isinstance(x[k], (int, float)):
                        x[k] = round(x[k] + 0.01, 2)
                        return True
                    if bump(x[k]):
                        return True
            if isinstance(x, list):
                return any(bump(v) for v in x)
            return False
        if not bump(doc):
            doc = {"tampered": True, "doc": doc}
        f.write_bytes(gzip.compress(json.dumps(doc).encode()))
        run(bot, market, "2026-12-07", "CHECK")
        assert bot.session_clean(S_("2026-12-07")) is False
        assert any(day(a["session"]) == "2026-12-07" for a in bot.alerts())
    finally:
        bot.close()


# =====================================================================================================================
# the reference price and look-ahead
# =====================================================================================================================
def _monday_fills(tmp_path, market):
    """Monday the 7th, every phase on time: the decision's fills, the alerts, and whether the session was clean."""
    bot, note = new_bot(tmp_path, market)
    try:
        run_session(bot, market, "2026-12-07")
        return sorted(fill_key(f) for f in option_fills(bot)), bot.alerts(), bot.session_clean(S_("2026-12-07"))
    finally:
        bot.close()


def test_bars_after_15_30_never_change_a_decision(tmp_path):
    refs = calm_refs()
    a = FakeMarket(refs)
    b = FakeMarket(refs)
    b.late_shift = 9.37                                    # every bar from 15:30 on is far off
    fa, _, _ = _monday_fills(tmp_path / "a", a)
    fb, _, _ = _monday_fills(tmp_path / "b", b)
    assert fa and fa == fb


def test_a_missing_reference_bar_falls_back_to_the_latest_bar_ending_after_15_20(tmp_path):
    refs = calm_refs()
    refs[S_("2026-12-07")] = 728.01                        # the 15:29 bar closes at 728.01, the 15:27 bar at 727.99
    m = FakeMarket(refs)
    m.missing_bars |= {("2026-12-07", "15:28"), ("2026-12-07", "15:29")}
    fills, _, _ = _monday_fills(tmp_path / "fallback", m)
    o02 = [f for f in fills if f[1] == "O02" and f[2] == "sale"]
    assert len(o02) == 1 and o02[0][3] == occ("2026-12-08", 727)
    m = FakeMarket(refs)
    m.missing_bars |= {("2026-12-07", f"15:{k:02d}") for k in range(20, 30)}      # the 15:19 bar ends AT 15:20
    fills, alerts, clean = _monday_fills(tmp_path / "none", m)
    assert fills == [] and clean is False
    assert any(day(x["session"]) == "2026-12-07" for x in alerts)


def test_the_chain_is_tried_three_times_in_all(tmp_path):
    m = FakeMarket(calm_refs())
    m.chain_raises = 2
    fills, _, clean = _monday_fills(tmp_path / "twice", m)
    assert len(m.calls["chain"]) == 3 and any(f[1] == "O02" and f[2] == "sale" for f in fills)
    m = FakeMarket(calm_refs())
    m.chain_raises = 3
    fills, alerts, clean = _monday_fills(tmp_path / "thrice", m)
    assert len(m.calls["chain"]) == 3
    assert fills == [] and clean is False
    assert any(day(x["session"]) == "2026-12-07" for x in alerts)


# =====================================================================================================================
# a crash: the open put is read by symbol, kill rule A flags once
# =====================================================================================================================
def test_a_crash_buys_back_by_symbol_and_a_kill_rule_is_sent_once(tmp_path):
    refs = calm_refs()
    crash = {s: round(v * 0.85, 2) for s, v in refs.items() if s >= S_("2026-12-08")}
    refs.update(crash)
    market = FakeMarket(refs)
    bot, note = new_bot(tmp_path, market)
    try:
        run_session(bot, market, "2026-12-07")
        put = bot.book_state("O02")["put"]
        run_session(bot, market, "2026-12-08")
        # the put sold at about 728 is far outside Tuesday's band (0.93 to 1.01 x about 619): read by its symbol
        asked = [syms for syms, now in market.calls["snapshots"] if S_(now) == S_("2026-12-08")]
        assert any(put["symbol"] in syms for syms in asked)
        close_out = [f for f in option_fills(bot, session="2026-12-08", book="O02") if f["step"] == "close_out"]
        assert len(close_out) == 1 and close_out[0]["symbol"] == put["symbol"]
        assert float(close_out[0]["price"]) == pytest.approx(market.q(put["symbol"], at("2026-12-08", "DECIDE"))["ask"])
        # the fall from the peak passes 9% (about 11% here): an alert on the 8th, never sent again while it lasts
        crash_alerts = [a for a in bot.alerts() if day(a["session"]) == "2026-12-08"]
        assert crash_alerts
        assert any(str(a["severity"]).upper() in ("WARNING", "ERROR", "CRITICAL") for a in crash_alerts)
        for s in ("2026-12-09", "2026-12-10", "2026-12-11"):
            run_session(bot, market, s)
        causes = {a["cause"] for a in crash_alerts}
        later = [a for a in bot.alerts() if day(a["session"]) > "2026-12-08"]
        assert not [a for a in later if a["cause"] in causes]
        assert not bot.book_state("O02")["suspended"]          # 27% was not reached
        for severity, title, body in note.sent:
            assert "Options bot [SHADOW]" in title and "UNPROVEN" in title + body and "PAPER" in title + body
    finally:
        bot.close()
