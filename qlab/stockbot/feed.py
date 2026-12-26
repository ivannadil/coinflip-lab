"""The stock bot's data: Alpaca market data (bars, daily bars, declared corporate actions), the bot's own cache
(var/stockbot/cache, the research caches' file formats) and the live panel source (docs/STOCK-BOT.md section 3).

Data only: every request goes through qlab.data.minute._get, which sends the paper keys to Alpaca's market-data host
only and refuses any path but stock bars, quotes and the corporate-actions endpoint. The research caches
(data/cache/stocks/...) are read, never written.

The bot's cache
  daily/<KEY>.csv.gz         t,o,h,l,c,v,n,vw,c_split,c_div: the bot's own download, from OVERLAP_FROM (or 2016 for a key
                             with no research file) to the last refreshed session, downloaded in one go so that the
                             adjusted closes of consecutive rows agree
  daily_all/<KEY>.csv.gz     t,c_all over the same range
  bars15/<KEY>/<YEAR>.csv.gz t,o,h,l,c,v,n,vw: regular-session 15-minute bars of sessions after the research caches end
  bars15/<FUND>/<YEAR>.csv.gz the same for the 21 funds
  bars<M>/<YEAR>.npz         the bars of both sources on the panel's grid (as qlab.stocks.panel's bar cache)
  today/<SESSION>.json       the official opens read at OPEN_BOOK
  manifest.json              which sessions are stored, and for which keys
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
from pathlib import Path

import numpy as np
import pandas as pd

from .. import cal
from ..data import minute, stocks, store
from ..stocks import actions
from ..stocks import panel as panel_mod
from ..stocks.panel import PanelSource
from . import members

NY = "America/New_York"
RESEARCH_END = pd.Timestamp(stocks.END)                    # the research caches end here (2026-11-27)
OVERLAP_FROM = pd.Timestamp("2026-11-13")                  # the bot's daily downloads start here (ten sessions back)
BARS_COLUMNS = ["t", "o", "h", "l", "c", "v", "n", "vw"]
ACTION_TYPES = "cash_dividend,forward_split,reverse_split,spin_off"
log = logging.getLogger("qlab.stockbot")
SECTOR_FUNDS = panel_mod.SECTOR_FUNDS
FUNDS = panel_mod.FUNDS


class FeedError(RuntimeError):
    """Market data could not be read (after the retries qlab.data.minute._get makes)."""


# ====================================================================================================== Alpaca
def _utc(ts) -> str:
    t = pd.Timestamp(ts)
    t = t.tz_localize(NY) if t.tzinfo is None else t
    return t.tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")


FEED_DELAY = pd.Timedelta(minutes=16)      # the free plan serves all-exchange data once it is 15 minutes old


def window_bars(ticker: str, asof, timeframe: str, start, end, adjustment: str = "raw", get=None,
                not_after=None) -> pd.DataFrame:
    """Alpaca bars of one ticker whose start is in [start, end) (New York or tz-aware times), paged. With
    `not_after` the request's window ends no later than that (the delayed feed refuses newer data)."""
    get = get or minute._get
    stop = pd.Timestamp(end) - pd.Timedelta(seconds=1)
    if not_after is not None:
        cap = pd.Timestamp(not_after)
        cap = cap.tz_localize(NY) if cap.tzinfo is None else cap
        stop = min(stop.tz_localize(NY) if stop.tzinfo is None else stop, cap)
    params = {"timeframe": timeframe, "start": _utc(start), "end": _utc(stop),
              "limit": 10000, "adjustment": adjustment, "feed": "sip", "sort": "asc"}
    if isinstance(asof, str) and asof:
        params["asof"] = asof
    frames = []
    try:
        while True:
            page = get(f"/v2/stocks/{minute._symbol(ticker)}/bars", dict(params))
            bars = page.get("bars") or []
            if bars:
                frames.append(pd.DataFrame(bars))
            token = page.get("next_page_token")
            if not token:
                break
            params["page_token"] = token
    except minute.MinuteDataError as exc:
        raise FeedError(f"{ticker}: {exc}") from None
    if not frames:
        return pd.DataFrame(columns=BARS_COLUMNS)
    out = pd.concat(frames, ignore_index=True)
    for col in BARS_COLUMNS:
        if col not in out.columns:
            out[col] = np.nan
    return out[BARS_COLUMNS].drop_duplicates("t").sort_values("t").reset_index(drop=True)


MULTI_CHUNK = 100                          # tickers per multi-symbol request (short URLs; one page for a day's bars)


def _asof_or_none(asof):
    return asof if isinstance(asof, str) and asof else None


