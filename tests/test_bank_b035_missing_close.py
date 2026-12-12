"""Regression test for improvement-bank entry B035 (research/bank/bank.yaml), open.

As in tests/test_bank_open_fixes.py, the test states the behaviour the fix must produce and is marked
xfail(strict=True) while the entry is open: it fails today because the flaw is still there, and the moment a fix makes
it pass, strict xfail turns that into a failure until the marker is removed and the entry is closed as fixed. It has a
file of its own because it was found during D09's paper-stage build, which adds test files and edits none
(research/drafts/d09-paper/SPEC.md section 10).
"""
from __future__ import annotations

import pytest

from .test_stockbot import costs, research, ten_days  # noqa: F401  (fixtures)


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
