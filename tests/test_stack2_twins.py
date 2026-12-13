"""Builder B's tests of card H043's twin generator (qlab/stocks/ls_twins.py): the exact draws (against the card's
loop written out here with rng.integers(len(eligible)) per spell, and against numpy's own integers()), the draw order,
eligibility, the no-merge rule, the fallback, the dropped spells, what is kept from the real stack, the seeds the
runner and the noise test use, and the speed. Made-up decisions only. PAPER research only.
"""
from __future__ import annotations

import time

import numpy as np
import pandas as pd
import pytest

from qlab import cal
from qlab.stocks import ls_twins

from ._ls_support import Decision, StubStack, make_data, random_decisions

R6 = ("SP06", "SP11", "SP12", "SP19", "SP27", "SE05", "N1", "N2", "N3")


# ====================================================================================================== the card's loop
def card_loop(decisions, keys, rng, start, end):
    """The card's twin section as written: spells over the decisions held in the window; drawn in the order start
    decision, sleeve (R6), side (long first), real key by name; for each, rng.integers(len(eligible)) over the
    eligible keys sorted by name; eligible = in the choice set at every decision of the spell and not held by the
    twin's same sleeve at any decision from i0-1 to i0+L; else the start's choice set (still not held); else dropped.
    Returns ({sleeve: [{"long": set, "short": set}]}, dropped, fallback, spells)."""
    sleeves = [s for s in R6 if s in decisions]
    by_name = sorted(range(len(keys)), key=lambda k: keys[k])
    spells = []
    for s in sleeves:
        decs = decisions[s]
        idx = [i for i, d in enumerate(decs) if d.trade <= end and d.until > start]
        for side in ("long", "short"):
            for i in idx:
                leg = set(getattr(decs[i], side).tolist())
                prev = set(getattr(decs[i - 1], side).tolist()) if (i - 1) in idx else set()
                for k in leg - prev:
                    L = 1
                    while (i + L) in idx and k in set(getattr(decs[i + L], side).tolist()):
                        L += 1
                    spells.append((decs[i].decide, R6.index(s), 0 if side == "long" else 1, keys[k], s, side, i, L))
    spells.sort(key=lambda x: x[:4])
    twin = {s: [{"long": set(), "short": set()} for _ in decisions[s]] for s in sleeves}
    dropped = fell = 0
    for (_, _, _, _, s, side, i0, L) in spells:
        decs = decisions[s]
        near = range(max(i0 - 1, 0), min(i0 + L, len(decs) - 1) + 1)

        def held(key):
            return any(key in twin[s][i]["long"] or key in twin[s][i]["short"] for i in near)
        eligible = [k for k in by_name if all(k in set(decs[i].choice.tolist()) for i in range(i0, i0 + L))
                    and not held(k)]
        if not eligible:
            eligible = [k for k in by_name if k in set(decs[i0].choice.tolist()) and not held(k)]
            if eligible:
                fell += 1
        if not eligible:
            dropped += 1
            continue
        pick = eligible[rng.integers(len(eligible))]
        for i in range(i0, i0 + L):
            twin[s][i][side].add(pick)
    return twin, dropped, fell, len(spells)


def same_as_loop(tw, decisions, ref, start, end) -> bool:
    for s, decs in tw.items():
        for i, d in enumerate(decs):
            real = decisions[s][i]
            if not (real.trade <= end and real.until > start):
                if not (d.cash and len(d.long) == 0 and len(d.short) == 0):
                    return False
                continue
            if d.cash and not real.cash:              # a leg emptied by drops: T-bills (counted)
                continue
            if set(d.long.tolist()) != ref[s][i]["long"] or set(d.short.tolist()) != ref[s][i]["short"]:
                return False
    return True


@pytest.fixture(scope="module")
def stub_case():
    data = make_data(n_keys=30, seed=3)
    st = StubStack(sleeves=["SP06", "SP11", "SP19", "N2", "N3"])
    dec = st.decisions(data)
    return data, dec, st.score_start(data), len(data.sessions) - 1


