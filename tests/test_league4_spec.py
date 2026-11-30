"""League 4, drafts D01 to D05: tests written from the drafts alone, by an independent spec tester. PAPER only.

Written on 2026-11-29 from research/drafts/league-4/D01 ... D05, the slate's README.md (with the lead's addendum)
and research/CONVENTIONS-STOCKS.md version 1.1 (sections 2, 3 and 9). qlab/stocks/panel.py and base.py were read
only to learn how a StockPanel and its rules view are built; engine.checked() and leak.check() are called for the
weight rules and the look-ahead test. The classes under test (qlab/stocks/rules.py, reached through
`make(strategy, params)`) and the builder's own tests (tests/test_league4_build.py) were not read, so a misreading
on either side shows up here as a disagreement. "D01 l.130" names a line of a draft as it read on 2026-11-29.

How each draft is pinned:
  - hand-built panels on real exchange sessions with 30-minute bars and prices placed by hand, whose holdings
    follow from the story each test tells (the universe U is often opened on chosen sessions only, so that the
    picks of one decision stand alone);
  - each draft's rule written again as plain Python loops (the oracles below, from the draft's text only),
    compared with the class on random panels with missing values, early closes, dividends, splits, halts and
    sector changes; every declared neighbour is run;
  - the weight rules of section 3 (0 to 1, a sum of at most 1, nothing beyond n_bars, entering only where U = 1;
    also through engine.checked) and the look-ahead test qlab.stocks.leak.check.

Readings where a draft leaves something open. Each test avoids the open case, or takes the reading named here:
  R1  D02's T(j) is carried forward over a missing return, so it is never "missing"; in D02's exit (l.117-118) only
      T*(d) can be missing. Panels for D02 exits never put a missing daily bar inside a held key's last 5 sessions.
  R2  D02's opens neighbour (l.160-167): the history needs r(j) finite for j = d-199 .. d (r(d) in place of y(d));
      U[d+1] = 1 is needed to buy (l.162). Whether U[d] = 1 is also needed is open: no test has U[d] != U[d+1] on a
      day the key qualifies. Which session's sigma60 ranks the places at an open is open (sigma60(d) or
      sigma60(d+1)): no opens test has more qualifiers than free places. A key sold at an open is not bought back
      at that same open (as "not sold at this close" in the baseline).
  R3  The neighbours' eligible sets: D01's raw neighbour keeps the baseline's eligible set (l.171: "with the same
      eligible set": sector, beta and the fund's formation must exist); D05's raw neighbour is read the same way.
  R4  D01's stress median (l.177-180) uses the panel's sessions d-252 .. d-1 (VIX[d-1] included), the ordinary
      median (the mean of the two middle values for an even count), and "above" is strict. A missing VIX close
      is not tested; the minimum of 60 sessions cannot bind on a panel whose betas need 80 earlier sessions.
  R5  D03's "a j* within the last 252 sessions" (l.144) is d - j* < 252; tests keep j* far from that edge.
      The high-yield median is the ordinary median, and "at or above" includes equality.
  R6  Months and the 120 beta sessions are counted on the panel's own sessions; every panel starts on the first
      session of a month, so this equals the exchange calendar.
  R7  Sector, U and the corporate actions are as the engine builds them: sector constant within a month; a
      `known["exdate"]` flag on exactly the sessions with a split, a dividend or a spin-off, unless a test says
      otherwise (D03's split read through the flag).
  R8  The 15:30 price P(d,k) (D01 l.110) is the close of the latest bar b <= L(d) whose close is a number; a bar
      whose open is missing but whose close is a number counts as a trade there.
"""
from __future__ import annotations

import importlib
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from qlab import cal
from qlab.stocks import engine, leak
from qlab.stocks.panel import FundRef, StockPanel

ROOT = Path(__file__).resolve().parents[1]
DRAFTS = ROOT / "research" / "drafts" / "league-4"
B = 13                                       # 30-minute bar slots of a full session
SECTOR_FUNDS = ("XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY")      # D01 l.112-113
W20 = 1.0 / 20
ATOL = 1e-12
NAN = math.nan
CAL = cal.sessions("2016-01-04", "2018-12-31")

DRAFT_FILES = {
    "D01": "D01-sector-residual-reversal.md",
    "D02": "D02-rsi2-pullback-in-uptrend.md",
    "D03": "D03-dividend-run-up.md",
    "D04": "D04-night-winners-at-night.md",
    "D05": "D05-trading-hours-residual-fall.md",
    "D06": "D06-night-winners-one-year.md",
    "D07": "D07-standardized-sector-residual-reversal.md",
    "D08": "D08-predicted-dividend-run-up.md",
}
# Each draft's front matter, copied by hand (test_params_are_the_drafts checks the copy against the files).
BASE = {
    "D01": ("sector_residual_reversal", {
        "bar_minutes": 30, "signal": "residual", "formation_sessions": 5, "hold_sessions": 5,
        "picks_per_session": 4, "max_positions": 20, "beta_window": 120, "beta_min_sessions": 80,
        "stress_only": False, "rising_sectors_only": False}),
    "D02": ("rsi2_pullback_uptrend", {
        "bar_minutes": 30, "rsi_sessions": 2, "rsi_entry_max": 5, "trend_filter": True, "trend_sma_sessions": 200,
        "exit_sma_sessions": 5, "max_hold_sessions": 10, "max_positions": 20, "rank_vol_sessions": 60,
        "trade_at": "close", "ibs_max": None}),
    "D03": ("dividend_run_up", {
        "bar_minutes": 30, "lead_sessions": 5, "exit_at": "last_cum_close", "cycle_min_sessions": 50,
        "cycle_max_sessions": 75, "max_positions": 20, "high_yield_only": False}),
    "D04": ("night_winners_night_only", {
        "bar_minutes": 30, "window_nights": 21, "min_present_share": 0.95, "picks": 20,
        "skip_exdate_nights": True}),
    "D05": ("trading_hours_residual_reversal", {
        "bar_minutes": 30, "component": "trading_hours", "signal": "residual", "formation_sessions": 5,
        "hold_sessions": 5, "picks_per_session": 4, "max_positions": 20, "beta_window": 120,
        "beta_min_sessions": 80}),
    # the second tries (no neighbours): D06 is D04's class, D07 is D01's class with a third signal
    "D06": ("night_winners_night_only", {
        "bar_minutes": 30, "window_nights": 252, "min_present_share": 0.95, "picks": 20,
        "skip_exdate_nights": True}),
    "D07": ("sector_residual_reversal", {
        "bar_minutes": 30, "signal": "standardized", "formation_sessions": 5, "hold_sessions": 5,
        "picks_per_session": 4, "max_positions": 20, "beta_window": 120, "beta_min_sessions": 80,
        "stress_only": False, "rising_sectors_only": False}),
    "D08": ("predicted_dividend_run_up", {
        "bar_minutes": 30, "predict_from": "four_quarters_back", "year_sessions": 252, "lead_sessions": 10,
        "max_hold_sessions": 10, "exit_at": "last_cum_close", "cycle_min_sessions": 50, "cycle_max_sessions": 75,
        "max_positions": 20}),
}
NEIGHBOURS = {
    "D01": {"raw": {"signal": "raw"}, "hold10": {"hold_sessions": 10, "picks_per_session": 2},
            "stress": {"stress_only": True}, "rising": {"rising_sectors_only": True}},
    "D02": {"no_trend": {"trend_filter": False}, "opens": {"trade_at": "open"}, "ibs": {"ibs_max": 0.25}},
    "D03": {"ex_close": {"exit_at": "ex_close"}, "high_yield": {"high_yield_only": True}},
    "D04": {"year": {"window_nights": 252}, "week": {"window_nights": 5}},
    "D05": {"raw": {"signal": "raw"}, "today": {"formation_sessions": 1},
            "hold10": {"hold_sessions": 10, "picks_per_session": 2}},
    "D06": {}, "D07": {}, "D08": {},
}
VARIANTS = [(dr, None) for dr in BASE] + [(dr, v) for dr in NEIGHBOURS for v in NEIGHBOURS[dr]]


# ====================================================================================================== the rules
def _rules():
    try:
        return importlib.import_module("qlab.stocks.rules")
    except ModuleNotFoundError as exc:
        if exc.name == "qlab.stocks.rules":
            pytest.skip("qlab/stocks/rules.py is not written yet")
        raise


def params_of(draft: str, variant: str | None = None, **over) -> dict:
    """The draft's params block, with a neighbour's params replacing only the keys it names."""
    params = dict(BASE[draft][1])
    if variant:
        params.update(NEIGHBOURS[draft][variant])
    params.update(over)
    return params


def rule(draft: str, variant: str | None = None, **over):
    return _rules().make(BASE[draft][0], params_of(draft, variant, **over))


def weights(strategy, panel: StockPanel) -> tuple[np.ndarray, np.ndarray]:
    W, N = strategy.weights(panel.for_rules())
    W, N = np.asarray(W, dtype=float), np.asarray(N, dtype=float)
    assert W.shape == panel.o.shape, f"W has shape {W.shape}; the panel needs {panel.o.shape}"
    assert N.shape == panel.O.shape, f"N has shape {N.shape}; the panel needs {panel.O.shape}"
    return W, N


# ====================================================================================================== markets
def sessions_from(start, n: int) -> pd.DatetimeIndex:
    i = CAL.searchsorted(pd.Timestamp(start))
    out = CAL[i:i + n]
    assert len(out) == n
    return out


def bar_arrays(O, P, C, n_bars, no_trade, blank=()):
    """Bars of every key: bars 0..L(d) walk in equal steps from the official open O to the 15:30 price P (bar L
    closes exactly at P), and the last bar runs from P to the official close C. A key with no trade by 15:30 has
    bars 0..L blank and trades only in the last bar. `blank` lists single (d, b, k) bars with no trade."""
    D, K = O.shape
    o = np.full((D, B, K), NAN)
    c = np.full((D, B, K), NAN)
    with np.errstate(all="ignore"):
        for d in range(D):
            L = int(n_bars[d]) - 2
            for b in range(L):
                c[d, b] = O[d] + (P[d] - O[d]) * ((b + 1) / (L + 1))
            c[d, L] = P[d]
            o[d, 0] = O[d]
            o[d, 1:L + 1] = c[d, 0:L]
            o[d, L + 1] = P[d]
            c[d, L + 1] = C[d]
            for k in np.flatnonzero(no_trade[d]):
                o[d, :L + 1, k] = NAN
                c[d, :L + 1, k] = NAN
                o[d, L + 1, k] = C[d, k]
    for d, b, k in blank:
        o[d, b, k] = NAN
        c[d, b, k] = NAN
    h, l = np.fmax(o, c), np.fmin(o, c)
    return o, h, l, c


class Market:
    """A made-up market on real exchange sessions. Each key's raw prices come from three returns a session:
    nt (close of d-1 to the open of d, as a total return: the open is put on the new share basis after the
    dividend, spin-off and split of d), u (open to the 15:30 price) and w (15:30 price to the official close).
    Funds the same, without corporate actions."""

    def __init__(self, keys, n_days: int, start="2016-01-04", funds=SECTOR_FUNDS):
        self.keys = list(keys)
        self.days = sessions_from(start, n_days)
        D, K = n_days, len(self.keys)
        self.D, self.K = D, K
        self.n_bars = np.array([7 if cal.is_early_close(x) else 13 for x in self.days], dtype=np.int64)
        self.nt, self.u, self.w = np.zeros((D, K)), np.zeros((D, K)), np.zeros((D, K))
        self.start_price = np.full(K, 100.0)
        self.fund_ret = {f: [np.zeros(D), np.zeros(D), np.zeros(D)] for f in funds}
        self.split, self.dividend, self.spin = np.ones((D, K)), np.zeros((D, K)), np.zeros((D, K))
        self.U = np.ones((D, K))
        self.sector = np.zeros((D, K))
        self.exdate = None                            # default: split != 1, dividend > 0 or spin-off > 0
        self.exdate_nan = []                          # (d, k) cells of known["exdate"] set to NaN
        self.no_trade = np.zeros((D, K), dtype=bool)  # no trade in bars 0..L(d)
        self.no_open = np.zeros((D, K), dtype=bool)   # the official open is missing (night and r of d undefined)
        self.no_close = np.zeros((D, K), dtype=bool)  # the official close is missing
        self.halted = np.zeros((D, K), dtype=bool)    # no daily bar and no bars
        self.fund_no_open = {f: np.zeros(D, dtype=bool) for f in funds}
        self.fund_night = {}                          # a fund's `night` placed by hand
        self.price_at = {}                            # (field, d, k) -> a raw price placed by hand (O, P or C)
        self.blank = []                               # (d, b, k) bars with no trade
        self.hl = {}                                  # (d, b, k) -> (high, low) of one bar
        self.vix = np.full(D, 20.0)

    def i(self, key: str) -> int:
        return self.keys.index(key)

    def at(self, day) -> int:
        return int(self.days.get_loc(pd.Timestamp(day)))

    # ---------------------------------------------------------------- planting moves
    def plant(self, key, d, night=0.0, by_1530=None, day=None):
        """Session d of `key`: the night return (total return), the move from the open to the 15:30 price and
        the move from the open to the official close (`day`; the same as by_1530 when not given)."""
        k = self.i(key)
        if by_1530 is None:
            by_1530 = 0.0 if day is None else day
        if day is None:
            day = by_1530
        self.nt[d, k], self.u[d, k], self.w[d, k] = night, by_1530, (1 + day) / (1 + by_1530) - 1

    def plant_fund(self, f, d, night=0.0, by_1530=None, day=None):
        if by_1530 is None:
            by_1530 = 0.0 if day is None else day
        if day is None:
            day = by_1530
        nt, u, w = self.fund_ret[f]
        nt[d], u[d], w[d] = night, by_1530, (1 + day) / (1 + by_1530) - 1

    # ---------------------------------------------------------------- prices and the panel
    def _path(self, nt, u, w, start, div=None, spin=None, split=None, halted=None):
        D = len(nt)
        O, P, C = np.full(D, NAN), np.full(D, NAN), np.full(D, NAN)
        level = float(start)
        for d in range(D):
            if d == 0:
                o = level
            else:
                cash = (div[d] if div is not None else 0.0) + (spin[d] if spin is not None else 0.0)
                o = (level - cash) / (split[d] if split is not None else 1.0) * (1 + nt[d])
            p = o * (1 + u[d])
            c = p * (1 + w[d])
            if halted is not None and halted[d]:
                continue
            O[d], P[d], C[d] = o, p, c
            level = c
        return O, P, C

    def prices(self):
        D, K = self.D, self.K
        O, P, C = np.full((D, K), NAN), np.full((D, K), NAN), np.full((D, K), NAN)
        for k in range(K):
            O[:, k], P[:, k], C[:, k] = self._path(self.nt[:, k], self.u[:, k], self.w[:, k], self.start_price[k],
                                                   self.dividend[:, k], self.spin[:, k], self.split[:, k],
                                                   self.halted[:, k])
        for (field, d, k), value in self.price_at.items():
            {"O": O, "P": P, "C": C}[field][d, k] = value
        return O, P, C

    def panel(self) -> StockPanel:
        D, K = self.D, self.K
        O, P, C = self.prices()
        o, h, l, c = bar_arrays(O, P, C, self.n_bars, self.no_trade | self.halted, self.blank)
        for (d, b, k), (hi, lo) in self.hl.items():
            h[d, b, k], l[d, b, k] = hi, lo
        v = np.where(np.isfinite(c), 100.0, 0.0)
        O = np.where(self.no_open, NAN, O)
        C = np.where(self.no_close, NAN, C)
        ref = {}
        for f, (nt, u, w) in self.fund_ret.items():
            fO, fP, fC = self._path(nt, u, w, 100.0)
            fo, fh, fl, fc = bar_arrays(fO[:, None], fP[:, None], fC[:, None], self.n_bars, np.zeros((D, 1), bool))
            fO = np.where(self.fund_no_open[f], NAN, fO)
            with np.errstate(all="ignore"):
                night = np.full(D, NAN)
                night[1:] = fO[1:] / fC[:-1] - 1
                day = fC / fO - 1
            if f in self.fund_night:
                night = np.asarray(self.fund_night[f], dtype=float)
            ref[f] = FundRef(fo[:, :, 0], fh[:, :, 0], fl[:, :, 0], fc[:, :, 0],
                             np.where(np.isfinite(fc[:, :, 0]), 100.0, 0.0), np.full((D, B), NAN),
                             fO, fC, night, day)
        exdate = self.exdate
        if exdate is None:
            exdate = ((self.split != 1) | (self.dividend > 0) | (self.spin > 0)).astype(float)
        exdate = np.asarray(exdate, dtype=float).copy()
        for d, k in self.exdate_nan:
            exdate[d, k] = NAN
        known = {"exdate": exdate, "early_close": (self.n_bars < 13).astype(float)}
        aux = {"VIX": np.asarray(self.vix, dtype=float).copy(), "rf": np.zeros(D)}
        return StockPanel(self.days, self.keys, o, h, l, c, v, O, C, self.n_bars.copy(), bar_minutes=30,
                          split=self.split.copy(), dividend=self.dividend.copy(), spin_value=self.spin.copy(),
                          U=self.U.copy(), sector=self.sector.copy(), ref=ref, known=known, aux=aux)


def split_day(g):
    """An open-to-close return g as (open to 15:30, 15:30 to close): half of the move by 15:30."""
    g = np.asarray(g, dtype=float)
    u = g / 2
    return u, (1 + g) / (1 + u) - 1


# ====================================================================================================== the drafts' terms
def median(values):
    s = sorted(values)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def fin(x) -> float:
    x = float(x)
    return x if math.isfinite(x) else NAN


