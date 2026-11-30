"""Coin-flip twins for stock rules (section 9 of research/CONVENTIONS-STOCKS.md). Paper research only.

A twin keeps everything about the rule's trades except which stocks it holds. If the rule's choice of stocks is
skill, it should beat nearly all of its twins; a twin test only says how often blind luck does as well.

stock_swap: the rule's trades, taken in order of entry, are each moved to a key drawn uniformly at random from the
eligible keys. Eligible: in the universe at the trade's entry, with a daily bar that day, not held by the twin at any
segment the trade spans, and (match="vol_quintile") in the same volatility quintile as the rule's key on the entry
day. The moved trade keeps its entry, its exit and its weights, segment by segment, so the twin has the rule's timing,
exposure, number of positions, holding times and riskiness. Two choices of this module go beyond the page
(research/drafts/league-4/ENGINE-NOTES.md, items T1 and T2): a key is also not eligible when the twin holds it in the
segment just before or just after the trade (otherwise two trades would merge into one and lose a round trip of
costs), and a trade whose weight rises later in its life (a resize) needs the new key in the universe on those days
too, because the engine would refuse the twin otherwise.

    volatility   the standard deviation (n - 1 in the denominator) of a key's daily close-to-close total returns,
                 (1 + night) x (1 + day) - 1, over the 60 sessions before the day, with at least 40 of them present
    quintiles    of the keys in that day's universe whose volatility is known, by rank: quintile 1 + floor(5 i / n)
                 for the key ranked i (0 the calmest) among n; 0 means unknown
    fallbacks    a rule key of unknown volatility draws among eligible keys of unknown volatility, else among all
                 eligible keys; an empty quintile gives way to the nearest one with an eligible key (the calmer on a
                 tie), and if only keys of unknown volatility are eligible, one of them is drawn; with nothing
                 eligible the trade is dropped from that twin and counted

day_shuffle_trades: the same keys on other days of the same calendar year (each trade keeps its key, its place in
the day and its weights, and moves to a random day with the same session lengths over its span).

custom: the rule's own null_weights(panel, rng) -> (W, N), handed panel.for_rules().

A twin goes through the engine's arithmetic (qlab/stocks/engine.py) with the same costs. twin_test scores each
stock-swap twin from its trades directly, which gives the same daily numbers as running the engine on the twin's
weights (tests/test_stocks_build.py checks it to 1e-12) at a small fraction of the time.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ..config import TRADING_DAYS
from . import engine
from .costs import StockCostModel
from .panel import StockPanel

VOL_WINDOW = 60
VOL_MIN = 40
QUINTILES = 5
SAME_AS_RULE_TWINS = 20          # when this many twins in a row are the rule itself, the twin tests nothing
MATCHES = ("vol_quintile", "none")
KINDS = ("stock_swap", "day_shuffle_trades", "custom")


class SwapResult(tuple):
    """(W, N) of a twin, unpacked like a pair; `.dropped` is how many of the rule's trades it could not place."""

    def __new__(cls, W, N, dropped: int):
        out = super().__new__(cls, (W, N))
        out.dropped = int(dropped)
        return out

    @property
    def W(self):
        return self[0]

    @property
    def N(self):
        return self[1]


# ====================================================================================================== volatility
def volatility(panel: StockPanel, window: int = VOL_WINDOW, min_obs: int = VOL_MIN) -> np.ndarray:
    """D x K: the standard deviation of each key's daily close-to-close total return over the `window` sessions
    before each day, NaN with fewer than `min_obs` of them present."""
    with np.errstate(all="ignore"):
        x = (1.0 + panel.night) * (1.0 + panel.day) - 1.0
    ok = np.isfinite(x)
    x0 = np.where(ok, x, 0.0)
    D, K = x.shape
    c1, c2, cn = (np.zeros((D + 1, K)) for _ in range(3))
    np.cumsum(x0, axis=0, out=c1[1:])
    np.cumsum(x0 * x0, axis=0, out=c2[1:])
    np.cumsum(ok, axis=0, out=cn[1:])
    hi = np.arange(D)                                   # the window is days d - window .. d - 1
    lo = np.maximum(hi - window, 0)
    n = cn[hi] - cn[lo]
    s1 = c1[hi] - c1[lo]
    s2 = c2[hi] - c2[lo]
    with np.errstate(all="ignore"):
        var = (s2 - s1 * s1 / n) / (n - 1.0)
    vol = np.sqrt(np.maximum(var, 0.0))
    vol[n < min_obs] = np.nan
    return vol