def multi_bars(tickers: list[str], asof, timeframe: str, start, end, adjustment: str = "raw", get=None,
               not_after=None) -> tuple[dict[str, pd.DataFrame], list[str]]:
    """Bars of many tickers whose start is in [start, end), through Alpaca's multi-symbol endpoint
    (/v2/stocks/bars, `symbols=A,B,C`), MULTI_CHUNK tickers a request, paged. All tickers share one `asof` (None:
    Alpaca's mapping of today). Returns (ticker -> bars, the tickers of chunks that failed after the retries)."""
    get = get or minute._get
    stop = pd.Timestamp(end) - pd.Timedelta(seconds=1)
    stop = stop.tz_localize(NY) if stop.tzinfo is None else stop
    if not_after is not None:
        cap = pd.Timestamp(not_after)
        stop = min(stop, cap.tz_localize(NY) if cap.tzinfo is None else cap)
    frames: dict[str, list] = {t: [] for t in tickers}
    failed: list[str] = []
    for i in range(0, len(tickers), MULTI_CHUNK):
        chunk = list(tickers[i:i + MULTI_CHUNK])
        params = {"symbols": ",".join(minute._symbol(t) for t in chunk), "timeframe": timeframe, "start": _utc(start),
                  "end": _utc(stop), "limit": 10000, "adjustment": adjustment, "feed": "sip", "sort": "asc"}
        if _asof_or_none(asof):
            params["asof"] = asof
        got: dict[str, list] = {t: [] for t in chunk}
        try:
            while True:
                page = get("/v2/stocks/bars", dict(params))
                for sym, rows in (page.get("bars") or {}).items():
                    if sym in got and rows:
                        got[sym].append(pd.DataFrame(rows))
                token = page.get("next_page_token")
                if not token:
                    break
                params["page_token"] = token
        except minute.MinuteDataError:
            # one bad ticker must not cost the others: ask for this chunk's tickers one at a time
            for t in chunk:
                try:
                    frames[t].append(window_bars(t, asof, timeframe, start, end, adjustment, get=get, not_after=stop))
                except FeedError:
                    failed.append(t)
            continue
        for t in chunk:
            frames[t] += got[t]
    out = {}
    for t, parts in frames.items():
        if t in failed:
            continue
        if not parts:
            out[t] = pd.DataFrame(columns=BARS_COLUMNS)
            continue
        df = pd.concat(parts, ignore_index=True)
        for col in BARS_COLUMNS:
            if col not in df.columns:
                df[col] = np.nan
        out[t] = df[BARS_COLUMNS].drop_duplicates("t").sort_values("t").reset_index(drop=True)
    return out, failed


def bars_until_many(tickers: list[str], asof, session, until, get=None) -> tuple[dict[str, pd.DataFrame], list[str]]:
    """bars_until for many tickers sharing one asof, in a few requests."""
    day = pd.Timestamp(session).normalize()
    last_start = pd.Timestamp(until) - pd.Timedelta(minutes=15)
    # up to until - 1 second (15:29:59; 12:29:59 on an early close): the 15:15 bar is complete either way Alpaca
    # applies `end`, and at 15:47 that is still more than 16 minutes old
    got, failed = multi_bars(tickers, asof, "15Min", cal.session_open(day), pd.Timestamp(until), get=get)
    out = {}
    for t, df in got.items():
        df = regular_session(df)
        if len(df):
            ts = pd.to_datetime(df["t"], utc=True, format="ISO8601").dt.tz_convert(NY)
            df = df[ts <= last_start].reset_index(drop=True)
        out[t] = df
    return out, failed


def opens_many(tickers: list[str], asof, session, now, get=None) -> tuple[dict[str, float], list[str]]:
    """Today's official opens (the daily bars' `o`) of many tickers, once the feed's delay has passed."""
    day = pd.Timestamp(session).normalize()
    end = min(pd.Timestamp(now), cal.session_close(day) + pd.Timedelta(minutes=30)) - FEED_DELAY
    if end <= cal.session_open(day):
        return {}, []
    got, failed = multi_bars(tickers, asof, "1Day", day.tz_localize(NY), end, get=get)
    out = {}
    for t, df in got.items():
        if df.empty:
            continue
        days = pd.to_datetime(df["t"], utc=True, format="ISO8601").dt.tz_convert(NY).dt.normalize().dt.tz_localize(None)
        row = df[(days == day).to_numpy()]
        if len(row):
            o = float(row["o"].iloc[-1])
            if np.isfinite(o) and o > 0:
                out[t] = o
    return out, failed


def daily_rows_many(tickers: list[str], asof, start, end, adjustment: str = "raw", get=None,
                    now=None) -> tuple[dict[str, pd.DataFrame], list[str]]:
    s = pd.Timestamp(start).normalize()
    e = pd.Timestamp(end).normalize() + pd.Timedelta(days=1)
    cap = None if now is None else pd.Timestamp(now) - FEED_DELAY
    return multi_bars(tickers, asof, "1Day", s.tz_localize(NY), e.tz_localize(NY), adjustment, get=get, not_after=cap)


def regular_session(df: pd.DataFrame) -> pd.DataFrame:
    """15-minute bars that start from 09:30 up to, not including, 16:00 New York time."""
    if df.empty:
        return df
    t = pd.to_datetime(df["t"], utc=True, format="ISO8601").dt.tz_convert(NY)
    minutes = t.dt.hour * 60 + t.dt.minute
    return df[(minutes >= 570) & (minutes < 960)].reset_index(drop=True)


