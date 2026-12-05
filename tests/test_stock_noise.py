"""The stock noise test (research/drafts/stock-gates/SPEC.md section 5): the no-edge rule
qlab.stocks.noise_rules.RandomStockWindows and the driver qlab.research.stock_noise, on made-up markets only. Paper
research only: no real prices are read, the ledger and the output folder are temporary.

The rule: its windows come from (seed, session position) alone and match a plain re-derivation; its holdings match a
plain re-implementation of the spec's words; its weights do not move when every return changes while the universe and
the trading flags stay; it obeys the engine's weight rules, passes the look-ahead test (a planted leak is caught), and
no registry a card or a bot can name lists it. The driver: the 200 settings drawn as written, each rule scored as
written (seed i, no look-ahead test, T_REPLICATION, the six gates read), each rule saved as it ends and a stopped run
resumed, one ledger verdict row and never a trial, refusals of uncommitted code and of mixed saves, and the command
line (plain `qlab noise-test` unchanged).
"""
from __future__ import annotations

import json
import sqlite3

import numpy as np
import pytest

from qlab import cli, config
from qlab.research import cards, gates, league4, runner, stock_noise, stock_runner
from qlab.stocks import engine, leak
from qlab.stocks.costs import StockCostModel
from qlab.stocks.noise_rules import RandomStockWindows
from qlab.stocks.rules import last_trade_by
from tests.synth_stocks import full_span_panel


# ====================================================================================================== the rule
def oracle_windows(seed: int, windows_per_year: float, hold_max: int, D: int) -> list[list[tuple[int, float]]]:
    out = []
    for d in range(D):
        rng = np.random.default_rng([seed, d])
        n = rng.poisson(windows_per_year / 252)
        out.append([(int(rng.integers(1, hold_max + 1)), float(rng.random())) for _ in range(n)])
    return out


def oracle_weights(panel, seed, windows_per_year, hold_max, places):
    """The spec's words as plain loops: sales at a close first, then that close's windows one after another."""
    D, B, K = panel.o.shape
    traded = np.isfinite(last_trade_by(panel.c, panel.close_bars() - 1))      # 30-minute bars: bars 0..11 or 0..5
    names = sorted(panel.keys)
    col = {k: j for j, k in enumerate(panel.keys)}
    held: dict[str, int] = {}                                                  # key -> the close it is sold at
    N = np.zeros((D, K))
    for d, starts in enumerate(oracle_windows(seed, windows_per_year, hold_max, D)):
        held = {k: s for k, s in held.items() if s != d}
        for h, u in starts:
            if len(held) >= places:
                continue
            pool = [k for k in names if panel.U[d, col[k]] == 1 and traded[d, col[k]] and k not in held]
            if pool:
                held[pool[int(np.floor(u * len(pool)))]] = d + h
        for k in held:
            N[d, col[k]] = 1.0 / places
    W = np.zeros((D, B, K))
    for d in range(1, D):
        W[d, :panel.n_bars[d]] = N[d - 1]
    return W, N


def small_panel(seed=3, n_keys=9, end="2016-12-30"):
    p = full_span_panel(n_keys=n_keys, seed=seed, end=end, months_out=0.25)
    rng = np.random.default_rng(seed + 100)
    D, B, K = p.o.shape
    for d, k in zip(rng.integers(0, D, 40), rng.integers(0, K, 40)):        # no trade by 15:30 on some key-days
        L = int(p.close_bars()[d])
        for name in ("o", "h", "l", "c", "vw"):
            getattr(p, name)[d, :L, k] = np.nan
    p.U[rng.integers(0, D, 60), rng.integers(0, K, 60)] = 0.0                 # single sessions out of the universe
    return p


SETTINGS = [dict(seed=5, windows_per_year=300, hold_max=6, places=4), dict(seed=77, windows_per_year=60, hold_max=1,
            places=10), dict(seed=999_999_999, windows_per_year=600, hold_max=20, places=40),
            dict(seed=0, windows_per_year=150, hold_max=12, places=3)]


@pytest.mark.parametrize("params", SETTINGS)
def test_windows_come_from_the_seed_and_the_position_alone(params):
    rule = RandomStockWindows(**params)
    D = 400
    got = rule.windows(D)
    assert got == oracle_windows(params["seed"], params["windows_per_year"], params["hold_max"], D)
    assert rule.windows(150) == got[:150]                     # nothing about a session depends on the panel's length
    assert all(1 <= h <= params["hold_max"] and 0.0 <= u < 1.0 for day in got for h, u in day)


