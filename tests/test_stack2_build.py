"""The builder's tests for Stack 2 (card H043): qlab/stocks/ls_data.py and qlab/strategies/stack2.py.

Synthetic data only, on the real XNYS calendar: made-up prices, volumes, corporate actions, halts, a stock that stops
trading, a monthly top list, sectors, fund series and a T-bill rate. Every sleeve's decisions are compared, decision
by decision, with a slow copy written from the card's own words (dates, loops, dictionaries, np.linalg.lstsq); R5's
sizing, R7's band, cap, Rule 201 and days without a bar, and R9's stopped trading are checked by hand on tiny data and
against a naive session-by-session loop on the synthetic data. Synthetic data proves the software, never the market.
PAPER research only: nothing here computes a return of the stack.
"""
from __future__ import annotations

import dataclasses
import math
import string
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from qlab import cal, config
from qlab.research import cards
from qlab.stocks import ls_data
from qlab.stocks.ls_data import LSData
from qlab.strategies import incubator as inc
from qlab.strategies import stack2
from qlab.strategies.stack2 import Decision, LSStockStack

ROOT = Path(__file__).resolve().parents[1]
CARD = cards.parse(ROOT / "research" / "hypotheses" / "H043-long-short-stock-stack.md")
PARAMS = CARD.meta["params"]
NB = {i + 1: nb["params"] for i, nb in enumerate(CARD.meta["neighbors"])}
SECTORS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
FUNDS = ["SPY", "IEF", "HYG", "GLD", "USO", "UUP"] + SECTORS
MONTHLY = ["SP06", "SP11", "SP12", "SP19", "SP27", "SE05", "N1", "N3"]
ALL = ["SP06", "SP11", "SP12", "SP19", "SP27", "SE05", "N1", "N2", "N3"]
STOP_KEY = "OLD_20170614"           # stops trading after 2017-06-14 (its spell ends)
HALT_DAY = "2017-08-21"             # one key has no bar on six sessions from here, then trades again


def stack(**over) -> LSStockStack:
    return LSStockStack(**{**PARAMS, **over})


# =====================================================================================================================
# Synthetic data
# =====================================================================================================================
def _names(rng, K: int) -> list[str]:
    out: set[str] = set()
    letters = list(string.ascii_uppercase)
    while len(out) < K - 4:
        out.add("".join(rng.choice(letters, int(rng.integers(1, 5)))))
    return sorted(out) + ["BRK.B", "BF.B", STOP_KEY, "FB_20220608"]


def make_data(seed: int = 11, start: str = "2016-01-04", end: str = "2018-03-29", K: int = 100,
              list_size: int = 90) -> LSData:
    rng = np.random.default_rng(seed)
    sess = cal.sessions(start, end)
    D = len(sess)
    names = _names(rng, K)
    pos = {n: i for i, n in enumerate(names)}
    halt_key, late = names[1], names[2:5]
    # ---------------------------------------------------------------- which key-days have a bar
    has = np.ones((D, K), dtype=bool)
    for i, n in enumerate(late):
        has[:40 + 120 * i, pos[n]] = False
    t_stop = sess.get_loc(pd.Timestamp("2017-06-14"))
    has[t_stop + 1:, pos[STOP_KEY]] = False
    t_halt = sess.get_loc(pd.Timestamp(HALT_DAY))
    has[t_halt:t_halt + 6, pos[halt_key]] = False
    gaps = rng.random((D, K)) < 0.003
    gaps[:5] = False
    has &= ~gaps
    t_out = sess.get_loc(pd.Timestamp("2017-10-25"))
    has[t_out, rng.random(K) < 0.25] = False
    # ---------------------------------------------------------------- returns, corporate actions, raw prices
    mkt = rng.normal(0.0004, 0.009, D)
    b = rng.uniform(0.4, 1.7, K)
    R = b[None, :] * mkt[:, None] + rng.normal(0.0, 1.0, (D, K)) * rng.uniform(0.008, 0.025, K)[None, :]
    nightr = R * 0.3 + rng.normal(0.0, 0.002, (D, K))
    tb = rng.integers(300, D - 5, 14)
    kb = rng.integers(0, K, 14)
    nightr[tb, kb] = -0.12                              # Rule 201 (B): an open 12% under the close before
    R[tb, kb] = -0.10
    split = np.ones((D, K))
    for n, day, ratio in ((names[5], "2016-08-15", 2.0), (names[6], "2017-03-10", 3.0), (names[7], "2017-09-12", 0.5)):
        split[sess.get_loc(pd.Timestamp(day)), pos[n]] = ratio
    div_mark = np.zeros((D, K), dtype=bool)
    payers = rng.random(K) < 0.6
    offset = rng.integers(0, 3, K)
    months = sess.to_period("M")
    for m in months.unique():
        rows = np.flatnonzero(months == m)
        t8 = rows[min(7, len(rows) - 1)]
        div_mark[t8] = payers & (m.month % 3 == offset)
    div_mark[sess.get_loc(pd.Timestamp("2017-05-22")), pos[names[9]]] = True      # a special dividend
    spin_mark = np.zeros((D, K), dtype=bool)
    spin_mark[sess.get_loc(pd.Timestamp("2017-04-03")), pos[names[8]]] = True
    P = rng.uniform(20.0, 200.0, K)
    O, C = np.full((D, K), np.nan), np.full((D, K), np.nan)
    div, spin = np.zeros((D, K)), np.zeros((D, K))
    for t in range(D):
        div[t] = np.where(div_mark[t], np.round(0.006 * P, 4), 0.0)
        spin[t] = np.where(spin_mark[t], 0.05 * P, 0.0)
        base = (P - div[t] - spin[t]) / split[t]
        O[t] = base * (1.0 + nightr[t])
        C[t] = base * (1.0 + R[t])
        P = C[t].copy()
    H = np.maximum(O, C) * (1.0 + np.abs(rng.normal(0.0, 0.004, (D, K))))
    L = np.minimum(O, C) * (1.0 - np.abs(rng.normal(0.0, 0.004, (D, K))))
    ta = rng.integers(300, D - 5, 14)
    ka = rng.integers(0, K, 14)
    prevbase = (C[ta - 1, ka] - div[ta, ka] - spin[ta, ka]) / split[ta, ka]
    L[ta, ka] = np.minimum(L[ta, ka], 0.89 * prevbase)   # Rule 201 (A): a low 11% under the close before
    V = np.exp(rng.normal(13.8, 0.4, (D, K))) * np.cumprod(split, axis=0)
    for a in (O, C, H, L, V):
        a[~has] = np.nan
    with np.errstate(all="ignore"):
        night = np.full((D, K), np.nan)
        night[1:] = O[1:] / ((C[:-1] - div[1:] - spin[1:]) / split[1:]) - 1.0
        day = C / O - 1.0
    night[~np.isfinite(night)] = np.nan
    day[~np.isfinite(day)] = np.nan
    # ---------------------------------------------------------------- the monthly top list, the universe, sectors
    last = sess[-1]
    end_m = last.to_period("M")
    if cal.next_session(last).to_period("M") != end_m:
        end_m = end_m + 1
    U = np.zeros((D, K), dtype=bool)
    rank = np.full((D, K), np.nan)
    month_ranks: dict = {}
    for m in pd.period_range("2016-04", end_m, freq="M"):
        fs = cal.sessions(m.start_time, m.end_time)[0]
        p = int(np.searchsorted(sess, fs))
        window = has[max(0, p - 60):p]
        alive = window.any(axis=0) if len(window) else np.zeros(K, dtype=bool)
        if fs > sess[t_stop]:
            alive[pos[STOP_KEY]] = False
        cands = np.flatnonzero(alive)
        dollar = rng.lognormal(0.0, 1.0, len(cands))
        listed = cands[np.argsort(-dollar, kind="stable")][:list_size]
        month_ranks[str(m)] = {names[k]: r + 1 for r, k in enumerate(listed)}
        rows = np.flatnonzero(months == m)
        for r, k in enumerate(listed):
            U[rows, k] = True
            rank[rows, k] = r + 1
    U[t_stop + 1:, pos[STOP_KEY]] = False
    base_sector = rng.choice(9, K, p=[0.18, 0.18, 0.18, 0.18, 0.18, 0.04, 0.03, 0.02, 0.01])
    sector = np.full((D, K), -1, dtype=np.int64)
    for m in months.unique():
        if m < pd.Period("2016-05", "M"):
            continue
        rows = np.flatnonzero(months == m)
        s = base_sector.copy()
        s[rng.random(K) < 0.05] = -1
        other = rng.random(K) < 0.03
        s[other] = rng.integers(0, 9, int(other.sum()))
        for i, n in enumerate(late):
            if rows[0] < 40 + 120 * i + 45:
                s[pos[n]] = -1
        sector[rows] = s[None, :]
    # ---------------------------------------------------------------- funds and cash
    week = (sess - pd.to_timedelta(sess.weekday, unit="D")).values
    _, week_no = np.unique(week, return_inverse=True)
    funds = {}
    for sym in FUNDS:
        if sym == "SPY":
            r = mkt + rng.normal(0.0, 0.0008, D)
        elif sym in SECTORS:
            r = mkt * rng.uniform(0.6, 1.4) + rng.normal(0.0, 0.006, D)
        else:
            r = mkt * rng.uniform(-0.3, 0.5) + rng.normal(0.0, rng.uniform(0.003, 0.02), D)
        level = np.exp(rng.normal(0.0, 0.8, week_no.max() + 1))
        funds[sym] = {"adj_close": 100.0 * np.cumprod(1.0 + r),
                      "volume": 1e7 * level[week_no] * np.exp(rng.normal(0.0, 0.15, D))}
    rf = np.maximum(0.0, 0.004 + 0.012 * np.arange(D) / D + rng.normal(0.0, 0.0005, D))
    # ---------------------------------------------------------------- shuffle the key order (not alphabetical)
    order = rng.permutation(K)
    keys = [names[i] for i in order]
    col = lambda a: a[:, order].copy()                                  # noqa: E731
    return LSData(sessions=sess, keys=keys, O=col(O), H=col(H), L=col(L), C=col(C), V=col(V), night=col(night),
                  day=col(day), split=col(split), dividend=col(div), spin_value=col(spin), has_bar=col(has), U=col(U),
                  rank=col(rank), sector=col(sector), funds=funds, rf=rf, month_ranks=month_ranks,
                  meta={"synthetic": seed})


