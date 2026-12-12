"""H042, Stack 1 (cross_asset_stack): tests written blind, from the card alone, by an independent tester.

Written from research/hypotheses/H042-stack-of-cross-asset-fund-signals.md as committed at b6671ce ("the card";
"l.304-308" means those lines of that file), research/CONVENTIONS.md, the interface the lead gave for the build
(incubator.make("cross_asset_stack", params); .symbols, .shares, .sleeve_weights, .targets, .score_start, .weights;
CostModel's 10 bp for the six added funds), and the lab's shared code that existed before the build. NOT read: the
class under test, its branch (stack-1) and its worktree, the builder's tests, research/reports/ and research/memory/.
So the code and these tests check each other; a disagreement is settled from the card.

How the rules are pinned:
  - hand-built worlds (tests/_h042_spec_support.World): daily files on the real exchange calendar, served to
    qlab.data.panel.build_panel through a stand-in for qlab.data.store.load, with a hand-written FOMC calendar.
    Each expected weight below is worked out from the card in a comment;
  - the card's rules written again as plain code (the oracle in the support module), compared with the class on
    random worlds with missing rows, dividends, empty dividend cells, a spread that crosses zero, negative bill
    yields and staggered first dates, for the baseline and every neighbour;
  - the lab's look-ahead test (qlab/backtest/leak.py), and the stronger check that changing everything after a
    month-end leaves that month's decision and every earlier weight alone;
  - the cost model and the runner's window, through the public functions only.

night[s] runs from the close of s-1 to the open of s; day[s] from the open of s to its close. ME(m) is the last
session of month m and FS(m) the first. A sleeve weight is a fraction of the sleeve; a target or held weight is a
fraction of capital.

Synthetic data only: no test reads a price file, runs the strategy on real prices, or reports a return.
"""
from __future__ import annotations

import copy
import math

import numpy as np
import pandas as pd
import pytest

from qlab import cal
from qlab.backtest import leak
from qlab.backtest.engine import CostModel, run_backtest

from . import _h042_spec_support as S
from ._h042_spec_support import FS, ME, World, nxt

D = pd.Timestamp


@pytest.fixture(scope="session")
def root(tmp_path_factory):
    """Every reference folder and FOMC file the tests write goes here (never under data/)."""
    return tmp_path_factory.mktemp("h042")


# ============================================================================================ card constants
# R6 (l.383-399): the declared volatility of each sleeve; neighbour 2's nine (l.519-557).
VOLS = {"XA01": 0.11, "XA02": 0.11, "XA03": 0.11, "XA08": 0.11, "XA05": 0.18, "XA09": 0.18, "XA14": 0.18,
        "XA15": 0.18, "XA11": 0.065, "XA20": 0.15, "XA23": 0.15}
VOLS_EXTRA = {"XA04": 0.18, "XA06": 0.065, "XA07": 0.15, "XA13": 0.15, "XA16": 0.15, "XA21": 0.15, "XA22": 0.15,
              "XA24": 0.18, "XA25": 0.15}


def equal_risk(vols: dict) -> dict:
    """R6 l.378: share_s = (1 / vol_s) / (sum over sleeves of 1 / vol)."""
    inv = {k: 1.0 / v for k, v in vols.items()}
    tot = math.fsum(inv.values())
    return {k: x / tot for k, x in inv.items()}


SH = equal_risk(VOLS)


def params(which: str = "baseline") -> dict:
    return S.card_params() if which == "baseline" else S.neighbour_params(int(which[-1]))


# ============================================================================================ reading outputs
def frame_of(pair, seg: str) -> pd.DataFrame:
    assert isinstance(pair, tuple) and len(pair) == 2, "expected (night, day)"
    return pair[0] if seg == "night" else pair[1]


def value(pair, seg: str, day, fund: str) -> float:
    df = frame_of(pair, seg)
    return float(df.at[D(day), fund]) if fund in df.columns else 0.0


def expect_row(pair, seg: str, day, want: dict, label: str, atol: float = 1e-12) -> None:
    """The row of `seg`[day] is `want` in the named funds and zero in every other column."""
    got = frame_of(pair, seg).loc[D(day)]
    problems = []
    for f, v in want.items():
        g = float(got[f]) if f in got.index else 0.0
        if not math.isclose(g, v, rel_tol=0.0, abs_tol=atol):
            problems.append(f"{f}: got {g!r}, want {v!r}")
    for f, g in got.items():
        if f not in want and abs(float(g)) > atol:
            problems.append(f"{f}: got {float(g)!r}, want 0")
    assert not problems, f"{label} {seg}[{D(day).date()}]: " + "; ".join(problems)


def expect_sleeve(r: S.Run, sid: str, seg: str, day, want: dict, atol: float = 1e-12) -> None:
    expect_row(r.sleeve(sid), seg, day, want, f"sleeve {sid}", atol)


def expect_holding(r: S.Run, sid: str, decision, want: dict, atol: float = 1e-12) -> None:
    """R3 l.284-286: the decision at ME(m) is the sleeve's weight from day[FS(m+1)] through night[FS(m+2)], and
    not before: night[FS(m+1)] still carries the previous decision."""
    me = D(decision)
    first = nxt(me)
    nxt_me = S.month_ends(S.sessions(first, first + pd.Timedelta(days=40)))[0]
    expect_sleeve(r, sid, "day", first, want, atol)
    expect_sleeve(r, sid, "night", nxt(first), want, atol)
    expect_sleeve(r, sid, "day", nxt_me, want, atol)
    expect_sleeve(r, sid, "night", nxt(nxt_me), want, atol)


def check_against_oracle(r: S.Run, o: S.Oracle, label: str, sleeves=True, targets=True, weights=True) -> None:
    assert r.start == o.start, f"{label}: score_start {r.start.date()}, the card gives {o.start.date()}"
    sess = r.sess
    if sleeves:
        assert set(r.sleeves) == set(o.ids), f"{label}: sleeves {sorted(r.sleeves)}, want {sorted(o.ids)}"
        for sid in o.ids:
            n, d = r.sleeve(sid)
            wn, wd = o.sleeve_w[sid]
            S.check_frame(n, wn, sess, f"{label}: sleeve {sid}, night")
            S.check_frame(d, wd, sess, f"{label}: sleeve {sid}, day")
    if targets:
        lo = int(sess.get_loc(o.start))
        tn, td = r.targets
        S.check_frame(tn, o.targets[0], sess, f"{label}: targets, night (from S*)", lo=lo)
        S.check_frame(td, o.targets[1], sess, f"{label}: targets, day (from S*)", lo=lo)
    if weights:
        hn, hd = r.weights
        S.check_frame(hn, o.held[0], sess, f"{label}: held weights, night", atol=1e-11)
        S.check_frame(hd, o.held[1], sess, f"{label}: held weights, day", atol=1e-11)


def check_long_only_unlevered(pair, label: str, tol: float = 1e-9) -> None:
    """R7 l.404-405 and l.410, CONVENTIONS (Segments): weights are numbers in [0, 1] summing to at most 1."""
    for seg, df in zip(("night", "day"), pair):
        v = df.to_numpy(dtype=float)
        assert np.isfinite(v).all(), f"{label} {seg}: weights that are not numbers"
        assert (v >= -1e-15).all(), f"{label} {seg}: a negative weight (min {v.min()!r})"
        assert (v.sum(axis=1) <= 1.0 + tol).all(), f"{label} {seg}: weights sum to {v.sum(axis=1).max()!r} > 1"


# ============================================================================================ worlds
# A synthetic FOMC calendar (Wednesdays and one Thursday that were never announcement days), with two
# unscheduled rows (scheduled 0) that must not count (R1 l.225, R5 XA20 l.364).
FOMC_STD = ["2005-11-16", "2006-01-11", "2006-03-08", "2006-04-26", "2006-06-14", "2006-08-02", "2006-09-27",
            "2006-11-08", "2006-12-20", "2007-02-07", "2007-03-28", "2007-05-16", "2007-07-05", "2007-08-22",
            "2007-10-10", "2007-12-05"]
UNSCHEDULED_STD = ["2005-12-07", "2006-10-04"]


def every(start, step_days: int, end) -> list[str]:
    """A synthetic announcement list: every step_days calendar days, moved to the next session if closed."""
    out, d = [], D(start)
    while d <= D(end):
        s = d if cal.is_session(d) else cal.next_session(d)
        out.append(str(s.date()))
        d += pd.Timedelta(days=step_days)
    return out


def std_world() -> World:
    """2000-01-03 to 2007-12-31. Every fund is flat at 100 from 2000-01-03 and pays nothing, except BWX, whose
    file starts on 2005-09-12; T10Y3M +1.0, ^IRX 0, VIX 20; FOMC_STD.
    So P0 = 2005-09-12 (R2 l.249-250: BWX starts last), every monthly sleeve gives a target at the first
    month-end on or after it, D* = 2005-09-30 and S* = 2005-10-03 (R2 l.259-262)."""
    w = World("2000-01-03", "2007-12-31", fomc=FOMC_STD, unscheduled=UNSCHEDULED_STD)
    w.start("BWX", "2005-09-12")
    return w


# R2's table (l.268-277) comes from the stored first dates. These first rows give that table: the six added
# funds' dates are DATA.md's, BWX's and HYG's are the card's (l.250, l.702), and the rest fall in the months the
# table implies (SPY and DIA stand in at the sector funds' first date; only "early enough" matters for them).
CARD_FIRST = {
    "SPY": "1998-12-22", "DIA": "1998-12-22", **{s: "1998-12-22" for s in S.SECTORS},
    "QQQ": "1999-03-10", "IWM": "2000-05-26", "EFA": "2001-08-17",
    "IEF": "2002-07-30", "TLT": "2002-07-30", "LQD": "2002-07-30", "SHY": "2002-07-30",
    "EEM": "2003-04-14", "TIP": "2003-12-05", "GLD": "2004-11-18",
    "USO": "2006-04-10", "DBA": "2007-01-05", "FXY": "2007-02-13", "UUP": "2007-03-01", "HYG": "2007-04-11",
    "BWX": "2007-10-11",
}


def card_table_world() -> World:
    """1998-12-22 to 2013-06-28 with CARD_FIRST. Every fund but QQQ follows one rising path (0.1% a session), so
    every ranking is an exact tie settled by ticker (R4 l.299-300) and every 12- and 1-month excess return is
    positive; QQQ is flat at 100 except +25% on 2007-06-15 and +25% on 2007-11-15. ^IRX 6.25 (rf 0.0625 exactly,
    so XA23's comparison is an exact tie: T-bills), T10Y3M -0.5 (XA11 in T-bills), VIX 20. Targets never sum to more
    than about 0.75, so the cap never acts here."""
    w = World("1998-12-22", "2013-06-28", fomc=every("2007-11-07", 56, "2013-06-01"))
    n = len(w.sessions)
    G = 100.0 * 1.001 ** np.arange(n)
    for f in S.FUNDS27:
        w.close[f] = G.copy()
    w.close["QQQ"] = np.full(n, 100.0)
    w.scale("QQQ", 1.25, "2007-06-15").scale("QQQ", 1.25, "2007-11-15")
    for f, day in CARD_FIRST.items():
        w.start(f, day)
    w.level("^IRX", 6.25, "1998-12-22").level("T10Y3M", -0.5, "1998-12-22")
    return w


# ============================================================================================ the header
def test_R2_symbols_are_every_fund_the_setting_can_hold_plus_T10Y3M():
    # Interface: .symbols = every fund the params can hold, plus the data-only T10Y3M (R1 l.223, R9 l.444);
    # ^IRX and VIX are panel aux series, not symbols. R2 l.242-244: the baseline holds 25 of the 27 funds; SHY and
    # DIA only in neighbour 2 (XA06, XA21); neighbour 4 (l.514-515) drops the six added funds.
    base = set(S.BASELINE_HOLDABLE) | {"T10Y3M"}
    assert len(S.BASELINE_HOLDABLE) == 25
    for which, want in [("baseline", base), ("neighbour 1", base), ("neighbour 2", base | {"SHY", "DIA"}),
                        ("neighbour 3", base), ("neighbour 4", base - set(S.ADDED))]:
        syms = list(S.make(params(which)).symbols)
        assert len(syms) == len(set(syms)), f"{which}: a symbol listed twice"
        assert set(syms) == want, (f"{which}: extra {sorted(set(syms) - want)}, missing {sorted(want - set(syms))}")


