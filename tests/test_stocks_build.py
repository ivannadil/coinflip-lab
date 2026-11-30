"""The builder's own tests for the league-4 stock engine (qlab/stocks, research/CONVENTIONS-STOCKS.md 1.1).

Written by the engine's builder, so they check the engine against hand-computed answers and against a slow copy of
the specification written with plain loops (`_reference`); the independent tests from the page alone are in
tests/test_stocks_spec.py. The choices made where the page is silent are in research/drafts/league-4/ENGINE-NOTES.md.
Synthetic panels prove the software, never the market. The real-data checks at the end read only the daily files
and the c_all files, and skip when those are missing. Everything here is paper trading.
"""
from __future__ import annotations

import gzip
import json
import math

import numpy as np
import pandas as pd
import pytest

from qlab import cal
from qlab.data import minute as minute_store
from qlab.data import stocks
from qlab.stocks import actions, engine, leak, metrics, twins
from qlab.stocks import panel as panel_mod
from qlab.stocks.base import StockStrategy
from qlab.stocks.costs import StockCostModel
from qlab.stocks.engine import run
from qlab.stocks.panel import FundRef, StockPanel

BP = 1e-4
NAN = float("nan")
B30 = 13


# =====================================================================================================================
# helpers
# =====================================================================================================================
def _days(n: int, start: str = "2024-03-04") -> pd.DatetimeIndex:
    days = cal.sessions(start, pd.Timestamp(start) + pd.Timedelta(days=int(1.6 * n) + 20))[:n]
    assert len(days) == n
    return days


def _side(price: float, extra=0.35, floor=0.15) -> float:
    """Section 5 without a table: max(floor, half a cent over the day's open) + extra."""
    return max(floor * BP, 0.5 * 0.01 / price) + extra * BP


