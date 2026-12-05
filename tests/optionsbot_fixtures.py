"""Shared fakes for the options bot's tests (tests/test_optionsbot_*.py). No network anywhere: a fake market answers
the provider's methods, a fake notifier records the messages, and every bot lives in a tmp folder.

The fake market's prices are made up to test the software. They are not market evidence.
"""
from __future__ import annotations

import math
from pathlib import Path

import pandas as pd
import pytest

from qlab import cal
from qlab.optionsbot import bot as ob
from qlab.optionsbot import clock, engine
from qlab.optionsbot.config import load
from qlab.optionsbot.feed import FeedError

NY = "America/New_York"
ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "optionsbot.yaml"


def ny(text: str) -> pd.Timestamp:
    return pd.Timestamp(text, tz=NY)


class FakeNotifier:
    def __init__(self):
        self.sent = []

    def send(self, severity, title, body="", fields=None):
        self.sent.append((severity, title, body))
        return {"delivered": False}


class FakeMarket:
    """A made-up SPY and its puts. `price(session)` is SPY's price at the decision (and the bar ending at close - 30);
    puts are listed for every session from the asked day to 45 days on, at every dollar of strike, priced by
    Black-Scholes at `vol` and quoted two cents either side; quotes are stamped `quote_lag` before `now`."""

    def __init__(self, prices: dict | None = None, base: float = 700.0, vol: float = 0.30, rate: float = 0.04,
                 dividends: dict | None = None):
        self.prices = {pd.Timestamp(k): float(v) for k, v in (prices or {}).items()}
        self.base = base
        self.vol = vol
        self.rate = rate
        self.dividends = {pd.Timestamp(k): float(v) for k, v in (dividends or {}).items()}   # the daily file (record)
        self.guess = None                # Alpaca's corporate actions when they differ from the file: {day: amount}
        self.file_last = None            # the last session the daily file reaches (None: every session)
        self.now = None                  # the harness sets it before each phase
        self.quote_lag = pd.Timedelta(minutes=2)
        self.calls = []
        self.fail = set()                # method names that raise FeedError
        self.fail_times = {}             # method name -> how many calls fail before one succeeds
        self.spread = 0.02
        self.overrides = {}              # symbol -> quote dict to return instead of the model's (bid, ask, sizes, t)
        self.hide = set()                # symbols the chain does not return
        self.no_bars_after = None        # a time after which no minute bar exists (missing reference bar tests)
        self.bars_missing = False
        self.official_missing = set()
        self.extra_symbols = {}          # raw snapshots added to every chain answer (adjusted roots, calls)
        self.trades = {}                 # symbol -> list of trade prices for the fill check; default: the mid

    # ------------------------------------------------------------------ the model
    def price(self, session) -> float:
        s = pd.Timestamp(session).normalize()
        if s in self.prices:
            return self.prices[s]
        i = len(cal.sessions("2026-12-01", s))
        return round(self.base + 1.5 * math.sin(i / 2.0) + 0.37 * i, 2)

    def _maybe_fail(self, name):
        self.calls.append(name)
        if name in self.fail:
            raise FeedError(f"{name}: made-up failure")
        if self.fail_times.get(name, 0) > 0:
            self.fail_times[name] -= 1
            raise FeedError(f"{name}: made-up failure")

    def _session_of(self, ts) -> pd.Timestamp:
        return pd.Timestamp(engine.as_utc(ts).tz_convert(NY).date())

    def spot_at(self, ts) -> float:
        s = self._session_of(ts)
        return self.price(s)

    def quote(self, symbol: str, at=None) -> dict:
        if symbol in self.overrides:
            return dict(self.overrides[symbol])
        o = engine.parse_occ(symbol)
        now = engine.as_utc(at if at is not None else self.now)
        S = self.spot_at(now)
        close = cal.session_close(pd.Timestamp(engine.expiry_session(o.expiry)))
        T = max((close - now).total_seconds() / 86400 / 365, 1e-6)
        p = engine.bs_put(S, o.strike, T, self.rate, 0.01, self.vol)
        bid, ask = round(max(p - self.spread, 0.0), 2), round(p + self.spread, 2)
        return {"bp": bid, "ap": ask, "bs": 10, "as": 10, "t": (now - self.quote_lag).isoformat()}

    def snapshot(self, symbol: str) -> dict:
        q = self.quote(symbol)
        return {"latestQuote": q, "latestTrade": {"p": round((q["bp"] + q["ap"]) / 2, 2)}, "greeks": {"delta": -0.5}}

    # ------------------------------------------------------------------ the provider's methods
    def spy_minute_bars(self, session, end):
        self._maybe_fail("spy_minute_bars")
        if self.bars_missing:
            return []
        s = pd.Timestamp(session).normalize()
        o, ref = cal.session_open(s), self.price(s)
        end = pd.Timestamp(end)
        out = []
        n = int((end - o).total_seconds() // 60)
        for i in range(n):
            start = o + pd.Timedelta(minutes=i)
            if self.no_bars_after is not None and start + pd.Timedelta(minutes=1) > self.no_bars_after:
                break
            c = round(ref - 0.01 * (n - 1 - i), 2)
            out.append({"t": start.tz_convert("UTC").isoformat().replace("+00:00", "Z"), "o": c, "h": c, "l": c,
                        "c": c, "v": 1000})
        return out

    def spy_bar_close_at(self, ts):
        self._maybe_fail("spy_bar_close_at")
        return self.spot_at(ts)

    def spy_official(self, session):
        self._maybe_fail("spy_official")
        s = pd.Timestamp(session).normalize()
        if s in self.official_missing:
            return None
        p = self.price(s)
        return {"o": round(p - 0.5, 2), "c": round(p + 0.25, 2)}

    def chain(self, session, strike_gte, strike_lte, exp_gte, exp_lte):
        self._maybe_fail("chain")
        self.calls.append(("chain", float(strike_gte), float(strike_lte), str(exp_gte)[:10], str(exp_lte)[:10]))
        out = {}
        for d in cal.sessions(pd.Timestamp(exp_gte), pd.Timestamp(exp_lte)):
            for k in range(int(math.ceil(strike_gte)), int(math.floor(strike_lte)) + 1):
                sym = engine.occ_symbol("SPY", d.date(), "P", float(k))
                if sym not in self.hide:
                    out[sym] = self.snapshot(sym)
        out.update({k: dict(v) for k, v in self.extra_symbols.items()})
        return out

    def snapshots(self, symbols):
        self._maybe_fail("snapshots")
        self.calls.append(("snapshots", tuple(sorted(symbols))))
        return {s: self.snapshot(s) for s in symbols if s not in self.hide}

    def option_trades(self, symbol, start, end):
        self._maybe_fail("option_trades")
        if symbol in self.trades:
            return [{"t": engine.as_utc(start).isoformat(), "p": p, "s": 1} for p in self.trades[symbol]]
        q = self.quote(symbol, at=engine.as_utc(start) + pd.Timedelta(minutes=5) + self.quote_lag)
        return [{"t": engine.as_utc(start).isoformat(), "p": round((q["bp"] + q["ap"]) / 2, 2), "s": 1}]

    def tbill(self, session):
        self._maybe_fail("tbill")
        return self.rate

    def spy_dividend(self, session):
        """Alpaca's corporate actions: the bot's first guess only."""
        self._maybe_fail("spy_dividend")
        day = pd.Timestamp(session).normalize()
        if self.guess is not None:
            return {pd.Timestamp(k): float(v) for k, v in self.guess.items()}.get(day, 0.0)
        return self.dividends.get(day, 0.0)

    def spy_dividend_file(self, session):
        """The lab's daily SPY file, the record; None while it does not reach the session."""
        self._maybe_fail("spy_dividend_file")
        day = pd.Timestamp(session).normalize()
        if self.file_last is not None and day > pd.Timestamp(self.file_last):
            return None
        return self.dividends.get(day, 0.0)


def real_config(first_session: str | None = None):
    """config/optionsbot.yaml, optionally with another first session."""
    cfg = load(CONFIG)
    if first_session is None:
        return cfg
    from dataclasses import replace
    return replace(cfg, first_session=pd.Timestamp(first_session).date())


def make_bot(tmp_path, market=None, first_session="2026-12-07", notifier=None, cfg=None):
    market = market or FakeMarket()
    note = notifier or FakeNotifier()
    bot = ob.OptionsBot(cfg or real_config(first_session), ob.BotPaths(Path(tmp_path)), note, market)
    return bot, market, note


def run_phase(bot, market, session, phase, minutes: int = 1):
    """One phase at its own time plus `minutes`, with the market's clock set to that moment."""
    t = clock.times(session)[phase] + pd.Timedelta(minutes=minutes)
    market.now = t
    return bot.run_phase(session, phase, t)


def run_session(bot, market, session, phases=clock.PHASES, minutes: int = 1) -> dict:
    out = {}
    for phase in phases:
        out[phase] = run_phase(bot, market, session, phase, minutes)
    return out


def run_days(bot, market, days) -> dict:
    out = {}
    for d in days:
        out[str(pd.Timestamp(d).date())] = run_session(bot, market, d)
    return out


@pytest.fixture
def market():
    return FakeMarket()