# ====================================================================================================== exact draws
def test_integers_is_read_as_numpy_reads_it():
    rng = np.random.default_rng(12345)
    for trial in range(40):
        n = rng.integers(1, 6, size=rng.integers(1, 60))
        huge = rng.random(len(n)) < 0.3
        n = np.where(huge, rng.integers(2 ** 31, 2 ** 32 - 1, len(n)), n)      # half rejected or so: Lemire's loop
        seed = [43, 9, trial]
        a, b = np.random.default_rng(seed), np.random.default_rng(seed)
        if trial % 3 == 0:                                   # start with a half kept from an earlier call
            a.integers(7)
            b.integers(7)
        want = [int(a.integers(int(x))) for x in n]
        streams = ls_twins._Streams([b], need=4)
        got = [int(ls_twins._index(streams, np.array([0]), np.array([int(x)]))[0]) for x in n]
        streams.finish()
        assert got == want
        assert b.bit_generator.state == a.bit_generator.state
        assert int(a.integers(1000)) == int(b.integers(1000))


def test_the_twins_are_the_cards_loop_exactly(stub_case):
    data, dec, s, e = stub_case
    for j in range(5):
        r_loop, r_fast = np.random.default_rng([43, 0, j]), np.random.default_rng([43, 0, j])
        ref, dropped, fell, n = card_loop(dec, data.keys, r_loop, s, e)
        tw = ls_twins.twin_decisions(dec, data, r_fast, s, e)
        assert same_as_loop(tw, dec, ref, s, e)
        assert (tw.dropped, tw.fallback, tw.spells) == (dropped, fell, n)
        assert r_fast.bit_generator.state == r_loop.bit_generator.state        # every generator left as the loop leaves it
    many = ls_twins.twin_decisions_many(dec, data, [np.random.default_rng([43, 0, j]) for j in range(5)], s, e)
    for j in range(5):
        one = ls_twins.twin_decisions(dec, data, np.random.default_rng([43, 0, j]), s, e)
        for sl in one:
            assert all(np.array_equal(x.long, y.long) and np.array_equal(x.short, y.short) and x.cash == y.cash
                       for x, y in zip(one[sl], many[j][sl]))


@pytest.mark.parametrize("seed,keys,share,window", [(1, 14, 0.6, None), (2, 12, 0.5, (300, 1200)),
                                                     (3, 25, 0.95, (251, 1509)), (4, 11, 0.55, (700, 900))])
def test_tight_choice_sets_with_fallbacks_and_drops_match_the_loop(seed, keys, share, window):
    sessions = cal.sessions("2016-01-04", "2021-12-31")
    names = [f"K{(k * 37) % 101:03d}" for k in range(keys)]
    dec = random_decisions(sessions, names, seed=seed, choice_share=share, persistence=0.9, fraction=4,
                           min_choice=4)
    start, end = window if window else (0, len(sessions) - 1)
    found = []
    for j in range(3):
        ref, dropped, fell, n = card_loop(dec, names, np.random.default_rng([7, seed, j]), start, end)
        tw = ls_twins.twin_decisions(dec, names_data(names, sessions), np.random.default_rng([7, seed, j]), start, end)
        assert same_as_loop(tw, dec, ref, start, end)
        assert (tw.dropped, tw.fallback, tw.spells) == (dropped, fell, n)
        found.append((dropped, fell))
    if seed in (1, 2):
        assert any(d > 0 for d, _ in found) and any(f > 0 for _, f in found)    # the fallback and drops really ran


def names_data(names, sessions):
    class _Keys:
        keys = list(names)
    _Keys.sessions = sessions
    return _Keys


def test_any_other_bit_generator_takes_the_cards_loop(stub_case):
    data, dec, s, e = stub_case
    ref, dropped, _, _ = card_loop(dec, data.keys, np.random.Generator(np.random.MT19937(5)), s, e)
    tw = ls_twins.twin_decisions(dec, data, np.random.Generator(np.random.MT19937(5)), s, e)
    assert same_as_loop(tw, dec, ref, s, e) and tw.dropped == dropped


# ====================================================================================================== order and rules
def _dec(sleeve, decide, legs_long, legs_short, choice, until=None, cash=False):
    a = lambda x: np.array(sorted(x), dtype=np.int64)       # noqa: E731
    return Decision(sleeve, decide, decide + 1, until if until is not None else decide + 2, a(choice), a(legs_long),
                    a(legs_short), cash)


