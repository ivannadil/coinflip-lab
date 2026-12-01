"""League 4's five rules, as written in research/drafts/league-4/D01 to D05 (and their README). Paper research only.

Each class is a StockStrategy (qlab/stocks/base.py): weights(panel) -> (W, N) on the rules view, using only what
section 3 of research/CONVENTIONS-STOCKS.md lets a decision know. Where a draft could be read two ways, the reading
taken is written in research/drafts/league-4/RECONCILIATION.md (the one that can only make results worse).

Shared terms of the drafts:
    L(d)     the last bar that ends by the 15:45 decision: panel.close_bars()[d] - 1 (bar 11 of 13, bar 5 of 7)
    P(d,k)   the last finite close in bars 0 .. L(d) of day d (the last trade at or before 15:30); NaN if none
    r(j,k)   the daily total return of an earlier session, (1 + night[j]) x C[j] / O[j] - 1
    y(d,k)   today's return to 15:30, (1 + night[d]) x P(d) / O[d] - 1
    ties     go to the key name, ascending

make(strategy_name, params) builds a rule from a draft's `strategy` field and its (merged) params.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

from .. import cal
from .base import StockStrategy
from .panel import SECTOR_FUNDS, StockPanel

TIE_TOLERANCE = 1e-7         # "above an average" means above it by more than one part in ten million


# ====================================================================================================== shared pieces
def _check_bars(rule: StockStrategy, panel: StockPanel) -> None:
    if int(panel.bar_minutes) != int(rule.bar_minutes):
        raise ValueError(f"{rule.name} is written for {rule.bar_minutes}-minute bars; the panel has "
                         f"{panel.bar_minutes}-minute bars")


def last_trade_by(c: np.ndarray, last_bar: np.ndarray) -> np.ndarray:
    """P: the last finite close in bars 0 .. last_bar[d] of each day (c is D x B x K, or D x B for one fund)."""
    one = c.ndim == 2
    c3 = c[:, :, None] if one else c
    D, B, K = c3.shape
    out = np.full((D, K), np.nan)
    carried = np.full((D, K), np.nan)
    for b in range(B):
        carried = np.where(np.isfinite(c3[:, b]), c3[:, b], carried)
        at = last_bar == b
        out[at] = carried[at]
    return out[:, 0] if one else out


def _ratio(a, b):
    with np.errstate(all="ignore"):
        out = a / b
    return np.where(np.isfinite(out), out, np.nan)


def daily_returns(night, O, C) -> np.ndarray:
    """r = (1 + night) x C / O - 1, NaN where an input is missing."""
    return (1.0 + night) * _ratio(C, O) - 1.0


def name_order(keys) -> np.ndarray:
    """Each key's position in name order (for ties)."""
    order = np.argsort(np.array(keys, dtype=object), kind="stable")
    rank = np.empty(len(keys), dtype=np.int64)
    rank[order] = np.arange(len(keys))
    return rank


def take_best(candidates: np.ndarray, score: np.ndarray, names: np.ndarray, count: int, highest: bool) -> np.ndarray:
    """Indices of the first `count` candidates by score (highest or lowest first), ties by name."""
    idx = np.flatnonzero(candidates)
    if count <= 0 or not len(idx):
        return idx[:0]
    s = score[idx]
    order = np.lexsort((names[idx], -s if highest else s))
    return idx[order[:count]]


def lag_product(r: np.ndarray, sessions: int) -> np.ndarray:
    """Product over the `sessions` earlier sessions d-sessions .. d-1 of (1 + r); NaN if any is missing or before
    the panel. An empty product (sessions = 0) is 1."""
    out = np.ones_like(r)
    for lag in range(1, sessions + 1):
        shifted = np.full_like(r, np.nan)
        if lag < len(r):
            shifted[lag:] = r[:-lag]
        out = out * (1.0 + shifted)
    return out


def _fund_arrays(panel: StockPanel, last_bar: np.ndarray):
    """For the nine sector funds (columns in SECTOR_FUNDS order): night, O, C and P (D x 9 each), NaN where a
    fund is not on the panel."""
    D = len(panel.days)
    night, O, C, P = (np.full((D, len(SECTOR_FUNDS)), np.nan) for _ in range(4))
    for i, name in enumerate(SECTOR_FUNDS):
        fund = panel.ref.get(name)
        if fund is None:
            continue
        night[:, i], O[:, i], C[:, i] = fund.night, fund.O, fund.C
        P[:, i] = last_trade_by(fund.c, last_bar)
    return night, O, C, P


def _gather(by_fund: np.ndarray, sector: np.ndarray) -> np.ndarray:
    """D x K: each key's sector fund's value (NaN where the sector is -1)."""
    ok = (sector >= 0) & (sector < by_fund.shape[1])
    out = np.take_along_axis(by_fund, np.where(ok, sector, 0), axis=1)
    return np.where(ok, out, np.nan)


