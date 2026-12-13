"""The long-short engine of card H043 (Stack 2; `engine: stocks_ls`). PAPER research only: nothing here can send an order.

Written to the letter of research/hypotheses/H043-long-short-stock-stack.md, rules R7 to R9 (R1's cash and returns),
and research/CONVENTIONS-STOCKS.md sections 4 and 5 where the card is silent. Nothing here has been run on real prices.

What it is given. The stack's signed held weights, as LSStockStack.held_weights makes them (shares, netting, the band,
the cap, Rule 201, days without a daily bar and stopped trading already applied): two D x K arrays,
    night[t, k]   the fraction of capital held in key k from the close of t-1 to the open of t,
    day[t, k]     the fraction held from the open of t to its close,
positive for a long, negative for a short. Every trade is in an opening auction, so a night carries the weight of the
day before it; the one exception is a stock that stops trading, whose holding ends at the close of its last day with a
bar (R9). run_ls books them on the window `start` .. `end` (session indices or dates; the card's S* to 2021-12-31):

    night excess[t] = sum_k H_night[t,k] x (night_r[t,k] - rfn[t])          (in excess of cash, R1)
                      - bill charge[t]                                       (R8.3: no interest on short-sale cash)
                      - borrow fee[t]                                        (R8.2)
                      - the cost of a stopped stock's ending at the close of t-1
    day excess[t]   = sum_k H_day[t,k] x day_r[t,k]  (+ a failed stock's loss, R9)
                      - the cost of the opening auction of t                 (R8.1)
    the day's result = (1 + night excess) x (1 + day excess) - 1

with
    rfn[t]           = rf[t-1] x c(t) / 360, c(t) the calendar days from t-1 to t (R1; exactly the fund engine's cash)
    bill charge[t]   = bill_charge x rfn[t] x (the value sold short: the sum of |H_night[t,k]| over short keys).
                       So, net, a short contributes H x night_r with no cash credit; the long side's unused cash earns
                       T-bills (its excess is 0). bill_charge is 1 (the card's "no interest on short-sale cash").
    borrow fee[t]    = 0.01 x c(t) / 360 x (the value sold short)            (1% a year, calendar days, nights only)
    opening cost[t]  = sum_k |H_day[t,k] - H_night[t,k]| x side[t,k]
    side[t,k]        = max(0.15 bp, the key's `rest` half-spread for t's year, or its nearest sampled year (the earlier
                       on a tie), in the table cut to 2021) + 0.35 bp; half a cent over O[t,k] as the half-spread for a
                       key the table does not hold (conventions 1.4: StockCostModel(open_rule="rest_like_close"),
                       whose own formula this engine calls, so the charge is the stock runner's to the digit).

Returns (R1, conventions 4). night_r is the panel's total-return `night`, so dividends and spin-offs are paid by shorts
and split nights are on one share basis. A key without a daily bar on a session has return 0 there (night and day),
and the first night after a gap is bridged: from the last close before the gap to the next open, with the corporate
actions in between put on the new share basis (the stock engine's _bridged_night, item E2). day_r is `day` (open to
close), 0 without a bar.

Stopped trading (R9; conventions 4, applied alike to longs and shorts). If a key has no daily bar on 5 sessions in a
row, a holding carried into that stretch ends at the close of its last day with a bar, L. The engine finds these
endings from `has_bar` itself (as the stock engine does) and checks that the weights end there (night[L+1] = 0). The
ending is a sale or cover at that close, charged at that close's rate like any trade (conventions 4 and 5; the stock
engine charges it the same way). It is a failure when C[L] is below half the close 20 sessions earlier (on the same
share basis; with no such close, a failure, item E5): the stock is then worth zero at that close, so the holding's
day[L] segment books -H_day[L,k] x (1 + day_r[L,k]) on top of its ordinary H x day_r. A long loses its whole value;
a short is covered at zero and gains its whole value.

First and last sessions (R8.8). Nothing is held before day[start]: night[start] must be zero, and the first positions
pay their entry cost at the open of `start`. A position still open at `end` pays no exit cost. G4 (R8.7):
LSCosts.scaled(2) doubles the trading cost and the borrow fee, never the bill charge.

What run_ls refuses (ValueError): weights of the wrong shape or not finite; anything held over night[start]; a weight
that changes over a night other than a stopped stock's ending; a weight that changes at an open where the key has no
daily bar; a holding carried into a stop that does not end at its last close. The weights are the stack's job; the
engine only checks that they keep the card's timing, and books them.

The parts (the build contract's item A3, for the shadow bot's book). LSResult.components gives, session by session as
numpy arrays, the night's and the day's portfolio return before costs, the night's cash rate, the trading cost of the
night (stopped stocks' endings) and of the opening auction, the borrow fee, the bill charge, and the long, short and
gross exposure; they add up to the daily net excess return exactly (LSComponents).

Trades (R9). A trade is a run of consecutive segments (night, day, night, ...) in which one key's held weight is
non-zero with the same sign; a switch from long to short ends one trade and starts another. A weight of magnitude at
most 1e-12 counts as no position (float dust). LSResult.n_trades counts them quickly; LSResult.trades builds the table
on first use (the gates read only the daily series and the count).

Speed. Everything that depends only on the data (returns, cash, stops, cost rates) is computed once per LSData object
(market(), LSCosts.rates) and kept; a run is then a few dozen vectorised passes over the window (about 0.02 s at 1,239
x 400 on this Mac).
"""
from __future__ import annotations