def test_the_number_of_windows_averages_windows_per_year_over_252():
    for wpy in (60, 600):
        rule = RandomStockWindows(seed=4, windows_per_year=wpy, hold_max=5, places=10)
        counts = np.array([len(day) for day in rule.windows(20_000)])
        assert abs(counts.mean() - wpy / 252) < 4 * np.sqrt(wpy / 252 / 20_000)


@pytest.mark.parametrize("params", SETTINGS)
def test_holdings_follow_the_spec_word_for_word(params):
    panel = small_panel()
    W, N = RandomStockWindows(**params).weights(panel.for_rules())
    Wo, No = oracle_weights(panel, **params)
    assert np.array_equal(N, No) and np.array_equal(W, Wo)
    assert (N > 0).sum(axis=1).max() <= params["places"]
    engine.checked(W, N, panel)                                  # long-only, at most fully invested, entries in U


def test_a_holding_runs_from_the_close_of_d_to_the_close_of_d_plus_h():
    panel = full_span_panel(n_keys=5, seed=1, end="2016-06-30", months_out=0.0)
    rule = RandomStockWindows(seed=12, windows_per_year=40, hold_max=7, places=5)
    _, N = rule.weights(panel.for_rules())
    wins = rule.windows(len(panel.days))
    d0 = next(d for d, day in enumerate(wins) if day)
    h, u = wins[d0][0]
    k = sorted(panel.keys)[int(np.floor(u * 5))]
    j = panel.keys.index(k)
    assert d0 > 0 and (N[d0:d0 + h, j] == 1 / 5).all() and N[d0 - 1, j] == 0
    assert N[d0 + h, j] == 0 or any(w for w in wins[d0 + h])     # sold at d + h unless picked again there


def test_when_every_place_is_taken_the_window_is_skipped():
    panel = full_span_panel(n_keys=12, seed=2, end="2016-12-30", months_out=0.0)
    _, N = RandomStockWindows(seed=3, windows_per_year=600, hold_max=20, places=2).weights(panel.for_rules())
    assert (N > 0).sum(axis=1).max() == 2
    assert np.allclose(N.sum(axis=1).max(), 1.0)


def test_weights_do_not_move_when_every_return_changes():
    panel = small_panel(seed=8)
    rule = RandomStockWindows(seed=31, windows_per_year=400, hold_max=9, places=5)
    W0, N0 = rule.weights(panel.for_rules())
    other = panel.copy()
    rng = np.random.default_rng(1)
    for name in ("o", "h", "l", "c", "vw"):                     # the same NaN pattern: the same trading flags
        arr = getattr(other, name)
        setattr(other, name, arr * rng.uniform(0.3, 3.0, arr.shape))
    for name in ("O", "C", "H", "L", "VW", "night", "day", "V"):
        arr = getattr(other, name)
        setattr(other, name, arr * rng.uniform(-2.0, 2.0, arr.shape))
    other.v = other.v * 7.0
    W1, N1 = rule.weights(other.for_rules())
    assert np.array_equal(W0, W1) and np.array_equal(N0, N1)
    moved = panel.copy()                                         # but the universe does matter
    moved.U[:, :] = 0.0
    assert not rule.weights(moved.for_rules())[1].any()


def test_it_passes_the_look_ahead_test():
    panel = small_panel(seed=4, n_keys=7, end="2016-09-30")
    for params in SETTINGS[:2]:
        out = leak.check(RandomStockWindows(**params), panel, n_points=6, deep_days=1, idle_days=1,
                         max_change_points=25, seed=5)
        assert out["ok"], out["failures"][:3]
        assert out["change_points_total"] > 0


class _PeeksAtTomorrow(RandomStockWindows):
    """A planted leak: a key out of tomorrow's universe is never bought."""
    name = "planted_noise_leak"

    def weights(self, panel):
        U = np.array(panel.U, copy=True)
        U[:-1] = np.minimum(U[:-1], U[1:])
        view = panel.slice_days(0, len(panel.days))
        view.U = U
        return super().weights(view)


def test_the_look_ahead_test_catches_a_planted_leak():
    panel = small_panel(seed=4, n_keys=7, end="2016-09-30")
    out = leak.check(_PeeksAtTomorrow(seed=5, windows_per_year=300, hold_max=6, places=4), panel, n_points=6,
                     deep_days=1, idle_days=1, max_change_points=40, seed=5)
    assert not out["ok"]


