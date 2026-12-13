"""The independent build review of card H044 (Stack 3): tests for research/audits/h044-build-review.md. PAPER research.

Each finding of the review has a test here. A defect in the build or in a test is marked
`xfail(strict=True)`: it fails today on the assertion it names, and it reports XPASS (which fails the suite) once
fixed, so whoever fixes it removes the mark. The other tests pin behaviour the review checked and found as the card
says, or pin a behaviour the review reports (the G9 sharpes, the guard reading the file alone).

Data. Every return, mean, Sharpe ratio, p-value or gate verdict below is computed on MADE-UP prices
(tests/synth.random_panel), with a temporary ledger and temporary folders. The stored data is read only for dates, the
presence of opens, closes and the T-bill rate, weights and trade counts derived from weights; those tests skip on a
machine without the files. Two tests read the sr_daily of cards H011 and H034 from their committed reports (other
cards' results, already in research/reports) to size G9's bar by arithmetic; nothing of H044 is priced on real data,
and var/lab.db is never opened.
"""
from __future__ import annotations

import json
import math
import re
import sqlite3
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from scipy import stats as sps

from qlab import cal, config
from qlab.backtest import stats
from qlab.backtest.engine import CostModel, run_backtest
from qlab.data import store
from qlab.data.panel import Panel
from qlab.research import cards, h044_noise, ledger, runner
from qlab.research.runner import PipelineError
from qlab.strategies import incubator
from qlab.strategies.base import Strategy
from qlab.strategies.stack3 import HalloweenFunds

from .synth import random_panel

ROOT = Path(__file__).resolve().parents[1]
CARD_PATH = ROOT / "research" / "hypotheses" / "H044-halloween-five-equity-funds.md"
CARD = cards.parse(CARD_PATH)
F5 = ["SPY", "DIA", "QQQ", "IWM", "EFA"]
FAMILY = "calendar_behavioural"
# each fund's first stored close (data/cache, the dates the card and the build contract name); prices below are made up
FIRST = {"SPY": "1993-01-29", "DIA": "1998-01-20", "QQQ": "1999-03-10", "IWM": "2000-05-26", "EFA": "2001-08-27",
         "EEM": "2003-04-14"}
FAM6 = [0.004, 0.012, -0.006, 0.010, 0.002, 0.008]      # six earlier family trials' sr_daily (made up)
WINDOW = cal.sessions("2001-08-27", "2021-12-31")


def ts(s) -> pd.Timestamp:
    return pd.Timestamp(s)


# ===================================================================================================== made-up markets
_MARKETS: dict = {}


def market(symbols, seed=7, bonus_size=0.0, start="1993-01-04", end="2021-12-31", held=None) -> Panel:
    """Random-walk prices for `symbols` (rf 2%), each fund empty before its stored first date. bonus_size adds that much
    to the day segment of every session in `held`: None for every November to April session, "all" for every session,
    or a mask over the sessions from `start` to `end` (a planted edge, or with a negative size a planted loss)."""
    key = (tuple(sorted(symbols)), seed, bonus_size, start, end,
           held if held is None or isinstance(held, str) else np.asarray(held).tobytes())
    if key not in _MARKETS:
        sess = cal.sessions(start, end)
        bonus = None
        if bonus_size:
            mask = (np.isin(sess.month, [11, 12, 1, 2, 3, 4]) if held is None else
                    np.ones(len(sess), dtype=bool) if isinstance(held, str) and held == "all" else np.asarray(held))
            bonus = pd.Series(np.where(mask, bonus_size, 0.0), index=sess)
        p = random_panel(start, end, symbols=key[0], seed=seed, bonus=bonus, rf=0.02)
        for s in key[0]:
            before = p.sessions < ts(FIRST.get(s, start))
            for frame in p.fields.values():
                frame.loc[before, s] = np.nan
        _MARKETS[key] = p
    return _MARKETS[key].copy()


def add_trials(sharpes, family=FAMILY):
    con = ledger.connect()
    for i, sr in enumerate(sharpes):
        ledger.record_trial(con, hyp_id=f"H9{i:02d}", family=family, kind="baseline", label="made up", strategy="s",
                            params={}, data_until="2021-12-31", data_fingerprint="x", code_sha="x", card_sha="x",
                            metrics={"sr_daily": sr})
    con.close()


