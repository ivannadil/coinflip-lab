"""Stack 1 (card H042): a fixed equal-risk stack of the eleven ALIVE and WEAKENED cross-asset fund signals whose data
the lab holds. PAPER research only. No live bot uses this class.

Written to the letter of research/hypotheses/H042-stack-of-cross-asset-fund-signals.md (rules R1 to R9, the four
neighbours, neighbour 2's nine extra sleeves and the "Choices" section), and research/CONVENTIONS.md where the card is
silent. Nothing here has been run on real prices.

How it is computed (R9). Everything reads one panel that starts at the earliest stored row of every series the stack
reads. The class sets `reads_history = True`, so the runner (runner.scored_panel) builds that panel, scores only the
window from S* (score_start) and hands the class the stored history before the window with every call (G0's scramble
test changes only the window). The signals read only the panel: adjusted closes (`c`), raw closes (`raw_c`),
dividends on the ex-date (`dividend`, carried by build_panel; a panel without it reads as no dividends), the
data-only T10Y3M column (weight always 0, as in H039) and the aux series RF (^IRX / 100, forward-filled, floored at 0)
and VIX.

The layers:
  sleeve weights (R3 to R5; fractions of the sleeve, zero before the sleeve is live)
  -> targets T_f(g) = sum over sleeves of share x sleeve weight (R6, R7; before the band)
  -> held weights after R7's band and cap, zero before day[S*] (weights(): what the engine runs at R8's costs).

Registration: CrossAssetStack is added to incubator.REGISTRY at the bottom of this file; slate4 imports this module at
its bottom (incubator -> slate2 -> slate3 -> slate4 -> stack1), so any module can be imported first.
"""
from __future__ import annotations

import copy
import math
from fractions import Fraction

import numpy as np
import pandas as pd

from .. import cal
from ..backtest.engine import CostModel
from ..data.panel import Panel
from . import incubator as _inc
from . import slate2 as _s2
from .base import Strategy

CARD_ID = "H042"
SECTORS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
ADDED = ["USO", "DBA", "UUP", "FXY", "TIP", "BWX"]
SANDY_CLOSURES = (pd.Timestamp("2012-10-29"), pd.Timestamp("2012-10-30"))   # XA21: not holidays (announced too late)
TRADING_DAYS = 252
EPS = 1e-12          # float tolerance of R7's band and cap comparisons (a change of exactly 0.25% trades)
CHANCE_MONTHS_MIN = 24     # chance stacks: a monthly sleeve's own decisions move at least 24 month-ends each way
CALENDAR_SHIFT = (1, 252)   # chance stacks: a calendar sleeve's held pattern moves 1 to 252 sessions

# The card's baseline params (H042, front matter), as the YAML loads them. tests/test_stack1_build.py checks that
# they equal the committed card's.
CARD_PARAMS = {
    "weighting": "equal_risk",
    "rebalance": "sleeve_timing",
    "band": 0.0025,
    "added_funds": list(ADDED),
    "added_fund_cost_bps": 10.0,
    "sleeves": [
        {"id": "XA01", "label": "slow time-series momentum", "rule": "ts_momentum",
         "funds": ["SPY", "QQQ", "IWM", "EFA", "EEM", "IEF", "TLT", "LQD", "HYG", "GLD"], "with_added_funds": True,
         "months": 12, "vol": 0.11},
        {"id": "XA02", "label": "fast time-series momentum", "rule": "ts_momentum",
         "funds": ["SPY", "QQQ", "IWM", "EFA", "EEM", "IEF", "TLT", "LQD", "HYG", "GLD"], "with_added_funds": True,
         "months": 1, "vol": 0.11},
        {"id": "XA03", "label": "cross-asset relative momentum, 12-1", "rule": "xs_momentum",
         "funds": ["SPY", "EFA", "EEM", "IEF", "TLT", "LQD", "HYG", "GLD"], "with_added_funds": True, "months": 12,
         "skip_months": 1, "hold": "third", "vol": 0.11},
        {"id": "XA05", "label": "country momentum", "rule": "xs_momentum", "funds": ["SPY", "EFA", "EEM"],
         "with_added_funds": False, "months": 12, "skip_months": 1, "hold": "third", "vol": 0.18},
        {"id": "XA08", "label": "five-year reversal", "rule": "long_reversal",
         "funds": ["SPY", "EFA", "EEM", "IEF", "TLT", "LQD", "HYG", "GLD"], "with_added_funds": True,
         "from_months": 66, "to_months": 54, "hold": "third", "vol": 0.11},
        {"id": "XA09", "label": "equity yield", "rule": "dividend_yield", "funds": ["SPY", "EFA", "EEM"],
         "with_added_funds": False, "months": 12, "hold": 1, "vol": 0.18},
        {"id": "XA11", "label": "curve-slope timing", "rule": "slope_timing", "fund": "IEF", "spread": "T10Y3M",
         "threshold": 0.0, "lag_sessions": 1, "vol": 0.065},
        {"id": "XA14", "label": "same-calendar-month seasonality", "rule": "same_month_seasonality",
         "funds": list(SECTORS), "with_added_funds": False, "years": 20, "min_years": 5, "hold": 3, "vol": 0.18},
        {"id": "XA15", "label": "November to April", "rule": "halloween", "funds": ["SPY", "EFA", "EEM"],
         "first_month": 11, "last_month": 4, "vol": 0.18},
        {"id": "XA20", "label": "FOMC cycle, even weeks", "rule": "fomc_cycle", "fund": "SPY", "weeks": [0, 2, 4, 6],
         "vol": 0.15},
        {"id": "XA23", "label": "relative T-bill rate", "rule": "bill_rate_timing", "fund": "SPY", "months": 12,
         "vol": 0.15},
    ],
    "extra_sleeves": [],
}