def market_panel(D=60, K=6, seed=0, start="2024-01-02", bar_minutes=30, beta=None, drift=0.0, market_vol=0.0,
                 idio=0.01, halts=(), stops=(), events=None, U=None, known=None, early=True, aux=None, ref=None):
    """A synthetic market on real sessions. Close-to-close returns are beta_k x m_d + e_dk; half of each comes
    overnight. Bars walk from the open to the close with small noise, so fills differ from the closes a little.
    halts: (day, key) pairs with no daily bar and no bars. stops: (key, first day without bars) pairs: no bars from
    that day to the end. events: {(day, key): (split, dividend, spin_value)}, applied to the night into that day."""
    rng = np.random.default_rng(seed)
    days = cal.sessions(start, pd.Timestamp(start) + pd.Timedelta(days=int(1.6 * D) + 30))[:D]
    assert len(days) == D
    B = 390 // bar_minutes
    n_bars = np.array([(210 if (early and cal.is_early_close(d)) else 390) // bar_minutes for d in days])
    beta = np.ones(K) if beta is None else np.asarray(beta, dtype=float)
    m = rng.normal(drift, market_vol, D)
    r = beta[None, :] * m[:, None] + rng.normal(0.0, idio, (D, K))
    O = np.full((D, K), NAN)
    C = np.full((D, K), NAN)
    o = np.full((D, B, K), NAN)
    c = np.full((D, B, K), NAN)
    split, dividend, spin = np.ones((D, K)), np.zeros((D, K)), np.zeros((D, K))
    price = 40.0 + 160.0 * rng.random(K)
    for d in range(D):
        for k in range(K):
            s_, dv, sv = (events or {}).get((d, k), (1.0, 0.0, 0.0))
            split[d, k], dividend[d, k], spin[d, k] = s_, dv, sv
            base = (price[k] - dv - sv) / s_
            night_r = (1 + r[d, k]) ** 0.5 - 1
            O[d, k] = round(base * (1 + night_r), 4)
            C[d, k] = round(base * (1 + r[d, k]), 4)
            nb = n_bars[d]
            path = O[d, k] * (C[d, k] / O[d, k]) ** (np.arange(nb + 1) / nb)
            noise = np.exp(rng.normal(0, 2e-4, nb))
            o[d, :nb, k] = np.round(path[:-1] * noise, 4)
            c[d, :nb, k] = np.round(path[1:] / noise[::-1], 4)
            c[d, nb - 1, k] = C[d, k]
            price[k] = C[d, k]
    for d, k in halts:
        O[d, k] = C[d, k] = NAN
        o[d, :, k] = c[d, :, k] = NAN
    for k, g in stops:
        O[g:, k] = C[g:, k] = NAN
        o[g:, :, k] = c[g:, :, k] = NAN
    v = np.where(np.isfinite(o), 1000.0, 0.0)
    return StockPanel(days, [f"K{k:02d}" for k in range(K)], o, np.fmax(o, c), np.fmin(o, c), c, v, O, C, n_bars,
                      bar_minutes=bar_minutes, n=np.where(v > 0, 10.0, 0.0), vw=(o + c) / 2, split=split,
                      dividend=dividend, spin_value=spin, U=U, known=known, aux=aux, ref=ref)


# =====================================================================================================================
# the specification again, with plain loops (slow; small panels only)
# =====================================================================================================================
def _reference(W, N, p: StockPanel, costs: StockCostModel | None = None) -> dict:
    costs = costs or StockCostModel()
    D, B, K = p.o.shape
    nb = p.n_bars
    has = p.O > 0
    # fills (section 2, with the engine's reading of "no bars at all": the official open)
    fill = np.full((D, B, K), NAN)
    close = np.full((D, K), NAN)
    for d in range(D):
        for k in range(K):
            if not has[d, k]:
                continue
            traded = [b for b in range(nb[d]) if np.isfinite(p.o[d, b, k])]
            for b in range(nb[d]):
                if b == 0:
                    fill[d, b, k] = p.O[d, k]
                elif b in traded:
                    fill[d, b, k] = p.o[d, b, k]
                else:
                    earlier = [x for x in traded if x < b and np.isfinite(p.c[d, x, k])]
                    later = [x for x in traded if x > b]
                    fill[d, b, k] = (p.c[d, earlier[-1], k] if earlier else p.o[d, later[0], k] if later
                                     else p.O[d, k])
            last = [x for x in traded if np.isfinite(p.c[d, x, k])]
            close[d, k] = p.C[d, k] if np.isfinite(p.C[d, k]) else (p.c[d, last[-1], k] if last else p.O[d, k])
    # costs
    price = pd.DataFrame(np.where(has, p.O, np.nan)).ffill().bfill().to_numpy()
    rest = costs.multiplier * (np.maximum(costs.floor_bps * BP, 0.5 * costs.tick / price) + costs.extra_bps * BP)
    at_open = rest.copy()
    # segments in time order: ("night", d) holds N[d-1]; ("bar", d, b); one more night after the last day
    segs = []
    for d in range(D):
        segs.append(("night", d, -1))
        segs += [("bar", d, b) for b in range(nb[d])]
    segs.append(("night", D, -1))
    rf = np.nan_to_num(p.aux.get("rf", np.zeros(D)))
    caldays = np.r_[1, np.diff(p.days.values).astype("timedelta64[D]").astype(int)]

    def stop_kind(k):
        """{day after the last bar day: kind} for the key."""
        out = {}
        for L in range(D):
            if has[L, k] and L + 5 <= D - 1 and not has[L + 1:L + 6, k].any():
                ref_day = L - 20
                ok = [x for x in range(0, ref_day + 1) if np.isfinite(p.C[x, k])] if ref_day >= 0 else []
                if not ok:
                    out[L + 1] = "failed"
                    continue
                q = ok[-1]
                refp = p.C[q, k]
                for j in range(q + 1, L + 1):
                    refp = (refp - p.dividend[j, k] - p.spin_value[j, k]) / p.split[j, k]
                out[L + 1] = "stopped_trading" if close[L, k] >= 0.5 * refp else "failed"
        return out

    eff = np.zeros((len(segs), K))
    extra = np.zeros((len(segs), K))
    ret = np.zeros((len(segs), K))
    rate = np.zeros((len(segs), K))
    zeroed = 0
    forced = {}
    for k in range(K):
        stops_k = stop_kind(k)
        carried, lock = 0.0, False
        for i, (kind, d, b) in enumerate(segs):
            if kind == "night":
                target = N[d - 1, k] if d >= 1 else 0.0
                tau = d - 1
                tradable = True if d == 0 else bool(has[d - 1, k])
                rate[i, k] = rest[max(tau, 0), k]
            else:
                target = W[d, b, k]
                tau = d
                tradable = bool(has[d, k])
                rate[i, k] = at_open[d, k] if b == 0 else rest[d, k]
            if lock:
                if target <= 0:
                    lock = False
                    e = 0.0
                else:
                    e = 0.0
                    zeroed += 1
            elif tradable:
                e = target
            else:
                e = carried                              # nothing can be bought or sold that day
                if target > carried + 1e-12:
                    zeroed += 1
            eff[i, k] = e
            # the return of the segment
            if kind == "night" and 1 <= d < D:
                if has[d, k]:
                    if has[d - 1, k] and np.isfinite(p.C[d - 1, k]):
                        x = p.night[d, k]
                        ret[i, k] = x if np.isfinite(x) else 0.0
                    else:
                        before = [x for x in range(d) if has[x, k]]
                        if before:
                            base = close[before[-1], k]
                            for j in range(before[-1] + 1, d + 1):
                                base = (base - p.dividend[j, k] - p.spin_value[j, k]) / p.split[j, k]
                            ret[i, k] = p.O[d, k] / base - 1
                if d in stops_k and e > 0:                  # held into the gap: it ends at the last close
                    if stops_k[d] == "failed":
                        held = eff[i - 1, k]
                        extra[i - 1, k] += -(min(held, e) * (1 + ret[i - 1, k]) + max(e - held, 0.0))
                    forced[(i, k)] = stops_k[d]
                    e = 0.0
                    eff[i, k] = 0.0
                    zeroed += 1                             # the rule's weight there could not be held
                    lock = True
            elif kind == "bar" and has[d, k]:
                nxt = fill[d, b + 1, k] if b < nb[d] - 1 else close[d, k]
                ret[i, k] = nxt / fill[d, b, k] - 1
            carried = e
    out = {"net": [], "gross": [], "cost": [], "exposure": [], "turnover": []}
    start = 0
    for d in range(D):
        n_seg = 1 + nb[d]
        net = gross = 1.0
        cost_day = turnover = held = 0.0
        for i in range(start, start + n_seg):
            kind, dd, b = segs[i]
            rfs = rf[dd - 1] * caldays[dd] / 360.0 if (kind == "night" and dd >= 1) else 0.0
            g = sum(eff[i, k] * (ret[i, k] - rfs) + extra[i, k] for k in range(K))
            cst = 0.0
            for k in range(K):
                change = abs(eff[i, k] - (eff[i - 1, k] if i > 0 else 0.0))
                cst += change * rate[i, k]
                turnover += change
            net *= 1 + g - cst
            gross *= 1 + g
            cost_day += cst
            held += eff[i].sum()
        out["net"].append(net - 1)
        out["gross"].append(gross - 1)
        out["cost"].append(cost_day)
        out["exposure"].append(held / n_seg)
        out["turnover"].append(turnover)
        start += n_seg
    trades = []
    S = len(segs) - 1
    for k in range(K):
        i = 0
        while i <= S:
            if eff[i, k] == 0:
                i += 1
                continue
            j = i
            while j + 1 <= S and eff[j + 1, k] != 0:
                j += 1
            if i < S:
                last_in = min(j, S - 1)
                gross = float(np.prod(1 + ret[i:last_in + 1, k]) - 1)
                if j == S:
                    ended, exit_rate = "end_of_panel", rate[S, k]
                elif (j + 1, k) in forced:
                    ended, exit_rate = forced[(j + 1, k)], rate[j + 1, k]
                    if ended == "failed":
                        gross = -1.0
                else:
                    ended, exit_rate = "rule", rate[j + 1, k]
                trades.append({"key": p.keys[k], "first": i, "segments": last_in - i + 1,
                               "nights": sum(1 for x in range(i, last_in + 1) if segs[x][0] == "night"),
                               "weight": float(np.mean(eff[i:last_in + 1, k])), "gross": gross,
                               "ret": gross - rate[i, k] - exit_rate, "ended_by": ended})
            i = j + 1
    trades.sort(key=lambda t: (t["first"], p.keys.index(t["key"])))
    return {**{name: np.array(v) for name, v in out.items()}, "trades": trades, "zeroed": zeroed}


def _compare(res, ref, tol=1e-12):
    np.testing.assert_allclose(res.daily_excess.to_numpy(), ref["net"], rtol=0, atol=tol)
    np.testing.assert_allclose(res.daily_gross_excess.to_numpy(), ref["gross"], rtol=0, atol=tol)
    np.testing.assert_allclose(res.daily_cost.to_numpy(), ref["cost"], rtol=0, atol=tol)
    np.testing.assert_allclose(res.exposure.to_numpy(), ref["exposure"], rtol=0, atol=tol)
    np.testing.assert_allclose(res.turnover.to_numpy(), ref["turnover"], rtol=0, atol=tol)
    assert res.zeroed_weights == ref["zeroed"]
    t = res.trades
    assert len(t) == len(ref["trades"])
    for row, want in zip(t.itertuples(), ref["trades"]):
        assert row.key == want["key"] and row.ended_by == want["ended_by"]
        assert row.segments == want["segments"] and row.nights == want["nights"]
        assert abs(row.weight - want["weight"]) < tol and abs(row.gross - want["gross"]) < tol
        assert abs(row.ret - want["ret"]) < tol


def _random_weights(p: StockPanel, seed: int, density=0.15, hold=6):
    """Runs of random weights in random keys that obey section 3 (in the universe when they rise)."""
    rng = np.random.default_rng(seed)
    g = engine.make_grid(p)
    T = np.zeros((g.S + 1, g.K))
    for k in range(g.K):
        s = 1
        while s < g.S:
            if rng.random() < density:
                length = int(rng.integers(1, 3 * hold))
                w = float(rng.choice([0.05, 0.1, 0.15]))
                T[s:min(s + length, g.S + 1), k] = w
                if rng.random() < 0.3 and length > 2:
                    T[s + length // 2:min(s + length, g.S + 1), k] = w / 2       # a resize down mid-way
                s += length + 1
            else:
                s += int(rng.integers(1, hold))
    # keep the universe rule: a rise only where U = 1
    rise = np.zeros(T.shape, dtype=bool)
    rise[1:] = T[1:] > T[:-1] + 1e-12
    for s, k in zip(*np.nonzero(rise)):
        if p.U[g.tau[s], k] != 1:
            T[s:, k] = np.where(T[s:, k] > 0, 0.0, T[s:, k])
    T[0] = 0
    T *= np.minimum(1.0, 1.0 / np.maximum(T.sum(axis=1, keepdims=True), 1e-12))
    W, N = engine.from_slots(T, g)
    return W, N


# =====================================================================================================================
# 1. a hand-computed portfolio: three trades over two days, one held overnight across a dividend
# =====================================================================================================================
def _hand_panel():
    days = _days(2)                                    # Monday 2024-03-04 and Tuesday 2024-03-05
    D, B, K = 2, B30, 3
    o = np.full((D, B, K), NAN)
    c = np.full((D, B, K), NAN)
    O = np.array([[50.0, 100.0, 20.0], [50.6, 101.9, 20.6]])
    C = np.array([[51.3, 102.5, 20.4], [51.9, 103.3, 20.9]])
    for d in range(D):
        o[d, :, 0] = O[d, 0] + 0.1 * np.arange(B)
        o[d, :, 1] = O[d, 1] + (0.2 if d == 0 else 0.1) * np.arange(B)
        o[d, :, 2] = O[d, 2] + 0.02 * np.arange(B)
    c[:] = o + 0.05
    dividend = np.zeros((D, K))
    dividend[1, 1] = 0.75                              # BBB goes ex-dividend on Tuesday
    v = np.full((D, B, K), 100.0)
    return StockPanel(days, ["AAA", "BBB", "CCC"], o, np.fmax(o, c), np.fmin(o, c), c, v, O, C, B,
                      dividend=dividend, aux={"rf": np.array([0.05, 0.05])})


def test_hand_computed_portfolio_matches_to_1e12():
    p = _hand_panel()
    W = np.zeros((2, B30, 3))
    N = np.zeros((2, 3))
    W[0, 2:5, 0] = 0.4                                 # AAA: buy at the start of bar 2, sell at the start of bar 5
    W[0, 10:, 1] = 0.5                                 # BBB: buy at bar 10, hold the night, sell at bar 3 next day
    N[0, 1] = 0.5
    W[1, 0:3, 1] = 0.5
    N[0, 2] = 0.1                                      # CCC: buy at the close of Monday, sell at Tuesday's close
    W[1, :, 2] = 0.1
    res = run(W, N, p)

    s_aaa0, s_bbb0, s_bbb1, s_ccc0, s_ccc1 = _side(50.0), _side(100.0), _side(101.9), _side(20.0), _side(20.6)
    # Monday: bars only (nothing is held into it)
    seg = np.zeros(B30)
    for b in (2, 3, 4):
        seg[b] += 0.4 * ((50.0 + 0.1 * (b + 1)) / (50.0 + 0.1 * b) - 1)
    for b in (10, 11):
        seg[b] += 0.5 * ((100.0 + 0.2 * (b + 1)) / (100.0 + 0.2 * b) - 1)
    seg[12] += 0.5 * (102.5 / (100.0 + 0.2 * 12) - 1)
    seg[2] -= 0.4 * s_aaa0
    seg[5] -= 0.4 * s_aaa0
    seg[10] -= 0.5 * s_bbb0
    monday = np.prod(1 + seg) - 1
    # Tuesday: the night holds BBB 0.5 (across the dividend) and CCC 0.1 bought at Monday's close
    rf_night = 0.05 * 1 / 360
    night_bbb = 101.9 / (102.5 - 0.75) - 1
    night_ccc = 20.6 / 20.4 - 1
    night_seg = 0.5 * (night_bbb - rf_night) + 0.1 * (night_ccc - rf_night) - 0.1 * s_ccc0
    bars = np.zeros(B30)
    for b in (0, 1, 2):
        bars[b] += 0.5 * ((101.9 + 0.1 * (b + 1)) / (101.9 + 0.1 * b) - 1)
    for b in range(12):
        bars[b] += 0.1 * ((20.6 + 0.02 * (b + 1)) / (20.6 + 0.02 * b) - 1)
    bars[12] += 0.1 * (20.9 / (20.6 + 0.02 * 12) - 1)
    bars[3] -= 0.5 * s_bbb1                            # BBB sold at the start of bar 3 (Tuesday's rate)
    tuesday = (1 + night_seg) * np.prod(1 + bars) - 1  # CCC's sale at Tuesday's close falls after the panel
    assert abs(res.daily_excess.iloc[0] - monday) < 1e-12
    assert abs(res.daily_excess.iloc[1] - tuesday) < 1e-12
    assert abs(res.daily_cost.iloc[0] - (0.8 * s_aaa0 + 0.5 * s_bbb0)) < 1e-15
    assert abs(res.daily_cost.iloc[1] - (0.1 * s_ccc0 + 0.5 * s_bbb1)) < 1e-15
    assert abs(res.turnover.iloc[0] - 1.3) < 1e-12 and abs(res.turnover.iloc[1] - 0.6) < 1e-12
    assert abs(res.exposure.iloc[0] - (0.4 * 3 + 0.5 * 3) / 14) < 1e-12
    assert abs(res.exposure.iloc[1] - (0.6 + 0.5 * 3 + 0.1 * 13) / 14) < 1e-12

    t = res.trades
    assert list(t["key"]) == ["AAA", "BBB", "CCC"]
    aaa, bbb, ccc = (t.iloc[i] for i in range(3))
    assert (aaa.entry_at, aaa.exit_at, aaa.segments, aaa.nights) == (2, 5, 3, 0)
    assert abs(aaa.gross - (50.5 / 50.2 - 1)) < 1e-12 and abs(aaa.ret - (50.5 / 50.2 - 1 - 2 * s_aaa0)) < 1e-12
    assert (bbb.entry_day, bbb.entry_at, bbb.exit_day, bbb.exit_at) == (p.days[0], 10, p.days[1], 3)
    assert (bbb.segments, bbb.nights, bbb.ended_by) == (7, 1, "rule")
    g_bbb = (102.5 / 102.0) * (101.9 / 101.75) * (102.2 / 101.9) - 1
    assert abs(bbb.gross - g_bbb) < 1e-12 and abs(bbb.ret - (g_bbb - s_bbb0 - s_bbb1)) < 1e-12
    assert (ccc.entry_day, ccc.entry_at, ccc.exit_day, ccc.exit_at) == (p.days[0], "close", p.days[1], "close")
    assert (ccc.segments, ccc.nights, ccc.ended_by) == (14, 1, "rule")
    assert abs(ccc.gross - (20.9 / 20.4 - 1)) < 1e-12
    assert abs(ccc.ret - (20.9 / 20.4 - 1 - s_ccc0 - s_ccc1)) < 1e-12
    _compare(res, _reference(W, N, p))
    # the doubled-cost report doubles every cost
    res2 = run(W, N, p, StockCostModel().scaled(2))
    np.testing.assert_allclose(res2.daily_cost.to_numpy(), 2 * res.daily_cost.to_numpy(), rtol=1e-12)


# =====================================================================================================================
# 2. the engine against the slow copy, on random panels with everything that can happen
# =====================================================================================================================
@pytest.mark.parametrize("seed", [0, 1, 2, 3])
def test_engine_matches_the_slow_copy_on_random_panels(seed):
    rng = np.random.default_rng(100 + seed)
    D, K = 70, 5
    events = {(int(rng.integers(5, D)), int(rng.integers(0, K))): (4.0, 0.0, 0.0),
              (int(rng.integers(5, D)), int(rng.integers(0, K))): (1.0, 0.85, 0.0),
              (int(rng.integers(5, D)), int(rng.integers(0, K))): (1.0, 0.0, 6.5)}
    halts = [(int(rng.integers(10, 60)), int(rng.integers(0, K))) for _ in range(4)]
    stops = [(4, 50)]                                   # K04 has no bars from day 50 on: a stock that stops trading
    U = np.ones((D, K))
    U[30:, 3] = 0.0                                     # K03 leaves the universe on day 30
    aux = {"rf": np.full(D, 0.04)}
    p = market_panel(D, K, seed=seed, start="2023-11-01", halts=halts, stops=stops, events=events, U=U, aux=aux)
    W, N = _random_weights(p, seed)
    # a holding of K04 into its stop
    W[45:50, :, 4] = 0.0
    N[45:50, 4] = 0.0
    W[46, 5:p.n_bars[46], 4] = 0.1
    N[46:, 4] = 0.1
    W[47:, :, 4] = 0.1
    W[~np.broadcast_to(engine.make_grid(p).inside[:, :, None], W.shape)] = 0.0
    tot = np.maximum(W.sum(axis=2, keepdims=True), 1.0)
    W = W / tot
    N = N / np.maximum(N.sum(axis=1, keepdims=True), 1.0)
    res = run(W, N, p)
    ref = _reference(W, N, p)
    _compare(res, ref)
    assert res.zeroed_weights > 0
    assert set(res.trades["ended_by"]) <= {"rule", "stopped_trading", "failed", "end_of_panel"}


def test_split_crossing_is_a_total_return():
    days = _days(2)
    o = np.full((2, B30, 1), NAN)
    o[0, :, 0] = 400.0
    o[1, :, 0] = 101.0
    c = o.copy()
    O = np.array([[400.0], [101.0]])
    C = np.array([[400.0], [102.0]])
    split = np.array([[1.0], [4.0]])                    # 4 new shares for each old one on Tuesday
    p = StockPanel(days, ["SPL"], o, o, o, c, np.full_like(o, 1.0), O, C, B30, split=split)
    assert abs(p.night[1, 0] - (101.0 / (400.0 / 4.0) - 1)) < 1e-15
    W = np.zeros((2, B30, 1))
    N = np.zeros((2, 1))
    W[0, 12, 0] = 1.0
    N[0, 0] = 1.0
    W[1, :, 0] = 1.0
    res = run(W, N, p)
    t = res.trades.iloc[0]
    assert abs(t.gross - (102.0 / 100.0 - 1)) < 1e-12          # 400 -> 101 is +1% after the split, then 101 -> 102
    assert t.nights == 1
    night_seg = 0.01                                    # no rf on this panel
    bars = (101.0 / 101.0) ** 12 * (102.0 / 101.0)
    assert abs(res.daily_gross_excess.iloc[1] - ((1 + night_seg) * bars - 1)) < 1e-12


def test_spin_off_crossing_is_a_total_return():
    days = _days(2)
    o = np.full((2, B30, 1), NAN)
    o[0, :, 0] = 100.0
    o[1, :, 0] = 91.0
    O = np.array([[100.0], [91.0]])
    C = np.array([[100.0], [92.0]])
    spin = np.array([[0.0], [10.0]])                    # each share also got $10 of the spun-off company
    p = StockPanel(days, ["SPN"], o, o, o, o.copy(), np.full_like(o, 1.0), O, C, B30, spin_value=spin)
    assert abs(p.night[1, 0] - (91.0 / 90.0 - 1)) < 1e-15
    W = np.zeros((2, B30, 1))
    N = np.zeros((2, 1))
    W[0, 12, 0] = 1.0
    N[0, 0] = 1.0
    res = run(W, N, p)                                  # sold at Tuesday's open
    t = res.trades.iloc[0]
    assert abs(t.gross - (91.0 / 90.0 - 1)) < 1e-12 and t.exit_at == 0 and t.exit_day == days[1]


def _stop_panel(final_price: float, D=40, last_bar_day=29):
    """One key whose price drifts from 100 to `final_price` over days 0..last_bar_day, then has no bars."""
    days = _days(D, "2024-01-02")
    path = np.linspace(100.0, final_price, last_bar_day + 1)
    O = np.full((D, 1), NAN)
    C = np.full((D, 1), NAN)
    O[:last_bar_day + 1, 0] = path
    C[:last_bar_day + 1, 0] = path
    n_bars = np.array([7 if cal.is_early_close(d) else B30 for d in days])
    o = np.full((D, B30, 1), NAN)
    for d in range(last_bar_day + 1):
        o[d, :n_bars[d], 0] = path[d]
    return StockPanel(days, ["ZZZ"], o, o, o, o.copy(), np.where(np.isfinite(o), 1.0, 0.0), O, C, n_bars)


@pytest.mark.parametrize("final, kind", [(30.0, "failed"), (99.0, "stopped_trading")])
def test_a_stock_that_stops_trading_ends_the_holding(final, kind):
    p = _stop_panel(final)
    D = len(p.days)
    W = np.zeros(p.o.shape)
    N = np.zeros(p.O.shape)
    for d in range(25, D):
        W[d, :p.n_bars[d], 0] = 0.5                     # the rule keeps holding to the end, as if nothing happened
        N[d, 0] = 0.5
    res = run(W, N, p)
    t = res.trades
    assert len(t) == 1
    row = t.iloc[0]
    assert row.ended_by == kind and row.exit_day == p.days[29] and row.exit_at == "close"
    side = _side(final)
    night29 = p.night[29, 0]
    if kind == "failed":
        assert row.gross == -1.0                        # worth zero at the last close, on the last day with a bar
        assert abs(res.daily_excess.iloc[29] - ((1 + 0.5 * night29) * (1 - 0.5) - 1)) < 1e-12
    else:
        assert abs(row.gross - (final / p.O[25, 0] - 1)) < 1e-12      # worth its last close
        assert abs(res.daily_excess.iloc[29] - 0.5 * night29) < 1e-12
    assert row.segments == 13 * 5 + 4 and row.nights == 4             # it ends with the last bar
    assert abs(res.daily_excess.iloc[30] - (-0.5 * side)) < 1e-12     # the sale at that close, charged at its rate
    assert res.exposure.iloc[30] == 0.0
    assert abs(row.ret - (row.gross - _side(p.O[25, 0]) - side)) < 1e-12
    assert (res.daily_excess.iloc[31:] == 0).all()     # nothing is held after the ending
    assert res.zeroed_weights > 0                       # the rule's later weights could not be held
    _compare(res, _reference(W, N, p))


def test_a_short_halt_carries_the_holding_and_bridges_the_gap():
    p = market_panel(12, 1, seed=3, halts=[(5, 0), (6, 0)], early=False)
    W = np.zeros(p.o.shape)
    N = np.zeros(p.O.shape)
    W[3:9, :, 0] = 1.0
    N[3:8, 0] = 1.0
    W[5, 4:, 0] = 0.5                                   # a lower target during the halt cannot be filled
    res = run(W, N, p)
    assert res.daily_excess.iloc[5] == 0.0 and res.daily_excess.iloc[6] == 0.0
    # the night into day 7 carries the move from the close of day 4 to the open of day 7
    bridged = p.O[7, 0] / p.C[4, 0] - 1
    t = res.trades.iloc[0]
    assert t.segments == 13 * 6 + 5 and t.nights == 5 and t.exit_day == p.days[8] and t.exit_at == "close"
    mk = engine.make_market(p, StockCostModel())
    assert abs(mk.R[mk.grid.day_start[7], 0] - bridged) < 1e-15
    assert mk.R[mk.grid.day_start[5], 0] == 0.0 and mk.R[mk.grid.day_start[6], 0] == 0.0
    _compare(res, _reference(W, N, p))
    # a new holding on a halt day is not taken, and counted
    W2 = np.zeros(p.o.shape)
    N2 = np.zeros(p.O.shape)
    W2[5, 2:, 0] = 0.3
    res2 = run(W2, N2, p)
    assert res2.zeroed_weights == 11 and len(res2.trades) == 0 and (res2.daily_excess == 0).all()


def test_entering_outside_the_universe_raises_and_holding_after_leaving_is_allowed():
    U = np.ones((20, 2))
    U[10:, 0] = 0.0                                     # key 0 leaves the top 200 on day 10
    p = market_panel(20, 2, seed=1, U=U, early=False)
    W = np.zeros(p.o.shape)
    N = np.zeros(p.O.shape)
    W[8:15, :, 0] = 0.5                                 # bought on day 8, held after it left: allowed
    N[8:14, 0] = 0.5
    run(W, N, p)
    W3 = W.copy()
    W3[12, 5:, 0] = 0.6                                 # adding to it after it left: refused
    with pytest.raises(ValueError, match="universe"):
        run(W3, N, p)
    W4 = np.zeros(p.o.shape)
    W4[11, 3:6, 0] = 0.2                                # a new entry after it left: refused
    with pytest.raises(ValueError, match="universe"):
        run(W4, np.zeros(p.O.shape), p)
    N5 = np.zeros(p.O.shape)
    N5[10, 0] = 0.2                                     # buying at the close of a day it is out: refused
    with pytest.raises(ValueError, match="universe"):
        run(np.zeros(p.o.shape), N5, p)


def test_weights_that_break_section_3_raise():
    p = market_panel(10, 2, seed=1)
    W, N = np.zeros(p.o.shape), np.zeros(p.O.shape)
    for bad, msg in ((np.full(p.o.shape, NAN), "NaN"), (np.full(p.o.shape, -0.1), "negative"),
                     (np.full(p.o.shape, 0.6), "above 1")):
        with pytest.raises(ValueError, match=msg):
            run(np.where(engine.make_grid(p).inside[:, :, None], bad, 0.0), N, p)
    with pytest.raises(ValueError, match="shape"):
        run(np.zeros((10, 12, 2)), N, p)
    with pytest.raises(ValueError, match="shape"):
        run(W, np.zeros((10, 3)), p)
    with pytest.raises(ValueError, match="above 1"):
        run(W, np.full(p.O.shape, 0.6), p)
    early = int(np.flatnonzero(p.n_bars < B30)[0]) if (p.n_bars < B30).any() else None
    if early is not None:
        W2 = W.copy()
        W2[early, 10, 0] = 0.1
        with pytest.raises(ValueError, match="n_bars"):
            run(W2, N, p)
    tiny = np.where(engine.make_grid(p).inside[:, :, None], -1e-13, 0.0) * np.ones(p.o.shape)
    res = run(tiny, N, p)                               # rounding noise below zero counts as 0
    assert res.trades.empty and (res.daily_excess == 0).all()
    with pytest.raises(ValueError, match="for_rules"):
        run(W, N, p.for_rules())


def test_fill_and_close_fill_follow_section_2():
    days = _days(1)
    o = np.full((1, B30, 4), NAN)
    c = np.full((1, B30, 4), NAN)
    o[0, :, 0], c[0, :, 0] = 10 + np.arange(B30), 10.5 + np.arange(B30)
    o[0, [0, 1, 4], 1], c[0, [0, 1, 4], 1] = [20.0, 21.0, 24.0], [20.5, 21.5, 24.5]
    o[0, [3, 6], 2], c[0, [3, 6], 2] = [33.0, 36.0], [33.5, 36.5]        # opens late, in bar 3
    O = np.array([[9.9, 19.9, 32.9, 49.9]])            # key 3 has a daily bar but no bars at all
    C = np.array([[22.5, NAN, 36.6, 51.0]])
    p = StockPanel(days, list("ABCD"), o, o, o, c, np.where(np.isfinite(o), 1.0, 0.0), O, C, B30)
    f, cf = p.fill(), p.close_fill()
    assert f[0, 0, 0] == 9.9 and f[0, 5, 0] == 15.0                   # bar 0 is the official open
    assert f[0, 2, 1] == 21.5 and f[0, 5, 1] == 24.5 and f[0, 4, 1] == 24.0   # the last trade earlier in the day
    assert f[0, 1, 2] == 33.0 and f[0, 4, 2] == 33.5                  # before the first trade: the order waits
    assert (f[0, 1:, 3] == 49.9).all() and cf[0, 3] == 51.0           # no bars: the official open, then the close
    assert cf[0, 0] == 22.5 and cf[0, 1] == 24.5                      # C missing: the day's last trade
    rules = p.for_rules()
    with pytest.raises(RuntimeError):
        rules.fill()
    with pytest.raises(RuntimeError):
        rules.close_fill()
    with pytest.raises(ValueError):
        rules.o[0, 0, 0] = 1.0                          # the view is read-only
    O2 = O.copy()
    O2[0, 0] = NAN                                      # no daily bar: no fill at all
    p2 = StockPanel(days, list("ABCD"), o, o, o, c, np.where(np.isfinite(o), 1.0, 0.0), O2, C, B30)
    assert np.isnan(p2.fill()[0, :, 0]).all() and np.isnan(p2.close_fill()[0, 0])


def test_constructor_defaults_and_copies():
    p = market_panel(6, 2, seed=2, early=False)
    assert p.split.min() == 1 and p.dividend.max() == 0 and (p.U == 1).all() and np.isnan(p.rank).all()
    assert (p.sector == -1).all() and (p.aux["rf"] == 0).all() and p.known == {} and p.ref == {}
    np.testing.assert_allclose(p.H, np.nanmax(p.h, axis=1))
    np.testing.assert_allclose(p.V, p.v.sum(axis=1))
    assert np.isnan(p.night[0]).all()
    np.testing.assert_allclose(p.night[1:], p.O[1:] / p.C[:-1] - 1, rtol=1e-15)
    np.testing.assert_allclose(p.day, p.C / p.O - 1, rtol=1e-15)
    s = p.slice_days(2, 5)
    assert len(s.days) == 3 and np.array_equal(s.night, p.night[2:5], equal_nan=True)   # night kept, not recomputed
    s.o[0, 0, 0] = -1.0
    assert p.o[2, 0, 0] != -1.0
    assert p.close_bars()[0] == 12
    early_days = cal.sessions("2024-11-25", "2024-11-29")              # Friday 2024-11-29 closes at 13:00
    n_bars = [B30, B30, B30, 7]
    o = np.full((4, B30, 1), 1.0)
    q = StockPanel(early_days, ["E"], o, o, o, o, np.ones_like(o), np.ones((4, 1)), np.ones((4, 1)), n_bars)
    assert np.isnan(q.o[3, 7:, 0]).all() and (q.v[3, 7:, 0] == 0).all() and o[3, 10, 0] == 1.0
    assert list(q.close_bars()) == [12, 12, 12, 6]
    q15 = StockPanel(early_days, ["E"], np.ones((4, 26, 1)), np.ones((4, 26, 1)), np.ones((4, 26, 1)),
                     np.ones((4, 26, 1)), np.ones((4, 26, 1)), np.ones((4, 1)), np.ones((4, 1)), [26, 26, 26, 14],
                     bar_minutes=15)
    assert list(q15.close_bars()) == [25, 25, 25, 13]
    with pytest.raises(ValueError):
        StockPanel(early_days, ["E"], o[:, :12], o[:, :12], o[:, :12], o[:, :12], o[:, :12], np.ones((4, 1)),
                   np.ones((4, 1)), n_bars)


# =====================================================================================================================
# 3. the look-ahead test
# =====================================================================================================================
def _leak_panel(D=110, K=4, start="2023-10-02", bar_minutes=30, seed=7):
    """A panel with exdate, added and removed flags, a month-end flag, VIX and SPY, for the look-ahead tests."""
    rng = np.random.default_rng(seed)
    days = cal.sessions(start, pd.Timestamp(start) + pd.Timedelta(days=int(1.6 * D) + 30))[:D]
    ex = (rng.random((D, K)) < 0.06).astype(float)
    added = np.zeros((D, K))
    removed = np.zeros((D, K))
    added[rng.integers(0, D, 3), rng.integers(0, K, 3)] = 1.0
    removed[rng.integers(0, D, 3), rng.integers(0, K, 3)] = 1.0
    month_end = cal.month_positions(days)["from_end"].to_numpy() == 1
    known = {"exdate": ex, "added": added, "removed": removed, "month_end": month_end.astype(float)}
    B = 390 // bar_minutes
    spy = FundRef(*(np.full((D, B), 400.0) for _ in range(6)), np.full(D, 400.0), np.full(D, 401.0),
                  np.full(D, 0.001), np.full(D, 0.0025))
    aux = {"VIX": 15 + rng.random(D), "rf": np.full(D, 0.03)}
    return market_panel(D, K, seed=seed, start=start, bar_minutes=bar_minutes, known=known, aux=aux, ref={"SPY": spy})


class _Clean(StockStrategy):
    """Uses everything section 3 allows, at the edge of each limit."""
    name = "clean_edges"
    defaults = {"lead": 5}

    def weights(self, p):
        W, N = self._zeros(p)
        D, B, K = p.o.shape
        inside = np.arange(B)[None, :] < p.n_bars[:, None]
        up = np.nan_to_num(p.c) > np.nan_to_num(p.o)
        W[:, 1:, :] = np.where(up[:, :-1, :], 0.15, 0.0)                 # bar b-1 of day d
        gap_down = np.nan_to_num(p.night) < -0.01                          # night[d] from bar 1 on
        W[:, 1:, :] *= ~gap_down[:, None, :]
        W[:, 1:, :] *= (np.nan_to_num(p.c[:, :1, :]) > np.nan_to_num(p.O)[:, None, :])   # O[d] from bar 1 on
        if len(p.days) > 1:                                                # every field of earlier days
            W[1:, 0, :] = np.where(np.nan_to_num(p.day[:-1]) > 0, 0.1, 0.0) * (np.nan_to_num(p.V[:-1]) > 0)
        ex = p.known["exdate"]
        soon = np.zeros((D, K), dtype=bool)
        for a in range(1, self.params["lead"] + 1):                         # exdate up to 5 sessions ahead
            soon[:-a] |= ex[a:] == 1
        gone = np.zeros((D, K), dtype=bool)
        for a in (1, 2):                                                    # removed up to 2 ahead
            gone[:-a] |= p.known["removed"][a:] == 1
        me = p.known["month_end"]
        far = np.zeros(D, dtype=bool)
        far[:-20] = me[20:] == 1                                            # a calendar flag 20 sessions ahead
        W *= ~(soon | gone)[:, None, :]
        W *= ~far[:, None, None]
        cb = p.close_bars()
        rows = np.arange(D)
        last_known = np.nan_to_num(p.c[rows, cb - 1, :])                    # the last bar that ends by 15:45
        N[:] = np.where(last_known > np.nan_to_num(p.O), 0.2, 0.0) * ~soon
        vix = np.r_[np.nan, p.aux["VIX"][:-1]]                              # aux up to the day before
        N *= ~(vix > 15.9)[:, None]
        W *= p.U[:, None, :] == 1
        N *= p.U == 1
        W[~inside] = 0.0
        return W, N


class _Leak(StockStrategy):
    name = "leak"
    defaults = {"kind": "close"}

    def weights(self, p):
        W, N = self._zeros(p)
        D, B, K = p.o.shape
        kind = self.params["kind"]
        inside = np.arange(B)[None, :] < p.n_bars[:, None]
        rows = np.arange(D)
        if kind == "close":                                                 # N[d] reads C[d]
            N[:] = np.where(np.nan_to_num(p.C) > np.nan_to_num(p.O), 0.2, 0.0)
        elif kind == "open":                                                # W[d, 0] reads O[d]
            prev = np.r_[np.full((1, K), np.nan), p.C[:-1]]
            W[:, 0, :] = np.where(np.nan_to_num(p.O) > np.nan_to_num(prev), 0.2, 0.0)
        elif kind == "same_bar":                                            # W[d, b] reads bar b
            W[:] = np.where(np.nan_to_num(p.c) > np.nan_to_num(p.o), 0.2, 0.0)
        elif kind == "next_night":                                          # reads night[d+1]
            nxt = np.r_[np.nan_to_num(p.night[1:]), np.zeros((1, K))]
            W[:, 2:, :] = np.where(nxt > 0, 0.2, 0.0)[:, None, :]
        elif kind == "exdate6":                                             # exdate 6 sessions ahead
            ex = p.known["exdate"]
            six = np.zeros((D, K), dtype=bool)
            six[:-6] = ex[6:] == 1
            N[:] = np.where(six, 0.2, 0.0)
        elif kind == "added3":                                              # added 3 sessions ahead
            a3 = np.zeros((D, K), dtype=bool)
            a3[:-3] = p.known["added"][3:] == 1
            W[:, 4, :] = np.where(a3, 0.2, 0.0)
        elif kind == "u_next":                                              # U of the next day
            nxt = np.r_[p.U[1:], np.ones((1, K))]
            W[:, 1:, :] = np.where(nxt == 1, 0.2, 0.0)[:, None, :]
        elif kind == "last_bar":                                            # N[d] reads the bar that ends at 16:00
            last = np.nan_to_num(p.c[rows, p.n_bars - 1, :])
            N[:] = np.where(last > np.nan_to_num(p.o[rows, p.n_bars - 1, :]), 0.2, 0.0)
        elif kind == "bar6":                                                # N[d] reads bar 6 (after 12:45 on an early close)
            N[:] = np.where(np.nan_to_num(p.c[:, 6, :]) > np.nan_to_num(p.o[:, 6, :]), 0.2, 0.0)
        elif kind == "vix_today":                                           # aux of day d at its own close
            N[:] = np.where(p.aux["VIX"] > 15.5, 0.2, 0.0)[:, None]
        elif kind == "spy_close":                                           # a fund's close of day d
            N[:] = np.where(np.isfinite(p.ref["SPY"].C), 0.2, 0.0)[:, None]
        W[~inside] = 0.0
        return W, N


def test_the_look_ahead_test_passes_a_clean_rule_on_every_change_point():
    p = _leak_panel()
    out = leak.check(_Clean(), p)
    assert out["ok"], out["failures"][:5]
    assert out["change_points_total"] > 300 and out["change_points_tested"] == out["change_points_total"]
    assert out["points_tested"] > out["change_points_total"]


@pytest.mark.parametrize("kind", ["close", "open", "same_bar", "next_night", "exdate6", "added3", "u_next",
                                  "last_bar", "vix_today", "spy_close"])
def test_the_look_ahead_test_catches_planted_leaks(kind):
    p = _leak_panel(D=100)
    out = leak.check(_Leak(kind=kind), p, max_change_points=400)
    assert not out["ok"], f"the {kind} leak was not caught"


def test_the_1545_rule_for_the_night_weight():
    """N[d] may read the bars that end by 15:45 (12 of 13 thirty-minute bars, 6 of 7 on an early close, 25 of 26
    fifteen-minute bars), never the last one."""
    p = _leak_panel(D=95, start="2023-10-16")                       # includes the early close of 2023-11-24
    early = np.flatnonzero(p.n_bars == 7)
    assert len(early) >= 1
    assert leak.check(_Clean(), p, max_change_points=600)["ok"]
    assert not leak.check(_Leak(kind="last_bar"), p, max_change_points=600)["ok"]
    out = leak.check(_Leak(kind="bar6"), p, max_change_points=10_000)  # bar 6 is fine on a full day ...
    assert not out["ok"]                                               # ... and caught on the early close
    assert all(str(p.days[early[0]].date()) in f for f in out["failures"])
    p15 = _leak_panel(D=90, bar_minutes=15)
    assert p15.close_bars()[0] == 25
    assert leak.check(_Clean(), p15, max_change_points=500)["ok"]
    assert not leak.check(_Leak(kind="last_bar"), p15, max_change_points=500)["ok"]


def test_the_look_ahead_test_reports_a_rule_that_fails_on_a_short_panel():
    class Fragile(StockStrategy):
        name = "fragile"

        def weights(self, p):
            if len(p.days) < 100:
                raise RuntimeError("needs 100 sessions")
            W, N = self._zeros(p)
            W[50, 1, 0] = 0.1
            return W, N
    out = leak.check(Fragile(), _leak_panel(D=120))
    assert not out["ok"] and any("failed" in f for f in out["failures"])


# =====================================================================================================================
# 4. the coin-flip twins
# =====================================================================================================================
def _runs_of(W, N, p):
    g = engine.make_grid(p)
    T = engine.to_slots(W, N, g)
    return twins.rule_runs(T, g), g


def test_stock_swap_keeps_every_trade_but_its_stock():
    D, K = 90, 14
    U = np.ones((D, K))
    U[40:, 2] = 0.0
    U[:30, 5] = 0.0
    U[60:70, 9] = 0.0
    p = market_panel(D, K, seed=4, U=U, start="2023-06-01")
    W, N = _random_weights(p, 11, density=0.2)
    rule, g = _runs_of(W, N, p)
    assert rule.J > 40
    for match in ("none", "vol_quintile"):
        for seed in range(5):
            twin = twins.stock_swap(W, N, p, np.random.default_rng(seed), match=match)
            W2, N2 = twin
            run(W2, N2, p)                                  # the twin obeys section 3 (the universe rule included)
            T2 = engine.to_slots(W2, N2, g)
            T1 = engine.to_slots(W, N, g)
            np.testing.assert_allclose(T2.sum(axis=1), T1.sum(axis=1), atol=1e-12)   # same exposure, slot by slot
            assert ((T2 > 0).sum(axis=1) == (T1 > 0).sum(axis=1)).all()             # same number of positions
            moved, _ = _runs_of(W2, N2, p)
            assert twin.dropped == 0 and moved.J == rule.J
            mine = sorted(zip(rule.s0.tolist(), rule.s1.tolist(),
                              [tuple(rule.w[rule.offsets[j]:rule.offsets[j + 1]]) for j in range(rule.J)]))
            theirs = sorted(zip(moved.s0.tolist(), moved.s1.tolist(),
                                [tuple(moved.w[moved.offsets[j]:moved.offsets[j + 1]]) for j in range(moved.J)]))
            assert mine == theirs                       # every entry, exit and weight kept (and no key doubled up)
            assert (p.U[moved.entry_day, moved.key] == 1).all()
            assert (moved.key != rule.key).mean() > 0.5 if seed == 0 else True


def test_the_matched_twin_draws_from_the_rule_stocks_volatility_quintile():
    D, K = 120, 40
    beta = np.repeat([0.3, 0.7, 1.1, 1.5, 2.0], 8)
    p = market_panel(D, K, seed=5, beta=beta, market_vol=0.012, idio=0.006, start="2023-03-01")
    q = twins.vol_quintiles(p)
    assert set(np.unique(q[70])) == {1, 2, 3, 4, 5}
    assert np.bincount(q[70])[1:].tolist() == [8, 8, 8, 8, 8]
    W, N = np.zeros(p.o.shape), np.zeros(p.O.shape)
    for d in range(70, D - 1, 3):                      # two positions at a time, one calm and one jumpy
        calm, jumpy = int(np.argmin(np.where(q[d] > 0, q[d], 9))), int(np.argmax(q[d]))
        for k in (calm, jumpy):
            W[d, 5:p.n_bars[d], k] = 0.3
            N[d, k] = 0.3
            W[d + 1, :4, k] = 0.3
    rule, g = _runs_of(W, N, p)
    for seed in range(4):
        twin = twins.stock_swap(W, N, p, np.random.default_rng(seed))
        moved, _ = _runs_of(*twin, p)

        def quintiles(r):
            out = {}
            for a, b, k, day in zip(r.s0, r.s1, r.key, r.entry_day):
                out.setdefault((int(a), int(b)), []).append(int(q[day, k]))
            return {key: sorted(v) for key, v in out.items()}
        assert quintiles(moved) == quintiles(rule)        # every trade moved within its own quintile
    plain = twins.stock_swap(W, N, p, np.random.default_rng(0), match="none")
    moved, _ = _runs_of(*plain, p)
    assert len(set(q[moved.entry_day, moved.key].tolist())) > 2        # unmatched: any quintile


def test_the_fast_twin_scoring_equals_the_engine():
    D, K = 80, 9
    p = market_panel(D, K, seed=6, halts=[(20, 1), (21, 1), (33, 4), (50, 6)], stops=[(7, 60)],
                     events={(25, 2): (2.0, 0.0, 0.0), (40, 3): (1.0, 0.6, 0.0), (45, 5): (1.0, 0.0, 3.0)},
                     aux={"rf": np.full(D, 0.05)}, start="2024-02-01")
    W, N = _random_weights(p, 3, density=0.25, hold=10)
    costs = StockCostModel()
    g = engine.make_grid(p)
    T = engine.checked(W, N, p, g)
    runs = twins.rule_runs(T, g)
    mk = engine.make_market(p, costs, g)
    ev = twins._Evaluator(runs, mk)
    static = twins._static_eligible(runs, p, mk.has_daily)
    q = twins.vol_quintiles(p)
    for match in ("none", "vol_quintile"):
        keys = twins._assign_swaps(runs, static, 25, np.random.default_rng(1), match, q, ev.nxt, g.S)
        slow_seen = 0
        for row in keys:
            fast = ev.daily(row)
            W2, N2 = twins._materialize(runs, row, np.zeros(runs.J, dtype=np.int64), g)
            full = run(W2, N2, p, costs).daily_excess.to_numpy()
            np.testing.assert_allclose(fast, full, rtol=0, atol=1e-12)
            a, b = runs.s0, np.minimum(runs.s1 + 2, g.S + 1)
            kk = np.where(row >= 0, row, 0)
            slow_seen += int(((mk.nt_cum()[b, kk] - mk.nt_cum()[a, kk]) > 0)[row >= 0].sum())
        assert slow_seen > 0                            # the halts and the stop were exercised
    # the day-shuffle twin too, including a trade sold at the very last close and moved to an earlier day
    W[-1, :, :] = 0.0
    N[-1, :] = 0.0
    N[-2, :] = 0.0
    W[-1, 9:p.n_bars[-1], 0] = 0.05
    T = engine.checked(W, N, p, g)
    runs = twins.rule_runs(T, g)
    ev = twins._Evaluator(runs, mk)
    assert (runs.s1 == g.S - 1).any()
    for seed in range(8):
        k2, shift = twins._assign_shuffles(runs, p, g, mk.has_daily, np.random.default_rng(seed), ev.nxt)
        W2, N2 = twins._materialize(runs, k2, shift, g)
        np.testing.assert_allclose(ev.daily(k2, shift), run(W2, N2, p, costs).daily_excess.to_numpy(),
                                   rtol=0, atol=1e-12)


class _RandomPick(StockStrategy):
    """No information: on every other day it buys `n` keys drawn from a seeded generator at the close and sells
    them at the next close. Its twins should find nothing."""
    name = "random_pick"
    defaults = {"seed": 0, "n": 3}

    def weights(self, p):
        W, N = self._zeros(p)
        D = len(p.days)
        for d in range(0, D - 1, 2):
            rng = np.random.default_rng([self.params["seed"], int(p.days[d].toordinal())])
            pick = rng.choice(p.O.shape[1], size=self.params["n"], replace=False)
            N[d, pick] = 1.0 / self.params["n"]
            W[d + 1, :p.n_bars[d + 1], pick] = 1.0 / self.params["n"]
        return W, N


def test_twin_p_values_of_a_rule_with_no_edge_are_spread_out():
    p = market_panel(200, 30, seed=8, drift=0.0005, market_vol=0.01, idio=0.012, start="2022-06-01")
    pv = []
    for seed in range(20):
        rule = _RandomPick(seed=seed)
        W, N = rule.weights(p.for_rules())
        out = twins.twin_test(W, N, p, None, n=99, seed=seed)
        assert out["applicable"] and out["n_twins"] == 99 and out["match"] == "vol_quintile"
        pv.append(out["p_value"])
    pv = np.array(pv)
    assert (pv < 0.05).mean() <= 0.2 and pv.max() > 0.5 and pv.min() < 0.5 and pv.std() > 0.15, pv


class _Jumpy(StockStrategy):
    """Buys the three keys with the highest volatility over the 60 sessions before, every other day, at the close,
    and sells them at the next close. In a rising market that alone beats random stocks."""
    name = "jumpy"

    def weights(self, p):
        W, N = self._zeros(p)
        vol = twins.volatility(p)
        for d in range(60, len(p.days) - 1, 2):
            v = np.where(np.isfinite(vol[d]) & (p.U[d] == 1), vol[d], -1.0)
            pick = np.argsort(-v, kind="stable")[:3]
            N[d, pick] = 1.0 / 3
            W[d + 1, :p.n_bars[d + 1], pick] = 1.0 / 3
        return W, N


def test_a_jumpy_stock_rule_beats_unmatched_twins_but_not_matched_ones():
    beta = np.repeat([0.4, 0.8, 1.2, 1.6, 2.0], 10)
    p = market_panel(360, 50, seed=9, beta=beta, drift=0.003, market_vol=0.01, idio=0.01, start="2021-01-04")
    W, N = _Jumpy().weights(p.for_rules())
    out = twins.twin_test(W, N, p, None, n=199, seed=4)
    assert out["unmatched"]["p_value"] <= 0.02, out["unmatched"]
    assert out["p_value"] > 0.05, out
    summary = metrics.summarize(run(W, N, p))
    assert summary["trades"] > 300


def test_twin_test_is_not_applicable_when_nothing_can_differ():
    p = market_panel(30, 1, seed=1)
    W, N = np.zeros(p.o.shape), np.zeros(p.O.shape)
    out = twins.twin_test(W, N, p, None, n=10)
    assert out["applicable"] is False and math.isnan(out["p_value"])
    W[3:6, :, 0] = 0.5
    N[3:5, 0] = 0.5
    out = twins.twin_test(W, N, p, None, n=30)        # one key: every twin is the rule itself
    assert out["applicable"] is False and out["n_twins"] == 20
    with pytest.raises(ValueError):
        twins.twin_test(W, N, p, None, kind="time_shift")
    with pytest.raises(ValueError):
        twins.twin_test(W, N, p, None, match="sector")


def test_day_shuffle_trades_keeps_keys_and_moves_within_the_year():
    p = market_panel(150, 6, seed=2, start="2023-09-01")
    W, N = _random_weights(p, 5, density=0.1)
    rule, g = _runs_of(W, N, p)
    twin = twins.day_shuffle_trades(W, N, p, np.random.default_rng(0))
    run(*twin, p)
    moved, _ = _runs_of(*twin, p)
    assert moved.J + twin.dropped == rule.J
    years = p.days.year.to_numpy()
    for k in range(6):
        assert (moved.key == k).sum() <= (rule.key == k).sum()
    assert set(years[moved.entry_day]) <= set(years[rule.entry_day])
    out = twins.twin_test(W, N, p, None, n=30, kind="day_shuffle_trades")
    assert out["kind"] == "day_shuffle_trades" and out["applicable"]


def test_a_custom_twin_is_used_when_given():
    p = market_panel(40, 4, seed=3)
    W, N = _random_weights(p, 2)

    def null(view, rng):
        assert isinstance(view, panel_mod._RulesView)
        return np.roll(W, int(rng.integers(1, 5)), axis=0) * 0.0, np.zeros(view.O.shape)
    out = twins.twin_test(W, N, p, None, n=25, null_weights=null)
    assert out["kind"] == "custom" and out["applicable"] and out["twin_mean_annual"] == 0.0


# =====================================================================================================================
# 5. summary numbers, beta and alpha
# =====================================================================================================================
def test_alpha_and_beta_against_spy_are_recovered():
    rng = np.random.default_rng(3)
    x = rng.normal(0.0004, 0.01, 2000)
    y = 0.0002 + 1.5 * x + rng.normal(0, 0.002, 2000)
    alpha, beta, t = metrics.alpha_beta(y, x)
    assert abs(beta - 1.5) < 0.02 and abs(alpha - 0.0002) < 0.0001 and t > 2.5
    a2, b2, t2 = metrics.alpha_beta(rng.normal(0, 0.01, 500), x[:500])
    assert abs(b2) < 0.15 and abs(t2) < 3.5
    assert all(math.isnan(v) for v in metrics.alpha_beta(np.ones(5), np.ones(5)))


def test_summarize_reports_the_stock_fields():
    D, K = 60, 6
    spy = FundRef(*(np.full((D, B30), 400.0) for _ in range(6)), np.full(D, 400.0), np.full(D, 401.0),
                  np.random.default_rng(1).normal(0, 0.004, D), np.random.default_rng(2).normal(0.0005, 0.008, D))
    p = market_panel(D, K, seed=1, ref={"SPY": spy}, aux={"rf": np.full(D, 0.02)})
    W, N = _random_weights(p, 9)
    res = run(W, N, p)
    s = metrics.summarize(res)
    for name in ("sessions", "years", "mean_excess_annual", "gross_mean_excess_annual", "cost_annual", "sharpe",
                 "t_hac", "max_drawdown", "by_year", "exposure", "turnover_annual", "trades", "trades_per_day",
                 "win_rate", "avg_win", "avg_loss", "expectancy_per_trade", "median_trade", "avg_segments_held",
                 "avg_nights_held", "distinct_keys_traded", "share_of_pnl_top5_keys", "beta_spy", "alpha_annual",
                 "alpha_t"):
        assert name in s
    assert "avg_minutes_held" not in s
    assert s["trades"] == len(res.trades) and s["distinct_keys_traded"] == res.trades["key"].nunique()
    assert abs(s["avg_nights_held"] - res.trades["nights"].mean()) < 1e-12
    assert np.isfinite(s["beta_spy"]) and np.isfinite(s["alpha_t"])
    rfn = engine.rf_night(p)
    np.testing.assert_allclose(res.spy_excess.to_numpy(), (1 + spy.night - rfn) * (1 + spy.day) - 1)
    # pnl by key adds up to the uncompounded sum of the segments
    assert abs(res.pnl_by_key.sum() - (res.daily_gross_excess.sum() - res.daily_cost.sum())) < 1e-3
    if res.pnl_by_key.sum() > 0:
        top5 = res.pnl_by_key.sort_values(ascending=False).head(5).sum()
        assert abs(s["share_of_pnl_top5_keys"] - top5 / res.pnl_by_key.sum()) < 1e-12


# =====================================================================================================================
# 6. corporate actions
# =====================================================================================================================
def _closes(n=40, seed=0, price=37.0):
    """Raw closes with three made-up events, and the three adjusted closes Alpaca would give, rounded as Alpaca
    rounds them (to the cent above $1, four decimals below)."""
    rng = np.random.default_rng(seed)
    idx = pd.DatetimeIndex(_days(n))
    c = price * np.exp(np.cumsum(rng.normal(0, 0.01, n)))
    c = np.round(c, 2)
    split_day, div_day, spin_day = 10, 20, 30
    c[split_day:] = np.round(c[split_day:] / 1.5, 2)          # a 3-for-2 split
    split_f = np.where(np.arange(n) < split_day, 1 / 1.5, 1.0)
    div = 0.37
    div_f = np.where(np.arange(n) < div_day, 1 - div / c[div_day - 1], 1.0)
    spin_value = 2.5
    spin_f = np.where(np.arange(n) < spin_day, 1 - spin_value / c[spin_day - 1], 1.0)

    def alpaca_round(x):
        return np.where(x >= 1, np.round(x, 2), np.round(x, 4))
    c_split = alpaca_round(c * split_f)
    c_div = alpaca_round(c * div_f)
    c_all = alpaca_round(c * split_f * div_f * spin_f)
    return idx, c, c_split, c_div, c_all, (split_day, div_day, spin_day, div, spin_value)


def test_derive_finds_a_split_a_dividend_and_a_spin_off():
    idx, c, cs, cd, ca, (sd, dd, pd_, div, sv) = _closes()
    ev = actions.derive(pd.Series(c, idx), pd.Series(cs, idx), pd.Series(cd, idx), pd.Series(ca, idx))
    assert list(ev["date"]) == [idx[sd], idx[dd], idx[pd_]]
    assert ev.iloc[0]["split"] == 1.5
    assert abs(ev.iloc[1]["dividend"] - div) < 0.01
    assert abs(ev.iloc[2]["spin_value"] - sv) < 0.02
    assert ev.attrs["spin_offs_checked"]
    plain = actions.derive(pd.Series(c, idx), pd.Series(cs, idx), pd.Series(cd, idx))
    assert (plain["spin_value"] == 0).all() and plain.attrs["spin_offs_checked"] is False


@pytest.mark.parametrize("price", [1.05, 4.0, 12.0, 250.0])
def test_rounding_noise_alone_is_never_an_event(price):
    """Adjusted closes far below the raw price (a stock that later split 40 for 1) carry the most noise."""
    rng = np.random.default_rng(int(price * 100))
    n = 400
    idx = pd.DatetimeIndex(cal.sessions("2016-01-04", "2018-01-01")[:n])
    c = np.round(price * 40 * np.exp(np.cumsum(rng.normal(0, 0.02, n))), 2)
    factor = 1 / 40.0

    def alpaca_round(x):
        return np.where(x >= 1, np.round(x, 2), np.round(x, 4))
    cs = alpaca_round(c * factor)
    cd = alpaca_round(c * 0.999)
    ca = alpaca_round(c * factor * 0.999)
    ev = actions.derive(pd.Series(c, idx), pd.Series(cs, idx), pd.Series(cd, idx), pd.Series(ca, idx))
    assert ev.empty, ev


def test_split_ratios_snap_only_when_a_simple_ratio_explains_them():
    assert actions.split_ratio(4.0003, 25.0, 100.0) == 4.0
    assert actions.split_ratio(1.4999, 40.0, 60.0) == 1.5
    assert actions.split_ratio(0.1001, 300.0, 30.0) == 0.1
    assert actions.split_ratio(0.005, 26.24, 16.38) == 0.005               # Chesapeake's 1 for 200: no p/q <= 50
    assert abs(actions.split_ratio(1.011012, 318.97, 322.56) - 1.011012) < 1e-12   # a spin-off booked as a split
    assert actions.snap_ratio(20.0004) == 20.0


def test_corporate_actions_need_the_c_all_file(tmp_path, monkeypatch):
    if not (stocks.DAILY_DIR / "AAPL.csv.gz").exists():
        pytest.skip("the AAPL daily file is not stored")
    monkeypatch.setattr(stocks, "ALL_DIR", tmp_path)
    with pytest.raises(actions.MissingSpinOffData):
        actions.corporate_actions("AAPL")
    ev = actions.corporate_actions("AAPL", require_spin_offs=False)
    assert ev.attrs["spin_offs_checked"] is False and (ev["split"] != 1).any()


# ---------------------------------------------------------------- real data (daily and c_all files only)
def _need_daily(*keys):
    missing = [k for k in keys if not (stocks.DAILY_DIR / f"{k}.csv.gz").exists()]
    if missing:
        pytest.skip(f"daily files not stored: {missing}")


@pytest.mark.parametrize("key, day, ratio", [("AAPL", "2020-08-31", 4.0), ("TSLA", "2020-08-31", 5.0),
                                             ("NVDA", "2024-06-10", 10.0), ("AMZN", "2022-06-06", 20.0)])
def test_real_splits(key, day, ratio):
    _need_daily(key)
    ev = actions.corporate_actions(key, require_spin_offs=False)
    row = ev[ev["date"] == pd.Timestamp(day)]
    assert len(row) == 1 and row.iloc[0]["split"] == ratio


def test_real_aapl_dividends():
    _need_daily("AAPL")
    ev = actions.corporate_actions("AAPL", require_spin_offs=False).set_index("date")
    assert abs(ev.loc["2016-02-04", "dividend"] - 0.52) < 0.01
    assert abs(ev.loc["2020-08-07", "dividend"] - 0.82) < 0.01


@pytest.mark.parametrize("key", ["JNJ", "KO", "PG"])
def test_real_dividend_payers_show_about_four_a_year(key):
    _need_daily(key)
    ev = actions.corporate_actions(key, require_spin_offs=False)
    per_year = ev[ev["dividend"] > 0].groupby(ev["date"].dt.year).size()
    full_years = per_year.loc[2016:2025]
    assert len(full_years) == 10 and full_years.between(3, 5).all(), per_year.to_dict()
    assert full_years.mean() > 3.8


def test_real_spin_offs_among_ranked_keys_are_printed_for_a_hand_check(capsys):
    if not stocks.TOP_FILE.exists():
        pytest.skip("top200.csv is not stored")
    ranked = sorted(stocks.top200()["key"].unique())
    have = [k for k in ranked if (stocks.DAILY_DIR / f"{k}.csv.gz").exists() and actions.all_adjusted_path(k).exists()]
    if not have:
        pytest.skip("no c_all files stored yet")
    rows = []
    for key in have:
        ev = actions.corporate_actions(key)
        for r in ev[ev["spin_value"] > 0].itertuples():
            rows.append(f"{key:14s} {r.date.date()}  spin-off value per share {r.spin_value:9.4f}")
    with capsys.disabled():
        print(f"\nspin-offs the derivation finds among {len(have)} of {len(ranked)} keys ranked in the top 200 "
              f"(c_all stored), for a check by hand:")
        for line in rows:
            print("  " + line)
    assert len(rows) < 3 * len(have)                   # a sanity bound: spin-offs are rare


# =====================================================================================================================
# 7. the builder: 15-minute files to bars, the yearly cache, missing files
# =====================================================================================================================
def _bars15_file(path, rows):
    """rows: (New York wall-clock time 'YYYY-MM-DD HH:MM', o, h, l, c, v, n, vw)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    frame = pd.DataFrame(rows, columns=["t", "o", "h", "l", "c", "v", "n", "vw"])
    frame["t"] = pd.to_datetime(frame["t"]).dt.tz_localize("America/New_York").dt.tz_convert("UTC").dt.strftime(
        "%Y-%m-%dT%H:%M:%SZ")
    frame.to_csv(path, index=False, compression="gzip")


@pytest.fixture
def fake_store(tmp_path, monkeypatch):
    """15-minute files, their manifest and the bar cache in a temporary folder; no fund one-minute files."""
    bars15, cache, funds = tmp_path / "bars15", tmp_path / "cache", tmp_path / "funds"
    funds.mkdir()
    monkeypatch.setattr(stocks, "BARS15_DIR", bars15)
    monkeypatch.setattr(stocks, "MANIFEST15", tmp_path / "manifest15.json")
    monkeypatch.setattr(stocks, "ROOT", cache)
    monkeypatch.setattr(minute_store, "MINUTE_DIR", funds)

    def write(key, year, rows):
        _bars15_file(bars15 / key / f"{year}.csv.gz", rows)
        recorded = json.loads((tmp_path / "manifest15.json").read_text()) if (tmp_path / "manifest15.json").exists() else {}
        recorded[f"{key}/{year}"] = {"rows": len(rows)}
        (tmp_path / "manifest15.json").write_text(json.dumps(recorded))
    return write


AAPL_ROWS = [
    ("2024-03-04 09:30", 175.0, 176.0, 174.5, 175.5, 100, 5, 175.2),
    ("2024-03-04 09:45", 175.5, 177.0, 175.0, 176.5, 300, 7, 176.0),
    ("2024-03-04 10:15", 176.4, 176.8, 176.1, 176.6, 50, 2, 176.5),      # bar 1 has only its second half
    ("2024-03-04 15:45", 177.0, 177.2, 176.9, 177.1, 80, 4, 177.05),     # the last bar
    ("2024-03-04 16:00", 177.1, 177.1, 177.1, 177.1, 9, 1, 177.1),       # the closing print: not a session bar
    ("2024-11-29 12:45", 230.0, 230.5, 229.9, 230.2, 70, 3, 230.1),     # the last bar of an early close
    ("2024-11-29 13:00", 230.2, 230.3, 230.1, 230.2, 20, 1, 230.2),     # after the early close: dropped
    ("2024-03-09 10:00", 1.0, 1.0, 1.0, 1.0, 1, 1, 1.0),                 # a Saturday: dropped
]


def test_thirty_minute_bars_are_two_fifteen_minute_bars(fake_store):
    fake_store("AAPL", 2024, AAPL_ROWS)
    data = panel_mod.load_year_bars(2024, 30)
    days = pd.DatetimeIndex(pd.to_datetime(data["days"], unit="s"))
    k = list(data["keys"]).index("AAPL")
    d = days.get_loc(pd.Timestamp("2024-03-04"))
    assert data["k_o"][d, 0, k] == 175.0 and data["k_h"][d, 0, k] == 177.0 and data["k_l"][d, 0, k] == 174.5
    assert data["k_c"][d, 0, k] == 176.5 and data["k_v"][d, 0, k] == 400 and data["k_n"][d, 0, k] == 12
    assert abs(data["k_vw"][d, 0, k] - (175.2 * 100 + 176.0 * 300) / 400) < 1e-12
    assert data["k_o"][d, 1, k] == 176.4 and data["k_v"][d, 1, k] == 50
    assert data["k_c"][d, 12, k] == 177.1 and data["k_v"][d, 12, k] == 80          # the 16:00 print is not in it
    assert np.isnan(data["k_o"][d, 2:12, k]).all() and (data["k_v"][d, 2:12, k] == 0).all()
    e = days.get_loc(pd.Timestamp("2024-11-29"))
    assert data["k_c"][e, 6, k] == 230.2 and data["k_v"][e, 6, k] == 70 and np.isnan(data["k_o"][e, 7:, k]).all()
    d15 = panel_mod.load_year_bars(2024, 15)
    assert d15["k_o"][d, 1, k] == 175.5 and d15["k_c"][d, 0, k] == 175.5 and d15["k_o"][d.__int__(), 25, k] == 177.0


def test_the_bar_cache_is_reused_and_rebuilt_when_an_input_changes(fake_store):
    fake_store("AAPL", 2024, AAPL_ROWS)
    panel_mod.load_year_bars(2024, 30)
    path = stocks.ROOT / "bars30" / "2024.npz"
    first = path.stat().st_mtime_ns
    panel_mod.load_year_bars(2024, 30)
    assert path.stat().st_mtime_ns == first                     # from the cache
    changed = [list(r) for r in AAPL_ROWS]
    changed[0][4] = 175.25
    fake_store("AAPL", 2024, changed)
    data = panel_mod.load_year_bars(2024, 30)
    assert path.stat().st_mtime_ns != first and data["k_c"][np.searchsorted(
        data["days"], pd.Timestamp("2024-03-04").value // 10**9), 0, 0] == 176.5
    assert data["k_l"][np.searchsorted(data["days"], pd.Timestamp("2024-03-04").value // 10**9), 0, 0] == 174.5
    fake_store("MSFT", 2024, AAPL_ROWS[:2])                     # a new key that year also rebuilds it
    assert "MSFT" in list(panel_mod.load_year_bars(2024, 30)["keys"])


def test_the_builder_refuses_missing_files_unless_told(fake_store, tmp_path, monkeypatch):
    _need_daily("AAPL")
    if not actions.all_adjusted_path("AAPL").exists():
        pytest.skip("the AAPL c_all file is not stored")
    fake_store("AAPL", 2024, AAPL_ROWS)
    with pytest.raises(panel_mod.MissingStockData, match="fund"):
        panel_mod.build_stock_panel("2024-03-04", "2024-03-08", keys=["AAPL"])
    p = panel_mod.build_stock_panel("2024-03-04", "2024-03-08", keys=["AAPL"], allow_missing=True)
    assert any("fund" in m for m in p.meta["missing"]) and p.meta["spin_offs_checked"] is True
    daily = stocks.load_daily("AAPL").reindex(p.days)
    np.testing.assert_allclose(p.O[:, 0], daily["o"].to_numpy())
    np.testing.assert_allclose(p.C[:, 0], daily["c"].to_numpy())
    assert p.o[0, 0, 0] == 175.0 and p.c[0, 0, 0] == 176.5 and p.v[0, 0, 0] == 400
    prev = stocks.load_daily("AAPL")["c"].loc[:"2024-03-01"].iloc[-1]
    assert abs(p.night[0, 0] - (daily["o"].iloc[0] / prev - 1)) < 1e-12      # the first night from the file
    assert (p.U[:, 0] == 1).all() and (p.rank[:, 0] >= 1).all() and p.sector[0, 0] in range(9)
    assert set(panel_mod.CALENDAR_FLAGS) <= set(p.known) and {"exdate", "added", "removed"} <= set(p.known)
    assert p.aux["rf"].shape == (5,) and (p.aux["rf"] > 0.03).all() and np.isfinite(p.aux["VIX"]).all()
    assert set(p.ref) == set(panel_mod.FUNDS) and np.isfinite(p.ref["SPY"].C).all()
    monkeypatch.setattr(stocks, "ALL_DIR", tmp_path / "no_c_all")
    with pytest.raises(panel_mod.MissingStockData, match="c_all"):
        panel_mod.build_stock_panel("2024-03-04", "2024-03-08", keys=["AAPL"])
    p2 = panel_mod.build_stock_panel("2024-03-04", "2024-03-08", keys=["AAPL"], allow_missing=True)
    assert p2.meta["spin_offs_checked"] is False and any("c_all" in m for m in p2.meta["missing"])
    monkeypatch.setattr(panel_mod, "MAX_PANEL_BYTES", 10_000)
    with pytest.raises(panel_mod.PanelTooLarge):
        panel_mod.build_stock_panel("2024-03-04", "2024-03-08", keys=["AAPL"], allow_missing=True)
    with pytest.raises(MemoryError):
        panel_mod.build_stock_panel("2024-03-04", "2024-03-08", keys=["AAPL"], allow_missing=True)


def test_the_universe_follows_the_monthly_top_200_and_the_spells():
    if not stocks.TOP_FILE.exists():
        pytest.skip("top200.csv is not stored")
    days = cal.sessions("2022-05-02", "2022-07-29")
    table = stocks.spells()
    top = stocks.top200()
    keys, U, rank = panel_mod._universe(days, table, top)
    k = keys.index("FB_20220608")                     # Facebook's spell ended on 2022-06-08 (renamed META)
    assert U[days.get_loc(pd.Timestamp("2022-06-08")), k] == 1 and U[days.get_loc(pd.Timestamp("2022-06-09")), k] == 0
    may = top[(top["month"] == "2022-05")]
    assert U[0].sum() == len(may) == 200
    r = int(may.loc[may["key"] == "AAPL", "rank"].iloc[0])
    assert rank[0, keys.index("AAPL")] == r


def _recorded15(*names) -> bool:
    if not stocks.MANIFEST15.exists():
        return False
    recorded = json.loads(stocks.MANIFEST15.read_text())
    return all(n in recorded and (stocks.BARS15_DIR / f"{n}.csv.gz").exists() for n in names)


def test_a_real_panel_from_the_15_minute_files():
    """Real data, bookkeeping only (no rule is computed): bars against the daily bars, actions, universe, sector."""
    keys = ["AAPL", "ABBV", "XOM"]
    funds_ok = all((minute_store.MINUTE_DIR / f / "2016.csv.gz").exists() for f in panel_mod.FUNDS)
    if not (_recorded15(*(f"{k}/2016" for k in keys)) and funds_ok and
            all(actions.all_adjusted_path(k).exists() for k in keys)):
        pytest.skip("the 2016 15-minute files, fund minute files or c_all files are not all stored yet")
    p = panel_mod.build_stock_panel("2016-04-01", "2016-06-30", keys=keys)
    assert p.meta["missing"] == [] and p.meta["spin_offs_checked"]
    assert p.o.shape == (len(p.days), 13, 3) and (p.n_bars == 13).all()
    first_open = p.o[:, 0, :]
    rows = np.arange(len(p.days))
    last_close = p.c[rows, p.n_bars - 1, :]
    assert np.nanmax(np.abs(first_open / p.O - 1)) < 0.01
    assert np.nanmax(np.abs(last_close / p.C - 1)) < 0.01
    aapl = p.keys.index("AAPL")
    ex = p.days.get_loc(pd.Timestamp("2016-05-05"))                 # AAPL went ex-dividend ($0.57)
    assert abs(p.dividend[ex, aapl] - 0.57) < 0.01 and p.known["exdate"][ex, aapl] == 1
    assert abs(p.night[ex, aapl] - (p.O[ex, aapl] / (p.C[ex - 1, aapl] - p.dividend[ex, aapl]) - 1)) < 1e-12
    assert (p.U[:, aapl] == 1).all() and (p.rank[:, aapl] <= 3).all()
    april, june = p.days.month == 4, p.days.month == 6
    assert (p.sector[april] == -1).all()            # fewer than 80 sessions of 2016 before April's first session
    assert (p.sector[june] >= 0).all()              # 102 sessions in common before June's
    assert panel_mod.SECTOR_FUNDS[p.sector[june, aapl][0]] == "XLK"
    assert panel_mod.SECTOR_FUNDS[p.sector[june, p.keys.index("XOM")][0]] == "XLE"
    assert np.isfinite(p.ref["SPY"].o[:, 0]).all() and np.isfinite(p.ref["SPY"].night).all()
    res = run(np.zeros(p.o.shape), np.zeros(p.O.shape), p)
    assert (res.daily_excess == 0).all()


def test_the_strategy_base_class():
    class Rule(StockStrategy):
        name = "rule"
        defaults = {"x": 1}

        def weights(self, p):
            return self._zeros(p)
    with pytest.raises(ValueError, match="unknown"):
        Rule(y=2)
    r = Rule(x=3)
    p = market_panel(5, 2, seed=0)
    W, N = r.weights(p.for_rules())
    assert W.shape == p.o.shape and N.shape == p.O.shape and r.bar_minutes == 30
    assert r.describe()["params"] == {"x": 3} and r.null_weights(p, None) is None


# =====================================================================================================================
# 8. the corrections table (section 1b, since version 1.2)
# =====================================================================================================================
def _need_corrections():
    if not actions.CORRECTIONS_FILE.exists():
        pytest.skip("data/reference/sp500/action_corrections.csv is not stored")


@pytest.mark.parametrize("key, day, split, spin", [("CSX", "2021-06-29", 3.0, 0.0),
                                                   ("UTX_20200402", "2020-04-03", 1.0, 35.625),
                                                   ("RTX", "2020-04-03", 1.0, 35.625),
                                                   ("YUM", "2016-11-01", 1.0, 24.181)])
def test_corrections_override_the_derived_split_and_spin_value(key, day, split, spin):
    _need_corrections()
    _need_daily(key)
    ev = actions.corporate_actions(key, require_spin_offs=False)
    row = ev[ev["date"] == pd.Timestamp(day)]
    assert len(row) == 1
    row = row.iloc[0]
    assert row["split"] == split and row["spin_value"] == spin and row["corrected"] and row["method"]
    assert not ev.loc[ev["date"] != pd.Timestamp(day), "corrected"].any()
    assert (ev.loc[~ev["corrected"], "method"] == "").all()
    assert ev.attrs["corrections_sha"] == actions.corrections_sha()


def test_apply_corrections_keeps_the_dividend_and_adds_missing_events(tmp_path):
    idx = _days(10)
    derived = pd.DataFrame({"date": [idx[2], idx[6]], "split": [1.0, 0.5], "dividend": [0.41, 0.0],
                            "spin_value": [0.0, 0.0], "corrected": [False, False], "method": ["", ""]})
    table = pd.DataFrame({"key": ["ZZZ", "ZZZ", "OTHER"], "date": [idx[2], idx[8], idx[2]],
                          "split": [1.0, 3.0, 2.0], "spin_value": [5.5, 0.0, 0.0],
                          "method": ["night set to SPY's night", "split ratio", "x"], "note": ["", "", ""]})
    out = actions.apply_corrections(derived, "ZZZ", table)
    assert list(out.columns) == actions.COLUMNS
    assert list(out["date"]) == [idx[2], idx[6], idx[8]]
    first, middle, last = (out.iloc[i] for i in range(3))
    assert (first["split"], first["dividend"], first["spin_value"], first["corrected"]) == (1.0, 0.41, 5.5, True)
    assert (middle["split"], middle["corrected"], middle["method"]) == (0.5, False, "")
    assert (last["split"], last["dividend"], last["spin_value"], last["method"]) == (3.0, 0.0, 0.0, "split ratio")
    assert actions.apply_corrections(derived, "NOT_LISTED", table).equals(derived)


def test_the_panel_night_follows_the_corrections(fake_store):
    _need_corrections()
    from qlab.data import store as fund_store
    from qlab.intraday.panel import exact_daily_returns
    table = actions.corrections().set_index(["key", "date"])
    spy_night = exact_daily_returns(fund_store.load("SPY"))[0]
    for key, day, a, b in [("CSX", "2021-06-29", "2021-06-24", "2021-07-02"),
                           ("RTX", "2020-04-03", "2020-03-31", "2020-04-08"),
                           ("UTX_20200402", "2020-04-03", "2020-03-31", "2020-04-08"),
                           ("YUM", "2016-11-01", "2016-10-27", "2016-11-04")]:
        _need_daily(key)
        p = panel_mod.build_stock_panel(a, b, keys=[key], allow_missing=True)
        i = p.days.get_loc(pd.Timestamp(day))
        row = table.loc[(key, pd.Timestamp(day))]
        implied = p.O[i, 0] / ((p.C[i - 1, 0] - p.dividend[i, 0] - row["spin_value"]) / row["split"]) - 1
        assert p.split[i, 0] == row["split"] and p.spin_value[i, 0] == row["spin_value"]
        assert abs(p.night[i, 0] - implied) < 1e-12 and abs(p.night[i, 0]) < 0.05
        assert p.known["exdate"][i, 0] == 1 and p.meta["corrections_sha"] == actions.corrections_sha()
        if "SPY's night" in row["method"]:
            assert abs(p.night[i, 0] - spy_night.loc[pd.Timestamp(day)]) < 1e-4


def test_a_changed_corrections_table_is_read_again(tmp_path, monkeypatch):
    _need_corrections()
    _need_daily("YUM")
    copy_path = tmp_path / "action_corrections.csv"
    copy_path.write_text(actions.CORRECTIONS_FILE.read_text())
    monkeypatch.setattr(actions, "CORRECTIONS_FILE", copy_path)
    before = actions.corrections_sha()
    assert actions.corporate_actions("YUM", require_spin_offs=False).set_index("date").loc["2016-11-01",
                                                                                           "spin_value"] == 24.181
    copy_path.write_text(copy_path.read_text().replace("YUM,2016-11-01,1.0,24.181", "YUM,2016-11-01,1.0,24.0"))
    assert actions.corrections_sha() != before
    ev = actions.corporate_actions("YUM", require_spin_offs=False).set_index("date")
    assert ev.loc["2016-11-01", "spin_value"] == 24.0 and ev.attrs["corrections_sha"] != before


# =====================================================================================================================
# 9. the cost of a trade at the official open (section 5, version 1.4; version 1.2 kept for round 1)
# =====================================================================================================================
SPREADS = {"BTH": {"open": {"2016": 9.0}, "rest": {"2016": 0.6, "2018": 1.0}},      # open and rest
           "OPN": {"open": {"2017": 3.0}},                                         # only a quoted open
           "RST": {"rest": {"2018": 0.8}},                                         # only rest
           "LOW": {"open": {"2016": 5.0}, "rest": {"2016": 0.05}}}                  # rest below the floor


def _cost_panel():
    days = pd.DatetimeIndex(["2016-06-01", "2017-06-01", "2018-06-01"])       # one session in each year
    keys = ["BTH", "OPN", "NON", "RST", "LOW"]
    o = np.full((3, B30, len(keys)), 50.0)
    O = np.array([[50.0, 40.0, 25.0, 80.0, 100.0]] * 3)
    return StockPanel(days, keys, o, o, o, o, np.ones_like(o), O, O.copy(), B30)


def test_a_trade_at_the_open_pays_what_the_close_pays():
    p = _cost_panel()
    m = StockCostModel(half_spread_table=SPREADS)
    assert m.open_rule == "rest_like_close" == StockCostModel().open_rule
    at_open, rest = m.rates(p)
    bp = 1e-4
    np.testing.assert_allclose(at_open, rest, rtol=0, atol=0)                  # the open is charged like the close
    # the key's rest for the year, the nearest sampled year otherwise, the earlier on a tie (2017: 2016's 0.6)
    np.testing.assert_allclose(rest[:, 0], np.array([0.6, 0.6, 1.0]) * bp + 0.35 * bp)
    # no measured rest (only a quoted open, or nothing): half a cent over the open, as at the close
    np.testing.assert_allclose(rest[:, 1], 0.5 * 0.01 / 40.0 + 0.35 * bp)
    np.testing.assert_allclose(rest[:, 2], 0.5 * 0.01 / 25.0 + 0.35 * bp)
    np.testing.assert_allclose(rest[:, 3], (0.8 + 0.35) * bp)
    np.testing.assert_allclose(rest[:, 4], (0.15 + 0.35) * bp)                 # below the floor: the floor
    side = m.side_cost(p)
    assert np.allclose(side, rest[:, None, :])


def test_the_quoted_open_charge_of_version_1_2_is_still_available():
    p = _cost_panel()
    m = StockCostModel(half_spread_table=SPREADS, open_rule="quoted_open")
    at_open, rest = m.rates(p)
    bp = 1e-4
    np.testing.assert_allclose(at_open[:, 0], (9.0 + 0.35) * bp)              # the quoted 09:31 half-spread
    np.testing.assert_allclose(at_open[:, 1], (3.0 + 0.35) * bp)
    np.testing.assert_allclose(at_open[:, 2], 0.5 * 0.01 / 25.0 + 0.35 * bp)  # neither: half a cent
    np.testing.assert_allclose(at_open[:, 3], (0.8 + 0.35) * bp)              # as round 1 ran: else the rest value
    np.testing.assert_allclose(rest, StockCostModel(half_spread_table=SPREADS).rates(p)[1])   # later bars unchanged
    side = m.side_cost(p)
    assert np.allclose(side[:, 0], at_open) and np.allclose(side[:, 1:], rest[:, None, :])
    with pytest.raises(ValueError, match="open_rule"):
        StockCostModel(open_rule="auction")


def test_scaled_keeps_the_open_rule_and_doubles_every_rate():
    p = _cost_panel()
    for rule in ("rest_like_close", "quoted_open"):
        m = StockCostModel(half_spread_table=SPREADS, open_rule=rule, sources={"spreads": {"sha": "x"}})
        m2 = m.scaled(2.0)
        assert m2.open_rule == rule and m2.sources == m.sources and m2.half_spread_table == SPREADS
        for a, b in zip(m.rates(p), m2.rates(p)):
            np.testing.assert_allclose(b, 2.0 * a, rtol=1e-15)
    m2.half_spread_table["BTH"]["rest"]["2016"] = 99.0
    assert SPREADS["BTH"]["rest"]["2016"] == 0.6                              # a deep copy


def test_measured_loads_the_spread_table_and_records_the_rule(tmp_path, monkeypatch):
    spreads = tmp_path / "half_spread_bps_stocks.json"
    spreads.write_text(json.dumps({"note": "test", "keys": SPREADS}))
    auction = tmp_path / "open_auction_bps_stocks.json"
    auction.write_text("this file is evidence, not a cost: reading it would fail")
    from qlab.data import stocks as stockdata
    monkeypatch.setattr(stockdata, "AUCTION_SUMMARY", auction)
    p = _cost_panel()
    m = StockCostModel.measured(spreads)
    assert m.open_rule == "rest_like_close" and set(m.sources) == {"spreads"} and m.sources["spreads"]["sha"]
    np.testing.assert_allclose(m.rates(p)[0], StockCostModel(half_spread_table=SPREADS).rates(p)[0])
    old = StockCostModel.measured(spreads, open_rule="quoted_open")
    np.testing.assert_allclose(old.rates(p)[0], StockCostModel(half_spread_table=SPREADS,
                                                                open_rule="quoted_open").rates(p)[0])
    with pytest.raises(FileNotFoundError):
        StockCostModel.measured(tmp_path / "no_spreads.json")


def test_the_engine_charges_the_open_like_the_close():
    days = _days(3)
    o = np.full((3, B30, 1), 50.0)
    O = np.full((3, 1), 50.0)
    p = StockPanel(days, ["BTH"], o, o, o, o, np.ones_like(o), O, O.copy(), B30)
    table = {"BTH": {"open": {str(days[0].year): 9.0}, "rest": {str(days[0].year): 0.6}}}
    W = np.zeros(p.o.shape)
    N = np.zeros(p.O.shape)
    W[1, :, 0] = 0.5                                     # bought at the official open of day 1, sold at its close
    bp = 1e-4
    for rule, open_bps in (("rest_like_close", 0.6), ("quoted_open", 9.0)):
        res = run(W, N, p, StockCostModel(half_spread_table=table, open_rule=rule))
        assert abs(res.daily_cost.iloc[1] - 0.5 * (open_bps + 0.35) * bp) < 1e-15     # the open
        assert abs(res.daily_cost.iloc[2] - 0.5 * (0.6 + 0.35) * bp) < 1e-15          # the close, the next night
        t = res.trades.iloc[0]
        assert abs(t.ret - (t.gross - (open_bps + 0.35) * bp - (0.6 + 0.35) * bp)) < 1e-15


# =====================================================================================================================
# 10. the funds' official open and close on the bars' raw scale (engine notes P15)
# =====================================================================================================================
def test_later_splits_put_a_split_adjusted_daily_file_back_on_the_raw_scale():
    idx = pd.DatetimeIndex(["2024-01-02", "2024-01-03", "2024-01-04", "2024-01-05", "2024-01-08"])
    frame = pd.DataFrame({"open": [50.0, 50.5, 51.0, 51.5, 52.0], "split": [0.0, 2.0, np.nan, 1.5, 1.0]}, index=idx)
    # a row's factor is the product of the split ratios of every later row (0 and blank: no split)
    assert panel_mod._later_splits(frame).tolist() == [3.0, 1.5, 1.5, 1.0, 1.0]
    assert panel_mod._later_splits(frame.drop(columns="split")).tolist() == [1.0] * 5


def test_a_fund_whose_bars_and_daily_prices_differ_in_scale_is_refused():
    D = 6
    n_bars = np.array([B30] * 5 + [7])                                # an early close on the last day
    o = np.full((D, B30), 50.0)
    c = np.full((D, B30), 50.2)
    O, C = np.full(D, 50.0), np.full(D, 50.2)
    v = np.ones((D, B30))
    panel_mod._check_fund_scale("XLU", FundRef(o, o, o, c, v, o, O, C, np.zeros(D), C / O - 1), n_bars)
    halved = FundRef(o, o, o, c, v, o, O / 2, C / 2, np.zeros(D), C / O - 1)   # a 2-for-1 split adjusted away
    with pytest.raises(panel_mod.FundScaleError, match="XLU"):
        panel_mod._check_fund_scale("XLU", halved, n_bars)
    none = np.full((D, B30), np.nan)
    panel_mod._check_fund_scale("XLU", FundRef(none, none, none, none, v * 0, none, O / 2, C / 2, np.zeros(D),
                                               C / O - 1), n_bars)          # no bars: nothing to compare


def test_the_real_sector_funds_have_bars_on_the_scale_of_their_official_prices():
    """Five sector funds split 2-for-1 on 2025-12-05 and the daily files are split-adjusted; the bars are raw."""
    keys = ["AAPL", "ABBV", "XOM"]
    funds_ok = all((minute_store.MINUTE_DIR / f / "2016.csv.gz").exists() for f in panel_mod.FUNDS)
    if not (_recorded15(*(f"{k}/2016" for k in keys)) and funds_ok and
            all(actions.all_adjusted_path(k).exists() for k in keys)):
        pytest.skip("the 2016 15-minute files, fund minute files or c_all files are not all stored yet")
    p = panel_mod.build_stock_panel("2016-04-01", "2016-06-30", keys=keys)
    rows = np.arange(len(p.days))
    for name in panel_mod.SECTOR_FUNDS:
        f = p.ref[name]
        for gap in (np.abs(f.o[:, 0] / f.O - 1), np.abs(f.c[rows, p.n_bars - 1] / f.C - 1)):
            assert np.nanmedian(gap) < 0.002 and np.nanmax(gap) < 0.02, name
    assert 45 < p.ref["XLU"].O[0] < 55                  # XLU traded near $49 on 2016-04-01, not near $24.70
    assert 20 < p.ref["XLF"].O[0] < 25                  # XLF before the real-estate spin-off of 2016-09-19 (1.231)


# =====================================================================================================================
# 11. conventions 1.5: bars that stop early, and daily bars with no volume (engine notes P16, P17)
# =====================================================================================================================
def test_a_daily_bar_with_a_price_but_no_volume_is_a_placeholder():
    idx = pd.DatetimeIndex(["2024-03-04", "2024-03-05", "2024-03-06", "2024-03-07"])
    frame = pd.DataFrame({"o": [10.0, 10.0, 10.0, np.nan], "c": [10.1, 10.0, 10.0, np.nan],
                          "v": [5e5, 0.0, np.nan, 0.0]}, index=idx)
    assert panel_mod.no_volume(frame).tolist() == [False, True, True, False]     # no price: already no daily bar
    assert panel_mod.no_volume(frame.iloc[:0]).tolist() == []


def _late_panel(bar_minutes, rows_by_key, days, has_daily=None):
    """A panel whose key k has a trade in exactly the bars rows_by_key[k][d] of day d (a list of bar numbers)."""
    B = 390 // bar_minutes
    D, K = len(days), len(rows_by_key)
    n_bars = np.array([(210 if cal.is_early_close(d) else 390) // bar_minutes for d in days])
    o = np.full((D, B, K), np.nan)
    for k, per_day in enumerate(rows_by_key):
        for d, bars in enumerate(per_day):
            o[d, bars, k] = 50.0
    O = np.full((D, K), 50.0) if has_daily is None else np.where(has_daily, 50.0, np.nan)
    v = np.where(np.isfinite(o), 100.0, 0.0)
    return StockPanel(days, [f"K{k}" for k in range(K)], o, o, o, o, v, O, O.copy(), n_bars, bar_minutes=bar_minutes)


def test_bars_that_stop_early_are_found_on_both_grids():
    days = pd.DatetimeIndex(["2024-11-27", "2024-11-29"])                # a full session, then a 13:00 close
    assert not cal.is_early_close(days[0]) and cal.is_early_close(days[1])
    keys = [[list(range(0, 11)), list(range(0, 5))],                    # stops at 15:00 / 12:00: early on both days
            [list(range(0, 12)), list(range(0, 6))],                    # a trade in bar n_bars - 2: not early
            [[12], [6]],                                                # only the last bar: not early
            [[], []]]                                                   # a daily bar and no bars at all
    p = _late_panel(30, keys, days)
    assert p.close_bars().tolist() == [12, 6]
    np.testing.assert_array_equal(panel_mod.bars_stop_early(p), [[True, False, False, True], [True, False, False, True]])
    no_daily = _late_panel(30, keys, days, has_daily=np.zeros((2, 4), dtype=bool))
    assert not panel_mod.bars_stop_early(no_daily).any()                 # no daily bar: the rule is not needed
    # 15-minute bars: the last bar that ends by 15:45 is 15:30-15:45 (bar 24 of 26; bar 12 of 14 on an early close)
    p15 = _late_panel(15, [[list(range(0, 24)), list(range(0, 12))], [list(range(0, 25)), list(range(0, 13))]], days)
    assert p15.close_bars().tolist() == [25, 13]
    np.testing.assert_array_equal(panel_mod.bars_stop_early(p15), [[True, False], [True, False]])


def test_clearing_a_key_day_empties_every_bar_field():
    days = _days(2)
    p = _late_panel(30, [[list(range(0, 5)), list(range(0, 13))], [list(range(0, 13)), list(range(0, 13))]], days)
    p.n[:] = np.where(np.isfinite(p.o), 3.0, 0.0)
    mask = np.array([[True, False], [False, False]])
    assert panel_mod._clear_bars(p, mask) == 1
    for name in ("o", "h", "l", "c", "vw"):
        assert np.isnan(getattr(p, name)[0, :, 0]).all()
    assert (p.v[0, :, 0] == 0).all() and (p.n[0, :, 0] == 0).all()
    assert np.isfinite(p.o[1, :, 0]).all() and np.isfinite(p.o[0, :, 1]).all() and p.O[0, 0] == 50.0


def _week_rows():
    """Fake 15-minute rows for AAPL, 2024-03-04 to 03-08: Monday normal, Tuesday's bars stop at 11:00, Wednesday
    without bars (its daily bar is made a no-volume placeholder), Thursday and Friday normal."""
    rows = [r for r in AAPL_ROWS if r[0].startswith("2024-03-04")]
    rows += [("2024-03-05 09:30", 170.0, 171.0, 169.5, 170.5, 900, 20, 170.2),
             ("2024-03-05 10:45", 170.5, 170.9, 170.1, 170.6, 300, 9, 170.5)]
    for day in ("2024-03-07", "2024-03-08"):
        rows += [(f"{day} 09:30", 170.0, 171.0, 169.0, 170.4, 800, 20, 170.1),
                 (f"{day} 15:30", 170.4, 170.8, 170.2, 170.6, 500, 12, 170.5)]
    return rows


def test_a_built_panel_applies_both_rules_and_a_held_position_takes_the_gap(fake_store, monkeypatch):
    _need_daily("AAPL")
    if not actions.all_adjusted_path("AAPL").exists():
        pytest.skip("the AAPL c_all file is not stored")
    fake_store("AAPL", 2024, _week_rows())
    real = stocks.load_daily

    def placeholder(key):
        frame = real(key).copy()
        if key == "AAPL":
            frame.loc[pd.Timestamp("2024-03-06"), "v"] = 0.0          # a halt day's placeholder bar
        return frame
    monkeypatch.setattr(stocks, "load_daily", placeholder)
    p = panel_mod.build_stock_panel("2024-03-04", "2024-03-08", keys=["AAPL"], allow_missing=True)
    daily = real("AAPL").reindex(p.days)
    assert p.meta["conventions"] == "1.6"
    # Wednesday: no daily bar at all, so nothing can be traded and nothing is valued at the placeholder
    assert np.isnan(p.O[2, 0]) and np.isnan(p.C[2, 0]) and not p.has_daily()[2, 0]
    assert np.isnan(p.night[3, 0]) and np.isnan(p.o[2, :, 0]).all()
    assert p.meta["no_volume_days"]["universe_cases"] == [["AAPL", "2024-03-06"]]
    assert p.meta["no_volume_days"]["key_days"] == 1 and p.meta["no_volume_days"]["universe_key_days"] == 1
    # Tuesday: the bars stop at 11:00, so all of them are missing; the daily open and close stay
    assert np.isnan(p.o[1, :, 0]).all() and (p.v[1, :, 0] == 0).all() and (p.n[1, :, 0] == 0).all()
    assert p.O[1, 0] == daily["o"].iloc[1] and p.C[1, 0] == daily["c"].iloc[1]
    assert p.meta["bars_stopped_early"]["universe_cases"] == [["AAPL", "2024-03-05"]]
    assert p.meta["bars_stopped_early"]["with_earlier_bars"] == 1
    # its daily volume is AAPL's real one, near its usual: not an outage (1.6), so the daily bar is kept
    assert p.meta["outage_days"]["key_days"] == 0 and p.meta["outage_days"]["by_date"] == {}
    for d in (0, 3, 4):                                                  # the normal days keep their bars
        assert np.isfinite(p.o[d, :, 0]).any()
    # bought at Tuesday's close, to be sold at Wednesday's close: the halt carries it to Thursday's open
    W, N = np.zeros(p.o.shape), np.zeros(p.O.shape)
    N[1, 0] = 0.5
    W[2, :, 0] = 0.5
    res = run(W, N, p)
    assert len(res.trades) == 1
    t = res.trades.iloc[0]
    assert t.entry_day == p.days[1] and t.exit_day == p.days[3] and t.exit_at == 0
    expected = daily["o"].iloc[3] / daily["c"].iloc[1] - 1                # the move across the gap, at the next open
    assert abs(t.gross - expected) < 1e-12
    # on the halt day the held half earns nothing (not the placeholder's move): before the entry's cost, which is
    # booked that day, its excess is minus the night's rf
    assert abs(float(res.daily_excess.iloc[2] + res.daily_cost.iloc[2]) + 0.5 * engine.rf_night(p)[2]) < 1e-15


def _real_panel_or_skip(*args, **kwargs):
    try:
        return panel_mod.build_stock_panel(*args, **kwargs)
    except (panel_mod.MissingStockData, FileNotFoundError, OSError) as exc:
        pytest.skip(f"the files for this real case are not stored: {exc}")


def test_the_real_2021_10_25_outage():
    """On 2021-10-25 the 15-minute bars of 119 universe keys end in the morning, and their daily bars carry about 9% of
    their usual volume (1.6): those key-days have no daily bar either. The other keys are untouched."""
    if not (stocks.MANIFEST15.exists() and stocks.TOP_FILE.exists()):
        pytest.skip("the 15-minute files or the top-200 table are not stored")
    p = _real_panel_or_skip("2021-10-25", "2021-10-26")
    assert p.meta["bars_stopped_early"]["universe_by_date"] == {"2021-10-25": 119}
    assert p.meta["outage_days"]["universe_by_date"] == {"2021-10-25": 119}
    d = 0
    inside = p.U[d] == 1
    out = inside & ~p.has_daily()[d]
    assert int(out.sum()) == 119
    for name in ("O", "H", "L", "C", "V", "VW"):
        assert np.isnan(getattr(p, name)[d][out]).all()
    assert not np.isfinite(p.o[d][:, out]).any() and (p.v[d][:, out] == 0).all()
    assert np.isnan(p.night[d + 1][out]).all()                           # the gap is bridged by the engine (E2)
    kept = inside & p.has_daily()[d]
    assert int(kept.sum()) == int(inside.sum()) - 119 and np.isfinite(p.o[d][:, kept]).any(axis=0).all()
    assert p.has_daily()[d, p.keys.index("AAPL")]                         # AAPL's bars that day are complete


def test_the_real_2022_01_26_bars_stop_early_but_the_daily_bars_are_normal():
    """25 universe keys' bars stop early on 2022-01-26, but their daily volume is near usual (about 80%): only the
    bars are cleared (1.5), the daily bars stay."""
    if not (stocks.MANIFEST15.exists() and stocks.TOP_FILE.exists()):
        pytest.skip("the 15-minute files or the top-200 table are not stored")
    p = _real_panel_or_skip("2022-01-26", "2022-01-27")
    assert p.meta["bars_stopped_early"]["universe_by_date"] == {"2022-01-26": 25}
    assert p.meta["outage_days"]["universe_key_days"] == 0
    inside = p.U[0] == 1
    cleared = inside & ~np.isfinite(p.o[0]).any(axis=0)
    assert int(cleared.sum()) == 25 and p.has_daily()[0][cleared].all() and np.isfinite(p.C[0][cleared]).all()


def test_the_real_biib_halt_on_2020_11_06():
    """BIIB was halted on 2020-11-06 (an FDA advisory committee); Alpaca stores a zero-volume placeholder bar at the
    previous close. A holding is carried over the halt and takes the gap at the next open (2020-11-09)."""
    if not (stocks.DAILY_DIR / "BIIB.csv.gz").exists():
        pytest.skip("the BIIB daily file is not stored")
    p = _real_panel_or_skip("2020-11-02", "2020-11-13", keys=["BIIB"])
    d = p.days.get_loc(pd.Timestamp("2020-11-06"))
    assert not p.has_daily()[d, 0] and np.isnan(p.O[d, 0]) and np.isnan(p.night[d + 1, 0])
    assert p.meta["no_volume_days"]["universe_cases"] == [["BIIB", "2020-11-06"]]
    W, N = np.zeros(p.o.shape), np.zeros(p.O.shape)
    N[d - 1, 0] = 0.5                                                    # bought at the close of 2020-11-05
    W[d, :, 0] = 0.5                                                     # to be sold at the close of 2020-11-06
    res = run(W, N, p)
    t = res.trades.iloc[0]
    assert t.exit_day == p.days[d + 1] and t.exit_at == 0                # sold at the open of 2020-11-09
    assert abs(t.gross - (p.O[d + 1, 0] / p.C[d - 1, 0] - 1)) < 1e-12 and t.gross < -0.25


def test_usual_volume_is_the_median_of_the_keys_own_sessions_before():
    dates = pd.bdate_range("2024-01-01", periods=30).to_numpy(dtype="datetime64[ns]")
    volumes = np.arange(1, 31, dtype=float) * 1000.0
    day = pd.Timestamp(dates[25])
    assert panel_mod.usual_volume(dates, volumes, day) == float(np.median(volumes[5:25]))    # the 20 before
    assert panel_mod.usual_volume(dates, volumes, pd.Timestamp(dates[3])) == 2000.0          # only 3: what there is
    assert np.isnan(panel_mod.usual_volume(dates, volumes, pd.Timestamp(dates[0])))          # none: not applied
    assert panel_mod.usual_volume(dates, volumes, day + pd.Timedelta(hours=1)) == float(np.median(volumes[6:26]))


def _outage_rows():
    """Fake 15-minute rows for AAPL, 2024-03-04 to 03-08: Tuesday's bars stop at 11:00, every other day is normal."""
    rows = [r for r in AAPL_ROWS if r[0].startswith("2024-03-04")]
    rows += [("2024-03-05 09:30", 170.0, 171.0, 169.5, 170.5, 900, 20, 170.2),
             ("2024-03-05 10:45", 170.5, 170.9, 170.1, 170.6, 300, 9, 170.5)]
    for day in ("2024-03-06", "2024-03-07", "2024-03-08"):
        rows += [(f"{day} 09:30", 170.0, 171.0, 169.0, 170.4, 800, 20, 170.1),
                 (f"{day} 15:30", 170.4, 170.8, 170.2, 170.6, 500, 12, 170.5)]
    return rows


def test_an_outage_day_has_no_daily_bar_and_a_held_position_takes_the_gap(fake_store, monkeypatch):
    """1.6: bars that stop early and a daily volume below 40% of the 20 sessions before: no daily bar that day."""
    _need_daily("AAPL")
    if not actions.all_adjusted_path("AAPL").exists():
        pytest.skip("the AAPL c_all file is not stored")
    fake_store("AAPL", 2024, _outage_rows())
    real = stocks.load_daily
    before = real("AAPL").loc[:"2024-03-04", "v"].tail(20)

    def thin(key):
        frame = real(key).copy()
        if key == "AAPL":
            frame.loc[pd.Timestamp("2024-03-05"), "v"] = int(0.1 * before.median())  # built from cut-off data
        return frame
    monkeypatch.setattr(stocks, "load_daily", thin)
    p = panel_mod.build_stock_panel("2024-03-04", "2024-03-08", keys=["AAPL"], allow_missing=True)
    daily = real("AAPL").reindex(p.days)
    for name in ("O", "H", "L", "C", "V", "VW"):
        assert np.isnan(getattr(p, name)[1, 0])
    assert not p.has_daily()[1, 0] and np.isnan(p.o[1, :, 0]).all() and (p.v[1, :, 0] == 0).all()
    assert np.isnan(p.night[1, 0]) and np.isnan(p.night[2, 0])
    assert p.meta["outage_days"]["by_date"] == {"2024-03-05": 1}
    assert p.meta["outage_days"]["universe_cases"] == [["AAPL", "2024-03-05"]]
    assert p.meta["bars_stopped_early"]["universe_cases"] == [["AAPL", "2024-03-05"]]   # it did stop early
    assert p.meta["no_volume_days"]["key_days"] == 0
    for d in (0, 2, 3, 4):
        assert p.has_daily()[d, 0] and np.isfinite(p.o[d, :, 0]).any()
    # bought at Monday's close, to be sold at Tuesday's close: the outage carries it to Wednesday's open
    W, N = np.zeros(p.o.shape), np.zeros(p.O.shape)
    N[0, 0] = 0.5
    W[1, :, 0] = 0.5
    res = run(W, N, p)
    assert len(res.trades) == 1
    t = res.trades.iloc[0]
    assert t.entry_day == p.days[0] and t.exit_day == p.days[2] and t.exit_at == 0
    assert abs(t.gross - (daily["o"].iloc[2] / daily["c"].iloc[0] - 1)) < 1e-12
    # a new purchase on the outage day cannot be filled
    W2, N2 = np.zeros(p.o.shape), np.zeros(p.O.shape)
    N2[1, 0] = 0.5                                                       # bought at Tuesday's close: refused
    res2 = run(W2, N2, p)
    assert res2.zeroed_weights > 0 and len(res2.trades) == 0
