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
from .test_stockbot import costs, research, ten_days  # noqa: F401  (fixtures for B035's test)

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


@pytest.mark.xfail(strict=True, raises=TypeError,
                   reason="bank B035 (open): a stock bought at the close with no official close is stored with no "
                          "entry price, and the next session's OPEN_BOOK fails in Ledger.set_positions")
def test_the_session_after_a_missing_official_close_opens(tmp_path, ten_days, research, costs):  # noqa: F811
    import shutil

    import numpy as np
    import pandas as pd

    from qlab.stockbot import bot as sb
    from qlab.stockbot import clock

    from .test_stockbot import FakeNotifier, _config, _run_days

    t20, t23 = "2026-11-20", "2026-11-23"

    def at(day, phase):
        return clock.times(pd.Timestamp(day))[phase] + pd.Timedelta(minutes=1)

    class NoClose(sb.ReplayProvider):
        """The replay provider with no official close for one key on 2026-11-20."""

        def __init__(self, research, key):
            super().__init__(research)
            self.key = key

        def close_panel(self, bot, session, keys, now=None):
            p = super().close_panel(bot, session, keys, now)
            if pd.Timestamp(session).normalize() == pd.Timestamp(t20):
                p.C[int(p.days.get_loc(pd.Timestamp(t20))), list(p.keys).index(self.key)] = np.nan
            return p

    shutil.copytree(ten_days, tmp_path / "A")
    bot = sb.StockBot(_config(("D09",), unproven=()), sb.BotPaths(tmp_path / "A"), FakeNotifier(),
                      sb.ReplayProvider(research), costs=costs)
    try:
        _run_days(bot, ["2026-11-19"])
        for phase in ("OPEN_BOOK", "DECIDE"):
            bot.run_phase(t20, phase, at(t20, phase))
        held = set(bot.ledger.positions("D09", "rule"))
        bought = sorted(k for k, v in bot.ledger.targets(t20, "D09", "rule").items() if v[0] > 0 and k not in held)
        bot.provider = NoClose(research, bought[0])
        for phase in ("CLOSE_BOOK", "REFRESH", "CHECK"):
            bot.run_phase(t20, phase, at(t20, phase))
        bot.provider = sb.ReplayProvider(research)
        assert bot.run_phase(t23, "OPEN_BOOK", at(t23, "OPEN_BOOK")).get("status") == "DONE"
    finally:
        bot.close()