def test_R3_strict_timing_and_the_generic_shift_twin(root):
    # The card's header: strategy cross_asset_stack, 'null': shift (l.7, l.28; "Coin-flip twin" l.488-495: the
    # generic one, the held pattern shifted as one block), so null_weights gives None (base.py). R3: monthly sleeves
    # trade at the next opening auction and calendar sleeves read no price, so no near-close stand-in is declared.
    meta = S.card_meta()
    assert meta["strategy"] == S.STRATEGY and meta["null"] == "shift"
    r = S.run(std_world(), params(), root)
    assert not getattr(r.strategy, "near_close_proxy", False)
    with r.ctx():
        assert r.strategy.null_weights(r.panel, np.random.default_rng(0)) is None


# ============================================================================================ R6 shares
def test_R6_equal_risk_shares_are_exact():
    # R6 l.378 and l.398-399: 10.413% (vol 11%), 6.363% (18%), 17.622% (6.5%), 7.636% (15%), exact values used.
    got = S.make(params()).shares
    assert set(got) == set(VOLS)
    for sid, v in SH.items():
        assert got[sid] == pytest.approx(v, rel=1e-12, abs=0.0), sid
    for sid, printed in (("XA01", 0.10413), ("XA05", 0.06363), ("XA11", 0.17622), ("XA20", 0.07636)):
        assert abs(got[sid] - printed) < 5e-6, (sid, got[sid])
    assert math.fsum(got.values()) == pytest.approx(1.0, abs=1e-12)


def test_neighbour1_equal_capital_gives_each_sleeve_one_eleventh():
    # Neighbour 1 (l.36-38, l.500): each sleeve gets 1/11.
    got = S.make(params("neighbour 1")).shares
    assert set(got) == set(VOLS)
    for sid, v in got.items():
        assert v == pytest.approx(1.0 / 11.0, rel=1e-12, abs=0.0), sid


def test_neighbour2_twenty_sleeves_share_by_R6():
    # Neighbour 2 (l.501-503): twenty sleeves, shares by R6: about 5.9% at 11%, 3.6% at 18%, 10.0% at 6.5%, 4.3%
    # at 15%.
    got = S.make(params("neighbour 2")).shares
    want = equal_risk({**VOLS, **VOLS_EXTRA})
    assert set(got) == set(want) and len(got) == 20
    for sid, v in want.items():
        assert got[sid] == pytest.approx(v, rel=1e-12, abs=0.0), sid
    for sid, printed in (("XA01", 0.059), ("XA05", 0.036), ("XA06", 0.100), ("XA25", 0.043)):
        assert abs(got[sid] - printed) < 5e-4, (sid, got[sid])


@pytest.mark.parametrize("which", ["neighbour 3", "neighbour 4"])
def test_neighbours_3_and_4_keep_the_baseline_shares(which):
    # Neighbour 3 changes only the rebalancing (l.507-513); neighbour 4 says "Shares are unchanged" (l.515).
    got = S.make(params(which)).shares
    assert set(got) == set(SH)
    for sid, v in SH.items():
        assert got[sid] == pytest.approx(v, rel=1e-12, abs=0.0), (which, sid)


# ============================================================================================ R2 window
def test_R2_flat_world_P0_D_star_S_star_and_the_first_session(root):
    # std_world: P0 = 2005-09-12 (BWX's first row), every monthly sleeve gives a target at ME = 2005-09-30, so
    # D* = 2005-09-30 and S* = 2005-10-03 (R2 l.259-262). Held weights are zero before day[S*] (R7 l.406), the
    # first session has no night (R2 l.264-265), and at day[S*] every target of at least 0.25% is bought.
    r = S.run(std_world(), params(), root)
    assert r.start == D("2005-10-03")
    hn, hd = r.weights
    s = r.sess.get_loc(D("2005-10-03"))
    assert not hn.iloc[: s + 1].to_numpy(dtype=float).any(), "held weight at or before night[S*]"
    assert not hd.iloc[:s].to_numpy(dtype=float).any(), "held weight before day[S*]"
    # day[S*], by hand from the flat world's ties (see the next test): EEM is XA03's and XA08's 1/5, all of XA05
    # and all of XA09; DBA, EFA, FXY and GLD are 1/5 of XA03 and of XA08; IEF is XA11's; XLB, XLE, XLF a third of
    # XA14. XA01 and XA02 (excess return exactly 0), XA23 (rate equal to its mean), XA15 (October) and XA20 (no
    # announcement yet) hold nothing.
    fifth = SH["XA03"] / 5 + SH["XA08"] / 5
    want = {"EEM": fifth + SH["XA05"] + SH["XA09"], "IEF": SH["XA11"],
            **{f: fifth for f in ("DBA", "EFA", "FXY", "GLD")}, **{f: SH["XA14"] / 3 for f in ("XLB", "XLE", "XLF")}}
    expect_row(r.weights, "day", "2005-10-03", want, "held")
    expect_row(r.targets, "day", "2005-10-03", want, "targets")


def test_R4_ties_go_to_the_earlier_ticker_on_a_flat_world(root):
    # R4 l.299-300: equal scores are ordered by ticker, the earlier first, for every "highest". On the flat world
    # every score is exactly equal. At ME 2005-09-30:
    #   XA03 (l.313-317): A+ less BWX (no close at ME(m-12)) = 13 funds, k = ceil(13/3) = 5: DBA EEM EFA FXY GLD;
    #   XA08 (l.322-329): the same 13 have closes at ME(m-66) = 2000-03-31: the same five;
    #   XA05, XA09: EEM (before EFA and SPY); XA14: XLB XLE XLF;
    #   XA01, XA02: every excess return is exactly 0, not strictly above (l.308): nothing.
    r = S.run(std_world(), params(), root)
    five = {f: 0.2 for f in ("DBA", "EEM", "EFA", "FXY", "GLD")}
    expect_holding(r, "XA03", "2005-09-30", five)
    expect_holding(r, "XA08", "2005-09-30", five)
    expect_holding(r, "XA05", "2005-09-30", {"EEM": 1.0})
    expect_holding(r, "XA09", "2005-09-30", {"EEM": 1.0})
    expect_holding(r, "XA14", "2005-09-30", {"XLB": 1 / 3, "XLE": 1 / 3, "XLF": 1 / 3})
    expect_holding(r, "XA01", "2005-09-30", {})
    expect_holding(r, "XA02", "2005-09-30", {})
    expect_holding(r, "XA11", "2005-09-30", {"IEF": 1.0})
    expect_holding(r, "XA23", "2005-09-30", {})


def test_R2_card_table_P0_D_star_and_S_star(root):
    # R2 l.249-250 and l.262-263: P0 = BWX's first session 2007-10-11; every monthly sleeve is live at the first
    # month-end after P0, so D* = 2007-10-31 and S* = 2007-11-01. "These dates are a check for the tester."
    r = S.run(card_table_world(), params(), root)
    assert r.start == D("2007-11-01")
    hn, hd = r.weights
    s = r.sess.get_loc(D("2007-11-01"))
    assert not hn.iloc[: s + 1].to_numpy(dtype=float).any()
    assert not hd.iloc[:s].to_numpy(dtype=float).any()
    assert hd.iloc[s].sum() > 0.5
    # No sleeve decides before P0 (R2 l.255): XA01 holds nothing before day[S*] although the funds rose all along.
    xn, xd = r.sleeve("XA01")
    assert not xd.loc[: D("2007-10-31")].to_numpy(dtype=float).any()


def test_R2_card_table_choice_sets_of_XA01_and_XA02(root):
    # R2's table (l.272-273). XA01 at D* = 2007-10-31: SPY QQQ IWM EFA EEM IEF TLT LQD GLD USO TIP (11); DBA
    # joins at 2008-01-31, FXY 2008-02-29, UUP 2008-03-31, HYG 2008-04-30, BWX 2008-10-31. Every fund in the
    # choice set has a positive 12-month excess return here (QQQ through its jumps until ME 2008-10-31), so each
    # holds 1/N: the weight shows N (R4 l.296-297: N counts only the choice set). At ME 2008-11-28 QQQ's last jump
    # (2007-11-15) has left the window, its excess return is negative and its 1/16 stays in T-bills (R3 l.290).
    r = S.run(card_table_world(), params(), root)
    eleven = ["SPY", "QQQ", "IWM", "EFA", "EEM", "IEF", "TLT", "LQD", "GLD", "USO", "TIP"]
    joins = [("2008-01-31", "DBA"), ("2008-02-29", "FXY"), ("2008-03-31", "UUP"), ("2008-04-30", "HYG"),
             ("2008-10-31", "BWX")]
    expect_holding(r, "XA01", "2007-10-31", {f: 1 / 11 for f in eleven})
    held = list(eleven)
    for me, fund in joins:
        before = {f: 1 / len(held) for f in held}
        expect_sleeve(r, "XA01", "day", me, before)                     # the old set through day[ME]
        held.append(fund)
        expect_holding(r, "XA01", me, {f: 1 / len(held) for f in held})
    expect_holding(r, "XA01", "2008-11-28", {f: 1 / 16 for f in held if f != "QQQ"})
    # XA02 (l.273): 15 funds at D* (all but BWX), BWX joins at 2007-11-30. QQQ's October return is 0, below cash,
    # so its 1/15 is in T-bills; its November return (+25%) puts it in at 1/16 for December, then out again.
    fifteen = [f for f in S.TS16 if f != "BWX"]
    expect_holding(r, "XA02", "2007-10-31", {f: 1 / 15 for f in fifteen if f != "QQQ"})
    expect_holding(r, "XA02", "2007-11-30", {f: 1 / 16 for f in S.TS16})
    expect_holding(r, "XA02", "2007-12-31", {f: 1 / 16 for f in S.TS16 if f != "QQQ"})


def test_R2_card_table_choice_sets_of_XA03_and_XA08_and_the_third(root):
    # R2's table (l.274-276), R4 l.298 (k = ceil(N/3)), ties by ticker. XA03 at D*: SPY EFA EEM IEF TLT LQD GLD USO
    # TIP (9, k 3): EEM EFA GLD. DBA joins 2008-01-31 (N 10, k 4: DBA EEM EFA GLD); FXY 2008-02-29 (N 11, k 4: DBA
    # EEM EFA FXY); UUP 2008-03-31 (N 12, k 4, same four); HYG 2008-04-30 (N 13, k 5: + GLD); BWX 2008-10-31 (N 14,
    # k 5: BWX DBA EEM EFA FXY).
    r = S.run(card_table_world(), params(), root)

    def even(funds):
        return {f: 1 / len(funds) for f in funds}

    for me, funds in [("2007-10-31", ["EEM", "EFA", "GLD"]), ("2008-01-31", ["DBA", "EEM", "EFA", "GLD"]),
                      ("2008-02-29", ["DBA", "EEM", "EFA", "FXY"]), ("2008-03-31", ["DBA", "EEM", "EFA", "FXY"]),
                      ("2008-04-30", ["DBA", "EEM", "EFA", "FXY", "GLD"]),
                      ("2008-10-31", ["BWX", "DBA", "EEM", "EFA", "FXY"])]:
        expect_holding(r, "XA03", me, even(funds))
    # XA08 at D*: SPY, EFA (closes at ME(m-66) = 2002-04-30), k = 1: EFA. Joins (l.276): IEF TLT LQD 2008-01-31 (N 5,
    # k 2: EFA IEF); EEM 2008-10-31 (N 6: EEM EFA); TIP 2009-06-30 (N 7, k 3: EEM EFA IEF); GLD 2010-05-28 (N 8: EEM
    # EFA GLD); USO 2011-10-31 (N 9); DBA 2012-07-31 (N 10, k 4: DBA EEM EFA GLD); FXY 2012-08-31 (N 11: DBA EEM EFA
    # FXY); UUP 2012-09-28 (N 12); HYG 2012-10-31 (N 13, k 5: + GLD); BWX 2013-04-30 (N 14: BWX DBA EEM EFA FXY).
    plan = [("2007-10-31", ["EFA"]), ("2007-12-31", ["EFA"]), ("2008-01-31", ["EFA", "IEF"]),
            ("2008-09-30", ["EFA", "IEF"]), ("2008-10-31", ["EEM", "EFA"]), ("2009-05-29", ["EEM", "EFA"]),
            ("2009-06-30", ["EEM", "EFA", "IEF"]), ("2010-04-30", ["EEM", "EFA", "IEF"]),
            ("2010-05-28", ["EEM", "EFA", "GLD"]), ("2011-10-31", ["EEM", "EFA", "GLD"]),
            ("2012-06-29", ["EEM", "EFA", "GLD"]), ("2012-07-31", ["DBA", "EEM", "EFA", "GLD"]),
            ("2012-08-31", ["DBA", "EEM", "EFA", "FXY"]), ("2012-09-28", ["DBA", "EEM", "EFA", "FXY"]),
            ("2012-10-31", ["DBA", "EEM", "EFA", "FXY", "GLD"]), ("2013-03-28", ["DBA", "EEM", "EFA", "FXY", "GLD"]),
            ("2013-04-30", ["BWX", "DBA", "EEM", "EFA", "FXY"])]
    for me, funds in plan:
        if me == "2013-04-30":                       # the world ends on 2013-06-28: check the first weeks only
            expect_sleeve(r, "XA08", "day", nxt(D(me)), even(funds))
            expect_sleeve(r, "XA08", "night", nxt(D(me)), even(["DBA", "EEM", "EFA", "FXY", "GLD"]))
        else:
            expect_holding(r, "XA08", me, even(funds))
    # XA05 and XA09 (l.275): SPY, EFA, EEM: ties go to EEM; XA14 (l.277): nine sector funds, ties: XLB XLE XLF.
    expect_holding(r, "XA05", "2007-10-31", {"EEM": 1.0})
    expect_holding(r, "XA09", "2007-10-31", {"EEM": 1.0})
    expect_holding(r, "XA14", "2007-10-31", {"XLB": 1 / 3, "XLE": 1 / 3, "XLF": 1 / 3})