# rule -> (kind, required keys besides id/rule/vol, optional keys besides label)
RULES = {
    "ts_momentum": ("monthly", ("funds", "months"), ("with_added_funds",)),
    "xs_momentum": ("monthly", ("funds", "months", "skip_months", "hold"), ("with_added_funds",)),
    "long_reversal": ("monthly", ("funds", "from_months", "to_months", "hold"), ("with_added_funds",)),
    "dividend_yield": ("monthly", ("funds", "months", "hold"), ("with_added_funds",)),
    "slope_timing": ("monthly", ("fund", "spread", "threshold", "lag_sessions"), ()),
    "same_month_seasonality": ("monthly", ("funds", "years", "min_years", "hold"), ("with_added_funds",)),
    "halloween": ("calendar", ("funds", "first_month", "last_month"), ()),
    "fomc_cycle": ("calendar", ("fund", "weeks"), ()),
    "bill_rate_timing": ("monthly", ("fund", "months"), ()),
    "curve_momentum_tilt": ("monthly", ("funds", "months", "sessions"), ()),
    "bond_trend_filter": ("monthly", ("fund", "bond", "months"), ()),
    "low_beta": ("monthly", ("funds", "market", "sessions", "hold"), ()),
    "vol_managed": ("monthly", ("funds",), ()),
    "pre_holiday": ("calendar", ("funds",), ()),
    "vix_timing": ("monthly", ("fund", "sessions"), ()),
    "lead_timing": ("monthly", ("fund", "signal"), ()),
}
RANKING = ("xs_momentum", "long_reversal", "dividend_yield", "same_month_seasonality", "low_beta")  # live from 2 funds
CHANCE_RULES = ("ts_momentum", "xs_momentum", "long_reversal", "dividend_yield", "same_month_seasonality",
                "slope_timing", "bill_rate_timing", "halloween", "fomc_cycle")    # the baseline's eleven sleeves


# ====================================================================================================== validation
def _bad(msg: str):
    raise ValueError(f"cross_asset_stack: {msg}")


def _ticker(where: str, v) -> str:
    if not isinstance(v, str) or not v.strip():
        _bad(f"{where} must be a ticker, not {v!r}")
    return v


def _tickers(where: str, v) -> list[str]:
    if isinstance(v, (str, bytes)) or not isinstance(v, (list, tuple)):
        _bad(f"{where} must be a list of tickers, not {v!r}")
    out = [_ticker(where, x) for x in v]
    if len(set(out)) != len(out):
        _bad(f"{where} lists a ticker twice: {out}")
    return out


def _whole(where: str, v, low: int) -> int:
    if isinstance(v, (bool, np.bool_)) or not isinstance(v, (int, np.integer)) or v < low:
        _bad(f"{where} must be a whole number of at least {low}, not {v!r}")
    return int(v)


def _number(where: str, v, positive: bool = False) -> float:
    if isinstance(v, (bool, np.bool_)) or not isinstance(v, (int, float, np.integer, np.floating)) \
            or not np.isfinite(v) or (positive and v <= 0):
        _bad(f"{where} must be a finite{' positive' if positive else ''} number, not {v!r}")
    return float(v)


def _hold(where: str, v):
    if v == "third" and isinstance(v, str):
        return "third"
    return _whole(where, v, 1)


class Sleeve:
    """One validated sleeve: the funds it can hold (its own list, plus the added funds when `with_added_funds`) and
    the series it reads without holding them."""
    __slots__ = ("id", "rule", "kind", "funds", "reads", "vol", "spec", "label")

    def __init__(self, raw, added: list[str]):
        if not isinstance(raw, dict):
            _bad(f"a sleeve must be a mapping, not {raw!r}")
        sid = raw.get("id")
        if not isinstance(sid, str) or not sid.strip():
            _bad(f"a sleeve needs an id, not {sid!r}")
        rule = raw.get("rule")
        if rule not in RULES:
            _bad(f"sleeve {sid}: unknown rule {rule!r}; known: {sorted(RULES)}")
        kind, need, optional = RULES[rule]
        allowed = {"id", "rule", "vol", "label", *need, *optional}
        unknown = set(raw) - allowed
        missing = [k for k in ("vol", *need) if k not in raw]
        if unknown:
            _bad(f"sleeve {sid} ({rule}): unknown keys {sorted(unknown)}")
        if missing:
            _bad(f"sleeve {sid} ({rule}): missing keys {missing}")
        w = f"sleeve {sid}"
        self.id, self.rule, self.kind, self.label = sid, rule, kind, str(raw.get("label", sid))
        self.vol = _number(f"{w}: vol", raw["vol"], positive=True)
        spec = copy.deepcopy(dict(raw))
        reads: list[str] = []
        if "funds" in need:
            funds = _tickers(f"{w}: funds", raw["funds"])
            if not funds:
                _bad(f"{w}: funds is empty")
            plus = raw.get("with_added_funds", False)
            if not isinstance(plus, (bool, np.bool_)):
                _bad(f"{w}: with_added_funds must be true or false, not {plus!r}")
            if plus:
                twice = [f for f in added if f in funds]
                if twice:
                    _bad(f"{w}: added funds {twice} are already in its own list")
                funds = funds + list(added)
        else:
            funds = [_ticker(f"{w}: fund", raw["fund"])]
        if rule in ("ts_momentum", "dividend_yield", "bill_rate_timing", "bond_trend_filter", "curve_momentum_tilt"):
            _whole(f"{w}: months", raw["months"], 1)
        if rule == "xs_momentum":
            m = _whole(f"{w}: months", raw["months"], 1)
            s = _whole(f"{w}: skip_months", raw["skip_months"], 0)
            if s >= m:
                _bad(f"{w}: skip_months ({s}) must be below months ({m})")
        if rule == "long_reversal":
            a = _whole(f"{w}: from_months", raw["from_months"], 1)
            b = _whole(f"{w}: to_months", raw["to_months"], 0)
            if b >= a:
                _bad(f"{w}: to_months ({b}) must be below from_months ({a})")
        if rule in RANKING or rule == "dividend_yield":
            spec["hold"] = _hold(f"{w}: hold", raw["hold"])
        if rule == "slope_timing":
            reads.append(_ticker(f"{w}: spread", raw["spread"]))
            _number(f"{w}: threshold", raw["threshold"])
            _whole(f"{w}: lag_sessions", raw["lag_sessions"], 0)
        if rule == "same_month_seasonality":
            y = _whole(f"{w}: years", raw["years"], 1)
            mn = _whole(f"{w}: min_years", raw["min_years"], 1)
            if mn > y:
                _bad(f"{w}: min_years ({mn}) is more than years ({y})")
        if rule == "halloween":
            for k in ("first_month", "last_month"):
                v = _whole(f"{w}: {k}", raw[k], 1)
                if v > 12:
                    _bad(f"{w}: {k} must be a month number 1 to 12, not {v}")
        if rule == "fomc_cycle":
            try:
                _s2.FomcCycle(symbol=funds[0], weeks=tuple(raw["weeks"]) if isinstance(raw["weeks"], list)
                              else raw["weeks"])
            except (ValueError, TypeError) as exc:
                _bad(f"{w}: {exc}")
            spec["weeks"] = list(raw["weeks"])
        if rule == "curve_momentum_tilt":
            if len(funds) != 3:
                _bad(f"{w}: the curve tilt needs exactly three funds, not {funds}")
            _whole(f"{w}: sessions", raw["sessions"], 2)
        if rule == "bond_trend_filter":
            reads.append(_ticker(f"{w}: bond", raw["bond"]))
        if rule == "low_beta":
            reads.append(_ticker(f"{w}: market", raw["market"]))
            _whole(f"{w}: sessions", raw["sessions"], 2)
        if rule == "vix_timing":
            _whole(f"{w}: sessions", raw["sessions"], 1)
        if rule == "lead_timing":
            reads.append(_ticker(f"{w}: signal", raw["signal"]))
        self.funds = tuple(funds)
        self.reads = tuple(r for r in reads if r not in self.funds)
        self.spec = spec


