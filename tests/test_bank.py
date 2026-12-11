"""The improvement bank's guard (qlab/research/bank.py, research/bank/README.md): the real register keeps the bank's
rules, and each rule is enforced (one broken entry at a time)."""
from __future__ import annotations

import copy
from pathlib import Path

import pytest

from qlab.research import bank

ROOT = Path(__file__).resolve().parents[1]
DATA = {"spent": [{"id": "top200-2016-2019", "spent_for": ["D09"]}, {"id": "top200-2022-2026", "spent_for": ["D09"]}],
        "fresh": [{"id": "ranks201-400-2016-2026"}, {"id": "live-from-2026-11-30"}]}
FIX = {"id": "B900", "lane": "fix", "opened": "2026-11-30", "source": "a test", "what_went_wrong": "x",
       "one_change": "y", "touches": ["code:qlab/stockbot/bot.py"],
       "test": "tests/test_bank.py::test_the_real_register_keeps_the_banks_rules", "status": "fixed",
       "closed": "2026-11-30"}
RULE = {"id": "R900", "lane": "rule", "opened": "2026-11-30", "rule": "D09", "one_change": "z",
        "touches": ["params.hold_sessions"], "mechanism": "because", "mechanism_date": "2026-11-30",
        "motivated_by": ["top200-2016-2019"], "test_data": ["ranks201-400-2016-2026"], "status": "idea", "trials": 0}
WATCH = {"id": "W900", "lane": "watch", "opened": "2026-11-30", "source": "live", "observed": "a bad week",
         "sessions": 5, "status": "watching"}
EVIDENCE = {"id": "E900", "lane": "evidence", "opened": "2026-11-30", "rule": "D09", "test_data": "ranks201-400-2016-2026",
            "question": "q", "plan": "p", "looks": 0, "status": "waiting"}


def _problems(*entries):
    return bank.check([copy.deepcopy(e) for e in entries], DATA, ROOT)


def test_the_real_register_keeps_the_banks_rules():
    entries, data = bank.load(ROOT / "research" / "bank" / "bank.yaml"), bank.load_data(ROOT / "research" / "bank" /
                                                                                          "spent-data.yaml")
    assert bank.check(entries, data, ROOT) == []
    assert {e["lane"] for e in entries} == set(bank.LANES)
    fixes = [e for e in entries if e["lane"] == "fix"]
    assert len(fixes) >= 20 and all(e["status"] in ("fixed", "open") for e in fixes)
    # An open fix (since 2026-12-11: B033, B034) waits for a session the owner watches; its regression test already
    # exists (bank.check above refuses a missing one) and is marked xfail(strict=True) until the fix lands.
    for e in fixes:
        if e["status"] == "open":
            file, name = e["test"].split("::", 1)
            text = (ROOT / file).read_text()
            assert f"def {name}(" in text and "xfail(strict=True" in text.split(f"def {name}(")[0].rsplit("\ndef ", 1)[-1]


def test_well_formed_entries_pass():
    assert _problems(FIX, RULE, WATCH, EVIDENCE) == []


@pytest.mark.parametrize("change, expect", [
    ({"test": "tests/test_bank.py::test_no_such_test"}, "does not exist"),
    ({"touches": ["params.hold_sessions"]}, "never the rule"),
    ({"status": "fixed", "closed": None}, "closed date"),
    ({"id": "R901"}, "id starts with B"),
    ({"status": "done"}, "status"),
])
def test_a_fix_needs_a_real_test_and_never_touches_the_rule(change, expect):
    assert any(expect in p for p in _problems({**FIX, **change}))


@pytest.mark.parametrize("change, expect", [
    ({"touches": ["params.hold_sessions", "params.picks_per_session"]}, "one change per entry"),
    ({"touches": ["code:qlab/stocks/rules.py"]}, "one param"),
    ({"test_data": ["top200-2022-2026"]}, "spent for D09"),
    ({"test_data": ["ranks201-400-2016-2026"], "motivated_by": ["ranks201-400-2016-2026"]}, "also suggested"),
    ({"motivated_by": ["live-from-2026-11-30"], "test_data": ["ranks201-400-2016-2026"], "observed_sessions": 12},
     "watch lane"),
    ({"status": "testing", "tested": "2026-11-29", "trials": 1}, "written after the test"),
    ({"status": "testing", "trials": 1}, "tested date"),
    ({"mechanism": ""}, "lacks mechanism"),
])
def test_a_rule_change_is_one_change_with_its_reason_first_on_data_it_was_never_judged_on(change, expect):
    assert any(expect in p for p in _problems({**RULE, **change})), _problems({**RULE, **change})


