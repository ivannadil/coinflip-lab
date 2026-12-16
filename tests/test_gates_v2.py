"""Gates v2 (2026-12-12; research/drafts/stack-1/RULES-V2.md, the owner's yes in APPROVED.md beside it), on made-up
inputs only. Paper research only: no real price is read, and every ledger, report folder and market here is temporary
or made up.

Covered: G2 under v2 (a positive mean passes whatever its t; a mean that is not positive fails); G8 under v2 (shown,
passed None, never deciding a verdict, also when a stock card's alpha input is missing); every other gate the same
dict under both sets; v1 byte for byte what the gate functions gave before gates v2 (gates.py at PRE_V2, read with
`git show`); the card field (absent means v1, "v2" is accepted, anything else is refused when the card is read and
when it is run; no card written before v2 is judged by v2); the fund and the stock runner passing the card's gate set
to the gates, the report, its page and the ledger's verdict row; the noise tests' gate selection under v2 (G1 to G5
counted, G8 shown and not counted), their v2 file names and ledger row, v1's files untouched; the command line.
"""
from __future__ import annotations

import copy
import functools
import json
import sqlite3
import subprocess
from pathlib import Path

import numpy as np
import pytest

from qlab import cli, config
from qlab.research import cards, gates, ledger, runner, stock_noise, stock_runner
from tests import _stock_gates_reference as ref
from tests.synth import random_panel
from tests.test_stock_gates_build import _random_ev, by_code, fund_shaped, good_ev
from tests.test_stock_noise import approve, db, noise_lab  # noqa: F401  (noise_lab: the fixture)
from tests.test_stock_runner import rows, sandbox, stock_meta  # noqa: F401  (sandbox: the fixture)

ROOT = Path(__file__).resolve().parents[1]
PRE_V2 = "c138bac46e3dcbc0e4f5ed5fedde19d6ad3fd4f5"      # main when gates v2 was built: the code before it
REAL_STOCK_GATES = gates.pre_lockbox_stocks
READ = ("G1", "G2", "G3", "G4", "G5", "G8")
COUNTED_V2 = ["G1", "G2", "G3", "G4", "G5"]
OTHERS = ("G0", "G1", "G3", "G4", "G5", "G6", "G7", "G9")       # every gate but G2 and G8
V2_NEED = "mean > 0 (v2: no t-hurdle)"
V2_NOTE = "v2: reported, not a gate"


def fund_ev(**metrics) -> dict:
    """A fund-shaped ev on which every v1 gate (G0 to G9) passes at a t hurdle of 2.0, with `metrics` replaced."""
    ev = fund_shaped(good_ev())
    ev["metrics"].update({"years": 12.0, **metrics})
    return ev


def same(a, b) -> bool:
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


@functools.lru_cache(maxsize=None)
def _source_before_v2() -> str | None:
    out = subprocess.run(["git", "-C", str(ROOT), "show", f"{PRE_V2}:qlab/research/gates.py"], capture_output=True,
                         text=True)
    return out.stdout if out.returncode == 0 else None


def before_v2():
    """qlab/research/gates.py as it was before gates v2, as a module (never the module under test)."""
    src = _source_before_v2()
    if src is None:
        pytest.skip(f"cannot read gates.py at {PRE_V2[:7]} (no git history here)")
    return ref.module_from_source(src, "gates_before_v2")


# ====================================================================================================== G2 and G8
@pytest.mark.parametrize("t", [3.5, 2.6, 0.4, 0.0, -1.2, float("nan")])
def test_v2_g2_passes_a_positive_mean_whatever_its_t(t):
    ev = fund_ev(mean_excess_annual=0.012, t_hac=t)
    v1, v2 = by_code(gates.pre_lockbox(ev, 3.0)), by_code(gates.pre_lockbox_funds(ev, 3.0, gates_version="v2"))
    assert v2["G2"]["passed"] is True
    assert v1["G2"]["passed"] is bool(t >= 3.0)
    assert v2["G2"]["name"] == "Positive after costs" and v2["G2"]["need"] == V2_NEED
    assert v2["G2"]["value"] == v1["G2"]["value"] and "t = " in v2["G2"]["value"]      # the t is still shown
    assert v2["G2"]["note"] == v1["G2"]["note"] == ""


@pytest.mark.parametrize("mean", [-0.03, -1e-9, 0.0, float("nan")])
def test_v2_g2_fails_a_mean_that_is_not_positive_however_high_its_t(mean):
    assert by_code(gates.pre_lockbox_funds(fund_ev(mean_excess_annual=mean, t_hac=6.0), 2.0,
                                           gates_version="v2"))["G2"]["passed"] is False
    ev = good_ev()
    ev["metrics"].update(mean_excess_annual=mean, t_hac=6.0)
    assert by_code(gates.pre_lockbox_stocks(ev, 2.0, gates_version="v2"))["G2"]["passed"] is False


