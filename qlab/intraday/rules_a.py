"""League 1, drafts L01 to L08, as rule classes. PAPER research only: simulated money.

Each class is one DRAFT from research/drafts/league-1/, written to the letter of that draft
under research/CONVENTIONS-INTRADAY.md (version 1.3). The drafts are not registered, and no
class here has been run on real prices for a result. Nothing in this file can send an order.

How to read the code
  Minutes run from 0 (the bar that starts at 09:30) to 389 (the bar that starts at 15:59).
  W[d, m] is the holding DURING minute m. It is bought or sold at the first price of minute
  m, so it may read the bars of minutes 0 to m-1 only. Every decision below is therefore
  built from the bar one minute before the minute it is written to.
  "P[k]" in a draft is the last traded price at the end of minute k (the panel's px()). Here
  it is _last_price_so_far, for one fund at a time.
  A "stop" or a "target" means: the bar closed beyond the level, so the holding ends at the
  next minute. Nothing is filled inside a bar.
  Every rule holds one fund at a time with all of the bot's capital, is flat in minute 0,
  and stands aside on every session that is not full length (390 minutes). Those sessions
  are also left out of each "previous N full-length sessions" window.
  With too little history a rule holds nothing. It never fails for that reason.

Three places where a draft was written before the panel carried a field it needed. The
classes use the field, as section 2 of the conventions asks, and each docstring says so:
  VWAP (L02, L03, L04)   the session VWAP is built from each bar's own volume-weighted
                         price `vw`. The drafts stand the typical price (h + l + c) / 3 in
                         for it, "which the panel does not carry"; here it stands in only
                         for a bar that carries no vw.
  Volume (L06)           opening volumes of different days are put on one share basis with
                         split_factor. The draft compares raw shares.
  Cost per side (L04)    a rule cannot see the engine's cost model, so the draft's side[d]
                         is the conventions' own formula for a one-cent spread at the day's
                         first traded price.

One thing the drafts leave to rounding. Yesterday's close on today's price scale is
C0 = o[f] / (1 + overnight[d]) (L01, L02, L07, L08). That is a floating-point number, equal
to the true close only to about one part in 10^16, so a bar that closes exactly AT
yesterday's close is above or below C0 by rounding alone. The classes compute the drafts'
formula as written and add no tolerance.
"""
from __future__ import annotations

from types import SimpleNamespace

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

from .base import IntradayStrategy
from .panel import SESSION_MINUTES, MinutePanel

FULL = SESSION_MINUTES              # 390 minutes: the only session length these rules trade

# Section 5 of the conventions, for a symbol with no measured half-spread:
# cost per side = max(floor, half of a one-cent spread at the day's first traded price) + extra.
_TICK = 0.01                        # dollars
_FLOOR = 0.15 / 1e4                 # 0.15 basis points
_EXTRA = 0.35 / 1e4                 # 0.35 basis points

_HOLD, _FLAT, _NO_CHANGE = 1, 0, -1     # what one bar tells a rule that keeps its holding between signals


# =====================================================================================
# Shared pieces
# =====================================================================================
def _whole(rule: str, name: str, value, low: int, high: int) -> int:
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, np.integer)) or not low <= value <= high:
        raise ValueError(f"{rule}: {name} must be a whole number from {low} to {high}, not {value!r}")
    return int(value)


def _number(rule: str, name: str, value, low: float | None = None) -> float:
    ok = isinstance(value, (int, float, np.integer, np.floating)) and not isinstance(value, (bool, np.bool_))
    if not ok or not np.isfinite(value) or (low is not None and value < low):
        floor = "" if low is None else f" of at least {low}"
        raise ValueError(f"{rule}: {name} must be a number{floor}, not {value!r}")
    return float(value)


def _yes_no(rule: str, name: str, value) -> bool:
    if not isinstance(value, (bool, np.bool_)):
        raise ValueError(f"{rule}: {name} must be true or false, not {value!r}")
    return bool(value)


def _one_of(rule: str, name: str, value, allowed) -> str:
    if not isinstance(value, str) or value not in allowed:
        raise ValueError(f"{rule}: {name} must be one of {sorted(allowed)}, not {value!r}")
    return value


def _ticker(rule: str, name: str, value) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{rule}: {name} must be a ticker, not {value!r}")
    return value


def _column(panel: MinutePanel, symbol: str) -> int:
    """Where the fund sits on the panel. A panel without it is a wiring mistake, not thin history."""
    try:
        return panel.symbols.index(symbol)
    except ValueError:
        raise ValueError(f"the panel has no {symbol}; it holds {panel.symbols}") from None


def _full_length(panel: MinutePanel) -> np.ndarray:
    """D True/False: sessions of 390 minutes. Every draft stands aside on the others (the
    13:00 closes) and leaves them out of its "previous N full-length sessions"."""
    return panel.n_minutes == FULL