def monthly_betas(panel: StockPanel, r: np.ndarray, r_fund: np.ndarray, window: int, min_sessions: int,
                  with_sigma: bool = False):
    """D x K: beta(m,k), the least-squares slope with an intercept of r(j,k) on its month's sector fund's r_f(j), over
    the `window` sessions before the first session of month m, using the sessions where both exist; NaN with fewer
    than `min_sessions` of them, or when that window is not on the panel.

    with_sigma also returns sigma1(m,k) (D07): the sample standard deviation (n - 1) of u(j,k) = r(j,k) - beta x
    r_f(j) over the same sessions, NaN where beta is NaN or sigma1 is not above 0."""
    D, K = r.shape
    beta = np.full((D, K), np.nan)
    sigma = np.full((D, K), np.nan) if with_sigma else None
    months = panel.days.to_period("M")
    starts = np.flatnonzero(np.r_[True, months[1:] != months[:-1]])
    ends = np.r_[starts[1:], D]
    for i0, i1 in zip(starts, ends):
        if i0 == 0:
            month = months[0]
            first = cal.sessions(month.start_time, month.end_time)[0]
            if panel.days[0] != first:
                continue                                   # the month's first session is before the panel
        lo = max(0, i0 - window)
        if i0 - lo < min_sessions:
            continue
        sec = panel.sector[i0]
        for f in range(len(SECTOR_FUNDS)):
            cols = np.flatnonzero(sec == f)
            if not len(cols):
                continue
            x = r_fund[lo:i0, f][:, None]
            y = r[lo:i0][:, cols]
            both = np.isfinite(x) & np.isfinite(y)
            n = both.sum(axis=0)
            with np.errstate(all="ignore"):
                xm = np.where(both, x, 0.0).sum(axis=0) / n
                ym = np.where(both, y, 0.0).sum(axis=0) / n
                dx = np.where(both, x - xm, 0.0)
                dy = np.where(both, y - ym, 0.0)
                slope = (dx * dy).sum(axis=0) / (dx * dx).sum(axis=0)
            slope[(n < min_sessions) | ~np.isfinite(slope)] = np.nan
            beta[i0:i1, cols] = slope[None, :]
            if with_sigma:
                with np.errstate(all="ignore"):
                    u = np.where(both, y - slope[None, :] * x, 0.0)
                    um = u.sum(axis=0) / n
                    ss = (np.where(both, u - um, 0.0) ** 2).sum(axis=0)
                    sd = np.sqrt(ss / (n - 1.0))
                sd[~np.isfinite(slope) | ~np.isfinite(sd) | ~(sd > 0)] = np.nan
                sigma[i0:i1, cols] = sd[None, :]
    return (beta, sigma) if with_sigma else beta


def _bars_from_nights(N: np.ndarray, panel: StockPanel) -> np.ndarray:
    """W with W[d+1, b] = N[d] for every bar b < n_bars[d+1] (and nothing held during day 0)."""
    D, B, K = panel.o.shape
    W = np.zeros((D, B, K))
    if D > 1:
        W[1:] = N[:-1, None, :]
        W[np.arange(B)[None, :] >= panel.n_bars[:, None]] = 0.0
    return W


def sample_std(r: np.ndarray, window: int, min_obs: int) -> np.ndarray:
    """D x K: the standard deviation (n - 1) of r over the `window` sessions before each day, NaN with fewer than
    `min_obs` present (the twin's volatility, section 9)."""
    ok = np.isfinite(r)
    x = np.where(ok, r, 0.0)
    D, K = r.shape
    c1, c2, cn = (np.zeros((D + 1, K)) for _ in range(3))
    np.cumsum(x, axis=0, out=c1[1:])
    np.cumsum(x * x, axis=0, out=c2[1:])
    np.cumsum(ok, axis=0, out=cn[1:])
    hi = np.arange(D)
    lo = np.maximum(hi - window, 0)
    n = cn[hi] - cn[lo]
    with np.errstate(all="ignore"):
        var = (c2[hi] - c2[lo] - (c1[hi] - c1[lo]) ** 2 / n) / (n - 1.0)
    out = np.sqrt(np.maximum(var, 0.0))
    out[n < min_obs] = np.nan
    return out


def _known(panel: StockPanel, name: str, rule: str) -> np.ndarray:
    if name not in panel.known:
        raise ValueError(f"{rule} reads known[{name!r}], which this panel does not have")
    return np.asarray(panel.known[name], dtype=float)


