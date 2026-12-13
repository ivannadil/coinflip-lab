"""Builder B's tests of card H043's long-short stack noise test (qlab/research/ls_noise.py) and its command,
`qlab noise-test --ls-stacks [--n 200]`. Made-up data and a stub stack only (tests/_ls_support.py); temporary ledger
and reports. PAPER research only.

Covered: a trial n writes under another name and never to the ledger; the card's setting (here in miniature) writes
the official name and one verdict row NOISE-LS-STACKS-V2, never a trial; a stopped run resumes from its saved stacks,
and refuses saved stacks of another commit; dirty code is refused; chance stack c is the generator's draw with
default_rng([43, 1, c]) and its twins [43, 2, c, j]; the gates read are G1 to G5 under v2, G8 only shown; two
processes give the same rows as one; the real card's setting is the one this test runs; and the command's wiring,
with every other noise-test path unchanged.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import numpy as np
import pytest

from qlab import config
from qlab.research import cards, gates, ledger, ls_noise, ls_runner, runner
from qlab.stocks import ls_twins
from qlab.stocks.ls_engine import LSCosts, run_ls

from ._ls_support import StubStack, card_meta, make_data

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def made_up():
    data = make_data(n_keys=20, seed=12)
    params = {"sleeves": ["SP06", "SP19", "N2"]}
    first = str(data.sessions[StubStack(**params).score_start(data)].date())
    return data, params, first


@pytest.fixture()
def sandbox(tmp_path, monkeypatch, made_up):
    data, params, first = made_up
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "lab.db")
    monkeypatch.setattr(config, "RESEARCH", tmp_path / "research")
    con = ledger.connect()
    ledger.record_trial(con, hyp_id="H001", family="f", kind="baseline", label="b", strategy="s", params={},
                        data_until="2021-12-31", data_fingerprint="x", code_sha="x", card_sha="x", metrics={})
    con.close()
    monkeypatch.setattr(cards, "code_sha", lambda: "abc1234")
    monkeypatch.setattr(ls_noise, "card_setup", lambda card_id=ls_noise.CARD_ID: (dict(params), 3.0, first))
    monkeypatch.setattr(ls_runner, "stack_class", lambda: StubStack)
    monkeypatch.setattr(ls_runner, "load_data", lambda end=ls_runner.END: data)
    monkeypatch.setattr(ls_runner, "ls_costs", lambda snapshot: LSCosts())
    monkeypatch.setattr(ls_runner, "data_fingerprint", lambda d, spreads: "fp-synthetic")
    monkeypatch.setattr(ls_noise, "N_TWINS", 4)
    return tmp_path


def verdict_rows(tmp):
    con = sqlite3.connect(tmp / "lab.db")
    try:
        return con.execute("SELECT hyp_id, stage, verdict, gates FROM verdicts").fetchall(), \
            con.execute("SELECT COUNT(*) FROM trials").fetchone()[0]
    finally:
        con.close()


def test_a_trial_setting_writes_elsewhere_and_never_to_the_ledger(sandbox):
    out = ls_noise.run(n=2, out_dir=sandbox / "reports", verbose=False)
    assert not out["official"] and out["name"] == "noise_test_ls_stacks_v2_n2"
    assert (sandbox / "reports" / "noise_test_ls_stacks_v2_n2.json").exists()
    assert (sandbox / "reports" / "noise_test_ls_stacks_v2_n2.md").exists()
    assert not (sandbox / "reports" / "noise_test_ls_stacks_v2.json").exists()
    assert "Not the calibration" in (sandbox / "reports" / "noise_test_ls_stacks_v2_n2.md").read_text()
    assert verdict_rows(sandbox) == ([], 1)


def test_the_cards_setting_in_miniature(sandbox, monkeypatch, made_up):
    data, params, first = made_up
    monkeypatch.setattr(ls_noise, "N_STACKS", 3)
    monkeypatch.setattr(ls_noise, "SETTING", {**ls_noise.SETTING, "chance_stacks": 3, "twins_each": 4})
    out = ls_noise.run(n=3, out_dir=sandbox / "reports", verbose=False)
    assert out["official"] and out["name"] == "noise_test_ls_stacks_v2" and out["n"] == 3 and out["n_twins"] == 4
    assert out["gates_read"] == ["G1", "G2", "G3", "G4", "G5"] and out["gates_reported"] == ["G8"]
    for row in out["rows"]:
        assert set(row["gates"]) == {"G1", "G2", "G3", "G4", "G5", "G8"}
        assert row["passed_all"] == all(row["gates"][g] for g in ("G1", "G2", "G3", "G4", "G5"))
        assert row["gates"]["G2"] == (row["mean_excess_annual"] > 0)                 # v2: no t-hurdle
        assert row["gates"]["G4"] == (row["mean_at_double_cost"] > 0)
        assert row["gates"]["G8"] == (row["alpha_annual"] > 0 and row["alpha_t"] >= gates.ALPHA_T)   # shown only
        assert row["first"] == first and row["last"] == "2021-12-31"
    assert out["passed_all"] == sum(r["passed_all"] for r in out["rows"])
    assert out["ok"] == (out["false_pass_rate"] <= 0.05) and out["seconds_per_stack"] is not None
    rep = json.loads((sandbox / "reports" / "noise_test_ls_stacks_v2.json").read_text())
    assert rep["passed_all"] == out["passed_all"] and len(rep["rows"]) == 3
    assert "long-short stack noise test" in (sandbox / "reports" / "noise_test_ls_stacks_v2.md").read_text()
    got, trials = verdict_rows(sandbox)
    assert len(got) == 1 and got[0][:2] == ("NOISE-LS-STACKS-V2", "noise_test") and trials == 1
    assert got[0][2] == ("PASS" if out["ok"] else "FAIL") and json.loads(got[0][3])[0]["passed_all"] == out["passed_all"]
    # chance stack c is the generator's draw with [43, 1, c], judged against its twins drawn with [43, 2, c, j]
    st = StubStack(**params)
    dec = st.decisions(data)
    s, e = st.score_start(data), len(data.sessions) - 1
    for c in range(3):
        chance = ls_twins.twin_decisions(dec, data, np.random.default_rng([43, 1, c]), s, e)
        nw, dw = st.held_weights(data, chance, start=s)
        res = run_ls(nw, dw, data, LSCosts(), s, e)
        assert out["rows"][c]["mean_excess_annual"] == pytest.approx(res.mean * 252, abs=1e-12)
        tw = ls_runner.twin_test(st, data, chance, s, e, LSCosts(), res.mean, n=4, seed=[43, 2, c])
        assert out["rows"][c]["twin_p"] == pytest.approx(tw["p_value"])
    # a second run reuses the saved stacks and records nothing new
    again = ls_noise.run(n=3, out_dir=sandbox / "reports", verbose=False)
    assert [r["twin_p"] for r in again["rows"]] == [r["twin_p"] for r in out["rows"]]
    assert len(verdict_rows(sandbox)[0]) == 1
    # saved stacks of another commit are refused, never mixed
    monkeypatch.setattr(cards, "code_sha", lambda: "def5678")
    with pytest.raises(runner.PipelineError, match="another code commit"):
        ls_noise.run(n=3, out_dir=sandbox / "reports", verbose=False)


def test_a_stopped_run_resumes_where_it_stopped(sandbox, monkeypatch):
    calls = []
    real = ls_noise.score_stack
    monkeypatch.setattr(ls_noise, "score_stack", lambda c, ctx: calls.append(c) or real(c, ctx))
    ls_noise.run(n=2, out_dir=sandbox / "reports", verbose=False)
    (sandbox / "reports" / "noise_test_ls_stacks_v2_n2_runs" / "stack_001.json").unlink()
    ls_noise.run(n=2, out_dir=sandbox / "reports", verbose=False)
    assert calls == [0, 1, 1]


def test_dirty_code_is_refused(sandbox, monkeypatch):
    monkeypatch.setattr(cards, "code_sha", lambda: "abc1234-dirty")
    with pytest.raises(runner.PipelineError, match="uncommitted"):
        ls_noise.run(n=2, out_dir=sandbox / "reports", verbose=False)
    assert not (sandbox / "reports").exists()


def test_two_processes_give_the_same_rows_as_one(sandbox):
    one = ls_noise.run(n=2, out_dir=sandbox / "one", verbose=False, workers=1)
    two = ls_noise.run(n=2, out_dir=sandbox / "two", verbose=False, workers=2)
    strip = lambda rows: [{k: v for k, v in r.items() if k != "seconds"} for r in rows]       # noqa: E731
    assert strip(one["rows"]) == strip(two["rows"]) and two["workers"] == 2


def test_the_real_card_asks_for_exactly_this_test():
    card = cards.parse(ROOT / "research" / "hypotheses" / "H043-long-short-stock-stack.md")
    assert dict(card.meta["params"]["stack_noise_test"]) == ls_noise.SETTING
    assert ls_noise.NAME == ls_runner.LS_NOISE_REPORT and ls_noise.HYP_ID == "NOISE-LS-STACKS-V2"
    assert (ls_noise.N_STACKS, ls_noise.N_TWINS, ls_noise.LIMIT) == (200, 200, 0.05)
    assert ls_noise.report_name(200) == "noise_test_ls_stacks_v2" and ls_noise.report_name(7) == "noise_test_ls_stacks_v2_n7"


def test_a_card_asking_for_another_setting_is_refused(monkeypatch, tmp_path):
    path = tmp_path / "c.md"
    path.write_text("x")
    meta = card_meta("2017-02-01")
    meta["params"]["stack_noise_test"] = {**ls_noise.SETTING, "twins_each": 100}
    monkeypatch.setattr(cards, "find", lambda h: cards.Card(path, meta, ""))
    with pytest.raises(runner.PipelineError, match="stack_noise_test"):
        ls_noise.card_setup("H951")


def test_noise_test_cli_wiring(monkeypatch):
    from qlab import cli
    from qlab.research import stack_noise
    got = []

    def fake_run(n):
        got.append(n)
        return {"name": "noise_test_ls_stacks_v2", "official": n == 200, "ok": True, "rows": []}

    monkeypatch.setattr(ls_noise, "run", fake_run)
    assert cli.main(["noise-test", "--ls-stacks"]) == 0 and got == [200]
    assert cli.main(["noise-test", "--ls-stacks", "--n", "7"]) == 0 and got == [200, 7]
    assert cli.main(["noise-test", "--ls-stacks", "--stocks"]) == 2
    assert cli.main(["noise-test", "--ls-stacks", "--twins", "5"]) == 2 and got == [200, 7]
    monkeypatch.setattr(ls_noise, "run", lambda n: (_ for _ in ()).throw(runner.PipelineError("no card")))
    assert cli.main(["noise-test", "--ls-stacks"]) == 1
    # every other noise-test path is unchanged
    seen = []
    monkeypatch.setattr(cli, "cmd_noise", lambda args: seen.append("v1 fund test") or 0)
    monkeypatch.setattr(stack_noise, "run", lambda n: seen.append(("stacks", n)) or
                        {"name": "noise_test_stacks_v2", "official": True, "ok": True, "rows": []})
    assert cli.main(["noise-test"]) == 0 and cli.main(["noise-test", "--stacks"]) == 0
    assert seen == ["v1 fund test", ("stacks", 200)]