class Facts:
    """The drafts' terms by plain loops over the panel's own arrays. Never calls the rule or its helpers."""

    def __init__(self, panel: StockPanel):
        self.p = panel
        self.D, self.K = panel.O.shape
        self.month0 = []
        first = 0
        for d in range(self.D):
            if d and (panel.days[d].year, panel.days[d].month) != (panel.days[d - 1].year, panel.days[d - 1].month):
                first = d
            self.month0.append(first)
        self._beta, self._r, self._tr = {}, None, None

    def L(self, d):                                      # D01 l.107: the last bar ending by 15:30
        return int(self.p.n_bars[d]) - 2

    def P(self, d, k):                                   # D01 l.110-111
        for b in range(self.L(d), -1, -1):
            x = float(self.p.c[d, b, k])
            if math.isfinite(x):
                return x
        return NAN

    def Pf(self, d, f):
        c = self.p.ref[f].c
        for b in range(self.L(d), -1, -1):
            x = float(c[d, b])
            if math.isfinite(x):
                return x
        return NAN

    # D01 l.115-119, D02 l.95-96
    def r(self, j, k):
        if j < 0:
            return NAN
        p = self.p
        return fin((1.0 + float(p.night[j, k])) * float(p.C[j, k]) / float(p.O[j, k]) - 1.0)

    def rf(self, j, f):
        if j < 0:
            return NAN
        x = self.p.ref[f]
        return fin((1.0 + float(x.night[j])) * float(x.C[j]) / float(x.O[j]) - 1.0)

    def y(self, d, k):
        p = self.p
        return fin((1.0 + float(p.night[d, k])) * self.P(d, k) / float(p.O[d, k]) - 1.0)

    def yf(self, d, f):
        x = self.p.ref[f]
        return fin((1.0 + float(x.night[d])) * self.Pf(d, f) / float(x.O[d]) - 1.0)

    # D05 l.116-119: same-session ratios
    def a(self, j, k):
        return NAN if j < 0 else fin(float(self.p.C[j, k]) / float(self.p.O[j, k]) - 1.0)

    def af(self, j, f):
        x = self.p.ref[f]
        return NAN if j < 0 else fin(float(x.C[j]) / float(x.O[j]) - 1.0)

    def x(self, d, k):
        return fin(self.P(d, k) / float(self.p.O[d, k]) - 1.0)

    def xf(self, d, f):
        return fin(self.Pf(d, f) / float(self.p.ref[f].O[d]) - 1.0)

    # formations: D01 l.120-122, D05 l.120-122
    def form(self, d, today, earlier, F):
        if d - F + 1 < 0:
            return NAN
        out = 1.0 + today(d)
        for j in range(d - F + 1, d):
            out *= 1.0 + earlier(j)
        return fin(out - 1.0)

    def R(self, d, k, F):
        return self.form(d, lambda d: self.y(d, k), lambda j: self.r(j, k), F)

    def Rf(self, d, f, F):
        return self.form(d, lambda d: self.yf(d, f), lambda j: self.rf(j, f), F)

    def Rd(self, d, k, F):
        return self.form(d, lambda d: self.x(d, k), lambda j: self.a(j, k), F)

    def Rdf(self, d, f, F):
        return self.form(d, lambda d: self.xf(d, f), lambda j: self.af(j, f), F)

    def beta(self, d, k, f, window=120, min_n=80):        # D01 l.123-126
        s0 = self.month0[d]
        key = (s0, k, f, window, min_n)
        if key not in self._beta:
            xs, ys = [], []
            for j in range(max(0, s0 - window), s0):
                xv, yv = self.rf(j, f), self.r(j, k)
                if math.isfinite(xv) and math.isfinite(yv):
                    xs.append(xv)
                    ys.append(yv)
            out = None
            if len(xs) >= min_n:
                mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
                sxx = sum((v - mx) ** 2 for v in xs)
                if sxx > 0:
                    out = sum((a - mx) * (b - my) for a, b in zip(xs, ys)) / sxx
            self._beta[key] = out
        return self._beta[key]

    def resid_sigma(self, d, k, f, window=120, min_n=80):
        """D07 Terms, "residual volatility": sigma1 = the sample standard deviation (n - 1) of
        u(j) = r(j) - beta x r_f(j) over the beta's sessions J(m,k); None when beta is undefined or sigma1 is not
        finite and above 0."""
        beta = self.beta(d, k, f, window, min_n)
        if beta is None:
            return None
        s0 = self.month0[d]
        us = []
        for j in range(max(0, s0 - window), s0):
            xv, yv = self.rf(j, f), self.r(j, k)
            if math.isfinite(xv) and math.isfinite(yv):
                us.append(yv - beta * xv)
        mu = sum(us) / len(us)
        s1 = math.sqrt(sum((u - mu) ** 2 for u in us) / (len(us) - 1))
        return s1 if math.isfinite(s1) and s1 > 0 else None

    def stress(self, d):                                 # D01 l.177-180
        vix = self.p.aux["VIX"]
        if d < 1:
            return False
        window = [float(vix[j]) for j in range(max(0, d - 252), d)]
        if len(window) < 60:
            return False
        v = float(vix[d - 1])
        return math.isfinite(v) and v > median(window)

    def strong_funds(self, d, F=21, top=4):              # D01 l.182-184
        vals = []
        for n, f in enumerate(SECTOR_FUNDS):
            if f in self.p.ref:
                R = self.Rf(d, f, F)
                if math.isfinite(R):
                    vals.append((-R, n, f))
        vals.sort()
        return {f for _, _, f in vals[:top]}

    # D02 l.97-113
    def returns(self):
        if self._r is None:
            self._r = [[self.r(j, k) for k in range(self.K)] for j in range(self.D)]
        return self._r

    def tr_index(self):
        """T, AvgUp and AvgDn (D x K lists) by D02's recursions, on true closes."""
        if self._tr is None:
            r = self.returns()
            T = [[1.0] * self.K for _ in range(self.D)]
            up = [[0.0] * self.K for _ in range(self.D)]
            dn = [[0.0] * self.K for _ in range(self.D)]
            for k in range(self.K):
                t, au, ad = 1.0, 0.0, 0.0
                for j in range(self.D):
                    prev = t
                    if math.isfinite(r[j][k]):
                        t = t * (1.0 + r[j][k])
                    delta = t - prev
                    au = (au + max(delta, 0.0)) / 2.0
                    ad = (ad + max(-delta, 0.0)) / 2.0
                    T[j][k], up[j][k], dn[j][k] = t, au, ad
            self._tr = (T, up, dn)
        return self._tr

    def tstar(self, d, k):
        T = self.tr_index()[0]
        return fin(T[d - 1][k] * (1.0 + self.y(d, k))) if d >= 1 else NAN

    def rsi_star(self, d, k):
        T, up, dn = self.tr_index()
        ts = self.tstar(d, k)
        delta = ts - T[d - 1][k]
        au = (up[d - 1][k] + max(delta, 0.0)) / 2.0
        ad = (dn[d - 1][k] + max(-delta, 0.0)) / 2.0
        return 50.0 if au == 0 and ad == 0 else 100.0 * au / (au + ad)

    def a200_star(self, d, k):
        T = self.tr_index()[0]
        return (self.tstar(d, k) + sum(T[j][k] for j in range(d - 199, d))) / 200.0

    def a5_star(self, d, k):
        T = self.tr_index()[0]
        return (self.tstar(d, k) + sum(T[j][k] for j in range(d - 4, d))) / 5.0

    def sigma(self, d, k, n=60, min_n=40):               # D02 l.112-113 (n - 1 in the denominator)
        r = self.returns()
        vals = [r[j][k] for j in range(max(0, d - n), d) if math.isfinite(r[j][k])]
        if len(vals) < min_n:
            return None
        m = sum(vals) / len(vals)
        return math.sqrt(sum((v - m) ** 2 for v in vals) / (len(vals) - 1))

    def ibs(self, d, k):                                 # D02 l.169-171
        L = self.L(d)
        hs = [float(self.p.h[d, b, k]) for b in range(L + 1) if math.isfinite(self.p.h[d, b, k])]
        ls = [float(self.p.l[d, b, k]) for b in range(L + 1) if math.isfinite(self.p.l[d, b, k])]
        if not hs or not ls:
            return NAN
        hi, lo = max(hs), min(ls)
        if not hi > lo:
            return NAN
        return (self.P(d, k) - lo) / (hi - lo)

    # D03 l.86-95
    def jstar(self, d, k):
        for j in range(d, -1, -1):
            if float(self.p.dividend[j, k]) > 0:
                return j
        return None

    def trailing_yield(self, d, k):
        js = self.jstar(d, k)
        if js is None:
            return NAN
        prod = 1.0
        for j in range(js + 1, d + 1):
            prod *= float(self.p.split[j, k])
        return fin(4.0 * float(self.p.dividend[js, k]) / (self.P(d, k) * prod))


# ====================================================================================================== oracles
def W_after_closes(N, panel):
    """W[d+1, b] = N[d] for every bar b < n_bars[d+1], 0 elsewhere (weights change only at closes)."""
    D, K = N.shape
    W = np.zeros((D, B, K))
    for d in range(1, D):
        W[d, :int(panel.n_bars[d])] = N[d - 1]
    return W


def oracle_reversal(panel, component="total", signal="residual", formation_sessions=5, hold_sessions=5,
                    picks_per_session=4, max_positions=20, beta_window=120, beta_min_sessions=80,
                    stress_only=False, rising_sectors_only=False, **_):
    """D01 (component "total") and D05 (component "trading_hours"), Rules steps 1 to 4 (D01 l.129-141)."""
    f = Facts(panel)
    D, K = f.D, f.K
    names = panel.keys
    F, H = formation_sessions, hold_sessions
    held: dict[int, int] = {}                            # key -> exit session
    N = np.zeros((D, K))
    for d in range(D):
        strong = f.strong_funds(d) if rising_sectors_only else None
        eligible = []
        for k in range(K):
            if panel.U[d, k] != 1:
                continue
            s = int(panel.sector[d, k])
            if not 0 <= s <= 8:
                continue
            fund = SECTOR_FUNDS[s]
            if fund not in panel.ref:
                continue
            beta = f.beta(d, k, fund, beta_window, beta_min_sessions)
            if beta is None:
                continue
            if component == "total":
                R, Rf = f.R(d, k, F), f.Rf(d, fund, F)
            else:
                R, Rf = f.Rd(d, k, F), f.Rdf(d, fund, F)
            if not (math.isfinite(R) and math.isfinite(Rf)):
                continue
            if strong is not None and fund not in strong:
                continue
            if signal == "standardized":                 # D07: z = e / sigma5, sigma5 = sqrt(5) x sigma1
                s1 = f.resid_sigma(d, k, fund, beta_window, beta_min_sessions)
                if s1 is None:
                    continue
                eligible.append(((R - beta * Rf) / (math.sqrt(5.0) * s1), names[k], k))
                continue
            eligible.append((R - beta * Rf if signal == "residual" else R, names[k], k))
        candidates = [e for e in eligible if not (e[2] in held and held[e[2]] > d)]
        picks = {k for _, _, k in sorted(candidates)[:picks_per_session]}
        if stress_only and not f.stress(d):
            picks = set()
        new = {}
        for k, ex in held.items():
            if ex > d:
                new[k] = ex
            elif k in picks:
                new[k] = d + H                           # renewed: nothing traded
        for k in picks:
            if k not in held:
                new[k] = d + H                           # bought in the closing auction of d
        held = new
        for k in held:
            N[d, k] = 1.0 / max_positions
    return N


def oracle_d02(panel, trend_filter=True, trade_at="close", ibs_max=None, rsi_entry_max=5, max_hold_sessions=10,
               max_positions=20, **_):
    """D02 Rules (l.115-127) and its neighbours (l.156-171). Returns (W, N)."""
    f = Facts(panel)
    D, K = f.D, f.K
    names = panel.keys
    r = f.returns()
    T, up, dn = f.tr_index()
    count = np.zeros((D + 1, K), dtype=np.int64)
    for j in range(D):
        count[j + 1] = count[j] + np.array([math.isfinite(r[j][k]) for k in range(K)])

    def history(k, a, b):                                # r finite on every session a .. b-1
        return a >= 0 and int(count[b, k] - count[a, k]) == b - a

    def order(d, k):
        s = f.sigma(d, k)
        return (1, 0.0, names[k]) if s is None else (0, -s, names[k])

    N = np.zeros((D, K))
    if trade_at == "close":
        held: dict[int, int] = {}                        # key -> session bought
        for d in range(D):
            sold = set()
            for k in sorted(held):
                if d == held[k] + max_hold_sessions:
                    sold.add(k)
                    continue
                ts = f.tstar(d, k)
                if math.isfinite(ts) and ts > f.a5_star(d, k) * (1 + 1e-7):
                    sold.add(k)
            for k in sold:
                del held[k]
            quals = []
            for k in range(K):
                if k in held or k in sold or panel.U[d, k] != 1 or not history(k, d - 199, d):
                    continue
                ts = f.tstar(d, k)
                if not math.isfinite(ts):
                    continue
                if trend_filter and not ts > f.a200_star(d, k) * (1 + 1e-7):
                    continue
                if not f.rsi_star(d, k) <= rsi_entry_max:
                    continue
                if ibs_max is not None and not f.ibs(d, k) < ibs_max:
                    continue
                quals.append(k)
            free = max_positions - len(held)
            for k in sorted(quals, key=lambda k: order(d, k))[:max(free, 0)]:
                held[k] = d
            for k in held:
                N[d, k] = 1.0 / max_positions
        return W_after_closes(N, panel), N

    # the opens neighbour: signals after the official close of d, trades in the opening auction of d+1
    W = np.zeros((D, B, K))
    held = {}                                            # key -> signal session s (bought at the open of s+1)
    spans = []                                           # (key, first session held, session sold at its open)
    for d in range(D - 1):
        sell = set()
        for k in sorted(held):
            s = held[k]
            if d == s + max_hold_sessions:
                sell.add(k)
                continue
            a5 = sum(T[j][k] for j in range(d - 4, d + 1)) / 5.0
            if T[d][k] > a5 * (1 + 1e-7):
                sell.add(k)
        quals = []
        for k in range(K):
            if k in held or panel.U[d + 1, k] != 1 or not history(k, d - 199, d + 1):
                continue
            if trend_filter:
                a200 = sum(T[j][k] for j in range(d - 199, d + 1)) / 200.0
                if not T[d][k] > a200 * (1 + 1e-7):
                    continue
            au, ad = up[d][k], dn[d][k]
            rsi = 50.0 if au == 0 and ad == 0 else 100.0 * au / (au + ad)
            if not rsi <= rsi_entry_max:
                continue
            quals.append(k)
        for k in sell:
            spans.append((k, held.pop(k) + 1, d + 1))
        free = max_positions - len(held)
        for k in sorted(quals, key=lambda k: order(d, k))[:max(free, 0)]:
            held[k] = d
    for k, s in held.items():
        spans.append((k, s + 1, D))
    for k, first, sold_at in spans:
        for d in range(first, sold_at):
            W[d, :int(panel.n_bars[d]), k] = 1.0 / max_positions
            N[d, k] = 1.0 / max_positions
    return W, N


def oracle_d03(panel, exit_at="last_cum_close", lead_sessions=5, cycle_min_sessions=50, cycle_max_sessions=75,
               max_positions=20, high_yield_only=False, **_):
    """D03 Rules (l.97-111) and neighbours (l.136-145)."""
    f = Facts(panel)
    D, K = f.D, f.K
    names = panel.keys
    ex = panel.known["exdate"]
    hold = lead_sessions - 1 if exit_at == "last_cum_close" else lead_sessions
    held: dict[int, int] = {}                            # key -> exit session
    N = np.zeros((D, K))
    for d in range(D):
        for k in [k for k, e in held.items() if e == d]:
            del held[k]                                  # sold in the closing auction of d
        candidates = []
        if d + lead_sessions < D:
            ref = None
            for k in range(K):
                if panel.U[d, k] != 1 or k in held or not math.isfinite(f.P(d, k)):
                    continue
                if ex[d + lead_sessions, k] != 1 or any(ex[j, k] != 0 for j in range(d + 1, d + lead_sessions)):
                    continue
                js = f.jstar(d, k)
                if js is None or not cycle_min_sessions <= d + lead_sessions - js <= cycle_max_sessions:
                    continue
                Y = f.trailing_yield(d, k)
                if high_yield_only:
                    if ref is None:
                        ref = []
                        for q in range(K):
                            jq = f.jstar(d, q)
                            if panel.U[d, q] == 1 and math.isfinite(f.P(d, q)) and jq is not None and d - jq < 252:
                                ref.append(f.trailing_yield(d, q))
                    if not Y >= median(ref):
                        continue
                candidates.append((-Y, names[k], k))
        free = max_positions - len(held)
        for _, _, k in sorted(candidates)[:max(free, 0)]:
            held[k] = d + hold
        for k in held:
            N[d, k] = 1.0 / max_positions
    return N


def oracle_d04(panel, window_nights=21, min_present_share=0.95, picks=20, skip_exdate_nights=True, **_):
    """D04 Rules (l.84-97). Returns N (W is 0)."""
    f = Facts(panel)
    D, K = f.D, f.K
    names = panel.keys
    need = {21: 20, 252: 240, 5: 5}[window_nights]                  # D04 l.87-89
    assert need == math.ceil(min_present_share * window_nights)
    ex = panel.known["exdate"]
    N = np.zeros((D, K))
    for d in range(D - 1):                                          # session d+1 must exist
        eligible = []
        for k in range(K):
            if panel.U[d, k] != 1 or not math.isfinite(f.P(d, k)):
                continue
            vals = [float(panel.night[j, k]) for j in range(max(0, d - window_nights + 1), d + 1)]
            vals = [v for v in vals if math.isfinite(v)]
            if len(vals) < need:
                continue
            if skip_exdate_nights and ex[d + 1, k] != 0:
                continue
            eligible.append((-sum(vals) / len(vals), names[k], k))
        for _, _, k in sorted(eligible)[:picks]:
            N[d, k] = 1.0 / 20
    return N


def dividend_sessions(panel, d, k, n=4):
    """D08 Terms: the n latest sessions j <= d with dividend[j,k] > 0, latest first (fewer if the panel has fewer)."""
    out = []
    for j in range(d, -1, -1):
        if float(panel.dividend[j, k]) > 0:
            out.append(j)
            if len(out) == n:
                break
    return out


def oracle_d08(panel, year_sessions=252, lead_sessions=10, max_hold_sessions=10, cycle_min_sessions=50,
               cycle_max_sessions=75, max_positions=20, **_):
    """D08 Rules (l.130-160): exits on tomorrow's flag or the ten-session cap; entries ten sessions before
    p = D4 + 252; places by D1's trailing yield."""
    f = Facts(panel)
    D, K = f.D, f.K
    names = panel.keys
    ex = panel.known["exdate"]
    held: dict[int, int] = {}                            # key -> session bought
    N = np.zeros((D, K))
    for d in range(D):
        sold = set()
        if d + 1 < D:                                    # on the panel's last session nothing is sold
            for k, e in held.items():
                if ex[d + 1, k] == 1 or d == e + max_hold_sessions:
                    sold.add(k)
        for k in sold:
            del held[k]
        candidates = []
        if d + 1 < D:
            for k in range(K):
                if k in held or k in sold or panel.U[d, k] != 1 or not math.isfinite(f.P(d, k)):
                    continue
                divs = dividend_sessions(panel, d, k)
                if len(divs) < 4:
                    continue
                d1, d4 = divs[0], divs[3]
                pred = d4 + year_sessions
                if d != pred - lead_sessions or not cycle_min_sessions <= pred - d1 <= cycle_max_sessions:
                    continue
                if not ex[d + 1, k] == 0:                # NaN blocks too
                    continue
                prod = 1.0
                for j in range(d1 + 1, d + 1):
                    prod *= float(panel.split[j, k])
                candidates.append((-4.0 * float(panel.dividend[d1, k]) / (f.P(d, k) * prod), names[k], k))
        free = max_positions - len(held)
        for _, _, k in sorted(candidates)[:max(free, 0)]:
            held[k] = d
        for k in held:
            N[d, k] = 1.0 / max_positions
    return N


def oracle(draft, variant, panel):
    p = params_of(draft, variant)
    if draft == "D06":
        return np.zeros(panel.o.shape), oracle_d04(panel, **p)
    if draft == "D07":
        N = oracle_reversal(panel, component="total", **p)
        return W_after_closes(N, panel), N
    if draft == "D08":
        N = oracle_d08(panel, **p)
        return W_after_closes(N, panel), N
    if draft == "D01":
        N = oracle_reversal(panel, component="total", **p)
        return W_after_closes(N, panel), N
    if draft == "D05":
        N = oracle_reversal(panel, **p)
        return W_after_closes(N, panel), N
    if draft == "D02":
        return oracle_d02(panel, **p)
    if draft == "D03":
        N = oracle_d03(panel, **p)
        return W_after_closes(N, panel), N
    N = oracle_d04(panel, **p)
    return np.zeros(panel.o.shape), N


# ====================================================================================================== comparing
def held_on(N, panel, d) -> list[str]:
    return sorted(panel.keys[k] for k in np.flatnonzero(np.abs(N[d]) > 1e-12))


def bought_on(N, panel, d) -> list[str]:
    before = N[d - 1] if d else np.zeros(N.shape[1])
    return sorted(panel.keys[k] for k in np.flatnonzero((N[d] > 1e-12) & (before <= 1e-12)))


def held_days(N, panel, key) -> list[int]:
    return [int(d) for d in np.flatnonzero(N[:, panel.keys.index(key)] > 1e-12)]


def assert_same(got, want, panel, label):
    """Weights equal to 1e-12; on a difference, say where and what each side holds."""
    Wg, Ng = got
    Ww, Nw = want
    bad = ~np.isclose(Ng, Nw, rtol=0.0, atol=ATOL)
    if bad.any():
        d = int(np.flatnonzero(bad.any(axis=1))[0])
        keys = [panel.keys[k] for k in np.flatnonzero(bad[d])]
        raise AssertionError(
            f"{label}: N first differs at session {d} ({panel.days[d].date()}) in {keys}: the rule holds "
            f"{held_on(Ng, panel, d)}, the draft holds {held_on(Nw, panel, d)} (the session before: rule "
            f"{held_on(Ng, panel, d - 1) if d else []}, draft {held_on(Nw, panel, d - 1) if d else []}); weights "
            f"{[float(Ng[d, k]) for k in np.flatnonzero(bad[d])]} against {[float(Nw[d, k]) for k in np.flatnonzero(bad[d])]}")
    badw = ~np.isclose(Wg, Ww, rtol=0.0, atol=ATOL)
    if badw.any():
        d, b, k = (int(x) for x in np.argwhere(badw)[0])
        raise AssertionError(f"{label}: W first differs at session {d} ({panel.days[d].date()}) bar {b} in "
                             f"{panel.keys[k]}: {Wg[d, b, k]} against {Ww[d, b, k]}")


