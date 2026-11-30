"""Corporate actions of one stock, derived from its daily file (section 1a of research/CONVENTIONS-STOCKS.md).

Paper research only. Alpaca gives three versions of each daily close: raw (`c`), adjusted for splits only
(`c_split`), adjusted for dividends only (`c_div`), and, in a separate file, adjusted for splits, dividends and
spin-offs (`c_all`). The ratio of an adjusted close to the raw close is a factor that only steps on the day of an
event, so the events are found by comparing each day's factor with the day before (the previous row of the file):

    fs[d] = c_split[d] / c[d]     split factor
    fv[d] = c_div[d] / c[d]       dividend factor
    fa[d] = c_all[d] / c[d]       total factor

    split       on day e when fs[e] / fs[e-1] differs from 1 by more than 1%; the ratio (new shares per old share)
                is fs[e] / fs[e-1] snapped to the nearest p/q with p, q in 1..50, but only when that p/q is within
                the rounding noise of the observed ratio or within 0.1% of it; otherwise the observed ratio is kept
                (ENGINE-NOTES item A3: Chesapeake's 1-for-200 reverse split has no p/q, and Alpaca books some
                spin-offs, Honeywell's in 2018 or Dell's in 2021, as split factors such as 1.0110 and 1.9729)
    dividend    on day e when fv[e] / fv[e-1] - 1 exceeds max(2e-4, 3 x 0.01 / c_div[e-1]); the amount per share
                held at the close of e-1 is c[e-1] x (1 - fv[e-1] / fv[e]), rounded to 4 decimals
    spin-off    on day e when x[e] = (fa[e] / fa[e-1]) / ((fs[e] / fs[e-1]) x (fv[e] / fv[e-1])) exceeds 1 by more
                than 0.5%; the value per share held at the close of e-1 is c[e-1] x (1 - 1 / x[e])

Adjusted closes are rounded (to the cent above $10, finer below), so each ratio carries noise of up to about
0.01 / price. Two guards keep that noise from becoming an event, in the spirit of the dividend rule's own guard
(research/drafts/league-4/ENGINE-NOTES.md, items A1 and A2): a split also needs its change to exceed
0.01 / (the lower split-adjusted close of the two days), and a spin-off needs x[e] - 1 to exceed
3 x 0.01 / (the lowest of the six adjusted closes it is made of). Both guards only matter for adjusted prices
below $2 and $6; they can only remove events, never add one.

The spin-off factor needs the `c_all` file. A missing file never quietly means "no spin-offs":
corporate_actions() raises unless the caller passes require_spin_offs=False, and then the result says so
(`attrs["spin_offs_checked"] is False`).

Corrections (section 1b, since version 1.2). Alpaca's adjusted closes miss some events and book a few spin-offs as
odd split ratios. data/reference/sp500/action_corrections.csv lists them by key and date; corporate_actions() sets
`split` and `spin_value` on those rows to the table's values (the derived dividend is kept), adds the row if the
derivation found nothing that day, and marks it: `corrected` True and the table's `method`. Every other row has
`corrected` False and an empty `method`. `attrs["corrections_sha"]` names the version of the table used.
"""
from __future__ import annotations

from fractions import Fraction
from functools import lru_cache
from pathlib import Path

import hashlib

import numpy as np
import pandas as pd

from ..data import minute, stocks

SPLIT_MIN = 0.01             # a split changes the split factor by more than 1%
DIVIDEND_MIN = 2e-4          # a dividend raises the dividend factor by more than this ...
NOISE_TICKS = 3              # ... and by more than 3 x 0.01 / price
SPIN_MIN = 0.005             # a spin-off leaves more than 0.5% of the total factor unexplained
TICK = 0.01                  # the rounding step of an adjusted close above $10, in dollars
MAX_TERM = 50                # split ratios are snapped to p/q with p and q in 1..50 ...
SNAP_TOLERANCE = 1e-3        # ... when p/q is within this (or within the rounding noise) of the observed ratio
DIVIDEND_DECIMALS = 4
COLUMNS = ["date", "split", "dividend", "spin_value", "corrected", "method"]
CORRECTIONS_FILE = stocks.REF / "action_corrections.csv"
CORRECTION_COLUMNS = ["key", "date", "split", "spin_value", "method", "note"]


class MissingSpinOffData(FileNotFoundError):
    """The c_all file of a key is not stored, so its spin-offs cannot be derived."""


@lru_cache(maxsize=1)
def _ratios() -> tuple[np.ndarray, list[Fraction]]:
    fractions = sorted({Fraction(p, q) for p in range(1, MAX_TERM + 1) for q in range(1, MAX_TERM + 1)})
    return np.array([float(f) for f in fractions]), fractions


