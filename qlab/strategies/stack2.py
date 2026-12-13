"""Stack 2 (card H043): a fixed long-short, beta-neutral stack of nine stock sleeves on the monthly top 200.
PAPER research only. No bot uses this class; nothing here sends an order or computes a return of the stack.

Written to the letter of research/hypotheses/H043-long-short-stock-stack.md (rules R1 to R9, the four neighbours,
"Choices made in writing this card") and the build contract research/drafts/stack-2/BUILD-CONTRACT.md (section 2).
research/CONVENTIONS-STOCKS.md and research/CONVENTIONS.md apply where the card is silent. The readings this build
had to make are listed in research/drafts/stack-2/BUILD-A-NOTES.md.

The layers:
  data (qlab.stocks.ls_data.LSData) -> derived series (total-return index, daily excess returns, fund returns,
      betas at every decision session; _Derived, cached on the LSData object)
  -> each sleeve's Decision at each decision session: choice set, legs, cash (R4, R6; decisions())
  -> each decision's sized weights at gross 1 (R5: beta-neutral, or dollar-neutral for neighbour 3)
  -> the netted target T_k = sum over sleeves of share x weight (R7)
  -> held weights after the band, the cap, Rule 201 and days without a bar (R7), and stopped trading (R9)
     (held_weights(): the (night, day) weights the long-short engine runs).

Timing (R3): a decision is made after the close of its session `decide` and trades at the opening auction of
`trade` = decide + 1; it holds day[trade] through night[until] where `until` is the sleeve's next trade. Held weights
change only at day segments, except that a stopped stock's holding ends at the close of its last day with a bar (R9),
so the night after that close holds nothing.

Registration: LSStockStack is added to incubator.REGISTRY at the bottom of this file; slate4 imports this module at
its bottom (incubator -> slate2 -> slate3 -> slate4 -> stack1, stack2), so any module can be imported first.
"""
from __future__ import annotations

import copy
import dataclasses
import math
import weakref
from dataclasses import dataclass
from fractions import Fraction

import numpy as np
import pandas as pd

from .. import cal
from ..stocks import ls_data as _ld
from . import incubator as _inc
from .base import Strategy

CARD_ID = "H043"
SLEEVES = ("SP06", "SP11", "SP12", "SP19", "SP27", "SE05", "N1", "N2", "N3")      # R6's order
WEEKLY = ("N2",)
SECTOR_FUNDS = _ld.SECTOR_FUNDS
EPS = 1e-12             # float tolerance at the card's thresholds (band, Rule 201, pressure): a value on one counts
COND_MAX = 1e12         # a regression this ill-conditioned is undefined (never on the stored data: at most 5.3e5)
STOP_SESSIONS = 5       # R9 / conventions 4: no daily bar on this many sessions in a row: the stock stopped trading
TRADING_DAYS = 252
RISK_MIN_SESSIONS = 63  # neighbour 1: held sessions needed for a sleeve's volatility
RANK_ABSENT = 201       # N3: a key not on month m-2's list counts as rank 201

# The card's baseline params (H043 front matter), as the YAML loads them. tests/test_stack2_build.py checks that they
# equal the committed card's.
CARD_PARAMS = {
    "universe": "top200",
    "history_from": "2016-01-04",
    "weighting": "equal_capital",
    "shares": {s: "1/9" for s in SLEEVES},
    "legs": {"split": "fifths", "size": "ceil(N/5) a side", "min_choice_set": 50, "ties": "key",
             "weights": "equal_within_leg"},
    "sizing": "beta_neutral",
    "beta": {"sessions": 252, "min_sessions": 168, "market": "SPY",
             "regression": "OLS of daily excess returns, with intercept", "shrink": "0.6 x OLS + 0.4", "floor": 0.1},
    "band": 0.0002,
    "cap": "if gross > 1 after the band, held = target for every key with |held| > |target|",
    "costs": {
        "trade_per_side": "max(0.15 bp, rest half-spread for the key's year or the nearest sampled year, the earlier "
                          "on a tie) + 0.35 bp (conventions 1.4)",
        "spread_table": "data/reference/sp500/half_spread_bps_stocks.json cut to years up to 2021 "
                        "(half_spread_bps_stocks.to2021.json)",
        "open_rule": "rest_like_close",
        "no_measured_value": "half a cent over the open price, as the half-spread",
        "borrow_fee_annual": 0.01,
        "short_proceeds_interest": "none",
        "accrual": "calendar days / 360, in night segments",
        "sec_rule_201": 0.1,
        "easy_to_borrow": "all",
        "g4": {"trading": 2.0, "borrow_fee": 2.0, "bill_charge": 1.0},
    },
    "sleeves": [
        {"id": "SP06", "label": "frog in the pan", "rule": "frog_in_the_pan", "rebalance": "monthly",
         "past_return": "sessions d-252 to d-21", "min_formation_returns": 154,
         "first_stage": "min(2 x leg, floor(N/2)) by past return",
         "legs": "lowest information discreteness within each first stage"},
        {"id": "SP11", "label": "industry-adjusted one-month reversal", "rule": "sector_adjusted_reversal",
         "rebalance": "monthly", "window": "calendar_month", "sector": "panel_sector_on_decision_session",
         "long": "lowest return against the sector fund"},
        {"id": "SP12", "label": "residual reversal", "rule": "residual_reversal", "rebalance": "monthly",
         "regression_sessions": 252, "regressors": ["SPY", "sector_fund"], "residual_window": "calendar_month",
         "scale": "window residual sd x sqrt(n)", "long": "lowest scaled residual"},
        {"id": "SP19", "label": "low total volatility", "rule": "low_total_volatility", "rebalance": "monthly",
         "window": "calendar_month", "long": "lowest daily standard deviation"},
        {"id": "SP27", "label": "high-volume return premium", "rule": "volume_shock", "rebalance": "monthly",
         "formation_sessions": 5, "reference_sessions": 245, "volume": "split_adjusted_shares",
         "long": "highest shock"},
        {"id": "SE05", "label": "dividend month", "rule": "dividend_month_excess_yield", "rebalance": "monthly",
         "lag_months": [3, 6, 9, 12], "trailing_months": 12,
         "long": "highest (predicted dividend - trailing dividends / 12) / price"},
        {"id": "N1", "label": "cross-asset catch-up", "rule": "cross_asset_catch_up", "rebalance": "monthly",
         "regression_sessions": 252, "regressors": ["SPY", "IEF", "HYG", "GLD", "USO", "UUP"],
         "scored_funds": ["IEF", "HYG", "GLD", "USO", "UUP"], "long": "highest predicted catch-up"},
        {"id": "N2", "label": "sector-ETF flow reversal", "rule": "sector_flow_reversal", "rebalance": "weekly",
         "funds": list(SECTOR_FUNDS), "volume_weeks": 26, "pressure": 1.25, "min_side": 10, "hold_weeks": 1},
        {"id": "N3", "label": "attention fade", "rule": "rank_climb_fade", "rebalance": "monthly",
         "rank_change": "rank(m-2), or 201 if not on that month's list, minus rank(m+1)",
         "long": "biggest fall in rank", "short": "biggest climb in rank"},
    ],
    "twins": {"kind": "spell_preserving_swap", "n": 200, "seed": [43, 0]},
    "stack_noise_test": {"chance_stacks": 200, "twins_each": 200, "seeds": {"stacks": [43, 1], "twins": [43, 2]},
                         "max_pass_share": 0.05},
}
LEG_SPLITS = {"fifths": 5, "thirds": 3}


def _bad(msg: str):
    raise ValueError(f"ls_stock_stack: {msg}")


class NotLiveError(ValueError):
    """A sleeve of the stack never becomes live on this data, so D* and S* do not exist (card R2)."""


# ====================================================================================================== decisions
@dataclass
class Decision:
    sleeve: str                 # "SP06", ..., "N3"
    decide: int                 # session index of the close the decision is made after
    trade: int                  # session index of the opening auction where it takes effect
    until: int                  # session index of the next trade of the same sleeve (exclusive), or D
    choice: np.ndarray          # int key indices of the choice set, sorted ascending
    long: np.ndarray            # int key indices of the long leg, sorted
    short: np.ndarray           # int key indices of the short leg, sorted
    cash: bool                  # True when the sleeve is in T-bills for this holding period


_EMPTY = np.zeros(0, dtype=np.int64)
_EMPTY.flags.writeable = False


def _frozen(a: np.ndarray) -> np.ndarray:
    a = np.asarray(a, dtype=np.int64)
    a.flags.writeable = False
    return a


