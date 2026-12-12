"""D09's paper stage, areas B, C and D: paper decides exactly as shadow, the orders and fills, and parity (SPEC
section 4 and 9.B to 9.D, tests T9 to T22). Blind tests.

Written from research/drafts/d09-paper/SPEC.md as committed at 648ca9e and from the code and tests of main 9b93c30,
never from the build. Each test names the SPEC section it checks; where the SPEC leaves something open, the
docstring says how it was read.

Offline and in temporary folders only: see tests/_d09_paper_spec_support.py.
"""
from __future__ import annotations

import json
import shutil

import numpy as np
import pandas as pd
import pytest

from qlab import cal
from qlab import config as lab_config
from qlab.execution.broker import client_order_id
from qlab.stockbot import bot as sb
from qlab.stockbot import clock
from qlab.stockbot.ledger import Ledger

from ._d09_paper_spec_support import (CHECKS, CHECKS_FOR_ALL, FIVE, NY, Book, bot_at, cfg, copy_book, day,
                                      five_days, network_tripwire, never_the_real_env, new,  # noqa: F401
                                      paper_mod, promote, query, ref_price, rule_fills, run_phase, session_rows,
                                      shadow, side_of, spec_order, stage_sha, state_tables, write)
from .test_stockbot import _Broken, _run_days, costs, research, ten_days  # noqa: F401

T19, T20 = "2026-11-19", "2026-11-20"
EVENT_KINDS = {"EPOCH_OPENED", "OPENING", "SIGNAL", "RISK_CHECK", "PROPOSED", "ACCEPTED", "REJECTED",
               "DUPLICATE_IGNORED", "FILLED", "EXPIRED", "POSITION_UPDATE", "PERFORMANCE_UPDATE", "ORDERS_FAILED",
               "EPOCH_ENDED", "PARITY"}
TIME_COLUMNS = {"created_at", "updated_at", "ts", "at", "opened_at", "ended_at", "sent_at"}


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


@pytest.fixture
def five(tmp_path_factory, ten_days, research, costs):
    return five_days(tmp_path_factory, ten_days, research, costs)


def _events(book: Book, order_id=None, kind=None, session=None) -> list[dict]:
    rows = book.paper("SELECT * FROM events ORDER BY id")
    return [r for r in rows if (order_id is None or r["order_id"] == order_id) and (kind is None or r["kind"] == kind)
            and (session is None or r["session"] == day(session))]


def _paper_mark(book: Book, T, opening=0):
    rows = book.paper("SELECT * FROM marks WHERE epoch=? AND session=? AND bot_id='D09' AND opening=?",
                      (book.e, day(T), opening))
    return rows[0] if rows else None


# ===================================================================================================== B
def test_T9_paper_decides_exactly_as_shadow_and_every_close_matches(five):
    """T9 (SPEC R2, 4.3, 4.7, 4.8): A and B over 2026-11-19 to 11-25. The state.db tables are equal; every CHECK of B
    has parity_ok True; each session's paper orders are exactly the rule book's fills, all FILLED; the span sells a
    position inherited from shadow; the coin-flip control never has a paper order."""
    a, b, e = five["A"], five["B"], five["e"]
    assert state_tables(a) == state_tables(b)
    led = Ledger(b / "state.db", readonly=True)
    try:
        opening = {r["symbol"] for r in query(b / "paper.db", "SELECT symbol FROM positions_eod WHERE epoch=? AND "
                                                              "session='2026-11-18'", (e,))}
        inherited_sold = set()
        for T in FIVE:
            check = json.loads(led.phase(T, "CHECK")["detail"])
            assert check["paper"]["parity_ok"] is True and check["paper"]["epoch"] == e, (T, check["paper"])
            assert check["paper"]["differences"] == []
            decide = json.loads(led.phase(T, "DECIDE")["detail"])
            assert decide["stage"] == "paper" and decide["epoch"] == e
            fills = [f for f in led.fills(T) if f["rule"] == "D09" and f["book"] == "rule"]
            assert fills and all(f["phase"] == "CLOSE_BOOK" for f in fills)
            orders = query(b / "paper.db", "SELECT * FROM orders WHERE session=?", (T,))
            assert {o["client_order_id"] for o in orders} == {client_order_id("D09", T, "DECIDE", f["key"])
                                                              for f in fills}
            assert all(o["state"] == "FILLED" and o["bot_id"] == "D09" and o["epoch"] == e for o in orders)
            control = {f["key"] for f in led.fills(T) if f["book"] == "control"} - {f["key"] for f in fills}
            assert not control & {o["symbol"] for o in orders}
            inherited_sold |= {o["symbol"] for o in orders if o["side"] == "sell" and o["symbol"] in opening}
        assert inherited_sold, "the span must sell a position inherited from shadow"
        assert {o["bot_id"] for o in query(b / "paper.db", "SELECT bot_id FROM orders")} == {"D09"}
        assert not (a / "paper.db").exists()
    finally:
        led.close()


def test_T10_the_long_replay_paper_equals_shadow_on_every_session(tmp_path, research, costs, monkeypatch):
    """T10 (slow; SPEC R2, 7.4): D09 alone over 2026-07-01 to 2026-11-27, a shadow sandbox against one seeded with
    seed_paper_stage(bot, "2026-07-01", "replay"). The weekly live-twins test runs with 40 twins, as the existing
    replay test does; it touches neither book."""
    seed = new("qlab.stockbot.bot", "seed_paper_stage")
    monkeypatch.setattr(sb, "LIVE_TWINS", 40)
    sessions = [day(s) for s in cal.sessions("2026-07-01", "2026-11-27")]
    sh = Book(tmp_path / "shadow", bot_at(tmp_path / "shadow", research, costs), research, costs)
    pp = Book(tmp_path / "paper", bot_at(tmp_path / "paper", research, costs), research, costs)
    try:
        seed(pp.bot, "2026-07-01", "replay")
        (ev,) = pp.events()
        assert (ev["to_stage"], ev["cause"], ev["owner_yes"], ev["owner_words"], ev["effective_session"]) == \
            ("paper", "replay", 0, "", "2026-07-01")
        assert ev["sha"] == stage_sha("", ev["id"], ev)
        (ep,) = pp.paper("SELECT * FROM epochs")
        assert ep["epoch"] == ev["id"] and ep["first_session"] == "2026-07-01" and ep["cause"] == "replay"
        opening = pp.paper("SELECT * FROM marks WHERE opening=1")
        assert len(opening) == 1 and abs(opening[0]["equity"] - 10000.0) <= 0.005 and opening[0]["held"] == 0
        assert pp.paper("SELECT * FROM positions") == []
        e = ev["id"]
        for T in sessions:
            for phase in clock.PHASES:
                assert run_phase(sh.bot, T, phase)["status"] == "DONE", (T, phase)
                assert run_phase(pp.bot, T, phase)["status"] == "DONE", (T, phase)
        assert state_tables(sh.root) == state_tables(pp.root)
        for T in sessions:
            check = pp.check_detail(T)
            assert check["paper"]["parity_ok"] is True, (T, check["paper"])
            fills = rule_fills(pp, T)
            orders = pp.orders(T)
            assert {o["client_order_id"] for o in orders} == {client_order_id("D09", T, "DECIDE", f["key"])
                                                              for f in fills}, T
            assert all(o["state"] == "FILLED" and o["epoch"] == e for o in orders), T
    finally:
        sh.close()
        pp.close()


