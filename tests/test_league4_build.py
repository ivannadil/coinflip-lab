"""The builder's tests for league 4's five rules (qlab/stocks/rules.py, research/drafts/league-4/D01 to D05).

Each rule is checked against a slow copy written with plain loops straight from its draft's text (`_ref_*`), on a
synthetic panel with sector funds, quarterly dividends, the VIX, halts, a key without a sector, early closes and a
universe that changes; every baseline and neighbour passes the look-ahead test; and the registry builds each run of
the slate. The independent tests from the drafts alone are in tests/test_league4_spec.py. Reading choices are in
research/drafts/league-4/RECONCILIATION.md. Synthetic panels prove the software, never the market. Paper trading only.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from qlab import cal
from qlab.research.league import slate
from qlab.stocks import engine, leak, rules
from qlab.stocks.panel import SECTOR_FUNDS, FundRef, StockPanel

NAN = float("nan")
DRAFTS = Path(__file__).resolve().parents[1] / "research" / "drafts" / "league-4"


# =====================================================================================================================
# a synthetic panel for the five rules
# =====================================================================================================================
def league_panel(D=280, K=14, seed=0, start="2018-01-02", halts=((90, 2), (91, 2), (200, 6)), bar_minutes=30,
                 idio_spread=False):
    """Sector-driven returns (each key tracks one of the nine sector funds, key 13 has no sector), every other key
    paying a dividend each quarter, a VIX series, halts, early closes, and keys leaving and joining the universe.
    `idio_spread` gives the keys different residual volatilities (0.6% to 2.4% a day instead of 1.2% for all)."""
    rng = np.random.default_rng(seed)
    days = cal.sessions(start, pd.Timestamp(start) + pd.Timedelta(days=int(1.6 * D) + 30))[:D]
    assert len(days) == D
    B = 390 // bar_minutes
    n_bars = np.array([(210 if cal.is_early_close(d) else 390) // bar_minutes for d in days])
    m = rng.normal(0.0004, 0.009, D)
    sec_r = m[:, None] + rng.normal(0, 0.006, (D, 9))
    home = np.arange(K) % 9
    beta = 0.6 + 0.9 * rng.random(K)
    noise = rng.normal(0, 0.012, (D, K))
    if idio_spread:
        noise = noise / 0.012 * (0.006 + 0.018 * np.arange(K) / max(K - 1, 1))[None, :]
    r = beta[None, :] * sec_r[:, home] + noise

    def paths(ret, price0, events=None):
        Dn, Kn = ret.shape
        O = np.full((Dn, Kn), NAN)
        C = O.copy()
        o = np.full((Dn, B, Kn), NAN)
        c = o.copy()
        price = np.array(price0, dtype=float)
        div = np.zeros((Dn, Kn))
        for d in range(Dn):
            for k in range(Kn):
                dv = (events or {}).get((d, k), 0.0)
                div[d, k] = dv
                base = price[k] - dv
                O[d, k] = round(base * (1 + ret[d, k]) ** 0.4, 4)
                C[d, k] = round(base * (1 + ret[d, k]), 4)
                nb = n_bars[d]
                path = O[d, k] * (C[d, k] / O[d, k]) ** (np.arange(nb + 1) / nb)
                noise = np.exp(rng.normal(0, 1.5e-3, nb))
                o[d, :nb, k] = np.round(path[:-1] * noise, 4)
                c[d, :nb, k] = np.round(path[1:] / noise[::-1], 4)
                c[d, nb - 1, k] = C[d, k]
                price[k] = C[d, k]
        return O, C, o, c, div

    events = {}
    for k in range(0, K, 2):
        for d in range(int(rng.integers(5, 60)), D, 63):
            events[(d, k)] = round(0.3 + 0.4 * rng.random(), 2)
    O, C, o, c, div = paths(r, 50 + 100 * rng.random(K), events)
    o[40, 3:, 1] = NAN                        # a day whose bars stop early
    c[40, 3:, 1] = NAN
    for d, k in halts:                        # days without a daily bar
        O[d, k] = C[d, k] = NAN
        o[d, :, k] = c[d, :, k] = NAN
    U = np.ones((D, K))
    if K > 5:
        U[150:200, 3] = 0.0
        U[:40, 5] = 0.0
    sector = np.tile(home, (D, 1))
    sector[:, K - 1] = -1
    split = np.ones((D, K))
    ex = ((split != 1) | (div > 0)).astype(float)
    known = {"exdate": ex, "added": np.zeros((D, K)), "removed": np.zeros((D, K))}
    FO, FC, fo, fc, _ = paths(sec_r, np.full(9, 60.0))
    ref = {}
    for i, name in enumerate(SECTOR_FUNDS):
        fnight = np.r_[NAN, FO[1:, i] / FC[:-1, i] - 1]
        ref[name] = FundRef(fo[:, :, i], np.fmax(fo[:, :, i], fc[:, :, i]), np.fmin(fo[:, :, i], fc[:, :, i]),
                            fc[:, :, i], np.where(np.isfinite(fo[:, :, i]), 1e5, 0.0), (fo[:, :, i] + fc[:, :, i]) / 2,
                            FO[:, i], FC[:, i], fnight, FC[:, i] / FO[:, i] - 1)
    vix = 14 + 6 * np.abs(np.sin(np.arange(D) / 23.0)) + rng.normal(0, 0.5, D)
    v = np.where(np.isfinite(o), 1000.0, 0.0)
    return StockPanel(days, [f"S{k:02d}" for k in range(K)], o, np.fmax(o, c) * 1.0005,
                      np.fmin(o, c) * 0.9995, c, v, O, C, n_bars, bar_minutes=bar_minutes,
                      n=np.where(v > 0, 5.0, 0.0), vw=(o + c) / 2, dividend=div, split=split, U=U, sector=sector,
                      ref=ref, known=known, aux={"VIX": vix, "rf": np.full(D, 0.02)})


@pytest.fixture(scope="module")
def panel():
    return league_panel()


def _drafts():
    out = []
    for path in sorted(DRAFTS.glob("D0*.md")):
        meta = yaml.safe_load(path.read_text().split("---", 2)[1])
        out.append({"path": path, "meta": meta, "sha": "x"})
    return out


def _runs():
    if not DRAFTS.exists():
        pytest.skip("the league-4 drafts are not in this checkout")
    return slate(_drafts())


# =====================================================================================================================
# slow copies of the drafts, with plain loops
# =====================================================================================================================
def _L(p, d):
    return int(p.close_bars()[d]) - 1


def _last_trade(closes, last):
    for b in range(last, -1, -1):
        if np.isfinite(closes[b]):
            return float(closes[b])
    return NAN


def _r(p, j, k):
    if j < 0:
        return NAN
    return (1 + p.night[j, k]) * p.C[j, k] / p.O[j, k] - 1


def _fund(p, i):
    return p.ref[SECTOR_FUNDS[i]]


def _rf(p, j, i):
    if j < 0:
        return NAN
    f = _fund(p, i)
    return (1 + f.night[j]) * f.C[j] / f.O[j] - 1


def _finite(*xs):
    return all(np.isfinite(x) for x in xs)


def _first_of_months(p):
    out = {}
    for i, day in enumerate(p.days):
        out.setdefault((day.year, day.month), i)
    return out


def _betas(p, window=120, minimum=80, with_sigma=False):
    D, K = p.O.shape
    beta = np.full((D, K), NAN)
    sigma = np.full((D, K), NAN)
    firsts = _first_of_months(p)
    for (y, mth), i0 in firsts.items():
        if i0 == 0 and p.days[0] != cal.sessions(f"{y}-{mth:02d}-01", f"{y}-{mth:02d}-28")[0]:
            continue
        rows = [i for i, day in enumerate(p.days) if (day.year, day.month) == (y, mth)]
        for k in range(K):
            f = int(p.sector[i0, k])
            if f < 0:
                continue
            pairs = [(_rf(p, j, f), _r(p, j, k)) for j in range(max(0, i0 - window), i0)]
            pairs = [(x, yv) for x, yv in pairs if _finite(x, yv)]
            if len(pairs) < minimum:
                continue
            xs = np.array([a for a, _ in pairs])
            ys = np.array([b for _, b in pairs])
            slope = ((xs - xs.mean()) * (ys - ys.mean())).sum() / ((xs - xs.mean()) ** 2).sum()
            beta[rows, k] = slope
            u = ys - slope * xs                              # D07: u(j,k) = r(j,k) - beta x r_f(j)
            sd = float(np.std(u, ddof=1))
            if np.isfinite(sd) and sd > 0:
                sigma[rows, k] = sd
    return (beta, sigma) if with_sigma else beta


def _formation(p, d, k, F, trading_hours, fund=None):
    """R (or Rd) of a key, or of fund `fund`, to 15:30 of day d over F sessions."""
    if d - F + 1 < 0:
        return NAN
    if fund is None:
        P = _last_trade(p.c[d, :, k], _L(p, d))
        night, O, C = p.night[:, k], p.O[:, k], p.C[:, k]
    else:
        f = _fund(p, fund)
        P = _last_trade(f.c[d], _L(p, d))
        night, O, C = f.night, f.O, f.C
    if trading_hours:
        today = P / O[d] - 1
        earlier = [C[j] / O[j] - 1 for j in range(d - F + 1, d)]
    else:
        today = (1 + night[d]) * P / O[d] - 1
        earlier = [(1 + night[j]) * C[j] / O[j] - 1 for j in range(d - F + 1, d)]
    value = 1.0
    for x in reversed(earlier):                        # the same order as the rule: lag 1, lag 2, ...
        value *= 1 + x
    return (1 + today) * value - 1


def _ref_residual(p, prm, trading_hours=False):
    D, B, K = p.o.shape
    F, H = prm["formation_sessions"], prm["hold_sessions"]
    beta, sigma1 = _betas(p, prm["beta_window"], prm["beta_min_sessions"], with_sigma=True)
    vix = p.aux.get("VIX")
    stress_ok = np.ones(D, dtype=bool)
    if prm.get("stress_only"):
        for d in range(D):
            window = [x for x in vix[max(0, d - 252):d] if np.isfinite(x)]
            stress_ok[d] = d >= 1 and len(window) >= 60 and np.isfinite(vix[d - 1]) and vix[d - 1] > np.median(window)
    W = np.zeros((D, B, K))
    N = np.zeros((D, K))
    exit_at = {}
    for d in range(D):
        top4 = None
        if prm.get("rising_sectors_only"):
            vals = [(i, _formation(p, d, None, 21, False, fund=i)) for i in range(9)]
            vals = [(i, v) for i, v in vals if np.isfinite(v)]
            vals.sort(key=lambda t: (-t[1], t[0]))
            top4 = {i for i, _ in vals[:4]}
        score = {}
        for k in range(K):
            s = int(p.sector[d, k])
            if p.U[d, k] != 1 or not (0 <= s <= 8) or not np.isfinite(beta[d, k]) or not stress_ok[d]:
                continue
            if top4 is not None and s not in top4:
                continue
            R = _formation(p, d, k, F, trading_hours)
            Rf = _formation(p, d, None, F, trading_hours, fund=s)
            e = R - beta[d, k] * Rf
            if not np.isfinite(e):
                continue
            if prm["signal"] == "standardized":
                sigma5 = math.sqrt(F) * sigma1[d, k]
                if not np.isfinite(sigma5):
                    continue
                score[k] = e / sigma5
            else:
                score[k] = e if prm["signal"] == "residual" else R
        cands = [k for k in score if not (k in exit_at and exit_at[k] > d)]
        cands.sort(key=lambda k: (score[k], p.keys[k]))
        picks = cands[:prm["picks_per_session"]]
        for k in [k for k, e in exit_at.items() if e == d and k not in picks]:
            del exit_at[k]
        for k in picks:
            exit_at[k] = d + H
        for k, e in exit_at.items():
            if e > d:
                N[d, k] = 1 / prm["max_positions"]
    for d in range(D - 1):
        W[d + 1, :p.n_bars[d + 1]] = N[d]
    return W, N


def _ref_rsi2(p, prm):
    D, B, K = p.o.shape
    n, S, X = prm["rsi_sessions"], prm["trend_sma_sessions"], prm["exit_sma_sessions"]
    W = np.zeros((D, B, K))
    N = np.zeros((D, K))
    T = np.ones((D, K))
    up = np.zeros((D, K))
    dn = np.zeros((D, K))
    for k in range(K):
        t, a_up, a_dn = 1.0, 0.0, 0.0
        for j in range(D):
            before = t
            rj = _r(p, j, k)
            if np.isfinite(rj):
                t *= 1 + rj
            T[j, k] = t
            delta = t - before
            a_up = ((n - 1) * a_up + max(delta, 0.0)) / n
            a_dn = ((n - 1) * a_dn + max(-delta, 0.0)) / n
            up[j, k], dn[j, k] = a_up, a_dn

    def t_prev(d, k):
        return T[d - 1, k] if d > 0 else 1.0

    def sigma(d, k):
        xs = [_r(p, j, k) for j in range(max(0, d - prm["rank_vol_sessions"]), d)]
        xs = [x for x in xs if np.isfinite(x)]
        return float(np.std(xs, ddof=1)) if len(xs) >= 40 else NAN

    def rsi(u, v):
        return 50.0 if u + v == 0 else 100 * u / (u + v)

    since = {}
    at_open = prm["trade_at"] == "open"
    for d in range(D):
        # the decision: at the close of d (baseline), or at the open of d+1 from the close of d
        y = (1 + p.night[d, :]) * np.array([_last_trade(p.c[d, :, k], _L(p, d)) for k in range(K)]) / p.O[d, :] - 1
        if at_open:
            if d + 1 >= D:
                break
            s_ = d + 1
            level = T[d]
            ok_level = np.array([np.isfinite(_r(p, d, k)) for k in range(K)])
        else:
            s_ = d
            level = np.array([t_prev(d, k) * (1 + y[k]) for k in range(K)])
            ok_level = np.isfinite(level)
        sold = []
        for k in list(since):
            if s_ - since[k] >= prm["max_hold_sessions"]:
                sold.append(k)
                continue
            if at_open:
                window = list(T[d - X + 1:d + 1, k]) if d - X + 1 >= 0 else None
            else:
                window = ([level[k]] + list(T[d - X + 1:d, k])) if d - X + 1 >= 0 else None
            if ok_level[k] and window is not None and level[k] > (sum(window) / X) * (1 + 1e-7):
                sold.append(k)
        for k in sold:
            del since[k]
        cands = []
        for k in range(K):
            if k in since or k in sold or p.U[d, k] != 1 or (at_open and p.U[s_, k] != 1):
                continue
            if at_open:
                if d - S + 1 < 0 or not all(np.isfinite(_r(p, j, k)) for j in range(d - S + 1, d + 1)):
                    continue
                A = sum(T[d - S + 1:d + 1, k]) / S
                value = rsi(up[d, k], dn[d, k])
            else:
                if d - S + 1 < 0 or not all(np.isfinite(_r(p, j, k)) for j in range(d - S + 1, d)):
                    continue
                if not np.isfinite(y[k]):
                    continue
                A = (level[k] + sum(T[d - S + 1:d, k])) / S
                prev_up = up[d - 1, k] if d > 0 else 0.0
                prev_dn = dn[d - 1, k] if d > 0 else 0.0
                delta = level[k] - t_prev(d, k)
                value = rsi(((n - 1) * prev_up + max(delta, 0)) / n, ((n - 1) * prev_dn + max(-delta, 0)) / n)
            if prm["trend_filter"] and not level[k] > A * (1 + 1e-7):
                continue
            if value > prm["rsi_entry_max"]:
                continue
            if prm["ibs_max"] is not None:
                L = _L(p, d)
                hi = np.nanmax(p.h[d, :L + 1, k]) if np.isfinite(p.h[d, :L + 1, k]).any() else NAN
                lo = np.nanmin(p.l[d, :L + 1, k]) if np.isfinite(p.l[d, :L + 1, k]).any() else NAN
                P = _last_trade(p.c[d, :, k], L)
                if not (_finite(hi, lo, P) and hi > lo and (P - lo) / (hi - lo) < prm["ibs_max"]):
                    continue
            cands.append(k)
        free = prm["max_positions"] - len(since)
        cands.sort(key=lambda k: (-(sigma(s_, k)) if np.isfinite(sigma(s_, k)) else math.inf, p.keys[k]))
        for k in cands[:max(free, 0)]:
            since[k] = s_
        book = np.zeros(K)
        for k in since:
            book[k] = 1 / prm["max_positions"]
        if at_open:
            W[s_, :p.n_bars[s_]] = book
            N[s_] = book
        else:
            N[d] = book
    if not at_open:
        for d in range(D - 1):
            W[d + 1, :p.n_bars[d + 1]] = N[d]
    return W, N


def _ref_dividend(p, prm):
    D, B, K = p.o.shape
    lead = prm["lead_sessions"]
    ex = p.known["exdate"]
    W = np.zeros((D, B, K))
    N = np.zeros((D, K))

    def jstar(d, k):
        for j in range(d, -1, -1):
            if p.dividend[j, k] > 0:
                return j
        return None

    def yield_(d, k):
        j = jstar(d, k)
        P = _last_trade(p.c[d, :, k], _L(p, d))
        if j is None or not np.isfinite(P):
            return NAN
        splits = np.prod(p.split[j + 1:d + 1, k])
        return 4 * p.dividend[j, k] / (P * splits)

    exit_at = {}
    for d in range(D):
        for k in [k for k, e in exit_at.items() if e == d]:
            del exit_at[k]
        median = None
        if prm["high_yield_only"]:
            pool = []
            for k in range(K):
                j = jstar(d, k)
                if p.U[d, k] == 1 and np.isfinite(_last_trade(p.c[d, :, k], _L(p, d))) and j is not None \
                        and d - j <= 251 and np.isfinite(yield_(d, k)):
                    pool.append(yield_(d, k))
            median = np.median(pool) if pool else NAN
        cands = []
        for k in range(K):
            if k in exit_at or p.U[d, k] != 1 or not np.isfinite(_last_trade(p.c[d, :, k], _L(p, d))):
                continue
            if d + lead >= D or ex[d + lead, k] != 1 or any(ex[d + a, k] != 0 for a in range(1, lead)):
                continue
            j = jstar(d, k)
            if j is None or not prm["cycle_min_sessions"] <= d + lead - j <= prm["cycle_max_sessions"]:
                continue
            if median is not None and not yield_(d, k) >= median:
                continue
            cands.append(k)
        free = prm["max_positions"] - len(exit_at)
        cands.sort(key=lambda k: (-yield_(d, k), p.keys[k]))
        hold = lead - 1 if prm["exit_at"] == "last_cum_close" else lead
        for k in cands[:max(free, 0)]:
            exit_at[k] = d + hold
        for k, e in exit_at.items():
            if e > d:
                N[d, k] = 1 / prm["max_positions"]
    for d in range(D - 1):
        W[d + 1, :p.n_bars[d + 1]] = N[d]
    return W, N


def _ref_night(p, prm):
    D, B, K = p.o.shape
    win = prm["window_nights"]
    need = math.ceil(prm["min_present_share"] * win - 1e-9)
    W = np.zeros((D, B, K))
    N = np.zeros((D, K))
    for d in range(D - 1):
        score = {}
        for k in range(K):
            if p.U[d, k] != 1 or not np.isfinite(_last_trade(p.c[d, :, k], _L(p, d))):
                continue
            if prm["skip_exdate_nights"] and p.known["exdate"][d + 1, k] != 0:
                continue
            total, count = 0.0, 0
            for lag in range(win):
                j = d - lag
                if j >= 0 and np.isfinite(p.night[j, k]):
                    total += p.night[j, k]
                    count += 1
            if count >= need:
                score[k] = total / count
        chosen = sorted(score, key=lambda k: (-score[k], p.keys[k]))[:prm["picks"]]
        for k in chosen:
            N[d, k] = 1 / prm["picks"]
    return W, N


def _ref_predicted(p, prm):
    D, B, K = p.o.shape
    ex = p.known["exdate"]
    W = np.zeros((D, B, K))
    N = np.zeros((D, K))

    import bisect
    paid_by_key = [[j for j in range(D) if p.dividend[j, k] > 0] for k in range(K)]

    def last_four(d, k):
        paid = paid_by_key[k][:bisect.bisect_right(paid_by_key[k], d)]
        return paid[-4:] if len(paid) >= 4 else None

    since = {}
    for d in range(D):
        sold = []
        if d < D - 1:
            for k in list(since):
                if ex[d + 1, k] == 1 or d - since[k] >= prm["max_hold_sessions"]:
                    sold.append(k)
                    del since[k]
        cands = {}
        for k in range(K):
            if k in since or k in sold or p.U[d, k] != 1:
                continue
            P = _last_trade(p.c[d, :, k], _L(p, d))
            four = last_four(d, k)
            if not np.isfinite(P) or four is None:
                continue
            D4, D1 = four[0], four[-1]
            predicted = D4 + prm["year_sessions"]
            if d != predicted - prm["lead_sessions"]:
                continue
            if not prm["cycle_min_sessions"] <= predicted - D1 <= prm["cycle_max_sessions"]:
                continue
            if d + 1 >= D or ex[d + 1, k] != 0:
                continue
            Y = 4 * p.dividend[D1, k] / (P * np.prod(p.split[D1 + 1:d + 1, k]))
            if np.isfinite(Y):
                cands[k] = Y
        free = prm["max_positions"] - len(since)
        for k in sorted(cands, key=lambda k: (-cands[k], p.keys[k]))[:max(free, 0)]:
            since[k] = d
        for k in since:
            N[d, k] = 1 / prm["max_positions"]
    for d in range(D - 1):
        W[d + 1, :p.n_bars[d + 1]] = N[d]
    return W, N


REFERENCES = {"sector_residual_reversal": lambda p, prm: _ref_residual(p, prm, trading_hours=False),
              "trading_hours_residual_reversal": lambda p, prm: _ref_residual(p, prm, trading_hours=True),
              "rsi2_pullback_uptrend": _ref_rsi2, "dividend_run_up": _ref_dividend,
              "night_winners_night_only": _ref_night, "predicted_dividend_run_up": _ref_predicted}


# =====================================================================================================================
# tests
# =====================================================================================================================
def test_the_registry_builds_every_run_of_the_slate():
    runs = _runs()
    tries = [r for r in runs if r["draft"] in {d["meta"]["id"] for d in _drafts() if d["meta"].get("second_try")}]
    assert len(runs) - len(tries) == 19                 # round 1's runs
    assert sorted(r["id"] for r in tries) == ["D06", "D07", "D08", "D09"]    # one run each, no neighbours
    assert sorted({r["strategy"] for r in runs}) == sorted(rules.REGISTRY)
    for run in runs:
        rule = rules.make(run["strategy"], run["params"])
        assert rule.params == {**rule.defaults, **run["params"]} and rule.bar_minutes == run["params"]["bar_minutes"]
    with pytest.raises(KeyError):
        rules.make("no_such_rule", {})
    with pytest.raises(ValueError, match="unknown"):
        rules.make("night_winners_night_only", {"window": 3})
    neighbour = [r for r in runs if r["id"] == "D01.n2"][0]
    assert neighbour["params"]["hold_sessions"] == 10 and neighbour["params"]["signal"] == "residual"


@pytest.fixture(scope="module")
def long_panel():
    """Long enough for D08: four past dividends and 242 sessions before its first entry."""
    return league_panel(D=430, K=14, seed=1, start="2017-01-03")


@pytest.mark.parametrize("run_id", ["D01", "D01.n1", "D01.n2", "D01.n3", "D01.n4", "D02", "D02.n1", "D02.n2",
                                    "D02.n3", "D03", "D03.n1", "D03.n2", "D04", "D04.n1", "D04.n2", "D05", "D05.n1",
                                    "D05.n2", "D05.n3", "D06", "D07", "D09"])
def test_each_run_matches_the_slow_copy_of_its_draft(panel, run_id):
    run = [r for r in _runs() if r["id"] == run_id][0]
    rule = rules.make(run["strategy"], run["params"])
    W, N = rule.weights(panel.for_rules())
    W_ref, N_ref = REFERENCES[run["strategy"]](panel, rule.params)
    assert np.array_equal(N, N_ref), f"{run_id}: N differs on {np.argwhere(N != N_ref)[:5].tolist()}"
    assert np.array_equal(W, W_ref)
    engine.checked(W, N, panel)                       # section 3: shapes, sums, the universe rule
    assert (N > 0).any()


def test_every_run_passes_the_look_ahead_test(panel):
    failures = {}
    for run in _runs():
        if run["id"] == "D08":
            continue                                    # needs a longer panel: tested below
        rule = rules.make(run["strategy"], run["params"])
        out = leak.check(rule, panel, max_change_points=250, deep_days=2, idle_days=1)
        if not out["ok"]:
            failures[run["id"]] = out["failures"][:2]
        assert out["change_points_total"] > 0
    assert not failures, failures


class _PeekingD01(rules.SectorResidualReversal):
    """D01 with its 15:30 price taken from the last bar, which ends at 16:00: a planted leak."""
    name = "peeking_d01"

    def weights(self, panel):
        original = rules.last_trade_by
        rules.last_trade_by = lambda c, last_bar: original(c, last_bar + 1)
        try:
            return super().weights(panel)
        finally:
            rules.last_trade_by = original


def test_a_planted_leak_in_a_league4_rule_is_caught(panel):
    out = leak.check(_PeekingD01(), panel, max_change_points=150, deep_days=1, idle_days=1)
    assert not out["ok"]


def test_weights_have_the_drafts_sizes_and_timing(panel):
    view = panel.for_rules()
    W, N = rules.make("sector_residual_reversal", {}).weights(view)
    assert set(np.unique(N)) <= {0.0, 0.05} and (N > 0).sum(axis=1).max() <= 20
    assert np.array_equal(W[1:, 0], N[:-1]) and (W[0] == 0).all()           # held from the close to the next close
    first = int(np.flatnonzero((N > 0).any(axis=1))[0])
    # the beta needs 80 sessions before the month's first session: 2018-05-01 has 82 behind it, April 61
    assert panel.days[first] == pd.Timestamp("2018-05-01")
    Wn, Nn = rules.make("night_winners_night_only", {}).weights(view)
    assert (Wn == 0).all() and set(np.unique(Nn)) <= {0.0, 0.05}             # nights only
    assert ((Nn > 0) & (np.r_[panel.known["exdate"][1:], np.zeros((1, Nn.shape[1]))] == 1)).sum() == 0
    Wo, No = rules.make("rsi2_pullback_uptrend", {"trade_at": "open"}).weights(view)
    changes = np.abs(np.diff(engine.to_slots(Wo, No, engine.make_grid(panel)), axis=0)).sum(axis=1)
    g = engine.make_grid(panel)
    bar0 = g.day_start[:-1] + 1
    assert changes.sum() > 0 and np.isclose(changes[bar0 - 1].sum(), changes.sum())   # every trade at an open
    Wd, Nd = rules.make("dividend_run_up", {}).weights(view)
    ex = panel.known["exdate"]
    for d, k in zip(*np.nonzero((Nd > 0) & (np.r_[np.zeros((1, Nd.shape[1])), Nd[:-1]] == 0))):
        assert ex[d + 5, k] == 1 and (ex[d + 1:d + 5, k] == 0).all()        # bought five sessions before
        assert (Nd[d:d + 4, k] > 0).all() and Nd[d + 4, k] == 0             # sold at the last close before it


def test_rules_refuse_a_panel_of_another_bar_length():
    p15 = league_panel(D=60, K=4, bar_minutes=15, halts=())
    with pytest.raises(ValueError, match="15-minute"):
        rules.make("night_winners_night_only", {}).weights(p15.for_rules())
    W, N = rules.make("night_winners_night_only", {"bar_minutes": 15}).weights(p15.for_rules())
    assert W.shape == p15.o.shape


def test_monthly_betas_recover_a_known_slope():
    p = league_panel(D=200, K=6, halts=())
    view = p.for_rules()
    r = rules.daily_returns(view.night, view.O, view.C)
    n_f, O_f, C_f, _ = rules._fund_arrays(view, view.close_bars() - 1)
    r_f = rules.daily_returns(n_f, O_f, C_f)
    beta = rules.monthly_betas(view, r, r_f, 120, 80)
    np.testing.assert_allclose(beta, _betas(p), rtol=0, atol=1e-12, equal_nan=True)
    late = p.days.month >= 7
    assert np.isfinite(beta[late, :5]).all() and np.isnan(beta[:60]).all()


# =====================================================================================================================
# the second tries (D06 to D08)
# =====================================================================================================================
def _run(run_id):
    return [r for r in _runs() if r["id"] == run_id][0]


def test_d06_is_d04s_class_with_the_one_year_window(panel):
    d06, d04n1 = _run("D06"), _run("D04.n1")
    assert d06["strategy"] == d04n1["strategy"] == "night_winners_night_only"
    assert d06["params"] == d04n1["params"]
    a = rules.make(d06["strategy"], d06["params"]).weights(panel.for_rules())
    b = rules.make(d04n1["strategy"], d04n1["params"]).weights(panel.for_rules())
    assert all(np.array_equal(x, y) for x, y in zip(a, b))


@pytest.fixture(scope="module")
def wide_panel():
    """40 keys with different residual volatilities: more eligible keys than D01's 20 places, so rankings matter."""
    return league_panel(D=280, K=40, seed=3, idio_spread=True)


