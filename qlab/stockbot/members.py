"""The S&P 500 members the two stock bots rank a new month from (docs/STOCK-BOT.md section 3; bank W003). Paper only: it
reads two files and asks no one for anything.

The research's member list, data/reference/sp500/components.csv, ends on 2026-08-18 and stays as it is: the research's
monthly top 200, the names of its stored files and its results all rest on it. A new month needs today's members. So this
module puts the changes since then, data/reference/sp500/live_changes.csv (its source is in the README beside it), on top
of qlab.data.stocks.spells():

    date,ticker,change,used_from
    2026-09-21,BE,joined,2026-12-31
    2026-09-21,BLDR,left,2026-12-31

- `date` is the first session the change was in force.
- `used_from` is the last session of a month. That evening the bots make the next month's list, the first one that knows
  the change. Until then nothing changes, so a list made before keeps the stocks it was made with.
- A stock that joined is a member from `used_from` on (its prices are fetched that evening). Its key is its ticker, like
  every running member's.
- A stock that left is a member until the session after `used_from`. It keeps its key: the research's own list would
  rename it <TICKER>_<DATE>, and the stored lists, prices and books know it by its ticker.

Only the two bots' month lists, their panels and the download of history read this. The research goes on reading
qlab.data.stocks. A row that does not fit is refused, never skipped (tests/test_live_members.py reads the real file).

A newer copy of the source gives the next rows, and is refused where it disagrees with what the lab already has:

    python -m qlab.stockbot.members <its "S&P 500 Historical Components.csv"> --from <a month's last session>
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from .. import cal
from ..data import stocks

CHANGES = stocks.REF / "live_changes.csv"
COLUMNS = ["date", "ticker", "change", "used_from"]


class MembersError(stocks.StockDataError):
    """The live changes do not fit the member list they are put on."""


def changes(path: Path | None = None, none_yet: bool = False) -> pd.DataFrame:
    """The rows of live_changes.csv, oldest first, with real dates. A file without a row is refused like a missing one,
    unless `none_yet`."""
    path = CHANGES if path is None else Path(path)
    if not path.exists():
        raise MembersError(f"{path} is missing: without it a new month would be ranked from an old member list, unnoticed")
    rows = pd.read_csv(path, dtype=str, keep_default_na=False)
    if list(rows.columns) != COLUMNS:
        raise MembersError(f"{path.name} must have the columns {','.join(COLUMNS)}")
    for c in ("date", "used_from"):
        rows[c] = pd.to_datetime(rows[c], format="%Y-%m-%d", errors="coerce")
        if rows[c].isna().any():
            raise MembersError(f"{path.name}: a {c} is not a date (YYYY-MM-DD)")
    if not len(rows) and not none_yet:
        raise MembersError(f"{path.name} has no row: a new month would be ranked from an old member list, unnoticed")
    return rows.sort_values(["date", "change", "ticker"], ascending=[True, False, True]).reset_index(drop=True)


def with_changes(table: pd.DataFrame, rows: pd.DataFrame, list_ends=None) -> pd.DataFrame:
    """`table` (as stocks.spells() gives it) with the changes put on it. `list_ends`: the last day of the list the table
    comes from; a change up to that day is in it already."""
    spells = table.to_dict("records")
    keys, running = {s["key"] for s in spells}, {s["key"]: s for s in spells if pd.isna(s["end"])}
    next_month = {day: _next_month(day) for day in rows["used_from"].unique()}
    for r in rows.itertuples():
        what, first = f"{r.ticker} {r.change} {r.date:%Y-%m-%d}", next_month[r.used_from]
        if list_ends is not None and r.date <= pd.Timestamp(list_ends):
            raise MembersError(f"{what}: the member list, which runs to {pd.Timestamp(list_ends):%Y-%m-%d}, has it already")
        if r.date > first:
            raise MembersError(f"{what}: later than {first:%Y-%m-%d}, the first session of the first list that would use it")
        if r.change == "joined":
            if r.ticker in keys:
                raise MembersError(f"{what}: {r.ticker} is a key already (a stock that comes back needs a key of its own)")
            running[r.ticker] = {"key": stocks._key(r.ticker), "ticker": r.ticker, "start": r.used_from, "end": pd.NaT,
                                 "asof": None}
            spells.append(running[r.ticker])
            keys.add(r.ticker)
        elif r.change == "left":
            if r.ticker not in running:
                raise MembersError(f"{what}: {r.ticker} is not a running member of that list")
            running.pop(r.ticker)["end"] = first
        else:
            raise MembersError(f"{what}: a change is 'joined' or 'left'")
    out = pd.DataFrame(spells, columns=table.columns).astype(table.dtypes.to_dict())
    return out.sort_values(["ticker", "start"]).reset_index(drop=True)


def _next_month(used_from) -> pd.Timestamp:
    """The first session of the month after `used_from`, which must be the last session of its own month."""
    day = pd.Timestamp(used_from)
    if cal.is_session(day):
        after = pd.Timestamp(cal.next_session(day))
        if after.to_period("M") != day.to_period("M"):
            return after
    raise MembersError(f"used_from {day:%Y-%m-%d} is not the last session of a month")


def list_ends() -> pd.Timestamp:
    """The last day of the research's member list."""
    return pd.to_datetime(pd.read_csv(stocks.COMPONENTS, usecols=["date"])["date"]).max()