def test_T11_running_everything_again_changes_nothing_and_sends_nothing(tmp_path, five, research, costs):
    """T11 (SPEC 4.6 step 1, 4.3): on a copy of B after T9, every phase of every day again, and run_due at each
    phase time + 2 minutes. The state.db dump (without flags) and PaperBook.dump() are unchanged, no message."""
    paper = paper_mod()
    root = copy_book(five["B"], tmp_path / "B")

    def snapshot():
        led = Ledger(root / "state.db", readonly=True)
        try:
            st = {k: v for k, v in led.dump().items() if k != "flags"}
        finally:
            led.close()
        book = paper.PaperBook(root / "paper.db", readonly=True)
        try:
            pb = book.dump()
        finally:
            getattr(book, "close", lambda: None)()
        return st, pb

    before = snapshot()
    assert "stage_events" in before[0]
    b = Book(root, bot_at(root, research, costs), research, costs)
    try:
        _run_days(b.bot, list(FIVE))
        for T in FIVE:
            for phase in clock.PHASES:
                b.bot.run_due(clock.times(pd.Timestamp(T))[phase] + pd.Timedelta(minutes=2))
        assert snapshot() == before
        assert b.note.sent == []
    finally:
        b.close()


def test_the_paper_books_dump_has_every_table_and_no_time_columns(five):
    """SPEC 4.2: PaperBook.dump() returns every table's rows without the time columns."""
    paper = paper_mod()
    book = paper.PaperBook(five["B"] / "paper.db", readonly=True)
    try:
        dump = book.dump()
    finally:
        getattr(book, "close", lambda: None)()
    assert {"meta", "epochs", "orders", "fills", "positions", "positions_eod", "marks", "events", "parity"} <= set(dump)
    assert dump["orders"] and dump["fills"] and dump["parity"]
    for table, rows in dump.items():
        for r in rows:
            assert not set(r) & TIME_COLUMNS, (table, r)


def test_T12_recording_the_same_orders_twice_keeps_one_row_each(B, monkeypatch):
    """T12 (SPEC 4.3): record_orders called again with the same orders leaves each row untouched and adds one
    DUPLICATE_IGNORED event per order."""
    paper = paper_mod()
    calls = []
    real = paper.PaperBook.record_orders

    def spy(self, *args, **kwargs):
        calls.append((args, kwargs))
        return real(self, *args, **kwargs)

    monkeypatch.setattr(paper.PaperBook, "record_orders", spy)
    for phase in ("OPEN_BOOK", "DECIDE"):
        run_phase(B.bot, T19, phase)
    assert len(calls) == 1
    before = B.orders(T19)
    assert len(before) == 4
    n_events = len(_events(B))
    args, kwargs = calls[0]
    book = paper.PaperBook(B.paper_db)
    try:
        real(book, *args, **kwargs)
    finally:
        getattr(book, "close", lambda: None)()
    assert B.orders(T19) == before
    new_events = _events(B)[n_events:]
    assert [x["kind"] for x in new_events] == ["DUPLICATE_IGNORED"] * len(before)
    assert sorted(x["order_id"] for x in new_events) == sorted(o["client_order_id"] for o in before)