def test_no_registry_a_card_or_a_bot_can_name_lists_it():
    from qlab.stocks import rules
    from qlab.strategies import incubator
    name = RandomStockWindows.name
    assert name not in rules.REGISTRY and name not in rules.BANK_RULES and name not in stock_runner.RULES
    with pytest.raises(KeyError):
        rules.make(name, {})
    with pytest.raises(Exception):
        incubator.make(name, {})


@pytest.mark.parametrize("bad", [{"hold_max": 0}, {"places": 0}, {"places": 2.5}, {"seed": -1},
                                 {"windows_per_year": 0}, {"windows_per_year": float("nan")}, {"bar_minutes": 60},
                                 {"other": 1}, {"seed": None}, {"places": None}, {"hold_max": "3"},
                                 {"windows_per_year": None}, {"bar_minutes": None}, {"seed": True}])
def test_bad_parameters_are_refused(bad):
    with pytest.raises(ValueError):
        RandomStockWindows(**bad)


# ====================================================================================================== the settings
def test_the_settings_are_drawn_as_written():
    rng = np.random.default_rng(0)
    want = []
    for i in range(200):
        wpy = int(rng.integers(60, 601))
        hold = int(rng.integers(1, 21))
        places = int(rng.choice([10, 20, 40]))
        seed = int(rng.integers(0, 10 ** 9))
        want.append((wpy, hold, places, seed))
    got = stock_noise.settings()
    assert [(s["params"]["windows_per_year"], s["params"]["hold_max"], s["params"]["places"], s["params"]["seed"])
            for s in got] == want
    assert [s["i"] for s in got] == list(range(200))
    assert [s["scored_from"] for s in got[:4]] == ["2016-04-01", "2017-01-03", "2016-04-01", "2017-01-03"]
    assert all(s["params"]["bar_minutes"] == 30 for s in got)
    assert stock_noise.settings(7) == got[:7]
    wpys = [w[0] for w in want]
    assert min(wpys) >= 60 and max(wpys) <= 600 and {w[2] for w in want} == {10, 20, 40}
    assert {w[1] for w in want} <= set(range(1, 21)) and len({w[1] for w in want}) == 20


# ====================================================================================================== the driver
@pytest.fixture()
def noise_lab(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "lab.db")
    monkeypatch.setattr(config, "RESEARCH", tmp_path / "research")
    for name in ("VAR", "LOGS", "REPORTS"):
        monkeypatch.setattr(config, name, tmp_path / name.lower())
    base = full_span_panel(n_keys=10, seed=6)
    state = {"code": "abc1234", "fingerprint": "synthetic", "built": 0, "calls": [], "hurdles": [], "fail_at": None,
             "snapshots": []}

    def build(first, bar_minutes, attach_news=True):
        state["built"] += 1
        assert (first, bar_minutes, attach_news) == ("2016-04-01", 30, False)
        return base
    real_run_scored, real_gates = league4.run_scored, gates.pre_lockbox_stocks

    def run_scored(strategy, kind, panel, scored_from, costs, **kw):
        state["calls"].append({"params": dict(strategy.params), "kind": kind, "scored_from": scored_from, **kw})
        if state["fail_at"] is not None and len(state["calls"]) == state["fail_at"]:
            raise KeyboardInterrupt("the Mac went to sleep")
        return real_run_scored(strategy, kind, panel, scored_from, costs, **kw)

    def gate_check(ev, t):
        state["hurdles"].append(t)
        return real_gates(ev, t)
    monkeypatch.setattr(stock_runner, "build_panel", build)
    monkeypatch.setattr(stock_runner, "stock_costs",
                        lambda snapshot=None: state["snapshots"].append(snapshot) or StockCostModel())
    monkeypatch.setattr(stock_runner, "data_fingerprint",
                        lambda panel, spreads=None, sec_files=True: state["fingerprint"])
    monkeypatch.setattr(cards, "code_sha", lambda: state["code"])
    monkeypatch.setattr(league4, "run_scored", run_scored)
    monkeypatch.setattr(gates, "pre_lockbox_stocks", gate_check)
    return state, tmp_path


def db(tmp_path, sql):
    con = sqlite3.connect(tmp_path / "lab.db")
    try:
        return con.execute(sql).fetchall()
    finally:
        con.close()