@pytest.fixture()
def lab(tmp_path, monkeypatch):
    """A sandbox lab: folders, ledger and research folder in tmp_path; card H044 as committed (a copy); every commit check
    passing; a made-up market behind runner.build_panel (lab.use(...) switches it); the real stored files unreadable;
    fewer twins and bootstrap draws (speed only: no gate reads the bootstraps)."""
    monkeypatch.setattr(config, "ROOT", tmp_path)
    for name in ("VAR", "LOGS", "REPORTS"):
        monkeypatch.setattr(config, name, tmp_path / name.lower())
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "var" / "lab.db")
    monkeypatch.setattr(config, "RESEARCH", tmp_path / "research")
    monkeypatch.setattr(store, "dataset_fingerprint", lambda names: "synthetic")

    def no_real(name, *a, **k):
        raise AssertionError(f"a review test tried to read the stored file of {name}")
    monkeypatch.setattr(store, "load", no_real)
    monkeypatch.setattr(runner, "N_TWINS_SHIFT", 200)
    monkeypatch.setattr(cards, "is_committed", lambda path: True)
    monkeypatch.setattr(cards, "code_sha", lambda: "abc1234")
    real_boot, real_dd = stats.bootstrap_ci, stats.bootstrap_max_drawdown
    monkeypatch.setattr(stats, "bootstrap_ci", lambda x, n_boot=2000, **k: real_boot(x, n_boot=50, **k))
    monkeypatch.setattr(stats, "bootstrap_max_drawdown", lambda x, n_boot=2000, **k: real_dd(x, n_boot=50, **k))
    path = tmp_path / "H044.md"
    path.write_text(CARD_PATH.read_text())
    made = {"H044": cards.Card(path, dict(CARD.meta), CARD.body)}
    monkeypatch.setattr(cards, "find", lambda hyp_id: made[hyp_id])
    reports = tmp_path / "research" / "reports"
    reports.mkdir(parents=True)
    state = SimpleNamespace(tmp=tmp_path, reports=reports, made=made)

    def use(**kw):
        monkeypatch.setattr(runner, "build_panel", lambda symbols, *a, **k: market(symbols, **kw))
    state.use = use
    use()

    def unlock():
        for name in runner.V2_NOISE_REPORTS + (runner.H044_NOISE_REPORT,):
            (reports / f"{name}.json").write_text(json.dumps({"ok": True, "official": True}))
    state.unlock = unlock
    return state


def ledger_rows(tmp):
    con = sqlite3.connect(tmp / "var" / "lab.db")
    try:
        return (con.execute("SELECT hyp_id, kind, family, metrics FROM trials ORDER BY id").fetchall(),
                con.execute("SELECT hyp_id, stage, verdict, gates FROM verdicts ORDER BY id").fetchall())
    finally:
        con.close()


def baseline_x(card, panel_end="2021-12-31"):
    """The baseline's daily excess on the market runner.build_panel gives (made up in every test that calls this)."""
    st, panel = runner.scored_panel(runner.make_strategy(card), list(card.meta["benchmarks"]), panel_end)
    wn, wd = st.weights(panel)
    return run_backtest(wn, wd, panel, CostModel()).daily_excess.to_numpy(), panel