# ===================================================================================================== C
def test_T13_the_orders_and_fills_of_a_paper_session(B, research):
    """T13 (SPEC 4.3, 4.6): the orders of 2026-11-19 on B, then their fills at CLOSE_BOOK, and the session's mark."""
    T, e = T19, B.e
    opening = B.result["opening_equity"]["D09"]
    prev = B.bot.ledger.targets("2026-11-18", "D09", "rule")
    for phase in ("OPEN_BOOK", "DECIDE"):
        run_phase(B.bot, T, phase)
    dec = {x["key"]: x for x in B.bot.ledger.decisions(T, "D09") if x["book"] == "rule"}
    traded = {k for k, x in dec.items() if x["action"] in ("buy", "sell")}
    orders = B.orders(T)
    assert {o["symbol"] for o in orders} == traded and len(orders) == 4
    panel, _ = sb.ReplayProvider(research).decision_panel(B.bot, T, None)
    for o in orders:
        k = o["symbol"]
        assert o["client_order_id"] == client_order_id("D09", T, "DECIDE", k)
        assert (o["tif"], o["phase"], o["bot_id"], o["epoch"], o["session"]) == ("cls", "DECIDE", "D09", e, T)
        assert o["ticker"] == B.bot.ticker(k) and o["state"] == "ACCEPTED" and o["reason"] == dec[k]["reason"]
        if dec[k]["action"] == "buy":
            assert o["side"] == "buy" and o["sell_all"] == 0
            assert o["traded_weight"] == o["target_weight"] == o["strategy_weight"] == 0.05
        else:
            assert o["side"] == "sell" and o["sell_all"] == 1
            assert o["traded_weight"] == prev[k][0] and o["target_weight"] == 0 and o["strategy_weight"] == 0
        ref = ref_price(panel, T, k)
        assert np.isfinite(ref) and o["ref_price"] == pytest.approx(ref, rel=1e-12, abs=0)
        assert o["qty"] == pytest.approx(o["traded_weight"] * opening / ref, rel=1e-9)
        kinds = [x["kind"] for x in _events(B, order_id=o["client_order_id"])]
        assert kinds == ["SIGNAL", "RISK_CHECK", "PROPOSED", "ACCEPTED"]
        risk = json.loads(_events(B, order_id=o["client_order_id"], kind="RISK_CHECK")[0]["detail"])
        assert set(risk) == {"checks"} and all(v is True for v in risk["checks"].values())
        assert set(CHECKS_FOR_ALL) <= set(risk["checks"]) <= set(CHECKS)
    run_phase(B.bot, T, "CLOSE_BOOK")
    fills = {f["key"]: f for f in rule_fills(B, T, ("CLOSE_BOOK",))}
    mark = B.bot.ledger.mark(T, "D09", "rule")
    paper_fills = {f["client_order_id"]: f for f in B.paper("SELECT * FROM fills WHERE session=?", (T,))}
    for o in B.orders(T):
        f = fills[o["symbol"]]
        assert o["state"] == "FILLED" and o["raw_price"] == f["price"] and o["gap_qty"] == 0
        assert abs(o["filled_qty"] * o["raw_price"] - f["shares"] * f["price"]) <= 0.005
        assert abs(o["cost"] - f["cost"]) <= 0.005
        assert abs(o["notional"] - o["traded_weight"] * mark["equity"]) <= 0.005
        rate = o["cost_rate"]
        assert o["cost"] == pytest.approx(o["notional"] * rate, rel=1e-9)
        sign = 1.0 if o["side"] == "buy" else -1.0
        assert o["fill_price"] == pytest.approx(o["raw_price"] * (1.0 + sign * rate), rel=1e-12)
        pf = paper_fills[o["client_order_id"]]
        assert (pf["epoch"], pf["bot_id"], pf["session"], pf["symbol"], pf["side"]) == (e, "D09", T, o["symbol"],
                                                                                        o["side"])
        assert pf["price_source"] == "official close" and pf["price"] == o["raw_price"]
        assert pf["qty"] == pytest.approx(o["filled_qty"]) and pf["cost"] == pytest.approx(o["cost"])
        assert pf["traded_weight"] == o["traded_weight"] and pf["cost_rate"] == pytest.approx(rate)
        assert [x["kind"] for x in _events(B, order_id=o["client_order_id"])] == \
            ["SIGNAL", "RISK_CHECK", "PROPOSED", "ACCEPTED", "FILLED", "POSITION_UPDATE"]
    assert len([x for x in _events(B, kind="PERFORMANCE_UPDATE", session=T) if x["bot_id"] == "D09"]) == 1
    # the session's snapshot (4.6 step 5)
    m = _paper_mark(B, T)
    held = B.bot.ledger.positions("D09", "rule")
    weights = sum(p["weight"] for p in held.values())
    assert abs(m["equity"] - mark["equity"]) <= 0.005 and m["held"] == len(held) == mark["held"]
    assert abs(m["positions_value"] - weights * m["equity"]) <= 0.005
    assert abs(m["cash"] - (m["equity"] - m["positions_value"])) <= 0.005
    assert m["ret"] == pytest.approx(mark["ret"], abs=1e-12) and m["cash_accrual"] == pytest.approx(mark["cash"])
    assert m["cost_frac"] == pytest.approx(mark["cost"], abs=1e-12)
    assert abs(m["pnl"] - opening * (mark["ret"] + mark["cash"])) <= 0.005
    pos = {p["symbol"]: p for p in B.paper("SELECT * FROM positions WHERE epoch=? AND bot_id='D09'", (e,))}
    assert set(pos) == set(held)
    for k, h in held.items():
        assert abs(pos[k]["weight"] - h["weight"]) <= 1e-12 and pos[k]["entry_session"] == h["entry_session"]
        assert pos[k]["shares"] == pytest.approx(h["shares"], rel=1e-9)
        assert abs(pos[k]["entry_price"] - h["entry_price"]) <= 0.005
    eod = {p["symbol"]: p for p in B.paper("SELECT * FROM positions_eod WHERE epoch=? AND session=?", (e, T))}
    assert set(eod) == set(held)
    d = int(B.research.days.get_loc(pd.Timestamp(T)))
    for k, p in eod.items():
        assert p["close"] == pytest.approx(float(B.research.C[d, B.research.keys.index(k)]), rel=1e-12)


def _orders_pair():
    buy = spec_order("BUYK", "buy", ref=50.0)
    sell = spec_order("SELLK", "sell", ref=60.0)
    return buy, sell


BASE = dict(is_session=True, paper_mode=True, acting_paper=True, epoch_open=True, fail_closed=False, suspended=False,
            kill_switch=False, finished_in_window=True, targets_sum=0.95, tradable={"BUYK": True})


@pytest.mark.parametrize("change, buy_fails, sell_fails", [
    ({}, set(), set()),
    ({"fail_closed": True}, {"fresh"}, set()),
    ({"suspended": True}, {"not_suspended"}, set()),
    ({"kill_switch": True}, {"kill_switch"}, {"kill_switch"}),
    ({"is_session": False}, {"session"}, {"session"}),
    ({"paper_mode": False}, {"paper_mode"}, {"paper_mode"}),
    ({"acting_paper": False}, {"stage"}, {"stage"}),
    ({"epoch_open": False}, {"stage"}, {"stage"}),
    ({"finished_in_window": False}, {"window"}, {"window"}),
    ({"targets_sum": 1.0000001}, {"capital"}, {"capital"}),
    ({"targets_sum": 1.0 + 1e-9}, set(), set()),
    ({"targets_sum": -0.01}, {"capital"}, {"capital"}),
    ({"tradable": {"BUYK": False}}, {"tradable"}, set()),
])
def test_T14_the_pre_order_checks(change, buy_fails, sell_fails):
    """T14 (SPEC 4.4): a pure function of one buy and one sell. The buy carries all nine checks; a sell carries at
    least the six that apply to all orders, and the buy-only ones, if present, are always true for it. A sell's key
    is not in `tradable` here: sells are always tradable."""
    paper = paper_mod()
    buy, sell = _orders_pair()
    out = paper.pre_order_checks([buy, sell], **{**BASE, **change})
    assert set(out) == {buy.client_order_id, sell.client_order_id}
    b, s = out[buy.client_order_id], out[sell.client_order_id]
    assert set(b) == set(CHECKS)
    assert set(CHECKS_FOR_ALL) <= set(s) <= set(CHECKS)
    assert {k for k, v in b.items() if not v} == buy_fails
    assert {k for k, v in s.items() if not v} == sell_fails
    assert all(isinstance(v, bool) for v in list(b.values()) + list(s.values()))


def _wrap_checks(monkeypatch, paper, session, check="tradable"):
    """Make the first buy of `session` fail one pre-order check, through the module (SPEC 4.4: the bot calls
    paper.pre_order_checks through the module, so tests can replace it). Returns the list the failed id goes into."""
    real = paper.pre_order_checks
    failed = []

    def patched(orders, **kwargs):
        out = real(orders, **kwargs)
        buys = [o for o in orders if side_of(o.side) == "buy" and day(o.session) == session]
        if buys:
            out[buys[0].client_order_id][check] = False
            failed.append(buys[0].client_order_id)
        return out

    monkeypatch.setattr(paper, "pre_order_checks", patched)
    return failed