def check_weight_rules(W, N, panel, label=""):
    """CONVENTIONS-STOCKS.md section 3: finite, 0 to 1, a sum of at most 1 in every bar and night, nothing beyond
    n_bars, and a weight rises (in time order: bars, then the night) only where U = 1 that session."""
    assert np.isfinite(W).all() and np.isfinite(N).all(), f"{label}: weights that are not numbers"
    assert W.min() >= -1e-12 and N.min() >= -1e-12, f"{label}: negative weights"
    assert W.max() <= 1 + 1e-12 and N.max() <= 1 + 1e-12, f"{label}: a weight above 1"
    assert (W.sum(axis=2) <= 1 + 1e-9).all() and (N.sum(axis=1) <= 1 + 1e-9).all(), f"{label}: leverage"
    beyond = np.arange(B)[None, :] >= panel.n_bars[:, None]
    assert (W[beyond] == 0).all(), f"{label}: weight beyond the session's last bar"
    prev = np.zeros(N.shape[1])
    for d in range(N.shape[0]):
        for b in range(int(panel.n_bars[d])):
            rise = W[d, b] > prev + 1e-12
            assert not (rise & (panel.U[d] != 1)).any(), f"{label}: entry outside U at {panel.days[d].date()} bar {b}"
            prev = W[d, b]
        rise = N[d] > prev + 1e-12
        assert not (rise & (panel.U[d] != 1)).any(), f"{label}: entry outside U at the close of {panel.days[d].date()}"
        prev = N[d]
    engine.checked(W, N, panel)                          # the engine's own check raises ValueError on any breach


# ====================================================================================================== random markets
def shuffled_keys(prefix: str, n: int, rng) -> list[str]:
    names = [f"{prefix}{i:02d}" for i in range(n)]
    return [names[i] for i in rng.permutation(n)]          # the column order is not the name order


def random_reversal_market(seed=5, n_days=240, n_keys=24, extras=True) -> Market:
    """Sector funds and stocks with random returns from 2016-01-04 (2016-11-25 is an early close, session 227):
    each key moves with its sector fund (a random beta) plus noise. With `extras`: a key with no sector, a key
    whose sector changes on 1 July, a key with no sector in June, keys out of the universe for a month and on
    single sessions, sessions with no trade by 15:30, missing opens, a halt, a fund's missing open, dividends and
    a split (total-return nights), and a VIX that wanders."""
    rng = np.random.default_rng(seed)
    keys = shuffled_keys("R", n_keys, rng)
    m = Market(keys, n_days)
    D = n_days
    for f in SECTOR_FUNDS:
        m.fund_ret[f] = [rng.normal(0, 0.004, D), rng.normal(0, 0.007, D), rng.normal(0, 0.002, D)]
    sector_of = rng.integers(0, 9, n_keys)
    for k in range(n_keys):
        beta = rng.uniform(0.4, 1.6)
        fn, fu, fw = m.fund_ret[SECTOR_FUNDS[sector_of[k]]]
        m.sector[:, k] = sector_of[k]
        m.nt[:, k] = beta * fn + rng.normal(0, 0.006, D)
        m.u[:, k] = beta * fu + rng.normal(0, 0.010, D)
        m.w[:, k] = beta * fw + rng.normal(0, 0.003, D)
    m.vix = 18 + 4 * np.sin(np.arange(D) / 4.0) + rng.normal(0, 1.0, D)      # above its median about half the time
    if extras:
        june, july = m.at("2016-06-01"), m.at("2016-07-01")
        m.sector[:, m.i("R00")] = -1
        m.sector[july:, m.i("R01")] = (sector_of[m.i("R01")] + 4) % 9
        m.sector[june:july, m.i("R02")] = -1
        m.U[june:july, m.i("R03")] = 0
        m.U[rng.integers(80, D, 30), rng.integers(0, n_keys, 30)] = 0
        m.no_trade[rng.integers(80, D, 25), rng.integers(0, n_keys, 25)] = True
        m.no_open[rng.integers(60, D, 10), rng.integers(0, n_keys, 10)] = True
        m.halted[110:112, m.i("R04")] = True
        m.fund_no_open["XLK"][120] = True
        for k in rng.choice(n_keys, 8, replace=False):
            for d in rng.choice(np.arange(60, D), 2, replace=False):
                m.dividend[d, k] = rng.uniform(0.3, 2.0)
        m.split[min(130, D - 1), m.i("R05")] = 2.0
    return m


def random_pullback_market(seed=9, n_days=300, n_keys=26, leavers_return=True) -> Market:
    """Stocks drifting with noise from 2016-01-04, and six market-wide pullbacks (three falling sessions, the
    third read at 15:30) after session 206, so that many keys qualify together and the 20 places fill. Added:
    no trade by 15:30 on some sessions, missing opens early on (gaps that leave the 200-session window later),
    dividends, a split, keys out of the universe (with `leavers_return` False, a key leaves for good instead)."""
    rng = np.random.default_rng(seed)
    keys = shuffled_keys("P", n_keys, rng)
    m = Market(keys, n_days)
    D = n_days
    for k in range(n_keys):
        g = rng.normal(0.0015, rng.uniform(0.004, 0.02), D)
        g[0] = 0.0
        m.nt[:, k] = 0.3 * g
        m.u[:, k] = 0.6 * g + rng.normal(0, 0.002, D)
        m.w[:, k] = 0.1 * g + rng.normal(0, 0.002, D)
    for t in rng.choice(np.arange(206, D - 12), 6, replace=False):
        for k in range(n_keys):
            size = rng.uniform(0.008, 0.04)
            for d in (t - 2, t - 1, t):
                m.nt[d, k], m.u[d, k], m.w[d, k] = -0.3 * size, -0.6 * size, -0.1 * size
    m.no_trade[rng.integers(200, D, 30), rng.integers(0, n_keys, 30)] = True
    m.no_open[rng.integers(5, 60, 4), rng.integers(0, n_keys, 4)] = True
    for k in rng.choice(n_keys, 6, replace=False):
        for d in rng.choice(np.arange(150, D), 2, replace=False):
            m.dividend[d, k] = rng.uniform(0.5, 3.0)
    m.split[min(240, D - 1), 0] = 2.0
    if leavers_return:
        m.U[m.at("2016-11-01"):m.at("2016-12-01"), 1] = 0
        m.U[rng.integers(200, D, 20), rng.integers(0, n_keys, 20)] = 0
    else:
        m.U[min(260, D - 1):, 1] = 0
    return m


def random_dividend_market(seed=13, n_days=280, n_keys=26) -> Market:
    """Stocks with dividends: most on one shared quarterly calendar (so that more than 20 events fall on the
    same session and the yield ranking decides), two monthly payers, a semi-annual payer with a special dividend
    60 sessions after one, a quarterly payer of its own; a split 60 sessions after a dividend (bought by mistake,
    as D03 says), sessions with no trade by 15:30, keys out of the universe."""
    rng = np.random.default_rng(seed)
    keys = shuffled_keys("Q", n_keys, rng)
    m = Market(keys, n_days)
    D = n_days
    for k in range(n_keys):
        g = rng.normal(0.0003, 0.01, D)
        g[0] = 0.0
        m.nt[:, k], m.u[:, k], m.w[:, k] = 0.3 * g, 0.6 * g, 0.1 * g
    shared = [12, 75, 139, 201, 264]
    names = sorted(keys)
    for n, name in enumerate(names):
        k = m.i(name)
        amount = rng.uniform(0.3, 1.6)
        if n < n_keys - 4:
            sessions = shared
        elif n == n_keys - 4 or n == n_keys - 3:
            sessions = list(range(int(rng.integers(1, 21)), D, 21))
        elif n == n_keys - 2:
            s0 = int(rng.integers(1, 30))
            sessions = [s0, s0 + 126, s0 + 186]
        else:
            s, sessions = int(rng.integers(1, 40)), []
            while s < D:
                sessions.append(s)
                s += int(rng.integers(58, 69))
        for s in sessions:
            if 0 < s < D:
                m.dividend[s, k] = round(amount * rng.uniform(0.9, 1.1), 4)
    if D > 135:
        m.split[135, m.i(names[0])] = 2.0               # 60 sessions after its dividend of session 75
        m.no_trade[134, m.i(names[1])] = True
        m.U[134, m.i(names[4])] = 0
    if D > 196:
        m.no_trade[196, [m.i(names[2]), m.i(names[3])]] = True
        m.U[m.at("2016-09-01"):m.at("2016-10-03"), m.i(names[5])] = 0
    m.U[rng.integers(1, D, 25), rng.integers(0, n_keys, 25)] = 0
    return m


def random_night_market(seed=17, n_days=90, n_keys=26, start="2016-10-03") -> Market:
    """Random nights (each key with its own mean) and days from 2016-10-03 (2016-11-25 is an early close):
    missing opens (missing nights), a halt, no trade by 15:30, keys out of the universe on single sessions,
    dividends and a split (ex-date nights, and past ex-dates inside the window)."""
    rng = np.random.default_rng(seed)
    keys = shuffled_keys("N", n_keys, rng)
    m = Market(keys, n_days, start)
    D = n_days
    for k in range(n_keys):
        mu = rng.normal(0.0005, 0.0008)
        m.nt[:, k] = rng.normal(mu, 0.006, D)
        m.u[:, k] = rng.normal(-mu, 0.01, D)
        m.w[:, k] = rng.normal(0, 0.003, D)
    m.no_open[rng.integers(1, D, 20), rng.integers(0, n_keys, 20)] = True
    m.halted[min(50, D - 3):min(52, D - 1), 3] = True
    m.no_trade[rng.integers(1, D, 15), rng.integers(0, n_keys, 15)] = True
    m.U[rng.integers(1, D, 25), rng.integers(0, n_keys, 25)] = 0
    for k in rng.choice(n_keys, 10, replace=False):
        m.dividend[int(rng.integers(5, D)), k] = rng.uniform(0.3, 1.5)
    m.split[min(60, D - 1), 5] = 3.0
    return m


def random_predicted_market(seed=43, n_days=330, n_keys=30, start="2016-01-04") -> Market:
    """Payers for D08 from 2016-01-04: all but four keys are quarterly payers on one calendar (63 sessions apart
    from session 3, so that 22 of them are candidates on session 245 and the 20 places decide), with the actual next dividends a little early, on time,
    late or missing; a monthly payer, a payer with three dividends only, a semi-annual payer with a special one, a
    payer of its own phase. Added: splits inside holding windows, NaN flags, keys out of the universe, sessions with
    no trade by 15:30, a halt, an early close (2016-11-25, session 227)."""
    rng = np.random.default_rng(seed)
    keys = shuffled_keys("V", n_keys, rng)
    m = Market(keys, n_days, start)
    D = n_days
    for k in range(n_keys):
        g = rng.normal(0.0003, 0.01, D)
        g[0] = 0.0
        m.nt[:, k], m.u[:, k], m.w[:, k] = 0.3 * g, 0.6 * g, 0.1 * g
    names = sorted(keys)
    for n, name in enumerate(names):
        k = m.i(name)
        amount = rng.uniform(0.3, 1.6)
        if n < n_keys - 4:
            sessions = [3 + 63 * i for i in range(6)]
            sessions[4] += int(rng.choice([-6, -3, -1, 0, 0, 0, 1, 2, 30]))     # the predicted one: early .. late
            sessions[5] += int(rng.choice([-2, 0, 0, 1]))
        elif n == n_keys - 4:
            sessions = list(range(int(rng.integers(1, 21)), D, 21))
        elif n == n_keys - 3:
            sessions = [3, 66, 129]
        elif n == n_keys - 2:
            s0 = int(rng.integers(1, 30))
            sessions = [s0, s0 + 126, s0 + 186, s0 + 252]
        else:
            s, sessions = int(rng.integers(1, 40)), []
            while s < D:
                sessions.append(s)
                s += int(rng.integers(58, 69))
        for x in sessions:
            if 0 < x < D:
                m.dividend[x, k] = round(amount * rng.uniform(0.9, 1.1), 4)
    if D > 260:
        m.split[250, m.i(names[0])] = 2.0                    # inside the window that opens on 245
        m.split[246, m.i(names[1])] = 3.0                    # flagged the session after an entry day
        m.exdate_nan += [(249, m.i(names[2])), (246, m.i(names[3]))]
        m.U[245, m.i(names[4])] = 0
        m.no_trade[245, m.i(names[5])] = True
        m.halted[252, m.i(names[6])] = True
    m.U[rng.integers(1, D, 25), rng.integers(0, n_keys, 25)] = 0
    return m


_PANELS: dict = {}


def cached(name: str, make):
    if name not in _PANELS:
        _PANELS[name] = make().panel()
    return _PANELS[name]


def random_panel(draft: str, variant: str | None) -> StockPanel:
    """The random panel each draft's oracle comparison runs on."""
    if draft in ("D01", "D05", "D07"):
        return cached("reversal", random_reversal_market)
    if draft == "D08":
        return cached("predicted", random_predicted_market)
    if draft == "D02":
        if variant == "opens":
            return cached("pullback-opens", lambda: random_pullback_market(seed=19, n_keys=18, leavers_return=False))
        return cached("pullback", random_pullback_market)
    if draft == "D03":
        return cached("dividend", random_dividend_market)
    if variant == "year" or draft == "D06":
        return cached("night-year", lambda: random_night_market(seed=23, n_days=290, start="2016-01-04"))
    return cached("night", random_night_market)


# ====================================================================================================== hand-built markets
def calm_market(keys, sectors=None, betas=None, n_days=150, calm_from=103, seed=21, start="2016-01-04") -> Market:
    """Random fund returns before session `calm_from` (the betas' history) and flat prices from it on. Every
    night is 0 and key k's open-to-close return is betas[k] (default 1) times its fund's (sector default 2, XLF),
    so its beta is betas[k] up to rounding. U is 0 everywhere: each test opens the universe on its own sessions,
    so that one decision's picks stand alone; a bought key then runs to its exit session and is sold."""
    m = Market(keys, n_days, start)
    rng = np.random.default_rng(seed)
    g_of = {}
    for f in SECTOR_FUNDS:
        g = rng.normal(0.0, 0.01, n_days)
        g[0] = 0.0
        g[calm_from:] = 0.0
        g_of[f] = g
        m.fund_ret[f][1][:], m.fund_ret[f][2][:] = split_day(g)
    for k, key in enumerate(m.keys):
        s = (sectors or {}).get(key, 2)
        m.sector[:, k] = s
        if s >= 0:
            g = (betas or {}).get(key, 1.0) * g_of[SECTOR_FUNDS[s]]
        else:
            g = rng.normal(0.0, 0.01, n_days)
            g[0] = 0.0
            g[calm_from:] = 0.0
        m.u[:, k], m.w[:, k] = split_day(g)
    m.U[:] = 0.0
    return m


def noisy_market(keys, noise=None, sectors=None, betas=None, drift=None, n_days=160, calm_from=125, seed=21) -> Market:
    """calm_market, with each key's own open-to-close noise (noise[key], a daily standard deviation, default 0.01)
    and drift (drift[key], default 0) added before `calm_from`, so that its residual volatility sigma1 is about
    noise[key]. A key with noise 0 and no drift is flat there: r = 0 exactly, beta 0 and sigma1 0."""
    m = calm_market(keys, sectors=sectors, betas=betas, n_days=n_days, calm_from=calm_from, seed=seed)
    rng = np.random.default_rng(seed + 1000)
    for k, key in enumerate(m.keys):
        u, w = m.u[:, k], m.w[:, k]
        g = (1 + u) * (1 + w) - 1                       # the beta part placed by calm_market
        s = (noise or {}).get(key, 0.01)
        extra = rng.normal(0.0, 1.0, n_days) * s + (drift or {}).get(key, 0.0)
        extra[0] = 0.0
        extra[calm_from:] = 0.0
        if s == 0 and not (drift or {}).get(key, 0.0):
            g = np.zeros(n_days)
        m.u[:, k], m.w[:, k] = split_day(g + extra)
    return m


def fillers(m, keys, d, step=-0.01):
    """Keys whose session d moves step, 2 x step, ... (open to close, all of it by 15:30)."""
    for n, key in enumerate(keys):
        m.plant(key, d, day=step * (n + 1))


def uptrend_market(keys, n_days=230, drift=0.003, start="2016-01-04") -> Market:
    """Every key rises `drift` a session, all of it by 15:30 and no night move: AvgDn stays 0, RSI* is 100."""
    m = Market(keys, n_days, start)
    m.u[1:] = drift
    return m


def pullback(m, key, t, falls=(-0.01, -0.01, -0.03)):
    """Falls on sessions t-2 and t-1 (to the close) and on t (by 15:30, closing there). After a steady rise the
    default gives RSI* of about 9 on t-1 (not yet a signal) and about 2 on t."""
    for d, g in zip((t - 2, t - 1, t), falls):
        m.plant(key, d, by_1530=g)


def run_both(draft, variant, panel, label=""):
    """The rule's weights, after checking them against the oracle and the weight rules."""
    got = weights(rule(draft, variant), panel)
    assert_same(got, oracle(draft, variant, panel), panel, label or f"{draft} {variant or 'baseline'}")
    check_weight_rules(*got, panel, label)
    return got


# ====================================================================================================== all drafts
def front_matter(draft: str) -> dict:
    text = (DRAFTS / DRAFT_FILES[draft]).read_text()
    assert text.startswith("---")
    return yaml.safe_load(text.split("---", 2)[1])


@pytest.mark.parametrize("draft", list(BASE))
def test_params_are_the_drafts(draft):
    """The params copied into this file are each draft's front matter: the strategy name, the params block and
    the neighbours' params in their declared order."""
    if not (DRAFTS / DRAFT_FILES[draft]).exists():
        pytest.skip("the draft has moved")
    fm = front_matter(draft)
    assert fm["strategy"] == BASE[draft][0]
    assert fm["params"] == BASE[draft][1]
    assert [n["params"] for n in fm["neighbors"]] == list(NEIGHBOURS[draft].values())


@pytest.mark.parametrize("draft,variant", VARIANTS)
def test_make_builds_every_variant_with_its_params(draft, variant):
    s = rule(draft, variant)
    assert callable(getattr(s, "weights", None))
    assert getattr(s, "bar_minutes", 30) == 30
    params = getattr(s, "params", None)
    if params is not None:
        for key, value in params_of(draft, variant).items():
            assert params.get(key) == value, f"{key}: {params.get(key)!r} against the draft's {value!r}"


@pytest.mark.parametrize("draft,variant", VARIANTS)
def test_matches_the_draft_on_a_random_panel(draft, variant):
    """Every variant, against the plain-Python reading of its draft, on a random panel with missing values,
    early closes, corporate actions and universe changes (see the random_*_market docstrings)."""
    panel = random_panel(draft, variant)
    W, N = run_both(draft, variant, panel)
    assert N.sum() > 0, "the panel never makes the rule trade: the comparison would prove nothing"


@pytest.mark.parametrize("draft,variant", VARIANTS)
def test_weights_obey_the_engine_rules(draft, variant):
    """Section 3: 0 to 1, a sum of at most 1, nothing beyond n_bars, entering only where U = 1; and every
    position is 1/20 (or 0) and at most 20 are held (each draft's Position size)."""
    panel = random_panel(draft, variant)
    W, N = weights(rule(draft, variant), panel)
    check_weight_rules(W, N, panel, f"{draft} {variant}")
    for X in (W, N):
        nz = X[np.abs(X) > 1e-12]
        assert np.allclose(nz, W20, rtol=0, atol=1e-12), f"weights other than 1/20: {sorted(set(nz.round(6)))[:5]}"
    assert (np.count_nonzero(N > 1e-12, axis=1) <= 20).all()