def test_d07_keeps_d01s_rankings_and_adds_the_standardized_one(wide_panel):
    p = wide_panel
    view = p.for_rules()
    d07 = rules.make("sector_residual_reversal", _run("D07")["params"])
    assert d07.params["signal"] == "standardized"
    W7, N7 = d07.weights(view)
    W1, N1 = rules.make("sector_residual_reversal", _run("D01")["params"]).weights(view)
    W7_ref, N7_ref = _ref_residual(p, d07.params, trading_hours=False)
    assert np.array_equal(N7, N7_ref) and np.array_equal(W7, W7_ref)
    assert not np.array_equal(N7, N1)                 # a different ranking ...
    assert ((N7 > 0).sum(axis=1) <= 20).all() and set(np.unique(N7)) <= {0.0, 0.05}
    first7, first1 = (int(np.flatnonzero((x > 0).any(axis=1))[0]) for x in (N7, N1))
    assert first7 == first1                           # ... on the same eligible set (sigma5 exists where beta does)
    # dividing by the residual volatility moves the picks towards the quiet keys (low index = low volatility)
    held7 = (N7 > 0).sum(axis=0)
    held1 = (N1 > 0).sum(axis=0)
    quiet = np.arange(p.o.shape[2]) < 20
    assert held7[quiet].sum() > held1[quiet].sum()
    with pytest.raises(ValueError, match="signal"):
        rules.make("trading_hours_residual_reversal", {"signal": "standardized"})