def vol_quintiles(panel: StockPanel, vol: np.ndarray | None = None) -> np.ndarray:
    """D x K integers: each key's volatility quintile among the day's universe keys of known volatility (1 the
    calmest, 5 the jumpiest); 0 for a key of unknown volatility or outside the universe."""
    vol = volatility(panel) if vol is None else vol
    D, K = vol.shape
    q = np.zeros((D, K), dtype=np.int8)
    known = np.isfinite(vol) & (panel.U == 1)
    for d in range(D):
        idx = np.flatnonzero(known[d])
        n = len(idx)
        if not n:
            continue
        order = idx[np.argsort(vol[d, idx], kind="stable")]
        q[d, order] = 1 + (QUINTILES * np.arange(n)) // n
    return q


# ====================================================================================================== the rule's trades
@dataclass
class Runs:
    """The rule's trades in its target weights, in order of entry."""
    key: np.ndarray             # J: the rule's key of each trade
    s0: np.ndarray              # J: first slot
    s1: np.ndarray              # J: last slot (may be the slot after the panel)
    entry_day: np.ndarray       # J: the day of the entry transition
    offsets: np.ndarray         # J + 1: where each trade's slot weights start in `w`
    w: np.ndarray               # the trades' weights, slot by slot, one after another
    elem_run: np.ndarray        # inside-the-panel slots of every trade: which trade, which slot, which weight
    elem_slot: np.ndarray
    elem_w: np.ndarray
    trans_run: np.ndarray       # transitions inside the panel: which trade, into which slot, how much traded
    trans_slot: np.ndarray
    trans_dw: np.ndarray
    rise_extra: dict            # trade -> days of later rises (beyond the entry), for the universe rule

    @property
    def J(self) -> int:
        return len(self.key)


def rule_runs(T: np.ndarray, g: engine.Grid) -> Runs:
    S = g.S
    by_key = np.ascontiguousarray(T.T)
    held = by_key != 0
    entry = held.copy()
    entry[:, 1:] &= ~held[:, :-1]
    exit_ = held.copy()
    exit_[:, :-1] &= ~held[:, 1:]
    k, s0 = np.nonzero(entry)
    _, s1 = np.nonzero(exit_)
    keep = s0 < S
    k, s0, s1 = k[keep], s0[keep], s1[keep]
    order = np.lexsort((k, s0))
    k, s0, s1 = k[order], s0[order], s1[order]
    lengths = s1 - s0 + 1
    offsets = np.r_[0, np.cumsum(lengths)].astype(np.int64)
    run_of = np.repeat(np.arange(len(k)), lengths)
    slot = s0[run_of] + (np.arange(offsets[-1]) - offsets[run_of])
    w = T[slot, k[run_of]] if len(k) else np.zeros(0)
    inside = slot < S
    prev = np.r_[0.0, w[:-1]]
    prev[offsets[:-1]] = 0.0                                    # each trade starts from nothing
    change = w - prev
    t_run, t_slot, t_dw = [run_of[inside]], [slot[inside]], [np.abs(change)[inside]]
    exit_slot = s1 + 1
    out_ok = exit_slot <= S          # a sale at the last close is kept: a day-shuffle twin may move it inside
    t_run.append(np.arange(len(k))[out_ok])
    t_slot.append(exit_slot[out_ok])
    t_dw.append(np.abs(w[offsets[1:] - 1])[out_ok] if len(k) else np.zeros(0))
    trans_run, trans_slot, trans_dw = (np.concatenate(x) for x in (t_run, t_slot, t_dw))
    moved = trans_dw > 0
    trans_run, trans_slot, trans_dw = trans_run[moved], trans_slot[moved], trans_dw[moved]
    rises = change > engine.RISE_TOLERANCE
    rises[offsets[:-1]] = False                                 # the entry itself is checked separately
    rise_extra: dict[int, list] = {}
    for j, s in zip(run_of[rises].tolist(), slot[rises].tolist()):
        rise_extra.setdefault(j, []).append(int(g.tau[s]))
    return Runs(k, s0, s1, g.tau[s0].astype(np.int64), offsets, w, run_of[inside], slot[inside], w[inside],
                trans_run, trans_slot, trans_dw, rise_extra)


