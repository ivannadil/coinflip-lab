"""The put-writing model behind card H040 (assumptions A1 to A9). PAPER research only.

There is no free history of option prices, so the daily value of a $1, fully cash-secured account that sells a
monthly SPY put is MODELLED from SPY's raw close, the VIX close and ^IRX. The premium is an assumption (A1 to A4).
Causal: the value on session t uses inputs up to session t only.

Each series is stored in the lab's cache as a data-only "fund" named PUTMODEL_<kind>; see write_series.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

from .. import cal
from ..data import store

VIX_TO_ATM = 1.15                                        # A1: ATM implied volatility = VIX / 1.15
SKEW = {0.0: 1.0, 0.05: 1.18, 0.10: 1.39}                # A2: multiples of ATM volatility by moneyness
DIV_YIELD = 0.018                                        # A3: fixed dividend yield, a year
HALF_SPREAD = {0.0: 0.036, 0.05: 0.0695, 0.10: 0.143}    # A4: half the quoted spread, fraction of model price

KINDS = {"ATM": (0.0, None), "OTM5": (0.05, None), "SPREAD10": (0.0, 0.10)}   # kind -> (sold, bought)


def _ncdf(x: float) -> float:
    return 0.5 * math.erfc(-x / math.sqrt(2.0))


def bs_put(S: float, K: float, T: float, r: float, q: float, sigma: float) -> float:
    """Black-Scholes price of a European put. T in years; r and q continuously compounded."""
    if not (T > 0.0):
        return max(K - S, 0.0)
    if not (sigma > 0.0):
        return max(K * math.exp(-r * T) - S * math.exp(-q * T), 0.0)
    sd = sigma * math.sqrt(T)
    d1 = (math.log(S / K) + (r - q + 0.5 * sigma * sigma) * T) / sd
    d2 = d1 - sd
    return K * math.exp(-r * T) * _ncdf(-d2) - S * math.exp(-q * T) * _ncdf(-d1)


def expiry_sessions(sessions) -> pd.DatetimeIndex:
    """Standard monthly expiry sessions among `sessions`: the third Friday of each month, or the last session
    before it when that Friday is not a session (decided by the exchange calendar, not by `sessions`)."""
    sessions = pd.DatetimeIndex(sessions)
    if len(sessions) == 0:
        return sessions[:0]
    days = cal.opex_days(sessions[0], sessions[-1])
    return pd.DatetimeIndex(days[days.isin(sessions)])


def _next_expiries(sessions: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Expiry sessions from the first month of `sessions` to two months after the last (calendar only)."""
    return cal.opex_days(sessions[0], sessions[-1] + pd.Timedelta(days=75))


def build_series(spy_close: pd.Series, vix_close: pd.Series, irx: pd.Series, kind: str) -> pd.Series:
    """Daily value of the $1 account (A3 to A8). See the module docstring and research/drafts/slate-4/SPEC.md."""
    if kind not in KINDS:
        raise ValueError(f"unknown kind {kind!r}; known: {sorted(KINDS)}")
    m_sold, m_wing = KINDS[kind]
    spy_close = spy_close.dropna()
    first, last = spy_close.index[0], spy_close.index[-1]
    allsess = cal.sessions(first, last)
    exp_all = _next_expiries(allsess)
    start = exp_all[exp_all >= first][0]
    sess = allsess[allsess >= start]
    if len(sess) == 0:
        raise ValueError("no session on or after the first expiry")
    S = spy_close.reindex(sess).ffill().to_numpy(dtype=float)
    V = vix_close.reindex(vix_close.index.union(sess)).ffill().reindex(sess).to_numpy(dtype=float)
    R = (irx.reindex(irx.index.union(sess)).ffill().reindex(sess) / 100.0).clip(lower=0.0).to_numpy(dtype=float)
    expiry_set = set(exp_all)
    is_exp = np.array([d in expiry_set for d in sess])
    exp_list = list(exp_all)
    cal_days = np.diff(sess.values).astype("timedelta64[D]").astype(float)

    def next_exp(d):
        return next(e for e in exp_list if e > d)

    def vol(v, m):
        return v / 100.0 / VIX_TO_ATM * SKEW[m]

    def price(s, k, t_exp, d, i, m):
        T = (t_exp - d).days / 365.0
        return bs_put(s, k, T, R[i], DIV_YIELD, vol(V[i], m))

    out = np.full(len(sess), np.nan)
    cash = 1.0
    n = K = K2 = 0.0
    t_exp = None

    def roll(i, cash):
        s = S[i]
        k = s * (1.0 - m_sold)
        te = next_exp(sess[i])
        nn = cash / k
        cash += nn * price(s, k, te, sess[i], i, m_sold) * (1.0 - HALF_SPREAD[m_sold])
        k2 = 0.0
        if m_wing is not None:
            k2 = s * (1.0 - m_wing)
            cash -= nn * price(s, k2, te, sess[i], i, m_wing) * (1.0 + HALF_SPREAD[m_wing])
        return cash, nn, k, k2, te

    def mark(i, cash):
        v = cash - n * price(S[i], K, t_exp, sess[i], i, m_sold)
        if m_wing is not None:
            v += n * price(S[i], K2, t_exp, sess[i], i, m_wing)
        return v

    cash, n, K, K2, t_exp = roll(0, cash)
    out[0] = 1.0
    for i in range(1, len(sess)):
        cash *= 1.0 + R[i - 1] * cal_days[i - 1] / 360.0
        if is_exp[i]:
            cash -= n * max(K - S[i], 0.0)
            if m_wing is not None:
                cash += n * max(K2 - S[i], 0.0)
            cash, n, K, K2, t_exp = roll(i, cash)
        out[i] = mark(i, cash)
    return pd.Series(out, index=sess, name=f"PUTMODEL_{kind}")


def write_series(kinds=("ATM", "OTM5", "SPREAD10")) -> dict:
    """Build each series from the lab's cache and store it as PUTMODEL_<kind> (data-only fund)."""
    spy = store.load("SPY")["close"]
    vix = store.load("VIX")["close"]
    irx = store.load("^IRX")["close"]
    done = {}
    for kind in kinds:
        v = build_series(spy, vix, irx, kind)
        prev = v.shift(1)
        prev.iloc[0] = v.iloc[0]
        df = pd.DataFrame({"open": prev, "high": np.maximum(prev, v), "low": np.minimum(prev, v), "close": v,
                           "adj_close": v, "volume": 0.0, "dividend": 0.0, "split": 0.0})
        df.index.name = "date"
        source = (f"qlab.research.putmodel ({kind}): modelled monthly SPY put-writing account; "
                  f"VIX_TO_ATM={VIX_TO_ATM}, SKEW={SKEW}, DIV_YIELD={DIV_YIELD}, HALF_SPREAD={HALF_SPREAD}")
        done[f"PUTMODEL_{kind}"] = store._write(f"PUTMODEL_{kind}", df, source)
    return done