# =====================================================================================================================
# The slow reference: the card's words, with dates, loops and dictionaries
# =====================================================================================================================
class Ref:
    def __init__(self, data: LSData):
        self.d = data
        self.D, self.K = data.D, data.K
        self.days = list(pd.DatetimeIndex(data.sessions))
        self.key = [str(k) for k in data.keys]
        self.has = np.asarray(data.has_bar, dtype=bool)
        self.first = [next((t for t in range(self.D) if self.has[t, k]), self.D) for k in range(self.K)]
        self.rfn = [float("nan")] + [data.rf[t - 1] * (self.days[t] - self.days[t - 1]).days / 360.0
                                     for t in range(1, self.D)]
        self.TR = self._tr()
        self.r = np.full((self.D, self.K), np.nan)
        for k in range(self.K):
            for t in range(1, self.D):
                if self.has[t, k] and self.has[t - 1, k]:
                    self.r[t, k] = self.TR[t, k] / self.TR[t - 1, k] - 1.0
        self.x = self.r - np.array(self.rfn)[:, None]
        self.base = self._bases()
        self.restricted_set = self._restricted()
        self.fx = {}
        for sym, f in data.funds.items():
            p = f["adj_close"]
            self.fx[sym] = [float("nan")] + [p[t] / p[t - 1] - 1.0 - self.rfn[t] for t in range(1, self.D)]
        nxt = [cal.next_session(s) for s in self.days]
        self.me = [t for t in range(self.D) if nxt[t].to_period("M") != self.days[t].to_period("M")]
        self.we = [t for t in range(self.D) if self.monday(nxt[t]) != self.monday(self.days[t])]
        self.decision_days = sorted(set(self.me) | set(self.we))
        self._betas = {}

    def _bases(self):
        """base[t, k]: the last close before t, put on t's share basis day by day ((close - dividend - spin) / split);
        NaN with no earlier close. One pass forward per key."""
        d = self.d
        out = np.full((self.D, self.K), np.nan)
        for k in range(self.K):
            carry = None
            for t in range(self.D):
                if carry is not None:
                    carry = (carry - d.dividend[t, k] - d.spin_value[t, k]) / d.split[t, k]
                    out[t, k] = carry
                if self.has[t, k]:
                    carry = d.C[t, k]
        return out

    def _restricted(self):
        """R8 item 5 as a set of (t, k): (A) the low of t-1 at least 10% under the close before it (on t-1's basis), a
        bar on t-1 needed; (B) the open of t at least 10% under the close before it."""
        d, out = self.d, set()
        for k in range(self.K):
            for t in range(self.D):
                if not self.has[t, k] or not np.isfinite(self.base[t, k]):
                    continue
                if d.O[t, k] / self.base[t, k] - 1.0 <= -0.10 + 1e-12:
                    out.add((t, k))
                if d.L[t, k] / self.base[t, k] - 1.0 <= -0.10 + 1e-12 and t + 1 < self.D:
                    out.add((t + 1, k))
        return out

    @staticmethod
    def monday(day):
        return pd.Timestamp(day) - pd.Timedelta(days=pd.Timestamp(day).weekday())

    def _tr(self):
        d = self.d
        TR = np.full((self.D, self.K), np.nan)
        for k in range(self.K):
            level, last = None, None
            for t in range(self.D):
                if not self.has[t, k]:
                    continue
                if last is None:
                    level = d.C[t, k] / d.O[t, k]
                else:
                    base = d.C[last, k]
                    for j in range(last + 1, t + 1):
                        base = (base - d.dividend[j, k] - d.spin_value[j, k]) / d.split[j, k]
                    level = level * (d.O[t, k] / base) * (d.C[t, k] / d.O[t, k])
                TR[t, k] = level
                last = t
        return TR

    # ------------------------------------------------------------------ helpers from the card's notation
    def prev_month_end(self, t):
        m = self.days[t].to_period("M")
        before = [s for s in range(t) if self.days[s].to_period("M") == m - 1]
        return before[-1] if before else None

    def month_sessions(self, t):
        m = self.days[t].to_period("M")
        return [s for s in range(t + 1) if self.days[s].to_period("M") == m], len(cal.sessions(m.start_time,
                                                                                                m.end_time))

    def beta(self, t):
        if t not in self._betas:
            out = np.full(self.K, np.nan)
            if t - 252 >= 0:
                for k in range(self.K):
                    if self.first[k] > t - 252:
                        continue
                    xs = [self.fx["SPY"][s] for s in range(t - 251, t + 1)
                          if np.isfinite(self.x[s, k]) and np.isfinite(self.fx["SPY"][s])]
                    ys = [self.x[s, k] for s in range(t - 251, t + 1)
                          if np.isfinite(self.x[s, k]) and np.isfinite(self.fx["SPY"][s])]
                    if len(xs) >= 168:
                        out[k] = max(0.1, 0.6 * np.polyfit(xs, ys, 1)[0] + 0.4)
            self._betas[t] = out
        return self._betas[t]

    def latest_beta(self, k, t):
        for s in reversed([s for s in self.decision_days if s <= t]):
            if np.isfinite(self.beta(s)[k]):
                return self.beta(s)[k]
        return float("nan")

    # ------------------------------------------------------------------ the sleeves (R6)
    def sp06(self, t):
        pret, idisc = {}, {}
        if t - 252 < 0:
            return pret, idisc
        for k in range(self.K):
            a, b = self.TR[t - 252, k], self.TR[t - 21, k]
            if not (np.isfinite(a) and np.isfinite(b)):
                continue
            rr = [self.r[s, k] for s in range(t - 251, t - 20)]
            n = sum(np.isfinite(v) for v in rr)
            if n < 154:
                continue
            npos = sum(v > 0 for v in rr if np.isfinite(v))
            nneg = sum(v < 0 for v in rr if np.isfinite(v))
            pret[k] = b / a - 1.0
            idisc[k] = float(np.sign(pret[k])) * (nneg - npos) / n
        return pret, idisc

    def sp11(self, t):
        a = self.prev_month_end(t)
        out = {}
        if a is None:
            return out
        for k in range(self.K):
            j = int(self.d.sector[t, k])
            if j < 0 or not (np.isfinite(self.TR[t, k]) and np.isfinite(self.TR[a, k])):
                continue
            p = self.d.funds[SECTORS[j]]["adj_close"]
            out[k] = -((self.TR[t, k] / self.TR[a, k] - 1.0) - (p[t] / p[a] - 1.0))
        return out

    def sp12(self, t):
        out = {}
        if t - 252 < 0:
            return out
        month, n_cal = self.month_sessions(t)
        need = math.ceil(2 * n_cal / 3)
        for k in range(self.K):
            j = int(self.d.sector[t, k])
            if j < 0 or self.first[k] > t - 252:
                continue
            xj = self.fx[SECTORS[j]]
            rows = [s for s in range(t - 251, t + 1)
                    if np.isfinite(self.x[s, k]) and np.isfinite(self.fx["SPY"][s]) and np.isfinite(xj[s])]
            if len(rows) < 168:
                continue
            Z = np.array([[1.0, self.fx["SPY"][s], xj[s]] for s in rows])
            y = np.array([self.x[s, k] for s in rows])
            coef = np.linalg.lstsq(Z, y, rcond=None)[0]
            e = {s: y[i] - Z[i] @ coef for i, s in enumerate(rows)}
            sigma = float(np.std(list(e.values()), ddof=1))
            em = [e[s] for s in month if s in e]
            if len(em) < need or not sigma > 0:
                continue
            out[k] = -(sum(em) / (sigma * math.sqrt(len(em))))
        return out

    def sp19(self, t):
        month, n_cal = self.month_sessions(t)
        need = max(2, math.ceil(2 * n_cal / 3))
        out = {}
        for k in range(self.K):
            vals = [self.r[s, k] for s in month if np.isfinite(self.r[s, k])]
            if len(vals) >= need:
                out[k] = -float(np.std(vals, ddof=1))
        return out

    def sp27(self, t):
        out = {}
        if t - 249 < 0:
            return out
        for k in range(self.K):
            if self.first[k] > t - 249:
                continue

            later = {}                                    # the product of split[e] over s < e <= t
            f = 1.0
            for s in range(t, t - 250, -1):
                later[s] = f
                f *= self.d.split[s, k]
            form = [self.d.V[s, k] * later[s] for s in range(t - 4, t + 1) if self.has[s, k]]
            ref = [self.d.V[s, k] * later[s] for s in range(t - 249, t - 4) if self.has[s, k]]
            if len(form) >= 4 and len(ref) >= 164:
                out[k] = float(np.mean(form) / np.mean(ref))
        return out

    def se05(self, t):
        out = {}
        m = self.days[t].to_period("M")
        fs_day = cal.sessions((m - 11).start_time, (m - 11).end_time)[0]
        if fs_day < self.days[0]:
            return out
        fs = self.days.index(fs_day)
        for k in range(self.K):
            if self.first[k] > fs or not self.has[t, k]:
                continue
            ex = [s for s in range(fs, t + 1) if self.d.dividend[s, k] > 0]
            later, f = {}, 1.0
            for s in range(t, fs - 1, -1):
                later[s] = f
                f *= self.d.split[s, k]

            def amount(s):
                return self.d.dividend[s, k] / later[s]

            d12 = sum(amount(s) for s in ex)
            pred = [s for s in ex if self.days[s].to_period("M") in {m - 2, m - 5, m - 8, m - 11}]
            d_pred = amount(max(pred)) if pred else 0.0
            out[k] = (d_pred - d12 / 12.0) / self.d.C[t, k]
        return out

    def n1(self, t):
        out = {}
        a = self.prev_month_end(t)
        if t - 252 < 0 or a is None:
            return out
        regs = ["SPY", "IEF", "HYG", "GLD", "USO", "UUP"]
        rf = 1.0
        for s in range(a + 1, t + 1):
            rf *= 1.0 + self.rfn[s]
        xr = {f: self.d.funds[f]["adj_close"][t] / self.d.funds[f]["adj_close"][a] - 1.0 - (rf - 1.0)
              for f in regs[1:]}
        for k in range(self.K):
            if self.first[k] > t - 252:
                continue
            rows = [s for s in range(t - 251, t + 1)
                    if np.isfinite(self.x[s, k]) and all(np.isfinite(self.fx[f][s]) for f in regs)]
            if len(rows) < 168:
                continue
            Z = np.array([[1.0] + [self.fx[f][s] for f in regs] for s in rows])
            y = np.array([self.x[s, k] for s in rows])
            coef = np.linalg.lstsq(Z, y, rcond=None)[0]
            out[k] = sum(coef[1 + regs.index(f)] * xr[f] for f in regs[1:])
        return out

    def n3(self, t):
        m = self.days[t].to_period("M")
        lists = self.d.month_ranks
        out = {}
        if str(m - 2) not in lists or str(m + 1) not in lists:
            return out
        for k in range(self.K):
            if self.key[k] in lists[str(m + 1)]:
                delta = lists[str(m - 2)].get(self.key[k], 201) - lists[str(m + 1)][self.key[k]]
                out[k] = -float(delta)
        return out

    def n2(self, t):
        """(VS, RR, defined) of the nine sector funds at t = WE(w)."""
        mon = self.monday(self.days[t])
        lo = mon - pd.Timedelta(weeks=26)
        first_needed = cal.sessions(lo, lo + pd.Timedelta(days=10))[0]
        prev = [s for s in range(self.D) if self.days[s] < mon]
        if self.days[0] > first_needed or not prev:
            return None
        a = prev[-1]
        this = [s for s in range(self.D) if mon <= self.days[s] <= self.days[t]]
        ref = [s for s in range(self.D) if lo <= self.days[s] < mon]
        spy = self.d.funds["SPY"]["adj_close"]
        out = []
        for sym in SECTORS:
            v, p = self.d.funds[sym]["volume"], self.d.funds[sym]["adj_close"]
            vs = np.mean([v[s] for s in this]) / np.mean([v[s] for s in ref])
            rr = (p[t] / p[a] - 1.0) - (spy[t] / spy[a] - 1.0)
            out.append((vs, rr))
        return out

    # ------------------------------------------------------------------ choice sets and legs (R4)
    def decide(self, sid, t, div=5, min_n=50):
        """(choice, long, short) as sorted tuples; long is None in T-bills."""
        trade = t + 1
        beta = self.beta(t)
        base = [k for k in range(self.K) if self.d.U[trade, k] and np.isfinite(beta[k])]
        order = lambda score, ks: sorted(ks, key=lambda k: (-score[k], self.key[k]))      # noqa: E731
        if sid == "N2":
            fund = self.n2(t)
            if fund is None:
                return (), None, None
            ok = [np.isfinite(vs) and np.isfinite(rr) for vs, rr in fund]
            choice = [k for k in base if self.d.sector[t, k] >= 0 and ok[int(self.d.sector[t, k])]]
            if len(choice) < min_n:
                return tuple(choice), None, None
            press = [j for j in range(9) if ok[j] and fund[j][0] >= 1.25]
            press.sort(key=lambda j: (fund[j][1], SECTORS[j]))            # score -RR descending, then ticker
            p = len(press)
            count = [sum(1 for k in choice if self.d.sector[t, k] == j) for j in press]
            a = next((i + 1 for i in range(p) if sum(count[:i + 1]) >= 10), None)
            b = next((i + 1 for i in range(p) if sum(count[p - 1 - i:]) >= 10), None)
            if p < 2 or a is None or b is None or a + b > p:
                return tuple(choice), None, None
            long = sorted(k for k in choice if self.d.sector[t, k] in press[:a])
            short = sorted(k for k in choice if self.d.sector[t, k] in press[p - b:])
            return tuple(choice), tuple(long), tuple(short)
        if sid == "SP06":
            pret, idisc = self.sp06(t)
            choice = [k for k in base if k in pret]
            N = len(choice)
            if N < min_n:
                return tuple(choice), None, None
            leg = math.ceil(N / div)
            q = min(2 * leg, N // 2)
            o = order(pret, choice)
            win, los = o[:q], o[N - q:]
            low = lambda g: sorted(g, key=lambda k: (idisc[k], self.key[k]))[:leg]        # noqa: E731
            return tuple(choice), tuple(sorted(low(win))), tuple(sorted(low(los)))
        score = {"SP11": self.sp11, "SP12": self.sp12, "SP19": self.sp19, "SP27": self.sp27, "SE05": self.se05,
                 "N1": self.n1, "N3": self.n3}[sid](t)
        choice = [k for k in base if k in score]
        N = len(choice)
        if N < min_n:
            return tuple(choice), None, None
        leg = math.ceil(N / div)
        o = order(score, choice)
        return tuple(choice), tuple(sorted(o[:leg])), tuple(sorted(o[N - leg:]))

    def decisions(self, sid, div=5, min_n=50):
        points = self.we if sid == "N2" else self.me
        return [(t, t + 1) + self.decide(sid, t, div, min_n) for t in points if t + 1 < self.D]

    # ------------------------------------------------------------------ R7 and R9, session by session
    def restricted(self, t, k):
        return (t, k) in self.restricted_set

    def stops(self):
        out = {}
        for k in range(self.K):
            for L in range(self.D):
                if self.has[L, k] and L + 5 <= self.D - 1 and not self.has[L + 1:L + 6, k].any():
                    out.setdefault(k, set()).add(L)
        return out

    def sized(self, decisions, beta_neutral=True, shares=None, n_used=9):
        """Each decision's weights by R5, times its share: [(sid, decision, K vector)]."""
        out = []
        for sid, decs in decisions.items():
            for dec in decs:
                w = np.zeros(self.K)
                if not dec.cash and len(dec.long) and len(dec.short):
                    if beta_neutral:
                        bl = np.mean([self.latest_beta(k, dec.decide) for k in dec.long])
                        bs = np.mean([self.latest_beta(k, dec.decide) for k in dec.short])
                        gl, gs = bs / (bl + bs), bl / (bl + bs)
                    else:
                        gl = gs = 0.5
                    w[list(dec.long)] = gl / len(dec.long)
                    w[list(dec.short)] = -gs / len(dec.short)
                share = shares(sid, dec) if shares else 1.0 / n_used
                out.append((sid, dec, w * share))
        return out

    def held(self, sized, start, band=0.0002):
        D, K = self.D, self.K
        stops = self.stops()
        night, day = np.zeros((D, K)), np.zeros((D, K))
        H = np.zeros(K)
        ended = {}                                    # key -> the last bar day of its latest ending
        for t in range(start, D):
            Hn = H.copy()
            if t > start:
                for k in range(K):
                    if (t - 1) in stops.get(k, ()) and H[k] != 0.0:
                        Hn[k] = 0.0
                        ended[k] = t - 1
            T = np.zeros(K)
            for sid, dec, w in sized:
                if dec.trade <= t < dec.until:
                    w = w.copy()
                    for k, L in ended.items():
                        if dec.decide < L:            # the decision in force when the holding ended
                            w[k] = 0.0
                    T += w
            Hb = np.where(np.abs(T - Hn) >= band - 1e-12, T, Hn)
            if np.abs(Hb).sum() > 1.0 + 1e-12:
                Hb = np.where(np.abs(Hb) > np.abs(T), T, Hb)
            for k in range(K):
                if self.restricted(t, k) and Hb[k] < min(Hn[k], 0.0):
                    Hb[k] = min(Hn[k], 0.0)
                if not self.has[t, k]:
                    Hb[k] = Hn[k]
            night[t] = Hn if t > start else 0.0
            day[t] = Hb
            H = Hb
        return night, day


# =====================================================================================================================
# Fixtures
# =====================================================================================================================
@pytest.fixture(scope="module")
def data():
    return make_data()


@pytest.fixture(scope="module")
def ref(data):
    return Ref(data)


@pytest.fixture(scope="module")
def base():
    return stack()


def as_tuple(dec: Decision):
    long = None if dec.cash else tuple(int(k) for k in dec.long)
    short = None if dec.cash else tuple(int(k) for k in dec.short)
    return (dec.decide, dec.trade, tuple(int(k) for k in dec.choice), long, short)


def twin_like(decisions: dict, seed: int) -> dict:
    """Random keys from each decision's choice set in the real pattern (dates, leg sizes, cash weeks)."""
    rng = np.random.default_rng(seed)
    out = {}
    for sid, decs in decisions.items():
        new = []
        for dec in decs:
            if dec.cash:
                new.append(dec)
                continue
            pick = rng.choice(np.asarray(dec.choice), len(dec.long) + len(dec.short), replace=False)
            new.append(dataclasses.replace(dec, long=np.sort(pick[:len(dec.long)]),
                                           short=np.sort(pick[len(dec.long):])))
        out[sid] = new
    return out


# =====================================================================================================================
# The card's params, the neighbours and the registry
# =====================================================================================================================
def test_card_params_are_the_classs_and_the_registry_has_it():
    assert {k: v for k, v in PARAMS.items()} == stack2.CARD_PARAMS
    assert CARD.meta["strategy"] == "ls_stock_stack" and CARD.meta["engine"] == "stocks_ls"
    assert inc.REGISTRY["ls_stock_stack"] is LSStockStack
    st = inc.make("ls_stock_stack", PARAMS)
    assert st.sleeve_ids == ALL and st.shares() == {s: 1 / 9 for s in ALL}
    for old in ("cross_asset_stack", "fixed_risk_stack", "fomc_cycle", "overnight_hold", "rebalance_flow",
                "month_end_window"):
        assert old in inc.REGISTRY


def test_the_four_neighbours_construct_and_change_one_thing():
    n1, n2, n3, n4 = (stack(**NB[i]) for i in (1, 2, 3, 4))
    assert n1.params["weighting"] == "equal_risk_trailing" and n1.sleeve_ids == ALL
    assert n2._div == 3 and n2._min_n == 50
    assert n3.params["sizing"] == "dollar_neutral"
    assert n4.sleeve_ids == ["SP06", "SP11", "SP12", "SP19", "SP27", "SE05"]
    assert n4.shares() == {s: 1 / 6 for s in n4.sleeve_ids}
    assert set(n4.symbols) == {"SPY", *SECTORS} and "UUP" not in n4.symbols


@pytest.mark.parametrize("over", [
    {"universe": "ranks201-400"}, {"weighting": "equal_risk"}, {"sizing": "half"}, {"band": -0.1}, {"band": True},
    {"shares": {s: "1/8" for s in ALL}}, {"shares": {s: "x" for s in ALL}},
    {"legs": {**PARAMS["legs"], "split": "halves"}}, {"legs": {**PARAMS["legs"], "size": "ceil(N/3) a side"}},
    {"beta": {**PARAMS["beta"], "floor": 0.2}}, {"cap": "no cap"}, {"sleeves_used": []},
    {"sleeves_used": ["SP06", "SP06"]}, {"sleeves_used": ["XX"]},
    {"sleeves": PARAMS["sleeves"][:8]}, {"costs": {**PARAMS["costs"], "sec_rule_201": 1.5}},
    {"nonsense": 1},
])
def test_params_outside_the_card_are_refused(over):
    with pytest.raises(ValueError):
        stack(**over)


def test_stack2_registers_in_every_import_order():
    for first in ("qlab.strategies.stack2", "qlab.strategies.slate4", "qlab.strategies.incubator",
                  "qlab.strategies.stack1", "qlab.stocks.ls_data"):
        code = (f"import importlib; importlib.import_module('{first}');"
                "from qlab.strategies import incubator as inc;"
                "assert inc.REGISTRY['ls_stock_stack'].__name__ == 'LSStockStack';"
                "assert inc.REGISTRY['cross_asset_stack'].__name__ == 'CrossAssetStack';"
                "assert 'fixed_risk_stack' in inc.REGISTRY and 'fomc_cycle' in inc.REGISTRY")
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=ROOT)
        assert r.returncode == 0, r.stderr