def leak_panel(draft: str, variant: str | None) -> StockPanel:
    if draft == "D08":
        return cached("leak-predicted", lambda: random_predicted_market(seed=47, n_days=262, n_keys=24))
    if draft == "D06":
        return cached("leak-night-year", lambda: random_night_market(seed=37, n_days=258, n_keys=22, start="2016-01-04"))
    if draft in ("D01", "D05", "D07"):
        return cached("leak-reversal", lambda: random_reversal_market(seed=31, n_days=128, n_keys=10))
    if draft == "D02":
        return cached("leak-pullback-" + str(variant == "opens"),
                      lambda: random_pullback_market(seed=33, n_days=232, n_keys=10, leavers_return=variant != "opens"))
    if draft == "D03":
        return cached("leak-dividend", lambda: random_dividend_market(seed=35, n_days=150, n_keys=24))
    if variant == "year":
        return cached("leak-night-year", lambda: random_night_market(seed=37, n_days=258, n_keys=22, start="2016-01-04"))
    return cached("leak-night", lambda: random_night_market(seed=37, n_days=48, n_keys=22))


@pytest.mark.parametrize("draft,variant", VARIANTS)
def test_passes_the_look_ahead_test(draft, variant):
    """qlab.stocks.leak.check (CONVENTIONS-STOCKS.md section 3) on a synthetic panel on which the rule trades."""
    panel = leak_panel(draft, variant)
    strategy = rule(draft, variant)
    out = leak.check(strategy, panel, n_points=9, deep_days=2, idle_days=1, max_change_points=36, seed=5)
    assert out["ok"], out["failures"][:4]
    assert out["change_points_total"] > 0, "the rule never trades on this panel: the test would prove nothing"


# ====================================================================================================== D01 and D05
# Most D01 stories hold for D05 too: the moves they plant are made during trading hours (nights 0), where D05's
# trading-hours residual equals D01's total-return residual. Stories about nights are told separately.
REVERSAL = ["D01", "D05"]
JUNE15 = "2016-06-15"


def reversal_weights(draft, variant, panel, label):
    got = weights(rule(draft, variant), panel)
    want = oracle(draft, variant, panel)
    return got, want


@pytest.mark.parametrize("draft", REVERSAL)
def test_reversal_ranks_the_residual_and_raw_neighbour_ranks_the_return(draft):
    """D01 l.127, l.131-133, l.171; D05 l.129, l.170. A falls 6% with its fund XLB (beta 1): residual about 0,
    raw -6%. B falls 3% while XLF is flat. C rises 4% while XLE rises 8%: residual -4%, raw +4%. F1..F4 rise 1% to
    4%. Lowest four residuals: C, B, A, F1. Lowest four raw returns: A, B, F1, F2. (A flipped sign, R + beta R_f,
    gives A, B, F1, F2 on the baseline.)"""
    keys = ["F3", "A", "C", "F1", "B", "F4", "F2"]
    m = calm_market(keys, sectors={"A": 0, "C": 1})
    t = m.at(JUNE15)
    m.U[t] = 1
    m.plant_fund("XLB", t - 2, day=-0.06)
    m.plant("A", t - 2, day=-0.06)
    m.plant("B", t - 1, day=-0.03)
    m.plant_fund("XLE", t - 3, day=0.08)
    m.plant("C", t - 3, day=0.04)
    fillers(m, ["F1", "F2", "F3", "F4"], t - 1, step=0.01)
    panel = m.panel()
    for variant, want in ((None, ["A", "B", "C", "F1"]), ("raw", ["A", "B", "F1", "F2"])):
        W_want, N_want = oracle(draft, variant, panel)
        assert held_on(N_want, panel, t) == want and N_want[t - 1].sum() == 0      # the story, by the oracle
        W, N = weights(rule(draft, variant), panel)
        assert held_on(N, panel, t) == want, f"{variant or 'baseline'}: bought {held_on(N, panel, t)}"
        assert_same((W, N), (W_want, N_want), panel, f"{draft} {variant}")


@pytest.mark.parametrize("draft", REVERSAL)
def test_reversal_five_session_formation_to_1530(draft):
    """D01 l.120-122: R runs from the close of d-5 to 15:30 of d (four full sessions and today to 15:30); D05
    l.120-122 and l.129-130: the same sessions, open to close, nights left out.
    A falls 5% during session d-4 (inside); E falls 5% in the night into d-4 (inside for D01, left out by D05);
    B falls 5% during d-5 (outside); C falls 4% today by 15:30 (inside); D falls 8% after 15:30 today (unknown
    at 15:45); F1..F3 fall 1% to 3% on d-1. Each bought key is held five sessions: N[d..d+4] = 1/20, sold at the
    close of d+5, W[d+1..d+5] = 1/20 in every bar."""
    keys = ["F2", "E", "A", "D", "F1", "C", "B", "F3"]
    m = calm_market(keys)
    t = m.at(JUNE15)
    m.U[t] = 1
    m.plant("A", t - 4, day=-0.05)
    m.plant("E", t - 4, night=-0.05)
    m.plant("B", t - 5, day=-0.05)
    m.plant("C", t, by_1530=-0.04)
    m.plant("D", t, by_1530=0.0, day=-0.08)
    fillers(m, ["F1", "F2", "F3"], t - 1)
    panel = m.panel()
    want = {"D01": ["A", "C", "E", "F3"], "D05": ["A", "C", "F2", "F3"]}[draft]
    W_want, N_want = oracle(draft, None, panel)
    assert held_on(N_want, panel, t) == want
    W, N = weights(rule(draft), panel)
    assert held_on(N, panel, t) == want, f"bought {held_on(N, panel, t)}"
    for key in want:
        assert held_days(N, panel, key) == list(range(t, t + 5)), f"{key} held on {held_days(N, panel, key)}"
        k = panel.keys.index(key)
        assert (W[t + 1:t + 6, :, k] == W20).all() and (W[t, :, k] == 0).all() and (W[t + 6, :, k] == 0).all()
    assert_same((W, N), (W_want, N_want), panel, draft)


def test_d05_today_only_neighbour():
    """D05 l.172-176 (formation_sessions 1): ed = x(d) - beta x_f(d), today's session to 15:30 only. On the
    formation story only C fell today by 15:30; every other key's x is exactly 0, a tie broken by key name:
    A, B, D."""
    keys = ["F2", "E", "A", "D", "F1", "C", "B", "F3"]
    m = calm_market(keys)
    t = m.at(JUNE15)
    m.U[t] = 1
    m.plant("A", t - 4, day=-0.05)
    m.plant("E", t - 4, night=-0.05)
    m.plant("B", t - 5, day=-0.05)
    m.plant("C", t, by_1530=-0.04)
    m.plant("D", t, by_1530=0.0, day=-0.08)
    fillers(m, ["F1", "F2", "F3"], t - 1)
    panel = m.panel()
    W_want, N_want = oracle("D05", "today", panel)
    assert held_on(N_want, panel, t) == ["A", "B", "C", "D"]
    W, N = weights(rule("D05", "today"), panel)
    assert held_on(N, panel, t) == ["A", "B", "C", "D"], f"bought {held_on(N, panel, t)}"
    assert_same((W, N), (W_want, N_want), panel, "D05 today")


@pytest.mark.parametrize("draft", REVERSAL)
def test_reversal_1530_price_is_the_last_trade_by_then(draft):
    """D01 l.110-111: P is the close of the latest bar b <= L(d) with a trade; undefined without one (then the
    key is not eligible, l.130 and l.161). A falls 6% by 15:30 and recovers by the close, but bar 11 has no trade,
    so P is bar 10's close (A is still down 5.5%). B has no trade by 15:30 and closes 10% down: not eligible.
    F1..F4 fall 1% to 4%. Picks: A, F4, F3, F2."""
    keys = ["F3", "A", "F1", "B", "F4", "F2"]
    m = calm_market(keys)
    t = m.at(JUNE15)
    m.U[t] = 1
    m.plant("A", t, by_1530=-0.06, day=0.0)
    m.blank.append((t, 11, m.i("A")))
    m.plant("B", t, by_1530=-0.10)
    m.no_trade[t, m.i("B")] = True
    fillers(m, ["F1", "F2", "F3", "F4"], t - 1)
    panel = m.panel()
    f = Facts(panel)
    assert f.P(t, m.i("A")) == panel.c[t, 10, m.i("A")] and math.isnan(f.P(t, m.i("B")))
    W_want, N_want = oracle(draft, None, panel)
    assert held_on(N_want, panel, t) == ["A", "F2", "F3", "F4"]
    W, N = weights(rule(draft), panel)
    assert held_on(N, panel, t) == ["A", "F2", "F3", "F4"], f"bought {held_on(N, panel, t)}"
    assert_same((W, N), (W_want, N_want), panel, draft)


@pytest.mark.parametrize("draft", REVERSAL)
def test_reversal_early_close_reads_bar_5(draft):
    """D01 l.107-109, l.151: on the 13:00 early close of 2016-11-25 (7 bars) the decision is at 12:45 and reads
    bars 0 to 5. A is 5% down at 12:30 and closes 1% up; B is flat at 12:30 and closes 8% down. F1..F3 fall 1% to
    3% the session before. Picks: A, F3, F2, F1. (Reading bar 11 on every session would see A's and B's closes.)"""
    keys = ["F1", "B", "F2", "A", "F3"]
    m = calm_market(keys, n_days=234, calm_from=210)
    t = m.at("2016-11-25")
    assert m.n_bars[t] == 7
    m.U[t] = 1
    m.plant("A", t, by_1530=-0.05, day=0.01)
    m.plant("B", t, by_1530=0.0, day=-0.08)
    fillers(m, ["F1", "F2", "F3"], t - 1)
    panel = m.panel()
    W_want, N_want = oracle(draft, None, panel)
    assert held_on(N_want, panel, t) == ["A", "F1", "F2", "F3"]
    W, N = weights(rule(draft), panel)
    assert held_on(N, panel, t) == ["A", "F1", "F2", "F3"], f"bought {held_on(N, panel, t)}"
    assert_same((W, N), (W_want, N_want), panel, draft)


@pytest.mark.parametrize("draft", REVERSAL)
def test_reversal_renewal_keeps_a_pick_and_uses_one_of_the_four(draft):
    """D01 l.131-139: a pick held with exit session d is renewed (exit d+5, nothing traded) and counts as one of
    the four picks; a held key at its exit that is not a pick is sold. A falls 6% on d and again on d+5; F1..F3
    fall on d; G1..G3 fall on d+5. At d+5: A renewed (held d..d+9), F1..F3 sold, G1..G3 bought: three buys."""
    keys = ["G2", "A", "F1", "Z", "F3", "G1", "F2", "G3"]
    m = calm_market(keys)
    t = m.at("2016-06-08")
    m.U[[t, t + 5]] = 1
    m.plant("A", t, by_1530=-0.06)
    m.plant("A", t + 5, by_1530=-0.06)
    fillers(m, ["F1", "F2", "F3"], t)
    fillers(m, ["G1", "G2", "G3"], t + 5)
    panel = m.panel()
    W_want, N_want = oracle(draft, None, panel)
    assert held_days(N_want, panel, "A") == list(range(t, t + 10))
    W, N = weights(rule(draft), panel)
    assert held_days(N, panel, "A") == list(range(t, t + 10)), f"A held on {held_days(N, panel, 'A')}"
    for key in ("F1", "F2", "F3"):
        assert held_days(N, panel, key) == list(range(t, t + 5)), key
    assert bought_on(N, panel, t + 5) == ["G1", "G2", "G3"]
    assert_same((W, N), (W_want, N_want), panel, draft)


@pytest.mark.parametrize("draft", REVERSAL)
def test_reversal_no_renewal_out_of_the_universe(draft):
    """D01 l.152-153: a held key that leaves the universe is kept to its exit session and cannot be renewed. As
    the renewal story, but U[d+5] is 0 for A: A is sold at the close of d+5 although it is the lowest."""
    keys = ["G2", "A", "F1", "Z", "F3", "G1", "F2", "G3"]
    m = calm_market(keys)
    t = m.at("2016-06-08")
    m.U[[t, t + 5]] = 1
    m.U[t + 5, m.i("A")] = 0
    m.plant("A", t, by_1530=-0.06)
    m.plant("A", t + 5, by_1530=-0.06)
    fillers(m, ["F1", "F2", "F3"], t)
    fillers(m, ["G1", "G2", "G3"], t + 5)
    panel = m.panel()
    W_want, N_want = oracle(draft, None, panel)
    assert held_days(N_want, panel, "A") == list(range(t, t + 5))
    W, N = weights(rule(draft), panel)
    assert held_days(N, panel, "A") == list(range(t, t + 5)), f"A held on {held_days(N, panel, 'A')}"
    assert_same((W, N), (W_want, N_want), panel, draft)


@pytest.mark.parametrize("draft", REVERSAL)
def test_reversal_held_key_is_not_picked_before_its_exit(draft):
    """D01 l.131-132: only keys not held with an exit session later than d are candidates. A falls 6% on d and is
    bought; on d+2 it is still the lowest but held (exit d+5), so the four picks are H1..H4, which fall on d+2.
    A is still sold at the close of d+5."""
    keys = ["H3", "A", "F1", "H1", "F3", "H4", "F2", "H2"]
    m = calm_market(keys)
    t = m.at("2016-06-08")
    m.U[[t, t + 2]] = 1
    m.plant("A", t, by_1530=-0.06)
    fillers(m, ["F1", "F2", "F3"], t)
    fillers(m, ["H1", "H2", "H3", "H4"], t + 2)
    panel = m.panel()
    W_want, N_want = oracle(draft, None, panel)
    assert bought_on(N_want, panel, t + 2) == ["H1", "H2", "H3", "H4"]
    W, N = weights(rule(draft), panel)
    assert bought_on(N, panel, t + 2) == ["H1", "H2", "H3", "H4"], f"bought {bought_on(N, panel, t + 2)}"
    assert held_days(N, panel, "A") == list(range(t, t + 5))
    assert np.count_nonzero(N[t + 2]) == 8
    assert_same((W, N), (W_want, N_want), panel, draft)


@pytest.mark.parametrize("draft", REVERSAL)
def test_reversal_ties_go_to_the_key_name(draft):
    """D01 l.132-133 and l.163-166: six keys with identical prices and betas (identical residuals), in a column
    order that is not the name order. The four picks are A, B, C, D."""
    keys = ["E", "B", "F", "D", "A", "C"]
    m = calm_market(keys)
    t = m.at(JUNE15)
    m.U[t] = 1
    for key in keys:
        m.plant(key, t - 1, day=-0.03)
    panel = m.panel()
    f = Facts(panel)
    res = {key: f.R(t, m.i(key), 5) - f.beta(t, m.i(key), "XLF") * f.Rf(t, "XLF", 5) for key in keys}
    assert len(set(res.values())) == 1, res
    W, N = weights(rule(draft), panel)
    assert held_on(N, panel, t) == ["A", "B", "C", "D"], f"bought {held_on(N, panel, t)}"
    assert_same((W, N), oracle(draft, None, panel), panel, draft)


@pytest.mark.parametrize("draft", REVERSAL)
def test_reversal_needs_a_sector_between_0_and_8(draft):
    """D01 l.130: sector[d,k] between 0 and 8. X has sector -1 (its returns follow no fund) and falls 8%: not
    eligible, whatever fund a negative index would point at. Picks: F1..F4."""
    keys = ["F3", "X", "F1", "F4", "F2"]
    m = calm_market(keys, sectors={"X": -1})
    t = m.at(JUNE15)
    m.U[t] = 1
    m.plant("X", t - 1, day=-0.08)
    fillers(m, ["F1", "F2", "F3", "F4"], t - 1)
    panel = m.panel()
    W, N = weights(rule(draft), panel)
    assert held_on(N, panel, t) == ["F1", "F2", "F3", "F4"], f"bought {held_on(N, panel, t)}"
    assert held_days(N, panel, "X") == []
    assert_same((W, N), oracle(draft, None, panel), panel, draft)


@pytest.mark.parametrize("draft", REVERSAL)
def test_reversal_missing_inputs_make_a_key_ineligible(draft):
    """D01 l.130 and l.161 (D05 l.133, l.161): every input of the residual must be a number. X has no official
    open on d-2 and falls 8% on d-1; Y (sector XLE) falls 8% on d-1 while XLE has no open on d-3. Neither is
    eligible. Picks: F1..F4."""
    keys = ["F3", "X", "F1", "Y", "F4", "F2"]
    m = calm_market(keys, sectors={"Y": 1})
    t = m.at(JUNE15)
    m.U[t] = 1
    m.plant("X", t - 1, day=-0.08)
    m.no_open[t - 2, m.i("X")] = True
    m.plant("Y", t - 1, day=-0.08)
    m.fund_no_open["XLE"][t - 3] = True
    fillers(m, ["F1", "F2", "F3", "F4"], t - 1)
    panel = m.panel()
    W, N = weights(rule(draft), panel)
    assert held_on(N, panel, t) == ["F1", "F2", "F3", "F4"], f"bought {held_on(N, panel, t)}"
    assert_same((W, N), oracle(draft, None, panel), panel, draft)


@pytest.mark.parametrize("draft", REVERSAL)
def test_reversal_dividend_and_split_are_not_falls(draft):
    """D01 l.149-150 (total returns) and D05 l.152-153 (same-session ratios). DV pays a dividend of 6% of its price
    on d-2 (the open drops by it, the total-return night is 0) and SP splits 2 for 1 on d-3 (the open halves, the
    night is 0). Neither fell. Picks: F1..F4, which fall 1% to 4%."""
    keys = ["F3", "DV", "F1", "SP", "F4", "F2"]
    m = calm_market(keys)
    t = m.at(JUNE15)
    m.U[t] = 1
    m.dividend[t - 2, m.i("DV")] = 0.06 * float(m.panel().C[t - 3, m.i("DV")])
    m.split[t - 3, m.i("SP")] = 2.0
    fillers(m, ["F1", "F2", "F3", "F4"], t - 1)
    panel = m.panel()
    k = m.i("DV")
    assert panel.C[t - 2, k] / panel.C[t - 3, k] - 1 == pytest.approx(-0.06)       # raw closes do fall
    assert panel.C[t - 3, m.i("SP")] / panel.C[t - 4, m.i("SP")] == pytest.approx(0.5)
    W, N = weights(rule(draft), panel)
    assert held_on(N, panel, t) == ["F1", "F2", "F3", "F4"], f"bought {held_on(N, panel, t)}"
    assert_same((W, N), oracle(draft, None, panel), panel, draft)


@pytest.mark.parametrize("draft", REVERSAL)
def test_reversal_first_picks_wait_for_the_monthly_beta(draft):
    """D01 l.123-126 and l.218-221: beta is set once a month from the 120 sessions before the month's first
    session, with at least 80. On a panel from 2016-01-04 April's window holds 60 returns and May's 81, so the
    first picks are made on 2 May (session 82), not on 29 April (a beta from the 120 sessions before each
    session would already exist there)."""
    m = random_reversal_market(seed=41, n_days=100, n_keys=12, extras=False)
    panel = m.panel()
    W_want, N_want = oracle(draft, None, panel)
    assert N_want[:82].sum() == 0 and len(held_on(N_want, panel, 82)) == 4
    W, N = weights(rule(draft), panel)
    assert N[:82].sum() == 0, f"positions before May: first at session {int(np.flatnonzero(N.sum(axis=1))[0])}"
    assert len(held_on(N, panel, 82)) == 4
    assert_same((W, N), (W_want, N_want), panel, draft)


