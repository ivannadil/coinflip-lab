"""Spell-preserving random twins of card H043 (Stack 2), and the chance stacks of its noise test. PAPER research only.

Written to the letter of the card's section "Coin-flip twin (G3) and the stack noise test"
(research/hypotheses/H043-long-short-stock-stack.md). Nothing here reads a price or a return: only the stack's
decisions (its choice sets and legs) and the keys' names.

1. Spells. For each sleeve and side, a spell is a maximal run of consecutive decisions of that sleeve in which one key
   is in that leg: its start decision i0 and its length L (decisions). A key that moves from the long leg to the short
   leg has two spells. The spells cover every decision whose position is held in the window: decisions with
   trade <= end and until > start (session indices; the runner passes S* and the last pre-lockbox session).
2. Draws. One generator per twin (the caller's: twin j numpy.random.default_rng([43, 0, j]); chance stack c
   [43, 1, c]; its twin j [43, 2, c, j]). The spells are drawn in this order: the start decision (its `decide`
   session), then the sleeve in R6's order, then the side (long before short), then the real key alphabetically (by
   its name). For each spell one key is drawn from the eligible keys sorted by name, with rng.integers(len(eligible)).
3. Eligible: in the sleeve's choice set at every decision of the spell, and not held by the twin's same sleeve, on
   either side, at any decision from i0-1 to i0+L (so twin spells never merge, as T1 of conventions 1.2). If no key is
   eligible, the choice-set requirement falls back to the start decision only (the no-merge rule stays). If still
   none, the spell is dropped from that twin and counted (no draw is made for it).
4. Kept from the real stack: every decision's session, trade, until, choice set and cash flag; each spell's start and
   length, so each leg's size at every decision is the real one less the dropped spells.
5. Recomputed for the twin by the stack (LSStockStack.held_weights): the beta-neutral sizing from the twin keys'
   betas, and everything of R7 to R9.

Because spells are drawn in order of their start, every spell drawn before one of the same sleeve starts at or
before it; so "held by the twin's same sleeve at a decision from i0-1 to i0+L" is "a spell of the same sleeve drawn
earlier with that key ends at i0-1 or later". busy[sleeve, key] keeps that last decision.

What the output holds outside the window. A decision not held in the window keeps its session fields and choice set,
with empty legs and cash = True: a twin holds nothing outside the window it is judged on.

Two readings the card leaves open (research/drafts/stack-2/BUILD-B-NOTES.md): the fallback keeps the no-merge rule;
and when drops empty a whole leg of a decision whose real leg was not empty, the twin holds T-bills at that decision
(both legs empty, cash = True; counted in `cash_from_drops`), since R5 cannot size a one-legged sleeve.

Speed. rng.integers(n) for n < 2**32 reads one 32-bit number u from the generator (two from each 64-bit output, the
low half first) and returns (u x n) >> 32, drawing again in the rare case Lemire's test rejects u; for n = 1 it reads
nothing. For the PCG64 family the draws below read that same stream directly (random_raw on a copy of each generator)
and leave every generator exactly where those integers() calls would have left it; so the keys drawn are the ones the
card's literal loop draws (tests/test_stack2_twins.py checks it against that loop). twin_decisions_many draws many
twins at once, spell by spell. Any other bit generator takes the literal loop.
"""
from __future__ import annotations

import copy
import dataclasses
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

R6_ORDER = ("SP06", "SP11", "SP12", "SP19", "SP27", "SE05", "N1", "N2", "N3")
SIDES = ("long", "short")
MASK32 = np.uint64(0xFFFFFFFF)
TWO32 = np.uint64(1 << 32)
FAST_BIT_GENERATORS = ("PCG64", "PCG64DXSM")
_EMPTY = np.zeros(0, dtype=np.int64)