import dataclasses
from collections import OrderedDict
from dataclasses import dataclass, field
from types import SimpleNamespace

import numpy as np
import pandas as pd

from .costs import REST_LIKE_CLOSE, StockCostModel
from .engine import FAILED, FAILED_FRACTION, STOP_LOOKBACK, STOP_SESSIONS, STOPPED

TOL = 1e-12                     # a weight or a change of weight at most this big is float dust: no position, no trade
BORROW_FEE_ANNUAL = 0.01        # R8.2
TRADE_COLUMNS = ["key", "side", "entry_day", "entry_at", "exit_day", "exit_at", "segments", "nights", "weight",
                 "gross", "ret", "ended_by"]
_CACHE_SIZE = 3


# ====================================================================================================== costs
@dataclass
class LSCosts:
    """R8's costs. `half_spread_table` is the measured half-spread table cut to the years up to 2021
    (stock_runner.pre_lockbox_spreads: {key: {"open": {year: bp}, "rest": {year: bp}}}); None charges every key the
    half-cent fallback (tests). `borrow_fee_annual` is R8.2's 1% a year on the value sold short; `bill_charge` is the
    share of the T-bill rate charged on the value sold short (1: no interest on short-sale cash, R8.3).
    `trading_multiplier` and `borrow_multiplier` scale the trading cost and the borrow fee (G4: scaled(2)); nothing
    scales the bill charge."""

    half_spread_table: dict | None = None
    borrow_fee_annual: float = BORROW_FEE_ANNUAL
    bill_charge: float = 1.0
    trading_multiplier: float = 1.0
    borrow_multiplier: float = 1.0
    open_rule: str = REST_LIKE_CLOSE
    floor_bps: float = 0.15
    extra_bps: float = 0.35
    tick: float = 0.01
    sources: dict = field(default_factory=dict)

    def __post_init__(self):
        for name in ("borrow_fee_annual", "bill_charge", "trading_multiplier", "borrow_multiplier", "floor_bps",
                     "extra_bps", "tick"):
            v = getattr(self, name)
            if isinstance(v, bool) or not isinstance(v, (int, float, np.integer, np.floating)) or not np.isfinite(v) \
                    or v < 0:
                raise ValueError(f"LSCosts.{name} must be a finite number of at least 0, not {v!r}")
        StockCostModel(open_rule=self.open_rule)            # refuses an unknown open rule

    def scaled(self, k: float) -> "LSCosts":
        """A copy with the trading cost and the borrow fee multiplied by k (G4 uses 2). The bill charge is unchanged:
        it is the T-bill interest a short does not earn, not a fee (R8.7)."""
        return dataclasses.replace(self, trading_multiplier=self.trading_multiplier * k,
                                   borrow_multiplier=self.borrow_multiplier * k)

    @classmethod
    def measured(cls, path, **kw) -> "LSCosts":
        """The costs with the half-spread table in `path` (the cut table a run keeps beside its report)."""
        model = StockCostModel.measured(path, open_rule=kw.pop("open_rule", REST_LIKE_CLOSE))
        return cls(half_spread_table=model.half_spread_table, open_rule=model.open_rule, sources=dict(model.sources),
                   **kw)

    @classmethod
    def pre_lockbox(cls, snapshot=None, **kw) -> "LSCosts":
        """R8 before the lockbox: the measured table cut to 2021 (stock_runner.pre_lockbox_spreads). With `snapshot`
        the cut table is written there first and loaded from that file, so the run's fingerprint hashes what it
        charged."""
        from ..research import stock_runner                  # research code; imported here to keep stocks/ below it
        if snapshot is not None:
            return cls.measured(stock_runner.write_spreads_snapshot(snapshot), **kw)
        table = stock_runner.pre_lockbox_spreads()
        return cls(half_spread_table=table["keys"], sources={"spreads": {"years_up_to": table["years_up_to"]}}, **kw)

    def model(self) -> StockCostModel:
        """The stock cost model with this table at multiplier 1 (conventions 1.4's formula)."""
        return StockCostModel(tick=self.tick, extra_bps=self.extra_bps, floor_bps=self.floor_bps, multiplier=1.0,
                              half_spread_table=self.half_spread_table, open_rule=self.open_rule)

    def rates(self, data) -> tuple[np.ndarray, np.ndarray]:
        """(open, close): D x K cost per side of a trade at the opening auction of each session and at its close,
        before the multiplier (computed once per data object and table, then kept)."""
        key = (id(data), id(self.half_spread_table), self.open_rule, self.tick, self.floor_bps, self.extra_bps)
        hit = _RATES.get(key)
        if hit is not None and hit[0] is data and hit[1] is self.half_spread_table:
            _RATES.move_to_end(key)
            return hit[2], hit[3]
        view = SimpleNamespace(O=np.asarray(data.O, dtype=float), days=pd.DatetimeIndex(data.sessions),
                               keys=list(data.keys))
        at_open, at_close = self.model().rates(view)
        at_open.setflags(write=False)
        at_close.setflags(write=False)
        _RATES[key] = (data, self.half_spread_table, at_open, at_close)
        while len(_RATES) > _CACHE_SIZE:
            _RATES.popitem(last=False)
        return at_open, at_close

    def describe(self) -> dict:
        return {"trading": "conventions 1.4: max(0.15 bp, the key's rest half-spread for its year or the nearest "
                           "sampled year, the earlier on a tie) + 0.35 bp a side, at the opening auction; half a cent "
                           "over the open as the half-spread without a measured value",
                "open_rule": self.open_rule, "table": dict(self.sources),
                "borrow_fee_annual": float(self.borrow_fee_annual), "bill_charge": float(self.bill_charge),
                "trading_multiplier": float(self.trading_multiplier),
                "borrow_multiplier": float(self.borrow_multiplier),
                "accrual": "calendar days / 360, in night segments"}


