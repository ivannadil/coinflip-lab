"""Stock backtest engine: bars and nights, positions held for days. Paper research only.

A rule supplies W (D x B x K), the fraction of capital held in key k during bar b of day d, and N (D x K), the
fraction held from the close of day d to the open of day d+1 (section 3 of research/CONVENTIONS-STOCKS.md). In time
order a day is: its night (holding N[d-1]), then its bars 0 .. n_bars[d]-1. Each of these is a *segment*; the
engine lays them out on one line of S slots (slot 0 is the night of day 0, which holds nothing), plus one extra
slot S for the night after the last day, which only says whether a holding was still open at the end.

    a change of weight at the start of bar b is filled at fill()[d, b], at the close at close_fill()[d]
    bar return     fill[d, b+1] / fill[d, b] - 1, the last bar close_fill[d] / fill[d, last] - 1
    night return   night[d] (total return: dividends, splits and spin-offs counted)
    night excess   sum over keys of N[d-1, k] x (night[d, k] - rf_night[d]), minus the cost of the close of d-1
    bar excess     sum over keys of W[d, b, k] x the bar's return, minus the cost of that bar's transition
    day's result   the product of (1 + segment) over the night and the bars, minus 1

Days without a daily bar (section 4). A key with no daily bar on a day cannot be traded that day, neither bought nor
sold: a rise in its weight is set to 0 and counted in zeroed_weights, and the weight already held is carried, with
return 0, to the first transition that can be filled (ENGINE-NOTES item E1). The move from the last close before such
a gap to the next open is counted in the first night after it (item E2). If a held key has no daily bar on 5 sessions
in a row, the holding ends on its last day with a bar: worth that day's close if the close was at least half of the
close 20 sessions earlier (both on one share basis), otherwise worth zero. The holding carried past that close is
sold there (charged at that close's rate); for a failure its value is lost in the day's last bar, and so is anything
bought at that close. Nothing more is held in the key until the rule's own weight in it goes back to 0 (items E3 to
E5).

The engine cannot see how the weights were made; qlab/stocks/leak.py checks that they used only what was known.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .costs import StockCostModel
from .panel import StockPanel, _RulesView

SUM_TOLERANCE = 1e-9             # weights may sum to 1 plus this
NEGATIVE_TOLERANCE = 1e-12       # weights down to minus this are rounding noise and count as 0
RISE_TOLERANCE = 1e-12           # a weight "rises" when it goes up by more than this
STOP_SESSIONS = 5                # no daily bar on this many sessions in a row: the stock stopped trading
STOP_LOOKBACK = 20               # its last close is compared with the close this many sessions earlier
FAILED_FRACTION = 0.5            # below half of it: a failure, worth zero
TRADE_COLUMNS = ["key", "entry_day", "entry_at", "exit_day", "exit_at", "segments", "nights", "weight", "gross",
                 "ret", "ended_by"]
STOPPED, FAILED = "stopped_trading", "failed"


@dataclass
class StockResult:
    days: pd.DatetimeIndex
    keys: list[str]
    daily_excess: pd.Series         # net of costs, in excess of cash
    daily_gross_excess: pd.Series   # the same before costs
    daily_cost: pd.Series           # the day's total cost, as a fraction of capital
    exposure: pd.Series             # mean total weight over the day's segments (its night and its bars)
    turnover: pd.Series             # the day's traded value (the close before it, and its bars)
    trades: pd.DataFrame            # one row per trade (section 7)
    zeroed_weights: int             # cells whose weight the engine could not hold (no daily bar, or a stopped stock)
    pnl_by_key: pd.Series = field(default=None)    # each key's sum of segment excess returns minus its costs
    spy_excess: pd.Series = field(default=None)    # SPY's daily excess return over cash, (1+night-rf)(1+day)-1

    def slice(self, start=None, end=None) -> "StockResult":
        """The daily series and the trades that start between two dates (the scored stretch)."""
        mask = np.ones(len(self.days), dtype=bool)
        if start is not None:
            mask &= self.days >= pd.Timestamp(start)
        if end is not None:
            mask &= self.days <= pd.Timestamp(end)
        days = self.days[mask]
        t = self.trades
        tm = np.ones(len(t), dtype=bool)
        if len(t) and start is not None:
            tm &= (t["entry_day"] >= pd.Timestamp(start)).to_numpy()
        if len(t) and end is not None:
            tm &= (t["entry_day"] <= pd.Timestamp(end)).to_numpy()
        pick = lambda s: None if s is None else s[mask]       # noqa: E731
        return StockResult(days, list(self.keys), pick(self.daily_excess), pick(self.daily_gross_excess),
                           pick(self.daily_cost), pick(self.exposure), pick(self.turnover),
                           t[tm].reset_index(drop=True), self.zeroed_weights, self.pnl_by_key, pick(self.spy_excess))


# ====================================================================================================== the slot line
@dataclass
class Grid:
    """The segments of a panel in time order: for each day its night slot, then its bar slots; one more slot S
    (the night after the last day) at the end."""
    D: int
    B: int
    K: int
    S: int
    n_bars: np.ndarray          # D
    day_start: np.ndarray       # D + 1: the slot of each day's night; day_start[D] = S
    slot_day: np.ndarray        # S + 1: the day each slot belongs to (D for slot S)
    slot_bar: np.ndarray        # S + 1: the bar of each slot, -1 for a night
    tau: np.ndarray             # S + 1: the day on which the transition into the slot happens
    bar_slot: np.ndarray        # D x B: the slot of each bar, -1 beyond the session
    inside: np.ndarray          # D x B, True inside the session
    bar_slots: np.ndarray       # the slots of the inside bars, in the order of a row-major D x B scan

    @property
    def is_night(self) -> np.ndarray:
        return self.slot_bar < 0


def make_grid(panel: StockPanel) -> Grid:
    nb = np.asarray(panel.n_bars, dtype=np.int64)
    D, B, K = panel.o.shape
    per_day = 1 + nb
    day_start = np.r_[0, np.cumsum(per_day)].astype(np.int64)
    S = int(day_start[-1])
    slot_day = np.r_[np.repeat(np.arange(D), per_day), D].astype(np.int64)
    position = np.r_[np.arange(S) - np.repeat(day_start[:-1], per_day), 0]
    slot_bar = position - 1
    tau = np.where(slot_bar < 0, slot_day - 1, slot_day)
    tau[0] = 0 if D else 0
    inside = np.arange(B)[None, :] < nb[:, None]
    bar_slot = np.where(inside, day_start[:-1, None] + 1 + np.arange(B)[None, :], -1)
    return Grid(D, B, K, S, nb, day_start, slot_day, slot_bar, tau, bar_slot, inside, bar_slot[inside])


def to_slots(W: np.ndarray, N: np.ndarray, g: Grid) -> np.ndarray:
    """(S + 1) x K: the weight held in each slot (W in bar slots, N[d-1] in day d's night slot, N[D-1] in slot S)."""
    T = np.zeros((g.S + 1, g.K))
    if g.D:
        T[g.day_start[1:g.D]] = N[:g.D - 1]
        T[g.S] = N[g.D - 1]
        T[g.bar_slots] = W.reshape(g.D * g.B, g.K)[g.inside.ravel()]
    return T


def from_slots(T: np.ndarray, g: Grid) -> tuple[np.ndarray, np.ndarray]:
    """W (D x B x K) and N (D x K) from slot weights (the inverse of to_slots)."""
    W = np.zeros((g.D, g.B, g.K))
    N = np.zeros((g.D, g.K))
    if g.D:
        W.reshape(g.D * g.B, g.K)[g.inside.ravel()] = T[g.bar_slots]
        N[:g.D - 1] = T[g.day_start[1:g.D]]
        N[g.D - 1] = T[g.S]
    return W, N


def _where(g: Grid, panel: StockPanel, s: int) -> str:
    d = int(g.tau[s])
    at = "the close" if g.slot_bar[s] < 0 else f"bar {int(g.slot_bar[s])}"
    return f"{panel.days[d].date()} {at}"


def checked(W, N, panel: StockPanel, g: Grid | None = None) -> np.ndarray:
    """The weights as slot weights, or ValueError when they break the rules of section 3."""
    g = g or make_grid(panel)
    W = np.asarray(W, dtype=np.float64)
    N = np.asarray(N, dtype=np.float64)
    if W.shape != panel.o.shape:
        raise ValueError(f"W has shape {W.shape}; this panel needs {panel.o.shape} (days x bars x keys)")
    if N.shape != panel.O.shape:
        raise ValueError(f"N has shape {N.shape}; this panel needs {panel.O.shape} (days x keys)")
    for name, X in (("W", W), ("N", N)):
        if not np.isfinite(X).all():
            raise ValueError(f"{name} contains NaN or infinity")
        if (X < -NEGATIVE_TOLERANCE).any():
            raise ValueError(f"negative weights in {name}: this lab is long-only")
    if (W < 0).any():
        W = np.where(W < 0, 0.0, W)                 # rounding noise below zero counts as 0 (the caller's array is kept)
    if (N < 0).any():
        N = np.where(N < 0, 0.0, N)
    if (W.sum(axis=2) > 1.0 + SUM_TOLERANCE).any():
        raise ValueError("weights sum above 1 in a bar: no leverage")
    if (N.sum(axis=1) > 1.0 + SUM_TOLERANCE).any():
        raise ValueError("weights sum above 1 in a night: no leverage")
    outside = ~g.inside
    if outside.any() and (W[outside] != 0).any():
        raise ValueError("non-zero weight in a bar at or beyond the session's last bar (n_bars)")
    T = to_slots(W, N, g)
    rise = np.zeros(T.shape, dtype=bool)
    rise[1:] = T[1:] - T[:-1] > RISE_TOLERANCE
    s, k = np.nonzero(rise)
    if len(s):
        bad = panel.U[g.tau[s], k] != 1
        if bad.any():
            i = int(np.flatnonzero(bad)[0])
            raise ValueError(f"entering outside the universe: the weight in {panel.keys[k[i]]} rises at "
                             f"{_where(g, panel, int(s[i]))}, where U is not 1 ({int(bad.sum())} such rises)")
    return T


# ====================================================================================================== the market
@dataclass
class Market:
    """Everything the panel and the cost model fix before any weight is known."""
    grid: Grid
    R: np.ndarray               # (S + 1) x K return of each key over each slot (0 where it has none)
    rf: np.ndarray              # S + 1: cash accrual of each slot (nights only)
    tradable: np.ndarray        # (S + 1) x K: True where the transition into the slot can be filled
    side: np.ndarray            # (S + 1) x K: cost per side of the transition into the slot
    stops: dict                 # key index -> list of (night slot after the last day with a bar, kind)
    complete: bool              # every transition of every key can be filled and no stock stops: nothing to adjust
    spy_excess: np.ndarray      # D: SPY's daily excess return (NaN without SPY)
    has_daily: np.ndarray       # D x K
    _nt_cum: np.ndarray | None = None

    def nt_cum(self) -> np.ndarray:
        """(S + 2) x K: how many slots before each slot cannot be filled (for the twins)."""
        if self._nt_cum is None:
            out = np.zeros((self.R.shape[0] + 1, self.R.shape[1]), dtype=np.int32)
            np.cumsum(~self.tradable, axis=0, out=out[1:])
            self._nt_cum = out
        return self._nt_cum


def rf_night(panel: StockPanel) -> np.ndarray:
    """D: rf_night[d] = rf[d-1] x (calendar days from d-1 to d) / 360; 0 on the first day."""
    rf = np.nan_to_num(np.asarray(panel.aux.get("rf", np.zeros(len(panel.days))), dtype=float))
    out = np.zeros(len(panel.days))
    if len(panel.days) > 1:
        gap = np.diff(panel.days.values).astype("timedelta64[D]").astype(float)
        out[1:] = rf[:-1] * gap / 360.0
    return out


def make_market(panel: StockPanel, costs: StockCostModel, g: Grid | None = None) -> Market:
    if isinstance(panel, _RulesView):
        raise ValueError("the engine needs the full panel, not the for_rules() view that rules are handed")
    g = g or make_grid(panel)
    D, B, K, S = g.D, g.B, g.K, g.S
    fill, close = panel._fill_and_close()
    has = panel.has_daily()
    rows = np.arange(D)
    last = g.n_bars - 1
    R = np.zeros((S + 1, K))
    # bars: to the next bar's fill, the last bar to the close
    nxt = np.full_like(fill, np.nan)
    nxt[:, :-1] = fill[:, 1:]
    nxt[rows, last] = close
    with np.errstate(all="ignore"):
        ratio = nxt / fill - 1.0
    ratio[~((fill > 0) & (nxt > 0))] = 0.0
    R[g.bar_slots] = ratio.reshape(D * B, K)[g.inside.ravel()]
    del nxt, ratio
    # nights: the panel's total-return night, bridged across days without a daily bar
    night = np.where(np.isfinite(panel.night), panel.night, 0.0)
    if D > 1:
        regular = np.zeros((D, K), dtype=bool)
        regular[1:] = has[1:] & has[:-1] & np.isfinite(panel.C[:-1])
        night = np.where(regular, night, 0.0)                # irregular days are bridged just below
        for d, k in zip(*np.nonzero(has & ~regular)):
            if d == 0:
                continue
            night[d, k] = _bridged_night(panel, has, close, int(d), int(k))
    else:
        night[:] = 0.0
    R[g.day_start[:D]] = night
    R[0] = 0.0
    # stocks that stop trading
    stops: dict[int, list] = {}
    for k in np.flatnonzero(~has.all(axis=0)):
        for L in _stop_days(has[:, k]):
            kind = FAILED if _failed(panel, close, L, int(k)) else STOPPED
            stops.setdefault(int(k), []).append((int(g.day_start[L + 1]), kind))   # the night after the last bar day
    # cash, tradability, costs
    rfn = rf_night(panel)
    rf = np.zeros(S + 1)
    rf[g.day_start[:D]] = rfn
    tradable = has[np.maximum(g.tau, 0)]
    tradable[0] = True
    at_open, rest = costs.rates(panel)
    side = rest[np.maximum(g.tau, 0)]                       # nights (the close before) and later bars
    first_bars = g.day_start[:D] + 1
    side[first_bars] = at_open                              # bar 0: the opening auction
    spy = np.full(D, np.nan)
    if "SPY" in panel.ref:
        f = panel.ref["SPY"]
        with np.errstate(all="ignore"):
            spy = (1.0 + f.night - rfn) * (1.0 + f.day) - 1.0
        spy[~np.isfinite(spy)] = np.nan
    complete = bool(has.all()) and not stops
    return Market(g, R, rf, tradable, side, stops, complete, spy, has)


def _bridged_night(panel: StockPanel, has: np.ndarray, close: np.ndarray, d: int, k: int) -> float:
    """The night return into day d of a key whose last day with a daily bar before d is not d-1 (or whose close on
    d-1 is missing): from the last valuation price before d (close_fill of that day) to O[d], with the corporate
    actions of the days in between put on the new share basis. 0 if there is no earlier day with a bar."""
    earlier = np.flatnonzero(has[:d, k])
    if not len(earlier):
        return 0.0
    p = int(earlier[-1])
    base = close[p, k]
    for j in range(p + 1, d + 1):
        base = (base - panel.dividend[j, k] - panel.spin_value[j, k]) / panel.split[j, k]
    value = panel.O[d, k] / base - 1.0 if base > 0 else np.nan
    return float(value) if np.isfinite(value) else 0.0


def _stop_days(has_k: np.ndarray) -> list[int]:
    """The last days with a daily bar that are followed by at least STOP_SESSIONS sessions without one."""
    D = len(has_k)
    out = []
    padded = np.r_[True, has_k, True]
    starts = np.flatnonzero(padded[1:-1] & ~padded[2:])                 # the last bar day before a run without
    for L in starts:
        if L + STOP_SESSIONS <= D - 1 and not has_k[L + 1:L + 1 + STOP_SESSIONS].any():
            out.append(int(L))
    return out


def _failed(panel: StockPanel, close: np.ndarray, L: int, k: int) -> bool:
    """True if the key's last close fell to less than half of the close STOP_LOOKBACK sessions earlier (put on the
    same share basis). With no earlier close on the panel the ending counts as a failure (ENGINE-NOTES item E5)."""
    C = panel.C[:, k]
    ref_day = L - STOP_LOOKBACK
    if ref_day < 0:
        return True
    earlier = C[:ref_day + 1]
    candidates = np.flatnonzero(np.isfinite(earlier) & (earlier > 0))     # at L - 20, or the latest close before
    if not len(candidates):
        return True
    p = int(candidates[-1])
    ref = C[p]
    for j in range(p + 1, L + 1):
        ref = (ref - panel.dividend[j, k] - panel.spin_value[j, k]) / panel.split[j, k]
    last = close[L, k]
    return not (np.isfinite(last) and np.isfinite(ref) and last >= FAILED_FRACTION * ref)


# ====================================================================================================== effective weights
def effective_key(t: np.ndarray, tradable: np.ndarray, stop_slots=(), carried: float = 0.0):
    """One key's effective weights over a stretch of slots, given its target weights `t` and whether each slot's
    transition can be filled. Where it cannot, the weight held before stays as it is (nothing can be bought or
    sold). `stop_slots` are (slot, kind) pairs inside the stretch: the night slot after a stock's last day with a
    bar. A holding carried into it ends at that close: nothing is held from there until the rule's own weight goes
    back to 0. Returns (eff, ended): `ended` lists (slot, kind, weight carried into the slot) of each ending.
    `carried` is the weight held just before the stretch."""
    eff = np.array(t, dtype=np.float64, copy=True)
    idx = np.flatnonzero(~np.asarray(tradable, dtype=bool))
    if idx.size:
        breaks = np.flatnonzero(np.diff(idx) > 1) + 1
        for run in np.split(idx, breaks):
            a = int(run[0])
            eff[run] = eff[a - 1] if a > 0 else carried
    ended = []
    for slot, kind in sorted(stop_slots):
        if slot < len(eff) and eff[slot] > 0:
            weight = float(eff[slot])
            later = np.asarray(t[slot + 1:])
            zero = np.flatnonzero(later <= 0)
            until = slot + 1 + (int(zero[0]) if zero.size else len(later))
            eff[slot:until] = 0.0
            if until < len(eff) and not tradable[until]:
                # the rule's weight is back to 0 inside the gap: nothing is held from there to the next fill
                after = np.flatnonzero(np.asarray(tradable[until:], dtype=bool))
                stop = until + (int(after[0]) if after.size else len(eff) - until)
                eff[until:stop] = 0.0
            ended.append((slot, kind, weight))
    return eff, ended


def failure_loss(kind: str, held_last_bar: float, carried: float, bar_return: float) -> float:
    """The extra loss, as a fraction of capital, in the last bar of a stock that failed (worth zero at that close):
    the part of the last bar's holding carried past the close loses its value, min(held, carried) x (1 + the bar's
    return), and so does anything bought at that close, max(carried - held, 0). 0 for a stock that stopped trading
    at its close price."""
    if kind != FAILED:
        return 0.0
    return -(min(held_last_bar, carried) * (1.0 + bar_return) + max(carried - held_last_bar, 0.0))


def effective(T: np.ndarray, mk: Market) -> tuple[np.ndarray, int, dict]:
    """The weights the engine can hold, the number of cells it had to lower, and the endings of stopped stocks'
    holdings {(night slot after the last bar day, key): (kind, weight carried into it)}."""
    if mk.complete:
        return T, 0, {}
    held_before = np.zeros_like(T, dtype=bool)
    held_before[1:] = T[:-1] > 0
    keys = set(np.flatnonzero((~mk.tradable & ((T > 0) | held_before)).any(axis=0)).tolist())
    for k, events in mk.stops.items():
        if any(T[slot, k] > 0 for slot, _ in events):
            keys.add(k)
    if not keys:
        return T, 0, {}
    eff = T.copy()
    forced: dict = {}
    for k in sorted(keys):
        column, ended = effective_key(T[:, k], mk.tradable[:, k], mk.stops.get(k, []))
        eff[:, k] = column
        for slot, kind, weight in ended:
            forced[(slot, k)] = (kind, weight)
    zeroed = int(((T - eff) > RISE_TOLERANCE).sum())
    return eff, zeroed, forced


def next_tradable(mk: "Market") -> np.ndarray:
    """(S + 2) x K: for each slot, the first slot at or after it whose transition can be filled (S + 1 if none)."""
    S1 = mk.R.shape[0]
    out = np.full((S1 + 1, mk.R.shape[1]), S1, dtype=np.int64)
    for s in range(S1 - 1, -1, -1):
        out[s] = np.where(mk.tradable[s], s, out[s + 1])
    return out


def _costs(eff: np.ndarray, mk: Market, forced: dict | None = None) -> tuple[np.ndarray, np.ndarray]:
    """(|change| of weight into each slot, its cost), both (S + 1) x K. The ending of a stopped stock's holding is a
    sale at its last close, charged at that close's rate like any other."""
    dW = np.empty_like(eff)
    dW[0] = eff[0]
    np.subtract(eff[1:], eff[:-1], out=dW[1:])
    np.abs(dW, out=dW)
    return dW, dW * mk.side


def _losses(eff: np.ndarray, mk: Market, forced: dict) -> list[tuple[int, int, float]]:
    """(slot, key, loss) of every failure: the loss sits in the last bar of the stock's last day with a bar."""
    out = []
    for (slot, k), (kind, carried) in forced.items():
        if kind == FAILED:
            out.append((slot - 1, k, failure_loss(kind, float(eff[slot - 1, k]), carried, float(mk.R[slot - 1, k]))))
    return out


def daily_net(eff: np.ndarray, mk: Market, forced: dict) -> np.ndarray:
    """Each day's net excess return for effective weights: the same arithmetic as run() (the twins use this)."""
    g = mk.grid
    _, cost = _costs(eff, mk, forced)
    gross = (eff[:g.S] * (mk.R[:g.S] - mk.rf[:g.S, None])).sum(axis=1)
    for slot, _k, loss in _losses(eff, mk, forced):
        gross[slot] += loss
    net = gross - cost[:g.S].sum(axis=1)
    return _per_day(1.0 + net, g, np.multiply) - 1.0


def _per_day(values: np.ndarray, g: Grid, ufunc) -> np.ndarray:
    if g.D == 0:
        return np.zeros(0)
    return ufunc.reduceat(values, g.day_start[:g.D])


# ====================================================================================================== run
def run(W, N, panel: StockPanel, costs: StockCostModel | None = None) -> StockResult:
    """Simulate a rule's weights W (days x bars x keys) and N (days x keys) on the panel.

    Raises ValueError for a wrong shape, a weight that is not a finite number, a weight below -1e-12, weights
    summing above 1 + 1e-9 in a bar or a night, a non-zero weight at or beyond n_bars[d], and a weight that rises
    where the key is not in the universe that day. Weights between -1e-12 and 0 count as 0. The arrays it is given
    are never changed."""
    costs = costs or StockCostModel()
    g = make_grid(panel)
    T = checked(W, N, panel, g)
    mk = make_market(panel, costs, g)
    eff, zeroed, forced = effective(T, mk)
    return result(eff, zeroed, forced, mk, panel)


def result(eff: np.ndarray, zeroed: int, forced: dict, mk: Market, panel: StockPanel) -> StockResult:
    g = mk.grid
    S = g.S
    dW, cost = _costs(eff, mk, forced)
    excess = mk.R[:S] - mk.rf[:S, None]
    contribution = eff[:S] * excess
    gross = contribution.sum(axis=1)
    cost_slot = cost[:S].sum(axis=1)
    pnl = contribution.sum(axis=0) - cost[:S].sum(axis=0)
    del contribution, excess
    for slot, k, loss in _losses(eff, mk, forced):
        gross[slot] += loss
        pnl[k] += loss
    days = panel.days

    def per_day(values: np.ndarray) -> pd.Series:
        return pd.Series(values, index=days)

    exposure = _per_day(eff[:S].sum(axis=1), g, np.add) / (1.0 + g.n_bars) if g.D else np.zeros(0)
    return StockResult(
        days=days, keys=list(panel.keys),
        daily_excess=per_day(_per_day(1.0 + gross - cost_slot, g, np.multiply) - 1.0),
        daily_gross_excess=per_day(_per_day(1.0 + gross, g, np.multiply) - 1.0),
        daily_cost=per_day(_per_day(cost_slot, g, np.add)),
        exposure=per_day(exposure),
        turnover=per_day(_per_day(dW[:S].sum(axis=1), g, np.add)),
        trades=trades(eff, mk, panel, forced),
        zeroed_weights=int(zeroed),
        pnl_by_key=pd.Series(pnl, index=list(panel.keys)),
        spy_excess=per_day(mk.spy_excess),
    )


# ====================================================================================================== trades
def _over_runs(ufunc: np.ufunc, flat: np.ndarray, starts: np.ndarray, ends: np.ndarray) -> np.ndarray:
    """ufunc reduced over each run flat[start .. end] (both ends included; runs in increasing order)."""
    bounds = np.empty(2 * len(starts), dtype=np.intp)
    bounds[0::2], bounds[1::2] = starts, ends + 1
    if bounds[-1] >= len(flat):
        bounds = bounds[:-1]
    return ufunc.reduceat(flat, bounds)[0::2]


def _empty_trades(panel: StockPanel) -> pd.DataFrame:
    return pd.DataFrame({"key": np.array([], dtype=object), "entry_day": panel.days[:0],
                         "entry_at": np.array([], dtype=object), "exit_day": panel.days[:0],
                         "exit_at": np.array([], dtype=object), "segments": np.array([], dtype=np.int64),
                         "nights": np.array([], dtype=np.int64), "weight": np.array([], dtype=float),
                         "gross": np.array([], dtype=float), "ret": np.array([], dtype=float),
                         "ended_by": np.array([], dtype=object)}, columns=TRADE_COLUMNS)


def trades(eff: np.ndarray, mk: Market, panel: StockPanel, forced: dict) -> pd.DataFrame:
    """One row per trade: a run of consecutive segments with a non-zero weight in one key (section 7).

    gross is the key's compounded return over the run (nights are total returns); ret is gross minus one entry and
    one exit at the rates of those transitions (an exit at the start of the next segment, at the close for a
    holding still open at the end of the panel, at the last close for a stock that stopped trading). A holding
    resized without reaching zero is one trade; ret leaves out the resizing costs, which are in the daily series."""
    g = mk.grid
    S = g.S
    by_key = np.ascontiguousarray(eff.T)                     # K x (S + 1)
    held = by_key != 0
    entry = held.copy()
    entry[:, 1:] &= ~held[:, :-1]
    exit_ = held.copy()
    exit_[:, :-1] &= ~held[:, 1:]
    k, s0 = np.nonzero(entry)
    _, s1 = np.nonzero(exit_)
    keep = s0 < S                                           # a run only in the slot after the panel is no trade
    k, s0, s1 = k[keep], s0[keep], s1[keep]
    if len(k) == 0:
        return _empty_trades(panel)
    last_in = np.minimum(s1, S - 1)
    width = S + 1
    flat = by_key.ravel()
    start, end = k * width + s0, k * width + last_in
    segments = last_in - s0 + 1
    low, high = _over_runs(np.minimum, flat, start, end), _over_runs(np.maximum, flat, start, end)
    weight = np.where(low == high, low, _over_runs(np.add, flat, start, end) / segments)
    growth = np.ascontiguousarray((1.0 + mk.R).T).ravel()
    gross = _over_runs(np.multiply, growth, start, end) - 1.0
    night_count = np.r_[0, np.cumsum(g.is_night[:S])]
    nights = night_count[last_in + 1] - night_count[s0]

    ended = np.full(len(k), "rule", dtype=object)
    exit_rate = mk.side[np.minimum(s1 + 1, S), k]
    at_end = s1 >= S
    ended[at_end] = "end_of_panel"
    exit_rate[at_end] = mk.side[S, k[at_end]]
    exit_day = np.empty(len(k), dtype=np.int64)
    exit_at = np.empty(len(k), dtype=object)
    x = np.minimum(s1 + 1, S)
    night_exit = g.slot_bar[x] < 0
    exit_day[:] = np.where(night_exit, g.slot_day[x] - 1, g.slot_day[x])
    exit_at[:] = g.slot_bar[x].tolist()
    exit_at[night_exit] = "close"
    exit_day[at_end] = g.D - 1
    exit_at[at_end] = "close"
    for i in np.flatnonzero(~at_end):
        ending = forced.get((int(s1[i]) + 1, int(k[i])))
        if ending is not None:
            ended[i] = ending[0]
            if ending[0] == FAILED:
                gross[i] = -1.0                             # worth zero at the last close
    ret = gross - mk.side[s0, k] - exit_rate
    entry_night = g.slot_bar[s0] < 0
    entry_day = np.where(entry_night, g.slot_day[s0] - 1, g.slot_day[s0])
    entry_at = np.empty(len(k), dtype=object)
    entry_at[:] = g.slot_bar[s0].tolist()
    entry_at[entry_night] = "close"

    order = np.lexsort((k, s0))                             # in time order of entry, then key position
    return pd.DataFrame({
        "key": np.array(panel.keys, dtype=object)[k[order]],
        "entry_day": panel.days[entry_day[order]], "entry_at": entry_at[order],
        "exit_day": panel.days[exit_day[order]], "exit_at": exit_at[order],
        "segments": segments[order].astype(np.int64), "nights": nights[order].astype(np.int64),
        "weight": weight[order], "gross": gross[order], "ret": ret[order], "ended_by": ended[order],
    }, columns=TRADE_COLUMNS)
