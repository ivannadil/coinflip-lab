"""The independent build review of card H043 (Stack 2): research/audits/h043-build-review.md. PAPER research only.

Made-up data only (builder A's generator, tests/test_stack2_build.make_data, with the real LSStockStack). Nothing here
reads a real price. The sandboxed runs write only to pytest's temporary folders: the ledger and research/ are moved
there first. Each test names the finding it belongs to. A defect that is not fixed yet is marked
xfail(strict=True): it fails today, and it will report XPASS (and fail the suite) once it is fixed, so that the mark
is removed with the fix.
"""
from __future__ import annotations

import copy
import json
import pickle
import sqlite3

import numpy as np
import pandas as pd
import pytest

from qlab import config
from qlab.research import cards, gates, ledger, ls_noise, ls_runner, runner, stock_runner
from qlab.stocks import ls_twins
from qlab.stocks.ls_engine import LSCosts, run_ls
from qlab.strategies import stack2

from .test_stack2_build import make_data, stack

R6 = ("SP06", "SP11", "SP12", "SP19", "SP27", "SE05", "N1", "N2", "N3")
V2_REPORTS = ("noise_test_v2", "noise_test_stocks_v2", "noise_test_stacks_v2", ls_runner.LS_NOISE_REPORT)


# ====================================================================================================== made-up data
@pytest.fixture(scope="module")
def short():
    """2016-01-04 to 2018-03-29, 100 made-up keys: the real stack's window decisions and one month-end point."""
    data = make_data(seed=11)
    st = stack()
    s0 = st.score_start(data)
    dec = st.decisions(data, start=s0)
    d = int(dec["SP19"][3].decide)                      # 2017-04-28, a month-end inside the window
    return data, st, dec, s0, data.D - 1, d


@pytest.fixture(scope="module")
def long_data():
    """2016-01-04 to 2021-12-31 (the card's whole span), 100 made-up keys, so S* is 2017-02-01 and G5's halves exist."""
    return make_data(seed=7, end="2021-12-31", K=100, list_size=90)


def _finite_split(orig):
    """ls_runner._spoil, except that a corrupted split stays finite (1.0 where it would be NaN): what a fix of
    BLOCKER 1 on the corruption side would do."""
    def spoil(a, start, name, mode, rng, gone):
        out = orig(a, start, name, mode, rng, gone)
        return np.where(np.isfinite(out), out, 1.0) if name == "split" else out
    return spoil


# ====================================================================================================== BLOCKER 1: G0
@pytest.mark.xfail(strict=True, reason="BLOCKER 1: ls_runner.corrupt blanks `split` to NaN (blank and thin), and "
                                       "LSData.validate() refuses a non-finite split, so the real stack raises on every "
                                       "blank and thin corruption and G0 records a failure: the counted run fails G0")
def test_g0_blank_and_thin_corruptions_run_on_the_real_stack(short):
    data, st, dec, s0, end, d = short
    res = ls_runner.look_ahead(st, data, dec, s0, end, points=[d], modes=("blank", "thin"))
    assert res["ok"], res["failures"]


def test_g0_scramble_alone_runs_on_the_real_stack(short):
    """The scramble mode keeps every split finite, so it runs (the failure above is the NaN split, not the harness)."""
    data, st, dec, s0, end, d = short
    res = ls_runner.look_ahead(st, data, dec, s0, end, points=[d], modes=("scramble",))
    assert res["ok"], res["failures"]


def test_g0_on_the_real_stack_passes_once_the_corrupted_split_stays_finite(short, monkeypatch):
    """With the split kept finite, G0 passes at month-ends, week-ends and the last session, all three modes: the
    NaN split is the only obstacle found on made-up data."""
    data, st, dec, s0, end, _ = short
    monkeypatch.setattr(ls_runner, "_spoil", _finite_split(ls_runner._spoil))
    pts = sorted({int(x.decide) for s in dec for x in dec[s]})[::9] + [end]
    res = ls_runner.look_ahead(st, data, dec, s0, end, points=pts)
    assert res["ok"], res["failures"]
    assert res["dates_tested"] == len(pts)