def test_v2_g2_on_a_stock_card_decides_the_verdict_without_a_t_hurdle():
    ev = good_ev()
    ev["metrics"].update(mean_excess_annual=0.02, t_hac=0.7)
    v1, v2 = gates.pre_lockbox_stocks(ev, 3.0), gates.pre_lockbox_stocks(ev, 3.0, gates_version="v2")
    assert gates.verdict_pre_lockbox(v1) == ("REJECTED", ["G2"])
    assert gates.verdict_pre_lockbox(v2) == ("PASSED_GATES_PENDING_FDR", [])
    g2 = by_code(v2)["G2"]
    assert (g2["passed"], g2["name"], g2["need"], g2["value"]) == (True, "Positive after costs", V2_NEED,
                                                                    by_code(v1)["G2"]["value"])


@pytest.mark.parametrize("alpha_t", [-0.64, 1.99, 2.3, float("nan")])
def test_v2_g8_is_shown_and_never_decides_a_verdict(alpha_t):
    fund = fund_ev()
    fund["alpha"]["alpha_t"] = alpha_t
    stock = good_ev()
    stock["alpha"]["alpha_t"] = alpha_t
    for v1, v2 in ((gates.pre_lockbox(fund, 2.0), gates.pre_lockbox_funds(fund, 2.0, gates_version="v2")),
                   (gates.pre_lockbox_stocks(stock, 2.0), gates.pre_lockbox_stocks(stock, 2.0, gates_version="v2"))):
        g8_1, g8_2 = by_code(v1)["G8"], by_code(v2)["G8"]
        assert g8_2["passed"] is None and g8_2["note"] == V2_NOTE
        assert (g8_2["name"], g8_2["value"], g8_2["need"]) == (g8_1["name"], g8_1["value"], g8_1["need"])
        assert g8_1["passed"] is bool(alpha_t >= 2.0)
        assert gates.verdict_pre_lockbox(v2) == ("PASSED_GATES_PENDING_FDR", [])
        assert gates.verdict_pre_lockbox(v1) == (("PASSED_GATES_PENDING_FDR", []) if g8_1["passed"] else
                                                 ("REJECTED", ["G8"]))


@pytest.mark.parametrize("damage", [lambda ev: ev.pop("alpha"), lambda ev: ev["alpha"].update(alpha_t=None),
                                    lambda ev: ev["alpha"].pop("betas"), lambda ev: ev.update(alpha="none")],
                         ids=["no alpha", "alpha t None", "no betas", "alpha not a dict"])
def test_a_stock_card_whose_alpha_is_missing_is_not_failed_on_g8_under_v2(damage):
    ev = good_ev()
    damage(ev)
    v1, v2 = by_code(gates.pre_lockbox_stocks(ev, 2.0)), by_code(gates.pre_lockbox_stocks(ev, 2.0, gates_version="v2"))
    assert v1["G8"]["passed"] is False                               # v1: a missing input fails its gate
    assert v2["G8"]["passed"] is None and v2["G8"]["value"] == "input missing or unreadable"
    assert v2["G8"]["note"].startswith(V2_NOTE + "; ")
    assert gates.verdict_pre_lockbox(list(v2.values())) == ("PASSED_GATES_PENDING_FDR", [])


def test_v2_never_raises_on_nonsense_and_never_fails_on_g8():
    for ev in (None, {}, [], "ev", {"metrics": None, "slices": {"first_half": "x"}}):
        for hurdle in (2.0, None, "x", float("nan")):
            g = gates.pre_lockbox_stocks(ev, hurdle, gates_version="v2")
            assert [x["gate"] for x in g] == list(gates.STOCK_GATES)
            assert by_code(g)["G8"]["passed"] is None and all(x["passed"] is not True for x in g if x["gate"] != "G7")


def test_every_other_gate_is_the_same_dict_under_both_sets():
    rng = np.random.default_rng(12)
    fund_checked = 0
    for _ in range(300):
        ev = _random_ev(rng)
        hurdle = float(rng.choice([2.0, 3.0]))
        s1, s2 = by_code(gates.pre_lockbox_stocks(ev, hurdle)), by_code(gates.pre_lockbox_stocks(ev, hurdle, "v2"))
        assert list(s1) == list(s2) == list(gates.STOCK_GATES)
        for code in OTHERS:
            assert same(s1[code], s2[code]), code
        try:
            f1 = by_code(gates.pre_lockbox(fund_shaped(ev), hurdle))
        except Exception:  # noqa: BLE001 - the fund function raises on some of these inputs; so does v2 then
            with pytest.raises(Exception):
                gates.pre_lockbox_funds(fund_shaped(ev), hurdle, gates_version="v2")
            continue
        f2 = by_code(gates.pre_lockbox_funds(fund_shaped(ev), hurdle, gates_version="v2"))
        assert list(f1) == list(f2)
        for code in OTHERS:
            assert same(f1[code], f2[code]), code
        fund_checked += 1
    assert fund_checked > 150