def test_the_draw_order_and_the_no_merge_rule_inside_one_decision_by_hand():
    keys = ["ZED", "ACE", "MID", "BOB", "YAK", "CAT"]       # by name: ACE BOB CAT MID YAK ZED
    k = {n: i for i, n in enumerate(keys)}
    every = range(len(keys))
    dec = {"N2": [_dec("N2", 10, [k["ZED"]], [k["BOB"]], every)],
           "SP06": [_dec("SP06", 10, [k["YAK"], k["ACE"]], [k["MID"]], every)]}
    rng = np.random.default_rng([43, 0, 0])
    tw = ls_twins.twin_decisions(dec, names_data(keys, None), rng, 0, 100)
    copy = np.random.default_rng([43, 0, 0])
    by_name = sorted(every, key=lambda i: keys[i])
    # SP06 comes before N2 (R6), long before short, the real keys by name: SP06 long ACE, SP06 long YAK, SP06 short
    # MID, then N2 long ZED, N2 short BOB; each excludes the keys its own sleeve's twin already holds there
    taken = {"SP06": [], "N2": []}
    picks = []
    for sleeve in ("SP06", "SP06", "SP06", "N2", "N2"):
        eligible = [i for i in by_name if i not in taken[sleeve]]
        pick = eligible[int(copy.integers(len(eligible)))]
        taken[sleeve].append(pick)
        picks.append(pick)
    assert set(tw["SP06"][0].long.tolist()) == set(picks[:2]) and tw["SP06"][0].short.tolist() == [picks[2]]
    assert tw["N2"][0].long.tolist() == [picks[3]] and tw["N2"][0].short.tolist() == [picks[4]]


def test_twin_spells_never_merge_and_drops_are_counted():
    keys = ["A", "B"]
    # one sleeve, two decisions: A long at the first, B short at the second (two spells next to each other)
    dec = {"SP11": [_dec("SP11", 5, [0], [], [0, 1], until=7), _dec("SP11", 6, [], [1], [0, 1], until=8)]}
    for j in range(20):
        tw = ls_twins.twin_decisions(dec, names_data(keys, None), np.random.default_rng([1, j]), 0, 100)
        first = set(tw["SP11"][0].long.tolist())
        second = set(tw["SP11"][1].short.tolist())
        assert first and second and not (first & second)                 # never the same key at i0-1 or i0+L
    # with one key in the choice sets the second spell has none eligible, even at the fallback: dropped, counted
    dec = {"SP11": [_dec("SP11", 5, [0], [], [0], until=7), _dec("SP11", 6, [], [0], [0], until=8)]}
    tw = ls_twins.twin_decisions(dec, names_data(["A"], None), np.random.default_rng(3), 0, 100)
    assert tw.dropped == 1 and tw.spells == 2
    assert tw["SP11"][0].long.tolist() == [0] and tw["SP11"][1].cash and len(tw["SP11"][1].short) == 0
    assert tw.cash_from_drops == 1


def test_the_fallback_is_the_start_decisions_choice_set_and_keeps_the_no_merge_rule():
    keys = ["A", "C", "D"]
    # SP12: A long at decision 0 (choice A, C); A short at decisions 1-2 (choice A, D at 1; A at 2)
    dec = {"SP12": [_dec("SP12", 5, [0], [], [0, 1], until=7), _dec("SP12", 6, [], [0], [0, 2], until=8),
                    _dec("SP12", 7, [], [0], [0], until=9)]}
    seen = set()
    for j in range(40):
        tw = ls_twins.twin_decisions(dec, names_data(keys, None), np.random.default_rng([2, j]), 0, 100)
        first = tw["SP12"][0].long.tolist()
        later = tw["SP12"][1].short.tolist()
        assert tw["SP12"][2].short.tolist() == later                      # one spell: the same key over its length
        if first == [0]:                    # A is taken next door: nothing is in the choice set at 1 and 2, so the
            assert later == [2] and tw.fallback == 1                      # fallback draws from {A, D} less A
        else:
            assert first == [1] and later == [0] and tw.fallback == 0
        seen.add(tuple(first))
    assert seen == {(0,), (1,)}