def test_g0_on_the_real_stack_still_catches_a_sleeve_that_reads_the_next_session(short, monkeypatch):
    """G0's power on the real class (not a stub): SP19 made to read the session after its decision fails G0."""
    data0, st, _, s0, end, d = short
    data = data0.copy()                                 # a fresh object: no decisions cached from the honest SP19

    def peeking_sp19(dv, dd):
        rows = np.arange(int(dv.month_rows(dd)[0]), min(dd + 2, dv.D))
        sd, n = stack2._sd1(dv.r[rows])
        return np.where((n >= 2) & np.isfinite(sd), -sd, np.nan) + 0.0

    monkeypatch.setattr(stack2, "_sp19_score", peeking_sp19)
    monkeypatch.setattr(ls_runner, "_spoil", _finite_split(ls_runner._spoil))
    dec = st.decisions(data, start=s0)
    res = ls_runner.look_ahead(st, data, dec, s0, end, points=[d], modes=("scramble",))
    assert not res["ok"] and "SP19" in res["failures"][0]


# ====================================================================================================== the counted run, end to end
@pytest.fixture(scope="module")
def counted_run(tmp_path_factory, long_data):
    """ls_runner.run_prelock past its guard with the REAL LSStockStack on made-up data (the builders' runner tests use
    a stub stack; the blind tests stop at the guard). The ledger and research/ are temporary; the card is H043's
    front matter under a made-up id; costs are the half-cent fallback; G0 tests every 25th of its points."""
    tmp = tmp_path_factory.mktemp("h043_review_counted")
    meta = copy.deepcopy(cards.find("H043").meta)
    meta.update({"id": "H951", "title": "made-up run of H043's rules for the build review"})
    card_file = tmp / "H951-review.md"
    card_file.write_text("---\nid: H951\n---\nmade-up card for the H043 build review\n")
    card = cards.Card(card_file, meta, "body")
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(config, "DB_PATH", tmp / "lab.db")
        mp.setattr(config, "RESEARCH", tmp / "research")
        con = ledger.connect()
        ledger.record_trial(con, hyp_id="H001", family="forecast_combination", kind="baseline", label="baseline",
                            strategy="earlier", params={}, data_until="2021-12-31", data_fingerprint="-",
                            code_sha="-", card_sha="-", metrics={"sr_daily": 0.01})
        con.close()
        reports = tmp / "research" / "reports"
        reports.mkdir(parents=True, exist_ok=True)
        for name in V2_REPORTS:
            (reports / f"{name}.json").write_text(json.dumps({"ok": True, "official": True, "n": 200}))
        mp.setattr(cards, "find", lambda hyp_id: card)
        mp.setattr(cards, "is_committed", lambda path: True)
        mp.setattr(cards, "code_sha", lambda: "abc1234")
        mp.setattr(stock_runner, "git_status_tracked", lambda: "")
        mp.setattr(ls_runner, "load_data", lambda end=ls_runner.END: long_data)
        mp.setattr(ls_runner, "ls_costs", lambda snapshot: LSCosts())
        mp.setattr(ls_runner, "data_fingerprint", lambda d, spreads: "synthetic")
        real_points = ls_runner.g0_points
        mp.setattr(ls_runner, "g0_points",
                   lambda decisions, sessions, start, end, **kw: real_points(decisions, sessions, start, end, **kw)[::25])
        report = ls_runner.run_prelock("H951")
    db = sqlite3.connect(tmp / "lab.db")
    try:
        trials = db.execute("SELECT kind, label FROM trials WHERE hyp_id='H951' ORDER BY id").fetchall()
        verdicts = db.execute("SELECT stage, verdict FROM verdicts WHERE hyp_id='H951'").fetchall()
    finally:
        db.close()
    return report, trials, verdicts, tmp


def test_the_counted_run_completes_end_to_end_with_the_real_stack(counted_run):
    report, trials, verdicts, tmp = counted_run
    assert [g["gate"] for g in report["gates"]] == list(gates.STOCK_GATES)
    assert report["gates_version"] == "v2" and report["engine"] == "stocks_ls"
    assert trials == [("baseline", "baseline")] + [("neighbour", nb["label"]) for nb in report["evidence"]["neighbours"]]
    assert len(report["evidence"]["neighbours"]) == 4
    assert verdicts == [("pre_lockbox", report["verdict"])]
    assert report["evidence"]["twins"]["n_twins"] == 200 and report["twin_seed"] == [43, 0]
    assert report["window"] == {"start": "2017-02-01", "end": "2021-12-31", "sessions": 1239}
    assert [h for h in report["halves"]] == [["2017-02-01", "2019-12-31"], ["2020-01-01", "2021-12-31"]]
    assert [r["sleeve"] for r in report["evidence"]["standalone"]] == list(R6)
    assert not [r for r in report["evidence"]["standalone"] if "error" in r]
    for name in ("prelock.json", "prelock.md", "prelock_daily.csv"):
        assert (tmp / "research" / "reports" / "H951" / name).exists()


