"""The builder's tests for Stack 1 (card H042): qlab/strategies/stack1.py, the runner's history hook
(runner.scored_panel, HistoryView, neighbour_panel), the six added funds' cost convention, XA09's scale check and the
stack noise test (qlab/research/stack_noise.py).

Synthetic data only, on the real exchange calendar, with each fund starting on its stored first date (so R2's dates
and choice-set table can be checked without a price): made-up prices, dividends, cash rate, VIX and spread. Every
sleeve is compared, session by session, with a slow copy written from the card's own words (dates, loops,
dictionaries); R7's band, cap and worked example are checked by hand. Synthetic data proves the software, never the
market. PAPER research only.
"""
from __future__ import annotations

import json
import math
import sqlite3
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from qlab import cal, config
from qlab.backtest import leak
from qlab.backtest.engine import ADDED_FUND_BPS, CostModel, run_backtest
from qlab.data.panel import Panel
from qlab.research import cards, gates, ledger, runner, stack_noise
from qlab.strategies import incubator as inc
from qlab.strategies import slate2, stack1
from qlab.strategies.base import Strategy
from qlab.strategies.stack1 import CrossAssetStack, hold_weights

from .synth import random_panel

ROOT = Path(__file__).resolve().parents[1]
CARD = cards.parse(ROOT / "research" / "hypotheses" / "H042-stack-of-cross-asset-fund-signals.md")
PARAMS = CARD.meta["params"]
NB = {i + 1: nb["params"] for i, nb in enumerate(CARD.meta["neighbors"])}
SECTORS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
SIX = ["USO", "DBA", "UUP", "FXY", "TIP", "BWX"]
A = ["SPY", "EFA", "EEM", "IEF", "TLT", "LQD", "HYG", "GLD"]
A_PLUS = A + SIX
TS_FUNDS = ["SPY", "QQQ", "IWM", "EFA", "EEM", "IEF", "TLT", "LQD", "HYG", "GLD"] + SIX

# the stored first dates (data/cache/manifest.json on 2026-12-12); every price below is made up
FIRST = {"SPY": "1993-01-29", "QQQ": "1999-03-10", "IWM": "2000-05-26", "DIA": "1998-01-20", "TLT": "2002-07-30",
         "IEF": "2002-07-30", "SHY": "2002-07-30", "GLD": "2004-11-18", "HYG": "2007-04-11", "LQD": "2002-07-30",
         "EFA": "2001-08-27", "EEM": "2003-04-14", **{s: "1998-12-22" for s in SECTORS}, "USO": "2006-04-10",
         "DBA": "2007-01-05", "UUP": "2007-03-01", "FXY": "2007-02-13", "TIP": "2003-12-05", "BWX": "2007-10-11"}
# missing closes inside the window: at month-ends (out of a choice set, and of later lookbacks) and mid-month
HOLES = {"EFA": ["2010-06-30"], "GLD": ["2012-03-30", "2012-03-14"], "IEF": ["2014-09-30"], "TLT": ["2011-05-11"],
         "XLK": ["2013-10-31"], "HYG": ["2016-02-10"]}


def ts(s):
    return pd.Timestamp(s)


def synth_panel(start="1990-01-02", end="2021-12-31", seed=7, first=None, holes=None) -> Panel:
    first = FIRST if first is None else first
    holes = HOLES if holes is None else holes
    sess = cal.sessions(start, end)
    T = len(sess)
    rng = np.random.default_rng(seed)
    o, c, raw, div = {}, {}, {}, {}
    for s in first:
        close = 40.0 * np.exp(np.cumsum(rng.normal(0.0002, 0.011, T)))
        opn = np.r_[close[0], close[:-1]] * np.exp(rng.normal(0.0, 0.004, T))
        before = sess < ts(first[s])
        close[before] = np.nan
        opn[before] = np.nan
        for h in holes.get(s, []):
            close[sess.get_loc(ts(h))] = np.nan
        d = np.zeros(T)
        if s in ("SPY", "EFA", "EEM"):
            ex = np.flatnonzero(rng.random(T) < 0.016)
            d[ex] = rng.uniform(0.05, 0.6, len(ex))
        d[before] = np.nan
        o[s], c[s], div[s] = opn, close, d
        raw[s] = close * np.linspace(rng.uniform(0.5, 3.0), rng.uniform(0.5, 3.0), T)   # not dividend-adjusted
    spread = 0.8 * np.sin(np.arange(T) / 210.0) + 0.6 * np.sin(np.arange(T) / 47.0) + 0.0123
    o["T10Y3M"] = c["T10Y3M"] = raw["T10Y3M"] = spread
    div["T10Y3M"] = np.zeros(T)
    O, C = pd.DataFrame(o, index=sess), pd.DataFrame(c, index=sess)
    fields = {"o": O, "c": C, "h": np.maximum(O, C) * 1.001, "l": np.minimum(O, C) * 0.999,
              "v": pd.DataFrame(1e6, index=sess, columns=O.columns), "raw_o": O.copy(),
              "raw_c": pd.DataFrame(raw, index=sess), "dividend": pd.DataFrame(div, index=sess)}
    rf = 0.03 + 0.025 * np.sin(np.arange(T) / 400.0)
    rf[rng.random(T) < 0.01] = np.nan                       # gaps: forward-filled by the engine and the signals
    vix = 18 + 8 * np.sin(np.arange(T) / 90.0) + rng.normal(0, 2, T)
    vix[rng.random(T) < 0.01] = np.nan
    return Panel(sess, fields, {"RF": pd.Series(rf, index=sess), "VIX": pd.Series(vix, index=sess)})


@pytest.fixture(scope="module")
def panel():
    return synth_panel()


def make(**over):
    return CrossAssetStack(**{**PARAMS, **over})


