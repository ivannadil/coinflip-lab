"""D09's paper stage, areas F and G: messages, status and commands (SPEC sections 3.7, 6, 7 and 9.F to 9.G, tests T40
to T48). Blind tests.

Written from research/drafts/d09-paper/SPEC.md as committed at 648ca9e and from the code and tests of main 9b93c30,
never from the build. Templates the SPEC wraps across lines are read with each break as one space (SPEC 6).

How the SPEC was read where it is open:
  - messages.mirror_decide_lines(report) takes "the dict send_for_decision returns", whose keys the SPEC does not
    give, so example 3 cannot be built by hand; its template is checked on the bot's own reports in
    tests/test_d09_paper_spec_mirror.py (T25, T27, T28, the dry runs, "sent nothing").
  - mirror_close_lines(rows) is given rows as the mirror_orders table holds them (dicts of its columns).
  - stage_change's titles are checked on the bot's own stage changes (T3, T5, T8, T15, T21 and here), and the
    `owner` kind, whose body needs only the words, directly.
  - T46's "moves to the paper stage from 2026-11-19" is looked for in what the command printed or posted: 7.1 says it
    prints the message body (the title carries those words) and posts through the live notifier.

Offline and in temporary folders only: see tests/_d09_paper_spec_support.py.
"""
from __future__ import annotations

import argparse
import dataclasses
import re

import pandas as pd
import pytest

from qlab.execution.alpaca_paper import AlpacaPaper
from qlab.stockbot import bot as sb
from qlab.stockbot import clock, messages

from ._d09_paper_spec_support import (D09_LABEL, D09_TITLE, FAKE_KEY, FAKE_SECRET, FIVE, NY, WORDS, Book, FakeAlpaca,
                                      bot_at, cfg, copy_book, copy_ledger, five_days, mirror_mod, money,
                                      network_tripwire, never_the_real_env, no_live_notifier, ns,  # noqa: F401
                                      promote, query, shadow)
from .test_stockbot import _config, _run_days, costs, research, ten_days  # noqa: F401

T19 = "2026-11-19"
LABEL_T3 = "D09 is UNPROVEN (failed these tests in the final: t of at least 3)."


@pytest.fixture
def B(tmp_path, ten_days, research, costs):
    b = promote(tmp_path / "B", ten_days, research, costs)
    yield b
    b.close()


@pytest.fixture
def A(tmp_path, ten_days, research, costs):
    a = shadow(tmp_path / "A", ten_days, research, costs)
    yield a
    a.close()


def _rules():
    """The rules of _config(("D08", "D09")) in the existing tests: D09 labelled UNPROVEN (SPEC 6.1 example 1)."""
    return _config(("D08", "D09")).rules


# ===================================================================================================== T40, T41
def test_T40_examples_1_and_2_of_the_paper_decide_message():
    """T40 (SPEC 6.1), examples 1 and 2 exactly."""
    from qlab.stockbot.messages import decide_paper, PREFIX_PAPER
    rules = _rules()
    d09 = rules[1]
    assert messages.PREFIX == "Stock bot [SHADOW]" and PREFIX_PAPER == "Stock bot [PAPER]"
    sev, title, body = decide_paper("2026-11-25", d09, [("GEV", "fell most against its sector over trading "
                                                                          "hours")],
                                             [("CRWD", "its holding period ended")], 20, None, rules,
                                             mirror_lines=["Alpaca paper mirror: off."])
    assert sev == "INFO"
    assert title == "Stock bot [PAPER]: D09 UNPROVEN (failed these tests in the final: t of at least 3), orders for the close, 2026-11-25"
    assert body == ("Buy orders for the closing auction (1):\n"
                    "  GEV: fell most against its sector over trading hours\n"
                    "Sell orders for the closing auction (1):\n"
                    "  CRWD: its holding period ended\n"
                    "Holding 20 after the close.\n"
                    "These orders are in the lab's own paper simulator and fill at the official close.\n"
                    "Alpaca paper mirror: off.\n"
                    "\n"
                    "D09 is UNPROVEN (failed these tests in the final: t of at least 3).")
    sev, title, body = decide_paper("2026-11-25", d09, [], [], 19,
                                             "the sector fund XLE has no bar or open today", rules,
                                             mirror_lines=["Alpaca paper mirror: off."])
    assert sev == "WARNING"
    assert title == "Stock bot [PAPER]: D09 UNPROVEN (failed these tests in the final: t of at least 3), orders for the close, 2026-11-25"
    assert body == ("No new entries today: the sector fund XLE has no bar or open today.\n"
                    "No orders today. Holding 19 after the close.\n"
                    "Alpaca paper mirror: off.\n"
                    "\n"
                    "D09 is UNPROVEN (failed these tests in the final: t of at least 3).")