def test_R2_S_star_waits_for_the_last_monthly_sleeve_to_go_live(root):
    # R2 l.254-261: D* is the LATEST first live decision. Here EFA's file starts on 2000-05-01 and the rest of A+
    # (but SPY) on 2000-06-01, so XA08 has two funds with a close at ME(m-66) only at ME 2005-11-30 (ME(m-66) =
    # 2000-05-31); at 2005-09-30 and 2005-10-31 it has one (SPY) and a ranking sleeve needs two (l.256-257, Choice
    # 7). Every other sleeve is live at 2005-09-30. So D* = 2005-11-30 and S* = 2005-12-01.
    w = std_world()
    w.start("EFA", "2000-05-01")
    for f in ["EEM", "IEF", "TLT", "LQD", "HYG", "GLD", "USO", "DBA", "UUP", "FXY", "TIP"]:
        w.start(f, "2000-06-01")
    r = S.run(w, params(), root)
    assert r.start == D("2005-12-01")
    # Sleeves are live on their own clock (zero before, R3 l.290-291): XA11 holds IEF from day[2005-10-03] ...
    expect_sleeve(r, "XA11", "day", "2005-10-03", {"IEF": 1.0})
    expect_sleeve(r, "XA08", "day", "2005-11-30", {})
    expect_sleeve(r, "XA08", "day", "2005-12-01", {"EFA": 1.0})            # EFA and SPY tie; k = ceil(2/3) = 1
    # ... but nothing is held before day[S*], and the first session has no night (R2 l.264-265; R7 l.406), although
    # the targets of night[S*] are not zero (XA11's IEF).
    assert value(r.targets, "night", "2005-12-01", "IEF") == pytest.approx(SH["XA11"], abs=1e-12)
    hn, hd = r.weights
    s = r.sess.get_loc(D("2005-12-01"))
    assert not hn.iloc[: s + 1].to_numpy(dtype=float).any()
    assert not hd.iloc[:s].to_numpy(dtype=float).any()
    assert value(r.weights, "day", "2005-12-01", "IEF") == pytest.approx(SH["XA11"], abs=1e-12)


def test_R2_XA11_is_live_only_with_a_defined_reading(root):
    # R2 l.257-258 ("For XA11 and XA23, it means a defined input") with R5 XA11 l.344-347: T10Y3M's file starts on
    # 2006-02-28, a month-end. At ME 2006-02-28 the rule reads the session before (2006-02-27): no value, so XA11 is
    # not live; at ME 2006-03-31 it reads 2006-03-30 (+1.0). D* = 2006-03-31, S* = 2006-04-03.
    w = std_world()
    w.start("T10Y3M", "2006-02-28")
    r = S.run(w, params(), root)
    assert r.start == D("2006-04-03")
    expect_sleeve(r, "XA11", "day", "2006-03-31", {})
    expect_sleeve(r, "XA11", "day", "2006-04-03", {"IEF": 1.0})


def test_R2_XA23_needs_thirteen_defined_month_end_rates(root):
    # R2 l.257-258 with R5 XA23 l.373-374: ^IRX's file starts on 2005-05-02, so rf is defined from the month-end
    # 2005-05-31 on; the first decision with rf at ME(m) and at the 12 month-ends before it is ME 2006-05-31.
    # D* = 2006-05-31, S* = 2006-06-01 (a rate filled with zeros before the file starts would not be defined).
    w = std_world()
    w.start("^IRX", "2005-05-02")
    r = S.run(w, params(), root)
    assert r.start == D("2006-06-01")


def test_R2_P0_is_the_first_session_when_every_holdable_fund_has_a_close(root):
    # R2 l.249-250: P0 is defined by every fund the stack can hold, not by BWX by name. Here XLK's file starts
    # last (2005-10-17), so P0 = 2005-10-17 and D* = 2005-10-31 (XA14 has its other eight funds), S* = 2005-11-01.
    w = std_world()
    w.start("XLK", "2005-10-17")
    r = S.run(w, params(), root)
    assert r.start == D("2005-11-01")
    expect_sleeve(r, "XA11", "day", "2005-10-03", {})                     # no decision at 2005-09-30 < P0
    expect_sleeve(r, "XA11", "day", "2005-11-01", {"IEF": 1.0})
    expect_sleeve(r, "XA15", "night", "2005-11-01", {f: 1 / 3 for f in S.COUNTRY})   # calendar sleeves: from P0


def test_R2_a_month_end_on_P0_is_a_decision(root):
    # R2 l.255: live from the first month-end decision ON OR AFTER P0. BWX's file starts on 2005-09-30, a
    # month-end, so P0 = 2005-09-30 is itself a decision: D* = 2005-09-30, S* = 2005-10-03.
    w = std_world()
    w.start("BWX", "2005-09-30")
    r = S.run(w, params(), root)
    assert r.start == D("2005-10-03")
    expect_sleeve(r, "XA11", "day", "2005-10-03", {"IEF": 1.0})


def test_R2_ranking_sleeves_need_two_funds_and_XA09_reads_the_first_stored_session(root):
    # EFA and EEM have no row on 2004-09-30. At ME 2005-09-30 (ME(m-12) = 2004-09-30):
    #   XA05 needs closes at ME(m-12), ME(m-1), ME(m) (l.313-320): only SPY, N = 1, so it is not live (l.256-257);
    #     at 2005-10-31 all three qualify: D* = 2005-10-31, S* = 2005-11-01;
    #   XA09's lookback is "the fund's first stored session is on or before ME(m-12), and it has a close at ME(m)"
    #     (l.333, Choice 9): all three qualify at 2005-09-30 (a missing row at ME(m-12) does not matter), so XA09
    #     is live there and holds EEM (all yields 0, the earliest ticker).
    w = std_world()
    w.gap("EFA", "2004-09-30").gap("EEM", "2004-09-30")
    r = S.run(w, params(), root)
    assert r.start == D("2005-11-01")
    expect_sleeve(r, "XA05", "day", "2005-10-03", {})
    expect_sleeve(r, "XA05", "day", "2005-11-01", {"EEM": 1.0})
    expect_holding(r, "XA09", "2005-09-30", {"EEM": 1.0})


# ============================================================================================ R3 timing
def test_R3_monthly_holding_runs_from_day_of_the_first_session_to_the_next_first_night(root):
    # R3 l.284-286 (strict timing, as H022 and H039). XA05 (l.319-320) holds the highest R(ME(m-12), ME(m-1)):
    #   EFA +10% on 2006-02-01 and SPY +20% on 2006-03-01; everything else flat.
    #   ME 2006-02-28: window to ME(m-1) = 2006-01-31: no jump yet, all tie: EEM.
    #   ME 2006-03-31: window to 2006-02-28: EFA (SPY's jump is in the skipped month).
    #   ME 2006-04-28: window to 2006-03-31: SPY (20% > 10%).
    w = std_world()
    w.scale("EFA", 1.10, "2006-02-01").scale("SPY", 1.20, "2006-03-01")
    r = S.run(w, params(), root)
    expect_sleeve(r, "XA05", "day", "2006-03-31", {"EEM": 1.0})
    expect_sleeve(r, "XA05", "night", "2006-04-03", {"EEM": 1.0})         # bought at the open, not the close
    expect_sleeve(r, "XA05", "day", "2006-04-03", {"EFA": 1.0})
    expect_sleeve(r, "XA05", "night", "2006-04-04", {"EFA": 1.0})
    expect_sleeve(r, "XA05", "day", "2006-04-28", {"EFA": 1.0})
    expect_sleeve(r, "XA05", "night", "2006-05-01", {"EFA": 1.0})         # held through night[FS(m+2)]
    expect_sleeve(r, "XA05", "day", "2006-05-01", {"SPY": 1.0})
    # The held weights move at the open too: nothing changes between day[2006-03-31] and night[2006-04-03] (no
    # calendar sleeve switches that night: XA15 holds April, XA20 is at k = 18), and something does at the open.
    hn, hd = r.weights
    a, b = hd.loc[D("2006-03-31")], hn.loc[D("2006-04-03")]
    assert np.allclose(a.to_numpy(float), b[a.index].to_numpy(float), atol=1e-15, rtol=0)
    assert abs(hd.loc[D("2006-04-03"), "EFA"] - hn.loc[D("2006-04-03"), "EFA"]) > 0.0025


def test_R3_R5_XA15_holds_november_to_april_in_night_and_day(root):
    # R5 XA15 l.357-361 with R3 l.287-289: owned from the close of the last session of October to the close of the
    # last session of April: night[FS(Nov)] through day[ME(Apr)], SPY EFA EEM a third each. Live from P0 (l.258):
    # nothing in the winter before P0.
    r = S.run(std_world(), params(), root)
    third = {f: 1 / 3 for f in S.COUNTRY}
    expect_sleeve(r, "XA15", "day", "2005-04-15", {})                     # before P0
    expect_sleeve(r, "XA15", "day", "2005-10-31", {})
    expect_sleeve(r, "XA15", "night", "2005-11-01", third)
    expect_sleeve(r, "XA15", "day", "2006-01-17", third)
    expect_sleeve(r, "XA15", "day", "2006-04-28", third)
    expect_sleeve(r, "XA15", "night", "2006-05-01", {})
    expect_sleeve(r, "XA15", "day", "2006-10-31", {})
    expect_sleeve(r, "XA15", "night", "2006-11-01", third)
    expect_sleeve(r, "XA15", "day", "2007-04-30", third)
    expect_sleeve(r, "XA15", "night", "2007-05-01", {})
    # A weekend 31 October: 2009-10-31 is a Saturday, so the run starts at night[2009-11-02].
    c = S.run(card_table_world(), params(), root)
    expect_sleeve(c, "XA15", "day", "2009-10-30", {})
    expect_sleeve(c, "XA15", "night", "2009-11-02", third)


# ============================================================================================ R5 per sleeve
def test_R5_XA01_twelve_month_excess_return_strictly_positive(root):
    # R5 XA01 l.304-308 at ME 2006-06-30 (holding July). ^IRX 6.25 everywhere, so cash over the 12 months is about
    # 6.5% (R1 l.234-238). Lookback: closes at ME(m-12) = 2005-06-30 and ME(m).
    #   SPY +10% (2006-01-03): excess > 0, held.     QQQ +5% (2006-01-03): raw return > 0, excess < 0, not held.
    #   EFA +10% ON 2005-06-30: already in the starting close, R = 0, not held.
    #   EEM +10% on 2006-06-30 (the decision day's close counts): held.   IEF +10% on 2006-07-03: too late.
    # N = 15 (BWX has no close at ME(m-12)): SPY and EEM hold 1/15 each, the other 13 fifteenths are in T-bills.
    w = std_world()
    w.level("^IRX", 6.25, "2000-01-03")
    w.scale("SPY", 1.10, "2006-01-03").scale("QQQ", 1.05, "2006-01-03").scale("EFA", 1.10, "2005-06-30")
    w.scale("EEM", 1.10, "2006-06-30").scale("IEF", 1.10, "2006-07-03")
    r = S.run(w, params(), root)
    expect_holding(r, "XA01", "2006-06-30", {"SPY": 1 / 15, "EEM": 1 / 15})