def snap_ratio(ratio: float) -> float:
    """The ratio p/q (p, q in 1..50) nearest to `ratio`: 4.0003 -> 4, 0.1001 -> 0.1, 1.4999 -> 1.5."""
    values, _ = _ratios()
    i = int(np.searchsorted(values, ratio))
    candidates = [j for j in (i - 1, i) if 0 <= j < len(values)]
    best = min(candidates, key=lambda j: (abs(values[j] - ratio), j))
    return float(values[best])


def split_ratio(observed: float, before: float, after: float) -> float:
    """New shares per old share for a split whose split factor stepped by `observed`, given the split-adjusted
    closes of the day before and the day itself: the nearest p/q (p, q in 1..50) when it lies within the rounding
    noise of the two closes (half a cent each) or within 0.1% of the observed ratio, else the observed ratio."""
    snapped = snap_ratio(observed)
    noise = 0.5 * TICK / before + 0.5 * TICK / after
    return snapped if abs(snapped / observed - 1.0) <= max(noise, SNAP_TOLERANCE) else float(observed)


def derive(c, c_split, c_div, c_all=None) -> pd.DataFrame:
    """The events of one stock from its aligned daily closes (pandas Series on one index of dates, in order).

    `c_all` may be None: then no spin-off is looked for and every spin_value is 0. Returns one row per event day
    with the columns date, split, dividend, spin_value (1, 0 and 0 where that kind of event did not happen)."""
    c = pd.Series(c, dtype=float)
    index = c.index
    raw = c.to_numpy(dtype=float)
    cs = pd.Series(c_split, dtype=float).reindex(index).to_numpy(dtype=float)
    cd = pd.Series(c_div, dtype=float).reindex(index).to_numpy(dtype=float)
    ca = None if c_all is None else pd.Series(c_all, dtype=float).reindex(index).to_numpy(dtype=float)
    n = len(raw)
    split = np.ones(n)
    dividend = np.zeros(n)
    spin = np.zeros(n)
    if n >= 2:
        with np.errstate(divide="ignore", invalid="ignore"):
            fs, fv = cs / raw, cd / raw
            prev_raw = raw[:-1]
            rs = fs[1:] / fs[:-1]                          # day e against the row before it
            rv = fv[1:] / fv[:-1]
            # split: a change of more than 1%, and more than the rounding of the split-adjusted closes can make
            low_split = np.fmin(cs[1:], cs[:-1])
            split_noise = TICK / low_split
            is_split = (np.abs(rs - 1.0) > np.fmax(SPLIT_MIN, split_noise)) & np.isfinite(rs) & (rs > 0)
            for j in np.flatnonzero(is_split):
                split[j + 1] = split_ratio(float(rs[j]), float(cs[j]), float(cs[j + 1]))
            # dividend: the page's own rule
            div_floor = np.fmax(DIVIDEND_MIN, NOISE_TICKS * TICK / cd[:-1])
            is_div = (rv - 1.0 > div_floor) & np.isfinite(rv)
            amount = np.round(prev_raw * (1.0 - fv[:-1] / fv[1:]), DIVIDEND_DECIMALS)
            dividend[1:] = np.where(is_div & (amount > 0), amount, 0.0)
            if ca is not None:
                fa = ca / raw
                x = (fa[1:] / fa[:-1]) / (rs * rv)          # NaN where a c_all row is missing: no event there
                lowest = np.fmin.reduce([ca[1:], ca[:-1], cs[1:], cs[:-1], cd[1:], cd[:-1]])
                spin_floor = np.fmax(SPIN_MIN, NOISE_TICKS * TICK / lowest)
                is_spin = (x - 1.0 > spin_floor) & np.isfinite(x)
                spin[1:] = np.where(is_spin, prev_raw * (1.0 - 1.0 / x), 0.0)
    events = (split != 1.0) | (dividend > 0) | (spin > 0)
    out = pd.DataFrame({"date": pd.DatetimeIndex(index)[events], "split": split[events],
                        "dividend": dividend[events], "spin_value": spin[events],
                        "corrected": np.zeros(int(events.sum()), dtype=bool),
                        "method": np.full(int(events.sum()), "", dtype=object)}, columns=COLUMNS)
    out.attrs["spin_offs_checked"] = ca is not None
    return out.reset_index(drop=True)


# ---------------------------------------------------------------- corrections (section 1b)
_corrections_cache: dict = {}


