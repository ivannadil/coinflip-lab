"""Support code for the blind tests of H042, Stack 1 (tests/test_h042_spec.py).

Written from the card alone (research/hypotheses/H042-stack-of-cross-asset-fund-signals.md, committed at b6671ce),
research/CONVENTIONS.md and the lab's shared machinery that existed before the build (qlab/data/panel.py,
qlab/data/store.py, qlab/strategies/base.py and incubator.py, qlab/backtest/engine.py and leak.py, qlab/cal.py).
The class under test was never read.

Two parts.

1. Synthetic worlds. A World holds hand-made daily files, in the columns of data/cache/daily/<SYMBOL>.csv.gz
   (open, high, low, close, adj_close, volume, dividend, split), for the 27 funds, T10Y3M, VIX and ^IRX, on the
   real exchange calendar, plus a hand-written FOMC calendar. The files reach the strategy the way the runner's
   would: qlab.data.store.load is replaced by a function that serves them, and qlab.data.panel.build_panel builds
   the panel. Adjusted closes follow Yahoo's dividend adjustment (every row before an ex-date is multiplied by
   1 - dividend / previous close), so a build that reads the `dividend` column and one that infers dividends from
   adj_close / close see the same amounts. No real price is read, and nothing is written outside the test's own
   temporary folder.

2. The oracle: the card's rules R1 to R7 and the neighbours, written again as plain code. It reads the world's
   files directly (not the strategy's panel). Where the card leaves something open, the oracle raises Ambiguous
   instead of choosing, so a world that lands on an open point is changed, never the expected answer. Where a
   decision lands within floating-point noise of a boundary (a near tie, a sum within 1e-9 of 1), it raises
   Ambiguous too: such a world could not tell a right build from a wrong one.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import sys
import uuid
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from qlab import cal, config
from qlab.data import panel as panel_mod
from qlab.data import sources, store

STRATEGY = "cross_asset_stack"
CARD_FILE = config.RESEARCH / "hypotheses" / "H042-stack-of-cross-asset-fund-signals.md"
REAL_REFERENCE = Path(config.REFERENCE)          # captured before any test points config.REFERENCE elsewhere

# ------------------------------------------------------------------------------------------------ the card's lists
# R2: the 21 held funds and the six added ones.
HELD21 = ["SPY", "QQQ", "IWM", "DIA", "TLT", "IEF", "SHY", "GLD", "HYG", "LQD", "EFA", "EEM",
          "XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
ADDED = ["USO", "DBA", "UUP", "FXY", "TIP", "BWX"]
FUNDS27 = HELD21 + ADDED
A8 = ["SPY", "EFA", "EEM", "IEF", "TLT", "LQD", "HYG", "GLD"]                    # A
A_PLUS = A8 + ADDED                                                             # A+ (14)
TS16 = ["SPY", "QQQ", "IWM", "EFA", "EEM", "IEF", "TLT", "LQD", "HYG", "GLD"] + ADDED
TS10 = TS16[:10]
COUNTRY = ["SPY", "EFA", "EEM"]
SECTORS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
BASE_IDS = ["XA01", "XA02", "XA03", "XA05", "XA08", "XA09", "XA11", "XA14", "XA15", "XA20", "XA23"]
MONTHLY_BASE = ["XA01", "XA02", "XA03", "XA05", "XA08", "XA09", "XA11", "XA14", "XA23"]   # R2: D* reads these nine
EXTRA_IDS = ["XA04", "XA06", "XA07", "XA13", "XA16", "XA21", "XA22", "XA24", "XA25"]
BASELINE_HOLDABLE = sorted(set(TS16) | set(A_PLUS) | set(SECTORS))              # the 25 of R2
CALENDAR_RULES = ("halloween", "fomc_cycle", "pre_holiday")
SANDY = (pd.Timestamp("2012-10-29"), pd.Timestamp("2012-10-30"))                 # neighbour 2, XA21


class Ambiguous(AssertionError):
    """The world sits on a point the card leaves open, or within float noise of a boundary: change the world."""


# ------------------------------------------------------------------------------------------------ the card itself
def card_meta() -> dict:
    """The card's YAML header, as the runner reads it (qlab.research.cards.parse)."""
    from qlab.research import cards
    return cards.parse(CARD_FILE).meta


def card_params() -> dict:
    return copy.deepcopy(card_meta()["params"])


def neighbour_params(i: int) -> dict:
    """Neighbour i (1 to 4, in the card's order): the card's params shallow-merged with the neighbour's
    (runner.make_strategy)."""
    meta = card_meta()
    return {**copy.deepcopy(meta["params"]), **copy.deepcopy(meta["neighbors"][i - 1]["params"])}


def make(params: dict):
    """The class under test, built as the runner builds it. Imported when a test runs, so the module collects
    before the build exists; a missing class fails the test with the reason."""
    from qlab.strategies import incubator
    try:
        return incubator.make(STRATEGY, copy.deepcopy(params))
    except KeyError as exc:
        pytest.fail(f"{STRATEGY!r} is not registered in qlab.strategies.incubator.REGISTRY: {exc}")