# ====================================================================================================== D01 and D05
class _ResidualReversal(StockStrategy):
    """D01 and D05: each session buy the `picks_per_session` eligible keys with the lowest residual (or raw)
    formation return at the close, hold each `hold_sessions` sessions (a pick that is due to be sold is renewed),
    1/max_positions each."""
    version = "1"
    trading_hours = False
    signals = ("residual", "raw")

    def __init__(self, **params):
        super().__init__(**params)
        self.bar_minutes = int(self.params["bar_minutes"])
        if self.params["signal"] not in self.signals:
            raise ValueError(f"{self.name}: signal must be one of {self.signals}")

    # the formation return of a key and of the funds, to 15:30 of each day
    def _formation(self, panel, P, P_f, n_f, O_f, C_f):
        F = int(self.params["formation_sessions"])
        if self.trading_hours:
            today = _ratio(P, panel.O) - 1.0                              # x(d,k): open to 15:30
            earlier = _ratio(panel.C, panel.O) - 1.0                      # a(j,k): open to close
            today_f = _ratio(P_f, O_f) - 1.0
            earlier_f = _ratio(C_f, O_f) - 1.0
        else:
            today = (1.0 + panel.night) * _ratio(P, panel.O) - 1.0         # y(d,k): close of d-1 to 15:30
            earlier = daily_returns(panel.night, panel.O, panel.C)        # r(j,k)
            today_f = (1.0 + n_f) * _ratio(P_f, O_f) - 1.0
            earlier_f = daily_returns(n_f, O_f, C_f)
        R = (1.0 + today) * lag_product(earlier, F - 1) - 1.0
        R_f = (1.0 + today_f) * lag_product(earlier_f, F - 1) - 1.0
        return R, R_f

    def _extra_eligible(self, panel, R_f_by_fund, n_f, O_f, C_f, P_f) -> np.ndarray | None:
        return None

    def _stress(self, panel) -> np.ndarray | None:
        return None

    def weights(self, panel: StockPanel):
        _check_bars(self, panel)
        D, B, K = panel.o.shape
        W, N = self._zeros(panel)
        if D == 0 or K == 0:
            return W, N
        last_bar = panel.close_bars() - 1
        P = last_trade_by(panel.c, last_bar)
        n_f, O_f, C_f, P_f = _fund_arrays(panel, last_bar)
        r = daily_returns(panel.night, panel.O, panel.C)
        r_f = daily_returns(n_f, O_f, C_f)
        signal = self.params["signal"]
        window, minimum = int(self.params["beta_window"]), int(self.params["beta_min_sessions"])
        if signal == "standardized":
            beta, sigma1 = monthly_betas(panel, r, r_f, window, minimum, with_sigma=True)
        else:
            beta = monthly_betas(panel, r, r_f, window, minimum)
        R, R_f = self._formation(panel, P, P_f, n_f, O_f, C_f)
        sector = panel.sector
        e = R - beta * _gather(R_f, sector)
        if signal == "standardized":                      # D07: in units of the five-session residual volatility
            sigma5 = math.sqrt(int(self.params["formation_sessions"])) * sigma1
            score = e / sigma5
        else:
            score = e if signal == "residual" else R
        eligible = ((panel.U == 1) & (sector >= 0) & (sector <= 8) & np.isfinite(beta) & np.isfinite(e)
                    & np.isfinite(score))
        extra = self._extra_eligible(panel, R_f, n_f, O_f, C_f, P_f)
        if extra is not None:
            eligible &= extra
        stress = self._stress(panel)
        if stress is not None:
            eligible &= stress[:, None]
        names = name_order(panel.keys)
        picks_per, hold = int(self.params["picks_per_session"]), int(self.params["hold_sessions"])
        size = 1.0 / int(self.params["max_positions"])
        exit_at = np.full(K, -1, dtype=np.int64)                  # the exit session of each held key (-1: not held)
        for d in range(D):
            later = exit_at > d                                   # held with an exit session after today
            picks = take_best(eligible[d] & ~later, score[d], names, picks_per, highest=False)
            pick_mask = np.zeros(K, dtype=bool)
            pick_mask[picks] = True
            due = exit_at == d
            exit_at[due & ~pick_mask] = -1                        # sold in today's closing auction
            exit_at[pick_mask] = d + hold                         # renewed, or bought
            N[d] = np.where(exit_at > d, size, 0.0)
        return _bars_from_nights(N, panel), N