def corrections(path: Path | None = None) -> pd.DataFrame:
    """The corrections table (key, date, split, spin_value, method, note); empty if the file is not stored. Read
    again whenever the file changes."""
    path = Path(path) if path is not None else CORRECTIONS_FILE
    if not path.exists():
        return pd.DataFrame(columns=CORRECTION_COLUMNS)
    stamp = (str(path), path.stat().st_size, path.stat().st_mtime_ns)
    if _corrections_cache.get("stamp") != stamp:
        table = pd.read_csv(path, dtype={"key": str, "method": str, "note": str})
        missing = [c for c in CORRECTION_COLUMNS if c not in table.columns]
        if missing:
            raise ValueError(f"{path.name} lacks the columns {missing}")
        table["date"] = pd.to_datetime(table["date"]).dt.normalize()
        table["split"] = table["split"].astype(float)
        table["spin_value"] = table["spin_value"].astype(float)
        if table.duplicated(["key", "date"]).any():
            raise ValueError(f"{path.name} lists a key and date twice")
        if not ((table["split"] > 0) & (table["spin_value"] >= 0)).all():
            raise ValueError(f"{path.name}: split must be positive and spin_value at least 0")
        _corrections_cache.update(stamp=stamp, table=table,
                                  sha=hashlib.sha256(path.read_bytes()).hexdigest()[:12])
    return _corrections_cache["table"].copy()


def corrections_sha(path: Path | None = None) -> str:
    """A short hash of the corrections table ("none" without one): anything computed from corporate actions should
    carry it, so a change of the table shows."""
    path = Path(path) if path is not None else CORRECTIONS_FILE
    if not path.exists():
        return "none"
    corrections(path)
    return _corrections_cache["sha"]


def apply_corrections(events: pd.DataFrame, key: str, table: pd.DataFrame | None = None) -> pd.DataFrame:
    """The derived events of one key with the corrections table applied: on a listed date, `split` and
    `spin_value` become the table's (the dividend stays as derived), the row is added if the derivation found no
    event that day, and it is marked `corrected` with the table's `method`."""
    table = corrections() if table is None else table
    rows = table[table["key"] == key]
    out = events.copy()
    if not len(rows):
        return out
    out = out.set_index("date") if len(out) else pd.DataFrame(columns=COLUMNS).set_index("date")
    for r in rows.itertuples():
        day = pd.Timestamp(r.date)
        dividend = float(out.loc[day, "dividend"]) if day in out.index else 0.0
        out.loc[day, ["split", "dividend", "spin_value", "corrected", "method"]] = [
            float(r.split), dividend, float(r.spin_value), True, str(r.method)]
    out = out.sort_index().reset_index().rename(columns={"index": "date"})
    out["corrected"] = out["corrected"].astype(bool)
    out["method"] = out["method"].fillna("").astype(object)
    for name in ("split", "dividend", "spin_value"):
        out[name] = out[name].astype(float)
    out.attrs.update(events.attrs)
    return out[COLUMNS]


def all_adjusted_path(key: str) -> Path:
    return stocks.ALL_DIR / f"{stocks._key(key)}.csv.gz"


def load_all_adjusted(key: str) -> pd.Series:
    """The c_all closes of one key, indexed by New York session date. Raises MissingSpinOffData if not stored."""
    path = all_adjusted_path(key)
    if not path.exists():
        raise MissingSpinOffData(f"no c_all file for {key} ({path}): its spin-offs cannot be derived. "
                                 "`qlab.data.stocks.download_all_adjusted` writes it.")
    df = pd.read_csv(path)
    if df.empty:
        return pd.Series(dtype=float, name="c_all")
    index = pd.to_datetime(df["t"], utc=True, format="ISO8601").dt.tz_convert(minute.NY).dt.normalize().dt.tz_localize(None)
    s = pd.Series(df["c_all"].to_numpy(dtype=float), index=pd.DatetimeIndex(index), name="c_all")
    return s[~s.index.duplicated(keep="last")]


def corporate_actions(key: str, require_spin_offs: bool = True, daily: pd.DataFrame | None = None) -> pd.DataFrame:
    """One row per event day of a stock (date, split, dividend, spin_value, corrected, method), from its daily file,
    its c_all file and the corrections table (section 1b).

    Without the c_all file it raises MissingSpinOffData, unless require_spin_offs=False: then spin-offs are not
    looked for, every spin_value is 0, and `attrs["spin_offs_checked"]` is False. `daily` may pass the key's
    already loaded daily file (qlab.data.stocks.load_daily)."""
    frame = stocks.load_daily(key) if daily is None else daily
    if frame.empty:
        out = pd.DataFrame(columns=COLUMNS)
        out.attrs["spin_offs_checked"] = False
        out.attrs["corrections_sha"] = corrections_sha()
        return out
    try:
        c_all = load_all_adjusted(key)
    except MissingSpinOffData:
        if require_spin_offs:
            raise
        c_all = None
    out = apply_corrections(derive(frame["c"], frame["c_split"], frame["c_div"], c_all), key)
    out.attrs["corrections_sha"] = corrections_sha()
    return out