def test_T40_the_paper_decide_message_with_buys_only_and_without_mirror_lines():
    """SPEC 6.1 body lines 3 and 4: only the sections that have orders; no mirror lines when none are given."""
    from qlab.stockbot.messages import decide_paper
    rules = _rules()
    _, _, body = decide_paper("2026-11-25", rules[1], [("GEV", "r1"), ("GOOG", "r2")], [], 20, None, rules)
    assert body == ("Buy orders for the closing auction (2):\n  GEV: r1\n  GOOG: r2\nHolding 20 after the close.\n"
                    "These orders are in the lab's own paper simulator and fill at the official close.\n\n" + LABEL_T3)
    _, _, body = decide_paper("2026-11-25", rules[0], [], [("CRWD", "r3")], 18, "x", rules)
    assert body.startswith("No new entries today: x.\nSell orders for the closing auction (1):\n  CRWD: r3\nHolding 18")


def test_T41_example_4_of_the_paper_close_message():
    """T41 (SPEC 6.2), example 4 exactly."""
    from qlab.stockbot.messages import close_book_paper
    rules = _rules()
    per_rule = {"D09": {"bought": [("GEV", 600.0)], "sold": [("CRWD", 52.0)], "expired": [], "pnl": -12.5,
                        "ret": -0.0025, "equity": 4987.5, "control_pnl": 3.0, "control_ret": 0.0006,
                        "control_equity": 5003.0, "held": ["GEV", "GOOG"], "paper_error": None}}
    sev, title, body = close_book_paper("2026-11-25", per_rule, rules)
    assert sev == "INFO" and title == "Stock bot [PAPER]: the close, 2026-11-25"
    assert body == ("D09 UNPROVEN (failed these tests in the final: t of at least 3):\n"
                    "  orders filled at the close, bought 1: GEV $600.00\n"
                    "  orders filled at the close, sold 1: CRWD $52.00\n"
                    "  today -12.50 dollars (-0.25%), equity $4,987.50; coin-flip control +3.00 (+0.06%), equity "
                    "$5,003.00\n"
                    "  holding 2: GEV, GOOG\n"
                    "\n"
                    "D09 is UNPROVEN (failed these tests in the final: t of at least 3).")


def test_T41_the_close_messages_other_lines():
    """SPEC 6.2 lines 4 to 6 and the mirror lines: an expired order, no orders, a paper error."""
    from qlab.stockbot.messages import close_book_paper
    rules = _rules()
    base = {"bought": [], "sold": [], "expired": [], "pnl": 0.0, "ret": 0.0, "equity": 5000.0, "control_pnl": 0.0,
            "control_ret": 0.0, "control_equity": 5000.0, "held": [], "paper_error": None}
    today = ("  today +0.00 dollars (+0.00%), equity $5,000.00; coin-flip control +0.00 (+0.00%), equity $5,000.00\n"
             "  holding 0")
    _, _, body = close_book_paper("2026-11-25", {"D09": base}, rules)
    assert body == f"D09 UNPROVEN (failed these tests in the final: t of at least 3):\n  no orders at the close\n{today}\n\n{LABEL_T3}"
    x = dict(base, expired=[("NVDA", "no official close today")], paper_error="disk full")
    _, _, body = close_book_paper("2026-11-25", {"D09": x}, rules, mirror_lines=["M1", "M2"])
    assert body == ("D09 UNPROVEN (failed these tests in the final: t of at least 3):\n"
                    "  order not filled: NVDA (no official close today)\n"
                    "  the paper book could not be updated (disk full); it is tried again at the self-check\n"
                    f"{today}\nM1\nM2\n\n{LABEL_T3}")


def _row(side, ticker, qty, exact, filled, avg, close, slip, model, status) -> dict:
    """A mirror_orders row (SPEC 5.4's columns) as the mirror keeps it."""
    return {"client_order_id": f"qlab-D09-20261125-DECIDE-{ticker}", "sim_order_id": f"D09:2026-11-25:DECIDE:{ticker}",
            "epoch": 1, "bot_id": "D09", "session": "2026-11-25", "symbol": ticker, "ticker": ticker, "side": side,
            "qty": qty, "exact_qty": exact, "ref_price": close, "status": status, "why": "", "broker_id": "b-1",
            "sent_at": "2026-11-25T20:48:01+00:00", "filled_qty": filled, "filled_avg_price": avg,
            "official_close": close, "slippage_bps": slip, "model_bps": model,
            "updated_at": "2026-11-25T21:21:00+00:00"}