def _strategy_modules() -> list:
    mods = {name: m for name, m in sys.modules.items() if name.startswith("qlab.strategies") and m is not None}
    try:
        from qlab.strategies import incubator
        cls = incubator.REGISTRY.get(STRATEGY)
        if cls is not None and cls.__module__ in sys.modules:
            mods[cls.__module__] = sys.modules[cls.__module__]
    except Exception:  # noqa: BLE001 - a broken import is reported by the test that makes the class
        pass
    return list(mods.values())


def _clear_caches() -> None:
    for mod in _strategy_modules():
        for val in list(vars(mod).values()):
            clear = getattr(val, "cache_clear", None)
            if callable(clear):
                try:
                    clear()
                except Exception:  # noqa: BLE001
                    pass


# ------------------------------------------------------------------------------------------------ the world
def sessions(start, end) -> pd.DatetimeIndex:
    return cal.sessions(start, end)


def month_ends(sess: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """ME: the last session of each calendar month (judged on the whole calendar)."""
    nxt = cal.sessions(sess[-1], sess[-1] + pd.Timedelta(days=12))
    after = nxt[1] if len(nxt) > 1 else sess[-1] + pd.Timedelta(days=40)
    following = sess[1:].append(pd.DatetimeIndex([after]))
    return sess[np.asarray(sess.month != following.month)]


def first_sessions(sess: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """The first session of each calendar month (judged on the whole calendar)."""
    first_of_month = cal.sessions(sess[0].replace(day=1), sess[0])[0] == sess[0]
    flags = np.r_[first_of_month, np.asarray(sess.month[1:] != sess.month[:-1])]
    return sess[flags]


def ME(year: int, month: int) -> pd.Timestamp:
    """ME(month, year) of R1: the last session of that calendar month."""
    p = pd.Period(year=year, month=month, freq="M")
    s = cal.sessions(p.start_time, p.end_time)
    return s[-1]


def FS(year: int, month: int) -> pd.Timestamp:
    """The first session of that calendar month."""
    p = pd.Period(year=year, month=month, freq="M")
    return cal.sessions(p.start_time, p.end_time)[0]


def nxt(day) -> pd.Timestamp:
    return cal.next_session(pd.Timestamp(day))


def prv(day) -> pd.Timestamp:
    return cal.previous_session(pd.Timestamp(day))


class World:
    """Hand-made daily files on the real calendar. Every fund starts at 100 and stays there, pays nothing, and
    has a row on every session from `start` to `end`; T10Y3M is +1.0, ^IRX 0.0 and VIX 20.0 everywhere. Tests
    then shape what they need. Arrays are indexed by the world's sessions; NaN means "no row in the file"."""

    def __init__(self, start, end, fomc=(), unscheduled=(), label: str = ""):
        self.sessions = sessions(start, end)
        n = len(self.sessions)
        self.label = label
        self.close = {f: np.full(n, 100.0) for f in FUNDS27}
        self.div = {f: np.zeros(n) for f in FUNDS27}
        self.series = {"T10Y3M": np.full(n, 1.0), "^IRX": np.zeros(n), "VIX": np.full(n, 20.0)}
        self.fomc = [pd.Timestamp(x) for x in fomc]
        self.unscheduled = [pd.Timestamp(x) for x in unscheduled]

    # -- positions
    def i(self, day) -> int:
        day = pd.Timestamp(day)
        loc = self.sessions.get_indexer([day])[0]
        if loc < 0:
            raise ValueError(f"{day.date()} is not a session of this world")
        return int(loc)

    def _arr(self, sym: str) -> np.ndarray:
        return self.series[sym] if sym in self.series else self.close[sym]

    # -- shaping
    def start(self, sym: str, day) -> "World":
        """The file's first row is on `day`."""
        a = self._arr(sym)
        a[: self.i(day)] = np.nan
        if sym in self.div:
            self.div[sym][: self.i(day)] = np.nan
        return self

    def gap(self, sym: str, *days) -> "World":
        """No row on these sessions."""
        for d in days:
            self._arr(sym)[self.i(d)] = np.nan
            if sym in self.div:
                self.div[sym][self.i(d)] = np.nan
        return self

    def span(self, frm, to=None) -> tuple[int, int]:
        """Positions of the first session on or after `frm` and the last on or before `to` (default: the end)."""
        lo = int(self.sessions.searchsorted(pd.Timestamp(frm), side="left"))
        hi = len(self.sessions) - 1 if to is None else int(self.sessions.searchsorted(pd.Timestamp(to), side="right")) - 1
        return lo, hi

    def level(self, sym: str, value: float, frm, to=None) -> "World":
        """Close (or series value) = value on every stored session from `frm` to `to` (inclusive; default the end)."""
        a = self._arr(sym)
        lo, hi = self.span(frm, to)
        seg = a[lo:hi + 1]
        a[lo:hi + 1] = np.where(np.isnan(seg), np.nan, value)
        return self

    def scale(self, sym: str, factor: float, frm, to=None) -> "World":
        """Multiply the close by `factor` from `frm` on (a jump on the session `frm`)."""
        a = self._arr(sym)
        lo, hi = self.i(frm), (self.i(to) if to is not None else len(a) - 1)
        a[lo:hi + 1] = a[lo:hi + 1] * factor
        return self

    def at(self, sym: str, day, value: float) -> "World":
        self._arr(sym)[self.i(day)] = value
        return self

    def pay(self, sym: str, day, amount) -> "World":
        """A dividend with ex-date `day` (np.nan writes an empty cell)."""
        self.div[sym][self.i(day)] = amount
        return self

    def monthly_levels(self, sym: str, values: dict) -> "World":
        """values: {(year, month): v}: the series is v on every session of that month."""
        a = self._arr(sym)
        per = self.sessions.to_period("M")
        for (y, m), v in values.items():
            mask = np.asarray(per == pd.Period(year=y, month=m, freq="M"))
            a[mask] = np.where(np.isnan(a[mask]), np.nan, v)
        return self

    # -- files
    def frames(self) -> dict[str, pd.DataFrame]:
        out = {}
        for f in FUNDS27:
            c = self.close[f]
            rows = np.isfinite(c)
            idx = self.sessions[rows]
            close = c[rows]
            div = self.div[f][rows]
            m = np.ones(len(close))
            d0 = np.nan_to_num(div, nan=0.0)
            for k in range(1, len(close)):
                if d0[k] > 0:
                    m[k] = 1.0 - d0[k] / close[k - 1]
            fac = np.ones(len(close))
            acc = 1.0
            for k in range(len(close) - 1, -1, -1):
                fac[k] = acc
                acc *= m[k]
            adj = close * fac
            opn = np.r_[close[:1], close[:-1]]
            out[f] = pd.DataFrame({"open": opn, "high": np.fmax(opn, close), "low": np.fmin(opn, close),
                                   "close": close, "adj_close": adj, "volume": 1.0e6, "dividend": div,
                                   "split": 0.0}, index=idx)
        for s, a in self.series.items():
            rows = np.isfinite(a)
            v = a[rows]
            out[s] = pd.DataFrame({"open": v, "high": v, "low": v, "close": v, "adj_close": v, "volume": 0.0,
                                   "dividend": 0.0, "split": 0.0}, index=self.sessions[rows])
        return out

    def key(self) -> str:
        h = hashlib.sha256()
        h.update(str(self.sessions[0]).encode() + str(self.sessions[-1]).encode())
        for name in sorted(self.close):
            h.update(name.encode() + np.nan_to_num(self.close[name], nan=-7.0).tobytes()
                     + np.nan_to_num(self.div[name], nan=-9.0).tobytes())
        for name in sorted(self.series):
            h.update(name.encode() + np.nan_to_num(self.series[name], nan=-7.0).tobytes())
        h.update(json.dumps([str(x) for x in self.fomc] + ["|"] + [str(x) for x in self.unscheduled]).encode())
        return h.hexdigest()[:20]


# ------------------------------------------------------------------------------------------------ serving it
def fake_load(frames: dict[str, pd.DataFrame]):
    def load(name: str) -> pd.DataFrame:
        if name not in frames:
            raise sources.DataError(f"{name} is not in this synthetic world")
        return frames[name].copy()
    return load


@contextmanager
def served(world: World, folder: Path):
    """While open: qlab.data.store.load serves the world's files, and the lab's reference folder holds the
    world's FOMC calendar (rows with scheduled 1, plus its unscheduled rows with scheduled 0). Every other
    reference file stays reachable through a link to the real one; nothing is written outside `folder`."""
    folder.mkdir(parents=True, exist_ok=True)
    for entry in REAL_REFERENCE.iterdir():
        if entry.name != "fomc_dates.csv" and not (folder / entry.name).exists():
            (folder / entry.name).symlink_to(entry)
    rows = sorted([(d, 1) for d in world.fomc] + [(d, 0) for d in world.unscheduled])
    (folder / "fomc_dates.csv").write_text(
        "date,scheduled,kind,source_url\n"
        + "".join(f"{d.date()},{s},{'meeting' if s else 'conference_call'},synthetic\n" for d, s in rows))
    frames = world.frames()
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(store, "load", fake_load(frames))
        mp.setattr(config, "REFERENCE", folder)
        for name, mod in list(sys.modules.items()):
            if not name.startswith("qlab") or mod is None:
                continue
            for attr, val in list(vars(mod).items()):
                if isinstance(val, Path):
                    if val == REAL_REFERENCE:
                        mp.setattr(mod, attr, folder)
                    elif val == REAL_REFERENCE / "fomc_dates.csv":
                        mp.setattr(mod, attr, folder / "fomc_dates.csv")
        _clear_caches()
        try:
            yield frames
        finally:
            _clear_caches()


def build_panel_for(symbols) -> "panel_mod.Panel":
    return panel_mod.build_panel(sorted(set(symbols)))


class Run:
    """The class under test for one world and one set of params: built as the runner builds it
    (incubator.make), its panel built from the world by build_panel over its symbols plus the card's benchmarks
    (SPY and IEF, as runner.panel_for asks for them). Each output is read once, inside the world's context (the
    world's files and FOMC calendar), and kept; a method that fails fails only the tests that read it."""

    def __init__(self, world: World, params: dict, root: Path):
        self.world, self.params, self.root = world, copy.deepcopy(params), root
        self._cache: dict = {}
        with self.ctx():
            self.strategy = make(params)
            self.symbols = list(self.strategy.symbols)
            self.panel = build_panel_for(set(self.symbols) | {"SPY", "IEF"})
        self.sess = self.panel.sessions

    def ctx(self):
        return served(self.world, self.root / uuid.uuid4().hex[:10])

    def get(self, name: str):
        if name not in self._cache:
            with self.ctx():
                st, p = self.strategy, self.panel
                if name == "shares":
                    val = dict(st.shares)
                elif name == "sleeves":
                    val = st.sleeve_weights(p)
                elif name == "targets":
                    val = st.targets(p)
                elif name == "weights":
                    val = st.weights(p)
                elif name == "start":
                    val = pd.Timestamp(st.score_start(p))
                else:
                    raise KeyError(name)
            self._cache[name] = val
        return self._cache[name]

    shares = property(lambda self: self.get("shares"))
    sleeves = property(lambda self: self.get("sleeves"))
    targets = property(lambda self: self.get("targets"))
    weights = property(lambda self: self.get("weights"))
    start = property(lambda self: self.get("start"))

    def sleeve(self, sid: str):
        sw = self.sleeves
        assert isinstance(sw, dict), f"sleeve_weights must be a dict, not {type(sw).__name__}"
        assert sid in sw, f"sleeve_weights has no {sid}; it has {sorted(sw)}"
        out = sw[sid]
        assert isinstance(out, tuple) and len(out) == 2, f"{sid}: sleeve_weights must give (night, day)"
        return out


_RUNS: dict = {}
_ORACLES: dict = {}


def params_key(params: dict) -> str:
    return json.dumps(params, sort_keys=True, default=str)


def run(world: World, params: dict, root: Path) -> Run:
    key = (world.key(), params_key(params))
    if key not in _RUNS:
        _RUNS[key] = Run(world, params, root)
    return _RUNS[key]


def oracle(world: World, params: dict, sess: pd.DatetimeIndex) -> "Oracle":
    key = (world.key(), params_key(params), str(sess[0]), str(sess[-1]))
    if key not in _ORACLES:
        _ORACLES[key] = Oracle(world, params, sess)
    return _ORACLES[key]


# ------------------------------------------------------------------------------------------------ the oracle
def held_funds(sl: dict, added: list) -> list[str]:
    """The funds a sleeve can hold (data it only reads, such as XA07's IEF or XA13's market, excluded)."""
    if sl["rule"] in ("slope_timing", "fomc_cycle", "bill_rate_timing", "bond_trend_filter", "vix_timing",
                      "lead_timing"):
        return [sl["fund"]]
    out = list(sl["funds"])
    if sl.get("with_added_funds"):
        out += [f for f in added if f not in out]
    return out


class Oracle:
    """R1 to R7 of the card, and its neighbours, as plain code on the world's files.

    Sessions are those of the strategy's panel (build_panel: every exchange session from the earliest first row
    of the series it reads to the latest last row). Positions below are positions in those sessions.

    strict_world: raise Ambiguous on the open points and float-noise boundaries listed in the module docstring
    (always True in the tests)."""

    strict_world = True

    def __init__(self, world: World, params: dict, sess: pd.DatetimeIndex):
        self.w = world
        self.p = params
        self.sess = sess
        n = self.n = len(sess)
        self._load(world, sess)
        # the cash the engine credits (R1 RF): rate of the previous session x calendar days / 360
        days = cal.calendar_days_since_previous(sess)
        rf0 = np.nan_to_num(self.rf, nan=0.0)
        self.g = np.ones(n)
        self.g[1:] = 1.0 + rf0[:-1] * days[1:] / 360.0

        me = month_ends(sess)
        self.me_pos = sess.get_indexer(me)
        self.me_j = {int(p): j for j, p in enumerate(self.me_pos)}
        self.me_ym = {(sess[p].year, sess[p].month): int(p) for p in self.me_pos}
        fs = first_sessions(sess)
        self.fs_pos = sess.get_indexer(fs)

        self.added = list(params.get("added_funds") or [])
        self.sleeves = list(params["sleeves"]) + list(params.get("extra_sleeves") or [])
        self.ids = [s["id"] for s in self.sleeves]
        self.holdable = sorted(set().union(*(held_funds(s, self.added) for s in self.sleeves)))
        ok = np.ones(n, dtype=bool)
        for f in self.holdable:
            ok &= self.close_ok(f)
        if not ok.any() and self.strict_world:
            raise Ambiguous("no session on which every holdable fund has a close: no P0")
        self.p0 = int(np.flatnonzero(ok)[0]) if ok.any() else n               # R2: P0
        self.first_live: dict[str, int | None] = {}
        self.decisions: dict[str, list] = {}
        self._rv: dict = {}
        self.sleeve_w = {s["id"]: self._sleeve(s) for s in self.sleeves}
        if params.get("rebalance", "sleeve_timing") == "monthly":
            self.sleeve_w = {k: self._monthly(v) for k, v in self.sleeve_w.items()}
        self.shares = self._shares()
        self.targets = self._targets()
        self.start = self._start()
        self.held = self._held()

    def _load(self, world, sess: pd.DatetimeIndex) -> None:
        """P (adj_close), C (raw close), D (dividends), first rows, rf, T10Y3M and VIX, from the world's files."""
        n = len(sess)
        frames = world.frames()
        self.frames = frames

        def col(sym, name):
            return frames[sym][name].reindex(sess).to_numpy(dtype=float)

        self.P = {f: col(f, "adj_close") for f in FUNDS27}                 # R1: P = adj_close
        self.C = {f: col(f, "close") for f in FUNDS27}                     # raw close (XA09)
        self.D = {f: col(f, "dividend") for f in FUNDS27}
        self.first = {f: (int(sess.searchsorted(frames[f].index[0])) if len(frames[f]) else n) for f in FUNDS27}
        irx = frames["^IRX"]["close"].reindex(sess).ffill()
        self.rf = (irx / 100.0).clip(lower=0.0).to_numpy(dtype=float)     # R1: forward-filled, floored at zero
        self.spread = frames["T10Y3M"]["close"].reindex(sess).ffill().to_numpy(dtype=float)
        self.vix = frames["VIX"]["close"].reindex(sess).ffill().to_numpy(dtype=float)

    # -- data helpers
    def close_ok(self, f) -> np.ndarray:
        v = self.P[f]
        return np.isfinite(v) & (v > 0)

    def has(self, f, i) -> bool:
        if i is None or i < 0:
            return False
        v = self.P[f][i]
        return bool(np.isfinite(v) and v > 0)

    def back(self, j: int, k: int):
        """Position of ME(m-k) for the decision at the j-th month-end, or None before the panel."""
        return int(self.me_pos[j - k]) if j - k >= 0 else None

    def R(self, f, a, b) -> float:
        return self.P[f][b] / self.P[f][a] - 1.0

    def RF(self, a, b) -> float:
        return float(np.prod(self.g[a + 1:b + 1])) - 1.0

    def XR(self, f, a, b) -> float:
        return self.R(f, a, b) - self.RF(a, b)

    def _noise(self, x: float, y: float, what: str) -> None:
        """x and y are compared by the rule: exactly equal is a real tie; nearly equal is float noise."""
        if self.strict_world and x != y and abs(x - y) <= 1e-12 * max(1.0, abs(x), abs(y)):
            raise Ambiguous(f"{what}: {x!r} and {y!r} differ only by float noise")

    # -- the rules (R5 and neighbour 2); each returns {fund: fraction of the sleeve} or None (no target)
    def pick(self, sl, choice, score, highest=True):
        n = len(choice)
        self._n = n
        if n < 2:                                                      # R2: a ranking sleeve needs two
            return None
        hold = sl.get("hold", "third")
        if hold == "third":
            k, w = math.ceil(n / 3), 1.0 / math.ceil(n / 3)               # R4, Choice 5
        elif hold == 3:
            if n < 7 and self.strict_world:   # "1/3 in each of the three highest" vs ceil(N/3): open below 7
                raise Ambiguous(f"{sl['id']}: {n} funds in the choice set (hold 3 is read the same way only for 7-9)")
            k, w = min(3, n), 1.0 / 3.0
        elif hold == 1:
            k, w = 1, 1.0
        else:
            raise ValueError(hold)
        sign = -1.0 if highest else 1.0
        order = sorted(choice, key=lambda f: (sign * score[f], f))      # R4: ties by ticker, earlier first
        if k < n:
            self._noise(score[order[k - 1]], score[order[k]], f"{sl['id']} cut")
        return {f: (w if r < k else 0.0) for r, f in enumerate(order)}

    def ts_momentum(self, sl, j):
        a, b = self.back(j, sl["months"]), self.back(j, 0)
        choice = [f for f in held_funds(sl, self.added) if self.has(f, a) and self.has(f, b)]
        self._n = len(choice)
        if not choice:
            return None
        out = {}
        for f in choice:
            x = self.XR(f, a, b)
            self._noise(x, 0.0, f"{sl['id']} XR {f}")
            out[f] = 1.0 / len(choice) if x > 0 else 0.0                  # strictly above
        return out

    def xs_momentum(self, sl, j):
        a, s, b = self.back(j, sl["months"]), self.back(j, sl.get("skip_months", 0)), self.back(j, 0)
        choice = [f for f in held_funds(sl, self.added) if self.has(f, a) and self.has(f, s) and self.has(f, b)]
        return self.pick(sl, choice, {f: self.R(f, a, s) for f in choice})

    def long_reversal(self, sl, j):
        lo, hi, b = self.back(j, sl["from_months"]), self.back(j, sl["to_months"]), self.back(j, 0)
        choice = [f for f in held_funds(sl, self.added) if self.has(f, lo) and self.has(f, b)]
        score = {}
        for f in choice:
            seg = self.P[f][lo:hi + 1]                                    # both ends included
            ok = np.isfinite(seg) & (seg > 0)
            score[f] = math.log(float(seg[ok].mean()) / self.P[f][b])
        return self.pick(sl, choice, score)

    def dividend_yield(self, sl, j):
        a, b = self.back(j, sl["months"]), self.back(j, 0)
        choice = [f for f in held_funds(sl, self.added)
                  if a is not None and self.first[f] <= a and self.has(f, b)]
        score = {f: float(np.nansum(self.D[f][a + 1:b + 1])) / self.C[f][b] for f in choice}   # (ME(m-12), ME(m)]
        return self.pick(sl, choice, score)

    def slope_timing(self, sl, j):
        b = self.back(j, 0)
        i = b - int(sl.get("lag_sessions", 1))
        v = self.spread[i] if i >= 0 else np.nan
        self._n = 1
        if not self.has(sl["fund"], b):               # R4 l.302-303: no close at ME(m), not in the choice set
            return None
        if not np.isfinite(v):
            return None
        self._noise(float(v), float(sl["threshold"]), "XA11 reading")
        return {sl["fund"]: 1.0 if v > sl["threshold"] else 0.0}

    def same_month_seasonality(self, sl, j):
        b = self.back(j, 0)
        bt = self.sess[b]
        k = bt.month % 12 + 1
        Y = bt.year + (1 if bt.month == 12 else 0)
        choice, score = [], {}
        for f in held_funds(sl, self.added):
            if not self.has(f, b):
                continue
            rs = []
            for y in range(Y - int(sl["years"]), Y):
                e = self.me_ym.get((y, k))
                if e is None or self.me_j[e] == 0:
                    continue
                e0 = int(self.me_pos[self.me_j[e] - 1])
                if self.has(f, e) and self.has(f, e0):
                    rs.append(self.P[f][e] / self.P[f][e0] - 1.0)
            if len(rs) >= int(sl["min_years"]):
                choice.append(f)
                score[f] = float(np.mean(rs))
        return self.pick(sl, choice, score)

    def bill_rate_timing(self, sl, j):
        m = int(sl["months"])
        self._n = 1
        if j - m < 0 or not self.has(sl["fund"], self.back(j, 0)):     # R4: the fund needs a close at ME(m)
            return None
        vals = [self.rf[self.back(j, i)] for i in range(m + 1)]
        if not all(np.isfinite(v) for v in vals):
            return None
        mean = float(np.mean(vals[1:]))
        self._noise(float(vals[0]), mean, "XA23")
        return {sl["fund"]: 1.0 if vals[0] < mean else 0.0}

    def curve_momentum_tilt(self, sl, j):
        funds = list(sl["funds"])
        L = int(sl["sessions"])
        a, b = self.back(j, sl["months"]), self.back(j, 0)
        self._n = 3
        if a is None or b - L < 0:
            return None
        for f in funds:
            seg = self.P[f][b - L:b + 1]
            if not self.has(f, a) or not (np.isfinite(seg).all() and (seg > 0).all()):
                return None
        R = np.column_stack([self.P[f][b - L + 1:b + 1] / self.P[f][b - L:b] - 1.0 for f in funds])
        sig = R.std(axis=0, ddof=1) * math.sqrt(252.0)
        z = {f: self.XR(f, a, b) / sig[c] for c, f in enumerate(funds)}
        hi = sorted(funds, key=lambda f: (-z[f], f))
        lo = sorted(funds, key=lambda f: (z[f], f))
        self._noise(z[hi[0]], z[hi[1]], "XA06 highest")
        self._noise(z[lo[0]], z[lo[1]], "XA06 lowest")
        if hi[0] == lo[0] and self.strict_world:
            raise Ambiguous("XA06: the same fund is highest and lowest")
        t = {f: 1.0 / 3.0 for f in funds}
        t[hi[0]] += 1.0 / 6.0
        t[lo[0]] -= 1.0 / 6.0
        S = np.cov(R, rowvar=False, ddof=1) * 252.0
        bv = np.full(3, 1.0 / 3.0)
        tv = np.array([t[f] for f in funds])
        scale = min(1.0, math.sqrt(bv @ S @ bv) / math.sqrt(tv @ S @ tv))
        return {f: scale * t[f] for f in funds}

    def bond_trend_filter(self, sl, j):
        a, b = self.back(j, sl["months"]), self.back(j, 0)
        f, bond = sl["fund"], sl["bond"]
        self._n = 1
        if not all(self.has(x, y) for x in (f, bond) for y in (a, b)):
            return None
        x1, x2 = self.XR(f, a, b), self.XR(bond, a, b)
        self._noise(x1, 0.0, "XA07 SPY")
        self._noise(x2, 0.0, "XA07 IEF")
        return {f: 1.0 if (x1 > 0 and x2 > 0) else 0.0}

    def low_beta(self, sl, j):
        b = self.back(j, 0)
        L = int(sl["sessions"])
        if b - L < 0:
            self._n = 0
            return None
        mk = self.P[sl["market"]][b - L:b + 1]
        if not (np.isfinite(mk).all() and (mk > 0).all()):
            self._n = 0
            return None
        rm = mk[1:] / mk[:-1] - 1.0
        choice, score = [], {}
        for f in sl["funds"]:
            seg = self.P[f][b - L:b + 1]
            if not (np.isfinite(seg).all() and (seg > 0).all()):
                continue
            r = seg[1:] / seg[:-1] - 1.0
            choice.append(f)
            score[f] = float(np.cov(r, rm, ddof=1)[0, 1] / np.var(rm, ddof=1))
        return self.pick(sl, choice, score, highest=False)

    def _monthly_rv(self, f) -> dict:
        if f in self._rv:
            return self._rv[f]
        out = {}
        for jj in range(1, len(self.me_pos)):
            a, b = int(self.me_pos[jj - 1]), int(self.me_pos[jj])
            seg = self.P[f][a:b + 1]
            if not (np.isfinite(seg).all() and (seg > 0).all()):
                continue
            r = seg[1:] / seg[:-1] - 1.0
            out[jj] = 252.0 / len(r) * float(np.sum(r * r))
        self._rv[f] = out
        return out

    def vol_managed(self, sl, j):
        funds = list(sl["funds"])
        out, any_ok = {}, False
        for f in funds:
            rv = self._monthly_rv(f)
            if j not in rv:
                out[f] = 0.0
                continue
            any_ok = True
            c = float(np.median([v for jj, v in rv.items() if jj <= j]))
            out[f] = (1.0 if rv[j] == 0 else min(1.0, c / rv[j])) / len(funds)
        self._n = 1
        return out if any_ok else None

    def vix_timing(self, sl, j):
        b = self.back(j, 0)
        L = int(sl["sessions"])
        self._n = 1
        if b - L < 0 or not self.has(sl["fund"], b):                    # R4: the fund needs a close at ME(m)
            return None
        v, win = self.vix[b], self.vix[b - L:b]                          # the 252 sessions before ME(m)
        if not (np.isfinite(v) and np.isfinite(win).all()):
            return None
        med = float(np.median(win))
        self._noise(float(v), med, "XA22")
        return {sl["fund"]: 1.0 if v > med else 0.0}

    def lead_timing(self, sl, j):
        a, b = self.back(j, 1), self.back(j, 0)
        s = sl["signal"]
        self._n = 1
        if not (self.has(s, a) and self.has(s, b) and self.has(sl["fund"], b)):   # R4: the fund's close at ME(m)
            return None
        r = self.R(s, a, b)
        self._noise(r, 0.0, "XA25")
        return {sl["fund"]: 1.0 if r > 0 else 0.0}

    # -- calendar rules
    def _calendar_held(self, sl) -> np.ndarray:
        rule = sl["rule"]
        if rule == "halloween":
            a, b = int(sl["first_month"]), int(sl["last_month"])
            months = set(range(a, 13)) | set(range(1, b + 1))
            return np.asarray(self.sess.month.isin(sorted(months)))
        if rule == "fomc_cycle":
            full = cal.sessions("1990-01-02", self.sess[-1] + pd.Timedelta(days=200))
            ann = np.sort(full.get_indexer(pd.DatetimeIndex(self.w.fomc)))
            if (ann < 0).any():
                raise ValueError("a synthetic announcement is not a session")
            ks = set()
            for wk in sl["weeks"]:
                ks |= set(range(0, 4)) if wk == 0 else set(range(5 * wk - 1, 5 * wk + 4))
            out = np.zeros(self.n, dtype=bool)
            for t, s in enumerate(self.sess):
                i = full.get_loc(s)
                past, coming = ann[ann <= i], ann[ann > i]
                k = i - past[-1] if len(past) else None
                jj = coming[0] - i if len(coming) else None
                out[t] = (0 in sl["weeks"] and jj == 1) or (k is not None and k in ks)
            return out
        if rule == "pre_holiday":
            full = cal.sessions(self.sess[0], self.sess[-1] + pd.Timedelta(days=12))
            out = np.zeros(self.n, dtype=bool)
            for t, s in enumerate(self.sess):
                i = full.get_loc(s)
                gap = pd.date_range(s + pd.Timedelta(days=1), full[i + 1] - pd.Timedelta(days=1), freq="D")
                out[t] = any(d.weekday() < 5 and d not in SANDY for d in gap)
            return out
        raise ValueError(rule)

    # -- sleeves
    def _sleeve(self, sl) -> tuple[dict, dict]:
        funds = held_funds(sl, self.added)
        night = {f: np.zeros(self.n) for f in funds}
        day = {f: np.zeros(self.n) for f in funds}
        if sl["rule"] in CALENDAR_RULES:
            held = self._calendar_held(sl) & (np.arange(self.n) >= self.p0)    # R2: live from P0
            if self.p0 < self.n and held[self.p0] and self.strict_world:
                raise Ambiguous(f"{sl['id']}: P0 is a held session (whether night[P0] is held is left open)")
            w = 1.0 / len(funds)
            for f in funds:
                night[f] = held * w
                day[f] = held * w
            self.first_live[sl["id"]] = None
            return night, day
        fn = getattr(self, sl["rule"])
        ranking = sl["rule"] in ("xs_momentum", "long_reversal", "dividend_yield", "same_month_seasonality",
                                 "low_beta")
        decisions = [None] * len(self.me_pos)
        live = None
        for j, p in enumerate(self.me_pos):
            if p < self.p0:
                continue                                                 # no decision before P0
            self._n = 0
            t = fn(sl, j)
            if live is None:
                if t is None:
                    continue
                live = j
            elif t is None and ranking and self._n == 1 and self.strict_world:
                raise Ambiguous(f"{sl['id']}: one fund in the choice set after the sleeve went live")
            decisions[j] = t
        self.first_live[sl["id"]] = live
        self.decisions[sl["id"]] = decisions
        for j, t in enumerate(decisions):
            if not t:
                continue
            p = int(self.me_pos[j])
            q = int(self.me_pos[j + 1]) if j + 1 < len(self.me_pos) else self.n - 1
            for f, v in t.items():
                day[f][p + 1:q + 1] = v            # day[first session of m+1] .. day[ME(m+1)]
                night[f][p + 2:q + 2] = v          # night[second session of m+1] .. night[first session of m+2]
        return night, day

    def _monthly(self, nd) -> tuple[dict, dict]:
        """Neighbour 3: the weight of day[first session of the month] from that segment through night[first
        session of the next month]."""
        night, day = nd
        out_n = {f: np.zeros(self.n) for f in night}
        out_d = {f: np.zeros(self.n) for f in day}
        fs = list(self.fs_pos)
        for idx, a in enumerate(fs):
            b = fs[idx + 1] if idx + 1 < len(fs) else self.n
            for f in day:
                v = day[f][a]
                out_d[f][a:b] = v
                out_n[f][a + 1:b + 1 if b < self.n else self.n] = v
        return out_n, out_d

    def _shares(self) -> dict:
        if self.p.get("weighting", "equal_risk") == "equal_capital":
            return {s["id"]: 1.0 / len(self.sleeves) for s in self.sleeves}
        inv = np.array([1.0 / float(s["vol"]) for s in self.sleeves])
        return {s["id"]: float(x) for s, x in zip(self.sleeves, inv / inv.sum())}

    def _targets(self) -> tuple[pd.DataFrame, pd.DataFrame]:
        tn = pd.DataFrame(0.0, index=self.sess, columns=self.holdable)
        td = pd.DataFrame(0.0, index=self.sess, columns=self.holdable)
        for s in self.sleeves:
            night, day = self.sleeve_w[s["id"]]
            for f in night:
                tn[f] = tn[f].to_numpy() + self.shares[s["id"]] * night[f]
                td[f] = td[f].to_numpy() + self.shares[s["id"]] * day[f]
        return tn, td

    def _start(self) -> pd.Timestamp:
        live = [self.first_live.get(i) for i in MONTHLY_BASE]
        if any(x is None for x in live):
            missing = [i for i, x in zip(MONTHLY_BASE, live) if x is None]
            if not self.strict_world:
                self.d_star = None
                return None
            raise Ambiguous(f"no S*: never live in this world: {missing}")
        self.d_star = int(self.me_pos[max(live)])
        return self.sess[self.d_star + 1]

    def _held(self) -> tuple[pd.DataFrame, pd.DataFrame]:
        band = float(self.p["band"])
        tn, td = self.targets
        T = np.empty((2 * self.n, len(self.holdable)))
        T[0::2], T[1::2] = tn.to_numpy(), td.to_numpy()
        H = np.zeros_like(T)
        s0 = 2 * self.sess.get_loc(self.start) + 1 if self.start is not None else 2 * self.n   # day[S*]
        prev = np.zeros(len(self.holdable))
        for g in range(s0, 2 * self.n):
            diff = np.abs(T[g] - prev)
            near = np.abs(diff - band) <= 1e-12
            if near.any() and self.strict_world:
                raise Ambiguous(f"band: a change of {diff[near]} sits within float noise of the band")
            h = np.where(diff >= band, T[g], prev)
            tot = h.sum()
            if self.strict_world and 0 < abs(tot - 1.0) <= 1e-9 and (h > T[g] + 1e-15).any():
                raise Ambiguous(f"cap: held weights sum to {tot!r}, within float noise of 1")
            if tot > 1.0:
                h = np.where(h > T[g], T[g], h)
            H[g] = h
            prev = h
        return (pd.DataFrame(H[0::2], index=self.sess, columns=self.holdable),
                pd.DataFrame(H[1::2], index=self.sess, columns=self.holdable))

    # -- views
    def decision_of(self, sid: str, me_day) -> dict | None:
        return self.decisions[sid][self.me_j[int(self.sess.get_loc(pd.Timestamp(me_day)))]]


# ------------------------------------------------------------------------------------------------ comparisons
def column(df: pd.DataFrame, f: str, n: int) -> np.ndarray:
    if f in df.columns:
        return df[f].to_numpy(dtype=float)
    return np.zeros(n)


def check_frame(got: pd.DataFrame, want: dict | pd.DataFrame, sess: pd.DatetimeIndex, label: str,
                lo: int = 0, atol: float = 1e-12) -> None:
    """got (a DataFrame indexed by the sessions) equals want ({fund: array} or DataFrame) from position lo on;
    every column of got that want does not name is zero there."""
    assert isinstance(got, pd.DataFrame), f"{label}: not a DataFrame but {type(got).__name__}"
    assert got.index.equals(sess), f"{label}: not indexed by the panel's sessions"
    want = {c: want[c].to_numpy(dtype=float) for c in want.columns} if isinstance(want, pd.DataFrame) else want
    n = len(sess)
    problems = []
    for f, w in want.items():
        g = column(got, f, n)
        bad = np.flatnonzero(~np.isclose(g[lo:], np.asarray(w, dtype=float)[lo:], rtol=0.0, atol=atol)) + lo
        if len(bad):
            problems.append(f"{f}: {len(bad)} differences, first "
                            + ", ".join(f"{sess[i].date()} got {g[i]:.10g} want {w[i]:.10g}" for i in bad[:4]))
    for f in got.columns:
        if f not in want:
            g = got[f].to_numpy(dtype=float)[lo:]
            if np.nan_to_num(np.abs(g), nan=1.0).max(initial=0.0) > atol:
                problems.append(f"{f}: weight where the card gives none")
    assert not problems, f"{label}:\n  " + "\n  ".join(problems[:10])


def segments(night: pd.DataFrame, day: pd.DataFrame) -> pd.DataFrame:
    """night(t0), day(t0), night(t1), ... as rows (MultiIndex session, segment)."""
    idx = pd.MultiIndex.from_product([night.index, ["night", "day"]])
    vals = np.empty((2 * len(night), len(night.columns)))
    vals[0::2], vals[1::2] = night.to_numpy(dtype=float), day[night.columns].to_numpy(dtype=float)
    return pd.DataFrame(vals, index=idx, columns=night.columns)