# =====================================================================================================================
# A slow copy of the card's rules, from its words
# =====================================================================================================================
class Ref:
    def __init__(self, p: Panel):
        self.p, self.sess = p, p.sessions
        self.C, self.raw = p.fields["c"], p.fields["raw_c"]
        self.div = p.fields["dividend"].fillna(0.0)
        self.me = list(pd.Series(self.sess, index=self.sess).groupby([self.sess.year, self.sess.month]).max())
        self.me_of = {(d.year, d.month): d for d in self.me}
        self.pos = {d: i for i, d in enumerate(self.sess)}
        self.rf = p.aux["RF"].reindex(self.sess).ffill().fillna(0.0)
        self.rf_level = p.aux["RF"].reindex(self.sess).ffill().clip(lower=0.0)
        self.vix = p.aux["VIX"].reindex(self.sess).ffill()
        self._cash = {}
        meset, cur, latest = set(self.me), None, []
        for d in self.sess:                       # the latest month-end at or before each session
            latest.append(d if d in meset else cur)
            if d in meset:
                cur = d
        self.latest = latest

    def has(self, f, d):
        v = self.C.at[d, f]
        return bool(np.isfinite(v) and v > 0)

    def P(self, f, d):
        return float(self.C.at[d, f])

    def RF(self, a, b):
        if (a, b) not in self._cash:
            g = 1.0
            for i in range(self.pos[a] + 1, self.pos[b] + 1):
                g *= 1.0 + float(self.rf.iloc[i - 1]) * (self.sess[i] - self.sess[i - 1]).days / 360.0
            self._cash[a, b] = g - 1.0
        return self._cash[a, b]

    def p0(self, funds):
        ok = self.C[funds].notna().all(axis=1) & (self.C[funds] > 0).all(axis=1)
        return ok[ok].index[0]

    @staticmethod
    def top(scores, hold, highest=True):
        order = sorted(scores, key=lambda f: ((-scores[f]) if highest else scores[f], f))
        n = len(order)
        k, each = (math.ceil(n / 3), 1 / math.ceil(n / 3)) if hold == "third" else (min(hold, n), 1 / hold)
        return {f: (each if f in order[:k] else 0.0) for f in scores}

    def decisions(self, s: dict, funds: list, p0):
        """{month-end: {fund: weight}} for every live decision of a monthly sleeve."""
        out, r, me = {}, s["rule"], self.me
        for j, b in enumerate(me):
            if b < p0:
                continue
            ib = self.pos[b]
            if r == "ts_momentum":
                k = s["months"]
                if j < k:
                    continue
                a = me[j - k]
                cs = [f for f in funds if self.has(f, a) and self.has(f, b)]
                if cs:
                    cash = self.RF(a, b)
                    out[b] = {f: (1 / len(cs) if self.P(f, b) / self.P(f, a) - 1 - cash > 0 else 0.0) for f in cs}
            elif r == "xs_momentum":
                if j < s["months"]:
                    continue
                a, e = me[j - s["months"]], me[j - s["skip_months"]]
                cs = [f for f in funds if self.has(f, a) and self.has(f, e) and self.has(f, b)]
                if len(cs) >= 2:
                    out[b] = self.top({f: self.P(f, e) / self.P(f, a) - 1 for f in cs}, s["hold"])
            elif r == "long_reversal":
                if j < s["from_months"]:
                    continue
                a, e = me[j - s["from_months"]], me[j - s["to_months"]]
                cs = [f for f in funds if self.has(f, a) and self.has(f, b)]
                if len(cs) >= 2:
                    sc = {}
                    for f in cs:
                        stretch = self.C.loc[a:e, f]
                        stretch = stretch[np.isfinite(stretch) & (stretch > 0)]
                        sc[f] = math.log(stretch.mean() / self.P(f, b))
                    out[b] = self.top(sc, s["hold"])
            elif r == "dividend_yield":
                if j < s["months"]:
                    continue
                a = me[j - s["months"]]
                cs = [f for f in funds if self.C[f].first_valid_index() <= a and self.has(f, b)]
                if len(cs) >= 2:
                    y = {f: self.div.loc[(self.div.index > a) & (self.div.index <= b), f].sum() / self.raw.at[b, f]
                         for f in cs}
                    out[b] = self.top(y, s["hold"])
            elif r == "slope_timing":
                lag = s["lag_sessions"]
                if ib - lag < 0:
                    continue
                read = self.C[s["spread"]].ffill().iloc[ib - lag]
                if self.has(s["fund"], b) and np.isfinite(read):
                    out[b] = {s["fund"]: 1.0 if read > s["threshold"] else 0.0}
            elif r == "same_month_seasonality":
                nxt = b + pd.offsets.MonthBegin(1)          # the month the decision is for
                Y, k = nxt.year, nxt.month
                sc = {}
                for f in funds:
                    vals = []
                    for y in range(Y - s["years"], Y):
                        hi = self.me_of.get((y, k))
                        lo = self.me_of.get((y, k - 1) if k > 1 else (y - 1, 12))
                        if hi is not None and lo is not None and self.has(f, hi) and self.has(f, lo):
                            vals.append(self.P(f, hi) / self.P(f, lo) - 1)
                    if self.has(f, b) and len(vals) >= s["min_years"]:
                        sc[f] = float(np.mean(vals))
                if len(sc) >= 2:
                    out[b] = self.top(sc, s["hold"])
            elif r == "bill_rate_timing":
                m = s["months"]
                if j < m:
                    continue
                now = self.rf_level.at[b]
                prev = [self.rf_level.at[me[j - q]] for q in range(1, m + 1)]
                if self.has(s["fund"], b) and np.isfinite(now) and np.isfinite(prev).all():
                    out[b] = {s["fund"]: 1.0 if now < np.mean(prev) else 0.0}
            elif r == "curve_momentum_tilt":
                L = s["sessions"]
                if j < s["months"] or ib < L:
                    continue
                a = me[j - s["months"]]
                Cw = self.C.loc[self.sess[ib - L]:b, funds].to_numpy()
                if not (np.isfinite(Cw).all() and (Cw > 0).all() and all(self.has(f, a) for f in funds)):
                    continue
                R = Cw[1:] / Cw[:-1] - 1
                sig = R.std(axis=0, ddof=1) * math.sqrt(252)
                z = {f: (self.P(f, b) / self.P(f, a) - 1 - self.RF(a, b)) / sig[i] for i, f in enumerate(funds)}
                hi, lo = sorted(funds, key=lambda f: (-z[f], f))[0], sorted(funds, key=lambda f: (z[f], f))[0]
                t = np.full(3, 1 / 3)
                t[funds.index(hi)] += 1 / 6
                t[funds.index(lo)] -= 1 / 6
                S = np.cov(R, rowvar=False, ddof=1) * 252
                e3 = np.full(3, 1 / 3)
                out[b] = dict(zip(funds, min(1.0, math.sqrt(e3 @ S @ e3) / math.sqrt(t @ S @ t)) * t))
            elif r == "bond_trend_filter":
                m = s["months"]
                if j < m:
                    continue
                a, f, g = me[j - m], s["fund"], s["bond"]
                if all(self.has(x, d) for x in (f, g) for d in (a, b)):
                    on = (self.P(f, b) / self.P(f, a) - 1 - self.RF(a, b) > 0
                          and self.P(g, b) / self.P(g, a) - 1 - self.RF(a, b) > 0)
                    out[b] = {f: 1.0 if on else 0.0}
            elif r == "low_beta":
                L = s["sessions"]
                if ib < L:
                    continue
                M = self.C.loc[self.sess[ib - L]:b, s["market"]].to_numpy()
                if not (np.isfinite(M).all() and (M > 0).all()):
                    continue
                rm = M[1:] / M[:-1] - 1
                betas = {}
                for f in funds:
                    X = self.C.loc[self.sess[ib - L]:b, f].to_numpy()
                    if np.isfinite(X).all() and (X > 0).all():
                        ri = X[1:] / X[:-1] - 1
                        betas[f] = float(np.cov(ri, rm, ddof=1)[0, 1] / rm.var(ddof=1))
                if len(betas) >= 2:
                    out[b] = self.top(betas, s["hold"], highest=False)
            elif r == "vol_managed":
                w = {}
                for f in funds:
                    rv = self.rv(f)
                    if b in rv:
                        upto = [v for d, v in rv.items() if d <= b]
                        c_m = float(np.median(upto))
                        w[f] = (1 / len(funds)) * (1.0 if rv[b] == 0 else min(1.0, c_m / rv[b]))
                if w:
                    out[b] = w
            elif r == "vix_timing":
                L = s["sessions"]
                if ib < L:
                    continue
                now, before = self.vix.iloc[ib], self.vix.iloc[ib - L:ib]
                if self.has(s["fund"], b) and np.isfinite(now) and before.notna().all():
                    out[b] = {s["fund"]: 1.0 if now > before.median() else 0.0}
            elif r == "lead_timing":
                if j < 1:
                    continue
                a, g = me[j - 1], s["signal"]
                if self.has(g, a) and self.has(g, b) and self.has(s["fund"], b):
                    out[b] = {s["fund"]: 1.0 if self.P(g, b) / self.P(g, a) - 1 > 0 else 0.0}
            else:
                raise AssertionError(r)
        return out

    def rv(self, f):
        if not hasattr(self, "_rv"):
            self._rv = {}
        if f not in self._rv:
            out = {}
            for j in range(1, len(self.me)):
                a, b = self.me[j - 1], self.me[j]
                X = self.C.loc[a:b, f].to_numpy()
                if np.isfinite(X).all() and (X > 0).all():
                    r = X[1:] / X[:-1] - 1
                    out[b] = 252 / len(r) * float(np.sum(r * r))
            self._rv[f] = out
        return self._rv[f]

    def monthly_frames(self, dec, funds):
        T, F = len(self.sess), len(funds)
        night, day = np.zeros((T, F)), np.zeros((T, F))
        for t in range(T):
            for arr, lag in ((day, 1), (night, 2)):     # strict timing: day[t] after the close of t-1, night[t] t-2
                if t - lag >= 0:
                    m = self.latest[t - lag]
                    if m in dec:
                        arr[t] = [dec[m].get(f, 0.0) for f in funds]
        return (pd.DataFrame(night, index=self.sess, columns=funds),
                pd.DataFrame(day, index=self.sess, columns=funds))

    def calendar_frames(self, s, funds, p0):
        if s["rule"] == "halloween":
            a, b = s["first_month"], s["last_month"]
            months = set(range(a, b + 1)) if a <= b else set(range(a, 13)) | set(range(1, b + 1))
            held = np.array([d.month in months for d in self.sess])
        elif s["rule"] == "fomc_cycle":
            held = slate2.FomcCycle(symbol=s["fund"], weeks=tuple(s["weeks"])).weights(self.p)[1][s["fund"]] > 0
            held = held.to_numpy()
        elif s["rule"] == "pre_holiday":
            full = cal.sessions(self.sess[0], self.sess[-1] + pd.Timedelta(days=15))
            held = []
            for d in self.sess:
                nxt = full[full.get_loc(d) + 1]
                gap = [x for x in pd.date_range(d + pd.Timedelta(days=1), nxt - pd.Timedelta(days=1))
                       if x.weekday() < 5 and x not in (ts("2012-10-29"), ts("2012-10-30"))]
                held.append(bool(gap))
            held = np.array(held)
        else:
            raise AssertionError(s["rule"])
        held = held & (self.sess >= p0)
        w = np.outer(held, np.full(len(funds), 1 / len(funds)))
        return (pd.DataFrame(w, index=self.sess, columns=funds), pd.DataFrame(w.copy(), index=self.sess, columns=funds))

    def sleeve(self, st: CrossAssetStack, s: dict):
        funds = st.sleeve_funds()[s["id"]]
        p0 = self.p0(st.held_funds)
        if s["rule"] in ("halloween", "fomc_cycle", "pre_holiday"):
            return self.calendar_frames(s, funds, p0)
        spec = {**s, "fund": s.get("fund", funds[0])}
        return self.monthly_frames(self.decisions(spec, funds, p0), funds)


@pytest.fixture(scope="module")
def ref(panel):
    return Ref(panel)


def assert_frames(got, want):
    assert list(got.columns) == list(want.columns)
    assert got.index.equals(want.index)
    np.testing.assert_allclose(got.to_numpy(), want.to_numpy(), rtol=0, atol=1e-12)


# =====================================================================================================================
# The card, the registry, the parameters
# =====================================================================================================================
def test_defaults_are_the_committed_cards_params_and_the_registry_makes_it():
    assert stack1.CARD_PARAMS == PARAMS
    st = inc.make("cross_asset_stack", PARAMS)
    assert isinstance(st, CrossAssetStack) and st.name == "cross_asset_stack" and st.reads_history
    assert isinstance(inc.make("cross_asset_stack"), CrossAssetStack)
    for nb in NB.values():                              # shallow-merged, as runner.make_strategy does
        assert isinstance(runner.make_strategy(CARD, nb), CrossAssetStack)
    assert CARD.meta["strategy"] == "cross_asset_stack" and CARD.meta["null"] == "shift"
    assert st.null_weights(None, None) is None          # the generic time-shift twins


def test_the_card_params_are_not_shared_or_changed():
    st = make()
    st.params["sleeves"][0]["funds"].append("XXX")
    assert stack1.CARD_PARAMS["sleeves"][0]["funds"][-1] == "GLD" and PARAMS["sleeves"][0]["funds"][-1] == "GLD"


