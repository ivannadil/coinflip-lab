"""The universe for months the research table does not have (docs/STOCK-BOT.md section 3): the month's top 200
members by median dollar volume over the 60 sessions before the month, exactly as qlab.data.stocks.rank does, from
the research daily files and the bot's cache. The members are the live ones (qlab.stockbot.members). Stored in
var/stockbot/top200_live.csv."""
from __future__ import annotations

import os
from pathlib import Path

import pandas as pd

from .. import cal
from ..data import stocks
from . import members
from .feed import BotCache, RESEARCH_END


def _merged_daily(key: str, cache: BotCache) -> pd.DataFrame | None:
    path = stocks.DAILY_DIR / f"{key}.csv.gz"
    research = stocks.load_daily(key) if path.exists() else None
    bot = cache.daily(key)
    parts = []
    if research is not None and len(research):
        parts.append(research[research.index <= RESEARCH_END])
        if bot is not None and len(bot):
            parts.append(bot[bot.index > RESEARCH_END])
    elif bot is not None and len(bot):
        parts.append(bot)
    if not parts:
        return None
    frame = pd.concat(parts)
    return frame[~frame.index.duplicated(keep="last")].sort_index()


def without_prices(keys, cache: BotCache) -> list[str]:
    """Those of `keys` that have no daily price stored at all, as a stock that has just joined the index: rank_month
    leaves them out."""
    return [k for k in sorted(keys) if not (stocks.DAILY_DIR / f"{k}.csv.gz").exists() and _merged_daily(k, cache) is None]


def rank_month(month: str, cache: BotCache, table: pd.DataFrame | None = None) -> pd.DataFrame:
    """The month's ranking rows (month, first_session, rank, key, ticker, median_dollar_volume)."""
    t = members.spells() if table is None else table
    m = pd.Period(month, freq="M")
    in_month = cal.sessions(m.start_time, m.end_time)
    if not len(in_month):
        raise ValueError(f"{month} has no session")
    first = in_month[0]
    before = cal.sessions(first - pd.Timedelta(days=4 * stocks.LOOKBACK), first - pd.Timedelta(days=1))[-stocks.LOOKBACK:]
    live = stocks.members_on(first, t)
    ticker_of = dict(zip(t["key"], t["ticker"]))
    med, counts = {}, {}
    for key in live:
        d = _merged_daily(key, cache)
        if d is None or not len(d):
            continue
        dv = (d["c"] * d["v"]).reindex(before)
        counts[key] = int(dv.notna().sum())
        med[key] = dv.median()
    s = pd.Series(med, dtype=float)
    c = pd.Series(counts, dtype=float)
    ok = s[(c.reindex(s.index) >= stocks.MIN_DAYS) & s.notna()].sort_values(ascending=False, kind="mergesort")
    rows = [{"month": str(m), "first_session": f"{first:%Y-%m-%d}", "rank": r, "key": k, "ticker": ticker_of[k],
             "median_dollar_volume": round(float(v))} for r, (k, v) in enumerate(ok.head(stocks.TOP).items(), 1)]
    return pd.DataFrame(rows, columns=["month", "first_session", "rank", "key", "ticker", "median_dollar_volume"])


def ensure_month(month: str, cache: BotCache, path: Path, table: pd.DataFrame | None = None) -> pd.DataFrame:
    """The live ranking table with `month` in it (ranked and stored if it was not). A month the research table has
    is never ranked here."""
    research = stocks.top200()
    if str(month) in set(research["month"]):
        return pd.read_csv(path) if Path(path).exists() else research.iloc[0:0]
    old = pd.read_csv(path) if Path(path).exists() else research.iloc[0:0][["month", "first_session", "rank", "key",
                                                                             "ticker", "median_dollar_volume"]]
    if str(month) in set(old["month"].astype(str)):
        return old
    new = rank_month(month, cache, table)
    out = pd.concat([old, new], ignore_index=True)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    scratch = Path(path).with_name(Path(path).name + ".tmp")          # written whole, then put in place
    out.to_csv(scratch, index=False)
    os.replace(scratch, path)
    return out
