"""League 1, drafts L09 to L16, as code. PAPER research only: pretend money, past prices.

Each class is one draft from research/drafts/league-1/, written to the letter of the draft and
of research/CONVENTIONS-INTRADAY.md (version 1.3). Nothing here is tuned, and nothing here has
been run for results. Where a draft's sentence can be read two ways, the class docstring says
which reading was taken.

Words used throughout

    minute m            the bar that starts m minutes after 09:30. A full session has minutes
                        0 to 389; the last half hour is minutes 360 to 389.
    P[m]                the last traded price at the end of minute m (panel.px()).
    full-length session a session of 390 minutes that the calendar does not mark as an early
                        close. Every rule here holds nothing on any other session.
    C0                  yesterday's close on today's price scale: o[f] / (1 + overnight[d]),
                        where f is the day's first minute with a trade.
    half hours          slot s = 0 to 12 covers minutes 30s to 30s + 29. Its return is
                        P[29] / o[0] - 1 for slot 0 (measured from the open of the 09:30 bar)
                        and P[30s + 29] / P[30s - 1] - 1 for the others.
    known values        a number that could not be computed (a missing price, a missing night
                        return, a session before the panel begins) is "not known". A yardstick
                        is built from the known values only, and only when enough are known.

The information rule (section 3 of the conventions): the weight for minute m uses bars up to
minute m-1 only. A rule reads o, v, overnight, split_factor, n_minutes, days, symbols, known
and px(). It never reads fill_open(), last_price() or first_trade_minute(): the day's first
trade is found from the bars themselves, and used only once it is in the past.

Shared by every draft (README of the drafts): one fund at a time at 100% of capital, no added
size on a repeat signal, flat on early-close days, and prices across a gap are bridged by px.

How many known values a yardstick needs. The drafts give counts for their own windows: 15 of
20 sessions, 200 of the 260 half hours of 20 sessions, 50 of 60 sessions. For another window
length the same share is used, rounded up (so one session of one). The drafts do not say this;
only L13's neighbour (a window of one session) needs it.
"""
from __future__ import annotations

import numpy as np

from .base import IntradayStrategy
from .panel import MinutePanel

FULL_SESSION = 390                      # minutes in a full session, 09:30 to 16:00
HALF_HOUR = 30
LAST_HALF_HOUR = FULL_SESSION - HALF_HOUR       # minute 360, the bar that starts 15:30
SECTOR_FUNDS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]     # the drafts' list, in their order
MARKET = "SPY"                          # the market yardstick of L09 and L10

FIRST_CHECK, LAST_CHECK = 45, 345       # L09 and L14 look at the market from 10:15 to 15:15
CHECK_SPAN = 30                         # a check at minute m compares P[m-1] with P[m-31]
HALF_HOURS_NEEDED_PER_SESSION = 10      # "at least 200 complete half hours" of the 260 in 20 sessions
SESSIONS_NEEDED = (15, 20)              # "at least 15 of the 20 earlier sessions"
MIN_RANKED = 7                          # L10: "If fewer than seven funds are ranked, no trade that day"
RELEASE_SESSIONS_NEEDED = (50, 60)      # L15: "defined if at least 50 are known" of 60
FOMC_BEFORE, FOMC_AFTER = 269, 284      # L15: the 13:59 bar and the 14:14 bar


# ------------------------------------------------------------------------------- parameters
def _whole(rule: str, key: str, value, low: int, high: int | None = None) -> int:
    """A whole-number parameter between low and high, or ValueError."""
    is_int = isinstance(value, (int, np.integer)) and not isinstance(value, (bool, np.bool_))
    is_whole_float = isinstance(value, (float, np.floating)) and np.isfinite(value) and float(value).is_integer()
    if not (is_int or is_whole_float) or int(value) < low or (high is not None and int(value) > high):
        span = f"from {low} to {high}" if high is not None else f"of at least {low}"
        raise ValueError(f"{rule}: {key} must be a whole number {span}, not {value!r}")
    return int(value)


def _number(rule: str, key: str, value) -> float:
    """A parameter that is a finite number of 0 or more, or ValueError."""
    is_number = isinstance(value, (int, float, np.integer, np.floating)) and not isinstance(value, (bool, np.bool_))
    if not is_number or not np.isfinite(value) or value < 0:
        raise ValueError(f"{rule}: {key} must be a number of 0 or more, not {value!r}")
    return float(value)


def _yes_no(rule: str, key: str, value) -> bool:
    """A parameter that is exactly True or False, or ValueError (the text "false" would count as yes)."""
    if not isinstance(value, (bool, np.bool_)):
        raise ValueError(f"{rule}: {key} must be true or false, not {value!r}")
    return bool(value)


def _ticker(rule: str, key: str, value) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{rule}: {key} must be a ticker, not {value!r}")
    return value.strip()