@pytest.mark.parametrize("over, words", [
    ({"weighting": "equal_vol"}, "weighting"),
    ({"rebalance": "weekly"}, "rebalance"),
    ({"band": -0.001}, "band"),
    ({"band": float("nan")}, "band"),
    ({"band": True}, "band"),
    ({"added_fund_cost_bps": 5.0}, "convention"),
    ({"added_fund_cost_bps": 0.0}, "added_fund_cost_bps"),
    ({"added_funds": ["USO", "USO"]}, "twice"),
    ({"added_funds": ["XLK"]}, "convention"),            # XLK is not one of the six: the engine charges it 1.5 bp
    ({"added_funds": "USO"}, "list"),
    ({"sleeves": []}, "at least one sleeve"),
    ({"extra_sleeves": [{"id": "XA01", "rule": "ts_momentum", "funds": ["SPY"], "months": 1, "vol": 0.1}]}, "distinct"),
    ({"extra_sleeves": [{"id": "Z1", "rule": "magic", "vol": 0.1}]}, "unknown rule"),
    ({"extra_sleeves": [{"id": "Z1", "rule": "ts_momentum", "funds": ["SPY"], "months": 1, "vol": 0}]}, "vol"),
    ({"extra_sleeves": [{"id": "Z1", "rule": "ts_momentum", "funds": ["SPY"], "vol": 0.1}]}, "missing"),
    ({"extra_sleeves": [{"id": "Z1", "rule": "ts_momentum", "funds": ["SPY"], "months": 1, "vol": 0.1, "x": 1}]},
     "unknown keys"),
    ({"extra_sleeves": [{"id": "Z1", "rule": "xs_momentum", "funds": ["SPY", "EFA"], "months": 3, "skip_months": 3,
                         "hold": 1, "vol": 0.1}]}, "skip_months"),
    ({"extra_sleeves": [{"id": "Z1", "rule": "xs_momentum", "funds": ["SPY", "EFA"], "months": 3, "skip_months": 0,
                         "hold": "half", "vol": 0.1}]}, "hold"),
    ({"extra_sleeves": [{"id": "Z1", "rule": "fomc_cycle", "fund": "SPY", "weeks": [1], "vol": 0.1}]}, "weeks"),
    ({"extra_sleeves": [{"id": "Z1", "rule": "halloween", "funds": ["SPY"], "first_month": 13, "last_month": 4,
                         "vol": 0.1}]}, "month"),
    ({"extra_sleeves": [{"id": "Z1", "rule": "ts_momentum", "funds": ["SPY", "USO"], "with_added_funds": True,
                         "months": 1, "vol": 0.1}]}, "already"),
    ({"sleeves": [{"id": "XA15", "rule": "halloween", "funds": ["SPY"], "first_month": 11, "last_month": 4,
                   "vol": 0.18}]}, "monthly sleeve"),
    ({"surprise": 1}, "unknown parameters"),
])
def test_bad_params_raise(over, words):
    with pytest.raises(ValueError, match=words):
        make(**over)


# =====================================================================================================================
# Symbols, funds, shares (R2, R6, neighbours 1, 2 and 4)
# =====================================================================================================================
def test_symbols_and_each_sleeves_funds():
    st = make()
    held = ["SPY", "QQQ", "IWM", "EFA", "EEM", "IEF", "TLT", "LQD", "HYG", "GLD", *SIX, *SECTORS]
    assert st.symbols == held + ["T10Y3M"] and st.held_funds == held      # 25 of the 27 funds, plus T10Y3M
    assert "SHY" not in st.symbols and "DIA" not in st.symbols and "VIX" not in st.symbols
    f = st.sleeve_funds()
    assert f["XA01"] == f["XA02"] == TS_FUNDS and len(TS_FUNDS) == 16
    assert f["XA03"] == f["XA08"] == A_PLUS and len(A_PLUS) == 14
    assert f["XA05"] == f["XA09"] == f["XA15"] == ["SPY", "EFA", "EEM"]
    assert f["XA11"] == ["IEF"] and f["XA20"] == ["SPY"] and f["XA23"] == ["SPY"] and f["XA14"] == SECTORS
    four = make(**NB[4])                                 # without the six added ETFs
    g = four.sleeve_funds()
    assert g["XA01"] == g["XA02"] == TS_FUNDS[:10] and g["XA03"] == g["XA08"] == A
    assert not set(SIX) & set(four.symbols) and four.shares == st.shares
    two = make(**NB[2])
    assert set(two.symbols) == set(st.symbols) | {"SHY", "DIA"} and len(two.shares) == 20
    assert two.sleeve_funds()["XA21"] == ["SPY", "QQQ", "IWM", "DIA"] and two.sleeve_funds()["XA06"] == ["SHY", "IEF", "TLT"]


def test_equal_risk_shares_are_the_cards():
    sh = make().shares
    assert list(sh) == ["XA01", "XA02", "XA03", "XA05", "XA08", "XA09", "XA11", "XA14", "XA15", "XA20", "XA23"]
    assert sum(sh.values()) == pytest.approx(1.0, abs=1e-15)
    inv = {k: 1 / v for k, v in {"XA01": .11, "XA02": .11, "XA03": .11, "XA05": .18, "XA08": .11, "XA09": .18,
                                 "XA11": .065, "XA14": .18, "XA15": .18, "XA20": .15, "XA23": .15}.items()}
    for k, v in sh.items():
        assert v == pytest.approx(inv[k] / sum(inv.values()), rel=1e-15)
    for k, want in {"XA01": 0.10413, "XA05": 0.06363, "XA11": 0.17622, "XA20": 0.07636}.items():
        assert round(sh[k], 5) == want                   # R6: 10.413%, 6.363%, 17.622%, 7.636%
    assert make(**NB[1]).shares == {k: 1 / 11 for k in sh}
    two = make(**NB[2]).shares
    assert sum(two.values()) == pytest.approx(1.0, abs=1e-15)
    assert {k: round(two[k], 3) for k in ("XA01", "XA05", "XA11", "XA20", "XA06", "XA13")} == \
        {"XA01": 0.059, "XA05": 0.036, "XA11": 0.100, "XA20": 0.043, "XA06": 0.100, "XA13": 0.043}


# =====================================================================================================================
# R2: P0, the first live decisions, D*, S*, and the choice-set table
# =====================================================================================================================
def test_r2_dates_and_choice_set_table_from_the_stored_first_dates(panel):
    st = make()
    assert st.trading_start(panel) == ts("2007-10-11")            # BWX's first session
    fl = st.first_live(panel)
    assert {k: v for k, v in fl.items() if k not in ("XA15", "XA20")} == {k: ts("2007-10-31") for k in
                                                                          ("XA01", "XA02", "XA03", "XA05", "XA08",
                                                                           "XA09", "XA11", "XA14", "XA23")}
    assert fl["XA15"] == fl["XA20"] == ts("2007-10-11")           # calendar sleeves: live from P0
    assert st.score_start(panel) == ts("2007-11-01")              # S*, the session after D* = 2007-10-31
    cs = st.choice_sets(panel)
    d = ts("2007-10-31")

    def members(sid, when):
        row = cs[sid].loc[when]
        return sorted(row[row].index)

    assert members("XA01", d) == sorted(["SPY", "QQQ", "IWM", "EFA", "EEM", "IEF", "TLT", "LQD", "GLD", "USO", "TIP"])
    assert members("XA02", d) == sorted(f for f in TS_FUNDS if f != "BWX")
    assert members("XA03", d) == sorted(["SPY", "EFA", "EEM", "IEF", "TLT", "LQD", "GLD", "USO", "TIP"])
    assert members("XA05", d) == members("XA09", d) == sorted(["SPY", "EFA", "EEM"])
    assert members("XA08", d) == ["EFA", "SPY"]
    assert members("XA14", d) == sorted(SECTORS)

    def joins(sid):
        frame = cs[sid].loc[d:]
        start = set(members(sid, d))
        return {f: str(frame.index[frame[f].to_numpy()][0].date()) for f in frame.columns if f not in start}

    later = {"DBA": "2008-01-31", "FXY": "2008-02-29", "UUP": "2008-03-31", "HYG": "2008-04-30", "BWX": "2008-10-31"}
    assert joins("XA01") == later and joins("XA03") == later
    assert joins("XA02") == {"BWX": "2007-11-30"}
    assert joins("XA05") == joins("XA09") == joins("XA14") == {}
    assert joins("XA08") == {"IEF": "2008-01-31", "TLT": "2008-01-31", "LQD": "2008-01-31", "EEM": "2008-10-31",
                             "TIP": "2009-06-30", "GLD": "2010-05-28", "USO": "2011-10-31", "DBA": "2012-07-31",
                             "FXY": "2012-08-31", "UUP": "2012-09-28", "HYG": "2012-10-31", "BWX": "2013-04-30"}


def test_s_star_is_set_by_the_latest_first_live_decision():
    # every fund from 2003-06-02 but SPY (1999) and BWX (P0 2004-10-11): XA08 needs a second fund with 66 months of
    # closes, which comes at 2008-12-31 (2003-06-30 + 66 months); XA14's five years come earlier (2008-06-30)
    first = {s: "2003-06-02" for s in FIRST}
    first.update({"SPY": "1999-01-04", "BWX": "2004-10-11"})
    p = synth_panel(start="1999-01-04", end="2010-12-31", first=first, holes={})
    st = make()
    assert st.trading_start(p) == ts("2004-10-11")
    fl = st.first_live(p)
    assert fl["XA08"] == ts("2008-12-31") and fl["XA14"] == ts("2008-06-30") and fl["XA01"] == ts("2004-10-29")
    assert st.score_start(p) == ts("2009-01-02")
    wn, wd = st.weights(p)
    before = p.sessions < ts("2009-01-02")
    assert (wn[before] == 0).all().all() and (wd[before] == 0).all().all()
    assert (wn.loc["2009-01-02"] == 0).all() and wd.loc["2009-01-02"].sum() > 0.3


def test_a_panel_without_a_scored_window_raises():
    p = synth_panel(start="2006-01-03", end="2008-12-31", holes={})
    with pytest.raises(ValueError, match="never gives a target"):
        make().score_start(p)                            # XA08 has no 66 months of history on this panel
    with pytest.raises(ValueError, match="no column"):
        make().score_start(Panel(p.sessions, {k: v.drop(columns=["BWX"]) for k, v in p.fields.items()}, p.aux))