def test_T41_example_5_of_the_mirrors_close_lines():
    """T41 (SPEC 6.2), example 5 exactly, with the rows as the mirror_orders table holds them."""
    from qlab.stockbot.messages import mirror_close_lines
    rows = [_row("buy", "SNDK", 26, 26.77, 26.0, 89.91, 89.83, 8.906, 2.3, "filled"),
            _row("buy", "LRCX", 6, 6.40, 3.0, 150.10, 150.00, 6.667, 1.8, "canceled"),
            _row("sell", "COIN", 12, None, 0.0, None, None, None, None, "canceled")]
    assert mirror_close_lines(rows) == [
        "Alpaca paper mirror, its fills (Alpaca fills paper closing orders at its own quote near the close, "
        "not at the auction price, so this is a rough check):",
        "  buy SNDK: 26 of 26 at $89.91; official close $89.83: 8.9 bp worse; the model charges 2.3 bp",
        "  buy LRCX: 3 of 6 at $150.10; official close $150.00: 6.7 bp worse; the model charges 1.8 bp "
        "(a partial fill)",
        "  sell COIN: not filled (canceled)",
        "  whole shares left 1.17 share(s) of 5 times the book unbought (about $129.17 at the close)"]
    assert mirror_close_lines(rows, scale=5) == mirror_close_lines(rows)


def test_T41_the_mirrors_close_lines_other_cases():
    """SPEC 6.2: nothing when no row was sent; `better` and `level`; a fill not reported yet; no gap line without a
    sent buy."""
    from qlab.stockbot.messages import mirror_close_lines
    unsent = dict(_row("buy", "AZO", 0, 0.7, None, None, None, None, None, "not_sent"), why="x")
    assert mirror_close_lines([unsent]) == []
    rows = [_row("sell", "COIN", 12, None, 12.0, 52.20, 52.10, -19.2, 2.0, "filled"),
            _row("sell", "WDC", 5, None, 5.0, 210.0, 210.0, 0.0, 2.0, "filled"),
            _row("sell", "MU", 7, None, 0.0, None, None, None, None, "new")]
    lines = mirror_close_lines(rows)
    assert lines[1:] == ["  sell COIN: 12 of 12 at $52.20; official close $52.10: 19.2 bp better; the model charges 2.0 bp",
                         "  sell WDC: 5 of 5 at $210.00; official close $210.00: 0.0 bp level; the model charges 2.0 bp",
                         "  sell MU: no fill reported yet (status new); checked again at the self-check"]


# ===================================================================================================== T42, T43
WEEKLY_SUMMARY = {
    "week": ["2026-11-16", "2026-11-17", "2026-11-18", "2026-11-19", "2026-11-20"],
    "clean": {"sessions": 15, "clean": 15, "clean_in_a_row": 15},
    "suspended": {"session": "2026-11-18", "rule": "D09", "why": "a stop rule (test)"},
    "rules": {"D09": {"growth": 0.0123, "control_growth": -0.004, "sessions": 15, "equity": 10123.0,
                      "twins": {"p_value": 0.21, "percentile": 79.0, "applicable": True},
                      "stop": ["it lost 12.0% over ten sessions (the flag is at 11.5%)"]},
              "D08": {"growth": 0.0, "control_growth": 0.001, "sessions": 15, "equity": 5000.0,
                      "twins": {"error": "boom"}, "stop": []}},
    "checks_matched": 4, "checks": 5}
# messages.weekly of main 9b93c30 on WEEKLY_SUMMARY, captured before the build; the label has its words of 2026-12-24
WEEKLY_SHADOW = (
    "INFO", "Stock bot [SHADOW]: the week to 2026-11-20",
    "D08, 15 session(s) since the start:\n  the bot +0.00% (equity $5,000.00); its coin-flip control +0.10%\n  the "
    "test against 500 random twins could not run this week (boom)\nD09 UNPROVEN (failed these tests in the final: t of at least 3), 15 "
    "session(s) since the start:\n  the bot +1.23% (equity $10,123.00); its coin-flip control -0.40%\n  against 500 "
    "random twins with the same trades: it did better than 79% of them (p = 0.21). Proof needs 95% or more, held for "
    "years: at the backtest's edge, telling skill from luck takes about nine years of live data, so this is for "
    "watching.\n  stop-rule warning: it lost 12.0% over ten sessions (the flag is at 11.5%)\nSelf-checks this week: 4 "
    "of 5 matched a replay on the stored data. Clean sessions in a row: 15 (ten are needed before paper).\nSUSPENDED "
    "since 2026-11-18: a stop rule (test). Exits only until the owner restarts it.\n\nD09 is UNPROVEN (failed these "
    "tests in the final: t of at least 3).")


