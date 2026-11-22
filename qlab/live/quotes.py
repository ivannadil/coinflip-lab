"""Latest prices for decisions made near the close, and today's official open.

The only live provider for now is Yahoo through yfinance: unofficial, unsupported,
and possibly delayed. That is acceptable for bots that trade in the opening and
closing auctions (their fills are booked later at the official prints), and it is
the reason every quote carries a timestamp: a quote older than the configured limit
is treated as missing, and a bot with a missing quote sends nothing.

`ReplayQuotes` answers the same questions from the local cache for a past session,
so a whole day can be re-run with no network.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Protocol

import pandas as pd

from .. import cal
from ..data import store

NY = "America/New_York"


class QuoteError(RuntimeError):
    pass


@dataclass
class Quote:
    symbol: str
    price: float
    ts: pd.Timestamp        # when the price was observed (tz-aware)
    source: str

    def age_seconds(self, now: pd.Timestamp) -> float:
        return float((pd.Timestamp(now).tz_convert("UTC") - self.ts.tz_convert("UTC")).total_seconds())


class QuoteProvider(Protocol):
    name: str

    def latest(self, symbols: list[str], now: pd.Timestamp) -> dict[str, Quote]: ...

    def session_open(self, symbols: list[str], session: pd.Timestamp) -> dict[str, float]: ...

    def dividends(self, symbols: list[str], session: pd.Timestamp) -> dict[str, float]: ...

    def aux_latest(self, name: str, session: pd.Timestamp, now: pd.Timestamp) -> float | None: ...


def is_fresh(q: Quote | None, now: pd.Timestamp, max_age_seconds: float) -> bool:
    if q is None or not math.isfinite(q.price) or q.price <= 0:
        return False
    age = q.age_seconds(now)
    return -120.0 <= age <= max_age_seconds      # a quote from the future is as suspect as an old one


def stale_symbols(quotes: dict[str, Quote], symbols: list[str], now: pd.Timestamp, max_age_seconds: float) -> list[str]:
    return [s for s in symbols if not is_fresh(quotes.get(s), now, max_age_seconds)]


class YahooQuotes:
    """Unofficial and possibly delayed. Good enough to decide an auction order;
    never used as a fill price."""
    name = "yahoo (unofficial, may be delayed)"

    def latest(self, symbols: list[str], now: pd.Timestamp) -> dict[str, Quote]:
        import yfinance as yf

        out: dict[str, Quote] = {}
        for sym in symbols:
            try:
                df = yf.download(sym, period="1d", interval="1m", auto_adjust=False, progress=False, threads=False)
            except Exception:  # noqa: BLE001 - a failed quote is a missing quote
                continue
            if df is None or df.empty:
                continue
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            close = df["Close"].dropna()
            if close.empty:
                continue
            ts = pd.Timestamp(close.index[-1])
            ts = ts.tz_localize(NY) if ts.tzinfo is None else ts
            out[sym] = Quote(sym, float(close.iloc[-1]), ts + pd.Timedelta(minutes=1), self.name)
        return out

    def __init__(self):
        self._rows: dict = {}

    def _daily_row(self, sym: str, session: pd.Timestamp):
        import yfinance as yf

        key = (sym, pd.Timestamp(session).normalize())
        if key in self._rows:
            return self._rows[key]
        try:
            df = yf.download(sym, period="5d", interval="1d", auto_adjust=False, actions=True, progress=False,
                             threads=False)
        except Exception:  # noqa: BLE001
            return None
        if df is None or df.empty:
            return None
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df.index = pd.DatetimeIndex(df.index).tz_localize(None).normalize()
        day = pd.Timestamp(session).normalize()
        if day not in df.index:
            return None
        self._rows[key] = df.loc[day]      # only a row that exists is remembered
        return self._rows[key]

    def session_open(self, symbols: list[str], session: pd.Timestamp) -> dict[str, float]:
        out: dict[str, float] = {}
        for sym in symbols:
            row = self._daily_row(sym, session)
            if row is not None and math.isfinite(float(row["Open"])) and float(row["Open"]) > 0:
                out[sym] = float(row["Open"])
        return out

    def dividends(self, symbols: list[str], session: pd.Timestamp) -> dict[str, float]:
        out: dict[str, float] = {}
        for sym in symbols:
            row = self._daily_row(sym, session)
            if row is not None and "Dividends" in row.index and math.isfinite(float(row["Dividends"])):
                out[sym] = float(row["Dividends"])
        return out

    def aux_latest(self, name: str, session: pd.Timestamp, now: pd.Timestamp) -> float | None:
        if name != "VIX":
            return None
        q = self.latest(["^VIX"], now).get("^VIX")
        return q.price if q else None


class ReplayQuotes:
    """Answers from the local cache for one past session: the official close stands
    in for the near-close quote (so the proxy error is zero by construction)."""
    name = "replay (cached official prices)"

    def __init__(self, session: pd.Timestamp, quote_lag_minutes: float = 1.0):
        self.session = pd.Timestamp(session).normalize()
        self.lag = quote_lag_minutes

    def _row(self, sym: str):
        df = store.load(sym)
        return df.loc[self.session] if self.session in df.index else None

    def latest(self, symbols: list[str], now: pd.Timestamp) -> dict[str, Quote]:
        out: dict[str, Quote] = {}
        ts = pd.Timestamp(now) - pd.Timedelta(minutes=self.lag)
        for sym in symbols:
            row = self._row(sym)
            if row is not None and math.isfinite(float(row["close"])):
                out[sym] = Quote(sym, float(row["close"]), ts, self.name)
        return out

    def session_open(self, symbols: list[str], session: pd.Timestamp) -> dict[str, float]:
        out: dict[str, float] = {}
        for sym in symbols:
            row = self._row(sym)
            if row is not None and math.isfinite(float(row["open"])):
                out[sym] = float(row["open"])
        return out

    def dividends(self, symbols: list[str], session: pd.Timestamp) -> dict[str, float]:
        out: dict[str, float] = {}
        for sym in symbols:
            row = self._row(sym)
            if row is not None and "dividend" in row.index and math.isfinite(float(row["dividend"])):
                out[sym] = float(row["dividend"])
        return out

    def aux_latest(self, name: str, session: pd.Timestamp, now: pd.Timestamp) -> float | None:
        if name != "VIX":
            return None
        try:
            vix = store.load("VIX")["close"]
        except Exception:  # noqa: BLE001
            return None
        return float(vix.loc[self.session]) if self.session in vix.index else None


def session_times(session: pd.Timestamp) -> tuple[pd.Timestamp, pd.Timestamp]:
    """(open, close) in New York time from the exchange calendar (early closes included)."""
    return cal.session_open(session), cal.session_close(session)
