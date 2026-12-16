"""Blind tests of card H044 (Stack 3): own SPY, DIA, QQQ, IWM and EFA from November to April only. PAPER research only.

Written from the card (research/hypotheses/H044-halloween-five-equity-funds.md, committed in b7f48dd), the build
contract (research/drafts/stack-3/BUILD-CONTRACT.md, e21602c), CLAUDE.md, research/CONVENTIONS.md and the lab's code
on main, before and without seeing the build: qlab/strategies/stack3.py and qlab/research/h044_noise.py were never
opened. The independent oracle is tests/_h044_spec_support.py. The new modules are imported inside the tests, so this
file collects before the build exists; the tests of the oracle, the card, the real calendar and the costs run now.

No result of H044, its neighbours or its chance rules is computed on real data. Real files are read only for dates,
the presence of closes and opens, and weights (and trade counts from weights). Every return here is made up, every
ledger and report folder is temporary, and nothing here runs `qlab research run H044` or the official noise test.
Any noise-test run in this file reads prices only from a made-up market: qlab.data.store.load is replaced by a
function that fails, so a build that bypassed the made-up market could not read a real price.

Covered:
  A. the card the tests read (its header as committed);
  B. the oracle checks itself (seasons, blocks, draws, runs, the made-up worlds, the readers of the build's output);
  C. the real calendar, from dates and closes only: the window, 5,120 sessions, 2,512 in season, the first and last
     held sessions, 21 runs a fund, 105 trades, 2012-10-31, coverage, the neighbours' windows by runner.panel_for;
  D. the fund CostModel (1.5 bp a side for the six funds, doubled by scaled(2));
  E. HalloweenFunds: registration (incubator.make and the import chain), defaults, params, symbols in order,
     describe, validation (funds and months), refusal of unknown parameters, no reads_history, no null_weights;
  F. its weights against the oracle on many made-up session sets (wrap-around, non-wrap and one-month seasons; 1, 3,
     5 and 6 funds; full and thinned calendars), 1/n in season and 0 out of it, night equal to day;
  G. it reads only the calendar (a sessions-only panel; prices replaced by NaN or by noise);
  H. the same on the real calendar (weights only): the card's facts from the build's weights, no zeroed weight, the
     four neighbours' windows and weights by runner.neighbour_panel;
  I. the look-ahead scramble test (G0) on made-up panels;
  J. h044_noise.chance_weights: the constants, the blocks, the draws with default_rng([44, c]), six consecutive block
     months, 1/n, nothing before the first November, different and repeatable patterns, the oracle on made-up and
     real calendars;
  K. h044_noise.run on made-up markets: the output, the per-gate shares, ok when at most 5% pass, the gates as the
     lab's code judges them (G1, G2, G4, G5, G9 recomputed by the oracle; G9 with the family's trials plus 5; the
     twins asked with n_twins), official only at 200 rules and 2,000 twins, the report names, one ledger verdict
     row only when official and recording, the refusals before any work;
  L. runner.run_prelock waits for an official, passing noise_test_h044.json, after check_v2_in_force; other cards
     unchanged;
  M. the command `qlab noise-test --h044`.

Readings where the spec is open (each is named again at its test as "Reading n"):
  Reading 1. The season, for a panel that starts inside it (the SPY-only neighbour's window from 1993-01-29, the EEM
     neighbour's from 2003-04-14): every in-season session is held from the first session on, its night included
     (contract section 1 and card R3 hold by month). Card R2's "Nothing is held before the first November session in
     the window" is read as a fact about the baseline window, which starts in August, not as a rule for every
     parameter set. The tests named reading1 depend on this. Every other calendar here starts outside its season,
     where holding by month and "nothing before the first first_month session" agree. R2's sentence taken word for
     word (November whatever the season) is not taken: it would start neighbour 3 (October to April) in November 2001,
     against its label ("bought at the close of the last session of September") and the contract's month rule.
  Reading 2. Parameter validation happens when the class is built (incubator.make), as the base class refuses unknown
     parameters there.
  Reading 3. A chance rule draws one offset for every block with a session (contract), counted from the first
     November that has a session in the panel. The made-up calendars never leave a block without a session, so a
     block with no session in the middle of a panel is not tested.
  Reading 4. G9's n_family is the count of the family's non-lockbox trials plus 5; the made-up ledger gives every such
     trial an sr_daily, so counting trials or counting Sharpe values gives the same number.
  Reading 5. The refusals of an uncommitted card, uncommitted code and a new or empty ledger apply "when it would
     record" (official and record=True) and only then; "H044 not in CARD status" is read from the card (cards.find).
  Reading 6. The command behaves like `--ls-stacks`: exit 0 when ok, 1 when not ok or refused (PipelineError), 2 with
     --stocks or --twins; it records (record left at its default, True).
  Reading 7. The output's per-gate shares and each row's gate passes may have any key or shape (the contract names
     neither); the readers in the support module accept the shapes the lab uses (mappings, lists of gate dicts, flat
     keys).
"""
from __future__ import annotations

import copy
import functools
import importlib
import inspect
import json
import sqlite3
import subprocess
import sys
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from scipy import stats as sps

from qlab import cal, cli, config
from qlab.backtest import leak, stats
from qlab.backtest.engine import ADDED_FUND_BPS, CostModel
from qlab.data import store
from qlab.research import cards, ledger, runner
from qlab.strategies import incubator
from qlab.strategies.base import Strategy
from tests import _h044_spec_support as spec
from tests.synth import random_panel

F5, F6 = spec.F5, spec.F6
TWIN_CAP = 60                      # made-up runs ask for up to 2,000 twins; 60 are drawn (speed only; see noise_lab)


def make(params: dict | None = None) -> Strategy:
    """The class under test, built as the runner builds every strategy (incubator.make)."""
    return incubator.make(spec.STRATEGY, dict(params or {}))


def noise():
    """qlab.research.h044_noise, imported only when a test needs it (the file collects before the build exists)."""
    return importlib.import_module("qlab.research.h044_noise")


@functools.lru_cache(maxsize=None)
def the_card() -> cards.Card:
    return cards.parse(spec.CARD_FILE)


def assert_weights(got, exp, label: str = "") -> None:
    """(w_night, w_day) equal the expected frames: index = the panel's sessions, columns = the funds in order, every
    value within 1e-12."""
    assert isinstance(got, (tuple, list)) and len(got) == 2, \
        f"{label}: weights must be (w_night, w_day), got {got!r}"[:300]
    for part, g, e in zip(("night", "day"), got, exp):
        assert isinstance(g, pd.DataFrame), f"{label} {part}: not a DataFrame but {type(g)}"
        assert pd.DatetimeIndex(g.index).equals(e.index), f"{label} {part}: the index is not panel.sessions"
        assert list(g.columns) == list(e.columns), f"{label} {part}: columns {list(g.columns)}, want {list(e.columns)}"
        gv, ev = g.to_numpy(dtype=float), e.to_numpy(dtype=float)
        assert np.isfinite(gv).all(), f"{label} {part}: a weight is NaN or infinite"
        bad = np.flatnonzero((np.abs(gv - ev) > 1e-12).any(axis=1))
        if len(bad):
            show = "; ".join(f"{e.index[i].date()} got {np.round(gv[i], 6).tolist()} want {np.round(ev[i], 6).tolist()}"
                             for i in bad[:5])
            raise AssertionError(f"{label} {part}: {len(bad)} of {len(ev)} sessions differ, e.g. {show}")


# ========================================================================================================== A. the card
def test_A_the_card_is_the_committed_spec_these_tests_read():
    c = the_card()
    m = c.meta
    assert c.id == spec.CARD_ID and m["status"] == "CARD" and m["strategy"] == spec.STRATEGY
    assert m["family"] == spec.FAMILY and m["null"] == "shift" and cards.gates_version(m) == "v2"
    assert m["engine"] == "daily" and float(m["t_hurdle"]) == 2.0
    assert list(m["benchmarks"]) == spec.BENCHMARKS and str(m["post_publication_from"]) == "2017-05-01"
    assert dict(m["params"]) == {"funds": F5, "first_month": 11, "last_month": 4}
    assert [dict(nb["params"]) for nb in m["neighbors"]] == [{"funds": F6}, {"funds": ["SPY"]}, {"first_month": 10},
                                                             {"last_month": 3}]


# ======================================================================================================== B. the oracle
def test_B_oracle_seasons_wrap_over_the_year_end():
    assert spec.season_months(11, 4) == {11, 12, 1, 2, 3, 4}
    assert spec.season_months(10, 4) == {10, 11, 12, 1, 2, 3, 4}
    assert spec.season_months(11, 3) == {11, 12, 1, 2, 3}
    assert spec.season_months(1, 6) == {1, 2, 3, 4, 5, 6}
    assert spec.season_months(12, 1) == {12, 1}
    assert spec.season_months(7, 7) == {7}
    assert spec.season_months(5, 4) == set(range(1, 13))
    sess = pd.DatetimeIndex(["2001-10-31", "2001-11-01", "2002-04-30", "2002-05-01"])
    assert spec.in_season(sess).tolist() == [False, True, True, False]


def test_B_oracle_block_months_run_november_to_october():
    assert [spec.block_month(m) for m in (11, 12, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10)] == list(range(12))
    assert spec.block_year(pd.Timestamp("2002-10-31")) == 2001 and spec.block_year(pd.Timestamp("2002-11-01")) == 2002


