"""A behaviour fingerprint for the stock bot's rules (as config/bots.yaml entries carry `behaviour_sha`): what a rule
decides on a fixed made-up stock history. It changes when the rule's code or parameters change, and for no other
reason. Synthetic prices are used only to make the check repeatable; they are not market evidence."""
from __future__ import annotations

import hashlib
import json

import numpy as np
import pandas as pd

from .. import cal

_PANEL = None


def fingerprint_panel():
    """330 sessions, 30 keys tracking the nine sector funds, quarterly dividends, a key without a sector, halts,
    early closes and a universe that changes: enough for every league-4 rule to trade."""
    global _PANEL
    if _PANEL is not None:
        return _PANEL
    from ..stocks.panel import SECTOR_FUNDS, FundRef, StockPanel
    rng = np.random.default_rng(20261129)
    D, K, bm = 330, 30, 30
    days = cal.sessions("2019-01-02", "2020-08-31")[:D]
    B = 390 // bm
    n_bars = np.array([(210 if cal.is_early_close(d) else 390) // bm for d in days])
    m = rng.normal(0.0004, 0.009, D)
    sec_r = m[:, None] + rng.normal(0, 0.006, (D, 9))
    home = np.arange(K) % 9
    beta = 0.6 + 0.9 * rng.random(K)
    noise = rng.normal(0, 1.0, (D, K)) * (0.006 + 0.018 * np.arange(K) / (K - 1))[None, :]
    r = beta[None, :] * sec_r[:, home] + noise

    def paths(ret, price0, events=None):
        Dn, Kn = ret.shape
        O = np.full((Dn, Kn), np.nan)
        C = O.copy()
        o = np.full((Dn, B, Kn), np.nan)
        c = o.copy()
        price = np.array(price0, dtype=float)
        div = np.zeros((Dn, Kn))
        for d in range(Dn):
            nb = n_bars[d]
            for k in range(Kn):
                dv = (events or {}).get((d, k), 0.0)
                div[d, k] = dv
                base = price[k] - dv
                O[d, k] = round(base * (1 + ret[d, k]) ** 0.4, 4)
                C[d, k] = round(base * (1 + ret[d, k]), 4)
                path = O[d, k] * (C[d, k] / O[d, k]) ** (np.arange(nb + 1) / nb)
                wiggle = np.exp(rng.normal(0, 1.5e-3, nb))
                o[d, :nb, k] = np.round(path[:-1] * wiggle, 4)
                c[d, :nb, k] = np.round(path[1:] / wiggle[::-1], 4)
                c[d, nb - 1, k] = C[d, k]
                price[k] = C[d, k]
        return O, C, o, c, div

    events = {}
    for k in range(0, K, 2):
        for d in range(int(rng.integers(5, 60)), D, 63):
            events[(d, k)] = round(0.3 + 0.4 * rng.random(), 2)
    O, C, o, c, div = paths(r, 50 + 100 * rng.random(K), events)
    for d, k in ((90, 2), (91, 2), (200, 6)):
        O[d, k] = C[d, k] = np.nan
        o[d, :, k] = c[d, :, k] = np.nan
    U = np.ones((D, K))
    U[150:200, 3] = 0.0
    U[:40, 5] = 0.0
    sector = np.tile(home, (D, 1))
    sector[:, K - 1] = -1
    split = np.ones((D, K))
    known = {"exdate": (div > 0).astype(float), "added": np.zeros((D, K)), "removed": np.zeros((D, K))}
    FO, FC, fo, fc, _ = paths(sec_r, np.full(9, 60.0))
    ref = {}
    for i, name in enumerate(SECTOR_FUNDS):
        fnight = np.r_[np.nan, FO[1:, i] / FC[:-1, i] - 1]
        ref[name] = FundRef(fo[:, :, i], np.fmax(fo[:, :, i], fc[:, :, i]), np.fmin(fo[:, :, i], fc[:, :, i]),
                            fc[:, :, i], np.where(np.isfinite(fo[:, :, i]), 1e5, 0.0), (fo[:, :, i] + fc[:, :, i]) / 2,
                            FO[:, i], FC[:, i], fnight, FC[:, i] / FO[:, i] - 1)
    vix = 14 + 6 * np.abs(np.sin(np.arange(D) / 23.0)) + rng.normal(0, 0.5, D)
    v = np.where(np.isfinite(o), 1000.0, 0.0)
    _PANEL = StockPanel(days, [f"S{k:02d}" for k in range(K)], o, np.fmax(o, c) * 1.0005, np.fmin(o, c) * 0.9995, c, v,
                        O, C, n_bars, bar_minutes=bm, n=np.where(v > 0, 5.0, 0.0), vw=(o + c) / 2, dividend=div,
                        split=split, U=U, sector=sector, ref=ref, known=known, aux={"VIX": vix, "rf": np.full(D, 0.02)})
    return _PANEL


def behaviour_sha(strategy: str, params: dict) -> str:
    """16 hex characters: the rule's weights on the fixed made-up history, rounded so that noise in the last bits
    cannot change them, with the rule's name and params."""
    from ..stocks import rules
    rule = rules.make(strategy, params)
    W, N = rule.weights(fingerprint_panel().for_rules())
    h = hashlib.sha256(json.dumps({"strategy": strategy, "params": params}, sort_keys=True, default=str).encode())
    for arr in (W, N):
        h.update((np.round(np.nan_to_num(np.asarray(arr, dtype=float)), 6) + 0.0).tobytes())
    return h.hexdigest()[:16]


def trades_on_fingerprint_panel(strategy: str, params: dict) -> int:
    """How many positions the rule opens on the made-up history (a fingerprint of a rule that never trades would
    prove nothing)."""
    from ..stocks import rules
    _, N = rules.make(strategy, params).weights(fingerprint_panel().for_rules())
    prev = np.r_[np.zeros((1, N.shape[1])), N[:-1]]
    return int(((N > 0) & (prev == 0)).sum())


def _unused(x: pd.Timestamp) -> None:   # keeps pandas imported for type hints in callers
    return None
