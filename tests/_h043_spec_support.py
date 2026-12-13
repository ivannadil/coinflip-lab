"""Support code for the blind tests of H043, Stack 2 (tests/test_h043_spec.py).

Written from the card alone (research/hypotheses/H043-long-short-stock-stack.md, committed at 23ce770), the build
contract (research/drafts/stack-2/BUILD-CONTRACT.md, 72c2472), research/CONVENTIONS-STOCKS.md, research/CONVENTIONS.md
and the lab's code on main (qlab/research/gates.py, runner.py, stock_runner.py, ledger.py, cards.py, qlab/cal.py).
The builders' branches were never read.

Three parts.

1. Made-up worlds. A World holds exactly the fields of the contract's LSData (sessions, keys, O, H, L, C, V, night,
   day, split, dividend, spin_value, has_bar, U, rank, sector, funds, rf, month_ranks), filled from random or
   hand-designed arrays on the real XNYS calendar. No real price is read anywhere. `lsdata(world)` builds the
   builder's LSData from it, field by field.

2. Adapters. The contract fixes the class names, the method signatures and LSData's fields. It does not fix LSCosts'
   constructor, LSResult's attribute names or Spell's fields; the adapters below find them by the names a build is
   likely to use and fail with a plain message (listing what they found) when they cannot.

3. The oracle: the card's rules R1 to R9, the twin section and the four neighbours, written again as plain slow code.
   Where the card leaves something open, the oracle takes one reading (listed in tests/H043_TEST_NOTES.md) and the
   tests keep their worlds away from it. Where a decision lands within floating-point noise of a boundary (a near tie
   at a leg's edge, a change within 1e-10 of the band, a night within 1e-9 of -10%), the oracle raises Ambiguous: such
   a world could not tell a right build from a wrong one, so the world is changed, never the expected answer.
"""
from __future__ import annotations

import copy
import dataclasses
import inspect
import math
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
import pandas as pd
import pytest

from qlab import cal, config

CARD_FILE = config.RESEARCH / "hypotheses" / "H043-long-short-stock-stack.md"
STRATEGY = "ls_stock_stack"
SLEEVES = ["SP06", "SP11", "SP12", "SP19", "SP27", "SE05", "N1", "N2", "N3"]      # R6's order
MONTHLY = [s for s in SLEEVES if s != "N2"]
PUBLISHED = ["SP06", "SP11", "SP12", "SP19", "SP27", "SE05"]
SECTORS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]       # sector 0..8 (R1)
N1_REGRESSORS = ["SPY", "IEF", "HYG", "GLD", "USO", "UUP"]
N1_SCORED = ["IEF", "HYG", "GLD", "USO", "UUP"]                                 # SPY left out of the score
FUNDS = ["SPY", "IEF", "HYG", "GLD", "USO", "UUP"] + SECTORS
LSDATA_FIELDS = ("sessions", "keys", "O", "H", "L", "C", "V", "night", "day", "split", "dividend", "spin_value",
                 "has_bar", "U", "rank", "sector", "funds", "rf", "month_ranks")
WINDOW, WINDOW_MIN = 252, 168          # R1: W(d) and its two thirds
FLOOR_BPS, EXTRA_BPS, TICK = 0.15, 0.35, 0.01   # R8.1 (conventions 1.4)
BORROW = 0.01                          # R8.2
NEAR = 1e-9                            # relative distance that counts as "within float noise" of a boundary


class Ambiguous(AssertionError):
    """The world sits within float noise of a boundary, or on a point the card leaves open: change the world."""


# ====================================================================================================== the card
@lru_cache(maxsize=1)
def _card_meta() -> dict:
    from qlab.research import cards
    return cards.parse(CARD_FILE).meta


def card_meta() -> dict:
    return copy.deepcopy(_card_meta())


def card_params() -> dict:
    return copy.deepcopy(_card_meta()["params"])


def neighbour_params(i: int) -> dict:
    """Neighbour i (1 to 4, the card's order), shallow-merged over the baseline as runner.make_strategy does."""
    meta = _card_meta()
    return {**copy.deepcopy(meta["params"]), **copy.deepcopy(meta["neighbors"][i - 1]["params"])}


# ====================================================================================================== the world
@dataclass
class World:
    sessions: pd.DatetimeIndex
    keys: list
    O: np.ndarray
    H: np.ndarray
    L: np.ndarray
    C: np.ndarray
    V: np.ndarray
    night: np.ndarray
    day: np.ndarray
    split: np.ndarray
    dividend: np.ndarray
    spin_value: np.ndarray
    has_bar: np.ndarray
    U: np.ndarray
    rank: np.ndarray
    sector: np.ndarray
    funds: dict
    rf: np.ndarray
    month_ranks: dict

    def i(self, day) -> int:
        loc = self.sessions.get_indexer([pd.Timestamp(day)])[0]
        if loc < 0:
            raise ValueError(f"{day} is not a session of this world")
        return int(loc)

    def k(self, key: str) -> int:
        return list(self.keys).index(key)

    def copy(self) -> "World":
        return copy.deepcopy(self)


def lsdata(w: World):
    """The builder's LSData, built directly from the world's arrays (the contract: "Tests build it directly from
    made-up arrays")."""
    from qlab.stocks.ls_data import LSData
    kw = {name: copy.deepcopy(getattr(w, name)) for name in LSDATA_FIELDS}
    kw["sessions"] = pd.DatetimeIndex(w.sessions)
    kw["keys"] = list(w.keys)
    try:
        return LSData(**kw)
    except TypeError as exc:
        names = [f.name for f in dataclasses.fields(LSData)] if dataclasses.is_dataclass(LSData) else "?"
        pytest.fail(f"LSData does not take the contract's fields {LSDATA_FIELDS}: {exc} (its fields: {names})")


def recompute_segments(w: World) -> World:
    """night and day from the prices, exactly as the stock panel defines them (CONVENTIONS-STOCKS 2):
    night[t] = O[t] / ((C[t-1] - dividend[t] - spin_value[t]) / split[t]) - 1, NaN unless both days have a bar;
    day[t] = C[t] / O[t] - 1, NaN without a bar."""
    hb = np.asarray(w.has_bar, bool)
    D, K = w.O.shape
    night = np.full((D, K), np.nan)
    with np.errstate(all="ignore"):
        base = (w.C[:-1] - w.dividend[1:] - w.spin_value[1:]) / w.split[1:]
        night[1:] = np.where(hb[1:] & hb[:-1], w.O[1:] / base - 1.0, np.nan)
        day = np.where(hb, w.C / w.O - 1.0, np.nan)
    w.night, w.day = night, day
    return w


# ------------------------------------------------------------------------------------------------ calendar helpers
@lru_cache(maxsize=None)
def month_sessions(period: str) -> pd.DatetimeIndex:
    p = pd.Period(period, freq="M")
    return cal.sessions(p.start_time, p.end_time)


def ME(period) -> pd.Timestamp:
    return month_sessions(str(pd.Period(period, freq="M")))[-1]


def FS(period) -> pd.Timestamp:
    return month_sessions(str(pd.Period(period, freq="M")))[0]


@lru_cache(maxsize=None)
def week_sessions(monday: pd.Timestamp) -> pd.DatetimeIndex:
    return cal.sessions(monday, monday + pd.Timedelta(days=6))


def monday_of(day) -> pd.Timestamp:
    day = pd.Timestamp(day)
    return (day - pd.Timedelta(days=day.weekday())).normalize()


def WE(day) -> pd.Timestamp:
    """The last session of the Monday-to-Sunday week holding `day`."""
    return week_sessions(monday_of(day))[-1]


# ====================================================================================================== adapters
def stack_class():
    from qlab.strategies.stack2 import LSStockStack
    return LSStockStack


def make_stack(params: dict | None = None):
    params = card_params() if params is None else params
    cls = stack_class()
    try:
        return cls(**copy.deepcopy(params))
    except Exception as exc:  # noqa: BLE001
        pytest.fail(f"LSStockStack(**params) refused the card's params: {type(exc).__name__}: {exc}")


def decision_class():
    from qlab.strategies.stack2 import Decision
    return Decision


def to_decision(od: "ODec"):
    """The builder's Decision for an oracle decision (the contract's eight fields)."""
    Decision = decision_class()
    return Decision(sleeve=od.sleeve, decide=int(od.decide), trade=int(od.trade), until=int(od.until),
                    choice=np.asarray(sorted(od.choice), dtype=np.int64),
                    long=np.asarray(sorted(od.long), dtype=np.int64),
                    short=np.asarray(sorted(od.short), dtype=np.int64), cash=bool(od.cash))


def to_decisions(decs: dict) -> dict:
    return {s: [to_decision(d) for d in lst] for s, lst in decs.items()}


def from_decision(d) -> "ODec":
    return ODec(str(d.sleeve), int(d.decide), int(d.trade), int(d.until),
                tuple(sorted(int(x) for x in np.asarray(d.choice).ravel())),
                tuple(sorted(int(x) for x in np.asarray(d.long).ravel())),
                tuple(sorted(int(x) for x in np.asarray(d.short).ravel())), bool(d.cash))