def test_T42_the_week_in_stage_paper():
    """T42 (SPEC 6.4)."""
    from qlab.stockbot.messages import PREFIX_PAPER
    rules = cfg().rules
    summary = {"rules": {}, "clean": {"sessions": 15, "clean": 15, "clean_in_a_row": 15}, "checks_matched": 5,
               "checks": 5, "suspended": None}
    paper = {"since": "2026-11-19", "placed": 10, "filled": 10, "not_filled": 0, "sessions": 5, "matched": 5,
             "mirror": None}
    sev, title, body = messages.weekly("2026-11-20", summary, rules, prefix=PREFIX_PAPER, paper=paper)
    lines = body.split("\n")
    assert title == "Stock bot [PAPER]: the week to 2026-11-20"
    assert any(x.endswith("Clean sessions in a row: 15 (paper stage since 2026-11-19).") for x in lines)
    assert "Clean sessions in a row: 15 (paper stage since 2026-11-19)." in body
    assert ("Paper orders this week: 10 placed, 10 filled, 0 not filled; the paper book matched the shadow book on 5 of "
            "5 session(s).") in lines
    assert "Alpaca paper mirror this week: off." in lines
    assert "ten are needed before paper" not in body


def test_the_shadow_week_message_is_byte_identical_to_todays():
    """SPEC 6: weekly's shadow output is exactly its text on main 9b93c30 (captured before the build)."""
    assert messages.weekly("2026-11-20", WEEKLY_SUMMARY, _rules()) == WEEKLY_SHADOW
    assert messages.PREFIX == "Stock bot [SHADOW]"


def test_the_paper_prefix_changes_only_the_title():
    """SPEC 6: alert, open_book, portfolio and weekly gain prefix=PREFIX (keyword-only); without it their output is
    today's, and with prefix=PREFIX_PAPER only the title's prefix changes."""
    from qlab.stockbot.messages import PREFIX_PAPER
    rules = _rules()
    sev, title, body = messages.weekly("2026-11-20", WEEKLY_SUMMARY, rules, prefix=PREFIX_PAPER)
    assert title == "Stock bot [PAPER]: the week to 2026-11-20" and body == WEEKLY_SHADOW[2]
    a = messages.alert("WARNING", "no new entries on 2026-11-25", "x.", rules)
    assert a == ("WARNING", "Stock bot [SHADOW]: no new entries on 2026-11-25", "x.\n\n" + LABEL_T3)
    p = messages.alert("WARNING", "no new entries on 2026-11-25", "x.", rules, prefix=PREFIX_PAPER)
    assert p == ("WARNING", "Stock bot [PAPER]: no new entries on 2026-11-25", "x.\n\n" + LABEL_T3)
    sales = {"D08": {"rule": [("AAPL", 190.5)], "control": [("MSFT", 410.0)]}}
    s = messages.open_book("2026-11-25", sales, rules)
    assert s[1] == "Stock bot [SHADOW]: sold at the open, 2026-11-25"
    q = messages.open_book("2026-11-25", sales, rules, prefix=PREFIX_PAPER)
    assert q == (s[0], "Stock bot [PAPER]: sold at the open, 2026-11-25", s[2])
    d09 = cfg().rules[0]
    books = [{"rule": d09, "book": "rule", "start": 10000.0, "since": "2026-11-30", "equity": 10023.6427,
              "pnl": 23.6427, "held": [("SNDK", "2026-11-30", 89.83, 93.87, 93.87 / 89.83 - 1, False)], "sold": []}]
    s = messages.portfolio("2026-12-01", books, None, cfg().rules)
    q = messages.portfolio("2026-12-01", books, None, cfg().rules, prefix=PREFIX_PAPER)
    assert s[1] == "Stock bot [SHADOW]: portfolio after the close, 2026-12-01"
    assert q == (s[0], "Stock bot [PAPER]: portfolio after the close, 2026-12-01", s[2])


def test_T43_the_owners_stage_change_message():
    """T43 (SPEC 6.6), the `owner` kind: its title, and its body with and without the owner's words."""
    from qlab.stockbot.messages import stage_change
    rules = cfg().rules
    sev, title, body = stage_change("owner", rule_ids=["D09"], effective="2026-11-20",
                                             words="stop it (test)", rules=rules)
    assert sev == "INFO" and title == "Stock bot [SHADOW]: D09 is back in shadow from 2026-11-20"
    assert body == ('On the owner\'s word ("stop it (test)"), the paper stage ends: from the decision of 2026-11-20 on, '
                    "no orders, only decisions and would-be fills, as before.\n\n" + D09_LABEL)
    sev, title, body = stage_change("owner", rule_ids=["D09"], effective="2026-11-20", rules=rules)
    assert title == "Stock bot [SHADOW]: D09 is back in shadow from 2026-11-20"
    assert body.startswith("On the owner's word, the paper stage ends: from the decision of 2026-11-20 on, no orders, "
                           "only decisions and would-be fills, as before.")


