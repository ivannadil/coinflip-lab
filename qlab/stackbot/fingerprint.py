"""The behaviour fingerprint of the stack bot's rules (BOT-SPEC 8.5): what the code behind the card's rules does on a
fixed made-up history. It changes when that code changes (LSStockStack's decisions and held weights, the control's
live draws, run_ls's arithmetic) or when the card's params change, and for no other reason. `qlab stackbot seal`
prints it; config/stackbot.yaml carries it; a difference means no decision until a reviewed commit restores the code.

The made-up data are for repeating the check: they are not market evidence. made_up_data() also serves the tests, at
any dates (the money path's tests put them after 2026-11-27).
"""
from __future__ import annotations

import hashlib
import json
import string

import numpy as np
import pandas as pd

from .. import cal
from ..stocks.ls_data import LSData

SECTOR_FUNDS = ("XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY")
FUNDS = ("SPY", "IEF", "HYG", "GLD", "USO", "UUP") + SECTOR_FUNDS
FP_START, FP_SESSIONS, FP_KEYS, FP_SEED = "2019-01-02", 420, 120, 20261212
_CACHE: dict = {}


def _names(rng, K: int) -> list[str]:
    out: set[str] = set()
    letters = list(string.ascii_uppercase)
    while len(out) < K:
        out.add("".join(rng.choice(letters, int(rng.integers(2, 5)))))
    return sorted(out)