def test_the_bar_for_adopting_a_change_rises_with_every_trial():
    tried = [{**RULE, "id": f"R9{i:02d}", "status": "rejected", "tested": "2026-12-01", "trials": 1}
             for i in range(3)]
    h = bank.hurdle(tried, "D09", ROOT)
    assert h["trials_so_far"] == 3 and h["p_at_most"] == pytest.approx(0.05 / 4) and h["t_at_least"] == 3.0
    good = {**RULE, "id": "R950", "status": "adopted", "tested": "2026-12-01", "trials": 1, "p_value": 0.01, "t": 3.2,
            "neighbours_ok": True}
    assert _problems(*tried, good) == []                                     # 0.01 <= 0.05 / 4
    assert any("above the bar" in p for p in _problems(*tried, {**good, "p_value": 0.02}))
    assert any("t-hurdle" in p for p in _problems(*tried, {**good, "t": 2.5}))
    assert any("neighbours" in p for p in _problems(*tried, {**good, "neighbours_ok": False}))


def test_a_watch_item_is_promoted_only_after_sixty_sessions_and_evidence_is_looked_at_once():
    early = {**WATCH, "status": "promoted", "promoted_to": "R900", "sessions": 20}
    assert any("fewer than 60 sessions" in p for p in _problems(RULE, early))
    assert _problems(RULE, {**early, "sessions": 61}) == []
    assert any("rule-lane entry" in p for p in _problems({**early, "sessions": 61, "promoted_to": "B900"}, FIX))
    assert any("never seen" in p for p in _problems({**EVIDENCE, "test_data": "top200-2016-2019"}))
    assert any("looked at once" in p for p in _problems({**EVIDENCE, "looks": 2}))
    assert any("needs its result" in p for p in _problems({**EVIDENCE, "status": "done", "looks": 1}))


def test_ids_are_unique():
    assert any("used twice" in p for p in _problems(FIX, {**FIX}))


def test_incidents_no_entry_has_taken_up_are_listed(tmp_path):
    from qlab.stockbot.ledger import Ledger
    led = Ledger(tmp_path / "state.db")
    try:
        led.incident("2026-12-01", "check:mismatch", "the live decision differed", {"x": 1})
        led.incident("2026-12-02", "error:REFRESH", "REFRESH raised", {})
        assert not led.incident("2026-12-02", "error:REFRESH", "REFRESH raised", {})      # once per cause and session
    finally:
        led.close()
    entries = [{**FIX, "incidents": ["2026-12-01:check:mismatch"]}]
    left = bank.incidents_untaken(entries, tmp_path / "state.db")
    assert [(r["session"], r["cause"]) for r in left] == [("2026-12-02", "error:REFRESH")]
    assert bank.incidents_untaken(entries, tmp_path / "missing.db") == []


def test_a_later_trial_does_not_unadopt_an_earlier_change_and_looked_at_data_is_spent():
    adopted = {**RULE, "id": "R960", "status": "adopted", "tested": "2026-12-01", "trials": 1, "p_value": 0.04,
               "t": 3.2, "neighbours_ok": True}
    later = {**RULE, "id": "R961", "status": "rejected", "tested": "2026-12-02", "trials": 1,
             "test_data": ["live-from-2026-11-30"]}
    assert _problems(adopted, later) == []                     # its bar was 0.05 / 1 when it was adopted
    # after E900 has looked at the fresh stocks for D09, no later change of D09 may be tested on them, wherever the
    # change stands in the register; a change tested on them before that look is not affected
    looked = {**EVIDENCE, "looks": 1, "status": "done", "result": "p 0.2", "looked": "2026-12-01"}
    assert _problems(looked) == []
    assert any("spent for D09" in p for p in _problems(looked, {**RULE, "id": "R962"}))
    assert any("spent for D09" in p for p in _problems({**RULE, "id": "R962"}, looked))
    # a change tested on those stocks before the evidence look is itself fine, but then the look is not on data the
    # rule has never seen
    before = {**RULE, "id": "R963", "status": "rejected", "tested": "2026-11-30", "trials": 1}
    probs = _problems(before, looked)
    assert not any(p.startswith("R963") for p in probs) and any(p.startswith("E900") and "never seen" in p for p in probs)
    after = {**RULE, "id": "R964", "status": "rejected", "tested": "2026-12-02", "trials": 1}
    assert any("spent for D09" in p for p in _problems(looked, after))
    assert any("needs its date" in p for p in _problems({**EVIDENCE, "looks": 1, "status": "done", "result": "x"}))


def test_a_rule_gets_at_most_five_tested_changes():
    tried = [{**RULE, "id": f"R97{i}", "status": "rejected", "tested": "2026-12-01", "trials": 1} for i in range(5)]
    assert _problems(*tried) == []
    assert bank.hurdle(tried, "D09", ROOT)["changes_left"] == 0
    sixth = {**RULE, "id": "R979", "status": "rejected", "tested": "2026-12-01", "trials": 1}
    assert any(p.startswith("R979") and "stops at 5" in p for p in _problems(*tried, sixth))
    assert bank.hurdle(tried[:2] + [RULE], "D09", ROOT)["changes_left"] == 3       # an untested idea uses none