@dataclass(frozen=True)
class Spell:
    sleeve: str
    side: str           # "long" or "short"
    key: int            # the key's index (the real stack's key)
    start: int          # i0: the start decision's position in the sleeve's list of decisions
    length: int         # L decisions
    decide: int         # the session index of the start decision (the first part of the draw order)


class TwinDecisions(dict):
    """A twin's decisions, {sleeve: [Decision, ...]} as LSStockStack.decisions gives them, with the draw's counts:
    spells (in the stack it copies), dropped (no eligible key), fallback (drawn from the start decision's choice set),
    cash_from_drops (decisions held in T-bills because drops emptied a leg)."""
    spells: int = 0
    dropped: int = 0
    fallback: int = 0
    cash_from_drops: int = 0


# ====================================================================================================== the plan
@dataclass
class Plan:
    """Everything the draws need from the stack being copied, fixed before any draw: its spells in the draw order,
    each spell's eligible keys before the no-merge rule (by rank: the position of the key's name in sorted order),
    and which spells make each leg at each decision."""
    decisions: dict
    keys: list
    sleeves: list
    lo: list                    # per sleeve: the first position held in the window (hi < lo: none)
    hi: list
    rank: np.ndarray            # K: each key index's rank by name
    by_rank: np.ndarray         # K: the key index of each rank
    sleeve: np.ndarray          # Q, in the draw order: the sleeve's position in `sleeves`
    side: np.ndarray            # Q: 0 long, 1 short
    key: np.ndarray             # Q: the real key index
    start: np.ndarray           # Q: i0 (position in the sleeve's full list)
    length: np.ndarray          # Q: L
    decide: np.ndarray          # Q: the session of the start decision
    cand: list                  # Q: ranks in the choice set at every decision of the spell (ascending)
    fallback: list              # Q: ranks in the choice set at the start decision (ascending)
    active: dict                # (sleeve position, side) -> list over window positions of arrays of spell indices
    window: tuple

    @property
    def Q(self) -> int:
        return int(len(self.key))

    def spells(self) -> list[Spell]:
        return [Spell(self.sleeves[s], SIDES[d], int(k), int(i), int(n), int(t))
                for s, d, k, i, n, t in zip(self.sleeve.tolist(), self.side.tolist(), self.key.tolist(),
                                            self.start.tolist(), self.length.tolist(), self.decide.tolist())]


def _sleeves(decisions: dict) -> list[str]:
    unknown = [s for s in decisions if s not in R6_ORDER]
    if unknown:
        raise ValueError(f"unknown sleeves {unknown}: the draw order is R6's {list(R6_ORDER)}")
    return [s for s in R6_ORDER if s in decisions]


def _ints(a, K: int, what: str) -> np.ndarray:
    a = np.asarray(a)
    if a.size == 0:
        return _EMPTY
    if a.dtype.kind not in "iu":
        raise ValueError(f"{what} must hold key indices (integers), not {a.dtype}")
    a = a.astype(np.int64, copy=False)
    if a.min() < 0 or a.max() >= K:
        raise ValueError(f"{what} holds a key index outside 0 .. {K - 1}")
    return a


def _forward_runs(M: np.ndarray) -> np.ndarray:
    """n x K: the number of consecutive rows from each row on where M is True (0 where it is False)."""
    out = np.zeros(M.shape, dtype=np.int64)
    if len(M):
        out[-1] = M[-1]
        for p in range(len(M) - 2, -1, -1):
            out[p] = (out[p + 1] + 1) * M[p]
    return out