def held_of(stack, data, decisions=None, start=None):
    """(night, day) D x K held weights from the class, as float arrays."""
    kw = {}
    if decisions is not None:
        kw["decisions"] = decisions
    if start is not None:
        kw["start"] = int(start)
    night, day = stack.held_weights(data, **kw)
    return np.asarray(night, dtype=float), np.asarray(day, dtype=float)


# -- LSCosts: the contract names what it holds, not its constructor
def costs_table(entries: dict) -> dict:
    """A spread table in the file's own layout ({key: {"open": {year: bp}, "rest": {year: bp}}}), written so that a
    build reading it as pre_lockbox_spreads' whole answer (its "keys") and one reading it as the keys mapping itself
    both find the same entries. No real key is named "keys"."""
    inner = {k: {"open": {str(y): float(v) for y, v in e.get("open", {}).items()},
                 "rest": {str(y): float(v) for y, v in e.get("rest", {}).items()}} for k, e in entries.items()}
    out = dict(copy.deepcopy(inner))
    out["keys"] = copy.deepcopy(inner)
    return out


def make_costs(entries: dict):
    """The builder's LSCosts holding the spread table `entries` (layout of costs_table), the borrow fee and the
    bill charge at their defaults."""
    from qlab.stocks import ls_engine
    LSCosts = ls_engine.LSCosts
    table = costs_table(entries)
    names = []
    if dataclasses.is_dataclass(LSCosts):
        names = [f.name for f in dataclasses.fields(LSCosts)]
    else:
        try:
            names = [p for p in inspect.signature(LSCosts).parameters if p != "self"]
        except (TypeError, ValueError):
            names = []
    preferred = ("spreads", "spread_table", "half_spread_table", "table", "half_spreads", "spread")
    cand = [n for n in preferred if n in names] + [n for n in names if ("spread" in n.lower() or "table" in n.lower())
                                                    and n not in preferred]
    tried = []
    for name in cand:
        try:
            return LSCosts(**{name: table})
        except Exception as exc:  # noqa: BLE001
            tried.append(f"{name}=: {type(exc).__name__}: {exc}")
    try:
        return LSCosts(table)
    except Exception as exc:  # noqa: BLE001
        tried.append(f"positional: {type(exc).__name__}: {exc}")
    pytest.fail("could not build LSCosts from a spread table (the contract names what it holds, not its "
                f"constructor); its fields: {names}; tried: {tried}")


def scaled(costs, k: float):
    return costs.scaled(k)


def run_engine(night_w, day_w, data, costs, start: int, last: int):
    """run_ls(night_w, day_w, data, costs, start, end) for a test that reads the sessions start..last. The contract
    does not say whether `end` is included, so `end` is passed as last + 1: either way the answer covers start..last.
    Session indices are passed; if the build takes dates, dates are passed instead."""
    from qlab.stocks.ls_engine import run_ls
    end = int(last) + 1
    if end > len(data.sessions) - 1:
        raise ValueError("a test must leave one session after the last day it reads")
    try:
        return run_ls(night_w, day_w, data, costs, int(start), end)
    except (TypeError, IndexError, KeyError) as first:
        sess = pd.DatetimeIndex(data.sessions)
        try:
            return run_ls(night_w, day_w, data, costs, sess[int(start)], sess[end])
        except Exception:  # noqa: BLE001
            raise first


_SERIES_NAMES = {
    "net": ("daily_excess", "daily_net_excess", "net_excess", "daily_net", "net"),
    "trading": ("daily_trading_cost", "trading_cost", "trading_costs", "daily_trading", "trading", "cost_trading",
                "trade_cost"),
    "borrow": ("daily_borrow_fee", "borrow_fee", "borrow_fees", "daily_borrow", "borrow", "borrow_cost"),
    "bill": ("daily_bill_charge", "bill_charge", "bill_charges", "daily_bill", "bill", "bill_cost"),
}


def series_of(res, kind: str):
    """One of LSResult's per-day series ("net", "trading", "borrow", "bill"), found by name: a Series indexed by
    date, or an array that starts at the run's first session."""
    for name in _SERIES_NAMES[kind]:
        val = getattr(res, name, None)
        if val is None and isinstance(res, dict):
            val = res.get(name)
        if val is not None:
            return val
    attrs = sorted(a for a in dir(res) if not a.startswith("_"))
    pytest.fail(f"LSResult has no {kind!r} series under any of {_SERIES_NAMES[kind]}; its attributes: {attrs}")


def trades_of(res) -> pd.DataFrame:
    val = getattr(res, "trades", None)
    if val is None and isinstance(res, dict):
        val = res.get("trades")
    if val is None:
        pytest.fail(f"LSResult has no trades table; its attributes: {sorted(a for a in dir(res) if a[0] != '_')}")
    return val


def on_days(series, sess: pd.DatetimeIndex, a: int, b: int) -> np.ndarray:
    """The series' values on sessions a..b (inclusive): by date for a Series with a date index; otherwise taken as
    positions from session a, the run's first session in every test."""
    if isinstance(series, pd.Series) and isinstance(series.index, pd.DatetimeIndex):
        want = sess[a:b + 1]
        missing = want.difference(series.index)
        if len(missing):
            pytest.fail(f"the series lacks {len(missing)} of the sessions asked for, e.g. {missing[0].date()}")
        return series.reindex(want).to_numpy(dtype=float)
    values = np.asarray(series, dtype=float).ravel()
    if len(values) < b - a + 1:
        pytest.fail(f"the series has {len(values)} values; sessions {a}..{b} need {b - a + 1}")
    return values[:b - a + 1]


# -- twins
def twin_decisions_of(decisions, data, rng):
    from qlab.stocks.ls_twins import twin_decisions
    out = twin_decisions(decisions, data, rng)
    if isinstance(out, tuple):
        out = out[0]
    return out


def dropped_count(decisions, data, rng) -> int:
    """The count of dropped spells, wherever the build exposes it ("dropped spells counted")."""
    from qlab.stocks.ls_twins import twin_decisions
    out = twin_decisions(decisions, data, rng)
    cands = []
    if isinstance(out, tuple):
        cands += [x for x in out[1:] if isinstance(x, (int, np.integer))]
        cands += [x.get("dropped") for x in out[1:] if isinstance(x, dict) and "dropped" in x]
        out = out[0]
    for name in ("dropped", "n_dropped", "dropped_spells", "dropped_count"):
        val = getattr(out, name, None)
        if isinstance(val, (int, np.integer)):
            cands.append(val)
        elif isinstance(val, (list, tuple)):
            cands.append(len(val))
    if not cands:
        pytest.fail("twin_decisions exposes no count of dropped spells (looked for a second return value and the "
                    "attributes dropped, n_dropped, dropped_spells, dropped_count on its answer)")
    return int(cands[0])


def spells_of(decisions) -> list:
    from qlab.stocks.ls_twins import spells
    return list(spells(decisions))


def _attr(obj, names):
    for n in names:
        if isinstance(obj, dict) and n in obj:
            return obj[n]
        if hasattr(obj, n):
            return getattr(obj, n)
    return None


def spell_tuple(sp, decisions: dict, keys: list) -> tuple:
    """(sleeve, side, key name, start position in the sleeve's list, length) of a builder's Spell, whatever its field
    names (side as long/short, L/S or +1/-1; key as a name or an index; start as a position, a decide or a trade
    index)."""
    sleeve = _attr(sp, ("sleeve", "sleeve_id"))
    side = _attr(sp, ("side", "leg", "sign"))
    key = _attr(sp, ("key", "real_key", "k", "key_index"))
    start = _attr(sp, ("i0", "start", "first", "start_decision", "entry", "begin"))
    length = _attr(sp, ("L", "length", "n", "n_decisions", "len", "duration"))
    if None in (sleeve, side, key, start, length):
        fields = vars(sp) if hasattr(sp, "__dict__") else sp
        pytest.fail(f"cannot read a Spell's sleeve, side, key, start and length; it holds {fields!r}")
    side_s = str(side).lower()
    side = "long" if side_s in ("long", "l", "1", "+1", "1.0", "true") else (
        "short" if side_s in ("short", "s", "-1", "-1.0", "false") else side_s)
    if isinstance(key, (int, np.integer)):
        key = keys[int(key)]
    lst = decisions[str(sleeve)]
    start = int(start)
    if not (0 <= start < len(lst)) or start not in range(len(lst)):
        pos = [i for i, d in enumerate(lst) if int(d.decide) == start or int(d.trade) == start]
        start = pos[0] if pos else start
    return (str(sleeve), side, str(key), int(start), int(length))


# ====================================================================================================== the oracle
@dataclass(frozen=True)
class ODec:
    sleeve: str
    decide: int
    trade: int
    until: int
    choice: tuple
    long: tuple
    short: tuple
    cash: bool