def test_R4_N_counts_only_eligible_funds_and_R5_XA01_strictly_above_zero(root):
    # R4 l.295-297 and Choice 4: N counts only funds with a close at ME(m) and at the lookback's sessions; R1 l.231:
    # a close is a finite POSITIVE number. ^IRX 0, so the excess return is the raw return. At ME 2006-06-30:
    #   SPY flat: excess exactly 0, not strictly above (l.308): not held, but counted.
    #   QQQ +1% (2006-01-03): held.
    #   IWM: no row at ME(m-12) = 2005-06-30;  EFA: no row at ME(m);  EEM: first row 2005-07-01;  BWX: first row
    #   2005-09-12;  GLD: close 0.0 at ME(m). None of these five is in the choice set.
    # N = 16 - 5 = 11: QQQ holds 1/11.
    w = std_world()
    w.scale("QQQ", 1.01, "2006-01-03").gap("IWM", "2005-06-30").gap("EFA", "2006-06-30")
    w.start("EEM", "2005-07-01").at("GLD", "2006-06-30", 0.0)
    r = S.run(w, params(), root)
    expect_holding(r, "XA01", "2006-06-30", {"QQQ": 1 / 11})


def lab_cash(sess: pd.DatetimeIndex, rate: pd.Series, a, b) -> float:
    """R1 l.236-237: RF(a, b) = prod over sessions a < t <= b of (1 + rf(t-1) x c(t) / 360) - 1."""
    i, j = sess.get_loc(D(a)), sess.get_loc(D(b))
    out = 1.0
    for t in range(i + 1, j + 1):
        out *= 1.0 + rate.iloc[t - 1] * (sess[t] - sess[t - 1]).days / 360.0
    return out - 1.0


def test_R5_XA02_one_month_excess_return_uses_the_labs_cash_accrual(root):
    # R5 XA02 l.310-311, R1 l.234-238 and Choice 3: excess returns use the engine's cash: actual/360 on the PREVIOUS
    # session's ^IRX, compounded per session. ^IRX 12.5 (rf 0.125), but 50.0 on the decision day 2006-07-31 itself,
    # which the window (2006-06-30, 2006-07-31] never uses (the last session accrues at the rate of the one before).
    #   SPY:  R = RF + 0.0010                      -> held
    #   QQQ:  R = RF - 0.0001                      -> not held (a 1/252 or a /365 accrual would hold it)
    #   IWM:  R halfway between simple interest and RF -> not held (simple interest would hold it)
    #   EFA:  +3% on 2006-07-03, the first session after ME(m-1): held
    #   TLT:  +5% on 2006-06-30 = ME(m-1): not in the window, not held.
    # N = 16: SPY and EFA hold 1/16 each.
    w = std_world()
    w.level("^IRX", 12.5, "2000-01-03").at("^IRX", "2006-07-31", 50.0)
    sess = w.sessions
    rate = pd.Series(np.where(np.isfinite(w.series["^IRX"]), w.series["^IRX"], np.nan), index=sess) / 100.0
    a, b = "2006-06-30", "2006-07-31"
    rf_lab = lab_cash(sess, rate, a, b)
    days = (D(b) - D(a)).days
    n_sess = sess.get_loc(D(b)) - sess.get_loc(D(a))
    simple = 0.125 * days / 360.0
    assert 0.125 * n_sess / 252.0 < rf_lab - 0.0001 and 0.125 * days / 365.0 < rf_lab - 0.0001
    assert simple < (simple + rf_lab) / 2 < rf_lab
    rf_same_day = rf_lab + (0.5 - 0.125) * (D(b) - D("2006-07-28")).days / 360.0     # rf(t) instead of rf(t-1)
    assert rf_same_day > rf_lab + 0.0010
    w.scale("SPY", 1.0 + rf_lab + 0.0010, "2006-07-03").scale("QQQ", 1.0 + rf_lab - 0.0001, "2006-07-03")
    w.scale("IWM", 1.0 + (simple + rf_lab) / 2, "2006-07-03").scale("EFA", 1.03, "2006-07-03")
    w.scale("TLT", 1.05, "2006-06-30")
    r = S.run(w, params(), root)
    expect_holding(r, "XA02", "2006-07-31", {"SPY": 1 / 16, "EFA": 1 / 16})


def test_R5_XA03_skips_the_last_month_and_holds_ceil_N_over_3(root):
    # R5 XA03 l.313-317: score R(ME(m-12), ME(m-1)); k = ceil(N/3) at 1/k (Choice 5).
    # ME 2006-06-30, window 2005-06-30 .. 2006-05-31; N = 13 (A+ less BWX): k = 5 (rounding would give 4).
    #   GLD +30% (2005-12-01); USO +20% ON 2006-05-31 (ME(m-1) is the window's end: in); DBA +10% (2006-02-01);
    #   TIP +50% on 2006-06-01 (the skipped month: out); LQD +40% ON 2005-06-30 (in the starting close: out).
    #   Ranking: GLD, USO, DBA, then the zeros by ticker: EEM, EFA. Each 1/5.
    # ME 2006-07-31, window 2005-07-29 .. 2006-06-30: HYG, UUP and FXY have no row on 2006-07-31, so N = 10 and
    #   k = 4 (rounding: 3): TIP 0.5, GLD 0.3, USO 0.2, DBA 0.1 at 1/4.
    w = std_world()
    w.scale("GLD", 1.30, "2005-12-01").scale("USO", 1.20, "2006-05-31").scale("DBA", 1.10, "2006-02-01")
    w.scale("TIP", 1.50, "2006-06-01").scale("LQD", 1.40, "2005-06-30")
    w.gap("HYG", "2006-07-31").gap("UUP", "2006-07-31").gap("FXY", "2006-07-31")
    r = S.run(w, params(), root)
    expect_holding(r, "XA03", "2006-06-30", {f: 0.2 for f in ("GLD", "USO", "DBA", "EEM", "EFA")})
    expect_holding(r, "XA03", "2006-07-31", {f: 0.25 for f in ("TIP", "GLD", "USO", "DBA")})


def test_R5_XA08_mean_includes_both_ends(root):
    # R5 XA08 l.322-329 and Choice 8: M = the mean of P over EVERY session from ME(m-66) to ME(m-54), both ends
    # included; v = ln(M / P(ME(m))); the k = ceil(N/3) highest. At ME 2006-06-30: ME(m-66) = 2000-12-29 and
    # ME(m-54) = 2001-12-31. All funds flat at 100 except one-session spikes (x400):
    #   GLD on 2001-12-31 (the last session of the stretch: in)      USO on 2000-12-29 (the first: in)
    #   TLT on 2002-01-02 (the session after: out)                    SPY on 2000-12-28 (the session before: out)
    # and EEM halves on 2006-06-01, so P(ME(m)) = 50 and v = ln 2 ("furthest below").
    # N = 13, k = 5: GLD and USO (v about 0.95, tied: GLD first), EEM (0.69), then zeros by ticker: DBA, EFA.
    w = std_world()
    w.at("GLD", "2001-12-31", 40000.0).at("USO", "2000-12-29", 40000.0)
    w.at("TLT", "2002-01-02", 40000.0).at("SPY", "2000-12-28", 40000.0)
    w.scale("EEM", 0.5, "2006-06-01")
    assert ME(2000, 12) == D("2000-12-29") and ME(2001, 12) == D("2001-12-31")
    r = S.run(w, params(), root)
    expect_holding(r, "XA08", "2006-06-30", {f: 0.2 for f in ("GLD", "USO", "EEM", "DBA", "EFA")})


def dividend_world() -> World:
    """std_world with dividends on SPY, EFA and EEM (raw closes stay at 100; adj_close follows Yahoo's rule).
    Decision A, ME 2006-06-30 (window (2005-06-30, 2006-06-30]):
      SPY 5.0 ex 2005-06-30 (= ME(m-12): out)   EFA 2.0 ex 2006-06-30 (= ME(m): in)   EEM 1.0 ex 2005-07-01 (in)
      EFA's dividend cells are empty on every other day (R1 l.222: "empty or 0 on other days").
    Decision B, ME 2007-06-29 (window (2006-06-30, 2007-06-29]):
      SPY 3.0 ex 2007-03-01; EFA 2.0 ex 2007-03-01 and 50.0 ex 2007-07-02 (after ME(m)), so EFA's ADJUSTED close at
      ME(m) is 50 while its raw close is 100."""
    w = std_world()
    w.div["EFA"][:] = np.nan
    w.pay("SPY", "2005-06-30", 5.0).pay("EFA", "2006-06-30", 2.0).pay("EEM", "2005-07-01", 1.0)
    w.pay("SPY", "2007-03-01", 3.0).pay("EFA", "2007-03-01", 2.0).pay("EFA", "2007-07-02", 50.0)
    return w


def test_R5_XA09_dividends_in_the_half_open_year_over_the_raw_close(root):
    # R5 XA09 l.331-337, Choice 9: y = D / C, D = the dividends with ex-dates in (ME(m-12), ME(m)], C = the raw
    # `close` at ME(m). 100% in the highest y.
    #   A: SPY 0 (its 5.0 is on ME(m-12) itself), EFA 2.0 / 100, EEM 1.0 / 100: EFA. (Before A, at ME 2006-05-31,
    #      SPY's 5.0 is in its window and EFA's 2.0 is not: SPY.)
    #   B: SPY 3.0 / 100 = 3%, EFA 2.0 / 100 = 2% (over its adjusted close it would be 4%): SPY.
    r = S.run(dividend_world(), params(), root)
    expect_holding(r, "XA09", "2006-05-31", {"SPY": 1.0})
    expect_holding(r, "XA09", "2006-06-30", {"EFA": 1.0})
    expect_holding(r, "XA09", "2007-06-29", {"SPY": 1.0})


def test_R5_XA09_history_starts_at_the_first_stored_session(root):
    # R5 XA09 l.333 and Choice 9: the fund's FIRST STORED SESSION on or before ME(m-12) and a close at ME(m).
    # EEM's file starts 2005-07-01 (the session after ME(m-12) for ME 2006-06-30); SPY has no row on 2005-06-30
    # but has been stored since 2000. Ex 2006-03-01: SPY 1.0, EFA 0.5; ex 2006-01-03: EEM 5.0.
    #   ME 2006-06-30: EEM is not eligible yet; SPY is (the missing row does not matter): SPY (1%) over EFA (0.5%).
    #   ME 2006-07-31 (ME(m-12) = 2005-07-29): EEM is eligible: EEM (5%).
    w = std_world()
    w.start("EEM", "2005-07-01").gap("SPY", "2005-06-30")
    w.pay("SPY", "2006-03-01", 1.0).pay("EFA", "2006-03-01", 0.5).pay("EEM", "2006-01-03", 5.0)
    r = S.run(w, params(), root)
    expect_holding(r, "XA09", "2006-06-30", {"SPY": 1.0})
    expect_holding(r, "XA09", "2006-07-31", {"EEM": 1.0})


def test_R5_XA11_reads_the_session_before_the_month_end_forward_filled(root):
    # R5 XA11 l.343-347, Choice 10 (H039's reading): at ME(m), T10Y3M of the session BEFORE ME(m), forward-filled;
    # IEF if strictly above 0, else T-bills.
    #   ME 2005-12-30: 2005-12-29 reads +1.0                        -> IEF
    #   ME 2006-01-31: -1.0 all January but +1.0 on 01-31 itself    -> T-bills (01-30 reads -1.0)
    #   ME 2006-02-28: +0.5 on 02-27, -2.0 on 02-28                 -> IEF
    #   ME 2006-03-31: -1.0 in March, +0.3 on 03-29, no row on 03-30, -1.0 on 03-31 -> IEF (filled from 03-29)
    #   ME 2006-04-28: 0.0 on 04-27                                 -> T-bills (strictly above)
    #   ME 2006-05-31: +0.000001 on 05-30                           -> IEF
    w = std_world()
    w.level("T10Y3M", -1.0, "2006-01-03", "2006-01-30").at("T10Y3M", "2006-01-31", 1.0)
    w.level("T10Y3M", -1.0, "2006-02-01", "2006-02-26").at("T10Y3M", "2006-02-27", 0.5).at("T10Y3M", "2006-02-28", -2.0)
    w.level("T10Y3M", -1.0, "2006-03-01", "2006-03-28").at("T10Y3M", "2006-03-29", 0.3).gap("T10Y3M", "2006-03-30")
    w.at("T10Y3M", "2006-03-31", -1.0)
    w.level("T10Y3M", -1.0, "2006-04-03", "2006-04-26").at("T10Y3M", "2006-04-27", 0.0).at("T10Y3M", "2006-04-28", 2.0)
    w.level("T10Y3M", -1.0, "2006-05-01", "2006-05-29").at("T10Y3M", "2006-05-30", 1e-6).at("T10Y3M", "2006-05-31", -1.0)
    r = S.run(w, params(), root)
    for me, on in [("2005-12-30", True), ("2006-01-31", False), ("2006-02-28", True), ("2006-03-31", True),
                   ("2006-04-28", False), ("2006-05-31", True)]:
        expect_holding(r, "XA11", me, {"IEF": 1.0} if on else {})