_RATES: OrderedDict = OrderedDict()


# ====================================================================================================== the market
@dataclass
class LSMarket:
    """Everything the data fix before any weight is known (one per LSData object; market())."""
    sessions: pd.DatetimeIndex
    keys: list
    has_bar: np.ndarray         # D x K bool
    U: np.ndarray               # D x K bool
    night_r: np.ndarray         # D x K: the night return into t (0 without a bar; bridged after a gap)
    day_r: np.ndarray           # D x K: the open-to-close return of t (0 without a bar)
    rfn: np.ndarray             # D: rf[t-1] x c(t) / 360, 0 at t = 0
    cdays: np.ndarray           # D: calendar days from t-1 to t, 0 at t = 0
    stop_mask: np.ndarray       # D x K bool: True on L, a last day with a bar followed by STOP_SESSIONS without one
    failed_mask: np.ndarray     # D x K bool: the stops that are failures
    stops: list                 # (L, k, kind) in time order
    spy_excess: np.ndarray      # D: SPY's daily excess return over cash (NaN where undefined)
    bridged: int                # nights bridged across a gap

    @property
    def D(self) -> int:
        return len(self.sessions)

    @property
    def K(self) -> int:
        return len(self.keys)


_MARKETS: OrderedDict = OrderedDict()


def market(data) -> LSMarket:
    """The LSMarket of an LSData object, built on first use and kept (the data are never changed in place)."""
    hit = _MARKETS.get(id(data))
    if hit is not None and hit[0] is data:
        _MARKETS.move_to_end(id(data))
        return hit[1]
    mk = build_market(data)
    _MARKETS[id(data)] = (data, mk)
    while len(_MARKETS) > _CACHE_SIZE:
        _MARKETS.popitem(last=False)
    return mk


def _array(data, name: str, D: int, K: int, dtype=float) -> np.ndarray:
    a = np.asarray(getattr(data, name), dtype=dtype)
    if a.shape != (D, K):
        raise ValueError(f"LSData.{name} has shape {a.shape}; expected {(D, K)} (sessions x keys)")
    return a


def calendar_days(sessions) -> np.ndarray:
    """D: the calendar days from each session to the one before it (0 for the first)."""
    s = pd.DatetimeIndex(sessions)
    out = np.zeros(len(s))
    if len(s) > 1:
        out[1:] = np.diff(s.values).astype("timedelta64[D]").astype(float)
    return out


def build_market(data) -> LSMarket:
    sessions = pd.DatetimeIndex(data.sessions)
    keys = list(data.keys)
    D, K = len(sessions), len(keys)
    has = _array(data, "has_bar", D, K, dtype=bool).copy()          # its own copy: the data are never changed
    O, C = _array(data, "O", D, K), _array(data, "C", D, K)
    night, day = _array(data, "night", D, K), _array(data, "day", D, K)
    split, dividend, spin = (_array(data, "split", D, K), _array(data, "dividend", D, K),
                             _array(data, "spin_value", D, K))
    U = _array(data, "U", D, K, dtype=float) == 1
    # nights: the panel's total-return night on a regular night; bridged across a gap (item E2); 0 without a bar
    regular = np.zeros((D, K), dtype=bool)
    if D > 1:
        regular[1:] = has[1:] & has[:-1] & np.isfinite(C[:-1]) & np.isfinite(night[1:])
    night_r = np.where(regular, night, 0.0)
    irregular = has & ~regular
    irregular[0] = False
    rows, cols = np.nonzero(irregular)
    for d, k in zip(rows.tolist(), cols.tolist()):
        night_r[d, k] = _bridged_night(O, C, has, split, dividend, spin, d, k)
    day_r = np.where(has & np.isfinite(day), day, 0.0)
    # cash
    rf = np.maximum(np.nan_to_num(np.asarray(data.rf, dtype=float), nan=0.0, posinf=0.0, neginf=0.0), 0.0)
    if rf.shape != (D,):
        raise ValueError(f"LSData.rf has shape {rf.shape}; expected {(D,)}")
    cdays = calendar_days(sessions)
    rfn = np.zeros(D)
    rfn[1:] = rf[:-1] * cdays[1:] / 360.0
    # stopped trading (conventions 4)
    stop_mask = np.zeros((D, K), dtype=bool)
    failed_mask = np.zeros((D, K), dtype=bool)
    stops = []
    for k in np.flatnonzero(~has.all(axis=0)).tolist():
        for L in stop_days(has[:, k]):
            kind = FAILED if _failed(C, split, dividend, spin, L, k) else STOPPED
            stop_mask[L, k] = True
            failed_mask[L, k] = kind == FAILED
            stops.append((L, k, kind))
    stops.sort()
    # SPY's daily excess return (G8, reported only)
    spy = np.full(D, np.nan)
    funds = getattr(data, "funds", None) or {}
    if "SPY" in funds and "adj_close" in funds["SPY"]:
        p = np.asarray(funds["SPY"]["adj_close"], dtype=float)
        with np.errstate(all="ignore"):
            spy[1:] = p[1:] / p[:-1] - 1.0 - rfn[1:]
        spy[~np.isfinite(spy)] = np.nan
    for a in (has, U, night_r, day_r, rfn, cdays, stop_mask, failed_mask, spy):
        a.setflags(write=False)
    return LSMarket(sessions, keys, has, U, night_r, day_r, rfn, cdays, stop_mask, failed_mask, stops, spy,
                    int(len(rows)))


