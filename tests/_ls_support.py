"""Made-up data and a stub stack for builder B's Stack 2 tests (card H043). PAPER research only: every price here is
invented, so nothing computed from it is evidence about markets.

FakeLSData has the fields of the build contract's LSData (research/drafts/stack-2/BUILD-CONTRACT.md section 1); builder
A's qlab/stocks/ls_data.py is not on this branch. Decision has the contract's fields. StubStack has the contract's
LSStockStack methods (decisions, score_start, betas, held_weights, sleeve_ids) with simple honest scores (each reads
only data up to its decision's close), R5's beta-neutral sizing, R7's netting, band, cap, Rule 201 and no-bar rule,
and R9's stopped trading, so the engine's checks, the runner and the noise test can run end to end. It is not the
card's stack: builder A writes that. `peek` makes it cheat on purpose, for the look-ahead test's tests.
"""
from __future__ import annotations

import copy
import math
from dataclasses import dataclass, fields

import numpy as np
import pandas as pd

from qlab import cal
from qlab.stocks import ls_engine

SECTOR_FUNDS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
FUNDS = ["SPY", "IEF", "HYG", "GLD", "USO", "UUP", *SECTOR_FUNDS]
MONTHLY = ("SP06", "SP11", "SP12", "SP19", "SP27", "SE05", "N1", "N3")


# ====================================================================================================== the data
@dataclass
class FakeLSData:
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

    def copy(self) -> "FakeLSData":
        return copy.deepcopy(self)

    def truncate(self, end_pos: int) -> "FakeLSData":
        e = int(end_pos) + 1
        out = {}
        for f in fields(self):
            v = getattr(self, f.name)
            if f.name == "sessions":
                out[f.name] = v[:e]
            elif f.name == "funds":
                out[f.name] = {s: {c: a[:e].copy() for c, a in d.items()} for s, d in v.items()}
            elif isinstance(v, np.ndarray):
                out[f.name] = v[:e].copy()
            else:
                out[f.name] = copy.deepcopy(v)
        return FakeLSData(**out)


@dataclass
class Decision:
    sleeve: str
    decide: int
    trade: int
    until: int
    choice: np.ndarray
    long: np.ndarray
    short: np.ndarray
    cash: bool


def key_names(K: int, rng: np.random.Generator) -> list[str]:
    """Made-up keys in an order that is not the order of their names, some of them ended spells (TICKER_YYYYMMDD)."""
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    out = set()
    while len(out) < K:
        n = int(rng.integers(1, 5))
        name = "".join(letters[int(i)] for i in rng.integers(0, 26, n))
        if rng.random() < 0.15:
            name += f"_20{int(rng.integers(16, 22))}0{int(rng.integers(1, 10))}15"
        out.add(name)
    return [str(x) for x in rng.permutation(sorted(out))]


def night_from(O, C, split, dividend, spin) -> np.ndarray:
    """The stock panel's night: O[t] / ((C[t-1] - dividend[t] - spin_value[t]) / split[t]) - 1, NaN without prices."""
    out = np.full(O.shape, np.nan)
    with np.errstate(all="ignore"):
        out[1:] = O[1:] / ((C[:-1] - dividend[1:] - spin[1:]) / split[1:]) - 1.0
    return out


