"""Measured bid-ask spreads from Alpaca's historical quotes. Data only.

The intraday cost model needs to know what crossing the spread costs. This module does not
download a quote history (that would be enormous). It takes a sample: a few sessions in every
calendar quarter, a few moments in each session, and for each moment a short window of
national-best-bid-and-offer quotes. For each window it records the time-weighted quoted spread.

Outputs (small files, kept in git as reference data):
  data/reference/spread_samples.csv      one row per symbol, session and moment
  data/reference/half_spread_bps.json    per symbol and year: half the median spread, in basis points
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from .. import cal, config
from . import minute

SAMPLES = config.REFERENCE / "spread_samples.csv"
SUMMARY = config.REFERENCE / "half_spread_bps.json"
MOMENTS = ("09:31", "10:30", "13:00", "15:30")     # New York time; 09:31 is just after the open
WINDOW_SECONDS = 10
MAX_PAGES = 4
COLUMNS = ["symbol", "date", "moment", "quotes", "spread_bps", "spread_cents", "mid", "complete"]


def sample_sessions(start: str = minute.FIRST_DAY, end: str | None = None, per_quarter: int = 2, seed: int = 7) -> list[pd.Timestamp]:
    """The same full-length sessions for every symbol: `per_quarter` drawn at random in each
    calendar quarter. Early-close days are left out so every moment in MOMENTS exists."""
    last = pd.Timestamp(end) if end else pd.Timestamp(minute._latest_allowed().date()) - pd.Timedelta(days=1)
    sessions = cal.sessions(start, last)
    sessions = sessions[[not cal.is_early_close(s) for s in sessions]]
    rng = np.random.default_rng(seed)
    picked: list[pd.Timestamp] = []
    quarters = sessions.to_period("Q")
    for q in quarters.unique():
        days = sessions[quarters == q]
        take = min(per_quarter, len(days))
        picked.extend(sorted(days[rng.choice(len(days), size=take, replace=False)]))
    return picked


def time_weighted_spread(quotes: pd.DataFrame, window_end: pd.Timestamp) -> dict | None:
    """Time-weighted quoted spread over one window. Each quote counts for as long as it was the
    best bid and offer: until the next quote, or the end of the window for the last one.
    Quotes with a missing or crossed bid and ask are dropped."""
    if quotes.empty:
        return None
    q = quotes[(quotes["ap"] > 0) & (quotes["bp"] > 0) & (quotes["ap"] >= quotes["bp"])].copy()
    if q.empty:
        return None
    t = pd.to_datetime(q["t"], utc=True, format="ISO8601")
    q = q.assign(t=t).sort_values("t")
    until = q["t"].shift(-1).fillna(window_end)
    seconds = (until - q["t"]).dt.total_seconds().clip(lower=0.0).to_numpy()
    if seconds.sum() <= 0:
        seconds = np.ones(len(q))
    mid = ((q["ap"] + q["bp"]) / 2.0).to_numpy()
    width = (q["ap"] - q["bp"]).to_numpy()
    w = seconds / seconds.sum()
    return {"quotes": int(len(q)), "spread_bps": float((width / mid * 1e4 * w).sum()),
            "spread_cents": float((width * 100.0 * w).sum()), "mid": float((mid * w).sum())}


def window(symbol: str, day: pd.Timestamp, moment: str) -> dict | None:
    """Quotes for WINDOW_SECONDS starting at `moment` (New York time) on `day`."""
    start = pd.Timestamp(f"{day.date()} {moment}", tz=minute.NY).tz_convert("UTC")
    end = start + pd.Timedelta(seconds=WINDOW_SECONDS)
    params = {"start": start.strftime("%Y-%m-%dT%H:%M:%SZ"), "end": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
              "limit": 10000, "feed": "sip", "sort": "asc"}
    frames, complete = [], True
    for page_number in range(MAX_PAGES):
        page = minute._get(f"/v2/stocks/{symbol}/quotes", params)
        rows = page.get("quotes") or []
        if rows:
            frames.append(pd.DataFrame(rows))
        token = page.get("next_page_token")
        if not token:
            break
        params["page_token"] = token
        complete = page_number + 1 < MAX_PAGES      # False when the window was cut at MAX_PAGES
    if not frames:
        return None
    quotes = pd.concat(frames, ignore_index=True)
    last_seen = pd.to_datetime(quotes["t"], utc=True, format="ISO8601").max()
    out = time_weighted_spread(quotes, end if complete else last_seen)
    if out is not None:
        out["complete"] = bool(complete)
    return out


def measure(symbols: list[str], per_quarter: int = 2, verbose: bool = True) -> pd.DataFrame:
    """Sample spreads for each symbol and append to the samples file. Windows already in the
    file are skipped, so an interrupted run can simply be started again."""
    done = pd.read_csv(SAMPLES) if SAMPLES.exists() else pd.DataFrame(columns=COLUMNS)
    have = set(zip(done["symbol"], done["date"], done["moment"]))
    sessions = sample_sessions(per_quarter=per_quarter)
    rows: list[dict] = []

    def flush() -> pd.DataFrame:
        nonlocal done, rows
        if rows:
            done = pd.concat([done, pd.DataFrame(rows)[COLUMNS]], ignore_index=True)
            done.to_csv(SAMPLES, index=False)
            rows = []
        return done

    for symbol in symbols:
        first = _first_stored_day(symbol)
        n = 0
        for day in sessions:
            if first is not None and day < first:
                continue
            for moment in MOMENTS:
                key = (symbol, str(day.date()), moment)
                if key in have:
                    continue
                res = window(symbol, day, moment)
                rows.append({"symbol": symbol, "date": key[1], "moment": moment,
                             **(res or {"quotes": 0, "spread_bps": np.nan, "spread_cents": np.nan, "mid": np.nan, "complete": True})})
                n += 1
        flush()
        if verbose:
            print(f"  {symbol}: {n} new windows", flush=True)
    return flush()


def _first_stored_day(symbol: str) -> pd.Timestamp | None:
    try:
        from . import store
        return pd.Timestamp(store.load(symbol).index[0])
    except Exception:  # noqa: BLE001 - a symbol with no daily file is sampled from the first day
        return None


def summarise() -> dict:
    """Per symbol and year: half the median time-weighted spread, in basis points, over every
    sampled window of that year (all moments together), plus the same for 09:31 alone."""
    df = pd.read_csv(SAMPLES).dropna(subset=["spread_bps"])
    df["year"] = pd.to_datetime(df["date"]).dt.year
    out: dict = {}
    for symbol, g in df.groupby("symbol"):
        by_year = g.groupby("year")["spread_bps"].median() / 2.0
        at_open = g[g["moment"] == "09:31"].groupby("year")["spread_bps"].median() / 2.0
        out[symbol] = {"half_spread_bps": {int(y): round(float(v), 4) for y, v in by_year.items()},
                       "half_spread_bps_at_open": {int(y): round(float(v), 4) for y, v in at_open.items()},
                       "windows": int(len(g))}
    SUMMARY.write_text(json.dumps({"note": "half the median time-weighted quoted spread in sampled 10-second windows; "
                                           "source: Alpaca historical quotes (all-exchange feed); see qlab/data/quotes.py",
                                   "moments_new_york": list(MOMENTS), "symbols": out}, indent=1, sort_keys=True))
    return out