def _bridged_night(O, C, has, split, dividend, spin, d: int, k: int) -> float:
    """The night return into d of a key whose previous session has no daily bar (or no close): from the last close
    before d to O[d], with the corporate actions of the days in between put on the new share basis. 0 if the key has
    no earlier close (it could not have been held)."""
    earlier = np.flatnonzero(has[:d, k] & np.isfinite(C[:d, k]) & (C[:d, k] > 0))
    if not len(earlier):
        return 0.0
    p = int(earlier[-1])
    base = C[p, k]
    for j in range(p + 1, d + 1):
        base = (base - dividend[j, k] - spin[j, k]) / split[j, k]
    with np.errstate(all="ignore"):
        value = O[d, k] / base - 1.0 if base > 0 else np.nan
    return float(value) if np.isfinite(value) else 0.0


def stop_days(has_k: np.ndarray) -> list[int]:
    """The last days with a daily bar that are followed by at least STOP_SESSIONS sessions without one, all inside the
    data (as the stock engine's _stop_days)."""
    has_k = np.asarray(has_k, dtype=bool)
    D = len(has_k)
    out = []
    padded = np.r_[True, has_k, True]
    for L in np.flatnonzero(padded[1:-1] & ~padded[2:]).tolist():
        if L + STOP_SESSIONS <= D - 1 and not has_k[L + 1:L + 1 + STOP_SESSIONS].any():
            out.append(int(L))
    return out


def _failed(C, split, dividend, spin, L: int, k: int) -> bool:
    """True when C[L] is below FAILED_FRACTION of the close STOP_LOOKBACK sessions earlier (or the latest close before
    it), put on L's share basis; True with no such close (item E5)."""
    ref_day = L - STOP_LOOKBACK
    if ref_day < 0:
        return True
    earlier = C[:ref_day + 1, k]
    found = np.flatnonzero(np.isfinite(earlier) & (earlier > 0))
    if not len(found):
        return True
    p = int(found[-1])
    ref = C[p, k]
    for j in range(p + 1, L + 1):
        ref = (ref - dividend[j, k] - spin[j, k]) / split[j, k]
    last = C[L, k]
    return not (np.isfinite(last) and np.isfinite(ref) and last >= FAILED_FRACTION * ref)


# ====================================================================================================== the result
@dataclass
class _Source:
    """What the lazy parts of a result (the trade table, the result by key) are computed from."""
    mk: LSMarket
    a: int
    b: int
    Wn: np.ndarray
    Wd: np.ndarray
    rate_open: np.ndarray       # window x K, after the multiplier
    rate_close: np.ndarray
    borrow_per_night: np.ndarray   # window: the borrow fee per unit sold short (after the multiplier)
    bill_per_night: np.ndarray     # window: the bill charge per unit sold short
    endings: np.ndarray         # (i, k) window rows of stopped-stock endings whose holding ended (into night i + 1)
    failures: np.ndarray        # (i, k) window rows of failed stocks held over day i
    gross_n: np.ndarray         # window: each night's excess return before costs
    gross_d: np.ndarray         # window: each day's return before costs
    trades: pd.DataFrame | None = None
    pnl: pd.Series | None = None


@dataclass(frozen=True)
class LSComponents:
    """A result's parts, session by session, as numpy arrays over its sessions (the build contract's item A3, for the
    shadow bot's book). They add up to the daily net excess return exactly:

        night net = night_gross - trading_cost_night - borrow_fee - bill_charge
        day net   = day_gross - trading_cost_day
        daily_excess = (1 + night net) x (1 + day net) - 1

    night_gross is the night's portfolio return in excess of cash before any cost (sum of H x (night_r - rf_night));
    day_gross the day's before costs (a failed stock's loss included); the book's own return over the night, cash
    included, is night net + rf_night (days earn no interest). trading_cost_night is a stopped stock's sale or cover at
    the close before the session (R9), trading_cost_day the opening auction's (R8.1); trading_cost is the two together.
    Exposures are means over the session's two segments, as fractions of capital."""
    days: pd.DatetimeIndex
    night_gross: np.ndarray
    day_gross: np.ndarray
    rf_night: np.ndarray
    trading_cost_night: np.ndarray
    trading_cost_day: np.ndarray
    trading_cost: np.ndarray
    borrow_fee: np.ndarray
    bill_charge: np.ndarray
    long_exposure: np.ndarray
    short_exposure: np.ndarray
    gross_exposure: np.ndarray

    @property
    def night_net(self) -> np.ndarray:
        return self.night_gross - self.trading_cost_night - self.borrow_fee - self.bill_charge

    @property
    def day_net(self) -> np.ndarray:
        return self.day_gross - self.trading_cost_day

    @property
    def daily_net(self) -> np.ndarray:
        return (1.0 + self.night_net) * (1.0 + self.day_net) - 1.0