def seasonality_world() -> World:
    """std_world with sector paths for XA14 (R5 l.349-355). XLY's file starts 2001-05-01, XLV's 2002-05-01.
      June (decided at ME 2006-05-31; years 1986..2005, available from 2000):
        XLU +60% in June 2000 only (6 Junes: mean 10%)   XLK +3% every June 2000-2005 (3%)
        XLY +12% in June 2001 (its 5 Junes 2001-2005: 2.4%)   XLV +50% in June 2005 (only 4 Junes: not eligible)
      September (decided at ME 2006-08-31):
        XLP +5% on the FIRST session of every September 2000-2005 (month-end to month-end: in)
        XLU +2% in mid-September every year      XLE +5% on the first session of every October (not September)
    Each June or September move is reversed on the first session of the next month."""
    w = std_world()
    w.start("XLY", "2001-05-01").start("XLV", "2002-05-01")

    def bump(f, factor, on, back):
        w.scale(f, factor, on).scale(f, 1.0 / factor, back)

    bump("XLU", 1.60, FS(2000, 6), FS(2000, 7))
    for y in range(2000, 2006):
        bump("XLK", 1.03, FS(y, 6), FS(y, 7))
        bump("XLP", 1.05, FS(y, 9), FS(y, 10))
        bump("XLU", 1.02, D(f"{y}-09-15") if cal.is_session(D(f"{y}-09-15")) else nxt(D(f"{y}-09-15")), FS(y, 10))
        bump("XLE", 1.05, FS(y, 10), FS(y, 11))
    bump("XLY", 1.12, FS(2001, 6), FS(2001, 7))
    bump("XLV", 1.50, FS(2005, 6), FS(2005, 7))
    return w


def test_R5_XA14_needs_five_years_and_counts_every_year_up_to_twenty(root):
    # R5 XA14 l.349-355, Choice 11: years Y-20 to Y-1 wherever both month-end closes exist; at least 5; the three
    # highest at 1/3. June 2006: XLU 10%, XLK 3%, XLY 2.4% (exactly five Junes: eligible); XLV's 4 Junes are not
    # enough although its mean (12.5%) would be the highest. The other five are 0.
    r = S.run(seasonality_world(), params(), root)
    expect_holding(r, "XA14", "2006-05-31", {"XLU": 1 / 3, "XLK": 1 / 3, "XLY": 1 / 3})


def test_R5_XA14_uses_month_end_to_month_end_returns(root):
    # Choice 11: r(k, y) = P(ME(k, y)) / P(ME(k-1, y)) - 1, so a move on the first session of September is a
    # September return, and a move on the first session of October is not. September 2006: XLP 5%, XLU 2%, then
    # zeros by ticker: XLB.
    r = S.run(seasonality_world(), params(), root)
    expect_holding(r, "XA14", "2006-08-31", {"XLP": 1 / 3, "XLU": 1 / 3, "XLB": 1 / 3})


def test_R5_XA14_years_Y_minus_20_to_Y_minus_1(root):
    # Choice 11: "years Y-20 to Y-1 (the last 20 complete instances of the month)". Decision at ME 2011-02-28 for
    # March 2011 (Y = 2011): Marches 1991-2010. All funds from 1990-01-02 (BWX from 2010-06-01: P0).
    #   XLB +200% in March 1990 (Y-21: out)   XLE +40% in March 1991 (Y-20: in, mean 2%)
    #   XLF +10% in March 2010 (Y-1: in, 0.5%)   XLK +1% every March 1991-2010 (1%)
    #   XLI +100% in March 2011 (year Y, the month being decided: out)
    # Top three: XLE, XLK, XLF.
    w = World("1990-01-02", "2011-03-31", fomc=every("2010-08-04", 49, "2011-03-31"))
    w.start("BWX", "2010-06-01")

    def bump(f, factor, y):
        w.scale(f, factor, FS(y, 3)).scale(f, 1.0 / factor, FS(y, 4)) if y < 2011 else w.scale(f, factor, FS(y, 3))

    bump("XLB", 3.0, 1990)
    bump("XLE", 1.4, 1991)
    bump("XLF", 1.1, 2010)
    for y in range(1991, 2011):
        bump("XLK", 1.01, y)
    bump("XLI", 2.0, 2011)
    r = S.run(w, params(), root)
    assert r.start == D("2010-07-01")
    expect_sleeve(r, "XA14", "day", "2011-03-01", {"XLE": 1 / 3, "XLK": 1 / 3, "XLF": 1 / 3})
    expect_sleeve(r, "XA14", "day", "2011-03-31", {"XLE": 1 / 3, "XLK": 1 / 3, "XLF": 1 / 3})


# FOMC_STD from 2005-11-14 to 2006-01-20, counted on the exchange calendar (R5 XA20 l.363-371):
#   2005-11-15 j=1 | 11-16 announcement k0, 17 k1, 18 k2, 21 k3 | 11-22..11-29 k4..k8 (11-24 closed) |
#   11-30 k9, 12-01 k10, 12-02 k11, 12-05 k12, 12-06 k13 | 12-07 k14 (an UNSCHEDULED row: no restart) .. 12-13 k18 |
#   12-14 k19, 15 k20, 16 k21, 19 k22, 20 k23 | 12-21..12-28 k24..k28 (12-26 closed) |
#   12-29 k29, 12-30 k30, 2006-01-03 k31 (01-02 closed), 01-04 k32, 01-05 k33 | 01-06 k34, 01-09 k35 |
#   01-10 k36 and j=1 | 01-11 announcement k0, 12 k1, 13 k2, 17 k3 (01-16 closed) | 01-18 k4 ...
XA20_STD = ["2005-11-15", "2005-11-16", "2005-11-17", "2005-11-18", "2005-11-21",
            "2005-11-30", "2005-12-01", "2005-12-02", "2005-12-05", "2005-12-06",
            "2005-12-14", "2005-12-15", "2005-12-16", "2005-12-19", "2005-12-20",
            "2005-12-29", "2005-12-30", "2006-01-03", "2006-01-04", "2006-01-05",
            "2006-01-10", "2006-01-11", "2006-01-12", "2006-01-13", "2006-01-17"]


def plain_cycle(span: pd.DatetimeIndex, announcements) -> list[str]:
    """R5 XA20 l.365-370 as plain code, counted on the whole exchange calendar."""
    full = cal.sessions("1990-01-02", span[-1] + pd.Timedelta(days=120))
    ann = np.sort(full.get_indexer(pd.DatetimeIndex(announcements)))
    out = []
    for s in span:
        i = full.get_loc(s)
        past, coming = ann[ann <= i], ann[ann > i]
        k = i - past[-1] if len(past) else None
        j = coming[0] - i if len(coming) else None
        if j == 1 or (k is not None and (k <= 3 or 9 <= k <= 13 or 19 <= k <= 23 or 29 <= k <= 33)):
            out.append(str(s.date()))
    return out


def test_R5_XA20_even_weeks_of_the_cycle_on_a_synthetic_calendar(root):
    # R5 XA20 l.363-371 with R3 l.287-289: a held session carries SPY in night[s] and day[s]; scheduled rows only.
    r = S.run(std_world(), params(), root)
    span = S.sessions("2005-11-14", "2006-01-20")
    assert plain_cycle(span, FOMC_STD) == XA20_STD
    for s in span:
        want = {"SPY": 1.0} if str(s.date()) in XA20_STD else {}
        expect_sleeve(r, "XA20", "night", s, want)
        expect_sleeve(r, "XA20", "day", s, want)
    expect_sleeve(r, "XA20", "day", "2005-11-14", {})


def test_R5_XA20_counts_on_the_whole_calendar_from_an_announcement_before_the_panel(root):
    # R5 XA20 l.365 ("Counts run on the whole XNYS calendar") and Choice 13 (H023's coded rule). Every file starts
    # on 2000-01-03, so P0 is the panel's first session and the calendar sleeves are live from it (l.258). The
    # announcement of 1999-12-21 is before the panel: 2000-01-04 is k9 and held. Hand count: 12-22 k1, 12-23 k2,
    # 12-27 k3 (12-24 closed), 12-28..12-31 k4..k7, 01-03 k8, 01-04..01-10 k9..k13, 01-11..01-18 k14..k18 (01-17
    # closed), 01-19..01-25 k19..k23, 01-26..01-31 k24..k27, 02-01 j=1, 02-02 announcement, 02-03, 02-04, 02-07 k1-3.
    w = World("2000-01-03", "2005-12-30", fomc=["1999-12-21", "2000-02-02", "2000-03-22"])
    r = S.run(w, params(), root)
    want = ["2000-01-04", "2000-01-05", "2000-01-06", "2000-01-07", "2000-01-10",
            "2000-01-19", "2000-01-20", "2000-01-21", "2000-01-24", "2000-01-25",
            "2000-02-01", "2000-02-02", "2000-02-03", "2000-02-04", "2000-02-07"]
    span = S.sessions("2000-01-03", "2000-02-08")
    assert plain_cycle(span, w.fomc) == want
    for s in span:
        expect_sleeve(r, "XA20", "day", s, {"SPY": 1.0} if str(s.date()) in want else {})


def test_R5_XA23_rate_strictly_below_the_mean_of_the_twelve_previous_month_ends(root):
    # R5 XA23 l.373-374, Choice 14: SPY for m+1 if rf(ME(m)) < mean(rf at ME(m-1) .. ME(m-12)), strictly; an equal
    # value means T-bills. Month values of ^IRX are exact binary fractions (6.25 -> 0.0625, 25 -> 0.25), so every
    # mean is exact: 6.25 through December 2005, 25.0 in January 2006, 6.25 after.
    #   ME 2005-12-30: 0.0625 vs mean 0.0625: equal          -> T-bills
    #   ME 2006-01-31: 0.25 above                             -> T-bills
    #   ME 2006-02-28 .. ME 2007-01-31: the twelve include January 2006: mean 0.078125 > 0.0625 -> SPY
    #     (at ME 2007-01-31 it is ME(m-12) itself: eleven month-ends, or a window that includes ME(m), would miss it)
    #   ME 2007-02-28: the twelve are all 0.0625: equal      -> T-bills (ME(m-13) is not in the mean)
    w = std_world()
    w.level("^IRX", 6.25, "2000-01-03").monthly_levels("^IRX", {(2006, 1): 25.0})
    r = S.run(w, params(), root)
    for me, on in [("2005-12-30", False), ("2006-01-31", False), ("2006-02-28", True), ("2006-07-31", True),
                   ("2007-01-31", True), ("2007-02-28", False)]:
        expect_holding(r, "XA23", me, {"SPY": 1.0} if on else {})


# ============================================================================================ R7 band and cap
def test_R7_the_cards_worked_example(root):
    # R7 l.422-425 on the card-table world. QQQ is held by XA01 alone (its share s = 10.413%) except in December
    # 2007, when XA02 adds s/16 after QQQ's November jump. XA01's N grows 11 -> 12 -> 13 -> 14 -> 15 (DBA, FXY, UUP,
    # HYG) and to 16 (BWX), then drops QQQ (R2 table). Worked by the band (|T - H| >= 0.25% trades, else H stays):
    #   day[2007-11-01] T = s/11 = 0.947%: bought (S*)
    #   day[2007-12-03] T = s/11 + s/16: bought up;  day[2008-01-02] T = s/11: sold down
    #   day[2008-02-01] s/12, day[2008-03-03] s/13, day[2008-04-01] s/14: within 0.25% of s/11: H stays at s/11
    #   day[2008-05-01] s/15 = 0.694%: 0.252% from s/11: H = s/15
    #   day[2008-11-03] s/16 = 0.651%: "The change (0.043%) is under the band, so the fund stays at 0.694%"
    #   day[2008-12-01] T = 0: "The change (0.694%) is over the band, so the fund is sold to 0."
    r = S.run(card_table_world(), params(), root)
    s = SH["XA01"]
    for day, t, h in [("2007-11-01", s / 11, s / 11), ("2007-12-03", s / 11 + SH["XA02"] / 16, s / 11 + SH["XA02"] / 16),
                      ("2008-01-02", s / 11, s / 11), ("2008-02-01", s / 12, s / 11), ("2008-03-03", s / 13, s / 11),
                      ("2008-04-01", s / 14, s / 11), ("2008-05-01", s / 15, s / 15), ("2008-10-31", s / 15, s / 15),
                      ("2008-11-03", s / 16, s / 15), ("2008-11-28", s / 16, s / 15), ("2008-12-01", 0.0, 0.0)]:
        assert value(r.targets, "day", day, "QQQ") == pytest.approx(t, abs=1e-13), ("target", day)
        assert value(r.weights, "day", day, "QQQ") == pytest.approx(h, abs=1e-13), ("held", day)
    assert abs(s / 15 - 0.00694) < 5e-6 and abs(s / 16 - 0.00651) < 5e-6
    # a carried weight sits there night after night until a change reaches the band (l.412-414)
    hq = frame_of(r.weights, "night")["QQQ"].loc[D("2008-02-04"):D("2008-05-01")]
    assert np.allclose(hq.to_numpy(float), s / 11, atol=1e-13, rtol=0)


