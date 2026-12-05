"""Tests added after the mutation pass on the stock gates (2026-12-04). Paper research only; made-up markets.

72 single-edit mutants of the branch were run against the independent spec tests and the builder's tests; 69 were
killed. These two tests kill the three survivors:
  - the card runner's twins: a different seed, or the volatility quintiles measured on the scored stretch alone instead
    of with history (conventions 1.7), changed G3's p-value without any test noticing (SPEC section 4, step 3);
  - verdict_replication passing a list that is not three passed gates (equivalent for the lists replication_stocks
    makes, pinned anyway).
"""
from __future__ import annotations

from qlab.research import gates, league4, runner
from tests.test_stock_runner import sandbox  # noqa: F401  (the fixture)


def test_the_baseline_asks_for_500_stock_swap_twins_seed_3_with_history_and_the_look_ahead_test(sandbox, monkeypatch):  # noqa: F811
    calls, real = [], league4.run_scored

    def spy(*args, **kwargs):
        calls.append((args[1], kwargs))
        return real(*args, **kwargs)

    monkeypatch.setattr(league4, "run_scored", spy)
    runner.run_prelock("H950")
    kind, kw = calls[0]
    assert kind == "stock_swap"
    assert kw["n_twins"] == 500 and kw["seed"] == 3
    assert kw["twin_vol_history"] is True and kw["check_leak"] is True


def test_verdict_replication_needs_all_three_gates_to_pass():
    base = [{"gate": c, "name": c, "passed": True, "value": "", "need": "", "note": ""} for c in ("R1", "R2", "R3")]
    assert gates.verdict_replication(base) == "PASSED_REPLICATION"
    for i in range(3):
        odd = [dict(g) for g in base]
        odd[i]["passed"] = None
        assert gates.verdict_replication(odd) == "FAILED_REPLICATION"
        assert gates.verdict_replication(base[:i] + base[i + 1:]) == "FAILED_REPLICATION"