@dataclass
class LSResult:
    """A long-short run on the window start .. end (daily numbers as fractions of capital, net of costs and in excess
    of cash unless the name says otherwise). It has the fields qlab.stocks.metrics.summarize reads (daily_excess,
    daily_gross_excess, daily_cost, exposure, turnover, trades, pnl_by_key, spy_excess, days), so the stock metrics
    and stock_runner.slice_metrics work on it unchanged; `components` gives its parts session by session (A3)."""
    days: pd.DatetimeIndex
    keys: list
    daily_excess: pd.Series           # net of trading cost, borrow fee and bill charge
    daily_gross_excess: pd.Series     # before all three
    trading_cost: pd.Series           # the day's opening auction (and a stopped stock's closing sale)
    borrow_fee: pd.Series
    bill_charge: pd.Series
    long_exposure: pd.Series          # mean over the day's two segments of the sum of positive weights
    short_exposure: pd.Series         # the same for the value sold short
    turnover: pd.Series               # traded value: the sum of |change of weight| at the day's transitions
    spy_excess: pd.Series
    stopped: list                     # the stopped stocks whose holding ended in the window: dicts
    night_gross: np.ndarray           # per session (A3): the night segment's return before costs, in excess of cash
    day_gross: np.ndarray             # the day segment's return before costs
    rf_night: np.ndarray              # the cash rate credited over the night, rf(t-1) x c(t) / 360
    trading_cost_night: np.ndarray    # a stopped stock's ending at the close before the session
    trading_cost_day: np.ndarray      # the opening auction
    _src: _Source = field(repr=False)
    _trade_span: tuple | None = field(default=None, repr=False)   # a slice keeps the trades that start inside it
    zeroed_weights: int = 0           # the stock result's field; the stack applies R7's no-bar rule itself

    @property
    def gross_exposure(self) -> pd.Series:
        return self.long_exposure + self.short_exposure

    @property
    def components(self) -> LSComponents:
        """The result's parts session by session, as numpy arrays (LSComponents; they add up to daily_excess)."""
        arr = lambda x: np.asarray(x, dtype=float).copy()        # noqa: E731
        long, short = arr(self.long_exposure), arr(self.short_exposure)
        return LSComponents(self.days, arr(self.night_gross), arr(self.day_gross), arr(self.rf_night),
                            arr(self.trading_cost_night), arr(self.trading_cost_day),
                            arr(self.trading_cost_night) + arr(self.trading_cost_day), arr(self.borrow_fee),
                            arr(self.bill_charge), long, short, long + short)

    @property
    def exposure(self) -> pd.Series:
        """Mean gross exposure over the day's two segments (the stock metrics' `exposure`)."""
        return self.gross_exposure

    @property
    def daily_cost(self) -> pd.Series:
        """The day's trading cost, borrow fee and bill charge together."""
        return self.trading_cost + self.borrow_fee + self.bill_charge

    @property
    def mean(self) -> float:
        """The mean daily net excess return (G3's statistic)."""
        return float(self.daily_excess.to_numpy().mean()) if len(self.days) else float("nan")

    @property
    def n_trades(self) -> int:
        """The number of trades that start in the window (same-sign runs, R9)."""
        if self._trade_span is not None:
            return int(len(self.trades))
        return _count_trades(self._src.Wn, self._src.Wd)

    @property
    def trades(self) -> pd.DataFrame:
        if self._src.trades is None:
            self._src.trades = _trades(self._src)
        t = self._src.trades
        if self._trade_span is None:
            return t
        lo, hi = self._trade_span
        keep = ((t["entry_day"] >= lo) & (t["entry_day"] <= hi)).to_numpy()
        return t[keep].reset_index(drop=True)

    @property
    def pnl_by_key(self) -> pd.Series:
        """Each key's sum of segment excess returns, net of its trading cost, borrow fee and bill charge (the whole
        window, also on a slice, as the stock result)."""
        if self._src.pnl is None:
            self._src.pnl = _pnl_by_key(self._src)
        return self._src.pnl

    def slice(self, start=None, end=None) -> "LSResult":
        """The days between two dates (inclusive) and the trades that start inside them."""
        mask = np.ones(len(self.days), dtype=bool)
        if start is not None:
            mask &= self.days >= pd.Timestamp(start)
        if end is not None:
            mask &= self.days <= pd.Timestamp(end)
        days = self.days[mask]
        lo, hi = (days[0], days[-1]) if len(days) else (pd.Timestamp.max, pd.Timestamp.min)
        if self._trade_span is not None:
            lo, hi = max(lo, self._trade_span[0]), min(hi, self._trade_span[1])
        pick = lambda s: s[mask]        # noqa: E731
        return LSResult(days, self.keys, pick(self.daily_excess), pick(self.daily_gross_excess),
                        pick(self.trading_cost), pick(self.borrow_fee), pick(self.bill_charge),
                        pick(self.long_exposure), pick(self.short_exposure), pick(self.turnover),
                        pick(self.spy_excess), [s for s in self.stopped if lo <= s["day"] <= hi],
                        pick(self.night_gross), pick(self.day_gross), pick(self.rf_night),
                        pick(self.trading_cost_night), pick(self.trading_cost_day), self._src, (lo, hi))

    def bps_per_segment_held(self) -> tuple[float, float]:
        """(night, day): the mean return before costs, in basis points, over the window's nights and days on which the
        book held a position (the fund report's "average night held" and "average day held")."""
        s = self._src
        held_n = np.abs(s.Wn).sum(axis=1) > TOL
        held_d = np.abs(s.Wd).sum(axis=1) > TOL
        night = float(s.gross_n[held_n].mean() * 1e4) if held_n.any() else float("nan")
        day = float(s.gross_d[held_d].mean() * 1e4) if held_d.any() else float("nan")
        return night, day

    def rises_outside_universe(self) -> int:
        """How often netting raised the stack's position in a key outside the universe at an open (R7, "Universe":
        allowed, and reported): cells where |H| grows, or the sign turns, at an open on which U is not 1."""
        s = self._src
        U = s.mk.U[s.a:s.b + 1]
        before, after = s.Wn, s.Wd
        grows = (np.abs(after) > np.abs(before) + TOL) | ((before * after < 0) & (np.abs(after) > TOL))
        return int((grows & ~U).sum())