@pytest.mark.parametrize("nudge", ["at the band", "just above the change"])
def test_R7_band_at_exactly_the_band_trades_and_just_under_it_holds(root, nudge):
    # R7 l.407-408: "If |T_f(g) - H_f(g-)| >= 0.0025 ... H_f(g) = T_f(g). Otherwise H_f(g) = H_f(g-)." No real target
    # change equals 0.0025 exactly in floating point, so the band parameter (params["band"], l.12) is set to the
    # exact change d of QQQ's target at day[2008-02-01] (s/11 -> s/12, read from the class's own targets): with
    # band = d the change trades; with band = d + 1e-9 it does not. (Review, 2026-12-12: the build compares with a
    # float allowance of 1e-12, stack1.EPS, so that a change equal to the band in real numbers trades whatever its
    # last bit; "one float above d" sits inside that allowance and is not a rule the card writes.)
    base = S.run(card_table_world(), params(), root)
    t0 = value(base.targets, "day", "2008-01-31", "QQQ")
    t1 = value(base.targets, "day", "2008-02-01", "QQQ")
    d = abs(t1 - t0)
    assert 0.0005 < d < 0.0025
    band = d if nudge == "at the band" else d + 1e-9
    r = S.run(card_table_world(), {**params(), "band": band}, root)
    assert value(r.targets, "day", "2008-02-01", "QQQ") == t1
    assert value(r.weights, "day", "2008-01-31", "QQQ") == t0            # H(g-) = T(g-): the earlier moves traded
    want = t1 if nudge == "at the band" else t0
    assert value(r.weights, "day", "2008-02-01", "QQQ") == want


def cap_world() -> World:
    """2000-01-03 to 2007-12-31; every fund follows one rising path (0.1% a session: exact ties, every excess return
    positive), BWX from 2005-10-03 (P0; S* = 2005-11-01); ^IRX falls 0.0625 a month from 8.0 (XA23 always in
    SPY); T10Y3M +1 (XA11 in IEF); FOMC_STD. So every sleeve is fully invested whenever XA15 (November-April) and
    XA20 both hold.
    BWX completes its 12 months at ME 2006-10-31: from day[2006-11-01] XA01's N goes 15 -> 16 (each of its other 15
    funds' targets falls by s/15 - s/16 = s/240 = 0.043%, under the band) and XA03's five change (GLD out, BWX in).
    XA20 is out on 2006-11-01 (k25 from 2006-09-27) and in from 2006-11-07 (k29 and j=1 before 2006-11-08)."""
    w = World("2000-01-03", "2007-12-31", fomc=FOMC_STD, unscheduled=UNSCHEDULED_STD)
    n = len(w.sessions)
    G = 100.0 * 1.001 ** np.arange(n)
    for f in S.FUNDS27:
        w.close[f] = G.copy()
    w.start("BWX", "2005-10-03")
    months = pd.period_range("2000-01", "2007-12", freq="M")
    w.monthly_levels("^IRX", {(p.year, p.month): 8.0 - 0.0625 * k for k, p in enumerate(months)})
    return w


def test_R7_carried_weights_stay_while_the_book_is_under_one_and_the_cap_resets_them_all(root):
    # R7 l.407-411. day[2006-11-01]: targets sum to 1 - XA20's share (0.924); fourteen funds (XA01's fifteen but
    # GLD, which XA03 also drops) carry s/240 above target; held sum 0.930 < 1: no cap.
    # night[2006-11-07]: XA20 buys SPY (+7.6%): targets sum to 1; after the band the book would be 1 + 13 x s/240
    # (SPY itself traded): the cap sets EVERY fund held above its target to its target, not just enough of them.
    r = S.run(cap_world(), params(), root)
    s = SH["XA01"]
    carried = ["SPY", "QQQ", "IWM", "EFA", "EEM", "IEF", "TLT", "LQD", "HYG", "USO", "DBA", "UUP", "FXY", "TIP"]
    t_day = frame_of(r.targets, "day").loc[D("2006-11-01")]
    h_day = frame_of(r.weights, "day").loc[D("2006-11-01")]
    assert t_day.sum() == pytest.approx(1.0 - SH["XA20"], abs=1e-12)
    for f in carried:
        assert h_day[f] - t_day[f] == pytest.approx(s / 240.0, abs=1e-13), f
    # BWX: XA01's new 1/16, its XA02 1/16 (held since XA02 took it in at ME 2005-11-30) and XA03's 1/5: bought
    assert value(r.weights, "day", "2006-11-01", "BWX") == pytest.approx(s / 16 + SH["XA02"] / 16 + SH["XA03"] / 5,
                                                                       abs=1e-13)
    assert h_day.sum() == pytest.approx(1.0 - SH["XA20"] + 14 * s / 240.0, abs=1e-12)
    # carried through the following segments (nothing else changes before 2006-11-07)
    h_mid = frame_of(r.weights, "day").loc[D("2006-11-06")]
    for f in carried:
        assert h_mid[f] == pytest.approx(h_day[f], abs=1e-15), f
    t_n = frame_of(r.targets, "night").loc[D("2006-11-07")]
    h_n = frame_of(r.weights, "night").loc[D("2006-11-07")]
    assert t_n.sum() == pytest.approx(1.0, abs=1e-12)
    for f in t_n.index:
        assert h_n[f] == pytest.approx(t_n[f], abs=1e-13), f
    assert h_n.sum() <= 1.0 + 1e-12


# ============================================================================================ neighbour 2
def n2_designed_world() -> World:
    """std_world with ^IRX 6.25 and small independent noise (0.03% a session) on SPY, IEF, SHY and TLT (so XA06's
    and XA13's statistics exist), plus:
      XA04: XLK +20% ON 2006-06-30, XLV +15% on 2006-01-03, XLU +30% ON 2005-12-30, XLE +10% on 2006-03-01,
            XLY +40% on 2005-11-01 (the 6-month window of ME 2006-06-30 is (2005-12-30, 2006-06-30]).
      XA07: IEF +10% on 2005-07-01 and +5% on 2006-07-03; SPY +10% on 2006-01-03 and -14% on 2006-11-01.
      XA22: VIX 10 at the 126 sessions from 252 before ME 2006-06-30, 30 at the 126 just before it, 25 on it;
            20 from 2006-07-03, 50 on 2006-09-28 and no row on 2006-09-29; 21 on 2007-11-30.
      XA25: LQD +0.1% on 2006-03-15, flat in April, -0.5% on 2006-05-15, +2% on 2006-06-15."""
    w = std_world()
    w.level("^IRX", 6.25, "2000-01-03")
    rng = np.random.default_rng(42)
    n = len(w.sessions)
    for f in ("SPY", "IEF", "SHY", "TLT"):
        w.close[f] = 100.0 * np.cumprod(1.0 + rng.normal(0.0, 0.0003, n))
    w.scale("XLK", 1.20, "2006-06-30").scale("XLV", 1.15, "2006-01-03").scale("XLU", 1.30, "2005-12-30")
    w.scale("XLE", 1.10, "2006-03-01").scale("XLY", 1.40, "2005-11-01")
    w.scale("IEF", 1.10, "2005-07-01").scale("IEF", 1.05, "2006-07-03")
    w.scale("SPY", 1.10, "2006-01-03").scale("SPY", 0.86, "2006-11-01")
    pb = w.i("2006-06-30")
    vix = w.series["VIX"]
    vix[pb - 252:pb - 126] = 10.0
    vix[pb - 126:pb] = 30.0
    vix[pb] = 25.0
    w.at("VIX", "2006-09-28", 50.0).gap("VIX", "2006-09-29").at("VIX", "2007-11-30", 21.0)
    w.scale("LQD", 1.001, "2006-03-15").scale("LQD", 0.995, "2006-05-15").scale("LQD", 1.02, "2006-06-15")
    return w


def test_neighbour2_XA04_six_month_sector_momentum(root):
    # XA04 (l.519-520): the nine sector funds, score R(ME(m-6), ME(m)) with no skipped month, 1/3 in each of the
    # three highest. ME 2006-06-30: XLK 20% (on ME(m) itself), XLV 15%, XLE 10%; XLU's jump is in the starting
    # close and XLY's is before the window.
    r = S.run(n2_designed_world(), params("neighbour 2"), root)
    expect_holding(r, "XA04", "2006-06-30", {"XLK": 1 / 3, "XLV": 1 / 3, "XLE": 1 / 3})


def test_neighbour2_XA07_both_excess_returns_must_be_positive(root):
    # XA07 (l.531-532): SPY for m+1 if XR_SPY(ME(m-12), ME(m)) > 0 AND XR_IEF > 0 (excess over ~6.5% of cash).
    #   ME 2006-06-30: SPY +10%, IEF +10%            -> SPY
    #   ME 2006-09-29: SPY +10%, IEF +5% (raw > 0, excess < 0) -> T-bills
    #   ME 2006-12-29: SPY about -5%, IEF +5%         -> T-bills
    r = S.run(n2_designed_world(), params("neighbour 2"), root)
    expect_holding(r, "XA07", "2006-06-30", {"SPY": 1.0})
    expect_holding(r, "XA07", "2006-09-29", {})
    expect_holding(r, "XA07", "2006-12-29", {})


def test_neighbour2_XA22_vix_strictly_above_the_median_of_the_252_sessions_before(root):
    # XA22 (l.552-553) and Choice 22: VIX forward-filled; SPY if VIX(ME(m)) > the median of VIX at the 252 sessions
    # BEFORE ME(m) (ME(m) left out).
    #   ME 2006-06-30: VIX 25; the 252 before: 126 x 10 and 126 x 30, median 20 -> SPY (with ME(m) in the window
    #     the median would be 27.5)
    #   ME 2006-09-29: no row; filled from 2006-09-28 (50)                   -> SPY
    #   ME 2007-10-31: VIX 20 = the median 20                                   -> T-bills
    #   ME 2007-11-30: VIX 21 > 20                                              -> SPY
    r = S.run(n2_designed_world(), params("neighbour 2"), root)
    expect_holding(r, "XA22", "2006-06-30", {"SPY": 1.0})
    expect_holding(r, "XA22", "2006-09-29", {"SPY": 1.0})
    expect_holding(r, "XA22", "2007-10-31", {})
    expect_sleeve(r, "XA22", "day", "2007-12-03", {"SPY": 1.0})


def test_neighbour2_XA25_raw_LQD_return_of_the_last_month(root):
    # XA25 (l.556-557): SPY for m+1 if R_LQD(ME(m-1), ME(m)) > 0: the RAW return, strictly.
    #   March 2006 +0.1% (below a month of 6.25% cash, still positive) -> SPY; April 0 -> T-bills;
    #   May -0.5% -> T-bills; June +2% -> SPY.
    r = S.run(n2_designed_world(), params("neighbour 2"), root)
    expect_holding(r, "XA25", "2006-03-31", {"SPY": 1.0})
    expect_holding(r, "XA25", "2006-04-28", {})
    expect_holding(r, "XA25", "2006-05-31", {})
    expect_holding(r, "XA25", "2006-06-30", {"SPY": 1.0})


def test_neighbour2_XA13_lowest_three_betas_ties_to_the_earlier_ticker(root):
    # XA13 (l.533-537): beta = cov(r_i, r_SPY) / var(r_SPY) over the 252 daily returns ending at ME(m), n-1 both; the
    # three LOWEST at 1/3, the earlier ticker counting as lower in a tie. Each sector's daily return is b x SPY's:
    # XLB 1.2, XLE 0.5, XLF 0.9, XLK 1.3, XLP 0.4, XLU = XLV 0.6 (one shared path: an exact tie), XLY 1.1, and XLI
    # 0.1 before 2005-05-02 but 1.0 after (its 252 returns ending at ME 2006-06-30 are all 1.0).
    # Lowest three: XLP, XLE, XLU (before XLV).
    w = std_world()
    rng = np.random.default_rng(7)
    n = len(w.sessions)
    rs = rng.normal(0.0003, 0.01, n)
    rs[0] = 0.0
    w.close["SPY"] = 100.0 * np.cumprod(1.0 + rs)
    switch = w.i("2005-05-02")
    for f, b in {"XLB": 1.2, "XLE": 0.5, "XLF": 0.9, "XLK": 1.3, "XLP": 0.4, "XLU": 0.6, "XLY": 1.1}.items():
        w.close[f] = 100.0 * np.cumprod(1.0 + b * rs)
    w.close["XLV"] = w.close["XLU"].copy()
    bi = np.where(np.arange(n) < switch, 0.1, 1.0)
    w.close["XLI"] = 100.0 * np.cumprod(1.0 + bi * rs)
    for f in ("IEF", "SHY", "TLT"):
        w.close[f] = 100.0 * np.cumprod(1.0 + rng.normal(0.0, 0.0003, n))
    r = S.run(w, params("neighbour 2"), root)
    expect_holding(r, "XA13", "2006-06-30", {"XLP": 1 / 3, "XLE": 1 / 3, "XLU": 1 / 3})


