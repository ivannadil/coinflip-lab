"""Regression tests for improvement-bank entry B037 (research/bank/bank.yaml): the reason a sale gives after an
earlier decision failed closed.

When DECIDE cannot build its panel (Alpaca failing after its retries, a data outage, a file that is not stored), the
bot carries every book (`StockBot._carry`: no buys and no sales) and the session is not clean. The positions that
came due that day are sold at the next decision that works. Before B037 they were sold with the reason "today's data
shows the rule left it at an earlier close (the live data then differed); sold now", because `_missed_since` counts
only SKIPPED decisions. Nothing had differed: the earlier decision decided nothing. docs/STOCK-BOT.md section 7 asks
each sale for its reason, and section 8 item 7 holds the bot to bank B018 ("say what happened in each case").

The fix changes the reason only. Each scenario below runs twice from the same copy of a ten-session ledger: once with
the code as it is, and once with the new check switched off (the code before B037). Every buy, sale, target, fill,
mark, session record and paper order must come out the same; the reason, and the messages built from it, are the
only difference.
"""
from __future__ import annotations

import json
import socket
import sqlite3
from pathlib import Path

import pandas as pd
import pytest

from qlab.stocks import rules
from qlab.stockbot import bot as sb
from qlab.stockbot import paper

from .test_stockbot import FakeNotifier, _Broken, _config, _run_days, costs, research, ten_days  # noqa: F401

S, S1 = "2026-11-19", "2026-11-20"           # S fails closed with no panel; S1 is the next decision, which works
FAILED_CLOSED = "due out at an earlier decision that failed closed; sold at this one"
DATA_DIFFERED = ("today's data shows the rule left it at an earlier close (the live data then differed); "
                 "sold now")


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """Any socket connect or HTTP call fails the test."""
    def tripped(*args, **kwargs):
        pytest.fail("a test touched the network")
    monkeypatch.setattr(socket.socket, "connect", tripped)
    try:
        import requests
        monkeypatch.setattr(requests.Session, "request", tripped)
    except ImportError:
        pass


def _scenario(ten_days, root: Path, research, costs, stage: str, before_the_fix: bool):  # noqa: F811
    """A copy of the ten-session ledger (2026-11-05 to 11-18), in shadow or promoted to paper from S; S's decision
    fails closed because Alpaca answers HTTP 500 after its retries (no panel); S1 decides normally. Returns the bot
    (open) and its notifier."""
    note = FakeNotifier()
    if stage == "paper":
        from .test_d09_paper_build import promoted
        bot, res = promoted(ten_days, root, research, costs, note=note)
        assert res["effective_session"] == S
    else:
        root.mkdir(parents=True)
        (root / "state.db").write_bytes((Path(ten_days) / "state.db").read_bytes())
        bot = sb.StockBot(_config(("D09",), unproven=()), sb.BotPaths(root), note, sb.ReplayProvider(research),
                          costs=costs)
    if before_the_fix:
        bot._failed_closed_since = lambda entry, T: False          # only SKIPPED counts, as before B037
    bot.provider = _Broken(research, "alpaca")
    _run_days(bot, [S])
    bot.provider = sb.ReplayProvider(research)
    _run_days(bot, [S1])
    return bot, note