def bars_until(ticker: str, asof, session, until, get=None) -> pd.DataFrame:
    """The session's 15-minute bars that END by `until` (a New York time): the free feed shows a bar 15 minutes after
    it ends, so at 15:47 the bars up to 15:30 are the ones there are."""
    day = pd.Timestamp(session).normalize()
    start = cal.session_open(day)
    last_start = pd.Timestamp(until) - pd.Timedelta(minutes=15)
    # asked for up to until - 1 second (15:29:59), so the 15:15 bar is complete whichever way Alpaca applies `end`
    df = window_bars(ticker, asof, "15Min", start, pd.Timestamp(until), get=get)
    df = regular_session(df)
    if df.empty:
        return df
    t = pd.to_datetime(df["t"], utc=True, format="ISO8601").dt.tz_convert(NY)
    return df[t <= last_start].reset_index(drop=True)


def daily_rows(ticker: str, asof, start, end, adjustment: str = "raw", get=None, now=None) -> pd.DataFrame:
    """Daily bars from the session `start` to the session `end` (both included), asked for no later than the
    delayed feed allows at `now`."""
    s = pd.Timestamp(start).normalize()
    e = pd.Timestamp(end).normalize() + pd.Timedelta(days=1)
    cap = None if now is None else pd.Timestamp(now) - FEED_DELAY
    return window_bars(ticker, asof, "1Day", s.tz_localize(NY), e.tz_localize(NY), adjustment, get=get, not_after=cap)


def todays_open(ticker: str, asof, session, now, get=None) -> float | None:
    """Today's official open (the daily bar's `o`), once the free feed's delay has passed; None if not there yet."""
    day = pd.Timestamp(session).normalize()
    end = min(pd.Timestamp(now), cal.session_close(day) + pd.Timedelta(minutes=30)) - FEED_DELAY
    if end <= cal.session_open(day):
        return None
    df = window_bars(ticker, asof, "1Day", day.tz_localize(NY), end, get=get)
    if df.empty:
        return None
    t = pd.to_datetime(df["t"], utc=True, format="ISO8601").dt.tz_convert(NY).dt.normalize().dt.tz_localize(None)
    row = df[t == day]
    if row.empty:
        return None
    o = float(row["o"].iloc[-1])
    return o if np.isfinite(o) and o > 0 else None


def declared_actions(tickers: list[str], start, end, get=None) -> dict[str, list[dict]]:
    """Alpaca's declared corporate actions with an ex-date in [start, end]: ticker -> [{date, kind, ...}].
    kinds: dividend (cash amount per share), split (new shares per old), spin_off (the new company's shares per
    share). Raises FeedError when the endpoint cannot be read (the caller then marks the keys unknown)."""
    get = get or minute._get
    out: dict[str, list[dict]] = {t: [] for t in tickers}
    for i in range(0, len(tickers), 50):
        chunk = tickers[i:i + 50]
        params = {"symbols": ",".join(chunk), "types": ACTION_TYPES, "start": pd.Timestamp(start).strftime("%Y-%m-%d"),
                  "end": pd.Timestamp(end).strftime("%Y-%m-%d"), "limit": 1000}
        while True:
            try:
                page = get("/v1/corporate-actions", dict(params))
            except minute.MinuteDataError as exc:
                raise FeedError(f"corporate actions: {exc}") from None
            body = page.get("corporate_actions") or {}
            for item in body.get("cash_dividends") or []:
                if item.get("symbol") in out and item.get("ex_date"):
                    out[item["symbol"]].append({"date": item["ex_date"], "kind": "dividend",
                                                "value": float(item.get("rate") or 0.0)})
            for name in ("forward_splits", "reverse_splits"):
                for item in body.get(name) or []:
                    if item.get("symbol") in out and item.get("ex_date"):
                        new, old = float(item.get("new_rate") or 0), float(item.get("old_rate") or 0)
                        out[item["symbol"]].append({"date": item["ex_date"], "kind": "split",
                                                    "value": new / old if old > 0 else float("nan")})
            for item in body.get("spin_offs") or []:
                sym = item.get("source_symbol")
                if sym in out and item.get("ex_date"):
                    out[sym].append({"date": item["ex_date"], "kind": "spin_off", "value": float("nan"),
                                     "new_symbol": item.get("new_symbol")})
            token = page.get("next_page_token")
            if not token:
                break
            params["page_token"] = token
    return out


# ====================================================================================================== the cache
def half_spread_bps(ticker: str, asof, session, moment: pd.Timestamp, get=None) -> float | None:
    """Half the time-weighted quoted spread, in basis points, over the lab's 10-second window starting at `moment` (a
    New York time) of `session`: the measurement behind the cost model's "rest" half-spread (qlab.data.stocks
    .sample_spreads at 15:30). None when Alpaca has no usable quote."""
    from ..data import quotes
    get = get or minute._get
    start = pd.Timestamp(moment)
    start = start.tz_localize(NY) if start.tzinfo is None else start
    end = start + pd.Timedelta(seconds=quotes.WINDOW_SECONDS)
    params = {"start": _utc(start), "end": _utc(end), "limit": 10000, "feed": "sip", "sort": "asc"}
    if isinstance(asof, str) and asof:
        params["asof"] = asof
    frames, complete = [], True
    try:
        for page_number in range(quotes.MAX_PAGES):
            page = get(f"/v2/stocks/{minute._symbol(ticker)}/quotes", dict(params))
            if page.get("quotes"):
                frames.append(pd.DataFrame(page["quotes"]))
            token = page.get("next_page_token")
            if not token:
                break
            params["page_token"] = token
            complete = page_number + 1 < quotes.MAX_PAGES
    except minute.MinuteDataError:
        return None
    if not frames:
        return None
    q = pd.concat(frames, ignore_index=True)
    last_seen = pd.to_datetime(q["t"], utc=True, format="ISO8601").max()
    res = quotes.time_weighted_spread(q, end.tz_convert("UTC") if complete else last_seen)
    return None if res is None else float(res["spread_bps"]) / 2.0