@pytest.mark.parametrize("draft", REVERSAL)
def test_reversal_beta_needs_80_sessions(draft):
    """D01 l.125-126: undefined with fewer than 80 sessions where both returns exist. May's window has 81; X1
    misses one open in it (80 left, eligible), X2 misses two (79, not eligible). Both fall 7-8% on d-1; F1..F4
    fall 1% to 4%. Picks: X1, F4, F3, F2."""
    keys = ["F3", "X2", "F1", "X1", "F4", "F2"]
    m = calm_market(keys, n_days=110, calm_from=82)
    t = m.at("2016-05-16")
    m.U[t] = 1
    m.no_open[10, m.i("X1")] = True
    m.no_open[[10, 20], m.i("X2")] = True
    m.plant("X1", t - 1, day=-0.08)
    m.plant("X2", t - 1, day=-0.07)
    fillers(m, ["F1", "F2", "F3", "F4"], t - 1)
    panel = m.panel()
    f = Facts(panel)
    assert f.beta(t, m.i("X1"), "XLF") is not None and f.beta(t, m.i("X2"), "XLF") is None
    W, N = weights(rule(draft), panel)
    assert held_on(N, panel, t) == ["F2", "F3", "F4", "X1"], f"bought {held_on(N, panel, t)}"
    assert_same((W, N), oracle(draft, None, panel), panel, draft)


@pytest.mark.parametrize("draft", REVERSAL)
def test_reversal_beta_window_is_the_120_sessions_before_the_month(draft):
    """D01 l.123-126: in July 2016 (first session 125) the window is sessions 5 to 124. K's open-to-close return
    is 2.5 x XLF's on sessions 5-64, 0 x on 65-124, and -3 x on sessions 1-4 and in July before d-4, so only the
    120 sessions before the month give its beta (about 1.25). XLF and K are flat from d-4 on, except that both
    fall 4% on d-1: K's residual is 0.04 x (beta - 1), about +1%, while G1..G4 (in XLB) have -1% to -4%, so K is
    not picked. A beta from the last 60 sessions (0) would make K's residual -4%, the lowest."""
    keys = ["G3", "K", "G1", "G4", "G2"]
    m = calm_market(keys, sectors={"G1": 0, "G2": 0, "G3": 0, "G4": 0}, n_days=160, calm_from=125)
    rng = np.random.default_rng(3)
    k = m.i("K")
    t = m.at("2016-07-20")
    g = rng.normal(0.0, 0.01, 160)
    g[0] = 0.0
    g[t - 4:] = 0.0
    m.fund_ret["XLF"][1][:], m.fund_ret["XLF"][2][:] = split_day(g)
    idx = np.arange(160)
    scale = np.where(idx < 5, -3.0, np.where(idx < 65, 2.5, np.where(idx < 125, 0.0, -3.0)))
    m.u[:, k], m.w[:, k] = split_day(scale * g)
    m.U[t] = 1
    m.plant_fund("XLF", t - 1, day=-0.04)
    m.plant("K", t - 1, day=-0.04)
    fillers(m, ["G1", "G2", "G3", "G4"], t - 1)
    panel = m.panel()
    f = Facts(panel)
    beta = f.beta(t, k, "XLF")
    e = f.R(t, k, 5) - beta * f.Rf(t, "XLF", 5)
    assert 1.0 < beta < 1.5 and e > 0, (beta, e)
    xs = [f.rf(j, "XLF") for j in range(65, 125)]
    ys = [f.r(j, k) for j in range(65, 125)]
    assert max(abs(v) for v in ys) == 0.0 and max(abs(v) for v in xs) > 0      # the last 60 sessions: beta 0
    W, N = weights(rule(draft), panel)
    assert "K" not in held_on(N, panel, t), f"bought {held_on(N, panel, t)}"
    assert_same((W, N), oracle(draft, None, panel), panel, draft)


@pytest.mark.parametrize("draft", REVERSAL)
def test_reversal_hold_ten_neighbour(draft):
    """D01 l.174-176, D05 l.177-178: two picks a session, held ten sessions. A, B and C fall 6%, 5% and 4% on d:
    A and B are bought and held d..d+9, sold at the close of d+10."""
    keys = ["C", "A", "B", "Z"]
    m = calm_market(keys)
    t = m.at("2016-06-08")
    m.U[t] = 1
    for key, g in (("A", -0.06), ("B", -0.05), ("C", -0.04)):
        m.plant(key, t, by_1530=g)
    panel = m.panel()
    W, N = weights(rule(draft, "hold10"), panel)
    assert held_on(N, panel, t) == ["A", "B"], f"bought {held_on(N, panel, t)}"
    for key in ("A", "B"):
        assert held_days(N, panel, key) == list(range(t, t + 10)), held_days(N, panel, key)
    assert_same((W, N), oracle(draft, "hold10", panel), panel, draft)


def test_d01_stress_reads_the_previous_vix_close_against_its_median():
    """D01 l.177-181: picks only when aux["VIX"][d-1] is above the median of the 252 sessions before d (here all
    of them, mostly 20). On d1 the VIX of d1-1 is 30 (stress) and the VIX of d1 is 10; on d2 the VIX of d2-1 is
    20, equal to the median (not above) and the VIX of d2 is 30 (not known at 15:45). Picks on d1 only."""
    keys = ["A", "B", "C", "D", "E"]
    m = calm_market(keys)
    d1, d2 = m.at("2016-06-08"), m.at("2016-06-22")
    m.U[[d1, d2]] = 1
    m.vix[d1 - 1], m.vix[d1] = 30.0, 10.0
    m.vix[d2 - 1], m.vix[d2] = 20.0, 30.0
    fillers(m, keys, d1)
    fillers(m, keys, d2)
    panel = m.panel()
    f = Facts(panel)
    assert f.stress(d1) and not f.stress(d2)
    W, N = weights(rule("D01", "stress"), panel)
    assert len(held_on(N, panel, d1)) == 4 and N[d2].sum() == 0, (held_on(N, panel, d1), held_on(N, panel, d2))
    assert_same((W, N), oracle("D01", "stress", panel), panel, "D01 stress")


def test_d01_stress_renews_only_on_a_stress_session():
    """D01 l.177-181: "picks and renewals are made only on" stress sessions; on others, held positions run to
    their exit sessions and are sold. A is bought on d (stress) and is the lowest again on d+5: not a stress
    session, so it is sold. B is bought on e (stress) and is the lowest again on e+5, a stress session: renewed."""
    keys = ["A", "B", "F1", "F2", "F3"]
    m = calm_market(keys)
    d, e = m.at("2016-06-01"), m.at("2016-06-16")
    m.U[[d, d + 5, e, e + 5]] = 1
    m.U[[e, e + 5], m.i("A")] = 0
    m.U[[d, d + 5], m.i("B")] = 0
    m.vix[d - 1], m.vix[d + 4] = 30.0, 10.0
    m.vix[e - 1], m.vix[e + 4] = 30.0, 31.0
    for x in (d, d + 5):
        m.plant("A", x, by_1530=-0.06)
    for x in (e, e + 5):
        m.plant("B", x, by_1530=-0.06)
    panel = m.panel()
    W, N = weights(rule("D01", "stress"), panel)
    assert held_days(N, panel, "A") == list(range(d, d + 5)), held_days(N, panel, "A")
    assert held_days(N, panel, "B") == list(range(e, e + 10)), held_days(N, panel, "B")
    assert N[d + 5].sum() == 0
    assert_same((W, N), oracle("D01", "stress", panel), panel, "D01 stress")


def test_d01_stress_median_is_over_the_252_sessions_before():
    """D01 l.178-179: the median of the 252 sessions before d. VIX is 10 on sessions 0-149 and 20 from 150 on;
    VIX[259] = VIX[299] = 18. On session 260 the window 8-259 holds 142 tens: median 10, stress (a 126-session
    window would give 20). On session 300 the window 48-299 holds 102 tens and 149 twenties: median 20, no
    stress (the whole history would give 14)."""
    keys = ["A", "B", "C", "D", "E"]
    m = calm_market(keys, n_days=306, calm_from=252)
    m.vix[:150], m.vix[150:] = 10.0, 20.0
    m.vix[259] = m.vix[299] = 18.0
    m.U[[260, 300]] = 1
    fillers(m, keys, 260)
    fillers(m, keys, 300)
    panel = m.panel()
    f = Facts(panel)
    assert f.stress(260) and not f.stress(300)
    assert median(list(m.vix[134:260])) == 20.0 and median(list(m.vix[:300])) == 14.0     # the test's teeth
    W, N = weights(rule("D01", "stress"), panel)
    assert len(held_on(N, panel, 260)) == 4 and N[300].sum() == 0, (held_on(N, panel, 260), held_on(N, panel, 300))
    assert_same((W, N), oracle("D01", "stress", panel), panel, "D01 stress")


SECTOR_KEYS = ["kB", "kE", "kF", "kI", "kK", "kP", "kU", "kV", "kY"]          # one key per fund, XLB .. XLY


def test_d01_rising_sectors_neighbour_keeps_the_four_strongest_funds():
    """D01 l.182-184: eligible only if the key's fund has one of the four highest 21-session returns R_f (F = 21:
    from the close of d-21 to 15:30 of d). XLB +5% (session d-10), XLE +4% (d-20, the window's first session),
    XLF +3% (d-21, outside), XLI +2% today by 15:30, XLK +1% (d-5), XLU +0.5% (d-3), XLP +2% today after 15:30 (not
    counted), XLV and XLY -1% and -2%: the four are XLB, XLE, XLI, XLK (a 20-session window would drop XLE for XLU,
    a 22-session one take XLF, the close instead of 15:30 take XLP). The keys fall on d-1 (kV most): the baseline
    buys kV, kY, kP, kF; the neighbour buys kB, kE, kI, kK."""
    m = calm_market(SECTOR_KEYS, sectors={key: n for n, key in enumerate(SECTOR_KEYS)}, n_days=160, calm_from=125)
    t = 150
    m.U[t] = 1
    m.plant_fund("XLB", t - 10, day=0.05)
    m.plant_fund("XLE", t - 20, day=0.04)
    m.plant_fund("XLF", t - 21, day=0.03)
    m.plant_fund("XLI", t, by_1530=0.02)
    m.plant_fund("XLK", t - 5, day=0.01)
    m.plant_fund("XLU", t - 3, day=0.005)
    m.plant_fund("XLP", t, by_1530=0.0, day=0.02)
    m.plant_fund("XLV", t - 8, day=-0.01)
    m.plant_fund("XLY", t - 8, day=-0.02)
    for key, g in zip(["kV", "kY", "kP", "kF", "kU", "kB", "kE", "kI", "kK"],
                      [-0.08, -0.07, -0.06, -0.05, -0.04, -0.03, -0.02, -0.01, -0.005]):
        m.plant(key, t - 1, day=g)
    panel = m.panel()
    f = Facts(panel)
    assert f.strong_funds(t) == {"XLB", "XLE", "XLI", "XLK"}
    assert f.strong_funds(t, F=20) != f.strong_funds(t) and f.strong_funds(t, F=22) != f.strong_funds(t)
    W, N = weights(rule("D01"), panel)
    assert held_on(N, panel, t) == ["kF", "kP", "kV", "kY"], f"baseline bought {held_on(N, panel, t)}"
    W, N = weights(rule("D01", "rising"), panel)
    assert held_on(N, panel, t) == ["kB", "kE", "kI", "kK"], f"neighbour bought {held_on(N, panel, t)}"
    assert_same((W, N), oracle("D01", "rising", panel), panel, "D01 rising")


def test_d01_rising_sectors_ties_go_in_fund_order():
    """D01 l.184: ties in fund order XLB to XLY. Every fund is flat over the 21 sessions (equal returns), so the
    four are XLB, XLE, XLF, XLI, and only kB, kE, kF, kI may be bought although kY, kV, kU, kP fall most."""
    m = calm_market(SECTOR_KEYS, sectors={key: n for n, key in enumerate(SECTOR_KEYS)}, n_days=160, calm_from=125)
    t = 150
    m.U[t] = 1
    for key, g in zip(["kY", "kV", "kU", "kP", "kK", "kI", "kF", "kE", "kB"],
                      [-0.08, -0.07, -0.06, -0.05, -0.04, -0.03, -0.02, -0.015, -0.01]):
        m.plant(key, t - 1, day=g)
    panel = m.panel()
    assert Facts(panel).strong_funds(t) == {"XLB", "XLE", "XLF", "XLI"}
    W, N = weights(rule("D01", "rising"), panel)
    assert held_on(N, panel, t) == ["kB", "kE", "kF", "kI"], f"bought {held_on(N, panel, t)}"
    assert_same((W, N), oracle("D01", "rising", panel), panel, "D01 rising")


def test_d01_fund_night_comes_from_ref_night():
    """D01 l.112-117: the fund's night is ref[f].night (which credits the fund's dividends), not its open over
    its previous close. XLB opens 3% below its close on d-1 but pays a dividend: ref night 0. A (beta 1) also opens
    3% lower, with a real fall (night -3%). A's residual is -3%; read from prices it would be 0. F1..F4 fall 0.5%
    to 2%: picks A, F4, F3, F2."""
    keys = ["F3", "A", "F1", "F4", "F2"]
    m = calm_market(keys, sectors={"A": 0})
    t = m.at(JUNE15)
    m.U[t] = 1
    m.plant_fund("XLB", t - 1, night=-0.03)
    m.plant("A", t - 1, night=-0.03)
    fillers(m, ["F1", "F2", "F3", "F4"], t - 1, step=-0.005)
    panel0 = m.panel()
    night = panel0.ref["XLB"].night.copy()
    night[t - 1] = 0.0
    m.fund_night["XLB"] = night
    panel = m.panel()
    W, N = weights(rule("D01"), panel)
    assert held_on(N, panel, t) == ["A", "F2", "F3", "F4"], f"bought {held_on(N, panel, t)}"
    assert_same((W, N), oracle("D01", None, panel), panel, "D01")


def test_d05_a_missing_night_does_not_block_it_but_blocks_d01():
    """D05 l.129-130: nights never enter the signal. M has no official close on d-5, so night[d-4] is undefined
    while a(d-4) = C/O - 1 is a number. M falls 6% during d-1; F1..F4 fall 1% to 4%. D05 picks M, F4, F3, F2;
    D01 (whose r(d-4) needs the night) picks F4, F3, F2, F1."""
    keys = ["F3", "M", "F1", "F4", "F2"]
    m = calm_market(keys, calm_from=125)
    t = m.at("2016-07-20")
    m.U[t] = 1
    m.no_close[t - 5, m.i("M")] = True
    m.plant("M", t - 1, day=-0.06)
    fillers(m, ["F1", "F2", "F3", "F4"], t - 1)
    panel = m.panel()
    assert math.isnan(panel.night[t - 4, m.i("M")])
    W, N = weights(rule("D05"), panel)
    assert held_on(N, panel, t) == ["F2", "F3", "F4", "M"], f"D05 bought {held_on(N, panel, t)}"
    assert_same((W, N), oracle("D05", None, panel), panel, "D05")
    W, N = weights(rule("D01"), panel)
    assert held_on(N, panel, t) == ["F1", "F2", "F3", "F4"], f"D01 bought {held_on(N, panel, t)}"


def test_d05_night_falls_do_not_count_day_falls_do():
    """D05 l.12-16 and l.129-130: a fall made overnight is left out. A falls 10% in the night into d-2 and is flat
    by day; B falls 3% during d-2's trading hours. With F1..F3 falling 0.5% to 1.5%, D05 picks B, F3, F2, F1 and
    D01 picks A, B, F3, F2."""
    keys = ["F2", "A", "F1", "B", "F3"]
    m = calm_market(keys)
    t = m.at(JUNE15)
    m.U[t] = 1
    m.plant("A", t - 2, night=-0.10)
    m.plant("B", t - 2, day=-0.03)
    fillers(m, ["F1", "F2", "F3"], t - 1, step=-0.005)
    panel = m.panel()
    W, N = weights(rule("D05"), panel)
    assert held_on(N, panel, t) == ["B", "F1", "F2", "F3"], f"D05 bought {held_on(N, panel, t)}"
    W, N = weights(rule("D01"), panel)
    assert held_on(N, panel, t) == ["A", "B", "F2", "F3"], f"D01 bought {held_on(N, panel, t)}"


# ====================================================================================================== D02
def test_d02_buys_a_pullback_in_an_uptrend_and_sells_above_the_5_session_average():
    """D02 l.115-127. Keys rise 0.3% a session (AvgDn 0, RSI* 100: no entry). A falls 3% on d-2, d-1 and by 15:30
    of d = 215 (1%, 1% and 3%: RSI* about 2, far above its 200-session average): bought at the close of d. The rise resumes;
    T* first exceeds A5* x (1 + 1e-7) on d+4: sold at its close (held d..d+3). A leaves the universe after the
    purchase, which does not matter (l.137-138)."""
    m = uptrend_market(["Z", "A"])
    t = 215
    pullback(m, "A", t)
    m.U[t + 1:, m.i("A")] = 0
    panel = m.panel()
    f = Facts(panel)
    k = m.i("A")
    assert f.rsi_star(t, k) <= 5 and f.tstar(t, k) > f.a200_star(t, k) * (1 + 1e-7)
    exits = [d for d in range(t + 1, t + 11) if f.tstar(d, k) > f.a5_star(d, k) * (1 + 1e-7)]
    assert exits[0] == t + 4
    W, N = weights(rule("D02"), panel)
    assert held_days(N, panel, "A") == [t, t + 1, t + 2, t + 3], held_days(N, panel, "A")
    assert held_days(N, panel, "Z") == []
    assert (W[t + 1:t + 5, :, k] == W20).all() and (W[t + 5, :, k] == 0).all()
    assert_same((W, N), oracle("D02", None, panel), panel, "D02")


def test_d02_first_entry_needs_200_returns():
    """D02 l.121 and l.139-140: r(j) finite for every j from d-199 to d-1. night[0] is undefined, so session 200 is
    the first that can buy. A falls 3% on 197, 198, 199 and by 15:30 of 200: it passes the RSI and the trend test
    on 199 and on 200, but only 200 has the history."""
    m = uptrend_market(["A"], n_days=210)
    for d in (197, 198, 199, 200):
        m.plant("A", d, by_1530=-0.03)
    panel = m.panel()
    f = Facts(panel)
    for d in (199, 200):
        assert f.rsi_star(d, 0) <= 5 and f.tstar(d, 0) > f.a200_star(d, 0) * (1 + 1e-7)
    W, N = weights(rule("D02"), panel)
    assert N[199].sum() == 0 and held_days(N, panel, "A")[:1] == [200], held_days(N, panel, "A")
    assert_same((W, N), oracle("D02", None, panel), panel, "D02")


def test_d02_a_missing_return_in_the_200_sessions_blocks_entry():
    """D02 l.121: X has no official open on session d-199 (its return is undefined), Y on d-200 (just outside).
    Both pull back into d = 215 and fall again by 15:30 of d+1. Y is bought on d; X on d+1, once the gap has left
    its window."""
    m = uptrend_market(["X", "Y"])
    t = 215
    for key in ("X", "Y"):
        pullback(m, key, t)
        m.plant(key, t + 1, by_1530=-0.03)
    m.no_open[t - 199, m.i("X")] = True
    m.no_open[t - 200, m.i("Y")] = True
    panel = m.panel()
    W, N = weights(rule("D02"), panel)
    assert held_days(N, panel, "Y")[:1] == [t] and held_days(N, panel, "X")[:1] == [t + 1], \
        (held_days(N, panel, "Y"), held_days(N, panel, "X"))
    assert_same((W, N), oracle("D02", None, panel), panel, "D02")


def test_d02_rsi_entry_is_5_or_less():
    """D02 l.104-111 and l.123: Wilder's two-session RSI of the 15:30 index, 5 or less. Pullbacks of 1%, 1% and 3%
    (X), and of 0.6% and 0.45% a session (Y, Z) give RSI* of about 2, 7 and 9: only X is bought (a threshold of 10
    would buy all three)."""
    m = uptrend_market(["Z", "X", "Y"])
    t = 215
    pullback(m, "X", t)
    pullback(m, "Y", t, (-0.006,) * 3)
    pullback(m, "Z", t, (-0.0045,) * 3)
    panel = m.panel()
    f = Facts(panel)
    rx, ry, rz = (f.rsi_star(t, m.i(key)) for key in "XYZ")
    assert rx <= 5 < ry <= 10 and 5 < rz <= 10, (rx, ry, rz)
    W, N = weights(rule("D02"), panel)
    assert held_on(N, panel, t) == ["X"], held_on(N, panel, t)
    assert_same((W, N), oracle("D02", None, panel), panel, "D02")