# =====================================================================================================================
# 1. The counted run, end to end, on made-up markets (the real card through run_prelock)
# =====================================================================================================================
def test_the_counted_run_scores_the_cards_setup_on_a_made_up_market(lab):
    """R2, R3, R4, R6 and Amendment 1 through run_prelock -> make_strategy -> scored_panel / neighbour_panel -> evaluate ->
    gates, with the real card: the window, 105 trades, no zeroed weight, G0 strict and passed, the time-shift twins,
    the slices, the four neighbours on their own windows, G9 in calendar_behavioural with 6 + 5 = 11 trials, five
    trials and one v2 verdict row."""
    add_trials(FAM6)
    lab.unlock()
    rep = runner.run_prelock("H044")
    ev, g = rep["evidence"], {x["gate"]: x for x in rep["gates"]}
    assert (rep["data"]["first"], rep["data"]["last"], rep["gates_version"]) == ("2001-08-27", "2021-12-31", "v2")
    assert ev["metrics"]["sessions"] == 5120 and ev["metrics"]["trades"] == 105 and ev["zeroed_weights"] == 0
    assert ev["leak"]["ok"] is True and ev["leak"]["strict"] is True and g["G0"]["passed"] is True
    assert ev["twins"]["kind"] == "same trades, shifted in time" and ev["twins"]["n_twins"] == 200
    assert "twins_shift" not in ev                                     # null: shift is the only twin
    sl = ev["slices"]
    assert (sl["development"]["first"], sl["development"]["last"]) == ("2001-08-27", "2015-12-31")
    assert (sl["validation"]["first"], sl["validation"]["last"]) == ("2016-01-04", "2021-12-31")
    assert (sl["post_publication"]["first"], sl["post_publication"]["last"]) == ("2017-05-01", "2021-12-31")
    assert [n["years"] for n in ev["neighbours"]] == [round(n / 252, 2) for n in (4714, 7285, 5120, 5120)]
    assert [n["trades"] for n in ev["neighbours"]] == [120, 30, 105, 105]
    assert g["G7"]["passed"] is not None and g["G8"]["passed"] is None          # G7 decides; G8 reported only (v2)
    assert ev["dsr"]["n_family"] == 11 and "with 11 trials in the family" in g["G9"]["value"]
    trials, verdicts = ledger_rows(lab.tmp)
    mine = [t for t in trials if t[0] == "H044"]
    assert [t[1] for t in mine] == ["baseline"] + ["neighbour"] * 4 and {t[2] for t in mine} == {FAMILY}
    assert [(v[0], v[1]) for v in verdicts] == [("H044", "pre_lockbox")]
    assert all(x.get("gates_version") == "v2" for x in json.loads(verdicts[0][3]))
    page = (lab.reports / "H044" / "prelock.md").read_text()                  # the report the run writes
    assert "**Gates:** v2" in page and "2001-08-27 to 2021-12-31" in page and "## Neighbouring settings" in page
    assert all(nb["label"] in page for nb in CARD.meta["neighbors"])


def test_the_counted_runs_g9_reads_the_cards_own_five_sharpes(lab):
    """run_prelock records the baseline and the four neighbours before it reads the family, so their five sr_daily
    values enter stats.dsr's spread of trial Sharpes. The noise test's G9 (the build contract's words) reads the earlier
    trials only. Pinned here; SHOULD FIX 2 of the review."""
    add_trials(FAM6)
    lab.unlock()
    before = h044_noise.family_trials(FAMILY)            # what the noise test reads: it runs before the counted run
    assert (before.sharpes, before.trials, before.n_family) == (FAM6, 6, 11)
    rep = runner.run_prelock("H044")
    ev = rep["evidence"]
    own = [ev["metrics"]["sr_daily"]] + [n["sr_daily"] for n in ev["neighbours"]]
    x, _ = baseline_x(lab.made["H044"])
    assert ev["dsr"]["n_family"] == before.n_family == 11                # the count agrees (Amendment 1, item 4)
    assert ev["dsr"]["family"] == pytest.approx(stats.dsr(x, 11, FAM6 + own), abs=1e-12)    # the spread does not
    trials, _ = ledger_rows(lab.tmp)
    assert [json.loads(t[3])["sr_daily"] for t in trials if t[2] == FAMILY] == FAM6 + own


def test_a_result_the_noise_tests_g9_would_pass_fails_the_counted_runs_g9(lab):
    """SHOULD FIX 2 on a made-up market: a planted November-to-April edge gives the baseline a Sharpe ratio of about
    0.95 a year, above the card's stated G9 bar of about 0.72. Read the noise test's way (the six earlier Sharpes),
    its DSR is about 0.996 and G9 passes; read as run_prelock reads it (the card's own five Sharpes in the spread),
    it is about 0.926 and G9 fails."""
    add_trials(FAM6)
    lab.unlock()
    lab.use(seed=7, bonus_size=0.00045)
    rep = runner.run_prelock("H044")
    ev, g9 = rep["evidence"], next(x for x in rep["gates"] if x["gate"] == "G9")
    assert 0.85 < ev["metrics"]["sharpe"] < 1.05
    x, _ = baseline_x(lab.made["H044"])
    assert stats.dsr(x, 11, FAM6) >= 0.99                              # the noise test's G9: passed
    assert ev["dsr"]["family"] < 0.94 and g9["passed"] is False         # the counted run's G9: failed


REAL_FAMILY_REPORTS = [ROOT / "research" / "reports" / h / "prelock.json" for h in ("H011", "H034")]