def test_v1_is_byte_for_byte_what_the_gates_gave_before_v2():
    """The default and an explicit "v1" against qlab/research/gates.py at PRE_V2, on random, odd and nonsense
    inputs: the same JSON, or the same refusal."""
    old = before_v2()
    rng = np.random.default_rng(2026)
    fund_checked = 0
    for _ in range(400):
        ev = _random_ev(rng)
        hurdle = float(rng.choice([2.0, 3.0]))
        want = json.dumps(old.pre_lockbox_stocks(copy.deepcopy(ev), hurdle))
        assert json.dumps(gates.pre_lockbox_stocks(copy.deepcopy(ev), hurdle)) == want
        assert json.dumps(gates.pre_lockbox_stocks(copy.deepcopy(ev), hurdle, gates_version="v1")) == want
        try:
            want = json.dumps(old.pre_lockbox(fund_shaped(ev), hurdle))
        except Exception as exc:  # noqa: BLE001 - then v1 refuses it the same way
            for call in (gates.pre_lockbox, gates.pre_lockbox_funds):
                with pytest.raises(type(exc)):
                    call(fund_shaped(ev), hurdle)
            continue
        for got in (gates.pre_lockbox(fund_shaped(ev), hurdle), gates.pre_lockbox_funds(fund_shaped(ev), hurdle),
                    gates.pre_lockbox_funds(fund_shaped(ev), hurdle, gates_version="v1")):
            assert json.dumps(got) == want
        fund_checked += 1
    assert fund_checked > 150
    for ev in (None, {}, [], "ev", {"metrics": None, "slices": {"first_half": "x"}}):
        for hurdle in (2.0, None, "x", float("nan")):
            assert json.dumps(gates.pre_lockbox_stocks(ev, hurdle)) == json.dumps(old.pre_lockbox_stocks(ev, hurdle))


@pytest.mark.parametrize("bad", ["v3", "V2", "", None, 2, "v2 ", ["v2"]])
def test_an_unknown_gate_set_is_refused(bad):
    with pytest.raises(ValueError, match="unknown gate set"):
        gates.pre_lockbox_funds(fund_ev(), 2.0, gates_version=bad)
    with pytest.raises(ValueError, match="unknown gate set"):
        gates.pre_lockbox_stocks(good_ev(), 2.0, gates_version=bad)
    with pytest.raises(ValueError, match="unknown gate set"):
        gates.deciding(READ, bad)


def test_the_gates_that_count_under_each_set():
    assert gates.GATES_VERSIONS == ("v1", "v2") and gates.GATES_REPORT_ONLY == {"v1": (), "v2": ("G8",)}
    assert gates.deciding(READ) == gates.deciding(READ, "v1") == list(READ)
    assert gates.deciding(READ, "v2") == COUNTED_V2


# ====================================================================================================== the card field
CARD = """---
id: H991
title: a card made up for a test
family: test_family
status: CARD
novelty: none
strategy: some_rule
params: {{}}
'null': shift
t_hurdle: 3.0
new_family: {{reason: made up for a test, checked_by: the test}}
power: {{checked_on: '2026-12-16', sims: 200, p_all: 0.9, verdict: judgeable, source: made up, edge_annual: 0.05}}
{extra}---
A made-up card.
"""


def card_file(tmp_path, extra: str = "") -> Path:
    path = tmp_path / "H991-made-up.md"
    path.write_text(CARD.format(extra=extra))
    return path


def test_a_card_without_the_field_is_judged_by_v1(tmp_path):
    card = cards.parse(card_file(tmp_path))
    assert "gates" not in card.meta and cards.gates_version(card.meta) == "v1"


def test_gates_v2_is_accepted(tmp_path):
    card = cards.parse(card_file(tmp_path, "gates: v2\n"))
    assert card.meta["gates"] == "v2" and cards.gates_version(card.meta) == "v2"


@pytest.mark.parametrize("value", ["v1", "V2", "v3", "2", "'2'", "yes", "''", "~", "", "[v2]", "{v: 2}", "v2.0",
                                   "'v2 '", "gates-v2"])
def test_any_other_value_is_refused_when_the_card_is_read(tmp_path, value):
    with pytest.raises(ValueError, match="H991-made-up.md: gates: .* is not a gate set a card can declare"):
        cards.parse(card_file(tmp_path, f"gates: {value}\n"))


@pytest.mark.parametrize("value", ["v1", "V2", None, True, 2, "", ["v2"], {"v": 2}])
def test_any_other_value_is_refused_by_gates_version(value):
    with pytest.raises(ValueError, match="leave the field out for v1"):
        cards.gates_version({"gates": value})
    assert cards.gates_version({}) == "v1" and cards.gates_version({"gates": "v2"}) == "v2"