def test_B_oracle_blocks_and_draws_on_the_cards_window():
    sess = cal.sessions(*spec.WINDOW)
    block, blocks = spec.chance_blocks(sess)
    assert blocks == list(range(21))                                   # 2001-11 .. 2021-10, then the cut 2021-11..12
    assert (block[sess < "2001-11-01"] == -1).all() and sess[block == 0][0] == pd.Timestamp("2001-11-01")
    assert sess[block == 20][0] == pd.Timestamp("2021-11-01") and sess[block == 20][-1] == pd.Timestamp("2021-12-31")
    for c in (0, 1, 2, 199):
        rng = np.random.default_rng([44, c])
        want = [int(rng.integers(0, 7)) for _ in range(21)]
        assert [spec.chance_offsets(sess, c)[b] for b in range(21)] == want
        # numpy fact (so a build that draws the 21 offsets at once is not wrongly failed): the same numbers
        assert want == [int(v) for v in np.random.default_rng([44, c]).integers(0, 7, size=21)]


def test_B_oracle_chance_rules_hold_six_consecutive_block_months_and_nothing_before_the_first_november():
    sess = cal.sessions(*spec.WINDOW)
    full = spec.full_blocks(sess)
    assert full == list(range(20))
    for c in range(40):
        held = spec.chance_mask(sess, c)
        assert not held[sess < "2001-11-01"].any()
        offs = spec.chance_offsets(sess, c)
        fits = spec.infer_block_offsets(sess, held)
        for b in full:
            assert fits[b] == {offs[b]}, (c, b)
        assert offs[20] in fits[20]                                       # the cut block (November and December 2021)


def test_B_oracle_offsets_are_uniform_on_0_to_6():
    sess = cal.sessions(*spec.WINDOW)
    draws = [o for c in range(300) for o in spec.chance_offsets(sess, c).values()]
    counts = np.bincount(draws, minlength=7)
    assert len(counts) == 7 and counts.min() > 0
    assert sps.chisquare(counts).pvalue > 1e-3


def test_B_oracle_chance_rules_differ_by_c_and_repeat_for_the_same_c():
    sess = cal.sessions(*spec.WINDOW)
    masks = [spec.chance_mask(sess, c) for c in range(25)]
    assert len({m.tobytes() for m in masks}) == 25
    assert np.array_equal(spec.chance_mask(sess, 7), masks[7])


def test_B_oracle_runs_entries_exits_and_joined_seasons():
    sess = cal.sessions("2003-01-02", "2003-01-31")
    held = np.zeros(len(sess), dtype=bool)
    held[[2, 3, 4, 7, 8, len(sess) - 1]] = True
    wn, wd = spec.frames_from_mask(sess, ["SPY", "DIA"], held)
    assert spec.runs_per_fund(wn, wd) == [3, 3] and spec.trade_count(wn, wd) == 6
    entries, exits = spec.entries_and_exits(sess, held)
    assert entries == [sess[1], sess[6], sess[-2]] and exits == [sess[4], sess[8]]    # the last run is still open
    # chance rule 0 on the card's window: offsets 6 then 0 in blocks 11 and 12 join May 2013 to April 2014 into one
    # run, and block 20 (offset 3) holds nothing in November and December 2021: 21 - 1 - 1 = 19 runs a fund
    win = cal.sessions(*spec.WINDOW)
    offs = spec.chance_offsets(win, 0)
    assert (offs[11], offs[12], offs[20]) == (6, 0, 3)
    assert spec.runs_per_fund(*spec.expected_chance_weights(win, F5, 0)) == [19] * 5


@functools.lru_cache(maxsize=None)
def _world_panel(kind: str, symbols: tuple[str, ...]):
    """The made-up markets of section K, as Panels (cached; callers get copies)."""
    win = cal.sessions(*spec.WINDOW)
    if kind == "planted":       # an edge planted on chance rule 0's sessions: it passes every gate
        return spec.planted_panel(win, list(symbols), spec.chance_mask(win, 0), seed=5)
    if kind == "lone":          # ... and every other session costs four times as much: every other rule loses
        return spec.planted_panel(win, list(symbols), spec.chance_mask(win, 0), seed=5, penalty=0.006)
    if kind == "inverse":       # rule 0 earns, but every other session earns three times as much: it fails only G3
        return spec.planted_panel(win, list(symbols), spec.chance_mask(win, 0), edge=0.001, penalty=-0.003,
                                  noise=0.0005, seed=5)
    if kind == "years":         # set by calendar year: three losing years before 2016, most years up
        return spec.year_mean_panel(win, list(symbols), losers=(2003, 2008, 2012), up=0.0004, down=0.002,
                                    val_up=0.001)
    if kind == "falling":       # every fund falls in every segment: every chance rule fails G2
        return spec.falling_panel(win, list(symbols))
    if kind == "months9":       # month-by-month means: chance rules differ (G2, G4, G5, G9 vary)
        return spec.month_mean_panel(win, list(symbols), seed=9, scale=0.001)
    if kind == "months2":       # ... one of them passes G2 but fails G4 (doubled costs)
        return spec.month_mean_panel(win, list(symbols), seed=2, scale=0.0006)
    if kind == "short":         # 2014 to 2021: under ten years, so every chance rule fails G1
        return spec.made_up_panel(cal.sessions("2014-01-02", "2021-12-31"), list(symbols), seed=11)
    raise KeyError(kind)


def world(kind: str):
    """A made-up market: symbols -> a fresh copy of its Panel."""
    return lambda symbols: _world_panel(kind, tuple(sorted(symbols))).copy()


def test_B_oracle_the_planted_world_makes_chance_rule_0_pass_every_gate_against_every_possible_twin():
    panel = world("planted")(F5)
    fam, n_family = list(spec.FAMILY_SHARPES), len(spec.FAMILY_SHARPES) + spec.OWN_TRIALS
    assert spec.made_up_gates(panel, F5, 0, n_family, fam) == {g: True for g in ("G1", "G2", "G4", "G5", "G9")}
    assert spec.best_shift_margin(panel, F5, 0) > 0          # beats every shift of 5 .. T-5 sessions: any twin seed


def test_B_oracle_in_the_lone_world_only_chance_rule_0_of_the_first_twenty_earns():
    panel = world("lone")(F5)
    fam, n_family = list(spec.FAMILY_SHARPES), len(spec.FAMILY_SHARPES) + spec.OWN_TRIALS
    assert spec.made_up_gates(panel, F5, 0, n_family, fam) == {g: True for g in ("G1", "G2", "G4", "G5", "G9")}
    assert spec.best_shift_margin(panel, F5, 0) > 0
    assert all(not spec.made_up_gates(panel, F5, c, n_family, fam)["G2"] for c in range(1, 20))


def test_B_oracle_in_the_inverse_world_chance_rule_0_fails_G3_alone_whatever_the_twin_seed():
    panel = world("inverse")(F5)
    fam, n_family = list(spec.FAMILY_SHARPES), len(spec.FAMILY_SHARPES) + spec.OWN_TRIALS
    assert spec.made_up_gates(panel, F5, 0, n_family, fam) == {g: True for g in ("G1", "G2", "G4", "G5", "G9")}
    assert spec.worst_shift_margin(panel, F5, 0) < 0          # every shift of 5 .. T-5 sessions beats it


def test_B_oracle_in_the_years_world_rules_lose_only_in_the_development_half():
    """A G5 that read the whole window, or the wrong half, would pass these rules; the fund G5 fails them."""
    panel = world("years")(F5)
    fam, n_family = list(spec.FAMILY_SHARPES), len(spec.FAMILY_SHARPES) + spec.OWN_TRIALS
    g5 = [spec.made_up_gates(panel, F5, c, n_family, fam)["G5"] for c in range(6)]
    assert set(g5) == {True, False}
    tricky = [c for c in range(6) if not g5[c]]
    for c in tricky:
        p = spec.g5_parts(panel, F5, c)
        assert p["development"] < 0 < p["validation"] and p["whole"] > 0, (c, p)
        assert p["share_positive_years"] >= 0.55 and p["top_year_share_of_pnl"] <= 0.40, (c, p)


def test_B_oracle_the_falling_world_fails_G2_for_every_chance_rule_and_the_short_world_G1():
    fam, n_family = list(spec.FAMILY_SHARPES), len(spec.FAMILY_SHARPES) + spec.OWN_TRIALS
    falling = world("falling")(F5)
    assert all(not spec.made_up_gates(falling, F5, c, n_family, fam)["G2"] for c in range(6))
    short = world("short")(F5)
    assert all(not spec.made_up_gates(short, F5, c, n_family, fam)["G1"] for c in range(4))


def test_B_oracle_the_mixed_worlds_tell_the_gates_apart():
    """The worlds used to compare the build's gates with the oracle's give each gate both outcomes, G2 and G4 apart
    (a rule positive at single costs and negative at double), and DSRs on both sides of 0.95."""
    fam, n_family = list(spec.FAMILY_SHARPES), len(spec.FAMILY_SHARPES) + spec.OWN_TRIALS
    rows = [spec.made_up_gates(world(k)(F5), F5, c, n_family, fam) for k in ("months9", "months2") for c in range(8)]
    for g in ("G2", "G4", "G5", "G9"):
        assert {r[g] for r in rows} == {True, False}, g
    assert any(r["G2"] and not r["G4"] for r in rows)