def test_the_class_has_no_fund_panel_weights():
    with pytest.raises(NotImplementedError):
        stack().weights(None)


# =====================================================================================================================
# LSData
# =====================================================================================================================
def test_lsdata_copy_is_deep_and_truncate_keeps_what_was_known(data):
    c = data.copy()
    c.C[300, 0] = -1.0
    c.funds["SPY"]["volume"][5] = -1.0
    c.month_ranks["2016-05"]["ZZZZ"] = 1
    assert data.C[300, 0] != -1.0 and data.funds["SPY"]["volume"][5] != -1.0
    assert "ZZZZ" not in data.month_ranks["2016-05"]
    me = int(np.flatnonzero(pd.DatetimeIndex(data.sessions) == pd.Timestamp("2017-06-30"))[0])
    t = data.truncate(me)
    assert t.D == me + 1 and t.K == data.K and t.keys == data.keys
    assert max(t.month_ranks) == "2017-07"                                # June ends there: July's list is known
    mid = me - 3
    assert max(data.truncate(mid).month_ranks) == "2017-06"               # mid-month: not July's
    assert data.truncate(mid).meta["end"] == str(data.sessions[mid].date())
    np.testing.assert_array_equal(t.U, data.U[:me + 1])
    with pytest.raises(ValueError):
        data.truncate(data.D)


def test_lsdata_validate_catches_bad_shapes(data):
    c = data.copy()
    c.C = c.C[:, :-1]
    with pytest.raises(ValueError):
        c.validate()
    c = data.copy()
    c.split[3, 3] = 0.0
    with pytest.raises(ValueError):
        c.validate()


def test_sessions_must_be_consecutive_xnys_sessions(data):
    c = data.truncate(40)
    c.sessions = pd.bdate_range("2016-01-04", periods=41)                  # has a holiday in it
    with pytest.raises(ValueError):
        stack().betas(c)