def test_no_card_written_before_v2_is_judged_by_v2():
    """RULES-V2.md: v2 applies to new cards only, and no old idea is re-judged under it."""
    out = subprocess.run(["git", "-C", str(ROOT), "ls-tree", "--name-only", PRE_V2, "research/hypotheses/"],
                         capture_output=True, text=True)
    if out.returncode != 0:
        pytest.skip("no git history here")
    names = [Path(p).name for p in out.stdout.split() if Path(p).name.startswith("H") and p.endswith(".md")]
    assert len(names) >= 41
    for name in names:
        path = ROOT / "research" / "hypotheses" / name
        if path.exists():
            assert cards.gates_version(cards.parse(path).meta) == "v1", name


# ====================================================================================================== the fund runner
@pytest.fixture()
def fund_lab(tmp_path, monkeypatch):
    """A made-up fund market (random prices for every symbol asked, 2010 to 2021), a temporary ledger and report
    folder for each name given to home(), every commit check passing, fewer twins (as tests/test_pipeline.py)."""
    monkeypatch.setattr(config, "ROOT", tmp_path)
    for name in ("VAR", "LOGS", "REPORTS"):
        monkeypatch.setattr(config, name, tmp_path / name.lower())
    monkeypatch.setattr(runner, "build_panel", lambda symbols, *a, **k: random_panel(
        "2010-01-04", "2021-12-31", symbols=tuple(sorted(symbols)), seed=7))
    monkeypatch.setattr(runner.store, "dataset_fingerprint", lambda names: "synthetic")
    monkeypatch.setattr(runner, "N_TWINS_SHIFT", 200)
    monkeypatch.setattr(cards, "is_committed", lambda path: True)
    monkeypatch.setattr(cards, "code_sha", lambda: "abc1234")
    made = {}

    def card(hyp_id, **meta):
        path = tmp_path / f"{hyp_id}.md"
        path.write_text(f"---\nid: {hyp_id}\n---\nmade up for a test\n")
        made[hyp_id] = cards.Card(path, {"id": hyp_id, "title": "made up", "family": "test_v2_family",
                                         "status": "CARD", "novelty": "none", "strategy": "random_windows",
                                         "params": {"symbol": "SPY", "k": 4, "seed": 123}, "null": "shift",
                                         "t_hurdle": 3.0, "post_publication_from": "2015-01-02",
                                         "neighbors": [{"label": "k=5", "params": {"k": 5}}], **meta}, "body")
        return made[hyp_id]

    def home(name: str) -> Path:
        (tmp_path / name).mkdir(exist_ok=True)
        monkeypatch.setattr(config, "DB_PATH", tmp_path / name / "lab.db")
        monkeypatch.setattr(config, "RESEARCH", tmp_path / name / "research")
        return tmp_path / name

    monkeypatch.setattr(cards, "find", lambda hyp_id: made[hyp_id])
    # a made-up card for other rules: loop v2's refusal of new cards is tested in test_budget_build.py
    monkeypatch.setattr(runner, "check_budget", lambda card, rerun=False: None)
    return card, home


def verdict_gates(home: Path, stage: str) -> list:
    con = sqlite3.connect(home / "lab.db")
    try:
        return [json.loads(r[0]) for r in con.execute("SELECT gates FROM verdicts WHERE stage=? ORDER BY id", (stage,))]
    finally:
        con.close()