# ===================================================================================================== T44, T45
def test_T44_shadow_never_says_paper_and_every_paper_message_does(tmp_path_factory, ten_days, research, costs):
    """T44 (SPEC 6): over T9's run, no title of A contains [PAPER]; every message B stored for 2026-11-19 to 11-25
    (and every alert) has a title starting "Stock bot [PAPER]"."""
    five = five_days(tmp_path_factory, ten_days, research, costs)
    assert five["A_sent"] and not any("[PAPER]" in t for _, t, _ in five["A_sent"])
    assert not any("[PAPER]" in m["title"] for m in query(five["A"] / "state.db", "SELECT title FROM messages"))
    stored = query(five["B"] / "state.db", "SELECT * FROM messages WHERE session>='2026-11-19' AND "
                                           "session<='2026-11-25'")
    assert {m["session"] for m in stored} == set(FIVE)
    assert all(m["title"].startswith("Stock bot [PAPER]") for m in stored), [m["title"] for m in stored]
    alerts = query(five["B"] / "state.db", "SELECT * FROM alerts WHERE session>='2026-11-19'")
    assert all(a["title"].startswith("Stock bot [PAPER]") for a in alerts), [a["title"] for a in alerts]
    weekly = [m for m in stored if m["phase"] == "CHECK" and m["session"] == "2026-11-20"]
    assert weekly and "(paper stage since 2026-11-19)." in weekly[0]["body"]


def _lines(text: str) -> list[str]:
    return text.split("\n")


def test_T45_status_in_shadow(A):
    """T45 (SPEC 3.7): the shadow lines, the record verified, the mirror off."""
    lines = _lines(sb.format_status(A.bot.status()))
    assert lines[0] == "Stock bot: stage SHADOW (PAPER: no orders), capital $10,000.00"
    assert "Stage record: verified; shadow since the start (no promotion yet)" in lines
    assert any(x.startswith("Clean sessions: 10 of 10, 10 in a row") and
               x.endswith("(ten in a row are needed before paper)") for x in lines)
    assert "Alpaca paper mirror: off" in lines
    sv = A.bot.status()["stage_view"]          # SPEC 3.7 names the key, not its type: the build gives a dict
    assert (sv["stage"] if isinstance(sv, dict) else sv.stage) == "shadow"


def test_T45_status_in_paper(B):
    """T45 (SPEC 3.7): B after 2026-11-19."""
    _run_days(B.bot, [T19])
    st = B.bot.status()
    assert {"stage_view", "paper", "mirror"} <= set(st)
    lines = _lines(sb.format_status(st))
    e = B.e
    assert lines[0] == (f"Stock bot: stage PAPER since 2026-11-19 (paper stage {e}: orders go to the lab's own "
                        "simulator, var/stockbot/paper.db), capital $10,000.00")
    (ev,) = B.events()
    at = pd.Timestamp(ev["at"]).tz_convert("America/New_York").strftime("%Y-%m-%d %H:%M")
    assert f'Stage record: verified; promoted on the owner\'s yes ("{WORDS}"), recorded {at} New York' in lines
    assert any(x.startswith("Clean sessions: 11 of 11, 11 in a row") and x.endswith("(paper stage since 2026-11-19)")
               for x in lines)
    mark = B.paper("SELECT * FROM marks WHERE epoch=? AND session=? AND opening=0", (e, T19))[0]
    held = len(B.paper("SELECT * FROM positions WHERE epoch=?", (e,)))
    assert (f"Paper book: equity {money(mark['equity'])} after 2026-11-19; {held} position(s); orders on 2026-11-19: "
            "4, 4 filled") in lines
    assert "Paper book against the shadow book: matched on 1 of 1 session(s) checked" in lines
    assert "Alpaca paper mirror: off" in lines
    text = "\n".join(lines)
    assert "stage PAPER since 2026-11-19" in text and f"paper stage {e}" in text and "Paper book: equity $" in text