def test_B_oracle_readers_of_the_builds_output_accept_the_lab_shapes():
    plain = {g: g != "G3" for g in spec.SIX}
    want = {g: g != "G3" for g in spec.SIX}
    assert spec.row_passes({"c": 0, "gates": plain}) == want
    assert spec.row_passes({"gates": {g: {"gate": g, "passed": v, "value": "x"} for g, v in plain.items()}}) == want
    as_list = [{"gate": g, "passed": v} for g, v in plain.items()] + [{"gate": "G8", "passed": None}]
    assert spec.row_passes({"gates": as_list}) == want
    assert spec.row_passes({**plain, "i": 3}) == want
    with pytest.raises(AssertionError):
        spec.row_passes({"gates": {"G1": True}})
    shares = {g: 0.25 for g in spec.SIX}
    assert spec.gate_shares({"pass_rate_by_gate": {**shares, "G8": 0.5}, "rows": []}) == shares
    assert spec.gate_shares({"by_gate": [{"gate": g, "share": 0.25} for g in spec.SIX]}) == shares
    assert spec.gate_shares({f"share_{g}": 0.25 for g in spec.SIX}) == shares
    with pytest.raises(AssertionError):
        spec.gate_shares({"n": 3})


# ============================================================================== C. the real calendar (dates and closes)
@pytest.fixture(scope="module")
def real_window():
    """The baseline's window by the runner's rule (runner.panel_for with the card's funds and benchmarks): real dates
    and closes, read only for dates and presence."""
    return runner.panel_for(spec.Symbols(F5), spec.BENCHMARKS, config.VALIDATION_END)


@pytest.fixture(scope="module")
def real_neighbour_windows():
    """Each neighbour's own window by the same rule (card R2): the funds decide it; the months do not."""
    return {"EEM added": runner.panel_for(spec.Symbols(F6), spec.BENCHMARKS, config.VALIDATION_END),
            "SPY only": runner.panel_for(spec.Symbols(["SPY"]), spec.BENCHMARKS, config.VALIDATION_END)}


def test_C_real_window_runs_2001_08_27_to_2021_12_31_with_5120_sessions_2512_in_season(real_window):
    s = real_window.sessions
    assert (s[0], s[-1], len(s)) == (pd.Timestamp("2001-08-27"), pd.Timestamp("2021-12-31"), 5120)
    assert s.equals(cal.sessions(*spec.WINDOW))
    ins = spec.in_season(s)
    assert int(ins.sum()) == 2512 and round(100 * ins.mean(), 1) == 49.1


def test_C_real_held_sessions_entries_exits_runs_and_trades_from_the_oracle_weights(real_window):
    s = real_window.sessions
    wn, wd = spec.expected_weights(s, F5)
    held = pd.Series(spec.held_sessions(wn, wd), index=s)
    assert held.idxmax() == pd.Timestamp("2001-11-01") and not held[pd.Timestamp("2001-10-31")]
    assert held[pd.Timestamp("2021-04-30")] and not held[pd.Timestamp("2021-05-03")]
    assert held["2021-11-01":"2021-12-31"].all() and held.index[held.to_numpy()][-1] == pd.Timestamp("2021-12-31")
    entries, exits = spec.entries_and_exits(s, held.to_numpy())
    assert (len(entries), entries[0], entries[-1]) == (21, pd.Timestamp("2001-10-31"), pd.Timestamp("2021-10-29"))
    assert (len(exits), exits[0], exits[-1]) == (20, pd.Timestamp("2002-04-30"), pd.Timestamp("2021-04-30"))
    assert spec.runs_per_fund(wn, wd) == [21] * 5 and spec.trade_count(wn, wd) == 105


def test_C_real_2012_the_last_october_session_is_2012_10_31(real_window):
    s = real_window.sessions
    october = s[(s.year == 2012) & (s.month == 10)]
    assert october[-1] == pd.Timestamp("2012-10-31")
    assert pd.Timestamp("2012-10-29") not in s and pd.Timestamp("2012-10-30") not in s
    entries, _ = spec.entries_and_exits(s, spec.in_season(s))
    assert pd.Timestamp("2012-10-31") in entries


def test_C_real_every_fund_has_a_close_and_an_open_on_every_session_of_its_window(real_window, real_neighbour_windows):
    assert real_window.fields["c"][F5].notna().all().all() and real_window.fields["o"][F5].notna().all().all()
    wn, wd = spec.expected_weights(real_window.sessions, F5)
    assert spec.zeroed_from_presence(real_window, F5, wn, wd) == 0
    for name, funds in (("EEM added", F6), ("SPY only", ["SPY"])):
        p = real_neighbour_windows[name]
        assert p.fields["c"][funds].notna().all().all() and p.fields["o"][funds].notna().all().all(), name


def test_C_real_neighbour_windows_by_the_runners_rule(real_window, real_neighbour_windows):
    assert real_neighbour_windows["EEM added"].sessions[0] == pd.Timestamp("2003-04-14")
    assert real_neighbour_windows["SPY only"].sessions[0] == pd.Timestamp("1993-01-29")
    for p in real_neighbour_windows.values():
        assert p.sessions[-1] == pd.Timestamp("2021-12-31")
    # October to April and November to March trade the baseline's funds, so their window is the baseline's
    assert real_window.sessions[0] == pd.Timestamp("2001-08-27")


# ============================================================================================================= D. costs
@pytest.mark.parametrize("fund", F6)
def test_D_the_fund_cost_model_charges_1_5_bp_a_side_and_doubles_under_G4(fund):
    assert fund not in ADDED_FUND_BPS
    assert CostModel().side_cost(fund) == pytest.approx(1.5e-4, abs=1e-15)
    assert CostModel().scaled(2).side_cost(fund) == pytest.approx(3.0e-4, abs=1e-15)


# ========================================================================================================= E. the class
def test_E_registered_under_its_name_and_built_by_incubator_make():
    assert spec.STRATEGY in incubator.REGISTRY
    st = make()
    assert isinstance(st, Strategy) and st.name == spec.STRATEGY
    from qlab.strategies.stack3 import HalloweenFunds
    assert incubator.REGISTRY[spec.STRATEGY] is HalloweenFunds and isinstance(st, HalloweenFunds)
    assert issubclass(HalloweenFunds, Strategy) and HalloweenFunds.name == spec.STRATEGY


def test_E_registered_when_only_the_incubator_is_imported():
    """The way stack1 and stack2 are registered: importing qlab.strategies.incubator alone is enough."""
    code = ("from qlab.strategies import incubator; s = incubator.make('halloween_funds', {}); "
            "print(type(s).__module__, type(s).__name__, s.name)")
    out = subprocess.run([sys.executable, "-c", code], cwd=str(spec.ROOT), capture_output=True, text=True, timeout=300)
    assert out.returncode == 0, out.stderr[-2000:]
    assert out.stdout.split()[-3:] == ["qlab.strategies.stack3", "HalloweenFunds", "halloween_funds"]


def test_E_defaults_are_the_cards_baseline_and_nothing_else():
    from qlab.strategies.stack3 import HalloweenFunds
    d = HalloweenFunds.defaults
    assert set(d) == {"funds", "first_month", "last_month"}
    assert list(d["funds"]) == F5 and d["first_month"] == 11 and d["last_month"] == 4
    st = make()
    assert list(st.params["funds"]) == F5 and st.params["first_month"] == 11 and st.params["last_month"] == 4
    assert list(st.symbols) == F5


def test_E_the_runner_builds_the_card_and_its_neighbours_from_the_card():
    c = the_card()
    base = runner.make_strategy(c)
    assert base.name == spec.STRATEGY and list(base.symbols) == F5
    want = [(F6, 11, 4), (["SPY"], 11, 4), (F5, 10, 4), (F5, 11, 3)]
    for nb, (funds, first, last) in zip(c.meta["neighbors"], want):
        st = runner.make_strategy(c, nb["params"])
        assert list(st.symbols) == funds and st.params["first_month"] == first and st.params["last_month"] == last


@pytest.mark.parametrize("funds", [["SPY"], ["QQQ", "SPY"], ["EFA", "IWM", "DIA", "SPY", "QQQ"], F6, ("IWM", "EEM")])
def test_E_symbols_are_the_funds_in_the_given_order(funds):
    st = make({"funds": funds})
    assert list(st.symbols) == list(funds) and list(st.params["funds"]) == list(funds)


def test_E_describe_and_params_work_as_on_every_strategy():
    st = make({"funds": ["SPY", "EEM"], "first_month": 10})
    d = st.describe()
    assert d["name"] == spec.STRATEGY and list(d["symbols"]) == ["SPY", "EEM"]
    assert list(d["params"]["funds"]) == ["SPY", "EEM"]
    assert d["params"]["first_month"] == 10 and d["params"]["last_month"] == 4
    json.dumps(runner._clean(d))                        # as the runner writes it into a report
    json.dumps(st.params, sort_keys=True)               # as the ledger records a trial's params


@pytest.mark.parametrize("params", [{"symbol": "SPY"}, {"fund": "SPY"}, {"months": [11, 4]}, {"seed": 1},
                                    {"funds": F5, "weights": "equal"}])
def test_E_unknown_parameters_are_refused(params):
    with pytest.raises(ValueError):
        make(params)


BAD_FUNDS = {"an empty list": [], "an empty tuple": (), "a string": "SPY", "None": None, "a set": {"SPY", "DIA"},
             "a dict": {"SPY": 1.0}, "a number": 5, "a list holding a number": ["SPY", 3],
             "a list holding None": ["SPY", None], "a list holding a list": [["SPY"]],
             "a duplicate": ["SPY", "DIA", "SPY"], "a duplicate pair": ["QQQ", "QQQ"]}


@pytest.mark.parametrize("funds", list(BAD_FUNDS.values()), ids=list(BAD_FUNDS))
def test_E_bad_funds_are_refused_with_a_plain_ValueError(funds):
    """Reading 2: refused when the class is built."""
    with pytest.raises(ValueError) as exc:
        make({"funds": funds})
    assert str(exc.value).strip()