def make_data(start: str = "2016-01-04", end: str = "2021-12-31", n_keys: int = 40, seed: int = 0,
              halts: int = 6, stops: bool = True, universe_share: float = 0.9) -> FakeLSData:
    rng = np.random.default_rng(seed)
    sessions = cal.sessions(start, end)
    D, K = len(sessions), int(n_keys)
    keys = key_names(K, rng)
    beta = rng.uniform(0.4, 1.6, K)
    mkt_n, mkt_d = rng.normal(0.0002, 0.004, D), rng.normal(0.0002, 0.008, D)
    n_ret = beta * mkt_n[:, None] + rng.normal(0, 0.006, (D, K))
    d_ret = beta * mkt_d[:, None] + rng.normal(0, 0.011, (D, K))
    split = np.ones((D, K))
    dividend = np.zeros((D, K))
    spin = np.zeros((D, K))
    payers = rng.random(K) < 0.5
    for k in np.flatnonzero(payers):                    # quarterly ex-dates
        first = int(rng.integers(5, 63))
        dividend[first::63, k] = 1.0                    # placeholder: set to 0.5% of the close below
    sk = int(rng.integers(K))
    split[D // 2, sk] = 2.0
    O, C = np.empty((D, K)), np.empty((D, K))
    level = np.full(K, 50.0) * rng.uniform(0.5, 3.0, K)
    for t in range(D):
        if t:
            div = np.where(dividend[t] > 0, 0.005 * level, 0.0)
            dividend[t] = div
            base = (level - div - spin[t]) / split[t]
            O[t] = base * (1.0 + n_ret[t])
        else:
            O[t] = level
        C[t] = O[t] * (1.0 + d_ret[t])
        level = C[t]
    has = np.ones((D, K), dtype=bool)
    for _ in range(int(halts)):                         # halts of one to three sessions
        k, t = int(rng.integers(K)), int(rng.integers(30, D - 10))
        has[t:t + int(rng.integers(1, 4)), k] = False
    ends = {}
    if stops and K >= 4:
        a, b = [int(x) for x in rng.choice(K, 2, replace=False)]
        fail_at = int(D * 0.55)
        C[fail_at - 15:fail_at + 1, a] *= np.linspace(1.0, 0.3, 16)       # a failure: falls by more than half, stops
        O[fail_at - 15:fail_at + 1, a] = C[fail_at - 15:fail_at + 1, a]
        has[fail_at + 1:, a] = False
        has[int(D * 0.7) + 1:, b] = False                                 # a quiet stop (a takeover)
        ends = {a: fail_at, b: int(D * 0.7)}
    for X in (O, C):
        X[~has] = np.nan
    H = np.fmax(O, C) * (1.0 + rng.uniform(0, 0.01, (D, K)))
    L = np.fmin(O, C) * (1.0 - rng.uniform(0, 0.01, (D, K)))
    H[~has] = np.nan
    L[~has] = np.nan
    V = np.where(has, rng.uniform(1e6, 5e6, (D, K)), 0.0)
    night = night_from(O, C, split, dividend, spin)
    day = C / O - 1.0
    night[~has] = np.nan
    day[~has] = np.nan
    # the universe and ranks by month: a random share of the keys with bars that month, ranked at random
    months = sessions.to_period("M")
    U = np.zeros((D, K))
    rank = np.full((D, K), np.nan)
    month_ranks = {}
    allm = pd.period_range(months[0], months[-1] + 1, freq="M")
    for m in allm:
        rows = np.flatnonzero(months == m)
        first_row = int(rows[0]) if len(rows) else D
        alive = [k for k in range(K) if k not in ends or ends[k] >= first_row]     # spells still running
        listed = [k for k in alive if rng.random() < universe_share]
        order = rng.permutation(listed)
        month_ranks[str(m)] = {keys[int(k)]: i + 1 for i, k in enumerate(order)}
        for i, k in enumerate(order):
            if len(rows):
                U[rows, int(k)] = 1.0
                rank[rows, int(k)] = i + 1
    for k, e in ends.items():
        U[e + 1:, k] = 0.0
    sector = np.tile(rng.integers(-1, 9, K), (D, 1))
    funds = {}
    for s in FUNDS:
        r = (1.0 if s == "SPY" else rng.uniform(-0.5, 0.8)) * (mkt_n + mkt_d) + rng.normal(0, 0.006, D)
        funds[s] = {"adj_close": 100.0 * np.cumprod(1.0 + r), "volume": rng.uniform(1e6, 3e6, D)}
    rf = np.clip(0.01 + 0.004 * np.sin(np.arange(D) / 200.0), 0.0, None)
    return FakeLSData(sessions, keys, O, H, L, C, V, night, day, split, dividend, spin, has, U, rank, sector, funds,
                      rf, month_ranks)


def tiny(n: int = 10, keys=("AAA", "BBB"), start: str = "2021-01-04", rf: float = 0.0, price: float = 100.0,
         funds: bool = True) -> FakeLSData:
    """n sessions of a few keys at a flat price, every key with a bar and in the universe, for sums done by hand.
    Change O, C, split, dividend, spin_value or has_bar and call refresh()."""
    sessions = cal.sessions(start, pd.Timestamp(start) + pd.Timedelta(days=3 * n + 10))[:n]
    D, K = len(sessions), len(keys)
    full = np.full((D, K), float(price))
    data = FakeLSData(sessions, list(keys), full.copy(), full.copy(), full.copy(), full.copy(), np.full((D, K), 1e6),
                      np.zeros((D, K)), np.zeros((D, K)), np.ones((D, K)), np.zeros((D, K)), np.zeros((D, K)),
                      np.ones((D, K), dtype=bool), np.ones((D, K)), np.tile(np.arange(1.0, K + 1), (D, 1)),
                      np.zeros((D, K), dtype=int),
                      {"SPY": {"adj_close": np.full(D, 100.0), "volume": np.full(D, 1e6)}} if funds else {},
                      np.full(D, float(rf)), {})
    return refresh(data)


def refresh(data: FakeLSData) -> FakeLSData:
    """night and day from O, C and the corporate actions (the stock panel's formulas); NaN without a bar."""
    has = np.asarray(data.has_bar, dtype=bool)
    for X in (data.O, data.H, data.L, data.C):
        X[~has] = np.nan
    data.V[~has] = 0.0
    data.night = night_from(data.O, data.C, data.split, data.dividend, data.spin_value)
    data.day = data.C / data.O - 1.0
    data.night[~has] = np.nan
    data.day[~has] = np.nan
    return data


# ====================================================================================================== the stub stack
def _month_ends(sessions: pd.DatetimeIndex) -> np.ndarray:
    p = sessions.to_period("M")
    return np.flatnonzero(np.r_[p[1:] != p[:-1], True])


def _week_ends(sessions: pd.DatetimeIndex) -> np.ndarray:
    w = sessions.to_period("W-SUN")
    return np.flatnonzero(np.r_[w[1:] != w[:-1], True])


class StubStack:
    """The contract's LSStockStack methods on made-up data (module docstring)."""
    name = "ls_stock_stack"
    version = "stub"
    defaults = {"sleeves": list(MONTHLY[:3]) + ["N2"], "sleeves_used": None, "beta_sessions": 60,
                "min_choice": 10, "band": 0.0002, "fraction": 5, "sizing": "beta_neutral", "weighting": "equal_capital",
                "legs": None, "twins": None, "stack_noise_test": None, "peek": None, "universe": "top200",
                "shares": None, "history_from": None}

    def __init__(self, **params):
        unknown = set(params) - set(self.defaults)
        if unknown:
            raise ValueError(f"stub: unknown parameters {sorted(unknown)}")
        self.params = {**self.defaults, **params}
        if isinstance(self.params.get("legs"), dict) and self.params["legs"].get("split") == "thirds":
            self.params["fraction"] = 3
        self._cache = {}

    @property
    def sleeve_ids(self) -> list[str]:
        order = ("SP06", "SP11", "SP12", "SP19", "SP27", "SE05", "N1", "N2", "N3")
        used = self.params["sleeves_used"] or self.params["sleeves"]
        return [s for s in order if s in used and s in self.params["sleeves"]]

    # ---------------------------------------------------------------------------------------------- inputs
    def _x(self, data) -> np.ndarray:
        """Daily excess returns of the keys (NaN without bars on both days)."""
        mk = ls_engine.build_market(data)
        r = (1.0 + mk.night_r) * (1.0 + mk.day_r) - 1.0
        ok = np.zeros(r.shape, dtype=bool)
        ok[1:] = data.has_bar[1:] & data.has_bar[:-1]
        return np.where(ok, r - mk.rfn[:, None], np.nan), mk

    def betas(self, data) -> dict:
        x, mk = self._x(data)
        p = np.asarray(data.funds["SPY"]["adj_close"], dtype=float)
        xs = np.full(len(p), np.nan)
        xs[1:] = p[1:] / p[:-1] - 1.0 - mk.rfn[1:]
        if self.params["peek"] == "rf":
            rf = np.asarray(data.rf, dtype=float)
            xs = xs + np.r_[rf[1:], rf[-1]] * 1e-3          # reads tomorrow's T-bill rate: a cheat
        n = int(self.params["beta_sessions"])
        out = {}
        first_bar = np.argmax(np.asarray(data.has_bar, dtype=bool), axis=0)
        for d in self._decision_sessions(data):
            if d < n:
                out[d] = np.full(x.shape[1], np.nan)
                continue
            X, y = xs[d - n + 1:d + 1], x[d - n + 1:d + 1]
            ok = np.isfinite(y) & np.isfinite(X)[:, None]
            cnt = ok.sum(axis=0)
            Xm = np.where(ok, X[:, None], 0.0)
            ym = np.where(ok, y, 0.0)
            with np.errstate(all="ignore"):
                mx, my = Xm.sum(0) / cnt, ym.sum(0) / cnt
                cov = (np.where(ok, (X[:, None] - mx) * (y - my), 0.0)).sum(0)
                var = (np.where(ok, (X[:, None] - mx) ** 2, 0.0)).sum(0)
                b = cov / var
            b = np.maximum(0.1, 0.6 * b + 0.4)
            b[(cnt < math.ceil(2 * n / 3)) | (first_bar > d - n) | ~np.isfinite(b)] = np.nan
            out[d] = b
        return out

    def _decision_sessions(self, data) -> list[int]:
        s = pd.DatetimeIndex(data.sessions)
        out = set(_month_ends(s).tolist())
        if "N2" in self.sleeve_ids:
            out |= set(_week_ends(s).tolist())
        return sorted(out)

    def _score(self, sleeve: str, data, d: int) -> np.ndarray:
        """A made-up honest score at the close of d (higher = more wanted long); NaN where undefined."""
        C = np.asarray(data.C, dtype=float)
        look = {"SP06": 40, "SP11": 15, "SP12": 10, "SP19": 20, "SP27": 5, "SE05": 30, "N1": 25, "N3": 12}[sleeve]
        if d < look:
            return np.full(C.shape[1], np.nan)
        cut = d + 1 if self.params["peek"] == "decisions" else d       # the cheat reads the next close
        cut = min(cut, len(C) - 1)
        with np.errstate(all="ignore"):
            past = C[cut] / C[d - look] - 1.0
        if sleeve in ("SP11", "SP12", "SP19"):
            return -past
        if sleeve == "N3":
            return -np.asarray(data.rank[d], dtype=float)
        return past

    def decisions(self, data, start=None) -> dict:
        """The decisions held in the window from `start` (default S*): until after it, trade inside the data (as
        builder A's LSStockStack.decisions)."""
        full = self._all_decisions(data)
        start = self.score_start(data) if start is None else int(start)
        D = len(data.sessions)
        return {s: [d for d in decs if d.until > start and d.trade <= D - 1] for s, decs in full.items()}

    def _all_decisions(self, data) -> dict:
        key = ("decisions", id(data))
        if key in self._cache and self._cache[key][0] is data:
            return self._cache[key][1]
        sessions = pd.DatetimeIndex(data.sessions)
        D, K = len(sessions), len(data.keys)
        betas = self.betas(data)
        names = np.array(data.keys, dtype=object)
        U = np.asarray(data.U, dtype=float) == 1
        fr = int(self.params["fraction"])
        out = {}
        for s in self.sleeve_ids:
            days = (_week_ends(sessions) if s == "N2" else _month_ends(sessions)).tolist()
            decs, live = [], False
            for i, d in enumerate(days):
                trade = d + 1
                if trade >= D:
                    break
                beta = betas.get(d)
                if s == "N2":
                    funds = data.funds
                    sec = np.asarray(data.sector[d], dtype=int)
                    ok = (U[trade] & (sec >= 0) & np.isfinite(beta)) if beta is not None else np.zeros(K, bool)
                    scores = np.full(K, np.nan)
                    if d >= 10:
                        for j, f in enumerate(SECTOR_FUNDS):
                            p = funds[f]["adj_close"]
                            v = funds[f]["volume"]
                            if v[d - 4:d + 1].mean() >= 1.0 * v[d - 9:d - 4].mean():     # "pressured"
                                scores[sec == j] = -(p[d] / p[d - 5] - 1.0)
                    ok &= np.isfinite(scores)
                else:
                    scores = self._score(s, data, d)
                    ok = U[trade] & np.isfinite(scores) & (np.isfinite(beta) if beta is not None else False)
                choice = np.flatnonzero(ok).astype(np.int64)
                N = len(choice)
                if not live and N >= int(self.params["min_choice"]):
                    live = True
                if not live:
                    continue
                order = sorted(choice.tolist(), key=lambda k: (-scores[k], names[k]))
                if s == "N2":
                    groups = []
                    for g in sorted(set(np.asarray(data.sector[d])[choice].tolist()),
                                    key=lambda g: (-scores[choice][np.asarray(data.sector[d])[choice] == g][0],
                                                   SECTOR_FUNDS[g])):
                        groups.append([k for k in order if data.sector[d][k] == g])
                    if len(groups) >= 2:
                        lg, sh = groups[0], groups[-1]
                    else:
                        lg = sh = []
                    n = 0 if (len(lg) < 2 or len(sh) < 2) else 1
                else:
                    n = math.ceil(N / fr) if N >= int(self.params["min_choice"]) else 0
                    lg, sh = order[:n], order[N - n:] if n else []
                cash = n == 0
                decs.append(Decision(s, d, trade, D, choice,
                                     np.array(sorted(lg) if not cash else [], dtype=np.int64),
                                     np.array(sorted(sh) if not cash else [], dtype=np.int64), cash))
            for a, b in zip(decs[:-1], decs[1:]):
                a.until = b.trade
            out[s] = decs
        self._cache[key] = (data, out)
        return out

    def score_start(self, data) -> int:
        firsts = [decs[0].decide for decs in self._all_decisions(data).values() if decs]
        return max(firsts) + 1

    # ---------------------------------------------------------------------------------------------- R5, R7, R9
    def _weights(self, data, decisions, stops: bool) -> np.ndarray:
        """D x K: each session's netted target at its open (R5's sizing at equal shares, each key's latest beta at or
        before the decision); with stops, R9's zeroing from a stopped stock's ending until each sleeve's next trade."""
        sessions = pd.DatetimeIndex(data.sessions)
        D, K = len(sessions), len(data.keys)
        betas = self.betas(data)
        beta_days = sorted(betas)
        latest = np.full((len(beta_days), K), np.nan)
        for i, d in enumerate(beta_days):
            latest[i] = np.where(np.isfinite(betas[d]), betas[d], latest[i - 1] if i else np.nan)
        where = {d: i for i, d in enumerate(beta_days)}
        sleeves = [s for s in self.sleeve_ids if s in decisions]
        share = 1.0 / max(len(self.sleeve_ids), 1)
        stopped = {}                       # k -> L for every stop
        if stops:
            for L, k, _kind in ls_engine.build_market(data).stops:
                stopped.setdefault(k, []).append(L)
        W = np.zeros((D, K))
        for s in sleeves:
            for dec in decisions[s]:
                if dec.cash or dec.trade >= D:
                    continue
                w = np.zeros(K)
                lg, sh = np.asarray(dec.long, dtype=int), np.asarray(dec.short, dtype=int)
                if len(lg) and len(sh):
                    b = latest[where[dec.decide]] if dec.decide in where else np.full(K, 1.0)
                    bl, bs = np.nanmean(b[lg]), np.nanmean(b[sh])
                    if self.params["sizing"] == "dollar_neutral" or not (np.isfinite(bl) and np.isfinite(bs)):
                        gl = gs = 0.5
                    else:
                        gl, gs = bs / (bl + bs), bl / (bl + bs)
                    w[lg] = gl / len(lg)
                    w[sh] = -gs / len(sh)
                a, z = dec.trade, min(dec.until, D)
                rows = np.arange(a, z)
                w_rows = np.tile(w, (len(rows), 1))
                for k, Ls in stopped.items():
                    for Lk in Ls:
                        if a <= Lk + 1 < z:
                            w_rows[rows >= Lk + 1, k] = 0.0
                W[a:z] += share * w_rows
        if self.params["peek"] == "targets":                 # the cheat: each target leans on the next close
            C = np.nan_to_num(np.asarray(data.C, dtype=float))
            W[:-1, 0] += 1e-9 * C[1:, 0]
        return W

    def targets(self, data, decisions=None) -> np.ndarray:
        """The pre-band signed targets in force at each session's open (no R7 execution, no R9)."""
        return self._weights(data, self.decisions(data) if decisions is None else decisions, stops=False)

    def held_weights(self, data, decisions=None, start=None):
        decisions = self.decisions(data) if decisions is None else decisions
        start = self.score_start(data) if start is None else int(start)
        sessions = pd.DatetimeIndex(data.sessions)
        D, K = len(sessions), len(data.keys)
        has = np.asarray(data.has_bar, dtype=bool)
        mk = ls_engine.build_market(data)
        W = self._weights(data, decisions, stops=True)
        night = np.zeros((D, K))
        day = np.zeros((D, K))
        band = float(self.params["band"])
        C, Lo, Nt = np.asarray(data.C, float), np.asarray(data.L, float), mk.night_r
        stop_at = mk.stop_mask
        for t in range(start, D):
            prev = day[t - 1] if t > start else np.zeros(K)
            Hm = prev.copy()
            if t > start:
                Hm[stop_at[t - 1]] = 0.0                    # a stopped stock's holding ends at its last close
            night[t] = Hm
            T = W[t]
            H = np.where(np.abs(T - Hm) >= band, T, Hm)
            if np.abs(H).sum() > 1.0:
                H = np.where(np.abs(H) > np.abs(T), T, H)
            # Rule 201: (A) yesterday's low 10% below the close before it, (B) tonight's return -10% or worse
            restricted = np.zeros(K, dtype=bool)
            if t >= 2:
                with np.errstate(all="ignore"):
                    a_test = Lo[t - 1] / ((C[t - 2] - data.dividend[t - 1] - data.spin_value[t - 1])
                                          / data.split[t - 1]) - 1.0 <= -0.10
                restricted |= np.where(has[t - 1] & has[t - 2], a_test, False)
            restricted |= has[t] & (Nt[t] <= -0.10)
            floor = np.minimum(Hm, 0.0)
            H = np.where(restricted & (H < floor), floor, H)
            nxt = has[min(t + 1, D - 1)] if self.params["peek"] == "held" else has[t]   # the cheat reads tomorrow
            H = np.where(nxt, H, Hm)
            day[t] = H
        return night, day


def random_decisions(sessions, keys, sleeves=("SP06", "SP11", "SP12", "SP19", "SP27", "SE05", "N1", "N2", "N3"),
                     seed: int = 0, first: int = 251, choice_share: float = 0.9, persistence: float = 0.8,
                     fraction: int = 5, cash_share: float = 0.0, n2_active: float = 0.33, min_choice: int = 10) -> dict:
    """Made-up decisions in the card's shape, without any data: monthly sleeves decide at month-ends and N2 at
    week-ends from session `first` on; each choice set is a random share of the keys (most of them staying from one
    decision to the next), legs are the top and bottom fifths of a persistent random score, N2 is in cash in most
    weeks and otherwise holds whole made-up sectors. For the twin generator's tests and timings."""
    rng = np.random.default_rng(seed)
    sessions = pd.DatetimeIndex(sessions)
    D, K = len(sessions), len(keys)
    names = np.array(keys, dtype=object)
    sector = rng.integers(0, 9, K)
    out = {}
    for s in sleeves:
        days = [d for d in (_week_ends(sessions) if s == "N2" else _month_ends(sessions)).tolist() if d >= first]
        score = rng.normal(size=K)
        member = rng.random(K) < choice_share
        decs = []
        for d in days:
            if d + 1 >= D:
                break
            score = persistence * score + np.sqrt(1 - persistence ** 2) * rng.normal(size=K)
            flip = rng.random(K) < 0.05
            member = np.where(flip, ~member, member)
            choice = np.flatnonzero(member).astype(np.int64)
            cash = rng.random() < (1 - n2_active if s == "N2" else cash_share)
            lg = sh = np.zeros(0, dtype=np.int64)
            if not cash and len(choice) >= min_choice:
                if s == "N2":
                    secs = rng.choice(9, 2, replace=False)
                    lg = choice[sector[choice] == secs[0]]
                    sh = choice[sector[choice] == secs[1]]
                    cash = not (len(lg) and len(sh))
                else:
                    order = sorted(choice.tolist(), key=lambda k: (-score[k], names[k]))
                    n = math.ceil(len(choice) / fraction)
                    lg, sh = np.array(sorted(order[:n])), np.array(sorted(order[-n:]))
            if cash:
                lg = sh = np.zeros(0, dtype=np.int64)
            decs.append(Decision(s, d, d + 1, D, choice, lg.astype(np.int64), sh.astype(np.int64), bool(cash)))
        for a, b in zip(decs[:-1], decs[1:]):
            a.until = b.trade
        out[s] = decs
    return out


def card_meta(first: str, **over) -> dict:
    """A temporary long-short card's header for the runner's tests (never H043)."""
    meta = {"id": "H951", "title": "a made-up long-short stock stack", "family": "forecast_combination",
            "status": "CARD", "novelty": "none", "engine": "stocks_ls", "strategy": "ls_stock_stack",
            "universe": "top200", "params": {"sleeves": ["SP06", "SP11", "SP19", "N2"],
                                             "twins": {"kind": "spell_preserving_swap", "n": 6, "seed": [43, 0]},
                                             "stack_noise_test": {"chance_stacks": 3, "twins_each": 4,
                                                                  "seeds": {"stacks": [43, 1], "twins": [43, 2]},
                                                                  "max_pass_share": 0.05}},
            "null": "custom", "t_hurdle": 3.0, "gates": "v2", "benchmarks": ["SPY"],
            "post_publication_from": first, "scored_pre_lockbox": [first, "2021-12-31"],
            "replication_universe": "ranks201-400",
            "neighbors": [{"label": "terciles", "params": {"legs": {"split": "thirds"}}},
                          {"label": "dollar-neutral", "params": {"sizing": "dollar_neutral"}},
                          {"label": "fewer sleeves", "params": {"sleeves_used": ["SP06", "SP11"]}}]}
    meta.update(over)
    return meta