def plan(decisions: dict, data=None, start=None, end=None, keys=None) -> Plan:
    """The plan of draws for a stack's decisions on the window start .. end (session indices; None: unbounded).
    `data` (an LSData) gives the keys' names; `keys` may be given instead."""
    names = list(keys if keys is not None else data.keys)
    K = len(names)
    if len(set(names)) != K:
        raise ValueError("the keys' names must be distinct")
    by_rank = np.array(sorted(range(K), key=lambda k: names[k]), dtype=np.int64)
    rank = np.empty(K, dtype=np.int64)
    rank[by_rank] = np.arange(K)
    lo_w = -np.inf if start is None else int(start)
    hi_w = np.inf if end is None else int(end)
    sleeves = _sleeves(decisions)
    cols = {name: [] for name in ("sleeve", "side", "key", "start", "length", "decide", "pos")}
    los, his, run_tables = [], [], []
    for si, s in enumerate(sleeves):
        decs = list(decisions[s])
        decide = np.array([int(d.decide) for d in decs], dtype=np.int64)
        if len(decide) > 1 and not (np.diff(decide) > 0).all():
            raise ValueError(f"{s}: decisions must be in time order, one per session")
        held = np.array([int(d.trade) <= hi_w and int(d.until) > lo_w for d in decs], dtype=bool)
        where = np.flatnonzero(held)
        if len(where) and where[-1] - where[0] + 1 != len(where):
            raise ValueError(f"{s}: the decisions held in the window are not consecutive")
        lo, hi = (int(where[0]), int(where[-1])) if len(where) else (0, -1)
        los.append(lo)
        his.append(hi)
        n = hi - lo + 1
        choice = np.zeros((max(n, 0), K), dtype=bool)
        legs = [np.zeros((max(n, 0), K), dtype=bool), np.zeros((max(n, 0), K), dtype=bool)]
        for p in range(n):
            d = decs[lo + p]
            choice[p, _ints(d.choice, K, f"{s} choice")] = True
            lg, sh = _ints(d.long, K, f"{s} long leg"), _ints(d.short, K, f"{s} short leg")
            legs[0][p, lg] = True
            legs[1][p, sh] = True
            if legs[0][p, sh].any():
                raise ValueError(f"{s}: a key is in both legs of the decision of session {int(d.decide)}")
        run_tables.append(_forward_runs(choice))
        for side in (0, 1):
            M = legs[side]
            if not n:
                continue
            first = M.copy()
            first[1:] &= ~M[:-1]
            runs = _forward_runs(M)
            p0, k = np.nonzero(first)
            cols["sleeve"].append(np.full(len(k), si))
            cols["side"].append(np.full(len(k), side))
            cols["key"].append(k)
            cols["start"].append(lo + p0)
            cols["length"].append(runs[p0, k])
            cols["decide"].append(decide[lo + p0])
            cols["pos"].append(p0)
    cat = {name: (np.concatenate(v).astype(np.int64) if v else _EMPTY) for name, v in cols.items()}
    order = np.lexsort((rank[cat["key"]], cat["side"], cat["sleeve"], cat["decide"]))
    cat = {name: v[order] for name, v in cat.items()}
    cand, fall, memo, memo_f = [], [], {}, {}
    for si, pos, length in zip(cat["sleeve"].tolist(), cat["pos"].tolist(), cat["length"].tolist()):
        tag = (si, pos, length)
        if tag not in memo:
            memo[tag] = np.sort(rank[np.flatnonzero(run_tables[si][pos] >= length)])
        if (si, pos) not in memo_f:
            memo_f[(si, pos)] = np.sort(rank[np.flatnonzero(run_tables[si][pos] >= 1)])
        cand.append(memo[tag])
        fall.append(memo_f[(si, pos)])
    active = {}
    for si in range(len(sleeves)):
        n = his[si] - los[si] + 1
        for side in (0, 1):
            q = np.flatnonzero((cat["sleeve"] == si) & (cat["side"] == side))
            per = [[] for _ in range(max(n, 0))]
            for qi, p0, length in zip(q.tolist(), cat["pos"][q].tolist(), cat["length"][q].tolist()):
                for p in range(p0, p0 + length):
                    per[p].append(qi)
            active[(si, side)] = [np.array(x, dtype=np.int64) for x in per]
    return Plan(decisions, names, sleeves, los, his, rank, by_rank, cat["sleeve"], cat["side"], cat["key"],
                cat["start"], cat["length"], cat["decide"], cand, fall, active, (start, end))


