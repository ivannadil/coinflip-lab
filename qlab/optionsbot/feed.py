"""The options bot's data (research/drafts/options-1/SPEC.md sections 3 and 12a). Data only: every request goes through
qlab.data.minute._get, which sends the paper keys to Alpaca's market-data host and nowhere else, follows no redirect,
and refuses every path but the stock and options market-data paths it lists (the trading host, orders, positions,
exercise, the account and the contract list are all refused there). The lab's daily files (data/cache/daily) are read,
never written.

A provider is any object with these methods (each raises FeedError when the read fails); tests pass fakes:
    spy_minute_bars(session, end) -> [{"t", "o", "h", "l", "c", "v"}]   SPY's one-minute bars (SIP, raw) ending by `end`
    spy_bar_close_at(ts) -> float | None                                  the close of the bar whose minute holds `ts`
    spy_official(session) -> {"o", "c"} | None                            the session's official open and close
    chain(session, strike_gte, strike_lte, exp_gte, exp_lte) -> {OCC symbol: raw snapshot}   all pages merged
    snapshots(symbols) -> {OCC symbol: raw snapshot}
    option_trades(symbol, start, end) -> [{"t", "p", "s"}]
    tbill(session) -> float | None                                        the annual rate (decimal), last on or before
    spy_dividend(session) -> float                                        SPY's cash dividend with ex-date `session`
and, optionally (a provider without it gives spy_dividend as the record):
    spy_dividend_file(session) -> float | None                            the same from the lab's daily SPY file, the
                                                                          record; None while the file does not reach it
"""
from __future__ import annotations

import math

import pandas as pd

from .. import cal
from ..data import minute

NY = "America/New_York"
FEED_DELAY = pd.Timedelta(minutes=16)      # the free plan serves SIP data once it is 15 minutes old
PAGE_LIMIT = 1000
DIVIDEND_WINDOW = pd.Timedelta(days=92)    # the corporate-actions interval reaches the payable (process) date
SYMBOLS_PER_REQUEST = 100                  # Alpaca's limit for the options paths that take `symbols`
MAX_PAGES = 50                             # a chain is one or two pages; this only stops a runaway loop


class FeedError(RuntimeError):
    """Market data could not be read (after the retries qlab.data.minute._get makes)."""


def _utc(ts) -> str:
    t = pd.Timestamp(ts)
    t = t.tz_localize(NY) if t.tzinfo is None else t
    return t.tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")


def _day(x) -> str:
    return f"{pd.Timestamp(x):%Y-%m-%d}"