def test_the_driver_scores_each_rule_as_written_and_records_one_verdict(noise_lab):
    state, tmp = noise_lab
    out_dir = tmp / "out"
    rep = stock_noise.run(n=3, n_twins=6, out_dir=out_dir, verbose=False)
    plan = stock_noise.settings(3)
    assert [c["params"] for c in state["calls"]] == [s["params"] for s in plan]
    for i, c in enumerate(state["calls"]):
        assert c["kind"] == "stock_swap" and c["scored_from"] == ("2016-04-01", "2017-01-03")[i % 2]
        assert c["seed"] == i and c["n_twins"] == 6 and c["check_leak"] is False and c["twin_vol_history"] is True
    assert state["hurdles"] == [gates.T_REPLICATION] * 3 and state["built"] == 1
    assert state["snapshots"] == [out_dir / "noise_test_stocks_runs" / stock_runner.SPREADS_SNAPSHOT]
    assert rep["n"] == 3 and rep["limit"] == 0.05 and rep["gates_read"] == ["G1", "G2", "G3", "G4", "G5", "G8"]
    assert set(rep["pass_rate_by_gate"]) == set(rep["gates_read"])
    assert rep["passed_all"] == sum(r["passed_all"] for r in rep["rows"])
    assert rep["ok"] == (rep["passed_all"] / 3 <= 0.05) and rep["code_sha"] == "abc1234"
    for r in rep["rows"]:
        assert set(r["gates"]) == set(rep["gates_read"]) and r["passed_all"] == all(r["gates"].values())
        assert r["first"] == r["scored_from"] and r["last"] == "2021-12-31"
        assert r["gates"]["G1"] is (r["trades"] >= 60)
    saved = json.loads((out_dir / "noise_test_stocks.json").read_text())
    assert saved["passed_all"] == rep["passed_all"] and len(saved["rows"]) == 3
    assert (out_dir / "noise_test_stocks.md").read_text().startswith("# The stock noise test")
    assert sorted(p.name for p in (out_dir / "noise_test_stocks_runs").glob("rule_*.json")) == [
        "rule_000.json", "rule_001.json", "rule_002.json"]
    verdict = "PASS" if rep["ok"] else "FAIL"
    assert db(tmp, "SELECT hyp_id, stage, verdict FROM verdicts") == [("NOISE-STOCKS", "noise_test", verdict)]
    assert db(tmp, "SELECT COUNT(*) FROM trials") == [(0,)]
    assert db(tmp, "SELECT COUNT(*) FROM hypotheses") == [(0,)]
    summary = json.loads(db(tmp, "SELECT gates FROM verdicts")[0][0])[0]
    assert summary["n"] == 3 and summary["code_sha"] == "abc1234" and "rows" not in summary
    stock_noise.run(n=3, n_twins=6, out_dir=out_dir, verbose=False)     # a finished test run again: nothing new
    assert len(state["calls"]) == 3 and db(tmp, "SELECT COUNT(*) FROM verdicts") == [(1,)]


def test_the_evidence_of_a_rule_without_a_card(noise_lab):
    state, tmp = noise_lab
    panel = stock_runner.build_panel("2016-04-01", 30, attach_news=False)
    for i, first in ((0, "2016-04-01"), (1, "2017-01-03")):
        rule = RandomStockWindows(**stock_noise.settings(2)[i]["params"])
        e = league4.run_scored(rule, "stock_swap", panel, first, StockCostModel(), n_twins=4, seed=i,
                               check_leak=False)
        ev = stock_noise.noise_evidence(e, first)
        g = {x["gate"]: x for x in gates.pre_lockbox_stocks(ev, gates.T_REPLICATION)}
        assert g["G0"]["passed"] is None and g["G6"]["passed"] is None and g["G7"]["passed"] is None
        (h1f, h1t), (h2f, h2t) = gates.stock_halves(first)
        assert (ev["slices"]["first_half"]["from"], ev["slices"]["second_half"]["to"]) == (h1f, h2t)
        assert ev["slices"]["first_half"]["to"] == h1t and ev["slices"]["second_half"]["from"] == h2f
        assert ev["first_scoreable"] == first and ev["metrics"]["first"] == first