BAD_MONTHS = {"0": 0, "13": 13, "-1": -1, "1.5": 1.5, "12.5": 12.5, "True": True, "False": False, "a string": "11",
              "None": None, "a list": [11]}


@pytest.mark.parametrize("which", ["first_month", "last_month"])
@pytest.mark.parametrize("month", list(BAD_MONTHS.values()), ids=list(BAD_MONTHS))
def test_E_a_month_that_is_not_a_whole_number_from_1_to_12_is_refused(which, month):
    """Reading 2: refused when the class is built. bool is not a month (contract section 1)."""
    with pytest.raises(ValueError) as exc:
        make({which: month})
    assert str(exc.value).strip()


@pytest.mark.parametrize("first,last", [(1, 12), (12, 1), (1, 1), (12, 12), (6, 6), (4, 11)])
def test_E_every_whole_month_from_1_to_12_is_accepted(first, last):
    st = make({"first_month": first, "last_month": last})
    assert (st.params["first_month"], st.params["last_month"]) == (first, last)


def test_E_no_history_reading_no_custom_twin_and_no_near_close_assumption():
    """Contract section 1: no reads_history and no null_weights (the fund runner's standard path and the time-shift
    twins). A rule that reads only the calendar needs no near-close proxy, so the scramble test is the strict one; and
    its pattern varies, so it is not always_on (the shift twins apply)."""
    st = make()
    assert not getattr(st, "reads_history", False)
    assert st.null_weights(spec.sessions_only_panel(cal.sessions("2003-01-02", "2003-12-31")),
                           np.random.default_rng(0)) is None
    assert getattr(st, "near_close_proxy", False) is False and getattr(st, "always_on", False) is False


# ============================================================================================= F. weights vs the oracle
SEASONS = [(11, 4), (10, 4), (11, 3), (12, 1), (1, 6), (5, 10), (4, 9), (7, 7), (12, 12), (1, 1)]
FUND_SETS = {"one fund": ["SPY"], "three, unsorted": ["QQQ", "EFA", "SPY"], "the five": F5, "six with EEM": F6}


@pytest.mark.parametrize("funds", list(FUND_SETS.values()), ids=list(FUND_SETS))
@pytest.mark.parametrize("season", SEASONS, ids=[f"{a}-{b}" for a, b in SEASONS])
def test_F_weights_equal_the_oracle_on_made_up_session_sets(season, funds):
    """1/n in every fund on each session whose month is in the season, 0 elsewhere, both frames; on the full exchange
    calendar and on thinned ones (random sessions dropped). Each set starts outside its season (Reading 1 is not
    needed) and ends wherever it ends, often inside it."""
    first, last = season
    st = make({"funds": funds, "first_month": first, "last_month": last})
    for k, after in enumerate(("1999-02-01", "2008-06-01")):
        start = spec.first_session_outside(first, last, after)
        end = start + pd.DateOffset(years=3, months=4 + 3 * k)
        for sess in (cal.sessions(start, end), spec.random_session_subset(start, end, seed=first * 31 + last + k)):
            panel = spec.made_up_panel(sess, funds, seed=k)
            got = st.weights(panel)
            assert_weights(got, spec.expected_weights(sess, funds, first, last),
                           f"{season} {funds} from {start.date()}")


def test_F_a_panel_entirely_outside_the_season_holds_nothing():
    st = make()
    sess = cal.sessions("2005-05-02", "2005-10-31")
    wn, wd = st.weights(spec.made_up_panel(sess, F5))
    assert (wn.to_numpy() == 0).all() and (wd.to_numpy() == 0).all()
    assert list(wn.columns) == F5 and wn.index.equals(sess)


def test_F_weights_are_one_nth_and_never_sum_above_one():
    for funds in (["SPY"], F5, F6):
        sess = cal.sessions("2004-08-02", "2007-02-28")
        wn, wd = make({"funds": funds}).weights(spec.made_up_panel(sess, funds))
        for w in (wn, wd):
            vals = set(np.round(w.to_numpy(dtype=float).ravel(), 12).tolist())
            assert vals == {0.0, round(1.0 / len(funds), 12)}
            assert (w.sum(axis=1) <= 1.0 + 1e-12).all()
        assert np.array_equal(wn.to_numpy(), wd.to_numpy())


@pytest.mark.parametrize("start,end,first,last", [
    ("1993-01-29", "1994-06-30", 11, 4),      # the SPY-only neighbour's window starts here
    ("2003-04-14", "2004-05-28", 11, 4),      # the EEM neighbour's window starts here
    ("2005-12-15", "2007-01-31", 11, 4),
    ("2004-03-01", "2005-03-31", 1, 6),
    ("2002-06-03", "2003-02-28", 5, 4),       # every month is in this season
])
def test_F_reading1_a_panel_that_starts_inside_the_season_holds_from_its_first_session(start, end, first, last):
    """READING 1 (listed in the report): contract section 1 and card R3 hold every in-season session, so a panel
    that starts inside the season holds from its first session, both frames (the engine zeroes and counts that first
    night, which has no return: CONVENTIONS.md, "The first session"). Card R2's "Nothing is held before the first
    November session in the window" is read as a fact about the baseline window, which starts in August."""
    funds = ["SPY", "EFA"]
    st = make({"funds": funds, "first_month": first, "last_month": last})
    sess = cal.sessions(start, end)
    got = st.weights(spec.made_up_panel(sess, funds))
    assert_weights(got, spec.expected_weights(sess, funds, first, last), f"Reading 1, from {start}")
    assert got[0].iloc[0].tolist() == [0.5, 0.5] and got[1].iloc[0].tolist() == [0.5, 0.5]


# ================================================================================================= G. only the calendar
def test_G_weights_come_from_the_sessions_alone():
    """Contract section 1: it reads no price, volume or other series, only panel.sessions. A panel holding nothing but
    its sessions gives the same weights."""
    sess = spec.random_session_subset("2000-07-03", "2004-03-31", seed=4)
    for params, funds in (({}, F5), ({"funds": ["SPY"], "first_month": 10}, ["SPY"]),
                          ({"funds": F6, "last_month": 3}, F6)):
        st = make(params)
        first, last = st.params["first_month"], st.params["last_month"]
        assert_weights(st.weights(spec.sessions_only_panel(sess)), spec.expected_weights(sess, funds, first, last),
                       f"sessions only {params}")


def test_G_weights_do_not_move_when_every_price_is_NaN_or_noise():
    sess = cal.sessions("2001-08-27", "2005-12-30")
    panel = spec.made_up_panel(sess, F5 + ["EEM", "TLT"], seed=8)        # extra series the rule must not read
    st = make()
    base = st.weights(panel)
    assert_weights(base, spec.expected_weights(sess, F5), "made-up prices")
    assert_weights(st.weights(spec.nan_prices(panel)), base, "every price NaN")
    for seed in (1, 2):
        assert_weights(st.weights(spec.noisy_prices(panel, seed)), base, f"noise {seed}")


# ================================================================================== H. the real calendar (weights only)
@pytest.fixture(scope="module")
def real_baseline():
    """The card's baseline as the runner builds it and the panel it would score (real dates and closes; only weights
    are computed from it)."""
    c = the_card()
    st, panel = runner.scored_panel(runner.make_strategy(c), list(c.meta["benchmarks"]), config.VALIDATION_END)
    return c, st, panel


def test_H_real_the_builds_weights_equal_the_oracle_on_the_cards_window(real_baseline):
    _, st, panel = real_baseline
    assert (panel.sessions[0], panel.sessions[-1], len(panel.sessions)) == (
        pd.Timestamp("2001-08-27"), pd.Timestamp("2021-12-31"), 5120)
    assert_weights(st.weights(panel), spec.expected_weights(panel.sessions, F5), "real window")


def test_H_real_the_cards_facts_from_the_builds_weights(real_baseline):
    _, st, panel = real_baseline
    s = panel.sessions
    wn, wd = st.weights(panel)
    held = pd.Series(spec.held_sessions(wn, wd), index=s)
    assert int(held.sum()) == 2512
    assert held.idxmax() == pd.Timestamp("2001-11-01") and not held[pd.Timestamp("2001-10-31")]
    assert held[pd.Timestamp("2021-04-30")] and not held[pd.Timestamp("2021-05-03")]
    assert held["2021-11-01":"2021-12-31"].all() and bool(held.iloc[-1])
    entries, exits = spec.entries_and_exits(s, held.to_numpy())
    assert (len(entries), entries[0], entries[-1]) == (21, pd.Timestamp("2001-10-31"), pd.Timestamp("2021-10-29"))
    assert pd.Timestamp("2012-10-31") in entries
    assert (len(exits), exits[0], exits[-1]) == (20, pd.Timestamp("2002-04-30"), pd.Timestamp("2021-04-30"))
    assert spec.runs_per_fund(wn, wd) == [21] * 5 and spec.trade_count(wn, wd) == 105     # G1's 105 trades
    assert spec.zeroed_from_presence(panel, F5, wn, wd) == 0                               # card R5: no zeroed weight


def test_H_real_neighbours_3_and_4_on_the_baselines_window(real_baseline):
    """October to April is bought at the close of the last September session; November to March sold at the close of
    the last March session. Their window starts in August, outside both seasons. (Reading 1: October 2001 is held.)"""
    c, st, panel = real_baseline
    for nb, (first, last) in zip(c.meta["neighbors"][2:], ((10, 4), (11, 3))):
        s2, p2 = runner.neighbour_panel(st, panel, runner.make_strategy(c, nb["params"]), list(c.meta["benchmarks"]),
                                        config.VALIDATION_END)
        assert p2.sessions.equals(panel.sessions), nb["label"]
        got = s2.weights(p2)
        assert_weights(got, spec.expected_weights(p2.sessions, F5, first, last), nb["label"])
        entries, exits = spec.entries_and_exits(p2.sessions, spec.held_sessions(*got))
        if first == 10:
            assert entries[0] == pd.Timestamp("2001-09-28") and all(d.month == 9 for d in entries)
        else:
            assert exits[0] == pd.Timestamp("2002-03-28") and all(d.month == 3 for d in exits)