def test_the_fund_runner_passes_the_cards_gate_set_through(fund_lab, monkeypatch):
    card, home = fund_lab
    monkeypatch.setattr(runner, "check_v2_in_force", lambda: None)   # the noise tests' lock: its own tests below
    calls, real = [], gates.pre_lockbox_funds

    def spy(ev, t_hurdle, **kw):
        calls.append(kw)
        return real(ev, t_hurdle, **kw)
    monkeypatch.setattr(gates, "pre_lockbox_funds", spy)
    reps, homes = {}, {}
    for version, extra in (("v1", {}), ("v2", {"gates": "v2"})):
        homes[version] = home(version)                       # each run starts from its own empty ledger
        card("H961", **extra)
        reps[version] = runner.run_prelock("H961")
    assert calls == [{}, {"gates_version": "v2"}]           # a v1 card passes no gate set: the default, v1
    assert (reps["v1"]["gates_version"], reps["v2"]["gates_version"]) == ("v1", "v2")
    g1, g2 = by_code(reps["v1"]["gates"]), by_code(reps["v2"]["gates"])
    assert same(reps["v1"]["evidence"]["metrics"], reps["v2"]["evidence"]["metrics"])
    for code in OTHERS:
        assert same(g1[code], g2[code]), code
    mean = reps["v2"]["evidence"]["metrics"]["mean_excess_annual"]
    assert g2["G2"]["passed"] is bool(mean > 0) and g2["G2"]["need"] == V2_NEED
    assert g2["G8"]["passed"] is None and g2["G8"]["note"] == V2_NOTE and g1["G8"]["passed"] in (True, False)
    for v in ("v1", "v2"):
        assert gates.verdict_pre_lockbox(reps[v]["gates"]) == (reps[v]["verdict"], reps[v]["failed_gates"])
        folder = homes[v] / "research" / "reports" / "H961"
        assert json.loads((folder / "prelock.json").read_text())["gates_version"] == v
        assert f"**Gates:** {gates.GATES_VERSION_NOTES[v]}." in (folder / "prelock.md").read_text()
    # the ledger's verdict row: v1's gates exactly as judged; under v2 each gate marked
    plain = json.loads(json.dumps(reps["v1"]["gates"]))
    assert verdict_gates(homes["v1"], "pre_lockbox") == [plain]
    assert verdict_gates(homes["v2"], "pre_lockbox") == [[{**x, "gates_version": "v2"}
                                                          for x in json.loads(json.dumps(reps["v2"]["gates"]))]]
    # the batch check (G10) is the same under both sets; it keeps the report's gate set and marks a v2 row
    for v in ("v1", "v2"):
        home(v)
        con = ledger.connect()
        ledger.set_status(con, "H961", "PASSED_GATES_PENDING_FDR", "set by a test")
        con.close()
        runner.run_fdr(["H961"])
        folder = homes[v] / "research" / "reports" / "H961"
        again = json.loads((folder / "prelock.json").read_text())
        assert again["gates_version"] == v and again["gates"][-1]["gate"] == "G10"
        assert "gates_version" not in again["gates"][-1]
        (g10,) = verdict_gates(homes[v], "fdr")[0]
        assert g10["gate"] == "G10" and g10.get("gates_version") == (None if v == "v1" else "v2")
        runner.rerender("H961")
        assert f"**Gates:** {gates.GATES_VERSION_NOTES[v]}." in (folder / "prelock.md").read_text()


def test_the_fund_runner_refuses_a_bad_gates_field_before_anything_is_recorded(fund_lab):
    card, home = fund_lab
    where = home("bad")
    card("H962", gates="V2")
    with pytest.raises(runner.PipelineError, match="H962: gates: 'V2' is not a gate set a card can declare"):
        runner.run_prelock("H962")
    assert not (where / "lab.db").exists() and not (where / "research").exists()


# ===================================================================================================== the stock runner
def test_the_stock_runner_passes_gates_v2_through(sandbox, monkeypatch):
    state, tmp = sandbox
    monkeypatch.setattr(runner, "check_v2_in_force", lambda: None)   # the noise tests' lock: its own tests below
    calls = []

    def spy(ev, t_hurdle, **kw):
        calls.append(kw)
        return REAL_STOCK_GATES(ev, t_hurdle, **kw)
    monkeypatch.setattr(gates, "pre_lockbox_stocks", spy)
    state["card"] = cards.Card(state["card"].path, stock_meta(neighbors=[], gates="v2", t_hurdle=3.0), "body")
    rep = stock_runner.run_prelock("H950", n_twins=20)
    assert calls == [{"gates_version": "v2"}] and rep["gates_version"] == "v2"
    g = by_code(rep["gates"])
    assert g["G2"]["passed"] is bool(rep["evidence"]["metrics"]["mean_excess_annual"] > 0)
    assert g["G2"]["need"] == V2_NEED and g["G8"]["passed"] is None and g["G8"]["note"] == V2_NOTE
    assert gates.verdict_pre_lockbox(rep["gates"]) == (rep["verdict"], rep["failed_gates"])
    (row,) = rows(tmp, "SELECT gates FROM verdicts WHERE hyp_id='H950' AND stage='pre_lockbox'")
    assert json.loads(row[0]) == [{**x, "gates_version": "v2"} for x in json.loads(json.dumps(rep["gates"]))]
    folder = tmp / "research" / "reports" / "H950"
    assert json.loads((folder / "prelock.json").read_text())["gates_version"] == "v2"
    assert f"**Gates:** {gates.GATES_VERSION_NOTES['v2']}." in (folder / "prelock.md").read_text()


def test_a_stock_card_without_the_field_takes_exactly_the_v1_call(sandbox, monkeypatch):
    state, tmp = sandbox
    calls = []

    def spy(ev, t_hurdle, **kw):
        calls.append(kw)
        return REAL_STOCK_GATES(ev, t_hurdle, **kw)
    monkeypatch.setattr(gates, "pre_lockbox_stocks", spy)
    state["card"] = cards.Card(state["card"].path, stock_meta(neighbors=[]), "body")
    rep = stock_runner.run_prelock("H950", n_twins=20)
    assert calls == [{}] and rep["gates_version"] == "v1"
    (row,) = rows(tmp, "SELECT gates FROM verdicts WHERE hyp_id='H950' AND stage='pre_lockbox'")
    assert json.loads(row[0]) == json.loads(json.dumps(rep["gates"]))           # no mark on a v1 row
    assert all("gates_version" not in x for x in json.loads(row[0]))
    md = (tmp / "research" / "reports" / "H950" / "prelock.md").read_text()
    assert f"**Gates:** {gates.GATES_VERSION_NOTES['v1']}." in md