def _assert_paper_failure(book: Book, T: str, E: str):
    """SPEC 3.6, 4.3, 6.6, 6.7: what a paper session whose orders were not all recorded leaves behind."""
    alerts = book.alerts(T, "paper:orders")
    assert len(alerts) == 1 and alerts[0]["severity"] == "ERROR"
    assert alerts[0]["title"] == f"Stock bot [PAPER]: paper orders not placed on {T}"
    assert (f"Nothing was sent to Alpaca. The decision itself stands in the shadow book; the paper stage ends from "
            f"{E}.") in alerts[0]["body"]
    assert any(i["cause"] == "paper:orders" for i in book.bot.ledger.incidents() if i["session"] == T)
    rows = book.events()
    assert len(rows) == 2
    r = rows[1]
    assert (r["to_stage"], r["cause"], r["effective_session"], r["owner_yes"], r["owner_words"]) == \
        ("shadow", "paper_failure", E, 0, "")
    (ep,) = book.paper("SELECT * FROM epochs WHERE epoch=?", (book.e,))
    assert ep["end_cause"] == "paper_failure" and ep["ended_from"] == E
    assert _events(book, kind="ORDERS_FAILED", session=T)
    assert book.bot.ledger.phase_status(T, "DECIDE") == "DONE"
    title = f"Stock bot [SHADOW]: D09 is back in shadow from {E}: its paper orders could not be placed"
    got = [m for m in book.note.sent if m[1] == title]
    assert len(got) == 1 and got[0][0] == "ERROR"
    assert got[0][2].startswith(f"The orders of {T} could not all be recorded (")
    assert (f"That is a bug in the paper path or its data, so the paper stage ended and {T} does not count as clean. "
            "A return to paper needs a fix, ten clean sessions in a row and the owner's yes.") in got[0][2]
    decide = [m for m in book.note.sent if m[1].endswith(f", orders for the close, {T}")]
    assert len(decide) == 1
    assert ("The orders could not all be recorded in the lab's paper simulator: nothing was sent anywhere, and the "
            "paper stage ends after today (see the alert).") in decide[0][2]


def test_T15_a_rejected_order_ends_the_paper_stage(B, A, monkeypatch):
    """T15 (SPEC 3.6, 4.3, 4.4): the first buy of 2026-11-20 fails `tradable`. The rejected order changes nothing in
    the decision (R2): 11-20's state.db rows equal A's."""
    paper = paper_mod()
    failed = _wrap_checks(monkeypatch, paper, T20)
    _run_days(B.bot, [T19])
    for phase in ("OPEN_BOOK", "DECIDE"):
        run_phase(B.bot, T20, phase)
    assert len(failed) == 1
    orders = {o["client_order_id"]: o for o in B.orders(T20)}
    assert orders[failed[0]]["state"] == "REJECTED"
    assert orders[failed[0]]["reason"] == "failed pre-order check(s): tradable"
    assert all(o["state"] == "ACCEPTED" for cid, o in orders.items() if cid != failed[0])
    assert _events(B, order_id=failed[0], kind="REJECTED")
    _assert_paper_failure(B, T20, "2026-11-23")
    for phase in ("CLOSE_BOOK", "REFRESH", "CHECK"):
        run_phase(B.bot, T20, phase)
    assert B.check_detail(T20)["paper"]["parity_ok"] is False
    assert B.bot.ledger.session_record(T20)["clean"] is False
    _run_days(A.bot, [T19, T20])
    assert session_rows(B.root, T20) == session_rows(A.root, T20)
    _run_days(B.bot, ["2026-11-23"])
    assert B.orders("2026-11-23") == []
    titles = [m["title"] for m in B.bot.ledger.messages("2026-11-23") if m["phase"] != "STAGE"]
    assert titles and all(t.startswith("Stock bot [SHADOW]") for t in titles)
    assert len(B.events()) == 2                                  # no second stage event


def test_T16_orders_that_cannot_be_recorded_never_touch_the_decision(B, A, monkeypatch):
    """T16 (SPEC 4.3, B030): PaperBook.record_orders raises at 2026-11-20. The decision stays DONE and equal to A's,
    there are no orders for 11-20, the alert and the automatic return happen, and CHECK finds a parity error."""
    paper = paper_mod()
    real = paper.PaperBook.record_orders

    def boom(self, *args, **kwargs):
        session = kwargs.get("session", args[1] if len(args) > 1 else None)
        if day(session) == T20:
            raise RuntimeError("the paper book could not be written (test)")
        return real(self, *args, **kwargs)

    monkeypatch.setattr(paper.PaperBook, "record_orders", boom)
    _run_days(B.bot, [T19])
    for phase in ("OPEN_BOOK", "DECIDE"):
        run_phase(B.bot, T20, phase)
    assert B.orders(T20) == []
    _assert_paper_failure(B, T20, "2026-11-23")
    for phase in ("CLOSE_BOOK", "REFRESH", "CHECK"):
        run_phase(B.bot, T20, phase)
    _run_days(A.bot, [T19, T20])
    assert session_rows(B.root, T20) == session_rows(A.root, T20)
    assert B.check_detail(T20)["paper"]["parity_ok"] is False
    assert B.bot.ledger.session_record(T20)["clean"] is False


def test_T17_a_suspended_bot_places_sell_orders_only(B):
    """T17 (SPEC 4.4: not_suspended applies to buys only)."""
    _run_days(B.bot, [T19])
    B.bot.ledger.set_flag("suspended", {"session": T19, "rule": "D09", "why": "a stop rule (test)"})
    _run_days(B.bot, [T20])
    orders = B.orders(T20)
    assert orders and {o["side"] for o in orders} == {"sell"}
    assert all(o["state"] == "FILLED" for o in orders)
    assert B.check_detail(T20)["paper"]["parity_ok"] is True
    assert len(B.events()) == 1


def test_T18_missing_1530_bars_mean_no_buy_orders_and_the_sells_still_go(B, research):
    """T18 (SPEC 4.4: fresh applies to buys only; 4.3: qty NULL without a positive ref_price)."""
    _run_days(B.bot, [T19])
    B.bot.provider = _Broken(research, "bars")
    _run_days(B.bot, [T20])
    orders = B.orders(T20)
    assert orders and {o["side"] for o in orders} == {"sell"}
    assert all(o["state"] == "FILLED" for o in orders)
    for o in orders:
        if o["ref_price"] is None or not np.isfinite(o["ref_price"]) or o["ref_price"] <= 0:
            assert o["qty"] is None
    assert B.check_detail(T20)["paper"]["parity_ok"] is True
    assert len(B.events()) == 1