def test_what_is_kept_from_the_real_stack(stub_case):
    data, dec, s, e = stub_case
    tw = ls_twins.twin_decisions(dec, data, np.random.default_rng([43, 0, 11]), s, e)
    real_spells = ls_twins.spells(dec, data.keys, s, e)
    twin_spells = ls_twins.spells(tw, data.keys, s, e)
    timing = lambda sp: sorted((x.sleeve, x.side, x.start, x.length) for x in sp)   # noqa: E731
    kept = timing(twin_spells)
    if tw.cash_from_drops == 0:                 # each twin spell is one real spell (twin spells never merge)
        assert len(kept) == len(real_spells) - tw.dropped
    if tw.dropped == 0:
        assert kept == timing(real_spells)
    pl = ls_twins.plan(dec, data, s, e)
    for sleeve, decs in tw.items():
        for i, d in enumerate(decs):
            real = dec[sleeve][i]
            assert (d.decide, d.trade, d.until) == (real.decide, real.trade, real.until)
            assert d.choice is real.choice
            inside = real.trade <= e and real.until > s
            if not inside:
                assert d.cash and len(d.long) == 0 and len(d.short) == 0
            elif real.cash:
                assert d.cash and len(d.long) == 0
            elif not d.cash:
                assert len(d.long) <= len(real.long) and len(d.short) <= len(real.short)
                assert not set(d.long.tolist()) & set(d.short.tolist())
    # a twin key drawn without the fallback is in the choice set at every decision of its spell
    if tw.fallback == 0:
        for sp in twin_spells:
            for i in range(sp.start, sp.start + sp.length):
                assert sp.key in set(dec[sp.sleeve][i].choice.tolist())
    assert pl.Q == len(real_spells) == tw.spells
    order = [(x.decide, R6.index(x.sleeve), 0 if x.side == "long" else 1, data.keys[x.key]) for x in real_spells]
    assert order == sorted(order)


def test_chance_stacks_and_their_twins_use_the_same_generator(stub_case):
    data, dec, s, e = stub_case
    chance = ls_twins.twin_decisions(dec, data, np.random.default_rng([43, 1, 0]), s, e)
    twin = ls_twins.twin_decisions(chance, data, np.random.default_rng([43, 2, 0, 0]), s, e)
    ref, dropped, _, n = card_loop(chance, data.keys, np.random.default_rng([43, 2, 0, 0]), s, e)
    assert same_as_loop(twin, chance, ref, s, e) and twin.dropped == dropped and twin.spells == n
    assert n == chance.spells - chance.dropped or chance.cash_from_drops > 0


def test_unknown_sleeves_and_bad_decisions_are_refused():
    with pytest.raises(ValueError, match="unknown sleeves"):
        ls_twins.plan({"XX": []}, keys=["A"])
    bad = {"SP06": [_dec("SP06", 5, [0], [0], [0, 1])]}
    with pytest.raises(ValueError, match="both legs"):
        ls_twins.plan(bad, keys=["A", "B"])
    late = {"SP06": [_dec("SP06", 6, [0], [1], [0, 1]), _dec("SP06", 5, [0], [1], [0, 1])]}
    with pytest.raises(ValueError, match="time order"):
        ls_twins.plan(late, keys=["A", "B"])


# ====================================================================================================== speed
def test_two_hundred_twins_of_a_real_sized_stack_are_fast():
    sessions = cal.sessions("2016-01-04", "2021-12-31")
    names = [f"S{k:03d}" for k in range(400)]
    dec = random_decisions(sessions, names, seed=9, choice_share=0.45, persistence=0.6)
    start = int(np.searchsorted(sessions.values, pd.Timestamp("2017-02-01").to_datetime64()))
    end = len(sessions) - 1
    t0 = time.perf_counter()
    pl = ls_twins.plan(dec, names_data(names, sessions), start, end)
    t1 = time.perf_counter()
    batch = ls_twins.twin_decisions_many(dec, None, [np.random.default_rng([43, 0, j]) for j in range(200)], start,
                                         end, pl)
    t2 = time.perf_counter()
    built = [batch[j] for j in range(200)]
    t3 = time.perf_counter()
    one = ls_twins.twin_decisions(dec, None, np.random.default_rng([43, 1, 0]), start, end, pl)
    t4 = time.perf_counter()
    print(f"\n{pl.Q} spells: plan {t1 - t0:.2f} s; 200 twins drawn {t2 - t1:.2f} s, built {t3 - t2:.2f} s "
          f"({(t3 - t1) / 200 * 1e3:.1f} ms a twin); one chance stack {t4 - t3:.2f} s")
    assert len(built) == 200 and one.spells == pl.Q and (t3 - t1) < 60