def test_the_stock_runner_refuses_a_v2_card_until_the_v2_noise_tests_pass(sandbox):
    # The build review's SHOULD FIX 2 (research/audits/h042-build-review.md): v2 is in force only after its three
    # noise tests pass; this sandbox holds none, so the run is refused before anything is recorded.
    state, tmp = sandbox
    state["card"] = cards.Card(state["card"].path, stock_meta(neighbors=[], gates="v2"), "body")
    with pytest.raises(runner.PipelineError, match="gates v2 is not in force yet"):
        stock_runner.run_prelock("H950", n_twins=20)
    assert state["built"] == [] and state["snapshots"] == []
    assert rows(tmp, "SELECT COUNT(*) FROM trials WHERE hyp_id='H950'") == [(0,)]


def test_gates_v2_is_in_force_only_when_all_three_noise_tests_passed(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "RESEARCH", tmp_path / "research")
    reports = tmp_path / "research" / "reports"
    reports.mkdir(parents=True)
    with pytest.raises(runner.PipelineError, match="noise_test_v2 \\(no result\\)"):
        runner.check_v2_in_force()
    for name in runner.V2_NOISE_REPORTS:
        (reports / f"{name}.json").write_text(json.dumps({"ok": True, "official": True}))
    runner.check_v2_in_force()                                          # all three passed: in force
    for bad in ({"ok": False, "official": True}, {"ok": True, "official": False}, {"official": True}):
        (reports / "noise_test_stacks_v2.json").write_text(json.dumps(bad))
        with pytest.raises(runner.PipelineError, match="noise_test_stacks_v2"):
            runner.check_v2_in_force()
    (reports / "noise_test_stacks_v2.json").write_text(json.dumps({"ok": True}))    # no "official" key: its name
    runner.check_v2_in_force()                                          # alone marks the approved setting
    (reports / "noise_test_v2.json").write_text("not json")
    with pytest.raises(runner.PipelineError, match="noise_test_v2 \\(no result\\)"):
        runner.check_v2_in_force()


def test_the_stock_runner_refuses_a_bad_gates_field_before_anything_is_recorded(sandbox):
    state, tmp = sandbox
    state["card"] = cards.Card(state["card"].path, stock_meta(gates="v1"), "body")
    with pytest.raises(runner.PipelineError, match="H950: gates: 'v1' is not a gate set a card can declare"):
        runner.run_prelock("H950")
    assert state["built"] == [] and state["snapshots"] == []
    assert rows(tmp, "SELECT COUNT(*) FROM trials WHERE hyp_id='H950'") == [(0,)]
    assert rows(tmp, "SELECT COUNT(*) FROM hypotheses") == [(0,)]


# ====================================================================================================== the noise tests
def noise_ev(**metrics) -> dict:
    """A no-edge rule's evidence as stock_noise.noise_evidence leaves it (no look-ahead test, no neighbours, no
    deflated Sharpe), on which G1, G3, G4 and G5 pass."""
    ev = good_ev()
    ev["metrics"].update(metrics)
    ev["leak"] = {"ok": None, "dates_tested": 0, "failures": [], "note": "not run in the noise test"}
    ev["slices"]["post_publication"] = None
    ev["neighbours"] = []
    ev["dsr"] = {"family": float("nan"), "n_family": 0, "lab": float("nan"), "n_lab": 0}
    return ev


def test_the_stock_noise_test_counts_g1_to_g5_under_v2_and_shows_g8():
    ev = noise_ev(mean_excess_annual=0.03, t_hac=0.8)                 # positive, far from a t of 2
    ev["alpha"].update(alpha_annual=-0.01, alpha_t=-0.64)             # lags SPY
    _, p1, all1 = stock_noise.judge(ev)
    g2, p2, all2 = stock_noise.judge(ev, "v2")
    assert p1 == {"G1": True, "G2": False, "G3": True, "G4": True, "G5": True, "G8": False} and all1 is False
    assert p2 == {"G1": True, "G2": True, "G3": True, "G4": True, "G5": True, "G8": False} and all2 is True
    assert g2["G8"]["passed"] is None                                 # the gate itself, as v2 reports it
    ev["alpha"].update(alpha_annual=0.04, alpha_t=2.5)
    _, p, ok = stock_noise.judge(ev, "v2")
    assert p["G8"] is True and ok is True                             # shown as met; it still does not count
    ev["twins"] = {"p_value": 0.3, "kind": "stock_swap"}              # a counted gate that fails fails the rule
    assert stock_noise.judge(ev, "v2")[2] is False
    down = noise_ev(mean_excess_annual=-0.01, t_hac=-0.5)
    _, p, ok = stock_noise.judge(down, "v2")
    assert p["G2"] is False and ok is False