class AlpacaProvider:
    """Live data from Alpaca's market-data API (data only). `get` is qlab.data.minute._get unless a test passes a
    fake. Every raw response is kept in `responses` (path, params, body; never a key) so the decision can store
    them."""
    replay = False

    def __init__(self, get=None, feed: str = "indicative"):
        self.get = get
        self.feed = feed
        self.responses: list[dict] = []

    # ---------------------------------------------------------------- one request
    def _request(self, path: str, params: dict) -> dict:
        get = self.get or minute._get
        try:
            body = get(path, dict(params))
        except minute.MinuteDataError as exc:
            raise FeedError(f"{path}: {exc}") from None
        if not isinstance(body, dict):
            raise FeedError(f"{path}: an answer that is not a JSON object")
        self.responses.append({"path": path, "params": dict(params), "body": body})
        return body

    def _pages(self, path: str, params: dict, key: str) -> list:
        params, out = dict(params), []
        for _ in range(MAX_PAGES):
            body = self._request(path, params)
            out.append(body.get(key) or {})
            token = body.get("next_page_token")
            if not token:
                return out
            params["page_token"] = token
        raise FeedError(f"{path}: more than {MAX_PAGES} pages")

    # ---------------------------------------------------------------- SPY
    def _spy_bars(self, timeframe: str, start, stop) -> list[dict]:
        params = {"timeframe": timeframe, "start": _utc(start), "end": _utc(stop), "limit": 10000, "adjustment": "raw",
                  "feed": "sip", "sort": "asc"}
        bars = []
        for page in self._pages("/v2/stocks/SPY/bars", params, "bars"):
            bars += list(page or [])
        return bars

    def spy_minute_bars(self, session, end) -> list[dict]:
        """The session's one-minute bars that end by `end` (asked for with end - 1 second: 15:29:59 for 15:30)."""
        day = pd.Timestamp(session).normalize()
        end = pd.Timestamp(end)
        end = end.tz_localize(NY) if end.tzinfo is None else end
        out = []
        for b in self._spy_bars("1Min", cal.session_open(day), end - pd.Timedelta(seconds=1)):
            t = pd.Timestamp(b.get("t"))
            if t + pd.Timedelta(minutes=1) <= end:
                out.append({"t": b["t"], "o": b.get("o"), "h": b.get("h"), "l": b.get("l"), "c": b.get("c"),
                            "v": b.get("v")})
        return out

    def spy_bar_close_at(self, ts) -> float | None:
        """The close of SPY's one-minute bar whose minute contains `ts`; None when there is no such bar."""
        t = pd.Timestamp(ts)
        t = (t.tz_localize("UTC") if t.tzinfo is None else t).tz_convert("UTC").floor("min")
        for b in self._spy_bars("1Min", t, t + pd.Timedelta(seconds=59)):
            if pd.Timestamp(b.get("t")).tz_convert("UTC") == t and b.get("c") is not None:
                return float(b["c"])
        return None

    def spy_official(self, session) -> dict | None:
        """The session's official open and close (Alpaca's daily bar `o` and `c`), asked for no later than the free
        feed allows now; None when the bar is not there yet."""
        day = pd.Timestamp(session).normalize()
        end = min(pd.Timestamp.now(tz=NY), cal.session_close(day) + pd.Timedelta(minutes=30)) - FEED_DELAY
        if end <= cal.session_open(day):
            return None
        for b in self._spy_bars("1Day", day.tz_localize(NY), end):
            when = pd.Timestamp(b.get("t")).tz_convert(NY).tz_localize(None).normalize()
            if when == day and b.get("o") is not None and b.get("c") is not None:
                return {"o": float(b["o"]), "c": float(b["c"])}
        return None

    # ---------------------------------------------------------------- options
    def chain(self, session, strike_gte: float, strike_lte: float, exp_gte, exp_lte) -> dict:
        """SPY's put chain (indicative feed), every page merged: OCC symbol -> the raw snapshot."""
        params = {"feed": self.feed, "type": "put", "expiration_date_gte": _day(exp_gte),
                  "expiration_date_lte": _day(exp_lte), "strike_price_gte": f"{math.floor(strike_gte * 100) / 100:.2f}",
                  "strike_price_lte": f"{math.ceil(strike_lte * 100) / 100:.2f}", "limit": PAGE_LIMIT}
        out: dict = {}
        for page in self._pages("/v1beta1/options/snapshots/SPY", params, "snapshots"):
            out.update(page or {})
        return out

    def snapshots(self, symbols) -> dict:
        """The snapshots of the named contracts (indicative feed)."""
        names = sorted(set(symbols))
        out: dict = {}
        for i in range(0, len(names), SYMBOLS_PER_REQUEST):
            params = {"symbols": ",".join(names[i:i + SYMBOLS_PER_REQUEST]), "feed": self.feed, "limit": PAGE_LIMIT}
            for page in self._pages("/v1beta1/options/snapshots", params, "snapshots"):
                out.update(page or {})
        return out

    def option_trades(self, symbol: str, start, end) -> list[dict]:
        """One contract's trades from `start` to `end` (readable once 15 minutes old)."""
        params = {"symbols": symbol, "start": _utc(start), "end": _utc(end), "limit": 10000, "sort": "asc"}
        out = []
        for page in self._pages("/v1beta1/options/trades", params, "trades"):
            for t in (page or {}).get(symbol) or []:
                out.append({"t": t.get("t"), "p": t.get("p"), "s": t.get("s")})
        return out

    # ---------------------------------------------------------------- the lab's own files (read only)
    def tbill_asof(self, session) -> tuple[float | None, str | None]:
        """(the T-bill rate on `session` or the last session before it, as a decimal, floored at zero; its date)."""
        from ..data import store
        try:
            irx = store.load("_IRX")
        except Exception as exc:  # noqa: BLE001 - a missing file is a failed read
            raise FeedError(f"the T-bill file could not be read ({type(exc).__name__})") from None
        s = irx["close"].dropna()
        s = s[s.index <= pd.Timestamp(session).normalize()]
        if not len(s):
            return None, None
        return max(float(s.iloc[-1]) / 100.0, 0.0), f"{s.index[-1]:%Y-%m-%d}"

    def tbill(self, session) -> float | None:
        return self.tbill_asof(session)[0]

    def spy_dividend(self, session) -> float:
        """Alpaca's corporate actions: SPY's cash dividend a share with ex-date `session` (0.0 when none). A first guess
        only: Alpaca's reference describes `start` and `end` as the interval's ends and sorts by `process_date`, which
        for a cash dividend is its payable date, about six weeks after the ex-date; so the request runs from the
        ex-date to 92 days after it, every page is read, and only items whose `ex_date` is the session count. The
        record is the lab's daily SPY file (spy_dividend_file)."""
        day = pd.Timestamp(session).normalize()
        params = {"symbols": "SPY", "types": "cash_dividend", "start": _day(day), "end": _day(day + DIVIDEND_WINDOW),
                  "limit": 1000}
        seen, total = set(), 0.0
        for page in self._pages("/v1/corporate-actions", params, "corporate_actions"):
            for item in (page or {}).get("cash_dividends") or []:
                if item.get("symbol") != "SPY" or str(item.get("ex_date"))[:10] != _day(day):
                    continue
                key = (item.get("id"), item.get("ex_date"), item.get("rate"), item.get("payable_date"))
                if key not in seen:                                   # the same action on two pages counts once
                    seen.add(key)
                    total += float(item.get("rate") or 0.0)
        return total

    def spy_dividend_file(self, session) -> float | None:
        """The record: SPY's dividend a share on the session's row of the lab's daily file (data/cache/daily/SPY.csv.gz,
        column `dividend`, read only; 0.0 when the row has none). None while the file does not reach the session yet:
        the fund tick refreshes it in POST_CLOSE (from 10 minutes after the close; a refresh that fails is tried again
        30 minutes later) and in PRE_OPEN, so it normally covers a session by that session's CLOSE_BOOK."""
        from ..data import store
        try:
            spy = store.load("SPY")
        except Exception as exc:  # noqa: BLE001 - a file that cannot be read does not cover the session
            raise FeedError(f"the lab's daily SPY file could not be read ({type(exc).__name__})") from None
        day = pd.Timestamp(session).normalize()
        if not len(spy.index) or spy.index.max() < day:
            return None
        if day not in spy.index or "dividend" not in spy:
            return 0.0
        value = spy.loc[day, "dividend"]
        value = float(value.iloc[-1]) if hasattr(value, "iloc") else float(value)
        return value if math.isfinite(value) else 0.0