class SectorResidualReversal(_ResidualReversal):
    """D01: the five-session return to 15:30 net of beta times the sector fund's; the four lowest each session.
    D07 (signal "standardized"): the same residual divided by sqrt(5) x the monthly residual volatility of the
    beta's own regression."""
    name = "sector_residual_reversal"
    signals = ("residual", "raw", "standardized")
    defaults = {"bar_minutes": 30, "signal": "residual", "formation_sessions": 5, "hold_sessions": 5,
                "picks_per_session": 4, "max_positions": 20, "beta_window": 120, "beta_min_sessions": 80,
                "stress_only": False, "rising_sectors_only": False}

    def _stress(self, panel):
        """Picks and renewals only when the previous session's VIX close is above the median of the VIX closes over
        the 252 sessions before the day (at least 60 of them present)."""
        if not self.params["stress_only"]:
            return None
        vix = np.asarray(panel.aux.get("VIX", np.full(len(panel.days), np.nan)), dtype=float)
        D = len(vix)
        ok = np.zeros(D, dtype=bool)
        for d in range(1, D):
            window = vix[max(0, d - 252):d]
            window = window[np.isfinite(window)]
            if len(window) >= 60 and np.isfinite(vix[d - 1]):
                ok[d] = vix[d - 1] > np.median(window)
        return ok

    def _extra_eligible(self, panel, R_f, n_f, O_f, C_f, P_f):
        """Only keys whose sector fund's 21-session return to 15:30 is among the four highest of the nine."""
        if not self.params["rising_sectors_only"]:
            return None
        today = (1.0 + n_f) * _ratio(P_f, O_f) - 1.0
        R21 = (1.0 + today) * lag_product(daily_returns(n_f, O_f, C_f), 20) - 1.0
        D = R21.shape[0]
        top = np.zeros((D, len(SECTOR_FUNDS)), dtype=bool)
        fund_order = np.arange(len(SECTOR_FUNDS))
        for d in range(D):
            ok = np.isfinite(R21[d])
            chosen = take_best(ok, R21[d], fund_order, 4, highest=True)
            top[d, chosen] = True
        sector = panel.sector
        valid = (sector >= 0) & (sector < len(SECTOR_FUNDS))
        return valid & np.take_along_axis(top, np.where(valid, sector, 0), axis=1)


class TradingHoursResidualReversal(_ResidualReversal):
    """D05: D01 with the formation measured over trading hours only (open to close; today's open to 15:30)."""
    name = "trading_hours_residual_reversal"
    trading_hours = True
    defaults = {"bar_minutes": 30, "component": "trading_hours", "signal": "residual", "formation_sessions": 5,
                "hold_sessions": 5, "picks_per_session": 4, "max_positions": 20, "beta_window": 120,
                "beta_min_sessions": 80}

    def __init__(self, **params):
        super().__init__(**params)
        if self.params["component"] != "trading_hours":
            raise ValueError(f"{self.name}: component must be 'trading_hours'")


class TradingHoursResidualReversalNews(TradingHoursResidualReversal):
    """R001 (research/bank/bank.yaml; card research/drafts/bank/R001-news-filter.md): D09's rule with one change.
    A key that filed an 8-K with any of `news_items` counted for one of the last `news_sessions` sessions (today's up
    to its 15:30 cut included; qlab/stocks/news.py) is not eligible that session: it is neither bought nor renewed.
    Everything else is TradingHoursResidualReversal's. "any" stands for an 8-K of any item."""
    name = "trading_hours_residual_reversal_news"
    defaults = {**TradingHoursResidualReversal.defaults, "news_items": ("2.02", "4.02", "5.02"), "news_sessions": 5}
    FLAGS = {"2.02": "sec_202", "4.02": "sec_402", "5.02": "sec_502", "any": "sec_any"}

    def __init__(self, **params):
        super().__init__(**params)
        items = tuple(str(i) for i in self.params["news_items"])
        if not items or any(i not in self.FLAGS for i in items) or ("any" in items and len(items) > 1):
            raise ValueError(f"{self.name}: news_items must be some of 2.02, 4.02, 5.02, or 'any' alone")
        if int(self.params["news_sessions"]) < 1:
            raise ValueError(f"{self.name}: news_sessions must be at least 1")
        self.params["news_items"] = list(items)

    def news(self, panel) -> np.ndarray:
        """D x K: True where the key filed a listed 8-K counted for one of the last news_sessions sessions."""
        D, K = panel.U.shape
        hit = np.zeros((D, K), dtype=np.int64)
        for item in self.params["news_items"]:
            hit |= (_known(panel, self.FLAGS[item], self.name) > 0).astype(np.int64)
        w = int(self.params["news_sessions"])
        total = np.cumsum(hit, axis=0)
        recent = total.copy()
        recent[w:] -= total[:-w]
        return recent > 0

    def _extra_eligible(self, panel, R_f, n_f, O_f, C_f, P_f):
        return ~self.news(panel)