def _state(root: Path) -> dict:
    """The bot's ledger, table by table, rows sorted, without the wall-clock columns and the stage record's hash chain
    (its rows carry the time they were written)."""
    con = sqlite3.connect(f"file:{root / 'state.db'}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        out = {}
        for (table,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"):
            if table == "stage_events":
                continue
            rows = [{k: r[k] for k in r.keys() if k != "at"} for r in con.execute(f"SELECT * FROM {table}")]
            if table == "flags":
                rows = [r for r in rows if r["name"] != "stage_head"]
            out[table] = sorted(rows, key=lambda r: json.dumps(r, sort_keys=True, default=str))
        return out
    finally:
        con.close()


def _paper(root: Path) -> dict:
    """The paper book's dump (every table without its time columns), without the `created_at` meta row: the wall-clock
    time the book was opened."""
    if not (root / "paper.db").exists():
        return {}
    book = paper.PaperBook(root / "paper.db", readonly=True)
    try:
        out = book.dump()
    finally:
        book.close()
    out["meta"] = [r for r in out["meta"] if r["key"] != "created_at"]
    return out


def _without_reasons(state: dict, book: dict) -> tuple[dict, dict]:
    """The same records with the decision's reason taken out: the reason column of the decisions and of the paper
    orders, the reason in a paper order's SIGNAL event, and the reason text inside the messages."""
    state = json.loads(json.dumps(state, default=str))
    book = json.loads(json.dumps(book, default=str))
    for r in state["decisions"]:
        r["reason"] = None
    for r in state["messages"]:
        for text in (FAILED_CLOSED, DATA_DIFFERED):
            r["body"] = (r["body"] or "").replace(text, "<reason>")
    for r in book.get("orders", []):
        r["reason"] = None
    for r in book.get("events", []):
        if r["kind"] == "SIGNAL":
            r["detail"] = json.dumps({**json.loads(r["detail"]), "reason": None}, sort_keys=True)
    for tables in (state, book):                      # sorted again: the dumps were sorted with the reasons in
        for name, table in tables.items():
            tables[name] = sorted(table, key=lambda r: json.dumps(r, sort_keys=True, default=str))
    return state, book


@pytest.mark.parametrize("stage", ["shadow", "paper"])
def test_after_a_decision_that_failed_closed_the_next_one_sells_what_came_due_and_says_so(
        ten_days, research, costs, tmp_path, stage):  # noqa: F811
    bot, note = _scenario(ten_days, tmp_path / "now", research, costs, stage, before_the_fix=False)
    try:
        held = {k for k, v in bot.ledger.targets("2026-11-18", "D09", "rule").items() if v[1] > 0}
        # S failed closed before the rule ran: every book carried, a warning, not clean
        p = bot.ledger.phase(S, "DECIDE")
        assert p["status"] == "DONE"
        assert json.loads(p["detail"])["fail_closed"].startswith("today's panel could not be built (FeedError")
        assert set(bot.ledger.targets(S, "D09", "rule")) == held
        assert not [x for x in bot.ledger.decisions(S, "D09") if x["book"] == "rule"]
        assert bot.ledger.session_record(S)["clean"] is False
        assert sum(f"no new entries on {S}" in a["title"] for a in bot.ledger.alerts(50) if a["session"] == S) == 1
        # S1: what came due at S is sold, saying what happened
        cfg = bot.cfg.rules[0]
        _, N = rules.make(cfg.strategy, cfg.params).weights(research.for_rules())
        dS = research.days.get_loc(pd.Timestamp(S))
        due_at_S = {k for k in held if N[dS, research.keys.index(k)] <= 0}
        acts = {x["key"]: (x["action"], x["reason"]) for x in bot.ledger.decisions(S1, "D09") if x["book"] == "rule"}
        assert due_at_S and all(acts[k] == ("sell", FAILED_CLOSED) for k in due_at_S)
        assert not any("differed" in why or "missed" in why for _, why in acts.values())
        assert bot.ledger.session_record(S1)["clean"] is True
        body = next(m["body"] for m in bot.ledger.messages(S1) if m["phase"] == "DECIDE")
        assert all(f"  {bot.ticker(k)}: {FAILED_CLOSED}" in body for k in due_at_S)
        if stage == "paper":
            book = paper.PaperBook(tmp_path / "now" / "paper.db", readonly=True)
            try:
                sold = {o["symbol"]: o["reason"] for o in book.orders(session=S1) if o["side"] == "sell"}
                assert book.orders(session=S) == []
            finally:
                book.close()
            assert all(sold[k] == FAILED_CLOSED for k in due_at_S)
            assert json.loads(bot.ledger.phase(S1, "CHECK")["detail"])["paper"]["parity_ok"] is True
    finally:
        bot.close()

    # the same days with the check switched off (the code before B037): only the reason differs
    old, _ = _scenario(ten_days, tmp_path / "before", research, costs, stage, before_the_fix=True)
    old.close()
    new_state, old_state = _state(tmp_path / "now"), _state(tmp_path / "before")
    new_book, old_book = _paper(tmp_path / "now"), _paper(tmp_path / "before")
    reasons = {}
    for which, state in (("now", new_state), ("before", old_state)):
        for r in state["decisions"]:
            reasons.setdefault((r["session"], r["rule"], r["book"], r["key"], r["action"]), {})[which] = r["reason"]
    changed = {k: v for k, v in reasons.items() if v.get("now") != v.get("before")}
    assert changed == {(S1, "D09", "rule", k, "sell"): {"now": FAILED_CLOSED, "before": DATA_DIFFERED}
                       for k in due_at_S}
    now, before = _without_reasons(new_state, new_book), _without_reasons(old_state, old_book)
    for part, (x, y) in {"ledger": (now[0], before[0]), "paper book": (now[1], before[1])}.items():
        assert sorted(x) == sorted(y)
        for table in sorted(x):
            assert x[table] == y[table], f"the {part}'s table {table} differs beyond the reason"
    if stage == "paper":
        assert new_book["orders"] and new_book["fills"]                      # the paper book was compared, not empty


def test_only_a_decision_that_ran_no_rule_counts_as_failed_closed(research, costs, tmp_path):  # noqa: F811
    """The records `decide` writes: a decision that failed closed on its data checks still ran the rule (its exits
    were sold that day), so it does not count; one whose panel could not be built carried everything, so it does
    (read as the nightly self-check reads it). A skipped decision is the missed one, said first."""
    bot = sb.StockBot(_config(("D09",), unproven=()), sb.BotPaths(tmp_path), FakeNotifier(),
                      sb.ReplayProvider(research), costs=costs)
    try:
        ran = {"suspended": False, "open_from_first_bar": [], "finished": "2026-11-11 15:48:10-05:00",
               "D09": {"held": 19, "buys": 0, "sells": 2, "book": {}, "entries": []}}
        for day in ("2026-11-10", "2026-11-11", "2026-11-12"):
            bot.ledger.set_phase(day, "DECIDE", "DONE", {"fail_closed": None, **ran})
        assert not bot._failed_closed_since("2026-11-10", "2026-11-13")
        bot.ledger.set_phase("2026-11-11", "DECIDE", "DONE",
                             {"fail_closed": "the sector fund XLE has no bar or open today", **ran})
        assert not bot._failed_closed_since("2026-11-10", "2026-11-13")
        bot.ledger.set_phase("2026-11-12", "DECIDE", "DONE",
                             {"fail_closed": "today's panel could not be built (FeedError: Alpaca data API answered "
                                             "HTTP 500 after its retries)"})
        assert bot._failed_closed_since("2026-11-10", "2026-11-13")
        assert not bot._missed_since("2026-11-10", "2026-11-13")         # it ran: it was not missed
        assert not bot._failed_closed_since("2026-11-12", "2026-11-13")  # nothing between the entry and today
        bot.ledger.set_phase("2026-11-12", "DECIDE", "SKIPPED", {"why": "asleep"})
        assert not bot._failed_closed_since("2026-11-10", "2026-11-13")
        assert bot._missed_since("2026-11-10", "2026-11-13")             # B018's missed text, unchanged
    finally:
        bot.close()