def test_the_fund_noise_test_counts_g1_to_g5_under_v2_and_shows_g8():
    m = {"trades": 300, "years": 12.0, "mean_excess_annual": 0.02, "t_hac": 0.9, "share_positive_years": 0.6,
         "top_year_share_of_pnl": 0.2}
    tw, a = {"p_value": 0.01}, {"alpha_annual": -0.01, "alpha_t": -0.5}
    g1 = {k: bool(v) for k, v in runner.noise_gates(m, tw, 1e-4, a, 1e-4, 1e-4).items()}
    g2 = {k: bool(v) for k, v in runner.noise_gates(m, tw, 1e-4, a, 1e-4, 1e-4, "v2").items()}
    assert g1 == {"G1": True, "G2": False, "G3": True, "G4": True, "G5": True, "G8": False}
    assert g2 == {"G1": True, "G2": True, "G3": True, "G4": True, "G5": True, "G8": False}
    assert not all(g1[k] for k in gates.deciding(g1)) and all(g2[k] for k in gates.deciding(g2, "v2"))
    assert bool(runner.noise_gates({**m, "mean_excess_annual": -0.01}, tw, 1e-4, a, 1e-4, 1e-4, "v2")["G2"]) is False
    with pytest.raises(ValueError, match="unknown gate set"):
        runner.noise_gates(m, tw, 1e-4, a, 1e-4, 1e-4, "v3")


def test_the_fund_noise_test_under_v2_writes_only_v2_files(fund_lab, monkeypatch):
    card, home = fund_lab
    where = home("noise")
    reports = where / "research" / "reports"
    reports.mkdir(parents=True)
    (reports / "noise_test.json").write_text("the v1 calibration, untouched")
    monkeypatch.setattr(runner, "NOISE_SETTING", (4, 0))      # make 4 strategies the calibration, for a moment
    out = runner.noise_test(4, gates_version="v2")
    assert (reports / "noise_test.json").read_text() == "the v1 calibration, untouched"
    assert out["name"] == "noise_test_v2" and out["official"] is True and out["gates_version"] == "v2"
    assert out["gates_read"] == list(READ) and out["gates_counted"] == COUNTED_V2
    assert out["gates_shown_not_counted"] == ["G8"] and out["limit"] == 0.05 and len(out["rows"]) == 4
    for row in out["rows"]:
        assert row["passed_all"] == all(row["gates"][c] for c in COUNTED_V2)
        assert row["gates"]["G2"] is bool(row["mean_excess_annual"] > 0)
    assert out["passed_all"] == sum(r["passed_all"] for r in out["rows"])
    assert out["ok"] == (out["passed_all"] / 4 <= 0.05)
    saved = json.loads((reports / "noise_test_v2.json").read_text())
    assert saved["passed_all"] == out["passed_all"] and len(saved["rows"]) == 4
    md = (reports / "noise_test_v2.md").read_text()
    assert md.startswith("# The fund noise test, gates v2") and "G8 More than a stake in the market (shown, not " \
                                                                 "counted)" in md
    assert "Not the calibration" not in md and not (where / "lab.db").exists()     # nothing in the ledger
    # the same strategies under v1: the same G1, G3, G4, G5 and G8; v1's file and keys exactly as before
    v1 = runner.noise_test(4)
    assert set(v1) == {"n", "passed_all", "false_pass_rate", "pass_rate_by_gate", "limit", "ok", "run_at"}
    assert json.loads((reports / "noise_test.json").read_text())["n"] == 4
    for code in ("G1", "G3", "G4", "G5", "G8"):
        assert v1["pass_rate_by_gate"][code] == out["pass_rate_by_gate"][code], code
    assert v1["pass_rate_by_gate"]["G2"] <= out["pass_rate_by_gate"]["G2"]
    # any other setting writes under its own name
    trial = runner.noise_test(2, gates_version="v2")
    assert trial["name"] == "noise_test_v2_n2_seed0" and trial["official"] is False
    assert "Not the calibration" in (reports / "noise_test_v2_n2_seed0.md").read_text()
    assert json.loads((reports / "noise_test_v2.json").read_text())["n"] == 4