# =====================================================================================================================
# Calendar, betas, D* and S*
# =====================================================================================================================
def test_month_ends_and_week_ends_are_the_calendars(data, ref):
    dv = stack2._derived(data)
    assert dv.me_idx.tolist() == ref.me and dv.we_idx.tolist() == ref.we
    # a truncated panel ending mid-week does not call its last session a week-end
    wed = int(np.flatnonzero(pd.DatetimeIndex(data.sessions) == pd.Timestamp("2017-03-15"))[0])
    assert not stack2._derived(data.truncate(wed)).is_we[-1]


def test_betas_are_r5s_at_every_decision_session(data, ref, base):
    betas = base.betas(data)
    assert sorted(betas) == sorted(set(ref.me) | set(ref.we))
    checked = 0
    for t in sorted(betas):
        if t < 250 or t > 420:
            continue
        np.testing.assert_allclose(betas[t], ref.beta(t), rtol=1e-9, atol=1e-12, equal_nan=True)
        checked += 1
    assert checked > 20
    assert np.isnan(betas[min(betas)]).all()                                # nothing before 252 sessions
    first_ok = [t for t in sorted(betas) if np.isfinite(betas[t]).any()][0]
    assert first_ok >= 252 and str(data.sessions[first_ok].date()) == "2017-01-06"


def test_d_star_and_s_star(data, base):
    fl = base.first_live(data)
    day = lambda i: str(data.sessions[i].date())                            # noqa: E731
    assert {s: day(v) for s, v in fl.items()} == {**{s: "2017-01-31" for s in MONTHLY}, "N2": "2017-01-06"}
    s0 = base.score_start(data)
    assert day(s0 - 1) == "2017-01-31" and day(s0) == "2017-02-01"


def test_a_sleeve_that_is_never_live_has_no_s_star(data):
    short = data.truncate(200)
    with pytest.raises(stack2.NotLiveError):
        stack().score_start(short)


# =====================================================================================================================
# Every sleeve against the slow reference
# =====================================================================================================================
@pytest.mark.parametrize("sid", ALL)
def test_each_sleeve_matches_the_cards_words_at_every_decision(data, ref, base, sid):
    mine = base.all_decisions(data)[sid]
    theirs = ref.decisions(sid)
    assert len(mine) == len(theirs)
    live = 0
    for dec, r in zip(mine, theirs):
        assert (dec.decide, dec.trade) == r[:2]
        assert tuple(int(k) for k in dec.choice) == r[2], (sid, dec.decide)
        if r[3] is None:
            assert dec.cash and not len(dec.long) and not len(dec.short), (sid, dec.decide)
        else:
            live += 1
            assert not dec.cash and as_tuple(dec)[3:] == r[3:], (sid, str(data.sessions[dec.decide].date()))
    assert live >= (20 if sid == "N2" else 14)
    for a, b in zip(mine[:-1], mine[1:]):
        assert a.until == b.trade                                           # R3: held to the sleeve's next trade
    assert mine[-1].until == data.D


def test_each_sleeve_matches_at_terciles_too(data, ref):
    n2 = stack(**NB[2])
    for sid in ("SP06", "SP19", "N2"):
        mine = [as_tuple(d) for d in n2.all_decisions(data)[sid]]
        theirs = [(t, tr, ch, lg, sh) for t, tr, ch, lg, sh in ref.decisions(sid, div=3)]
        assert mine == theirs, sid
    sp06 = [d for d in n2.all_decisions(data)["SP06"] if not d.cash][0]
    N = len(sp06.choice)
    assert len(sp06.long) == len(sp06.short) == math.ceil(N / 3)


def test_n2_has_sector_legs_and_cash_weeks(data, base):
    decs = base.decisions(data)["N2"]
    active = [d for d in decs if not d.cash]
    assert active and len(active) < len(decs)
    for d in active:
        sec = data.sector[d.decide]
        long_s, short_s = set(sec[d.long].tolist()), set(sec[d.short].tolist())
        assert not long_s & short_s and len(d.long) >= 10 and len(d.short) >= 10
        for j in long_s | short_s:                                          # whole sectors of the choice set
            members = {int(k) for k in d.choice if sec[k] == j}
            assert members <= set(d.long.tolist()) | set(d.short.tolist())
    assert decs[0].decide < base.score_start(data) <= decs[0].until - 1    # the week decided before S* is in force


def test_n3_counts_a_stock_new_to_the_list_as_rank_201(data, base, ref):
    dv = stack2._derived(data)
    seen = 0
    for d in dv.me_idx.tolist():
        m = data.sessions[d].to_period("M")
        if str(m - 2) not in data.month_ranks or str(m + 1) not in data.month_ranks:
            continue
        s = stack2._n3_score(dv, d)
        for k, key in enumerate(data.keys):
            if key in data.month_ranks[str(m + 1)] and key not in data.month_ranks[str(m - 2)]:
                assert s[k] == -(201 - data.month_ranks[str(m + 1)][key])
                seen += 1
    assert seen > 5


def test_r4_ties_go_by_key_not_by_column(data):
    """Equal scores are ordered by key, alphabetically; the data's columns are not in that order."""
    assert list(data.keys) != sorted(data.keys)
    dv = stack2._derived(data)
    idx = np.arange(data.K)
    score = np.zeros(data.K)
    long, short = stack2._legs_ranked(idx, score, dv.key_rank, 7)
    names = sorted(data.keys)
    assert sorted(data.keys[k] for k in long) == names[:7]
    assert sorted(data.keys[k] for k in short) == names[-7:]
    # SP06: equal PRET at the first-stage edge, equal ID inside a group
    pret = np.linspace(1, -1, data.K)
    pret[np.argsort(dv.key_rank)[:4]] = 0.5
    idisc = np.zeros(data.K)
    lg, sh = stack2._legs_sp06(idx, pret, idisc, dv.key_rank, 3, 10)
    o = sorted(range(data.K), key=lambda k: (-pret[k], data.keys[k]))
    assert set(lg.tolist()) == set(sorted(o[:10], key=lambda k: data.keys[k])[:3])
    assert set(sh.tolist()) == set(sorted(o[-10:], key=lambda k: data.keys[k])[:3])


def test_sp06_sequential_sort_takes_the_lowest_id_inside_each_stage():
    idx = np.arange(20)
    key_rank = np.arange(20)
    pret = np.arange(20, 0, -1).astype(float)              # key 0 the highest past return
    idisc = np.array([0.5, -0.5, 0.1, -0.9, 0.0, 0.3, 0.2, 0.2, -0.1, 0.4,
                      0.0, 0.0, 0.0, 0.0, 0.0, 0.0, -0.3, 0.6, -0.2, 0.1])
    lg, sh = stack2._legs_sp06(idx, pret, idisc, key_rank, 2, 6)
    assert lg.tolist() == [1, 3]                           # Win = keys 0-5; lowest ID: 3 (-0.9), 1 (-0.5)
    assert sh.tolist() == [16, 18]                         # Los = keys 14-19; lowest ID: 16 (-0.3), 18 (-0.2)


def test_too_few_stocks_means_t_bills(data):
    sizes = sorted({len(d.choice) for d in stack().decisions(data)["SP19"]})
    assert len(sizes) > 1
    floor = sizes[-1]
    st = stack(legs={**PARAMS["legs"], "min_choice_set": floor})
    live = [d for d in st.all_decisions(data)["SP19"] if d.decide >= 271]
    assert any(d.cash and 0 < len(d.choice) < floor for d in live) and any(not d.cash for d in live)
    assert all(d.cash == (len(d.choice) < floor) for d in live)


def test_n2_needs_two_sides_that_do_not_overlap():
    choice = np.arange(30)
    sector = np.array([0] * 12 + [1] * 8 + [2] * 6 + [3] * 4)
    score = np.array([0.3, 0.2, 0.1, -0.2, 0, 0, 0, 0, 0])
    press = np.array([True, True, True, True, False, False, False, False, False])
    lg, sh = stack2._legs_n2(choice, sector, score, press, 10)
    assert lg.tolist() == list(range(12))                  # sector 0 alone holds 10
    assert sh.tolist() == list(range(20, 30))               # the last two (2 and 3) hold 10
    assert stack2._legs_n2(choice, sector, score, np.array([True] + [False] * 8), 10) is None
    small = np.array([True, True, False, False, False, False, False, False, False])
    assert stack2._legs_n2(np.arange(20), sector[:20], score, small, 10) is None   # a = 1, b = 1 needs 10 in sector 1
    tie = np.array([0.1, 0.1, 0.0, -0.2, 0, 0, 0, 0, 0])
    lg, _ = stack2._legs_n2(choice, sector, tie, press, 10)
    assert lg.tolist() == list(range(12))                  # equal scores: the earlier ticker (XLB) first


# =====================================================================================================================
# R5 sizing
# =====================================================================================================================
def test_r5_zero_beta_at_formation_and_gross_one(data, base):
    decs = base.decisions(data)
    vecs = base.decision_weights(data, decs)
    betas = base.betas(data)
    n = 0
    for sid in ALL:
        for dec, w in zip(decs[sid], vecs[sid]):
            if dec.cash:
                assert not w.any()
                continue
            b = betas[dec.decide]
            assert abs(np.abs(w).sum() - 1.0) < 1e-12
            assert abs((w * np.nan_to_num(b)).sum()) < 1e-12              # beta-neutral at formation
            assert (w[dec.long] > 0).all() and (w[dec.short] < 0).all()
            assert np.allclose(w[dec.long], w[dec.long][0]) and np.allclose(w[dec.short], w[dec.short][0])
            n += 1
    assert n > 100
    d3 = stack(**NB[3]).decision_weights(data, decs)
    dec = next(d for d in decs["SP19"] if not d.cash)
    w = d3["SP19"][decs["SP19"].index(dec)]
    assert np.allclose(w[dec.long], 0.5 / len(dec.long)) and np.allclose(w[dec.short], -0.5 / len(dec.short))


def test_sizing_is_recomputed_from_other_keys_with_their_latest_beta(data, base, ref):
    decs = base.decisions(data)
    tw = twin_like(decs, 5)
    # a key without a beta at a later decision: its latest earlier beta
    sid = "SP19"
    dec = next(d for d in tw[sid] if not d.cash and d.decide > 470)
    stop = data.keys.index(STOP_KEY)
    i = tw[sid].index(dec)
    lg = np.sort(np.r_[dec.long[1:], stop])
    tw[sid][i] = dataclasses.replace(dec, long=lg)
    assert np.isnan(base.betas(data)[dec.decide][stop])
    w = base.decision_weights(data, tw)[sid][i]
    bl = np.mean([ref.latest_beta(k, dec.decide) for k in lg])
    bs = np.mean([ref.latest_beta(k, dec.decide) for k in dec.short])
    assert np.isclose(w[lg[0]], bs / (bl + bs) / len(lg), rtol=1e-9)
    assert np.isclose(w[dec.short[0]], -bl / (bl + bs) / len(dec.short), rtol=1e-9)


