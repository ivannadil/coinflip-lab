"""A promoted bot's rules are frozen, and this is where that is checked.

If this test fails, strategy code that a listed bot uses was changed. Do not "fix" the
fingerprint: put the code back, and write the new idea as a new strategy class with its
own hypothesis card. Synthetic prices are used only to make the check repeatable.
"""
from __future__ import annotations

from pathlib import Path

import yaml

from qlab.research import promote

ROOT = Path(__file__).resolve().parents[1]


def test_every_listed_bot_still_decides_what_it_decided_when_promoted():
    report = promote.frozen_report(ROOT / "config" / "bots.yaml")
    assert "not sealed" not in report.values(), f"run `qlab promote --seal`: {report}"
    changed = [bot_id for bot_id, state in report.items() if state != "unchanged"]
    assert not changed, (f"the rules of {changed} changed since promotion. Restore the strategy code; a changed "
                         "rule is a new hypothesis with a new card, class and bot id.")


def test_fingerprint_is_stable_and_sees_a_change():
    entry = {"id": "x", "strategy": "month_end_window", "params": {"symbol": "TLT", "window": 3, "skip_last": 0}}
    sha = promote.behaviour_sha(entry)
    assert sha == promote.behaviour_sha(dict(entry)) and len(sha) == 16                  # repeatable
    assert sha != promote.behaviour_sha({**entry, "params": {**entry["params"], "window": 4}})      # other rules
    assert sha != promote.behaviour_sha({**entry, "params": {**entry["params"], "symbol": "IEF"}})  # other asset
    twin = {**entry, "stage": "control", "control": {"mode": "auto", "seed": 12}}
    assert promote.behaviour_sha(twin) != sha                                            # the coin-flip twin is its own thing
    assert promote.behaviour_sha(twin) != promote.behaviour_sha({**twin, "control": {"mode": "auto", "seed": 13}})


def test_fingerprint_sees_a_code_change(monkeypatch):
    from qlab.strategies import incubator

    entry = {"id": "x", "strategy": "month_end_window", "params": {"symbol": "TLT", "window": 3, "skip_last": 0}}
    before = promote.behaviour_sha(entry)
    original = incubator.MonthEndWindow.weights

    def edited(self, panel):                     # someone "improves" a promoted rule: out one session early
        wn, wd = original(self, panel)
        return wn, wd.shift(-1).fillna(0.0)

    monkeypatch.setattr(incubator.MonthEndWindow, "weights", edited)
    assert promote.behaviour_sha(entry) != before


def test_seal_fills_gaps_and_never_overwrites(tmp_path, monkeypatch):
    bots = tmp_path / "bots.yaml"
    bots.write_text(yaml.safe_dump({"bots": [
        {"id": "a", "strategy": "month_end_window", "params": {"symbol": "TLT", "window": 3, "skip_last": 0}, "stage": "shadow"},
        {"id": "b", "strategy": "month_end_window", "params": {"symbol": "TLT", "window": 3, "skip_last": 0},
         "stage": "shadow", "behaviour_sha": "0000000000000000"}]}))
    monkeypatch.setattr(promote, "BOTS_FILE", bots)
    assert promote.frozen_report(bots) == {"a": "not sealed", "b": "CHANGED"}
    assert promote.seal() == ["a"]
    assert promote.frozen_report(bots) == {"a": "unchanged", "b": "CHANGED"}     # a wrong fingerprint stays wrong
    assert promote.seal() == []