# =====================================================================================================================
# R3 to R5: every sleeve against the slow copy, session by session
# =====================================================================================================================
@pytest.mark.parametrize("sid", ["XA01", "XA02", "XA03", "XA05", "XA08", "XA09", "XA11", "XA14", "XA15", "XA20",
                                 "XA23"])
def test_each_baseline_sleeve_matches_the_card(panel, ref, sid):
    st = make()
    got = st.sleeve_weights(panel)[sid]
    want = ref.sleeve(st, next(s for s in PARAMS["sleeves"] if s["id"] == sid))
    assert_frames(got[0], want[0])
    assert_frames(got[1], want[1])
    assert got[1].to_numpy().sum() > 0                    # the sleeve does hold something on this panel


@pytest.mark.parametrize("sid", ["XA04", "XA06", "XA07", "XA13", "XA16", "XA21", "XA22", "XA24", "XA25"])
def test_each_neighbour_2_sleeve_matches_the_card(panel, ref, sid):
    st = make(**NB[2])
    got = st.sleeve_weights(panel)[sid]
    want = ref.sleeve(st, next(s for s in NB[2]["extra_sleeves"] if s["id"] == sid))
    assert_frames(got[0], want[0])
    assert_frames(got[1], want[1])
    assert got[1].to_numpy().sum() > 0


def test_sleeve_weights_are_fractions_of_the_sleeve(panel):
    for sid, (n, d) in make(**NB[2]).sleeve_weights(panel).items():
        for w in (n, d):
            assert (w.to_numpy() >= 0).all() and (w.sum(axis=1) <= 1 + 1e-12).all(), sid
            assert w.index.equals(panel.sessions)


def test_sleeves_hold_nothing_before_they_are_live(panel):
    st = make()
    sw = st.sleeve_weights(panel)
    for sid in ("XA01", "XA08", "XA14", "XA23"):              # monthly: first held at day[first session after D_s]
        n, d = sw[sid]
        assert (d.loc[:"2007-10-31"] == 0).all().all() and (n.loc[:"2007-11-01"] == 0).all().all()
    for sid in ("XA15", "XA20"):                              # calendar: from P0
        n, d = sw[sid]
        assert (d.loc[:"2007-10-10"] == 0).all().all() and (n.loc[:"2007-10-10"] == 0).all().all()
    assert sw["XA15"][1].loc["2007-11-01"].tolist() == [1 / 3] * 3


def _with(p: Panel, field: str, col: str, values: dict) -> Panel:
    q = p.copy()
    for d, v in values.items():
        q.fields[field].loc[ts(d), col] = v
    return q


def test_timing_strict_for_monthly_sleeves_and_whole_sessions_for_calendar_ones(panel):
    # XA11: the spread read at the session before 2015-05-29 (ME) decides June; force it on, May's decision off
    q = _with(panel, "c", "T10Y3M", {"2015-04-29": -1.0, "2015-04-30": -1.0, "2015-05-28": 1.0, "2015-05-29": -5.0,
                                     "2015-06-29": -1.0})
    n, d = make().sleeve_weights(q)["XA11"]
    assert d.loc["2015-05-01", "IEF"] == 0.0              # May: decided at ME(April) from 04-29 (off)
    assert d.loc["2015-06-01", "IEF"] == 1.0              # June: day of its first session
    assert n.loc["2015-06-01", "IEF"] == 0.0              # that session's night still belongs to May
    assert n.loc["2015-06-02", "IEF"] == 1.0 and d.loc["2015-06-30", "IEF"] == 1.0
    assert n.loc["2015-07-01", "IEF"] == 1.0              # through night[first session of July]
    assert d.loc["2015-07-01", "IEF"] == 0.0              # July: decided at ME(June) from 06-29 (off)
    # XA15: owned from the close of the last session of October to the close of the last session of April
    n, d = make().sleeve_weights(panel)["XA15"]
    assert (d.loc["2015-10-30"] == 0).all() and (n.loc["2015-10-30"] == 0).all()
    assert (d.loc["2015-11-02"] == 1 / 3).all() and (n.loc["2015-11-02"] == 1 / 3).all()
    assert (d.loc["2016-04-29"] == 1 / 3).all() and (n.loc["2016-05-02"] == 0).all() and (d.loc["2016-05-02"] == 0).all()


def test_ts_momentum_needs_x_strictly_above_zero_after_cash(panel):
    # no cash, and IEF's close at ME(2014-11) set equal to its close at ME(2013-11): x = 0 exactly, so T-bills
    q = panel.copy()
    q.aux["RF"] = pd.Series(0.0, index=q.sessions)
    q.fields["c"].loc[ts("2014-11-28"), "IEF"] = q.fields["c"].loc[ts("2013-11-29"), "IEF"]
    d = make().sleeve_weights(q)["XA01"][1]
    row = d.loc["2014-12-01"]
    n = int((row > 0).sum())
    assert row["IEF"] == 0.0 and n >= 1
    assert set(np.round(row[row > 0].to_numpy() * 16, 9)) == {1.0}           # 1/N with N = 16 in the choice set
    # with cash: a fund that rose less than the bill over the year is not held
    p2 = panel.copy()
    a, b = ts("2013-11-29"), ts("2014-11-28")
    cash = Ref(panel).RF(a, b)
    assert cash > 0
    p2.fields["c"].loc[b, "IEF"] = p2.fields["c"].loc[a, "IEF"] * (1 + cash / 2)
    assert make().sleeve_weights(p2)["XA01"][1].loc["2014-12-01", "IEF"] == 0.0


def test_ties_go_to_the_earlier_ticker(panel):
    # XA05: SPY, EFA and EEM with exactly the same 12-1 return: EEM (alphabetically first) takes the whole sleeve
    q = panel.copy()
    a, e = ts("2014-11-28"), ts("2015-10-30")
    for f in ("SPY", "EFA", "EEM"):
        q.fields["c"].loc[a, f] = 50.0
        q.fields["c"].loc[e, f] = 55.0
    d = make().sleeve_weights(q)["XA05"][1].loc["2015-12-01"]
    assert d.to_dict() == {"SPY": 0.0, "EFA": 0.0, "EEM": 1.0}
    # the lowest betas (XA13): equal betas, the earlier ticker counts as lower
    assert stack1._pick(["B", "A", "C"], [0, 1, 2], {0: 1.0, 1: 1.0, 2: 0.5}, 2, highest=False).tolist() == [0, .5, .5]
    assert stack1._pick(["B", "A", "C"], [0, 1, 2], {0: 1.0, 1: 1.0, 2: 0.5}, 1, highest=True).tolist() == [0, 1, 0]
    assert stack1._pick(list("ABCDEFG"), range(7), dict(enumerate(range(7))), "third").tolist() == \
        [0, 0, 0, 0, 1 / 3, 1 / 3, 1 / 3]                                     # ceil(7 / 3) = 3


def test_xa09_reads_dividends_over_raw_closes_and_needs_the_funds_first_session(panel):
    st = make()
    cs = st.choice_sets(panel)["XA09"]
    assert not cs.loc["2004-03-31", "EEM"] and cs.loc["2004-04-30", "EEM"]   # first stored 2003-04-14
    # a large dividend on EFA inside (ME(m-12), ME(m)] makes it the highest yield; one exactly at ME(m-12) does not
    q = _with(panel, "dividend", "EFA", {"2015-01-02": 0.0})
    q.fields["dividend"].loc[ts("2014-12-01"):ts("2015-11-30"), ["SPY", "EFA", "EEM"]] = 0.0
    q.fields["dividend"].loc[ts("2014-11-28"), "SPY"] = 50.0                   # = ME(m-12): outside the 12 months
    q.fields["dividend"].loc[ts("2015-11-30"), "EFA"] = 0.5                    # = ME(m): inside
    d = st.sleeve_weights(q)["XA09"][1].loc["2015-12-01"]
    assert d.to_dict() == {"SPY": 0.0, "EFA": 1.0, "EEM": 0.0}
    # the yield divides by the raw close, not the adjusted one
    q.fields["dividend"].loc[ts("2015-11-30"), ["SPY", "EEM"]] = 0.5
    raw = q.fields["raw_c"]
    raw.loc[ts("2015-11-30"), "SPY"] = 10.0                                   # SPY's raw close is the smallest
    raw.loc[ts("2015-11-30"), ["EFA", "EEM"]] = 20.0
    q.fields["c"].loc[ts("2015-11-30"), ["SPY", "EFA"]] = 100.0               # on adjusted closes EEM would win
    q.fields["c"].loc[ts("2015-11-30"), "EEM"] = 5.0
    assert st.sleeve_weights(q)["XA09"][1].loc["2015-12-01"].to_dict() == {"SPY": 1.0, "EFA": 0.0, "EEM": 0.0}


def test_xa08_averages_from_me_m66_to_me_m54_both_ends_and_nothing_else(panel):
    # decision 2015-11-30: ME(m-66) = 2010-05-28, ME(m-54) = 2011-05-31. A huge close on a session inside the stretch
    # makes a fund's 4.5-to-5.5-year average, and so its v, the highest; one just outside changes nothing.
    st = make()
    base = st.sleeve_weights(panel)["XA08"][1].loc["2015-12-01"]
    out = base[base == 0].index[0]                         # a fund the card's rule does not hold that month
    for day, inside in (("2010-05-27", False), ("2010-05-28", True), ("2011-05-31", True), ("2011-06-01", False)):
        q = _with(panel, "c", out, {day: 1e7})
        got = st.sleeve_weights(q)["XA08"][1].loc["2015-12-01"]
        assert (got[out] > 0) == inside, day
        assert got.round(12).equals(base.round(12)) != inside, day