def test_d08_matches_its_slow_copy_and_trades_as_written(long_panel):
    p = long_panel
    run = _run("D08")
    rule = rules.make(run["strategy"], run["params"])
    W, N = rule.weights(p.for_rules())
    W_ref, N_ref = _ref_predicted(p, rule.params)
    assert np.array_equal(N, N_ref) and np.array_equal(W, W_ref)
    engine.checked(W, N, p)
    ex = p.known["exdate"]
    prev = np.r_[np.zeros((1, N.shape[1])), N[:-1]]
    entries = list(zip(*np.nonzero((N > 0) & (prev == 0))))
    assert len(entries) >= 5
    for d, k in entries:
        paid = np.flatnonzero(p.dividend[:d + 1, k] > 0)
        assert d == paid[-4] + 252 - 10                # ten sessions before the predicted ex-date
        held = np.flatnonzero(N[d:, k] == 0)
        last = d + int(held[0]) - 1 if len(held) else len(p.days) - 1
        assert last - d <= 9                           # sold at the latest ten sessions after the purchase
        if last < len(p.days) - 1:
            sold_on = last + 1
            assert ex[sold_on + 1, k] == 1 or sold_on - d == 10   # before the flagged session, or the cap


def test_d08_passes_the_look_ahead_test(long_panel):
    rule = rules.make("predicted_dividend_run_up", _run("D08")["params"])
    out = leak.check(rule, long_panel, max_change_points=300, deep_days=2, idle_days=1)
    assert out["ok"], out["failures"][:3]
    assert out["change_points_total"] > 0