# ====================================================================================================== D02
class RSI2PullbackUptrend(StockStrategy):
    """D02: Connors' two-session RSI pullback in an uptrend, on a total-return index; buy at the close (or, in the
    opens neighbour, at the next open), sell at the first close above the five-session average or after ten
    sessions; at most 20 places, the most volatile first."""
    name = "rsi2_pullback_uptrend"
    version = "1"
    defaults = {"bar_minutes": 30, "rsi_sessions": 2, "rsi_entry_max": 5, "trend_filter": True,
                "trend_sma_sessions": 200, "exit_sma_sessions": 5, "max_hold_sessions": 10, "max_positions": 20,
                "rank_vol_sessions": 60, "trade_at": "close", "ibs_max": None}

    def __init__(self, **params):
        super().__init__(**params)
        self.bar_minutes = int(self.params["bar_minutes"])
        if self.params["trade_at"] not in ("close", "open"):
            raise ValueError(f"{self.name}: trade_at must be 'close' or 'open'")
        if self.params["trade_at"] == "open" and self.params["ibs_max"] is not None:
            raise ValueError(f"{self.name}: the opens neighbour has no IBS condition")

    def _indicators(self, panel):
        D, K = panel.O.shape
        n = int(self.params["rsi_sessions"])
        S, X = int(self.params["trend_sma_sessions"]), int(self.params["exit_sma_sessions"])
        last_bar = panel.close_bars() - 1
        P = last_trade_by(panel.c, last_bar)
        r = daily_returns(panel.night, panel.O, panel.C)
        y = (1.0 + panel.night) * _ratio(P, panel.O) - 1.0
        T = np.cumprod(np.where(np.isfinite(r), 1.0 + r, 1.0), axis=0)          # 1 before the first return
        T_prev = np.vstack([np.ones((1, K)), T[:-1]]) if D else T
        T_star = T_prev * (1.0 + y)                                             # NaN when y is missing
        # Wilder's averages of the index's changes, on true closes
        up = np.zeros((D, K))
        dn = np.zeros((D, K))
        a_up = np.zeros(K)
        a_dn = np.zeros(K)
        for j in range(D):
            delta = T[j] - T_prev[j]
            a_up = ((n - 1) * a_up + np.maximum(delta, 0.0)) / n
            a_dn = ((n - 1) * a_dn + np.maximum(-delta, 0.0)) / n
            up[j], dn[j] = a_up, a_dn
        up_prev = np.vstack([np.zeros((1, K)), up[:-1]]) if D else up
        dn_prev = np.vstack([np.zeros((1, K)), dn[:-1]]) if D else dn
        cT = np.vstack([np.zeros((1, K)), np.cumsum(T, axis=0)])               # cT[i] = sum of T[0 .. i-1]
        cF = np.vstack([np.zeros((1, K)), np.cumsum(np.isfinite(r), axis=0)])
        return {"P": P, "r": r, "y": y, "T": T, "T_prev": T_prev, "T_star": T_star, "up": up, "dn": dn,
                "up_prev": up_prev, "dn_prev": dn_prev, "cT": cT, "cF": cF, "S": S, "X": X, "n": n}

    @staticmethod
    def _rsi(up, dn):
        with np.errstate(all="ignore"):
            out = 100.0 * up / (up + dn)
        return np.where((up + dn) > 0, out, 50.0)

    def weights(self, panel: StockPanel):
        _check_bars(self, panel)
        D, B, K = panel.o.shape
        W, N = self._zeros(panel)
        if D == 0 or K == 0:
            return W, N
        ind = self._indicators(panel)
        if self.params["trade_at"] == "open":
            return self._at_opens(panel, ind)
        return self._at_closes(panel, ind)

    def _at_closes(self, panel, ind):
        D, B, K = panel.o.shape
        n, S, X = ind["n"], ind["S"], ind["X"]
        T, T_star, cT, cF = ind["T"], ind["T_star"], ind["cT"], ind["cF"]
        days = np.arange(D)
        # the averages with today's 15:30 value: T* and the S-1 (or X-1) closes before it
        lo_S = days - (S - 1)
        lo_X = days - (X - 1)
        okS = lo_S >= 0
        okX = lo_X >= 0
        A_trend = np.full((D, K), np.nan)
        A_exit = np.full((D, K), np.nan)
        A_trend[okS] = (T_star[okS] + cT[days[okS]] - cT[lo_S[okS]]) / S
        A_exit[okX] = (T_star[okX] + cT[days[okX]] - cT[lo_X[okX]]) / X
        history = np.zeros((D, K), dtype=bool)                 # r finite on every one of the S-1 sessions before
        history[okS] = (cF[days[okS]] - cF[lo_S[okS]]) == (S - 1)
        history &= np.isfinite(ind["y"])
        up_star = ((n - 1) * ind["up_prev"] + np.maximum(T_star - ind["T_prev"], 0.0)) / n
        dn_star = ((n - 1) * ind["dn_prev"] + np.maximum(ind["T_prev"] - T_star, 0.0)) / n
        rsi = self._rsi(up_star, dn_star)
        entry = (panel.U == 1) & history & np.isfinite(T_star) & (rsi <= float(self.params["rsi_entry_max"]))
        if self.params["trend_filter"]:
            entry &= T_star > A_trend * (1.0 + TIE_TOLERANCE)
        if self.params["ibs_max"] is not None:
            last_bar = panel.close_bars() - 1
            hi = np.full((D, K), np.nan)
            lo = np.full((D, K), np.nan)
            for b in range(B):                                  # the day's range in bars 0 .. L(d)
                inside = (b <= last_bar)[:, None]
                hi = np.where(inside, np.fmax(hi, panel.h[:, b]), hi)
                lo = np.where(inside, np.fmin(lo, panel.l[:, b]), lo)
            with np.errstate(all="ignore"):
                ibs = (ind["P"] - lo) / (hi - lo)
            entry &= (hi > lo) & np.isfinite(ibs) & (ibs < float(self.params["ibs_max"]))
        exit_signal = np.isfinite(T_star) & np.isfinite(A_exit) & (T_star > A_exit * (1.0 + TIE_TOLERANCE))
        vol = sample_std(ind["r"], int(self.params["rank_vol_sessions"]), 40)
        return self._hold(panel, entry, exit_signal, vol, at_open=False)

    def _at_opens(self, panel, ind):
        """The opens neighbour: conditions after the official close of d on true closes; every trade in the opening
        auction of d+1 (bought there, which needs U[d+1] = 1; sold at the open after an exit close; the time exit
        at the open of the eleventh session after the signal)."""
        D, B, K = panel.o.shape
        S, X = ind["S"], ind["X"]
        T, cT, cF, r = ind["T"], ind["cT"], ind["cF"], ind["r"]
        days = np.arange(D)
        lo_S = days - (S - 1)
        lo_X = days - (X - 1)
        okS = lo_S >= 0
        okX = lo_X >= 0
        A_trend = np.full((D, K), np.nan)
        A_exit = np.full((D, K), np.nan)
        A_trend[okS] = (cT[days[okS] + 1] - cT[lo_S[okS]]) / S          # T(d - S + 1 .. d)
        A_exit[okX] = (cT[days[okX] + 1] - cT[lo_X[okX]]) / X
        true_close = np.isfinite(r)                                       # T(d) is a real close
        history = np.zeros((D, K), dtype=bool)
        history[okS] = (cF[days[okS] + 1] - cF[lo_S[okS]]) == S            # r finite on d - S + 1 .. d
        rsi = self._rsi(ind["up"], ind["dn"])
        entry = (panel.U == 1) & history & (rsi <= float(self.params["rsi_entry_max"]))
        if self.params["trend_filter"]:
            entry &= T > A_trend * (1.0 + TIE_TOLERANCE)
        exit_signal = true_close & np.isfinite(A_exit) & (T > A_exit * (1.0 + TIE_TOLERANCE))
        vol = sample_std(r, int(self.params["rank_vol_sessions"]), 40)
        return self._hold(panel, entry, exit_signal, vol, at_open=True)

    def _hold(self, panel, entry, exit_signal, vol, at_open: bool):
        """The holding book. At the close (or, at_open, at the next open): exits first (the exit signal of the last
        close, or the time exit), then entries in the free places, the most volatile first."""
        D, B, K = panel.o.shape
        W, N = self._zeros(panel)
        names = name_order(panel.keys)
        places = int(self.params["max_positions"])
        size = 1.0 / places
        max_hold = int(self.params["max_hold_sessions"])
        rank_score = np.where(np.isfinite(vol), vol, -np.inf)              # unknown volatility last
        since = np.full(K, -1, dtype=np.int64)                             # when each held key was bought
        if not at_open:
            for d in range(D):
                held = since >= 0
                sold = held & ((d - since >= max_hold) | exit_signal[d])
                since[sold] = -1
                held = since >= 0
                free = places - int(held.sum())
                chosen = take_best(entry[d] & ~held & ~sold, rank_score[d], names, free, highest=True)
                since[chosen] = d
                N[d] = np.where(since >= 0, size, 0.0)
            return _bars_from_nights(N, panel), N
        for s in range(1, D):                                              # the opening auction of session s
            d = s - 1                                                      # the close whose signals it uses
            held = since >= 0
            sold = held & ((s - since >= max_hold) | exit_signal[d])
            since[sold] = -1
            held = since >= 0
            free = places - int(held.sum())
            chosen = take_best(entry[d] & (panel.U[s] == 1) & ~held & ~sold, rank_score[s], names, free,
                               highest=True)
            since[chosen] = s
            book = np.where(since >= 0, size, 0.0)
            W[s, :panel.n_bars[s]] = book
            N[s] = book
        return W, N