# ====================================================================================================== the run
def _index(sessions: pd.DatetimeIndex, x, last: bool) -> int:
    D = len(sessions)
    if x is None:
        return D - 1 if last else 0
    if isinstance(x, (int, np.integer)) and not isinstance(x, bool):
        i = int(x)
        if not 0 <= i < D:
            raise ValueError(f"session index {i} is outside the data (0 to {D - 1})")
        return i
    ts = pd.Timestamp(x)
    i = int(np.searchsorted(sessions.values, ts.to_datetime64(), side="right" if last else "left")) - (1 if last else 0)
    if not 0 <= i < D:
        raise ValueError(f"no session {'on or before' if last else 'on or after'} {ts.date()} in the data")
    return i


def run_ls(night_w, day_w, data, costs: LSCosts | None = None, start=None, end=None) -> LSResult:
    """Book the stack's signed held weights on the window start .. end (module docstring). `start` and `end` are
    session indices or dates (None: the data's first and last sessions). Raises ValueError for weights that break the
    card's timing (module docstring)."""
    costs = costs if costs is not None else LSCosts()
    mk = market(data)
    D, K = mk.D, mk.K
    a, b = _index(mk.sessions, start, last=False), _index(mk.sessions, end, last=True)
    if b < a:
        raise ValueError(f"the window ends ({mk.sessions[b].date()}) before it starts ({mk.sessions[a].date()})")
    Wn_all = np.asarray(night_w, dtype=float)
    Wd_all = np.asarray(day_w, dtype=float)
    for name, W in (("night", Wn_all), ("day", Wd_all)):
        if W.shape != (D, K):
            raise ValueError(f"{name} weights have shape {W.shape}; the data need {(D, K)} (sessions x keys)")
    Wn, Wd = Wn_all[a:b + 1], Wd_all[a:b + 1]
    if not (np.isfinite(Wn).all() and np.isfinite(Wd).all()):
        raise ValueError("held weights contain NaN or infinity")
    has = mk.has_bar[a:b + 1]
    n = b - a + 1

    # the card's timing (module docstring): nothing before day[start]; nights carry the day before them, except a
    # stopped stock's ending; no trade without a daily bar; a holding carried into a stop ends at its last close
    if (np.abs(Wn[0]) > TOL).any():
        k = int(np.flatnonzero(np.abs(Wn[0]) > TOL)[0])
        raise ValueError(f"{mk.keys[k]} is held over the night into {mk.sessions[a].date()}, the window's first session: "
                         "nothing is held before the opening auction of the first session (R2, R8.8)")
    dn = Wn[1:] - Wd[:-1]                     # the change into night t (window rows 1 ..), from day t - 1
    moved = np.abs(dn) > TOL
    stop_here = mk.stop_mask[a:b]             # window rows 0 .. n-2: L = t - 1
    if moved.any():
        bad = moved & ~(stop_here & (np.abs(Wn[1:]) <= TOL))
        if bad.any():
            i, k = (int(v[0]) for v in np.nonzero(bad))
            raise ValueError(f"the weight in {mk.keys[k]} changes over the night into {mk.sessions[a + i + 1].date()} "
                             f"({Wd[i, k]:.6g} to {Wn[i + 1, k]:.6g}): weights change only at opening auctions "
                             "(R3, R7), except a stopped stock's ending at its last close (R9)")
    not_ended = stop_here & (np.abs(Wd[:-1]) > TOL) & (np.abs(Wn[1:]) > TOL)
    if not_ended.any():
        i, k = (int(v[0]) for v in np.nonzero(not_ended))
        raise ValueError(f"{mk.keys[k]} stops trading after {mk.sessions[a + i].date()} (no daily bar on "
                         f"{STOP_SESSIONS} sessions in a row) but its holding of {Wd[i, k]:.6g} is not ended at that "
                         "close (R9)")
    dd = Wd - Wn                               # the change at the opening auction of t
    traded = np.abs(dd)
    if ((traded > TOL) & ~has).any():
        i, k = (int(v[0]) for v in np.nonzero((traded > TOL) & ~has))
        raise ValueError(f"the weight in {mk.keys[k]} changes at the open of {mk.sessions[a + i].date()}, where it has "
                         "no daily bar: nothing in it can be traded that day (R7 step 4, R9)")

    # returns and cash
    Rn, Rd = mk.night_r[a:b + 1], mk.day_r[a:b + 1]
    rfn, cd = mk.rfn[a:b + 1], mk.cdays[a:b + 1]
    abs_n = np.abs(Wn).sum(axis=1)
    net_n = Wn.sum(axis=1)
    short_n = 0.5 * (abs_n - net_n)            # the value sold short over each night
    gross_n = np.einsum("ij,ij->i", Wn, Rn) - rfn * net_n
    gross_n[0] = 0.0                           # the window's first night has no return (nothing is held)
    bill_unit = costs.bill_charge * rfn
    borrow_unit = costs.borrow_fee_annual * costs.borrow_multiplier * cd / 360.0
    bill = bill_unit * short_n
    borrow = borrow_unit * short_n
    gross_d = np.einsum("ij,ij->i", Wd, Rd)
    failures = np.argwhere(mk.failed_mask[a:b + 1] & (np.abs(Wd) > TOL))
    for i, k in failures.tolist():
        gross_d[i] -= Wd[i, k] * (1.0 + Rd[i, k])        # worth zero at the close: -H x (1 + day) on top of H x day
    # trading: the opening auctions, and the closing sales of stopped stocks' endings
    open_rate, close_rate = costs.rates(data)
    m = costs.trading_multiplier
    rate_o = open_rate[a:b + 1] * m
    rate_c = close_rate[a:b + 1] * m
    cost_d = np.einsum("ij,ij->i", traded, rate_o)
    turn = traded.sum(axis=1)
    cost_n = np.zeros(n)
    endings = np.argwhere(moved)                # (i, k): the ending into night i + 1, sold at the close of a + i
    for i, k in endings.tolist():
        cost_n[i + 1] += abs(dn[i, k]) * rate_c[i, k]
        turn[i + 1] += abs(dn[i, k])
    net_seg_n = gross_n - cost_n - borrow - bill
    net_seg_d = gross_d - cost_d
    abs_d = np.abs(Wd).sum(axis=1)
    net_d = Wd.sum(axis=1)
    days = mk.sessions[a:b + 1]

    def series(v):
        return pd.Series(v, index=days)

    stopped = [{"day": mk.sessions[a + i], "key": mk.keys[k], "kind": FAILED if mk.failed_mask[a + i, k] else STOPPED,
                "weight": float(Wd[i, k])} for i, k in endings.tolist()]
    src = _Source(mk, a, b, Wn, Wd, rate_o, rate_c, borrow_unit, bill_unit, endings, failures, gross_n, gross_d)
    return LSResult(
        days=days, keys=mk.keys,
        daily_excess=series((1.0 + net_seg_n) * (1.0 + net_seg_d) - 1.0),
        daily_gross_excess=series((1.0 + gross_n) * (1.0 + gross_d) - 1.0),
        trading_cost=series(cost_n + cost_d), borrow_fee=series(borrow), bill_charge=series(bill),
        long_exposure=series(0.25 * ((abs_n + net_n) + (abs_d + net_d))),
        short_exposure=series(0.25 * ((abs_n - net_n) + (abs_d - net_d))),
        turnover=series(turn), spy_excess=series(mk.spy_excess[a:b + 1].copy()), stopped=stopped,
        night_gross=gross_n, day_gross=gross_d, rf_night=np.array(rfn, copy=True), trading_cost_night=cost_n,
        trading_cost_day=cost_d, _src=src)


