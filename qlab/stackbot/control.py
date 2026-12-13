"""The control book: one coin-flip twin of the whole stack, drawn live (BOT-SPEC section 9; card "The shadow bot" and
its G3 twin; BOT-SPEC-DECISIONS item 3).

At each real decision of a sleeve (made, not skipped or failed) each side's leg is compared with the sleeve's previous
made decision: keys in both are continuing spells, keys only in the previous leg ended spells, keys only in the new leg
new spells (a decision in cash ends every spell of its sleeve; a key that moves from long to short ends one spell and
starts another). Ended real spells end their control spells. New spells are drawn in the card's order: by decision
date, then sleeve in R6's order, then side (long before short), then the real key alphabetically. For each,

    eligible = the sleeve's choice set at the decision, sorted by key,
               minus every key the control's same sleeve holds, on either side, at the sleeve's previous decision or at
               this one (continuing spells and spells already drawn here),
    the key  = eligible[rng.integers(len(eligible))], or the spell is dropped (and counted) when nothing is eligible.

This is the card's twin under its fallback rule, the only one a live draw can apply: eligibility is checked at the
spell's start alone, because the real spell's length is not known yet; so a control key can leave the choice set during
a spell, and is held until the real spell ends. One generator, numpy.random.default_rng([43, 3]), serves the bot's
whole life; its state is stored before and after each decision day's draws. These are the live control's only
differences from G3's twin (the lead's item 3). ls_twins.twin_decisions draws from a whole history, so it is not used
live (note N3). Everything else (sizing from the control keys' betas, netting, band, cap, Rule 201, halts, stopped
trading, costs) is the book's: the same held_weights and run_ls with the control's decisions.
"""
from __future__ import annotations

import copy
import json
from dataclasses import dataclass

import numpy as np

SEED = (43, 3)
SLEEVES = ("SP06", "SP11", "SP12", "SP19", "SP27", "SE05", "N1", "N2", "N3")      # card R6's order
SIDES = ("long", "short")


@dataclass
class Spell:
    sleeve: str
    side: str                        # "long" or "short"
    real_key: str
    control_key: str | None          # None: dropped (nothing was eligible)
    start: str                       # the decide date of the spell's first decision
    end: str | None = None           # the decide date of its last decision (None while open)
    eligible: int = 0
    id: int | None = None            # the ledger's id, once stored

    def as_dict(self) -> dict:
        return {"sleeve": self.sleeve, "side": self.side, "real_key": self.real_key, "control_key": self.control_key,
                "start": self.start, "end": self.end, "eligible": self.eligible}


@dataclass
class RealDecision:
    """A real sleeve's decision by key name: its choice set and legs (empty in cash)."""
    sleeve: str
    decide: str
    cash: bool
    choice: list
    long: list
    short: list


def new_rng():
    return np.random.default_rng(list(SEED))


def rng_state(rng) -> str:
    """The generator's whole state as JSON (stored before and after each decision day's draws)."""
    return json.dumps(rng.bit_generator.state, sort_keys=True)


def rng_from(state: str):
    """A generator restored to a stored state."""
    st = json.loads(state)
    bg = getattr(np.random, st["bit_generator"])()
    bg.state = st
    return np.random.Generator(bg)


def draw(rng, decide: str, real: list[RealDecision],
         open_spells: list[Spell]) -> tuple[list[Spell], list[Spell], dict[str, dict]]:
    """The control's draws of one decision day.

    real: the sleeves' real decisions made at `decide` (any order; they are taken in R6's order).
    open_spells: the control's spells still open before this day: each sleeve's spells at its previous made decision
    (dropped ones included, without a key), so their keys are what the control's sleeve held at decision i0 - 1.

    Returns (new spells, ended spells (their `end` left for the caller), {sleeve: {"long": [...], "short": [...],
    "cash": bool, "dropped": n}}): the control's legs at this decision. Dropped spells are open spells without a key."""
    by_sleeve = {d.sleeve: d for d in real}
    new_spells: list[Spell] = []
    ended: list[Spell] = []
    legs: dict[str, dict] = {}
    for sid in SLEEVES:
        if sid not in by_sleeve:
            continue
        dec = by_sleeve[sid]
        mine = [sp for sp in open_spells if sp.sleeve == sid]
        held_here: set = set()
        keep: list[Spell] = []
        for side in SIDES:
            leg = set() if dec.cash else set(getattr(dec, side))
            for sp in mine:
                if sp.side != side:
                    continue
                if sp.real_key in leg:
                    keep.append(sp)
                    if sp.control_key is not None:
                        held_here.add(sp.control_key)
                else:
                    ended.append(sp)
        before = {sp.control_key for sp in mine if sp.control_key is not None}
        choice = sorted(set(dec.choice))
        for side in SIDES:
            leg = [] if dec.cash else sorted(getattr(dec, side))
            continuing = {sp.real_key for sp in keep if sp.side == side}
            for real_key in leg:
                if real_key in continuing:
                    continue
                eligible = [k for k in choice if k not in before and k not in held_here]
                key = eligible[int(rng.integers(len(eligible)))] if eligible else None
                sp = Spell(sid, side, real_key, key, decide, None, len(eligible))
                new_spells.append(sp)
                if key is not None:
                    held_here.add(key)
        active = keep + [sp for sp in new_spells if sp.sleeve == sid]
        out = {side: sorted(sp.control_key for sp in active if sp.side == side and sp.control_key is not None)
               for side in SIDES}
        dropped = sum(1 for sp in new_spells if sp.sleeve == sid and sp.control_key is None)
        cash = bool(dec.cash)
        if not cash and ((not out["long"] and dec.long) or (not out["short"] and dec.short)):
            cash = True                     # drops emptied a whole leg: T-bills there (builder B's reading 15)
            out = {"long": [], "short": []}
        legs[sid] = {**out, "cash": cash, "dropped": dropped}
    return new_spells, ended, legs


def draw_sequence(decisions_in_order: list[tuple[str, list[RealDecision]]], rng=None) -> list[dict]:
    """draw() over a whole sequence of decision days in memory (the behaviour fingerprint's control): returns each day's
    control legs. Spells are tracked by (sleeve, side, real key)."""
    rng = rng if rng is not None else new_rng()
    open_spells: list[Spell] = []
    out = []
    for decide, real in decisions_in_order:
        new, ended, legs = draw(rng, decide, real, copy.deepcopy(open_spells))
        gone = {(sp.sleeve, sp.side, sp.real_key) for sp in ended}
        open_spells = [sp for sp in open_spells if (sp.sleeve, sp.side, sp.real_key) not in gone] + new
        out.append({"decide": decide, "legs": legs})
    return out