def _family_from_reports() -> list[float]:
    """The six calendar_behavioural trials' sr_daily (H011's and H034's baselines and neighbours), from their committed
    reports: H034's report says '6 trials in the family'. Other cards' results; nothing of H044."""
    out = []
    for p in REAL_FAMILY_REPORTS:
        ev = json.loads(p.read_text())["evidence"]
        out += [ev["metrics"]["sr_daily"]] + [n["sr_daily"] for n in ev["neighbours"]]
    return out


def _g9_bar(fam_of, T=5120, n=11) -> float:
    """The smallest yearly Sharpe ratio whose DSR reaches 0.95 for normal daily returns (skew 0, kurtosis 3), as
    research/drafts/stack-3/power/g9_hurdle.py computes the card's bar. ARITHMETIC on hypothetical Sharpe values."""
    def dsr(s):
        fam = fam_of(s)
        var = max(1.0 / (T - 1.0), float(np.var(fam, ddof=1)))
        emax = stats.expected_max_sharpe(n, var)
        return float(sps.norm.cdf((s - emax) * math.sqrt(T - 1.0) / math.sqrt(1.0 + 0.5 * s * s)))
    lo, hi = 0.0, 0.5
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if dsr(mid) >= 0.95 else (mid, hi)
    return hi * math.sqrt(252)


@pytest.mark.skipif(not all(p.exists() for p in REAL_FAMILY_REPORTS), reason="no H011/H034 reports on this machine")
def test_g9_bar_with_and_without_the_cards_own_sharpes():
    """SHOULD FIX 2, by arithmetic: with the family's six recorded Sharpes, the bar the noise test reads (and the card
    states) is about 0.73 a year; with the card's own five Sharpes in the spread, as run_prelock reads it, it is about
    1.00 when the five are equal and about 0.82 when the neighbours sit at 80% to 110% of the baseline."""
    fam6 = _family_from_reports()
    assert len(fam6) == 6 and float(np.var(fam6, ddof=1)) < 1.0 / 5119.0     # alone, the spread is under chance's
    assert _g9_bar(lambda s: fam6) == pytest.approx(0.73, abs=0.01)
    assert _g9_bar(lambda s: fam6 + [s] * 5) == pytest.approx(1.00, abs=0.02)
    assert _g9_bar(lambda s: fam6 + [s * k for k in (1.0, 0.8, 0.9, 1.1, 0.85)]) == pytest.approx(0.82, abs=0.02)


# =====================================================================================================================
# 2. The noise test judges G1 to G5 exactly as the counted run does
# =====================================================================================================================
class ReviewChanceRule(Strategy):
    """Chance rule c as a registered strategy, so run_prelock can score it as a card (a test double; `tag` changes
    nothing, so four neighbours can be declared)."""
    name = "h044_review_chance_rule"
    defaults = {"c": 0, "funds": tuple(F5), "tag": 0}

    @property
    def symbols(self):
        return list(self.params["funds"])

    def weights(self, panel):
        return h044_noise.chance_weights(panel, list(self.params["funds"]), self.params["c"])


