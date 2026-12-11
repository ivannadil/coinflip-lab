"""Regression tests for the improvement bank's OPEN fix-lane entries (research/bank/bank.yaml).

Each test states the behaviour the fix must produce and is marked xfail(strict=True) while its entry is open: it
fails today because the flaw is still there, so the suite stays green, and the moment a fix makes it pass, strict
xfail turns that into a failure until the marker is removed and the entry is closed as fixed. Written by the weekly
research sprint of 2026-12-12 (run 2026-12-11), which never edits live code: the fixes are for a session the owner
watches.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from qlab import cal
from qlab.optionsbot import engine

from .optionsbot_fixtures import make_bot, run_days

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.xfail(strict=True, reason="bank B033 (open): the options bot's weekly summary counts the baselines' fill "
                                        "checks only, so a neighbour's failed check never reaches Discord")
def test_the_week_reports_a_neighbours_failed_fill_check(tmp_path):
    bot, m, note = make_bot(tmp_path)
    try:
        days = [f"{d:%Y-%m-%d}" for d in cal.sessions("2026-12-07", "2026-12-11")]
        run_days(bot, m, days[:-1])
        with bot.ledger.tx() as con:          # a neighbour's sale that every real trade in the window was below
            bot.ledger.put_fill_check(con, "2026-12-08", "O02.n2", engine.occ_symbol("SPY", "2026-12-09", "P", 600.0),
                                      "sell", 0.22, "fail", 0.17, 0.21, 76)
        run_days(bot, m, days[-1:])
        week = next(b for _, t, b in note.sent if t.endswith("the week to 2026-12-11"))
        o02 = week.split("O02 UNPROVEN", 1)[1]
        lines = [ln for ln in o02.splitlines() if "fill check" in ln]
        assert any(re.search(r"neighbour", ln) and re.search(r"\b1 failed\b", ln) for ln in lines), lines
    finally:
        bot.close()


@pytest.mark.xfail(strict=True, reason="bank B034 (open): the evening review's step 3 does not say that its four bots "
                                        "are fund bots, and its notes of 2026-12-10 and 12-11 called them stock bots")
def test_the_evening_review_names_the_fund_bots_and_says_the_stock_bot_is_not_covered():
    text = (ROOT / "prompts" / "evening-review.md").read_text()
    step3 = text.split("\n3.", 1)[1].split("\n4.", 1)[0]
    assert re.search(r"fund bots?", step3), "step 3 should call H004, H007 and their controls the fund bots"
    assert re.search(r"stock bot", step3) and re.search(r"(not|never)[^.]*stock bot|stock bot[^.]*(not|never)", step3), \
        "step 3 should say the stock bot D09 is not covered by `qlab status`, so a note never says it held nothing"