@pytest.mark.xfail(strict=True, reason="BLOCKER 1, through the counted runner: G0 fails on an honest stack (the "
                                       "corrupted split is NaN and LSData.validate() refuses it)")
def test_the_counted_runs_g0_passes_on_the_honest_real_stack(counted_run):
    report = counted_run[0]
    leak = report["evidence"]["leak"]
    assert leak["ok"], leak["failures"][:2]


# ====================================================================================================== the noise test
def test_the_noise_test_runs_end_to_end_with_the_real_stack(tmp_path, monkeypatch, long_data):
    """ls_noise.run with the REAL stack on made-up data (two chance stacks, a trial setting): it runs, writes only
    under its own name and never touches the ledger."""
    monkeypatch.setattr(config, "RESEARCH", tmp_path / "research")
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "lab.db")
    monkeypatch.setattr(cards, "code_sha", lambda: "abc1234")
    monkeypatch.setattr(ls_runner, "load_data", lambda end=ls_runner.END: long_data)
    monkeypatch.setattr(ls_runner, "ls_costs", lambda snapshot: LSCosts())
    monkeypatch.setattr(ls_runner, "data_fingerprint", lambda d, spreads: "synthetic")
    out = ls_noise.run(n=2, out_dir=tmp_path / "out", record=False, verbose=False)
    assert out["official"] is False and out["name"] == "noise_test_ls_stacks_v2_n2"
    assert [r["i"] for r in out["rows"]] == [0, 1] and all(r["n_twins"] == 200 for r in out["rows"])
    assert out["window"] == {"first": "2017-02-01", "last": "2021-12-31", "sessions": 1239}
    assert not (tmp_path / "lab.db").exists()


def test_the_noise_test_reads_g1_to_g5_exactly_as_the_counted_run(long_data):
    """The same result through the noise test's evidence (quick_evidence, n_trades) and through the counted run's
    (summarize, slice_metrics): G1 to G5 get the same values and verdicts, and the trade counts by sign agree."""
    st = stack()
    s0 = st.score_start(long_data)
    end = long_data.D - 1
    first = str(pd.Timestamp(long_data.sessions[s0]).date())
    assert first == "2017-02-01"
    dec = st.decisions(long_data, start=s0)
    nw, dw = st.held_weights(long_data, dec, start=s0)
    res = run_ls(nw, dw, long_data, LSCosts(), s0, end)
    stress = run_ls(nw, dw, long_data, LSCosts().scaled(gates.COST_STRESS), s0, end)
    twins = {"p_value": 0.5, "kind": "made up", "dropped_spells_total": 0}
    noise_ev = ls_noise.evidence(res, stress, twins, first)
    m = ls_runner.metrics(res)
    (a1, b1), (a2, b2) = gates.stock_halves(first)
    counted_ev = {"first_scoreable": first, "metrics": m, "twins": twins,
                  "cost_stress": {"mean_excess_annual": float(stress.daily_excess.mean() * config.TRADING_DAYS)},
                  "leak": {"ok": True, "dates_tested": 1, "failures": []},
                  "slices": {"first_half": stock_runner.slice_metrics(res, a1, b1, nominal=True),
                             "second_half": stock_runner.slice_metrics(res, a2, b2, nominal=True),
                             "post_publication": None},
                  "neighbours": [], "alpha": noise_ev["alpha"], "dsr": noise_ev["dsr"]}
    gn = {g["gate"]: g for g in gates.pre_lockbox_stocks(noise_ev, 3.0, gates_version="v2")}
    gc = {g["gate"]: g for g in gates.pre_lockbox_stocks(counted_ev, 3.0, gates_version="v2")}
    for code in ("G1", "G2", "G3", "G4", "G5"):
        assert (gn[code]["passed"], gn[code]["value"]) == (gc[code]["passed"], gc[code]["value"]), code
    assert res.n_trades == len(res.trades) == m["trades"] > 0