def test_H_reading1_real_neighbours_1_and_2_on_their_own_windows(real_baseline):
    """READING 1 on the real windows: EEM added from 2003-04-14 and SPY only from 1993-01-29 both start inside the
    season, so both hold from their first session (weights only)."""
    c, st, panel = real_baseline
    for nb, funds, first_day in zip(c.meta["neighbors"][:2], (F6, ["SPY"]), ("2003-04-14", "1993-01-29")):
        s2, p2 = runner.neighbour_panel(st, panel, runner.make_strategy(c, nb["params"]), list(c.meta["benchmarks"]),
                                        config.VALIDATION_END)
        assert p2.sessions[0] == pd.Timestamp(first_day) and p2.sessions[-1] == pd.Timestamp("2021-12-31")
        assert_weights(s2.weights(p2), spec.expected_weights(p2.sessions, funds), nb["label"])


# =================================================================================================== I. look-ahead (G0)
@pytest.mark.parametrize("params", [{}, {"funds": F6}, {"funds": ["SPY"]}, {"first_month": 10}, {"last_month": 3}],
                         ids=["baseline", "EEM added", "SPY only", "October to April", "November to March"])
def test_I_G0_the_scramble_test_passes_on_a_made_up_panel(params):
    st = make(params)
    panel = random_panel("2000-01-03", "2005-12-30", symbols=tuple(st.symbols), seed=17)
    out = leak.check(st, panel)
    assert out["ok"], out["failures"]
    assert out["strict"] is True and out["dates_tested"] >= 2


def _chance_rule_strategy(c: int, funds):
    class ChanceRule(Strategy):
        name = "h044_chance_rule_under_test"
        defaults = {"c": c, "funds": list(funds)}

        @property
        def symbols(self):
            return list(self.params["funds"])

        def weights(self, panel):
            return noise().chance_weights(panel, list(self.params["funds"]), self.params["c"])
    return ChanceRule()


@pytest.mark.parametrize("c", [0, 3])
def test_I_a_chance_rule_depends_on_the_calendar_only(c):
    panel = random_panel("2000-01-03", "2005-12-30", symbols=tuple(F5), seed=19)
    out = leak.check(_chance_rule_strategy(c, F5), panel)
    assert out["ok"], out["failures"]


# ==================================================================================================== J. chance_weights
def test_J_the_noise_modules_constants_and_signatures():
    h = noise()
    assert (h.HYP_ID, h.STAGE, h.NAME, h.CARD_ID) == ("NOISE-H044", "noise_test", "noise_test_h044", "H044")
    assert (h.N_RULES, h.N_TWINS, h.LIMIT) == (200, 2000, 0.05)
    assert list(inspect.signature(h.chance_weights).parameters)[:3] == ["panel", "funds", "c"]
    p = inspect.signature(h.run).parameters
    assert list(p)[:4] == ["n", "n_twins", "record", "out_dir"]
    assert (p["n"].default, p["n_twins"].default, p["record"].default, p["out_dir"].default) == (200, 2000, True, None)


CHANCE_SETS = {
    "from August, cut in December (as the card's window)": ("2001-08-27", "2005-12-30"),
    "ending at an October end (no cut block)": ("2001-08-27", "2005-10-31"),
    "ending in mid-November (half a month in the last block)": ("2001-08-27", "2005-11-15"),
    "from mid-November": ("2002-11-15", "2006-03-31"),
    "from January (sessions before the first November)": ("2003-01-02", "2006-06-30"),
    "from the first November session": ("2003-11-03", "2007-12-31"),
}


@pytest.mark.parametrize("funds", [["SPY"], F5, F6], ids=["one fund", "the five", "six"])
@pytest.mark.parametrize("span", list(CHANCE_SETS.values()), ids=list(CHANCE_SETS))
def test_J_chance_weights_equal_the_oracle_on_made_up_calendars(span, funds):
    h = noise()
    for k, sess in enumerate((cal.sessions(*span), spec.random_session_subset(*span, seed=len(funds)))):
        panel = spec.made_up_panel(sess, funds, seed=k)
        for c in (0, 1, 7, 44, 199):
            assert_weights(h.chance_weights(panel, list(funds), c), spec.expected_chance_weights(sess, funds, c),
                           f"chance rule {c} on {span} ({'thinned' if k else 'full'})")


def test_J_block_0_starts_at_the_first_november_that_has_a_session():
    """Contract section 2, word for word: 'Block 0 starts with the first November that has a session in the panel.'
    A made-up calendar without November 2001 starts its blocks in November 2002 and holds nothing before it."""
    h = noise()
    full = cal.sessions("2001-08-27", "2004-12-31")
    sess = full[~((full.year == 2001) & (full.month == 11))]
    for c in (0, 5):
        got = h.chance_weights(spec.made_up_panel(sess, F5), F5, c)
        assert_weights(got, spec.expected_chance_weights(sess, F5, c), f"no November 2001, rule {c}")
        assert not spec.held_sessions(*got)[sess < "2002-11-01"].any()


def test_J_a_calendar_without_a_november_holds_nothing():
    h = noise()
    sess = cal.sessions("2003-01-02", "2003-10-31")
    wn, wd = h.chance_weights(spec.made_up_panel(sess, F5), F5, 3)
    assert (wn.to_numpy() == 0).all() and (wd.to_numpy() == 0).all() and list(wn.columns) == F5


def test_J_chance_weights_read_only_the_calendar():
    h = noise()
    sess = cal.sessions("2001-08-27", "2005-06-30")
    panel = spec.made_up_panel(sess, F5, seed=3)
    want = spec.expected_chance_weights(sess, F5, 11)
    assert_weights(h.chance_weights(panel, F5, 11), want, "made-up prices")
    assert_weights(h.chance_weights(spec.nan_prices(panel), F5, 11), want, "every price NaN")
    assert_weights(h.chance_weights(spec.noisy_prices(panel, 4), F5, 11), want, "noise")


def test_J_real_chance_weights_equal_the_oracle_on_the_cards_window(real_window):
    h = noise()
    for c in (0, 1, 2, 3, 99, 199):
        assert_weights(h.chance_weights(real_window, F5, c), spec.expected_chance_weights(real_window.sessions, F5, c),
                       f"real window, chance rule {c}")


def test_J_real_chance_rules_six_consecutive_block_months_uniform_offsets_distinct_and_repeatable(real_window):
    """Properties read off the build's weights alone (no random numbers): nothing before 2001-11-01; in each of the
    twenty full blocks six consecutive block months, from an offset in 0..6; the cut block 2021-11..12 consistent with
    one; 1/n in every fund on held sessions; offsets spread evenly over 0..6 across rules; each rule its own pattern;
    the same c gives the same weights."""
    h = noise()
    s = real_window.sessions
    full = spec.full_blocks(s)
    assert full == list(range(20))
    patterns, offsets = set(), []
    for c in range(100):
        wn, wd = h.chance_weights(real_window, F5, c)
        assert list(wn.columns) == F5 and wn.index.equals(s) and np.array_equal(wn.to_numpy(), wd.to_numpy())
        vals = wn.to_numpy(dtype=float)
        held = (vals > 0).any(axis=1)
        assert np.allclose(vals[held], 0.2, atol=1e-12, rtol=0) and (vals[~held] == 0).all()
        assert not held[s < "2001-11-01"].any() and held[s >= "2001-11-01"].any()
        fits = spec.infer_block_offsets(s, held)
        for b in full:
            assert len(fits[b]) == 1, f"rule {c}, block {b}: not six consecutive block months"
            offsets.append(next(iter(fits[b])))
        assert fits[20], f"rule {c}: the cut block fits no offset"
        patterns.add(held.tobytes())
    assert len(patterns) == 100
    counts = np.bincount(offsets, minlength=7)
    assert len(counts) == 7 and counts.min() > 0 and sps.chisquare(counts).pvalue > 1e-4
    again = h.chance_weights(real_window, F5, 17)
    assert_weights(again, h.chance_weights(real_window, F5, 17), "the same c twice")


# ============================================================================================== K. the noise test's run
class WorkStarted(Exception):
    """Raised by the made-up market when a test expects a refusal before any work."""


def _no_real_prices(name, *a, **k):
    raise AssertionError(f"a run in a test tried to read the real stored file of {name}: only made-up markets here")


def _speed_caps(monkeypatch, state=None) -> None:
    """Speed only, never a gate: the twins a run asks for are recorded and at most TWIN_CAP are drawn; the bootstraps
    and the scramble test (which feed none of the six gates) run smaller. Every call keeps its own shape."""
    real_twins, real_boot = stats.shift_twins, stats.bootstrap_ci
    real_dd, real_leak = stats.bootstrap_max_drawdown, leak.check

    def twins(W, X, cost, n=2000, seed=3, min_shift_sessions=5):
        if state is not None:
            state.twins_n.append(int(n))
        return real_twins(W, X, cost, n=min(int(n), TWIN_CAP), seed=seed, min_shift_sessions=min_shift_sessions)
    monkeypatch.setattr(stats, "shift_twins", twins)
    monkeypatch.setattr(stats, "bootstrap_ci", lambda x, n_boot=2000, **k: real_boot(x, n_boot=min(n_boot, 50), **k))
    monkeypatch.setattr(stats, "bootstrap_max_drawdown",
                        lambda x, n_boot=2000, **k: real_dd(x, n_boot=min(n_boot, 50), **k))
    monkeypatch.setattr(leak, "check", lambda strategy, panel, n_dates=12, seed=5:
                        real_leak(strategy, panel, n_dates=min(n_dates, 2), seed=seed))