def spells(decisions: dict, keys=None, start=None, end=None) -> list[Spell]:
    """The stack's spells (section 1) in the draw order (section 2). Without `keys` (the keys' names) the real keys
    are ordered by index instead of by name."""
    if keys is None:
        K = 1 + max([int(np.max(d.choice)) for decs in decisions.values() for d in decs if np.size(d.choice)]
                    + [int(np.max(x)) for decs in decisions.values() for d in decs for x in (d.long, d.short)
                       if np.size(x)] + [-1])
        keys = [f"{k:012d}" for k in range(K)]
    return plan(decisions, start=start, end=end, keys=keys).spells()


# ====================================================================================================== the draws
class _Streams:
    """The 32-bit numbers each generator's integers() would read, one row per generator: a half kept from an
    earlier call first, then the low and the high half of each 64-bit output (PCG64 family), read from a copy."""

    def __init__(self, rngs, need: int):
        self.rngs = list(rngs)
        self.state0 = [copy.deepcopy(r.bit_generator.state) for r in self.rngs]
        self.head = np.array([int(s["has_uint32"]) for s in self.state0], dtype=np.int64)
        self.head_value = np.array([int(s["uinteger"]) for s in self.state0], dtype=np.uint64)
        self.gens = []
        for r, s in zip(self.rngs, self.state0):
            g = type(r.bit_generator)()
            g.state = copy.deepcopy(s)
            self.gens.append(g)
        self.H = np.zeros((len(self.rngs), 0), dtype=np.uint64)
        self.ptr = np.zeros(len(self.rngs), dtype=np.int64)
        self._grow(max(int(need), 16))

    def _grow(self, halves: int) -> None:
        n_raw = (int(halves) + 1) // 2
        block = np.empty((len(self.gens), 2 * n_raw), dtype=np.uint64)
        for t, g in enumerate(self.gens):
            raw = np.asarray(g.random_raw(n_raw), dtype=np.uint64)
            block[t, 0::2] = raw & MASK32
            block[t, 1::2] = raw >> np.uint64(32)
        self.H = np.concatenate([self.H, block], axis=1)

    def take(self, rows: np.ndarray) -> np.ndarray:
        p = self.ptr[rows]
        idx = p - self.head[rows]
        while idx.size and idx.max() >= self.H.shape[1]:
            self._grow(max(self.H.shape[1], 64))
        out = self.H[rows, np.maximum(idx, 0)]
        first = idx < 0
        if first.any():
            out[first] = self.head_value[rows[first]]
        self.ptr[rows] = p + 1
        return out

    def finish(self) -> None:
        """Leave each generator where its integers() calls would have left it."""
        for t, r in enumerate(self.rngs):
            used = int(self.ptr[t])
            if used == 0:
                continue
            state = copy.deepcopy(self.state0[t])
            if state["has_uint32"]:
                used -= 1
                state["has_uint32"] = 0
                if used == 0:
                    r.bit_generator.state = state
                    continue
            n_raw = (used + 1) // 2
            g = type(r.bit_generator)()
            g.state = copy.deepcopy(self.state0[t])
            last = int(np.asarray(g.random_raw(n_raw), dtype=np.uint64)[-1])
            new = g.state
            new["has_uint32"] = used % 2
            new["uinteger"] = last >> 32
            r.bit_generator.state = new