def made_up_data(start: str = FP_START, sessions: int = FP_SESSIONS, keys: int = FP_KEYS, seed: int = FP_SEED,
                 list_size: int | None = None) -> LSData:
    """`sessions` XNYS sessions from `start`, `keys` keys in nine sectors (a few without one), the 15 signal funds, a
    monthly list that changes, quarterly dividends, one 2-for-1 split, one key halted for 3 sessions, one key that stops
    trading after falling by more than half (a failure), a Rule 201 (A) day and a Rule 201 (B) day. The month lists run
    through the month after the last session when that session ends its month (known in advance). Made-up prices."""
    rng = np.random.default_rng(seed)
    sess = cal.sessions(start, pd.Timestamp(start) + pd.Timedelta(days=int(sessions * 1.6) + 40))[:sessions]
    D, K = len(sess), int(keys)
    if D < sessions:
        raise ValueError(f"the calendar has only {D} sessions from {start}")
    names = _names(rng, K)
    L = int(list_size) if list_size is not None else max(50, int(round(0.85 * K)))
    halt_key, stop_key, split_key, r201a_key, r201b_key = names[3], names[7], names[11], names[15], names[19]
    has = np.ones((D, K), dtype=bool)
    t_halt = D // 2
    has[t_halt:t_halt + 3, names.index(halt_key)] = False
    t_stop = int(D * 0.8)
    has[t_stop + 1:, names.index(stop_key)] = False
    gaps = rng.random((D, K)) < 0.002
    gaps[:5] = False
    has &= ~gaps
    mkt = rng.normal(0.0004, 0.009, D)
    sec_r = mkt[:, None] * rng.uniform(0.6, 1.4, 9)[None, :] + rng.normal(0.0, 0.006, (D, 9))
    home = rng.integers(0, 9, K)
    beta = rng.uniform(0.5, 1.6, K)
    R = beta[None, :] * sec_r[:, home] + rng.normal(0.0, 1.0, (D, K)) * rng.uniform(0.008, 0.022, K)[None, :]
    k_stop = names.index(stop_key)
    R[t_stop - 15:t_stop + 1, k_stop] = -0.06                          # falls by more than half before it stops
    nightr = R * 0.3 + rng.normal(0.0, 0.002, (D, K))
    t_b = int(D * 0.7)
    nightr[t_b, names.index(r201b_key)] = -0.12                         # Rule 201 (B): an open 12% under the close
    split = np.ones((D, K))
    split[int(D * 0.6), names.index(split_key)] = 2.0
    div = np.zeros((D, K))
    payers = rng.random(K) < 0.5
    offset = rng.integers(0, 3, K)
    months = sess.to_period("M")
    P = rng.uniform(20.0, 200.0, K)
    for m in months.unique():
        rows = np.flatnonzero(months == m)
        t8 = rows[min(7, len(rows) - 1)]
        div[t8] = np.where(payers & (m.month % 3 == offset), np.round(0.006 * P, 4), 0.0)
    O, C = np.full((D, K), np.nan), np.full((D, K), np.nan)
    price = P.copy()
    for t in range(D):
        base = (price - div[t]) / split[t]
        O[t] = base * (1.0 + nightr[t])
        C[t] = base * (1.0 + R[t])
        price = np.where(has[t], C[t], base)
    H = np.maximum(O, C) * (1.0 + np.abs(rng.normal(0.0, 0.004, (D, K))))
    Lo = np.minimum(O, C) * (1.0 - np.abs(rng.normal(0.0, 0.004, (D, K))))
    t_a = int(D * 0.75)
    ka = names.index(r201a_key)
    Lo[t_a, ka] = min(Lo[t_a, ka], 0.88 * ((C[t_a - 1, ka] - div[t_a, ka]) / split[t_a, ka]))   # Rule 201 (A)
    V = np.exp(rng.normal(14.0, 0.4, (D, K))) * np.cumprod(split, axis=0)
    for a in (O, C, H, Lo, V):
        a[~has] = np.nan
    div = np.where(has, div, 0.0)
    with np.errstate(all="ignore"):
        night = np.full((D, K), np.nan)
        night[1:] = O[1:] / ((C[:-1] - div[1:]) / split[1:]) - 1.0
        day = C / O - 1.0
    night[~np.isfinite(night)] = np.nan
    day[~np.isfinite(day)] = np.nan
    # the monthly lists: the most traded of the keys alive, with a random churn
    last = sess[-1]
    end_m = last.to_period("M")
    if cal.next_session(last).to_period("M") != end_m:
        end_m = end_m + 1
    U = np.zeros((D, K), dtype=bool)
    rank = np.full((D, K), np.nan)
    month_ranks: dict = {}
    score = rng.normal(0.0, 1.0, K)
    for m in pd.period_range(sess[0].to_period("M"), end_m, freq="M"):
        score = 0.8 * score + 0.6 * rng.normal(0.0, 1.0, K)
        fs = cal.sessions(m.start_time, m.end_time)[0]
        p = int(np.searchsorted(sess, fs))
        alive = has[max(0, p - 20):p].any(axis=0) if p > 0 else np.ones(K, dtype=bool)
        cands = np.flatnonzero(alive)
        listed = cands[np.argsort(-score[cands], kind="stable")][:L]
        month_ranks[str(m)] = {names[k]: r + 1 for r, k in enumerate(listed)}
        rows = np.flatnonzero(months == m)
        U[np.ix_(rows, listed)] = True
        for r, k in enumerate(listed):
            rank[rows, k] = r + 1
    U[t_stop + 1:, k_stop] = False
    sector = np.tile(home.astype(np.int64), (D, 1))
    sector[:, rng.random(K) < 0.05] = -1
    week = (sess - pd.to_timedelta(sess.weekday, unit="D")).values
    _, week_no = np.unique(week, return_inverse=True)
    funds = {}
    for sym in FUNDS:
        if sym == "SPY":
            r = mkt + rng.normal(0.0, 0.0008, D)
        elif sym in SECTOR_FUNDS:
            r = sec_r[:, SECTOR_FUNDS.index(sym)] + rng.normal(0.0, 0.001, D)
        else:
            r = mkt * rng.uniform(-0.3, 0.5) + rng.normal(0.0, rng.uniform(0.003, 0.02), D)
        level = np.exp(rng.normal(0.0, 0.5, week_no.max() + 1))
        funds[sym] = {"adj_close": 100.0 * np.cumprod(1.0 + r),
                      "volume": 1e7 * level[week_no] * np.exp(rng.normal(0.0, 0.15, D))}
    rf = np.maximum(0.0, 0.02 + 0.01 * np.sin(np.arange(D) / 90.0) + rng.normal(0.0, 0.0005, D))
    return LSData(sessions=sess, keys=names, O=O, H=H, L=Lo, C=C, V=V, night=night, day=day, split=split, dividend=div,
                  spin_value=np.zeros((D, K)), has_bar=has, U=U, rank=rank, sector=sector, funds=funds, rf=rf,
                  month_ranks=month_ranks, meta={"made_up": int(seed)})


