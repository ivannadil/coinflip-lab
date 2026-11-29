"""Slate 2, drafts S07 and S09, as intraday rules. PAPER research only: pretend money, past prices.

Each class is one draft from research/drafts/slate-2/, written to the letter of the draft and of
research/CONVENTIONS-INTRADAY.md (version 1.5; the drafts cite 1.3). Nothing here has been run on real
prices. Choices the drafts left open are in research/drafts/slate-2/RECONCILIATION.md.

Minutes run from 0 (the bar that starts at 09:30) to 389. P[m] is the last traded price at the end of
minute m. W[d, m] is the holding during minute m and may read minutes 0 to m-1 only. Both rules hold one
fund with all the capital, trade on full-length sessions only, and hold nothing overnight.

Ties (conventions section 2). S09 compares prices with a level built from another day's prices (yesterday's
low and a stripe from earlier sessions), so a price within one part in ten million of the level counts as
equal to it. S07's levels are fixed multiples of a grid and use no other day's prices, so S07 compares
exactly; its levels are computed as whole cents divided by 100, which is the same double as the printed
price, so a print exactly at the level is a tie and is not a break.
"""
from __future__ import annotations

import numpy as np

from .base import IntradayStrategy
from .panel import MinutePanel
from .rules_a import (FULL, _column, _first_bar, _full_length, _last_price_so_far, _number, _rows_before,
                      _whole, _ticker, _OneFundRule)

TOL = 1e-7                                  # conventions section 2


def _above(level):
    """The least price that is clearly above `level` (ties count as equal)."""
    return level + np.abs(level) * TOL


def _below(level):
    return level - np.abs(level) * TOL


EX_DATE_PREFIX = "ex_dividend_or_split_"


# =====================================================================================
# S07
# =====================================================================================
def _round_offsets(grid_cents: int) -> np.ndarray:
    """Twin offsets in whole cents: 51 to grid - 51, at least 10 cents from every multiple of 50 cents."""
    c = np.arange(51, grid_cents - 51 + 1)
    r = c % 50
    return c[(r >= 10) & (r <= 40)]


class RoundNumberBreak(_OneFundRule):
    """Draft S07: own the fund for `hold_minutes` after its last price crosses up through a level
    G = k x grid (plus the twin's offset).

    A level G is crossed up at the end of minute m-1 if P[m-2] < G < P[m-1]. At minute m
    (2 <= m <= last_entry_minute), if the holding was flat in minute m-1 and some level crossed at the end
    of minute m-1 has not opened a trade today, the weight is 1 in minutes m to m + hold_minutes - 1. Every
    level crossed in that minute is then counted as having opened a trade. Crosses while holding change
    nothing and open nothing. No trade on a session that is not full length, or without both prices.

    Coin-flip twin (null_weights): one offset c in whole cents per call, drawn evenly from the offsets 51
    to grid - 51 cents that are at least 10 cents from every multiple of 50 cents; the same rule on the
    levels G + c / 100."""
    name = "round_number_break"
    defaults = {"symbol": "SPY", "grid": 5.0, "hold_minutes": 60, "last_entry_minute": 329}

    def __init__(self, **params):
        super().__init__(**params)
        p = self.params
        _ticker(self.name, "symbol", p["symbol"])
        grid = _number(self.name, "grid", p["grid"], 0.0)
        cents = grid * 100.0
        if grid <= 0 or abs(cents - round(cents)) > 1e-9 or round(cents) < 102:
            raise ValueError(f"{self.name}: grid must be a whole number of cents above $1.01, not {p['grid']!r}")
        hold = _whole(self.name, "hold_minutes", p["hold_minutes"], 1, FULL - 3)
        _whole(self.name, "last_entry_minute", p["last_entry_minute"], 2, FULL - 1 - hold)   # the sale is inside the session

    @property
    def _grid_cents(self) -> int:
        return int(round(self.params["grid"] * 100.0))

    def _hold(self, panel: MinutePanel, offset_cents: int) -> np.ndarray:
        p = self.params
        i = _column(panel, p["symbol"])
        hold, last_entry, G = p["hold_minutes"], p["last_entry_minute"], self._grid_cents
        P = _last_price_so_far(panel.c[:, :, i], panel.n_minutes)
        held = np.zeros((len(P), FULL), dtype=bool)
        a, b = P[:, 0:last_entry - 1], P[:, 1:last_entry]          # P[m-2], P[m-1] for m = 2 .. last_entry
        with np.errstate(invalid="ignore"):
            lo = np.floor((a * 100.0 - offset_cents) / G - 1e-6)
            hi = np.floor((b * 100.0 - offset_cents) / G + 1e-6)
            maybe = _full_length(panel)[:, None] & (hi > lo) & (b > a)    # a generous test; the exact one is below
        events: dict[int, list] = {}
        for d, j in zip(*np.nonzero(maybe)):
            crossed = []
            for k in range(int(lo[d, j]) - 1, int(hi[d, j]) + 2):
                level = (k * G + offset_cents) / 100.0
                if a[d, j] < level < b[d, j]:
                    crossed.append(k)
            if crossed:
                events.setdefault(int(d), []).append((int(j) + 2, crossed))
        for d, found in events.items():
            used: set = set()
            last_held = -1
            for m, crossed in found:                                 # in minute order
                if last_held >= m - 1:                               # held in minute m-1: while holding
                    continue
                if all(k in used for k in crossed):
                    continue
                used.update(crossed)
                held[d, m:m + hold] = True
                last_held = m + hold - 1
        return held

    def weights(self, panel: MinutePanel) -> np.ndarray:
        return self._as_weights(panel, self._hold(panel, 0))

    def null_weights(self, panel: MinutePanel, rng: np.random.Generator) -> np.ndarray:
        offsets = _round_offsets(self._grid_cents)
        return self._as_weights(panel, self._hold(panel, int(offsets[rng.integers(len(offsets))])))


