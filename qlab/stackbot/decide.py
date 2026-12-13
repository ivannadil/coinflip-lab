"""The stack bot's decisions (BOT-SPEC section 8). The rules are the card's frozen LSStockStack, never bot code.

decide_at(strategy, data, t, sleeves) makes the decisions of session t on the decision's window, w =
window(as_of(data, t), INPUT_SESSIONS): data up to t's close, plus t+1's universe, ranks and sector (known in advance),
with t+1 blank so that a decision at t trades at t+1 inside the data (contract addition A2). For each sleeve it returns
the one Decision whose `decide` is t's index in w; none, or more than one, is an error.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..strategies.stack2 import Decision, LSStockStack
from . import data as data_mod

INPUTS_KEPT = 20                # decision days whose stored inputs are kept (8.3)


class DecisionError(RuntimeError):
    """A sleeve's decision at the session could not be found exactly once on the window."""


def make_strategy(params: dict) -> LSStockStack:
    """A new instance of the card's rules for each run (8.2)."""
    return LSStockStack(**params)


def decision_window(data, t):
    """window(as_of(data, t), INPUT_SESSIONS): the INPUT_SESSIONS sessions ending at the blank t+1."""
    x = data_mod.as_of(data, t)
    return data_mod.window(x, x.D - 1, data_mod.INPUT_SESSIONS)


def decide_at(strategy: LSStockStack, data, t, sleeves, window=None) -> dict[str, Decision]:
    """{sleeve: Decision} of session t, with indices into the window (decision_window(data, t), or `window` when the
    caller has it). Each sleeve's decision is the one whose decide is t's index in the window."""
    w = window if window is not None else decision_window(data, t)
    if isinstance(t, (int, np.integer)) and not isinstance(t, bool):
        day = pd.Timestamp(data.sessions[int(t)])
    else:
        day = pd.Timestamp(t).normalize()
    pos = pd.DatetimeIndex(w.sessions).get_indexer([day])[0]
    if pos < 0 or pos != w.D - 2:
        raise DecisionError(f"{day.date()} is not the last real session of its window")
    found = strategy.decisions(w, start=0)
    out = {}
    for sid in sleeves:
        hits = [d for d in found.get(sid, []) if int(d.decide) == int(pos)]
        if len(hits) != 1:
            raise DecisionError(f"sleeve {sid}: {len(hits)} decisions at {day.date()} on the window (one expected)")
        out[sid] = hits[0]
    return out


def leg_facts(strategy: LSStockStack, w, decisions: dict[str, Decision]) -> dict[str, dict]:
    """{sleeve: {"beta": {key: beta at the decision}, "weight": {key: R5 weight at gross 1}}} for each decision's legs
    (8.2), from the rules' own betas (R5) and sizing (decision_weights)."""
    keys = [str(k) for k in w.keys]
    betas = strategy.betas(w)
    weights = strategy.decision_weights(w, {sid: [d] for sid, d in decisions.items()})
    out = {}
    for sid, dec in decisions.items():
        row = betas.get(int(dec.decide))
        vec = weights[sid][0]
        legs = [int(k) for k in np.concatenate([np.asarray(dec.long), np.asarray(dec.short)])]
        out[sid] = {"beta": {keys[k]: (float(row[k]) if row is not None and np.isfinite(row[k]) else None)
                             for k in legs},
                    "weight": {keys[k]: float(vec[k]) for k in legs}}
    return out


def key_names(w, idx) -> list[str]:
    keys = [str(k) for k in w.keys]
    return sorted(keys[int(i)] for i in np.asarray(idx).reshape(-1))


def same_decision(a: dict, b: dict) -> list[str]:
    """What differs between two decisions given by name ({"cash", "choice", "long", "short", "beta", "weight"}): legs,
    cash flags and choice sets exactly; betas and weights to 1e-12 (8.6)."""
    out = []
    for k in ("cash", "choice", "long", "short"):
        if a.get(k) != b.get(k):
            out.append(k)
    for k in ("beta", "weight"):
        x, y = a.get(k) or {}, b.get(k) or {}
        if set(x) != set(y):
            out.append(k)
            continue
        for key in x:
            u, v = x[key], y[key]
            if (u is None) != (v is None) or (u is not None and abs(float(u) - float(v)) > 1e-12):
                out.append(k)
                break
    return out


def by_name(w, dec: Decision, facts: dict | None = None) -> dict:
    """A decision with key names instead of indices (for the ledger and for comparisons)."""
    out = {"cash": bool(dec.cash), "choice": key_names(w, dec.choice), "long": key_names(w, dec.long),
           "short": key_names(w, dec.short)}
    if facts is not None:
        out["beta"] = dict(facts.get("beta") or {})
        out["weight"] = dict(facts.get("weight") or {})
    return out