def _last_price_so_far(c: np.ndarray, n_minutes: np.ndarray) -> np.ndarray:
    """The drafts' P, for one fund. c is days x minutes (that fund's closes).

    P[d, k] is the last traded price at the end of minute k: the close carried forward within
    the day, NaN before the day's first trade and beyond the session. These are the same
    numbers as panel.px() for that fund. P[d, k] contains minute k's own bar, so the earliest
    holding it may decide is the one of minute k + 1.
    """
    M = c.shape[1]
    inside = np.arange(M)[None, :] < n_minutes[:, None]
    traded = ~np.isnan(c) & inside
    latest = np.where(traded, np.arange(M)[None, :], -1)        # minute of the latest trade so far
    np.maximum.accumulate(latest, axis=1, out=latest)
    out = np.take_along_axis(c, np.maximum(latest, 0), axis=1)
    out[(latest < 0) | ~inside] = np.nan
    return out


def _first_bar(o: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """For one fund (o is days x minutes): f, the minute of the day's first bar; whether the day
    has a bar at all; and O = o[f], the day's opening price (NaN on a day with no bar).
    f and O belong to the whole day. A decision for minute m may use them only when f < m, so
    that the first bar is already in the past; the same holds for overnight[d]."""
    bar = ~np.isnan(o)
    traded = bar.any(axis=1)
    f = bar.argmax(axis=1)
    return f, traded, np.where(traded, o[np.arange(len(o)), f], np.nan)


def _session_vwap(panel: MinutePanel, i: int) -> np.ndarray:
    """VWAP[d, k] for one fund: the average price paid so far today, weighted by volume.

    The sum over the minutes j <= k of price[j] x v[j], divided by the sum of v[j]. price[j]
    is the bar's own volume-weighted price vw[j]; for a bar that carries none it is the
    drafts' stand-in, the typical price (h[j] + l[j] + c[j]) / 3. A minute without a bar or
    without volume adds nothing. NaN until some volume has traded. VWAP[d, k] contains minute
    k's own bar.

    A weighted average cannot lie outside the prices it is made of, so the result is held
    inside their range so far. That removes rounding and nothing else: after bars that all
    traded at one price the VWAP is exactly that price, and a close at it is not "above VWAP".
    """
    vw, v = panel.vw[:, :, i], panel.v[:, :, i]
    price = np.where(np.isfinite(vw), vw, (panel.h[:, :, i] + panel.l[:, :, i] + panel.c[:, :, i]) / 3.0)
    counted = np.isfinite(price) & (v > 0)
    value = np.cumsum(np.where(counted, price * v, 0.0), axis=1)
    shares = np.cumsum(np.where(counted, v, 0.0), axis=1)
    vwap = np.where(shares > 0, value / np.where(shares > 0, shares, 1.0), np.nan)
    used = np.where(counted, price, np.nan)
    return np.clip(vwap, np.fmin.accumulate(used, axis=1), np.fmax.accumulate(used, axis=1))


def _rows_before(values: np.ndarray, n: int) -> np.ndarray:
    """For every row r of `values`, the n rows before it (r-n to r-1) along a new last axis.
    Where the table has no such row the entry is NaN. Row r itself is never included."""
    values = np.asarray(values, dtype=float)
    blank = np.full((n,) + values.shape[1:], np.nan)
    return sliding_window_view(np.concatenate([blank, values], axis=0), n, axis=0)[:len(values)]


def _mean_of_rows_before(values: np.ndarray, n: int, at_least: int) -> np.ndarray:
    """For every row, the mean of the values in the n rows before it (NaN means "no value").
    NaN when fewer than `at_least` of those rows have a value: rows that do not exist (the
    start of the history) count as rows without one."""
    earlier = _rows_before(values, n)
    known = np.isfinite(earlier)
    count = known.sum(axis=-1)
    total = np.where(known, earlier, 0.0).sum(axis=-1)
    return np.where(count >= at_least, total / np.maximum(count, 1), np.nan)


def _spread_of_rows_before(values: np.ndarray, n: int, at_least: int) -> np.ndarray:
    """For every row, the standard deviation (dividing by the number of values, not by one
    less) of the known values in the n rows before it. NaN when fewer than `at_least` are known."""
    earlier = _rows_before(values, n)
    known = np.isfinite(earlier)
    count = np.maximum(known.sum(axis=-1), 1)
    mean = np.where(known, earlier, 0.0).sum(axis=-1) / count
    off = np.where(known, earlier - mean[..., None], 0.0)
    return np.where(known.sum(axis=-1) >= at_least, np.sqrt((off * off).sum(axis=-1) / count), np.nan)


def _hold_until_told(code: np.ndarray) -> np.ndarray:
    """Days x K True/False: holding or not after each of K bars, for a rule that keeps its
    holding until a bar says otherwise. code[d, k] is what bar k says: _HOLD, _FLAT or
    _NO_CHANGE. The day starts flat."""
    K = code.shape[1]
    told = np.where(code != _NO_CHANGE, np.arange(K)[None, :], -1)      # the latest bar that said something
    np.maximum.accumulate(told, axis=1, out=told)
    return (told >= 0) & (np.take_along_axis(code, np.maximum(told, 0), axis=1) == _HOLD)


def _last_minute_held(beyond: np.ndarray, first_checked: int) -> np.ndarray:
    """D minutes. beyond[d, k] says whether the price at the end of minute first_checked + k
    was beyond the level. The holding ends at the next minute, so the last minute held is the
    first such minute; without one it is the session's last minute (sold at the close)."""
    if beyond.shape[1] == 0:                                # the holding starts in the last minute: nothing to check
        return np.full(beyond.shape[0], FULL - 1)
    return np.where(beyond.any(axis=1), first_checked + beyond.argmax(axis=1), FULL - 1)


def _held_between(enter: np.ndarray, first: int, last: np.ndarray) -> np.ndarray:
    """Days x 390 True/False: on the days flagged in `enter`, the minutes from `first` to last[d]."""
    minute = np.arange(FULL)[None, :]
    return enter[:, None] & (minute >= first) & (minute <= last[:, None])


def _opening_range(o: np.ndarray, l: np.ndarray, c: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """What the first R minutes say (drafts L05 and L06). o, l, c hold those R minutes only:
    days x R for one fund, or days x R x funds.

    usable   minute 0 has a bar, and at most one of the R minutes has none
    up       the range closed above its open, P[R-1] > o[0] (and it has a low to stop at)
    low      LOW: the lowest low of the bars in the range
    """
    R = o.shape[1]
    bar = ~np.isnan(o)
    usable = bar[:, 0] & (bar.sum(axis=1) >= R - 1)
    close = np.full(o[:, 0].shape, np.nan)                  # P[R-1]: the last close inside the range
    for k in range(R):
        close = np.where(np.isnan(c[:, k]), close, c[:, k])
    low = np.fmin.reduce(l, axis=1)
    return usable, (close > o[:, 0]) & np.isfinite(low), low


def _breakout_holding(enter: np.ndarray, c: np.ndarray, n_minutes: np.ndarray, low: np.ndarray, R: int) -> np.ndarray:
    """Days x 390 True/False for one fund per day (c is that fund's closes, days x minutes):
    held from minute R on the days flagged in `enter`; sold at minute m, for m >= R + 1, once
    P[m-1] < LOW; no second entry; otherwise held to the close."""
    P = _last_price_so_far(c, n_minutes)
    broke = P[:, R:FULL - 1] < low[:, None]                 # P[m-1] for m = R+1 .. 389
    return _held_between(enter, R, _last_minute_held(broke, R))


def _cost_per_side(first_price: np.ndarray) -> np.ndarray:
    """Section 5 of the conventions for a fund with no measured half-spread, from the open of
    the day's first bar: max(0.15 bp, half a cent / price) + 0.35 bp, as a fraction."""
    return np.maximum(_FLOOR, 0.5 * _TICK / first_price) + _EXTRA


class _OneFundRule(IntradayStrategy):
    """A rule that trades the one fund named by its `symbol` parameter."""

    @property
    def symbols(self) -> list[str]:
        return [self.params["symbol"]]

    def _as_weights(self, panel: MinutePanel, held: np.ndarray) -> np.ndarray:
        """All of the bot's capital in the fund during the minutes marked in `held` (days x 390)."""
        W = self._zeros(panel)
        W[:, :FULL, 0] = held
        return W


# =====================================================================================
# L01
# =====================================================================================
class FirstHalfHourMomentum(_OneFundRule):
    """Draft L01: own the fund for the last half hour when the first half hour, measured from
    yesterday's close, was up.

    C0 is yesterday's close on today's price scale: o[f] / (1 + overnight[d]), where f is the
    minute of the day's first bar. The signal is r1 = P[signal_end_minute] / C0 - 1, the move
    from yesterday's close to 10:00. If r1 > 0 the weight is 1 in the last `hold_minutes`
    minutes (360 to 389) and 0 otherwise.

    combine_twelfth (neighbour): also needs r12 = P[359] / P[329] - 1 > 0, the half hour from
    15:00 to 15:30.

    No trade when the fund has no bar by minute `signal_end_minute`, when overnight[d] is
    missing, or on a session that is not full length. One signal a day.
    """
    name = "first_half_hour_momentum"
    defaults = {"symbol": "SPY", "signal_end_minute": 29, "hold_minutes": 30, "combine_twelfth": False}
    TWELFTH = (329, 359)            # r12 = P[359] / P[329] - 1

    def __init__(self, **params):
        super().__init__(**params)
        p = self.params
        _ticker(self.name, "symbol", p["symbol"])
        hold = _whole(self.name, "hold_minutes", p["hold_minutes"], 1, FULL - 1)
        _whole(self.name, "signal_end_minute", p["signal_end_minute"], 0, FULL - hold - 1)     # known before the entry
        if _yes_no(self.name, "combine_twelfth", p["combine_twelfth"]) and FULL - hold <= self.TWELFTH[1]:
            raise ValueError(f"{self.name}: combine_twelfth reads the price at the end of minute {self.TWELFTH[1]}, "
                             f"so the holding cannot start before minute {self.TWELFTH[1] + 1} (hold_minutes at most "
                             f"{FULL - self.TWELFTH[1] - 1})")

    def weights(self, panel: MinutePanel) -> np.ndarray:
        p = self.params
        i = _column(panel, p["symbol"])
        full = _full_length(panel)
        if not full.any():
            return self._zeros(panel)
        o = panel.o[:, :, i]
        P = _last_price_so_far(panel.c[:, :, i], panel.n_minutes)
        f, traded, first_open = _first_bar(o)
        gap = panel.overnight[:, i]
        end, start = p["signal_end_minute"], FULL - p["hold_minutes"]
        with np.errstate(divide="ignore", invalid="ignore"):
            c0 = first_open / (1.0 + gap)                   # yesterday's close on today's price scale
            up = P[:, end] / c0 - 1.0 > 0                   # r1 > 0
            if p["combine_twelfth"]:
                a, b = self.TWELFTH
                up &= P[:, b] / P[:, a] - 1.0 > 0           # r12 > 0
        hold = full & traded & (f <= end) & np.isfinite(gap) & up
        held = np.zeros((len(hold), FULL), dtype=bool)
        held[hold, start:] = True
        return self._as_weights(panel, held)


# =====================================================================================
# L02
# =====================================================================================
class NoiseBoundaryMomentum(_OneFundRule):
    """Draft L02: own the fund after it breaks above a band drawn from the open, checked every
    half hour.

    O is the day's opening price o[f]; C0 = O / (1 + overnight[d]) is yesterday's close on
    today's scale. s[d, k] is the average, over the previous `lookback_sessions` full-length
    sessions d', of |P[d', k] / O[d'] - 1|: how far the fund had usually moved from its open
    by that time of day. It needs a value from at least 10 of those sessions. The band is
    U[d, k] = max(O, C0) x (1 + band_mult x s[d, k]).

    Checks are at minutes 30, 60, ..., 360, and each reads minute m-1:
      flat, and P[m-1] > U[d, m-1]: hold from minute m;
      holding, and P[m-1] <= the stop line: sell at minute m. The stop line is
          max(U[d, m-1], VWAP[m-1]) with exit_rule "band_or_vwap" and U[d, m-1] alone with "band".
    Between checks nothing changes. A position open after the 15:30 check is held to the
    close. It may enter again at a later check. Entry does not ask for the price to be above
    VWAP, so a position bought below VWAP is sold at the next check unless the price has risen
    above both lines by then.

    No entry while O, C0 or P[m-1] is undefined (no trade yet, or overnight[d] missing) or s
    is, and no trade on a session that is not full length. Earlier short sessions are skipped
    in the average.

    VWAP here is built from each bar's own `vw` (see the top of this file); the draft uses
    (h + l + c) / 3, which stands in only for a bar without a vw. Should a position ever meet
    a VWAP that does not exist yet (no volume so far), the stop line is the band alone.
    """
    name = "noise_boundary_momentum"
    defaults = {"symbol": "SPY", "lookback_sessions": 14, "band_mult": 1.0, "exit_rule": "band_or_vwap"}
    CHECKS = tuple(range(30, 361, 30))      # the holdings that start at 10:00, 10:30, ..., 15:30
    MIN_SESSIONS = 10                       # "fewer than 10 of the previous 14 full sessions": no entry
    EXIT_RULES = ("band_or_vwap", "band")

    def __init__(self, **params):
        super().__init__(**params)
        p = self.params
        _ticker(self.name, "symbol", p["symbol"])
        _whole(self.name, "lookback_sessions", p["lookback_sessions"], self.MIN_SESSIONS, 10_000)
        _number(self.name, "band_mult", p["band_mult"], 0.0)
        _one_of(self.name, "exit_rule", p["exit_rule"], self.EXIT_RULES)

    def weights(self, panel: MinutePanel) -> np.ndarray:
        p = self.params
        i = _column(panel, p["symbol"])
        full = _full_length(panel)
        if not full.any():
            return self._zeros(panel)
        P = _last_price_so_far(panel.c[:, :, i], panel.n_minutes)
        vwap = _session_vwap(panel, i)
        f, traded, first_open = _first_bar(panel.o[:, :, i])
        read = np.array(self.CHECKS) - 1                    # the minute each check reads
        with np.errstate(divide="ignore", invalid="ignore"):
            c0 = first_open / (1.0 + panel.overnight[:, i])
            away = np.abs(P[:, read] / first_open[:, None] - 1.0)       # |P[d, k] / O[d] - 1| at those minutes
            s = np.full(away.shape, np.nan)
            s[full] = _mean_of_rows_before(away[full], p["lookback_sessions"], self.MIN_SESSIONS)
            band = np.maximum(first_open, c0)[:, None] * (1.0 + p["band_mult"] * s)     # NaN while O, C0 or s is undefined
        held = np.zeros((len(full), FULL), dtype=bool)
        holding = np.zeros(len(full), dtype=bool)
        for j, m in enumerate(self.CHECKS):
            price, upper = P[:, m - 1], band[:, j]
            stop = upper if p["exit_rule"] == "band" else np.fmax(upper, vwap[:, m - 1])
            buy = ~holding & full & traded & (f < m) & (price > upper)     # O and C0 exist once the day has a bar
            sell = holding & (price <= stop)
            holding = (holding | buy) & ~sell
            held[:, m:] = holding[:, None]                  # until the next check says otherwise
        return self._as_weights(panel, held)


# =====================================================================================
# L03
# =====================================================================================
class VwapTrend(_OneFundRule):
    """Draft L03: own the fund in every minute that follows a close above the session's VWAP.

    For every minute m from 1 to 389:
      bar m-1 exists: the weight is 1 when c[m-1] > VWAP[m-1] x (1 + buffer_bp / 10,000) and
          the bot was flat, or when c[m-1] > VWAP[m-1] and the bot was holding; otherwise 0;
      bar m-1 has no trade: the weight is unchanged from minute m-1.
    Minute 0 is flat, and so is the day until the fund first trades. With buffer_bp 0 this is
    "hold if the last close is above VWAP". No trade on a session that is not full length.

    VWAP here is built from each bar's own `vw` (see the top of this file); the draft uses
    (h + l + c) / 3, which stands in only for a bar without a vw.
    """
    name = "vwap_trend"
    defaults = {"symbol": "QQQ", "buffer_bp": 0.0}

    def __init__(self, **params):
        super().__init__(**params)
        _ticker(self.name, "symbol", self.params["symbol"])
        _number(self.name, "buffer_bp", self.params["buffer_bp"], 0.0)

    def weights(self, panel: MinutePanel) -> np.ndarray:
        p = self.params
        i = _column(panel, p["symbol"])
        full = _full_length(panel)
        if not full.any():
            return self._zeros(panel)
        last = slice(0, FULL - 1)                           # bar m-1, for m = 1 .. 389
        bar = ~np.isnan(panel.o[:, last, i])
        c = panel.c[:, last, i]
        vwap = _session_vwap(panel, i)[:, last]
        above = bar & (c > vwap)
        clear = bar & (c > vwap * (1.0 + p["buffer_bp"] / 10_000.0))
        code = np.full(c.shape, _NO_CHANGE, dtype=np.int8)  # no bar, or between the two lines: keep the holding
        code[bar & ~above] = _FLAT                          # at or below VWAP: flat, whatever was held
        code[clear] = _HOLD                                 # above the entry line: hold, whatever was held
        held = np.zeros((len(full), FULL), dtype=bool)
        held[:, 1:] = _hold_until_told(code) & full[:, None]
        return self._as_weights(panel, held)


# =====================================================================================
# L04
# =====================================================================================
class VwapReversion(_OneFundRule):
    """Draft L04: buy the fund when it is well below the session's VWAP, sell when it is back
    at VWAP.

    sigma30[d], the typical half-hour move: over the previous `lookback_sessions` full-length
    sessions, the average of the 13 half-hour moves of each session, |P[29] / O - 1| for the
    first and |P[30s + 29] / P[30s - 1] - 1| for s = 1 to 12. A session gives a value when all
    13 exist, that is when it had a trade by minute 29; at least 15 sessions must give one.

    Depth b[d] = max(depth_mult x sigma30[d], 3 x 2 x side[d]). side[d] is the cost of one
    side of a trade: max(0.15 bp, half a cent / the day's first traded price) + 0.35 bp, the
    conventions' formula for a one-cent spread (a rule cannot see the engine's cost model).

    For every minute m from first_entry_minute to 389, reading minute m-1:
      entry, only for m <= last_entry_minute: flat and P[m-1] <= VWAP[m-1] x (1 - b[d]);
      exit: holding and P[m-1] >= VWAP[m-1], sold at minute m;
      otherwise no change. No stop and no time limit; an open position is sold at the close.
    It may enter again after an exit. No entry on a day with fewer than 27 bars in minutes 0
    to 29, with no sigma30, or on a session that is not full length.

    VWAP here is built from each bar's own `vw` (see the top of this file); the draft uses
    (h + l + c) / 3, which stands in only for a bar without a vw.
    """
    name = "vwap_reversion"
    defaults = {"symbol": "SPY", "depth_mult": 1.0, "lookback_sessions": 20, "first_entry_minute": 30,
                "last_entry_minute": 359}
    MIN_SESSIONS = 15               # "fewer than 15 of the previous 20 full sessions give sigma30": no entry
    OPENING_MINUTES = 30            # the thin-VWAP test counts bars in minutes 0 to 29 ...
    MIN_OPENING_BARS = 27           # ... and wants at least 27

    def __init__(self, **params):
        super().__init__(**params)
        p = self.params
        _ticker(self.name, "symbol", p["symbol"])
        _number(self.name, "depth_mult", p["depth_mult"], 0.0)
        _whole(self.name, "lookback_sessions", p["lookback_sessions"], self.MIN_SESSIONS, 10_000)
        # the bar count of minutes 0 to 29 is not known before minute 30
        first = _whole(self.name, "first_entry_minute", p["first_entry_minute"], self.OPENING_MINUTES, FULL - 1)
        _whole(self.name, "last_entry_minute", p["last_entry_minute"], first, FULL - 1)

    def weights(self, panel: MinutePanel) -> np.ndarray:
        p = self.params
        i = _column(panel, p["symbol"])
        full = _full_length(panel)
        if not full.any():
            return self._zeros(panel)
        o = panel.o[:, :, i]
        P = _last_price_so_far(panel.c[:, :, i], panel.n_minutes)
        vwap = _session_vwap(panel, i)
        _, _, first_open = _first_bar(o)

        ends = np.arange(29, FULL, 30)                      # the last minute of each half hour: 29, 59, ..., 389
        with np.errstate(divide="ignore", invalid="ignore"):
            opening = np.abs(P[:, ends[0]] / first_open - 1.0)              # |P[29] / O - 1|
            later = np.abs(P[:, ends[1:]] / P[:, ends[:-1]] - 1.0)          # |P[30s + 29] / P[30s - 1] - 1|, s = 1 .. 12
            own = np.column_stack([opening, later]).mean(axis=1)            # NaN unless all 13 exist
            sigma30 = np.full(len(full), np.nan)
            sigma30[full] = _mean_of_rows_before(own[full], p["lookback_sessions"], self.MIN_SESSIONS)
            depth = np.maximum(p["depth_mult"] * sigma30, 3.0 * 2.0 * _cost_per_side(first_open))      # b[d]
        enough_bars = (~np.isnan(o[:, :self.OPENING_MINUTES])).sum(axis=1) >= self.MIN_OPENING_BARS

        minute = np.arange(1, FULL)                         # the minute each decision is for ...
        price, line = P[:, :FULL - 1], vwap[:, :FULL - 1]   # ... and what it reads: minute m-1
        may_exit = minute >= p["first_entry_minute"]
        may_enter = may_exit & (minute <= p["last_entry_minute"])
        ready = full & np.isfinite(sigma30) & enough_bars
        with np.errstate(invalid="ignore"):
            far_below = price <= line * (1.0 - depth[:, None])
        code = np.full(price.shape, _NO_CHANGE, dtype=np.int8)
        code[far_below & ready[:, None] & may_enter[None, :]] = _HOLD
        code[(price >= line) & may_exit[None, :]] = _FLAT
        held = np.zeros((len(full), FULL), dtype=bool)
        held[:, 1:] = _hold_until_told(code)
        return self._as_weights(panel, held)


# =====================================================================================
# L05
# =====================================================================================
class OpeningRangeBreakout(_OneFundRule):
    """Draft L05: own the fund from the end of the opening range to the close when the range
    closed up, with a stop at the range's low.

    R = range_minutes. The opening range is minutes 0 to R-1: its open is o[0], its close is
    P[R-1], and LOW is the lowest low of its bars.
      entry: P[R-1] > o[0]: hold from minute R (09:35 for R = 5). Otherwise no trade today;
      stop: for m >= R + 1, P[m-1] < LOW: sell at minute m, and no second entry that day;
      otherwise hold to the close.
    The stop reads the close of a minute bar and is filled at the next minute's first price.

    No trade when minute 0 has no bar, when fewer than R - 1 of the first R minutes have one,
    or on a session that is not full length.
    """
    name = "opening_range_breakout"
    defaults = {"symbol": "QQQ", "range_minutes": 5}

    def __init__(self, **params):
        super().__init__(**params)
        _ticker(self.name, "symbol", self.params["symbol"])
        _whole(self.name, "range_minutes", self.params["range_minutes"], 1, FULL - 1)

    def weights(self, panel: MinutePanel) -> np.ndarray:
        p = self.params
        i = _column(panel, p["symbol"])
        full = _full_length(panel)
        if not full.any():
            return self._zeros(panel)
        R = p["range_minutes"]
        usable, up, low = _opening_range(panel.o[:, :R, i], panel.l[:, :R, i], panel.c[:, :R, i])
        enter = full & usable & up
        return self._as_weights(panel, _breakout_holding(enter, panel.c[:, :, i], panel.n_minutes, low, R))


# =====================================================================================
# L06
# =====================================================================================
EQUITY15 = ("SPY", "QQQ", "IWM", "DIA", "EFA", "EEM", "XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY")
ALL21 = EQUITY15 + ("IEF", "TLT", "SHY", "LQD", "HYG", "GLD")


class InPlayFundBreakout(IntradayStrategy):
    """Draft L06: each morning take the fund with the most unusual opening volume, and own it
    on an up opening range (the breakout of L05).

    R = range_minutes. OV is the fund's volume in minutes 0 to R-1. RV = OV today divided by
    the average OV over the previous `rv_lookback_sessions` full-length sessions (sessions
    with no opening volume count as zero in that average). RV exists only when at least 10 of
    those sessions had OV > 0.

    Selection at minute R: among the funds that can be selected, the one with the highest RV;
    on a tie the first in the draft's list. A fund cannot be selected with no bar at minute 0,
    with fewer than R - 1 bars in minutes 0 to R-1, or without an RV. If the best RV is below
    rv_min there is no trade today.

    Trade, in that one fund only: P[R-1] > o[0]: hold from minute R, otherwise no trade today
    (the next fund is not tried). Stop: for m >= R + 1, P[m-1] < LOW (the lowest low of the
    range): sell at minute m, no second entry. Otherwise hold to the close. No trade on a
    session that is not full length.

    Volumes of different days are put on today's share basis before they are compared: an
    earlier day's shares are multiplied by split_factor[today] / split_factor[that day]
    (section 2 of the conventions). The draft compares raw shares and names a split inside
    the window as a weakness.

    Coin-flip twin (null_weights): the same days and the same breakout rule, with a random
    fund. On each day the rule trades, one fund is drawn with equal chances from the funds
    that could be selected that day and whose opening range closed up. On other days the twin
    does not trade.
    """
    name = "in_play_fund_breakout"
    defaults = {"universe": "equity15", "rv_lookback_sessions": 14, "rv_min": 1.0, "range_minutes": 5}
    UNIVERSES = {"equity15": EQUITY15, "all21": ALL21}
    MIN_ACTIVE_SESSIONS = 10        # "at least 10 of those 14 sessions have OV > 0"

    def __init__(self, **params):
        super().__init__(**params)
        p = self.params
        _one_of(self.name, "universe", p["universe"], self.UNIVERSES)
        _whole(self.name, "rv_lookback_sessions", p["rv_lookback_sessions"], self.MIN_ACTIVE_SESSIONS, 10_000)
        _number(self.name, "rv_min", p["rv_min"])
        _whole(self.name, "range_minutes", p["range_minutes"], 1, FULL - 1)

    @property
    def symbols(self) -> list[str]:
        return list(self.UNIVERSES[self.params["universe"]])

    def _morning(self, panel: MinutePanel) -> SimpleNamespace:
        """What is known at minute R of each day. Arrays are days x funds, the funds in the
        draft's order (so that the first of two equal RVs is the one the draft lists first)."""
        p = self.params
        R, n = p["range_minutes"], p["rv_lookback_sessions"]
        cols = np.array([_column(panel, s) for s in self.symbols])
        full = _full_length(panel)
        o, l, c, v = (getattr(panel, name)[:, :R][:, :, cols] for name in "olcv")
        usable, up, low = _opening_range(o, l, c)
        opening = v.sum(axis=1)                             # OV, in the day's own shares
        basis = panel.split_factor[:, cols]
        rv = np.full(opening.shape, np.nan)
        days = np.flatnonzero(full)
        if len(days):
            with np.errstate(divide="ignore", invalid="ignore"):
                # the earlier sessions' opening volumes, on today's share basis
                earlier = _rows_before(opening[days], n) * (basis[days][:, :, None] / _rows_before(basis[days], n))
                exists = np.isfinite(earlier)
                active = (exists & (earlier > 0)).sum(axis=-1)
                average = np.where(exists, earlier, 0.0).sum(axis=-1) / np.maximum(exists.sum(axis=-1), 1)
                rv[days] = np.where(active >= self.MIN_ACTIVE_SESSIONS, opening[days] / average, np.nan)
        selectable = full[:, None] & usable & np.isfinite(rv)
        pick = np.where(selectable, rv, -np.inf).argmax(axis=1)         # the first of the highest
        rows = np.arange(len(pick))
        trade = selectable[rows, pick] & (rv[rows, pick] >= p["rv_min"]) & up[rows, pick]
        return SimpleNamespace(R=R, cols=cols, selectable=selectable, up=up, low=low, pick=pick, trade=trade)

    def _holdings(self, panel: MinutePanel, morning: SimpleNamespace, days: np.ndarray, picks: np.ndarray) -> np.ndarray:
        """Weights for owning, on day days[k], the fund at place picks[k] of the draft's list:
        from minute R until its stop or the close."""
        W = self._zeros(panel)
        if len(days) == 0:
            return W
        col = morning.cols[picks]                           # the fund's column on the panel
        held = _breakout_holding(np.ones(len(days), dtype=bool), panel.c[days, :, col], panel.n_minutes[days],
                                 morning.low[days, picks], morning.R)
        place = np.searchsorted(np.sort(morning.cols), col)     # its column among this rule's own, in panel order
        W[days[:, None], np.arange(FULL)[None, :], place[:, None]] = held
        return W

    def weights(self, panel: MinutePanel) -> np.ndarray:
        morning = self._morning(panel)
        days = np.flatnonzero(morning.trade)
        return self._holdings(panel, morning, days, morning.pick[days])

    def null_weights(self, panel: MinutePanel, rng: np.random.Generator) -> np.ndarray:
        morning = self._morning(panel)
        days = np.flatnonzero(morning.trade)
        if len(days) == 0:
            return self._zeros(panel)
        candidates = morning.selectable[days] & morning.up[days]       # never empty: the rule's own fund is one
        draw = rng.integers(0, candidates.sum(axis=1))                 # one draw a day, every candidate equally likely
        rank = np.cumsum(candidates, axis=1) - 1
        picks = (candidates & (rank == draw[:, None])).argmax(axis=1)
        return self._holdings(panel, morning, days, picks)


# =====================================================================================
# L07 and L08
# =====================================================================================
def _gap_day(panel: MinutePanel, i: int, lookback: int, at_least: int):
    """The inputs both gap drafts share, for one fund: whether a gap rule may trade today (a
    full-length session with a bar at minute 0, a known overnight[d] and a sigmaN), the gap
    g = overnight[d], sigmaN[d] and C0 = o[0] / (1 + g), yesterday's close on today's scale.

    sigmaN[d] is the standard deviation (dividing by n) of overnight over the previous
    `lookback` sessions, short sessions included; it needs at least `at_least` known values.
    """
    o0 = panel.o[:, 0, i]
    gap = panel.overnight[:, i]
    sigma = _spread_of_rows_before(gap, lookback, at_least)
    with np.errstate(divide="ignore", invalid="ignore"):
        c0 = o0 / (1.0 + gap)
    ready = _full_length(panel) & ~np.isnan(o0) & np.isfinite(gap) & np.isfinite(sigma)
    return ready, gap, sigma, c0


class GapDownFade(_OneFundRule):
    """Draft L07: buy the fund one minute after a large down opening and hold until the gap is
    filled or the close.

    g = overnight[d]; C0 = o[0] / (1 + g) is yesterday's close on today's scale; sigmaN[d] is
    the standard deviation (dividing by n) of overnight over the previous `lookback_sessions`
    sessions, defined when at least 50 of them are known.
      entry: the first bar is at minute 0 and g <= -gap_mult x sigmaN[d]: hold from minute 1;
      exit (exit_on_fill true): for m >= 2, P[m-1] >= C0: sell at minute m, no second entry;
      otherwise hold to the close.
    No trade when overnight[d] is missing, sigmaN is undefined, minute 0 has no bar, or the
    session is not full length. The window for sigmaN is the previous sessions as they come,
    short ones included: the draft says "sessions", not "full-length sessions".
    """
    name = "gap_down_fade"
    defaults = {"symbol": "SPY", "gap_mult": 1.0, "lookback_sessions": 60, "exit_on_fill": True}
    MIN_KNOWN = 50                  # "Defined if at least 50 are known"

    def __init__(self, **params):
        super().__init__(**params)
        p = self.params
        _ticker(self.name, "symbol", p["symbol"])
        _number(self.name, "gap_mult", p["gap_mult"], 0.0)
        _whole(self.name, "lookback_sessions", p["lookback_sessions"], self.MIN_KNOWN, 10_000)
        _yes_no(self.name, "exit_on_fill", p["exit_on_fill"])

    def weights(self, panel: MinutePanel) -> np.ndarray:
        p = self.params
        i = _column(panel, p["symbol"])
        if not _full_length(panel).any():
            return self._zeros(panel)
        ready, gap, sigma, c0 = _gap_day(panel, i, p["lookback_sessions"], self.MIN_KNOWN)
        enter = ready & (gap <= -p["gap_mult"] * sigma)
        last = np.full(len(enter), FULL - 1)
        if p["exit_on_fill"]:
            P = _last_price_so_far(panel.c[:, :, i], panel.n_minutes)
            last = _last_minute_held(P[:, 1:FULL - 1] >= c0[:, None], 1)       # P[m-1] for m = 2 .. 389
        return self._as_weights(panel, _held_between(enter, 1, last))


class GapUpFollow(_OneFundRule):
    """Draft L08: buy the fund one minute after a large up opening and hold to the close unless
    the whole gap is given back.

    g, C0 and sigmaN as in L07 (GapDownFade).
      entry: the first bar is at minute 0 and g >= +gap_mult x sigmaN[d]: hold from minute 1;
      stop: for m >= 2, P[m-1] <= C0: sell at minute m, no second entry;
      otherwise hold to the close.
    No trade when overnight[d] is missing, sigmaN is undefined, minute 0 has no bar, or the
    session is not full length.
    """
    name = "gap_up_follow"
    defaults = {"symbol": "SPY", "gap_mult": 1.0, "lookback_sessions": 60}
    MIN_KNOWN = 50

    def __init__(self, **params):
        super().__init__(**params)
        p = self.params
        _ticker(self.name, "symbol", p["symbol"])
        _number(self.name, "gap_mult", p["gap_mult"], 0.0)
        _whole(self.name, "lookback_sessions", p["lookback_sessions"], self.MIN_KNOWN, 10_000)

    def weights(self, panel: MinutePanel) -> np.ndarray:
        p = self.params
        i = _column(panel, p["symbol"])
        if not _full_length(panel).any():
            return self._zeros(panel)
        ready, gap, sigma, c0 = _gap_day(panel, i, p["lookback_sessions"], self.MIN_KNOWN)
        enter = ready & (gap >= p["gap_mult"] * sigma)
        P = _last_price_so_far(panel.c[:, :, i], panel.n_minutes)
        last = _last_minute_held(P[:, 1:FULL - 1] <= c0[:, None], 1)           # P[m-1] for m = 2 .. 389
        return self._as_weights(panel, _held_between(enter, 1, last))


REGISTRY_A = {cls.name: cls for cls in (
    FirstHalfHourMomentum, NoiseBoundaryMomentum, VwapTrend, VwapReversion, OpeningRangeBreakout,
    InPlayFundBreakout, GapDownFade, GapUpFollow)}