# ====================================================================================================== data
def _lag(a: np.ndarray, k: int) -> np.ndarray:
    """out[j] = a[j - k] (False / NaN where j < k)."""
    out = np.zeros_like(a) if a.dtype == bool else np.full_like(a, np.nan, dtype=float)
    if k == 0:
        return a.copy()
    if k < len(a):
        out[k:] = a[:-k]
    return out


class _Data:
    """The arrays every rule reads (R1), from one panel."""

    def __init__(self, panel: Panel, symbols: list[str]):
        sess = panel.sessions
        if len(sess) < 2:
            _bad("the panel needs at least two sessions")
        c = panel.fields["c"]
        missing = [s for s in symbols if s not in c.columns]
        if missing:
            _bad(f"the panel has no column for {missing}")
        self.sess = sess
        self.T = T = len(sess)
        self.col = {s: k for k, s in enumerate(symbols)}
        self.P = c[symbols].to_numpy(dtype=float)
        self.ok = np.isfinite(self.P) & (self.P > 0)
        raw = panel.fields.get("raw_c")
        self.raw = raw.reindex(columns=symbols).to_numpy(dtype=float) if raw is not None else np.full((T, len(symbols)), np.nan)
        div = panel.fields.get("dividend")
        self.has_dividends = div is not None                          # XA09 refuses a panel without the field
        dv = div.reindex(columns=symbols).to_numpy(dtype=float) if div is not None else np.zeros((T, len(symbols)))
        self.div = np.where(np.isfinite(dv), dv, 0.0)                     # no record = no dividend that day
        mp = cal.month_positions(sess)
        self.me = np.flatnonzero(mp["from_end"].to_numpy() == 1)         # ME(m): last session of each month
        self.month_first = (mp["from_start"].to_numpy() == 1)
        rf = panel.aux.get("RF")
        rf = (rf.reindex(sess) if rf is not None else pd.Series(np.nan, index=sess)).astype(float)
        self.rf_cash = rf.ffill().fillna(0.0).to_numpy()                 # the rate the engine credits (CONVENTIONS)
        self.rf_level = rf.ffill().clip(lower=0.0).to_numpy()           # R1's rf; NaN before its first value
        days = cal.calendar_days_since_previous(sess)
        self.growth = np.ones(T)
        self.growth[1:] = 1.0 + self.rf_cash[:-1] * days[1:] / 360.0
        vix = panel.aux.get("VIX")
        self.vix = (vix.reindex(sess).astype(float).ffill().to_numpy() if vix is not None else np.full(T, np.nan))
        okc = self.ok.astype(np.int64)
        self.cnt = np.vstack([np.zeros((1, len(symbols)), dtype=np.int64), np.cumsum(okc, axis=0)])
        has = self.ok.any(axis=0)
        self.first = np.where(has, self.ok.argmax(axis=0), T)            # first session with a close

    # ---------------------------------------------------------------- helpers
    def k(self, sym: str) -> int:
        return self.col[sym]

    def okm(self, sym: str) -> np.ndarray:
        """Has a close at each month-end, (n_me,)."""
        return self.ok[self.me, self.col[sym]]

    def run_ok(self, sym: str, n: int) -> np.ndarray:
        """Has a close at every one of the n sessions ending at each month-end, (n_me,)."""
        k = self.col[sym]
        a = self.me - n + 1
        out = np.zeros(len(self.me), dtype=bool)
        good = a >= 0
        out[good] = (self.cnt[self.me[good] + 1, k] - self.cnt[a[good], k]) == n
        return out

    def RF(self, a: int, b: int) -> float:
        """R1's cash over (a, b]: the product of (1 + rf(t-1) x c(t) / 360) over sessions a < t <= b, minus 1."""
        return float(np.prod(self.growth[a + 1:b + 1]) - 1.0)

    def R(self, sym: str, a: int, b: int) -> float:
        k = self.col[sym]
        return float(self.P[b, k] / self.P[a, k] - 1.0)

    def XR(self, sym: str, a: int, b: int) -> float:
        return self.R(sym, a, b) - self.RF(a, b)

    def series(self, sym: str) -> np.ndarray:
        """A data-only column (T10Y3M), forward-filled from its last published value."""
        return pd.Series(self.P[:, self.col[sym]]).ffill().to_numpy()

    def returns(self, sym: str, b: int, n: int) -> np.ndarray:
        """The n daily returns P(t) / P(t-1) - 1 ending at session b."""
        p = self.P[b - n:b + 1, self.col[sym]]
        return p[1:] / p[:-1] - 1.0