# =====================================================================================================================
# R7 and R9 by hand, on tiny data
# =====================================================================================================================
def tiny(O, C, L=None, has=None, split=None, dividend=None, start="2017-03-01"):
    O, C = np.asarray(O, float), np.asarray(C, float)
    D, K = O.shape
    sess = cal.sessions(start, pd.Timestamp(start) + pd.Timedelta(days=3 * D + 10))[:D]
    has = np.ones((D, K), bool) if has is None else np.asarray(has, bool)
    O, C = np.where(has, O, np.nan), np.where(has, C, np.nan)
    L = np.minimum(O, C) * 0.999 if L is None else np.where(has, np.asarray(L, float), np.nan)
    split = np.ones((D, K)) if split is None else np.asarray(split, float)
    dividend = np.zeros((D, K)) if dividend is None else np.asarray(dividend, float)
    with np.errstate(all="ignore"):
        night = np.full((D, K), np.nan)
        night[1:] = O[1:] / ((C[:-1] - dividend[1:]) / split[1:]) - 1.0
    return LSData(sessions=sess, keys=[f"K{i}" for i in range(K)], O=O, H=np.maximum(O, C), L=L, C=C,
                  V=np.where(has, 1e6, np.nan), night=night, day=C / O - 1.0, split=split, dividend=dividend,
                  spin_value=np.zeros((D, K)), has_bar=has, U=np.ones((D, K), bool), rank=np.ones((D, K)),
                  sector=np.zeros((D, K), int), funds={}, rf=np.zeros(D), month_ranks={})


def plan(*sleeves):
    """sleeves: lists of (decide, trade, until, {key: weight})."""
    out = {"ids": [f"S{i}" for i in range(len(sleeves))], "sleeves": []}
    for rows in sleeves:
        out["sleeves"].append({"decide": np.array([r[0] for r in rows]), "trade": np.array([r[1] for r in rows]),
                               "until": np.array([r[2] for r in rows]),
                               "idx": [np.array(sorted(r[3]), dtype=np.int64) for r in rows],
                               "val": [np.array([r[3][k] for k in sorted(r[3])]) for r in rows]})
    return out


def hold(data, p, s0=1, **over):
    st = stack(**over)
    return st._hold(stack2._derived(data), p, s0)


def flat(D=12, K=4, price=100.0):
    return np.full((D, K), price), np.full((D, K), price)


def test_band_trades_a_change_of_exactly_two_basis_points_and_no_less():
    O, C = flat()
    d = tiny(O, C)
    p = plan([(0, 1, 4, {0: 0.1, 1: 0.05, 2: 0.2}),
              (3, 4, 12, {0: 0.1002, 1: 0.0502, 2: 0.20019, 3: 0.00019})])
    night, day = hold(d, p)
    assert day[1].tolist() == [0.1, 0.05, 0.2, 0.0] and not night[1].any()
    assert day[4, 0] == 0.1002 and day[4, 1] == 0.0502                  # exactly 0.0002 (as stored): trades
    assert day[4, 2] == 0.2 and day[4, 3] == 0.0                         # 0.00019: kept
    assert (day[5:] == day[4]).all() and (night[5:] == day[4:-1]).all()
    assert (night[2:5] == day[1:4]).all()                                 # a night carries the day before it


def test_cap_sets_held_to_target_where_held_is_larger():
    O, C = flat(K=5)
    d = tiny(O, C)
    p = plan([(0, 1, 4, {0: 0.30, 1: 0.2999, 2: -0.4}),
              (3, 4, 12, {0: 0.2999, 1: 0.2998, 2: -0.3999, 3: 0.0004})])
    night, day = hold(d, p)
    # after the band: 0.30, 0.2999, -0.4 kept, 0.0004 bought: gross 1.0003 > 1, so every |held| > |target| -> target
    np.testing.assert_allclose(day[4], [0.2999, 0.2998, -0.3999, 0.0004, 0.0])
    p2 = plan([(0, 1, 4, {0: 0.30, 1: 0.2999, 2: -0.4}), (3, 4, 12, {0: 0.2999, 1: 0.2998, 2: -0.3999})])
    _, day2 = hold(d, p2)
    np.testing.assert_allclose(day2[4], [0.30, 0.2999, -0.4, 0.0, 0.0])  # gross 0.9999: no cap, the band keeps


def test_rule_201_a_and_b_at_exactly_ten_percent():
    O, C = flat(D=10, K=6)
    L = np.minimum(O, C) * 0.999
    L[3, 0] = 90.0                                         # (A): low of t-1 exactly 10% under the close before
    L[3, 1] = 90.01                                        # not quite 10%
    O[4, 2] = 90.0                                         # (B): open exactly 10% under the close before
    O[4, 3] = 90.5
    d = tiny(O, C, L=L)
    r = stack().rule201(d)
    assert r[4, 0] and not r[4, 1] and r[4, 2] and not r[4, 3]
    assert not r[3, 0] and not r[5, 0]                     # (A) restricts the next open only


def test_rule_201_blocks_new_and_larger_shorts_and_allows_covering():
    O, C = flat(D=12, K=5)
    O[4] = 89.0                                            # every key opens 11% down at session 4: (B)
    d = tiny(O, C)
    p = plan([(0, 1, 4, {0: -0.1, 1: 0.1, 2: -0.1, 3: 0.0}),
              (3, 4, 12, {0: -0.2, 1: -0.1, 2: -0.05, 3: -0.1})])
    night, day = hold(d, p)
    assert day[4, 0] == -0.1                               # a larger short: held at the old short
    assert day[4, 1] == 0.0                                # long -> short: sold, the short not opened
    assert day[4, 2] == -0.05                              # covering is allowed
    assert day[4, 3] == 0.0                                # a new short is not opened
    r = stack().rule201(d)
    assert r[4].all() and r[5].all() and not r[6].any()   # (B) on 4; (A) on 5, the low of 4 being 11% down too
    np.testing.assert_allclose(day[5, :4], day[4, :4])
    np.testing.assert_allclose(day[6, :4], [-0.2, -0.1, -0.05, -0.1])   # placed at the first open without it
    assert (night[5] == day[4]).all() and (night[6] == day[5]).all()


def test_rule_201_low_test_uses_the_close_before_a_gap_on_the_right_share_basis():
    O, C = flat(D=10, K=3)
    has = np.ones((10, 3), bool)
    has[2, 0] = False                                      # no bar on t-2: (A) at 4 uses the close of 1 ...
    split = np.ones((10, 3))
    split[3, 0] = 2.0                                      # ... put on 3's basis (a 2-for-1 split on 3): 50
    O[3:, 0] = C[3:, 0] = 50.0
    L = np.minimum(O, C) * 0.999
    L[3, 0] = 45.0                                         # 10% under 50: restricted at 4
    has[5, 1] = False                                      # no bar on 5: (A) cannot trigger at 6
    L[5, 1] = 1.0
    d = tiny(O, C, L=L, has=has, split=split)
    r = stack().rule201(d)
    assert r[4, 0] and not r[6, 1] and not r[3, 0]


def test_no_daily_bar_keeps_the_held_weight_and_trades_at_the_next_bar():
    O, C = flat(D=10, K=3)
    has = np.ones((10, 3), bool)
    has[4, 0] = has[4, 1] = False
    d = tiny(O, C, has=has)
    p = plan([(0, 1, 4, {0: 0.2, 1: -0.1}), (3, 4, 10, {0: 0.1, 1: 0.0, 2: 0.3})])
    night, day = hold(d, p)
    np.testing.assert_allclose(day[4], [0.2, -0.1, 0.3])                # carried on the day without a bar
    np.testing.assert_allclose(day[5], [0.1, 0.0, 0.3])                 # traded at the next open
    gross = np.abs(day[4]).sum()
    assert gross <= 1.0


@pytest.mark.parametrize("side", [1.0, -1.0])
def test_a_held_stock_that_stops_trading_ends_at_its_last_close_in_every_sleeve(side):
    D = 30
    O, C = flat(D=D, K=3)
    has = np.ones((D, 3), bool)
    has[11:18, 0] = False                                  # last bar on 10; none on 11-17 (7 sessions); back on 18
    d = tiny(O, C, has=has)
    monthly = [(0, 1, 20, {0: side * 0.1, 1: 0.05}), (19, 20, D, {0: side * 0.1, 1: 0.05})]
    weekly = [(0, 1, 8, {0: side * 0.05}), (7, 8, 11, {2: 0.05}), (10, 11, 20, {0: side * 0.02}),
              (19, 20, D, {0: side * 0.03})]
    night, day = hold(d, plan(monthly, weekly))
    assert day[7, 0] == pytest.approx(side * 0.15) and day[10, 0] == side * 0.1     # held through the close of 10
    assert night[11, 0] == 0.0 and not day[11:18, 0].any()                         # ended there, worth that close
    assert day[11, 1] == 0.05                                                        # other keys untouched
    # the weekly sleeve's decision made after the close of 10 (its next decision) asks for the key: bought at its
    # first bar, 18;
    # the monthly sleeve's weight stays zero until its own next decision (decided 19), though the key trades again
    assert day[18, 0] == side * 0.02 and day[19, 0] == side * 0.02
    assert day[20, 0] == pytest.approx(side * 0.13)
    assert stack().stop_events(d) == [(10, 0)]


def test_a_stock_not_held_when_it_stops_is_not_ended_and_a_held_one_is():
    D = 30
    O, C = flat(D=D, K=2)
    has = np.ones((D, 2), bool)
    has[5:12, 0] = False
    d = tiny(O, C, has=has)
    night, day = hold(d, plan([(0, 1, D, {0: 0.1, 1: 0.1})]), s0=1)
    assert day[4, 0] == 0.1 and night[5, 0] == 0.0        # held at its last close (4): ended there
    assert not day[5:, 0].any() and (day[5:, 1] == 0.1).all()   # zero until the sleeve's next decision (none)
    night2, day2 = hold(d, plan([(5, 6, D, {0: 0.1, 1: 0.1})]), s0=1)
    assert not day2[:6].any() and not day2[6:12, 0].any()
    assert day2[12, 0] == 0.1 and day2[6, 1] == 0.1       # not held at its last close: bought at its first bar


def test_held_weights_change_only_at_day_segments(data, base):
    night, day = base.held_weights(data)
    s0 = base.score_start(data)
    assert not day[:s0].any() and not night[:s0 + 1].any()
    diff = night[s0 + 1:] != day[s0:-1]
    t, k = np.nonzero(diff)
    stops = {(L + 1, kk) for L, kk in base.stop_events(data)}
    assert all((tt + s0 + 1, kk) in stops and night[tt + s0 + 1, kk] == 0.0 for tt, kk in zip(t, k))
    assert len(t) >= 1                                     # the stopped key was held when it stopped


# =====================================================================================================================
# held_weights against the naive loop
# =====================================================================================================================
def _compare_held(data, ref, st, decisions, **kw):
    night, day = st.held_weights(data, decisions)
    s0 = st.score_start(data)
    sized = ref.sized(decisions, beta_neutral=st.params["sizing"] == "beta_neutral", n_used=len(st.sleeve_ids),
                      **kw)
    rn, rd = ref.held(sized, s0)
    np.testing.assert_allclose(day, rd, rtol=0, atol=1e-13)
    np.testing.assert_allclose(night, rn, rtol=0, atol=1e-13)
    return night, day


def test_held_weights_of_the_card_match_the_naive_loop(data, ref, base):
    night, day = _compare_held(data, ref, base, base.decisions(data))
    s0 = base.score_start(data)
    assert np.abs(day[s0:]).sum(axis=1).max() <= 1.0 + 1e-12
    stop = data.keys.index(STOP_KEY)
    assert any(day[t, stop] != 0 for t in range(s0, data.D))