@pytest.mark.parametrize("c, bonus", [(3, 0.0006), (11, 0.0)])
def test_the_noise_test_reads_g1_to_g5_exactly_as_the_counted_run(lab, monkeypatch, c, bonus):
    """Chance rule c scored by h044_noise.score_rule and by run_prelock (as a card with four neighbours, 200 twins
    each way, seed 3) on the same made-up market: G1 to G5 give the same verdicts and the same value text; G9 counts
    the same 11 trials. Only G9's spread of Sharpes differs (the counted run adds its own five)."""
    add_trials(FAM6)
    lab.unlock()
    if bonus:                                            # plant an edge on the sessions chance rule c holds in the window
        full = cal.sessions("1993-01-04", "2021-12-31")
        held = np.zeros(len(full), dtype=bool)
        held[full >= WINDOW[0]] = h044_noise.chance_weights(Panel(WINDOW, {}, {}), ["X"], c)[1]["X"].to_numpy() > 0
        lab.use(seed=13, bonus_size=bonus, held=held)
    else:
        lab.use(seed=13)
    monkeypatch.setitem(incubator.REGISTRY, ReviewChanceRule.name, ReviewChanceRule)
    p = lab.tmp / "H961.md"
    p.write_text("---\nid: H961\n---\nmade up for the review\n")
    meta = {"id": "H961", "title": "chance rule as a card (made up)", "family": FAMILY, "status": "CARD",
            "novelty": "none", "strategy": ReviewChanceRule.name, "params": {"c": c}, "null": "shift",
            "t_hurdle": 2.0, "gates": "v2", "benchmarks": ["SPY", "EFA"], "post_publication_from": "2017-05-01",
            "neighbors": [{"label": f"tag {i}", "params": {"tag": i}} for i in range(1, 5)]}
    lab.made["H961"] = cards.Card(p, meta, "body")
    rep = runner.run_prelock("H961")
    counted = {x["gate"]: x for x in rep["gates"]}
    st, panel = runner.scored_panel(runner.make_strategy(lab.made["H044"]), ["SPY", "EFA"], config.VALIDATION_END)
    fam = h044_noise.Family(FAMILY, list(FAM6), 6, 6, "made up")
    ctx = h044_noise.Context(F5, panel, ["SPY", "EFA"], CostModel(), 2.0, 200, fam)
    row = h044_noise.score_rule(c, ctx)
    for code in ("G1", "G2", "G3", "G4", "G5"):
        assert row["gates"][code] == (counted[code]["passed"] is True), code
        assert row["gate_values"][code] == counted[code]["value"], code
    assert "with 11 trials in the family" in row["gate_values"]["G9"] and "with 11 trials" in counted["G9"]["value"]
    if bonus:
        assert all(row["gates"][code] for code in ("G1", "G2", "G4"))   # the comparison covers passing gates too


# =====================================================================================================================
# 3. The official file and its ledger row (SHOULD FIX 1)
# =====================================================================================================================
def _official_in_miniature(monkeypatch, n=2, n_twins=20):
    monkeypatch.setattr(h044_noise, "N_RULES", n)
    monkeypatch.setattr(h044_noise, "N_TWINS", n_twins)
    return dict(n=n, n_twins=n_twins, verbose=False)


@pytest.mark.xfail(strict=True, reason="SHOULD FIX 1: h044_noise.run writes noise_test_h044.json (ok true, official "
                                       "true) before it records the ledger verdict row; when the row fails, the file "
                                       "stays and check_h044_noise lets the counted run through")
def test_an_official_run_whose_ledger_row_fails_leaves_nothing_the_guard_accepts(lab, monkeypatch):
    add_trials(FAM6)
    lab.use(seed=5, bonus_size=-0.002, held="all")       # every holding loses: no chance rule passes, so ok is true
    kw = _official_in_miniature(monkeypatch)

    def locked(*a, **k):
        raise sqlite3.OperationalError("database is locked")
    monkeypatch.setattr(h044_noise.ledger, "record_verdict", locked)
    with pytest.raises(sqlite3.OperationalError):
        h044_noise.run(**kw)
    assert ledger_rows(lab.tmp)[1] == []                 # no verdict row was recorded
    with pytest.raises(PipelineError):
        runner.check_h044_noise(lab.made["H044"])        # ... so the counted run must still wait


def test_the_official_file_is_written_before_the_ledger_row(lab, monkeypatch):
    """The order that SHOULD FIX 1 is about, pinned: at the moment record_verdict is called, noise_test_h044.json
    already says ok and official."""
    add_trials(FAM6)
    lab.use(seed=5, bonus_size=-0.002, held="all")
    kw = _official_in_miniature(monkeypatch)
    seen = {}
    real = ledger.record_verdict

    def spy(con, hyp_id, stage, verdict, gates_):
        path = lab.reports / "noise_test_h044.json"
        seen["file"] = json.loads(path.read_text()) if path.exists() else None
        return real(con, hyp_id, stage, verdict, gates_)
    monkeypatch.setattr(h044_noise.ledger, "record_verdict", spy)
    out = h044_noise.run(**kw)
    assert out["official"] is True and out["ok"] is True
    assert seen["file"]["ok"] is True and seen["file"]["official"] is True