def place_tstar(m, panel0, key, d, eps, n):
    """Put key's 15:30 price on session d so that T*(d) = A*(d) x (1 + eps), A* the n-session average with today's
    15:30 value (n = 200 or 5), from the panel's own index (prices placed at 15:30 change no close)."""
    f0 = Facts(panel0)
    T = f0.tr_index()[0]
    k = m.i(key)
    S = sum(T[j][k] for j in range(d - n + 1, d))
    target = (1 + eps) * S / (n - 1 - eps)
    m.price_at[("P", d, k)] = float(panel0.O[d, k]) * (target / T[d - 1][k]) / (1 + float(panel0.night[d, k]))


def test_d02_trend_filter_needs_more_than_one_part_in_ten_million():
    """D02 l.122 and l.146-149: T* > A200* x (1 + 1e-7). X, Y and Z rise 0.3% a session, fall 1% on d-2 and d-1,
    and by 15:30 of d = 215 fall (about 23%) to T* = A200* x (1 + eps): eps 2e-7 for Y (bought), 0.5e-7 for X
    (within the tolerance, counts as equal: not bought) and -1e-6 for Z (below). Without the filter (neighbour 1)
    all three are bought."""
    m = uptrend_market(["Z", "X", "Y"])
    t = 215
    for key in "XYZ":
        pullback(m, key, t, (-0.01, -0.01, -0.2))
    panel0 = m.panel()
    for key, eps in (("X", 0.5e-7), ("Y", 2e-7), ("Z", -1e-6)):
        place_tstar(m, panel0, key, t, eps, 200)
    panel = m.panel()
    f = Facts(panel)
    for key, eps in (("X", 0.5e-7), ("Y", 2e-7), ("Z", -1e-6)):
        k = m.i(key)
        assert abs(f.tstar(t, k) / f.a200_star(t, k) - 1 - eps) < 1e-10 and f.rsi_star(t, k) <= 5
    W, N = weights(rule("D02"), panel)
    assert held_on(N, panel, t) == ["Y"], held_on(N, panel, t)
    assert_same((W, N), oracle("D02", None, panel), panel, "D02")
    W, N = weights(rule("D02", "no_trend"), panel)
    assert held_on(N, panel, t) == ["X", "Y", "Z"], held_on(N, panel, t)


def test_d02_exit_needs_more_than_one_part_in_ten_million_above_A5():
    """D02 l.116-118 and l.146-149: sold when T* > A5* x (1 + 1e-7). X and Y are bought on d = 215 (3% falls). On
    d+2 X's 15:30 price puts T* at A5* x (1 + 0.5e-7) (equal: kept) and Y's at A5* x (1 + 2e-7) (sold). On d+3
    X's is at A5* x (1 + 2e-7): sold."""
    m = uptrend_market(["Y", "X"])
    t = 215
    for key in "XY":
        pullback(m, key, t)
    panel0 = m.panel()
    place_tstar(m, panel0, "X", t + 2, 0.5e-7, 5)
    place_tstar(m, panel0, "Y", t + 2, 2e-7, 5)
    place_tstar(m, panel0, "X", t + 3, 2e-7, 5)
    panel = m.panel()
    f = Facts(panel)
    assert abs(f.tstar(t + 2, m.i("X")) / f.a5_star(t + 2, m.i("X")) - 1 - 0.5e-7) < 1e-10
    assert f.tstar(t + 1, m.i("X")) < f.a5_star(t + 1, m.i("X"))
    W, N = weights(rule("D02"), panel)
    assert held_days(N, panel, "Y") == [t, t + 1], held_days(N, panel, "Y")
    assert held_days(N, panel, "X") == [t, t + 1, t + 2], held_days(N, panel, "X")
    assert_same((W, N), oracle("D02", None, panel), panel, "D02")


def test_d02_ten_session_time_exit_and_no_rebuy_at_that_close():
    """D02 l.116-117 and l.119: sold at the close of d0 + 10, and a key sold at a close is not bought back at it.
    A pulls back into d0 = 215 and falls 0.5% a session after: T* stays below A5*, the time exit sells it at the
    close of d0+10, it qualifies then and on d0+11, and is bought again on d0+11."""
    m = uptrend_market(["A"], n_days=240)
    t = 215
    pullback(m, "A", t)
    for d in range(t + 1, 240):
        m.plant("A", d, by_1530=-0.005)
    panel = m.panel()
    f = Facts(panel)
    assert all(f.tstar(d, 0) < f.a5_star(d, 0) for d in range(t + 1, t + 11))
    for d in (t + 10, t + 11):
        assert f.rsi_star(d, 0) <= 5 and f.tstar(d, 0) > f.a200_star(d, 0) * (1 + 1e-7)
    W, N = weights(rule("D02"), panel)
    assert held_days(N, panel, "A")[:11] == list(range(t, t + 10)) + [t + 11], held_days(N, panel, "A")[:12]
    assert_same((W, N), oracle("D02", None, panel), panel, "D02")


def test_d02_entry_reads_the_1530_index_not_the_close():
    """D02 l.98-99 and l.119-123: T* uses the 15:30 price. X falls 3% on d-2, d-1 and by 15:30 of d, then closes 4%
    above its open on d: bought. Y falls 1% on d-1, is flat at 15:30 of d (RSI* about 23) and closes 8% down: not
    bought."""
    m = uptrend_market(["Y", "X"])
    t = 215
    pullback(m, "X", t)
    m.plant("X", t, by_1530=-0.03, day=0.04)
    m.plant("Y", t - 1, by_1530=-0.01)
    m.plant("Y", t, by_1530=0.0, day=-0.08)
    panel = m.panel()
    f = Facts(panel)
    assert f.rsi_star(t, m.i("X")) <= 5 < f.rsi_star(t, m.i("Y"))
    W, N = weights(rule("D02"), panel)
    assert held_on(N, panel, t) == ["X"], held_on(N, panel, t)
    assert_same((W, N), oracle("D02", None, panel), panel, "D02")


def test_d02_no_trade_by_1530_leaves_only_the_time_exit():
    """D02 l.117-118 and l.121: without a trade in bars 0..L(d), T* is missing: only the ten-session exit applies,
    and the key cannot be bought. A is bought on d = 215 and would be sold on d+4 (as in the first story), but
    bars 0..11 of d+4 have no trade: kept, and sold on d+5. B pulls back with no trade by 15:30 on d: not
    bought."""
    m = uptrend_market(["B", "A"])
    t = 215
    pullback(m, "A", t)
    pullback(m, "B", t)
    m.no_trade[t + 4, m.i("A")] = True
    m.no_trade[t, m.i("B")] = True
    panel = m.panel()
    f = Facts(panel)
    assert math.isnan(f.tstar(t + 4, m.i("A"))) and f.tstar(t + 5, m.i("A")) > f.a5_star(t + 5, m.i("A")) * (1 + 1e-7)
    W, N = weights(rule("D02"), panel)
    assert held_days(N, panel, "A") == list(range(t, t + 5)), held_days(N, panel, "A")
    assert t not in held_days(N, panel, "B")
    assert_same((W, N), oracle("D02", None, panel), panel, "D02")


def test_d02_places_go_to_the_most_volatile_and_ties_to_the_key_name():
    """D02 l.124-125: at most 20 held; more qualifiers than places are taken by sigma60 (the standard deviation of
    r over d-60..d-1), highest first, ties by key name. 22 keys rise 0.3% a session with alternating swings of
    different sizes and pull back together into d = 215; Q05 and Q12 have identical prices (equal sigma60) and
    come 20th and 21st. Bought: the 19 most volatile and Q05; left out: Q12 and the calmest, Q20."""
    names = [f"Q{i:02d}" for i in range(1, 23)]
    keys = [names[i] for i in np.random.default_rng(4).permutation(22)]
    m = uptrend_market(keys)
    t = 215
    big = [n for n in names if n not in ("Q05", "Q12", "Q20")]
    amp = {n: 0.0029 - 0.0001 * r for r, n in enumerate(big)}
    amp["Q05"] = amp["Q12"] = 0.0008
    amp["Q20"] = 0.0004
    sign = (-1.0) ** np.arange(m.D)
    for n in names:
        m.u[1:, m.i(n)] = 0.003 + amp[n] * sign[1:]
        pullback(m, n, t)
    panel = m.panel()
    f = Facts(panel)
    for n in names:
        k = m.i(n)
        assert f.rsi_star(t, k) <= 5 and f.tstar(t, k) > f.a200_star(t, k) * (1 + 1e-7), n
    sig = {n: f.sigma(t, m.i(n)) for n in names}
    assert sig["Q05"] == sig["Q12"] and sig["Q20"] < sig["Q05"] < min(sig[n] for n in big)
    W, N = weights(rule("D02"), panel)
    assert held_on(N, panel, t) == sorted(big + ["Q05"]), sorted(set(names) - set(held_on(N, panel, t)))
    assert_same((W, N), oracle("D02", None, panel), panel, "D02")


def test_d02_dividend_is_not_a_pullback():
    """D02 l.97-100 and l.133-134: T is a total-return index. A rises 0.1% a session and pays $3 (about 2.5% of its
    price) on d = 215: the open and the 15:30 price drop by the dividend but T* rises, so RSI* is 100: never
    bought. An RSI of raw prices would be about 4 there, above the raw 200-session average: a buy."""
    m = uptrend_market(["A"], drift=0.001)
    t = 215
    m.dividend[t, 0] = 3.0
    panel = m.panel()
    f = Facts(panel)
    raw = [float(panel.C[j, 0]) for j in range(t)]
    up = dn = 0.0
    for j in range(1, t):
        delta = raw[j] - raw[j - 1]
        up, dn = (up + max(delta, 0)) / 2, (dn + max(-delta, 0)) / 2
    delta = f.P(t, 0) - raw[t - 1]
    up, dn = (up + max(delta, 0)) / 2, (dn + max(-delta, 0)) / 2
    assert 100 * up / (up + dn) <= 5 and f.P(t, 0) > (f.P(t, 0) + sum(raw[t - 199:t])) / 200      # the teeth
    assert f.rsi_star(t, 0) == 100.0
    W, N = weights(rule("D02"), panel)
    assert held_days(N, panel, "A") == []
    assert_same((W, N), oracle("D02", None, panel), panel, "D02")


def test_d02_split_is_not_a_pullback_even_without_the_trend_filter():
    """D02 l.100 and l.133-134: a 2-for-1 split on d = 215 halves the raw price; T does not fall. Neither the
    baseline nor the no-trend neighbour buys (an RSI of raw prices would be near 0 there)."""
    m = uptrend_market(["A"], drift=0.001)
    m.split[215, 0] = 2.0
    panel = m.panel()
    for variant in (None, "no_trend"):
        W, N = weights(rule("D02", variant), panel)
        assert held_days(N, panel, "A") == [], variant
        assert_same((W, N), oracle("D02", variant, panel), panel, f"D02 {variant}")


def sawtooth_market(keys, n_days=230):
    """Up 0.8% a session for sessions 1-60, then +1% on even and -1.3% on odd sessions (a slow fall with an RSI
    near 40): well below the 200-session average by session 200."""
    m = Market(keys, n_days)
    for d in range(1, n_days):
        m.u[d] = 0.008 if d <= 60 else (0.01 if d % 2 == 0 else -0.013)
    return m


def test_d02_no_trend_neighbour_buys_below_the_average_but_keeps_the_history():
    """D02 l.156-159: drop T* > A200*, keep the 200-session history. A falls slowly (below its average) and pulls
    back 3% x 3 into d = 215: only the neighbour buys it. B pulls back into session 199: nobody buys (no history
    on 199, and on 200 its RSI* is about 29)."""
    m = sawtooth_market(["B", "A"])
    pullback(m, "A", 215)
    pullback(m, "B", 199)
    panel = m.panel()
    f = Facts(panel)
    assert f.rsi_star(215, m.i("A")) <= 5 and f.tstar(215, m.i("A")) < f.a200_star(215, m.i("A"))
    assert f.rsi_star(199, m.i("B")) <= 5 and f.rsi_star(200, m.i("B")) > 5
    W, N = weights(rule("D02"), panel)
    assert N.sum() == 0
    W, N = weights(rule("D02", "no_trend"), panel)
    assert held_days(N, panel, "A")[:1] == [215] and held_days(N, panel, "B") == []
    assert_same((W, N), oracle("D02", "no_trend", panel), panel, "D02 no_trend")


def test_d02_opens_neighbour_reads_true_closes_and_trades_at_the_open():
    """D02 l.160-167: signals from the official close of d, every trade in the next opening auction.
    X falls 3% on d-2, d-1 and d (close to close): bought at the open of d+1 (N[d] = 0, W[d+1, 0] = 1/20), sold at
    the open after the first close with T > A5 x (1 + 1e-7). Y falls 1% on d-1, is flat at 15:30 of d and closes
    5% down: bought at the open of d+1 by the neighbour (true closes) and not by the baseline (RSI* about 23 at
    15:30). V is X's twin with U[d+1] = 0: not bought."""
    m = uptrend_market(["V", "Y", "X"], n_days=235)
    t = 215
    pullback(m, "X", t)
    pullback(m, "V", t)
    m.plant("Y", t - 1, by_1530=-0.01)
    m.plant("Y", t, by_1530=0.0, day=-0.05)
    m.U[t + 1, m.i("V")] = 0
    panel = m.panel()
    f = Facts(panel)
    T = f.tr_index()[0]
    kx = m.i("X")
    first_above = next(d for d in range(t + 1, t + 11) if T[d][kx] > sum(T[j][kx] for j in range(d - 4, d + 1)) / 5 * (1 + 1e-7))
    W, N = weights(rule("D02", "opens"), panel)
    assert N[t].sum() == 0 and W[t].sum() == 0
    assert held_days(N, panel, "X") == list(range(t + 1, first_above + 1)), (held_days(N, panel, "X"), first_above)
    assert (W[t + 1:first_above + 1, :, kx] == W20).all() and (W[first_above + 1, :, kx] == 0).all()
    assert held_days(N, panel, "Y")[:1] == [t + 1] and held_days(N, panel, "V") == []
    assert_same((W, N), oracle("D02", "opens", panel), panel, "D02 opens")
    W0, N0 = weights(rule("D02"), panel)
    assert held_days(N0, panel, "Y") == [] and held_days(N0, panel, "X")[:1] == [t]


def test_d02_opens_neighbour_time_exit_at_the_eleventh_open():
    """D02 l.164: the time exit sells at the open of the eleventh session after the signal (ten sessions held).
    A pulls back into d = 215 (closes) and falls 0.5% a session after: bought at the open of d+1, held d+1..d+10,
    sold at the open of d+11, and bought again at the open of d+12 (its signal of d+11; the signal of d+10 meets a
    key that is being sold at that open)."""
    m = uptrend_market(["A"], n_days=240)
    t = 215
    pullback(m, "A", t)
    for d in range(t + 1, 240):
        m.plant("A", d, by_1530=-0.005)
    panel = m.panel()
    W, N = weights(rule("D02", "opens"), panel)
    assert held_days(N, panel, "A")[:11] == list(range(t + 1, t + 11)) + [t + 12], held_days(N, panel, "A")[:12]
    assert (W[t + 11] == 0).all() and W[t + 12, 0, 0] == W20
    assert_same((W, N), oracle("D02", "opens", panel), panel, "D02 opens")


def test_d02_ibs_neighbour_needs_the_1530_price_in_the_bottom_quarter():
    """D02 l.169-171: IBS* = (P - Lo) / (Hi - Lo) < 0.25, Hi and Lo over bars 0..L(d); Hi <= Lo does not qualify.
    Four keys pull back into d = 215 and all qualify for the baseline. On d, with a = a whole number about 5% below
    the previous close: W has Lo a, Hi a+5, P a+1 (IBS 0.2, bought); Y has Lo a, Hi a+4, P a+1 (exactly 0.25:
    not); V has Hi a+3 (1/3: not); Z trades at one price all day (Hi = Lo: not)."""
    keys = ["Z", "Y", "W", "V"]
    m = uptrend_market(keys)
    t = 215
    for key in keys:
        m.plant(key, t - 2, by_1530=-0.01)
        m.plant(key, t - 1, by_1530=-0.01)
    panel0 = m.panel()
    for key, hi in (("W", 5.0), ("Y", 4.0), ("V", 3.0)):
        k = m.i(key)
        a = float(math.floor(panel0.C[t - 1, k] * 0.95))
        m.price_at[("O", t, k)] = a + 2.0
        m.price_at[("P", t, k)] = a + 1.0
        m.hl[(t, 3, k)] = (a + hi, a + 1.0)
        m.hl[(t, 6, k)] = (a + 2.0, a)
    k = m.i("Z")
    a = float(math.floor(panel0.C[t - 1, k] * 0.95))
    m.price_at[("O", t, k)] = m.price_at[("P", t, k)] = a + 1.0
    panel = m.panel()
    f = Facts(panel)
    assert [f.ibs(t, m.i(x)) for x in ("W", "Y")] == [0.2, 0.25] and abs(f.ibs(t, m.i("V")) - 1 / 3) < 1e-12
    assert math.isnan(f.ibs(t, m.i("Z")))
    for key in keys:
        k = m.i(key)
        assert f.rsi_star(t, k) <= 5 and f.tstar(t, k) > f.a200_star(t, k) * (1 + 1e-7), key
    W, N = weights(rule("D02"), panel)
    assert held_on(N, panel, t) == ["V", "W", "Y", "Z"], held_on(N, panel, t)
    W, N = weights(rule("D02", "ibs"), panel)
    assert held_on(N, panel, t) == ["W"], held_on(N, panel, t)
    assert_same((W, N), oracle("D02", "ibs", panel), panel, "D02 ibs")


# ====================================================================================================== D03
def pay(m, key, sessions, amount=1.0):
    for d in sessions:
        m.dividend[d, m.i(key)] = amount


def test_d03_buys_five_sessions_before_the_exdate_and_sells_the_session_before():
    """D03 l.97-116. Flat prices of $100. A pays $1 on sessions 20 and 83 (63 apart). On d = 78 the flag of 83 is
    readable, 79-82 carry none and 83 - 20 = 63: bought at the close of 78 with exit session 82 (N[78..81] = 1/20,
    W[79..82] = 1/20; the ex-date's night is not held). A leaves the universe after the purchase: no matter
    (l.122-123). On 15 the ex-date of 20 has no earlier dividend: not bought. M pays every 21 sessions and S every
    126: never bought. The ex_close neighbour (l.136-137) holds 78..82 and sells at the close of 83."""
    m = Market(["S", "A", "M"], 140)
    pay(m, "A", [20, 83])
    pay(m, "M", range(10, 140, 21))
    pay(m, "S", [5, 131])
    m.U[79:, m.i("A")] = 0
    panel = m.panel()
    k = m.i("A")
    W, N = weights(rule("D03"), panel)
    assert held_days(N, panel, "A") == [78, 79, 80, 81], held_days(N, panel, "A")
    assert (W[79:83, :, k] == W20).all() and (W[83, :, k] == 0).all() and (W[78, :, k] == 0).all()
    assert held_days(N, panel, "M") == [] and held_days(N, panel, "S") == []
    assert_same((W, N), oracle("D03", None, panel), panel, "D03")
    W, N = weights(rule("D03", "ex_close"), panel)
    assert held_days(N, panel, "A") == [78, 79, 80, 81, 82], held_days(N, panel, "A")
    assert (W[79:84, :, k] == W20).all() and (W[84, :, k] == 0).all()
    assert_same((W, N), oracle("D03", "ex_close", panel), panel, "D03 ex_close")