# ====================================================================================================== trades
def _signs(Wn: np.ndarray, Wd: np.ndarray) -> np.ndarray:
    """K x 2n int8: each key's sign over the window's segments in time order (night, day, night, day, ...)."""
    n, K = Wn.shape
    out = np.empty((K, 2 * n), dtype=np.int8)
    out[:, 0::2] = ((Wn > TOL).astype(np.int8) - (Wn < -TOL).astype(np.int8)).T
    out[:, 1::2] = ((Wd > TOL).astype(np.int8) - (Wd < -TOL).astype(np.int8)).T
    return out


def _count_trades(Wn: np.ndarray, Wd: np.ndarray) -> int:
    """The number of same-sign runs: a run starts where the sign is not zero and differs from the segment before."""
    sn = (Wn > TOL).astype(np.int8) - (Wn < -TOL).astype(np.int8)
    sd = (Wd > TOL).astype(np.int8) - (Wd < -TOL).astype(np.int8)
    starts = int(np.count_nonzero(sn[0]))                       # the first night (zero in a valid run)
    starts += int(np.count_nonzero((sd != 0) & (sd != sn)))     # at each open
    starts += int(np.count_nonzero((sn[1:] != 0) & (sn[1:] != sd[:-1])))   # over each night
    return starts


def _over_runs(ufunc: np.ufunc, flat: np.ndarray, starts: np.ndarray, ends: np.ndarray) -> np.ndarray:
    """ufunc reduced over each run flat[start .. end] (both ends included; runs in increasing order)."""
    bounds = np.empty(2 * len(starts), dtype=np.intp)
    bounds[0::2], bounds[1::2] = starts, ends + 1
    if bounds[-1] >= len(flat):
        bounds = bounds[:-1]
    return ufunc.reduceat(flat, bounds)[0::2]