def test_neighbour2_XA16_volatility_managed_slots(root):
    # XA16 (l.538-544): seven 1/7 slots; RV(m) = (252/n) x sum of r^2 over month m; c(m) = the median of RV over
    # every complete month up to m; slot = min(1, c/RV), 1 if RV = 0; T-bills in a slot whose fund misses a close.
    # Each fund's daily return is +a, -a, +a, ... with a = 1% every month, except June 2006: QQQ a = 2% (RV four
    # times its median: slot 1/4), SPY a = 0.5% (slot 1), and EFA has no row on 2006-06-15 (slot in T-bills).
    w = std_world()
    n = len(w.sessions)
    per = w.sessions.to_period("M")
    for f in ("SPY", "QQQ", "IWM", "EFA", "EEM", "HYG", "LQD"):
        a = np.full(n, 0.01)
        if f == "QQQ":
            a[np.asarray(per == pd.Period("2006-06"))] = 0.02
        if f == "SPY":
            a[np.asarray(per == pd.Period("2006-06"))] = 0.005
        sign = np.where(np.arange(n) % 2 == 0, 1.0, -1.0)
        r = sign * a
        r[0] = 0.0
        w.close[f] = 100.0 * np.cumprod(1.0 + r)
    rng = np.random.default_rng(3)
    for f in ("IEF", "SHY", "TLT"):
        w.close[f] = 100.0 * np.cumprod(1.0 + rng.normal(0.0, 0.0003, n))
    w.gap("EFA", "2006-06-15")
    r = S.run(w, params("neighbour 2"), root)
    want = {"SPY": 1 / 7, "QQQ": 0.25 / 7, "IWM": 1 / 7, "EEM": 1 / 7, "HYG": 1 / 7, "LQD": 1 / 7}
    expect_holding(r, "XA16", "2006-06-30", want, atol=1e-9)


def holiday_world(start: str, end: str) -> World:
    w = World(start, end, fomc=every(D(start) + pd.Timedelta(days=200), 56, end))
    rng = np.random.default_rng(11)
    n = len(w.sessions)
    for f in ("SPY", "IEF", "SHY", "TLT"):
        w.close[f] = 100.0 * np.cumprod(1.0 + rng.normal(0.0002, 0.004, n))
    return w


def test_neighbour2_XA21_pre_holiday_sessions_with_the_sandy_exception(root):
    # XA21 (l.545-551): SPY QQQ IWM DIA a quarter each in night[s] and day[s] of the last session before each NYSE
    # holiday, "a weekday that is not an XNYS session", except the Sandy closures of 2012-10-29 and 2012-10-30.
    # Every file starts on the first day of the world, so P0 is its first session (calendar sleeves: live from P0).
    quarter = {f: 0.25 for f in ("SPY", "QQQ", "IWM", "DIA")}
    r = S.run(holiday_world("2000-01-03", "2005-12-30"), params("neighbour 2"), root)
    for day in ["2001-09-10", "2004-06-10", "2004-07-02", "2003-11-26", "2002-12-24"]:
        # before 9/11's closures, President Reagan's funeral (2004-06-11), Independence Day (observed Monday
        # 2004-07-05), Thanksgiving and Christmas: each is a weekday without a session
        expect_sleeve(r, "XA21", "night", day, quarter)
        expect_sleeve(r, "XA21", "day", day, quarter)
    for day in ["2001-09-07", "2001-09-17", "2004-06-09", "2004-06-14", "2003-11-28"]:
        expect_sleeve(r, "XA21", "day", day, {})
    r2 = S.run(holiday_world("2006-06-01", "2013-03-28"), params("neighbour 2"), root)
    expect_sleeve(r2, "XA21", "day", "2012-10-26", {})                     # Sandy: not a holiday for the rule
    expect_sleeve(r2, "XA21", "night", "2012-10-26", {})
    for day in ["2012-07-03", "2012-11-21", "2012-12-24"]:
        expect_sleeve(r2, "XA21", "day", day, quarter)


# ============================================================================================ neighbour 3
def test_neighbour3_held_weights_change_only_at_the_first_open_of_a_month(root):
    # Neighbour 3 (l.507-513): held weights change only at the opening auction of the first session of each month
    # (day[FS(m)]); the band applies at these rebalances only.
    r = S.run(std_world(), params("neighbour 3"), root)
    seg = S.segments(*r.weights)
    v = seg.to_numpy(dtype=float)
    firsts = set(S.first_sessions(r.sess))
    moved = np.flatnonzero(np.abs(np.diff(v, axis=0)).max(axis=1) > 0) + 1
    bad = [seg.index[i] for i in moved if not (seg.index[i][1] == "day" and seg.index[i][0] in firsts)]
    assert not bad, f"held weights move inside a month: {[(str(a.date()), b) for a, b in bad[:6]]}"


def test_neighbour3_XA15_and_XA20_take_their_state_on_the_first_session(root):
    # Neighbour 3 (l.510-512) and Choice 23. On the flat std_world only the calendar sleeves move:
    #   XA15 "holds from the first open of November to the first open of May": EFA (held only by monthly sleeves
    #     and XA15 here) changes at day[FS(Nov)] and day[FS(May)], never at night[FS(Nov)];
    #   XA20 "holds SPY for the whole month if the month's first session is in an even week": 2005-12-01 is k10 and
    #     2006-01-03 k31 (held), 2006-02-01 k14 (not): SPY gains XA20's share for December and January.
    # Under the baseline the same EFA change happens at night[FS(Nov)] (R3 l.287-289).
    r = S.run(std_world(), params("neighbour 3"), root)
    b = S.run(std_world(), params(), root)
    third = SH["XA15"] / 3

    def h(run, seg, day, f="EFA"):
        return value(run.weights, seg, day, f)

    assert h(r, "night", "2005-11-01") == pytest.approx(h(r, "day", "2005-10-31"), abs=1e-15)
    assert h(r, "day", "2005-11-01") - h(r, "night", "2005-11-01") == pytest.approx(third, abs=1e-13)
    assert h(r, "night", "2006-05-01") == pytest.approx(h(r, "day", "2006-04-28"), abs=1e-15)
    assert h(r, "day", "2006-05-01") - h(r, "night", "2006-05-01") == pytest.approx(-third, abs=1e-13)
    assert h(b, "night", "2005-11-01") - h(b, "day", "2005-10-31") == pytest.approx(third, abs=1e-13)
    assert h(b, "night", "2006-05-01") - h(b, "day", "2006-04-28") == pytest.approx(-third, abs=1e-13)
    spy = frame_of(r.weights, "day")["SPY"]
    assert spy.loc[D("2005-12-01")] - spy.loc[D("2005-11-30")] == pytest.approx(SH["XA20"], abs=1e-13)
    seg = S.segments(*r.weights)["SPY"].to_numpy(float)          # night(t0), day(t0), night(t1), ...
    a, b = 2 * r.sess.get_loc(D("2005-12-01")) + 1, 2 * r.sess.get_loc(D("2006-02-01"))
    assert np.ptp(seg[a:b + 1]) < 1e-15                             # day[2005-12-01] .. night[2006-02-01]
    assert spy.loc[D("2006-02-01")] - spy.loc[D("2006-01-31")] == pytest.approx(-SH["XA20"], abs=1e-13)


# ============================================================================================ random worlds
FOMC_RANDOM = every("2005-11-15", 45, "2008-12-15")
UNSCHEDULED_RANDOM = ["2006-05-17", "2007-08-17"]


def random_world(seed: int, kind: str = "baseline") -> World:
    """2000-01-03 to 2008-12-31, random prices on staggered first dates; P0 = BWX's first row 2005-10-03, so
    D* = 2005-10-31 and S* = 2005-11-01 (every sleeve has its history by then).
    baseline: missing rows here and there (some at month-ends), quarterly dividends on SPY EFA EEM TIP LQD HYG BWX
      (EFA's other cells empty), T10Y3M wandering across zero with missing days, ^IRX between about 0 and 6 with
      some negative prints (floored), VIX wandering.
    n2: no missing rows in the funds XA06, XA13 and XA16 read (n2's rules for gaps in a 252-return window are not
      written); XA16's funds move +-a each session with a the same in most months (2a or a/2 in some), so the median
      of their monthly variances does not depend on how a fund's first part-month is counted; no dividends on them.
    n4: as baseline, but HYG's file starts with BWX's, so P0 is the same with or without the six added funds."""
    rng = np.random.default_rng(seed)
    w = World("2000-01-03", "2008-12-31", fomc=FOMC_RANDOM, unscheduled=UNSCHEDULED_RANDOM)
    n = len(w.sessions)
    per = w.sessions.to_period("M")
    for f in S.FUNDS27:
        r = rng.normal(rng.uniform(-0.0002, 0.0007), rng.uniform(0.004, 0.015), n)
        r[0] = 0.0
        w.close[f] = 100.0 * np.cumprod(1.0 + r)
    xa16 = ["SPY", "QQQ", "IWM", "EFA", "EEM", "HYG", "LQD"]
    if kind == "n2":
        months = pd.period_range("2000-01", "2008-12", freq="M")
        for f in xa16:
            amp = dict(zip(months, rng.choice([1.0, 2.0, 0.5], size=len(months), p=[0.7, 0.2, 0.1])))
            up = dict(zip(months, rng.uniform(0.35, 0.7, size=len(months))))
            a = np.array([0.008 * amp[p] for p in per])
            sign = np.where(rng.random(n) < np.array([up[p] for p in per]), 1.0, -1.0)
            r = sign * a
            r[0] = 0.0
            w.close[f] = 100.0 * np.cumprod(1.0 + r)
    firsts = {"EEM": "2000-03-01", "HYG": "2001-06-01", "TIP": "2002-02-04", "USO": "2004-04-01",
              "DBA": "2004-09-15", "UUP": "2005-01-03", "FXY": "2005-03-15", "BWX": "2005-10-03"}
    if kind == "n4":
        firsts["HYG"] = "2005-10-03"
    for f, day in firsts.items():
        w.start(f, day)
    p0 = w.i("2005-10-03")
    protected = set(range(p0 - 6, p0 + 6))
    no_gaps = {"SHY", "IEF", "TLT", "SPY", "QQQ", "IWM", "EFA", "EEM", "HYG", "LQD", *S.SECTORS} if kind == "n2" else set()
    for f in ["GLD", "HYG", "TIP", "USO", "DBA", "UUP", "FXY", "BWX", "QQQ", "IWM", *S.SECTORS]:
        if f in no_gaps:
            continue
        rate = 0.003 if f in S.SECTORS else 0.01
        for i in np.flatnonzero(rng.random(n) < rate):
            if i not in protected and i > 0:
                w.close[f][i] = np.nan
                w.div[f][i] = np.nan
    if kind != "n2":
        for f, day in [("EFA", "2006-05-31"), ("SPY", "2007-02-28"), ("IEF", "2006-08-31"), ("TLT", "2007-06-29"),
                       ("GLD", "2006-03-31")]:
            w.gap(f, day)
    payers = ["TIP", "BWX"] if kind == "n2" else ["SPY", "EFA", "EEM", "TIP", "LQD", "HYG", "BWX"]
    for f in payers:
        if f == "EFA":
            w.div[f][np.isfinite(w.close[f])] = np.nan
        for y in range(2000, 2009):
            for m in (3, 6, 9, 12):
                day = D(f"{y}-{m:02d}-15")
                day = day if cal.is_session(day) else nxt(day)
                if np.isfinite(w.close[f][w.i(day)]):
                    w.pay(f, day, float(w.close[f][w.i(day) - 1] * rng.uniform(0.002, 0.008)))
    spread = np.cumsum(rng.normal(0.0, 0.06, n)) + 0.6
    spread[np.flatnonzero(rng.random(n) < 0.02)] = np.nan
    w.series["T10Y3M"] = spread
    irx = np.clip(3.0 + np.cumsum(rng.normal(0.0, 0.05, n)), -0.3, 8.0)
    irx[np.flatnonzero(rng.random(n) < 0.01)] = np.nan
    w.series["^IRX"] = irx
    vix = 12.0 + np.abs(np.cumsum(rng.normal(0.0, 0.6, n)))
    vix[np.flatnonzero(rng.random(n) < 0.01)] = np.nan
    w.series["VIX"] = vix
    return w