def test_the_guard_reads_the_file_alone(lab):
    """NOTE 1: check_h044_noise reads only research/reports/noise_test_h044.json. A file saying ok, with no
    "official" key and no NOISE-H044 row in the ledger, unlocks the counted run (as check_v2_in_force does for its
    three reports, and as the build contract asks)."""
    add_trials(FAM6)
    (lab.reports / "noise_test_h044.json").write_text(json.dumps({"ok": True}))
    runner.check_h044_noise(lab.made["H044"])
    assert ledger_rows(lab.tmp)[1] == []
    # an unrecorded official setting, or a trial setting, never unlocks it
    (lab.reports / "noise_test_h044.json").unlink()
    for name in ("noise_test_h044_unrecorded", "noise_test_h044_n200_t40"):
        (lab.reports / f"{name}.json").write_text(json.dumps({"ok": True, "official": False}))
        with pytest.raises(PipelineError, match="has no result"):
            runner.check_h044_noise(lab.made["H044"])


# =====================================================================================================================
# 4. What the official report holds (SHOULD FIX 3)
# =====================================================================================================================
SHORT_END = "2006-12-29"          # a made-up market of five seasons and a cut one: few unknowns, a fast test


def _recover_card_mean(rows, panel) -> float | None:
    """From chance rules' rows alone (their offsets and the G2 mean in gate_values), the card's own mean by least
    squares: a rule's gross mean is the sum, over its blocks, of the return of its block's six months, and offset 0 in
    every block is the card's rule. Costs come from weights. None when the rows carry no mean."""
    sess, T = panel.sessions, len(panel.sessions)
    nb = int(h044_noise.blocks(sess)[0].max()) + 1
    A, y = [], []
    for r in rows:
        m = re.search(r"mean (-?[0-9.]+)%/yr", str((r.get("gate_values") or {}).get("G2", "")))
        if m is None:
            return None
        wn, wd = h044_noise.chance_weights(panel, F5, r["c"])
        cost = run_backtest(wn, wd, panel, CostModel()).cost.sum() / T * 252
        a = np.zeros(nb * 7)
        a[[b * 7 + o for b, o in enumerate(r["offsets"])]] = 1.0
        A.append(a)
        y.append(float(m.group(1)) / 100 + cost)
    coef, *_ = np.linalg.lstsq(np.array(A), np.array(y), rcond=None)
    wn, wd = HalloweenFunds().weights(panel)
    base_cost = run_backtest(wn, wd, panel, CostModel()).cost.sum() / T * 252
    return float(sum(coef[b * 7] for b in range(nb)) - base_cost)


@pytest.mark.xfail(strict=True, reason="SHOULD FIX 3: each row (and each saved rule file) keeps its gate rows' values "
                                       "(mean, t, p, development and validation means, DSR) beside its offsets; one "
                                       "block in seven of every chance rule is the card's own months, so least "
                                       "squares over the rows recovers the card's own mean before its counted run")
def test_the_noise_report_does_not_reveal_the_cards_own_mean(lab):
    lab.use(seed=21, start="2001-08-27", end=SHORT_END)
    out_dir = lab.tmp / "out"
    out = h044_noise.run(n=60, n_twins=5, record=False, out_dir=out_dir, verbose=False)
    panel = market(F5, seed=21, start="2001-08-27", end=SHORT_END)
    wn, wd = HalloweenFunds().weights(panel)
    true = float(run_backtest(wn, wd, panel, CostModel()).daily_excess.mean() * 252)
    report_rows = json.loads((out_dir / f"{out['name']}.json").read_text())["rows"]
    parts = sorted((out_dir / f"{out['name']}_runs").glob("rule_*.json"))
    part_rows = [json.loads(p.read_text()) for p in parts]
    for rows in (report_rows, part_rows):
        got = _recover_card_mean(rows, panel) if rows else None
        assert got is None or abs(got - true) > 0.002, f"recovered {got:.4%} against {true:.4%}"