def _lemire(streams: _Streams, rows: np.ndarray, n: np.ndarray) -> np.ndarray:
    """What rng.integers(n) returns for each generator in rows (every n at least 2), reading as numpy reads."""
    n64 = n.astype(np.uint64)
    m = streams.take(rows) * n64
    out = (m >> np.uint64(32)).astype(np.int64)
    left = m & MASK32
    if (left < n64).any():                   # only then can Lemire's test reject (its threshold is below n)
        low = np.flatnonzero(left < n64)
        thr = (TWO32 - n64[low]) % n64[low]
        redo = low[left[low] < thr]
        while redo.size:
            m2 = streams.take(rows[redo]) * n64[redo]
            out[redo] = (m2 >> np.uint64(32)).astype(np.int64)
            t2 = (TWO32 - n64[redo]) % n64[redo]
            redo = redo[(m2 & MASK32) < t2]
    return out


def _index(streams: _Streams, rows: np.ndarray, n: np.ndarray) -> np.ndarray:
    """rng.integers(n) for each row (n >= 1): n = 1 reads nothing and gives 0."""
    j = np.zeros(len(rows), dtype=np.int64)
    many = n >= 2
    if many.all():
        return _lemire(streams, rows, n)
    if many.any():
        j[many] = _lemire(streams, rows[many], n[many])
    return j


def _pick(ok: np.ndarray, n: np.ndarray, j: np.ndarray) -> np.ndarray:
    """For each row of ok (C-ordered), the column of its j-th True (j counted from 0)."""
    nz = ok.reshape(-1).nonzero()[0]
    start = np.cumsum(n) - n
    return nz[start + j] - np.arange(len(n)) * ok.shape[1]


def _draw_fast(pl: Plan, rngs) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Every generator's draws at once, spell by spell. busy[sleeve] is generators x keys: the last decision at which
    that twin's sleeve holds the key (-2: none)."""
    T, Q, A = len(rngs), pl.Q, len(pl.keys)
    streams = _Streams(rngs, Q + 8)
    busy = [np.full((T, A), -2, dtype=np.int32) for _ in range(max(len(pl.sleeves), 1))]
    draws = np.full((T, Q), -1, dtype=np.int32)
    dropped = np.zeros(T, dtype=np.int64)
    fell = np.zeros(T, dtype=np.int64)
    every = np.arange(T)
    sl, st, ln = pl.sleeve.tolist(), pl.start.tolist(), pl.length.tolist()
    for q in range(Q):
        s, i0, last = sl[q], st[q], st[q] + ln[q] - 1
        E = pl.cand[q]
        bs = busy[s]
        ok = bs[:, E] < i0 - 1
        n = np.count_nonzero(ok, axis=1)
        if n.all():
            j = _index(streams, every, n)
            a = E[_pick(ok, n, j)]
            bs[every, a] = last
            draws[:, q] = a
            continue
        main = np.flatnonzero(n > 0)
        if main.size:
            j = _index(streams, main, n[main])
            a = E[_pick(ok[main], n[main], j)]
            bs[main, a] = last
            draws[main, q] = a
        rest = np.flatnonzero(n == 0)
        F = pl.fallback[q]
        okf = bs[rest][:, F] < i0 - 1
        nf = np.count_nonzero(okf, axis=1)
        dropped[rest[nf == 0]] += 1
        use = nf > 0
        if use.any():
            rows = rest[use]
            fell[rows] += 1
            j = _index(streams, rows, nf[use])
            a = F[_pick(okf[use], nf[use], j)]
            bs[rows, a] = last
            draws[rows, q] = a
    streams.finish()
    return draws, dropped, fell


def _draw_literal(pl: Plan, rng) -> tuple[np.ndarray, int, int]:
    """The card's loop as written, with rng.integers(len(eligible)) per spell (any bit generator)."""
    busy = np.full((max(len(pl.sleeves), 1), len(pl.keys)), -2, dtype=np.int64)
    draws = np.full(pl.Q, -1, dtype=np.int64)
    dropped = fell = 0
    for q in range(pl.Q):
        s, i0 = int(pl.sleeve[q]), int(pl.start[q])
        E = pl.cand[q]
        eligible = E[busy[s, E] < i0 - 1]
        if not len(eligible):
            F = pl.fallback[q]
            eligible = F[busy[s, F] < i0 - 1]
            if not len(eligible):
                dropped += 1
                continue
            fell += 1
        a = int(eligible[int(rng.integers(len(eligible)))])
        busy[s, a] = i0 + int(pl.length[q]) - 1
        draws[q] = a
    return draws, dropped, fell