@pytest.mark.parametrize("both", [False, True])
def test_T19_a_paper_book_that_cannot_be_updated_at_the_close(both, B, monkeypatch):
    """T19 (SPEC 4.6, 4.7 step 1): book_close raises once at CLOSE_BOOK of 2026-11-19: CLOSE_BOOK stays DONE, one
    WARNING paper:close_book, the close message says so, and CHECK writes the paper mark (parity ok, clean). When it
    raises at CHECK too: a parity error naming the failed booking, not clean, and a parity_error event."""
    paper = paper_mod()
    real = paper.PaperBook.book_close
    raised = []

    def flaky(self, *args, **kwargs):
        if both or not raised:
            raised.append(1)
            raise RuntimeError("the paper book's disk is full (test)")
        return real(self, *args, **kwargs)

    monkeypatch.setattr(paper.PaperBook, "book_close", flaky)
    for phase in ("OPEN_BOOK", "DECIDE", "CLOSE_BOOK"):
        run_phase(B.bot, T19, phase)
    assert B.bot.ledger.phase_status(T19, "CLOSE_BOOK") == "DONE"
    alerts = B.alerts(T19, "paper:close_book")
    assert len(alerts) == 1 and alerts[0]["severity"] == "WARNING"
    assert alerts[0]["title"] == f"Stock bot [PAPER]: the paper book of {T19} could not be updated"
    assert ". The shadow book is booked as usual; the paper book is tried again at the self-check." in \
        alerts[0]["body"]
    close = [m for m in B.note.sent if m[1] == f"Stock bot [PAPER]: the close, {T19}"]
    assert len(close) == 1 and "the paper book could not be updated" in close[0][2]
    assert "it is tried again at the self-check" in close[0][2]
    assert _paper_mark(B, T19) is None
    for phase in ("REFRESH", "CHECK"):
        run_phase(B.bot, T19, phase)
    assert B.bot.ledger.phase_status(T19, "CHECK") == "DONE"
    paper_check = B.check_detail(T19)["paper"]
    if not both:
        assert _paper_mark(B, T19) is not None
        assert paper_check["parity_ok"] is True
        assert B.bot.ledger.session_record(T19)["clean"] is True
        assert len(B.events()) == 1
    else:
        assert paper_check["parity_ok"] is False
        assert any(d.startswith(f"the paper book of {T19} could not be written") for d in paper_check["differences"])
        assert B.bot.ledger.session_record(T19)["clean"] is False
        r = B.events()[-1]
        assert (r["cause"], r["effective_session"], r["to_stage"]) == ("parity_error", T20, "shadow")


def test_T20_the_paper_book_is_var_stockbot_paper_db_and_never_var_paper_db(tmp_path, ten_days, research, costs):
    """T20 (SPEC 4.1, 8): BotPaths.paper_db and the kill file; the fund side's var/paper.db is never touched."""
    assert sb.BotPaths(tmp_path).paper_db == tmp_path / "paper.db"
    assert sb.BotPaths(tmp_path).kill_file is None
    live = sb.BotPaths.live()
    assert live.paper_db == lab_config.VAR / "stockbot" / "paper.db"
    assert live.kill_file == lab_config.VAR / "KILL"
    fund = tmp_path / "var" / "paper.db"
    fund.parent.mkdir(parents=True)
    fund.write_bytes(b"the fund bots' own paper book (test)")
    b = promote(tmp_path / "var" / "stockbot", ten_days, research, costs)
    try:
        _run_days(b.bot, [T19])
        assert fund.read_bytes() == b"the fund bots' own paper book (test)"
        assert b.paper_db == tmp_path / "var" / "stockbot" / "paper.db" and len(b.orders(T19)) == 4
    finally:
        b.close()


def test_orders_never_wait_on_older_paper_bookkeeping(B):
    """SPEC 2.3 (B014) and 4.3: 2026-11-20's decision runs before 2026-11-19's close is booked; its orders are
    recorded at once (sized from the latest paper mark before it), and both books still match at each CHECK."""
    for T in (T19, T20):
        for phase in ("OPEN_BOOK", "DECIDE"):
            run_phase(B.bot, T, phase)
    assert len(B.orders(T20)) == 4 and all(o["state"] == "ACCEPTED" for o in B.orders(T20))
    for T in (T19, T20):
        for phase in ("OPEN_BOOK", "CLOSE_BOOK", "REFRESH", "CHECK"):
            run_phase(B.bot, T, phase)
    for T in (T19, T20):
        assert B.check_detail(T)["paper"]["parity_ok"] is True
        assert all(o["state"] == "FILLED" for o in B.orders(T))
    assert len(B.events()) == 1


def test_a_skipped_paper_decision_carries_the_book_and_still_gets_parity(B):
    """SPEC 3.3 and 4.7: a DECIDE missed while in paper is SKIPPED with "stage": "paper"; no orders; CLOSE_BOOK
    re-states the carried holdings and CHECK still checks P8 and P9."""
    out = B.bot.run_due(NY("2026-11-19 16:21"))
    assert f"{T19}:DECIDE" in out["skipped"]
    det = B.decide_detail(T19)
    assert B.bot.ledger.phase_status(T19, "DECIDE") == "SKIPPED"
    assert det["stage"] == "paper" and det["epoch"] == B.e
    B.bot.run_due(NY("2026-11-19 16:51"))
    assert B.bot.ledger.phase_status(T19, "CHECK") == "DONE"
    assert B.orders(T19) == []
    assert _paper_mark(B, T19) is not None
    assert B.check_detail(T19)["paper"]["parity_ok"] is True
    held = set(B.bot.ledger.positions("D09", "rule"))
    eod = {p["symbol"] for p in B.paper("SELECT symbol FROM positions_eod WHERE epoch=? AND session=?", (B.e, T19))}
    assert eod == held
    assert len(B.events()) == 1