@pytest.mark.parametrize("seed", [1, 2])
def test_held_weights_of_twin_like_decisions_match_the_naive_loop(data, ref, base, seed):
    tw = twin_like(base.decisions(data), seed)
    _compare_held(data, ref, base, tw)


def test_held_weights_with_all_decisions_equal_the_window_decisions(data, base):
    a = base.held_weights(data)
    b = base.held_weights(data, base.decisions(data))
    np.testing.assert_array_equal(a[0], b[0])
    np.testing.assert_array_equal(a[1], b[1])


def test_dollar_neutral_terciles_and_six_sleeve_neighbours_match_the_naive_loop(data, ref):
    for i in (2, 3, 4):
        st = stack(**NB[i])
        _compare_held(data, ref, st, st.decisions(data))


def test_equal_risk_neighbour_shares_and_weights(data, ref):
    st = stack(**NB[1])
    decs = st.all_decisions(data)
    shares = st.equal_risk_shares(data)
    assert len(shares) >= 3 and all(abs(sum(s.values()) - 1) < 1e-12 for s in shares.values())
    assert any(max(s.values()) - min(s.values()) > 0.01 for s in shares.values())
    # the slow version: each sleeve's paper return from its own gross-1 weights, before costs and netting
    D, K = data.D, data.K
    sized1 = ref.sized(decs, n_used=1)
    paper, held = {}, {}
    for sid in ALL:
        pn, pdy, hn, hd = np.zeros(D), np.zeros(D), np.zeros(D, bool), np.zeros(D, bool)
        for s, dec, w in sized1:
            if s != sid or not w.any():
                continue
            for t in range(dec.trade, dec.until):
                for k in np.flatnonzero(w):
                    if data.has_bar[t, k]:
                        pdy[t] += w[k] * (data.C[t, k] / data.O[t, k] - 1.0)
                hd[t] = True
            for t in range(dec.trade + 1, min(dec.until + 1, D)):
                for k in np.flatnonzero(w):
                    if data.has_bar[t, k] and np.isfinite(ref.base[t, k]):
                        pn[t] += w[k] * (data.O[t, k] / ref.base[t, k] - 1.0 - ref.rfn[t])
                hn[t] = True
        paper[sid] = (1 + pn) * (1 + pdy) - 1
        held[sid] = hn | hd
    want = {}
    for d in ref.me:
        inv = {}
        for sid in ALL:
            sel = [t for t in range(max(0, d - 251), d + 1) if held[sid][t]]
            if len(sel) < 63:
                break
            inv[sid] = 1.0 / (np.std(paper[sid][sel], ddof=1) * math.sqrt(252))
        if len(inv) == 9:
            want[d] = {s: v / sum(inv.values()) for s, v in inv.items()}
    assert sorted(want) == sorted(shares)
    for d in want:
        for s in ALL:
            assert shares[d][s] == pytest.approx(want[d][s], rel=1e-9)

    def share(sid, dec):
        mes = [d for d in ref.me if d <= dec.decide]
        return want[mes[-1]][sid] if mes and mes[-1] in want else 1 / 9

    night, day = st.held_weights(data)
    rn, rd = ref.held(ref.sized(decs, shares=share), st.score_start(data))
    np.testing.assert_allclose(day, rd, rtol=0, atol=1e-13)
    np.testing.assert_allclose(night, rn, rtol=0, atol=1e-13)


def test_decisions_given_are_validated(data, base):
    decs = base.decisions(data)
    bad = {"SP19": [dataclasses.replace(decs["SP19"][3], long=decs["SP19"][3].short)]}
    with pytest.raises(ValueError):
        base.held_weights(data, bad)                       # a key in both legs
    with pytest.raises(ValueError):
        base.held_weights(data, {"XX": []})
    with pytest.raises(ValueError):
        base.held_weights(data, {"SP19": [dataclasses.replace(decs["SP19"][3], trade=decs["SP19"][3].decide)]})
    with pytest.raises(ValueError):
        base.held_weights(data, {"SP19": decs["SP19"][3:5] + decs["SP19"][4:5]})   # overlapping
    with pytest.raises(ValueError):
        base.held_weights(data, {"SP19": [dataclasses.replace(decs["SP19"][3], cash=True)]})
    with pytest.raises(ValueError):
        decs["SP19"][3].long[0] = 0                         # the cached decisions cannot be changed in place


# =====================================================================================================================
# No look-ahead: what is decided at a close uses nothing after it
# =====================================================================================================================
def corrupt_after(data: LSData, p: int, how: str, seed: int) -> LSData:
    rng = np.random.default_rng(seed)
    c = data.copy()
    rows = slice(p + 1, None)
    n = c.D - p - 1
    if how == "factors":
        for name in ("O", "H", "L", "C", "V"):
            getattr(c, name)[rows] *= rng.uniform(0.5, 1.5, (n, c.K))
        c.dividend[rows] = rng.uniform(0, 2, (n, c.K)) * (rng.random((n, c.K)) < 0.1)
        c.split[rows] = np.where(rng.random((n, c.K)) < 0.02, 2.0, 1.0)
        for f in c.funds.values():
            f["adj_close"][rows] *= rng.uniform(0.5, 1.5, n)
            f["volume"][rows] *= rng.uniform(0.2, 5.0, n)
        c.rf[rows] = rng.uniform(0, 0.1, n)
    else:
        for name in ("O", "H", "L", "C", "night", "day"):
            getattr(c, name)[rows] = np.nan
        c.V[rows] = np.nan
        c.has_bar[rows] = False
        for f in c.funds.values():
            f["adj_close"][rows] = np.nan
            f["volume"][rows] = 0.0
        c.rf[rows] = 0.0
    return c


@pytest.mark.parametrize("day,how", [("2017-01-31", "factors"), ("2017-03-31", "blank"), ("2017-06-09", "factors"),
                                     ("2017-08-31", "blank"), ("2017-11-17", "factors"), ("2018-02-28", "blank")])
def test_decisions_and_targets_up_to_a_close_ignore_everything_after_it(data, base, day, how):
    p = int(np.flatnonzero(pd.DatetimeIndex(data.sessions) == pd.Timestamp(day))[0])
    c = corrupt_after(data, p, how, seed=p)
    a, b = base.all_decisions(data), base.all_decisions(c)
    for sid in ALL:
        old = [as_tuple(x) for x in a[sid] if x.decide <= p]
        new = [as_tuple(x) for x in b[sid] if x.decide <= p]
        assert old == new, (sid, day)
    keep = {s: [x for x in a[s] if x.decide <= p] for s in ALL}
    keep_c = {s: [x for x in b[s] if x.decide <= p] for s in ALL}
    ta = base.targets(data, keep)
    tb = base.targets(c, keep_c)
    np.testing.assert_array_equal(ta[1][:p + 2], tb[1][:p + 2])        # the targets in force from the next open


# =====================================================================================================================
# Real-sized speed
# =====================================================================================================================
def test_held_weights_of_a_twin_on_real_sized_data_is_fast():
    big = make_data(seed=3, start="2016-01-04", end="2021-12-31", K=400, list_size=200)
    st = stack()
    decs = st.decisions(big)
    tw = twin_like(decs, 9)
    st.held_weights(big, tw)
    times = []
    for _ in range(5):
        t = time.perf_counter()
        st.held_weights(big, tw)
        times.append(time.perf_counter() - t)
    # about 0.03 s on the build Mac (the contract asks 0.1 s); the bound is loose for a busy Mac, and still catches a
    # per-key Python loop, which would take seconds
    assert min(times) < 0.5, times


# =====================================================================================================================
# Reports
# =====================================================================================================================
def test_universe_report_counts_rises_outside_the_universe(data, base):
    night, day = base.held_weights(data)
    s0 = base.score_start(data)
    rep = base.universe_report(data, night, day)
    grow = (np.abs(day[s0:]) > np.abs(night[s0:]) + 1e-12) & ~data.U[s0:]
    assert rep["rises_outside_universe"] == int(grow.sum())
    g = base.gross_range(night, day, s0)
    assert 0 < g["day"][0] <= g["day"][1] <= g["day"][2] <= 1 + 1e-12


# =====================================================================================================================
# The B001 volume check (the lead's form of 2026-12-12) and the build
# =====================================================================================================================
EVENT = pd.Timestamp("2016-09-19")


def _fund_frame(days, volume, split_day=None, ratio=1.231):
    f = pd.DataFrame({"volume": np.asarray(volume, dtype=float), "adj_close": 100.0, "split": 0.0}, index=days)
    if split_day is not None:
        f.loc[pd.Timestamp(split_day), "split"] = ratio
    return f


def _raw(days, seed=3):
    """A made-up raw count that moves a lot from day to day, as real trading does."""
    return pd.Series(np.random.default_rng(seed).uniform(3e7, 9e7, len(days)), index=days)


def test_b001_passes_one_share_basis_and_corrects_volume_scaled_by_the_ratio():
    days = cal.sessions("2016-01-04", "2017-06-30")
    raw = _raw(days)
    # one share basis: stored = 1.05 x raw on every session (two sources need not agree exactly)
    one = _fund_frame(days, 1.05 * raw, "2016-09-19")
    rep, out = ls_data.b001_volume_check({"XLK": one}, days[0], days[-1], raw_volume={"XLK": raw})
    row = rep["checked"][0]
    assert rep["ok"] and row["how"] == "as stored" and not row["step3"] and row["dated_correction"] is None
    assert row["checked"]["before"] == pytest.approx(1.05) and row["checked"]["after"] == pytest.approx(1.05)
    assert out["XLK"] is one
    # the earlier stored volume scaled by the recorded ratio (no share was split): it fails, step 3 divides the earlier
    # volume by the ratio, and that passes and is used
    scaled = np.where(days < EVENT, 1.231, 1.0) * 1.05 * raw.to_numpy()
    given = _fund_frame(days, scaled, "2016-09-19")
    kept = given.copy()
    rep, out = ls_data.b001_volume_check({"XLK": given}, days[0], days[-1], raw_volume={"XLK": raw})
    row = rep["checked"][0]
    assert rep["ok"] and row["step3"] and row["how"] == "earlier volume divided by the ratio"
    assert not row["as_stored"]["ok"] and row["as_stored"]["before"] == pytest.approx(1.05 * 1.231)
    assert row["checked"] == row["as_stored"] and row["as_stored"]["after"] == pytest.approx(1.05)
    assert row["rechecked"]["ok"] and row["rechecked"]["before"] == pytest.approx(1.05)
    np.testing.assert_allclose(out["XLK"]["volume"].to_numpy(), 1.05 * raw.to_numpy(), rtol=1e-12, atol=0)
    pd.testing.assert_frame_equal(given, kept)                  # the given frame is never changed
    assert (row["sessions_before"], row["sessions_after"]) == (["2016-08-19", "2016-09-16", 20],
                                                               ["2016-09-19", "2016-10-14", 20])