def test_T45_status_with_a_hand_edit(tmp_path, ten_days, research, costs):
    """T45 (SPEC 3.7): the config says paper: the first line is still the shadow line, then the problem."""
    edited = dataclasses.replace(cfg(), stage="paper")
    a = shadow(tmp_path / "edit", ten_days, research, costs, config=edited)
    try:
        lines = _lines(sb.format_status(a.bot.status()))
        assert lines[0] == "Stock bot: stage SHADOW (PAPER: no orders), capital $10,000.00"
        assert lines[1].startswith("STAGE RECORD PROBLEM: config/stockbot.yaml says stage: paper; the stage is not set "
                                   "there and must say shadow")
        assert lines[1].endswith(". The bot acts in shadow (no orders) and these sessions do not count as clean.")
    finally:
        a.close()


def test_status_after_a_paper_stage_ended(B):
    """SPEC 3.7: after back to shadow, the record line names the cause and the ended paper stage is summed up."""
    _run_days(B.bot, [T19])
    B.bot.back_to_shadow("stop (test)", now=NY("2026-11-19 17:00"))
    lines = _lines(sb.format_status(B.bot.status()))
    assert lines[0] == "Stock bot: stage SHADOW (PAPER: no orders), capital $10,000.00"
    assert "Stage record: verified; shadow since 2026-11-20 (the owner's word)" in lines
    assert any(x.startswith(f"Paper stage {B.e}: 2026-11-19 to ") and
               x.endswith(", 4 order(s), the paper book matched the shadow book on 1 of 1 session(s)") for x in lines)


def test_the_catch_up_summary_drops_either_prefix(tmp_path, research, costs):
    """SPEC 6: _send_digest removes either prefix from the summary lines."""
    bot = bot_at(tmp_path / "d", research, costs)
    try:
        bot.digest = [("2026-11-18", "INFO", "Stock bot [PAPER]: the close, 2026-11-18", "x"),
                      ("2026-11-17", "WARNING", "Stock bot [SHADOW]: no new entries on 2026-11-17", "y")]
        bot._send_digest(pd.Timestamp("2026-11-20"))
        (sev, title, body), = bot.notifier.sent
        assert "- 2026-11-18: the close, 2026-11-18" in body
        assert "- 2026-11-17: no new entries on 2026-11-17 [WARNING]" in body
        assert not [x for x in body.split("\n") if x.startswith("- ") and "Stock bot [" in x]
    finally:
        bot.close()


def test_runner_alerts_take_the_prefix_of_the_stage_today(B, A, monkeypatch):
    """SPEC 6: runner._report uses the prefix of the stage at today (B is in paper from 2026-11-19 on)."""
    from qlab.stockbot import runner
    monkeypatch.setattr("qlab.stockbot.config.load", lambda *a, **k: cfg())
    note = []

    class Rec:
        def send(self, severity, title, body="", fields=None):
            note.append(title)
            return {"delivered": False}

    B.close()
    A.close()
    runner._report(B.root, Rec(), "runner:test", "a run went wrong (test)", "body")
    runner._report(A.root, Rec(), "runner:test", "a run went wrong (test)", "body")
    assert note == ["Stock bot [PAPER]: a run went wrong (test)", "Stock bot [SHADOW]: a run went wrong (test)"]
    B.reopen()
    A.reopen()


# ===================================================================================================== G
def _cli(monkeypatch, live, now: str, config=None, research=None):
    """The commands with the live folder, the clock and the config pointed at the test's own (SPEC 9: BotPaths.live
    monkeypatched to a copy of ten_days, the clock at a set time)."""
    monkeypatch.setattr(sb.BotPaths, "live", classmethod(lambda cls: cls(live, kill_file=live / "KILL")))
    monkeypatch.setattr(clock, "as_ny", lambda t=None: NY(now) if t is None else (
        pd.Timestamp(t).tz_convert(clock.NY) if pd.Timestamp(t).tzinfo else pd.Timestamp(t).tz_localize(clock.NY)))
    monkeypatch.setattr("qlab.stockbot.config.load", lambda *a, **k: config if config is not None else cfg())
    if research is not None:
        monkeypatch.setattr(sb, "AlpacaProvider", lambda *a, **k: sb.ReplayProvider(research))


