"""Synthetic minute panels for tests. Synthetic data proves the software works; it is never
evidence about markets."""
from __future__ import annotations

import numpy as np
import pandas as pd

from qlab import cal
from qlab.intraday.panel import MinutePanel


def _sessions(start: str, n_days: int) -> pd.DatetimeIndex:
    """The first n_days real exchange sessions from `start`."""
    days = cal.sessions(start, pd.Timestamp(start) + pd.Timedelta(days=int(1.6 * n_days) + 15))[:n_days]
    assert len(days) == n_days, "the exchange calendar ends before that many sessions"
    return days


def _three_d(values, n_symbols: int = 1) -> np.ndarray:
    """Days x minutes (one symbol) or days x minutes x symbols, as a float array with three axes."""
    arr = np.array(values, dtype=float)
    if arr.ndim == 1:
        arr = arr[None, :]
    if arr.ndim == 2:
        arr = np.repeat(arr[:, :, None], n_symbols, axis=2)
    return arr


def bars_panel(o, c, n_minutes=None, symbols=None, start: str = "2024-03-04", overnight=None, aux=None,
               days=None, **more) -> MinutePanel:
    """A panel from hand-written opens and closes, for tests with hand-computed answers.

    o and c: minutes (one day, one symbol), days x minutes (one symbol), or days x minutes x
    symbols. NaN means the minute has no trade. High and low are the larger and smaller of
    open and close, vw is their mean, and volume is 100 where the minute traded. `more` goes
    to MinutePanel as it is (day_return, split_factor, known, vw).
    """
    o, c = _three_d(o), _three_d(c)
    D, M, N = o.shape
    days = _sessions(start, D) if days is None else pd.DatetimeIndex(days)
    symbols = list(symbols) if symbols is not None else [chr(ord("A") + i) * 3 for i in range(N)]
    n_minutes = np.full(D, M) if n_minutes is None else n_minutes
    v = np.where(np.isnan(o) & np.isnan(c), 0.0, 100.0)
    more.setdefault("vw", (o + c) / 2.0)
    return MinutePanel(days, symbols, o, np.fmax(o, c), np.fmin(o, c), c, v, n_minutes, overnight=overnight, aux=aux,
                       **more)


def random_minute_panel(n_days: int = 20, n_slots: int = 390, symbols=("AAA",), start: str = "2010-01-04",
                        seed: int = 0, vol: float = 3e-4, drift: float = 0.0, overnight_vol: float = 4e-3,
                        bonus=None, missing: float = 0.0, late_first: dict | None = None, never_trades=(),
                        early_close: dict | None = None, start_price: float = 100.0, return_truth: bool = False):
    """Random-walk minute bars on real exchange sessions.

    x[d, m, i] is the return a holder of symbol i earns over minute m on a day with every
    minute traded: from the open of minute m to the open of minute m+1, and for the session's
    last minute from its open to its close. x is Normal(drift, vol) plus `bonus`.

    bonus          a known extra return planted in chosen minutes: shape minutes, days x minutes,
                   or days x minutes x symbols.
    missing        chance that a minute has no trade (its bar is blank).
    late_first     {(day index, symbol index): k}: the symbol's first k minutes of that day have no trade.
    never_trades   (day index, symbol index) pairs with no trade all day.
    early_close    {day index: session length in minutes} for sessions shorter than n_slots.
    return_truth   also return x.

    A bar's own close is close to, but not equal to, the next minute's open, so an engine
    that used the wrong one of the two would be found out. The panel also carries vw (between
    the bar's low and high), overnight, day_return (close to close on the same path),
    split_factor (ones), aux["VIX"] and known["early_close"].
    """
    rng = np.random.default_rng(seed)
    symbols = list(symbols)
    D, M, N = n_days, n_slots, len(symbols)
    days = _sessions(start, D)
    n_minutes = np.full(D, M, dtype=np.int64)
    for d, length in (early_close or {}).items():
        n_minutes[d] = length
    inside = (np.arange(M)[None, :] < n_minutes[:, None])[:, :, None]            # D x M x 1

    x = rng.normal(drift, vol, size=(D, M, N))
    if bonus is not None:
        b = np.asarray(bonus, dtype=float)
        if b.ndim == 1:
            b = b[None, :, None]
        elif b.ndim == 2:
            b = b[:, :, None]
        x = x + b
    x = np.where(inside, x, 0.0)
    overnight = rng.normal(0.0, overnight_vol, size=(D, N))

    growth = np.cumprod(1.0 + x, axis=1)                         # price at the end of each minute, relative to the day's open
    day_total = growth[:, -1, :]                                  # close over open (minutes beyond the session add nothing)
    before_today = np.cumprod(np.vstack([np.ones((1, N)), day_total[:-1]]), axis=0)
    day_open = start_price * before_today * np.cumprod(1.0 + overnight, axis=0)
    o = np.empty((D, M, N))
    o[:, 0, :] = day_open
    o[:, 1:, :] = day_open[:, None, :] * growth[:, :-1, :]
    end_of_minute = day_open[:, None, :] * growth                # the next minute's open, or the close in the last minute
    is_last = (np.arange(M)[None, :] == (n_minutes - 1)[:, None])[:, :, None]
    c = np.where(is_last, end_of_minute, end_of_minute * (1.0 + rng.normal(0.0, vol / 5.0, size=(D, M, N))))
    h = np.maximum(o, c) * (1.0 + np.abs(rng.normal(0.0, vol / 2.0, size=(D, M, N))))
    l = np.minimum(o, c) * (1.0 - np.abs(rng.normal(0.0, vol / 2.0, size=(D, M, N))))
    v = rng.integers(100, 10_000, size=(D, M, N)).astype(float)

    blank = np.broadcast_to(~inside, (D, M, N)).copy()
    if missing > 0:
        blank |= rng.random((D, M, N)) < missing
    for (d, i), k in (late_first or {}).items():
        blank[d, :k, i] = True
    for d, i in never_trades:
        blank[d, :, i] = True
    for arr in (o, h, l, c):
        arr[blank] = np.nan
    v[blank] = 0.0

    wave = 15.0 + 10.0 * np.abs(np.sin(np.arange(D) / 7.0)) + rng.normal(0.0, 0.5, D)
    vw = l + (h - l) * rng.random((D, M, N))                     # NaN wherever the bar is blank
    panel = MinutePanel(days, symbols, o, h, l, c, v, n_minutes, vw=vw, overnight=overnight,
                        day_return=(1.0 + overnight) * day_total - 1.0, aux={"VIX": pd.Series(wave, index=days)},
                        known={"early_close": pd.Series((n_minutes < M).astype(np.int64), index=days)})
    return (panel, x) if return_truth else panel