def test_b001_reads_the_medians_of_the_20_sessions_on_each_side_and_nothing_else():
    days = cal.sessions("2016-01-04", "2017-06-30")
    raw = _raw(days, seed=5)
    pos = days.get_loc(EVENT)
    q = np.ones(len(days))
    q[:pos - 20] = 7.0                      # every session before the 20: a different basis, never read
    q[pos + 20:] = 0.2                      # and every session after the 20 from the split on
    q[pos - 20:pos - 11] = 10.0             # 9 of the 20 before: the median is still 1
    q[pos:pos + 9] = 0.1                    # 9 of the 20 from the split on: the median is still 1
    rep, _ = ls_data.b001_volume_check({"XLV": _fund_frame(days, q * raw.to_numpy(), "2016-09-19")}, days[0],
                                       days[-1], raw_volume={"XLV": raw})
    row = rep["checked"][0]
    assert rep["ok"] and (row["checked"]["before"], row["checked"]["after"]) == (pytest.approx(1.0), pytest.approx(1.0))
    q[pos - 11] = 10.0                      # 10 of 20: the median moves to 5.5
    rep, _ = ls_data.b001_volume_check({"XLV": _fund_frame(days, q * raw.to_numpy(), "2016-09-19")}, days[0],
                                       days[-1], raw_volume={"XLV": raw})
    row = rep["checked"][0]
    assert not rep["ok"] and row["checked"]["before"] == pytest.approx(5.5)
    assert row["rechecked"]["before"] == pytest.approx(5.5 / 1.231) and not row["rechecked"]["ok"]


def test_b001_limit_is_15_percent_on_the_log_scale_inclusive():
    days = cal.sessions("2016-01-04", "2017-06-30")
    raw = pd.Series(5e7, index=days)
    for k, ok in ((1.15, True), (1 / 1.15, True), (1.149, True), (1.15 * (1 + 1e-9), False),
                  (1 / (1.15 * (1 + 1e-9)), False)):
        stored = np.where(days < EVENT, k, 1.0) * 5e7
        # a recorded ratio of 3 that step 3 cannot rescue, so the first comparison decides
        rep, _ = ls_data.b001_volume_check({"XLU": _fund_frame(days, stored, "2016-09-19", ratio=3.0)}, days[0],
                                           days[-1], raw_volume={"XLU": raw})
        row = rep["checked"][0]
        assert rep["ok"] is ok and row["checked"]["ok"] is ok, k
        assert row["checked"]["ln"] == pytest.approx(abs(math.log(k)), abs=1e-12)
    assert ls_data.SPLIT_CHECK_LIMIT == math.log(1.15) and ls_data.SPLIT_CHECK_SESSIONS == 20


def test_b001_fails_when_the_correction_does_not_fix_it_or_a_split_cannot_be_judged():
    days = cal.sessions("2016-01-04", "2017-06-30")
    raw = _raw(days, seed=7)
    pos = days.get_loc(EVENT)
    # a step of 2 with a recorded ratio of 1.231: still 1.62 apart after step 3
    stepped = _fund_frame(days, np.where(days < EVENT, 2.0, 1.0) * raw.to_numpy(), "2016-09-19")
    rep, out = ls_data.b001_volume_check({"XLI": stepped}, days[0], days[-1], raw_volume={"XLI": raw})
    row = rep["checked"][0]
    assert not rep["ok"] and row["step3"] and not row["rechecked"]["ok"] and row["how"] is None
    assert row["rechecked"]["before"] == pytest.approx(2.0 / 1.231)
    assert out["XLI"] is stepped                                # a failed step 3 is not kept
    text = ls_data._b001_message(rep)
    assert "XLI 2016-09-19 (ratio 1.231)" in text and "2.000" in text and "1.625" in text and "1.000" in text
    # a session of either side without a raw count, or with no stored volume, cannot be judged: no step 3
    flat = _fund_frame(days, raw.to_numpy(), "2016-09-19")
    for gap in (pos - 3, pos + 19):
        holed = raw.drop(days[gap])
        rep, _ = ls_data.b001_volume_check({"XLI": flat}, days[0], days[-1], raw_volume={"XLI": holed})
        row = rep["checked"][0]
        assert not rep["ok"] and not row["step3"] and "cannot be judged" in row["checked"]["note"]
        assert ("before" if gap < pos else "after") in row["checked"]["note"]
    zero = flat.copy()
    zero.iloc[pos - 1, zero.columns.get_loc("volume")] = 0.0
    rep, _ = ls_data.b001_volume_check({"XLI": zero}, days[0], days[-1], raw_volume={"XLI": raw})
    assert not rep["ok"] and "1 of the 20 sessions before" in rep["checked"][0]["checked"]["note"]
    # no raw count held at all
    rep, _ = ls_data.b001_volume_check({"XLI": flat}, days[0], days[-1], raw_volume={})
    assert not rep["ok"] and "cannot be judged" in ls_data._b001_message(rep)
    # the data ends 19 sessions from the split on: cannot be judged; 20: judged
    rep, _ = ls_data.b001_volume_check({"XLI": flat}, days[0], days[pos + 18], raw_volume={"XLI": raw})
    assert not rep["ok"] and "fewer than 20 sessions" in rep["checked"][0]["checked"]["note"]
    rep, _ = ls_data.b001_volume_check({"XLI": flat}, days[0], days[pos + 19], raw_volume={"XLI": raw})
    assert rep["ok"]


def test_b001_dated_correction_divides_xlf_volume_before_2016_09_19_when_the_split_is_booked():
    days = cal.sessions("2016-01-04", "2017-06-30")
    raw = _raw(days, seed=9)
    early = days < EVENT
    stored = np.where(early, 1.231, 1.0) * 1.05 * raw.to_numpy()
    given = _fund_frame(days, stored, "2016-09-19")
    kept = given.copy()
    fixed = ls_data.xlf_2016_09_19(given)
    np.testing.assert_array_equal(fixed["volume"].to_numpy()[early], stored[early] / 1.231)
    np.testing.assert_array_equal(fixed["volume"].to_numpy()[~early], stored[~early])
    pd.testing.assert_frame_equal(given, kept)
    assert fixed.drop(columns="volume").equals(given.drop(columns="volume"))
    # not booked: no 1.231 split on that day, another ratio, no split column, no row that day
    assert ls_data.xlf_2016_09_19(_fund_frame(days, stored)) is None
    assert ls_data.xlf_2016_09_19(_fund_frame(days, stored, "2016-09-19", ratio=2.0)) is None
    assert ls_data.xlf_2016_09_19(given.drop(columns="split")) is None
    assert ls_data.xlf_2016_09_19(given.drop(index=EVENT)) is None
    assert ls_data.DATED_VOLUME_CORRECTIONS == {("XLF", "2016-09-19"): ls_data.xlf_2016_09_19}
    # in the check it comes first: as stored the split fails, as checked it passes, with no step 3
    rep, out = ls_data.b001_volume_check({"XLF": given}, days[0], days[-1], raw_volume={"XLF": raw})
    row = rep["checked"][0]
    assert rep["ok"] and row["dated_correction"] == "xlf_2016_09_19" and row["how"] == "dated correction"
    assert not row["step3"] and row["rechecked"] is None
    assert not row["as_stored"]["ok"] and row["as_stored"]["before"] == pytest.approx(1.05 * 1.231)
    assert row["checked"]["before"] == pytest.approx(1.05) and row["checked"]["after"] == pytest.approx(1.05)
    assert rep["dated_corrections"] == ["XLF 2016-09-19: xlf_2016_09_19"]
    pd.testing.assert_frame_equal(out["XLF"], fixed)
    # the same split on another fund gets no dated correction (step 3 does the work there)
    rep, _ = ls_data.b001_volume_check({"XLB": given}, days[0], days[-1], raw_volume={"XLB": raw})
    assert rep["checked"][0]["dated_correction"] is None and rep["checked"][0]["step3"] and rep["ok"]
    # booked but not scaled: the correction makes it fail, and it is not divided a second time
    rep, out = ls_data.b001_volume_check({"XLF": _fund_frame(days, 1.05 * raw, "2016-09-19")}, days[0], days[-1],
                                         raw_volume={"XLF": raw})
    row = rep["checked"][0]
    assert not rep["ok"] and not row["step3"] and row["checked"]["before"] == pytest.approx(1.05 / 1.231)
    # the correction applies even when the split cannot be judged (the data end 10 sessions after it)
    pos = days.get_loc(EVENT)
    rep, out = ls_data.b001_volume_check({"XLF": given.loc[:days[pos + 9]]}, days[0], days[pos + 9],
                                         raw_volume={"XLF": raw})
    assert not rep["ok"] and "fewer than 20" in rep["checked"][0]["checked"]["note"]
    np.testing.assert_array_equal(out["XLF"]["volume"].to_numpy(), fixed["volume"].to_numpy()[:pos + 10])


def test_b001_lists_funds_not_read_and_splits_from_2022_and_never_asks_their_raw_count():
    days = cal.sessions("2016-01-04", "2023-06-30")
    asked = []

    def raw_of(sym, start, end):
        asked.append(sym)
        return pd.Series(5e7, index=days)

    off = lambda day, k: np.where(days < pd.Timestamp(day), k, 1.0) * 5e7      # noqa: E731
    frames = {"USO": _fund_frame(days, off("2020-04-29", 8.0), "2020-04-29", ratio=0.125),   # volume never read
              "UUP": _fund_frame(days, off("2019-03-01", 3.0), "2019-03-01", ratio=0.5),
              "XLK": _fund_frame(days, off("2022-06-06", 9.0), "2022-06-06", ratio=2.0),     # from 2022 on
              "XLE": _fund_frame(days, off("2016-01-04", 9.0), "2016-01-04", ratio=2.0),     # on the first session
              "SPY": _fund_frame(days, off("2016-01-04", 1.0))}
    rep, out = ls_data.b001_volume_check(frames, days[0], days[-1], raw_volume=raw_of)
    assert rep["ok"] and rep["checked"] == [] and asked == []
    assert rep["not_read"] == [{"symbol": "USO", "event": "2020-04-29", "ratio": 0.125},
                               {"symbol": "UUP", "event": "2019-03-01", "ratio": 0.5}]
    assert rep["from_2022"] == [{"symbol": "XLK", "event": "2022-06-06", "ratio": 2.0}]
    assert all(out[s] is frames[s] for s in frames) and rep["funds_read"] == SECTORS
    # a split after `until` is not in the data: not read, not listed
    rep, out = ls_data.b001_volume_check({"XLF": _fund_frame(days, off("2016-09-19", 1.231), "2016-09-19")},
                                         days[0], "2016-09-16", raw_volume=raw_of)
    assert rep["ok"] and rep["checked"] == rep["not_read"] == rep["from_2022"] == [] and asked == []
    assert rep["dated_corrections"] == []


XLF_MINUTES_2016 = config.CACHE / "minute" / "XLF" / "2016.csv.gz"
FUND_FILES = [config.CACHE / "daily" / f"{s}.csv.gz" for s in FUNDS]


@pytest.mark.skipif(not (XLF_MINUTES_2016.exists() and all(f.exists() for f in FUND_FILES)),
                    reason="no stored fund files or XLF one-minute bars for 2016 on this machine")