def test_d08_refuses_settings_it_was_not_written_for():
    with pytest.raises(ValueError):
        rules.make("predicted_dividend_run_up", {"predict_from": "previous_gap"})
    with pytest.raises(ValueError):
        rules.make("predicted_dividend_run_up", {"exit_at": "ex_close"})


def _real_panel_or_skip(a, b):
    from qlab.data import stocks as stockdata
    from qlab.stocks import actions
    from qlab.stocks.panel import build_stock_panel
    if not stockdata.MANIFEST15.exists():
        pytest.skip("no 15-minute files stored")
    import json as _json
    recorded = _json.loads(stockdata.MANIFEST15.read_text())
    years = {k.split("/")[1] for k in recorded}
    if not {"2016", "2017"} <= years or not actions.CORRECTIONS_FILE.exists():
        pytest.skip("the 2016-2017 15-minute files are not stored")
    try:
        return build_stock_panel(a, b, bar_minutes=30, history_from="2016-01-04")
    except Exception as exc:  # noqa: BLE001 - a partial store is a reason to skip, not a failure
        pytest.skip(f"the real panel cannot be built: {exc}")


@pytest.fixture(scope="module")
def real_panel():
    return _real_panel_or_skip("2016-04-01", "2017-09-29")


def test_d07_and_d08_match_their_slow_copies_on_real_data(real_panel):
    """Real prices, weights only (no returns): 2016-01-04 to 2017-09-29, about 440 sessions."""
    p = real_panel
    for run_id, ref in (("D07", lambda q, prm: _ref_residual(q, prm, trading_hours=False)),
                        ("D08", _ref_predicted)):
        rule = rules.make(_run(run_id)["strategy"], _run(run_id)["params"])
        W, N = rule.weights(p.for_rules())
        W_ref, N_ref = ref(p, rule.params)
        assert np.array_equal(N, N_ref), f"{run_id} differs on {np.argwhere(N != N_ref)[:5].tolist()}"
        assert np.array_equal(W, W_ref)
        assert (N > 0).any()