def _fingerprint_data() -> LSData:
    if "data" not in _CACHE:
        _CACHE["data"] = made_up_data()
    return _CACHE["data"]


def _round(a) -> bytes:
    a = np.round(np.nan_to_num(np.asarray(a, dtype=float), nan=0.0, posinf=0.0, neginf=0.0), 9) + 0.0
    return np.ascontiguousarray(a).tobytes()


def behaviour_sha(params: dict) -> str:
    """16 hex characters: on the fixed made-up data, LSStockStack's decisions and held weights, the control's live draws
    over those decisions (and its held weights) and run_ls with made-up costs, rounded to 1e-9 (-0.0 as 0.0), hashed with
    the params."""
    from ..stocks.ls_engine import LSCosts, run_ls
    from ..strategies.stack2 import Decision, LSStockStack
    from . import control
    data = _fingerprint_data()
    keys = [str(k) for k in data.keys]
    st = LSStockStack(**params)
    s0 = st.score_start(data)
    decs = st.decisions(data)
    night, day = st.held_weights(data, decs, start=s0)
    h = hashlib.sha256(json.dumps({"params": params}, sort_keys=True, default=str).encode())
    by_day: dict = {}
    for sid in st.sleeve_ids:
        for d in decs.get(sid, []):
            h.update(json.dumps([sid, int(d.decide), int(d.trade), int(d.until), bool(d.cash),
                                 [int(x) for x in d.choice], [int(x) for x in d.long], [int(x) for x in d.short]])
                     .encode())
            by_day.setdefault(int(d.decide), []).append(d)
    h.update(_round(night))
    h.update(_round(day))
    sequence = []
    for dd in sorted(by_day):
        real = [control.RealDecision(d.sleeve, f"{pd.Timestamp(data.sessions[dd]):%Y-%m-%d}", bool(d.cash),
                                     sorted(keys[int(i)] for i in d.choice), sorted(keys[int(i)] for i in d.long),
                                     sorted(keys[int(i)] for i in d.short)) for d in by_day[dd]]
        sequence.append((f"{pd.Timestamp(data.sessions[dd]):%Y-%m-%d}", real))
    drawn = control.draw_sequence(sequence)
    col = {k: j for j, k in enumerate(keys)}
    cdecs: dict = {}
    for (day_text, real), got in zip(sequence, drawn):
        for d in by_day[int(pd.DatetimeIndex(data.sessions).get_loc(pd.Timestamp(day_text)))]:
            leg = got["legs"][d.sleeve]
            cdecs.setdefault(d.sleeve, []).append(Decision(d.sleeve, d.decide, d.trade, d.until, d.choice,
                                                           np.array(sorted(col[k] for k in leg["long"]), dtype=np.int64),
                                                           np.array(sorted(col[k] for k in leg["short"]),
                                                                    dtype=np.int64), bool(leg["cash"])))
        h.update(json.dumps(got["legs"], sort_keys=True).encode())
    cn, cd = st.held_weights(data, cdecs, start=s0)
    h.update(_round(cn))
    h.update(_round(cd))
    res = run_ls(night, day, data, LSCosts(), start=s0, end=data.D - 1)
    comp = res.components
    for arr in (res.daily_excess.to_numpy(), comp.night_gross, comp.day_gross, comp.trading_cost, comp.borrow_fee,
                comp.bill_charge, comp.rf_night):
        h.update(_round(arr))
    return h.hexdigest()[:16]