def test_b001_on_the_stored_data_xlf_fails_as_stored_and_passes_with_the_dated_correction(monkeypatch):
    """A data check on the stored files, read-only, before 2022; no rule is computed. As stored, XLF's median stored /
    raw volume is about 1.22 in the 20 sessions before 2016-09-19 and 0.99 from it on (0.206 apart on the log scale);
    with the dated correction about 0.99 and 0.99. USO's split of 2020-04-29 is listed as not read."""
    from qlab.data import store
    frames = {s: store.load(s).loc[:"2021-12-31"] for s in FUNDS}
    kept = {s: f.copy() for s, f in frames.items()}
    rep, out = ls_data.b001_volume_check(frames, ls_data.HISTORY_FROM, "2021-12-31")
    row = rep["checked"][0]
    s, c = row["as_stored"], row["checked"]
    print(f"\nXLF 2016-09-19: as stored {s['before']:.4f} / {s['after']:.4f} (|ln| {s['ln']:.4f}); "
          f"with the dated correction {c['before']:.4f} / {c['after']:.4f} (|ln| {c['ln']:.4f})")
    assert [(r["symbol"], r["event"], r["ratio"]) for r in rep["checked"]] == [("XLF", "2016-09-19", 1.231)]
    assert rep["not_read"] == [{"symbol": "USO", "event": "2020-04-29", "ratio": 0.125}] and rep["from_2022"] == []
    assert not s["ok"] and s["ln"] > ls_data.SPLIT_CHECK_LIMIT
    assert s["before"] == pytest.approx(1.22, abs=0.03) and s["after"] == pytest.approx(0.99, abs=0.03)
    assert rep["ok"] and c["ok"] and row["how"] == "dated correction" and not row["step3"]
    assert c["before"] == pytest.approx(s["before"] / 1.231, rel=1e-12) and c["after"] == s["after"]
    stored, used = frames["XLF"]["volume"], out["XLF"]["volume"]
    early = stored.index < EVENT
    np.testing.assert_allclose(used[early].to_numpy(), stored[early].to_numpy() / 1.231, rtol=1e-15, atol=0)
    assert (used[~early] == stored[~early]).all()
    assert all(frames[f].equals(kept[f]) for f in FUNDS) and all(out[f] is frames[f] for f in FUNDS if f != "XLF")
    # without the dated correction, step 3 makes the same division and passes
    monkeypatch.setattr(ls_data, "DATED_VOLUME_CORRECTIONS", {})
    rep2, out2 = ls_data.b001_volume_check(frames, ls_data.HISTORY_FROM, "2021-12-31")
    assert rep2["ok"] and rep2["checked"][0]["how"] == "earlier volume divided by the ratio"
    np.testing.assert_array_equal(out2["XLF"]["volume"].to_numpy(), used.to_numpy())


def test_build_ls_data_assembles_the_panel_and_stops_on_a_failed_check(monkeypatch):
    from qlab.data import store
    from qlab.data import stocks as stockdata
    from qlab.stocks import panel as panel_mod
    from qlab.stocks.panel import FundRef, StockPanel

    days = cal.sessions("2016-01-04", "2017-03-31")
    D, K, B = len(days), 3, 13
    rng = np.random.default_rng(0)
    O = 50 + rng.random((D, K))
    C = O * (1 + rng.normal(0, 0.01, (D, K)))
    bars = np.full((D, B, K), np.nan)
    v = np.zeros((D, B, K))

    calls = []

    def fake_panel(start, end, bar_minutes=30, history_from=None, verbose=False, **kw):
        calls.append(kw)
        ref = {f: FundRef(np.full((D, B), np.nan), np.full((D, B), np.nan), np.full((D, B), np.nan),
                          np.full((D, B), np.nan), np.full((D, B), 4e6), np.full((D, B), np.nan), np.full(D, 10.0),
                          np.full(D, 10.0), np.zeros(D), np.zeros(D)) for f in SECTORS}
        p = StockPanel(days, ["AA", "BB", "CC"], bars, bars, bars, bars, v, O, C, np.full(D, B), V=np.full((D, K), 1e6),
                       U=np.ones((D, K)), rank=np.ones((D, K)), sector=np.zeros((D, K)), ref=ref,
                       aux={"rf": np.full(D, 0.01)})
        p.meta = {"conventions": "1.6"}
        return p

    asked = []

    def fake_minutes(sym, start, end):
        asked.append((sym, str(pd.Timestamp(start).date()), str(pd.Timestamp(end).date())))
        return pd.Series(5e7 / 1.05, index=days)

    volume = {s: np.full(len(days), 5e7) for s in FUNDS}
    volume["XLF"] = np.where(days < EVENT, 5e7 * 1.231, 5e7)          # as Yahoo stores it
    monkeypatch.setattr(panel_mod, "build_stock_panel", fake_panel)
    monkeypatch.setattr(ls_data, "minute_daily_volume", fake_minutes)
    monkeypatch.setattr(store, "load", lambda sym: _fund_frame(days, volume[sym], "2016-09-19" if sym == "XLF"
                                                               else None))
    top = pd.DataFrame({"month": ["2017-03", "2017-04", "2017-05"], "rank": [1, 1, 1], "key": ["AA", "AA", "AA"]})
    monkeypatch.setattr(stockdata, "top200", lambda: top)
    d = ls_data.build_ls_data("2017-03-31")
    assert d.meta["volume_check"] == "passed" and d.meta["b001"]["checked"][0]["how"] == "dated correction"
    assert asked == [("XLF", "2016-08-19", "2016-10-14")]               # only the split checked asks for a raw count
    assert d.D == D and d.keys == ["AA", "BB", "CC"] and d.has_bar.dtype == bool and d.U.dtype == bool
    assert sorted(d.funds) == sorted(FUNDS) and d.meta["fund_source"] == "data/cache/daily"
    np.testing.assert_allclose(d.funds["XLF"]["volume"], 5e7, rtol=1e-15, atol=0)      # one share basis
    assert (d.funds["XLK"]["volume"] == 5e7).all()
    assert sorted(d.month_ranks) == ["2017-03", "2017-04"]                # March ends the data: April is known
    assert calls and all(c == {} for c in calls)            # no source given: the call is today's, unchanged
    # a step the correction does not explain: the build stops before the panel is built
    volume["XLF"] = np.where(days < EVENT, 5e7 * 2.0, 5e7)
    n = len(calls)
    with pytest.raises(ls_data.VolumeScaleError, match="XLF 2016-09-19"):
        ls_data.build_ls_data("2017-03-31")
    assert len(calls) == n
    d = ls_data.build_ls_data("2017-03-31", volume_check=False)
    assert d.meta["volume_check"] == "skipped" and not d.meta["b001"]["ok"]
    assert d.funds["XLF"]["volume"][0] == pytest.approx(5e7 * 2.0 / 1.231)      # the dated correction still applies

    # contract addition A1: a live source goes through to the panel (and gives the month lists); fund frames are used
    # instead of the stored files, which are then never read
    class LiveSource(panel_mod.PanelSource):
        def top200(self):
            return pd.DataFrame({"month": ["2017-03", "2017-04"], "rank": [2, 1], "key": ["BB", "CC"]})

    def no_store(sym):
        raise AssertionError(f"the stored file of {sym} was read")

    monkeypatch.setattr(store, "load", no_store)
    frames = {sym: _fund_frame(days, np.full(len(days), 6e7)).assign(adj_close=np.linspace(10, 11, len(days)))
              for sym in FUNDS}
    src = LiveSource()
    asked.clear()
    live = ls_data.build_ls_data("2017-03-31", source=src, funds=frames)
    assert calls[-1] == {"source": src} and asked == []
    assert live.month_ranks == {"2017-03": {"BB": 2}, "2017-04": {"CC": 1}}
    assert live.funds["SPY"]["volume"][0] == 6e7 and live.funds["IEF"]["adj_close"][-1] == pytest.approx(11.0)
    assert live.meta["source"] == "LiveSource" and live.meta["fund_source"] == "frames given"
    with pytest.raises(ValueError):
        ls_data.build_ls_data("2017-03-31", funds={s: f for s, f in frames.items() if s != "UUP"})


def test_the_stock_conventions_state_r7_to_r9_in_a_dated_section_and_keep_their_version():
    """The allowed edit of research/CONVENTIONS-STOCKS.md: one added section; the page's version (the rules of every
    other stock test) is unchanged."""
    text = (ROOT / "research" / "CONVENTIONS-STOCKS.md").read_text()
    head, sep, section = text.partition("\n## Long-short paper research (card H043)\n")
    assert sep and head.startswith("# Measurement conventions for stock tests (version 1.7, 2026-11-30;")
    assert "Long-only, no\nleverage, no shorting" in head and "Long-short" not in head
    for words in ("**R7. The stack: shares, netting, the band, the cap and Rule 201**", "0.0002 (0.02% of capital)",
                  "**R8. Costs of trading and of shorting**", "max(0.15 bp, the stock's half-spread) + 0.35 bp",
                  "1% a year on the value sold short", "- 1 <= -0.10", "**R9. Halts, stopped trading and trades**",
                  "no daily bar on 5 sessions in a row", "Sections 1 to 11 are unchanged"):
        assert words in section, words


# =====================================================================================================================
# Contract addition A2: a trailing blank session
# =====================================================================================================================
def test_a_decision_at_the_last_real_close_trades_at_a_trailing_blank_session(data, base):
    last = data.D - 1
    assert stack2._derived(data).is_me[last] and stack2._derived(data).is_we[last]   # 2018-03-29: both
    ext = ls_data.blank_session_after(data)
    assert ext.D == data.D + 1 and ext.has_blank_last() and not data.has_blank_last()
    assert str(ext.sessions[-1].date()) == "2018-04-02" and ext.U[-1].sum() == len(data.month_ranks["2018-04"])
    assert np.isnan(ext.split[-1]).all()                              # actions unknown on the blank session
    full, short = base.decisions(ext), base.decisions(data)
    for sid in ALL:
        new = full[sid][-1]
        assert (new.decide, new.trade, new.until) == (last, ext.D - 1, ext.D), sid
        assert [as_tuple(x) for x in full[sid][:-1]] == [as_tuple(x) for x in short[sid]], sid
        assert full[sid][-2].until == ext.D - 1
    assert any(not full[sid][-1].cash for sid in ALL)
    # the held weights up to the last real close are unchanged; on the blank session nothing trades (no bars)
    n0, d0 = base.held_weights(data)
    n1, d1 = base.held_weights(ext)
    np.testing.assert_array_equal(n1[:-1], n0)
    np.testing.assert_array_equal(d1[:-1], d0)
    assert (d1[-1] == d0[-1]).all() and (n1[-1] == d0[-1]).all()
    # the targets of the blank session are the new decisions'
    tn, td = base.targets(ext)
    want = np.zeros(ext.K)
    vecs = base.decision_weights(ext, full)
    for sid in ALL:
        want += vecs[sid][-1] / 9
    np.testing.assert_allclose(td[-1], want, rtol=0, atol=1e-15)
    assert np.abs(td[-1] - d1[-1]).max() > 1e-4
    assert base.stop_events(ext) == base.stop_events(data)


def test_a_trailing_blank_session_does_not_count_as_a_day_without_a_bar(data, base):
    """A key with no bar on the last four real sessions has not stopped trading: the blank session is not known."""
    c = data.copy()
    k = int(np.flatnonzero(c.U[-1])[0])
    for name in ("O", "H", "L", "C", "V", "night", "day"):
        getattr(c, name)[-4:, k] = np.nan
    c.has_bar[-4:, k] = False
    ext = ls_data.blank_session_after(c)
    st = stack()
    assert (c.D - 5, k) not in st.stop_events(ext) and st.stop_events(ext) == st.stop_events(c)
    six = data.copy()
    for name in ("O", "H", "L", "C", "V", "night", "day"):
        getattr(six, name)[-5:, k] = np.nan
    six.has_bar[-5:, k] = False
    assert (six.D - 6, k) in st.stop_events(ls_data.blank_session_after(six))   # five real sessions: stopped