def test_the_residuals_are_centred_on_real_data(real_panel):
    """A regression check for engine notes P15: with a fund's daily prices on another scale than its bars, the fund's
    return to 15:30 was about +100% every session and every residual of five sectors was about -beta."""
    p = real_panel.for_rules()
    last_bar = p.close_bars() - 1
    n_f, O_f, C_f, P_f = rules._fund_arrays(p, last_bar)
    y_f = (1 + n_f) * P_f / O_f - 1
    assert np.nanmax(np.abs(y_f)) < 0.15
    r = rules.daily_returns(p.night, p.O, p.C)
    beta = rules.monthly_betas(p, r, rules.daily_returns(n_f, O_f, C_f), 120, 80)
    rule = rules.make("sector_residual_reversal", {})
    R, R_f = rule._formation(p, rules.last_trade_by(p.c, last_bar), P_f, n_f, O_f, C_f)
    e = R - beta * rules._gather(R_f, p.sector)
    ok = (p.U == 1) & (p.sector >= 0) & np.isfinite(e)
    assert ok.sum() > 10_000
    assert abs(float(e[ok].mean())) < 0.001
    by_sector = [abs(float(e[ok & (p.sector == s)].mean())) for s in range(9) if (ok & (p.sector == s)).any()]
    assert len(by_sector) == 9 and max(by_sector) < 0.005