def test_book_close_is_idempotent(B, monkeypatch):
    """SPEC 4.6 step 1: called again for a session it has booked, book_close returns the stored result and writes
    nothing."""
    paper = paper_mod()
    real = paper.PaperBook.book_close
    calls = []

    def spy(self, *args, **kwargs):
        res = real(self, *args, **kwargs)
        calls.append((args, kwargs, res))
        return res

    monkeypatch.setattr(paper.PaperBook, "book_close", spy)
    for phase in ("OPEN_BOOK", "DECIDE", "CLOSE_BOOK"):
        run_phase(B.bot, T19, phase)
    assert len(calls) == 1
    args, kwargs, first = calls[0]
    assert set(first) >= {"filled", "expired", "equity", "held"} and len(first["filled"]) == 4
    book = paper.PaperBook(B.paper_db, readonly=True)
    before = book.dump()
    getattr(book, "close", lambda: None)()
    book = paper.PaperBook(B.paper_db)
    try:
        again = real(book, *args, **kwargs)
    finally:
        getattr(book, "close", lambda: None)()
    norm = lambda x: json.loads(json.dumps(x, default=str))  # noqa: E731
    assert norm(again) == norm(first)
    book = paper.PaperBook(B.paper_db, readonly=True)
    assert book.dump() == before
    getattr(book, "close", lambda: None)()


# ===================================================================================================== the tables
SPEC_PAPER_DDL = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS epochs (epoch INTEGER PRIMARY KEY, first_session TEXT NOT NULL, opened_from TEXT,
    opened_at TEXT NOT NULL, cause TEXT NOT NULL, ended_from TEXT, ended_at TEXT, end_cause TEXT);
