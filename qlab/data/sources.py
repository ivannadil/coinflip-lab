"""Download adapters. Each returns a normalised frame and never touches the cache.

Sources are free and unofficial or semi-official; see data/reference/DATA_SOURCES.md
for what each one can and cannot support. Network failures raise DataError: callers
fail closed (no data, no decisions).
"""
from __future__ import annotations

import io
import subprocess

import pandas as pd

DAILY_COLUMNS = ["open", "high", "low", "close", "adj_close", "volume", "dividend", "split"]


class DataError(RuntimeError):
    pass


def yahoo_daily(symbol: str, start: str = "1990-01-01") -> pd.DataFrame:
    """Daily bars from Yahoo via yfinance.

    open/high/low/close are split-adjusted but NOT dividend-adjusted; adj_close is
    adjusted for both. dividend is the cash amount on the ex-date.
    """
    import yfinance as yf

    try:
        df = yf.download(symbol, start=start, auto_adjust=False, actions=True, progress=False, threads=False)
    except Exception as exc:  # noqa: BLE001 - any vendor failure is a data failure
        raise DataError(f"yahoo download failed for {symbol}: {exc}") from exc
    if df is None or df.empty:
        raise DataError(f"yahoo returned no rows for {symbol}")
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df = df.rename(
        columns={
            "Open": "open", "High": "high", "Low": "low", "Close": "close", "Adj Close": "adj_close",
            "Volume": "volume", "Dividends": "dividend", "Stock Splits": "split",
        }
    )
    for col in DAILY_COLUMNS:
        if col not in df.columns:
            df[col] = 0.0
    df = df[DAILY_COLUMNS].copy()
    df.index = pd.DatetimeIndex(df.index).tz_localize(None).normalize()
    df.index.name = "date"
    df = df[~df.index.duplicated(keep="last")].sort_index()
    return df.astype(float)


def _curl(url: str, timeout: int = 60) -> str:
    """Fetch with curl (more reliable here than python-requests for FRED)."""
    try:
        out = subprocess.run(
["curl", "-sS", "-L", "--http1.1", "--max-time", str(timeout), "-H", "Accept: application/json, text/csv, */*",
             "-A", "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15", url],
            capture_output=True, text=True, check=True,
        )
    except subprocess.CalledProcessError as exc:
        raise DataError(f"download failed: {url}: {exc.stderr[:200]}") from exc
    return out.stdout


def cboe_vix() -> pd.DataFrame:
    """VIX daily OHLC from Cboe (1990 onward)."""
    text = _curl("https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv")
    if not text.startswith("DATE"):
        raise DataError("unexpected Cboe VIX payload")
    df = pd.read_csv(io.StringIO(text))
    df["date"] = pd.to_datetime(df["DATE"], format="%m/%d/%Y")
    df = df.rename(columns={"OPEN": "open", "HIGH": "high", "LOW": "low", "CLOSE": "close"})
    return df.set_index("date")[["open", "high", "low", "close"]].sort_index().astype(float)


def fred_series(series_id: str) -> pd.Series:
    """A FRED series as a float Series (missing values dropped). No key needed."""
    text = _curl(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}")
    if "observation_date" not in text[:200] and "DATE" not in text[:200]:
        raise DataError(f"unexpected FRED payload for {series_id}")
    df = pd.read_csv(io.StringIO(text))
    df.columns = ["date", "value"]
    df["date"] = pd.to_datetime(df["date"])
    s = pd.to_numeric(df.set_index("date")["value"], errors="coerce").dropna()
    s.name = series_id
    return s


def nasdaq_daily(symbol: str, start: str, end: str, assetclass: str = "etf") -> pd.DataFrame:
    """Unadjusted daily OHLC from nasdaq.com's public quote API (about ten years back).

    Used only as a second opinion on Yahoo's raw prices. Unofficial, like Yahoo.
    """
    import json

    url = (f"https://api.nasdaq.com/api/quote/{symbol}/historical?assetclass={assetclass}"
           f"&fromdate={start}&todate={end}&limit=9999")
    try:
        rows = json.loads(_curl(url))["data"]["tradesTable"]["rows"]
    except Exception as exc:  # noqa: BLE001
        raise DataError(f"nasdaq returned no usable data for {symbol}: {exc}") from exc
    if not rows:
        raise DataError(f"nasdaq returned no rows for {symbol}")
    df = pd.DataFrame(rows)
    df["date"] = pd.to_datetime(df["date"], format="%m/%d/%Y")
    for col in ("open", "high", "low", "close"):
        df[col] = pd.to_numeric(df[col].astype(str).str.replace("$", "", regex=False).str.replace(",", "", regex=False),
                                errors="coerce")
    return df.set_index("date")[["open", "high", "low", "close"]].sort_index()