# ====================================================================================================== sleeve rules
def _pick(funds, idx, score, hold, highest: bool = True) -> np.ndarray:
    """1/k in each of the k highest (or lowest) scores among the funds idx; R4: equal scores are ordered by ticker,
    the earlier ticker first, in either direction. hold "third": k = ceil(N / 3) at 1/k each; a whole number h: the
    min(h, N) best at 1/h each (the rest of the sleeve in T-bills)."""
    w = np.zeros(len(funds))
    idx = list(idx)
    if not idx:
        return w
    order = sorted(idx, key=lambda i: ((-score[i] if highest else score[i]), funds[i]))
    n = len(idx)
    if hold == "third":
        k = math.ceil(n / 3)
        each = 1.0 / k
    else:
        k = min(int(hold), n)
        each = 1.0 / int(hold)
    for i in order[:k]:
        w[i] = each
    return w


def _plan(d: _Data, s: Sleeve):
    """Data availability only (no price level is compared and no return computed): (avail (n_me, n_funds) = the
    choice set at each month-end, R4; has_target (n_me,) = the rule gives a target there, R2's "live")."""
    p, f = s.spec, s.funds
    okm = np.column_stack([d.okm(x) for x in f])
    n_me = len(d.me)
    r = s.rule
    if r == "ts_momentum":
        av = okm & _lag(okm, p["months"])
        return av, av.any(axis=1)
    if r == "xs_momentum":
        av = okm & _lag(okm, p["months"]) & _lag(okm, p["skip_months"])
        return av, av.sum(axis=1) >= 2
    if r == "long_reversal":
        av = okm & _lag(okm, p["from_months"])
        return av, av.sum(axis=1) >= 2
    if r == "dividend_yield":
        if not d.has_dividends:
            _bad(f"sleeve {s.id} reads dividends, and this panel carries no dividend field: it fails closed rather "
                 "than read no record as no dividend (the build review's NOTE 4)")
        m = p["months"]
        a_pos = np.full(n_me, -1)
        if m < n_me:
            a_pos[m:] = d.me[:-m]
        first = np.array([d.first[d.k(x)] for x in f])
        raw_ok = np.column_stack([np.isfinite(d.raw[d.me, d.k(x)]) & (d.raw[d.me, d.k(x)] > 0) for x in f])
        av = okm & raw_ok & (a_pos[:, None] >= 0) & (first[None, :] <= a_pos[:, None])
        return av, av.sum(axis=1) >= 2
    if r == "same_month_seasonality":
        count = np.zeros(okm.shape, dtype=int)
        for q in range(1, p["years"] + 1):
            count += (_lag(okm, 12 * q - 1) & _lag(okm, 12 * q)).astype(int)
        av = okm & (count >= p["min_years"])
        return av, av.sum(axis=1) >= 2
    if r == "slope_timing":
        lag = p["lag_sessions"]
        spread = d.series(p["spread"])
        pos = d.me - lag
        read = np.where(pos >= 0, spread[np.maximum(pos, 0)], np.nan)
        return okm, okm[:, 0] & np.isfinite(read)
    if r == "bill_rate_timing":
        lev = d.rf_level[d.me]
        defined = np.isfinite(lev)
        for q in range(1, p["months"] + 1):
            defined &= np.isfinite(_lag(lev, q))
        return okm, okm[:, 0] & defined
    if r == "curve_momentum_tilt":
        n = p["sessions"] + 1
        av = np.column_stack([d.run_ok(x, n) for x in f]) & _lag(okm, p["months"]) & okm
        return av, av.all(axis=1)
    if r == "bond_trend_filter":
        av = okm & _lag(okm, p["months"])
        bond = d.okm(p["bond"])
        return av, av[:, 0] & bond & _lag(bond, p["months"])
    if r == "low_beta":
        n = p["sessions"] + 1
        mkt = d.run_ok(p["market"], n)
        av = np.column_stack([d.run_ok(x, n) for x in f]) & mkt[:, None]
        return av, av.sum(axis=1) >= 2
    if r == "vol_managed":
        av = np.zeros(okm.shape, dtype=bool)
        if n_me > 1:
            prev, cur = d.me[:-1], d.me[1:]
            n = cur - prev + 1                                  # ME(m-1) and every session of month m
            for i, x in enumerate(f):
                k = d.k(x)
                av[1:, i] = (d.cnt[cur + 1, k] - d.cnt[prev, k]) == n
        return av, av.any(axis=1)
    if r == "vix_timing":
        L = p["sessions"]
        fin = np.isfinite(d.vix).astype(np.int64)
        cv = np.r_[0, np.cumsum(fin)]
        a = d.me - L
        defined = np.zeros(n_me, dtype=bool)
        good = a >= 0
        defined[good] = (cv[d.me[good] + 1] - cv[a[good]]) == L + 1
        return okm, okm[:, 0] & defined
    if r == "lead_timing":
        sig = d.okm(p["signal"])
        return okm, okm[:, 0] & sig & _lag(sig, 1)
    raise AssertionError(r)