def _real_noise_reports() -> set[str]:
    return {p.name for p in spec.REAL_REPORTS.glob("noise_test_h044*")}


@pytest.fixture()
def noise_lab(tmp_path, monkeypatch):
    """A temporary ledger holding earlier trials (spec.fill_ledger), the card committed and the code clean, a made-up
    market behind runner.build_panel (state.world: symbols -> Panel; None means any request for prices raises
    WorkStarted), real stored files unreadable, spies on the twins and on stats.dsr, and an empty output folder."""
    h = noise()
    var = tmp_path / "var"
    monkeypatch.setattr(config, "VAR", var)
    monkeypatch.setattr(config, "LOGS", var / "logs")
    monkeypatch.setattr(config, "DB_PATH", var / "lab.db")
    con = ledger.connect()
    fam, n_family = spec.fill_ledger(con)
    con.close()
    monkeypatch.setattr(cards, "code_sha", lambda: "abc1234")
    monkeypatch.setattr(cards, "is_committed", lambda path: True)
    monkeypatch.setattr(store, "dataset_fingerprint", lambda names: "synthetic")
    monkeypatch.setattr(store, "load", _no_real_prices)
    state = SimpleNamespace(h=h, world=None, built=[], twins_n=[], dsr_calls=[], fam=fam, n_family=n_family,
                            tmp=tmp_path, out=tmp_path / "out")
    state.out.mkdir()

    def build_panel(symbols, *a, **k):
        state.built.append(sorted(symbols))
        if state.world is None:
            raise WorkStarted("the made-up market was asked for prices")
        return state.world(sorted(symbols))
    monkeypatch.setattr(runner, "build_panel", build_panel)
    real_dsr = stats.dsr

    def dsr(x, n_trials, trial_sharpes_per_period=None):
        state.dsr_calls.append((int(n_trials), None if trial_sharpes_per_period is None
                                else sorted(float(v) for v in trial_sharpes_per_period)))
        return real_dsr(x, n_trials, trial_sharpes_per_period)
    monkeypatch.setattr(stats, "dsr", dsr)
    _speed_caps(monkeypatch, state)
    before = _real_noise_reports()
    yield state
    stray = _real_noise_reports() - before
    for name in stray:
        (spec.REAL_REPORTS / name).unlink()
    assert not stray, f"a run wrote into the worktree's research/reports instead of out_dir: {sorted(stray)}"


def _ledger_rows(state) -> tuple[list[tuple], int]:
    con = sqlite3.connect(config.DB_PATH)
    try:
        v = con.execute("SELECT hyp_id, stage, verdict, gates FROM verdicts ORDER BY id").fetchall()
        t = con.execute("SELECT COUNT(*) FROM trials").fetchone()[0]
    finally:
        con.close()
    return v, t


TRIALS_IN_MADE_UP_LEDGER = 10            # spec.fill_ledger: six of the family, one lockbox, three of other families
RESULT_WORDS = ("mean", "sharpe", "sr_daily", "t_hac", "tstat", "p_value", "twin_p", "dsr", "alpha", "drawdown",
                "return", "excess", "vol")


def check_output(out: dict, n: int, n_twins: int, state, record: bool = True) -> dict:
    """The contract's output, internally consistent; returns the per-gate shares."""
    for key in ("n", "n_twins", "passed_all", "share_all", "limit", "ok", "official", "run_at", "code_sha",
                "data_fingerprint", "name", "rows"):
        assert key in out, f"the output has no {key!r}: {sorted(out)}"
    assert out["n"] == n and out["n_twins"] == n_twins and out["limit"] == pytest.approx(0.05)
    rows = out["rows"]
    assert isinstance(rows, list) and len(rows) == n
    passes = [spec.row_passes(r) for r in rows]
    assert sorted(spec.row_index(r, i) for i, r in enumerate(rows)) == list(range(n))
    every = [all(p[g] for g in spec.SIX) for p in passes]
    for r, e in zip(rows, every):
        if "passed_all" in r:
            assert bool(r["passed_all"]) == e
        for key in r:
            assert not any(w in str(key).lower() for w in RESULT_WORDS), \
                f"a row carries a number beyond its gates: {key}"
    assert out["passed_all"] == sum(every)
    assert spec.isclose(out["share_all"], sum(every) / n)
    assert bool(out["ok"]) == (sum(every) / n <= 0.05) == (float(out["share_all"]) <= 0.05)   # ok iff share <= 5%
    shares = spec.gate_shares(out)
    for g in spec.SIX:
        assert spec.isclose(shares[g], sum(p[g] for p in passes) / n), g
    # card H044 Amendment 1 item 5 (after the build): only a run that records is official; the official setting
    # without recording is named noise_test_h044_unrecorded
    setting = (n, n_twins) == (200, 2000)
    assert bool(out["official"]) == (setting and record)
    assert out["name"] == ("noise_test_h044" if out["official"] else "noise_test_h044_unrecorded" if setting
                           else f"noise_test_h044_n{n}_t{n_twins}")
    assert out["code_sha"] == "abc1234" and isinstance(out["run_at"], str) and out["run_at"]
    assert isinstance(out["data_fingerprint"], str) and out["data_fingerprint"]
    for ext in ("json", "md"):
        path = state.out / f"{out['name']}.{ext}"
        assert path.exists() and path.stat().st_size > 0, f"no {path.name} in out_dir"
    saved = json.loads((state.out / f"{out['name']}.json").read_text())
    for key in ("n", "n_twins", "passed_all", "ok", "official", "name"):
        assert saved[key] == runner._clean(out[key]), key
    assert len(saved["rows"]) == n
    # the twins asked for are n_twins (contract: stats.shift_twins with n_twins); G9 with the family's trials plus 5
    assert state.twins_n and set(state.twins_n) == {n_twins}, f"twins asked for: {sorted(set(state.twins_n))}"
    fam_calls = [k for k, sharpes in state.dsr_calls if sharpes == sorted(state.fam)]
    assert len(fam_calls) >= n and set(fam_calls) == {state.n_family}, f"stats.dsr calls: {state.dsr_calls[:5]}"
    return shares


def test_K_ok_when_no_chance_rule_passes_and_nothing_to_the_ledger_on_a_trial_setting(noise_lab):
    noise_lab.world = world("falling")
    out = noise_lab.h.run(n=3, n_twins=40, record=False, out_dir=noise_lab.out)
    check_output(out, 3, 40, noise_lab)
    assert out["passed_all"] == 0 and out["share_all"] == 0 and out["ok"] is True
    assert all(not spec.row_passes(r)["G2"] for r in out["rows"])
    assert noise_lab.built and all(b == sorted(F5) for b in noise_lab.built)        # the card's funds and benchmarks
    assert _ledger_rows(noise_lab) == ([], TRIALS_IN_MADE_UP_LEDGER)


def test_K_not_ok_when_more_than_5_percent_pass(noise_lab):
    """The planted world: chance rule 0 earns on exactly its own sessions, so it passes all six gates (it beats every
    possible twin: test_B_oracle_the_planted_world...). One rule of one passes: 100% > 5%."""
    noise_lab.world = world("planted")
    out = noise_lab.h.run(n=1, n_twins=40, record=False, out_dir=noise_lab.out)
    check_output(out, 1, 40, noise_lab)
    assert spec.row_passes(out["rows"][0]) == {g: True for g in spec.SIX}
    assert out["passed_all"] == 1 and out["share_all"] == 1.0 and out["ok"] is False


def test_K_ok_at_exactly_5_percent_and_not_ok_just_above(noise_lab):
    """The lone world: chance rule 0 passes all six gates and rules 1 to 19 lose money (G2 fails). Twenty rules: one
    passes, 5%, which is at most LIMIT: ok. Nineteen rules: 5.3%: not ok."""
    noise_lab.world = world("lone")
    out = noise_lab.h.run(n=20, n_twins=40, record=False, out_dir=noise_lab.out)
    check_output(out, 20, 40, noise_lab)
    assert spec.row_passes(out["rows"][0]) == {g: True for g in spec.SIX}
    assert all(not spec.row_passes(r)["G2"] for r in out["rows"][1:])
    assert out["passed_all"] == 1 and out["share_all"] == pytest.approx(0.05) and out["ok"] is True
    noise_lab.twins_n.clear()
    noise_lab.dsr_calls.clear()
    out = noise_lab.h.run(n=19, n_twins=40, record=False, out_dir=noise_lab.out)
    check_output(out, 19, 40, noise_lab)
    assert out["passed_all"] == 1 and out["share_all"] == pytest.approx(1 / 19) and out["ok"] is False


def test_K_a_rule_that_fails_only_G3_does_not_pass(noise_lab):
    """The inverse world: chance rule 0 passes G1, G2, G4, G5 and G9 and loses to every possible twin, so G3 fails
    whatever the twins' seed, and the rule does not pass."""
    noise_lab.world = world("inverse")
    out = noise_lab.h.run(n=1, n_twins=40, record=False, out_dir=noise_lab.out)
    check_output(out, 1, 40, noise_lab)
    assert spec.row_passes(out["rows"][0]) == {g: g != "G3" for g in spec.SIX}
    assert out["passed_all"] == 0 and out["share_all"] == 0 and out["ok"] is True