RANDOM_CASES = [("baseline", 11, "baseline"), ("neighbour 1", 11, "baseline"), ("neighbour 3", 11, "baseline"),
                ("baseline", 12, "baseline"), ("neighbour 2", 21, "n2"), ("neighbour 4", 31, "n4")]


@pytest.mark.parametrize("which, seed, kind", RANDOM_CASES, ids=[f"{a}-{b}" for a, b, _ in RANDOM_CASES])
def test_R2_to_R7_every_output_matches_the_cards_rules_on_a_random_world(root, which, seed, kind):
    # Every sleeve (R3, R5, neighbour 2), the targets from S* on (R7 l.403-405), the held weights (R7 l.406-414) and
    # S* (R2), against the card's rules as plain code, every segment. Neighbour 3's sleeve weights and targets are
    # not compared: the card fixes only what neighbour 3 holds (l.507-513).
    w = random_world(seed, kind)
    r = S.run(w, params(which), root)
    o = S.oracle(w, params(which), r.sess)
    assert o.start == D("2005-11-01")
    n3 = which == "neighbour 3"
    check_against_oracle(r, o, f"{which} (seed {seed})", sleeves=not n3, targets=not n3)
    if which == "neighbour 2":
        # XA06's tilt has the card's shape whenever it is invested: 1/2, 1/3, 1/6 times one scale of at most 1.
        n, _ = r.sleeve("XA06")
        x = np.column_stack([S.column(n, f, len(n)) for f in ("SHY", "IEF", "TLT")])
        live = x.sum(axis=1) > 0
        assert live.any()
        srt = np.sort(x[live], axis=1)
        assert np.allclose(srt[:, 2], 3 * srt[:, 0], rtol=1e-9) and np.allclose(srt[:, 1], 2 * srt[:, 0], rtol=1e-9)
        assert (srt.sum(axis=1) <= 1.0 + 1e-12).all()
    if which == "neighbour 4":
        for f in S.ADDED:
            assert f not in r.symbols
            for pair in (r.weights, r.targets):
                for df in pair:
                    assert f not in df.columns or not df[f].to_numpy(float).any(), f


@pytest.mark.parametrize("which, seed, kind", RANDOM_CASES, ids=[f"{a}-{b}" for a, b, _ in RANDOM_CASES])
def test_R7_long_only_and_never_levered(root, which, seed, kind):
    # R7 l.404-405 and l.410-411: each sleeve long-only and at most fully invested; held weights sum to at most 1;
    # the data-only T10Y3M is never held (R1 l.223).
    r = S.run(random_world(seed, kind), params(which), root)
    check_long_only_unlevered(r.weights, f"{which} held")
    check_long_only_unlevered(r.targets, f"{which} targets")
    for sid, pair in r.sleeves.items():
        check_long_only_unlevered(pair, f"{which} sleeve {sid}", tol=1e-12)
    for pair in (r.weights, r.targets):
        for df in pair:
            assert "T10Y3M" not in df.columns or not df["T10Y3M"].to_numpy(float).any()


# ============================================================================================ no look-ahead
def changed_after(world: World, day, seed: int) -> World:
    """The same world with every price and series changed from `day` on (and a new SPY dividend after it). The
    FOMC calendar is kept: it is published a year ahead (card, "When each input is known")."""
    w = copy.deepcopy(world)
    rng = np.random.default_rng(seed)
    i = w.i(day)
    for f in S.FUNDS27:
        c = w.close[f]
        c[i:] = c[i:] * np.cumprod(1.0 + rng.normal(0.0, 0.03, len(c) - i))
    for name, scale in (("T10Y3M", 1.0), ("^IRX", 2.0), ("VIX", 8.0)):
        a = w.series[name]
        a[i:] = np.where(np.isnan(a[i:]), np.nan, a[i:] + rng.normal(0.0, scale, len(a) - i))
    w.series["VIX"][i:] = np.abs(w.series["VIX"][i:]) + 5.0
    later = w.sessions[i + 10]
    w.pay("SPY", later, float(np.nan_to_num(w.close["SPY"][w.i(later) - 1], nan=100.0) * 0.02))
    return w


@pytest.mark.parametrize("which, seed, kind", [("baseline", 11, "baseline"), ("neighbour 2", 21, "n2")],
                         ids=["baseline", "neighbour 2"])
def test_G0_changing_everything_after_a_month_end_leaves_its_decision_alone(root, which, seed, kind):
    # "When each input is known" (l.451-458) and R3: the decision at ME 2007-03-30 uses data up to that close. Every
    # price and series from 2007-04-02 (= FS(m+1)) on is changed: every sleeve weight, target and held weight up to
    # and including night[FS(m+2)] = night[2007-05-01] must stay the same.
    w1 = random_world(seed, kind)
    w2 = changed_after(w1, "2007-04-02", seed + 1000)
    r1, r2 = S.run(w1, params(which), root), S.run(w2, params(which), root)
    assert r1.start == r2.start
    upto = r1.sess.get_loc(D("2007-05-01"))

    def same(p1, p2, label):
        for seg, a, b in zip(("night", "day"), p1, p2):
            last = upto + 1 if seg == "night" else upto
            a, b = a.iloc[:last], b.iloc[:last]
            assert list(a.columns) == list(b.columns)
            diff = np.abs(a.to_numpy(float) - b.to_numpy(float))
            if diff.max(initial=0.0) > 1e-12:
                t, c = np.unravel_index(int(diff.argmax()), diff.shape)
                raise AssertionError(f"{label} {seg}[{a.index[t].date()}] {a.columns[c]} changed by {diff.max()!r}")

    same(r1.weights, r2.weights, "held weight")
    same(r1.targets, r2.targets, "target")
    for sid in r1.sleeves:
        same(r1.sleeve(sid), r2.sleeve(sid), f"sleeve {sid}")
    # and the change after the decision does matter later (the worlds do differ)
    assert not np.allclose(frame_of(r1.weights, "day").to_numpy(float), frame_of(r2.weights, "day").to_numpy(float))


def test_G0_the_labs_look_ahead_test_passes(root):
    # CLAUDE.md constitution item 3 and the card's G0: qlab/backtest/leak.py scrambles and blanks everything from a
    # session on (and, for a strict strategy, the close before a night) and requires the weights up to it unchanged.
    r = S.run(random_world(12), params(), root)
    with r.ctx():
        res = leak.check(r.strategy, r.panel, n_dates=4, seed=7)
    assert res["ok"], res["failures"]
    assert res["strict"]


# ============================================================================================ R8 costs, R9 runner
def test_R8_cost_model_charges_10bp_on_the_six_added_funds_and_1_5bp_on_the_rest():
    # R8 l.429-439: 1.5 bp per side for the 21 held funds; 10 bp for USO, DBA, UUP, FXY, TIP, BWX; G4 doubles both.
    cm = CostModel()
    for f in S.ADDED:
        assert cm.side_cost(f) == pytest.approx(0.0010, abs=1e-15), f
        assert cm.scaled(2).side_cost(f) == pytest.approx(0.0020, abs=1e-15), f
    for f in S.HELD21:
        assert cm.side_cost(f) == pytest.approx(0.00015, abs=1e-15), f
        assert cm.scaled(2).side_cost(f) == pytest.approx(0.0003, abs=1e-15), f


def test_R8_the_first_position_pays_entry_at_day_S_star_and_no_night(root):
    # R8 l.438 and R2 l.264-265: on S* every position is bought at the opening auction and pays its entry cost
    # there; nothing is charged for night[S*]. On the flat world nothing else trades in the first segments.
    r = S.run(std_world(), params(), root)
    wn, wd = r.weights
    w = r.panel.window(r.start, r.sess[-1])
    res = run_backtest(wn.loc[w.sessions], wd.loc[w.sessions], w, CostModel())
    held = frame_of(r.weights, "day").loc[r.start]
    want = sum(float(v) * CostModel().side_cost(f) for f, v in held.items())
    assert res.cost[0] == 0.0
    assert res.cost[1] == pytest.approx(want, rel=1e-12)
    assert want > 0.0
    assert value(r.weights, "day", r.start, "DBA") > 0                     # an added fund in the first purchase
    assert want > sum(float(v) for v in held.values) * 0.00015             # so it costs more than 1.5 bp on all


def test_R9_the_runner_reads_history_from_the_first_stored_row_and_scores_from_S_star(root):
    # R9 l.443-448 and R2 l.251-253: one panel from the earliest stored row of every series the stack reads (before
    # P0), the signals read it, and the run is scored on S* to the end ("Twins, gates, slices and neighbours are all
    # computed on that window"). Checked through the two public runner functions that run_prelock chains for the
    # baseline and for every neighbour: runner.panel_for, then runner.evaluate (full=False: no counted extras, no
    # ledger). If the build reaches the window another way, this test names the gap for the review.
    # Review, 2026-12-12: the build reaches the window through runner.scored_panel (run_prelock, run_lockbox and
    # refresh_derived call it; panel_for is left as it was for every other card) and runner.neighbour_panel for the
    # neighbours, so the chain checked is scored_panel, then evaluate; and neighbour 4, whose own symbols lack BWX,
    # must still hold from and be scored on the baseline's window (l.266, l.497-505).
    from qlab.research import runner
    w = std_world()
    r = S.run(w, params(), root)
    with r.ctx():
        view, window = runner.scored_panel(r.strategy, ["SPY", "IEF"], "2021-12-31")
        joined = view.joined(window)
        assert joined.sessions[0] == D("2000-01-03"), (
            f"the stack's panel starts on {joined.sessions[0].date()}, not at the first stored row (2000-01-03): the "
            "signals cannot read their history (R2 l.251-253, R9 l.443-444)")
        assert r.strategy.score_start(joined) == D("2005-10-03")
        assert window.sessions[0] == D("2005-10-03")
        ev, res = runner.evaluate(view, window, ["SPY", "IEF"], "shift", CostModel(), full=False)
        n4 = S.make(params("neighbour 4"))
        v4, w4 = runner.neighbour_panel(view, window, n4, ["SPY", "IEF"], "2021-12-31")
        assert w4.sessions[0] == window.sessions[0] and w4.sessions[-1] == window.sessions[-1]
        assert v4.hold_from == view.hold_from == D("2005-10-03")
        e4, _ = runner.evaluate(v4, w4, ["SPY", "IEF"], "shift", CostModel(), full=False)
    assert ev["metrics"]["first"] == "2005-10-03", "the run is not scored from S* (R2 l.261, R9 l.447-448)"
    assert ev["metrics"]["last"] == "2007-12-31"
    assert e4["metrics"]["first"] == "2005-10-03" and e4["metrics"]["last"] == "2007-12-31"


def test_R9_signals_read_only_the_panel_never_the_cache_again(root):
    # R9 l.445-446: "The signals read only this panel, never the cache a second time. That way G0's scramble test
    # scrambles exactly the history the signals use." Once the panel is built, every way into the cache is closed
    # (store.load, the manifest, the cache folder) and a fresh instance must give the same outputs. On the dividend
    # world XA09 needs the dividends, so they have to travel in the panel (main's build_panel carries none).
    from qlab import config
    from qlab.data import store

    r = S.run(dividend_world(), params(), root)
    want_w, want_s = r.weights, r.sleeves

    def closed(*_a, **_k):
        raise AssertionError("the strategy read the data cache after its panel was built (R9 l.445-446)")

    with r.ctx():
        fresh = S.make(params())
        with pytest.MonkeyPatch.context() as mp:
            mp.setattr(store, "load", closed)
            mp.setattr(store, "manifest", closed)
            mp.setattr(store, "_read_manifest", closed)
            mp.setattr(config, "CACHE", root / "no-cache-here")
            got_w = fresh.weights(r.panel)
            got_s = fresh.sleeve_weights(r.panel)
    for seg, a, b in zip(("night", "day"), got_w, want_w):
        S.check_frame(a, b, r.sess, f"held weights with the cache closed, {seg}")
    for seg, a, b in zip(("night", "day"), got_s["XA09"], want_s["XA09"]):
        S.check_frame(a, b, r.sess, f"XA09 with the cache closed, {seg}")
    expect_holding(r, "XA09", "2006-06-30", {"EFA": 1.0})