# ====================================================================================================== the twins
def _card_twin(decisions: dict, names: list, rng) -> tuple[dict, int]:
    """The card's twin section read independently, as plain loops: spells (maximal runs per sleeve and side), drawn
    by start decision, R6's sleeve order, long before short, the real key by name; eligible = in the choice set at
    every decision of the spell and not held by the twin's same sleeve from i0-1 to i0+L; fallback to the choice set
    at i0 (keeping the no-merge rule); else dropped, with no draw."""
    spells = []
    for s in [x for x in R6 if x in decisions]:
        decs = decisions[s]
        for side_i, side in enumerate(("long", "short")):
            members = [set(int(k) for k in getattr(dec, side)) for dec in decs]
            for i, mem in enumerate(members):
                for k in mem:
                    if i > 0 and k in members[i - 1]:
                        continue
                    n = 1
                    while i + n < len(members) and k in members[i + n]:
                        n += 1
                    spells.append((int(decs[i].decide), R6.index(s), side_i, names[k], s, side, i, n))
    spells.sort(key=lambda x: x[:4])
    by_name = sorted(range(len(names)), key=lambda k: names[k])
    choice = {s: [set(int(k) for k in dec.choice) for dec in decisions[s]] for s in decisions}
    held = {s: {} for s in decisions}
    legs = {s: [{"long": [], "short": []} for _ in decisions[s]] for s in decisions}
    dropped = 0
    for *_, s, side, i0, n in spells:
        near = set(range(i0 - 1, i0 + n + 1))

        def free(a):
            return not (held[s].get(a, set()) & near)

        eligible = [a for a in by_name if all(a in choice[s][p] for p in range(i0, i0 + n)) and free(a)]
        if not eligible:
            eligible = [a for a in by_name if a in choice[s][i0] and free(a)]
        if not eligible:
            dropped += 1
            continue
        a = eligible[int(rng.integers(len(eligible)))]
        held[s].setdefault(a, set()).update(range(i0, i0 + n))
        for p in range(i0, i0 + n):
            legs[s][p][side].append(a)
    return legs, dropped


@pytest.mark.parametrize("seed", [[43, 0, 0], [43, 0, 199], [43, 1, 7], [43, 2, 3, 5]])
def test_twin_draws_match_an_independent_reading_of_the_card(short, seed):
    data, st, dec, s0, end, _ = short
    want, dropped = _card_twin(dec, [str(k) for k in data.keys], np.random.default_rng(seed))
    got = ls_twins.twin_decisions(dec, data, np.random.default_rng(seed), s0, end)
    assert got.dropped == dropped
    for s in dec:
        for p, (real, twin) in enumerate(zip(dec[s], got[s])):
            if real.cash:
                assert twin.cash and not len(twin.long) and not len(twin.short)
                continue
            assert sorted(twin.long.tolist()) == sorted(want[s][p]["long"]), (s, p)
            assert sorted(twin.short.tolist()) == sorted(want[s][p]["short"]), (s, p)
            assert len(twin.long) == len(real.long) and len(twin.short) == len(real.short)


# ====================================================================================================== NOTES
@pytest.mark.xfail(strict=True, reason="NOTE 4: once the stack has derived its cache, LSData holds a weakref and "
                                       "cannot be pickled, so ls_noise.run(workers > 1) cannot send its Context to the "
                                       "worker processes (the CLI always uses one worker)")
def test_the_noise_tests_context_pickles_for_worker_processes(short):
    data, st, dec, s0, end, _ = short
    ctx = ls_noise.Context(st, data, dec, ls_twins.plan(dec, data, s0, end), s0, end, "2017-02-01", LSCosts(), 3.0,
                           200, "abc1234", "synthetic")
    pickle.loads(pickle.dumps(ctx))


class _Reached(Exception):
    """refresh_derived went past the point where a long-short card should have been refused."""


@pytest.mark.xfail(strict=True, reason="NOTE 5: runner.refresh_derived refuses `engine: stocks` cards but not "
                                       "`stocks_ls`; it goes on to build a fund strategy and panel for H043")
def test_refresh_derived_refuses_a_long_short_card_before_it_builds_anything(tmp_path, monkeypatch):
    path = tmp_path / "T043.md"
    path.write_text("---\nid: T043\n---\nbody\n")
    card = cards.Card(path, {"id": "T043", "title": "toy", "family": "forecast_combination", "status": "CARD",
                             "novelty": "none", "strategy": "ls_stock_stack", "params": {}, "null": "custom",
                             "t_hurdle": 3.0, "engine": "stocks_ls"}, "body")
    monkeypatch.setattr(cards, "find", lambda hyp_id: card)
    monkeypatch.setattr(runner, "_read_report", lambda hyp_id, stage: {"card_sha": card.sha(), "evidence": {}})

    def reached(*a, **k):
        raise _Reached()

    monkeypatch.setattr(runner, "make_strategy", reached)
    monkeypatch.setattr(runner, "scored_panel", reached)
    with pytest.raises(runner.PipelineError):
        runner.refresh_derived("T043", "a note")
