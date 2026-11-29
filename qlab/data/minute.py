"""One-minute bars from Alpaca's market-data API. Data only: nothing here can send an order.

Facts about the free plan, checked 2026-11-28 (research/papers/2026-11-28-minute-data-sources.md):
history "since 2016"; the all-exchange feed ("sip") may be requested when the window ends at
least 15 minutes ago; 200 calls a minute; up to 10,000 bars a call.

Storage: data/cache/minute/<SYMBOL>/<YYYY>.csv.gz with columns t,o,h,l,c,v,n,vw.
  t   start of the minute, UTC, as the API returns it
  o,h,l,c  raw traded prices (not adjusted for splits or dividends)
  v   shares, n trades, vw the bar's volume-weighted average price
Only the regular session is kept: bars that start from 09:30 up to and including 16:00 New
York time (the 16:00 bar carries the closing print; on an early-close day the same rule keeps
the afternoon's thin after-hours bars, and the panel builder drops them by the calendar).

The key id and secret are read from the environment or from .env, sent to Alpaca's data host
only, and never logged, printed or placed in an error message.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

from .. import cal, config

DATA_HOST = "https://data.alpaca.markets"
KEY_ENV, SECRET_ENV = "ALPACA_PAPER_KEY_ID", "ALPACA_PAPER_SECRET_KEY"
MINUTE_DIR = config.CACHE / "minute"
MANIFEST = MINUTE_DIR / "manifest.json"
COLUMNS = ["t", "o", "h", "l", "c", "v", "n", "vw"]
FIRST_DAY = "2016-01-01"
SIP_DELAY_MINUTES = 20            # the free plan refuses all-exchange data newer than 15 minutes
MAX_CALLS_PER_MINUTE = 170        # the plan allows 200
NY = "America/New_York"


class MinuteDataError(RuntimeError):
    pass


def _env_file_values(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not path.exists():
        return out
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def _credentials() -> tuple[str, str]:
    stored = _env_file_values(config.ROOT / ".env")
    key = os.environ.get(KEY_ENV) or stored.get(KEY_ENV, "")
    secret = os.environ.get(SECRET_ENV) or stored.get(SECRET_ENV, "")
    if not key or not secret:
        raise MinuteDataError("Alpaca paper keys are not stored. The owner runs ops/set-secret.sh "
                              f"{KEY_ENV} and ops/set-secret.sh {SECRET_ENV} in a terminal.")
    if not key.startswith("PK"):
        raise MinuteDataError("the stored key id is not a paper key (paper key ids start with PK); refusing to use it")
    return key, secret


class _Throttle:
    def __init__(self, per_minute: int):
        self.gap = 60.0 / per_minute
        self.last = 0.0

    def wait(self) -> None:
        pause = self.last + self.gap - time.monotonic()
        if pause > 0:
            time.sleep(pause)
        self.last = time.monotonic()


_throttle = _Throttle(MAX_CALLS_PER_MINUTE)


def _get(path: str, params: dict, session=None) -> dict:
    """One GET to the data host. Errors carry the status and Alpaca's message, never a header."""
    import requests
    url = DATA_HOST + path
    if not url.startswith(DATA_HOST + "/v2/stocks/"):
        raise MinuteDataError("refusing a request outside Alpaca's stock market-data API")
    key, secret = _credentials()
    headers = {"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret, "accept": "application/json"}
    http = session or requests
    for attempt in range(6):
        _throttle.wait()
        try:
            resp = http.get(url, params=params, headers=headers, timeout=40)
        except requests.RequestException as exc:      # network trouble: wait and retry
            if attempt == 5:
                raise MinuteDataError(f"network error talking to Alpaca's data API: {type(exc).__name__}") from None
            time.sleep(2 + 3 * attempt)
            continue
        if resp.status_code == 200:
            return resp.json()
        if resp.status_code in (429, 500, 502, 503, 504) and attempt < 5:
            time.sleep(5 + 5 * attempt)
            continue
        try:
            message = str(resp.json().get("message", ""))[:200]
        except ValueError:
            message = ""
        raise MinuteDataError(f"Alpaca data API answered HTTP {resp.status_code}: {message}")
    raise MinuteDataError("Alpaca data API kept refusing the request")


def _latest_allowed() -> datetime:
    return datetime.now(timezone.utc) - timedelta(minutes=SIP_DELAY_MINUTES)


def _regular_session(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    ny = pd.to_datetime(df["t"], utc=True).dt.tz_convert(NY)
    minutes = ny.dt.hour * 60 + ny.dt.minute
    return df[(minutes >= 9 * 60 + 30) & (minutes <= 16 * 60)].reset_index(drop=True)


def fetch(symbol: str, start: str, end: str | None = None, feed: str = "sip") -> pd.DataFrame:
    """Regular-session one-minute bars for one symbol between two dates (inclusive), raw prices."""
    import requests
    stop = pd.Timestamp(end, tz="UTC") + pd.Timedelta(days=1) if end else pd.Timestamp(_latest_allowed())
    stop = min(stop, pd.Timestamp(_latest_allowed()))
    params = {"timeframe": "1Min", "start": pd.Timestamp(start, tz="UTC").strftime("%Y-%m-%dT%H:%M:%SZ"),
              "end": stop.strftime("%Y-%m-%dT%H:%M:%SZ"), "limit": 10000, "adjustment": "raw",
              "feed": feed, "sort": "asc"}
    frames = []
    with requests.Session() as session:
        while True:
            page = _get(f"/v2/stocks/{symbol}/bars", params, session)
            bars = page.get("bars") or []
            if bars:
                frames.append(_regular_session(pd.DataFrame(bars)))
            token = page.get("next_page_token")
            if not token:
                break
            params["page_token"] = token
    if not frames:
        return pd.DataFrame(columns=COLUMNS)
    out = pd.concat(frames, ignore_index=True)
    for col in COLUMNS:
        if col not in out.columns:
            out[col] = pd.NA
    return out[COLUMNS].drop_duplicates("t").sort_values("t").reset_index(drop=True)


def _year_path(symbol: str, year: int) -> Path:
    return MINUTE_DIR / symbol / f"{year}.csv.gz"


def _read_manifest() -> dict:
    return json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}


def _record(symbol: str, year: int, df: pd.DataFrame, path: Path, feed: str, complete: bool) -> None:
    manifest = _read_manifest()
    manifest[f"{symbol}/{year}"] = {
        "rows": int(len(df)), "first": str(df["t"].iloc[0]) if len(df) else None,
        "last": str(df["t"].iloc[-1]) if len(df) else None, "complete_year": bool(complete),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "feed": feed, "adjustment": "raw",
        "source": "alpaca market-data API v2 (free plan)",
        "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "path": str(path.relative_to(config.ROOT)) if path.is_relative_to(config.ROOT) else str(path),
    }
    MANIFEST.write_text(json.dumps(manifest, indent=1, sort_keys=True))


def download(symbols: list[str], start: str = FIRST_DAY, feed: str = "sip", verbose: bool = True) -> dict:
    """Fetch every missing year for each symbol. A finished past year is never fetched twice;
    the current year is fetched again each time (its file is replaced)."""
    MINUTE_DIR.mkdir(parents=True, exist_ok=True)
    this_year = _latest_allowed().year
    done = _read_manifest()
    summary: dict[str, int] = {}
    for symbol in symbols:
        total = 0
        for year in range(pd.Timestamp(start).year, this_year + 1):
            path = _year_path(symbol, year)
            entry = done.get(f"{symbol}/{year}")
            if entry and entry.get("complete_year") and path.exists():
                total += entry["rows"]
                continue
            first = max(pd.Timestamp(start), pd.Timestamp(f"{year}-01-01")).strftime("%Y-%m-%d")
            df = fetch(symbol, first, f"{year}-12-31" if year < this_year else None, feed)
            path.parent.mkdir(parents=True, exist_ok=True)
            df.to_csv(path, index=False, compression="gzip")
            _record(symbol, year, df, path, feed, complete=year < this_year)
            total += len(df)
            if verbose:
                print(f"  {symbol} {year}: {len(df):,} bars", flush=True)
        summary[symbol] = total
    return summary


def load(symbol: str, start: str | None = None, end: str | None = None) -> pd.DataFrame:
    """Stored bars for one symbol, indexed by New York time (the start of each minute)."""
    folder = MINUTE_DIR / symbol
    files = sorted(folder.glob("*.csv.gz")) if folder.exists() else []
    lo = pd.Timestamp(start).year if start else None
    hi = pd.Timestamp(end).year if end else None
    frames = [pd.read_csv(f) for f in files
              if (lo is None or int(f.name[:4]) >= lo) and (hi is None or int(f.name[:4]) <= hi)]
    if not frames:
        raise FileNotFoundError(f"no minute bars stored for {symbol}")
    df = pd.concat(frames, ignore_index=True)
    df.index = pd.to_datetime(df.pop("t"), utc=True).dt.tz_convert(NY)
    df.index.name = "time"
    if start:
        df = df[df.index >= pd.Timestamp(start, tz=NY)]
    if end:
        df = df[df.index < pd.Timestamp(end, tz=NY) + pd.Timedelta(days=1)]
    return df


def check(symbol: str) -> dict:
    """Coverage and a comparison with the lab's daily bars (a different source, Yahoo).

    For every session: how many regular minutes have a bar (390 expected, fewer on an early
    close), and how far the minutes' own open, high, low and last price are from the daily bar.
    Prices here are raw, so the daily file's raw open/high/low/close columns are the comparison."""
    from . import store
    bars = load(symbol)
    minute_of_day = bars.index.hour * 60 + bars.index.minute
    all_days = bars.index.normalize().tz_localize(None)
    close_minute = {d: (13 * 60 if cal.is_early_close(d) else 16 * 60) for d in pd.DatetimeIndex(all_days.unique())}
    regular = bars[minute_of_day < all_days.map(close_minute).to_numpy()]   # 09:30 up to the session's close
    day = regular.index.normalize().tz_localize(None)
    grouped = regular.groupby(day)
    per_day = pd.DataFrame({"bars": grouped["c"].size(), "o": grouped["o"].first(), "h": grouped["h"].max(),
                            "l": grouped["l"].min(), "last": grouped["c"].last(), "v": grouped["v"].sum()})
    sessions = cal.sessions(per_day.index[0], per_day.index[-1])
    expected = pd.Series([210 if cal.is_early_close(s) else 390 for s in sessions], index=sessions)
    have = per_day["bars"].reindex(sessions).fillna(0)
    daily = store.load(symbol).reindex(sessions)
    rel = lambda a, b: ((a - b).abs() / b)                      # noqa: E731
    cmp = pd.DataFrame({"open": rel(per_day["o"].reindex(sessions), daily["open"]),
                        "high": rel(per_day["h"].reindex(sessions), daily["high"]),
                        "low": rel(per_day["l"].reindex(sessions), daily["low"]),
                        "close": rel(per_day["last"].reindex(sessions), daily["close"])})
    return {
        "symbol": symbol, "first": str(sessions[0].date()), "last": str(sessions[-1].date()),
        "sessions": int(len(sessions)), "sessions_with_no_bars": int((have == 0).sum()),
        "share_of_expected_minutes": float(have.sum() / expected.sum()),
        "sessions_with_all_minutes": float((have >= expected).mean()),
        "worst_sessions": {str(k.date()): int(v) for k, v in (have / expected).nsmallest(3).mul(100).round().items()},
        "median_gap_bps": {k: float(cmp[k].median() * 1e4) for k in cmp},
        "share_of_days_within_10bps": {k: float((cmp[k] <= 1e-3).mean()) for k in cmp},
        "volume_vs_daily_median": float((per_day["v"].reindex(sessions) / daily["volume"]).median()),
    }