def _static_eligible(runs: Runs, panel: StockPanel, has: np.ndarray, shift_days: np.ndarray | None = None) -> np.ndarray:
    """J x K: keys in the universe and with a daily bar at each trade's entry, and in the universe on the days its
    weight rises again."""
    days = runs.entry_day if shift_days is None else runs.entry_day + shift_days
    ok = (panel.U[days] == 1) & has[days]
    for j, extra in runs.rise_extra.items():
        delta = 0 if shift_days is None else int(shift_days[j])
        for d in extra:
            ok[j] &= panel.U[d + delta] == 1
    return ok


# ====================================================================================================== assignment
def _effective_end(s1, keys, nxt: np.ndarray | None, S: int):
    """The last slot a trade ending at s1 is held in each key: a sale that cannot be filled waits for the next
    transition that can (qlab/stocks/engine.py)."""
    if nxt is None:
        return np.broadcast_to(s1, np.shape(keys)).copy()
    s1 = np.broadcast_to(s1, np.shape(keys))
    out = np.where(s1 >= S, S, nxt[np.minimum(s1 + 1, S + 1), keys] - 1)
    return np.minimum(np.maximum(out, s1), S)


def _assign_swaps(runs: Runs, static: np.ndarray, n: int, rng: np.random.Generator, match: str,
                  q: np.ndarray | None, nxt: np.ndarray | None = None, S: int | None = None) -> np.ndarray:
    """n x J keys for n stock-swap twins at once (-1: the trade is dropped from that twin)."""
    J, K = static.shape
    out = np.full((n, J), -1, dtype=np.int64)
    busy = np.full((n, K), -3, dtype=np.int64)              # the last slot each twin holds in each key
    rows = np.arange(n)
    for j in range(J):
        cand = static[j][None, :] & (busy < runs.s0[j] - 1)
        if match == "vol_quintile":
            pool = _matched_pool(cand, q[runs.entry_day[j]], int(q[runs.entry_day[j], runs.key[j]]))
        else:
            pool = cand
        score = rng.random((n, K))
        score[~pool] = -1.0
        choice = score.argmax(axis=1)
        ok = pool[rows, choice]
        out[ok, j] = choice[ok]
        busy[rows[ok], choice[ok]] = _effective_end(runs.s1[j], choice[ok], nxt, S)
    return out


def _matched_pool(cand: np.ndarray, q_day: np.ndarray, q_rule: int) -> np.ndarray:
    """The keys each twin may draw from under match="vol_quintile" (section 9's fallbacks)."""
    if q_rule == 0:
        unknown = cand & (q_day == 0)[None, :]
        return np.where(unknown.any(axis=1)[:, None], unknown, cand)
    present = np.stack([(cand & (q_day == level)[None, :]).any(axis=1) for level in range(1, QUINTILES + 1)], axis=1)
    target = np.zeros(cand.shape[0], dtype=np.int64)
    preference = sorted(range(1, QUINTILES + 1), key=lambda level: (abs(level - q_rule), level))
    for level in reversed(preference):                    # the most preferred level with a candidate wins
        target = np.where(present[:, level - 1], level, target)
    same = cand & (q_day[None, :] == target[:, None])
    return np.where((target > 0)[:, None], same, cand)


