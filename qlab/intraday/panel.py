"""The minute panel: one-minute bars for D sessions, laid out on a fixed grid.

Every session has the same number of minute slots (390 for real data: 09:30 to 16:00 New
York time). Minute m of a day is the bar that starts m minutes after 09:30. A session uses
only its first n_minutes[d] slots (210 for a 13:00 close); the slots after that are outside
the session and hold no data.

Nothing is filled in the observed fields. A minute in which the symbol did not trade has
NaN prices and zero volume.

What a rule may read: o, h, l, c, vw, v and px(), each only up to the minute before the one
it is deciding for (section 3 of research/CONVENTIONS-INTRADAY.md).

    fill_open(), last_price() and first_trade_minute() belong to the engine. A rule cannot
    read them. Before a symbol's first trade of the day fill_open() holds a price from the
    future (the order waits for the first open), last_price() is the end of the day, and
    first_trade_minute() says when the open will come.
    A rule is handed panel.for_rules(): the same data, read-only, on which those three raise.

Prices and volumes are raw: not adjusted for splits or dividends. So values of two
different days must never be compared directly (a split or a dividend would look like a
move). Three daily fields from the daily store link the days:
    overnight      the total-return night return of day d (previous close to this open).
                   Yesterday's close on today's price scale is
                   o[d, first traded minute] / (1 + overnight[d]).
    day_return     the total-return close-to-close return of day d.
    split_factor   the product of every split ratio that took effect on or before day d
                   (1.0 before the first split). It only counts splits so far, so it says
                   nothing about the future. A raw volume of day a is put on day b's share
                   basis by multiplying it by split_factor[b] / split_factor[a]; a raw price
                   by multiplying it by split_factor[a] / split_factor[b]. Its level depends
                   on where the panel starts (1.0 on the first session): only ratios between
                   two days mean anything, and those do not depend on the start.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .. import cal
from ..data import minute, sources, store
from ..data.panel import build_panel

SESSION_MINUTES = 390            # 09:30 to 16:00 New York time
EARLY_CLOSE_MINUTES = 210        # 09:30 to 13:00
OPEN_MINUTE_OF_DAY = 9 * 60 + 30
PRICE_FIELDS = ("o", "h", "l", "c", "vw")
OBSERVED_FIELDS = (*PRICE_FIELDS, "v")                          # one value per day, minute and symbol
DAILY_FIELDS = ("overnight", "day_return", "split_factor")      # one value per day and symbol


class MinutePanel:
    """Observed one-minute bars for D sessions, M minute slots and N symbols.

    days            D sessions (pandas DatetimeIndex, no time zone, increasing)
    symbols         N tickers
    n_minutes       D integers: the session's length in minutes (1 to M)
    o, h, l, c, vw  D x M x N raw prices (vw: the bar's volume-weighted average price);
                    NaN where no trade or beyond the session's last minute
    v               D x M x N shares traded; 0 where no trade or beyond the last minute
    overnight       D x N total-return night return of day d (previous close to this open); NaN if unknown
    day_return      D x N total-return close-to-close return of day d; NaN if unknown
    split_factor    D x N product of every split ratio that took effect on or before day d (1.0
                    before the first split): the splits so far, nothing about the future
    aux             dict of daily pandas Series indexed by days; aux[name][d] is day d's own closing value
    known           dict of daily pandas Series indexed by days: calendar facts published in advance;
                    known[name][d] is about day d and may be used on day d

    M is whatever the arrays have: 390 for real data, and tests may use fewer slots. Anything
    passed in at or beyond n_minutes[d] is outside the session and is blanked (in a copy).
    """

    def __init__(self, days, symbols, o, h, l, c, v, n_minutes, vw=None, overnight=None, day_return=None,
                 split_factor=None, aux=None, known=None):
        self.days = pd.DatetimeIndex(days)
        if self.days.tz is not None:
            raise ValueError("days must have no time zone")
        if not (self.days.is_monotonic_increasing and self.days.is_unique):
            raise ValueError("days must be increasing, with no repeats")
        self.symbols = list(symbols)
        if len(set(self.symbols)) != len(self.symbols):
            raise ValueError("symbols must not repeat")
        D, N = len(self.days), len(self.symbols)

        arrays = {}
        for name, given in (("o", o), ("h", h), ("l", l), ("c", c), ("v", v), ("vw", vw)):
            if given is None and name == "vw":              # only vw may be left out
                continue
            arr = np.asarray(given, dtype=np.float64)
            if arr.ndim != 3 or arr.shape[0] != D or arr.shape[2] != N:
                raise ValueError(f"{name} has shape {arr.shape}; expected ({D}, minutes, {N})")
            arrays[name] = arr
        M = arrays["o"].shape[1]
        if "vw" not in arrays:
            arrays["vw"] = np.full((D, M, N), np.nan)
        if any(arr.shape[1] != M for arr in arrays.values()):
            raise ValueError("o, h, l, c, v and vw must have the same number of minute slots")

        nm = np.asarray(n_minutes)
        if nm.ndim == 0:
            nm = np.full(D, nm)
        if nm.shape != (D,):
            raise ValueError(f"n_minutes has shape {nm.shape}; expected ({D},)")
        if not np.issubdtype(nm.dtype, np.integer):
            if not np.all(nm == np.round(nm)):          # also refuses NaN
                raise ValueError("n_minutes must be whole numbers")
        nm = nm.astype(np.int64)
        if D and (nm.min() < 1 or nm.max() > M):
            raise ValueError(f"n_minutes must be between 1 and the number of minute slots ({M})")
        self.n_minutes = nm

        outside = self._outside(M)
        if outside.any():
            for name in PRICE_FIELDS:
                if not np.isnan(arrays[name][outside]).all():
                    arrays[name] = arrays[name].copy()          # never change the caller's array
                    arrays[name][outside] = np.nan
            if (arrays["v"][outside] != 0).any():
                arrays["v"] = arrays["v"].copy()
                arrays["v"][outside] = 0.0
        self.o, self.h, self.l, self.c, self.vw, self.v = (arrays[k] for k in OBSERVED_FIELDS)

        def per_day(name: str, given, missing: float) -> np.ndarray:
            if given is None:
                return np.full((D, N), missing)
            arr = np.asarray(given, dtype=np.float64)
            if arr.ndim == 1 and N == 1:
                arr = arr[:, None]
            if arr.shape != (D, N):
                raise ValueError(f"{name} has shape {arr.shape}; expected ({D}, {N})")
            return arr

        self.overnight = per_day("overnight", overnight, np.nan)
        self.day_return = per_day("day_return", day_return, np.nan)
        self.split_factor = per_day("split_factor", split_factor, 1.0)

        def daily_series(label: str, given) -> dict[str, pd.Series]:
            out = {}
            for name, series in (given or {}).items():
                if isinstance(series, pd.Series):
                    out[name] = series if series.index.equals(self.days) else series.reindex(self.days)
                else:
                    values = np.asarray(series)
                    if values.shape != (D,):
                        raise ValueError(f"{label}[{name!r}] has shape {values.shape}; expected ({D},)")
                    out[name] = pd.Series(values, index=self.days, name=name)
            return out

        self.aux: dict[str, pd.Series] = daily_series("aux", aux)
        self.known: dict[str, pd.Series] = daily_series("known", known)

    def __repr__(self) -> str:
        span = f"{self.days[0].date()} .. {self.days[-1].date()}" if len(self.days) else "empty"
        return f"MinutePanel({len(self.days)} sessions, {self.o.shape[1]} minute slots, {self.symbols}, {span})"

    # ------------------------------------------------------------ the session mask
    def _outside(self, n_slots: int | None = None) -> np.ndarray:
        """D x M, True at minute slots at or beyond the session's last minute."""
        M = self.o.shape[1] if n_slots is None else n_slots
        return np.arange(M)[None, :] >= self.n_minutes[:, None]

    # ------------------------------------------------------------ helpers of section 2
    def px(self) -> np.ndarray:
        """D x M x N: the last traded price so far today.

        The close `c` carried forward within the day. NaN before the day's first trade and
        beyond the session's last minute. px[d, m] includes minute m's own bar, so a rule may
        use it for W[d, m+1] at the earliest.
        """
        c = self.c
        out = np.empty_like(c)
        for i in range(c.shape[2]):                     # each column of the frame is one day: carried down its minutes
            out[:, :, i] = pd.DataFrame(c[:, :, i].T).ffill().to_numpy().T
        if (self.n_minutes < c.shape[1]).any():
            out[self._outside()] = np.nan               # not carried past the session's last minute
        return out

    def fill_open(self) -> np.ndarray:
        """For the engine only; a rule cannot read it. D x M x N: the price a market order
        sent at the start of minute m is assumed to get, before costs.

        o[d, m] if that minute has a trade. Otherwise the last traded price before m today
        (px at m-1). If there has been no trade yet today, the open of the first later minute
        that has one: the order waits. NaN beyond the last minute, and NaN for a whole day in
        which the symbol never trades.
        """
        return self._fill_open(self.px())

    def last_price(self) -> np.ndarray:
        """For the engine only; a rule cannot read it. D x N: the last traded price of the
        session (px at the session's last minute)."""
        return self._last_price(self.px())

    def first_trade_minute(self) -> np.ndarray:
        """For the engine and the look-ahead test only; a rule cannot read it (it says when the
        open will come). D x N integers: the first minute of the day with a trade, or -1 if
        there is none."""
        traded = ~np.isnan(self.o) & ~self._outside()[:, :, None]
        return np.where(traded.any(axis=1), traded.argmax(axis=1), -1)

    def _fill_open(self, px: np.ndarray) -> np.ndarray:
        o = self.o
        M = o.shape[1]
        outside = self._outside()
        traded = ~np.isnan(o) & ~outside[:, :, None]
        before = np.full_like(px, np.nan)                 # px at m-1: the last trade before minute m
        before[:, 1:] = px[:, :-1]
        ahead = np.where(traded, np.arange(M)[None, :, None], M)       # first minute at or after m with a trade
        ahead = np.minimum.accumulate(ahead[:, ::-1], axis=1)[:, ::-1]
        waiting = np.take_along_axis(o, np.minimum(ahead, M - 1), axis=1)
        waiting[ahead >= M] = np.nan
        out = np.where(traded, o, np.where(np.isnan(before), waiting, before))
        out[outside] = np.nan
        return out

    def _last_price(self, px: np.ndarray) -> np.ndarray:
        return px[np.arange(len(self.days)), self.n_minutes - 1]

    # ------------------------------------------------------------ what a rule is handed
    def for_rules(self) -> "MinutePanel":
        """A view of the same data for a rule: nothing is copied, the arrays cannot be written
        to, and fill_open(), last_price() and first_trade_minute() raise RuntimeError. The
        look-ahead test, the twin test's custom twins and every runner hand a rule this view,
        never the full panel."""
        return self._view(0, len(self.days), for_rules=True)

    def _view(self, a: int, b: int, for_rules: bool = False, aux: dict | None = None) -> "MinutePanel":
        """Sessions a to b-1 without copying: read-only windows on this panel's own arrays, which
        show whatever is written to those arrays later. (slice_days gives an independent copy.)
        `aux`, when given, replaces this panel's aux series for those sessions."""
        view = object.__new__(_RulesView if for_rules else MinutePanel)
        view.days, view.symbols = self.days[a:b], list(self.symbols)
        for name in (*OBSERVED_FIELDS, *DAILY_FIELDS, "n_minutes"):
            window = getattr(self, name)[a:b]
            window.flags.writeable = False              # this window only: the panel's own array is unchanged
            setattr(view, name, window)
        view.aux = {name: series.iloc[a:b] for name, series in self.aux.items()} if aux is None else dict(aux)
        view.known = {name: series.iloc[a:b] for name, series in self.known.items()}
        return view

    # ------------------------------------------------------------ copies
    def copy(self) -> "MinutePanel":
        """A deep copy: changing it leaves this panel untouched."""
        return self.slice_days(0, len(self.days))

    def truncate_days(self, k: int) -> "MinutePanel":
        """The first k sessions, as an independent copy."""
        if int(k) < 0:
            raise ValueError("k must be 0 or more")
        return self.slice_days(0, int(k))

    def slice_days(self, a: int, b: int) -> "MinutePanel":
        """Sessions a to b-1, as an independent copy. Positions before the first session or
        after the last are cut off at the panel's ends (a negative a means 0, not "from the end")."""
        D = len(self.days)
        a = min(max(int(a), 0), D)
        b = min(max(int(b), a), D)
        return MinutePanel(
            self.days[a:b], list(self.symbols), self.o[a:b].copy(), self.h[a:b].copy(), self.l[a:b].copy(),
            self.c[a:b].copy(), self.v[a:b].copy(), self.n_minutes[a:b].copy(), vw=self.vw[a:b].copy(),
            overnight=self.overnight[a:b].copy(), day_return=self.day_return[a:b].copy(),
            split_factor=self.split_factor[a:b].copy(),
            aux={name: s.iloc[a:b].copy() for name, s in self.aux.items()},
            known={name: s.iloc[a:b].copy() for name, s in self.known.items()})


class _RulesView(MinutePanel):
    """What MinutePanel.for_rules() returns: the panel as a rule may see it."""

    _REFUSAL = ("{}() belongs to the engine and a rule cannot read it: before a symbol's first trade of the day "
                "fill_open() holds a price from the future, last_price() is the end of the day, and "
                "first_trade_minute() says when the open will come. A rule reads o, h, l, c, vw, v and px().")

    def fill_open(self) -> np.ndarray:
        raise RuntimeError(self._REFUSAL.format("fill_open"))

    def last_price(self) -> np.ndarray:
        raise RuntimeError(self._REFUSAL.format("last_price"))

    def _fill_open(self, px: np.ndarray) -> np.ndarray:
        raise RuntimeError(self._REFUSAL.format("fill_open"))

    def _last_price(self, px: np.ndarray) -> np.ndarray:
        raise RuntimeError(self._REFUSAL.format("last_price"))

    def first_trade_minute(self) -> np.ndarray:
        raise RuntimeError(self._REFUSAL.format("first_trade_minute"))

    def for_rules(self) -> "MinutePanel":
        return self

    def slice_days(self, a: int, b: int) -> "MinutePanel":
        """Sessions a to b-1 as an independent copy, still as a rule may see it."""
        return MinutePanel.slice_days(self, a, b).for_rules()


# ---------------------------------------------------------------- building from the cache
def _wall_clock_seconds(index: pd.DatetimeIndex) -> np.ndarray:
    """Seconds since 1970 on the index's own clock (no time-zone shift)."""
    return index.as_unit("s").asi8


def exact_daily_returns(frame: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """One fund's total-return night return (previous close to open) and close-to-close return,
    by session.

    The definition is the daily panel's (qlab/data/panel.py: adjusted open over the previous
    adjusted close, with Yahoo's dividend adjustment, under which an ex-dividend day's previous
    close is the close minus the dividend). It is computed from the file's open, close and
    dividend directly, not from ratios of rounded adjusted closes, which are off by about one
    part in a million. So on a day without a dividend, o[0] / (1 + overnight) is yesterday's close
    to the cent, and a rule comparing a price with that level gets ties right (league-1 audit,
    2026-11-29). Sessions missing from the file give NaN, as in the daily panel."""
    f = frame.reindex(cal.sessions(frame.index[0], frame.index[-1]))
    dividend = f["dividend"].fillna(0.0) if "dividend" in f.columns else 0.0
    previous = f["close"].shift(1) - dividend
    return f["open"] / previous - 1.0, f["close"] / previous - 1.0


EX_DATE_PREFIX = "ex_dividend_or_split_"


def _ex_date_flags(frame: pd.DataFrame, days: pd.DatetimeIndex) -> np.ndarray:
    """1.0 on each session on which the fund goes ex-dividend (the daily file's `dividend` is above
    zero) or a split takes effect (its `split` is a positive ratio other than 1), 0.0 on the other
    sessions the daily file has a row for, and NaN on a session it has no row for (nothing is known
    there). Ex-dividend and split dates are declared before they happen, so the flag is public in
    advance and belongs in `known`."""
    f = frame.reindex(days)
    dividend = f["dividend"].to_numpy(dtype=float) if "dividend" in f.columns else np.zeros(len(days))
    split = f["split"].to_numpy(dtype=float) if "split" in f.columns else np.zeros(len(days))
    flag = (np.nan_to_num(dividend) > 0) | ((np.nan_to_num(split) > 0) & (np.nan_to_num(split) != 1.0))
    return np.where(f["close"].notna().to_numpy(), flag.astype(float), np.nan)


def _daily_side(symbols: list[str], days: pd.DatetimeIndex) -> dict:
    """overnight, day_return and split_factor (D x N) and the VIX close per day, from the daily
    store. A symbol with no daily file keeps NaN returns and a split factor of 1.

    split_factor starts at 1.0 on the panel's first session and is multiplied by each split
    ratio in the daily file's `split` column that takes effect on a later session (a split on
    the first session itself is not counted: nothing before it is on the panel)."""
    D, N = len(days), len(symbols)
    out = {"overnight": np.full((D, N), np.nan), "day_return": np.full((D, N), np.nan),
           "split_factor": np.ones((D, N)), "vix": pd.Series(np.nan, index=days, name="VIX"),
           "ex_date": {sym: np.full(D, np.nan) for sym in symbols}}
    known, frames = [], {}
    for i, sym in enumerate(symbols):
        try:
            frame = store.load(sym)
        except sources.DataError:       # no daily file for this symbol: nothing about it is known
            continue
        known.append(sym)
        frames[sym] = frame
        out["ex_date"][sym] = _ex_date_flags(frame, days)
        if "split" in frame.columns and D:
            ratio = frame["split"].to_numpy(dtype=float)
            ratio = np.where(ratio > 0, ratio, 1.0)                         # a zero (or a blank) means no split that day
            upto = frame.index.searchsorted(days, side="right")             # daily rows dated on or before each session
            since_start = np.r_[1.0, np.cumprod(ratio[upto[0]:])]           # the splits after the panel's first session
            out["split_factor"][:, i] = since_start[upto - upto[0]]         # 1.0 on the first session, whatever came before
    if known:
        for i, sym in enumerate(symbols):
            if sym in known:
                night, whole = exact_daily_returns(frames[sym])
                out["overnight"][:, i] = night.reindex(days).to_numpy(dtype=float)
                out["day_return"][:, i] = whole.reindex(days).to_numpy(dtype=float)
        out["vix"] = build_panel(known).aux["VIX"].reindex(days).astype(float)
    else:
        try:
            out["vix"] = store.load("VIX")["close"].reindex(days).astype(float)
        except Exception:  # noqa: BLE001 - optional series, as in the daily panel
            pass
    return out


def _calendar_facts(days: pd.DatetimeIndex, n_minutes: np.ndarray) -> dict[str, pd.Series]:
    """Facts about each day that were public in advance, as 0/1: an early close, a scheduled Fed
    announcement, a scheduled CPI release, a scheduled Employment Situation release."""
    from ..strategies.incubator import load_fomc_dates, load_macro_dates

    def flags(dates) -> pd.Series:
        return pd.Series(days.isin(dates).astype(np.int64), index=days)

    return {"early_close": pd.Series((n_minutes < SESSION_MINUTES).astype(np.int64), index=days),
            "fomc": flags(load_fomc_dates()), "cpi": flags(load_macro_dates(("CPI",))),
            "empsit": flags(load_macro_dates(("EMPSIT",)))}


def build_minute_panel(symbols: list[str], start: str | None = None, end: str | None = None) -> MinutePanel:
    """The minute panel for these symbols from the cached one-minute bars.

    Sessions run from the first to the last stored day (inside start..end when given), on the
    lab's NYSE calendar. A stored bar goes to the slot of the minute it starts in. Bars stamped
    at or after the session's close are dropped: the 16:00 bar with the closing print, and
    after-hours bars on an early-close day. overnight, day_return, split_factor and aux["VIX"]
    come from the daily store; known holds early_close, fomc, cpi and empsit as 0/1,
    and, since version 1.5, ex_dividend_or_split_<SYMBOL> for each symbol.
    """
    symbols = list(symbols)
    stamps: dict[str, np.ndarray] = {}
    values: dict[str, np.ndarray] = {}
    for sym in symbols:
        bars = minute.load(sym, start, end)
        stamps[sym] = _wall_clock_seconds(bars.index.tz_localize(None))         # New York wall-clock time
        values[sym] = bars[list(OBSERVED_FIELDS)].to_numpy(dtype=np.float64)   # rows x (o, h, l, c, vw, v)
    filled = [s for s in stamps.values() if len(s)]
    if not filled:
        raise ValueError("no minute bars are stored for these symbols in that window")
    first = pd.Timestamp(int(min(s.min() for s in filled)) // 86400 * 86400, unit="s")
    last = pd.Timestamp(int(max(s.max() for s in filled)) // 86400 * 86400, unit="s")
    days = cal.sessions(first, last)
    if len(days) == 0:
        raise ValueError("the stored minute bars fall on no exchange session")

    D, N, M = len(days), len(symbols), SESSION_MINUTES
    n_minutes = np.array([EARLY_CLOSE_MINUTES if cal.is_early_close(day) else SESSION_MINUTES for day in days],
                         dtype=np.int64)
    day_number = _wall_clock_seconds(days) // 86400
    fields = {name: np.full((D, M, N), np.nan) for name in PRICE_FIELDS}
    fields["v"] = np.zeros((D, M, N))
    for i, sym in enumerate(symbols):
        secs, block = stamps.pop(sym), values.pop(sym)                      # released once they are on the grid
        if not len(secs):
            continue
        bar_day = secs // 86400
        m = (secs % 86400) // 60 - OPEN_MINUTE_OF_DAY
        d = np.minimum(np.searchsorted(day_number, bar_day), D - 1)
        keep = (day_number[d] == bar_day) & (m >= 0) & (m < n_minutes[d])   # a session, and inside its hours
        d, m = d[keep], m[keep]
        for j, name in enumerate(OBSERVED_FIELDS):
            fields[name][d, m, i] = block[keep, j]

    daily = _daily_side(symbols, days)
    known = _calendar_facts(days, n_minutes)
    for sym, flag in daily["ex_date"].items():
        known[EX_DATE_PREFIX + sym] = pd.Series(flag, index=days)
    return MinutePanel(days, symbols, fields["o"], fields["h"], fields["l"], fields["c"], fields["v"], n_minutes,
                       vw=fields["vw"], overnight=daily["overnight"], day_return=daily["day_return"],
                       split_factor=daily["split_factor"], aux={"VIX": daily["vix"]}, known=known)