def _ceil_div(n: int, d: int) -> int:
    return -(-n // d)


def _two_thirds(n: int) -> int:
    return _ceil_div(2 * n, 3)


def _near(a: float, b: float) -> bool:
    return a != b and abs(a - b) <= NEAR * max(abs(a), abs(b)) + 1e-15


class Oracle:
    """The card's rules on one world (fields as LSData), written plainly. Every method reads only the world."""

    def __init__(self, w: World):
        self.w = w
        sess = pd.DatetimeIndex(w.sessions)
        self.sess = sess
        self.D, self.K = np.asarray(w.O).shape
        self.names = [str(k) for k in w.keys]
        self.hb = np.asarray(w.has_bar, dtype=bool)
        self.U = np.asarray(w.U, dtype=bool)
        self.sector = np.asarray(w.sector, dtype=int)
        self.first_bar = np.array([int(np.flatnonzero(self.hb[:, k])[0]) if self.hb[:, k].any() else 10 ** 9
                                   for k in range(self.K)])
        gap = np.zeros(self.D)
        gap[1:] = np.diff(sess.values).astype("timedelta64[D]").astype(float)
        self.cdays = gap
        rf = np.asarray(w.rf, dtype=float)
        self.rf = rf
        self.rfn = np.zeros(self.D)
        self.rfn[1:] = rf[:-1] * gap[1:] / 360.0          # R1: rf(s-1) x c(s) / 360
        self._segments()
        self._total_return()
        self.P = {f: np.asarray(w.funds[f]["adj_close"], dtype=float) for f in w.funds}
        self.FV = {f: np.asarray(w.funds[f]["volume"], dtype=float) for f in w.funds}
        self.xf = {}
        for f, p in self.P.items():
            r = np.full(self.D, np.nan)
            with np.errstate(all="ignore"):
                r[1:] = p[1:] / p[:-1] - 1.0
            self.xf[f] = r - self.rfn
        self.period = sess.to_period("M")
        self.monday = pd.DatetimeIndex([monday_of(d) for d in sess])
        self.splitcum = np.cumprod(np.asarray(w.split, dtype=float), axis=0)   # product of split[e] for e <= s
        self._beta: dict[int, np.ndarray] = {}
        self._stops = None

    # ------------------------------------------------------------------ R1: returns
    def _segments(self):
        """The engine's segment returns: night[t] where both t-1 and t have a bar; across a gap, from the last close
        before it to O[t] with the corporate actions in between (conventions 1.2, E1 and E2); 0 on a day without a
        bar. day[t] with a bar, else 0."""
        w, D, K = self.w, self.D, self.K
        sn = np.zeros((D, K))
        sd = np.zeros((D, K))
        bridged = np.zeros((D, K), dtype=bool)
        for k in range(K):
            last = None
            for t in range(D):
                if not self.hb[t, k]:
                    continue
                sd[t, k] = w.day[t, k]
                if last is not None:
                    if last == t - 1:
                        sn[t, k] = w.night[t, k]
                    else:
                        base = w.C[last, k]
                        for j in range(last + 1, t + 1):
                            base = (base - w.dividend[j, k] - w.spin_value[j, k]) / w.split[j, k]
                        sn[t, k] = w.O[t, k] / base - 1.0
                        bridged[t, k] = True
                last = t
        self.seg_night, self.seg_day, self.bridged = sn, sd, bridged

    def _total_return(self):
        """TR_k: 1 at the close of the first bar, then (1 + night) x (1 + day) on each day with a bar (the night
        bridged across a gap); NaN on days without a bar. r_k(s) = (1 + night)(1 + day) - 1 where s-1 and s both have
        a bar."""
        D, K = self.D, self.K
        TR = np.full((D, K), np.nan)
        for k in range(K):
            level, started = 1.0, False
            for t in range(D):
                if not self.hb[t, k]:
                    continue
                if started:
                    level = level * (1.0 + self.seg_night[t, k]) * (1.0 + self.seg_day[t, k])
                else:
                    level, started = 1.0, True
                TR[t, k] = level
        self.TR = TR
        r = np.full((D, K), np.nan)
        both = self.hb[1:] & self.hb[:-1]
        with np.errstate(all="ignore"):
            r[1:] = np.where(both, (1.0 + self.w.night[1:]) * (1.0 + self.w.day[1:]) - 1.0, np.nan)
        self.r = r
        self.x = r - self.rfn[:, None]

    def R(self, k: int, a: int, b: int) -> float:
        return self.TR[b, k] / self.TR[a, k] - 1.0

    def RF(self, a: int, b: int) -> float:
        """H042's R1: the product over a < t <= b of (1 + rf(t-1) c(t) / 360), minus 1."""
        return float(np.prod(1.0 + self.rfn[a + 1:b + 1]) - 1.0)

    def Rf(self, f: str, a: int, b: int) -> float:
        return self.P[f][b] / self.P[f][a] - 1.0

    # ------------------------------------------------------------------ calendar
    def idx(self, day) -> int | None:
        loc = self.sess.get_indexer([pd.Timestamp(day)])[0]
        return int(loc) if loc >= 0 else None

    def month_decisions(self) -> list[tuple[pd.Period, int, int]]:
        """(m, d = ME(m), trade = FS(m+1)) for every calendar month whose ME is a world session with a session after
        it."""
        out = []
        for m in pd.period_range(self.period[0], self.period[-1], freq="M"):
            d = self.idx(ME(m))
            if d is not None and d + 1 < self.D:
                out.append((m, d, d + 1))
        return out

    def week_decisions(self) -> list[tuple[pd.Timestamp, int, int]]:
        """(Monday of week w, d = WE(w), trade = NX(w)) for every calendar week whose WE is a world session with a
        session after it."""
        out = []
        for mon in pd.DatetimeIndex(sorted(set(self.monday))):
            d = self.idx(week_sessions(mon)[-1])
            if d is not None and d + 1 < self.D:
                out.append((mon, d, d + 1))
        return out

    def month_idx(self, m: pd.Period) -> np.ndarray:
        """The world's sessions of calendar month m (M(m): ME(m-1) < s <= ME(m))."""
        return np.flatnonzero(self.period == m)

    # ------------------------------------------------------------------ R1 window rule and R5 beta
    def _window(self, d: int, k: int, series: list[np.ndarray]) -> np.ndarray | None:
        """The sessions of W(d) on which every series is finite, or None when the key does not qualify (first bar
        after d-252, or fewer than 168 such sessions)."""
        if d - WINDOW < 0 or self.first_bar[k] > d - WINDOW:
            return None
        sl = slice(d - WINDOW + 1, d + 1)
        ok = np.ones(WINDOW, dtype=bool)
        for s in series:
            ok &= np.isfinite(s[sl])
        if ok.sum() < WINDOW_MIN:
            return None
        return np.arange(d - WINDOW + 1, d + 1)[ok]

    def beta(self, d: int) -> np.ndarray:
        """R5: max(0.1, 0.6 x OLS slope (with intercept) of x_k on x_SPY over W(d) + 0.4); NaN where undefined."""
        if d in self._beta:
            return self._beta[d]
        out = np.full(self.K, np.nan)
        xm = self.xf["SPY"]
        for k in range(self.K):
            s = self._window(d, k, [self.x[:, k], xm])
            if s is None:
                continue
            a, b = self.x[s, k], xm[s]
            bc = b - b.mean()
            den = float(bc @ bc)
            if den <= 0:
                continue
            slope = float(bc @ (a - a.mean())) / den
            out[k] = max(0.1, 0.6 * slope + 0.4)
        self._beta[d] = out
        return out

    def beta_latest(self, k: int, d: int) -> float:
        """A key's beta at d, or its latest earlier beta (the twin's rule, R5 for twin keys)."""
        for s in range(d, -1, -1):
            v = self.beta(s)[k]
            if np.isfinite(v):
                return float(v)
        return float("nan")

    # ------------------------------------------------------------------ R6: the nine sleeves
    def _base_choice(self, d: int, trade: int) -> list[int]:
        """U = 1 on the trade session and a beta at d."""
        b = self.beta(d)
        return [k for k in range(self.K) if self.U[trade, k] and np.isfinite(b[k])]

    def _legs(self, choice: list[int], score: dict, div: int, min_n: int) -> tuple[list, list, bool]:
        """R4: one order (score descending, key ascending); long the first ceil(N/div), short the last."""
        N = len(choice)
        if N < min_n:
            return [], [], True
        n = _ceil_div(N, div)
        order = sorted(choice, key=lambda k: (-score[k], self.names[k]))
        for cut in (n, N - n):
            if 0 < cut < N and _near(score[order[cut - 1]], score[order[cut]]):
                raise Ambiguous(f"near tie at a leg's edge ({score[order[cut - 1]]!r} vs {score[order[cut]]!r})")
        return order[:n], order[N - n:], False

    # -- each sleeve: (choice set, score); SP06 also its ID, N2 its own legs
    def sp06_scores(self, d, trade):
        cand, pret, ident = [], {}, {}
        for k in self._base_choice(d, trade):
            if d - WINDOW < 0 or not (self.hb[d - 21, k] and self.hb[d - WINDOW, k]):
                continue
            p = self.TR[d - 21, k] / self.TR[d - WINDOW, k] - 1.0       # PRET: TR(d-21) / TR(d-252) - 1
            rr = self.r[d - 251:d - 20, k]                              # formation: d-251 .. d-21 (231 sessions)
            fin = np.isfinite(rr)
            n = int(fin.sum())
            if n < 154 or not np.isfinite(p):
                continue
            n_up, n_dn = int((rr[fin] > 0).sum()), int((rr[fin] < 0).sum())
            cand.append(k)
            pret[k] = p
            ident[k] = float(np.sign(p)) * (n_dn - n_up) / n
        return cand, pret, ident

    def sp06_legs(self, cand, pret, ident, div, min_n):
        N = len(cand)
        if N < min_n:
            return [], [], True
        n = _ceil_div(N, div)
        q = min(2 * n, N // 2)
        order = sorted(cand, key=lambda k: (-pret[k], self.names[k]))
        if _near(pret[order[q - 1]], pret[order[q]]):
            raise Ambiguous("SP06: near tie at the edge of Win")
        if pret[order[N - q - 1]] == pret[order[N - q]] or _near(pret[order[N - q - 1]], pret[order[N - q]]):
            raise Ambiguous("SP06: a tie at the edge of Los (the card's 'ties go by key' reads two ways there)")
        win, los = order[:q], order[N - q:]
        long = sorted(win, key=lambda k: (ident[k], self.names[k]))[:n]
        short = sorted(los, key=lambda k: (ident[k], self.names[k]))[:n]
        return long, short, False

    def _sector_return_score(self, d, trade, a):
        cand, score = [], {}
        for k in self._base_choice(d, trade):
            j = self.sector[d, k]
            if j < 0 or a is None or not (self.hb[a, k] and self.hb[d, k]):
                continue
            f = SECTORS[j]
            if not (np.isfinite(self.P[f][a]) and np.isfinite(self.P[f][d])):
                continue
            cand.append(k)
            score[k] = -(self.R(k, a, d) - self.Rf(f, a, d))
        return cand, score

    def sp11_scores(self, d, trade, m):
        return self._sector_return_score(d, trade, self.idx(ME(m - 1)))

    def sp12_scores(self, d, trade, m):
        months = set(self.month_idx(m).tolist())
        need = _two_thirds(len(month_sessions(str(m))))
        cand, score = [], {}
        for k in self._base_choice(d, trade):
            j = self.sector[d, k]
            if j < 0:
                continue
            xj = self.xf[SECTORS[j]]
            s = self._window(d, k, [self.x[:, k], self.xf["SPY"], xj])
            if s is None:
                continue
            X = np.column_stack([np.ones(len(s)), self.xf["SPY"][s], xj[s]])
            y = self.x[s, k]
            coef, *_ = np.linalg.lstsq(X, y, rcond=None)
            e = y - X @ coef
            in_m = np.array([t in months for t in s])
            n_m = int(in_m.sum())
            if n_m < need:
                continue
            sig = float(np.std(e, ddof=1))
            if not sig > 0:
                continue
            cand.append(k)
            score[k] = -float(e[in_m].sum()) / (sig * math.sqrt(n_m))
        return cand, score

    def sp19_scores(self, d, trade, m):
        ms = self.month_idx(m)
        need = max(_two_thirds(len(month_sessions(str(m)))), 2)
        cand, score = [], {}
        for k in self._base_choice(d, trade):
            rr = self.r[ms, k]
            rr = rr[np.isfinite(rr)]
            if len(rr) < need:
                continue
            cand.append(k)
            score[k] = -float(np.std(rr, ddof=1))
        return cand, score

    def sp27_scores(self, d, trade):
        cand, score = [], {}
        V = np.asarray(self.w.V, dtype=float)
        for k in self._base_choice(d, trade):
            if d - 249 < 0 or self.first_bar[k] > d - 249:
                continue
            form = np.arange(d - 4, d + 1)
            ref = np.arange(d - 249, d - 4)
            fb, rb = form[self.hb[form, k]], ref[self.hb[ref, k]]
            if len(fb) < 4 or len(rb) < 164:
                continue
            onebasis = V[:, k] * (self.splitcum[d, k] / self.splitcum[:, k])        # V on d's share basis
            cand.append(k)
            score[k] = float(np.mean(onebasis[fb]) / np.mean(onebasis[rb]))
        return cand, score

    def se05_scores(self, d, trade, m):
        fs = self.idx(FS(m - 11))
        cand, score = [], {}
        lags = {str(m - lag) for lag in (2, 5, 8, 11)}
        trailing = {str(m - i) for i in range(12)}
        for k in self._base_choice(d, trade):
            if fs is None or self.first_bar[k] > fs or not self.hb[d, k]:
                continue
            ex = [int(e) for e in np.flatnonzero(np.asarray(self.w.dividend[:d + 1, k]) > 0)]
            amt = {e: self.w.dividend[e, k] / (self.splitcum[d, k] / self.splitcum[e, k]) for e in ex}
            pred = [e for e in ex if str(self.period[e]) in lags]
            d_pred = amt[max(pred)] if pred else 0.0
            d12 = sum(amt[e] for e in ex if str(self.period[e]) in trailing)
            cand.append(k)
            score[k] = ((1.0 if pred else 0.0) * d_pred - d12 / 12.0) / self.w.C[d, k]
        return cand, score

    def n1_scores(self, d, trade, m):
        a = self.idx(ME(m - 1))
        cand, score = [], {}
        if a is None or not all(np.isfinite(self.P[f][a]) and np.isfinite(self.P[f][d]) for f in N1_SCORED):
            return cand, score
        xr = {f: self.Rf(f, a, d) - self.RF(a, d) for f in N1_SCORED}
        for k in self._base_choice(d, trade):
            s = self._window(d, k, [self.x[:, k]] + [self.xf[f] for f in N1_REGRESSORS])
            if s is None:
                continue
            X = np.column_stack([np.ones(len(s))] + [self.xf[f][s] for f in N1_REGRESSORS])
            coef, *_ = np.linalg.lstsq(X, self.x[s, k], rcond=None)
            b = dict(zip(N1_REGRESSORS, coef[1:]))
            cand.append(k)
            score[k] = float(sum(b[f] * xr[f] for f in N1_SCORED))
        return cand, score

    def n3_scores(self, d, trade, m):
        mr = self.w.month_ranks
        old, new = str(m - 2), str(m + 1)
        cand, score = [], {}
        if old not in mr or new not in mr:
            return cand, score
        for k in self._base_choice(d, trade):
            name = self.names[k]
            if name not in mr[new]:
                continue
            cand.append(k)
            score[k] = -float(mr[old].get(name, 201) - mr[new][name])     # -(rank(m-2), or 201, - rank(m+1))
        return cand, score

    def n2_inputs(self, d: int) -> dict | None:
        """VS_j and RR_j of the nine sector funds at d = WE(w), or None when undefined."""
        mon = monday_of(self.sess[d])
        this = np.flatnonzero(self.monday == mon)
        if self.sess[0] > mon - pd.Timedelta(weeks=26):
            return None
        prev_mons = pd.DatetimeIndex(sorted(mon - pd.Timedelta(weeks=i) for i in range(1, 27)))
        before = np.flatnonzero(np.isin(self.monday, prev_mons))
        prev_we = self.idx(week_sessions(mon - pd.Timedelta(weeks=1))[-1])
        if prev_we is None or len(this) == 0 or len(before) == 0:
            return None
        vs, rr = {}, {}
        for f in SECTORS + ["SPY"]:
            if not (np.isfinite(self.P[f][prev_we]) and np.isfinite(self.P[f][d])):
                return None
        for f in SECTORS:
            v_this, v_before = self.FV[f][this], self.FV[f][before]
            if not (np.isfinite(v_this).all() and np.isfinite(v_before).all()):
                return None
            vs[f] = float(np.mean(v_this) / np.mean(v_before))
            rr[f] = self.Rf(f, prev_we, d) - self.Rf("SPY", prev_we, d)
        return {"vs": vs, "rr": rr}

    def n2_choice(self, d, trade) -> list[int]:
        b = self.beta(d)
        return [k for k in range(self.K) if self.U[trade, k] and self.sector[d, k] >= 0 and np.isfinite(b[k])]

    def n2_legs(self, d, choice, inp):
        for f in SECTORS:
            if _near(inp["vs"][f], 1.25):
                raise Ambiguous(f"N2: {f}'s volume shock is within float noise of 1.25")
        pressured = [f for f in SECTORS if inp["vs"][f] >= 1.25]
        score = {f: -inp["rr"][f] for f in pressured}
        order = sorted(pressured, key=lambda f: (-score[f], f))
        for i in range(len(order) - 1):
            if _near(score[order[i]], score[order[i + 1]]):
                raise Ambiguous("N2: near tie between two pressured sectors")
        p = len(order)
        count = {f: sum(1 for k in choice if SECTORS[self.sector[d, k]] == f) for f in order}
        a = next((i for i in range(1, p + 1) if sum(count[f] for f in order[:i]) >= 10), None)
        b = next((i for i in range(1, p + 1) if sum(count[f] for f in order[p - i:]) >= 10), None)
        if a is None or b is None or a + b > p:
            return [], [], True
        longs, shorts = set(order[:a]), set(order[p - b:])
        long = [k for k in choice if SECTORS[self.sector[d, k]] in longs]
        short = [k for k in choice if SECTORS[self.sector[d, k]] in shorts]
        return long, short, False

    def scores(self, sleeve: str, d: int, trade: int, m=None):
        """(choice set, score) of a sleeve whose legs are fifths (or thirds) of one order."""
        if sleeve == "SP11":
            return self.sp11_scores(d, trade, m)
        if sleeve == "SP12":
            return self.sp12_scores(d, trade, m)
        if sleeve == "SP19":
            return self.sp19_scores(d, trade, m)
        if sleeve == "SP27":
            return self.sp27_scores(d, trade)
        if sleeve == "SE05":
            return self.se05_scores(d, trade, m)
        if sleeve == "N1":
            return self.n1_scores(d, trade, m)
        if sleeve == "N3":
            return self.n3_scores(d, trade, m)
        raise ValueError(sleeve)

    def sleeve_at(self, sleeve: str, d: int, trade: int, m=None, div: int = 5, min_n: int = 50,
                  legs: bool = True) -> dict:
        """One decision of one sleeve: its choice set and (with legs=True) its legs and cash flag. For N2, `live`
        says whether its inputs are defined (R2)."""
        if sleeve == "N2":
            choice = self.n2_choice(d, trade)
            inp = self.n2_inputs(d)
            out = dict(choice=choice, long=[], short=[], cash=True, live=inp is not None and len(choice) > 0)
            if legs and inp is not None:
                out["long"], out["short"], out["cash"] = self.n2_legs(d, choice, inp)
            return out
        if sleeve == "SP06":
            choice, pret, ident = self.sp06_scores(d, trade)
            out = dict(choice=choice, long=[], short=[], cash=len(choice) < min_n, pret=pret, ident=ident)
            if legs:
                out["long"], out["short"], out["cash"] = self.sp06_legs(choice, pret, ident, div, min_n)
            return out
        choice, score = self.scores(sleeve, d, trade, m)
        out = dict(choice=choice, long=[], short=[], cash=len(choice) < min_n, score=score)
        if legs:
            out["long"], out["short"], out["cash"] = self._legs(choice, score, div, min_n)
        return out

    # ------------------------------------------------------------------ R2 and R3: decisions, D* and S*
    def decisions(self, params: dict | None = None, only=None) -> tuple[dict, int, int]:
        """({sleeve: [ODec held in the window]}, D*, S*) under `params`. D* is the latest first live decision of the
        sleeves used (a monthly sleeve is live at its first month-end with a choice set of at least 50; N2 when its
        inputs are defined); S* the session after it. `only` limits the legs computed (and returned) to some
        sleeves; every sleeve's liveness still counts for D*."""
        params = card_params() if params is None else params
        sleeves = list(params.get("sleeves_used") or SLEEVES)
        want = list(only) if only is not None else sleeves
        legs = params.get("legs") or {}
        div = 3 if str(legs.get("split", "fifths")) == "thirds" else 5
        min_n = int(legs.get("min_choice_set", 50))
        raw, first_live = {}, {}
        for s in sleeves:
            rows = []
            plan = ([(None, d, t) for _, d, t in self.week_decisions()] if s == "N2" else self.month_decisions())
            for m, d, t in plan:
                res = self.sleeve_at(s, d, t, m, div, min_n, legs=False)
                ok = bool(res["live"]) if s == "N2" else len(res["choice"]) >= min_n
                rows.append((m, d, t, ok))
            raw[s] = rows
            live = [d for _, d, _, ok in rows if ok]
            if not live:
                raise Ambiguous(f"{s} is never live in this world")
            first_live[s] = live[0]
        d_star = max(first_live.values())
        s_star = d_star + 1
        out = {}
        for s in want:
            rows = [r for r in raw[s] if r[1] >= first_live[s]]
            decs = []
            for i, (m, d, t, _) in enumerate(rows):
                until = rows[i + 1][2] if i + 1 < len(rows) else self.D
                if until <= s_star:
                    continue
                res = self.sleeve_at(s, d, t, m, div, min_n, legs=True)
                cash = bool(res["cash"])
                decs.append(ODec(s, d, t, until, tuple(sorted(res["choice"])),
                                 () if cash else tuple(sorted(res["long"])),
                                 () if cash else tuple(sorted(res["short"])), cash))
            out[s] = decs
        return out, d_star, s_star

    # ------------------------------------------------------------------ R5: sleeve weights
    def sleeve_weights(self, dec: ODec, sizing: str = "beta_neutral") -> np.ndarray:
        w = np.zeros(self.K)
        if dec.cash or not dec.long or not dec.short:
            return w
        if sizing == "dollar_neutral":
            gl = gs = 0.5
        else:
            bl = float(np.mean([self.beta_latest(k, dec.decide) for k in dec.long]))
            bs = float(np.mean([self.beta_latest(k, dec.decide) for k in dec.short]))
            gl = bs / (bl + bs)
            gs = bl / (bl + bs)
        w[list(dec.long)] += gl / len(dec.long)
        w[list(dec.short)] -= gs / len(dec.short)
        return w

    # ------------------------------------------------------------------ R7 and R9: held weights
    def stops(self) -> dict[int, list[int]]:
        """{session L: [keys]}: L is a key's last day with a bar before 5 sessions in a row without one."""
        if self._stops is None:
            out: dict[int, list[int]] = {}
            for k in range(self.K):
                h = self.hb[:, k]
                for L in range(self.D):
                    if h[L] and L + 5 <= self.D - 1 and not h[L + 1:L + 6].any():
                        out.setdefault(L, []).append(k)
            self._stops = out
        return self._stops

    def failed(self, k: int, L: int) -> bool:
        """Conventions 4 and E4/E5: the last close against the close 20 sessions earlier (the latest close at or
        before L-20), on one share basis; no such close counts as a failure."""
        if L - 20 < 0:
            return True
        cs = np.flatnonzero(self.hb[:L - 19, k] & np.isfinite(self.w.C[:L - 19, k]))
        if not len(cs):
            return True
        p = int(cs[-1])
        ref = self.w.C[p, k]
        for j in range(p + 1, L + 1):
            ref = (ref - self.w.dividend[j, k] - self.w.spin_value[j, k]) / self.w.split[j, k]
        ratio = self.w.C[L, k] / ref
        if abs(ratio - 0.5) <= NEAR:
            raise Ambiguous("a stopped stock's close is within float noise of half its earlier close")
        return not ratio >= 0.5

    def restricted(self, t: int) -> np.ndarray:
        """R8.5, Rule 201 at the opening auction of t: (A) the low of t-1 at least 10% under the close before it (on
        t-1's share basis; the last close before t-1 across a gap; never without a bar on t-1), or (B) the night
        return into t of -10% or worse. Values within float noise of -10% are returned as NaN."""
        w = self.w
        out = np.zeros(self.K)
        for k in range(self.K):
            flags = []
            if t - 1 >= 0 and self.hb[t - 1, k]:
                prev = np.flatnonzero(self.hb[:t - 1, k])
                if len(prev):
                    p = int(prev[-1])
                    base = w.C[p, k]
                    for j in range(p + 1, t):
                        base = (base - w.dividend[j, k] - w.spin_value[j, k]) / w.split[j, k]
                    flags.append(w.L[t - 1, k] / base - 1.0)
            if self.hb[t, k] and t - 1 >= 0 and np.flatnonzero(self.hb[:t, k]).size:
                flags.append(self.seg_night[t, k])
            val = 0.0
            for x in flags:
                if abs(x + 0.10) <= NEAR:
                    val = np.nan
                elif x <= -0.10 and val == 0.0:
                    val = 1.0
            out[k] = val
        return out

    def shares(self, decisions: dict, params: dict, sleeves: list[str]) -> callable:
        """share(s, t): equal capital, or neighbour 1's equal risk (set at each month-end, applied from the month's
        first session to every sleeve)."""
        n = len(sleeves)
        if str(params.get("weighting", "equal_capital")) != "equal_risk_trailing":
            return lambda s, t: 1.0 / n
        sizing = str(params.get("sizing", "beta_neutral"))
        # each sleeve's own daily paper return, at gross 1, before costs and netting (night excess + day)
        paper, held = {}, {}
        for s in sleeves:
            wd = self._sleeve_day_weights(decisions[s], sizing)
            wn = np.zeros_like(wd)
            wn[1:] = wd[:-1]
            paper[s] = ((wn * (self.seg_night - self.rfn[:, None])).sum(axis=1) + (wd * self.seg_day).sum(axis=1))
            held[s] = (np.abs(wn).sum(axis=1) > 0) | (np.abs(wd).sum(axis=1) > 0)
        table = {}
        for m, d, t in self.month_decisions():
            sig = {}
            for s in sleeves:
                lo = max(0, d - WINDOW + 1)
                sel = np.arange(lo, d + 1)[held[s][lo:d + 1]]
                if len(sel) >= 63:
                    sig[s] = float(np.std(paper[s][sel], ddof=1)) * math.sqrt(252.0)
            if len(sig) == n and all(v > 0 for v in sig.values()):
                inv = {s: 1.0 / v for s, v in sig.items()}
                tot = sum(inv.values())
                table[t] = {s: inv[s] / tot for s in sleeves}
            else:
                table[t] = {s: 1.0 / n for s in sleeves}
        starts = sorted(table)

        def share(s, t):
            i = int(np.searchsorted(starts, t, side="right")) - 1
            return table[starts[i]][s] if i >= 0 else 1.0 / n
        self._share_table = table
        return share

    def _sleeve_day_weights(self, decs: list, sizing: str) -> np.ndarray:
        wd = np.zeros((self.D, self.K))
        for dec in decs:
            wd[dec.trade:dec.until] = self.sleeve_weights(dec, sizing)
        return wd

    def held(self, decisions: dict, start: int, params: dict | None = None) -> dict:
        """R7 (shares, netting, band, cap, Rule 201, no daily bar) and R9 (stopped trading): the held weights of
        night and day segments, zero before day[start]; also the targets and the endings."""
        params = card_params() if params is None else params
        sleeves = [s for s in (params.get("sleeves_used") or SLEEVES)]
        sizing = str(params.get("sizing", "beta_neutral"))
        band = float(params.get("band", 0.0002))
        share = self.shares(decisions, params, sleeves)
        sw = {s: [(dec, self.sleeve_weights(dec, sizing)) for dec in decisions.get(s, [])] for s in sleeves}
        D, K = self.D, self.K
        Hn, Hd, Td = np.zeros((D, K)), np.zeros((D, K)), np.zeros((D, K))
        zero_until = {s: np.zeros(K, dtype=np.int64) for s in sleeves}    # weight zero in sleeve s before this session
        endings = []
        stops = self.stops()
        prev = np.zeros(K)
        for t in range(start, D):
            Hn[t] = prev
            T = np.zeros(K)
            for s in sleeves:
                for dec, wv in sw[s]:
                    if dec.trade <= t < dec.until:
                        v = wv.copy()
                        v[zero_until[s] > t] = 0.0
                        T += share(s, t) * v
                        break
            Td[t] = T
            H = prev.copy()
            diff = np.abs(T - prev)
            for k in np.flatnonzero(np.abs(diff - band) <= 1e-10 + NEAR * band):
                if diff[k] > 0:
                    raise Ambiguous(f"a change within float noise of the band at session {t}")
            move = diff >= band
            H[move] = T[move]
            gross = float(np.abs(H).sum())
            over = np.abs(H) > np.abs(T)
            if abs(gross - 1.0) <= 1e-12 and over.any() and np.abs(H[over] - T[over]).max() > 1e-15:
                raise Ambiguous("the book's gross is within float noise of 1 where the cap would act")
            if gross > 1.0:
                H[over] = T[over]
            res = self.restricted(t)
            lim = np.minimum(prev, 0.0)
            blocked = H < lim
            if np.isnan(res[blocked]).any():
                raise Ambiguous("Rule 201 within float noise of -10% where it would act")
            blocked &= res == 1.0
            H[blocked] = lim[blocked]
            nobar = ~self.hb[t]
            H[nobar] = prev[nobar]
            Hd[t] = H
            nxt = H.copy()
            for k in stops.get(t, []):
                if H[k] != 0.0:
                    kind = "failed" if self.failed(k, t) else "stopped"
                    endings.append((t, k, kind, float(H[k])))
                    nxt[k] = 0.0
                    for s in sleeves:
                        for dec, _ in sw[s]:
                            if dec.trade <= t < dec.until:
                                zero_until[s][k] = max(zero_until[s][k], dec.until)
                                break
            prev = nxt
        return {"night": Hn, "day": Hd, "target": Td, "endings": endings}

    # ------------------------------------------------------------------ R8: the engine
    def rates(self, entries: dict) -> np.ndarray:
        """D x K per-side trading cost (conventions 1.4): max(0.15 bp, the key's rest half-spread for the year, or the
        nearest sampled year, the earlier on a tie) + 0.35 bp; without a value, half a cent over the open."""
        years = self.sess.year.to_numpy()
        out = np.zeros((self.D, self.K))
        for k, name in enumerate(self.names):
            rest = {int(y): float(v) for y, v in ((entries.get(name) or {}).get("rest") or {}).items()}
            for t in range(self.D):
                if rest:
                    y = min(rest, key=lambda known: (abs(known - int(years[t])), known))
                    half = rest[y] / 1e4
                else:
                    o = self.w.O[t, k]
                    half = 0.5 * TICK / o if (np.isfinite(o) and o > 0) else np.nan
                out[t, k] = max(FLOOR_BPS / 1e4, half) + EXTRA_BPS / 1e4
        return out

    def engine(self, Hn, Hd, start: int, end: int, entries: dict, trading_mult: float = 1.0,
               borrow_mult: float = 1.0, endings=()) -> dict:
        """R8 (and R1's cash) on held weights: per session t in start..end, the night segment holds Hn[t] (returns
        minus cash, less the bill charge rf(t-1) c(t)/360 and the borrow fee 0.01 c(t)/360 on the shorts), the day
        segment Hd[t] (returns, less the trading cost of |Hd[t] - Hn[t]| at the opening auction, and a failure's
        loss of its whole value at the close of its last day); the day's net is (1 + night)(1 + day) - 1. The cost of
        a stopped holding's sale at its last close is not charged here (the card is silent: tests allow for it)."""
        rates = self.rates(entries)
        fails = {(t, k): h for t, k, kind, h in endings if kind == "failed"}
        out = {name: np.zeros(self.D) for name in ("net", "gross", "trading", "borrow", "bill")}
        for t in range(start, end + 1):
            hn, hd = Hn[t], Hd[t]
            short = float(np.abs(hn[hn < 0]).sum())
            bill = self.rfn[t] * short
            borrow = BORROW * borrow_mult * self.cdays[t] / 360.0 * short
            n_gross = float((hn * (self.seg_night[t] - self.rfn[t])).sum())
            d_gross = float((hd * self.seg_day[t]).sum())
            for (tt, k), h in fails.items():
                if tt == t:
                    d_gross += -hd[k] * (1.0 + self.seg_day[t, k])
            dw = np.abs(hd - hn)
            trading = float((dw * np.nan_to_num(rates[t])).sum()) * trading_mult
            n_net = n_gross - bill - borrow
            d_net = d_gross - trading
            out["net"][t] = (1.0 + n_net) * (1.0 + d_net) - 1.0
            out["gross"][t] = (1.0 + n_gross) * (1.0 + d_gross) - 1.0
            out["trading"][t], out["borrow"][t], out["bill"][t] = trading, borrow, bill
        return out

    @staticmethod
    def trade_count(Hn, Hd, start: int, end: int) -> int:
        """R9: runs of consecutive segments (night[t], day[t], night[t+1], ...) with one key's weight non-zero and
        of one sign."""
        seq = np.empty((2 * (end - start + 1), Hn.shape[1]))
        seq[0::2] = Hn[start:end + 1]
        seq[1::2] = Hd[start:end + 1]
        sgn = np.sign(seq)
        prev = np.vstack([np.zeros((1, seq.shape[1])), sgn[:-1]])
        return int(((sgn != 0) & (sgn != prev)).sum())

    # ------------------------------------------------------------------ the twin
    @staticmethod
    def spells(decisions: dict, sleeves: list[str] | None = None) -> list[tuple]:
        """(sleeve, side, key, i0, L): maximal runs of consecutive decisions with a key in one leg."""
        out = []
        for s in (sleeves or list(decisions)):
            decs = decisions[s]
            for side in ("long", "short"):
                legs = [set(getattr(d, side)) for d in decs]
                for k in sorted(set().union(*legs) if legs else set()):
                    i = 0
                    while i < len(decs):
                        if k in legs[i]:
                            j = i
                            while j + 1 < len(decs) and k in legs[j + 1]:
                                j += 1
                            out.append((s, side, k, i, j - i + 1))
                            i = j + 1
                        else:
                            i += 1
        return out

    def twin(self, decisions: dict, rng: np.random.Generator, sleeves: list[str] | None = None) -> tuple[dict, int]:
        """The card's twin: spells in the order start decision, sleeve (R6), side (long first), real key (by name);
        for each, one key drawn by rng.integers(len(eligible)) from the eligible keys sorted by name. Eligible: in
        the sleeve's choice set at every decision of the spell and not held by the twin's same sleeve, either side,
        at any decision from i0-1 to i0+L; else the choice set at i0 only (still never merging); else dropped and
        counted."""
        sleeves = sleeves or [s for s in SLEEVES if s in decisions]
        rank = {s: i for i, s in enumerate(SLEEVES)}
        sp = self.spells(decisions, sleeves)
        sp.sort(key=lambda x: (decisions[x[0]][x[3]].decide, rank[x[0]], 0 if x[1] == "long" else 1,
                               self.names[x[2]]))
        legs = {s: [{"long": [], "short": []} for _ in decisions[s]] for s in sleeves}
        held = {s: [set() for _ in decisions[s]] for s in sleeves}
        dropped = 0
        self.twin_fallbacks = 0
        for s, side, k, i0, L in sp:
            decs = decisions[s]
            choice = [set(decs[i].choice) for i in range(i0, i0 + L)]
            busy = set()
            for i in range(max(i0 - 1, 0), min(i0 + L, len(decs) - 1) + 1):
                busy |= held[s][i]
            elig = sorted(set.intersection(*choice) - busy, key=lambda x: self.names[x])
            if not elig:
                elig = sorted(choice[0] - busy, key=lambda x: self.names[x])
                self.twin_fallbacks += 1
            if not elig:
                dropped += 1
                continue
            pick = elig[int(rng.integers(len(elig)))]
            for i in range(i0, i0 + L):
                legs[s][i][side].append(pick)
                held[s][i].add(pick)
        out = {}
        for s in sleeves:
            rows = []
            for i, d in enumerate(decisions[s]):
                lo, sh = tuple(sorted(legs[s][i]["long"])), tuple(sorted(legs[s][i]["short"]))
                # The lead's reading (2026-12-12, integration): a leg that drops empty a real leg makes the twin's
                # decision T-bills (R3: no legs, no position), since R5 cannot size a one-legged sleeve.
                if not d.cash and ((d.long and not lo) or (d.short and not sh)):
                    rows.append(ODec(d.sleeve, d.decide, d.trade, d.until, d.choice, (), (), True))
                else:
                    rows.append(ODec(d.sleeve, d.decide, d.trade, d.until, d.choice, lo, sh, d.cash))
            out[s] = rows
        return out, dropped


# ====================================================================================================== worlds
def _names(rng: np.random.Generator, K: int) -> list[str]:
    """K distinct made-up tickers: letters, a few with a digit, two ended spells with a date suffix."""
    letters = np.array(list("ABCDEFGHIJKLMNOPQRSTUVWXYZ"))
    out: list[str] = []
    seen = set()
    while len(out) < K:
        n = int(rng.integers(1, 5))
        name = "".join(rng.choice(letters, n))
        if rng.random() < 0.08:
            name += str(int(rng.integers(0, 10)))
        if len(out) in (5, 17):
            name = name + "_2019" + f"{int(rng.integers(1, 13)):02d}" + "15"
        if name not in seen and name != "keys":
            seen.add(name)
            out.append(name)
    return out


def blank_world(start: str, end: str, keys: list[str], seed: int = 0, list_from: str | None = "2016-04",
                sector_from: str | None = "2016-05", noise: float = 0.01, beta: float = 0.8) -> World:
    """Every key on every session, no events; SPY and the other funds with small random returns (so betas exist),
    steady fund volumes, ^IRX 1%; each key's daily total return beta x SPY's plus N(0, noise) (flat at 100 when
    noise is 0); every key in the universe from `list_from` at ranks 1..K in the order given; each key's sector from
    `sector_from`: its position modulo 9. Tests then shape what they need."""
    rng = np.random.default_rng(seed)
    sess = cal.sessions(start, end)
    D, K = len(sess), len(keys)
    O = np.full((D, K), 100.0)
    w = World(sess, list(keys), O.copy(), O.copy(), O.copy(), O.copy(), np.full((D, K), 1e6), np.zeros((D, K)),
              np.zeros((D, K)), np.ones((D, K)), np.zeros((D, K)), np.zeros((D, K)), np.ones((D, K), dtype=bool),
              np.zeros((D, K), dtype=bool), np.full((D, K), np.nan), np.full((D, K), -1, dtype=int), {},
              np.full(D, 0.01), {})
    for f in FUNDS:
        r = rng.normal(0.0003, 0.008, D)
        r[0] = 0.0
        w.funds[f] = {"adj_close": 50.0 * np.cumprod(1.0 + r), "volume": np.full(D, 1e7)}
    if noise > 0:
        spy = np.r_[0.0, w.funds["SPY"]["adj_close"][1:] / w.funds["SPY"]["adj_close"][:-1] - 1.0]
        for k in range(K):
            set_returns(w, k, beta * spy + rng.normal(0.0, noise, D))
    periods = sess.to_period("M")
    if list_from is not None:
        for m in pd.period_range(list_from, periods[-1] + 1, freq="M"):
            w.month_ranks[str(m)] = {key: i + 1 for i, key in enumerate(keys)}
        for t in range(D):
            ranks = w.month_ranks.get(str(periods[t]))
            if ranks:
                for k, key in enumerate(keys):
                    if key in ranks:
                        w.U[t, k] = True
                        w.rank[t, k] = ranks[key]
    if sector_from is not None:
        on = periods >= pd.Period(sector_from, freq="M")
        for k in range(K):
            w.sector[on, k] = k % 9
    return recompute_segments(w)


def set_returns(w: World, k: int, r: np.ndarray, night_part: float = 0.3) -> World:
    """Key k's daily total returns r[t] (t >= 1; r[0] ignored), split into a night and a day part, written into its
    prices (no events), starting from its close on its first session."""
    D = len(w.sessions)
    for t in range(1, D):
        n = night_part * r[t]
        dd = (1.0 + r[t]) / (1.0 + n) - 1.0
        prev = w.C[t - 1, k]
        if not np.isfinite(prev):
            continue
        w.O[t, k] = (1.0 + n) * (prev - w.dividend[t, k] - w.spin_value[t, k]) / w.split[t, k]
        w.C[t, k] = w.O[t, k] * (1.0 + dd)
        w.H[t, k] = max(w.O[t, k], w.C[t, k])
        w.L[t, k] = min(w.O[t, k], w.C[t, k])
    return w


def remove_bars(w: World, k: int, idx) -> World:
    """No daily bar for key k on these sessions (prices NaN, volume 0); prices after a gap continue from the last
    close."""
    idx = np.atleast_1d(np.asarray(idx, dtype=int))
    w.has_bar[idx, k] = False
    for a in ("O", "H", "L", "C"):
        getattr(w, a)[idx, k] = np.nan
    w.V[idx, k] = 0.0
    return w


def random_world(seed: int, start: str = "2016-01-04", end: str = "2017-08-31", K: int = 84,
                 list_from: str = "2016-04", late_keys: int = 2, events: bool = True) -> World:
    """A made-up market: SPY, the five other funds and nine sector funds with random returns and volumes (some
    sector-fund weeks pressured), ^IRX between 0.2% and 1.5%; K stocks with random betas, sectors, fund exposures,
    idiosyncratic risk, night/day split, dividends (quarterly, half-yearly or yearly), splits, a spin-off, Rule 201
    lows and opens, short halts, one stock that stops trading and one that fails; monthly lists from `list_from` with
    ranks that drift (some keys in and out), sectors from 2016-05 with a few -1 and a few changes. The key order in the
    arrays is not alphabetical."""
    rng = np.random.default_rng(seed)
    sess = cal.sessions(start, end)
    D = len(sess)
    names = _names(rng, K)
    periods = sess.to_period("M")
    # funds
    mkt = rng.normal(0.0004, 0.009, D)
    mkt[0] = 0.0
    sect = 0.7 * mkt[:, None] + rng.normal(0.0, 0.006, (D, 9))
    other = {f: a * mkt + rng.normal(0.0, s, D) for f, a, s in
             (("IEF", -0.2, 0.004), ("HYG", 0.3, 0.003), ("GLD", 0.05, 0.009), ("USO", 0.5, 0.018),
              ("UUP", -0.1, 0.004))}
    funds = {}
    for f in FUNDS:
        if f == "SPY":
            r = mkt.copy()
        elif f in SECTORS:
            r = sect[:, SECTORS.index(f)].copy()
        else:
            r = other[f].copy()
        r[0] = 0.0
        vol = rng.lognormal(16.0, 0.15, D)
        funds[f] = {"adj_close": float(rng.uniform(20, 300)) * np.cumprod(1.0 + r), "volume": vol}
    mondays = pd.DatetimeIndex([monday_of(d) for d in sess])
    for mon in sorted(set(mondays)):
        if rng.random() < 0.45:
            sel = np.flatnonzero(mondays == mon)
            for f in rng.choice(SECTORS, int(rng.integers(2, 5)), replace=False):
                funds[f]["volume"][sel] *= float(rng.uniform(1.6, 2.4))
    rf_month = {str(m): float(rng.uniform(0.002, 0.015)) for m in pd.period_range(periods[0], periods[-1], freq="M")}
    rf = np.array([rf_month[str(p)] for p in periods])
    rf[rng.random(D) < 0.05] = np.nan
    rf = pd.Series(rf).ffill().bfill().to_numpy()
    # stocks
    beta = rng.uniform(0.2, 1.8, K)
    sec_of = rng.choice(9, K, p=[0.05, 0.08, 0.15, 0.10, 0.20, 0.08, 0.06, 0.16, 0.12])
    expo = rng.normal(0.0, 0.25, (K, 5))
    idio = rng.uniform(0.007, 0.025, K)
    nightpart = rng.uniform(0.1, 0.5, K)
    oth = np.column_stack([other[f] for f in N1_SCORED])
    ret = (beta[None, :] * mkt[:, None] + 0.6 * (sect[:, sec_of] - 0.7 * mkt[:, None]) + oth @ expo.T
           + rng.normal(0.0, 1.0, (D, K)) * idio[None, :])
    night_r = nightpart[None, :] * ret + rng.normal(0.0, 0.002, (D, K))
    W = World(sess, names, *(np.full((D, K), np.nan) for _ in range(4)), np.zeros((D, K)), np.zeros((D, K)),
              np.zeros((D, K)), np.ones((D, K)), np.zeros((D, K)), np.zeros((D, K)), np.ones((D, K), dtype=bool),
              np.zeros((D, K), dtype=bool), np.full((D, K), np.nan), np.full((D, K), -1, dtype=int), funds, rf, {})
    first = np.zeros(K, dtype=int)
    if late_keys:
        for k in rng.choice(K, late_keys, replace=False):
            first[k] = int(rng.integers(60, 200))
    # corporate actions
    if events:
        for k in range(K):
            if rng.random() < 0.45:
                every = int(rng.choice([3, 3, 3, 6, 12]))
                phase = int(rng.integers(0, every))
                yld = float(rng.uniform(0.01, 0.05))
                for m in pd.period_range(periods[0], periods[-1], freq="M"):
                    if (m.month - 1) % every != phase:
                        continue
                    cand = np.flatnonzero(periods == m)
                    cand = cand[cand > first[k] + 1]
                    if len(cand):
                        W.dividend[int(rng.choice(cand)), k] = -yld * every / 12.0   # a fraction of the close
        for k in rng.choice(K, 4, replace=False):
            t = int(rng.integers(first[k] + 30, D - 5))
            W.split[t, k] = float(rng.choice([2.0, 3.0, 0.5, 1.5]))
            W.dividend[t, k] = 0.0
        k = int(rng.integers(0, K))
        t = int(rng.integers(first[k] + 30, D - 5))
        W.spin_value[t, k] = -0.08                                      # a fraction of the close, set below
        W.dividend[t, k] = 0.0
        W.split[t, k] = 1.0
    # prices
    vol_base = rng.lognormal(14.5, 0.8, K)
    for k in range(K):
        p = float(rng.uniform(15.0, 400.0))
        for t in range(D):
            if t < first[k]:
                W.has_bar[t, k] = False
                continue
            if t == first[k]:
                W.O[t, k] = p
                W.C[t, k] = p * (1.0 + ret[t, k] - night_r[t, k])
                W.dividend[t, k] = 0.0
                W.split[t, k] = 1.0
                W.spin_value[t, k] = 0.0
            else:
                prev = W.C[t - 1, k]
                if W.dividend[t, k] < 0:
                    W.dividend[t, k] = round(-W.dividend[t, k] * prev, 4)
                if W.spin_value[t, k] < 0:
                    W.spin_value[t, k] = round(-W.spin_value[t, k] * prev, 4)
                n = night_r[t, k]
                total = ret[t, k]
                dd = (1.0 + total) / (1.0 + n) - 1.0
                W.O[t, k] = (1.0 + n) * (prev - W.dividend[t, k] - W.spin_value[t, k]) / W.split[t, k]
                W.C[t, k] = W.O[t, k] * (1.0 + dd)
            W.H[t, k] = max(W.O[t, k], W.C[t, k]) * (1.0 + abs(rng.normal(0.0, 0.004)))
            W.L[t, k] = min(W.O[t, k], W.C[t, k]) * (1.0 - abs(rng.normal(0.0, 0.004)))
        cum = np.cumprod(W.split[:, k])
        W.V[:, k] = vol_base[k] * rng.lognormal(0.0, 0.3, D) * cum
        shock = rng.random(D) < 0.03
        W.V[shock, k] *= rng.uniform(2.0, 5.0, int(shock.sum()))
        W.V[:first[k], k] = 0.0
    W.dividend[~np.isfinite(W.dividend)] = 0.0
    # Rule 201: deep lows and low opens on a few key-days (decided before any weight is known)
    if events:
        for _ in range(110):
            k, t = int(rng.integers(0, K)), int(rng.integers(250, D - 2))
            if not W.has_bar[t, k] or not W.has_bar[t - 1, k]:
                continue
            if rng.random() < 0.5:
                base = (W.C[t - 1, k] - W.dividend[t, k] - W.spin_value[t, k]) / W.split[t, k]
                W.L[t, k] = min(W.L[t, k], base * float(rng.uniform(0.80, 0.885)))
            else:
                base = (W.C[t - 1, k] - W.dividend[t, k] - W.spin_value[t, k]) / W.split[t, k]
                scale = float(rng.uniform(0.78, 0.885)) * base / W.O[t, k]
                W.O[t:, k] *= scale
                W.C[t:, k] *= scale
                W.H[t:, k] *= scale
                W.L[t:, k] *= scale
                W.dividend[t + 1:, k] *= scale
                W.spin_value[t + 1:, k] *= scale
        # short halts (1 to 3 sessions), one stop that keeps its value, one failure
        for _ in range(8):
            k, t = int(rng.integers(0, K)), int(rng.integers(230, D - 10))
            remove_bars(W, k, np.arange(t, t + int(rng.integers(1, 4))))
        ks = rng.choice(K, 2, replace=False)
        t = int(rng.integers(300, D - 30))
        remove_bars(W, int(ks[0]), np.arange(t, t + 7))                  # stopped: back after seven sessions
        t2 = int(rng.integers(300, D - 40))
        k2 = int(ks[1])
        crash = np.linspace(1.0, 0.3, 21)
        for j, f in enumerate(crash):
            for a in ("O", "H", "L", "C"):
                getattr(W, a)[t2 - 20 + j, k2] *= f
        W.dividend[t2 - 20:, k2] = 0.0
        W.split[t2 - 20:, k2] = 1.0
        W.spin_value[t2 - 20:, k2] = 0.0
        remove_bars(W, k2, np.arange(t2 + 1, D))                          # failed: never back
    # universe and ranks
    size = rng.normal(0.0, 1.0, K)
    months = pd.period_range(list_from, periods[-1] + 1, freq="M")
    for m in months:
        size = size + rng.normal(0.0, 0.35, K)
        listed = [k for k in range(K) if rng.random() < 0.9]
        listed = sorted(listed, key=lambda k: -size[k])
        ranks = np.sort(rng.choice(np.arange(1, 201), len(listed), replace=False))
        W.month_ranks[str(m)] = {names[k]: int(r) for k, r in zip(listed, ranks)}
    for t in range(D):
        lst = W.month_ranks.get(str(periods[t]))
        if not lst:
            continue
        for k in range(K):
            if names[k] in lst and t >= first[k]:
                W.U[t, k] = True
                W.rank[t, k] = lst[names[k]]
    # sectors from 2016-05, fixed within a month
    for m in pd.period_range("2016-05", periods[-1], freq="M"):
        sel = periods == m
        if not sel.any():
            continue
        for k in range(K):
            j = int(sec_of[k]) if rng.random() > 0.04 else -1
            if rng.random() < 0.01:
                sec_of[k] = int(rng.integers(0, 9))
            W.sector[sel, k] = j
    W.V[~W.has_bar] = 0.0
    for a in ("O", "H", "L", "C"):
        getattr(W, a)[~W.has_bar] = np.nan
    order = rng.permutation(K)
    W = permute_keys(W, order)
    return recompute_segments(W)


def permute_keys(w: World, order) -> World:
    """The same world with its keys stored in another order (key names travel with their columns)."""
    order = np.asarray(order)
    out = w.copy()
    out.keys = [w.keys[i] for i in order]
    for a in ("O", "H", "L", "C", "V", "night", "day", "split", "dividend", "spin_value", "has_bar", "U", "rank",
              "sector"):
        setattr(out, a, np.asarray(getattr(w, a))[:, order].copy())
    return out


def dec_index(decs: list, day_idx: int) -> int:
    for i, d in enumerate(decs):
        if d.decide == day_idx:
            return i
    raise KeyError(day_idx)