def _assign_shuffles(runs: Runs, panel: StockPanel, g: engine.Grid, has: np.ndarray, rng: np.random.Generator,
                     nxt: np.ndarray | None = None):
    """(keys, slot shifts) of one day-shuffle twin: each trade keeps its key and moves by a whole number of days
    within the calendar year of its entry, to days with the same session lengths over its span (so the shift in
    slots is the same for every slot of the trade). A trade still open at the panel's end stays where it is."""
    J, D = runs.J, g.D
    keys = runs.key.copy()
    shift = np.zeros(J, dtype=np.int64)
    years = panel.days.year.to_numpy()
    nb = g.n_bars
    short = np.r_[0, np.cumsum(nb < g.B)]                      # early closes so far, for a quick pattern check
    first_of_year = {y: int(np.flatnonzero(years == y)[0]) for y in np.unique(years)}
    last_of_year = {y: int(np.flatnonzero(years == y)[-1]) for y in np.unique(years)}
    taken: dict[int, tuple[list, list]] = {}
    first_day = g.slot_day[runs.s0]
    last_day = g.slot_day[runs.s1]
    for j in range(J):
        k, e = int(runs.key[j]), int(runs.entry_day[j])
        d0, d1 = int(first_day[j]), int(last_day[j])
        if d1 >= D:                                             # open at the end: no move
            cand = np.zeros(1, dtype=np.int64)
        else:
            y = years[e]
            cand = np.arange(first_of_year[y] - e, last_of_year[y] - e + 1, dtype=np.int64)
            cand = cand[(d0 + cand >= 0) & (d1 + cand <= D - 1)]
            if len(cand):
                a, b = d0 + cand, d1 + cand
                if short[d1 + 1] - short[d0] == 0:             # no early close in the span: none in the new one
                    cand = cand[short[b + 1] - short[a] == 0]
                else:
                    cand = cand[[np.array_equal(nb[d0:d1 + 1], nb[x:x + d1 - d0 + 1]) for x in a]]
        if len(cand):
            ent = e + cand
            ok = (panel.U[ent, k] == 1) & has[ent, k]
            for d in runs.rise_extra.get(j, []):
                ok &= panel.U[np.minimum(d + cand, D - 1), k] == 1
            cand = cand[ok]
        if len(cand):
            slot_shift = g.day_start[np.minimum(d0 + cand, D)] - g.day_start[d0]
            lo = runs.s0[j] + slot_shift
            hi = _effective_end(runs.s1[j] + slot_shift, np.full(len(cand), k), nxt, g.S)
            if k in taken:
                starts, ends = (np.array(x) for x in taken[k])
                clash = (hi[:, None] >= starts[None, :] - 1) & (lo[:, None] <= ends[None, :] + 1)
                free = ~clash.any(axis=1)
                cand, slot_shift, lo, hi = cand[free], slot_shift[free], lo[free], hi[free]
        if not len(cand):
            keys[j] = -1
            continue
        pick = int(rng.integers(len(cand)))
        shift[j] = int(slot_shift[pick])
        starts, ends = taken.setdefault(k, ([], []))
        starts.append(int(lo[pick]))
        ends.append(int(hi[pick]))
    return keys, shift


# ====================================================================================================== scoring a twin
class _Evaluator:
    """The daily net returns of twins built from the rule's trades (each with a new key and a slot shift)."""

    def __init__(self, runs: Runs, mk: engine.Market):
        self.runs, self.mk = runs, mk
        g = mk.grid
        self.S, self.D = g.S, g.D
        self.excess = mk.R - mk.rf[:, None]
        self.nt = mk.nt_cum() if not mk.complete else None
        self.nxt = engine.next_tradable(mk) if not mk.complete else None

    def daily(self, keys: np.ndarray, shift: np.ndarray | None = None) -> np.ndarray:
        runs, mk, S = self.runs, self.mk, self.S
        shift = np.zeros(runs.J, dtype=np.int64) if shift is None else shift
        placed = keys >= 0
        slow = np.zeros(runs.J, dtype=bool)
        if self.nt is not None and placed.any():
            kk = np.where(placed, keys, 0)
            a = runs.s0 + shift
            b = np.minimum(runs.s1 + shift + 2, S + 1)
            slow = placed & (self.nt[b, kk] - self.nt[a, kk] > 0)
        fast = placed & ~slow
        gross = np.zeros(S)
        cost = np.zeros(S)
        m = fast[runs.elem_run]
        if m.any():
            r = runs.elem_run[m]
            slots = runs.elem_slot[m] + shift[r]
            inside = slots < S
            k = keys[r][inside]
            slots = slots[inside]
            gross += np.bincount(slots, runs.elem_w[m][inside] * self.excess[slots, k], minlength=S)
        m = fast[runs.trans_run]
        if m.any():
            r = runs.trans_run[m]
            slots = runs.trans_slot[m] + shift[r]
            inside = slots < S
            k = keys[r][inside]
            slots = slots[inside]
            cost += np.bincount(slots, runs.trans_dw[m][inside] * mk.side[slots, k], minlength=S)
        for j in np.flatnonzero(slow):
            self._slow(int(j), int(keys[j]), int(shift[j]), gross, cost)
        net = gross - cost
        return np.multiply.reduceat(1.0 + net, mk.grid.day_start[:self.D]) - 1.0 if self.D else np.zeros(0)

    def _slow(self, j: int, k: int, shift: int, gross: np.ndarray, cost: np.ndarray) -> None:
        """One trade on a key with days it cannot be traded: the engine's own rules for that stretch."""
        runs, mk, S = self.runs, self.mk, self.S
        w = runs.w[runs.offsets[j]:runs.offsets[j + 1]]
        s0, s1 = int(runs.s0[j]) + shift, int(runs.s1[j]) + shift
        x = S if s1 >= S else min(int(self.nxt[s1 + 1, k]), S)     # where the sale can be filled
        t = np.r_[w, np.zeros(x - s1)] if s1 < S else w
        slots = np.arange(s0, s0 + len(t))
        stops = [(slot - s0, kind) for slot, kind in mk.stops.get(k, []) if s0 <= slot < s0 + len(t)]
        eff, ended = engine.effective_key(t, mk.tradable[slots, k], stops)
        dw = np.abs(np.diff(np.r_[0.0, eff]))
        inside = slots < S
        np.add.at(gross, slots[inside], (eff * self.excess[slots, k])[inside])
        np.add.at(cost, slots[inside], (dw * mk.side[slots, k])[inside])
        for rel, kind, carried in ended:                    # a failure: worth zero at the last close
            held = float(eff[rel - 1]) if rel > 0 else 0.0
            last_bar = s0 + rel - 1
            gross[last_bar] += engine.failure_loss(kind, held, carried, float(mk.R[last_bar, k]))