def _read_csv(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    if df.empty:
        return df
    df.index = pd.to_datetime(df.pop("t"), utc=True, format="ISO8601").dt.tz_convert(NY).dt.normalize().dt.tz_localize(None)
    df.index.name = "date"
    return df[~df.index.duplicated(keep="last")]


def _write_csv(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    scratch = path.with_name(path.name + ".tmp")
    df.to_csv(scratch, index=False, compression={"method": "gzip", "mtime": 0})
    os.replace(scratch, path)


class BotCache:
    """var/stockbot/cache: what the bot has downloaded since the research caches end."""

    def __init__(self, root: Path):
        self.root = Path(root)

    # paths
    def daily_path(self, key: str) -> Path:
        return self.root / "daily" / f"{stocks._key(key)}.csv.gz"

    def all_path(self, key: str) -> Path:
        return self.root / "daily_all" / f"{stocks._key(key)}.csv.gz"

    def bars_path(self, name: str, year: int) -> Path:
        return self.root / "bars15" / name / f"{int(year)}.csv.gz"

    def opens_path(self, session) -> Path:
        return self.root / "today" / f"{pd.Timestamp(session):%Y-%m-%d}.json"

    @property
    def manifest_path(self) -> Path:
        return self.root / "manifest.json"

    # manifest
    def manifest(self) -> dict:
        if not self.manifest_path.exists():
            return {"sessions": {}}
        return json.loads(self.manifest_path.read_text())

    def note_session(self, session, keys: list[str], funds: list[str], complete: bool) -> None:
        m = self.manifest()
        day = f"{pd.Timestamp(session):%Y-%m-%d}"
        entry = m["sessions"].get(day, {"keys": [], "funds": []})
        entry["keys"] = sorted(set(entry["keys"]) | set(keys))
        entry["funds"] = sorted(set(entry["funds"]) | set(funds))
        entry["complete"] = bool(complete or entry.get("complete"))
        m["sessions"][day] = entry
        self.manifest_path.parent.mkdir(parents=True, exist_ok=True)
        scratch = self.manifest_path.with_suffix(".json.tmp")
        scratch.write_text(json.dumps(m, indent=1, sort_keys=True))
        os.replace(scratch, self.manifest_path)

    def stored_sessions(self) -> list[str]:
        return sorted(d for d, e in self.manifest()["sessions"].items() if e.get("complete"))

    def missing_history(self, session) -> list[str]:
        """Sessions after the research caches and before `session` whose complete data the cache does not hold."""
        day = pd.Timestamp(session).normalize()
        if day <= RESEARCH_END + pd.Timedelta(days=1):
            return []
        need = [f"{s:%Y-%m-%d}" for s in cal.sessions(RESEARCH_END + pd.Timedelta(days=1), day - pd.Timedelta(days=1))]
        have = set(self.stored_sessions())
        return [s for s in need if s not in have]

    # daily
    def daily(self, key: str) -> pd.DataFrame | None:
        path = self.daily_path(key)
        return _read_csv(path) if path.exists() else None

    def c_all(self, key: str) -> pd.Series | None:
        path = self.all_path(key)
        if not path.exists():
            return None
        df = _read_csv(path)
        return df["c_all"] if "c_all" in df else None

    def store_daily(self, key: str, raw: pd.DataFrame, split: pd.DataFrame, div: pd.DataFrame, all_: pd.DataFrame) -> None:
        """One stock's daily rows, raw and adjusted, replacing its file. An answer with no row at all (a ticker that
        was renamed or delisted) never replaces a stored history: the file stays as it was, one line in the log."""
        if not len(raw) and self.daily_path(key).exists():
            log.warning("%s: no daily rows came back; the stored ones were kept", key)
            return
        out = raw.merge(split[["t", "c"]].rename(columns={"c": "c_split"}), on="t", how="left") \
                 .merge(div[["t", "c"]].rename(columns={"c": "c_div"}), on="t", how="left")
        _write_csv(out, self.daily_path(key))
        _write_csv(all_[["t", "c"]].rename(columns={"c": "c_all"}), self.all_path(key))

    def store_raw(self, key: str, raw: pd.DataFrame) -> None:
        """Raw daily rows alone (a member outside the month's list: it only ranks next month). The adjusted closes
        stored while it was on the list are kept, session by session; a session without one takes its raw close. (Raw
        closes used to be written over all of them, and the stock's dividends and splits were gone from the record.)"""
        def closes(path: Path, column: str) -> pd.DataFrame:
            rows = raw[["t", "c"]].copy()
            old = pd.read_csv(path) if path.exists() else pd.DataFrame()
            if len(old) and column in old:
                rows["c"] = rows["t"].map(old.drop_duplicates("t", keep="last").set_index("t")[column]).fillna(rows["c"])
            return rows
        daily = self.daily_path(key)
        self.store_daily(key, raw, closes(daily, "c_split"), closes(daily, "c_div"), closes(self.all_path(key), "c_all"))

    # 15-minute bars
    def store_bars(self, name: str, df: pd.DataFrame) -> None:
        """Add one session's (or more) regular-session 15-minute bars to the year files, replacing those times."""
        if df.empty:
            return
        t = pd.to_datetime(df["t"], utc=True, format="ISO8601").dt.tz_convert(NY)
        for year in sorted(set(t.dt.year)):
            part = df[(t.dt.year == year).to_numpy()]
            path = self.bars_path(name, year)
            old = pd.read_csv(path) if path.exists() else pd.DataFrame(columns=BARS_COLUMNS)
            both = pd.concat([old, part[BARS_COLUMNS]], ignore_index=True).drop_duplicates("t", keep="last")
            _write_csv(both.sort_values("t").reset_index(drop=True), path)

    def bar_files(self, year: int) -> dict[str, Path]:
        base = self.root / "bars15"
        if not base.exists():
            return {}
        return {p.parent.name: p for p in base.glob(f"*/{int(year)}.csv.gz")}

    # opens read at OPEN_BOOK
    def store_opens(self, session, opens: dict) -> None:
        path = self.opens_path(session)
        path.parent.mkdir(parents=True, exist_ok=True)
        old = json.loads(path.read_text()) if path.exists() else {}
        old.update({k: float(v) for k, v in opens.items() if v is not None and np.isfinite(v)})
        scratch = path.with_name(path.name + ".tmp")                 # written whole, then put in place
        scratch.write_text(json.dumps(old, indent=1, sort_keys=True))
        os.replace(scratch, path)

    def opens(self, session) -> dict:
        path = self.opens_path(session)
        return json.loads(path.read_text()) if path.exists() else {}

    # what the decision read beyond the bars (for the nightly self-check)
    def inputs_path(self, session) -> Path:
        return self.root / "today" / f"{pd.Timestamp(session):%Y-%m-%d}.inputs.json"

    def store_decision_inputs(self, session, inputs: dict) -> None:
        path = self.inputs_path(session)
        path.parent.mkdir(parents=True, exist_ok=True)
        scratch = path.with_name(path.name + ".tmp")                 # written whole, then put in place
        scratch.write_text(json.dumps(inputs, indent=1, sort_keys=True, default=str))
        os.replace(scratch, path)

    def decision_inputs(self, session) -> dict | None:
        path = self.inputs_path(session)
        return json.loads(path.read_text()) if path.exists() else None

    # the 15-minute bars the decision read (to tell a revision of the data from a bug, in the nightly self-check)
    def live_bars_path(self, session) -> Path:
        return self.root / "today" / f"{pd.Timestamp(session):%Y-%m-%d}.bars.csv.gz"

    def store_live_bars(self, session, frames: dict) -> None:
        parts = [df[BARS_COLUMNS].assign(name=name) for name, df in frames.items() if df is not None and len(df)]
        out = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["name", *BARS_COLUMNS])
        _write_csv(out[["name", *BARS_COLUMNS]], self.live_bars_path(session))

    def live_bars(self, session) -> pd.DataFrame | None:
        """The decision's bars, one row per name and bar (`t` kept: never through _read_csv, which keeps one row a
        day)."""
        path = self.live_bars_path(session)
        return pd.read_csv(path) if path.exists() else None

    def stored_day_bars(self, session, names) -> dict[str, pd.DataFrame]:
        """name -> the bot's stored 15-minute bars of `session` (written by REFRESH)."""
        day = pd.Timestamp(session).normalize()
        out = {}
        for name in names:
            path = self.bars_path(name, day.year)
            if not path.exists():
                continue
            df = pd.read_csv(path)
            t = pd.to_datetime(df["t"], utc=True, format="ISO8601").dt.tz_convert(NY)
            out[name] = df[(t.dt.tz_localize(None).dt.normalize() == day).to_numpy()]
        return out

    # the merged bar cache
    def year_bars(self, year: int, bar_minutes: int) -> dict:
        """The research bar cache's arrays for a year, with the bot's later bars added (built in the bot's own cache
        folder; the research cache is never written)."""
        inputs, research_digest = panel_mod._year_inputs(int(year), bar_minutes)
        extra = self.bar_files(year)
        if not extra and int(year) < RESEARCH_END.year:
            # a year wholly inside the research caches: their own bar cache, read only and only if it is current
            research_path = panel_mod._cache_dir(bar_minutes) / f"{int(year)}.npz"
            if research_path.exists():
                with np.load(research_path, allow_pickle=True) as z:
                    if str(z["digest"]) == research_digest:
                        return {name: z[name] for name in z.files if name != "digest"}
        stamp = {"research": research_digest, "bot": sorted([k, *panel_mod._file_stamp(p)] for k, p in extra.items()),
                 "version": panel_mod.CACHE_VERSION, "bar_minutes": bar_minutes, "research_end": str(RESEARCH_END.date())}
        digest = hashlib.sha256(json.dumps(stamp, sort_keys=True).encode()).hexdigest()
        path = self.root / f"bars{bar_minutes}" / f"{int(year)}.npz"
        if path.exists():
            with np.load(path, allow_pickle=True) as z:
                if str(z["digest"]) == digest:
                    return {name: z[name] for name in z.files if name != "digest"}
        data = _build_year_merged(int(year), bar_minutes, inputs, extra)
        path.parent.mkdir(parents=True, exist_ok=True)
        scratch = path.with_name(path.stem + ".tmp.npz")
        np.savez_compressed(scratch, digest=np.array(digest), **data)
        os.replace(scratch, path)
        return data


def _build_year_merged(year: int, bar_minutes: int, inputs: dict, extra: dict[str, Path]) -> dict:
    """qlab.stocks.panel._build_year with the bot's files added: a key's rows from the research file and the bot's
    file are aggregated together (the bot's files hold only later sessions)."""
    days = cal.sessions(f"{year}-01-01", f"{year}-12-31")
    days = days[(days.year == year)]
    B = panel_mod.SESSION_MINUTES // bar_minutes
    n_bars = panel_mod._sessions_and_bars(days, bar_minutes)
    day_number = days.as_unit("s").asi8 // 86400
    keys = sorted(set(inputs["keys"]) | {k for k in extra if k not in FUNDS})
    funds = [f for f in FUNDS if f in set(inputs["funds"]) | set(extra)]
    out = {"days": days.as_unit("s").asi8, "keys": np.array(keys, dtype=object), "funds": np.array(funds, dtype=object)}
    for prefix, names, folder in (("k_", keys, stocks.BARS15_DIR), ("f_", funds, minute.MINUTE_DIR)):
        K = len(names)
        arrays = {f: np.full((len(days), B, K), 0.0 if f in panel_mod.BAR_COUNT_FIELDS else np.nan)
                  for f in panel_mod.BAR_FIELDS}
        last_research_day = RESEARCH_END.value // 10**9 // 86400
        for k, name in enumerate(names):
            parts = []
            own = folder / name / f"{year}.csv.gz"
            if (prefix == "k_" and name in inputs["keys"]) or (prefix == "f_" and name in inputs["funds"]):
                st, vals = panel_mod._read_bars(own)
                keep = st // 86400 <= last_research_day        # the research files' rows up to their end only
                parts.append((st[keep], vals[keep]))
            if name in extra:
                parts.append(panel_mod._read_bars(extra[name]))
            if not parts:
                continue
            stamps = np.concatenate([p[0] for p in parts])
            values = np.concatenate([p[1] for p in parts]) if parts else np.empty((0, 7))
            if not len(stamps):
                continue
            d, b, fields = panel_mod._aggregate(stamps, values, day_number, n_bars, bar_minutes, B)
            for j, f in enumerate(panel_mod.BAR_FIELDS):
                arrays[f][d, b, k] = fields[:, j]
        for f in panel_mod.BAR_FIELDS:
            if prefix == "f_" and f == "n":
                continue
            out[prefix + f] = arrays[f]
    return out


def _year_not_stored_yet(data: dict, year: int) -> dict:
    """A year after the research caches' last one in which no fund's bars are stored yet holds every fund with no
    bars, as a fund file without rows on those days would. REFRESH stores a session's fund bars after that session's
    close, so before the year's first REFRESH nothing of the year can be stored, and nothing is missing. A panel that
    reaches into such a year then builds as on any other day: a decision from 2026-12-24 to 2026-12-31, whose five
    sessions ahead reach 2027 (their bars are cleared by the decision's mask anyway), and the decision and close panel
    of 2027-01-04, the year's first session (no day's fund bars are stored before its REFRESH). Without this the panel
    builder refused the year for lack of the funds' files (research/drafts/d09-year-end/NOTE.md). Any other year is
    returned as it is, and so is a year with at least one fund stored: a fund missing there is really missing."""
    if int(year) <= RESEARCH_END.year or len(data["funds"]):
        return data
    out = dict(data)
    out["funds"] = np.array(list(FUNDS), dtype=object)
    for f in panel_mod.BAR_FIELDS:
        if f == "n":
            continue
        shape = data["f_" + f].shape[:2] + (len(FUNDS),)
        out["f_" + f] = np.full(shape, 0.0 if f in panel_mod.BAR_COUNT_FIELDS else np.nan)
    return out


# ====================================================================================================== the source
class LiveSource(PanelSource):
    """The panel's inputs for the live bot: the research caches up to their end, the bot's cache after it, and
    (on a decision day) today's official opens and bars up to 15:30 and the declared corporate actions ahead."""

    def __init__(self, cache: BotCache, session=None, opens: dict | None = None, bars: dict | None = None,
                 fund_opens: dict | None = None, fund_bars: dict | None = None, declared: dict | None = None,
                 unknown: set | None = None, live_top: pd.DataFrame | None = None, keep_only: set | None = None):
        """keep_only: when given, the only names (keys and funds) whose bars on `session` are kept; every other name's
        bars that day are cleared. The nightly self-check's exact replay uses it: the names the live decision had bars
        for, although REFRESH stored more later."""
        self.keep_only = None if keep_only is None else set(keep_only)
        self.cache = cache
        self.session = pd.Timestamp(session).normalize() if session is not None else None
        self.opens = dict(opens or {})
        self.bars = dict(bars or {})
        self.fund_opens = dict(fund_opens or {})
        self.fund_bars = dict(fund_bars or {})
        self.declared = dict(declared or {})
        self.unknown = set(unknown or ())
        self.live_top = live_top
        self._ticker = None

    def spells(self) -> pd.DataFrame:
        return members.spells()

    def minute_plan(self, top: pd.DataFrame) -> pd.DataFrame:
        return stocks.minute_plan(top, self.spells())

    def ticker(self, key: str) -> str:
        if self._ticker is None:
            t = stocks.spells()
            self._ticker = dict(zip(t["key"], t["ticker"]))
        return self._ticker.get(key, key.split("_")[0])

    def top200(self) -> pd.DataFrame:
        top = stocks.top200()
        if self.live_top is not None and len(self.live_top):
            later = self.live_top[~self.live_top["month"].isin(set(top["month"]))]
            top = pd.concat([top, later], ignore_index=True)
        return top

    def daily_path(self, key: str) -> Path:
        research = stocks.DAILY_DIR / f"{key}.csv.gz"
        return research if research.exists() else self.cache.daily_path(key)

    def daily(self, key: str) -> pd.DataFrame | None:
        research_path = stocks.DAILY_DIR / f"{key}.csv.gz"
        research = stocks.load_daily(key) if research_path.exists() else None
        bot = self.cache.daily(key)
        parts = []
        if research is not None and len(research):
            parts.append(research[research.index <= RESEARCH_END])
            if bot is not None and len(bot):
                parts.append(bot[bot.index > RESEARCH_END])
        elif bot is not None:
            parts.append(bot)
        if not parts:
            return None
        frame = pd.concat(parts)
        frame = frame[~frame.index.duplicated(keep="last")].sort_index()
        if self.session is not None:
            frame = frame[frame.index < self.session]
            o = self.opens.get(key)
            if o is not None and np.isfinite(o) and o > 0:
                row = pd.DataFrame({c: [np.nan] for c in frame.columns}, index=pd.DatetimeIndex([self.session], name="date"))
                row["o"] = float(o)
                frame = pd.concat([frame, row])
        return frame

    def actions(self, key: str, frame: pd.DataFrame, require_spin_offs: bool = True) -> pd.DataFrame:
        research_path = stocks.DAILY_DIR / f"{key}.csv.gz"
        parts = []
        last_known = RESEARCH_END
        if research_path.exists():
            ev = actions.corporate_actions(key, require_spin_offs=require_spin_offs)
            parts.append(ev[pd.to_datetime(ev["date"]) <= RESEARCH_END])
        bot = self.cache.daily(key)
        if bot is not None and len(bot) >= 2:
            c_all = self.cache.c_all(key)
            if c_all is None and require_spin_offs:
                raise actions.MissingSpinOffData(f"no c_all rows of {key} in the stock bot's cache")
            ev = actions.apply_corrections(actions.derive(bot["c"], bot["c_split"], bot["c_div"], c_all), key)
            after = RESEARCH_END if research_path.exists() else pd.Timestamp("1900-01-01")
            parts.append(ev[pd.to_datetime(ev["date"]) > after])
            last_known = max(last_known, bot.index[-1])
        if self.session is not None:
            parts = [p[pd.to_datetime(p["date"]) < self.session] for p in parts]
            rows = {}
            for item in self.declared.get(self.ticker(key), []):
                day = pd.Timestamp(item["date"]).normalize()
                if day < self.session:
                    continue
                r = rows.setdefault(day, {"date": day, "split": 1.0, "dividend": 0.0, "spin_value": 0.0,
                                          "corrected": False, "method": "declared"})
                if item["kind"] == "dividend":
                    r["dividend"] += float(item["value"])
                elif item["kind"] == "split" and np.isfinite(item["value"]) and item["value"] > 0:
                    r["split"] *= float(item["value"])
                elif item["kind"] == "spin_off":
                    r["spin_value"] = max(r["spin_value"], 1e-9)       # declared: its value is not known yet
            if rows:
                parts.append(pd.DataFrame(list(rows.values()), columns=actions.COLUMNS))
        out = pd.concat([p for p in parts if len(p)], ignore_index=True) if any(len(p) for p in parts) else \
            pd.DataFrame(columns=actions.COLUMNS)
        out.attrs["spin_offs_checked"] = True
        out.attrs["corrections_sha"] = actions.corrections_sha()
        return out

    def year_bars(self, year: int, bar_minutes: int) -> dict:
        data = _year_not_stored_yet(self.cache.year_bars(year, bar_minutes), year)
        if self.session is None or self.session.year != int(year) or \
                not (self.bars or self.fund_bars or self.keep_only is not None):
            return data
        data = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in data.items()}
        days = pd.DatetimeIndex(pd.to_datetime(data["days"], unit="s"))
        if self.session not in days:
            return data
        d = int(days.get_loc(self.session))
        n_bars = panel_mod._sessions_and_bars(pd.DatetimeIndex([self.session]), bar_minutes)
        B = data["k_o"].shape[1]
        day_number = np.array([self.session.value // 10**9 // 86400])

        def put(prefix: str, names_field: str, rows_by_name: dict, fields) -> None:
            names = list(data[names_field])
            for name, rows in rows_by_name.items():
                if rows is None or len(rows) == 0:
                    continue
                if name not in names:
                    names.append(name)
                    for f in fields:
                        arr = data[prefix + f]
                        pad = np.full((arr.shape[0], arr.shape[1], 1), 0.0 if f in panel_mod.BAR_COUNT_FIELDS else np.nan)
                        data[prefix + f] = np.concatenate([arr, pad], axis=2)
                    data[names_field] = np.array(names, dtype=object)
                j = names.index(name)
                frame = rows.copy()
                if "n" not in frame:
                    frame["n"] = 0.0
                stamps = panel_mod._wall_seconds(pd.DatetimeIndex(pd.to_datetime(frame["t"], utc=True, format="ISO8601")))
                values = frame[["o", "h", "l", "c", "v", "n", "vw"]].to_numpy(dtype=np.float64)
                dd, bb, ff = panel_mod._aggregate(stamps, values, day_number, n_bars, bar_minutes, B)
                for f in fields:
                    data[prefix + f][d, :, j] = 0.0 if f in panel_mod.BAR_COUNT_FIELDS else np.nan
                for i, f in enumerate(panel_mod.BAR_FIELDS):
                    if f in fields:
                        data[prefix + f][d, bb, j] = ff[:, i]

        put("k_", "keys", self.bars, panel_mod.BAR_FIELDS)
        put("f_", "funds", self.fund_bars, [f for f in panel_mod.BAR_FIELDS if f != "n"])
        if self.keep_only is not None:
            for prefix, names_field, fields in (("k_", "keys", panel_mod.BAR_FIELDS),
                                                ("f_", "funds", [f for f in panel_mod.BAR_FIELDS if f != "n"])):
                for j, name in enumerate(data[names_field]):
                    if name not in self.keep_only:
                        for f in fields:
                            data[prefix + f][d, :, j] = 0.0 if f in panel_mod.BAR_COUNT_FIELDS else np.nan
        return data

    def fund_daily(self, fund: str) -> pd.DataFrame:
        frame = store.load(fund)
        if self.session is None:
            return frame
        frame = frame[frame.index < self.session]
        o = self.fund_opens.get(fund)
        if o is not None and np.isfinite(o) and o > 0:
            row = pd.DataFrame({c: [np.nan] for c in frame.columns}, index=pd.DatetimeIndex([self.session]))
            row["open"] = float(o)
            if "split" in row:
                row["split"] = 0.0
            if "dividend" in row:
                row["dividend"] = 0.0
            frame = pd.concat([frame, row])
        return frame

    def unknown_actions(self) -> set:
        return set(self.unknown)


def load_live_top(path: Path) -> pd.DataFrame | None:
    return pd.read_csv(path) if Path(path).exists() else None


PLAN_COLUMNS = ["key", "ticker", "asof", "years"]


def missing_history(live_top: pd.DataFrame | None, research_top: pd.DataFrame | None = None,
                    bars_dir: Path | None = None) -> pd.DataFrame:
    """B032 (research/bank): the years of 15-minute history the newest live month's stocks need from the research
    cache and do not have, as a minute plan. The panel asks for every year from a stock's first ranked month to its
    last, and the bot's own cache holds only sessions after the research caches end, so a stock that comes back to the
    list after years away needs the years in between from the research download. Found by the self-check's dry run on
    2026-11-30: XEL came back in December 2026, last ranked in December 2023, and lacked 2024 and 2025."""
    research_top = stocks.top200() if research_top is None else research_top
    bars_dir = stocks.BARS15_DIR if bars_dir is None else Path(bars_dir)
    empty = pd.DataFrame(columns=PLAN_COLUMNS)
    if live_top is None or not len(live_top):
        return empty
    later = live_top[~live_top["month"].astype(str).isin(set(research_top["month"].astype(str)))]
    if not len(later):
        return empty
    newest = later["month"].astype(str).max()
    keys = set(later.loc[later["month"].astype(str) == newest, "key"])
    plan = stocks.minute_plan(pd.concat([research_top, later], ignore_index=True), members.spells())
    rows = []
    for r in plan.itertuples():
        if r.key not in keys:
            continue
        years = [int(y) for y in r.years if int(y) <= RESEARCH_END.year and not (bars_dir / r.key / f"{int(y)}.csv.gz").exists()]
        if years:
            rows.append({"key": r.key, "ticker": r.ticker, "asof": r.asof, "years": years})
    return pd.DataFrame(rows, columns=PLAN_COLUMNS) if rows else empty