# ====================================================================================================== D03
class DividendRunUp(StockStrategy):
    """D03: buy a quarterly payer at the close `lead_sessions` before its ex-dividend date and sell at the last
    close before it (or, in the first neighbour, at the ex-date's close); at most 20 places, the highest yield
    first."""
    name = "dividend_run_up"
    version = "1"
    defaults = {"bar_minutes": 30, "lead_sessions": 5, "exit_at": "last_cum_close", "cycle_min_sessions": 50,
                "cycle_max_sessions": 75, "max_positions": 20, "high_yield_only": False}

    def __init__(self, **params):
        super().__init__(**params)
        self.bar_minutes = int(self.params["bar_minutes"])
        if self.params["exit_at"] not in ("last_cum_close", "ex_close"):
            raise ValueError(f"{self.name}: exit_at must be 'last_cum_close' or 'ex_close'")
        if not 1 <= int(self.params["lead_sessions"]) <= 5:
            raise ValueError(f"{self.name}: the ex-date may be read at most 5 sessions ahead")

    def weights(self, panel: StockPanel):
        _check_bars(self, panel)
        D, B, K = panel.o.shape
        W, N = self._zeros(panel)
        if D == 0 or K == 0:
            return W, N
        lead = int(self.params["lead_sessions"])
        ex = _known(panel, "exdate", self.name)
        P = last_trade_by(panel.c, panel.close_bars() - 1)
        days = np.arange(D)
        paid = panel.dividend > 0
        last_paid = np.maximum.accumulate(np.where(paid, days[:, None], -1), axis=0)     # j*(d,k), -1 if none
        cum_split = np.cumprod(np.where(np.isfinite(panel.split) & (panel.split > 0), panel.split, 1.0), axis=0)
        has_last = last_paid >= 0
        jstar = np.where(has_last, last_paid, 0)
        last_div = np.take_along_axis(panel.dividend, jstar, axis=0)
        since_split = cum_split / np.take_along_axis(cum_split, jstar, axis=0)
        with np.errstate(all="ignore"):
            Y = 4.0 * last_div / (P * since_split)
        Y = np.where(has_last & np.isfinite(Y), Y, np.nan)
        # candidates: the ex-date `lead` sessions ahead, nothing flagged in between, a quarter after the last one
        flag_ahead = np.zeros((D, K), dtype=bool)
        quiet = np.ones((D, K), dtype=bool)
        if D > lead:
            flag_ahead[:D - lead] = ex[lead:] == 1
            for a in range(1, lead):
                quiet[:D - a] &= ex[a:] == 0
        gap = (days[:, None] + lead) - last_paid
        cycle = has_last & (gap >= int(self.params["cycle_min_sessions"])) & (gap <= int(self.params["cycle_max_sessions"]))
        cand = (panel.U == 1) & np.isfinite(P) & flag_ahead & quiet & cycle & np.isfinite(Y)
        if self.params["high_yield_only"]:
            recent = has_last & (days[:, None] - last_paid <= 251)
            pool = (panel.U == 1) & np.isfinite(P) & recent & np.isfinite(Y)
            median = np.full(D, np.nan)
            for d in range(D):
                if pool[d].any():
                    median[d] = np.median(Y[d, pool[d]])
            cand &= Y >= median[:, None]
        hold = lead - 1 if self.params["exit_at"] == "last_cum_close" else lead
        names = name_order(panel.keys)
        places = int(self.params["max_positions"])
        size = 1.0 / places
        exit_at = np.full(K, -1, dtype=np.int64)
        for d in range(D):
            exit_at[exit_at == d] = -1                                      # sold in today's closing auction
            held = exit_at > d
            free = places - int(held.sum())
            chosen = take_best(cand[d] & ~held, Y[d], names, free, highest=True)
            exit_at[chosen] = d + hold
            N[d] = np.where(exit_at > d, size, 0.0)
        return _bars_from_nights(N, panel), N