# ====================================================================================================== public twins
def _prepare(W, N, panel: StockPanel, costs: StockCostModel | None = None):
    g = engine.make_grid(panel)
    T = engine.checked(W, N, panel, g)
    return g, T, rule_runs(T, g)


def _materialize(runs: Runs, keys: np.ndarray, shift: np.ndarray, g: engine.Grid) -> tuple[np.ndarray, np.ndarray]:
    T = np.zeros((g.S + 1, g.K))
    for j in np.flatnonzero(keys >= 0):
        a = int(runs.s0[j] + shift[j])
        w = runs.w[runs.offsets[j]:runs.offsets[j + 1]]
        T[a:a + len(w), keys[j]] = w
    return engine.from_slots(T, g)


def stock_swap(W, N, panel: StockPanel, rng: np.random.Generator, match: str = "vol_quintile") -> SwapResult:
    """One stock-swap twin of the rule's weights: (W, N) with `.dropped`, the number of trades it could not place."""
    if match not in MATCHES:
        raise ValueError(f"unknown match {match!r}; use one of {MATCHES}")
    g, T, runs = _prepare(W, N, panel)
    has = panel.has_daily()
    static = _static_eligible(runs, panel, has)
    q = vol_quintiles(panel) if match == "vol_quintile" else None
    nxt = None if has.all() else engine.next_tradable(engine.make_market(panel, StockCostModel(), g))
    keys = _assign_swaps(runs, static, 1, rng, match, q, nxt, g.S)[0]
    W2, N2 = _materialize(runs, keys, np.zeros(runs.J, dtype=np.int64), g)
    return SwapResult(W2, N2, int((keys < 0).sum()))


def day_shuffle_trades(W, N, panel: StockPanel, rng: np.random.Generator) -> SwapResult:
    """One day-shuffle twin: the rule's trades in the same keys on other days of the same year."""
    g, T, runs = _prepare(W, N, panel)
    has = panel.has_daily()
    nxt = None if has.all() else engine.next_tradable(engine.make_market(panel, StockCostModel(), g))
    keys, shift = _assign_shuffles(runs, panel, g, has, rng, nxt)
    W2, N2 = _materialize(runs, keys, shift, g)
    return SwapResult(W2, N2, int((keys < 0).sum()))