def test_the_stock_noise_test_under_v2_writes_only_v2_names(noise_lab, monkeypatch):
    state, tmp = noise_lab
    seen = []

    def spy(ev, t, **kw):
        seen.append(kw)
        return REAL_STOCK_GATES(ev, t, **kw)
    monkeypatch.setattr(gates, "pre_lockbox_stocks", spy)
    approve(monkeypatch, 3, 6)
    out_dir = tmp / "out"
    out_dir.mkdir()
    (out_dir / "noise_test_stocks.json").write_text("the v1 calibration, untouched")
    rep = stock_noise.run(n=3, n_twins=6, out_dir=out_dir, verbose=False, gates_version="v2")
    assert rep["name"] == "noise_test_stocks_v2" and rep["official"] is True and rep["gates_version"] == "v2"
    assert rep["gates_read"] == list(READ) and rep["gates_counted"] == COUNTED_V2
    assert rep["gates_shown_not_counted"] == ["G8"] and rep["limit"] == 0.05
    assert seen.count({"gates_version": "v2"}) == 3 and seen.count({}) == 3      # v2 judges; G8 shown as v1 judges
    for r in rep["rows"]:
        assert r["gates_version"] == "v2" and r["passed_all"] == all(r["gates"][c] for c in COUNTED_V2)
        assert r["gates"]["G2"] is bool(r["mean_excess_annual"] > 0)
    assert rep["passed_all"] == sum(r["passed_all"] for r in rep["rows"])
    assert (out_dir / "noise_test_stocks.json").read_text() == "the v1 calibration, untouched"
    assert not (out_dir / "noise_test_stocks.md").exists() and not (out_dir / "noise_test_stocks_runs").exists()
    parts = out_dir / "noise_test_stocks_v2_runs"
    assert sorted(p.name for p in parts.glob("rule_*.json")) == ["rule_000.json", "rule_001.json", "rule_002.json"]
    md = (out_dir / "noise_test_stocks_v2.md").read_text()
    assert md.startswith("# The stock noise test, gates v2") and "(shown, not counted)" in md
    verdict = "PASS" if rep["ok"] else "FAIL"
    assert db(tmp, "SELECT hyp_id, stage, verdict FROM verdicts") == [("NOISE-STOCKS-V2", "noise_test", verdict)]
    assert db(tmp, "SELECT hyp_id FROM trials") == [("H001",)]                  # never a trial
    summary = json.loads(db(tmp, "SELECT gates FROM verdicts")[0][0])[0]
    assert summary["gates_version"] == "v2" and summary["gates_counted"] == COUNTED_V2 and "rows" not in summary
    # rules saved under one gate set are never mixed into a run of the other
    v1_parts = out_dir / "noise_test_stocks_runs"
    v1_parts.mkdir()
    (v1_parts / "rule_000.json").write_text((parts / "rule_000.json").read_text())
    with pytest.raises(runner.PipelineError, match="judged by gates v2, not v1"):
        stock_noise.run(n=3, n_twins=6, out_dir=out_dir, verbose=False, record=False)
    assert (out_dir / "noise_test_stocks.json").read_text() == "the v1 calibration, untouched"


def test_the_v2_names_of_the_stock_noise_test():
    assert stock_noise.report_name(200, 100) == "noise_test_stocks"
    assert stock_noise.report_name(200, 100, "v2") == "noise_test_stocks_v2"
    assert stock_noise.report_name(2, 10, "v2") == "noise_test_stocks_v2_n2_twins10"
    assert (stock_noise.HYP_ID, stock_noise.HYP_ID_V2) == ("NOISE-STOCKS", "NOISE-STOCKS-V2")
    with pytest.raises(ValueError, match="unknown gate set"):
        stock_noise.report_name(200, 100, "v3")


def test_the_command_line_passes_gates_v2_and_leaves_plain_runs_as_they_were(monkeypatch, capsys):
    called = []

    def fund(n=200, seed=0, **kw):
        called.append(("fund", n, kw))
        return {"ok": True, "name": "noise_test_v2", "official": True, "rows": []} if kw else {"ok": True}

    def stocks(n, n_twins, **kw):
        called.append(("stocks", n, n_twins, kw))
        return {"ok": True, "rows": [], "name": stock_noise.report_name(n, n_twins, kw.get("gates_version", "v1")),
                "official": True}
    monkeypatch.setattr(runner, "noise_test", fund)
    monkeypatch.setattr(stock_noise, "run", stocks)
    assert cli.main(["noise-test"]) == 0
    assert cli.main(["noise-test", "--gates", "v2"]) == 0
    assert cli.main(["noise-test", "--stocks", "--gates", "v2"]) == 0
    assert cli.main(["noise-test", "--stocks"]) == 0
    assert cli.main(["noise-test", "--gates", "v1", "--n", "7"]) == 0
    assert called == [("fund", 200, {}), ("fund", 200, {"gates_version": "v2"}),
                      ("stocks", 200, 100, {"gates_version": "v2"}), ("stocks", 200, 100, {}), ("fund", 7, {})]
    out = capsys.readouterr().out
    assert "report: research/reports/noise_test_v2.md" in out
    assert "report: research/reports/noise_test_stocks_v2.md" in out
    with pytest.raises(SystemExit):
        cli.main(["noise-test", "--gates", "v3"])