def test_the_command_line_registers_the_new_actions_and_options():
    """SPEC 7: the actions back-to-shadow and mirror-check; --owner-words, --stage {shadow,paper}, --as-of, --ledger
    and --compare, with those destinations."""
    from qlab.stockbot import cli as sbcli
    ap = argparse.ArgumentParser()
    sbcli.register(ap.add_subparsers(dest="cmd"))
    a = ap.parse_args(["stockbot", "promote-to-paper", "--owner-yes", "--owner-words", "Yes (test)"])
    assert (a.action, a.owner_yes, a.owner_words) == ("promote-to-paper", True, "Yes (test)")
    assert ap.parse_args(["stockbot", "back-to-shadow", "--owner-yes"]).action == "back-to-shadow"
    assert ap.parse_args(["stockbot", "mirror-check"]).action == "mirror-check"
    a = ap.parse_args(["stockbot", "run-phase", "DECIDE", "--dry-run", "--stage", "paper", "--as-of", "15:47",
                       "--ledger", "/tmp/x/stockbot-state.db"])
    assert (a.arg, a.dry_run, a.stage, a.as_of, str(a.ledger)) == ("DECIDE", True, "paper", "15:47",
                                                                   "/tmp/x/stockbot-state.db")
    a = ap.parse_args(["stockbot", "replay", "2026-11-20", "--stage", "paper", "--compare"])
    assert a.compare is True and a.stage == "paper"
    with pytest.raises(SystemExit):
        ap.parse_args(["stockbot", "run-phase", "DECIDE", "--dry-run", "--stage", "live"])


def test_T46_promote_to_paper_from_the_command_line(tmp_path, ten_days, monkeypatch, capsys, no_live_notifier):
    """T46 (SPEC 7.1, F10): with the live folder a copy of ten_days and the clock at 2026-11-18 18:00. Namespaces
    without the new attributes still work."""
    from qlab.stockbot import cli as sbcli
    live = copy_ledger(ten_days, tmp_path / "live")
    _cli(monkeypatch, live, "2026-11-18 18:00")
    assert sbcli.cmd_stockbot(ns(action="promote-to-paper")) == 1
    out = capsys.readouterr().out
    assert "refused" in out and "the owner's yes is needed" in out
    assert sbcli.cmd_stockbot(ns(action="promote-to-paper", owner_words=WORDS)) == 1      # words, but no yes
    assert "the owner's yes is needed" in capsys.readouterr().out
    assert sbcli.cmd_stockbot(ns(action="promote-to-paper", owner_yes=True)) == 1
    assert "refused: quote the owner's words with --owner-words" in capsys.readouterr().out
    assert query(live / "state.db", "SELECT * FROM stage_events") == [] and not (live / "paper.db").exists()
    assert no_live_notifier.sent == []
    assert sbcli.cmd_stockbot(ns(action="promote-to-paper", owner_yes=True, owner_words=WORDS)) == 0
    out = capsys.readouterr().out
    titles = [t for _, t, _ in no_live_notifier.sent]
    assert "moves to the paper stage from 2026-11-19" in out + "\n".join(titles)
    assert titles == ["Stock bot [PAPER]: D09 moves to the paper stage from 2026-11-19"]
    assert "From the decision of 2026-11-19 on, D09's closing trades become orders" in out
    assert "recorded: stage event 1, paper stage 1, effective 2026-11-19" in out
    assert len(query(live / "state.db", "SELECT * FROM stage_events")) == 1 and (live / "paper.db").exists()
    assert sbcli.cmd_stockbot(ns(action="status")) == 0
    assert "Stock bot: stage " in capsys.readouterr().out
    assert sbcli.cmd_stockbot(ns(action="run-phase", arg="DECIDE")) == 1            # 18:00: outside its window
    assert "refused" in capsys.readouterr().out


def test_T46_a_promotion_from_the_command_line_waits_for_a_running_bot(tmp_path, ten_days, monkeypatch, capsys,
                                                                       no_live_notifier):
    """SPEC 3.4 and 7.1: the command holds var/stockbot/lock; a run going makes it say so and exit 1."""
    from qlab.stockbot import cli as sbcli
    from qlab.stockbot import runner
    live = copy_ledger(ten_days, tmp_path / "live")
    _cli(monkeypatch, live, "2026-11-18 18:00")
    with runner.bot_lock(live):
        code = sbcli.cmd_stockbot(ns(action="promote-to-paper", owner_yes=True, owner_words=WORDS))
    assert code == 1 and "a stock-bot run is going; try again in a minute" in capsys.readouterr().out
    assert query(live / "state.db", "SELECT * FROM stage_events") == []