def test_ranking_sleeves_need_two_funds_every_month(panel):
    # EFA and EEM without a close at ME(2015-11): XA05's choice set is SPY alone, so December is in T-bills
    q = _with(panel, "c", "EFA", {"2015-11-30": float("nan")})
    q.fields["c"].loc[ts("2015-11-30"), "EEM"] = float("nan")
    sw = make().sleeve_weights(q)
    assert sw["XA05"][1].loc["2015-12-01"].sum() == 0.0 and sw["XA05"][1].loc["2015-11-30"].sum() == 1.0
    assert sw["XA09"][1].loc["2015-12-01"].sum() == 0.0
    assert sw["XA01"][1].loc["2015-12-01", "SPY"] in (0.0, 1 / 14)   # ts momentum: one fund is enough (N = 14)


def test_xa22_compares_with_the_median_of_the_252_sessions_before_me(panel):
    st = make(**NB[2])
    b = panel.sessions.get_loc(ts("2015-11-30"))
    for v_me, on in ((16.0, 1.0), (15.0, 0.0)):            # the median is 15: strictly above it, or equal
        q = panel.copy()
        vix = q.aux["VIX"].copy()
        vix.iloc[b - 252] = 5.0
        vix.iloc[b - 251:b - 126] = 10.0
        vix.iloc[b - 126:b] = 20.0
        vix.iloc[b] = v_me
        q.aux["VIX"] = vix
        assert st.sleeve_weights(q)["XA22"][1].loc["2015-12-01", "SPY"] == on


def test_xa23_strictly_below_the_mean_and_an_equal_rate_means_t_bills(panel):
    q = panel.copy()
    q.aux["RF"] = pd.Series(0.05, index=q.sessions)                          # equal at every month-end
    d = make().sleeve_weights(q)["XA23"][1]
    assert (d.loc["2008-01-01":, "SPY"] == 0).all()
    q.aux["RF"] = pd.Series(np.where(q.sessions >= ts("2012-06-29"), 0.049, 0.05), index=q.sessions)
    d = make().sleeve_weights(q)["XA23"][1]
    assert d.loc["2012-07-02", "SPY"] == 1.0 and d.loc["2012-06-29", "SPY"] == 0.0


def test_xa20_is_h023s_rule_and_xa21_skips_the_sandy_closures(panel):
    n, d = make().sleeve_weights(panel)["XA20"]
    h = slate2.FomcCycle(symbol="SPY").weights(panel)[1]["SPY"]
    live = panel.sessions >= ts("2007-10-11")
    assert (d["SPY"].to_numpy() == np.where(live, h.to_numpy(), 0)).all() and (n["SPY"] == d["SPY"]).all()
    n, d = make(**NB[2]).sleeve_weights(panel)["XA21"]
    assert d.loc["2012-10-26"].sum() == 0                                     # before Sandy: not a holiday
    assert d.loc["2012-11-21"].tolist() == [0.25] * 4 and n.loc["2012-11-21"].tolist() == [0.25] * 4
    assert d.loc["2018-12-04"].sum() == 1.0                                   # before the 2018-12-05 closure
    assert d.loc["2012-11-20"].sum() == 0


def test_xa06_tilts_a_sixth_and_scales_to_the_equal_mix_risk(panel, ref):
    st = make(**NB[2])
    d = st.sleeve_weights(panel)["XA06"][1]
    row = d.loc["2016-03-01"].to_numpy()
    assert 0 < row.sum() <= 1 + 1e-12
    big, mid, small = sorted(row, reverse=True)
    assert big / mid == pytest.approx((1 / 2) / (1 / 3)) and small / mid == pytest.approx((1 / 6) / (1 / 3))


# =====================================================================================================================
# R7: targets, the band, the cap, and the worked example
# =====================================================================================================================
def test_r7_worked_example():
    s = 0.10413403                                        # XA01's share, about 10.413%
    seq = [s / 15, s / 15, s / 16, s / 16, 0.0, 0.0]      # day[S*], night, day, night, day, night ...
    td = np.array([[seq[0]], [seq[2]], [seq[4]]])
    tn = np.array([[0.5], [seq[1]], [seq[3]]])            # night[S*] is never held, whatever its target
    hn, hd = hold_weights(tn, td, 0, 0.0025)
    assert hn[0, 0] == 0.0 and hd[0, 0] == pytest.approx(0.006942, abs=1e-6)   # bought at 0.694%
    assert hd[1, 0] == hd[0, 0] and hn[1, 0] == hd[0, 0]                       # 0.651%: a 0.043% change, skipped
    assert hd[2, 0] == 0.0                                                     # dropped: 0.694% >= the band, sold


def test_r7_band_edges_and_carried_changes():
    hn, hd = hold_weights(np.zeros((3, 2)), np.array([[0.0025, 0.0024], [0.0025, 0.0024], [0.0, 0.0049]]), 0, 0.0025)
    assert hd[0].tolist() == [0.0025, 0.0]                # exactly the band trades; just under does not
    assert hn[1].tolist() == [0.0, 0.0]                   # a night target of 0 moves 0.0025 -> 0: traded
    assert hd[1].tolist() == [0.0025, 0.0] and hd[2].tolist() == [0.0, 0.0049]
    # small changes add up until they reach the band, then trade in full (0.1025 - 0.10 is 0.0025 up to float error)
    t = np.array([[0.10], [0.101], [0.102], [0.1025]])
    hn, hd = hold_weights(t, t, 0, 0.0025)
    assert hd[:, 0].tolist() == [0.10, 0.10, 0.10, 0.1025]
    # nothing before s0
    hn, hd = hold_weights(np.ones((4, 1)) * 0.3, np.ones((4, 1)) * 0.3, 2, 0.0025)
    assert hn[:, 0].tolist() == [0, 0, 0, 0.3] and hd[:, 0].tolist() == [0, 0, 0.3, 0.3]


def test_r7_cap_trades_skipped_reductions_only_when_the_book_would_pass_100():
    tn = np.array([[0.0, 0.0, 0.0], [0.60, 0.39, 0.0]])     # night[1] keeps day[0]'s target
    td = np.array([[0.60, 0.39, 0.0], [0.599, 0.401, 0.0]])
    hn, hd = hold_weights(tn, td, 0, 0.0025)
    assert hd[0].tolist() == [0.60, 0.39, 0.0] and hn[1].tolist() == [0.60, 0.39, 0.0]
    # day 2: A 0.60 -> 0.599 is skipped (0.1%); B 0.39 -> 0.401 trades (1.1%); 0.60 + 0.401 > 1, so A is cut to 0.599
    assert hd[1].tolist() == [0.599, 0.401, 0.0]
    td2 = np.array([[0.50, 0.30, 0.0], [0.499, 0.311, 0.0]])
    _, hd2 = hold_weights(np.array([[0.0, 0.0, 0.0], [0.50, 0.30, 0.0]]), td2, 0, 0.0025)
    assert hd2[1].tolist() == [0.50, 0.311, 0.0]          # 0.811: no cap, the skipped reduction is carried


def test_targets_are_shares_times_sleeves_and_weights_are_the_band_of_the_targets(panel):
    for nb in (None, 1, 2, 3, 4):
        st = make(**(NB[nb] if nb else {}))
        sw = st.sleeve_weights(panel)
        tn, td = st.targets(panel)
        assert list(td.columns) == st.symbols and (td["T10Y3M"] == 0).all()
        want = pd.DataFrame(0.0, index=panel.sessions, columns=st.symbols)
        for sid, (n, d) in sw.items():
            want[d.columns] += st.shares[sid] * d
        np.testing.assert_allclose(td.to_numpy(), want.to_numpy(), atol=1e-14)
        assert (td.sum(axis=1) <= 1 + 1e-12).all() and (tn.sum(axis=1) <= 1 + 1e-12).all()
        wn, wd = st.weights(panel)
        s0 = panel.sessions.get_loc(st.score_start(panel))
        mask = panel.sessions.month != np.roll(panel.sessions.month, 1) if nb == 3 else None
        hn, hd = hold_weights(tn.to_numpy(), td.to_numpy(), s0, PARAMS["band"], mask)
        assert np.array_equal(wn.to_numpy(), hn) and np.array_equal(wd.to_numpy(), hd)
        assert (wd.sum(axis=1) <= 1 + 1e-12).all() and (wd.to_numpy() >= 0).all()
        assert (wd.iloc[:s0] == 0).all().all() and (wn.iloc[:s0 + 1] == 0).all().all()
        assert np.abs(wd.iloc[s0:].to_numpy() - td.iloc[s0:].to_numpy()).max() < 0.0025 + 1e-12