def _draw(pl: Plan, rngs) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    rngs = list(rngs)
    if all(type(r.bit_generator).__name__ in FAST_BIT_GENERATORS for r in rngs):
        return _draw_fast(pl, rngs)
    out = [_draw_literal(pl, r) for r in rngs]
    return (np.array([o[0] for o in out]).reshape(len(rngs), pl.Q), np.array([o[1] for o in out]),
            np.array([o[2] for o in out]))


# ====================================================================================================== the twins
def _build(pl: Plan, draw: np.ndarray, dropped: int, fell: int) -> TwinDecisions:
    out = TwinDecisions()
    cash_from_drops = 0
    for si, s in enumerate(pl.sleeves):
        decs = pl.decisions[s]
        lo, hi = pl.lo[si], pl.hi[si]
        longs, shorts = pl.active[(si, 0)], pl.active[(si, 1)]
        new = []
        for i, d in enumerate(decs):
            if i < lo or i > hi:
                new.append(dataclasses.replace(d, long=_EMPTY, short=_EMPTY, cash=True))
                continue
            if d.cash:
                new.append(dataclasses.replace(d, long=_EMPTY, short=_EMPTY, cash=True))
                continue
            p = i - lo
            got = []
            for q in (longs[p], shorts[p]):
                r = draw[q]
                got.append(np.sort(pl.by_rank[r[r >= 0]]))
            lg, sh = got
            if (not len(lg) and np.size(d.long)) or (not len(sh) and np.size(d.short)):
                cash_from_drops += 1
                new.append(dataclasses.replace(d, long=_EMPTY, short=_EMPTY, cash=True))
                continue
            new.append(dataclasses.replace(d, long=lg, short=sh, cash=False))
        out[s] = new
    out.spells, out.dropped, out.fallback, out.cash_from_drops = pl.Q, int(dropped), int(fell), cash_from_drops
    return out


class TwinBatch(Sequence):
    """Many twins of one stack, drawn together; twin j's decisions are built when asked for (batch[j])."""

    def __init__(self, pl: Plan, draws: np.ndarray, dropped: np.ndarray, fallback: np.ndarray):
        self.plan, self.draws = pl, draws
        self.dropped, self.fallback = np.asarray(dropped), np.asarray(fallback)

    @property
    def spells(self) -> int:
        return self.plan.Q

    def __len__(self) -> int:
        return int(self.draws.shape[0])

    def __getitem__(self, j):
        if isinstance(j, slice):
            return [self[i] for i in range(*j.indices(len(self)))]
        return _build(self.plan, self.draws[j], int(self.dropped[j]), int(self.fallback[j]))


def twin_decisions_many(decisions: dict, data, rngs, start=None, end=None, prepared: Plan | None = None) -> TwinBatch:
    """One twin per generator in `rngs` (each drawn exactly as twin_decisions would draw it with that generator).
    `prepared` is plan(decisions, data, start, end), when the caller has it already."""
    pl = prepared if prepared is not None else plan(decisions, data, start, end)
    draws, dropped, fell = _draw(pl, rngs)
    return TwinBatch(pl, draws, dropped, fell)


def twin_decisions(decisions: dict, data, rng, start=None, end=None, prepared: Plan | None = None) -> TwinDecisions:
    """A spell-preserving random twin of the stack's decisions (module docstring), drawn with `rng`. The same function
    makes chance stacks (the noise test: rng numpy.random.default_rng([43, 1, c]))."""
    return twin_decisions_many(decisions, data, [rng], start, end, prepared)[0]