@pytest.mark.parametrize("kind,n", [("months9", 8), ("months2", 8), ("years", 6), ("short", 4)])
def test_K_each_chance_rule_is_judged_on_the_cards_setup_by_the_lab_gate_code(noise_lab, kind, n):
    """G1, G2 (v2: mean after costs above 0), G4 (doubled costs), G5 (the fund G5) and G9 (stats.dsr with the
    family's trials plus 5) of each chance rule equal the oracle's: the oracle's chance weights on the same made-up
    market, the lab's engine at CostModel(), its metrics, slices and gates.pre_lockbox_funds under v2. G3 is checked
    only for consistency (the noise test's twin seed is not specified)."""
    noise_lab.world = world(kind)
    out = noise_lab.h.run(n=n, n_twins=40, record=False, out_dir=noise_lab.out)
    check_output(out, n, 40, noise_lab)
    panel = world(kind)(F5)
    for i, row in enumerate(out["rows"]):
        c = spec.row_index(row, i)
        want = spec.made_up_gates(panel, F5, c, noise_lab.n_family, noise_lab.fam)
        got = spec.row_passes(row)
        assert {g: got[g] for g in want} == want, f"{kind}, chance rule {c}"


def test_K_official_at_200_rules_and_2000_twins_one_verdict_row_and_never_a_trial(noise_lab):
    noise_lab.world = world("short")
    out = noise_lab.h.run(n=200, n_twins=2000, record=True, out_dir=noise_lab.out)
    check_output(out, 200, 2000, noise_lab)
    assert out["official"] is True and out["name"] == noise_lab.h.NAME == "noise_test_h044"
    verdicts, trials = _ledger_rows(noise_lab)
    assert trials == TRIALS_IN_MADE_UP_LEDGER                                       # never a trial
    assert len(verdicts) == 1
    hyp_id, stage, verdict, gates_json = verdicts[0]
    assert (hyp_id, stage, verdict) == ("NOISE-H044", "noise_test", "PASS" if out["ok"] else "FAIL")
    summary = json.loads(gates_json)
    summary = summary[0] if isinstance(summary, list) else summary
    assert summary["passed_all"] == out["passed_all"] and "rows" not in summary      # the summary, without its rows


def test_K_the_official_setting_without_recording_writes_nothing_to_the_ledger(noise_lab):
    noise_lab.world = world("short")
    out = noise_lab.h.run(n=200, n_twins=2000, record=False, out_dir=noise_lab.out)
    check_output(out, 200, 2000, noise_lab, record=False)
    # Amendment 1 item 5: not official, and never the file the counted run waits for
    assert out["official"] is False and out["name"] == "noise_test_h044_unrecorded"
    assert not (noise_lab.out / "noise_test_h044.json").exists()
    assert _ledger_rows(noise_lab) == ([], TRIALS_IN_MADE_UP_LEDGER)


@pytest.mark.parametrize("n,n_twins", [(2, 2000), (200, 40), (3, 40)])
def test_K_any_other_setting_is_named_by_it_and_never_recorded(noise_lab, n, n_twins):
    noise_lab.world = world("short")
    out = noise_lab.h.run(n=n, n_twins=n_twins, record=True, out_dir=noise_lab.out)
    check_output(out, n, n_twins, noise_lab)
    assert out["official"] is False and out["name"] == f"noise_test_h044_n{n}_t{n_twins}"
    assert not (noise_lab.out / "noise_test_h044.json").exists()
    assert _ledger_rows(noise_lab) == ([], TRIALS_IN_MADE_UP_LEDGER)


def _set_card_status(monkeypatch, status: str) -> None:
    real_all = cards.all_cards

    def all_cards():
        return [cards.Card(c.path, {**c.meta, "status": status}, c.body) if c.id == spec.CARD_ID else c
                for c in real_all()]
    monkeypatch.setattr(cards, "all_cards", all_cards)
    assert cards.find(spec.CARD_ID).meta["status"] == status


def _assert_no_work(state) -> None:
    assert state.built == [], "prices were asked for before the refusal"
    assert list(state.out.iterdir()) == [], "something was written before the refusal"


@pytest.mark.parametrize("record,n,n_twins", [(False, 2, 40), (True, 200, 2000)])
def test_K_refused_always_when_H044_is_not_in_CARD_status(noise_lab, monkeypatch, record, n, n_twins):
    """Reading 5: the status is the card's (cards.find)."""
    _set_card_status(monkeypatch, "REJECTED")
    with pytest.raises(runner.PipelineError):
        noise_lab.h.run(n=n, n_twins=n_twins, record=record, out_dir=noise_lab.out)
    _assert_no_work(noise_lab)
    assert _ledger_rows(noise_lab) == ([], TRIALS_IN_MADE_UP_LEDGER)


def _empty_ledger(path, lockbox_only: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.executescript(ledger.SCHEMA)
    if lockbox_only:
        con.execute("INSERT INTO trials(hyp_id,family,kind,label,metrics) VALUES('H001','x','lockbox','l','{}')")
    con.commit()
    con.close()


@pytest.mark.parametrize("case", ["card uncommitted", "code dirty", "no git", "ledger missing", "ledger empty",
                                  "ledger holds only a lockbox look"])
def test_K_a_run_that_would_record_refuses_before_any_work(noise_lab, monkeypatch, case):
    """Contract section 2: when it would record (the official setting, record=True), an uncommitted card H044,
    uncommitted research code (the way ls_noise refuses: '-dirty' or 'nogit') and a ledger that is new or holds no
    earlier trial (stock_runner.check_ledger) are refused with PipelineError before any work."""
    if case == "card uncommitted":
        monkeypatch.setattr(cards, "is_committed", lambda path: False)
    elif case == "code dirty":
        monkeypatch.setattr(cards, "code_sha", lambda: "abc1234-dirty")
    elif case == "no git":
        monkeypatch.setattr(cards, "code_sha", lambda: "nogit")
    elif case == "ledger missing":
        monkeypatch.setattr(config, "DB_PATH", noise_lab.tmp / "elsewhere" / "lab.db")
    else:
        path = noise_lab.tmp / "fresh" / "lab.db"
        _empty_ledger(path, lockbox_only=case.endswith("lockbox look"))
        monkeypatch.setattr(config, "DB_PATH", path)
    with pytest.raises(runner.PipelineError):
        noise_lab.h.run(n=200, n_twins=2000, record=True, out_dir=noise_lab.out)
    _assert_no_work(noise_lab)
    if case == "ledger missing":
        assert not (noise_lab.tmp / "elsewhere" / "lab.db").exists(), "the check created a ledger"


def test_K_reading5_an_uncommitted_card_or_dirty_code_is_not_refused_when_the_run_would_not_record(noise_lab,
                                                                                                    monkeypatch):
    """READING 5: those refusals apply 'when it would record'. A trial setting, or the official one with
    record=False, runs (and records nothing)."""
    noise_lab.world = world("falling")
    monkeypatch.setattr(cards, "is_committed", lambda path: False)
    monkeypatch.setattr(cards, "code_sha", lambda: "abc1234-dirty")
    out = noise_lab.h.run(n=2, n_twins=40, record=True, out_dir=noise_lab.out)
    assert out["name"] == "noise_test_h044_n2_t40" and out["official"] is False
    out = noise_lab.h.run(n=2, n_twins=40, record=False, out_dir=noise_lab.out)
    assert out["n"] == 2
    assert _ledger_rows(noise_lab) == ([], TRIALS_IN_MADE_UP_LEDGER)


# ================================================================================================== L. the runner waits
@pytest.fixture()
def guard_lab(tmp_path, monkeypatch):
    """A temporary lab root (ledger, research folder with the card's text, report folder), a made-up fund market for
    any symbols, every commit check passing, fewer twins, real stored files unreadable."""
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.setattr(config, "RESEARCH", tmp_path / "research")
    monkeypatch.setattr(config, "VAR", tmp_path / "var")
    monkeypatch.setattr(config, "LOGS", tmp_path / "var" / "logs")
    monkeypatch.setattr(config, "REPORTS", tmp_path / "reports")
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "var" / "lab.db")
    monkeypatch.setattr(runner, "build_panel", lambda symbols, *a, **k: random_panel(
        "2009-01-02", "2021-12-31", symbols=tuple(sorted(symbols)), seed=7))
    monkeypatch.setattr(store, "dataset_fingerprint", lambda names: "synthetic")
    monkeypatch.setattr(store, "load", _no_real_prices)
    monkeypatch.setattr(runner, "N_TWINS_SHIFT", 200)
    monkeypatch.setattr(cards, "is_committed", lambda path: True)
    monkeypatch.setattr(cards, "code_sha", lambda: "abc1234")
    _speed_caps(monkeypatch)
    reports = tmp_path / "research" / "reports"
    hyp = tmp_path / "research" / "hypotheses"
    reports.mkdir(parents=True)
    hyp.mkdir(parents=True)
    made: dict[str, cards.Card] = {}
    real = the_card()

    def card(hyp_id: str, meta: dict) -> cards.Card:
        path = hyp / f"{hyp_id}.md"
        path.write_text(real.path.read_text() if hyp_id == spec.CARD_ID else f"---\nid: {hyp_id}\n---\nmade up\n")
        made[hyp_id] = cards.Card(path, {**copy.deepcopy(meta), "id": hyp_id}, "body")
        return made[hyp_id]

    def random_card(hyp_id: str, **extra) -> cards.Card:
        return card(hyp_id, {"title": "made up", "family": "test_family", "status": "CARD", "novelty": "none",
                             "strategy": "random_windows", "params": {"symbol": "SPY", "k": 4, "seed": 123},
                             "null": "shift", "t_hurdle": 3.0, "post_publication_from": "2015-01-02",
                             "neighbors": [{"label": "k=5", "params": {"k": 5}}], **extra})

    def v2_in_force() -> None:
        for name in runner.V2_NOISE_REPORTS:
            (reports / f"{name}.json").write_text(json.dumps({"ok": True, "official": True}))

    def h044_report(content) -> None:
        text = content if isinstance(content, str) else json.dumps(content)
        (reports / "noise_test_h044.json").write_text(text)

    card(spec.CARD_ID, real.meta)
    monkeypatch.setattr(cards, "find", lambda hyp_id: made[hyp_id])
    return SimpleNamespace(tmp=tmp_path, reports=reports, card=card, random_card=random_card, v2_in_force=v2_in_force,
                           h044_report=h044_report, real_meta=real.meta)