# =====================================================================================================================
# The neighbours
# =====================================================================================================================
def test_neighbour_3_rebalances_only_at_the_first_open_of_each_month(panel):
    st = make(**NB[3])
    wn, wd = st.weights(panel)
    first = (cal.month_positions(panel.sessions)["from_start"] == 1).to_numpy()
    W = np.empty((2 * len(panel.sessions), wd.shape[1]))
    W[0::2], W[1::2] = wn.to_numpy(), wd.to_numpy()
    changed = np.flatnonzero(np.abs(np.diff(W, axis=0)).sum(axis=1) > 0) + 1
    assert len(changed) > 100 and all(g % 2 == 1 and first[g // 2] for g in changed)   # only day[first session]
    sw = st.sleeve_weights(panel)
    n, d = sw["XA20"]                                      # SPY for the whole month if its first session is held
    own = make().sleeve_weights(panel)["XA20"][1]["SPY"]
    for m in pd.period_range("2008-01", "2021-12", freq="M"):
        days = d["SPY"][panel.sessions.to_period("M") == m]
        assert (days == own.loc[days.index[0]]).all()
    n, d = sw["XA15"]                                      # from the first open of November to the first open of May
    assert d.loc["2015-11-02", "SPY"] == 1 / 3 and n.loc["2015-11-02", "SPY"] == 0.0
    assert n.loc["2016-05-02", "SPY"] == 1 / 3 and d.loc["2016-05-02", "SPY"] == 0.0
    base, mon = make().sleeve_weights(panel), sw            # the monthly sleeves do not change
    for sid in ("XA01", "XA08", "XA11", "XA23"):
        assert_frames(mon[sid][1].loc["2007-11-01":], base[sid][1].loc["2007-11-01":])
        assert_frames(mon[sid][0].loc["2007-11-01":], base[sid][0].loc["2007-11-01":])


def test_every_neighbour_has_the_baselines_s_star_on_the_stored_first_dates(panel):
    want = make().score_start(panel)
    for nb in NB.values():
        st = make(**nb)
        assert st.score_start(panel) >= ts("2007-05-01")
    for k in (1, 2, 3):
        assert make(**NB[k]).score_start(panel) == want
    # without the six funds, P0 would be HYG's first session and the rule's own S* 2007-05-01; the runner scores
    # neighbour 4 on the baseline's window and it holds nothing before the baseline's S* (choice 21)
    four = make(**NB[4])
    assert four.trading_start(panel) == ts("2007-04-11") and four.score_start(panel) == ts("2007-05-01")
    wn, wd = four.weights(panel, start=want)
    assert (wd.loc[:"2007-10-31"] == 0).all().all() and (wn.loc[:"2007-11-01"] == 0).all().all()
    tn, td = four.targets(panel)
    assert np.allclose(wd.loc["2007-11-01"].to_numpy(), np.where(td.loc["2007-11-01"] >= 0.0025, td.loc["2007-11-01"], 0))


# =====================================================================================================================
# The look-ahead test, through the runner's history hook
# =====================================================================================================================
def _view(st, p, start):
    s = ts(start)
    return runner.HistoryView(st, p.truncate(s - pd.Timedelta(days=1)), hold_from=st.score_start(p)), \
        p.window(s, p.sessions[-1])


def test_the_stack_passes_the_scramble_test_on_its_window(panel):
    st = make()
    view, window = _view(st, panel, st.score_start(panel))
    out = leak.check(view, window, n_dates=6)
    assert out["ok"] and out["strict"], out["failures"]
    three = make(**NB[3])
    view, window = _view(three, panel, three.score_start(panel))
    assert leak.check(view, window, n_dates=4)["ok"]


def test_the_hook_scrambles_only_the_window_and_still_exposes_a_stack_that_peeks(panel, monkeypatch):
    st = make()
    view, window = _view(st, panel, st.score_start(panel))
    pos = window.sessions.get_loc(ts("2016-03-01"))         # the session after a month-end decision
    rng = np.random.default_rng(0)
    w0 = view.weights(window)[1]
    for blank in (False, True):
        p1 = leak._scramble(window, pos, strict_night=False, rng=rng, blank=blank)
        assert np.array_equal(view.weights(p1)[1].iloc[:pos + 1].to_numpy(), w0.iloc[:pos + 1].to_numpy())
    real = stack1._decide

    def peek(d, s, j, av, cache):                          # XA01 reads the close of the session AFTER ME(m)
        if s.rule == "ts_momentum" and d.me[j] + 1 < d.T:
            a, b = d.me[j - s.spec["months"]], d.me[j] + 1
            w = np.zeros(len(s.funds))
            for i in np.flatnonzero(av):
                if d.R(s.funds[i], a, b) - d.RF(a, b) > 0:
                    w[i] = 1.0 / len(np.flatnonzero(av))
            return w
        return real(d, s, j, av, cache)

    monkeypatch.setattr(stack1, "_decide", peek)
    w0 = view.weights(window)[1]
    p1 = leak._scramble(window, pos, strict_night=False, rng=rng, blank=True)
    assert not np.array_equal(view.weights(p1)[1].iloc[:pos + 1].to_numpy(), w0.iloc[:pos + 1].to_numpy())


# =====================================================================================================================
# The runner's hook: v1 cards unchanged; a history-reading strategy scored on its window
# =====================================================================================================================
class ToyHistory(Strategy):
    """Holds AAA on days after a close above the close `lookback` sessions earlier, from its S* (`from`) on: a rule
    that needs history from before its first scored session."""
    name = "toy_history"
    reads_history = True
    defaults = {"symbol": "AAA", "lookback": 400, "from": "2006-01-03"}

    @property
    def symbols(self):
        return [self.params["symbol"]]

    def score_start(self, panel):
        return panel.sessions[panel.sessions.searchsorted(ts(self.params["from"]))]

    def weights(self, panel, start=None):
        c = panel.fields["c"][self.params["symbol"]]
        sig = (c > c.shift(int(self.params["lookback"]))).astype(float)
        s = self.score_start(panel) if start is None else max(self.score_start(panel), ts(start))
        day, night = sig.shift(1).fillna(0.0), sig.shift(2).fillna(0.0)
        day[panel.sessions < s] = 0.0
        night[panel.sessions <= s] = 0.0
        wn, wd = self._zeros(panel)
        wn[self.params["symbol"]], wd[self.params["symbol"]] = night.to_numpy(), day.to_numpy()
        return wn, wd


@pytest.fixture()
def toy(monkeypatch):
    full = random_panel(start="2000-01-03", end="2023-06-30", symbols=("AAA", "BBB"), seed=4)
    full.fields["dividend"] = pd.DataFrame(0.0, index=full.sessions, columns=["AAA", "BBB"])
    calls = []

    def fake_build(symbols, start=None, end=None):
        calls.append(sorted(symbols))
        return full.copy()

    monkeypatch.setattr(runner, "build_panel", fake_build)
    monkeypatch.setitem(inc.REGISTRY, "toy_history", ToyHistory)
    return full, calls


def test_v1_strategies_take_the_old_path_unchanged(toy):
    full, _ = toy
    st = inc.make("monthly_trend", {"symbol": "AAA"})
    got, p = runner.scored_panel(st, ["BBB"], "2021-12-31", hold_from="2010-01-04", score_from="2015-01-02")
    assert got is st
    want = runner.panel_for(st, ["BBB"], "2021-12-31")
    assert p.sessions.equals(want.sessions) and p.sessions[0] == full.sessions[0]
    base = inc.make("monthly_trend", {"symbol": "AAA"})
    s2, p2 = runner.neighbour_panel(base, p, inc.make("monthly_trend", {"symbol": "BBB"}), ["BBB"], "2021-12-31")
    assert not isinstance(s2, runner.HistoryView) and p2.sessions.equals(want.sessions)


def test_a_history_reading_strategy_is_scored_on_its_window(toy):
    full, calls = toy
    st = ToyHistory()
    view, window = runner.scored_panel(st, ["BBB"], "2021-12-31")
    assert calls[-1] == ["AAA", "BBB"]                     # its symbols and the benchmarks, from the first row
    assert isinstance(view, runner.HistoryView) and view.hold_from == ts("2006-01-03")
    assert window.sessions[0] == ts("2006-01-03") and window.sessions[-1] == ts("2021-12-31")
    assert view.history.sessions[0] == full.sessions[0] and view.history.sessions[-1] < ts("2006-01-03")
    assert view.symbols == ["AAA"] and view.name == "toy_history" and view.params == st.params
    wn, wd = view.weights(window)
    fn, fd = st.weights(full.truncate("2021-12-31"))
    assert wd.index.equals(window.sessions) and np.array_equal(wd.to_numpy(), fd.loc[window.sessions].to_numpy())
    assert wd.to_numpy().sum() > 100                       # the signal is defined from the window's first day
    assert leak.check(view, window)["ok"]
    ev, res = runner.evaluate(view, window, ["BBB"], "shift", CostModel(), full=False)
    assert res.sessions[0] == ts("2006-01-03") and ev["metrics"]["first"] == "2006-01-03"


def test_a_peeking_history_strategy_fails_the_scramble_test(toy):
    class Peek(ToyHistory):
        def weights(self, panel, start=None):
            wn, wd = super().weights(panel, start)
            c = panel.fields["c"]["AAA"]
            wd["AAA"] = (c > c.shift(1)).astype(float).to_numpy()        # today's close decides today's day
            return wn, wd

    view, window = runner.scored_panel(Peek(), ["BBB"], "2021-12-31")
    assert not leak.check(view, window)["ok"]


def test_neighbours_of_a_history_reading_card_are_scored_on_the_baselines_window(toy):
    base, window = runner.scored_panel(ToyHistory(), ["BBB"], "2021-12-31")
    early = ToyHistory(**{"from": "2004-01-02", "lookback": 300})        # its own S* is earlier
    s2, p2 = runner.neighbour_panel(base, window, early, ["BBB"], "2021-12-31")
    assert p2.sessions.equals(window.sessions) and s2.hold_from == base.hold_from
    wn, wd = s2.weights(p2)
    assert wn.iloc[0, 0] == 0 and np.array_equal(
        wd.to_numpy(), early.weights(runner.build_panel([]).truncate("2021-12-31"), start=base.hold_from)[1]
        .loc[window.sessions].to_numpy())
    late = ToyHistory(**{"from": "2008-01-02"})                          # its own S* is later: holds from it,
    s3, p3 = runner.neighbour_panel(base, window, late, ["BBB"], "2021-12-31")       # scored on the same window
    assert p3.sessions.equals(window.sessions) and s3.hold_from == ts("2008-01-02")
    assert (s3.weights(p3)[1].loc[:"2008-01-01"] == 0).all().all()


def test_the_lockbox_window_starts_2022_and_continues_the_held_path(toy):
    full, _ = toy
    st = ToyHistory()
    view, window = runner.scored_panel(st, ["BBB"], None, score_from=config.LOCKBOX_START)
    assert window.sessions[0] == ts("2022-01-03") and window.sessions[-1] == full.sessions[-1]
    assert view.hold_from == ts("2006-01-03") and view.history.sessions[-1] == ts("2021-12-31")
    wn, wd = view.weights(window)
    fn, fd = st.weights(full)
    assert np.array_equal(wd.to_numpy(), fd.loc[window.sessions].to_numpy())
    assert np.array_equal(wn.to_numpy(), fn.loc[window.sessions].to_numpy())


@pytest.fixture()
def sandbox(tmp_path, monkeypatch, toy):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "lab.db")
    monkeypatch.setattr(config, "RESEARCH", tmp_path / "research")
    card_file = tmp_path / "T042.md"
    card_file.write_text("---\nid: T042\n---\nhistory card for tests\n")
    meta = {"id": "T042", "title": "toy history", "family": "test_history", "status": "CARD", "novelty": "none",
            "strategy": "toy_history", "params": {"lookback": 400, "from": "2006-01-03"}, "null": "shift",
            "t_hurdle": 3.0, "benchmarks": ["BBB"], "post_publication_from": "2017-01-01",
            "neighbors": [{"label": "earlier start", "params": {"from": "2004-01-02"}},
                          {"label": "shorter lookback", "params": {"lookback": 300}}]}
    card = cards.Card(card_file, meta, "body")
    monkeypatch.setattr(cards, "find", lambda hyp_id: card)
    monkeypatch.setattr(cards, "is_committed", lambda path: True)
    # a made-up card for other rules: loop v2's refusal of new cards is tested in test_budget_build.py
    monkeypatch.setattr(runner, "check_budget", lambda card, rerun=False: None)
    monkeypatch.setattr(runner, "N_TWINS_SHIFT", 100)
    monkeypatch.setattr(runner.store, "dataset_fingerprint", lambda names: "synthetic")
    monkeypatch.setattr(Path, "relative_to", lambda self, other: self, raising=False)
    seen = []
    real = runner.evaluate

    def spy(strategy, panel, *a, **k):
        seen.append((strategy, panel.sessions[0], panel.sessions[-1]))
        return real(strategy, panel, *a, **k)

    monkeypatch.setattr(runner, "evaluate", spy)
    return seen


def test_run_prelock_and_lockbox_score_a_history_card_on_its_window(sandbox):
    rep = runner.run_prelock("T042")
    assert rep["data"]["first"] == "2006-01-03" and rep["data"]["last"] == "2021-12-31"
    assert rep["evidence"]["metrics"]["first"] == "2006-01-03" and rep["evidence"]["leak"]["ok"]
    assert [(str(a.date()), str(b.date())) for _, a, b in sandbox] == [("2006-01-03", "2021-12-31")] * 3
    assert all(isinstance(s, runner.HistoryView) and s.hold_from == ts("2006-01-03") for s, _, _ in sandbox)
    con = ledger.connect()
    assert ledger.count_trials(con, "test_history") == 3
    ledger.set_status(con, "T042", "PASSED_PRE_LOCKBOX", "forced, to test the lockbox path")
    out = runner.run_lockbox("T042")
    # one continuous run from S*, sliced at the lockbox, as for every card (the build review's NOTE 2)
    assert out["data"]["first"] == "2022-01-03" and out["evidence"]["full_history"]["first"] == "2006-01-03"
    con.close()


# =====================================================================================================================
# Costs (R8)
# =====================================================================================================================
def test_the_six_added_funds_cost_10_bp_and_every_other_symbol_is_unchanged():
    c = CostModel()
    for f in SIX:
        assert c.side_cost(f) == 0.001 and c.scaled(2).side_cost(f) == 0.002
    assert ADDED_FUND_BPS == {f: 10.0 for f in SIX}
    for f in ["SPY", "QQQ", "IEF", "XLK", "SHY", "DIA", "T10Y3M", "PUTMODEL_ATM"]:
        assert c.side_cost(f) == pytest.approx(1.5e-4, abs=1e-18) and c.scaled(2).side_cost(f) == pytest.approx(3e-4)
    assert CostModel(0.0, 0.0, {}).side_cost("USO") == 0.0
    assert c.per_symbol_bps is not CostModel().per_symbol_bps          # each model has its own table
    p = random_panel(start="2015-01-02", end="2015-12-31", symbols=("USO", "SPY"))
    assert np.allclose(runner.benchmark_excess(p, ["USO"])[:, 0],
                       run_backtest(*(2 * [pd.DataFrame({"USO": 1.0}, index=p.sessions)]), p,
                                    CostModel(0.0, 0.0, {})).daily_excess.to_numpy())
    w = pd.DataFrame({"USO": 1.0, "SPY": 0.0}, index=p.sessions)
    assert run_backtest(w, w, p).cost[1] == pytest.approx(0.001)        # the entry at the first open


def test_the_strategy_checks_its_cost_against_the_engine(monkeypatch):
    from qlab.backtest import engine
    make()
    monkeypatch.setitem(engine.ADDED_FUND_BPS, "USO", 12.0)   # the engine's convention moves; the card's does not
    assert CostModel().side_cost("USO") == 0.0012
    with pytest.raises(ValueError, match="convention"):
        make()
    make(added_funds=[])                                   # neighbour 4 adds no fund: nothing to compare


# =====================================================================================================================
# XA09's scale check (R5)
# =====================================================================================================================
def _frame(close, div, split, index):
    return pd.DataFrame({"close": close, "dividend": div, "split": split}, index=index)


def test_xa09_scale_check():
    idx = cal.sessions("2004-01-02", "2007-12-31")
    T = len(idx)
    close = np.full(T, 30.0)
    div = np.zeros(T)
    div[::60] = 0.15                                       # the same scale throughout: 2% a year
    split = np.zeros(T)
    k = idx.get_loc(ts("2005-06-09"))
    split[k] = 3.0
    good = stack1.xa09_scale_check({"EFA": _frame(close, div, split, idx)})
    assert good["ok"] and good["splits"][0]["split"] == "2005-06-09" and good["splits"][0]["ratio"] == 3.0
    assert 0.6 < good["splits"][0]["jump_local"] < 1.7 and 0.6 < good["splits"][0]["jump_year"] < 1.7
    raw_close = close.copy()
    raw_close[:k] *= 3.0                                   # closes not split-adjusted: the yield jumps x3 at the split
    assert not stack1.xa09_scale_check({"EFA": _frame(raw_close, div, split, idx)})["ok"]
    raw_div = div.copy()
    raw_div[:k] *= 3.0                                     # dividends not split-adjusted: the yield falls /3 in a year
    bad = stack1.xa09_scale_check({"EFA": _frame(close, raw_div, split, idx)})
    assert not bad["ok"] and bad["splits"][0]["jump_year"] < 0.5
    late = stack1.xa09_scale_check({"EFA": _frame(close, div, split, idx)}, until="2004-12-31")
    assert late["ok"] and late["splits"] == []             # only splits before `until` are read


# =====================================================================================================================
# The stack noise test (RULES-V2, item 9)
# =====================================================================================================================
def test_chance_stacks_keep_everything_but_the_timing(panel):
    # The stack noise test's chance stacks (RULES-V2 item 9; the build review's SHOULD FIX 1, option a, 2026-12-12):
    # each monthly sleeve holds the card's own decisions, rolled in time by k month-ends, k drawn from
    # default_rng([seed, position]).integers(24, n - 24 + 1). The calendar sleeves are the next test's.
    base = make()
    st = base.chance_stack(123)
    assert st.symbols == base.symbols and st.shares == base.shares and st.params == base.params
    assert st.score_start(panel) == base.score_start(panel) and st.first_live(panel) == base.first_live(panel)
    d = base._data(panel)
    plans, p0 = base._plans(d), base._p0(d)
    card = dict(zip([s.id for s in base.sleeves], base._sleeve_arrays(d, plans, p0)))
    got = dict(zip([s.id for s in st.sleeves], st._sleeve_arrays(d, plans, p0)))
    decided = d.me >= p0
    n = int(decided.sum())
    rows = d.me[decided][:-1] + 1          # day[first session of m+1] holds the decision at ME(m); the last is unseen
    for pos, s in enumerate(base.sleeves):
        if s.kind != "monthly":
            continue
        k = int(np.random.default_rng([123, pos]).integers(stack1.CHANCE_MONTHS_MIN, n - stack1.CHANCE_MONTHS_MIN + 1))
        B, C = card[s.id][1][rows], got[s.id][1][rows]
        for j in range(n - 1):
            src = (j - k) % n
            if src == n - 1:
                continue                   # the decision at the panel's last month-end is held after the panel
            assert np.array_equal(C[j], B[src]), (s.id, j, k)
        # so the sleeve is invested as much of the time as the card's (up to the two rows not compared)
        assert abs(C.sum(axis=1).mean() - B.sum(axis=1).mean()) <= 2.0 / (n - 1), s.id
        assert not np.array_equal(C, B) or np.ptp(B, axis=0).max() == 0, s.id   # moved, unless it never changes
    # the same seed repeats exactly; another seed moves something else
    again = base.chance_stack(123).sleeve_weights(panel)
    a = st.sleeve_weights(panel)
    assert all(np.array_equal(again[x][1].to_numpy(), a[x][1].to_numpy()) for x in a)
    other = base.chance_stack(124).sleeve_weights(panel)
    assert any(not np.array_equal(other[x][1].to_numpy(), a[x][1].to_numpy()) for x in a)


def test_shift_decisions_rolls_only_the_decided_month_ends_by_24_or_more_each_way():
    dec = np.arange(200, dtype=float).reshape(100, 2)
    decided = np.r_[np.zeros(30, bool), np.ones(70, bool)]             # 70 month-ends from P0: k in 24..46
    seen = set()
    for seed in range(300):
        out = stack1.shift_decisions(dec, decided, np.random.default_rng(seed), "XA99")
        assert np.array_equal(out[:30], dec[:30])                       # before P0: untouched
        k = int(np.flatnonzero(out[30:, 0] == dec[30, 0])[0])           # where the first decided row went
        assert np.array_equal(out[30:], np.roll(dec[30:], k, axis=0))
        seen.add(k)
    assert min(seen) == 24 and max(seen) == 46
    with pytest.raises(ValueError, match="too few"):
        stack1.shift_decisions(dec[:78], decided[:78], np.random.default_rng(0), "XA99")   # 48 month-ends


def test_chance_calendar_sleeves_are_the_card_pattern_shifted_whole_sessions(panel):
    base = make()
    for seed in (1, 2, 3):
        st = base.chance_stack(seed)
        for sid, f in (("XA15", "SPY"), ("XA20", "SPY")):
            got = st.sleeve_weights(panel)[sid][1][f]
            pos = [p for p, s in enumerate(base.sleeves) if s.id == sid][0]
            k = int(np.random.default_rng([seed, pos]).integers(1, 253))
            card = stack1._calendar_full(base.sleeves[pos])
            full = slate2._all_sessions()
            want = pd.Series(np.roll(card, k), index=full).reindex(panel.sessions).to_numpy() & \
                (panel.sessions >= ts("2007-10-11"))
            w = 1 / 3 if sid == "XA15" else 1.0
            assert np.array_equal(got.to_numpy() > 0, want) and set(got[got > 0]) == {w}
            assert 1 <= k <= 252


def test_no_chance_version_for_neighbour_2s_rules():
    with pytest.raises(ValueError, match="no chance version"):
        make(**NB[2]).chance_stack(1)


def _v2(monkeypatch):
    """The v2 gate function, recording the gate set asked for: rules-v2's own once this branch sits on it, the v1
    gates (same ev, same gate codes) before that."""
    seen = []
    try:
        real = stack_noise.v2_gates()

        def v2(ev, t_hurdle, gates_version="v1"):
            seen.append(gates_version)
            return real(ev, t_hurdle, gates_version=gates_version)
    except runner.PipelineError:
        def v2(ev, t_hurdle, gates_version="v1"):
            seen.append(gates_version)
            return gates.pre_lockbox(ev, t_hurdle)

    monkeypatch.setattr(stack_noise, "v2_gates", lambda: v2)
    return seen


def test_the_noise_test_refuses_gates_without_v2(monkeypatch, tmp_path):
    monkeypatch.delattr(gates, "pre_lockbox_funds", raising=False)        # a gates module from before rules v2
    monkeypatch.setattr(gates, "pre_lockbox", lambda ev, t_hurdle: [])
    with pytest.raises(runner.PipelineError, match="gates_version"):
        stack_noise.run(n=2, out_dir=tmp_path, record=False, verbose=False)
    assert not list(tmp_path.iterdir())


def test_the_noise_test_settings_are_fixed():
    s = stack_noise.settings(5)
    assert s == stack_noise.settings(200)[:5] and [x["i"] for x in s] == list(range(5))
    rng = np.random.default_rng(0)
    assert [x["seed"] for x in s] == [int(rng.integers(0, 10 ** 9)) for _ in range(5)]
    assert stack_noise.report_name(200) == "noise_test_stacks_v2" and stack_noise.report_name(3) == "noise_test_stacks_v2_n3"
    assert stack_noise.READ == ("G1", "G2", "G3", "G4", "G5") and stack_noise.REPORTED == ("G8",)
    assert stack_noise.LIMIT == 0.05 and stack_noise.HYP_ID == "NOISE-STACKS-V2"


@pytest.fixture()
def noise_sandbox(panel, monkeypatch, tmp_path):
    seen = _v2(monkeypatch)
    monkeypatch.setattr(cards, "code_sha", lambda: "abc1234")
    monkeypatch.setattr(stack_noise, "card_setup", lambda card_id=stack1.CARD_ID: (dict(PARAMS), ["SPY", "IEF"], 3.0))
    monkeypatch.setattr(stack_noise.store, "dataset_fingerprint", lambda names: "fp-synthetic")
    monkeypatch.setattr(runner, "N_TWINS_SHIFT", 40)
    built = []

    def fake_scored(strategy, benchmarks, end, hold_from=None, score_from=None):
        built.append((strategy.name, tuple(benchmarks), end))
        p = panel.truncate(end)
        s = strategy.score_start(p)
        return runner.HistoryView(strategy, p.truncate(s - pd.Timedelta(days=1)), hold_from=s), p.window(s, end)

    monkeypatch.setattr(runner, "scored_panel", fake_scored)
    db = tmp_path / "lab.db"
    monkeypatch.setattr(config, "DB_PATH", db)
    con = ledger.connect()
    ledger.record_trial(con, hyp_id="X", family="f", kind="baseline", label="b", strategy="s", params={},
                        data_until="2021-12-31", data_fingerprint="x", code_sha="x", card_sha="x", metrics={})
    con.close()
    return seen, built, tmp_path


def test_the_noise_test_scores_no_edge_stacks_and_records_one_verdict(noise_sandbox, monkeypatch):
    seen, built, tmp = noise_sandbox
    monkeypatch.setattr(stack_noise, "N_STACKS", 3)        # the official name, in miniature
    out = stack_noise.run(n=3, out_dir=tmp / "reports", verbose=False)
    assert out["official"] and out["n"] == 3 and out["name"] == "noise_test_stacks_v2"
    assert set(seen) == {"v2"} and len(seen) == 3 and built == [("cross_asset_stack", ("SPY", "IEF"), "2021-12-31")]
    for row in out["rows"]:
        assert row["first"] == "2007-11-01" and row["last"] == "2021-12-31"
        assert set(row["gates"]) == {"G1", "G2", "G3", "G4", "G5", "G8"}
        assert row["gates"]["G8"] == (row["alpha_annual"] > 0 and row["alpha_t"] >= gates.ALPHA_T)   # as v1 judges it
        assert row["passed_all"] == all(row["gates"][g] for g in ("G1", "G2", "G3", "G4", "G5"))
    assert out["passed_all"] == sum(r["passed_all"] for r in out["rows"])
    assert out["ok"] == (out["false_pass_rate"] <= 0.05) and out["window"]["first"] == "2007-11-01"
    rep = json.loads((tmp / "reports" / "noise_test_stacks_v2.json").read_text())
    assert rep["passed_all"] == out["passed_all"] and len(rep["rows"]) == 3
    assert "The stack noise test" in (tmp / "reports" / "noise_test_stacks_v2.md").read_text()
    con = sqlite3.connect(config.DB_PATH)
    rows = con.execute("SELECT hyp_id, stage, verdict, gates FROM verdicts").fetchall()
    trials = con.execute("SELECT COUNT(*) FROM trials").fetchone()[0]
    assert len(rows) == 1 and rows[0][:2] == ("NOISE-STACKS-V2", "noise_test") and trials == 1
    assert rows[0][2] == ("PASS" if out["ok"] else "FAIL") and json.loads(rows[0][3])[0]["passed_all"] == out["passed_all"]
    # a second run reuses the saved stacks and records nothing new
    again = stack_noise.run(n=3, out_dir=tmp / "reports", verbose=False)
    assert [r["twin_p"] for r in again["rows"]] == [r["twin_p"] for r in out["rows"]] and len(seen) == 3
    assert con.execute("SELECT COUNT(*) FROM verdicts").fetchone()[0] == 1
    con.close()
    # saved stacks of another commit are refused, never mixed
    monkeypatch.setattr(cards, "code_sha", lambda: "def5678")
    with pytest.raises(runner.PipelineError, match="another code commit"):
        stack_noise.run(n=3, out_dir=tmp / "reports", verbose=False)


def test_a_trial_setting_writes_elsewhere_and_never_to_the_ledger(noise_sandbox):
    seen, built, tmp = noise_sandbox
    out = stack_noise.run(n=2, out_dir=tmp / "reports", verbose=False)
    assert not out["official"] and (tmp / "reports" / "noise_test_stacks_v2_n2.json").exists()
    con = sqlite3.connect(config.DB_PATH)
    assert con.execute("SELECT COUNT(*) FROM verdicts").fetchone()[0] == 0
    con.close()


def test_the_noise_test_refuses_dirty_code(noise_sandbox, monkeypatch):
    monkeypatch.setattr(cards, "code_sha", lambda: "abc1234-dirty")
    with pytest.raises(runner.PipelineError, match="uncommitted"):
        stack_noise.run(n=2, verbose=False)


def test_noise_test_cli_wiring(monkeypatch, capsys):
    from qlab import cli
    got = []

    def fake_run(n):
        got.append(n)
        return {"name": "noise_test_stacks_v2", "official": True, "ok": True, "rows": []}

    monkeypatch.setattr(stack_noise, "run", fake_run)
    assert cli.main(["noise-test", "--stacks"]) == 0 and got == [200]
    assert cli.main(["noise-test", "--stacks", "--n", "7"]) == 0 and got == [200, 7]
    assert cli.main(["noise-test", "--stacks", "--stocks"]) == 2 and cli.main(["noise-test", "--stacks", "--twins", "5"]) == 2
    assert got == [200, 7]
    seen = []
    monkeypatch.setattr(cli, "cmd_noise", lambda args: seen.append("v1 fund test") or 0)
    monkeypatch.setattr(cli, "cmd_noise_stacks", lambda args: seen.append("stacks") or 0)
    # without --stacks the noise-test command is untouched (its handler is looked up when the parser is built)
    assert cli.main(["noise-test"]) == 0 and seen == ["v1 fund test"]


# =====================================================================================================================
# Imports
# =====================================================================================================================
def test_stack1_registers_in_every_import_order():
    for first in ("qlab.strategies.stack1", "qlab.strategies.slate4", "qlab.strategies.incubator",
                  "qlab.research.stack_noise"):
        code = (f"import importlib; importlib.import_module('{first}');"
                "from qlab.strategies import incubator as inc;"
                "assert inc.REGISTRY['cross_asset_stack'].__name__ == 'CrossAssetStack';"
                "assert 'fixed_risk_stack' in inc.REGISTRY and 'fomc_cycle' in inc.REGISTRY")
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=ROOT)
        assert r.returncode == 0, r.stderr