# ====================================================================================================== D04
class NightWinnersNightOnly(StockStrategy):
    """D04: each night hold the `picks` eligible keys with the highest mean night return over the last
    `window_nights` nights (today's included), bought at the close and sold at the next open."""
    name = "night_winners_night_only"
    version = "1"
    defaults = {"bar_minutes": 30, "window_nights": 21, "min_present_share": 0.95, "picks": 20,
                "skip_exdate_nights": True}

    def __init__(self, **params):
        super().__init__(**params)
        self.bar_minutes = int(self.params["bar_minutes"])

    def signal(self, panel: StockPanel) -> np.ndarray:
        """S(d,k): the mean of the finite night returns over the window, NaN with too few of them. Summed lag by
        lag in a fixed order, so a panel that starts elsewhere gives the same number."""
        window = int(self.params["window_nights"])
        need = math.ceil(float(self.params["min_present_share"]) * window - 1e-9)
        night = panel.night
        D, K = night.shape
        total = np.zeros((D, K))
        count = np.zeros((D, K))
        for lag in range(min(window, D)):
            shifted = np.full((D, K), np.nan)
            shifted[lag:] = night[:D - lag]
            ok = np.isfinite(shifted)
            total += np.where(ok, shifted, 0.0)
            count += ok
        with np.errstate(all="ignore"):
            mean = total / count
        mean[count < need] = np.nan                                       # nights before the panel count as missing
        return mean

    def weights(self, panel: StockPanel):
        _check_bars(self, panel)
        D, B, K = panel.o.shape
        W, N = self._zeros(panel)
        if D < 2 or K == 0:
            return W, N
        S = self.signal(panel)
        P = last_trade_by(panel.c, panel.close_bars() - 1)
        eligible = (panel.U == 1) & np.isfinite(P) & np.isfinite(S)
        eligible[D - 1] = False                                             # session d+1 must exist
        if self.params["skip_exdate_nights"]:
            ex = _known(panel, "exdate", self.name)
            eligible[:D - 1] &= ex[1:] == 0
        names = name_order(panel.keys)
        picks = int(self.params["picks"])
        size = 1.0 / picks
        for d in range(D - 1):
            chosen = take_best(eligible[d], S[d], names, picks, highest=True)
            N[d, chosen] = size
        return W, N


