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


# --- added by the weekly research sprint of 2026-12-19 (entries B038 and B039; it never edits live code) -----------

def _h004_entry():
    import yaml
    bots = yaml.safe_load((ROOT / "config" / "bots.yaml").read_text())
    rows = bots["bots"] if isinstance(bots, dict) else bots
    return next(b for b in rows if b["id"] == "h004_month_end_rebalancing_flow_v1")


@pytest.mark.skipif(not (ROOT / "data" / "cache" / "daily" / "SPY.csv.gz").exists(), reason="no daily data cache")
@pytest.mark.xfail(strict=True, reason="bank B038 (open): the monitor counts the first live session's night segment, "
                                        "which began at a close before the promotion (H004: Fri 2026-11-20 close to "
                                        "Mon 11-23 open, +4.97%)")
def test_the_monitor_does_not_count_a_night_that_began_before_the_promotion(monkeypatch):
    from qlab.research import monitor
    real = monitor.panel_for
    monkeypatch.setattr(monitor, "panel_for", lambda s, syms, end: real(s, syms, "2026-12-18"))
    out = monitor.check_bot(_h004_entry(), n_boot=200)
    # promoted 2026-11-22 01:34 UTC (Saturday 11-21 Pacific): the weekend night is not the live bot's
    assert out["realised"] < 0.03, out["realised"]


def _dividends_booked(bot, session):
    return [e for e in bot.ledger.events(session=session) if e["kind"] == "dividend"]


@pytest.mark.xfail(strict=True, reason="bank B039 (open): a daily-file row for the ex-date that still reads 0 is taken "
                                        "as no dividend for good, as on 2026-12-18 ($2.337 never booked)")
def test_a_dividend_the_file_first_shows_as_zero_is_booked_once_it_appears(tmp_path):
    from .optionsbot_fixtures import FakeMarket
    m = FakeMarket(dividends={"2026-12-09": 0.0})
    m.guess = {"2026-12-09": 1.90}                     # Alpaca's corporate actions already know it
    bot, m, note = make_bot(tmp_path, m)
    try:
        run_days(bot, m, ["2026-12-07", "2026-12-08", "2026-12-09"])
        m.dividends[pd_ts("2026-12-09")] = 1.90       # the next refresh fills the file's dividend column
        run_days(bot, m, ["2026-12-10", "2026-12-11"])
        assert _dividends_booked(bot, "2026-12-09"), "the controls that held SPY never got the 12-09 dividend"
    finally:
        bot.close()


def pd_ts(text):
    import pandas as pd
    return pd.Timestamp(text)