def test_a_stopped_run_continues_where_it_stopped(noise_lab):
    state, tmp = noise_lab
    out_dir = tmp / "out"
    state["fail_at"] = 3
    with pytest.raises(KeyboardInterrupt):
        stock_noise.run(n=4, n_twins=4, out_dir=out_dir, verbose=False)
    parts = out_dir / "noise_test_stocks_runs"
    assert sorted(p.name for p in parts.glob("rule_*.json")) == ["rule_000.json", "rule_001.json"]
    assert not (out_dir / "noise_test_stocks.json").exists()
    assert not (tmp / "lab.db").exists() or db(tmp, "SELECT COUNT(*) FROM verdicts") == [(0,)]
    state["fail_at"] = None
    state["calls"].clear()
    rep = stock_noise.run(n=4, n_twins=4, out_dir=out_dir, verbose=False)
    assert [c["seed"] for c in state["calls"]] == [2, 3]          # only the rules not saved
    assert [r["i"] for r in rep["rows"]] == [0, 1, 2, 3]
    assert db(tmp, "SELECT COUNT(*) FROM verdicts") == [(1,)] and db(tmp, "SELECT COUNT(*) FROM trials") == [(0,)]


def test_saved_rules_of_another_commit_twin_count_or_data_are_refused(noise_lab):
    state, tmp = noise_lab
    out_dir = tmp / "out"
    stock_noise.run(n=2, n_twins=4, out_dir=out_dir, verbose=False, record=False)
    with pytest.raises(runner.PipelineError, match="another code commit, twin count or setting"):
        stock_noise.run(n=2, n_twins=5, out_dir=out_dir, verbose=False, record=False)
    state["code"] = "def5678"
    with pytest.raises(runner.PipelineError, match="another code commit"):
        stock_noise.run(n=3, n_twins=4, out_dir=out_dir, verbose=False, record=False)
    state["code"] = "abc1234"
    state["fingerprint"] = "other-data"
    with pytest.raises(runner.PipelineError, match="data changed"):
        stock_noise.run(n=3, n_twins=4, out_dir=out_dir, verbose=False, record=False)
    assert not (tmp / "lab.db").exists()


def test_uncommitted_research_code_is_refused(noise_lab):
    state, tmp = noise_lab
    for sha in ("abc1234-dirty", "nogit"):
        state["code"] = sha
        with pytest.raises(runner.PipelineError, match="uncommitted"):
            stock_noise.run(n=2, n_twins=4, out_dir=tmp / "out", verbose=False)
    assert state["built"] == 0 and not (tmp / "out").exists()


def test_record_false_writes_no_ledger_row_and_only_into_the_folder_given(noise_lab):
    state, tmp = noise_lab
    rep = stock_noise.run(n=1, n_twins=4, out_dir=tmp / "scratch", verbose=False, record=False)
    assert rep["n"] == 1 and (tmp / "scratch" / "noise_test_stocks.json").exists()
    assert not (tmp / "lab.db").exists()
    assert not (tmp / "research").exists()


def test_the_progress_line_says_what_each_rule_did(noise_lab, capsys):
    state, tmp = noise_lab
    stock_noise.run(n=2, n_twins=4, out_dir=tmp / "out", record=False)
    lines = [x for x in capsys.readouterr().out.splitlines() if "rule " in x]
    assert len(lines) == 2
    first = stock_noise.settings(1)[0]["params"]
    assert lines[0].startswith("  [1/2] rule 0:") and f"{first['windows_per_year']} windows a year" in lines[0]
    for word in ("seed", "mean", " t ", "twin p", "passed", " s)"):
        assert word in lines[0], word


# ================================================================================================== the command line
def test_plain_noise_test_is_unchanged_and_stocks_goes_to_the_driver(monkeypatch, capsys):
    called = {}
    monkeypatch.setattr(runner, "noise_test", lambda n=200, seed=0: called.setdefault("fund", n) and {"ok": True})
    monkeypatch.setattr(stock_noise, "run", lambda n, n_twins: called.setdefault("stocks", (n, n_twins)) and
                        {"ok": True, "rows": []})
    assert cli.main(["noise-test"]) == 0 and called == {"fund": 200}
    assert cli.main(["noise-test", "--n", "50"]) == 0 and called == {"fund": 200}   # setdefault keeps the first
    called.clear()
    assert cli.main(["noise-test", "--n", "50"]) == 0 and called == {"fund": 50}
    called.clear()
    assert cli.main(["noise-test", "--stocks"]) == 0 and called == {"stocks": (200, 100)}
    called.clear()
    assert cli.main(["noise-test", "--stocks", "--n", "3", "--twins", "7"]) == 0 and called == {"stocks": (3, 7)}
    called.clear()
    assert cli.main(["noise-test", "--twins", "7"]) == 2 and called == {}