def test_d03_quarterly_cycle_is_50_to_75_sessions():
    """D03 l.104-106: 50 <= (d+5) - j* <= 75. Four keys go ex on session 100 after a dividend 49, 50, 75 and 76
    sessions earlier: only g50 and g75 are bought, on 95."""
    m = Market(["g76", "g50", "g49", "g75"], 110)
    for g in (49, 50, 75, 76):
        pay(m, f"g{g}", [100 - g, 100])
    panel = m.panel()
    W, N = weights(rule("D03"), panel)
    assert held_on(N, panel, 95) == ["g50", "g75"], held_on(N, panel, 95)
    assert N[:95].sum() == 0
    assert_same((W, N), oracle("D03", None, panel), panel, "D03")


def test_d03_cycle_counts_from_the_last_dividend_and_the_flag_mixes_events():
    """D03 l.89-92, l.102-106 and l.193-194: S pays on 10, splits 2 for 1 on 73 and pays on 136. On 68 the flag of
    73 is up and 73 - 10 = 63, so S is bought before its split (the flag cannot tell a split from a dividend five
    sessions ahead; dividend[73] is not readable on 68). On 131 the last dividend is still 10 (the split is no
    dividend): 126 sessions, not bought."""
    m = Market(["S"], 140)
    pay(m, "S", [10, 136])
    m.split[73, 0] = 2.0
    panel = m.panel()
    W, N = weights(rule("D03"), panel)
    assert held_days(N, panel, "S") == [68, 69, 70, 71], held_days(N, panel, "S")
    assert_same((W, N), oracle("D03", None, panel), panel, "D03")


def test_d03_an_event_inside_the_hold_excludes_it():
    """D03 l.102 and l.119-120: T pays on 22 and 73 (51 apart) and splits on 70, inside 69..72: not bought on 68.
    On 65 the split of 70 comes 48 sessions after the dividend: not bought either. U pays on 22 and 73 only: bought
    on 68."""
    m = Market(["U", "T"], 90)
    pay(m, "T", [22, 73])
    m.split[70, m.i("T")] = 2.0
    pay(m, "U", [22, 73])
    panel = m.panel()
    W, N = weights(rule("D03"), panel)
    assert held_days(N, panel, "T") == [] and held_days(N, panel, "U") == [68, 69, 70, 71]
    assert_same((W, N), oracle("D03", None, panel), panel, "D03")


def test_d03_needs_the_universe_and_a_trade_by_1530():
    """D03 l.100: U[d,k] = 1 and P(d,k) finite. A, B and C pay on 37 and 100; B is out of the universe on 95 and C
    has no trade by 15:30 on 95. Only A is bought."""
    m = Market(["C", "B", "A"], 110)
    for key in "ABC":
        pay(m, key, [37, 100])
    m.U[95, m.i("B")] = 0
    m.no_trade[95, m.i("C")] = True
    panel = m.panel()
    W, N = weights(rule("D03"), panel)
    assert held_on(N, panel, 95) == ["A"], held_on(N, panel, 95)
    assert_same((W, N), oracle("D03", None, panel), panel, "D03")


def test_d03_places_go_to_the_highest_trailing_yield_restated_for_splits():
    """D03 l.93-95 and l.107-108: at most 20 held; candidates by Y = 4 x dividend[j*] / (P x splits since j*),
    highest first. 21 keys go ex on 100 after a dividend on 37: K01..K20 pay $1.15 to $1.625 on a $100 stock; S
    pays $1.00 and then splits 2 for 1 on 47, so its dividend per today's share is $0.50 on a $49.50 price
    (Y about 0.040, the lowest; without the split it would be about 0.081, the highest). Bought: K01..K20."""
    names = [f"K{i:02d}" for i in range(1, 21)] + ["S"]
    keys = [names[i] for i in np.random.default_rng(6).permutation(21)]
    m = Market(keys, 110)
    for n, key in enumerate(names[:20]):
        pay(m, key, [37, 100], 1.15 + 0.025 * n)
    pay(m, "S", [37, 100], 1.0)
    m.split[47, m.i("S")] = 2.0
    panel = m.panel()
    f = Facts(panel)
    ys = {key: f.trailing_yield(95, m.i(key)) for key in names}
    assert min(ys, key=ys.get) == "S" and 4 * 1.0 / f.P(95, m.i("S")) > max(ys.values())
    W, N = weights(rule("D03"), panel)
    assert held_on(N, panel, 95) == sorted(names[:20]), sorted(set(names) - set(held_on(N, panel, 95)))
    assert_same((W, N), oracle("D03", None, panel), panel, "D03")


def test_d03_yield_ties_go_to_the_key_name():
    """D03 l.107-108 and l.129-130: 21 candidates; TA and TB have identical prices and dividends, the lowest
    yield: TA (the earlier name) takes the 20th place."""
    names = [f"K{i:02d}" for i in range(1, 20)] + ["TB", "TA"]
    m = Market(names, 110)
    for n, key in enumerate(names[:19]):
        pay(m, key, [37, 100], 1.2 + 0.02 * n)
    pay(m, "TA", [37, 100], 1.0)
    pay(m, "TB", [37, 100], 1.0)
    panel = m.panel()
    W, N = weights(rule("D03"), panel)
    assert held_on(N, panel, 95) == sorted(names[:19] + ["TA"]), held_on(N, panel, 95)
    assert_same((W, N), oracle("D03", None, panel), panel, "D03")


def test_d03_high_yield_neighbour_compares_with_the_median_of_all_recent_payers():
    """D03 l.143-145: a candidate also needs Y at or above the median Y over all keys with U = 1, a 15:30 price
    and a dividend within the last 252 sessions, that session. On d = 320: five candidates (ex on 325, paid on
    262) with yields 0.02 to 0.06, and four payers not going ex (paid on 300) with yields 0.01, 0.07, 0.08, 0.09:
    the median of the nine is 0.05, so c05 and c06 are bought (c05 equals the median). A payer whose last
    dividend was on 10 (yield 0.5) and a key that never paid are not in the median (the candidates' own median
    would be 0.04; with the old payer the median would be 0.055)."""
    cands = {"c02": 0.02, "c03": 0.03, "c04": 0.04, "c05": 0.05, "c06": 0.06}
    others = {"p01": 0.01, "p07": 0.07, "p08": 0.08, "p09": 0.09}
    keys = ["old", "none"] + list(others) + list(cands)
    m = Market(keys, 330)
    for key, y in cands.items():
        pay(m, key, [262, 325], y * 100 / 4)
    for key, y in others.items():
        pay(m, key, [300], y * 100 / 4)
    pay(m, "old", [10], 12.5)
    for key in list(cands) + list(others) + ["old"]:              # start above $100 by the dividends paid by 320
        k = m.i(key)
        m.start_price[k] = 100.0 + m.dividend[:321, k].sum()
    panel = m.panel()
    f = Facts(panel)
    ref = [f.trailing_yield(320, m.i(key)) for key in list(cands) + list(others)]
    assert median(ref) == f.trailing_yield(320, m.i("c05"))
    W, N = weights(rule("D03", "high_yield"), panel)
    assert held_on(N, panel, 320) == ["c05", "c06"], held_on(N, panel, 320)
    assert_same((W, N), oracle("D03", "high_yield", panel), panel, "D03 high_yield")
    W, N = weights(rule("D03"), panel)
    assert held_on(N, panel, 320) == sorted(cands), held_on(N, panel, 320)


def test_d03_a_halt_on_the_exit_session_does_not_change_the_rule():
    """D03 l.124-126: the rule does not test for halts; it sets its weights and the engine holds what it cannot
    sell. A is bought on 78 (ex on 83) and has no daily bar on its exit session 82: N[82] is still 0."""
    m = Market(["A"], 100)
    pay(m, "A", [20, 83])
    m.halted[82, 0] = True
    panel = m.panel()
    W, N = weights(rule("D03"), panel)
    assert held_days(N, panel, "A") == [78, 79, 80, 81], held_days(N, panel, "A")


# ====================================================================================================== D04
NIGHT_KEYS = [f"N{i:02d}" for i in range(1, 25)]                 # N24 has the highest nights


def night_market(extra=(), n_days=60, start="2016-01-04", seed=8) -> Market:
    """N01..N24 earn a constant night of 1 to 24 bp and flat days; `extra` keys earn 30 bp a night (always among
    the best). Columns are shuffled."""
    names = NIGHT_KEYS + list(extra)
    keys = [names[i] for i in np.random.default_rng(seed).permutation(len(names))]
    m = Market(keys, n_days, start)
    for n, key in enumerate(NIGHT_KEYS):
        m.nt[1:, m.i(key)] = 0.0001 * (n + 1)
    for key in extra:
        m.nt[1:, m.i(key)] = 0.003
    return m


def test_d04_holds_the_20_best_mean_nights_one_night_at_a_time():
    """D04 l.87-97: S = the mean of night over d-20..d (21 nights, today's included) with at least 20 finite;
    the 20 highest are held from the close of d to the open of d+1 (N[d] = 1/20; W = 0 in every bar). night[0]
    is undefined, so S first exists on session 20; nothing on the last session (d+1 must exist)."""
    m = night_market()
    panel = m.panel()
    W, N = weights(rule("D04"), panel)
    assert (W == 0).all()
    assert N[:20].sum() == 0 and N[-1].sum() == 0
    for d in range(20, m.D - 1):
        assert held_on(N, panel, d) == NIGHT_KEYS[4:], (d, held_on(N, panel, d))
    assert_same((W, N), oracle("D04", None, panel), panel, "D04")


def test_d04_window_is_21_nights_with_today_included():
    """D04 l.87: j = d-20 .. d. N01 (the lowest) earns 5% on the night into session 30: held on decisions 30 to 50
    (its window holds that night), not on 29 or 51."""
    m = night_market()
    m.nt[30, m.i("N01")] = 0.05
    panel = m.panel()
    W, N = weights(rule("D04"), panel)
    assert held_days(N, panel, "N01") == list(range(30, 51)), held_days(N, panel, "N01")
    assert_same((W, N), oracle("D04", None, panel), panel, "D04")


def test_d04_needs_20_of_the_21_nights():
    """D04 l.87-89: S is defined with at least 20 finite nights of 21. H1 misses its night on 33 (no official
    open): still held every session. H2 misses 33 and 36: not held on decisions 36 to 53, whose windows hold both."""
    m = night_market(extra=("H1", "H2"))
    m.no_open[33, m.i("H1")] = True
    m.no_open[[33, 36], m.i("H2")] = True
    panel = m.panel()
    W, N = weights(rule("D04"), panel)
    assert held_days(N, panel, "H1") == list(range(20, m.D - 1))
    assert held_days(N, panel, "H2") == [d for d in range(20, m.D - 1) if not 36 <= d <= 53], held_days(N, panel, "H2")
    assert_same((W, N), oracle("D04", None, panel), panel, "D04")


def test_d04_skips_ex_date_nights_and_counts_dividends_in_the_night():
    """D04 l.92-93 and l.104-106: known["exdate"][d+1] = 1 excludes the pick on d. H3 (30 bp a night) pays $5 on
    session 40: not held on 39, held on 38 and 40. DV earns 6.5 bp a night (with H3 and N07..N24, the 20th) and
    pays $5 on 45: its night[45] is a total return (0.065%), so it stays among the 20 on 45..59 (not on 44); read
    from raw prices the dividend would look like a 5% loss inside its window."""
    m = night_market(extra=("H3", "DV"))
    m.dividend[40, m.i("H3")] = 5.0
    m.nt[1:, m.i("DV")] = 0.00065
    m.dividend[45, m.i("DV")] = 5.0
    panel = m.panel()
    assert panel.known["exdate"][40, m.i("H3")] == 1 and abs(panel.night[45, m.i("DV")] - 0.00065) < 1e-12
    W, N = weights(rule("D04"), panel)
    assert 39 not in held_days(N, panel, "H3") and {38, 40} <= set(held_days(N, panel, "H3"))
    assert held_days(N, panel, "DV") == [d for d in range(20, m.D - 1) if d != 44], held_days(N, panel, "DV")
    assert_same((W, N), oracle("D04", None, panel), panel, "D04")


def test_d04_needs_the_universe_and_a_trade_by_1530():
    """D04 l.92: U[d,k] = 1 and P(d,k) finite. H4 is out of the universe on 35; H5 has no trade by 15:30 on 36."""
    m = night_market(extra=("H4", "H5"))
    m.U[35, m.i("H4")] = 0
    m.no_trade[36, m.i("H5")] = True
    panel = m.panel()
    W, N = weights(rule("D04"), panel)
    assert 35 not in held_days(N, panel, "H4") and 36 not in held_days(N, panel, "H5")
    assert {34, 36} <= set(held_days(N, panel, "H4")) and {35, 37} <= set(held_days(N, panel, "H5"))
    assert_same((W, N), oracle("D04", None, panel), panel, "D04")


def test_d04_ties_go_to_the_key_name():
    """D04 l.94 and l.115-116: TA and TB have the same nights as N05, the 20th; with them three keys share the
    last place and the earliest name, N05, keeps it."""
    m = night_market(extra=("TB", "TA"))
    for key in ("TA", "TB"):
        m.nt[:, m.i(key)] = m.nt[:, m.i("N05")]
    panel = m.panel()
    assert np.array_equal(panel.night[:, m.i("TA")], panel.night[:, m.i("N05")], equal_nan=True)
    W, N = weights(rule("D04"), panel)
    for d in range(20, m.D - 1):
        assert held_on(N, panel, d) == NIGHT_KEYS[4:], (d, held_on(N, panel, d))
    assert_same((W, N), oracle("D04", None, panel), panel, "D04")


def test_d04_week_neighbour_needs_all_5_nights():
    """D04 l.89 and l.125-126: a 5-night window needs 5 of 5. Picks start on session 5 (nights 1..5). H6 misses
    its night on 30: not held on decisions 30 to 34."""
    m = night_market(extra=("H6",))
    m.no_open[30, m.i("H6")] = True
    panel = m.panel()
    W, N = weights(rule("D04", "week"), panel)
    assert N[:5].sum() == 0 and len(held_on(N, panel, 5)) == 20
    assert held_days(N, panel, "H6") == [d for d in range(5, m.D - 1) if not 30 <= d <= 34]
    assert_same((W, N), oracle("D04", "week", panel), panel, "D04 week")


def test_d04_year_neighbour_needs_240_of_252_nights():
    """D04 l.89 and l.122-124: a 252-night window needs 240 finite. From 2016-01-04 the first decision with 240
    nights is session 240 (nights 1..240). H7 misses 12 nights (sessions 100-111): it has 240 only once the window
    is full, from session 252 (nights 1..252). H8 misses 13: never held on this panel."""
    m = night_market(extra=("H7", "H8"), n_days=262)
    gaps = list(range(100, 113))
    m.no_open[gaps[:12], m.i("H7")] = True
    m.no_open[gaps, m.i("H8")] = True
    panel = m.panel()
    W, N = weights(rule("D04", "year"), panel)
    assert N[:240].sum() == 0 and len(held_on(N, panel, 240)) == 20
    assert held_days(N, panel, "H7") == list(range(252, m.D - 1)), held_days(N, panel, "H7")
    assert held_days(N, panel, "H8") == [], held_days(N, panel, "H8")
    assert_same((W, N), oracle("D04", "year", panel), panel, "D04 year")


# ====================================================================================================== early closes
EARLY = "2016-11-25"                                   # a 13:00 close: 7 bars, the decision at 12:45 reads bars 0..5


def test_d02_early_close_reads_bar_5():
    """D02 l.91-93 and l.136: on 2016-11-25 (session 227, 7 bars) the decision is at 12:45 from bars 0 to 5. A falls
    1% on the two sessions before and is 3% down at 12:30 (bar 5) but closes 2% up at 13:00: bought. B is flat at
    12:30 and closes 8% down: not bought (reading bar 6 would swap them)."""
    m = uptrend_market(["B", "A"], n_days=235)
    t = m.at(EARLY)
    assert m.n_bars[t] == 7
    for key in ("A", "B"):
        m.plant(key, t - 2, by_1530=-0.01)
        m.plant(key, t - 1, by_1530=-0.01)
    m.plant("A", t, by_1530=-0.03, day=0.02)
    m.plant("B", t, by_1530=0.0, day=-0.08)
    panel = m.panel()
    f = Facts(panel)
    assert f.rsi_star(t, m.i("A")) <= 5 < f.rsi_star(t, m.i("B"))
    W, N = weights(rule("D02"), panel)
    assert held_on(N, panel, t) == ["A"], held_on(N, panel, t)
    assert (W[t + 1, :, m.i("A")] == W20).all()
    assert_same((W, N), oracle("D02", None, panel), panel, "D02")


def test_d03_early_close_needs_a_trade_by_1230():
    """D03 l.86-87 and l.100, l.121: A and B pay on 164 and go ex on 232; the decision on 227 (the 13:00 close)
    needs a trade in bars 0..5. B has none there (it trades only in bar 6): not bought; A is."""
    m = Market(["B", "A"], 240)
    t = m.at(EARLY)
    for key in ("A", "B"):
        pay(m, key, [t + 5 - 68, t + 5])
    m.blank += [(t, b, m.i("B")) for b in range(6)]
    panel = m.panel()
    assert math.isnan(Facts(panel).P(t, m.i("B"))) and math.isfinite(float(panel.c[t, 6, m.i("B")]))
    W, N = weights(rule("D03"), panel)
    assert held_on(N, panel, t) == ["A"], held_on(N, panel, t)
    assert held_days(N, panel, "A") == [t, t + 1, t + 2, t + 3]
    assert_same((W, N), oracle("D03", None, panel), panel, "D03")


def test_d04_early_close_needs_a_trade_by_1230():
    """D04 l.85-86 and l.92, l.108: on the 13:00 close the pick needs a trade in bars 0..5. H9 earns 30 bp a night
    (always held) but on 2016-11-25 trades only in bar 6: not held that night, held the nights before and after."""
    m = night_market(extra=("H9",), n_days=60, start="2016-10-03")
    t = m.at(EARLY)
    assert m.n_bars[t] == 7
    m.blank += [(t, b, m.i("H9")) for b in range(6)]
    panel = m.panel()
    W, N = weights(rule("D04"), panel)
    assert t not in held_days(N, panel, "H9") and {t - 1, t + 1} <= set(held_days(N, panel, "H9"))
    assert_same((W, N), oracle("D04", None, panel), panel, "D04")


# ====================================================================================================== D03's payer twin
def runs_of(N) -> list[tuple[int, int, int]]:
    """(key, session bought at its close, session sold at its close) for every run of N > 0 (D if still held)."""
    D, K = N.shape
    out = []
    for k in range(K):
        d = 0
        while d < D:
            if N[d, k] > 1e-12:
                e = d
                while e < D and N[e, k] > 1e-12:
                    e += 1
                out.append((k, d, e))
                d = e
            else:
                d += 1
    return out


def payer_market() -> Market:
    """Three groups of eight quarterly payers on their own calendars (ex on 30/93/156, 50/113/176 and 70/133/196)
    and six keys that never pay: each group's trades can move to the other two groups' payers."""
    rng = np.random.default_rng(29)
    names = [f"A{i}" for i in range(8)] + [f"B{i}" for i in range(8)] + [f"C{i}" for i in range(8)] + \
            [f"X{i}" for i in range(6)]
    keys = [names[i] for i in rng.permutation(len(names))]
    m = Market(keys, 220)
    for k in range(m.K):
        g = rng.normal(0.0, rng.uniform(0.005, 0.03), m.D)
        g[0] = 0.0
        m.nt[:, k], m.u[:, k], m.w[:, k] = 0.3 * g, 0.6 * g, 0.1 * g
    for group, sessions in (("A", [30, 93, 156]), ("B", [50, 113, 176]), ("C", [70, 133, 196])):
        for i in range(8):
            pay(m, f"{group}{i}", sessions, round(float(rng.uniform(0.3, 1.5)), 4))
    return m