def test_T47_back_to_shadow_from_the_command_line(tmp_path, ten_days, research, costs, monkeypatch, capsys,
                                                  no_live_notifier):
    """T47 (SPEC 7.2): without --owner-yes it refuses (exit 1); on a shadow ledger it says so (exit 0); on a promoted
    one it records the event and prints the message (exit 0)."""
    from qlab.stockbot import cli as sbcli
    live = copy_ledger(ten_days, tmp_path / "live")
    _cli(monkeypatch, live, "2026-11-19 10:00")
    assert sbcli.cmd_stockbot(ns(action="back-to-shadow")) == 1
    assert ("refused: pass --owner-yes only when the owner has said to stop the paper stage" in
            capsys.readouterr().out)
    assert sbcli.cmd_stockbot(ns(action="back-to-shadow", owner_yes=True)) == 0
    assert "already in shadow" in capsys.readouterr().out
    b = Book(live, bot_at(live, research, costs), research, costs)
    try:
        b.bot.promote_to_paper(WORDS, now=NY("2026-11-18 18:00"))
    finally:
        b.close()
    assert sbcli.cmd_stockbot(ns(action="back-to-shadow", owner_yes=True, owner_words="stop (test)")) == 0
    out = capsys.readouterr().out
    rows = query(live / "state.db", "SELECT * FROM stage_events ORDER BY id")
    assert len(rows) == 2 and (rows[1]["cause"], rows[1]["owner_words"]) == ("owner", "stop (test)")
    assert "the paper stage ends" in out
    assert any(t == "Stock bot [SHADOW]: D09 is back in shadow from 2026-11-19" for _, t, _ in no_live_notifier.sent)


def test_T47_mirror_check_reads_only(tmp_path, ten_days, monkeypatch, capsys, no_live_notifier):
    """T47 (SPEC 7.3): with the factory monkeypatched, mirror-check prints its lines, makes no POST and exits 0;
    with equity "50000", or an account it cannot reach, it exits 1. No key is ever printed."""
    from qlab.stockbot import cli as sbcli
    m = mirror_mod()
    live = copy_ledger(ten_days, tmp_path / "live")
    _cli(monkeypatch, live, "2026-11-19 10:00")
    fake = FakeAlpaca(now=lambda: NY("2026-11-19 10:00"))
    monkeypatch.setattr(m, "adapter_from_env", lambda *a, **k: AlpacaPaper(FAKE_KEY, FAKE_SECRET, transport=fake))
    assert sbcli.cmd_stockbot(ns(action="mirror-check")) == 0
    out = capsys.readouterr().out
    lines = out.split("\n")
    for want in ("Alpaca paper mirror check (reads only; sends nothing)", "switch: off in config/stockbot.yaml",
                 "stage: shadow", "keys: found (values never shown)",
                 "endpoint: https://paper-api.alpaca.markets (the paper host; nothing else is ever called)",
                 "account: status ACTIVE, trading allowed, equity $100,000.00, cash $100,000.00",
                 "fit: at 5 times the D09 book the account needs equity of at least $60,000.00: OK",
                 "positions the mirror bought: none", "other positions in the account (never touched): 0"):
        assert want in lines, (want, out)
    assert any(x.startswith("clock: market open, next close 2026-11-19 16:00 New York; this Mac's clock is ")
               for x in lines)
    assert fake.posts() == [] and fake.calls and all(c["method"] == "GET" for c in fake.calls)
    assert FAKE_KEY not in out and FAKE_SECRET not in out
    fake.account["equity"] = "50000"
    assert sbcli.cmd_stockbot(ns(action="mirror-check")) == 1
    capsys.readouterr()
    fake.account["equity"] = "100000"
    fake.fail = lambda method, path: ConnectionError("down (test)")
    assert sbcli.cmd_stockbot(ns(action="mirror-check")) == 1
    assert FAKE_SECRET not in capsys.readouterr().out
    assert fake.posts() == [] and not any(FAKE_SECRET in t + b for _, t, b in no_live_notifier.sent)


@pytest.mark.parametrize("option", [{"stage": "paper"}, {"as_of": "15:47"}, {"ledger": "/tmp/stockbot-state.db"}])
def test_T48_the_dry_run_options_are_refused_without_dry_run(option, tmp_path, ten_days, research, monkeypatch,
                                                             capsys, no_live_notifier):
    """T48 (SPEC 7.4): run-phase DECIDE with --stage, --as-of or --ledger but not --dry-run exits 2 with the
    refusal, inside the decision's window, and runs nothing."""
    from qlab.stockbot import cli as sbcli
    live = copy_ledger(ten_days, tmp_path / "live")
    before = (live / "state.db").read_bytes()
    _cli(monkeypatch, live, "2026-11-19 15:48", research=research)
    assert sbcli.cmd_stockbot(ns(action="run-phase", arg="DECIDE", **option)) == 2
    assert "refused: --stage, --as-of and --ledger work only with --dry-run" in capsys.readouterr().out
    assert (live / "state.db").read_bytes() == before and not (live / "paper.db").exists()
    assert no_live_notifier.sent == []
