"""SEC 8-K filings as dated news for stock rules (bank entry R001). Paper research only.

When a filing is known: from its acceptance time (EDGAR's `acceptanceDateTime`, UTC), never earlier. A filing counts
for the first session whose cut it does not miss. The cut is 15:30 New York time on a full session and 12:30 on an
early close: the end of the last bar a rule's formation reads, 15 minutes before the 15:45 (12:45) decision. A
filing accepted after a session's cut, or on a day with no session, counts for the next session. A filing accepted
at the cut itself counts for that session. So a decision at the close of session d only ever sees filings accepted
by d's cut.

Which company a key is: `data/reference/sec/cik_map.csv`, one row per key and CIK with the sessions it covers (a
key whose company changed its SEC registrant midway, such as Disney in 2019, has two rows). A key with no row has no
known filings; `data/reference/sec/unmapped.csv` says why.

The flags a rule reads: `known["sec_202"]`, `["sec_402"]`, `["sec_502"]` and `["sec_any"]`, each D x K, 1 on the
session a filing of form 8-K with that item (or of any item) counts for, 0 otherwise. Their read-ahead is 0
(qlab.stocks.panel.READ_AHEAD), so the look-ahead test corrupts every later session of them.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from .. import cal, config

SEC_REF = config.REFERENCE / "sec"
CIK_MAP = SEC_REF / "cik_map.csv"
UNMAPPED = SEC_REF / "unmapped.csv"
FILINGS = SEC_REF / "filings_8k.csv.gz"
CUT_BEFORE_CLOSE_MINUTES = 30            # the cut: 15:30, or 12:30 on an early close
FORM = "8-K"                             # original reports only; amendments (8-K/A) restate earlier news
ITEMS = {"sec_202": "2.02", "sec_402": "4.02", "sec_502": "5.02"}
FLAGS = (*ITEMS, "sec_any")


def cuts(sessions: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Each session's cut as a UTC time: its close minus 30 minutes."""
    out = [cal.session_close(s) - pd.Timedelta(minutes=CUT_BEFORE_CLOSE_MINUTES) for s in sessions]
    return pd.DatetimeIndex(out).tz_convert("UTC")


def session_of(accepted_utc, sessions: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """The session each filing counts for: the first session whose cut is at or after its acceptance time. NaT where
    the filing is after the last session's cut (or the time is missing). `sessions` must be consecutive sessions."""
    sessions = pd.DatetimeIndex(sessions).normalize()
    t = pd.to_datetime(pd.Series(accepted_utc), utc=True)
    c = cuts(sessions).asi8
    pos = np.searchsorted(c, t.to_numpy(dtype="datetime64[ns]").astype("int64"), side="left")
    ok = t.notna().to_numpy() & (pos < len(sessions))
    out = np.full(len(t), np.datetime64("NaT"), dtype="datetime64[ns]")
    out[ok] = sessions.to_numpy()[pos[ok]]
    return pd.DatetimeIndex(out)


def load_map(path: Path = CIK_MAP) -> pd.DataFrame:
    m = pd.read_csv(path, dtype={"cik": int})
    m["valid_from"] = pd.to_datetime(m["valid_from"])
    m["valid_to"] = pd.to_datetime(m["valid_to"])
    return m


def load_filings(path: Path = FILINGS) -> pd.DataFrame:
    f = pd.read_csv(path, dtype={"cik": int, "items": str})
    f["items"] = f["items"].fillna("")
    f["accepted_utc"] = pd.to_datetime(f["accepted_utc"], utc=True)
    return f


def flags(days: pd.DatetimeIndex, keys, cik_map: pd.DataFrame | None = None,
          filings: pd.DataFrame | None = None) -> dict:
    """The four D x K flags for a panel's sessions and keys. A filing of a key's CIK counts for the key when the
    session it counts for lies inside that CIK's rows for the key (valid_from to valid_to, both included)."""
    days = pd.DatetimeIndex(days).normalize()
    keys = [str(k) for k in keys]
    cik_map = load_map() if cik_map is None else cik_map
    filings = load_filings() if filings is None else filings
    out = {name: np.zeros((len(days), len(keys))) for name in FLAGS}
    if len(days) == 0 or len(keys) == 0:
        return out
    f = filings[filings["form"] == FORM].copy()
    # sessions from before the earliest filing to past the panel's last day, so a filing before the panel's first
    # session or after its last cut gets a session outside the panel (and is dropped), never one of the panel's own
    first = days[0]
    if len(f):
        first = min(first, f["accepted_utc"].min().tz_convert(cal.NY).tz_localize(None).normalize())
    grid = cal.sessions(first - pd.Timedelta(days=7), days[-1] + pd.Timedelta(days=10))
    f["session"] = session_of(f["accepted_utc"], grid)
    f = f[f["session"].notna() & f["session"].isin(days)]
    row = pd.Series(np.arange(len(days)), index=days)
    col = {k: j for j, k in enumerate(keys)}
    item_sets = f["items"].str.split(",").apply(lambda xs: {x.strip() for x in xs if x.strip()})
    f = f.assign(item_set=item_sets)
    for r in cik_map.itertuples():
        j = col.get(str(r.key))
        if j is None:
            continue
        g = f[(f["cik"] == int(r.cik)) & (f["session"] >= r.valid_from) & (f["session"] <= r.valid_to)]
        if g.empty:
            continue
        rows = row[g["session"]].to_numpy()
        out["sec_any"][rows, j] = 1.0
        for name, item in ITEMS.items():
            hit = g["item_set"].apply(lambda s, i=item: i in s).to_numpy()
            out[name][rows[hit], j] = 1.0
    return out


def attach(panel, cik_map: pd.DataFrame | None = None, filings: pd.DataFrame | None = None) -> dict:
    """Put the four flags into panel.known (in place) and return them."""
    out = flags(panel.days, panel.keys, cik_map, filings)
    for name, arr in out.items():
        panel.known[name] = arr
    return out