# =====================================================================================
# S09
# =====================================================================================
class PriorDayLowBounce(_OneFundRule):
    """Draft S09: buy the first touch of yesterday's low from above, sell after `hold_minutes`, at a break
    below the level, or at the close.

    Y = the lowest l of the previous session (previous row of the panel), R = its highest h minus Y.
    gamma = the average of |P[k] - P[k-1]| over every minute k after the first trade of each of the
    previous `stripe_sessions` full-length sessions (pooled over all those minutes); defined when at least
    15 of the 20 (3/4 of the window, rounded up) have a trade.
    Stand aside (no trade today): not a full-length session; the fund goes ex-dividend or a split takes
    effect today (known["ex_dividend_or_split_<SYMBOL>"] is 1, or split_factor differs from the previous
    session's); that flag is not known (NaN) or missing from the panel; Y, R or gamma undefined.
    Entry: o[f] > Y + gamma, where f is the first traded minute; the first touch is the first minute
    t >= f with l[t] <= Y + gamma; if P[t] >= Y - gamma and t + 1 <= last_entry_minute, hold from m = t + 1.
    Exit: at the first minute k > m with P[k-1] < Y - gamma, or at minute m + hold_minutes. One trade a day.
    Ties are counted as equal to the level within one part in ten million (conventions section 2).

    Coin-flip twin (null_weights): one sign s (plus or minus, even chances) and one fraction u (evenly from
    0.2 to 0.8) per call; the identical rule at Y' = Y + s x u x R on every day."""
    name = "prior_day_low_bounce"
    defaults = {"symbol": "SPY", "hold_minutes": 60, "last_entry_minute": 329, "stripe_sessions": 20}

    def __init__(self, **params):
        super().__init__(**params)
        p = self.params
        _ticker(self.name, "symbol", p["symbol"])
        hold = _whole(self.name, "hold_minutes", p["hold_minutes"], 1, FULL - 2)
        _whole(self.name, "last_entry_minute", p["last_entry_minute"], 1, FULL - 1 - hold)
        _whole(self.name, "stripe_sessions", p["stripe_sessions"], 1, 10_000)

    def _inputs(self, panel: MinutePanel):
        """Per day: Y, R, gamma, the stand-aside mask, and the day's first traded minute and price."""
        p = self.params
        i = _column(panel, p["symbol"])
        D = len(panel.days)
        flag_name = EX_DATE_PREFIX + p["symbol"]
        if flag_name not in panel.known:
            raise ValueError(f"{self.name}: the panel has no known[{flag_name!r}] (conventions 1.5); "
                             "rebuild it with build_minute_panel")
        flag = panel.known[flag_name].to_numpy(dtype=float)
        aside = ~_full_length(panel) | ~(flag == 0.0)
        sf = panel.split_factor[:, i]
        aside |= np.r_[False, sf[1:] != sf[:-1]]
        l, h = panel.l[:, :, i], panel.h[:, :, i]
        with np.errstate(all="ignore"):
            low = np.full(D, np.nan)
            high = np.full(D, np.nan)
            has = (~np.isnan(l)).any(axis=1)
            low[has] = np.nanmin(l[has], axis=1)
            high[has] = np.nanmax(h[has], axis=1)
        Y = np.r_[np.nan, low[:-1]]
        R = np.r_[np.nan, (high - low)[:-1]]
        # gamma: pooled over the previous `stripe_sessions` full-length sessions
        P = _last_price_so_far(panel.c[:, :, i], panel.n_minutes)
        step = np.abs(np.diff(P, axis=1))                              # NaN until the first trade
        total, count = np.nansum(step, axis=1), np.isfinite(step).sum(axis=1)
        has_trade = (count > 0) | (~np.isnan(P[:, 0]))
        full = np.flatnonzero(_full_length(panel))
        n, need = p["stripe_sessions"], -(-3 * p["stripe_sessions"] // 4)
        gamma = np.full(D, np.nan)
        if len(full):
            s_tot = _rows_before(total[full], n)
            s_cnt = _rows_before(count[full].astype(float), n)
            s_has = _rows_before(has_trade[full].astype(float), n)
            ok = np.nansum(s_has, axis=-1) >= need
            with np.errstate(all="ignore"):
                gamma[full] = np.where(ok & (np.nansum(s_cnt, axis=-1) > 0),
                                       np.nansum(s_tot, axis=-1) / np.nansum(s_cnt, axis=-1), np.nan)
        _, traded, first_open = _first_bar(panel.o[:, :, i])
        return Y, R, gamma, aside | ~traded, P, first_open, i

    def _trade(self, panel: MinutePanel, level: np.ndarray, gamma: np.ndarray, aside: np.ndarray, P, first_open, i):
        p = self.params
        hold, last_entry = p["hold_minutes"], p["last_entry_minute"]
        W = np.zeros((len(panel.days), FULL), dtype=bool)
        ready = ~aside & np.isfinite(level) & np.isfinite(gamma)
        upper, lower = level + gamma, level - gamma
        l = panel.l[:, :, i]
        with np.errstate(invalid="ignore"):
            opens_above = first_open > _above(upper)
            touch = l[:, :FULL] <= _above(upper)[:, None]              # a minute with no bar cannot touch
        for d in np.flatnonzero(ready & opens_above & touch.any(axis=1)):
            t = int(touch[d].argmax())
            if not P[d, t] >= _below(lower[d]) or t + 1 > last_entry:
                continue
            m = t + 1
            end = m + hold                                              # sold at the first price of minute `end`
            broke = P[d, m:end - 1] < _below(lower[d])                  # P[k-1] for k = m+1 .. end-1
            if broke.any():
                end = m + 1 + int(broke.argmax())
            W[d, m:end] = True
        return W

    def weights(self, panel: MinutePanel) -> np.ndarray:
        Y, R, gamma, aside, P, first_open, i = self._inputs(panel)
        return self._as_weights(panel, self._trade(panel, Y, gamma, aside, P, first_open, i))

    def null_weights(self, panel: MinutePanel, rng: np.random.Generator) -> np.ndarray:
        sign = 1.0 if rng.random() < 0.5 else -1.0
        u = rng.uniform(0.2, 0.8)
        Y, R, gamma, aside, P, first_open, i = self._inputs(panel)
        return self._as_weights(panel, self._trade(panel, Y + sign * u * R, gamma, aside, P, first_open, i))


REGISTRY_C = {cls.name: cls for cls in (RoundNumberBreak, PriorDayLowBounce)}