def _trades(src: _Source) -> pd.DataFrame:
    """One row per trade (R9; the columns of TRADE_COLUMNS). gross is the position's compounded return over the run
    per unit held, in excess of cash: a long earns (1 + r - rf) each segment, a short (1 - r), with no cash credit;
    a failed stock's last day is -100%. ret is gross minus one entry and one exit at the rates of those auctions (an
    exit at the end of the window is charged too, as in every trade table of the lab, though the daily series does not
    charge it) and, for a short, the borrow fee over its nights. Resizing within a run is one trade; its costs are in
    the daily series only."""
    mk, a = src.mk, src.a
    n, K = src.Wn.shape
    S = 2 * n
    sg = _signs(src.Wn, src.Wd)
    prev = np.zeros_like(sg)
    prev[:, 1:] = sg[:, :-1]
    nxt = np.zeros_like(sg)
    nxt[:, :-1] = sg[:, 1:]
    k0, s0 = np.nonzero((sg != 0) & (sg != prev))
    k1, s1 = np.nonzero((sg != 0) & (sg != nxt))
    if len(k0) == 0:
        return pd.DataFrame({c: [] for c in TRADE_COLUMNS})
    side = sg[k0, s0].astype(np.int64)
    W = np.empty((K, S))
    W[:, 0::2], W[:, 1::2] = src.Wn.T, src.Wd.T
    R = np.empty((K, S))
    R[:, 0::2], R[:, 1::2] = mk.night_r[a:src.b + 1].T, mk.day_r[a:src.b + 1].T
    for i, k in src.failures.tolist():
        R[k, 2 * i + 1] = -1.0
    RF = np.zeros(S)
    RF[0::2] = mk.rfn[a:src.b + 1]
    flat_start, flat_end = k0 * S + s0, k0 * S + s1
    grow_long = _over_runs(np.multiply, (1.0 + R - RF[None, :]).ravel(), flat_start, flat_end)
    grow_short = _over_runs(np.multiply, (1.0 - R).ravel(), flat_start, flat_end)
    gross = np.where(side > 0, grow_long, grow_short) - 1.0
    total = _over_runs(np.add, W.ravel(), flat_start, flat_end)
    segments = s1 - s0 + 1
    nights = s1 // 2 - (s0 + 1) // 2 + 1
    borrow = np.zeros(S)
    borrow[0::2] = src.borrow_per_night
    borrow_run = _over_runs(np.add, np.tile(borrow, K), flat_start, flat_end)
    # entries: at an open (a day segment); exits: at the next open, at a stopped stock's last close, or at the end
    entry_row = s0 // 2
    entry_at = np.where(s0 % 2 == 1, "open", "close").astype(object)
    entry_rate = src.rate_open[entry_row, k0]
    ended = np.full(len(k0), "rule", dtype=object)
    exit_row = np.empty(len(k0), dtype=np.int64)
    exit_at = np.empty(len(k0), dtype=object)
    exit_rate = np.empty(len(k0))
    at_end = s1 == S - 1
    on_day = (s1 % 2 == 1) & ~at_end            # a run that ends with a day: a stopped stock's ending
    on_night = s1 % 2 == 0                      # a run that ends with a night: sold at the next open
    exit_row[at_end] = n - 1
    exit_at[at_end] = "close"
    exit_rate[at_end] = src.rate_open[n - 1, k0[at_end]]
    ended[at_end] = "end_of_window"
    r = s1[on_day] // 2
    exit_row[on_day] = r
    exit_at[on_day] = "close"
    exit_rate[on_day] = src.rate_close[r, k0[on_day]]
    ended[on_day] = np.where(mk.failed_mask[a + r, k0[on_day]], FAILED, STOPPED)
    r = s1[on_night] // 2
    exit_row[on_night] = r
    exit_at[on_night] = "open"
    exit_rate[on_night] = src.rate_open[r, k0[on_night]]
    ret = gross - entry_rate - exit_rate - np.where(side < 0, borrow_run, 0.0)
    order = np.lexsort((k0, s0))
    days = mk.sessions
    return pd.DataFrame({
        "key": np.array(mk.keys, dtype=object)[k0[order]],
        "side": np.where(side[order] > 0, "long", "short").astype(object),
        "entry_day": days[a + entry_row[order]], "entry_at": entry_at[order],
        "exit_day": days[a + exit_row[order]], "exit_at": exit_at[order],
        "segments": segments[order].astype(np.int64), "nights": nights[order].astype(np.int64),
        "weight": (total / segments)[order], "gross": gross[order], "ret": ret[order], "ended_by": ended[order],
    }, columns=TRADE_COLUMNS)


def _pnl_by_key(src: _Source) -> pd.Series:
    mk, a, b = src.mk, src.a, src.b
    Wn, Wd = src.Wn, src.Wd
    Rn, Rd, rfn = mk.night_r[a:b + 1], mk.day_r[a:b + 1], mk.rfn[a:b + 1]
    pnl = (Wn * (Rn - rfn[:, None]))[1:].sum(axis=0) + (Wd * Rd).sum(axis=0)
    for i, k in src.failures.tolist():
        pnl[k] -= Wd[i, k] * (1.0 + Rd[i, k])
    pnl -= (np.abs(Wd - Wn) * src.rate_open).sum(axis=0)
    for i, k in src.endings.tolist():
        pnl[k] -= abs(Wn[i + 1, k] - Wd[i, k]) * src.rate_close[i, k]
    short = np.maximum(-Wn, 0.0)
    pnl -= (short * (src.borrow_per_night + src.bill_per_night)[:, None]).sum(axis=0)
    return pd.Series(pnl, index=list(mk.keys))
