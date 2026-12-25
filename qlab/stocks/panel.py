"""The stock panel: bars of many stocks on a days x bars x keys grid (section 2 of research/CONVENTIONS-STOCKS.md).

Paper research only. A bar is `bar_minutes` long (30 by default, 15 allowed). Bar b of a session covers the minutes
from 09:30 + b x bar_minutes up to, not including, 09:30 + (b + 1) x bar_minutes, so a full session has 390 /
bar_minutes bars and an early close (13:00) 210 / bar_minutes; `n_bars[d]` records it. Bar slots at or beyond
n_bars[d] are outside the session and hold nothing. Arrays are float64, NaN where there is nothing.

    o, h, l, c, vw   D x B x K  first trade's open, highest high, lowest low, last close, volume-weighted price
    v, n             D x B x K  shares and trades in the bar (0 when none)
    O, H, L, C, V, VW   D x K   the daily bar: official open, high, low, official close, shares, volume-weighted price
    split, dividend, spin_value  D x K  the corporate actions of each day (qlab/stocks/actions.py): 1, 0, 0 otherwise
    night            D x K  close of d-1 to open of d, total return: O[d] / ((C[d-1] - dividend[d] - spin_value[d])
                            / split[d]) - 1
    day              D x K  C[d] / O[d] - 1
    U                D x K  1 where the key may be entered that day (the month's top 200 and a running spell)
    rank             D x K  rank in the month's top 200, NaN if not ranked
    sector           D x K  0..8 for XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY, or -1 (integers)
    ref              {fund: FundRef}: the 21 funds on the same grid, for reference (not tradable in league 4)
    known            {name: D or D x K array}: facts published in advance (read-ahead limits in READ_AHEAD)
    aux              {name: D array}: VIX close and rf (the T-bill rate, annual, as in CONVENTIONS.md)

What a rule may read is section 3 of the page and is checked by qlab/stocks/leak.py. fill() and close_fill() belong
to the engine: on the view a rule is handed (for_rules()) they raise RuntimeError, because before a bar's first
trade fill() holds a later price and close_fill() is the end of the day.

build_stock_panel() builds a panel from the cache. Its bars come from Alpaca's own 15-minute bars
(qlab.data.stocks.load_bars15; a 30-minute bar is two of them) and are cached per year and bar length in
data/cache/stocks/bars<bar_minutes>/<YEAR>.npz together with the funds' bars (from their one-minute files), the
lists of keys and funds, and a hash of every input file; a cache whose inputs changed is rebuilt. A missing input
file raises a clear error unless the caller passes allow_missing=True; the panel's `meta` then lists what was
missing. A missing c_all file never quietly means "no spin-offs".

Conventions 1.5 (two data defects the round-2 audits found), applied by build_stock_panel():
- a daily bar with no volume (Alpaca's placeholder bars on halt days and after some delistings) is no daily bar: its
  O, H, L, C, V and VW are NaN and its bars hold nothing, so the engine cannot trade the key that day and carries a
  held weight to the next real session (`no_volume_days`);
- a key-day with a daily bar whose bars stop early (none with a trade in the last bar that ends by the 15:45
  decision, or later) has all its bars treated as missing; its daily bar stays (`bars_stop_early`).
Conventions 1.6: a key-day whose bars stop early and whose daily volume is below 40% of its median daily volume over
the 20 sessions before (`OUTAGE_SHARE`, `OUTAGE_SESSIONS`) is an outage day: no daily bar either, as for no volume.
The counts are in the panel's meta (`no_volume_days`, `bars_stopped_early`, `outage_days`).
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd

from .. import cal
from ..data import minute, stocks, store
from . import actions

SESSION_MINUTES = 390            # 09:30 to 16:00 New York time
EARLY_CLOSE_MINUTES = 210        # 09:30 to 13:00
OPEN_MINUTE_OF_DAY = 9 * 60 + 30
DECISION_LEAD_MINUTES = 15       # N[d] is decided 15 minutes before the close (15:45, or 12:45 on an early close)
BAR_PRICE_FIELDS = ("o", "h", "l", "c", "vw")
BAR_COUNT_FIELDS = ("v", "n")
BAR_FIELDS = ("o", "h", "l", "c", "v", "n", "vw")
DAILY_FIELDS = ("O", "H", "L", "C", "V", "VW", "night", "day")
ACTION_FIELDS = ("split", "dividend", "spin_value")
UNIVERSE_FIELDS = ("U", "rank", "sector")
KEY_FIELDS = (*DAILY_FIELDS, *ACTION_FIELDS, *UNIVERSE_FIELDS)        # every D x K field
FUNDS = tuple(store.UNIVERSE)                                            # the 21 funds
SECTOR_FUNDS = ("XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY")
CALENDAR_FLAGS = ("early_close", "fomc", "cpi", "empsit", "opex", "month_end")
READ_AHEAD = {"exdate": 5, "added": 2, "removed": 2,                   # sessions a per-key flag may be read ahead
              # SEC 8-K filings (qlab/stocks/news.py, R001): never ahead; a filing counts from its acceptance time
              "sec_202": 0, "sec_402": 0, "sec_502": 0, "sec_any": 0}
SECTOR_WINDOW = 120              # sessions of returns behind each month's sector
SECTOR_MIN_COMMON = 80           # sessions in common needed for a sector
MAX_PANEL_BYTES = 3 * 2 ** 30    # the builder refuses a panel that would need more
CACHE_VERSION = 2                # 2: conventions 1.5 (the cached bars are unchanged; the 1.5 rules are applied
                                 # to them when a panel is built, and every cache written before 1.5 is rebuilt)
CONVENTIONS = "1.6"              # the version of research/CONVENTIONS-STOCKS.md the builder implements
OUTAGE_SHARE = 0.40              # 1.6: bars that stop early and a daily volume below 40% of usual: an outage day
OUTAGE_SESSIONS = 20             # "usual": the median daily volume of the key's own 20 sessions before the day
DAILY_COLUMNS = ("o", "h", "l", "c", "v", "vw")                          # a daily file's bar


class PanelTooLarge(MemoryError, ValueError):
    """The panel asked for would need more than MAX_PANEL_BYTES of memory."""


class MissingStockData(FileNotFoundError):
    """A file the panel needs is not stored."""


class FundScaleError(ValueError):
    """A fund's bars and its official open and close are not on the same price scale."""


FUND_SCALE_TOLERANCE = 0.02      # the largest median gap allowed between a fund's bars and its official open/close


def _later_splits(frame: pd.DataFrame) -> pd.Series:
    """For each row of a daily fund file: the product of the split ratios of every LATER row (1.0 after the last
    split). An adjusted price times this is the raw price traded that day."""
    if "split" not in frame.columns:
        return pd.Series(1.0, index=frame.index)
    ratio = frame["split"].astype(float)
    ratio = ratio.where(ratio > 0, 1.0).fillna(1.0)                      # 0 or blank: no split that day
    return ratio[::-1].cumprod()[::-1].shift(-1).fillna(1.0)


def _check_fund_scale(name: str, fund: "FundRef", n_bars: np.ndarray) -> None:
    """Refuse a fund whose first bar's open or last bar's close sits, in the median session, more than
    FUND_SCALE_TOLERANCE away from its official open or close: a split-adjusted daily file read against raw bars.
    A fund without bars (or without daily prices) is not checked."""
    D = fund.o.shape[0]
    if D == 0:
        return
    rows = np.arange(D)
    last = np.clip(np.asarray(n_bars, dtype=np.int64) - 1, 0, fund.c.shape[1] - 1)
    with np.errstate(all="ignore"):
        gaps = {"open": np.abs(fund.o[:, 0] / fund.O - 1.0), "close": np.abs(fund.c[rows, last] / fund.C - 1.0)}
    for what, gap in gaps.items():
        gap = gap[np.isfinite(gap)]
        if len(gap) and float(np.median(gap)) > FUND_SCALE_TOLERANCE:
            raise FundScaleError(f"fund {name}: the bars are {float(np.median(gap)):.1%} away from the official {what} "
                                 f"in the median session; the daily file and the bars are on different price scales")