def test_the_official_rules_span_the_cards_own_rule_on_the_real_calendar():
    """Calendar only (the exchange calendar, no stored file): on the card's window the 200 official chance rules' block
    offsets span 'offset 0 in every block', the card's own rule, with a small weight (so rounding to 0.01% a year in the
    rows moves the recovered mean by about 0.01% a year). This is why SHOULD FIX 3's made-up demonstration carries over
    to the official report."""
    blk, _ = h044_noise.blocks(WINDOW)
    nb = int(blk.max()) + 1
    assert nb == 21
    A = np.zeros((200, nb * 7))
    for c in range(200):
        for b, o in h044_noise.chance_offsets(WINDOW, c).items():
            A[c, b * 7 + o] = 1.0
    keep = [j for j in range(nb * 7) if not (j // 7 == nb - 1 and j % 7 >= 2)]     # the cut block holds nothing at 2..6
    A, target = A[:, keep], np.isin(np.array(keep) % 7, [0]).astype(float)
    lam = np.linalg.lstsq(A.T, target, rcond=None)[0]
    assert np.allclose(A.T @ lam, target, atol=1e-9) and float(np.linalg.norm(lam)) < 2.0


# =====================================================================================================================
# 5. The builder's resume test compares a wall-clock field (SHOULD FIX 4)
# =====================================================================================================================
class Clock:
    def __init__(self, step):
        self.now, self.step = 1000.0, step

    def time(self):
        self.now += self.step
        return self.now


def _resume_twice(lab, monkeypatch, out_dir):
    lab.use(seed=7)
    add_trials(FAM6)
    clock = Clock(0.25)
    monkeypatch.setattr(h044_noise, "time", SimpleNamespace(time=clock.time))
    first = h044_noise.run(n=3, n_twins=10, out_dir=out_dir, verbose=False)
    (out_dir / "noise_test_h044_n3_t10_runs" / "rule_001.json").unlink()
    clock.step = 0.5                                     # the machine is slower the second time
    second = h044_noise.run(n=3, n_twins=10, out_dir=out_dir, verbose=False)
    return first, second


@pytest.mark.xfail(strict=True, reason="SHOULD FIX 4: tests/test_h044_build.py::test_a_stopped_run_resumes_where_it_"
                                       "stopped_and_never_mixes asserts second['rows'] == first['rows'], but a "
                                       "re-scored rule's row carries its own wall-clock 'seconds' (it failed 3 of 6 "
                                       "runs in the review)")
def test_a_re_scored_rules_row_equals_its_first_scoring(lab, monkeypatch):
    first, second = _resume_twice(lab, monkeypatch, lab.tmp / "out")
    assert second["rows"] == first["rows"]


def test_a_re_scored_rules_row_differs_only_in_seconds(lab, monkeypatch):
    first, second = _resume_twice(lab, monkeypatch, lab.tmp / "out")
    strip = [[{k: v for k, v in r.items() if k != "seconds"} for r in out["rows"]] for out in (first, second)]
    assert strip[0] == strip[1]
    assert [r["seconds"] for r in first["rows"]] == [0.25] * 3 and [r["seconds"] for r in second["rows"]] == [0.25,
                                                                                                             0.5, 0.25]


# =====================================================================================================================
# 6. The twins on this window, and the chance rules' design
# =====================================================================================================================
def test_a_twin_slid_onto_the_first_night_earns_nothing_there():
    """The engine's first night has no return: its X is exactly 0 in every fund (R is zeroed and the first night accrues
    no cash), so a time-shift twin that lands a position there earns nothing and loses nothing."""
    p = market(F5, seed=3).window("2001-08-27", "2003-12-31")
    wn, wd = HalloweenFunds().weights(p)
    res = run_backtest(wn, wd, p, CostModel())
    assert np.all(res.X[0] == 0.0) and res.rf_seg[0] == 0.0
    assert np.isfinite(res.X).all() and (res.X[1:] != 0.0).all()


def test_chance_rules_hold_april_and_may_most_and_october_and_november_least():
    """NOTE 2: offsets 0 to 6 (November to May) make block month k held in min(k + 1, 12 - k, 6) of 7 cases: April and
    May 6/7, November and October 1/7. Over the 200 official rules' 20 full blocks on the card's window (calendar
    only), the shares match within sampling error, and one block in seven is the card's own months."""
    blk, mon = h044_noise.blocks(WINDOW)
    counts, own = np.zeros(12), 0
    for c in range(200):
        wn, _ = h044_noise.chance_weights(Panel(WINDOW, {}, {}), ["X"], c)
        held = wn["X"].to_numpy() > 0
        offs = h044_noise.chance_offsets(WINDOW, c)
        own += sum(offs[b] == 0 for b in range(20))
        for b in range(20):
            for k in range(12):
                counts[k] += held[(blk == b) & (mon == k)].any()
    share = counts / 4000
    want = np.array([min(k + 1, 12 - k, 6) for k in range(12)]) / 7
    assert np.abs(share - want).max() < 0.03
    assert abs(own / 4000 - 1 / 7) < 0.02


def test_g1_cannot_fail_a_chance_rule_on_the_cards_calendar():
    """From weights on the exchange calendar alone: every one of the 200 official chance rules makes 85 to 105 trades
    over 20.32 years (consecutive blocks at offsets 6 then 0 join into one run, and the cut block holds only at offsets
    0 and 1), so G1 never lowers the noise test's pass share for a reason of its own."""
    trades = []
    for c in range(200):
        wn, wd = h044_noise.chance_weights(Panel(WINDOW, {}, {}), F5, c)
        seg = np.empty((2 * len(WINDOW), 5))
        seg[0::2], seg[1::2] = wn.to_numpy(), wd.to_numpy()
        trades.append(int((np.diff((seg > 0).astype(int), axis=0, prepend=0) == 1).sum()))
    assert min(trades) >= 85 and max(trades) <= 105 and round(len(WINDOW) / 252, 2) == 20.32


# =====================================================================================================================
# 7. The stored data: dates, presence of opens, closes and the T-bill rate, weights and trades from weights only
# =====================================================================================================================
STORED = [config.CACHE / "daily" / f"{s.replace('^', '_')}.csv.gz" for s in [*FIRST, "^IRX"]]     # store.load's names
needs_stored = pytest.mark.skipif(not all(f.exists() for f in STORED), reason="no stored fund files (data/cache)")


@pytest.fixture(scope="module")
def stored():
    st, panel = runner.scored_panel(runner.make_strategy(CARD), list(CARD.meta["benchmarks"]), config.VALIDATION_END)
    nbs = []
    for nb in CARD.meta["neighbors"]:
        s2, p2 = runner.neighbour_panel(st, panel, runner.make_strategy(CARD, nb["params"]), ["SPY", "EFA"],
                                        config.VALIDATION_END)
        nbs.append((s2, p2))
    return st, panel, nbs


def _valid_from_presence(p: Panel, funds) -> np.ndarray:
    """(2T, N): where the engine has a segment return, judged from the presence of prices only."""
    o = p.fields["o"][funds].notna().to_numpy()
    c = p.fields["c"][funds].notna().to_numpy()
    prev = np.vstack([np.zeros((1, len(funds)), dtype=bool), c[:-1]])
    out = np.empty((2 * len(p.sessions), len(funds)), dtype=bool)
    out[0::2], out[1::2] = o & prev, o & c
    return out


def _trades(wn, wd) -> int:
    seg = np.empty((2 * len(wn), wn.shape[1]))
    seg[0::2], seg[1::2] = wn.to_numpy(), wd.to_numpy()
    return int((np.diff((seg > 0).astype(int), axis=0, prepend=0) == 1).sum())


@needs_stored
def test_no_time_shift_twin_can_hold_a_fund_without_data(stored):
    """The card's condition for a fair twin: every fund trades over the whole scored window. Every night and day
    segment of all five funds has its prices, except the window's first night, which no fund has (and which earns
    exactly nothing: test_a_twin_slid_onto_the_first_night_earns_nothing_there)."""
    st, panel, _ = stored
    valid = _valid_from_presence(panel, st.symbols)
    assert not valid[0].any() and valid[1:].all()


@needs_stored
def test_the_neighbours_zeroed_weights_and_trades_are_amendment_1s(stored):
    """Amendment 1, item 1, from presence and weights: EEM added zeroes its first night's six weights, SPY only one, the
    others none; their trades are 120, 30, 105 and 105 (SPY only: 1993's rest, 28 seasons and the cut 2021 season)."""
    _, _, nbs = stored
    got = []
    for s2, p2 in nbs:
        wn, wd = s2.weights(p2)
        W = np.empty((2 * len(wn), wn.shape[1]))
        W[0::2], W[1::2] = wn.to_numpy(), wd.to_numpy()
        zeroed = int(((W > 0) & ~_valid_from_presence(p2, s2.symbols)).sum())
        got.append((str(p2.sessions[0].date()), zeroed, _trades(wn, wd)))
    assert got == [("2003-04-14", 6, 120), ("1993-01-29", 1, 30), ("2001-08-27", 0, 105), ("2001-08-27", 0, 105)]


@needs_stored
def test_the_t_bill_rate_is_present_on_every_session_of_every_window(stored):
    _, panel, nbs = stored
    for p in [panel] + [p2 for _, p2 in nbs]:
        assert p.aux["RF"].notna().all(), str(p.sessions[0].date())