def spells() -> pd.DataFrame:
    """qlab.data.stocks.spells() for the live bots: the research's list with the changes since."""
    return with_changes(stocks.spells(), changes(), list_ends())


def members_on(day) -> list[str]:
    """The keys that are members on `day`, for the live bots."""
    return stocks.members_on(day, spells())


def rows_from(source: Path, used_from, known: pd.DataFrame | None = None) -> pd.DataFrame:
    """The rows live_changes.csv needs for a newer copy of the source's member list (`date,tickers`, one row per date the
    membership changed). A row the lab already has keeps its used_from; a new one gets `used_from`. Refused: a copy that
    names other members than the lab's list on that list's last day, or that no longer has a change the lab has."""
    ours, theirs = stocks.components(), stocks.components(source)
    last, before = ours["date"].iloc[-1], ours["members"].iloc[-1]
    then = theirs.loc[theirs["date"] <= last, "members"]
    if not len(then) or then.iloc[-1] != before:
        other = sorted(before ^ then.iloc[-1])[:10] if len(then) else "it has no row that old"
        raise MembersError(f"on {last:%Y-%m-%d} it differs from the lab's list: {other}")
    out = []
    for r in theirs[theirs["date"] > last].itertuples():
        out += [(r.date, t, "left") for t in sorted(before - r.members)]
        out += [(r.date, t, "joined") for t in sorted(r.members - before)]
        before = r.members
    known = changes(none_yet=True) if known is None else known
    since = {(r.date, r.ticker, r.change): r.used_from for r in known.itertuples()}
    if gone := sorted(f"{t} {c} {d:%Y-%m-%d}" for d, t, c in set(since) - set(out)):
        raise MembersError(f"it no longer has what the lab uses: {gone[:10]}")
    return pd.DataFrame([(d, t, c, since.get((d, t, c), pd.Timestamp(used_from))) for d, t, c in out], columns=COLUMNS)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m qlab.stockbot.members", description="Print live_changes.csv as a newer "
                                 "copy of the source's member list would have it. Writes nothing.")
    ap.add_argument("source", help='the source\'s "S&P 500 Historical Components.csv"')
    ap.add_argument("--from", dest="used_from", required=True, help="the last session of the month whose evening makes "
                                                                    "the first list with the new rows")
    a = ap.parse_args(argv)
    try:
        rows = rows_from(Path(a.source), pd.Timestamp(a.used_from))
        with_changes(stocks.spells(), rows, list_ends())
    except MembersError as exc:
        print(f"refused: {exc}")
        return 1
    print(rows.to_csv(index=False, date_format="%Y-%m-%d"), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