def _share(window: int, part: int, whole: int) -> int:
    """How many of `window` values must be known when the draft asks for `part` of `whole`:
    the same share, rounded up. _share(20, 15, 20) is 15; _share(1, 15, 20) is 1."""
    return -(-window * part // whole)


# ------------------------------------------------------------------------------- the panel
def _columns(panel: MinutePanel, tickers: list[str]) -> list[int]:
    """Where each ticker sits on the panel. A rule cannot run without its symbols."""
    where = {s: k for k, s in enumerate(panel.symbols)}
    missing = [t for t in tickers if t not in where]
    if missing:
        raise ValueError(f"the panel has no {missing}: this rule needs {tickers}")
    return [where[t] for t in tickers]


def _places(strategy: IntradayStrategy, panel: MinutePanel) -> dict[str, int]:
    """Where each of the rule's symbols goes in its weight array: the panel's order, restricted
    to the rule's own symbols (section 10 of the conventions)."""
    _columns(panel, list(strategy.symbols))
    own = set(strategy.symbols)
    return {s: k for k, s in enumerate(s for s in panel.symbols if s in own)}


def _flag(panel: MinutePanel, name: str) -> np.ndarray:
    """A calendar fact from panel.known as True/False per session."""
    if name not in panel.known:
        raise ValueError(f"the panel's calendar (panel.known) has no {name!r}: this rule cannot run without it")
    return panel.known[name].to_numpy(dtype=float) > 0


def _full_sessions(panel: MinutePanel) -> np.ndarray:
    """True for full-length sessions: 390 minutes long, and not marked as an early close in
    the calendar when the panel carries one (panel.known["early_close"]). The drafts stand
    aside on every other session and leave it out of "previous N full-length sessions"."""
    full = panel.n_minutes == FULL_SESSION
    if "early_close" in panel.known:
        full = full & ~_flag(panel, "early_close")
    return full


def _first_trade(o: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """For every day and symbol (D x N): the first minute with a trade (-1 if the symbol does
    not trade that day) and the open of that bar (NaN if none)."""
    traded = ~np.isnan(o)
    first = traded.argmax(axis=1)
    some = traded.any(axis=1)
    opened = np.take_along_axis(o, first[:, None, :], axis=1)[:, 0, :]
    return np.where(some, first, -1), np.where(some, opened, np.nan)


def _since_previous_close(panel: MinutePanel, px: np.ndarray, minute: int) -> np.ndarray:
    """r = P[minute] / C0 - 1 for every symbol (D x N): the move from yesterday's close to the
    end of `minute`, with C0 = o[f] / (1 + overnight[d]). NaN where overnight[d] is missing or
    the symbol has no trade by `minute`. Usable for orders at minute + 1 or later: the first
    trade is then behind us, so the night's return is public."""
    first, opened = _first_trade(panel.o)
    with np.errstate(divide="ignore", invalid="ignore"):
        c0 = opened / (1.0 + panel.overnight)
        r = px[:, minute] / c0 - 1.0
    usable = (first >= 0) & (first <= minute) & np.isfinite(panel.overnight) & np.isfinite(r)
    return np.where(usable, r, np.nan)


def _half_hour_prices(px: np.ndarray, o: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The start and end price of each of the 13 half hours (each D x 13 x N). Slot 0 runs
    from the open of the 09:30 bar, o[0], to P[29]; slot s from P[30s - 1] to P[30s + 29]."""
    ends = px[:, HALF_HOUR - 1:FULL_SESSION:HALF_HOUR]          # P[29], P[59], ..., P[389]
    starts = np.concatenate([o[:, :1], ends[:, :-1]], axis=1)
    return starts, ends


# ------------------------------------------------------------------------------- windows of earlier sessions
def _previous(member: np.ndarray, k: int) -> np.ndarray:
    """For each session d, the positions of the k most recent sessions before d for which
    `member` is True (D x k, the most recent first). -1 where the panel has fewer than k."""
    D = len(member)
    members = np.flatnonzero(member)
    if len(members) == 0:
        return np.full((D, k), -1, dtype=np.int64)
    before = np.searchsorted(members, np.arange(D), side="left")       # how many members come before day d
    take = before[:, None] - 1 - np.arange(k)[None, :]
    return np.where(take >= 0, members[np.maximum(take, 0)], -1)


def _gather(values: np.ndarray, window: np.ndarray) -> np.ndarray:
    """values[window] along the days, with NaN where the window has no session (-1)."""
    out = np.asarray(values, dtype=float)[np.maximum(window, 0)]
    out[window < 0] = np.nan
    return out


def _std_of_known(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Along the last axis: the standard deviation of the known (finite) values, dividing by
    their number n, and n itself. NaN where nothing is known."""
    known = np.isfinite(x)
    n = known.sum(axis=-1)
    safe = np.maximum(n, 1)
    mean = np.where(known, x, 0.0).sum(axis=-1) / safe
    dev = np.where(known, x - mean[..., None], 0.0)
    sd = np.sqrt((dev * dev).sum(axis=-1) / safe)
    return np.where(n > 0, sd, np.nan), n


def _median_of_known(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Along the last axis: the median of the known (finite) values (the mean of the middle
    two when their number is even), and how many there are. NaN where nothing is known."""
    ordered = np.sort(np.where(np.isfinite(x), x, np.nan), axis=-1)       # NaN sorts last
    n = np.isfinite(ordered).sum(axis=-1)
    low = np.take_along_axis(ordered, np.maximum((n - 1) // 2, 0)[..., None], axis=-1)[..., 0]
    high = np.take_along_axis(ordered, (n // 2)[..., None].clip(max=ordered.shape[-1] - 1), axis=-1)[..., 0]
    return np.where(n > 0, 0.5 * (low + high), np.nan), n


def _line_fit(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The least-squares line of y on x (with an intercept) along the last axis, over the
    pairs in which both are known: its slope, the standard deviation of its residuals
    (dividing by the number of pairs), and the number of pairs. NaN where no line exists."""
    pair = np.isfinite(x) & np.isfinite(y)
    n = pair.sum(axis=-1)
    safe = np.maximum(n, 1)
    dx = np.where(pair, x - (np.where(pair, x, 0.0).sum(axis=-1) / safe)[..., None], 0.0)
    dy = np.where(pair, y - (np.where(pair, y, 0.0).sum(axis=-1) / safe)[..., None], 0.0)
    sxx = (dx * dx).sum(axis=-1)
    with np.errstate(divide="ignore", invalid="ignore"):
        slope = (dx * dy).sum(axis=-1) / sxx
        residual = dy - slope[..., None] * dx
        sd = np.sqrt((residual * residual).sum(axis=-1) / safe)
    exists = (n > 0) & (sxx > 0)
    return np.where(exists, slope, np.nan), np.where(exists, sd, np.nan), n


def _daily_returns_from_bars(panel: MinutePanel, px: np.ndarray) -> np.ndarray:
    """R[d] = (1 + overnight[d]) x L[d] / o[d, f] - 1 for every symbol (D x N): the night's
    return times the day's, each day on its own price scale (L11 and L12). L[d] is the day's
    last traded price, read from px at the session's last minute; f is its first minute with
    a trade. NaN where the night return is missing or the symbol did not trade."""
    _, opened = _first_trade(panel.o)
    last = px[np.arange(len(panel.days)), panel.n_minutes - 1]
    with np.errstate(divide="ignore", invalid="ignore"):
        return (1.0 + panel.overnight) * last / opened - 1.0


# ------------------------------------------------------------------------------- holdings
def _hold_runs(W: np.ndarray, days: np.ndarray, first: np.ndarray, minutes: int, column: np.ndarray) -> None:
    """Weight 1 in column[j] on days[j] from minute first[j] for `minutes` minutes, cut off at
    the end of the full session (a holding is sold at the close at the latest). In place."""
    for start in np.unique(first):
        chosen = first == start
        W[days[chosen], int(start):min(int(start) + minutes, FULL_SESSION), column[chosen]] = 1.0


def _by_day_then_minute(found: list[tuple[np.ndarray, ...]]) -> tuple[np.ndarray, ...]:
    """Entries collected check by check, as (days, minutes, choices) in order of day, then minute."""
    days, minutes, choices = (np.concatenate(part) for part in zip(*found))
    order = np.lexsort((minutes, days))
    return days[order], minutes[order], choices[order]


_NO_ENTRIES = (np.empty(0, dtype=np.int64), np.empty(0, dtype=np.int64), np.empty(0, dtype=np.int64))


# =================================================================================== L09
class SectorResidualFallReversal(IntradayStrategy):
    """Draft L09: buy a sector fund for 30 minutes after a sharp 30-minute fall that SPY did
    not share.

    Universe: the nine sector funds XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY. SPY is the
    market yardstick and is never held (its weight column is always 0).

    Before the open, from the previous `lookback_sessions` (20) full-length sessions: take the
    13 half-hour returns of each session for every fund and for SPY. For each fund, beta is
    the least-squares slope of its half-hour returns on SPY's and sigma_e is the standard
    deviation of that line's residuals. sigma_M is the standard deviation of SPY's half-hour
    returns. "Beta needs at least 200 complete half-hour pairs" (a pair is complete when both
    the fund's and SPY's return are known).

    At each check minute m = 45, 60, ..., 345 (every `check_every` minutes, 10:15 to 15:15):
    r_i = P_i[m-1] / P_i[m-31] - 1, r_M the same for SPY, e_i = r_i - beta_i x r_M and
    z_i = e_i / sigma_e_i. Only if flat: if |r_M| <= sigma_M and the lowest z_i is at most
    -`z_entry`, hold that fund (ties: the first in the list) for minutes m to
    m + `hold_minutes` - 1. It is sold at minute m + `hold_minutes`; there is no other exit.
    While holding, no other entry is considered. At the check minute when a holding ends a
    new entry may be made; in the same fund the weight simply stays 1.

    A fund cannot be chosen at check m unless it has a trade at or before minute m-31 today;
    no entry at all if SPY has none. No trade on early-close days, which are also skipped in
    the 20-session window.

    Readings taken where the draft is silent: the slope is that of a line with an intercept,
    and e_i at a check subtracts no intercept (the draft's formula has none); standard
    deviations divide by n, as the drafts that say so do; a fund whose sigma_e is zero has no
    z and cannot be chosen; a holding that would run past 15:59 is sold at the close.

    The coin-flip twin (null_weights) keeps every entry and its minutes and replaces the fund
    by one drawn evenly from the nine, a new draw for each entry.
    """
    name = "sector_residual_fall_reversal"
    defaults = {"z_entry": 2.0, "hold_minutes": 30, "lookback_sessions": 20, "check_every": 15}

    def __init__(self, **params):
        super().__init__(**params)
        p = self.params
        p["z_entry"] = _number(self.name, "z_entry", p["z_entry"])
        p["hold_minutes"] = _whole(self.name, "hold_minutes", p["hold_minutes"], 1)
        p["lookback_sessions"] = _whole(self.name, "lookback_sessions", p["lookback_sessions"], 1)
        p["check_every"] = _whole(self.name, "check_every", p["check_every"], 1)

    @property
    def symbols(self) -> list[str]:
        return [*SECTOR_FUNDS, MARKET]

    def _yardsticks(self, panel: MinutePanel, px: np.ndarray, full: np.ndarray, funds: list[int], spy: int):
        """beta and sigma_e (each D x 9) and sigma_M (D), from the sessions before each day."""
        D, lookback = len(full), self.params["lookback_sessions"]
        window = _previous(full, lookback)
        starts, ends = _half_hour_prices(px, panel.o)
        with np.errstate(divide="ignore", invalid="ignore"):
            half_hours = ends / starts - 1.0                                # D x 13 x N
        market = _gather(half_hours[:, :, spy], window).reshape(D, -1)       # D x (13 x lookback)
        sigma_m, _ = _std_of_known(market)
        beta, sigma_e = np.full((D, len(funds)), np.nan), np.full((D, len(funds)), np.nan)
        for k, col in enumerate(funds):
            slope, sd, pairs = _line_fit(market, _gather(half_hours[:, :, col], window).reshape(D, -1))
            enough = pairs >= HALF_HOURS_NEEDED_PER_SESSION * lookback
            beta[:, k], sigma_e[:, k] = np.where(enough, slope, np.nan), np.where(enough, sd, np.nan)
        return beta, sigma_e, sigma_m

    def _entries(self, panel: MinutePanel) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Every entry as (day, check minute, fund), in order of day then minute. `fund`
        counts along SECTOR_FUNDS."""
        p = self.params
        funds, spy = _columns(panel, SECTOR_FUNDS), _columns(panel, [MARKET])[0]
        full = _full_sessions(panel)
        if not full.any():
            return _NO_ENTRIES
        D = len(full)
        px = panel.px()
        beta, sigma_e, sigma_m = self._yardsticks(panel, px, full, funds, spy)
        sold_at = np.zeros(D, dtype=np.int64)               # the minute at which the day's latest holding is sold
        found = []
        with np.errstate(divide="ignore", invalid="ignore"):
            for m in range(FIRST_CHECK, LAST_CHECK + 1, p["check_every"]):
                then, now = px[:, m - 1 - CHECK_SPAN], px[:, m - 1]       # P[m-31] and P[m-1], each D x N
                r = now / then - 1.0
                r_m = r[:, spy]
                z = (r[:, funds] - beta * r_m[:, None]) / sigma_e
                can = np.isfinite(then[:, funds]) & np.isfinite(z)         # a trade at or before m-31, and a yardstick
                z = np.where(can, z, np.inf)
                lowest = z.argmin(axis=1)                                 # of equals the first: the draft's list order
                ordinary = np.isfinite(then[:, spy]) & (np.abs(r_m) <= sigma_m)
                enter = full & (sold_at <= m) & ordinary & (z[np.arange(D), lowest] <= -p["z_entry"])
                days = np.flatnonzero(enter)
                sold_at[days] = m + p["hold_minutes"]
                found.append((days, np.full(len(days), m, dtype=np.int64), lowest[days]))
        return _by_day_then_minute(found)

    def _holdings(self, panel: MinutePanel, days: np.ndarray, minutes: np.ndarray, funds: np.ndarray) -> np.ndarray:
        W = self._zeros(panel)
        place = _places(self, panel)
        column = np.array([place[s] for s in SECTOR_FUNDS], dtype=np.int64)
        _hold_runs(W, days, minutes, self.params["hold_minutes"], column[funds])
        return W

    def weights(self, panel: MinutePanel) -> np.ndarray:
        return self._holdings(panel, *self._entries(panel))

    def null_weights(self, panel: MinutePanel, rng: np.random.Generator) -> np.ndarray:
        """The same entries and minutes; the fund of each entry is drawn evenly from the nine."""
        days, minutes, _ = self._entries(panel)
        return self._holdings(panel, days, minutes, rng.integers(0, len(SECTOR_FUNDS), size=len(days)))


# =================================================================================== L10
class SectorEndOfDayLoser(IntradayStrategy):
    """Draft L10: at 15:30 buy the sector fund that has fallen most since yesterday's close
    and sell it at the close.

    Signal: r_i = P_i[`signal_end_minute`] / C0_i - 1 for each of the nine sector funds (the
    move from yesterday's close to 15:00, minute 329). With `relative_to_spy`, r_i - r_SPY is
    ranked instead. The fund with the lowest value (ties: the first in the list) is held at
    weight 1 for minutes 360 to 389 and sold at the session's last traded price. One trade a
    day; none on early-close days.

    "A fund is not ranked if overnight_i[d] is missing or it has no trade by the signal
    minute. If fewer than seven funds are ranked, no trade that day."

    Note on `relative_to_spy`: taking the same number away from all nine returns does not
    change which is lowest, so this setting picks the same fund as the baseline whenever SPY's
    own return is known. When it is not known, nothing can be ranked and there is no trade.
    The rule's symbols include SPY only with this setting.

    The coin-flip twin (null_weights) holds, on every day the rule trades, one of the nine
    funds drawn evenly at random over the same minutes 360 to 389.
    """
    name = "sector_end_of_day_loser"
    defaults = {"signal_end_minute": 329, "relative_to_spy": False}

    def __init__(self, **params):
        super().__init__(**params)
        p = self.params
        # the order at minute 360 may use nothing later than minute 359
        p["signal_end_minute"] = _whole(self.name, "signal_end_minute", p["signal_end_minute"], 0, LAST_HALF_HOUR - 1)
        p["relative_to_spy"] = _yes_no(self.name, "relative_to_spy", p["relative_to_spy"])

    @property
    def symbols(self) -> list[str]:
        return [*SECTOR_FUNDS, MARKET] if self.params["relative_to_spy"] else list(SECTOR_FUNDS)

    def _picks(self, panel: MinutePanel) -> tuple[np.ndarray, np.ndarray]:
        """(the days traded, the fund chosen on each, counted along SECTOR_FUNDS)."""
        p = self.params
        funds = _columns(panel, SECTOR_FUNDS)
        spy = _columns(panel, [MARKET])[0] if p["relative_to_spy"] else None
        full = _full_sessions(panel)
        if not full.any():
            return _NO_ENTRIES[:2]
        r = _since_previous_close(panel, panel.px(), p["signal_end_minute"])
        score = r[:, funds]
        if spy is not None:
            score = score - r[:, spy][:, None]              # NaN for every fund when SPY's own return is unknown
        ranked = np.isfinite(score)
        lowest = np.where(ranked, score, np.inf).argmin(axis=1)             # of equals the first: the draft's list order
        days = np.flatnonzero(full & (ranked.sum(axis=1) >= MIN_RANKED))
        return days, lowest[days]

    def _holdings(self, panel: MinutePanel, days: np.ndarray, funds: np.ndarray) -> np.ndarray:
        W = self._zeros(panel)
        place = _places(self, panel)
        column = np.array([place[s] for s in SECTOR_FUNDS], dtype=np.int64)
        _hold_runs(W, days, np.full(len(days), LAST_HALF_HOUR, dtype=np.int64), HALF_HOUR, column[funds])
        return W

    def weights(self, panel: MinutePanel) -> np.ndarray:
        return self._holdings(panel, *self._picks(panel))

    def null_weights(self, panel: MinutePanel, rng: np.random.Generator) -> np.ndarray:
        """The same days and the same half hour; the fund is drawn evenly from the nine."""
        days, _ = self._picks(panel)
        return self._holdings(panel, days, rng.integers(0, len(SECTOR_FUNDS), size=len(days)))


# =================================================================================== L11 and L12
def _large_move_inputs(panel: MinutePanel, symbol: str, lookback: int):
    """What L11 and L12 share, for one symbol: r (the move from yesterday's close to 15:30,
    P[359] / C0 - 1), sigmaD (the standard deviation, dividing by n, of the daily returns R of
    the previous `lookback` sessions, early closes included) and whether enough of those
    returns are known. Each is one value per day."""
    col = _columns(panel, [symbol])[0]
    px = panel.px()
    r = _since_previous_close(panel, px, LAST_HALF_HOUR - 1)[:, col]
    daily = _daily_returns_from_bars(panel, px)[:, col]
    any_session = np.ones(len(panel.days), dtype=bool)                  # "a daily return is a daily return"
    sigma, known = _std_of_known(_gather(daily, _previous(any_session, lookback)))
    return r, sigma, known >= _share(lookback, *SESSIONS_NEEDED)


def _last_half_hour(strategy: IntradayStrategy, panel: MinutePanel, symbol: str, days: np.ndarray) -> np.ndarray:
    """Weight 1 in `symbol` for minutes 360 to 389 on the days marked True."""
    W = strategy._zeros(panel)
    W[days, LAST_HALF_HOUR:FULL_SESSION, _places(strategy, panel)[symbol]] = 1.0
    return W


class LateDayContinuationLargeMove(IntradayStrategy):
    """Draft L11: own the fund (SPY) in the last half hour after a large rise from yesterday's
    close to 15:30.

    r = P[359] / C0 - 1. sigmaD[d] is the standard deviation (dividing by n) of the previous
    `lookback_sessions` (20) daily close-to-close returns, each computed as the draft says,
    R[d'] = (1 + overnight[d']) x L[d'] / o[d', f'] - 1, on each day's own price scale. Early
    closes count in that window. If r >= `move_mult` x sigmaD[d], the weight is 1 in minutes
    360 to 389; otherwise flat. One trade a day, none on early-close days, and none "if
    overnight[d] is missing or fewer than 15 of the 20 earlier daily returns are known".

    Readings taken: L[d'] is the last traded price of day d' inside the minute grid (px at its
    last minute), not the closing-auction print, so R is not the panel's day_return field; a
    session before the panel begins is an unknown return.

    Twin: day_shuffle (the generic one).
    """
    name = "late_day_continuation_large_move"
    defaults = {"symbol": "SPY", "move_mult": 1.0, "lookback_sessions": 20}

    def __init__(self, **params):
        super().__init__(**params)
        p = self.params
        p["symbol"] = _ticker(self.name, "symbol", p["symbol"])
        p["move_mult"] = _number(self.name, "move_mult", p["move_mult"])
        p["lookback_sessions"] = _whole(self.name, "lookback_sessions", p["lookback_sessions"], 1)

    @property
    def symbols(self) -> list[str]:
        return [self.params["symbol"]]

    def weights(self, panel: MinutePanel) -> np.ndarray:
        p = self.params
        full = _full_sessions(panel)
        if not full.any():
            _columns(panel, self.symbols)
            return self._zeros(panel)
        r, sigma, enough = _large_move_inputs(panel, p["symbol"], p["lookback_sessions"])
        return _last_half_hour(self, panel, p["symbol"], full & enough & (r >= p["move_mult"] * sigma))


class LateDayReversalLargeFall(IntradayStrategy):
    """Draft L12: own the fund (SPY) in the last half hour after a large fall from yesterday's
    close to 15:30. "The same terms, inputs and handling as L11, with the sign reversed."

    r = P[359] / C0 - 1 and sigmaD[d] exactly as in L11 (see LateDayContinuationLargeMove).
    If r <= -`move_mult` x sigmaD[d], the weight is 1 in minutes 360 to 389; otherwise flat.
    One trade a day at most, none on early-close days, and none if overnight[d] is missing or
    fewer than 15 of the 20 earlier daily returns are known.

    Twin: day_shuffle (the generic one).
    """
    name = "late_day_reversal_large_fall"
    defaults = {"symbol": "SPY", "move_mult": 1.0, "lookback_sessions": 20}

    def __init__(self, **params):
        super().__init__(**params)
        p = self.params
        p["symbol"] = _ticker(self.name, "symbol", p["symbol"])
        p["move_mult"] = _number(self.name, "move_mult", p["move_mult"])
        p["lookback_sessions"] = _whole(self.name, "lookback_sessions", p["lookback_sessions"], 1)

    @property
    def symbols(self) -> list[str]:
        return [self.params["symbol"]]

    def weights(self, panel: MinutePanel) -> np.ndarray:
        p = self.params
        full = _full_sessions(panel)
        if not full.any():
            _columns(panel, self.symbols)
            return self._zeros(panel)
        r, sigma, enough = _large_move_inputs(panel, p["symbol"], p["lookback_sessions"])
        return _last_half_hour(self, panel, p["symbol"], full & enough & (r <= -p["move_mult"] * sigma))


# =================================================================================== L13
class SectorSameSlotPeriodicity(IntradayStrategy):
    """Draft L13: in each half hour, own the sector fund that has done best in that same half
    hour over the last 20 sessions.

    rho[d', s, i] is fund i's return in half hour s of an earlier day d' (slot 0 from the open
    of the 09:30 bar, so the overnight move is left out). The score S[d, s, i] is the average
    of rho[d', s, i] over the previous `lookback_sessions` (20) full-length sessions. In every
    minute of slot s the weight is 1 in the fund with the highest score (ties: the first in
    the list). With `skip_first_slot`, slot 0 (09:30 to 10:00) is flat.

    Every score uses earlier days only, so the whole day's schedule is fixed before the open
    and nothing of day d is read. When the chosen fund is the same in consecutive slots it is
    simply held on. No trade on early-close days, which are also skipped in the window.

    "A fund is not ranked in slot s unless at least 15 of the 20 earlier sessions give a value
    of rho. If no fund can be ranked, the slot is flat." The average is over the sessions that
    give a value. For the neighbour with a window of one session the same share applies: that
    one session must give a value (the draft gives no number for it).

    Twin: day_shuffle (the generic one).
    """
    name = "sector_same_slot_periodicity"
    defaults = {"lookback_sessions": 20, "skip_first_slot": False}

    def __init__(self, **params):
        super().__init__(**params)
        p = self.params
        p["lookback_sessions"] = _whole(self.name, "lookback_sessions", p["lookback_sessions"], 1)
        p["skip_first_slot"] = _yes_no(self.name, "skip_first_slot", p["skip_first_slot"])

    @property
    def symbols(self) -> list[str]:
        return list(SECTOR_FUNDS)

    def _schedule(self, panel: MinutePanel) -> np.ndarray:
        """D x 13: the fund held in each half hour of each day, counted along SECTOR_FUNDS; -1 where flat."""
        p = self.params
        funds = _columns(panel, SECTOR_FUNDS)
        full = _full_sessions(panel)
        D, slots = len(full), FULL_SESSION // HALF_HOUR
        if not full.any():
            return np.full((D, slots), -1, dtype=np.int64)
        starts, ends = _half_hour_prices(panel.px(), panel.o)
        with np.errstate(divide="ignore", invalid="ignore"):
            rho = (ends / starts - 1.0)[:, :, funds]                    # D x 13 x 9
        window = _previous(full, p["lookback_sessions"])
        total, count = np.zeros(rho.shape), np.zeros(rho.shape, dtype=np.int64)
        for j in range(window.shape[1]):                                # the most recent session first, then one further back each time
            values = rho[np.maximum(window[:, j], 0)]
            given = np.isfinite(values) & (window[:, j] >= 0)[:, None, None]
            total += np.where(given, values, 0.0)
            count += given
        ranked = count >= _share(p["lookback_sessions"], *SESSIONS_NEEDED)
        score = np.where(ranked, total / np.maximum(count, 1), -np.inf)
        best = score.argmax(axis=2)                                     # of equals the first: the draft's list order
        schedule = np.where(ranked.any(axis=2) & full[:, None], best, -1)
        if p["skip_first_slot"]:
            schedule[:, 0] = -1
        return schedule

    def weights(self, panel: MinutePanel) -> np.ndarray:
        W = self._zeros(panel)
        schedule = self._schedule(panel)
        if (schedule < 0).all():
            return W
        place = _places(self, panel)
        column = np.array([place[s] for s in SECTOR_FUNDS], dtype=np.int64)
        by_minute = np.repeat(schedule, HALF_HOUR, axis=1)                # D x 390
        days, minutes = np.nonzero(by_minute >= 0)
        W[days, minutes, column[by_minute[days, minutes]]] = 1.0
        return W


# =================================================================================== L14
class LaggardOfPairReversion(IntradayStrategy):
    """Draft L14: when the two funds of `pair` drift apart over 30 minutes, buy the one that
    lagged and hold it 30 minutes. A is the first fund of the pair (SPY), B the second (DIA).

    Gap at check m: x[m] = ln(P_B[m-1] / P_B[m-31]) - ln(P_A[m-1] / P_A[m-31]). The yardstick
    sigma_x, fixed before the open, is the standard deviation of the same quantity over the 13
    half hours of each of the previous `lookback_sessions` (20) full-length sessions, "the
    first half hour measured from each fund's own open". It "needs at least 200 complete half
    hours" (complete: both funds give a value).

    Check minutes m = 45, 60, ..., 345 (every `check_every` minutes). Only if flat:
    if x[m] <= -`z_entry` x sigma_x, B lagged: hold B for minutes m to m + `hold_minutes` - 1;
    if x[m] >= +`z_entry` x sigma_x, A lagged: hold A for the same minutes.
    The holding is sold at minute m + `hold_minutes`. While holding, no other entry. At the
    check minute when a holding ends a new entry may be made; in the same fund the weight
    simply stays 1. The other leg is never shorted.

    No entry at check m unless both funds have a trade at or before minute m-31 today. No
    trade on early-close days, which are also skipped in the window.

    Readings taken where the draft is silent: "own open" is the open of the 09:30 bar, o[0],
    as in L09 and L13; the standard deviation is about the mean and divides by n; a holding
    that would run past 15:59 is sold at the close.

    The coin-flip twin (null_weights) keeps every entry and its minutes and holds A or B with
    probability one half each, a new flip at each entry.
    """
    name = "laggard_of_pair_reversion"
    defaults = {"pair": "SPY,DIA", "z_entry": 2.0, "hold_minutes": 30, "lookback_sessions": 20, "check_every": 15}

    def __init__(self, **params):
        super().__init__(**params)
        p = self.params
        legs = [leg.strip() for leg in p["pair"].split(",")] if isinstance(p["pair"], str) else []
        if len(legs) != 2 or not all(legs) or legs[0] == legs[1]:
            raise ValueError(f"{self.name}: pair must name two different funds, like 'SPY,DIA', not {p['pair']!r}")
        self._legs = legs
        p["z_entry"] = _number(self.name, "z_entry", p["z_entry"])
        p["hold_minutes"] = _whole(self.name, "hold_minutes", p["hold_minutes"], 1)
        p["lookback_sessions"] = _whole(self.name, "lookback_sessions", p["lookback_sessions"], 1)
        p["check_every"] = _whole(self.name, "check_every", p["check_every"], 1)

    @property
    def symbols(self) -> list[str]:
        return list(self._legs)

    def _entries(self, panel: MinutePanel) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Every entry as (day, check minute, leg), in order of day then minute. leg 0 is A, 1 is B."""
        p = self.params
        a, b = _columns(panel, self._legs)
        full = _full_sessions(panel)
        if not full.any():
            return _NO_ENTRIES
        D, lookback = len(full), p["lookback_sessions"]
        px = panel.px()
        with np.errstate(divide="ignore", invalid="ignore"):
            starts, ends = _half_hour_prices(px, panel.o)
            past = np.log(ends[:, :, b] / starts[:, :, b]) - np.log(ends[:, :, a] / starts[:, :, a])       # D x 13
            sigma, known = _std_of_known(_gather(past, _previous(full, lookback)).reshape(D, -1))
            sigma = np.where(known >= HALF_HOURS_NEEDED_PER_SESSION * lookback, sigma, np.nan)
            sold_at = np.zeros(D, dtype=np.int64)           # the minute at which the day's latest holding is sold
            found = []
            for m in range(FIRST_CHECK, LAST_CHECK + 1, p["check_every"]):
                then, now = px[:, m - 1 - CHECK_SPAN], px[:, m - 1]       # P[m-31] and P[m-1], each D x N
                x = np.log(now[:, b] / then[:, b]) - np.log(now[:, a] / then[:, a])
                ready = full & (sold_at <= m) & np.isfinite(then[:, a]) & np.isfinite(then[:, b])
                b_lagged = ready & (x <= -p["z_entry"] * sigma)
                a_lagged = ready & ~b_lagged & (x >= p["z_entry"] * sigma)
                days = np.flatnonzero(b_lagged | a_lagged)
                sold_at[days] = m + p["hold_minutes"]
                found.append((days, np.full(len(days), m, dtype=np.int64), b_lagged[days].astype(np.int64)))
        return _by_day_then_minute(found)

    def _holdings(self, panel: MinutePanel, days: np.ndarray, minutes: np.ndarray, legs: np.ndarray) -> np.ndarray:
        W = self._zeros(panel)
        place = _places(self, panel)
        column = np.array([place[s] for s in self._legs], dtype=np.int64)
        _hold_runs(W, days, minutes, self.params["hold_minutes"], column[legs])
        return W

    def weights(self, panel: MinutePanel) -> np.ndarray:
        return self._holdings(panel, *self._entries(panel))

    def null_weights(self, panel: MinutePanel, rng: np.random.Generator) -> np.ndarray:
        """The same entries and minutes; at each entry a coin flip picks A or B."""
        days, minutes, _ = self._entries(panel)
        return self._holdings(panel, days, minutes, rng.integers(0, 2, size=len(days)))


# =================================================================================== L15
class ScheduledReleaseFallFade(IntradayStrategy):
    """Draft L15: on CPI, payrolls and FOMC days, buy the fund (SPY) for an hour after the
    first reaction to the release is a sharp fall.

    Event days come from the panel's calendar, panel.known: a release day has `cpi` or
    `empsit` set, an FOMC day has `fomc` set (scheduled dates only, public in advance).

    Morning trade, on release days. g = overnight[d]. sigmaN[d] is the standard deviation
    (dividing by n) of overnight over the previous `lookback_sessions` (60) sessions, defined
    if at least 50 are known. If the day's first traded minute is 0 and
    g <= -`move_mult` x sigmaN[d], the weight is 1 in minutes 1 to `hold_minutes` (60); the
    holding is sold at the first price of minute `hold_minutes` + 1.

    Afternoon trade, on FOMC days. a = P[284] / P[269] - 1 (the end of the 13:59 bar to the
    end of the 14:14 bar). sigmaF[d] is the standard deviation (dividing by n) of the same
    quantity over the previous 60 full-length sessions that are neither FOMC nor release days,
    defined if at least 50 are known. If a <= -`move_mult` x sigmaF[d], the weight is 1 in
    minutes 285 to 284 + `hold_minutes`; sold at the first price of the minute after.

    A day can have both trades. No trade on early-close days. "No trade if overnight[d] or a
    yardstick is missing, or SPY has no bar at minute 0 (morning) or no trade by minute 269
    (afternoon)."

    Readings taken: that last sentence is read literally, so a day on which overnight[d] is
    missing, or on which either yardstick is not defined, has no trade of either kind; with
    `move_mult` 0 the test g <= 0 is also literal, so an exactly unchanged open counts; the
    draft's sentence about storing the calendar in aux is replaced by panel.known, which the
    conventions added for it.

    The coin-flip twin (null_weights) keeps the minutes and moves each trade to another day:
    for each trade it draws, without replacement, a full-length session of the same calendar
    year that is neither an FOMC nor a release day, and holds the fund there over the same
    minutes. No session is drawn twice in one twin.
    """
    name = "scheduled_release_fall_fade"
    defaults = {"symbol": "SPY", "move_mult": 1.0, "hold_minutes": 60, "lookback_sessions": 60}

    def __init__(self, **params):
        super().__init__(**params)
        p = self.params
        p["symbol"] = _ticker(self.name, "symbol", p["symbol"])
        p["move_mult"] = _number(self.name, "move_mult", p["move_mult"])
        p["hold_minutes"] = _whole(self.name, "hold_minutes", p["hold_minutes"], 1)
        p["lookback_sessions"] = _whole(self.name, "lookback_sessions", p["lookback_sessions"], 1)

    @property
    def symbols(self) -> list[str]:
        return [self.params["symbol"]]

    def _calendar(self, panel: MinutePanel) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """(release days, FOMC days, ordinary full-length sessions), each True/False per session."""
        release, fomc = _flag(panel, "cpi") | _flag(panel, "empsit"), _flag(panel, "fomc")
        return release, fomc, _full_sessions(panel) & ~release & ~fomc

    def _trades(self, panel: MinutePanel) -> tuple[np.ndarray, np.ndarray]:
        """(days with the morning trade, days with the afternoon trade), each True/False per session."""
        p = self.params
        col = _columns(panel, [p["symbol"]])[0]
        release, fomc, ordinary = self._calendar(panel)
        full = _full_sessions(panel)
        D, lookback = len(full), p["lookback_sessions"]
        if not full.any():
            return np.zeros(D, dtype=bool), np.zeros(D, dtype=bool)
        px = panel.px()
        needed = _share(lookback, *RELEASE_SESSIONS_NEEDED)
        g = panel.overnight[:, col]
        sigma_n, known_n = _std_of_known(_gather(g, _previous(np.ones(D, dtype=bool), lookback)))
        before, after = px[:, FOMC_BEFORE, col], px[:, FOMC_AFTER, col]
        with np.errstate(divide="ignore", invalid="ignore"):
            a = after / before - 1.0
        sigma_f, known_f = _std_of_known(_gather(a, _previous(ordinary, lookback)))
        # read literally: no trade of either kind if overnight[d] or a yardstick is missing
        ready = full & np.isfinite(g) & (known_n >= needed) & (known_f >= needed)
        morning = ready & release & ~np.isnan(panel.o[:, 0, col]) & (g <= -p["move_mult"] * sigma_n)
        afternoon = ready & fomc & np.isfinite(before) & (a <= -p["move_mult"] * sigma_f)
        return morning, afternoon

    def _holdings(self, panel: MinutePanel, morning_days: np.ndarray, afternoon_days: np.ndarray) -> np.ndarray:
        """Weight 1 over the morning minutes on the first list of days and over the afternoon
        minutes on the second (days as positions)."""
        W = self._zeros(panel)
        column, hold = _places(self, panel)[self.params["symbol"]], self.params["hold_minutes"]
        W[morning_days, 1:min(1 + hold, FULL_SESSION), column] = 1.0
        W[afternoon_days, FOMC_AFTER + 1:min(FOMC_AFTER + 1 + hold, FULL_SESSION), column] = 1.0
        return W

    def weights(self, panel: MinutePanel) -> np.ndarray:
        morning, afternoon = self._trades(panel)
        return self._holdings(panel, np.flatnonzero(morning), np.flatnonzero(afternoon))

    def null_weights(self, panel: MinutePanel, rng: np.random.Generator) -> np.ndarray:
        """Each trade moved to an ordinary full-length session of its own calendar year, drawn
        without replacement; the minutes held are the same."""
        morning, afternoon = self._trades(panel)
        _, _, ordinary = self._calendar(panel)
        years = panel.days.year.to_numpy()
        trade_days = np.r_[np.flatnonzero(morning), np.flatnonzero(afternoon)]
        is_afternoon = np.r_[np.zeros(int(morning.sum()), dtype=bool), np.ones(int(afternoon.sum()), dtype=bool)]
        order = np.lexsort((is_afternoon, trade_days))      # by day, the morning trade before the afternoon one
        trade_days, is_afternoon = trade_days[order], is_afternoon[order]
        drawn = np.empty(len(trade_days), dtype=np.int64)
        for year in np.unique(years[trade_days]):
            mine = years[trade_days] == year
            pool = np.flatnonzero(ordinary & (years == year))
            if len(pool) < int(mine.sum()):
                raise ValueError(f"{self.name}: {year} has {int(mine.sum())} trades but only {len(pool)} ordinary "
                                 "full-length sessions to move them to")
            drawn[mine] = rng.choice(pool, size=int(mine.sum()), replace=False)
        return self._holdings(panel, drawn[~is_afternoon], drawn[is_afternoon])


# =================================================================================== L16
class FirstHalfHourMomentumVolatile(IntradayStrategy):
    """Draft L16: own the fund (SPY) in the last half hour after an up first half hour, only
    on unusually volatile mornings. It is draft L01's baseline with one more condition.

    From L01: r1 = P[29] / C0 - 1, the move from yesterday's close to 10:00. The holding is
    weight 1 in minutes 360 to 389. No trade on early-close days, and none if overnight[d] is
    missing or there is no trade by minute 29.

    The extra condition, from minutes 0 to 29:
      `measure` "volatility": RV[d] = the square root of the sum over k = 1 to 29 of
          ln(P[k] / P[k-1])^2. The condition is RV[d] >= `vol_ratio` x the median of RV over
          the previous `lookback_sessions` (20) full-length sessions.
      `measure` "volume": VOL[d] = the sum of v[0..29], with the same test against the median
          of VOL.
    Hold only if r1 > 0 and the condition holds. "The median needs at least 15 of the 20
    earlier sessions; no trade otherwise."

    Readings taken where the draft is silent: RV exists only if all 29 terms do, that is if
    the 09:30 bar has a trade; a session whose RV does not exist gives the median no value.
    Volumes of earlier days are put on today's share basis with split_factor before they are
    compared, as section 2 of the conventions requires for any comparison across days.

    Twin: day_shuffle (the generic one).
    """
    name = "first_half_hour_momentum_volatile"
    defaults = {"symbol": "SPY", "vol_ratio": 1.5, "lookback_sessions": 20, "measure": "volatility"}

    def __init__(self, **params):
        super().__init__(**params)
        p = self.params
        p["symbol"] = _ticker(self.name, "symbol", p["symbol"])
        p["vol_ratio"] = _number(self.name, "vol_ratio", p["vol_ratio"])
        p["lookback_sessions"] = _whole(self.name, "lookback_sessions", p["lookback_sessions"], 1)
        if p["measure"] not in ("volatility", "volume"):
            raise ValueError(f"{self.name}: measure must be 'volatility' or 'volume', not {p['measure']!r}")

    @property
    def symbols(self) -> list[str]:
        return [self.params["symbol"]]

    def weights(self, panel: MinutePanel) -> np.ndarray:
        p = self.params
        col = _columns(panel, [p["symbol"]])[0]
        full = _full_sessions(panel)
        if not full.any():
            return self._zeros(panel)
        px = panel.px()
        r1 = _since_previous_close(panel, px, HALF_HOUR - 1)[:, col]
        window = _previous(full, p["lookback_sessions"])
        if p["measure"] == "volatility":
            first_half_hour = px[:, :HALF_HOUR, col]                    # P[0] to P[29]
            with np.errstate(divide="ignore", invalid="ignore"):
                steps = np.log(first_half_hour[:, 1:] / first_half_hour[:, :-1])       # k = 1 to 29
            today = np.sqrt((steps * steps).sum(axis=1))                # NaN unless all 29 terms exist
            earlier = _gather(today, window)
        else:
            today = panel.v[:, :HALF_HOUR, col].sum(axis=1)
            basis = panel.split_factor[:, col]
            with np.errstate(divide="ignore", invalid="ignore"):
                earlier = _gather(today, window) * (basis[:, None] / _gather(basis, window))       # on today's share basis
        median, known = _median_of_known(earlier)
        unusual = (known >= _share(p["lookback_sessions"], *SESSIONS_NEEDED)) & (today >= p["vol_ratio"] * median)
        return _last_half_hour(self, panel, p["symbol"], full & (r1 > 0) & unusual)


REGISTRY_B = {cls.name: cls for cls in (
    SectorResidualFallReversal, SectorEndOfDayLoser, LateDayContinuationLargeMove, LateDayReversalLargeFall,
    SectorSameSlotPeriodicity, LaggardOfPairReversion, ScheduledReleaseFallFade, FirstHalfHourMomentumVolatile)}
