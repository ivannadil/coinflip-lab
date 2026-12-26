"""Stocks for league 4, the stock scanner (docs/STOCK-SCANNER-PLAN.md). Data only: nothing here can send an order.

The owner's decision (2026-11-29): "Let's do the top 200 only." So the lab keeps, for each month, the 200 S&P 500
members that traded the most dollars, chosen with data from before that month only, and downloads one-minute bars
for them. Everything is point in time: a stock that later left the index, was bought or failed is in the list for
the months it qualified.

Sources
- Member list: github.com/fja05680/sp500 (MIT licence), file "S&P 500 Historical Components & Changes (Updated).csv",
  saved as data/reference/sp500/components.csv (provenance in data/reference/sp500/README.md). One row per date on
  which membership changed, listing every member that day. Its maintainer: "The ticker names are correct on any
  day you pick from the csv file." The last row is 2026-08-18; later dates use that row.
- Bars: Alpaca's market-data API v2, free plan, all-exchange feed ("sip"), through qlab.data.minute._get (the keys
  are read by code only and never printed).

Identity. A ticker can name two companies at different times (DOW, SNDK), and a company keeps its history across a
rename (FB to META). Each membership spell (a run of consecutive list rows that contain the ticker) is a separate
key: the ticker itself for the spell that is still running at the list's last row, "<TICKER>_<YYYYMMDD>" for a spell
that ended, where the date is the last calendar day of the spell. Bars for an ended spell are asked for with
`asof` = that date, so Alpaca returns the company the ticker named then.

Storage (data/cache is not in git)
  data/cache/stocks/daily/<KEY>.csv.gz      t,o,h,l,c,v,n,vw (raw) + c_split, c_div (closes adjusted for splits
                                            only and for dividends only), 2016-01-04 (where Alpaca starts) to END
  data/cache/stocks/minute/<KEY>/<YEAR>.csv.gz   as qlab.data.minute (regular session, raw prices)
  data/cache/stocks/manifest.json           rows, first/last bar, sha256, asof, retrieval time for every file
  data/reference/sp500/top200.csv           month, rank, key, ticker, median dollar volume (kept in git)
  data/reference/sp500/gaps.json            keys with no bars, or with fewer bars than their spell has sessions
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from .. import cal, config
from . import minute

REF = config.REFERENCE / "sp500"
COMPONENTS = REF / "components.csv"
TOP_FILE = REF / "top200.csv"
GAPS_FILE = REF / "gaps.json"
ROOT = config.CACHE / "stocks"
DAILY_DIR = ROOT / "daily"
MINUTE_DIR = ROOT / "minute"
MANIFEST = ROOT / "manifest.json"

DAILY_FROM = "2016-01-01"        # Alpaca's history starts on the first session of 2016 (checked 2026-11-29)
FIRST_MONTH = "2016-04"          # the first month with LOOKBACK sessions behind it
END = "2026-11-27"               # the last full session before this download (Friday after Thanksgiving)
TOP = 200
LOOKBACK = 60                    # sessions of dollar volume behind each month's ranking
MIN_DAYS = 40                    # a member needs bars on this many of them to be ranked
LEAD_DAYS = 92                   # minute bars start this many days before a key's first ranked month
COLUMNS = minute.COLUMNS

_KEY = re.compile(r"[A-Z][A-Z0-9.\-]{0,9}(_[12][0-9]{7})?")


class StockDataError(RuntimeError):
    pass


def _key(key: str) -> str:
    if not isinstance(key, str) or not _KEY.fullmatch(key):
        raise StockDataError(f"not a stock key: {key!r}")
    return key


def components(path: Path | None = None) -> pd.DataFrame:
    """The member list: one row per change date with the set of tickers that day. `path`: another copy of the source's
    list, to compare (qlab.stockbot.members)."""
    df = pd.read_csv(COMPONENTS if path is None else path, parse_dates=["date"])
    df["members"] = df["tickers"].str.split(",").map(lambda xs: frozenset(x.strip() for x in xs if x.strip()))
    return df[["date", "members"]].sort_values("date").reset_index(drop=True)


def spells(since: str = "2016-01-01") -> pd.DataFrame:
    """Every membership spell that overlaps [since, END]: key, ticker, start, end (exclusive; NaT if running), asof."""
    rows = components()
    dates = list(rows["date"])
    out = []
    tickers = sorted(set().union(*rows["members"]))
    for t in tickers:
        inside = [t in m for m in rows["members"]]
        i = 0
        while i < len(inside):
            if not inside[i]:
                i += 1
                continue
            j = i
            while j + 1 < len(inside) and inside[j + 1]:
                j += 1
            start = dates[i]
            end = dates[j + 1] if j + 1 < len(inside) else pd.NaT
            i = j + 1
            if pd.notna(end) and end <= pd.Timestamp(since):
                continue
            last_day = (end - pd.Timedelta(days=1)) if pd.notna(end) else pd.NaT
            key = t if pd.isna(end) else f"{t}_{last_day:%Y%m%d}"
            out.append({"key": _key(key), "ticker": t, "start": start, "end": end,
                        "asof": None if pd.isna(end) else f"{last_day:%Y-%m-%d}"})
    df = pd.DataFrame(out).sort_values(["ticker", "start"]).reset_index(drop=True)
    if df["key"].duplicated().any():
        raise StockDataError(f"duplicate keys: {sorted(df.loc[df['key'].duplicated(), 'key'])}")
    return df


def members_on(day: pd.Timestamp, table: pd.DataFrame | None = None) -> list[str]:
    """Keys that were members on `day` (a spell covers start <= day < end)."""
    t = spells() if table is None else table
    day = pd.Timestamp(day)
    live = (t["start"] <= day) & (t["end"].isna() | (t["end"] > day))
    return list(t.loc[live, "key"])


# ---------------------------------------------------------------- downloading

def _bars(ticker: str, asof: str | None, timeframe: str, start: str, end: str, adjustment: str, session=None) -> pd.DataFrame:
    params = {"timeframe": timeframe, "start": pd.Timestamp(start, tz="UTC").strftime("%Y-%m-%dT%H:%M:%SZ"),
              "end": (pd.Timestamp(end, tz="UTC") + pd.Timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
              "limit": 10000, "adjustment": adjustment, "feed": "sip", "sort": "asc"}
    if isinstance(asof, str) and asof:          # None or NaN: Alpaca's default mapping (today)
        params["asof"] = asof
    frames = []
    while True:
        page = minute._get(f"/v2/stocks/{minute._symbol(ticker)}/bars", params, session)
        bars = page.get("bars") or []
        if bars:
            frames.append(pd.DataFrame(bars))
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


def _manifest() -> dict:
    return json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}


def _note(name: str, entry: dict) -> None:
    m = _manifest()
    m[name] = entry
    scratch = MANIFEST.with_suffix(".json.tmp")
    scratch.write_text(json.dumps(m, indent=1, sort_keys=True))
    os.replace(scratch, MANIFEST)


def _write(df: pd.DataFrame, path: Path, name: str, extra: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, compression={"method": "gzip", "mtime": 0})
    _note(name, {"rows": int(len(df)), "first": str(df["t"].iloc[0]) if len(df) else None,
                 "last": str(df["t"].iloc[-1]) if len(df) else None,
                 "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "feed": "sip",
                 "source": "alpaca market-data API v2 (free plan)",
                 "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                 "path": str(path.relative_to(config.ROOT)), **extra})


def _guard() -> None:
    if minute._market_open_now():
        raise StockDataError("the market is open: bars are downloaded only when it is closed")


def download_daily(table: pd.DataFrame | None = None, verbose: bool = True) -> dict:
    """Daily bars (raw, split-adjusted close, dividend-adjusted close) for every spell. Skips keys already stored."""
    import requests
    _guard()
    t = spells() if table is None else table
    done = _manifest()
    empty = []
    sessions = cal.sessions(DAILY_FROM, END)
    with requests.Session() as session:
        for n, row in enumerate(t.itertuples(), 1):
            path = DAILY_DIR / f"{row.key}.csv.gz"
            if f"daily/{row.key}" in done and path.exists():
                continue
            # The list sometimes names a spell by the ticker it had at its end (AABA for Yahoo before 2017-06-19), so
            # each spell tries up to three mapping dates (its last day, the day it ended, today's mapping) and keeps
            # the one whose bars cover the most of the spell's sessions.
            asof0 = row.asof if isinstance(row.asof, str) else None
            tries = [asof0] if asof0 is None else [asof0, f"{row.end:%Y-%m-%d}", None]
            spell_days = sessions[(sessions >= row.start) & ((sessions < row.end) if pd.notna(row.end) else True)]
            raw, used, error, best = pd.DataFrame(columns=COLUMNS), None, None, -1.0
            for asof in tries:
                try:
                    got = _bars(row.ticker, asof, "1Day", DAILY_FROM, END, "raw", session)
                except minute.MinuteDataError as exc:
                    error = str(exc)[:160]
                    continue
                days = pd.to_datetime(got["t"], utc=True, format="ISO8601").dt.tz_convert(minute.NY).dt.normalize().dt.tz_localize(None) if len(got) else pd.DatetimeIndex([])
                cover = float(pd.DatetimeIndex(days).isin(spell_days).sum() / max(len(spell_days), 1))
                if cover > best:
                    raw, used, best = got, asof, cover
                if best >= 0.95:
                    break
            if len(raw) == 0:
                empty.append({"key": row.key, "error": error or "no bars under any mapping date"})
                if verbose:
                    print(f"  daily {row.key}: no bars ({error or 'empty'})", flush=True)
                continue
            spl = _bars(row.ticker, used, "1Day", DAILY_FROM, END, "split", session)
            div = _bars(row.ticker, used, "1Day", DAILY_FROM, END, "dividend", session)
            out = raw.merge(spl[["t", "c"]].rename(columns={"c": "c_split"}), on="t", how="left") \
                     .merge(div[["t", "c"]].rename(columns={"c": "c_div"}), on="t", how="left")
            _write(out, path, f"daily/{row.key}", {"ticker": row.ticker, "asof": used, "asof_tried": tries,
                                                   "spell_coverage": round(best, 4), "adjustment": "raw+split+dividend"})
            if best < 0.95:
                empty.append({"key": row.key, "error": f"bars cover {best:.0%} of the spell's sessions since {DAILY_FROM}"})
            if len(out) == 0:
                empty.append({"key": row.key, "error": "no bars"})
            if verbose and (n % 25 == 0 or len(out) == 0):
                print(f"  daily {n}/{len(t)} {row.key}: {len(out)} bars", flush=True)
    return {"spells": int(len(t)), "empty": empty}


def load_daily(key: str) -> pd.DataFrame:
    """Daily bars for one key, indexed by New York session date."""
    df = pd.read_csv(DAILY_DIR / f"{_key(key)}.csv.gz")
    if df.empty:
        return df
    df.index = pd.to_datetime(df.pop("t"), utc=True, format="ISO8601").dt.tz_convert(minute.NY).dt.normalize().dt.tz_localize(None)
    df.index.name = "date"
    return df[~df.index.duplicated(keep="last")]


def rank(table: pd.DataFrame | None = None, verbose: bool = True) -> pd.DataFrame:
    """The TOP members by median dollar volume (raw close x shares) over the LOOKBACK sessions before each month's
    first session, among keys that were members on that session and have bars on at least MIN_DAYS of them."""
    t = spells() if table is None else table
    sessions = cal.sessions(DAILY_FROM, END)
    dv = {}
    for key in t["key"]:
        path = DAILY_DIR / f"{key}.csv.gz"
        if not path.exists():
            continue
        d = load_daily(key)
        if len(d):
            dv[key] = (d["c"] * d["v"]).reindex(sessions)
    panel = pd.DataFrame(dv)
    months = pd.period_range(FIRST_MONTH, pd.Timestamp(END).strftime("%Y-%m"), freq="M")
    ticker_of = dict(zip(t["key"], t["ticker"]))
    rows = []
    for m in months:
        in_month = sessions[(sessions >= m.start_time) & (sessions <= m.end_time)]
        if len(in_month) == 0:
            continue
        first = in_month[0]
        pos = sessions.get_loc(first)
        window = panel.iloc[max(0, pos - LOOKBACK):pos]
        live = [k for k in members_on(first, t) if k in panel.columns]
        counts = window[live].notna().sum()
        med = window[live].median()
        ok = med[(counts >= MIN_DAYS) & med.notna()].sort_values(ascending=False, kind="mergesort")
        for r, (k, v) in enumerate(ok.head(TOP).items(), 1):
            rows.append({"month": str(m), "first_session": f"{first:%Y-%m-%d}", "rank": r, "key": k,
                         "ticker": ticker_of[k], "median_dollar_volume": round(float(v))})
        if verbose and m.month == 1:
            print(f"  {m}: {len(live)} members, {len(ok)} ranked, cut-off ${ok.iloc[min(TOP, len(ok)) - 1] / 1e6:,.0f}M a day", flush=True)
    top = pd.DataFrame(rows)
    TOP_FILE.parent.mkdir(parents=True, exist_ok=True)
    top.to_csv(TOP_FILE, index=False)
    return top


def top200() -> pd.DataFrame:
    return pd.read_csv(TOP_FILE)


def minute_plan(top: pd.DataFrame | None = None, table: pd.DataFrame | None = None) -> pd.DataFrame:
    """Key, ticker, asof and the calendar years of minute bars each key needs: from LEAD_DAYS before its first
    ranked month to the end of its last ranked month (every year in between, so a key that leaves and returns
    keeps one continuous history). `table`: the membership spells, spells() unless given."""
    top = top200() if top is None else top
    t = (spells() if table is None else table).set_index("key")
    used = _manifest()
    out = []
    for key, g in top.groupby("key"):
        first = pd.Timestamp(g["first_session"].min()) - pd.Timedelta(days=LEAD_DAYS)
        last = pd.Period(g["month"].max(), freq="M").end_time
        y0, y1 = max(first.year, 2016), min(last.year, pd.Timestamp(END).year)
        asof = used.get(f"daily/{key}", {}).get("asof", t.loc[key, "asof"])     # the mapping date that worked for daily bars
        out.append({"key": key, "ticker": t.loc[key, "ticker"], "asof": asof,
                    "years": list(range(y0, y1 + 1)), "months_ranked": int(g["month"].nunique())})
    return pd.DataFrame(out).sort_values("key").reset_index(drop=True)


def download_minute(plan: pd.DataFrame | None = None, verbose: bool = True) -> dict:
    """One-minute bars for every key and year in the plan. A stored year is never fetched twice."""
    import requests
    _guard()
    plan = minute_plan() if plan is None else plan
    done = _manifest()
    refused, total_rows, fetched = [], 0, 0
    jobs = [(r.key, r.ticker, r.asof, y) for r in plan.itertuples() for y in r.years]
    with requests.Session() as session:
        for n, (key, ticker, asof, year) in enumerate(jobs, 1):
            name = f"minute/{key}/{year}"
            path = MINUTE_DIR / key / f"{year}.csv.gz"
            if name in done and path.exists():
                total_rows += done[name]["rows"]
                continue
            start, end = f"{year}-01-01", min(f"{year}-12-31", END)
            try:
                df = _bars(ticker, asof, "1Min", start, end, "raw", session)
            except minute.MinuteDataError as exc:
                refused.append({"key": key, "year": year, "error": str(exc)[:160]})
                if verbose:
                    print(f"  minute {key} {year}: refused ({exc})", flush=True)
                continue
            df = minute._regular_session(df)
            _write(df, path, name, {"ticker": ticker, "asof": asof, "adjustment": "raw", "year": year})
            total_rows += len(df)
            fetched += 1
            if verbose:
                print(f"  minute {n}/{len(jobs)} {key} {year}: {len(df):,} bars", flush=True)
    return {"jobs": len(jobs), "fetched": fetched, "rows": total_rows, "refused": refused}


def load_minute(key: str, start: str | None = None, end: str | None = None) -> pd.DataFrame:
    """Stored minute bars for one key, indexed by New York time (start of each minute)."""
    folder = MINUTE_DIR / _key(key)
    files = sorted(folder.glob("*.csv.gz")) if folder.exists() else []
    lo = pd.Timestamp(start).year if start else None
    hi = pd.Timestamp(end).year if end else None
    frames = [pd.read_csv(f) for f in files
              if (lo is None or int(f.name[:4]) >= lo) and (hi is None or int(f.name[:4]) <= hi)]
    if not frames:
        raise FileNotFoundError(f"no minute bars stored for {key}")
    df = pd.concat(frames, ignore_index=True)
    df.index = pd.to_datetime(df.pop("t"), utc=True, format="ISO8601").dt.tz_convert(minute.NY)
    df.index.name = "time"
    if start:
        df = df[df.index >= pd.Timestamp(start, tz=minute.NY)]
    if end:
        df = df[df.index < pd.Timestamp(end, tz=minute.NY) + pd.Timedelta(days=1)]
    return df


def gaps(top: pd.DataFrame | None = None) -> dict:
    """For every ranked month of every key: sessions in the month with no daily bar while the key was a member.
    Also lists members never ranked because they had no bars at all (a survivorship hole the report must show)."""
    top = top200() if top is None else top
    t = spells()
    sessions = cal.sessions(FIRST_MONTH + "-01", END)
    no_bars = []
    for row in t.itertuples():
        path = DAILY_DIR / f"{row.key}.csv.gz"
        live = sessions[(sessions >= row.start) & ((sessions < row.end) if pd.notna(row.end) else True)]
        if len(live) == 0:
            continue
        have = load_daily(row.key).index if path.exists() else pd.DatetimeIndex([])
        missing = live.difference(have)
        if len(missing) > 0.1 * len(live):
            no_bars.append({"key": row.key, "member_sessions": int(len(live)), "sessions_without_bars": int(len(missing)),
                            "first_missing": f"{missing[0]:%Y-%m-%d}", "last_missing": f"{missing[-1]:%Y-%m-%d}"})
    out = {"members_mostly_without_daily_bars": no_bars, "checked": int(len(t)),
           "ranked_keys": int(top["key"].nunique()) if len(top) else 0}
    GAPS_FILE.write_text(json.dumps(out, indent=1))
    return out


def run_all(verbose: bool = True) -> dict:
    """The whole approved download, in order: daily bars, the monthly top 200, the gap report, minute bars."""
    table = spells()
    if verbose:
        print(f"{len(table)} membership spells overlap 2016 to {END}", flush=True)
    d = download_daily(table, verbose)
    top = rank(table, verbose)
    g = gaps(top)
    plan = minute_plan(top)
    if verbose:
        print(f"top {TOP}: {top['key'].nunique()} keys ever ranked; {sum(len(y) for y in plan['years'])} key-years of "
              f"minute bars to fetch; {len(g['members_mostly_without_daily_bars'])} members mostly without daily bars", flush=True)
    m = download_minute(plan, verbose)
    return {"daily": d, "gaps": g, "minute": m}


# ---------------------------------------------------------------- after the minute bars

ALL_DIR = ROOT / "daily_all"
ALL_MANIFEST = ROOT / "manifest_all.json"
SPREAD_SAMPLES = REF / "spread_samples_stocks.csv"
SPREAD_SUMMARY = REF / "half_spread_bps_stocks.json"


def download_all_adjusted(verbose: bool = True) -> dict:
    """Closes adjusted for splits, dividends AND spin-offs (Alpaca's adjustment "all") for every key with a daily
    file. Comparing them with the split and dividend closes finds spin-off days, which would otherwise look like a
    fall in the parent's price. Same mapping date as the daily file. Stored apart, with its own manifest."""
    import requests
    _guard()
    done = json.loads(ALL_MANIFEST.read_text()) if ALL_MANIFEST.exists() else {}
    daily = _manifest()
    keys = sorted(k.split("/", 1)[1] for k in daily if k.startswith("daily/"))
    with requests.Session() as session:
        for n, key in enumerate(keys, 1):
            path = ALL_DIR / f"{key}.csv.gz"
            if key in done and path.exists():
                continue
            entry = daily[f"daily/{key}"]
            got = _bars(entry["ticker"], entry.get("asof"), "1Day", DAILY_FROM, END, "all", session)[["t", "c"]]
            path.parent.mkdir(parents=True, exist_ok=True)
            got.rename(columns={"c": "c_all"}).to_csv(path, index=False, compression={"method": "gzip", "mtime": 0})
            done[key] = {"rows": int(len(got)), "asof": entry.get("asof"),
                         "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                         "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            if n % 50 == 0:
                ALL_MANIFEST.write_text(json.dumps(done, indent=1, sort_keys=True))
                if verbose:
                    print(f"  adjusted-all {n}/{len(keys)}", flush=True)
    ALL_MANIFEST.write_text(json.dumps(done, indent=1, sort_keys=True))
    return {"keys": len(keys)}


def sample_spreads(first_year: int = 2016, last_year: int = 2026, per_year: int = 2,
                   moments: tuple[str, ...] = ("09:31", "10:30", "15:30"), seed: int = 7, verbose: bool = True,
                   top: pd.DataFrame | None = None, samples: Path | None = None) -> pd.DataFrame:
    """Measured quoted spreads for the stocks, the way qlab.data.quotes does it for the funds, but smaller: `per_year`
    full sessions a year drawn at random (seed 7), and on each of them every key in that month's top 200, at each
    moment (New York time), a 10-second window of national best bids and offers. Appends to the samples file and
    skips windows already there, so an interrupted run can be started again. `top` and `samples` (default: the top
    200 and SPREAD_SAMPLES) let another ranked band, such as E001's ranks 201 to 400, keep its own file; the days
    drawn depend only on the seed, so both bands are sampled on the same days."""
    from . import quotes
    _guard()
    top = top200() if top is None else top
    SPREAD_SAMPLES_ = SPREAD_SAMPLES if samples is None else Path(samples)
    rng = np.random.default_rng(seed)
    have = pd.read_csv(SPREAD_SAMPLES_) if SPREAD_SAMPLES_.exists() else pd.DataFrame(columns=["key"] + quotes.COLUMNS)
    seen = set(zip(have["key"], have["date"], have["moment"]))
    asof_of = {k.split("/", 1)[1]: v.get("asof") for k, v in _manifest().items() if k.startswith("daily/")}
    rows = []
    for year in range(first_year, last_year + 1):
        sess = cal.sessions(f"{year}-01-01", min(f"{year}-12-31", END))
        sess = sess[[not cal.is_early_close(s) for s in sess] & (sess >= pd.Timestamp(FIRST_MONTH + "-01"))]
        if len(sess) == 0:
            continue
        days = sorted(sess[rng.choice(len(sess), size=min(per_year, len(sess)), replace=False)])
        for day in days:
            keys = top.loc[top["month"] == f"{day:%Y-%m}", "key"]
            ticker_of = dict(zip(top["key"], top["ticker"]))
            for key in keys:
                for moment in moments:
                    if (key, f"{day:%Y-%m-%d}", moment) in seen:
                        continue
                    res = _quote_window(ticker_of[key], asof_of.get(key), day, moment)
                    rows.append({"key": key, "symbol": ticker_of[key], "date": f"{day:%Y-%m-%d}", "moment": moment,
                                 **(res or {"quotes": 0, "spread_bps": np.nan, "spread_cents": np.nan, "mid": np.nan, "complete": True})})
            out = pd.concat([have, pd.DataFrame(rows)], ignore_index=True) if rows else have
            out.to_csv(SPREAD_SAMPLES_, index=False)
            if verbose:
                print(f"  spreads {day:%Y-%m-%d}: {len(keys)} keys", flush=True)
    return pd.read_csv(SPREAD_SAMPLES_)


def _quote_window(ticker: str, asof: str | None, day: pd.Timestamp, moment: str, seconds: int | None = None) -> dict | None:
    from . import quotes
    start = pd.Timestamp(f"{day.date()} {moment}", tz=minute.NY).tz_convert("UTC")
    end = start + pd.Timedelta(seconds=quotes.WINDOW_SECONDS if seconds is None else seconds)
    params = {"start": start.strftime("%Y-%m-%dT%H:%M:%SZ"), "end": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
              "limit": 10000, "feed": "sip", "sort": "asc"}
    if isinstance(asof, str) and asof:
        params["asof"] = asof
    frames, complete = [], True
    for page_number in range(quotes.MAX_PAGES):
        try:
            page = minute._get(f"/v2/stocks/{minute._symbol(ticker)}/quotes", params)
        except minute.MinuteDataError:
            return None
        if page.get("quotes"):
            frames.append(pd.DataFrame(page["quotes"]))
        token = page.get("next_page_token")
        if not token:
            break
        params["page_token"] = token
        complete = page_number + 1 < quotes.MAX_PAGES
    if not frames:
        return None
    q = pd.concat(frames, ignore_index=True)
    last_seen = pd.to_datetime(q["t"], utc=True, format="ISO8601").max()
    res = quotes.time_weighted_spread(q, end if complete else last_seen)
    if res is not None:
        res["complete"] = bool(complete)
    return res


def summarise_spreads(samples: Path | None = None, summary: Path | None = None) -> dict:
    """Per key and year: half the median sampled spread in basis points, overall and at 09:31. `samples` and `summary`
    default to the top 200's files."""
    df = pd.read_csv(SPREAD_SAMPLES if samples is None else samples).dropna(subset=["spread_bps"])
    df["year"] = pd.to_datetime(df["date"]).dt.year
    out = {}
    for key, g in df.groupby("key"):
        rest = g[g["moment"] != "09:31"].groupby("year")["spread_bps"].median() / 2.0
        at_open = g[g["moment"] == "09:31"].groupby("year")["spread_bps"].median() / 2.0
        out[key] = {"rest": {int(y): round(float(v), 4) for y, v in rest.items()},
                    "open": {int(y): round(float(v), 4) for y, v in at_open.items()}, "windows": int(len(g))}
    (SPREAD_SUMMARY if summary is None else Path(summary)).write_text(json.dumps({"note": "half the median time-weighted quoted spread in 10-second windows; "
                                                  "Alpaca historical quotes (all-exchange feed); qlab/data/stocks.py",
                                          "keys": out}, indent=1, sort_keys=True))
    return out


# ---------------------------------------------------------------- 15-minute bars (the panel's source)

BARS15_DIR = ROOT / "bars15"
MANIFEST15 = ROOT / "manifest15.json"


def download_bars15(plan: pd.DataFrame | None = None, verbose: bool = True, first_year: int = 2016,
                    last_year: int = 2026) -> dict:
    """Alpaca's own 15-minute bars for every key and year in the minute plan, regular session only (bars that
    start from 09:30 up to, not including, 16:00 New York time). They equal the one-minute bars added up (checked on
    AAPL, 2026-11-29) and are about thirty times smaller, so league 4's 15- and 30-minute panels are built from them
    while the one-minute history finishes downloading. A stored year is never fetched twice."""
    import requests
    _guard()
    plan = minute_plan() if plan is None else plan
    done = json.loads(MANIFEST15.read_text()) if MANIFEST15.exists() else {}
    # year by year, so the earliest stretches (league 4's round 1, then round 2) are complete first
    jobs = sorted(((r.key, r.ticker, r.asof, y) for r in plan.itertuples() for y in r.years if first_year <= y <= last_year),
                  key=lambda j: (j[3], j[0]))
    refused = []
    with requests.Session() as session:
        for n, (key, ticker, asof, year) in enumerate(jobs, 1):
            name = f"{key}/{year}"
            path = BARS15_DIR / key / f"{year}.csv.gz"
            if name in done and path.exists():
                continue
            try:
                df = _bars(ticker, asof, "15Min", f"{year}-01-01", min(f"{year}-12-31", END), "raw", session)
            except minute.MinuteDataError as exc:
                refused.append({"key": key, "year": year, "error": str(exc)[:160]})
                continue
            if len(df):
                ny = pd.to_datetime(df["t"], utc=True, format="ISO8601").dt.tz_convert(minute.NY)
                mins = ny.dt.hour * 60 + ny.dt.minute
                df = df[(mins >= 570) & (mins < 960)].reset_index(drop=True)
            path.parent.mkdir(parents=True, exist_ok=True)
            # the record goes in just before the file takes its name: a run stopped at any point leaves either both, or
            # no file, which is simply fetched again. (A file without its record was never fetched again and the panel
            # did not see it: D09 would have stopped buying until someone repaired it by hand.)
            scratch = path.with_name(f".{path.name}.{os.getpid()}.tmp")
            try:
                df.to_csv(scratch, index=False, compression={"method": "gzip", "mtime": 0})
                done[name] = {"rows": int(len(df)), "asof": asof if isinstance(asof, str) else None,
                              "sha256": hashlib.sha256(scratch.read_bytes()).hexdigest(), "feed": "sip",
                              "adjustment": "raw", "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
                _write_record15(done)
                os.replace(scratch, path)
            finally:
                scratch.unlink(missing_ok=True)
            if verbose and (n % 25 == 0 or n == len(jobs)):
                print(f"  15-minute {n}/{len(jobs)} {key} {year}: {len(df)} bars", flush=True)
    return {"jobs": len(jobs), "refused": refused}


def _write_record15(done: dict) -> None:
    """manifest15.json, whole or not at all."""
    scratch = MANIFEST15.with_name(f".{MANIFEST15.name}.{os.getpid()}.tmp")
    scratch.write_text(json.dumps(done, indent=1, sort_keys=True))
    os.replace(scratch, MANIFEST15)


def load_bars15(key: str, start: str | None = None, end: str | None = None) -> pd.DataFrame:
    """Stored 15-minute bars for one key, indexed by New York time (start of each bar)."""
    folder = BARS15_DIR / _key(key)
    files = sorted(folder.glob("*.csv.gz")) if folder.exists() else []
    lo = pd.Timestamp(start).year if start else None
    hi = pd.Timestamp(end).year if end else None
    frames = [pd.read_csv(f) for f in files
              if (lo is None or int(f.name[:4]) >= lo) and (hi is None or int(f.name[:4]) <= hi)]
    if not frames:
        raise FileNotFoundError(f"no 15-minute bars stored for {key}")
    df = pd.concat(frames, ignore_index=True)
    df.index = pd.to_datetime(df.pop("t"), utc=True, format="ISO8601").dt.tz_convert(minute.NY)
    df.index.name = "time"
    if start:
        df = df[df.index >= pd.Timestamp(start, tz=minute.NY)]
    if end:
        df = df[df.index < pd.Timestamp(end, tz=minute.NY) + pd.Timedelta(days=1)]
    return df


# ---------------------------------------------------------------- what an opening-auction order costs

AUCTION_SAMPLES = REF / "open_auction_samples_stocks.csv"
AUCTION_SUMMARY = REF / "open_auction_bps_stocks.json"
AUCTION_MOMENT = "09:30:00"          # the reference midquote: the first second of quotes after the bell
AUCTION_SECONDS = 1                  # chosen 2026-11-29 as the shortest window (1, 2 or 5 s) with a valid quote for at
                                     # least 95% of keys on a pilot session (2018-03-22, 40 keys: 95% for all three);
                                     # the shortest window mixes in the least price movement after the open


def sample_open_auction(first_year: int = 2016, last_year: int = 2021, verbose: bool = True) -> pd.DataFrame:
    """How far the official open lies from the market's own price just after it (the owner's "Yes, both", 2026-11-29).

    On the sessions of the stock spread sample (spread_samples_stocks.csv), for every key in that month's top 200: the
    official open (the daily bar's open, the price an opening-auction order gets) and the time-weighted midquote over
    the first second after 09:30:00 New York time. The effective half-spread |open - mid| / mid, in basis points, is the
    price an auction order pays against the market's own price moments later, whichever side it is on. Appends to the
    samples file and skips rows already there."""
    from . import quotes
    _guard()
    top = top200()
    spread = pd.read_csv(SPREAD_SAMPLES)
    days = sorted(d for d in spread["date"].unique() if first_year <= int(d[:4]) <= last_year)
    have = pd.read_csv(AUCTION_SAMPLES) if AUCTION_SAMPLES.exists() else pd.DataFrame(
        columns=["key", "symbol", "date", "open", "mid", "quotes", "eff_half_spread_bps", "complete"])
    seen = set(zip(have["key"], have["date"]))
    asof_of = {k.split("/", 1)[1]: v.get("asof") for k, v in _manifest().items() if k.startswith("daily/")}
    ticker_of = dict(zip(top["key"], top["ticker"]))
    rows = []
    for day in days:
        keys = top.loc[top["month"] == day[:7], "key"]
        for key in keys:
            if (key, day) in seen:
                continue
            try:
                o = float(load_daily(key)["o"].get(pd.Timestamp(day), np.nan))
            except FileNotFoundError:
                o = np.nan
            res = (_quote_window(ticker_of[key], asof_of.get(key), pd.Timestamp(day), AUCTION_MOMENT, AUCTION_SECONDS)
                   if np.isfinite(o) and o > 0 else None)
            mid = res["mid"] if res else np.nan
            rows.append({"key": key, "symbol": ticker_of[key], "date": day, "open": o, "mid": mid,
                         "quotes": res["quotes"] if res else 0,
                         "eff_half_spread_bps": abs(o - mid) / mid * 1e4 if res and mid > 0 else np.nan,
                         "complete": res["complete"] if res else True})
        out = pd.concat([have, pd.DataFrame(rows)], ignore_index=True) if rows else have
        out.to_csv(AUCTION_SAMPLES, index=False)
        if verbose:
            print(f"  opening auction {day}: {len(keys)} keys", flush=True)
    return pd.read_csv(AUCTION_SAMPLES)


def summarise_open_auction() -> dict:
    """Per key and year: the median effective half-spread of the official open, in basis points."""
    df = pd.read_csv(AUCTION_SAMPLES).dropna(subset=["eff_half_spread_bps"])
    df["year"] = df["date"].str[:4].astype(int)
    out = {}
    for key, g in df.groupby("key"):
        by = g.groupby("year")["eff_half_spread_bps"].median()
        out[key] = {"auction": {int(y): round(float(v), 4) for y, v in by.items()}, "samples": int(len(g))}
    AUCTION_SUMMARY.write_text(json.dumps({"note": "median |official open - midquote 09:30:00-09:30:01| / midquote, basis "
                                                   "points; sessions of the stock spread sample; qlab/data/stocks.py",
                                           "keys": out}, indent=1, sort_keys=True))
    return out