def _ix(a) -> np.ndarray:
    return np.asarray(a, dtype=np.int64).reshape(-1)


# ====================================================================================================== derived data
class _Derived:
    """What the rules read, derived once from an LSData (card R1). Cached on the LSData object; see ls_data's note."""

    def __init__(self, data: _ld.LSData):
        data.validate()
        self._data = weakref.ref(data)
        self.keys = [str(k) for k in data.keys]
        self.month_ranks = data.month_ranks
        D, K = data.D, data.K
        self.D, self.K = D, K
        sess = pd.DatetimeIndex(data.sessions)
        self.sessions = sess
        self.cache: dict = {}
        if D == 0:
            _bad("the data holds no session")
        # ---------------------------------------------------------------- calendar (XNYS; R1)
        full = cal.sessions(sess[0] - pd.Timedelta(days=14), sess[-1] + pd.Timedelta(days=14))
        pos = full.get_indexer(sess)
        if (pos < 0).any() or (np.diff(pos) != 1).any():
            _bad("LSData.sessions must be consecutive XNYS sessions")
        nxt, prv = full[pos + 1], full[pos - 1]
        self.month = (sess.year * 12 + sess.month - 1).to_numpy(dtype=np.int64)
        self.week = _week_id(sess)
        self.is_me = (nxt.year * 12 + nxt.month - 1).to_numpy(dtype=np.int64) != self.month
        self.is_we = _week_id(nxt) != self.week
        self.me_idx = np.flatnonzero(self.is_me)
        self.we_idx = np.flatnonzero(self.is_we)
        first_month_full = (prv[0].year * 12 + prv[0].month - 1) != self.month[0]
        first_week_full = _week_id(prv[:1])[0] != self.week[0]
        self.first_full_month = int(self.month[0] if first_month_full else self.month[0] + 1)
        self.first_full_week = int(self.week[0] if first_week_full else self.week[0] + 1)
        span = cal.sessions(sess[0].replace(day=1), sess[-1] + pd.offsets.MonthEnd(0))
        mm = (span.year * 12 + span.month - 1).to_numpy(dtype=np.int64)
        months, counts = np.unique(mm, return_counts=True)
        self.month_sessions = dict(zip(months.tolist(), counts.tolist()))   # |M(m)| on the calendar
        self.month_first = {}                                                # FS(m) index, months fully in the data
        for m in np.unique(self.month):
            if m >= self.first_full_month:
                self.month_first[int(m)] = int(np.flatnonzero(self.month == m)[0])
        days = np.diff(sess.values).astype("timedelta64[D]").astype(float)
        rf = np.asarray(data.rf, dtype=float)
        self.rfn = np.zeros(D)
        self.rfn[1:] = rf[:-1] * days / 360.0          # rfn(s) = rf(s-1) x c(s) / 360, as the engine credits
        # ---------------------------------------------------------------- stocks
        O, C = np.asarray(data.O, dtype=float), np.asarray(data.C, dtype=float)
        self.O, self.C = O, C
        self.Lo = np.asarray(data.L, dtype=float)
        self.V = np.asarray(data.V, dtype=float)
        split = np.asarray(data.split, dtype=float)
        self.split = np.where(np.isfinite(split), split, 1.0)         # NaN only on a trailing blank session
        self.div = np.nan_to_num(np.asarray(data.dividend, dtype=float), nan=0.0)
        self.spin = np.nan_to_num(np.asarray(data.spin_value, dtype=float), nan=0.0)
        self.has = np.asarray(data.has_bar, dtype=bool)
        self.blank_last = data.has_blank_last()                        # contract addition A2
        self.has_all = self.has.all(axis=1)
        self.U = np.asarray(data.U) > 0
        self.sector = np.asarray(data.sector).astype(np.int64)
        with np.errstate(all="ignore"):
            self.valued = self.has & np.isfinite(O) & (O > 0) & np.isfinite(C) & (C > 0)
        self.first_bar = np.where(self.has.any(axis=0), self.has.argmax(axis=0), D)
        order = sorted(range(K), key=lambda k: str(data.keys[k]))
        self.key_rank = np.empty(K, dtype=np.int64)
        self.key_rank[order] = np.arange(K)
        self.base = _previous_base(C, self.div, self.spin, self.split, self.valued)   # last close, on s's basis
        with np.errstate(all="ignore"):
            nb = O / self.base - 1.0                                                     # the night into s
            nb[~(self.valued & np.isfinite(self.base) & (self.base > 0))] = np.nan
            dy = C / O - 1.0
        dy[~self.valued] = np.nan
        self.nb, self.dy = nb, dy
        G = np.where(np.isfinite(nb), (1.0 + nb) * (1.0 + dy), 1.0 + dy)                  # first bar: no night
        G = np.where(self.valued, G, 1.0)
        self.TR = np.where(self.valued, np.cumprod(G, axis=0), np.nan)                  # R1's TR_k
        r = np.full((D, K), np.nan)
        both = self.valued[1:] & self.valued[:-1]
        r[1:][both] = G[1:][both] - 1.0                                                  # r_k(s): a bar on s-1 and s
        self.r = r
        self.x = r - self.rfn[:, None]
        self.x[0] = np.nan
        with np.errstate(all="ignore"):
            self.cum_split = np.cumprod(self.split, axis=0)
        # ---------------------------------------------------------------- funds
        self.P, self.fx, self.fV = {}, {}, {}
        for sym, f in data.funds.items():
            p = np.asarray(f["adj_close"], dtype=float)
            p = np.where(np.isfinite(p) & (p > 0), p, np.nan)
            self.P[sym] = p
            fr = np.full(D, np.nan)
            fr[1:] = p[1:] / p[:-1] - 1.0
            self.fx[sym] = fr - self.rfn
            self.fV[sym] = np.asarray(f["volume"], dtype=float)
        # ---------------------------------------------------------------- the decision sessions and their betas
        self.beta_sessions = np.union1d(self.me_idx, self.we_idx)

    # -------------------------------------------------------------------------- helpers
    @property
    def data(self):
        return self._data()

    def fund(self, sym: str) -> np.ndarray:
        if sym not in self.P:
            _bad(f"the data has no fund series {sym!r}")
        return self.P[sym]

    def prev_me(self, d: int) -> int | None:
        i = int(np.searchsorted(self.me_idx, d)) - 1
        return int(self.me_idx[i]) if i >= 0 else None

    def prev_we(self, d: int) -> int | None:
        i = int(np.searchsorted(self.we_idx, d)) - 1
        return int(self.we_idx[i]) if i >= 0 else None

    def RF(self, a: int, b: int) -> float:
        """H042's R1 cash over (a, b]: the product of (1 + rf(t-1) x c(t) / 360) over a < t <= b, minus 1."""
        return float(np.prod(1.0 + self.rfn[a + 1:b + 1]) - 1.0)

    def month_rows(self, d: int) -> np.ndarray:
        """M(m) for the month of d: the sessions s with ME(m-1) < s <= d in the data."""
        m = self.month[d]
        lo = int(np.searchsorted(self.month, m))
        return np.arange(lo, d + 1)


def _week_id(days) -> np.ndarray:
    """Monday-to-Sunday weeks: the number of the week's Monday, in days since 1970 divided by 7."""
    d = pd.DatetimeIndex(days)
    monday = d.normalize() - pd.to_timedelta(d.weekday, unit="D")
    return (monday.values.astype("datetime64[D]").astype(np.int64) + 3) // 7