# ====================================================================================================== D08
class PredictedDividendRunUp(StockStrategy):
    """D08: buy a quarterly payer at the close `lead_sessions` before the ex-date predicted from its fourth-latest
    dividend one year (`year_sessions`) earlier; sell at the close before the next flagged session, or after
    `max_hold_sessions`; at most 20 places, the highest trailing yield first."""
    name = "predicted_dividend_run_up"
    version = "1"
    defaults = {"bar_minutes": 30, "predict_from": "four_quarters_back", "year_sessions": 252, "lead_sessions": 10,
                "max_hold_sessions": 10, "exit_at": "last_cum_close", "cycle_min_sessions": 50,
                "cycle_max_sessions": 75, "max_positions": 20}

    def __init__(self, **params):
        super().__init__(**params)
        self.bar_minutes = int(self.params["bar_minutes"])
        if self.params["predict_from"] != "four_quarters_back":
            raise ValueError(f"{self.name}: predict_from must be 'four_quarters_back'")
        if self.params["exit_at"] != "last_cum_close":
            raise ValueError(f"{self.name}: exit_at must be 'last_cum_close'")

    def weights(self, panel: StockPanel):
        _check_bars(self, panel)
        D, B, K = panel.o.shape
        W, N = self._zeros(panel)
        if D < 2 or K == 0:
            return W, N
        ex = _known(panel, "exdate", self.name)
        P = last_trade_by(panel.c, panel.close_bars() - 1)
        days = np.arange(D)
        D1 = np.full((D, K), -1, dtype=np.int64)              # the latest dividend session up to d
        D4 = np.full((D, K), -1, dtype=np.int64)              # the fourth-latest
        for k in range(K):
            paid = np.flatnonzero(panel.dividend[:, k] > 0)
            count = np.searchsorted(paid, days, side="right")
            ok = count >= 4
            D1[ok, k] = paid[count[ok] - 1]
            D4[ok, k] = paid[count[ok] - 4]
        known4 = D4 >= 0
        predicted = D4 + int(self.params["year_sessions"])
        gap = predicted - D1
        cycle = known4 & (gap >= int(self.params["cycle_min_sessions"])) & (gap <= int(self.params["cycle_max_sessions"]))
        entry_day = known4 & (days[:, None] == predicted - int(self.params["lead_sessions"]))
        cum_split = np.cumprod(np.where(np.isfinite(panel.split) & (panel.split > 0), panel.split, 1.0), axis=0)
        j1 = np.where(known4, D1, 0)
        with np.errstate(all="ignore"):
            Y = 4.0 * np.take_along_axis(panel.dividend, j1, axis=0) / (
                P * cum_split / np.take_along_axis(cum_split, j1, axis=0))
        Y = np.where(known4 & np.isfinite(Y), Y, np.nan)
        tomorrow = np.full((D, K), np.nan)
        tomorrow[:D - 1] = ex[1:]                           # known["exdate"][d+1], one session ahead
        cand = (panel.U == 1) & np.isfinite(P) & entry_day & cycle & (tomorrow == 0) & np.isfinite(Y)
        names = name_order(panel.keys)
        places = int(self.params["max_positions"])
        size = 1.0 / places
        cap = int(self.params["max_hold_sessions"])
        since = np.full(K, -1, dtype=np.int64)
        for d in range(D):
            sold = np.zeros(K, dtype=bool)
            if d < D - 1:                                   # on the panel's last session nothing is sold
                held = since >= 0
                sold = held & ((tomorrow[d] == 1) | (d - since >= cap))
                since[sold] = -1
            held = since >= 0
            free = places - int(held.sum())
            chosen = take_best(cand[d] & ~held & ~sold, Y[d], names, free, highest=True)
            since[chosen] = d
            N[d] = np.where(since >= 0, size, 0.0)
        return _bars_from_nights(N, panel), N


# ====================================================================================================== registry
REGISTRY = {cls.name: cls for cls in (SectorResidualReversal, RSI2PullbackUptrend, DividendRunUp,
                                       NightWinnersNightOnly, TradingHoursResidualReversal, PredictedDividendRunUp)}
# the improvement bank's rule changes (research/bank): each a new class with its own card, never an edit of a league-4
# rule that a bot runs
BANK_RULES = {cls.name: cls for cls in (TradingHoursResidualReversalNews,)}


def make(strategy_name: str, params: dict | None = None) -> StockStrategy:
    """The rule a draft names (its `strategy` field), with its params (a neighbour's already merged in)."""
    known = {**REGISTRY, **BANK_RULES}
    if strategy_name not in known:
        raise KeyError(f"no league-4 or bank rule {strategy_name!r}; known: {sorted(known)}")
    return known[strategy_name](**dict(params or {}))