def twin_test(W, N, panel: StockPanel, costs: StockCostModel | None = None, n: int = 500, seed: int = 3,
              match: str = "vol_quintile", null_weights=None, kind: str | None = None,
              quintiles: np.ndarray | None = None) -> dict:
    """Run n twins of the rule and say how many did at least as well.

    actual_annual     the rule's mean daily net excess return x 252
    twin_mean_annual  the mean of the same number across the twins
    twin_p95_annual   its 95th percentile across the twins
    percentile        the share of twins strictly below the rule, times 100
    p_value           (1 + number of twins whose mean is at least the rule's) / (1 + n)
    dropped_trades    trades the twins could not place, over all twins (and per twin)
    match             the matching used; with "vol_quintile" the unmatched twin is also run (same seed) and
                      reported under "unmatched", never deciding

    kind is "stock_swap" (the default), "day_shuffle_trades", or "custom" (null_weights(panel, rng) -> (W, N), handed
    panel.for_rules(); the default when null_weights is given). `applicable` is False, and the p-value and the
    percentile NaN, when the rule never holds anything, or when the first 20 twins (all if n < 20) are the rule.

    `quintiles` (D x K, as vol_quintiles gives) are the volatility quintiles to match on; by default they are measured
    on `panel` itself, which leaves the first VOL_MIN sessions of a panel without history unmatched (a scored slice:
    conventions 1.7 passes quintiles measured on the whole history instead)."""
    kind = kind or ("custom" if null_weights is not None else "stock_swap")
    if kind not in KINDS:
        raise ValueError(f"unknown twin kind {kind!r}; use one of {KINDS}")
    if kind == "custom" and null_weights is None:
        raise ValueError('kind "custom" needs null_weights(panel, rng)')
    if match not in MATCHES:
        raise ValueError(f"unknown match {match!r}; use one of {MATCHES}")
    if n < 1:
        raise ValueError("n must be at least 1")
    costs = costs or StockCostModel()
    g, T, runs = _prepare(W, N, panel)
    mk = engine.make_market(panel, costs, g)
    evaluator = _Evaluator(runs, mk)
    own = runs.key.copy()
    eff, _, forced = engine.effective(T, mk)
    actual_daily = engine.daily_net(eff, mk, forced)
    actual = float(actual_daily.mean()) if len(actual_daily) else float("nan")
    base = {"kind": kind, "match": match if kind == "stock_swap" else None, "actual_annual": actual * TRADING_DAYS,
            "trades": int(runs.J)}

    def not_applicable(twins_run: int, dropped: int = 0) -> dict:
        return {**base, "applicable": False, "twin_mean_annual": float("nan"), "twin_p95_annual": float("nan"),
                "p_value": float("nan"), "percentile": float("nan"), "n_twins": twins_run, "dropped_trades": dropped,
                "dropped_trades_per_twin": float("nan")}

    if runs.J == 0 or not eff.any():
        return not_applicable(0)
    rng = np.random.default_rng(seed)
    looked_at = min(SAME_AS_RULE_TWINS, n)
    null = np.empty(n)
    dropped = np.zeros(n, dtype=np.int64)
    if kind == "stock_swap":
        static = _static_eligible(runs, panel, mk.has_daily)
        if match == "vol_quintile":
            q = vol_quintiles(panel) if quintiles is None else np.asarray(quintiles)
            if q.shape != (len(panel.days), len(panel.keys)):
                raise ValueError(f"quintiles have shape {q.shape}, the panel {(len(panel.days), len(panel.keys))}")
        else:
            q = None
        assigned = _assign_swaps(runs, static, n, rng, match, q, evaluator.nxt, g.S)
        if all(np.array_equal(assigned[j], own) for j in range(looked_at)):
            return not_applicable(looked_at)
        for j in range(n):
            null[j] = evaluator.daily(assigned[j]).mean()
            dropped[j] = int((assigned[j] < 0).sum())
    else:
        for_rules = panel.for_rules() if kind == "custom" else None
        same = True
        for j in range(n):
            if kind == "day_shuffle_trades":
                keys, shift = _assign_shuffles(runs, panel, g, mk.has_daily, rng, evaluator.nxt)
                if same and j < looked_at:
                    same = bool(np.array_equal(keys, own) and not shift.any())
                null[j] = evaluator.daily(keys, shift).mean()
                dropped[j] = int((keys < 0).sum())
            else:
                twin = null_weights(for_rules, rng)
                if twin is None:
                    raise ValueError("null_weights(panel, rng) returned None: there is no custom twin")
                W2, N2 = twin
                T2 = engine.checked(W2, N2, panel, g)
                if same and j < looked_at:
                    same = bool(np.array_equal(T2, T))
                e2, _, f2 = engine.effective(T2, mk)
                null[j] = engine.daily_net(e2, mk, f2).mean()
            if same and j == looked_at - 1:
                return not_applicable(looked_at)
    out = {**base, "applicable": True,
           "twin_mean_annual": float(null.mean() * TRADING_DAYS),
           "twin_p95_annual": float(np.percentile(null, 95) * TRADING_DAYS),
           "p_value": float((1 + (null >= actual).sum()) / (1 + n)),
           "percentile": float((null < actual).mean() * 100.0),
           "n_twins": int(n), "dropped_trades": int(dropped.sum()),
           "dropped_trades_per_twin": float(dropped.mean())}
    if kind == "stock_swap" and match == "vol_quintile":
        plain = twin_test(W, N, panel, costs, n=n, seed=seed, match="none")
        out["unmatched"] = {name: plain[name] for name in ("applicable", "twin_mean_annual", "twin_p95_annual",
                                                            "p_value", "percentile", "n_twins", "dropped_trades")}
    return out
