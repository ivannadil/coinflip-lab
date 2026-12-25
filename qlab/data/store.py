"""Local cache with provenance. One gzip CSV per series plus a manifest entry."""
from __future__ import annotations

import hashlib
import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from .. import cal, config
from . import sources

log = logging.getLogger("qlab.data")
MANIFEST = config.CACHE / "manifest.json"
MAX_LOST = 5         # a download that lost more sessions than this is refused, not repaired
SAME_SCALE = 1e-3    # the two files agree on the closes next to a lost session within 0.1%
SETTLED = pd.Timedelta(minutes=10)     # after the close: from then on the day's row holds the official close (the tick
#                                        books it from then on, too: post_close_delay_min)

# Universe for the first research programme: liquid US-listed ETFs only.
# ETFs sidestep most single-stock survivorship problems, but a list chosen today is
# still a list of survivors: note inception dates and do not read anything into
# the choice of funds. Inception years are for orientation, the data decides.
UNIVERSE = [
    "SPY", "QQQ", "IWM", "DIA",          # US equity index
    "TLT", "IEF", "SHY",                  # Treasuries
    "GLD", "HYG", "LQD", "EFA", "EEM",   # gold, credit, international
    "XLK", "XLF", "XLE", "XLV", "XLU", "XLP", "XLY", "XLI", "XLB",  # sectors
]
INDEX_SERIES = ["^IRX"]  # 13-week T-bill yield (risk-free proxy)


class Refused(sources.DataError):
    """A download clearly worse than the stored file, which was kept."""


def _read_manifest() -> dict:
    """What is stored. A record nobody can read is started again (each series writes its own entry with its file):
    it must never be the reason a refresh fails."""
    if MANIFEST.exists():
        try:
            return json.loads(MANIFEST.read_text())
        except ValueError:
            return {}
    return {}


def _path(name: str) -> Path:
    return config.CACHE / "daily" / f"{name.replace('^', '_')}.csv.gz"


def _replace(path: Path, write) -> None:
    """Write a file whole or not at all: `write(tmp)` fills a temporary file next to it, which then takes its name.
    A run that dies in between leaves the old file as it was."""
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        write(tmp)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def _write(name: str, df: pd.DataFrame, source: str, kept: list[str] | None = None) -> dict:
    config.ensure_dirs()
    (config.CACHE / "daily").mkdir(parents=True, exist_ok=True)
    path = _path(name)
    _replace(path, lambda tmp: df.to_csv(tmp, compression="gzip", float_format="%.6f"))
    entry = {
        "source": source,
        "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "rows": int(len(df)),
        "first": str(df.index[0].date()),
        "last": str(df.index[-1].date()),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "path": str(path.relative_to(config.ROOT)),
    }
    if kept:
        entry["kept_sessions"] = kept          # sessions the download lacked, put back from the stored file
    manifest = _read_manifest()
    manifest[name] = entry
    _replace(MANIFEST, lambda tmp: tmp.write_text(json.dumps(manifest, indent=1, sort_keys=True)))
    return entry


def _usable(df: pd.DataFrame) -> pd.DatetimeIndex:
    """The dates whose prices are all there."""
    prices = [c for c in ("open", "high", "low", "close", "adj_close") if c in df.columns]
    return df.index[np.isfinite(df[prices].to_numpy(dtype=float)).all(axis=1)]


def _now() -> pd.Timestamp:
    return pd.Timestamp.now(tz=cal.NY)


def _finished(df: pd.DataFrame) -> pd.DataFrame:
    """The download without the row of a session that is still going on. A download in the middle of a day (an earlier
    close booked late, or one by hand) shows the price of that minute, and once stored it would pass for the close."""
    now = _now()
    day = now.tz_localize(None).normalize()
    if cal.is_session(day) and now < cal.session_close(day) + SETTLED:
        return df[df.index != day]
    return df


def _own_events(old: pd.DataFrame, new: pd.DataFrame) -> pd.DataFrame:
    """The download with each dividend and split on its own day. The library gives the dividend of a day that is not in
    the answer to the row before it (yfinance, safe_merge_dfs), where it would be paid a second time: a row before a
    missing session takes its dividend and split from the stored file, unless the two are on different scales."""
    columns = [c for c in ("dividend", "split") if c in new.columns and c in old.columns]
    absent = cal.sessions(new.index[0], new.index[-1]).difference(new.index)
    rows = new.index[new.index.searchsorted(absent) - 1].unique().intersection(old.index)
    rows = rows[(new.loc[rows, "close"] / old.loc[rows, "close"] - 1.0).abs().to_numpy() <= SAME_SCALE]
    if columns and len(rows):
        new = new.copy()
        new.loc[rows, columns] = old.loc[rows, columns]
    return new