def test_d03_payer_twin_moves_each_trade_to_a_payer_without_an_exdate():
    """D03 l.159-163 (reported, not deciding): each trade keeps its sessions and weight and moves to a key with
    U = 1 at entry, a dividend in the 252 sessions before entry, no exdate flag from entry+1 to exit+1, not held
    by that twin over the span. (The volatility-quintile match is not checked here.) Skipped if the class offers
    no custom twin."""
    strategy = rule("D03")
    panel = cached("payer", payer_market)
    W, N = weights(strategy, panel)
    twin_of = getattr(strategy, "null_weights", None)
    out = twin_of(panel.for_rules(), np.random.default_rng(1)) if callable(twin_of) else None
    if out is None:
        pytest.skip("the D03 class offers no custom payer twin (null_weights returns None)")
    Wt, Nt = np.asarray(out[0], dtype=float), np.asarray(out[1], dtype=float)
    check_weight_rules(Wt, Nt, panel, "payer twin")
    spans = sorted((d, e) for _, d, e in runs_of(N))
    twin = runs_of(Nt)
    assert len(spans) > 0 and len(twin) > 0
    remaining = list(spans)
    for k, d, e in twin:
        assert (d, e) in remaining, f"a twin trade {panel.keys[k]} {d}..{e} with no rule trade of that span"
        remaining.remove((d, e))
        assert panel.U[d, k] == 1
        assert any(panel.dividend[j, k] > 0 for j in range(max(0, d - 252), d)), panel.keys[k]
        assert all(panel.known["exdate"][j, k] == 0 for j in range(d + 1, min(e + 2, len(panel.days)))), \
            (panel.keys[k], d, e)
    assert np.allclose(Wt, W_after_closes(Nt, panel), rtol=0, atol=1e-12)


# ====================================================================================================== D06
def test_d06_window_is_252_nights_with_today_included():
    """D06 (Terms, "Signal"): S over j = d-251 .. d, defined with at least 240 finite nights; nights before the
    panel count as missing, so the first pick on a panel from 2016-01-04 is on session 240. N01 (1 bp a night)
    earns 30% on the night into session 10: its mean puts it among the 20 on decisions 240 to 261 (the last whose
    window holds night 10), not from 262 on."""
    m = night_market(n_days=270)
    m.nt[10, m.i("N01")] = 0.30
    panel = m.panel()
    W, N = weights(rule("D06"), panel)
    assert (W == 0).all() and N[:240].sum() == 0 and len(held_on(N, panel, 240)) == 20
    assert held_days(N, panel, "N01") == list(range(240, 262)), held_days(N, panel, "N01")
    assert_same((W, N), oracle("D06", None, panel), panel, "D06")


def test_d06_window_ignores_the_universe_and_a_nan_flag_blocks():
    """D06 (Terms: "the window does not depend on U"; Decision step 1: known["exdate"][d+1] = 0 exactly, "a NaN
    flag does not count as 0"). H1 (30 bp a night) is out of the universe on sessions 0-239: its nights still count
    and it is held from 240. H2 (30 bp) has a NaN flag on session 250: not held on 249, held on 248 and 250."""
    m = night_market(extra=("H1", "H2"), n_days=262)
    m.U[:240, m.i("H1")] = 0
    m.exdate_nan.append((250, m.i("H2")))
    panel = m.panel()
    assert math.isnan(panel.known["exdate"][250, m.i("H2")])
    W, N = weights(rule("D06"), panel)
    assert held_days(N, panel, "H1") == list(range(240, 261)), held_days(N, panel, "H1")
    assert 249 not in held_days(N, panel, "H2") and {248, 250} <= set(held_days(N, panel, "H2"))
    assert_same((W, N), oracle("D06", None, panel), panel, "D06")


# ====================================================================================================== D07
JULY20 = "2016-07-20"            # July's beta and sigma come from sessions 5 to 124


def test_d07_ranks_the_residual_in_units_of_its_own_volatility():
    """D07 (Terms, "standardized residual"; Decision step 2): z = e / sigma5, lowest first. CALM (daily residual
    noise 0.2%) falls 2% against its fund; JUMPY (5%) falls 9%; F1..F3 (1%) fall 2.5%, 3% and 4%. In percent (D01)
    the four lowest are JUMPY, F3, F2, F1; in units of their own five-session residual volatility (D07) they are
    CALM (about -4.5), F3, F2 and F1, and JUMPY (about -0.8) is left out."""
    keys = ["F2", "JUMPY", "F1", "CALM", "F3"]
    m = noisy_market(keys, noise={"CALM": 0.002, "JUMPY": 0.05})
    t = m.at(JULY20)
    m.U[t] = 1
    for key, g in (("CALM", -0.02), ("JUMPY", -0.09), ("F1", -0.025), ("F2", -0.03), ("F3", -0.04)):
        m.plant(key, t - 1, day=g)
    panel = m.panel()
    W_want, N_want = oracle("D07", None, panel)
    assert held_on(N_want, panel, t) == ["CALM", "F1", "F2", "F3"]
    W, N = weights(rule("D07"), panel)
    assert held_on(N, panel, t) == ["CALM", "F1", "F2", "F3"], held_on(N, panel, t)
    assert held_days(N, panel, "CALM") == list(range(t, t + 5))
    assert_same((W, N), (W_want, N_want), panel, "D07")
    W1, N1 = weights(rule("D01"), panel)                 # D01's signal "residual" still ranks in percent
    assert held_on(N1, panel, t) == ["F1", "F2", "F3", "JUMPY"], held_on(N1, panel, t)


def test_d07_zero_volatility_or_no_beta_leaves_a_key_out():
    """D07 (Terms: sigma5 undefined when beta is, or when sigma1 is not above 0; Decision step 1). Z never moved in
    the 120 sessions before July (r = 0 exactly: beta 0, sigma1 0) and falls 8% on d-1: D01 buys it, D07 cannot rank
    it. S misses 41 of its 120 returns (79 left: no beta, no sigma). F1..F4 fall 1% to 4%."""
    keys = ["F3", "Z", "F1", "S", "F4", "F2"]
    m = noisy_market(keys, noise={"Z": 0.0})
    t = m.at(JULY20)
    m.U[t] = 1
    m.no_open[list(range(10, 51)), m.i("S")] = True
    m.plant("Z", t - 1, day=-0.08)
    m.plant("S", t - 1, day=-0.08)
    fillers(m, ["F1", "F2", "F3", "F4"], t - 1)
    panel = m.panel()
    f = Facts(panel)
    assert f.beta(t, m.i("Z"), "XLF") == 0.0 and f.resid_sigma(t, m.i("Z"), "XLF") is None
    assert f.beta(t, m.i("S"), "XLF") is None
    W, N = weights(rule("D07"), panel)
    assert held_on(N, panel, t) == ["F1", "F2", "F3", "F4"], held_on(N, panel, t)
    assert_same((W, N), oracle("D07", None, panel), panel, "D07")
    W1, N1 = weights(rule("D01"), panel)
    assert held_on(N1, panel, t) == ["F2", "F3", "F4", "Z"], held_on(N1, panel, t)


def test_d07_sigma_divides_by_n_minus_1():
    """D07 (Terms: sigma1 "with n(m,k) - 1 in the denominator"). A has 80 returns in its window (no open on 40
    sessions), B has 120. Their falls are placed so that z_A = -2.000 and z_B = -2.002, so B takes the fourth place
    behind X1..X3 (z -5 to -6). Divided by n instead, A's |z| would grow by 0.63% and B's by 0.42%, and A would take
    it."""
    keys = ["X2", "B", "X1", "A", "X3"]
    m = noisy_market(keys)
    t = m.at(JULY20)
    m.U[t] = 1
    m.no_open[list(range(20, 60)), m.i("A")] = True
    f0 = Facts(m.panel())
    target = {"A": -2.000, "B": -2.002, "X1": -5.0, "X2": -5.5, "X3": -6.0}
    for key, z in target.items():
        m.plant(key, t - 1, day=z * math.sqrt(5) * f0.resid_sigma(t, m.i(key), "XLF"))
    panel = m.panel()
    f = Facts(panel)
    z = {key: (f.R(t, m.i(key), 5) - f.beta(t, m.i(key), "XLF") * f.Rf(t, "XLF", 5))
         / (math.sqrt(5) * f.resid_sigma(t, m.i(key), "XLF")) for key in keys}
    assert all(abs(z[key] - target[key]) < 1e-9 for key in keys), z
    assert z["A"] / math.sqrt(79 / 80) < z["B"] / math.sqrt(119 / 120)          # the teeth: n would flip them
    W, N = weights(rule("D07"), panel)
    assert held_on(N, panel, t) == ["B", "X1", "X2", "X3"], held_on(N, panel, t)
    assert_same((W, N), oracle("D07", None, panel), panel, "D07")


def test_d07_sigma_is_taken_around_the_mean_of_the_residuals():
    """D07 (Terms: u differs from the regression's residuals only by the intercept, so sigma1 is their standard
    deviation). A drifted up 1% a session against its fund before July with little noise (0.2%): sigma1 about 0.2%
    although u's root mean square is about 1%. A falls 2% (z about -4.5); B (noise 0.4%) falls 2.5% (about -2.8);
    C, D, E (noise 1%) fall 3.5%, 2.8% and 2.3%. Picks: A, B, C, D. Measured by its root mean square A would be at
    about -0.9 and left out."""
    keys = ["E", "C", "A", "D", "B"]
    m = noisy_market(keys, noise={"A": 0.002, "B": 0.004}, drift={"A": 0.01})
    t = m.at(JULY20)
    m.U[t] = 1
    for key, g in (("A", -0.02), ("B", -0.025), ("C", -0.035), ("D", -0.028), ("E", -0.023)):
        m.plant(key, t - 1, day=g)
    panel = m.panel()
    f = Facts(panel)
    k = m.i("A")
    beta = f.beta(t, k, "XLF")
    us = [f.r(j, k) - beta * f.rf(j, "XLF") for j in range(5, 125)]
    rms = math.sqrt(sum(u * u for u in us) / (len(us) - 1))
    zA_rms = f.R(t, k, 5) / (math.sqrt(5) * rms)
    zE = f.R(t, m.i("E"), 5) / (math.sqrt(5) * f.resid_sigma(t, m.i("E"), "XLF"))
    assert zA_rms > zE                                   # the teeth: A would lose its place
    W_want, N_want = oracle("D07", None, panel)
    assert held_on(N_want, panel, t) == ["A", "B", "C", "D"]
    W, N = weights(rule("D07"), panel)
    assert held_on(N, panel, t) == ["A", "B", "C", "D"], held_on(N, panel, t)
    assert_same((W, N), (W_want, N_want), panel, "D07")


def test_d07_ties_go_to_the_key_name():
    """D07 (Ties: key name, ascending). KA, KB and KC have the same returns at prices of $100, $200 and $50 (their
    prices differ by powers of two, so every ratio is the same number): equal z. X1..X3 fall further; the last place
    goes to KA."""
    keys = ["KC", "X2", "KB", "X1", "KA", "X3"]
    m = noisy_market(keys)
    for key, price in (("KB", 200.0), ("KC", 50.0)):
        m.u[:, m.i(key)], m.w[:, m.i(key)] = m.u[:, m.i("KA")], m.w[:, m.i("KA")]
        m.start_price[m.i(key)] = price
    t = m.at(JULY20)
    m.U[t] = 1
    for key in ("KA", "KB", "KC"):
        m.plant(key, t - 1, day=-0.02)
    for key, g in (("X1", -0.06), ("X2", -0.07), ("X3", -0.08)):
        m.plant(key, t - 1, day=g)
    panel = m.panel()
    f = Facts(panel)
    zs = {key: f.R(t, m.i(key), 5) / f.resid_sigma(t, m.i(key), "XLF") for key in ("KA", "KB", "KC")}
    assert len(set(zs.values())) == 1, zs
    W, N = weights(rule("D07"), panel)
    assert held_on(N, panel, t) == ["KA", "X1", "X2", "X3"], held_on(N, panel, t)
    assert_same((W, N), oracle("D07", None, panel), panel, "D07")


# ====================================================================================================== D08
QUARTERS = [10, 73, 136, 199]    # D4 = 10, D1 = 199: p = 262, the entry on 252


def test_d08_enters_ten_sessions_before_the_predicted_exdate_and_exits_before_the_actual_one():
    """D08 (Terms: p = D4 + 252; Decision steps 1, 2 and 4; "Which returns are earned"). Payers with dividends on
    10, 73, 136 and 199 are bought at the close of 252 (p - 10) and differ in what comes next: ON pays on 262 (held
    252..260, sold at the close of 261; the ex-date's night is not held), LATE on 263 (sold at the cap, 262), NONE
    never (sold at the cap), EARLY on 257 (sold at 256: tomorrow's flag is read one session ahead), and SPLIT pays on
    262 but splits on 256 (sold at 255: the flag cannot tell a split from a dividend)."""
    keys = ["SPLIT", "NONE", "ON", "EARLY", "LATE"]
    m = Market(keys, 290)
    for key, nxt in (("ON", [262]), ("LATE", [263]), ("NONE", []), ("EARLY", [257]), ("SPLIT", [262])):
        pay(m, key, QUARTERS + nxt)
    m.split[256, m.i("SPLIT")] = 2.0
    panel = m.panel()
    W, N = weights(rule("D08"), panel)
    expect = {"ON": 261, "LATE": 262, "NONE": 262, "EARLY": 256, "SPLIT": 255}       # the session sold
    for key, sold in expect.items():
        assert held_days(N, panel, key) == list(range(252, sold)), (key, held_days(N, panel, key))
        k = m.i(key)
        assert (W[253:sold + 1, :, k] == W20).all() and (W[sold + 1, :, k] == 0).all() and (W[252, :, k] == 0).all()
    assert_same((W, N), oracle("D08", None, panel), panel, "D08")


def test_d08_needs_four_past_dividends_in_a_quarterly_cycle():
    """D08 (Terms: D1..D4 defined; the quarterly-cycle test 50 <= p - D1 <= 75, i.e. 177 <= D1 - D4 <= 202). All
    pay again on 262. Bought on 252: B177 (10, 70, 130, 187), B202 (10, 80, 150, 212) and CAL (10, 75, 140, 195: gaps
    65, 65, 55, whose previous gap would predict 250). Never bought: C176 (10, 70, 140, 186), C203 (10, 80, 150,
    213), THREE (73, 136, 199), MONTHLY (every 21 sessions) and SEMI (10, 136)."""
    calendars = {"B177": [10, 70, 130, 187], "B202": [10, 80, 150, 212], "CAL": [10, 75, 140, 195],
                 "C176": [10, 70, 140, 186], "C203": [10, 80, 150, 213], "THREE": [73, 136, 199],
                 "MONTHLY": list(range(10, 262, 21)), "SEMI": [10, 136]}
    keys = ["SEMI", "C203", "B177", "THREE", "CAL", "MONTHLY", "B202", "C176"]
    m = Market(keys, 290)
    for key, sessions in calendars.items():
        pay(m, key, sessions + [262])
    panel = m.panel()
    W, N = weights(rule("D08"), panel)
    for key in ("B177", "B202", "CAL"):
        assert held_days(N, panel, key) == list(range(252, 261)), (key, held_days(N, panel, key))
    for key in ("C176", "C203", "THREE", "MONTHLY", "SEMI"):
        assert held_days(N, panel, key) == [], (key, held_days(N, panel, key))
    assert_same((W, N), oracle("D08", None, panel), panel, "D08")


def test_d08_entry_needs_the_universe_a_trade_and_no_flag_tomorrow():
    """D08 (Decision step 2): U[d] = 1, P finite, and known["exdate"][d+1] = 0 exactly; "a NaN flag also blocks the
    entry". On QUARTERS' calendar (and paying on 262): UOUT is out of the universe on 252, NOTRADE has no trade by
    15:30 on 252, BLOCK splits on 253 and NANF has a NaN flag on 253: none is bought. OK is."""
    keys = ["NANF", "BLOCK", "OK", "NOTRADE", "UOUT"]
    m = Market(keys, 290)
    for key in keys:
        pay(m, key, QUARTERS + [262])
    m.U[252, m.i("UOUT")] = 0
    m.no_trade[252, m.i("NOTRADE")] = True
    m.split[253, m.i("BLOCK")] = 2.0
    m.exdate_nan.append((253, m.i("NANF")))
    panel = m.panel()
    W, N = weights(rule("D08"), panel)
    assert held_on(N, panel, 252) == ["OK"], held_on(N, panel, 252)
    assert N[:, [m.i(k) for k in keys if k != "OK"]].sum() == 0
    assert_same((W, N), oracle("D08", None, panel), panel, "D08")


def test_d08_a_nan_flag_does_not_end_a_hold_but_the_cap_still_does():
    """D08 (Decision step 1): "A NaN flag does not trigger the exit; the cap still does." NANH (QUARTERS, nothing
    after) has a NaN flag on 257: held 252..261, sold at the cap on 262."""
    m = Market(["NANH"], 290)
    pay(m, "NANH", QUARTERS)
    m.exdate_nan.append((257, 0))
    panel = m.panel()
    W, N = weights(rule("D08"), panel)
    assert held_days(N, panel, "NANH") == list(range(252, 262)), held_days(N, panel, "NANH")
    assert_same((W, N), oracle("D08", None, panel), panel, "D08")


def test_d08_places_go_to_the_highest_trailing_yield_restated_for_splits():
    """D08 (Terms, trailing yield with j* = D1; Decision step 3): at most 20 held; candidates by
    Y = 4 x dividend[D1] / (P x splits since D1), highest first, ties by name. 22 payers on QUARTERS' calendar:
    K01..K19 pay $1.20 to $1.56, TA and TB $1.00 each (identical: a tie), S pays $0.90 and splits 2 for 1 on 210, so
    its D1 dividend is $0.45 a share on a price of about $48 (the lowest yield, about 3.7%; unrestated it would be the
    highest, about 7.5%). Bought on 252: K01..K19 and TA."""
    names = [f"K{i:02d}" for i in range(1, 20)] + ["TB", "TA", "S"]
    keys = [names[i] for i in np.random.default_rng(12).permutation(len(names))]
    m = Market(keys, 290)
    for n, key in enumerate(names[:19]):
        pay(m, key, QUARTERS + [262], 1.2 + 0.02 * n)
    for key in ("TA", "TB"):
        pay(m, key, QUARTERS + [262], 1.0)
    pay(m, "S", QUARTERS + [262], 0.9)
    m.split[210, m.i("S")] = 2.0
    panel = m.panel()
    f = Facts(panel)
    y = {key: 4 * float(panel.dividend[199, m.i(key)]) / f.P(252, m.i(key)) for key in names}
    restated = dict(y, S=y["S"] / 2)
    assert min(restated, key=restated.get) == "S" and y["S"] == max(y.values()) and y["TA"] == y["TB"]
    W, N = weights(rule("D08"), panel)
    assert held_on(N, panel, 252) == sorted(names[:19] + ["TA"]), sorted(set(names) - set(held_on(N, panel, 252)))
    assert_same((W, N), oracle("D08", None, panel), panel, "D08")


def test_d08_nothing_is_sold_on_the_panels_last_session():
    """D08 (Decision step 1: "On the panel's last session nothing is sold"). A (QUARTERS, nothing after) is bought on
    252 on a panel whose last session, 262, is its cap session: it is still held at that close."""
    m = Market(["A"], 263)
    pay(m, "A", QUARTERS)
    panel = m.panel()
    W, N = weights(rule("D08"), panel)
    assert held_days(N, panel, "A") == list(range(252, 263)), held_days(N, panel, "A")


def test_d08_early_close_entry_needs_a_trade_by_1230():
    """D08 (Terms, P(d,k) from bars 0..L(d)): the entry day 2017-07-03 is a 13:00 close. A and B are on a calendar
    whose prediction falls ten sessions later; B trades only in bar 6 (12:30-13:00) that day: A is bought, B is
    not."""
    m = Market(["B", "A"], 400)
    t = m.at("2017-07-03")
    assert m.n_bars[t] == 7
    d4 = t - 242
    for key in ("A", "B"):
        pay(m, key, [d4, d4 + 63, d4 + 126, d4 + 189, d4 + 252])
    m.blank += [(t, b, m.i("B")) for b in range(6)]
    panel = m.panel()
    W, N = weights(rule("D08"), panel)
    assert held_on(N, panel, t) == ["A"], held_on(N, panel, t)
    assert held_days(N, panel, "A") == list(range(t, t + 9))
    assert_same((W, N), oracle("D08", None, panel), panel, "D08")