def _decide(d: _Data, s: Sleeve, j: int, av: np.ndarray, cache: dict) -> np.ndarray:
    """The sleeve's weights over its funds for the month after decision j (a live decision), by the card's rule."""
    p, f, r = s.spec, s.funds, s.rule
    me = d.me
    b = me[j]
    idx = np.flatnonzero(av)
    w = np.zeros(len(f))
    if r == "ts_momentum":
        a = me[j - p["months"]]
        n = len(idx)
        cash = d.RF(a, b)
        for i in idx:
            if d.R(f[i], a, b) - cash > 0.0:
                w[i] = 1.0 / n
        return w
    if r == "xs_momentum":
        a, e = me[j - p["months"]], me[j - p["skip_months"]]
        score = {i: d.R(f[i], a, e) for i in idx}
        return _pick(f, idx, score, p["hold"])
    if r == "long_reversal":
        a, e = me[j - p["from_months"]], me[j - p["to_months"]]
        score = {}
        for i in idx:
            k = d.k(f[i])
            seg = d.P[a:e + 1, k]
            mean = float(seg[d.ok[a:e + 1, k]].mean())
            score[i] = math.log(mean / d.P[b, k])
        return _pick(f, idx, score, p["hold"])
    if r == "dividend_yield":
        a = me[j - p["months"]]
        score = {}
        for i in idx:
            k = d.k(f[i])
            score[i] = float(d.div[a + 1:b + 1, k].sum()) / float(d.raw[b, k])
        return _pick(f, idx, score, p["hold"])
    if r == "same_month_seasonality":
        score = {}
        for i in idx:
            k = d.k(f[i])
            vals = []
            for q in range(1, p["years"] + 1):
                lo, hi = j - 12 * q, j + 1 - 12 * q
                if lo < 0:
                    break
                if d.ok[me[hi], k] and d.ok[me[lo], k]:
                    vals.append(d.P[me[hi], k] / d.P[me[lo], k] - 1.0)
            score[i] = float(np.mean(vals))
        return _pick(f, idx, score, p["hold"])
    if r == "slope_timing":
        spread = cache.setdefault(("spread", p["spread"]), d.series(p["spread"]))
        w[0] = 1.0 if spread[b - p["lag_sessions"]] > float(p["threshold"]) else 0.0
        return w
    if r == "bill_rate_timing":
        m = p["months"]
        now = Fraction(float(d.rf_level[b]))
        before = sum(Fraction(float(d.rf_level[me[j - q]])) for q in range(1, m + 1)) / m
        w[0] = 1.0 if now < before else 0.0           # strictly below, in exact arithmetic (an equal value: T-bills)
        return w
    if r == "curve_momentum_tilt":
        a = me[j - p["months"]]
        L = p["sessions"]
        R = np.column_stack([d.returns(x, b, L) for x in f])
        sigma = R.std(axis=0, ddof=1) * math.sqrt(TRADING_DAYS)
        xr = np.array([d.XR(x, a, b) for x in f])
        with np.errstate(divide="ignore", invalid="ignore"):
            z = np.where(sigma > 0, xr / np.where(sigma > 0, sigma, 1.0), np.sign(xr) * np.inf)
        z = np.where(np.isnan(z), 0.0, z)
        hi = sorted(range(3), key=lambda i: (-z[i], f[i]))[0]
        lo = sorted(range(3), key=lambda i: (z[i], f[i]))[0]
        t = np.full(3, 1.0 / 3.0)
        t[hi] += 1.0 / 6.0
        t[lo] -= 1.0 / 6.0
        S = np.cov(R, rowvar=False, ddof=1) * TRADING_DAYS
        base = np.full(3, 1.0 / 3.0)
        num, den = float(base @ S @ base), float(t @ S @ t)
        scale = min(1.0, math.sqrt(max(num, 0.0)) / math.sqrt(den)) if den > 0 else 1.0
        return scale * t
    if r == "bond_trend_filter":
        a = me[j - p["months"]]
        on = d.XR(f[0], a, b) > 0.0 and d.XR(p["bond"], a, b) > 0.0
        w[0] = 1.0 if on else 0.0
        return w
    if r == "low_beta":
        L = p["sessions"]
        rm = d.returns(p["market"], b, L)
        var = float(rm.var(ddof=1))
        if not var > 0:
            return w
        score = {i: float(np.cov(d.returns(f[i], b, L), rm, ddof=1)[0, 1]) / var for i in idx}
        return _pick(f, idx, score, p["hold"], highest=False)
    if r == "vol_managed":
        rv, cm = cache["vol_managed", s.id]
        slot = 1.0 / len(f)
        for i in idx:
            x = rv[j, i]
            w[i] = slot * (1.0 if x == 0 else min(1.0, cm[j, i] / x))
        return w
    if r == "vix_timing":
        L = p["sessions"]
        v = Fraction(float(d.vix[b]))
        win = np.sort(d.vix[b - L:b])
        mid = Fraction(float(win[(L - 1) // 2])) + Fraction(float(win[L // 2]))
        w[0] = 1.0 if 2 * v > mid else 0.0            # strictly above the median, in exact arithmetic
        return w
    if r == "lead_timing":
        w[0] = 1.0 if d.R(p["signal"], me[j - 1], b) > 0.0 else 0.0
        return w
    raise AssertionError(r)


def _vol_managed_tables(d: _Data, s: Sleeve, av: np.ndarray):
    """XA16: RV_i(m) = (252 / n) x the sum of r_i(t)^2 over the n sessions of month m, and c_i(m) = the median of RV_i
    over every complete month of the fund's history up to and including m (NaN where the month is not complete)."""
    n_me, F = av.shape
    rv = np.full((n_me, F), np.nan)
    for j in range(1, n_me):
        a, b = d.me[j - 1], d.me[j]
        n = b - a
        for i in np.flatnonzero(av[j]):
            k = d.k(s.funds[i])
            p = d.P[a:b + 1, k]
            r = p[1:] / p[:-1] - 1.0
            rv[j, i] = TRADING_DAYS / n * float(np.sum(r * r))
    cm = np.full((n_me, F), np.nan)
    for i in range(F):
        seen: list[float] = []
        for j in range(n_me):
            if av[j, i]:
                seen.append(rv[j, i])
                cm[j, i] = float(np.median(seen))
    return rv, cm


# ---------------------------------------------------------------------------------------------- calendar sleeves
def _pre_holiday_full(full: pd.DatetimeIndex) -> np.ndarray:
    """XA21: the last session before each NYSE holiday, a weekday that is not a session (the Hurricane Sandy closures
    of 2012-10-29 and 2012-10-30 excepted), on the whole calendar."""
    days = full.values.astype("datetime64[D]")
    out = np.zeros(len(days), dtype=bool)
    if len(days) > 1:
        gap = np.busday_count(days[:-1] + np.timedelta64(1, "D"), days[1:])     # weekdays strictly between
        for sandy in SANDY_CLOSURES:
            d = np.datetime64(sandy.date(), "D")
            gap = gap - ((days[:-1] < d) & (days[1:] > d)).astype(int)
        out[:-1] = gap > 0
    return out


_PRE_HOLIDAY: dict = {}


def _calendar_full(s: Sleeve) -> np.ndarray:
    """A calendar sleeve's held sessions on the whole XNYS calendar (slate2._all_sessions). They read no price."""
    full = _s2._all_sessions()
    p = s.spec
    if s.rule == "halloween":
        a, b = p["first_month"], p["last_month"]
        months = list(range(a, b + 1)) if a <= b else list(range(a, 13)) + list(range(1, b + 1))
        return np.asarray(full.month.isin(months))
    if s.rule == "fomc_cycle":
        return _s2.FomcCycle(symbol=s.funds[0], weeks=tuple(p["weeks"]))._held_full()
    if s.rule == "pre_holiday":
        key = (len(full), full[0], full[-1])
        if key not in _PRE_HOLIDAY:
            _PRE_HOLIDAY.clear()
            _PRE_HOLIDAY[key] = _pre_holiday_full(full)
        return _PRE_HOLIDAY[key]
    raise AssertionError(s.rule)


def shift_decisions(dec: np.ndarray, decided: np.ndarray, rng: np.random.Generator, sid: str) -> np.ndarray:
    """A monthly sleeve's chance version (the stack noise test, RULES-V2 item 9; the build review's SHOULD FIX 1,
    option a). The sleeve's own decisions at the month-ends on or after P0 (`decided`, a run to the panel's last
    month-end) are rolled in time by k of those month-ends, k drawn once from rng, uniformly from CHANCE_MONTHS_MIN to
    n - CHANCE_MONTHS_MIN (n = their number), so no decision lands within two years of its own month either way. The
    sleeve keeps the card's holding sizes, how much of the time it is invested, how long it keeps a choice and how
    much it trades (apart from the one seam where the roll wraps around); only the timing goes. A moved decision can
    name a fund outside that month's choice set, which is allowed: every fund can be held from P0 (R2)."""
    pos = np.flatnonzero(decided)
    n = len(pos)
    if n < 2 * CHANCE_MONTHS_MIN + 1:
        _bad(f"sleeve {sid}: {n} month-ends from P0 are too few for a chance version (it moves each decision at "
             f"least {CHANCE_MONTHS_MIN} month-ends)")
    k = int(rng.integers(CHANCE_MONTHS_MIN, n - CHANCE_MONTHS_MIN + 1))
    out = dec.copy()
    out[pos] = np.roll(dec[pos], k, axis=0)
    return out


# ====================================================================================================== R7
def hold_weights(tn: np.ndarray, td: np.ndarray, s0: int, band: float, rebalance_days=None):
    """R7: the held weights, segment by segment in time order, from day[s0] (S*); zero before it.

    1. Band: H = T where |T - H(previous segment)| >= band, else H stays.
    2. Cap: if the held weights then sum to more than 1, H = T for every fund with H > T.
    `rebalance_days` (monthly rebalancing, neighbour 3): a bool per session; held weights change only at day[t] of
    those sessions and carry everywhere else. Comparisons allow EPS of float error, so a change of exactly the band
    trades and float noise never triggers the cap."""
    tn = np.asarray(tn, dtype=float)
    td = np.asarray(td, dtype=float)
    T, F = td.shape
    hn, hd = np.zeros((T, F)), np.zeros((T, F))
    h = np.zeros(F)
    thr = float(band) - EPS

    def step(h, target):
        h = np.where(np.abs(target - h) >= thr, target, h)
        if h.sum() > 1.0 + EPS:
            h = np.where(h > target, target, h)
        return h

    for t in range(max(int(s0), 0), T):
        if t > s0 and rebalance_days is None:
            h = step(h, tn[t])
        hn[t] = h
        if rebalance_days is None or rebalance_days[t]:
            h = step(h, td[t])
        hd[t] = h
    return hn, hd


def _monthly_sample(night: np.ndarray, day: np.ndarray, month_first: np.ndarray):
    """Neighbour 3: for month m+1 every sleeve contributes the weight its own rule gives on day[first session of m+1],
    held from that segment through night[first session of m+2]. A month whose first session is not on the panel
    contributes nothing."""
    T = len(day)
    fpos = np.flatnonzero(month_first)
    k = np.searchsorted(fpos, np.arange(T), side="right") - 1
    sday = np.zeros_like(day)
    has = k >= 0
    sday[has] = day[fpos[k[has]]]
    snight = np.zeros_like(night)
    snight[1:] = sday[:-1]
    return snight, sday


# ====================================================================================================== the class
class CrossAssetStack(Strategy):
    """Card H042, Stack 1: eleven sleeves (each a long-only signal, monthly or calendar), each with a fixed share of
    capital: equal risk at declared volatilities (R6) or 1/n (weighting: equal_capital). The stack's target in a fund
    is the sum of share x sleeve weight, netted; held weights follow R7's band and cap from S* (R2); idle capital is
    in T-bills. Strict timing for the monthly sleeves; the calendar sleeves hold their sessions' night and day.

    Interface (H042 build brief): symbols, shares, sleeve_weights(panel), targets(panel), score_start(panel),
    weights(panel); plus trading_start (P0), first_live and choice_sets (data availability only, no prices compared).
    """
    name = "cross_asset_stack"
    version = "1"
    reads_history = True      # runner.scored_panel: signals read each series from its first stored row (R2, R9)
    defaults = CARD_PARAMS

    def __init__(self, **params):
        super().__init__(**params)
        self.params = copy.deepcopy(self.params)
        p = self.params
        if p["weighting"] not in ("equal_risk", "equal_capital"):
            _bad(f"weighting must be equal_risk or equal_capital, not {p['weighting']!r}")
        if p["rebalance"] not in ("sleeve_timing", "monthly"):
            _bad(f"rebalance must be sleeve_timing or monthly, not {p['rebalance']!r}")
        band = _number("band", p["band"])
        if band < 0 or band >= 1:
            _bad(f"band must be at least 0 and below 1, not {band!r}")
        added = _tickers("added_funds", p["added_funds"])
        cost = _number("added_fund_cost_bps", p["added_fund_cost_bps"], positive=True)
        conv = CostModel()
        off = {f: conv.side_cost(f) * 1e4 for f in added if not math.isclose(conv.side_cost(f) * 1e4, cost,
                                                                            rel_tol=0.0, abs_tol=1e-9)}
        if off:
            _bad(f"added_fund_cost_bps is {cost:g}, but the engine's cost convention (engine.CostModel, "
                 f"research/CONVENTIONS.md) charges {off} bp per side: they must agree")
        for key in ("sleeves", "extra_sleeves"):
            v = p[key]
            if isinstance(v, (str, bytes, dict)) or not isinstance(v, (list, tuple)):
                _bad(f"{key} must be a list of sleeves, not {v!r}")
        if not p["sleeves"]:
            _bad("a stack needs at least one sleeve")
        self._sleeves = [Sleeve(raw, added) for raw in list(p["sleeves"]) + list(p["extra_sleeves"])]
        ids = [s.id for s in self._sleeves]
        if len(set(ids)) != len(ids):
            _bad(f"sleeve ids must be distinct: {ids}")
        if not any(s.kind == "monthly" for s in self._sleeves):
            _bad("R2's date rule needs at least one monthly sleeve")
        if p["weighting"] == "equal_risk":
            inv = [1.0 / s.vol for s in self._sleeves]
            total = sum(inv)
            self.shares = {s.id: x / total for s, x in zip(self._sleeves, inv)}
        else:
            self.shares = {s.id: 1.0 / len(self._sleeves) for s in self._sleeves}
        held: list[str] = []
        for s in self._sleeves:
            held += [f for f in s.funds if f not in held]
        reads: list[str] = []
        for s in self._sleeves:
            reads += [r for r in s.reads if r not in held and r not in reads]
        self._held = held
        self._symbols = held + reads
        self._chance_seed = None

    # ------------------------------------------------------------------------------------------ public interface
    @property
    def symbols(self) -> list[str]:
        """Every fund the stack can hold under these params, then the data-only series it reads (T10Y3M)."""
        return list(self._symbols)

    @property
    def held_funds(self) -> list[str]:
        return list(self._held)

    @property
    def sleeves(self) -> list[Sleeve]:
        return list(self._sleeves)

    def sleeve_funds(self) -> dict[str, list[str]]:
        return {s.id: list(s.funds) for s in self._sleeves}

    def chance_stack(self, seed: int) -> "CrossAssetStack":
        """The same stack with every sleeve's timing replaced by chance (the stack noise test, RULES-V2 item 9): each
        monthly sleeve's own decisions rolled in time by an independent random number of month-ends, at least
        CHANCE_MONTHS_MIN each way (shift_decisions), and each calendar sleeve's held pattern by a random whole number
        of sessions (CALENDAR_SHIFT). So each sleeve keeps the card's holding sizes, exposure, run lengths and turnover,
        and loses its timing (the build review's SHOULD FIX 1: fresh coin flips every month held the timers half the
        time and traded half as much again). Shares, funds, decision dates, band, costs and S* are this stack's. The
        shifts come from numpy default_rng([seed, sleeve position]) and repeat exactly on every call."""
        bad = [s.id for s in self._sleeves if s.rule not in CHANCE_RULES]
        if bad:
            _bad(f"no chance version for sleeves {bad} (only the baseline's eleven rules have one)")
        twin = copy.copy(self)
        twin._chance_seed = int(seed)
        return twin

    def trading_start(self, panel: Panel) -> pd.Timestamp:
        """P0: the first session on which every fund the stack can hold has a close (R2)."""
        d = self._data(panel)
        return d.sess[self._p0(d)]

    def first_live(self, panel: Panel) -> dict[str, pd.Timestamp]:
        """Each sleeve's first live decision (monthly sleeves: the month-end; calendar sleeves: P0)."""
        d = self._data(panel)
        p0 = self._p0(d)
        return {sid: d.sess[pos] for sid, pos in self._first_live(d, self._plans(d), p0).items()}

    def choice_sets(self, panel: Panel) -> dict[str, pd.DataFrame]:
        """R4's choice set of each monthly sleeve at every month-end (True = in it), from data availability only."""
        d = self._data(panel)
        out = {}
        for s, (av, _) in self._plans(d).items():
            out[s.id] = pd.DataFrame(av, index=d.sess[d.me], columns=list(s.funds))
        return out

    def score_start(self, panel: Panel) -> pd.Timestamp:
        """S*: the session after D*, the latest first live decision among the monthly sleeves (R2)."""
        d = self._data(panel)
        pos = self._s_star(d, self._plans(d), self._p0(d))
        if pos < d.T:
            return d.sess[pos]
        return cal.next_session(d.sess[-1])

    def sleeve_weights(self, panel: Panel) -> dict[str, tuple[pd.DataFrame, pd.DataFrame]]:
        """Each sleeve's (night, day) weights as fractions of the sleeve, over its own funds (R3 to R5; neighbour 3's
        monthly sampling when rebalance is monthly). Zero before the sleeve is live."""
        d = self._data(panel)
        plans = self._plans(d)
        p0 = self._p0(d)
        out = {}
        for s, (wn, wd) in zip(self._sleeves, self._sleeve_arrays(d, plans, p0)):
            out[s.id] = (pd.DataFrame(wn, index=d.sess, columns=list(s.funds)),
                         pd.DataFrame(wd, index=d.sess, columns=list(s.funds)))
        return out

    def targets(self, panel: Panel) -> tuple[pd.DataFrame, pd.DataFrame]:
        """T_f(g) = sum over sleeves of share x sleeve weight, before the band (R7), over `symbols`."""
        d = self._data(panel)
        plans = self._plans(d)
        tn, td = self._target_arrays(d, plans, self._p0(d))
        return (pd.DataFrame(tn, index=d.sess, columns=self.symbols),
                pd.DataFrame(td, index=d.sess, columns=self.symbols))

    def weights(self, panel: Panel, start=None) -> tuple[pd.DataFrame, pd.DataFrame]:
        """The held weights after R7's band and cap, zero before day[S*]. `start` (the runner's neighbours, scored on
        their baseline's window) holds nothing before that session either: the band starts at the later of the two."""
        d = self._data(panel)
        plans = self._plans(d)
        p0 = self._p0(d)
        s0 = self._s_star(d, plans, p0)
        if start is not None:
            s0 = max(s0, int(d.sess.searchsorted(pd.Timestamp(start))))
        tn, td = self._target_arrays(d, plans, p0)
        monthly = d.month_first if self.params["rebalance"] == "monthly" else None
        hn, hd = hold_weights(tn, td, s0, float(self.params["band"]), monthly)
        return (pd.DataFrame(hn, index=d.sess, columns=self.symbols),
                pd.DataFrame(hd, index=d.sess, columns=self.symbols))

    # ------------------------------------------------------------------------------------------ internals
    def _data(self, panel: Panel) -> _Data:
        return _Data(panel, self.symbols)

    def _plans(self, d: _Data) -> dict:
        return {s: _plan(d, s) for s in self._sleeves if s.kind == "monthly"}

    def _p0(self, d: _Data) -> int:
        cols = [d.k(f) for f in self._held]
        pos = np.flatnonzero(d.ok[:, cols].all(axis=1))
        if not len(pos):
            _bad("no session on which every fund the stack can hold has a close (P0, R2)")
        return int(pos[0])

    def _first_live(self, d: _Data, plans: dict, p0: int) -> dict[str, int]:
        out = {}
        for s in self._sleeves:
            if s.kind == "calendar":
                out[s.id] = p0
                continue
            _, has = plans[s]
            live = np.flatnonzero(has & (d.me >= p0))
            if not len(live):
                _bad(f"sleeve {s.id} never gives a target on or after P0 ({d.sess[p0].date()}) on this panel")
            out[s.id] = int(d.me[live[0]])
        return out

    def _s_star(self, d: _Data, plans: dict, p0: int) -> int:
        fl = self._first_live(d, plans, p0)
        d_star = max(fl[s.id] for s in self._sleeves if s.kind == "monthly")
        return d_star + 1

    def _rng(self, position: int):
        if self._chance_seed is None:
            return None
        return np.random.default_rng([self._chance_seed, position])

    def _sleeve_arrays(self, d: _Data, plans: dict, p0: int) -> list[tuple[np.ndarray, np.ndarray]]:
        out = []
        cache: dict = {}
        full = None
        for pos, s in enumerate(self._sleeves):
            rng = self._rng(pos)
            F = len(s.funds)
            if s.kind == "calendar":
                if full is None:
                    full = _s2._all_sessions()
                held_full = _calendar_full(s)
                if rng is not None:
                    held_full = np.roll(held_full, int(rng.integers(CALENDAR_SHIFT[0], CALENDAR_SHIFT[1] + 1)))
                ix = full.get_indexer(d.sess)
                held = np.where(ix >= 0, held_full[np.maximum(ix, 0)], False)
                held &= np.arange(d.T) >= p0
                w = held[:, None] * np.full(F, 1.0 / F)[None, :]
                wn, wd = w.copy(), w.copy()
            else:
                av, has = plans[s]
                live = has & (d.me >= p0)
                if s.rule == "vol_managed":
                    cache["vol_managed", s.id] = _vol_managed_tables(d, s, av)
                dec = np.zeros((len(d.me), F))
                for j in np.flatnonzero(live):
                    dec[j] = _decide(d, s, int(j), av[j], cache)
                if rng is not None:                  # a chance stack: the card's own decisions, moved in time
                    dec = shift_decisions(dec, d.me >= p0, rng, s.id)
                jt = np.searchsorted(d.me, np.arange(d.T), side="right") - 1     # latest decision at or before t
                target = np.where((jt >= 0)[:, None], dec[np.maximum(jt, 0)], 0.0)
                wd = np.zeros_like(target)
                wn = np.zeros_like(target)
                wd[1:] = target[:-1]          # strict timing: day[t] carries the decision after the close of t-1
                wn[2:] = target[:-2]          # night[t] the one after the close of t-2
            if self.params["rebalance"] == "monthly":
                wn, wd = _monthly_sample(wn, wd, d.month_first)
            out.append((wn, wd))
        return out

    def _target_arrays(self, d: _Data, plans: dict, p0: int):
        tn = np.zeros((d.T, len(self._symbols)))
        td = np.zeros((d.T, len(self._symbols)))
        col = {s: k for k, s in enumerate(self._symbols)}
        for s, (wn, wd) in zip(self._sleeves, self._sleeve_arrays(d, plans, p0)):
            share = self.shares[s.id]
            for i, f in enumerate(s.funds):
                tn[:, col[f]] += share * wn[:, i]
                td[:, col[f]] += share * wd[:, i]
        return tn, td


# ====================================================================================================== XA09's check
def xa09_scale_check(frames: dict[str, pd.DataFrame], until: str = "2021-12-31") -> dict:
    """R5's one-time scale check for XA09: are `dividend` and `close` on the same split-adjusted scale?

    `frames`: symbol -> the stored daily frame (columns close, dividend, split), as data.store.load gives it. At every
    split before `until` (a `split` value other than 0 or 1, the ratio r), the trailing 12-month yield (dividends with
    ex-dates in the 12 months to a session, over that session's close) is compared across the split, twice:
      local: on the split session against the session before (a close not split-adjusted jumps here);
      year:  on the first session whose 12 months lie wholly after the split against the session before it (a
             dividend record on another scale jumps here).
    A jump nearer r or 1/r than 1 (|ln jump| > ln r / 2) fails. The build stops on a failure and reports a data fix;
    no rule changes. Reads no adjusted price and computes no sleeve weight or return."""
    rows = []
    for sym, f in frames.items():
        f = f.loc[:pd.Timestamp(until)]
        split = f["split"].fillna(0.0)
        div = f["dividend"].fillna(0.0)
        close = f["close"]

        def trailing(t):
            d = float(div[(div.index > t - pd.DateOffset(months=12)) & (div.index <= t)].sum())
            return d / float(close.loc[t])

        for day, ratio in split[(split != 0) & (split != 1)].items():
            pos = f.index.get_loc(day)
            row = {"symbol": sym, "split": str(day.date()), "ratio": float(ratio)}
            after = f.index[f.index >= day + pd.DateOffset(months=12)]
            if pos < 1 or not len(after):
                row.update({"ok": False, "note": "no session before the split or none 12 months after it"})
                rows.append(row)
                continue
            before = f.index[pos - 1]
            y0 = trailing(before)
            local = trailing(day) / y0 if y0 > 0 else float("nan")
            year = trailing(after[0]) / y0 if y0 > 0 else float("nan")
            limit = abs(math.log(ratio)) / 2.0
            ok = all(np.isfinite(x) and x > 0 and abs(math.log(x)) <= limit for x in (local, year))
            row.update({"yield_before": y0, "session_before": str(before.date()), "year_after": str(after[0].date()),
                        "jump_local": local, "jump_year": year, "limit_ln": limit, "ok": bool(ok)})
            rows.append(row)
    return {"ok": all(r["ok"] for r in rows), "splits": rows, "until": until}


_inc.REGISTRY.update({CrossAssetStack.name: CrossAssetStack})