def no_volume(frame: pd.DataFrame) -> pd.Series:
    """Rows of a daily file with a price but no volume (conventions 1.5, item 2). Alpaca stores such placeholder bars
    on halt days and after some delistings; they count as no daily bar."""
    if frame.empty:
        return pd.Series(False, index=frame.index, dtype=bool)
    priced = frame["o"].gt(0) | frame["c"].gt(0)
    return priced & ~frame["v"].gt(0)                                   # zero, or no volume recorded at all


def _close_bars(n_bars: np.ndarray, bar_minutes: int) -> np.ndarray:
    """How many bars of each day end at or before the decision, 15 minutes before the close (StockPanel.close_bars)."""
    n_bars = np.asarray(n_bars, dtype=np.int64)
    return np.clip((n_bars * bar_minutes - DECISION_LEAD_MINUTES) // bar_minutes, 0, n_bars)


def _stop_early(o: np.ndarray, c: np.ndarray, n_bars: np.ndarray, bar_minutes: int, has: np.ndarray) -> np.ndarray:
    """D x K: a daily bar (`has`) and no bar with a trade in bar close_bars - 1 or later (conventions 1.5, item 1)."""
    B = o.shape[1]
    inside = np.arange(B)[None, :] < np.asarray(n_bars)[:, None]
    traded = (np.isfinite(o) | np.isfinite(c)) & inside[:, :, None]
    late = np.arange(B)[None, :] >= (_close_bars(n_bars, bar_minutes) - 1)[:, None]
    return has & ~(traded & late[:, :, None]).any(axis=1)


def bars_stop_early(panel: "StockPanel") -> np.ndarray:
    """D x K (conventions 1.5, item 1): the key has a daily bar but no bar with a trade in the last bar that ends by
    the decision (`close_bars() - 1`: bar n_bars - 2 on both grids, 15:00-15:30 on 30-minute bars and 15:30-15:45 on
    15-minute bars) or in a later bar. That includes a day with no bars at all, for which clearing changes nothing."""
    return _stop_early(panel.o, panel.c, panel.n_bars, panel.bar_minutes, panel.has_daily())


def usual_volume(dates: np.ndarray, volumes: np.ndarray, day, sessions: int = OUTAGE_SESSIONS) -> float:
    """Conventions 1.6: the median daily volume of a key's own sessions before `day` (the last `sessions` of them;
    fewer if fewer exist; NaN if none). dates are the daily file's sessions in order and volumes their shares; days
    without a daily bar (no volume) are left out by the caller."""
    end = int(np.searchsorted(dates, np.datetime64(pd.Timestamp(day), "ns"), side="left"))
    window = volumes[max(0, end - sessions):end]
    return float(np.median(window)) if len(window) else float("nan")


def _clear_bars(panel: "StockPanel", mask: np.ndarray) -> int:
    """Make every bar of the key-days in mask (D x K) hold nothing: prices NaN, shares and trades 0. Returns how many
    of those key-days had a bar with a trade."""
    if not mask.any():
        return 0
    had = int((mask & (np.isfinite(panel.o) | np.isfinite(panel.c)).any(axis=1)).sum())
    every = np.broadcast_to(mask[:, None, :], panel.o.shape)
    for name in BAR_FIELDS:
        arr = getattr(panel, name)
        if not arr.flags.writeable:
            arr = arr.copy()
        arr[every] = 0.0 if name in BAR_COUNT_FIELDS else np.nan
        setattr(panel, name, arr)
    return had


# ====================================================================================================== sources
class PanelSource:
    """Where build_stock_panel reads its inputs. This default reads the research caches exactly as before; the
    stock bot (qlab.stockbot) passes a subclass that adds its own cache and today's data. Each method returns what
    the research function it stands for returns."""

    def spells(self) -> pd.DataFrame:
        return stocks.spells()

    def top200(self) -> pd.DataFrame:
        return stocks.top200()

    def minute_plan(self, top: pd.DataFrame) -> pd.DataFrame:
        return stocks.minute_plan(top)

    def daily_path(self, key: str) -> Path:
        return stocks.DAILY_DIR / f"{key}.csv.gz"

    def daily(self, key: str) -> pd.DataFrame | None:
        """The key's daily file (qlab.data.stocks.load_daily), or None when it is not stored."""
        return stocks.load_daily(key) if self.daily_path(key).exists() else None

    def actions(self, key: str, frame: pd.DataFrame, require_spin_offs: bool = True) -> pd.DataFrame:
        return actions.corporate_actions(key, require_spin_offs=require_spin_offs, daily=frame)

    def year_bars(self, year: int, bar_minutes: int) -> dict:
        return load_year_bars(int(year), bar_minutes)

    def fund_daily(self, fund: str) -> pd.DataFrame:
        return store.load(fund)

    def aux(self, days: pd.DatetimeIndex) -> dict:
        return _aux(days)

    def unknown_actions(self) -> set:
        """Keys whose upcoming corporate actions could not be read (a live source only): their flags are NaN."""
        return set()


DECISION_CUT_MINUTES = 30        # the live decision may read only bars that end 30 minutes before the close (15:30)


def decision_bars(n_bars: np.ndarray, bar_minutes: int) -> np.ndarray:
    """How many bars of each day end by the live decision's cut, 15:30 (12:30 on an early close): the free feed
    shows a bar 15 minutes after it ends, so at 15:47 the bars up to 15:30 are all there is. 12 of 13 thirty-minute
    bars, 24 of 26 fifteen-minute bars."""
    n_bars = np.asarray(n_bars, dtype=np.int64)
    return np.clip((n_bars * bar_minutes - DECISION_CUT_MINUTES) // bar_minutes, 0, n_bars)


def mask_for_decision(panel: "StockPanel", d: int, unknown: set | None = None) -> None:
    """Make session d of the panel look as it does at the live decision (15:47) and every later session look
    unknown, in place. Session d keeps its official open, night, corporate actions, universe and sector, and the bars
    that end by 15:30; its high, low, close, volume, VWAP, day and later bars are NaN (the funds' too). Later sessions
    keep only what is published in advance (universe, rank, corporate actions and the `known` flags) and a sector
    only inside session d's month. VIX from d on is NaN and rf stays at the last known rate. Keys in `unknown`
    (their upcoming actions could not be read) get NaN exdate flags from d on and a NaN night on d."""
    D = len(panel.days)
    if not 0 <= d < D:
        raise ValueError(f"decision session {d} is not on the panel")

    def writable(obj, name: str) -> np.ndarray:
        arr = getattr(obj, name)
        if not arr.flags.writeable:
            arr = arr.copy()
            setattr(obj, name, arr)
        return arr

    def writable_item(store_: dict, name: str) -> np.ndarray:
        if not store_[name].flags.writeable:
            store_[name] = store_[name].copy()
        return store_[name]

    cut = int(decision_bars(panel.n_bars[d:d + 1], panel.bar_minutes)[0])
    for name in BAR_FIELDS:
        arr = writable(panel, name)
        blank = 0.0 if name in BAR_COUNT_FIELDS else np.nan
        arr[d, cut:] = blank
        arr[d + 1:] = blank
    for name in ("H", "L", "C", "V", "VW", "day"):
        writable(panel, name)[d:] = np.nan
    for name in ("O", "night"):
        writable(panel, name)[d + 1:] = np.nan
    month = panel.days[d].to_period("M")
    later_months = np.flatnonzero(panel.days[d + 1:].to_period("M") != month) + d + 1
    writable(panel, "sector")[later_months] = -1
    for fund in panel.ref.values():
        for name in FundRef.BAR:
            arr = writable(fund, name)
            blank = 0.0 if name == "v" else np.nan
            arr[d, cut:] = blank
            arr[d + 1:] = blank
        writable(fund, "C")[d:] = np.nan
        writable(fund, "day")[d:] = np.nan
        writable(fund, "O")[d + 1:] = np.nan
        writable(fund, "night")[d + 1:] = np.nan
    if "VIX" in panel.aux:
        writable_item(panel.aux, "VIX")[d:] = np.nan
    if "rf" in panel.aux and d > 0:
        rf = writable_item(panel.aux, "rf")
        rf[d:] = rf[d - 1]
    if unknown:
        cols = [j for j, k in enumerate(panel.keys) if k in unknown]
        if cols:
            if "exdate" in panel.known:
                writable_item(panel.known, "exdate")[d:, cols] = np.nan
            writable(panel, "night")[d, cols] = np.nan


# ====================================================================================================== FundRef
class FundRef:
    """One fund on the panel's grid: bars o, h, l, c, v, vw (D x B) and daily O, C, night, day (D)."""

    BAR = ("o", "h", "l", "c", "v", "vw")
    DAILY = ("O", "C", "night", "day")
    FIELDS = (*BAR, *DAILY)

    def __init__(self, o, h, l, c, v, vw, O, C, night, day):
        for name, value in zip(self.FIELDS, (o, h, l, c, v, vw, O, C, night, day)):
            setattr(self, name, np.asarray(value, dtype=np.float64))

    def _check(self, D: int, B: int, name: str) -> None:
        for f in self.BAR:
            if getattr(self, f).shape != (D, B):
                raise ValueError(f"ref[{name!r}].{f} has shape {getattr(self, f).shape}; expected ({D}, {B})")
        for f in self.DAILY:
            if getattr(self, f).shape != (D,):
                raise ValueError(f"ref[{name!r}].{f} has shape {getattr(self, f).shape}; expected ({D},)")

    def _window(self, a: int, b: int, read_only: bool) -> "FundRef":
        out = object.__new__(FundRef)
        for f in self.FIELDS:
            w = getattr(self, f)[a:b]
            if read_only:
                w.flags.writeable = False
            setattr(out, f, w)
        return out

    def _copy(self, a: int, b: int) -> "FundRef":
        out = object.__new__(FundRef)
        for f in self.FIELDS:
            setattr(out, f, getattr(self, f)[a:b].copy())
        return out

    def __repr__(self) -> str:
        return f"FundRef({self.o.shape[0]} sessions x {self.o.shape[1]} bars)"


def _as_ref(value) -> FundRef:
    if isinstance(value, FundRef):
        return value
    if isinstance(value, dict):
        return FundRef(**{f: value[f] for f in FundRef.FIELDS})
    return FundRef(*value)


# ====================================================================================================== StockPanel
class StockPanel:
    """Bars and daily facts for D sessions, B bar slots and K keys. See the module docstring for every field."""

    def __init__(self, days, keys, o, h, l, c, v, O, C, n_bars, bar_minutes=30, n=None, vw=None, H=None, L=None,
                 V=None, VW=None, split=None, dividend=None, spin_value=None, U=None, rank=None, sector=None,
                 ref=None, known=None, aux=None):
        self.days = pd.DatetimeIndex(days)
        if self.days.tz is not None:
            raise ValueError("days must have no time zone")
        if not (self.days.is_monotonic_increasing and self.days.is_unique):
            raise ValueError("days must be increasing, with no repeats")
        self.keys = [str(k) for k in keys]
        if len(set(self.keys)) != len(self.keys):
            raise ValueError("keys must not repeat")
        bar_minutes = int(bar_minutes)
        if bar_minutes < 1 or SESSION_MINUTES % bar_minutes:
            raise ValueError(f"bar_minutes must divide 390 (30 or 15 for real panels); got {bar_minutes}")
        self.bar_minutes = bar_minutes
        D, K, B = len(self.days), len(self.keys), SESSION_MINUTES // bar_minutes

        def bars(name: str, given, missing: float) -> np.ndarray:
            if given is None:
                return np.full((D, B, K), missing)
            arr = np.asarray(given, dtype=np.float64)
            if arr.ndim == 2 and K == 1:
                arr = arr[:, :, None]
            if arr.shape != (D, B, K):
                raise ValueError(f"{name} has shape {arr.shape}; expected ({D}, {B}, {K}) (days x bars x keys, "
                                 f"{B} bars of {bar_minutes} minutes)")
            return arr

        def daily(name: str, given, missing: float) -> np.ndarray:
            if given is None:
                return np.full((D, K), missing)
            arr = np.asarray(given, dtype=np.float64)
            if arr.ndim == 1 and K == 1:
                arr = arr[:, None]
            if arr.shape != (D, K):
                raise ValueError(f"{name} has shape {arr.shape}; expected ({D}, {K}) (days x keys)")
            return arr

        nb = np.asarray(n_bars)
        if nb.ndim == 0:
            nb = np.full(D, nb)
        if nb.shape != (D,):
            raise ValueError(f"n_bars has shape {nb.shape}; expected ({D},)")
        if not np.issubdtype(nb.dtype, np.integer) and not np.all(nb == np.round(nb)):
            raise ValueError("n_bars must be whole numbers")
        nb = nb.astype(np.int64)
        if D and (nb.min() < 1 or nb.max() > B):
            raise ValueError(f"n_bars must be between 1 and the number of bar slots ({B})")
        self.n_bars = nb

        arrays = {"o": bars("o", o, np.nan), "h": bars("h", h, np.nan), "l": bars("l", l, np.nan),
                  "c": bars("c", c, np.nan), "v": bars("v", v, 0.0), "n": bars("n", n, 0.0),
                  "vw": bars("vw", vw, np.nan)}
        outside = np.arange(B)[None, :] >= self.n_bars[:, None]
        if outside.any():
            for name, value in arrays.items():
                blank = 0.0 if name in BAR_COUNT_FIELDS else np.nan
                part = value[outside]
                if not (np.all(part == 0) if blank == 0.0 else np.isnan(part).all()):
                    value = value.copy()                    # never change the caller's array
                    value[outside] = blank
                    arrays[name] = value
        for name, value in arrays.items():
            setattr(self, name, value)

        self.O = daily("O", O, np.nan)
        self.C = daily("C", C, np.nan)
        with np.errstate(all="ignore"):
            self.H = daily("H", H, np.nan) if H is not None else _nan_reduce(np.fmax, self.h)
            self.L = daily("L", L, np.nan) if L is not None else _nan_reduce(np.fmin, self.l)
        self.V = daily("V", V, np.nan) if V is not None else self.v.sum(axis=1)
        self.VW = daily("VW", VW, np.nan)
        self.split = daily("split", split, 1.0)
        self.dividend = daily("dividend", dividend, 0.0)
        self.spin_value = daily("spin_value", spin_value, 0.0)
        self.U = daily("U", U, 1.0)
        self.rank = daily("rank", rank, np.nan)
        if sector is None:
            self.sector = np.full((D, K), -1, dtype=np.int64)
        else:
            s = daily("sector", sector, -1.0)
            self.sector = np.where(np.isfinite(s), s, -1).astype(np.int64)
        self.night, self.day = _night_and_day(self.O, self.C, self.split, self.dividend, self.spin_value)

        self.ref = {}
        for name, value in (ref or {}).items():
            fund = _as_ref(value)
            fund._check(D, B, name)
            self.ref[str(name)] = fund
        self.known = {}
        for name, value in (known or {}).items():
            arr = np.asarray(value, dtype=np.float64)
            if arr.ndim == 2 and arr.shape != (D, K) or arr.ndim == 1 and arr.shape != (D,) or arr.ndim not in (1, 2):
                raise ValueError(f"known[{name!r}] has shape {arr.shape}; expected ({D},) or ({D}, {K})")
            self.known[str(name)] = arr
        self.aux = {"rf": np.zeros(D)}
        for name, value in (aux or {}).items():
            arr = np.asarray(value, dtype=np.float64)
            if arr.shape != (D,):
                raise ValueError(f"aux[{name!r}] has shape {arr.shape}; expected ({D},)")
            self.aux[str(name)] = arr
        self.meta: dict = {}

    # ------------------------------------------------------------------ shape and session helpers
    @property
    def B(self) -> int:
        return self.o.shape[1]

    def __repr__(self) -> str:
        span = f"{self.days[0].date()} .. {self.days[-1].date()}" if len(self.days) else "empty"
        return (f"StockPanel({len(self.days)} sessions, {self.B} bars of {self.bar_minutes} minutes, "
                f"{len(self.keys)} keys, {span})")

    def _outside(self) -> np.ndarray:
        """D x B, True at bar slots at or beyond the session's last bar."""
        return np.arange(self.o.shape[1])[None, :] >= self.n_bars[:, None]

    def close_bars(self) -> np.ndarray:
        """D integers: how many bars of each day end at or before the time N[d] is decided (15 minutes before the
        close): 12 of 13 thirty-minute bars on a full day, 6 of 7 on an early close; 25 of 26 fifteen-minute bars,
        13 of 14."""
        return _close_bars(self.n_bars, self.bar_minutes)

    def has_daily(self) -> np.ndarray:
        """D x K, True where the key has a daily bar (an official open) that day. A daily bar with no volume is no
        daily bar (conventions 1.5): build_stock_panel() leaves its O NaN."""
        return self.O > 0

    # ------------------------------------------------------------------ the engine's helpers
    def fill(self) -> np.ndarray:
        """For the engine only; a rule cannot read it. D x B x K: the price a market order sent at the start of bar
        b gets before costs. Bar 0: the official open O[d]. Bar b >= 1: the first trade of bar b; if the bar has
        none, the last trade earlier in the day (the close of the latest earlier bar with a trade); if none, the
        first later trade of the day (the open of the next bar with one); and on a day with a daily bar but no
        bars at all, the official open. NaN on a day the key has no daily bar, and beyond the session."""
        return self._fill_and_close()[0]

    def close_fill(self) -> np.ndarray:
        """For the engine only; a rule cannot read it. D x K: the official close C[d], or the day's last trade if C
        is missing (the close of its last bar with a trade, or the official open if it has none). NaN on a day the
        key has no daily bar."""
        return self._fill_and_close()[1]

    def _fill_and_close(self) -> tuple[np.ndarray, np.ndarray]:
        o, c = self.o, self.c
        D, B, K = o.shape
        inside = ~self._outside()
        traded = np.isfinite(o) & inside[:, :, None]
        closes = traded & np.isfinite(c)
        before = np.empty_like(o)                       # the close of the latest earlier bar with a trade
        last = np.full((D, K), np.nan)
        for b in range(B):
            before[:, b] = last
            last = np.where(closes[:, b], c[:, b], last)
        after = np.empty_like(o)                        # the open of the first bar at or after b with a trade
        nxt = np.full((D, K), np.nan)
        for b in range(B - 1, -1, -1):
            nxt = np.where(traded[:, b], o[:, b], nxt)
            after[:, b] = nxt
        opening = np.broadcast_to(self.O[:, None, :], o.shape)
        fill = np.where(traded, o, np.where(np.isfinite(before), before, np.where(np.isfinite(after), after, opening)))
        fill[:, 0] = self.O
        has = self.has_daily()
        fill[~np.broadcast_to(has[:, None, :], fill.shape)] = np.nan
        fill[~inside] = np.nan
        last_trade = np.where(np.isfinite(last), last, self.O)        # `last` ends as the day's last traded close
        close = np.where(np.isfinite(self.C), self.C, last_trade)
        close = np.where(has, close, np.nan)
        return fill, close

    # ------------------------------------------------------------------ views and copies
    def for_rules(self) -> "StockPanel":
        """The panel as a rule may see it: nothing is copied, no array can be written to, and fill() and
        close_fill() raise RuntimeError. Every runner, the look-ahead test and the twins hand a rule this view."""
        return self._view(0, len(self.days), for_rules=True)

    def _view(self, a: int, b: int, for_rules: bool = False) -> "StockPanel":
        """Sessions a to b-1 as read-only windows on this panel's arrays (they show later writes to them)."""
        out = object.__new__(_RulesView if for_rules else StockPanel)
        out.days, out.keys, out.bar_minutes = self.days[a:b], list(self.keys), self.bar_minutes
        for name in (*BAR_FIELDS, *KEY_FIELDS, "n_bars"):
            w = getattr(self, name)[a:b]
            w.flags.writeable = False
            setattr(out, name, w)
        out.ref = {name: fund._window(a, b, True) for name, fund in self.ref.items()}
        out.known, out.aux = {}, {}
        for target, source in ((out.known, self.known), (out.aux, self.aux)):
            for name, value in source.items():
                w = value[a:b]
                w.flags.writeable = False
                target[name] = w
        out.meta = dict(self.meta)
        return out

    def copy(self) -> "StockPanel":
        """A deep copy: changing it leaves this panel untouched."""
        return self.slice_days(0, len(self.days))

    def slice_days(self, a: int, b: int) -> "StockPanel":
        """Sessions a to b-1 as an independent copy (cut off at the panel's ends). night and day are copied, not
        recomputed, so the first session of the slice keeps its night return."""
        D = len(self.days)
        a = min(max(int(a), 0), D)
        b = min(max(int(b), a), D)
        out = object.__new__(StockPanel)
        out.days, out.keys, out.bar_minutes = self.days[a:b], list(self.keys), self.bar_minutes
        for name in (*BAR_FIELDS, *KEY_FIELDS, "n_bars"):
            setattr(out, name, getattr(self, name)[a:b].copy())
        out.ref = {name: fund._copy(a, b) for name, fund in self.ref.items()}
        out.known = {name: value[a:b].copy() for name, value in self.known.items()}
        out.aux = {name: value[a:b].copy() for name, value in self.aux.items()}
        out.meta = dict(self.meta)
        return out


class _RulesView(StockPanel):
    """What StockPanel.for_rules() returns: the panel as a rule may see it."""

    _REFUSAL = ("{}() belongs to the engine and a rule cannot read it: before a bar's first trade fill() holds a "
                "later price, and close_fill() is the end of the day.")

    def fill(self) -> np.ndarray:
        raise RuntimeError(self._REFUSAL.format("fill"))

    def close_fill(self) -> np.ndarray:
        raise RuntimeError(self._REFUSAL.format("close_fill"))

    def _fill_and_close(self):
        raise RuntimeError(self._REFUSAL.format("fill"))

    def for_rules(self) -> "StockPanel":
        return self

    def slice_days(self, a: int, b: int) -> "StockPanel":
        """Sessions a to b-1 as an independent copy, still as a rule may see it."""
        return StockPanel.slice_days(self, a, b).for_rules()


def _nan_reduce(op, bars: np.ndarray) -> np.ndarray:
    """op (np.fmax or np.fmin) over the bar axis, NaN where every bar is NaN."""
    out = np.full((bars.shape[0], bars.shape[2]), np.nan)
    for b in range(bars.shape[1]):
        out = op(out, bars[:, b])
    return out


def _night_and_day(O, C, split, dividend, spin_value) -> tuple[np.ndarray, np.ndarray]:
    """night[d] = O[d] / ((C[d-1] - dividend[d] - spin_value[d]) / split[d]) - 1 (night[0] NaN) and
    day[d] = C[d] / O[d] - 1, NaN where a price is missing."""
    night = np.full(O.shape, np.nan)
    with np.errstate(all="ignore"):
        if len(O) > 1:
            night[1:] = O[1:] / ((C[:-1] - dividend[1:] - spin_value[1:]) / split[1:]) - 1.0
        day = C / O - 1.0
    night[~np.isfinite(night)] = np.nan
    day[~np.isfinite(day)] = np.nan
    return night, day


# ====================================================================================================== building
def _sessions_and_bars(days: pd.DatetimeIndex, bar_minutes: int) -> np.ndarray:
    return np.array([(EARLY_CLOSE_MINUTES if cal.is_early_close(day) else SESSION_MINUTES) // bar_minutes
                     for day in days], dtype=np.int64)


def _wall_seconds(index: pd.DatetimeIndex) -> np.ndarray:
    """Seconds since 1970 on the New York wall clock of a time-zone-aware index."""
    return index.tz_convert(minute.NY).tz_localize(None).as_unit("s").asi8


def _aggregate(stamps: np.ndarray, values: np.ndarray, day_number: np.ndarray, n_bars: np.ndarray,
               bar_minutes: int, B: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Rows (bar start in wall-clock seconds; o, h, l, c, v, n, vw) to (day, bar) groups of one key, in time order.
    Returns (days, bars, fields) with fields = groups x (o, h, l, c, v, n, vw). Rows outside a session's bars (after
    an early close, at or after 16:00, or on no session) are dropped."""
    order = np.argsort(stamps, kind="stable")
    stamps, values = stamps[order], values[order]
    bar_day = stamps // 86400
    m = (stamps % 86400) // 60 - OPEN_MINUTE_OF_DAY
    d = np.minimum(np.searchsorted(day_number, bar_day), len(day_number) - 1)
    keep = (day_number[d] == bar_day) & (m >= 0) & (m < n_bars[d] * bar_minutes)
    d, m, values = d[keep], m[keep], values[keep]
    if not len(d):
        return d, m, values
    b = m // bar_minutes
    slot = d * B + b
    starts = np.r_[0, np.flatnonzero(np.diff(slot)) + 1]
    ends = np.r_[starts[1:], len(slot)] - 1
    o, h, l, c, v, n, vw = (values[:, j] for j in range(7))
    out = np.empty((len(starts), 7))
    out[:, 0] = o[starts]
    out[:, 1] = np.fmax.reduceat(h, starts)
    out[:, 2] = np.fmin.reduceat(l, starts)
    out[:, 3] = c[ends]
    out[:, 4] = np.add.reduceat(np.nan_to_num(v), starts)
    out[:, 5] = np.add.reduceat(np.nan_to_num(n), starts)
    weighted = np.add.reduceat(np.nan_to_num(vw * v), starts)
    with np.errstate(all="ignore"):
        out[:, 6] = np.where(out[:, 4] > 0, weighted / out[:, 4], np.nan)
    return d[starts], b[starts], out


def _file_stamp(path: Path) -> list:
    st = path.stat()
    return [path.name, int(st.st_size), int(st.st_mtime_ns)]


def _recorded15() -> dict:
    """The 15-minute manifest. The downloader swaps in a whole new file each time; a read that still meets a half-written
    one (an older downloader rewrote it in place) is tried again a few times before it counts as an error."""
    if not stocks.MANIFEST15.exists():
        return {}
    for attempt in range(5):
        try:
            return json.loads(stocks.MANIFEST15.read_text())
        except json.JSONDecodeError:
            if attempt == 4:
                raise
            time.sleep(0.5)
    return {}


def _year_inputs(year: int, bar_minutes: int) -> tuple[dict, str]:
    """The stock 15-minute files and the fund one-minute files of one year, and the hash of their stamps."""
    recorded = _recorded15()
    keys = []
    for name in recorded:
        key, _, y = name.partition("/")
        if y == str(year) and (stocks.BARS15_DIR / key / f"{year}.csv.gz").exists():
            keys.append(key)
    keys = sorted(keys)
    funds = [f for f in FUNDS if (minute.MINUTE_DIR / f / f"{year}.csv.gz").exists()]
    stamp = {"version": CACHE_VERSION, "bar_minutes": bar_minutes, "year": year,
             "keys": [[k, *_file_stamp(stocks.BARS15_DIR / k / f"{year}.csv.gz")] for k in keys],
             "funds": [[f, *_file_stamp(minute.MINUTE_DIR / f / f"{year}.csv.gz")] for f in funds]}
    digest = hashlib.sha256(json.dumps(stamp, sort_keys=True).encode()).hexdigest()
    return {"keys": keys, "funds": funds}, digest


def _read_bars(path: Path) -> tuple[np.ndarray, np.ndarray]:
    df = pd.read_csv(path)
    if df.empty:
        return np.empty(0, dtype=np.int64), np.empty((0, 7))
    stamps = _wall_seconds(pd.DatetimeIndex(pd.to_datetime(df["t"], utc=True, format="ISO8601")))
    if "n" not in df.columns:
        df["n"] = 0.0
    return stamps, df[["o", "h", "l", "c", "v", "n", "vw"]].to_numpy(dtype=np.float64)


def _build_year(year: int, bar_minutes: int, inputs: dict) -> dict:
    days = cal.sessions(f"{year}-01-01", f"{year}-12-31")
    days = days[(days.year == year)]
    B = SESSION_MINUTES // bar_minutes
    n_bars = _sessions_and_bars(days, bar_minutes)
    day_number = days.as_unit("s").asi8 // 86400
    out = {"days": days.as_unit("s").asi8, "keys": np.array(inputs["keys"], dtype=object),
           "funds": np.array(inputs["funds"], dtype=object)}
    for prefix, names, folder, n_fields in (("k_", inputs["keys"], stocks.BARS15_DIR, 7),
                                            ("f_", inputs["funds"], minute.MINUTE_DIR, 6)):
        K = len(names)
        arrays = {f: np.full((len(days), B, K), 0.0 if f in BAR_COUNT_FIELDS else np.nan) for f in BAR_FIELDS}
        for k, name in enumerate(names):
            stamps, values = _read_bars(folder / name / f"{year}.csv.gz")
            if not len(stamps):
                continue
            d, b, fields = _aggregate(stamps, values, day_number, n_bars, bar_minutes, B)
            for j, f in enumerate(BAR_FIELDS):
                arrays[f][d, b, k] = fields[:, j]
        for f in BAR_FIELDS:
            if prefix == "f_" and f == "n":
                continue
            out[prefix + f] = arrays[f]
    return out


def _cache_dir(bar_minutes: int) -> Path:
    return stocks.ROOT / f"bars{bar_minutes}"


def load_year_bars(year: int, bar_minutes: int = 30, rebuild: bool = False) -> dict:
    """One year of bars for every key with a recorded 15-minute file and every fund with a one-minute file, from
    the cache (rebuilt when any input file changed). Returns {"days", "keys", "funds", "k_<field>", "f_<field>"}."""
    inputs, digest = _year_inputs(year, bar_minutes)
    path = _cache_dir(bar_minutes) / f"{year}.npz"
    if path.exists() and not rebuild:
        with np.load(path, allow_pickle=True) as z:
            if str(z["digest"]) == digest:
                return {name: z[name] for name in z.files if name != "digest"}
    data = _build_year(year, bar_minutes, inputs)
    path.parent.mkdir(parents=True, exist_ok=True)
    scratch = path.with_name(path.stem + ".tmp.npz")
    np.savez_compressed(scratch, digest=np.array(digest), **data)
    os.replace(scratch, path)
    return data


def _universe(days: pd.DatetimeIndex, table: pd.DataFrame, top: pd.DataFrame) -> tuple[list, np.ndarray, np.ndarray]:
    """(keys ever ranked in the span, U, rank) for those keys over the days."""
    months = days.strftime("%Y-%m")
    top = top[top["month"].isin(set(months))]
    keys = sorted(top["key"].unique())
    col = {k: i for i, k in enumerate(keys)}
    D, K = len(days), len(keys)
    U = np.zeros((D, K))
    rank = np.full((D, K), np.nan)
    rows_of = {m: np.flatnonzero(months == m) for m in np.unique(months)}
    for month, group in top.groupby("month"):
        rows = rows_of.get(month)
        if rows is None or not len(rows):
            continue
        cols = np.array([col[k] for k in group["key"]])
        rank[np.ix_(rows, cols)] = group["rank"].to_numpy(dtype=float)[None, :]
    spells = table.set_index("key")
    start = pd.DatetimeIndex(spells.loc[keys, "start"]).to_numpy() if K else np.array([], dtype="datetime64[ns]")
    end = pd.DatetimeIndex(spells.loc[keys, "end"]).to_numpy() if K else np.array([], dtype="datetime64[ns]")
    dv = days.to_numpy()[:, None]
    end = np.where(pd.isna(end), np.datetime64("2262-01-01"), end).astype("datetime64[ns]")
    covered = (dv >= start[None, :]) & (dv < end[None, :])
    U[:] = np.isfinite(rank) & covered
    # the known gaps of the member list: spells whose early sessions have no bars, left out for those months
    if stocks.GAPS_FILE.exists():
        for g in json.loads(stocks.GAPS_FILE.read_text()).get("members_mostly_without_daily_bars", []):
            if g["key"] in col:
                lo, hi = pd.Timestamp(g["first_missing"]).strftime("%Y-%m"), pd.Timestamp(g["last_missing"]).strftime("%Y-%m")
                U[(months >= lo) & (months <= hi), col[g["key"]]] = 0.0
    return keys, U, rank


def _estimate_bytes(D: int, B: int, K: int) -> int:
    return 8 * (len(BAR_FIELDS) * D * B * K + (len(KEY_FIELDS) + len(READ_AHEAD)) * D * K
                + len(FUNDS) * (6 * D * B + 4 * D) + 10 * D)


def build_stock_panel(start, end, bar_minutes: int = 30, keys=None, history_from=None, *, allow_missing: bool = False,
                      verbose: bool = False, source: PanelSource | None = None, decision_day=None) -> StockPanel:
    """The stock panel for the sessions from `history_from` (default `start`) to `end`, from the cached files.

    keys defaults to every key with U = 1 on any session of the panel. A needed file that is not stored (a daily
    file, a c_all file, a 15-minute file of a year in the key's download plan, a fund's files) raises
    MissingStockData, unless allow_missing=True (for tests): then the panel is built with what there is and
    `meta["missing"]` lists the rest. The builder refuses a panel that would need more than 3 GB (PanelTooLarge),
    and a fund whose bars and official open and close are on different price scales (FundScaleError, notes P15).
    meta also records "start" (the first scored session), "history_from", "end" and "corrections_sha" (the version
    of the corrections table the corporate actions used; the bar cache does not depend on it, the panel's split,
    dividend, spin_value, night and exdate fields do).

    `source` (default: the research caches) says where the inputs are read; the stock bot passes its own. With
    `decision_day` (a session of the panel) the panel is the one a live decision sees at 15:47 that day: the
    conventions-1.5 and 1.6 rules use no data of that day or later (its volume is not known yet), its bars that
    stop by 15:30 are cleared when the last of them has no trade, and mask_for_decision() is applied."""
    if int(bar_minutes) not in (15, 30):
        raise ValueError("bar_minutes must be 30 or 15")
    bar_minutes = int(bar_minutes)
    first = pd.Timestamp(history_from if history_from is not None else start)
    if first > pd.Timestamp(start):
        raise ValueError("history_from must be on or before start")
    days = cal.sessions(first, pd.Timestamp(end))
    if len(days) == 0:
        raise ValueError("no exchange session between those dates")
    B = SESSION_MINUTES // bar_minutes
    feed = source if source is not None else PanelSource()
    dday = None
    if decision_day is not None:
        dday = pd.Timestamp(decision_day).normalize()
        if dday not in days:
            raise ValueError(f"the decision day {dday.date()} is not a session of the panel")
    table = feed.spells()
    top = feed.top200()
    ranked, U_ranked, rank_ranked = _universe(days, table, top)
    known_keys = set(table["key"])
    if keys is None:
        keys = [k for i, k in enumerate(ranked) if U_ranked[:, i].any()]
    else:
        keys = [str(k) for k in keys]
        unknown = sorted(set(keys) - known_keys)
        if unknown:
            raise ValueError(f"not stock keys of qlab.data.stocks.spells(): {unknown[:10]}")
    D, K = len(days), len(keys)
    need = _estimate_bytes(D, B, K)
    if need > MAX_PANEL_BYTES:
        raise PanelTooLarge(f"the panel ({D} sessions x {B} bars x {K} keys) would need about {need / 2**30:.1f} GB; "
                            f"the limit is {MAX_PANEL_BYTES / 2**30:.0f} GB. Build a shorter span or fewer keys.")
    missing: list[str] = []

    def lack(what: str) -> None:
        if not allow_missing:
            raise MissingStockData(f"{what} is not stored. The panel needs it; build with allow_missing=True only in "
                                   "tests.")
        missing.append(what)

    # ---------------------------------------------------------------- universe
    col = {k: i for i, k in enumerate(ranked)}
    U = np.zeros((D, K))
    rank = np.full((D, K), np.nan)
    for j, k in enumerate(keys):
        if k in col:
            U[:, j], rank[:, j] = U_ranked[:, col[k]], rank_ranked[:, col[k]]

    # ---------------------------------------------------------------- daily bars and corporate actions
    # the whole history, for the sectors: from a window before the first daily bar, so that a month whose 120
    # sessions reach back before it still counts the sessions it has (at least 80 are needed)
    full = cal.sessions(min(pd.Timestamp(stocks.DAILY_FROM), days[0]) - pd.Timedelta(days=200), days[-1])
    full_pos = full.get_indexer(days)
    O, H, L, C, V, VW = (np.full((D, K), np.nan) for _ in range(6))
    split, dividend, spin = np.ones((D, K)), np.zeros((D, K)), np.zeros((D, K))
    C_full = np.full((len(full), K), np.nan)
    split_full, div_full, spin_full = np.ones((len(full), K)), np.zeros((len(full), K)), np.zeros((len(full), K))
    first_night = np.full(K, np.nan)
    spin_checked = True
    quiet_days: dict[int, np.ndarray] = {}        # key column -> panel sessions whose daily bar had no volume
    volume_history: dict[int, tuple] = {}         # key column -> (sessions with a daily bar, their volumes)
    for j, k in enumerate(keys):
        frame = feed.daily(k)
        if frame is None:
            lack(f"the daily file of {k} ({feed.daily_path(k)})")
            continue
        if frame.empty:
            continue
        try:
            events = feed.actions(k, frame, require_spin_offs=True)
        except actions.MissingSpinOffData:
            lack(f"the c_all file of {k} ({actions.all_adjusted_path(k)}), needed for its spin-offs")
            events = feed.actions(k, frame, require_spin_offs=False)
            spin_checked = False
        quiet = no_volume(frame)                  # 1.5: a daily bar with no volume is no daily bar (the corporate
        if dday is not None:                      # actions above are read from the file as it is stored); a
            quiet &= frame.index < dday           # decision day's volume is not known yet
        if quiet.any():
            frame = frame.copy()
            frame.loc[quiet, list(DAILY_COLUMNS)] = np.nan
            inside = frame.index[quiet.to_numpy()].intersection(days)
            if len(inside):
                quiet_days[j] = days.get_indexer(inside)
        traded_days = frame["v"].gt(0).to_numpy().copy()   # the key's own sessions with a daily bar (usual_volume)
        if dday is not None:
            traded_days &= np.asarray(frame.index < dday)
        volume_history[j] = (frame.index[traded_days].to_numpy(dtype="datetime64[ns]"),
                             frame["v"].to_numpy(dtype=float)[traded_days])
        f = frame.reindex(days)
        for target, name in ((O, "o"), (H, "h"), (L, "l"), (C, "c"), (V, "v"), (VW, "vw")):
            target[:, j] = f[name].to_numpy(dtype=float)
        ff = frame["c"].reindex(full).to_numpy(dtype=float)
        C_full[:, j] = ff
        if len(events):
            ev = events.set_index("date")
            pos = full.get_indexer(ev.index)
            ok = pos >= 0
            split_full[pos[ok], j] = ev["split"].to_numpy()[ok]
            div_full[pos[ok], j] = ev["dividend"].to_numpy()[ok]
            spin_full[pos[ok], j] = ev["spin_value"].to_numpy()[ok]
    split[:], dividend[:], spin[:] = split_full[full_pos], div_full[full_pos], spin_full[full_pos]
    if full_pos[0] > 0:                                                 # the first session's night, from the file
        p = full_pos[0]
        with np.errstate(all="ignore"):
            first_night = O[0] / ((C_full[p - 1] - div_full[p] - spin_full[p]) / split_full[p]) - 1.0

    # ---------------------------------------------------------------- bars, from the yearly cache
    n_bars = _sessions_and_bars(days, bar_minutes)
    bar = {f: np.full((D, B, K), 0.0 if f in BAR_COUNT_FIELDS else np.nan) for f in BAR_FIELDS}
    fund_bar = {f: np.full((D, B, len(FUNDS)), 0.0 if f in BAR_COUNT_FIELDS else np.nan) for f in FundRef.BAR}
    plan = feed.minute_plan(top).set_index("key")
    years_needed = {k: set(plan.loc[k, "years"]) if k in plan.index else set() for k in keys}
    key_col = {k: j for j, k in enumerate(keys)}
    day_secs = days.as_unit("s").asi8
    with_file = np.zeros((D, K), dtype=bool)      # the key has a 15-minute file for that session's year
    for year in sorted(set(days.year)):
        data = feed.year_bars(int(year), bar_minutes)
        rows_panel = np.flatnonzero(days.year == year)
        rows_cache = np.searchsorted(data["days"], day_secs[rows_panel])
        have = set(data["keys"].tolist())
        for k in keys:
            if int(year) in years_needed[k] and k not in have:
                lack(f"the 15-minute bars of {k} for {year} ({stocks.BARS15_DIR / k / f'{year}.csv.gz'})")
        src = [i for i, k in enumerate(data["keys"].tolist()) if k in key_col]
        dst = [key_col[data["keys"][i]] for i in src]
        if src:
            for f in BAR_FIELDS:
                block = data["k_" + f][rows_cache][:, :, src]
                bar[f][np.ix_(rows_panel, np.arange(B), dst)] = block
            with_file[np.ix_(rows_panel, dst)] = True
        fund_have = data["funds"].tolist()
        for fi, fund in enumerate(FUNDS):
            if fund not in fund_have:
                lack(f"the one-minute bars of fund {fund} for {year}")
                continue
            i = fund_have.index(fund)
            for f in FundRef.BAR:
                fund_bar[f][rows_panel, :, fi] = data["f_" + f][rows_cache][:, :, i]
        del data
        if verbose:
            print(f"  bars {year}: {len(src)} keys", flush=True)

    # ---------------------------------------------------------------- conventions 1.6: outage days
    stop = _stop_early(bar["o"], bar["c"], n_bars, bar_minutes, O > 0)      # 1.5's rule, on the bars as stored
    if dday is not None:                          # a decision day: no rule may see its last half hour (below)
        stop[days >= dday] = False
    counted = stop & with_file                    # not the years a key has no 15-minute file for (P2)
    outage = np.zeros((D, K), dtype=bool)
    for d, j in zip(*np.nonzero(counted)):
        if j in volume_history:
            usual = usual_volume(*volume_history[j], days[d])
            outage[d, j] = bool(np.isfinite(usual) and V[d, j] < OUTAGE_SHARE * usual)
    if outage.any():                              # no daily bar, exactly as for a daily bar with no volume
        for arr in (O, H, L, C, V, VW):
            arr[outage] = np.nan
        rows, cols = np.nonzero(outage)
        C_full[full_pos[rows], cols] = np.nan
        first_night = np.where(outage[0], np.nan, first_night)

    # ---------------------------------------------------------------- funds, sectors, calendar, aux
    ref = {}
    fund_returns = {}
    for fi, fund in enumerate(FUNDS):
        try:
            frame = feed.fund_daily(fund)
        except Exception:  # noqa: BLE001 - a missing fund file is reported below
            lack(f"the daily file of fund {fund}")
            frame = None
        if frame is None:
            fo = fc = night = dayr = np.full(D, np.nan)
        else:
            from ..intraday.panel import exact_daily_returns
            night_s, whole_s = exact_daily_returns(frame)
            fund_returns[fund] = whole_s.reindex(full).to_numpy(dtype=float)
            f = frame.reindex(days)
            # The daily file (Yahoo) is adjusted for splits and the one-minute bars are raw, so the official open
            # and close are put back on the raw scale with the file's own `split` column: a price before a split
            # times every later split ratio, as qlab.data.minute.check does (engine notes P15). Without this, five
            # sector funds that split 2-for-1 on 2025-12-05 had bars at twice their open and close.
            to_raw = _later_splits(frame).reindex(days).to_numpy(dtype=float)
            fo = f["open"].to_numpy(dtype=float) * to_raw
            fc = f["close"].to_numpy(dtype=float) * to_raw
            night = night_s.reindex(days).to_numpy(dtype=float)
            with np.errstate(all="ignore"):
                dayr = fc / fo - 1.0
        ref[fund] = FundRef(*(fund_bar[f][:, :, fi] for f in FundRef.BAR), fo, fc, night, dayr)
        _check_fund_scale(fund, ref[fund], n_bars)
    sector = _sectors(days, full, C_full, split_full, div_full, spin_full, fund_returns)
    known = _known(days, n_bars, B, keys, table, split, dividend, spin)
    aux = feed.aux(days)
    panel = StockPanel(days, keys, bar["o"], bar["h"], bar["l"], bar["c"], bar["v"], O, C, n_bars,
                       bar_minutes=bar_minutes, n=bar["n"], vw=bar["vw"], H=H, L=L, V=V, VW=VW, split=split,
                       dividend=dividend, spin_value=spin, U=U, rank=rank, sector=sector, ref=ref, known=known, aux=aux)
    night0 = np.where(np.isfinite(first_night), first_night, np.nan)
    panel.night[0] = night0
    # conventions 1.5: a day without a daily bar holds no bars either; a day whose bars stop early holds none
    quiet = np.zeros((D, K), dtype=bool)
    for j, rows in quiet_days.items():
        quiet[rows, j] = True
    quiet_with_bars = _clear_bars(panel, quiet)
    cut = _clear_bars(panel, stop)                      # key-days whose earlier bars were removed (outages included)
    live_cleared = 0
    if dday is not None:
        d = int(days.get_loc(dday))
        mask_for_decision(panel, d, feed.unknown_actions())
        # 1.5 as far as 15:47 can tell: no trade in the last bar that ends by 15:30 clears the key's bars that day
        last = int(decision_bars(n_bars[d:d + 1], bar_minutes)[0]) - 1
        traded = np.isfinite(panel.o[d]) | np.isfinite(panel.c[d])
        late = traded[last] if last >= 0 else np.zeros(K, dtype=bool)
        early = np.zeros((D, K), dtype=bool)
        early[d] = panel.has_daily()[d] & ~late
        live_cleared = _clear_bars(panel, early)
    inside_u = panel.U == 1
    panel.meta = {"start": str(pd.Timestamp(start).date()), "history_from": str(first.date()),
                  "end": str(days[-1].date()), "bar_minutes": bar_minutes, "missing": missing,
                  "spin_offs_checked": spin_checked and not any("c_all" in m for m in missing),
                  "corrections_sha": actions.corrections_sha(), "conventions": CONVENTIONS,
                  "no_volume_days": _day_counts(quiet, inside_u, days, keys, extra={"with_bars": quiet_with_bars}),
                  "bars_stopped_early": _day_counts(counted, inside_u, days, keys, extra={"with_earlier_bars": cut}),
                  "outage_days": _day_counts(outage, inside_u, days, keys, extra={"by_date": {
                      str(days[d].date()): int(outage[d].sum()) for d in np.flatnonzero(outage.any(axis=1))}}),
                  "source": "15-minute bars (qlab.data.stocks.load_bars15); daily files; c_all files; "
                            "data/reference/sp500/action_corrections.csv"}
    if dday is not None:
        panel.meta["decision_day"] = str(dday.date())
        panel.meta["decision_bars_cleared"] = int(live_cleared)
    if source is not None:
        panel.meta["panel_source"] = type(source).__name__
    return panel


def _day_counts(mask: np.ndarray, universe: np.ndarray, days, keys, extra: dict | None = None) -> dict:
    """The meta record of a conventions-1.5 rule: key-days in all and inside the universe (U = 1), the sessions with
    one inside the universe and how many there, and each universe key-day when there are few."""
    inside = mask & universe
    out = {"key_days": int(mask.sum()), "universe_key_days": int(inside.sum()),
           "universe_by_date": {str(days[d].date()): int(inside[d].sum()) for d in np.flatnonzero(inside.any(axis=1))}}
    if inside.sum() <= 50:
        out["universe_cases"] = [[keys[k], str(days[d].date())] for d, k in zip(*np.nonzero(inside))]
    out.update(extra or {})
    return out


def _sectors(days, full, C_full, split_full, div_full, spin_full, fund_returns) -> np.ndarray:
    """D x K: for each month, the sector fund whose close-to-close total returns over the 120 sessions before the
    month's first session correlate most with the key's (at least 80 sessions in common), else -1."""
    D, K = len(days), C_full.shape[1]
    out = np.full((D, K), -1, dtype=np.int64)
    with np.errstate(all="ignore"):
        tr = np.full(C_full.shape, np.nan)
        tr[1:] = C_full[1:] / ((C_full[:-1] - div_full[1:] - spin_full[1:]) / split_full[1:]) - 1.0
    tr[~np.isfinite(tr)] = np.nan
    funds = [f for f in SECTOR_FUNDS if f in fund_returns]
    if not funds or not K:
        return out
    Y = np.column_stack([fund_returns[f] for f in funds])
    fund_index = np.array([SECTOR_FUNDS.index(f) for f in funds])
    months = days.to_period("M")
    for month in months.unique():
        rows = np.flatnonzero(months == month)
        first_session = cal.sessions(month.start_time, month.end_time)[0]
        pos = full.searchsorted(first_session)
        lo = pos - SECTOR_WINDOW
        if lo < 0:
            continue
        x, y = tr[lo:pos], Y[lo:pos]
        best = np.full(K, -np.inf)
        choice = np.full(K, -1)
        for j in range(y.shape[1]):
            r = _pairwise_corr(x, y[:, j])
            better = np.isfinite(r) & (r > best)
            best[better], choice[better] = r[better], fund_index[j]
        out[rows] = choice[None, :]
    return out


def _pairwise_corr(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Correlation of each column of x with y over the rows where both exist; NaN with fewer than 80 of them."""
    m = np.isfinite(x) & np.isfinite(y)[:, None]
    n = m.sum(axis=0)
    xm, ym = np.where(m, x, 0.0), np.where(m, y[:, None], 0.0)
    with np.errstate(all="ignore"):
        mx, my = xm.sum(0) / n, ym.sum(0) / n
        dx, dy = np.where(m, x - mx, 0.0), np.where(m, y[:, None] - my, 0.0)
        r = (dx * dy).sum(0) / np.sqrt((dx * dx).sum(0) * (dy * dy).sum(0))
    r[n < SECTOR_MIN_COMMON] = np.nan
    return r


def _known(days, n_bars, B, keys, table, split, dividend, spin) -> dict:
    from ..strategies.incubator import load_fomc_dates, load_macro_dates

    def flags(dates) -> np.ndarray:
        return days.isin(pd.DatetimeIndex(dates)).astype(np.float64)

    pos = cal.month_positions(days)
    known = {"early_close": (n_bars < B).astype(np.float64), "fomc": flags(load_fomc_dates()),
             "cpi": flags(load_macro_dates(("CPI",))), "empsit": flags(load_macro_dates(("EMPSIT",))),
             "opex": flags(cal.opex_days(days[0], days[-1])),
             "month_end": (pos["from_end"].to_numpy() == 1).astype(np.float64)}
    known["exdate"] = ((split != 1.0) | (dividend > 0) | (spin > 0)).astype(np.float64)
    D, K = len(days), len(keys)
    added, removed = np.zeros((D, K)), np.zeros((D, K))
    spells = table.set_index("key")
    position = {day: i for i, day in enumerate(days)}
    for j, k in enumerate(keys):
        s, e = pd.Timestamp(spells.loc[k, "start"]), spells.loc[k, "end"]
        first = cal.sessions(s, s + pd.Timedelta(days=10))
        if len(first) and first[0] in position:                 # the spell's first session is on the panel
            added[position[first[0]], j] = 1.0
        if pd.notna(e):
            e = pd.Timestamp(e)
            last = cal.sessions(e - pd.Timedelta(days=10), e - pd.Timedelta(days=1))
            if len(last) and last[-1] in position:               # its last session (the end is exclusive)
                removed[position[last[-1]], j] = 1.0
    known["added"], known["removed"] = added, removed
    return known


def _aux(days: pd.DatetimeIndex) -> dict:
    out = {}
    try:
        out["VIX"] = store.load("VIX")["close"].reindex(days).to_numpy(dtype=float)
    except Exception:  # noqa: BLE001 - optional series, as in the daily panel
        out["VIX"] = np.full(len(days), np.nan)
    try:
        irx = store.load("^IRX")["close"]
        grid = cal.sessions(min(irx.index[0], days[0]), days[-1])
        rate = (irx.reindex(grid).ffill() / 100.0).clip(lower=0.0).reindex(days)
        out["rf"] = rate.fillna(0.0).to_numpy(dtype=float)
    except Exception:  # noqa: BLE001
        out["rf"] = np.zeros(len(days))
    return out