def _sd1(a: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Column-wise sample standard deviation (n - 1) of the finite values of a, and their count; NaN below 2."""
    ok = np.isfinite(a)
    n = ok.sum(axis=0)
    x = np.where(ok, a, 0.0)
    with np.errstate(all="ignore"):
        mean = x.sum(axis=0) / n
        dev = np.where(ok, a - mean, 0.0)
        sd = np.sqrt((dev * dev).sum(axis=0) / (n - 1))
    return np.where(n >= 2, sd, np.nan), n


def _previous_base(C, div, spin, split, valued) -> np.ndarray:
    """D x K: for a session s with a bar, the last close before s put on s's share basis through the corporate actions
    in between, ((close - dividend - spin_value) / split, day by day), as the panel's night and the engine's gap rule
    (conventions 1.2, E2). NaN where there is no earlier close, and on sessions without a bar."""
    D, K = C.shape
    out = np.full((D, K), np.nan)
    if D < 2:
        return out
    with np.errstate(all="ignore"):
        out[1:] = np.where(valued[:-1], (C[:-1] - div[1:] - spin[1:]) / split[1:], np.nan)
    gap = np.zeros((D, K), dtype=bool)
    gap[1:] = valued[1:] & ~valued[:-1]
    for s, k in zip(*np.nonzero(gap)):
        earlier = np.flatnonzero(valued[:s, k])
        if not len(earlier):
            continue
        p = int(earlier[-1])
        base = C[p, k]
        for j in range(p + 1, s + 1):
            base = (base - div[j, k] - spin[j, k]) / split[j, k]
        out[s, k] = base
    out[~valued] = np.nan
    return out


def _derived(data: _ld.LSData) -> _Derived:
    dv = data.__dict__.get("_ls_derived")
    if dv is None or dv.data is not data:          # a shallow copy carries the dict: derive afresh
        dv = _Derived(data)
        data.__dict__["_ls_derived"] = dv
    return dv


# ====================================================================================================== R5: betas
def _beta_at(dv: _Derived, d: int, sessions: int, min_sessions: int, a: float, b: float, floor: float) -> np.ndarray:
    """R5 at decision session d: beta_k = max(floor, a x OLS slope + b), the OLS slope of x_k on x_SPY with an intercept
    over the sessions of W(d) where both are finite; NaN unless the key's first bar is on or before d - sessions and at
    least min_sessions of the window are usable (R1's window rule)."""
    out = np.full(dv.K, np.nan)
    lo = d - sessions + 1
    if lo - 1 < 0:
        return out
    xm = dv.fx["SPY"][lo:d + 1] if "SPY" in dv.fx else None
    if xm is None:
        _bad("the data has no SPY series (R5's market)")
    Y = dv.x[lo:d + 1]
    M = np.isfinite(Y) & np.isfinite(xm)[:, None]
    n = M.sum(axis=0)
    qual = (dv.first_bar <= d - sessions) & (n >= min_sessions)
    if not qual.any():
        return out
    Mq = M[:, qual]
    Yq = np.where(Mq, Y[:, qual], 0.0)
    nq = n[qual].astype(float)
    xmq = np.where(Mq, xm[:, None], 0.0)
    mx = xmq.sum(axis=0) / nq
    my = Yq.sum(axis=0) / nq
    dx = np.where(Mq, xm[:, None] - mx, 0.0)
    dy = np.where(Mq, Y[:, qual] - my, 0.0)
    sxx = (dx * dx).sum(axis=0)
    sxy = (dx * dy).sum(axis=0)
    with np.errstate(all="ignore"):
        slope = np.where(sxx > 0, sxy / sxx, np.nan)
    beta = np.maximum(floor, a * slope + b)
    beta[~np.isfinite(slope)] = np.nan
    out[qual] = beta
    return out


def _ols_batch(Z: np.ndarray, Y: np.ndarray, M: np.ndarray) -> np.ndarray:
    """For each column k of Y: the OLS coefficients of Y[:, k] on the columns of Z (the caller includes the intercept)
    over the rows where M[:, k]. Returns (K, p); NaN for a key whose normal matrix is singular or nearly so."""
    n, p = Z.shape
    K = Y.shape[1]
    out = np.full((K, p), np.nan)
    if K == 0:
        return out
    Zf = np.where(np.isfinite(Z), Z, 0.0)
    Mf = M.astype(float)
    Yf = np.where(M, Y, 0.0)
    XtX = ((Zf[:, :, None] * Zf[:, None, :]).reshape(n, p * p).T @ Mf).T.reshape(K, p, p)
    Xty = (Zf.T @ Yf).T
    with np.errstate(all="ignore"):
        cond = np.linalg.cond(XtX)
    ok = np.isfinite(cond) & (cond < COND_MAX)
    if ok.any():
        out[ok] = np.linalg.solve(XtX[ok], Xty[ok][..., None])[..., 0]
    return out


# ====================================================================================================== R6: the sleeves
def _window_ok(dv: _Derived, d: int, sessions: int) -> tuple[int, np.ndarray] | None:
    lo = d - sessions + 1
    if lo - 1 < 0:
        return None
    return lo, dv.first_bar <= d - sessions


def _sp06_inputs(dv: _Derived, d: int, min_returns: int) -> tuple[np.ndarray, np.ndarray]:
    """SP06: PRET_k = TR(d-21) / TR(d-252) - 1 and ID_k = sign(PRET) x (n- - n+) / n over the formation days d-251 to
    d-21 (n the finite returns, at least min_returns). NaN where undefined."""
    K = dv.K
    if d - 252 < 0:
        return np.full(K, np.nan), np.full(K, np.nan)
    pret = dv.TR[d - 21] / dv.TR[d - 252] - 1.0
    rr = dv.r[d - 251:d - 20]
    n = np.isfinite(rr).sum(axis=0)
    npos = (rr > 0).sum(axis=0)
    nneg = (rr < 0).sum(axis=0)
    ok = np.isfinite(pret) & (n >= min_returns)
    with np.errstate(all="ignore"):
        idisc = np.sign(pret) * (nneg - npos) / n + 0.0
    pret = np.where(ok, pret, np.nan)
    idisc = np.where(ok, idisc, np.nan)
    return pret, idisc


def _sp11_score(dv: _Derived, d: int) -> np.ndarray:
    """SP11: -(R_k(ME(m-1), d) - R_j(ME(m-1), d)), j the key's sector fund on d; NaN without a sector or a price."""
    out = np.full(dv.K, np.nan)
    a = dv.prev_me(d)
    if a is None:
        return out
    rk = dv.TR[d] / dv.TR[a] - 1.0
    sec = dv.sector[d]
    for j, sym in enumerate(SECTOR_FUNDS):
        cols = np.flatnonzero(sec == j)
        if not len(cols):
            continue
        p = dv.fund(sym)
        rj = p[d] / p[a] - 1.0
        if np.isfinite(rj):
            out[cols] = -(rk[cols] - rj)
    return out + 0.0


def _sp12_score(dv: _Derived, d: int, sessions: int, min_sessions: int) -> np.ndarray:
    """SP12: z_k = E_k / (sigma_k x sqrt(n_M)) from the OLS of x_k on x_SPY and x_j (j its sector fund on d) over W(d);
    E_k the sum of the residuals over M(m) (at least two thirds of M(m), rounded up), sigma_k their sample standard
    deviation over the window. Score -z_k."""
    out = np.full(dv.K, np.nan)
    w = _window_ok(dv, d, sessions)
    if w is None:
        return out
    lo, first_ok = w
    month = dv.month_rows(d)
    need = math.ceil(2 * dv.month_sessions[int(dv.month[d])] / 3)
    rows_m = month - lo                                   # M(m) inside the window (it ends at d)
    rows_m = rows_m[rows_m >= 0]
    xm = dv.fx["SPY"][lo:d + 1]
    sec = dv.sector[d]
    for j, sym in enumerate(SECTOR_FUNDS):
        cols = np.flatnonzero((sec == j) & first_ok)
        if not len(cols):
            continue
        xj = dv.fx[sym][lo:d + 1] if sym in dv.fx else np.full(d + 1 - lo, np.nan)
        Y = dv.x[lo:d + 1][:, cols]
        M = np.isfinite(Y) & (np.isfinite(xm) & np.isfinite(xj))[:, None]
        n = M.sum(axis=0)
        Z = np.column_stack([np.ones(d + 1 - lo), xm, xj])
        coef = _ols_batch(Z, Y, M)
        with np.errstate(all="ignore"):
            fit = np.where(np.isfinite(Z), Z, 0.0) @ np.nan_to_num(coef).T
            e = np.where(M, Y - fit, np.nan)
            sigma, _ = _sd1(e)
            em = e[rows_m]
            nM = np.isfinite(em).sum(axis=0)
            E = np.where(np.isfinite(em), em, 0.0).sum(axis=0)
            z = E / (sigma * np.sqrt(nM))
        ok = (n >= min_sessions) & np.isfinite(coef).all(axis=1) & (sigma > 0) & (nM >= need) & np.isfinite(z)
        out[cols[ok]] = -z[ok]
    return out + 0.0


def _sp19_score(dv: _Derived, d: int) -> np.ndarray:
    """SP19: -sd_k, the sample standard deviation of r_k over M(m) (at least two thirds of M(m) finite, rounded up)."""
    rows = dv.month_rows(d)
    need = max(2, math.ceil(2 * dv.month_sessions[int(dv.month[d])] / 3))
    sd, n = _sd1(dv.r[rows])
    return np.where((n >= need) & np.isfinite(sd), -sd, np.nan) + 0.0


def _sp27_score(dv: _Derived, d: int, formation: int, reference: int) -> np.ndarray:
    """SP27: shock_k = the mean of V° over the 5 formation sessions d-4..d / its mean over the 245 reference sessions
    d-249..d-5, V° on d's share basis; needs the first bar on or before d-249, bars on 4 of the 5 and 164 of the
    245."""
    K = dv.K
    span = formation + reference
    lo = d - span + 1
    if lo < 0:
        return np.full(K, np.nan)
    rows = np.arange(lo, d + 1)
    bar = dv.has[rows] & np.isfinite(dv.V[rows])
    with np.errstate(all="ignore"):
        vd = np.where(bar, dv.V[rows] * (dv.cum_split[d] / dv.cum_split[rows]), 0.0)
    f_bar, r_bar = bar[reference:], bar[:reference]
    nf, nr = f_bar.sum(axis=0), r_bar.sum(axis=0)
    need_f, need_r = math.ceil(2 * formation / 3), math.ceil(2 * reference / 3)      # 4 of 5, 164 of 245
    with np.errstate(all="ignore"):
        mf = vd[reference:].sum(axis=0) / nf
        mr = vd[:reference].sum(axis=0) / nr
        shock = mf / mr
    ok = (dv.first_bar <= lo) & (nf >= need_f) & (nr >= need_r) & (mr > 0) & np.isfinite(shock)
    return np.where(ok, shock, np.nan) + 0.0


def _se05_score(dv: _Derived, d: int, lags: tuple, trailing: int) -> np.ndarray:
    """SE05: (1[predicted] x D_pred - D12 / 12) / C[d]: predicted to pay in m+1 if it had an ex-date in month m+1-lag
    for a lag in `lags` (D_pred the latest such amount), D12 the sum over months m-11..m, amounts on d's share basis.
    Needs the first bar on or before FS(m-11) and a bar at d."""
    out = np.full(dv.K, np.nan)
    m = int(dv.month[d])
    m_first = m - (trailing - 1)
    fs = dv.month_first.get(m_first)
    if fs is None:
        return out
    lo = fs
    rows = np.arange(lo, d + 1)
    months = dv.month[rows]
    div = dv.div[rows]
    ex = div > 0
    with np.errstate(all="ignore"):
        amount = np.where(ex, div * (dv.cum_split[rows] / dv.cum_split[d]), 0.0)   # D°(e) on d's basis
    d12 = amount.sum(axis=0)
    pred_months = np.array([m + 1 - lag for lag in lags])
    in_pred = np.isin(months, pred_months)[:, None] & ex
    has_pred = in_pred.any(axis=0)
    last = np.where(in_pred, np.arange(len(rows))[:, None], -1).max(axis=0)
    d_pred = np.where(has_pred, amount[np.maximum(last, 0), np.arange(dv.K)], 0.0)
    with np.errstate(all="ignore"):
        score = (np.where(has_pred, d_pred, 0.0) - d12 / trailing) / dv.C[d]
    ok = (dv.first_bar <= fs) & dv.valued[d] & np.isfinite(score)
    out[ok] = score[ok]
    return out + 0.0


def _n1_score(dv: _Derived, d: int, sessions: int, min_sessions: int, regressors: tuple, scored: tuple) -> np.ndarray:
    """N1: the sum over the scored funds f of b_k,f x XR_f(ME(m-1), d), b from the joint OLS of x_k on the regressors'
    x_f with an intercept over W(d) (the window rule of R1)."""
    out = np.full(dv.K, np.nan)
    w = _window_ok(dv, d, sessions)
    a = dv.prev_me(d)
    if w is None or a is None:
        return out
    lo, first_ok = w
    xr = []
    for sym in scored:
        p = dv.fund(sym)
        xr.append(p[d] / p[a] - 1.0 - dv.RF(a, d))
    xr = np.array(xr)
    if not np.isfinite(xr).all():
        return out
    Zf = np.column_stack([dv.fx[s][lo:d + 1] if s in dv.fx else np.full(d + 1 - lo, np.nan) for s in regressors])
    Z = np.column_stack([np.ones(d + 1 - lo), Zf])
    cols = np.flatnonzero(first_ok)
    if not len(cols):
        return out
    Y = dv.x[lo:d + 1][:, cols]
    M = np.isfinite(Y) & np.isfinite(Zf).all(axis=1)[:, None]
    n = M.sum(axis=0)
    coef = _ols_batch(Z, Y, M)
    where = [1 + list(regressors).index(s) for s in scored]
    score = coef[:, where] @ xr
    ok = (n >= min_sessions) & np.isfinite(score)
    out[cols[ok]] = score[ok]
    return out + 0.0


def _n2_inputs(dv: _Derived, d: int, weeks: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """N2 at d = WE(w), for the nine sector funds: VS_j (the mean daily volume of week w over that of the 26 calendar
    weeks w-26..w-1), RR_j = R_j(WE(w-1), d) - R_SPY(WE(w-1), d), and whether both are defined."""
    J = len(SECTOR_FUNDS)
    vs, rr = np.full(J, np.nan), np.full(J, np.nan)
    w = int(dv.week[d])
    a = dv.prev_we(d)
    if a is None or w - weeks < dv.first_full_week:
        return vs, rr, np.zeros(J, dtype=bool)
    this = np.flatnonzero((dv.week == w) & (np.arange(dv.D) <= d))
    ref = np.flatnonzero((dv.week >= w - weeks) & (dv.week <= w - 1))
    spy = dv.fund("SPY")
    r_spy = spy[d] / spy[a] - 1.0
    for j, sym in enumerate(SECTOR_FUNDS):
        if sym not in dv.P:
            continue
        v = dv.fV[sym]
        vt, vr = v[this], v[ref]
        vt, vr = vt[np.isfinite(vt)], vr[np.isfinite(vr)]
        if len(vt) and len(vr) and vr.mean() > 0:
            vs[j] = vt.mean() / vr.mean()
        p = dv.P[sym]
        rr[j] = (p[d] / p[a] - 1.0) - r_spy
    return vs, rr, np.isfinite(vs) & np.isfinite(rr)


def _n3_score(dv: _Derived, d: int) -> np.ndarray:
    """N3: -Delta_k, Delta_k = rank_k(m-2) (201 if not on that list) - rank_k(m+1); NaN without both lists."""
    out = np.full(dv.K, np.nan)
    m = int(dv.month[d])
    ranks = dv.month_ranks
    before, after = _month_label(m - 2), _month_label(m + 1)
    if before not in ranks or after not in ranks:
        return out
    rb, ra = ranks[before], ranks[after]
    for k, key in enumerate(dv.keys):
        if key in ra:
            out[k] = -(float(rb.get(key, RANK_ABSENT)) - float(ra[key]))
    return out + 0.0


def _month_label(m: int) -> str:
    return f"{m // 12:04d}-{m % 12 + 1:02d}"


# ====================================================================================================== R4: legs
def _order(idx: np.ndarray, score: np.ndarray, key_rank: np.ndarray) -> np.ndarray:
    """R4's order of the keys idx: score descending, equal scores by key, alphabetically (the earlier key first)."""
    if not len(idx):
        return idx
    return idx[np.lexsort((key_rank[idx], -(score[idx] + 0.0)))]


def _legs_ranked(idx, score, key_rank, n_leg) -> tuple[np.ndarray, np.ndarray]:
    o = _order(idx, score, key_rank)
    return np.sort(o[:n_leg]), np.sort(o[len(o) - n_leg:])


def _legs_sp06(idx, pret, idisc, key_rank, n_leg, q) -> tuple[np.ndarray, np.ndarray]:
    """SP06's sequential sort: Win = the first q keys by PRET in R4's order, Los = the last q; each leg is the n_leg
    members of its group with the lowest ID (equal ID: the earlier key counts as lower)."""
    o = _order(idx, pret, key_rank)
    win, los = o[:q], o[len(o) - q:]

    def lowest(group):
        g = group[np.lexsort((key_rank[group], idisc[group] + 0.0))]
        return np.sort(g[:n_leg])

    return lowest(win), lowest(los)


def _legs_n2(choice: np.ndarray, sector_d: np.ndarray, score: np.ndarray, pressured: np.ndarray,
             min_side: int) -> tuple[np.ndarray, np.ndarray] | None:
    """N2: the pressured sectors in order of score (ties by fund ticker); the long leg is every choice-set key of the
    first a sectors and the short leg of the last b, a and b the fewest holding min_side keys each, if a + b <= p."""
    js = [j for j in range(len(SECTOR_FUNDS)) if pressured[j]]
    js.sort(key=lambda j: (-(score[j] + 0.0), SECTOR_FUNDS[j]))
    p = len(js)
    if p < 2:
        return None
    sec = sector_d[choice]
    counts = [int((sec == j).sum()) for j in js]
    a = next((i + 1 for i in range(p) if sum(counts[:i + 1]) >= min_side), None)
    b = next((i + 1 for i in range(p) if sum(counts[p - 1 - i:]) >= min_side), None)
    if a is None or b is None or a + b > p:
        return None
    long = choice[np.isin(sec, js[:a])]
    short = choice[np.isin(sec, js[p - b:])]
    return np.sort(long), np.sort(short)


# ====================================================================================================== the class
class LSStockStack(Strategy):
    """Card H043, Stack 2: nine long-short stock sleeves at equal capital (1/9), each beta-neutral at formation (R5),
    netted into one book with R7's band, cap and Rule 201, days without a bar and R9's stopped trading.

    Interface (build contract section 2): sleeve_ids, decisions(data), score_start(data), betas(data),
    held_weights(data, decisions=None, start=None). Also: all_decisions, first_live, targets, decision_weights,
    rule201, stop_events, universe_report and gross_range, for the runner, the twins and the checks."""

    name = "ls_stock_stack"
    version = "1"
    defaults = {**CARD_PARAMS, "sleeves_used": list(SLEEVES)}

    def __init__(self, **params):
        super().__init__(**params)
        self.params = copy.deepcopy(self.params)
        p = self.params
        if p["universe"] != "top200":
            _bad(f"universe must be top200 (the ranks 201 to 400 look needs N3's 401 rule, not built), "
                 f"not {p['universe']!r}")
        if p["history_from"] != CARD_PARAMS["history_from"]:
            _bad(f"history_from must be {CARD_PARAMS['history_from']!r}, not {p['history_from']!r}")
        if p["weighting"] not in ("equal_capital", "equal_risk_trailing"):
            _bad(f"weighting must be equal_capital or equal_risk_trailing, not {p['weighting']!r}")
        used = p["sleeves_used"]
        if isinstance(used, (str, bytes)) or not isinstance(used, (list, tuple)) or not used:
            _bad(f"sleeves_used must be a non-empty list of sleeve ids, not {used!r}")
        if len(set(used)) != len(used) or set(used) - set(SLEEVES):
            _bad(f"sleeves_used must name distinct sleeves among {list(SLEEVES)}, not {used!r}")
        self._used = [s for s in SLEEVES if s in used]
        shares = p["shares"]
        if not isinstance(shares, dict) or set(shares) != set(SLEEVES):
            _bad(f"shares must give each of the nine sleeves its share, not {shares!r}")
        try:
            fractions = [Fraction(str(v)) for v in shares.values()]
        except (ValueError, ZeroDivisionError):
            _bad(f"shares must be fractions such as '1/9', not {shares!r}")
        if any(f != Fraction(1, len(SLEEVES)) for f in fractions):
            _bad(f"shares must be equal capital, 1/9 each (the card's), not {shares!r}")
        legs = p["legs"]
        if not isinstance(legs, dict) or set(legs) != {"split", "size", "min_choice_set", "ties", "weights"}:
            _bad(f"legs must have split, size, min_choice_set, ties and weights, not {legs!r}")
        if legs["split"] not in LEG_SPLITS:
            _bad(f"legs.split must be fifths or thirds, not {legs['split']!r}")
        self._div = LEG_SPLITS[legs["split"]]
        if legs["size"] != f"ceil(N/{self._div}) a side":
            _bad(f"legs.size must be 'ceil(N/{self._div}) a side' for {legs['split']}, not {legs['size']!r}")
        mcs = legs["min_choice_set"]
        if isinstance(mcs, bool) or not isinstance(mcs, (int, np.integer)) or mcs < 2:
            _bad(f"legs.min_choice_set must be a whole number of at least 2, not {mcs!r}")
        self._min_n = int(mcs)
        if legs["ties"] != "key" or legs["weights"] != "equal_within_leg":
            _bad("legs.ties must be 'key' and legs.weights 'equal_within_leg' (R4)")
        if p["sizing"] not in ("beta_neutral", "dollar_neutral"):
            _bad(f"sizing must be beta_neutral or dollar_neutral, not {p['sizing']!r}")
        if p["beta"] != CARD_PARAMS["beta"]:
            _bad(f"beta must be the card's {CARD_PARAMS['beta']!r}, not {p['beta']!r}")
        self._beta_sessions = int(p["beta"]["sessions"])
        self._beta_min = int(p["beta"]["min_sessions"])
        self._shrink = (0.6, 0.4)
        self._floor = float(p["beta"]["floor"])
        band = p["band"]
        if isinstance(band, bool) or not isinstance(band, (int, float, np.integer, np.floating)) \
                or not np.isfinite(band) or not 0 <= band < 1:
            _bad(f"band must be a number at least 0 and below 1, not {band!r}")
        self._band = float(band)
        if p["cap"] != CARD_PARAMS["cap"]:
            _bad(f"cap must be the card's rule ({CARD_PARAMS['cap']!r}), not {p['cap']!r}")
        costs = p["costs"]
        if not isinstance(costs, dict):
            _bad(f"costs must be a mapping, not {costs!r}")
        r201 = costs.get("sec_rule_201")
        if isinstance(r201, bool) or not isinstance(r201, (int, float)) or not 0 < r201 < 1:
            _bad(f"costs.sec_rule_201 must be a fraction between 0 and 1, not {r201!r}")
        self._r201 = float(r201)
        if p["sleeves"] != CARD_PARAMS["sleeves"]:
            _bad("sleeves must be the card's nine sleeves exactly (R6); a changed sleeve is a new card")
        for key in ("twins", "stack_noise_test"):
            if not isinstance(p[key], dict):
                _bad(f"{key} must be a mapping, not {p[key]!r}")
        spec = {s["id"]: s for s in CARD_PARAMS["sleeves"]}
        self._sp06_min = int(spec["SP06"]["min_formation_returns"])
        self._sp12_sessions = int(spec["SP12"]["regression_sessions"])
        self._sp27 = (int(spec["SP27"]["formation_sessions"]), int(spec["SP27"]["reference_sessions"]))
        self._se05 = (tuple(spec["SE05"]["lag_months"]), int(spec["SE05"]["trailing_months"]))
        self._n1 = (int(spec["N1"]["regression_sessions"]), tuple(spec["N1"]["regressors"]),
                    tuple(spec["N1"]["scored_funds"]))
        self._n2 = (int(spec["N2"]["volume_weeks"]), float(spec["N2"]["pressure"]), int(spec["N2"]["min_side"]))

    # ------------------------------------------------------------------------------------------ the contract
    @property
    def sleeve_ids(self) -> list[str]:
        """The sleeves in R6's order, after sleeves_used."""
        return list(self._used)

    @property
    def symbols(self) -> list[str]:
        """The fund series the stack reads (data only, never held): SPY for every beta; the sector funds for SP11, SP12
        and N2; N1's six."""
        out = ["SPY"]
        if {"SP11", "SP12", "N2"} & set(self._used):
            out += list(SECTOR_FUNDS)
        if "N1" in self._used:
            out += [s for s in self._n1[1] if s not in out]
        return out

    def shares(self) -> dict[str, float]:
        """Equal capital: 1 / (the number of sleeves used). Neighbour 1's shares change each month (held_weights)."""
        return {s: 1.0 / len(self._used) for s in self._used}

    def weights(self, panel):
        raise NotImplementedError("ls_stock_stack runs on LSData through held_weights(); it has no fund-panel weights")

    def betas(self, data: _ld.LSData) -> dict[int, np.ndarray]:
        """R5's beta of every key at every decision session (each month-end and week-end of the data): decide index ->
        K betas, NaN where undefined."""
        B = self._beta_table(_derived(data))
        dv = _derived(data)
        return {int(d): B[i].copy() for i, d in enumerate(dv.beta_sessions)}

    def all_decisions(self, data: _ld.LSData) -> dict[str, list[Decision]]:
        """Every decision of each sleeve whose trade session is in the data (from the data's first month-end or
        week-end), in time order; cash before the sleeve is live. `until` is the next decision's trade, or D."""
        dv = _derived(data)
        return {sid: [dataclasses.replace(x) for x in self._sleeve_decisions(dv, sid)] for sid in self._used}

    def first_live(self, data: _ld.LSData) -> dict[str, int]:
        """Each sleeve's first live decision (its decide index): the first at which its choice set has at least
        min_choice_set keys (R2; for N2 that means its inputs are defined, though the week may still be in cash)."""
        dv = _derived(data)
        out = {}
        for sid in self._used:
            live = [dec.decide for dec in self._sleeve_decisions(dv, sid) if len(dec.choice) >= self._min_n]
            if not live:
                raise NotLiveError(f"ls_stock_stack: sleeve {sid} is never live on this data (no choice set of "
                                   f"{self._min_n} keys), so D* does not exist")
            out[sid] = int(live[0])
        return out

    def score_start(self, data: _ld.LSData) -> int:
        """The index of S*: the session after D*, the latest first live decision among the sleeves used (R2)."""
        return max(self.first_live(data).values()) + 1

    def decisions(self, data: _ld.LSData, start: int | None = None) -> dict[str, list[Decision]]:
        """Each sleeve's decisions whose positions are held in the window from `start` (default S*) to the data's end:
        trade < D and until > start. So the first is the decision in force at S* (for N2 that is the week decided on
        2017-01-27 on the stored data) and a decision whose trade falls after the data is left out. These are exactly
        the decisions the card's spells cover (twin section, item 1). With a trailing blank session (contract addition
        A2), a decision made at the last real close trades at that session (trade = D - 1, until = D)."""
        s0 = self.score_start(data) if start is None else int(start)
        dv = _derived(data)
        out = {}
        for sid in self._used:
            out[sid] = [dataclasses.replace(dec) for dec in self._sleeve_decisions(dv, sid)
                        if dec.trade < dv.D and dec.until > s0]
        return out

    def held_weights(self, data: _ld.LSData, decisions: dict | None = None,
                     start: int | None = None) -> tuple[np.ndarray, np.ndarray]:
        """(night, day): D x K signed held weights, zero before `start` (default S*), from the decisions given (a twin's
        or a chance stack's) or else every decision of the card: R5's sizing recomputed from each decision's own keys
        (each key's latest beta at or before the decision), the shares (equal capital, or neighbour 1's), R7's band,
        cap, Rule 201 and days without a bar, and R9's stopped trading. night[t] is the weight held from the close of
        t-1 to the open of t, day[t] from the open of t to its close. On a trailing blank session no key has a bar, so
        nothing trades there (R7 step 4): its row carries the held weights, and the decision's targets are in
        targets()."""
        dv = _derived(data)
        s0 = self.score_start(data) if start is None else int(start)
        if not 0 <= s0 <= dv.D:
            _bad(f"start {s0} is not a session index of the data (0 to {dv.D})")
        if decisions is None:
            decisions = self.all_decisions(data)
        plan = self._plan(dv, decisions)
        return self._hold(dv, plan, s0)

    # ------------------------------------------------------------------------------------------ extras
    def targets(self, data: _ld.LSData, decisions: dict | None = None) -> tuple[np.ndarray, np.ndarray]:
        """(night, day): the signed netted target T_k of every segment (R7, before the band, the cap, Rule 201, days
        without a bar and R9's stopped trading), from every session; night[t] carries the day before it (contract
        addition A4). On a trailing blank session its day row is what the decisions of the last real close ask for."""
        dv = _derived(data)
        if decisions is None:
            decisions = self.all_decisions(data)
        plan = self._plan(dv, decisions)
        day = np.zeros((dv.D, dv.K))
        for rows in plan["sleeves"]:
            for t0, t1, idx, val in zip(rows["trade"], rows["until"], rows["idx"], rows["val"]):
                if t1 > t0 and len(idx):
                    day[t0:t1, idx] += val
        night = np.zeros_like(day)
        night[1:] = day[:-1]
        return night, day

    def decision_weights(self, data: _ld.LSData, decisions: dict | None = None) -> dict[str, list[np.ndarray]]:
        """Each decision's R5 weights at gross 1 (before the share and netting): sleeve -> one K vector per decision,
        in the order given (sorted by trade)."""
        dv = _derived(data)
        if decisions is None:
            decisions = self.all_decisions(data)
        plan = self._plan(dv, decisions, unshared=True)
        out = {}
        for sid, rows in zip(plan["ids"], plan["sleeves"]):
            vecs = []
            for idx, val in zip(rows["idx"], rows["val"]):
                v = np.zeros(dv.K)
                v[idx] = val
                vecs.append(v)
            out[sid] = vecs
        return out

    def rule201(self, data: _ld.LSData) -> np.ndarray:
        """D x K bool: a key restricted by SEC Rule 201 at the opening auction of t (R8 item 5, tests (A) and (B))."""
        return self._restricted(_derived(data)).copy()

    def stop_events(self, data: _ld.LSData) -> list[tuple[int, int]]:
        """(L, k) for every key and last day with a bar L that is followed by STOP_SESSIONS sessions without one, with
        those sessions inside the data (R9; conventions 4). Whether a holding ends there depends on the held weight."""
        dv = _derived(data)
        return [(L, k) for k, Ls in self._stops(dv).items() for L in Ls]

    def universe_report(self, data: _ld.LSData, night: np.ndarray, day: np.ndarray,
                        start: int | None = None) -> dict:
        """R7's report: how often the netted held weight in a key grows (|day[t]| > |night[t]|) at an opening auction
        where the key is not in the universe, from `start` (default S*)."""
        dv = _derived(data)
        s0 = self.score_start(data) if start is None else int(start)
        grow = np.abs(day[s0:]) > np.abs(night[s0:]) + EPS
        out_u = ~dv.U[s0:]
        hit = grow & out_u
        t, k = np.nonzero(hit)
        rises = int(grow.sum())
        return {"rises_outside_universe": int(hit.sum()), "rises_all": rises,
                "share_of_rises": float(hit.sum() / rises) if rises else 0.0,
                "keys": sorted({str(data.keys[i]) for i in k.tolist()}),
                "sessions": int(len(np.unique(t))),
                "new_positions_outside_universe": int((hit & (np.abs(night[s0:]) <= EPS)).sum())}

    def gross_range(self, night: np.ndarray, day: np.ndarray, start: int) -> dict:
        """Min, mean and max of the held gross (sum of |weight|) over the day and night segments from `start`."""
        gd = np.abs(day[start:]).sum(axis=1)
        gn = np.abs(night[start + 1:]).sum(axis=1)
        return {"day": [float(gd.min()), float(gd.mean()), float(gd.max())],
                "night": [float(gn.min()), float(gn.mean()), float(gn.max())] if len(gn) else None}

    # ------------------------------------------------------------------------------------------ internals: decisions
    def _beta_table(self, dv: _Derived) -> np.ndarray:
        key = ("betas", self._beta_sessions, self._beta_min, self._shrink, self._floor)
        if key not in dv.cache:
            a, b = self._shrink
            dv.cache[key] = np.vstack([_beta_at(dv, int(d), self._beta_sessions, self._beta_min, a, b, self._floor)
                                       for d in dv.beta_sessions]) if len(dv.beta_sessions) else np.zeros((0, dv.K))
        return dv.cache[key]

    def _beta_ff(self, dv: _Derived) -> np.ndarray:
        """The betas forward-filled over the decision sessions: each key's latest beta at or before each one."""
        key = ("betas_ff", self._beta_sessions, self._beta_min, self._shrink, self._floor)
        if key not in dv.cache:
            B = self._beta_table(dv)
            idx = np.where(np.isfinite(B), np.arange(len(B))[:, None], -1)
            np.maximum.accumulate(idx, axis=0, out=idx)
            ff = np.where(idx >= 0, B[np.maximum(idx, 0), np.arange(dv.K)[None, :]], np.nan)
            dv.cache[key] = ff
        return dv.cache[key]

    def _beta_row(self, dv: _Derived, d: int) -> np.ndarray:
        i = int(np.searchsorted(dv.beta_sessions, d))
        if i < len(dv.beta_sessions) and dv.beta_sessions[i] == d:
            return self._beta_table(dv)[i]
        return np.full(dv.K, np.nan)

    def _sleeve_decisions(self, dv: _Derived, sid: str) -> list[Decision]:
        key = ("decisions", sid, self._div, self._min_n)
        if key in dv.cache:
            return dv.cache[key]
        points = dv.we_idx if sid in WEEKLY else dv.me_idx
        points = points[points + 1 < dv.D]
        out = []
        for d in points.tolist():
            choice, long, short = self._decide(dv, sid, d)
            cash = long is None
            out.append(Decision(sid, d, d + 1, dv.D, _frozen(choice), _EMPTY if cash else _frozen(long),
                                _EMPTY if cash else _frozen(short), bool(cash)))
        for i in range(len(out) - 1):
            out[i].until = out[i + 1].trade
        dv.cache[key] = out
        return out

    def _decide(self, dv: _Derived, sid: str, d: int):
        """(choice, long, short) at decision session d; long is None when the sleeve is in T-bills (R4, R6)."""
        trade = d + 1
        beta_ok = np.isfinite(self._beta_row(dv, d))
        base = dv.U[trade] & beta_ok
        n_leg = None
        if sid == "SP06":
            pret, idisc = _sp06_inputs(dv, d, self._sp06_min)
            choice = np.flatnonzero(base & np.isfinite(pret))
            N = len(choice)
            if N < self._min_n:
                return choice, None, None
            n_leg = math.ceil(N / self._div)
            q = min(2 * n_leg, N // 2)
            long, short = _legs_sp06(choice, pret, idisc, dv.key_rank, n_leg, q)
            return choice, long, short
        if sid == "N2":
            weeks, pressure, min_side = self._n2
            vs, rr, ok = _n2_inputs(dv, d, weeks)
            sec = dv.sector[d]
            sec_ok = (sec >= 0) & np.where(sec >= 0, ok[np.clip(sec, 0, len(ok) - 1)], False)
            choice = np.flatnonzero(base & sec_ok)
            if len(choice) < self._min_n:
                return choice, None, None
            legs = _legs_n2(choice, sec, -rr, ok & (vs >= pressure - EPS), min_side)
            if legs is None:
                return choice, None, None
            return choice, legs[0], legs[1]
        if sid == "SP11":
            score = _sp11_score(dv, d)
        elif sid == "SP12":
            score = _sp12_score(dv, d, self._sp12_sessions, self._beta_min)
        elif sid == "SP19":
            score = _sp19_score(dv, d)
        elif sid == "SP27":
            score = _sp27_score(dv, d, *self._sp27)
        elif sid == "SE05":
            score = _se05_score(dv, d, *self._se05)
        elif sid == "N1":
            score = _n1_score(dv, d, self._n1[0], self._beta_min, self._n1[1], self._n1[2])
        elif sid == "N3":
            score = _n3_score(dv, d)
        else:
            raise AssertionError(sid)
        choice = np.flatnonzero(base & np.isfinite(score))
        N = len(choice)
        if N < self._min_n:
            return choice, None, None
        n_leg = math.ceil(N / self._div)
        long, short = _legs_ranked(choice, score, dv.key_rank, n_leg)
        return choice, long, short

    # ------------------------------------------------------------------------------------------ internals: sizing
    def _plan(self, dv: _Derived, decisions: dict, unshared: bool = False) -> dict:
        """Validate the decisions and size each one (R5), with its share unless `unshared`. Returns {"ids", "sleeves":
        [{"trade", "until", "decide", "idx", "val"} per sleeve], ...}."""
        if not isinstance(decisions, dict):
            _bad("decisions must be a dict of sleeve id -> list of Decision")
        unknown = set(decisions) - set(self._used)
        if unknown:
            _bad(f"decisions name sleeves this stack does not use: {sorted(unknown)} (sleeves: {self._used})")
        D, K = dv.D, dv.K
        ff = self._beta_ff(dv)
        bs = dv.beta_sessions
        beta_neutral = self.params["sizing"] == "beta_neutral"
        ids, rows_all = [], []
        mark = np.zeros(K, dtype=bool)
        for sid in self._used:
            if sid not in decisions:
                continue
            decs = sorted(decisions[sid], key=lambda x: int(x.trade))
            trade, until, decide, idx_l, val_l = [], [], [], [], []
            prev_until = -1
            for dec in decs:
                if dec.sleeve != sid:
                    _bad(f"a decision of sleeve {dec.sleeve!r} is listed under {sid!r}")
                dd, tt, uu = int(dec.decide), int(dec.trade), int(dec.until)
                if not (0 <= dd < tt <= uu <= D):
                    _bad(f"sleeve {sid}: decision with decide {dd}, trade {tt}, until {uu} is not "
                         f"0 <= decide < trade <= "
                         f"until <= D ({D})")
                if tt < prev_until:
                    _bad(f"sleeve {sid}: decisions overlap (a trade at {tt} before the previous until {prev_until})")
                prev_until = uu
                lg, sh = _ix(dec.long), _ix(dec.short)
                if dec.cash:
                    if len(lg) or len(sh):
                        _bad(f"sleeve {sid}: a cash decision (decide {dd}) has legs")
                    idx, val = _EMPTY, np.zeros(0)
                elif not len(lg) or not len(sh):
                    idx, val = _EMPTY, np.zeros(0)          # one leg empty (a twin's dropped spells): holds nothing
                else:
                    for leg in (lg, sh):
                        if leg.min() < 0 or leg.max() >= K:
                            _bad(f"sleeve {sid}: a leg names a key index outside 0 to {K - 1}")
                    if len(np.unique(lg)) != len(lg) or len(np.unique(sh)) != len(sh):
                        _bad(f"sleeve {sid}: a leg names a key twice (decide {dd})")
                    mark[lg] = True
                    both = mark[sh].any()
                    mark[lg] = False
                    if both:
                        _bad(f"sleeve {sid}: a key is in both legs (decide {dd})")
                    if beta_neutral:
                        pos = int(np.searchsorted(bs, dd, side="right")) - 1
                        if pos < 0:
                            _bad(f"sleeve {sid}: no beta at or before decision {dd}")
                        row = ff[pos]
                        bl, bsh = row[lg], row[sh]
                        if not (np.isfinite(bl).all() and np.isfinite(bsh).all()):
                            miss = [dv.keys[k] for k in np.concatenate([lg, sh]) if not np.isfinite(row[k])]
                            _bad(f"sleeve {sid}: no beta at or before decision {dd} for {miss[:5]}")
                        mL, mS = float(bl.mean()), float(bsh.mean())
                        gL, gS = mS / (mL + mS), mL / (mL + mS)
                    else:
                        gL = gS = 0.5
                    idx = np.concatenate([lg, sh])
                    val = np.concatenate([np.full(len(lg), gL / len(lg)), np.full(len(sh), -gS / len(sh))])
                trade.append(tt)
                until.append(uu)
                decide.append(dd)
                idx_l.append(idx)
                val_l.append(val)
            ids.append(sid)
            rows_all.append({"trade": np.array(trade, dtype=np.int64), "until": np.array(until, dtype=np.int64),
                             "decide": np.array(decide, dtype=np.int64), "idx": idx_l, "val": val_l})
        plan = {"ids": ids, "sleeves": rows_all}
        if unshared:
            return plan
        if self.params["weighting"] == "equal_capital":
            share = 1.0 / len(self._used)
            for rows in rows_all:
                rows["val"] = [v * share for v in rows["val"]]
        else:
            self._equal_risk(dv, plan)
        return plan

    def _risk_shares(self, dv: _Derived, plan: dict) -> dict[int, dict[str, float]]:
        """Neighbour 1's shares at each month-end session ME(m) of the data where every sleeve used has an estimate:
        (1 / sigma_s) / the sum of 1 / sigma, sigma_s the sample standard deviation (x sqrt 252) of the sleeve's own
        paper return over the sessions, among the 252 ending at ME(m), on which it held positions (at least 63). The
        paper return of a session is (1 + night) x (1 + day) - 1, each segment the sum over keys of the sleeve's gross-1
        weight times the key's segment excess return (the night over cash, bridged across days without a bar; the day
        as it is), before costs and netting. `plan` must be unshared (gross 1)."""
        D = dv.D
        xd = np.where(dv.valued, np.nan_to_num(dv.dy, nan=0.0), 0.0)
        xn = np.where(dv.valued & np.isfinite(dv.nb), dv.nb - dv.rfn[:, None], 0.0)
        paper, held = {}, {}
        for sid, rows in zip(plan["ids"], plan["sleeves"]):
            pn, pdy = np.zeros(D), np.zeros(D)
            hn, hd = np.zeros(D, dtype=bool), np.zeros(D, dtype=bool)
            for t0, t1, idx, val in zip(rows["trade"], rows["until"], rows["idx"], rows["val"]):
                if t1 <= t0 or not len(idx):
                    continue
                pdy[t0:t1] += xd[t0:t1][:, idx] @ val
                hd[t0:t1] = True
                n1 = min(int(t1) + 1, D)
                if n1 > t0 + 1:
                    pn[t0 + 1:n1] += xn[t0 + 1:n1][:, idx] @ val
                    hn[t0 + 1:n1] = True
            paper[sid] = (1.0 + pn) * (1.0 + pdy) - 1.0
            held[sid] = hn | hd
        out: dict[int, dict[str, float]] = {}
        for d in dv.me_idx.tolist():
            lo = max(0, d - TRADING_DAYS + 1)
            inv = {}
            for sid in self._used:
                if sid not in paper:
                    break
                sel = held[sid][lo:d + 1]
                if sel.sum() < RISK_MIN_SESSIONS:
                    break
                sigma = float(np.std(paper[sid][lo:d + 1][sel], ddof=1)) * math.sqrt(TRADING_DAYS)
                if not sigma > 0:
                    break
                inv[sid] = 1.0 / sigma
            if len(inv) == len(self._used):
                total = sum(inv.values())
                out[int(d)] = {sid: v / total for sid, v in inv.items()}
        return out

    def equal_risk_shares(self, data: _ld.LSData, decisions: dict | None = None) -> dict[int, dict[str, float]]:
        """Neighbour 1's shares by month-end decision index (only where every sleeve has an estimate; equal shares
        elsewhere), from the decisions given or else every decision of the card. Computed for any weighting."""
        dv = _derived(data)
        if decisions is None:
            decisions = self.all_decisions(data)
        return self._risk_shares(dv, self._plan(dv, decisions, unshared=True))

    def _equal_risk(self, dv: _Derived, plan: dict) -> None:
        """Apply neighbour 1's shares to an unshared plan, in place: each decision takes the shares of the latest
        month-end at or before it (so N2's weeks traded in month m+1 use month m+1's shares), equal before any."""
        shares = self._risk_shares(dv, plan)
        n_used = len(self._used)
        for sid, rows in zip(plan["ids"], plan["sleeves"]):
            new = []
            for dd, val in zip(rows["decide"], rows["val"]):
                i = int(np.searchsorted(dv.me_idx, dd, side="right")) - 1
                me = int(dv.me_idx[i]) if i >= 0 else -1
                new.append(val * (shares[me][sid] if me in shares else 1.0 / n_used))
            rows["val"] = new

    # ------------------------------------------------------------------------------------------ internals: R7 and R9
    def _restricted(self, dv: _Derived) -> np.ndarray:
        key = ("rule201", self._r201)
        if key not in dv.cache:
            lim = -self._r201 + EPS
            D, K = dv.D, dv.K
            out = np.zeros((D, K), dtype=bool)
            with np.errstate(all="ignore"):
                b_test = dv.valued & np.isfinite(dv.base) & (dv.base > 0) & (dv.O / dv.base - 1.0 <= lim)    # (B)
                a_prev = dv.valued & np.isfinite(dv.base) & (dv.base > 0) & np.isfinite(dv.Lo) \
                    & (dv.Lo / dv.base - 1.0 <= lim)                                                  # (A), from t-1
            out |= b_test
            out[1:] |= a_prev[:-1]
            dv.cache[key] = out
            dv.cache[key + ("any",)] = out.any(axis=1)
        return dv.cache[key]

    def _stops(self, dv: _Derived) -> dict[int, list[int]]:
        """R9's stops. A trailing blank session (contract addition A2) is not yet known, so it is not a session
        without a bar: the sessions counted end at the last real close."""
        if "stops" not in dv.cache:
            out: dict[int, list[int]] = {}
            D = dv.D - 1 if dv.blank_last else dv.D
            for k in np.flatnonzero(~dv.has[:D].all(axis=0)).tolist():
                h = dv.has[:D, k]
                padded = np.r_[True, h, True]
                lasts = np.flatnonzero(padded[1:-1] & ~padded[2:])
                for L in lasts.tolist():
                    if L + STOP_SESSIONS <= D - 1 and not h[L + 1:L + 1 + STOP_SESSIONS].any():
                        out.setdefault(int(k), []).append(int(L))
            dv.cache["stops"] = out
        return dv.cache["stops"]

    def _hold(self, dv: _Derived, plan: dict, s0: int) -> tuple[np.ndarray, np.ndarray]:
        """R7's held weights at every opening auction from s0, and R9's endings, by events: the held weights can change
        only at a sleeve's trade or until, at the session after a stopped stock's last close, and at the next open after
        a change was blocked (Rule 201, no bar) or the gross stayed above 1; elsewhere they carry."""
        D, K = dv.D, dv.K
        night = np.zeros((D, K))
        day = np.zeros((D, K))
        if s0 >= D:
            return night, day
        thr = self._band - EPS
        restricted = self._restricted(dv)
        restricted_any = dv.cache[("rule201", self._r201, "any")]
        has, has_all = dv.has, dv.has_all
        sleeves = plan["sleeves"]
        nS = len(sleeves)
        W = np.zeros((max(nS, 1), K))
        zero_L = np.full((max(nS, 1), K), -1, dtype=np.int64)          # R9: zeroed in that sleeve since a stop at L
        any_zero = False
        ptr = [0] * nS
        active_until = [-1] * nS
        events = {s0}
        for i, rows in enumerate(sleeves):
            tr, un = rows["trade"], rows["until"]
            j = int(np.searchsorted(tr, s0, side="right")) - 1          # the decision in force at s0, if any
            if j >= 0 and un[j] > s0 and un[j] > tr[j]:
                W[i, rows["idx"][j]] = rows["val"][j]
                active_until[i] = int(un[j])
            ptr[i] = j + 1
            events.update(tr[(tr > s0) & (tr < D)].tolist())
            events.update(un[(un > s0) & (un < D)].tolist())
        stop_at: dict[int, list[int]] = {}
        for k, Ls in self._stops(dv).items():
            for L in Ls:
                if L >= s0 and L + 1 < D:
                    stop_at.setdefault(L + 1, []).append(k)
        events.update(stop_at)
        ev = np.array(sorted(events), dtype=np.int64)
        H = np.zeros(K)
        rec_t, rec_n, rec_d = [], [], []
        e = 0
        t = int(ev[0])
        while t < D:
            Hn = H.copy()
            if t in stop_at and t > s0:
                for k in stop_at[t]:
                    if H[k] != 0.0:                                   # held over day[t-1]: ends at its close
                        Hn[k] = 0.0
                        zero_L[:, k] = t - 1
                        any_zero = True
            for i, rows in enumerate(sleeves):
                if active_until[i] == t:
                    W[i] = 0.0
                    active_until[i] = -1
                tr = rows["trade"]
                while ptr[i] < len(tr) and tr[ptr[i]] <= t:
                    j = ptr[i]
                    ptr[i] += 1
                    if tr[j] < t or rows["until"][j] <= tr[j]:
                        continue                                      # ended before s0, or an empty range
                    W[i] = 0.0
                    W[i, rows["idx"][j]] = rows["val"][j]
                    active_until[i] = int(rows["until"][j])
                    if any_zero:
                        zero_L[i, zero_L[i] <= rows["decide"][j]] = -1
            if any_zero:
                any_zero = bool((zero_L >= 0).any())
            T = (np.where(zero_L >= 0, 0.0, W) if any_zero else W).sum(axis=0)
            H = np.where(np.abs(T - Hn) >= thr, T, Hn)                # 1. band
            if np.abs(H).sum() > 1.0 + EPS:                          # 2. cap
                H = np.where(np.abs(H) > np.abs(T), T, H)
            if restricted_any[t]:                                     # 3. Rule 201
                floor = np.minimum(Hn, 0.0)
                m = restricted[t] & (H < floor)
                if m.any():
                    H[m] = floor[m]
            if not has_all[t]:                                        # 4. no daily bar
                nb = ~has[t]
                H[nb] = Hn[nb]
            rec_t.append(t)
            rec_n.append(Hn)
            rec_d.append(H)
            pending = bool((np.abs(T - H) >= thr).any()) or np.abs(H).sum() > 1.0 + EPS
            while e < len(ev) and ev[e] <= t:
                e += 1
            nxt = int(ev[e]) if e < len(ev) else D
            t = t + 1 if pending else nxt
        P = np.array(rec_t, dtype=np.int64)
        HN, HD = np.array(rec_n), np.array(rec_d)
        j = np.searchsorted(P, np.arange(D), side="right") - 1
        ok = j >= 0
        day[ok] = HD[j[ok]]
        night[1:] = day[:-1]
        night[P] = HN
        day[:s0] = 0.0
        night[:s0 + 1] = 0.0
        return night, day


_inc.REGISTRY.update({LSStockStack.name: LSStockStack})