def _nothing_recorded(lab, hyp_id: str) -> None:
    db = lab.tmp / "var" / "lab.db"
    if db.exists():
        con = sqlite3.connect(db)
        try:
            for table in ("hypotheses", "trials", "verdicts", "status_history"):
                n = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]       # noqa: S608 (fixed names)
                assert n == 0, f"{table} has {n} rows after a refusal"
        except sqlite3.OperationalError:
            pass
        finally:
            con.close()
    assert not (lab.reports / hyp_id).exists(), "a report was written after a refusal"


def test_L_the_counted_run_waits_for_the_noise_test_and_names_its_report(guard_lab):
    guard_lab.v2_in_force()
    with pytest.raises(runner.PipelineError, match="noise_test_h044"):
        runner.run_prelock(spec.CARD_ID)
    _nothing_recorded(guard_lab, spec.CARD_ID)


def test_L_the_wait_runs_after_check_v2_in_force(guard_lab):
    """Contract section 3: the noise-test check runs after check_v2_in_force: with neither in place, the refusal is
    the v2 check's."""
    with pytest.raises(runner.PipelineError, match="gates v2 is not in force"):
        runner.run_prelock(spec.CARD_ID)
    _nothing_recorded(guard_lab, spec.CARD_ID)


BAD_REPORTS = {"ok false": {"ok": False, "official": True}, "official false": {"ok": True, "official": False},
               "no ok": {"official": True}, "ok null": {"ok": None, "official": True}, "not json": "not json {",
               "ok written as text": {"ok": "false", "official": True}}      # "ok true" is the JSON true, as check_v2


@pytest.mark.parametrize("content", list(BAD_REPORTS.values()), ids=list(BAD_REPORTS))
def test_L_a_report_that_is_not_ok_or_not_official_is_refused(guard_lab, content):
    guard_lab.v2_in_force()
    guard_lab.h044_report(content)
    with pytest.raises(runner.PipelineError, match="noise_test_h044"):
        runner.run_prelock(spec.CARD_ID)
    _nothing_recorded(guard_lab, spec.CARD_ID)


def test_L_a_trial_settings_report_does_not_count(guard_lab):
    guard_lab.v2_in_force()
    (guard_lab.reports / "noise_test_h044_n3_t40.json").write_text(json.dumps({"ok": True, "official": False}))
    with pytest.raises(runner.PipelineError, match="noise_test_h044"):
        runner.run_prelock(spec.CARD_ID)
    _nothing_recorded(guard_lab, spec.CARD_ID)


@pytest.mark.parametrize("content", [{"ok": True, "official": True}, {"ok": True}], ids=["official", "no official key"])
def test_L_an_ok_report_lets_the_run_go_on(guard_lab, content):
    """ok true and official not false: the run proceeds (here on made-up prices, temporary ledger and reports)."""
    guard_lab.v2_in_force()
    guard_lab.h044_report(content)
    rep = runner.run_prelock(spec.CARD_ID)
    assert rep["id"] == spec.CARD_ID and rep["verdict"] and rep["gates_version"] == "v2"
    assert (guard_lab.reports / spec.CARD_ID / "prelock.json").exists()
    con = sqlite3.connect(guard_lab.tmp / "var" / "lab.db")
    try:
        assert con.execute("SELECT COUNT(*) FROM trials WHERE hyp_id=?", (spec.CARD_ID,)).fetchone()[0] == 5
    finally:
        con.close()


def test_L_any_card_on_halloween_funds_waits_too(guard_lab):
    """Contract section 3 names the strategy, not the id."""
    guard_lab.v2_in_force()
    guard_lab.card("H963", {**guard_lab.real_meta, "title": "made up on the same strategy"})
    with pytest.raises(runner.PipelineError, match="noise_test_h044"):
        runner.run_prelock("H963")
    _nothing_recorded(guard_lab, "H963")


def test_L_every_other_card_is_unchanged(guard_lab, monkeypatch):
    # a made-up card for other rules: loop v2's refusal of new cards is tested in test_budget_build.py
    monkeypatch.setattr(runner, "check_budget", lambda card, rerun=False: None)
    guard_lab.v2_in_force()                       # no noise_test_h044.json anywhere
    guard_lab.random_card("H961", gates="v2")
    guard_lab.random_card("H962")
    for hyp_id, version in (("H961", "v2"), ("H962", "v1")):
        rep = runner.run_prelock(hyp_id)
        assert rep["id"] == hyp_id and rep["gates_version"] == version
        assert (guard_lab.reports / hyp_id / "prelock.json").exists()


# ======================================================================================================= M. the command
ROW_MARKER = "row-marker-7f3a"


@pytest.fixture()
def no_other_noise_test(monkeypatch):
    """Every other noise test replaced by one that fails the test if called (a misrouted flag runs nothing real)."""
    from qlab.research import ls_noise, stack_noise, stock_noise

    def misrouted(*a, **k):
        raise AssertionError("`noise-test --h044` reached another noise test")
    for mod, name in ((runner, "noise_test"), (stock_noise, "run"), (stack_noise, "run"), (ls_noise, "run")):
        monkeypatch.setattr(mod, name, misrouted)


def _fake_run(calls, ok=True, error=None):
    def run(n=200, n_twins=2000, record=True, out_dir=None, **kw):
        calls.append({"n": n, "n_twins": n_twins, "record": record, "out_dir": out_dir, **kw})
        if error is not None:
            raise error
        official = (n, n_twins) == (200, 2000)
        name = "noise_test_h044" if official else f"noise_test_h044_n{n}_t{n_twins}"
        return {"n": n, "n_twins": n_twins, "name": name, "official": official, "ok": ok, "passed_all": 0,
                "share_all": 0.0, "limit": 0.05, "run_at": "now", "code_sha": "abc1234", "data_fingerprint": "fp",
                "rows": [{"c": 0, "marker": ROW_MARKER}]}
    return run


def test_M_noise_test_h044_runs_the_cards_noise_test_and_takes_n(monkeypatch, capsys, no_other_noise_test):
    h = noise()
    calls = []
    monkeypatch.setattr(h, "run", _fake_run(calls))
    assert cli.main(["noise-test", "--h044"]) == 0
    assert len(calls) == 1 and calls[0]["n"] == 200 and calls[0]["n_twins"] == 2000 and calls[0]["record"] is True
    printed = capsys.readouterr().out
    assert ROW_MARKER not in printed and "noise_test_h044" in printed          # the summary without rows; the report
    assert cli.main(["noise-test", "--h044", "--n", "7"]) == 0 and calls[-1]["n"] == 7
    assert "noise_test_h044_n7_t2000" in capsys.readouterr().out


@pytest.mark.parametrize("extra", [["--stocks"], ["--twins", "5"], ["--stocks", "--twins", "5"]])
def test_M_stocks_and_twins_are_refused_with_exit_code_2(monkeypatch, no_other_noise_test, extra):
    h = noise()
    calls = []
    monkeypatch.setattr(h, "run", _fake_run(calls))
    assert cli.main(["noise-test", "--h044", *extra]) == 2
    assert calls == []


def test_M_reading6_exit_codes_like_ls_stacks(monkeypatch, no_other_noise_test):
    """READING 6: like cmd_noise_ls_stacks, 1 when the test is not ok and 1 when it is refused."""
    h = noise()
    calls = []
    monkeypatch.setattr(h, "run", _fake_run(calls, ok=False))
    assert cli.main(["noise-test", "--h044"]) == 1
    monkeypatch.setattr(h, "run", _fake_run(calls, error=runner.PipelineError("refused for a test")))
    assert cli.main(["noise-test", "--h044"]) == 1


def test_M_the_other_noise_test_paths_are_unchanged(monkeypatch):
    from qlab.research import ls_noise, stack_noise
    seen = []
    monkeypatch.setattr(cli, "cmd_noise", lambda args: seen.append("fund") or 0)
    monkeypatch.setattr(stack_noise, "run", lambda n: seen.append(("stacks", n)) or
                        {"name": "noise_test_stacks_v2", "official": True, "ok": True, "rows": []})
    monkeypatch.setattr(ls_noise, "run", lambda n: seen.append(("ls", n)) or
                        {"name": "noise_test_ls_stacks_v2", "official": True, "ok": True, "rows": []})
    assert cli.main(["noise-test"]) == 0 and cli.main(["noise-test", "--stacks"]) == 0
    assert cli.main(["noise-test", "--ls-stacks", "--n", "9"]) == 0
    assert cli.main(["noise-test", "--ls-stacks", "--stocks"]) == 2
    assert seen == ["fund", ("stacks", 200), ("ls", 9)]