def _put_back(name: str, old: pd.DataFrame, new: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """The new download with the exchange sessions it lost put back from the stored file, and which they were.

    On 2026-12-23 the source left 2026-12-22 out of every fund's history for a day, and the refresh wrote that over a
    good file. A session once stored is a fact, so it is kept: its prices as they were, its adjusted close moved to the
    new file's dividend scale. Refused (the stored file stays) when the download lost more than MAX_LOST
    sessions, or when the closes next to a lost session differ between the two files, as after a split."""
    new = _own_events(old, new)
    gone = _usable(old).difference(_usable(new))
    if len(gone):
        gone = gone.intersection(cal.sessions(gone[0], gone[-1]))
    if not len(gone):
        return new, []
    days = [str(d.date()) for d in gone]
    if len(gone) > MAX_LOST:
        raise Refused(f"{name}: the download lacks {len(gone)} sessions the stored file has ({days[0]} to {days[-1]}); "
                      "the stored file was kept")
    both = _usable(old).intersection(_usable(new))
    rows = {}
    for day in gone:
        near = [*both[both < day][-1:], *both[both > day][:1]]
        if not near or any(abs(new.at[d, "close"] / old.at[d, "close"] - 1.0) > SAME_SCALE for d in near):
            raise Refused(f"{name}: the download lacks {day.date()} and its prices next to it are on another scale; the "
                          "stored file was kept")
        row = old.loc[day].reindex(new.columns)
        ref = near[0]
        if "adj_close" in new.columns and old.at[ref, "close"] and old.at[ref, "adj_close"]:
            row["adj_close"] *= ((new.at[ref, "adj_close"] / new.at[ref, "close"])
                                 / (old.at[ref, "adj_close"] / old.at[ref, "close"]))
        rows[day] = row
    out = pd.concat([new.drop(index=gone, errors="ignore"), pd.DataFrame(rows).T.astype(new.dtypes.to_dict())])
    out = out.sort_index()
    out.index.name = new.index.name
    return out, days


def _store(name: str, df: pd.DataFrame, source: str) -> dict:
    """Write a download, never losing a session the stored file already had and never storing an unfinished one. A
    stored file nobody can read (cut off by a power cut, say) never keeps a good download out: it is replaced, and
    "unreadable" in the entry says so."""
    df = _finished(df)
    if not len(df):
        raise Refused(f"{name}: the download has no rows; a stored file is kept")
    kept: list[str] = []
    unreadable = ""
    if _path(name).exists():
        try:
            old = load(name)[list(df.columns)].astype(float)
            old = old[~old.index.duplicated(keep="last")]
        except Exception as exc:  # noqa: BLE001 - whatever is wrong with it, there is nothing in it to keep
            unreadable = f"{type(exc).__name__}: {str(exc)[:200]}"
            log.warning("the stored price file of %s could not be read and was replaced by the download (%s)", name,
                        unreadable)
        else:
            df, kept = _put_back(name, old, df)
    entry = _write(name, df, source, kept)
    return {**entry, "unreadable": unreadable} if unreadable else entry


def refresh(symbols: list[str] | None = None, verbose: bool = True) -> dict:
    """Re-download everything (full history each time: Yahoo re-states adjusted prices). Returns each series' manifest
    entry; "kept_sessions" in one names sessions the download lacked and the stored file kept, "refused" says why a
    download was not stored at all, "unreadable" that the stored file was broken and has been replaced. A refused one
    does not stop the others: only a bot that needs a day its stored file lacks stands aside."""
    done = {}

    def take(name: str, df: pd.DataFrame, source: str) -> None:
        try:
            done[name] = _store(name, df, source)
        except Refused as exc:
            done[name] = {**_read_manifest().get(name, {}), "refused": str(exc)}
        if verbose and done[name].get("refused"):
            print(f"  {name:6s} REFUSED: {done[name]['refused']}")
        elif verbose:
            kept = done[name].get("kept_sessions")
            print(f"  {name:6s} {done[name]['first']} .. {done[name]['last']}  rows={done[name]['rows']}"
                  + (f"  KEPT from the stored file: {', '.join(kept)}" if kept else ""))

    for sym in (symbols or UNIVERSE + INDEX_SERIES):
        take(sym, sources.yahoo_daily(sym), "yahoo/yfinance")
    if symbols is None:
        take("VIX", sources.cboe_vix(), "cboe")
        try:
            take("DTB3", sources.fred_series("DTB3").to_frame("close"), "fred")
        except Exception as exc:  # noqa: BLE001 - cross-check only (^IRX is the working series): it must
            if verbose:           # never be the reason a refresh, and with it a tick phase, fails
                print(f"  DTB3   skipped ({exc})")
    return done


def behind(session) -> list[str]:
    """The funds (UNIVERSE) whose stored file has no whole row for `session` yet."""
    day = pd.Timestamp(session).normalize()

    def has_it(name: str) -> bool:
        try:
            return day in _usable(load(name))
        except Exception:  # noqa: BLE001 - no file, or one nobody can read: ask for it again
            return False
    return [s for s in UNIVERSE if not has_it(s)]


def load(name: str) -> pd.DataFrame:
    path = _path(name)
    if not path.exists():
        raise sources.DataError(f"{name} is not cached; run `qlab data refresh`")
    df = pd.read_csv(path, index_col=0, parse_dates=True)
    df.index = pd.DatetimeIndex(df.index).tz_localize(None).normalize()
    return df


def manifest() -> dict:
    return _read_manifest()


def dataset_fingerprint(names: list[str]) -> str:
    """Short hash of the cached files a result was computed from."""
    m = _read_manifest()
    blob = "|".join(f"{n}:{m.get(n, {}).get('sha256', 'missing')}" for n in sorted(names))
    return hashlib.sha256(blob.encode()).hexdigest()[:12]