CREATE TABLE IF NOT EXISTS orders (client_order_id TEXT PRIMARY KEY, epoch INTEGER NOT NULL, bot_id TEXT NOT NULL,
    session TEXT NOT NULL, phase TEXT NOT NULL, symbol TEXT NOT NULL, ticker TEXT NOT NULL, side TEXT NOT NULL,
    qty REAL, tif TEXT NOT NULL, ref_price REAL, strategy_weight REAL NOT NULL, target_weight REAL NOT NULL,
    traded_weight REAL NOT NULL, sell_all INTEGER NOT NULL, state TEXT NOT NULL, reason TEXT NOT NULL,
    filled_qty REAL, fill_price REAL, raw_price REAL, cost REAL, notional REAL, cost_rate REAL, gap_qty REAL,
    created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS fills (client_order_id TEXT PRIMARY KEY, epoch INTEGER NOT NULL, bot_id TEXT NOT NULL,
    session TEXT NOT NULL, phase TEXT NOT NULL, symbol TEXT NOT NULL, side TEXT NOT NULL,
    traded_weight REAL NOT NULL, qty REAL NOT NULL, price REAL NOT NULL, price_source TEXT NOT NULL,
    notional REAL NOT NULL, cost REAL NOT NULL, cost_rate REAL NOT NULL, ts TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS positions (epoch INTEGER NOT NULL, bot_id TEXT NOT NULL, symbol TEXT NOT NULL,
    weight REAL NOT NULL, shares REAL NOT NULL, entry_session TEXT NOT NULL, entry_price REAL,
    PRIMARY KEY (epoch, bot_id, symbol));
CREATE TABLE IF NOT EXISTS positions_eod (epoch INTEGER NOT NULL, session TEXT NOT NULL, bot_id TEXT NOT NULL,
    symbol TEXT NOT NULL, weight REAL NOT NULL, shares REAL NOT NULL, close REAL, entry_session TEXT NOT NULL,
    entry_price REAL, PRIMARY KEY (epoch, session, bot_id, symbol));
CREATE TABLE IF NOT EXISTS marks (epoch INTEGER NOT NULL, session TEXT NOT NULL, bot_id TEXT NOT NULL,
    equity REAL NOT NULL, cash REAL NOT NULL, positions_value REAL NOT NULL, ret REAL NOT NULL,
    cash_accrual REAL NOT NULL, pnl REAL NOT NULL, cost_frac REAL NOT NULL, held INTEGER NOT NULL,
    opening INTEGER NOT NULL, PRIMARY KEY (epoch, session, bot_id));
CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, epoch INTEGER,
    session TEXT, bot_id TEXT, order_id TEXT, kind TEXT NOT NULL, detail TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS parity (session TEXT NOT NULL, epoch INTEGER NOT NULL, bot_id TEXT NOT NULL,
    item TEXT NOT NULL, symbol TEXT NOT NULL, field TEXT NOT NULL, paper TEXT, shadow TEXT, ok INTEGER NOT NULL,
    PRIMARY KEY (session, bot_id, item, symbol, field));
"""
PAPER_TABLES = ("meta", "epochs", "orders", "fills", "positions", "positions_eod", "marks", "events", "parity")


def test_the_paper_book_has_the_specified_tables_and_columns(five):
    """SPEC 4.2: every table of paper.db with the columns, types, NOT NULLs and keys of the SQL given; the events
    are of the listed kinds, each with JSON detail."""
    import sqlite3
    spec = sqlite3.connect(":memory:")
    spec.executescript(SPEC_PAPER_DDL)
    con = sqlite3.connect((five["B"] / "paper.db").resolve().as_uri() + "?mode=ro", uri=True)
    try:
        for t in PAPER_TABLES:
            got = [(r[1], str(r[2]).upper(), int(r[3]), int(r[5])) for r in con.execute(f"PRAGMA table_info({t})")]
            want = [(r[1], str(r[2]).upper(), int(r[3]), int(r[5])) for r in spec.execute(f"PRAGMA table_info({t})")]
            assert got == want, t
        kinds = {r[0] for r in con.execute("SELECT DISTINCT kind FROM events")}
        assert kinds <= EVENT_KINDS, kinds - EVENT_KINDS
        for (detail,) in con.execute("SELECT detail FROM events"):
            json.loads(detail)
    finally:
        con.close()
        spec.close()


# ===================================================================================================== D
def _first_fill(book: Book) -> dict:
    return book.paper("SELECT * FROM fills WHERE epoch=? AND session=? ORDER BY client_order_id LIMIT 1",
                      (book.e, T19))[0]


def _eod_rowid(book: Book) -> int:
    return book.paper("SELECT rowid AS r FROM positions_eod WHERE epoch=? AND session=? ORDER BY symbol LIMIT 1",
                      (book.e, T19))[0]["r"]


def _plant(book: Book, plant: str) -> str | None:
    """T21's plants, made after 2026-11-19's REFRESH and before its CHECK. Returns a ticker the difference must name,
    where the SPEC says one."""
    pdb, st, e = book.paper_db, book.root / "state.db", book.e
    f = _first_fill(book)
    cid = f["client_order_id"]
    if plant == "a: price +0.01":
        write(pdb, "UPDATE fills SET price=price+0.01 WHERE client_order_id=?", (cid,))
    elif plant == "b: price +0.004":
        write(pdb, "UPDATE fills SET price=price+0.004 WHERE client_order_id=?", (cid,))
    elif plant == "c: value +0.006":
        write(pdb, "UPDATE fills SET qty=qty+? WHERE client_order_id=?", (0.006 / f["price"], cid))
    elif plant == "c: value +0.004":
        write(pdb, "UPDATE fills SET qty=qty+? WHERE client_order_id=?", (0.004 / f["price"], cid))
    elif plant == "d: cost +0.006":
        write(pdb, "UPDATE fills SET cost=cost+0.006 WHERE client_order_id=?", (cid,))
    elif plant == "e: an eod row deleted":
        write(pdb, "DELETE FROM positions_eod WHERE rowid=?", (_eod_rowid(book),))
    elif plant == "f: an eod weight +1e-9":
        write(pdb, "UPDATE positions_eod SET weight=weight+1e-9 WHERE rowid=?", (_eod_rowid(book),))
    elif plant == "g: equity +0.01":
        write(pdb, "UPDATE marks SET equity=equity+0.01 WHERE epoch=? AND session=? AND opening=0", (e, T19))
    elif plant == "g: cash +0.006":
        write(pdb, "UPDATE marks SET cash=cash+0.006 WHERE epoch=? AND session=? AND opening=0", (e, T19))
    elif plant == "h: a stray filled order":
        held = {p["symbol"] for p in book.paper("SELECT symbol FROM positions_eod WHERE epoch=? AND session=?",
                                                (e, T19))}
        key = sorted(held - {o["symbol"] for o in book.orders(T19)})[0]
        oid = client_order_id("D09", T19, "DECIDE", key)
        now = "2026-11-19T21:21:00+00:00"
        write(pdb, "INSERT INTO orders (client_order_id, epoch, bot_id, session, phase, symbol, ticker, side, qty, tif, "
                   "ref_price, strategy_weight, target_weight, traded_weight, sell_all, state, reason, filled_qty, "
                   "fill_price, raw_price, cost, notional, cost_rate, gap_qty, created_at, updated_at) VALUES "
                   "(?, ?, 'D09', ?, 'DECIDE', ?, ?, 'buy', 1.0, 'cls', 100.0, 0.05, 0.05, 0.05, 0, 'FILLED', "
                   "'planted (test)', 1.0, 100.01, 100.0, 0.01, 100.0, 0.0001, 0.0, ?, ?)",
              (oid, e, T19, key, book.bot.ticker(key), now, now))
        write(pdb, "INSERT INTO fills (client_order_id, epoch, bot_id, session, phase, symbol, side, traded_weight, "
                   "qty, price, price_source, notional, cost, cost_rate, ts) VALUES (?, ?, 'D09', ?, 'DECIDE', ?, "
                   "'buy', 0.05, 1.0, 100.0, 'official close', 100.0, 0.01, 0.0001, ?)", (oid, e, T19, key, now))
    elif plant == "i: a shadow sale at the open":
        held = {p["symbol"] for p in book.paper("SELECT symbol FROM positions_eod WHERE epoch=? AND session=?",
                                                (e, T19))}
        key = sorted(held - {o["symbol"] for o in book.orders(T19)})[0]
        write(st, "INSERT INTO fills (session, phase, rule, book, key, side, weight, shares, price, price_source, "
                  "cost) VALUES (?, 'OPEN_BOOK', 'D09', 'rule', ?, 'sell', 0.05, 5.0, 10.0, 'official open', 0.01)",
              (T19, key))
        return book.bot.ticker(key)
    else:
        raise AssertionError(plant)
    return None


PLANTS = [("a: price +0.01", True), ("b: price +0.004", False), ("c: value +0.006", True),
          ("c: value +0.004", False), ("d: cost +0.006", True), ("e: an eod row deleted", True),
          ("f: an eod weight +1e-9", True), ("g: equity +0.01", True), ("g: cash +0.006", True),
          ("h: a stray filled order", True), ("i: a shadow sale at the open", True)]


@pytest.mark.parametrize("plant, error", PLANTS, ids=[p for p, _ in PLANTS])
def test_T21_planted_differences(plant, error, B):
    """T21 (SPEC 4.7, MONEY_TOL $0.005, WEIGHT_TOL 1e-12), one plant per fresh B.

    Reading: plant (b) moves one paper fill's price by $0.004, inside P4's tolerance, and T21 says "ok". Read
    literally, P5 ("paper qty x price" against "shadow shares x price") would move by qty x $0.004, more than $0.005
    for every fill of 2026-11-19 (each is above 1.8 shares), and make (b) an error. This test follows T21's table:
    P5 compares the value of the two sizes at one price."""
    for phase in ("OPEN_BOOK", "DECIDE", "CLOSE_BOOK", "REFRESH"):
        run_phase(B.bot, T19, phase)
    assert len(B.orders(T19)) == 4 and _paper_mark(B, T19) is not None
    ticker = _plant(B, plant)
    run_phase(B.bot, T19, "CHECK")
    assert B.bot.ledger.phase_status(T19, "CHECK") == "DONE"
    paper_check = B.check_detail(T19)["paper"]
    rows = B.paper("SELECT * FROM parity WHERE session=? AND epoch=?", (T19, B.e))
    assert rows and _events(B, kind="PARITY", session=T19)
    if not error:
        assert paper_check["parity_ok"] is True and paper_check["differences"] == []
        assert all(r["ok"] == 1 for r in rows)
        assert B.bot.ledger.session_record(T19)["clean"] is True
        assert len(B.events()) == 1 and B.alerts(T19, "paper:parity") == []
        return
    assert paper_check["parity_ok"] is False and paper_check["differences"]
    assert any(r["ok"] == 0 for r in rows)
    if ticker is not None:
        assert f"{ticker}: the shadow book sold it at the open but the paper book has no order for it" in \
            paper_check["differences"]
    rec = B.bot.ledger.session_record(T19)
    assert rec["clean"] is False
    assert any(w.startswith("the paper book differed from the shadow book: ") for w in rec["why"])
    alerts = B.alerts(T19, "paper:parity")
    assert len(alerts) == 1 and alerts[0]["severity"] == "ERROR"
    assert alerts[0]["title"] == f"Stock bot [PAPER]: the paper book differed from the shadow book on {T19}"
    assert f". {T19} does not count as clean; the paper stage ends from {T20}." in alerts[0]["body"]
    incidents = [i for i in B.bot.ledger.incidents() if i["session"] == T19 and i["cause"] == "paper:parity"]
    assert len(incidents) == 1 and incidents[0]["detail"]["differences"]
    rows = B.events()
    assert len(rows) == 2
    r = rows[1]
    assert (r["to_stage"], r["cause"], r["effective_session"], r["owner_yes"], r["owner_words"]) == \
        ("shadow", "parity_error", T20, 0, "")
    (ep,) = B.paper("SELECT * FROM epochs WHERE epoch=?", (B.e,))
    assert ep["end_cause"] == "parity_error" and ep["ended_from"] == T20
    title = f"Stock bot [SHADOW]: D09 is back in shadow from {T20}: the paper book differed from the shadow book"
    got = [m for m in B.note.sent if m[1] == title]
    assert len(got) == 1 and got[0][0] == "ERROR" and got[0][2].startswith(f"The nightly check of {T19} found: ")
    assert (f"That is a bug in the paper path or its data, so the paper stage ended and {T19} does not count as "
            "clean. A return to paper needs a fix, ten clean sessions in a row and the owner's yes.") in got[0][2]
    _run_days(B.bot, [T20])
    assert B.orders(T20) == []
    titles = [m["title"] for m in B.bot.ledger.messages(T20) if m["phase"] != "STAGE"]
    assert titles and all(t.startswith("Stock bot [SHADOW]") for t in titles)
    assert len(B.events()) == 2


class _NoClose(sb.ReplayProvider):
    """The replay provider, with no official close for one key on one session (T22)."""

    def __init__(self, research, session, key):
        super().__init__(research)
        self.session, self.key = pd.Timestamp(session), key

    def close_panel(self, bot, session, keys, now=None):
        p = super().close_panel(bot, session, keys, now)
        if pd.Timestamp(session).normalize() == self.session:
            d = int(p.days.get_loc(self.session))
            p.C[d, list(p.keys).index(self.key)] = np.nan         # the panel is a copy (slice_days)
        return p


def _t22_missing_close(B, research) -> dict:
    """T22's setup: 11-19 in full, then 11-20 with no official close for the first key bought that day."""
    _run_days(B.bot, [T19])
    for phase in ("OPEN_BOOK", "DECIDE"):
        run_phase(B.bot, T20, phase)
    buy = [o for o in B.orders(T20) if o["side"] == "buy"][0]
    B.bot.provider = _NoClose(research, T20, buy["symbol"])
    for phase in ("CLOSE_BOOK", "REFRESH", "CHECK"):
        run_phase(B.bot, T20, phase)
    return buy


def test_T22_a_missing_official_close_expires_the_order_and_is_a_parity_error(B, research):
    """T22 (SPEC 4.6 step 2, 4.7, C19): close_panel of 2026-11-20 has NaN in C for a key bought that day. The SPEC's
    last step (2026-11-23 runs with no paper order) is test_T22_b below: it meets a shadow-book flaw that predates the
    paper build, bank B035."""
    buy = _t22_missing_close(B, research)
    o = {x["client_order_id"]: x for x in B.orders(T20)}[buy["client_order_id"]]
    assert o["state"] == "EXPIRED" and o["reason"] == "no official close today"
    assert _events(B, order_id=buy["client_order_id"], kind="EXPIRED")
    assert all(x["state"] == "FILLED" for x in B.orders(T20) if x["client_order_id"] != buy["client_order_id"])
    close = [m for m in B.note.sent if m[1] == f"Stock bot [PAPER]: the close, {T20}"]
    assert len(close) == 1 and f"  order not filled: {buy['ticker']} (no official close today)" in close[0][2]
    assert B.check_detail(T20)["paper"]["parity_ok"] is False
    assert B.bot.ledger.session_record(T20)["clean"] is False
    r = B.events()[-1]
    assert (r["cause"], r["effective_session"], r["to_stage"]) == ("parity_error", "2026-11-23", "shadow")


@pytest.mark.xfail(strict=True, raises=TypeError,
                   reason="bank B035 (open): a stock bought at the close with no official close is booked with no "
                          "entry price, and the next session's OPEN_BOOK fails in Ledger.set_positions; the shadow "
                          "code before the paper build (648ca9e) fails the same way")
def test_T22_b_the_session_after_a_missing_close_runs_in_shadow_with_no_order(B, research):
    """T22's last step (SPEC 4.7, 3.6): after the parity error, 2026-11-23 runs in shadow and places no paper order."""
    _t22_missing_close(B, research)
    B.bot.provider = sb.ReplayProvider(research)
    _run_days(B.bot, ["2026-11-23"])
    assert B.orders("2026-11-23") == []


def test_an_opening_sale_in_stage_paper_is_never_booked_and_ends_in_a_parity_error(B):
    """SPEC 4.5 and 6.7: D09 never sells at the open, but if the shadow book ever books an OPEN_BOOK sale after a
    paper session, the paper book books nothing, one ERROR alert paper:open_sale goes out with an incident, and the
    session's CHECK finds the P1 difference and sends the bot back to shadow. (The sale is made by hand: 11-19's
    target for one key is set to leave at the next open.)"""
    _run_days(B.bot, [T19])
    entered = sorted(k for k, v in B.bot.ledger.entries(T19, "D09", "rule").items() if v == T19)
    key = entered[0]
    ticker = B.bot.ticker(key)
    assert write(B.root / "state.db", "UPDATE targets SET next_bars=0 WHERE session=? AND rule='D09' AND "
                                      "book='rule' AND key=?", (T19, key)) == 1
    run_phase(B.bot, T20, "OPEN_BOOK")
    assert any(f["phase"] == "OPEN_BOOK" and f["key"] == key for f in rule_fills(B, T20))
    assert not [x for x in B.orders(T20) if x["phase"] != "DECIDE"]
    assert B.paper("SELECT * FROM fills WHERE session=?", (T20,)) == []
    alerts = B.alerts(T20, "paper:open_sale")
    assert len(alerts) == 1 and alerts[0]["severity"] == "ERROR"
    assert alerts[0]["title"] == f"Stock bot [PAPER]: an opening sale in stage paper on {T20}"
    assert alerts[0]["body"].startswith(f"{ticker}. D09 never sells at the open and this build places closing-auction "
                                        "orders only; the paper book did not book it and the self-check will report "
                                        "it.")
    assert any("open_sale" in i["cause"] for i in B.bot.ledger.incidents() if i["session"] == T20)
    for phase in ("DECIDE", "CLOSE_BOOK", "REFRESH", "CHECK"):
        run_phase(B.bot, T20, phase)
    paper_check = B.check_detail(T20)["paper"]
    assert paper_check["parity_ok"] is False
    assert f"{ticker}: the shadow book sold it at the open but the paper book has no order for it" in \
        paper_check["differences"]
    r = B.events()[-1]
    assert (r["cause"], r["effective_session"]) == ("parity_error", "2026-11-23")
