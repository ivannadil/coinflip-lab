"""D09's paper stage after the independent review (research/drafts/d09-paper/SPEC.md): the three faults it found in
the mirror and in `status` (F3, F5, F6), and tests for safety rules that were right but untested, each written to fail
on a wrong implementation the review planted (M13, M57, M21, M58 of research/drafts/d09-paper/MUTANTS.md, and X4, X6,
X13). Paper only: a tripwire fails any socket connect or HTTP call, Alpaca is a fake transport with fake PKTEST keys,
and the bot runs on copies of the test ledger in temporary folders."""
from __future__ import annotations

import json
import os
import socket
import sqlite3
import stat
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

from qlab.execution.broker import OrderState, client_order_id
from qlab.stockbot import bot as sb
from qlab.stockbot import clock, mirror, paper, stage
from qlab.stockbot.ledger import Ledger

from .test_d09_paper_build import (KEY, SECRET, FakeAlpaca, NY, Resp, book_of, copy_ten, factory_for, make_bot,
                                   promoted, real_cfg)
from .test_d09_paper_build import costs, research, ten_days  # noqa: F401  (the shared fixtures)
from .test_stockbot import _run_days

T = "2026-11-19"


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


class HookAlpaca(FakeAlpaca):
    """FakeAlpaca whose POST can be answered by a hook: `post_hook(body)` returns None (accepted), "raise" (no answer)
    or an HTTP status code."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.post_hook = None

    def __call__(self, method, url, headers=None, json=None, params=None, timeout=None):
        if method == "POST" and self.post_hook is not None:
            what = self.post_hook(json)
            if what == "raise":
                self.calls.append((method, url, json, params))
                raise ConnectionError("no answer")
            if isinstance(what, int):
                self.calls.append((method, url, json, params))
                return Resp(what, {})
        return super().__call__(method, url, headers=headers, json=json, params=params, timeout=timeout)


class CountingFactory:
    def __init__(self, fake):
        self.fake = fake
        self.calls = 0

    def __call__(self):
        self.calls += 1
        return factory_for(self.fake)()


def paper_rows(root, sql: str, args=()) -> list[dict]:
    with book_of(root) as book:
        return book._rows(sql, args)


def insert_mirror_row(root, *, epoch, session, key, ticker, side="buy", qty, status, filled=None, avg=None):
    """A mirror_orders row as an earlier send and read would have left it."""
    con = sqlite3.connect(Path(root) / "paper.db")
    try:
        con.execute("INSERT INTO mirror_orders (client_order_id, sim_order_id, epoch, bot_id, session, symbol, ticker, "
                    "side, qty, status, why, filled_qty, filled_avg_price, updated_at) VALUES "
                    "(?, ?, ?, 'D09', ?, ?, ?, ?, ?, ?, '', ?, ?, 'x')",
                    (mirror.mirror_id("D09", session, key), client_order_id("D09", session, "DECIDE", key), int(epoch),
                     session, key, ticker, side, int(qty), status, filled, avg))
        con.commit()
    finally:
        con.close()


def due_on_the_19th(bot) -> list[str]:
    """The keys D09 sells at the close of 2026-11-19: those it bought on 11-05 (ten sessions earlier)."""
    keys = sorted(k for k, e in bot.ledger.entries("2026-11-18", "D09", "rule").items() if e == "2026-11-05")
    assert keys, "the test ledger should hold stocks bought on 2026-11-05"
    return keys


def mirror_on(ten_days, research, costs, tmp_path, fake, at, name="M", factory=None):
    """A bot promoted on the test ledger (paper from 2026-11-19), with the mirror on, a fake Alpaca and its clock."""
    root = tmp_path / name
    b, res = promoted(ten_days, root, research, costs)
    b.close()
    bot = make_bot(root, research, costs, cfg=real_cfg(True), mirror_adapter_factory=factory or factory_for(fake))
    bot.live_clock = at if callable(at) else (lambda: at)
    return bot, root, res["epoch"]


def decide(bot, session=T, at=None):
    bot.run_phase(session, "OPEN_BOOK", clock.times(pd.Timestamp(session))["OPEN_BOOK"] + pd.Timedelta(minutes=1))
    bot.run_phase(session, "DECIDE", at or NY(f"{session} 15:48"))


def rest_of(bot, session=T):
    for phase in ("CLOSE_BOOK", "REFRESH", "CHECK"):
        bot.run_phase(session, phase, clock.times(pd.Timestamp(session))[phase] + pd.Timedelta(minutes=1))


def mirror_alerts(bot, session=T) -> list[dict]:
    return [a for a in bot.ledger.alerts(100) if a["session"] == session and a["cause"].startswith("mirror:")]


def health(root, session=T) -> dict:
    return {h["check_name"]: (h["ok"], h["detail"]) for h in paper_rows(root, "SELECT * FROM mirror_health WHERE "
                                                                               "session=?", (session,))}


def one_book(tmp_path, cfg=None, fake=None, alerts=None):
    """A paper book with one open paper stage and a mirror over it, without a bot (for the send step alone)."""
    path = tmp_path / "paper.db"
    with paper.PaperBook(path) as book:
        book.open_epoch(1, first_session="2026-11-05", opened_from="2026-11-04", cause="owner",
                        mark_session="2026-11-04", books={"D09": {"equity": 9620.38, "positions": {}}})
    alert = (lambda *a: alerts.append(a)) if alerts is not None else None
    return path, mirror.Mirror(path, cfg or real_cfg(True), factory_for(fake), alert=alert)


def accepted(key, side, *, session=T, ref=89.83, ticker=None, state=OrderState.ACCEPTED):
    o = paper.trade_orders("D09", session, [{"key": key, "ticker": ticker or key, "side": side, "traded_weight": 0.05,
                                            "ref_price": ref, "reason": "test"}], 9620.38)[0]
    o.state = state
    return o


# =====================================================================================================================
# F3: a look-up that fails stops the send step with a row for every order, `send` not ok and one warning
# =====================================================================================================================
def test_a_failed_lookup_stops_the_send_step_with_rows_and_one_warning(ten_days, research, costs, tmp_path):
    fake = FakeAlpaca()
    fake.status_on[("GET", "/v2/orders:by_client_order_id")] = 500
    bot, root, e = mirror_on(ten_days, research, costs, tmp_path, fake, NY(f"{T} 15:48"))
    try:
        for k in due_on_the_19th(bot):                 # earlier buys not yet confirmed: the step looks them up
            insert_mirror_row(root, epoch=e, session="2026-11-18", key=k, ticker=bot.ticker(k), qty=7,
                              status="accepted")
        decide(bot)
        assert any(c[1].endswith("/v2/orders:by_client_order_id") for c in fake.calls)
        assert fake.posts() == []
        orders = paper_rows(root, "SELECT * FROM orders WHERE session=?", (T,))
        rows = {r["sim_order_id"]: r for r in paper_rows(root, "SELECT * FROM mirror_orders WHERE session=?", (T,))}
        assert orders and set(rows) == {o["client_order_id"] for o in orders}
        for r in rows.values():
            assert r["status"] == "not_sent" and r["qty"] == 0
            assert r["why"].startswith("the paper account could not be reached (") and "HTTP 500" in r["why"]
        assert health(root)["send"][0] == 0
        warnings = mirror_alerts(bot)
        assert [(a["cause"], a["severity"]) for a in warnings] == [("mirror:send", "WARNING")]
        assert all(r["status"] == "accepted" for r in paper_rows(root, "SELECT * FROM mirror_orders WHERE "
                                                                         "session='2026-11-18'"))
        assert bot.ledger.phase_status(T, "DECIDE") == "DONE" and all(o["state"] == "ACCEPTED" for o in orders)
        rest_of(bot)
        assert json.loads(bot.ledger.phase(T, "CHECK")["detail"])["paper"]["parity_ok"] is True
        assert bot.ledger.session_record(T)["clean"] is True
        assert len(mirror_alerts(bot)) == 1
    finally:
        bot.close()


# =====================================================================================================================
# F5: the time is read again right before each POST, after its `sending` row is written
# =====================================================================================================================
def test_a_slow_write_before_a_post_past_the_cutoff_sends_nothing(ten_days, research, costs, tmp_path, monkeypatch):
    now = {"t": NY(f"{T} 15:49:20")}
    fake = FakeAlpaca(clock_fn=lambda: now["t"])
    bot, root, e = mirror_on(ten_days, research, costs, tmp_path, fake, lambda: now["t"])
    original = mirror.Mirror._insert

    def slow_insert(book, **row):
        written = original(book, **row)
        if row.get("status") == "sending":
            now["t"] = NY(f"{T} 15:49:31")             # the write waited eleven seconds on a busy database
        return written
    monkeypatch.setattr(mirror.Mirror, "_insert", staticmethod(slow_insert))
    try:
        decide(bot, at=NY(f"{T} 15:49:20"))
        assert fake.posts() == []
        buys = paper_rows(root, "SELECT * FROM mirror_orders WHERE session=? AND side='buy'", (T,))
        assert buys and all(r["status"] == "not_sent" and r["qty"] == 0 for r in buys)
        assert all("15:49:31" in r["why"] and "past 15:49:30" in r["why"] for r in buys)
        assert not paper_rows(root, "SELECT * FROM mirror_orders WHERE status='sending'")
        assert health(root)["send"][0] == 0
        assert [(a["cause"], a["severity"]) for a in mirror_alerts(bot)] == [("mirror:send", "WARNING")]
        rest_of(bot)
        assert bot.ledger.session_record(T)["clean"] is True
    finally:
        bot.close()


# =====================================================================================================================
# F6: a paper book that cannot be read is one status line, never a failure of `status`
# =====================================================================================================================
@pytest.mark.parametrize("damage", ["corrupt", "unreadable"])
def test_status_survives_a_paper_book_that_cannot_be_read(ten_days, research, costs, tmp_path, monkeypatch, capsys,
                                                          damage):
    bot, res = promoted(ten_days, tmp_path / "B", research, costs)
    path = tmp_path / "B" / "paper.db"
    try:
        if damage == "corrupt":
            path.write_bytes(b"this is not a database at all " * 100)
        else:
            path.chmod(0)
            if os.access(path, os.R_OK):
                pytest.skip("this account reads files whatever their permissions")
        text = sb.format_status(bot.status())
        want = "OperationalError" if damage == "unreadable" else "DatabaseError"
        assert f"Paper book: var/stockbot/paper.db could not be read ({want})" in text
        assert "STAGE RECORD PROBLEM" in text                     # and the bot acts in shadow meanwhile
        from qlab.stockbot import cli as sbcli
        monkeypatch.setattr(sb.BotPaths, "live", classmethod(lambda cls: cls(tmp_path / "B")))
        monkeypatch.setattr("qlab.stockbot.config.load", lambda *a, **k: real_cfg())
        capsys.readouterr()
        assert sbcli.cmd_stockbot(SimpleNamespace(action="status", arg=None, dry_run=False, owner_yes=False)) == 0
        assert "could not be read" in capsys.readouterr().out
    finally:
        path.chmod(stat.S_IRUSR | stat.S_IWUSR)
        bot.close()


# =====================================================================================================================
# M13: what the mirror holds is what filled, not what it sent
# =====================================================================================================================
def test_the_mirror_sells_what_filled_never_what_it_sent(ten_days, research, costs, tmp_path):
    fake = FakeAlpaca()
    bot, root, e = mirror_on(ten_days, research, costs, tmp_path, fake, NY(f"{T} 15:48"))
    try:
        due = due_on_the_19th(bot)
        for k in due:                                  # the mirror sent 26 and 3 filled; the owner holds 100 himself
            insert_mirror_row(root, epoch=e, session="2026-11-18", key=k, ticker=bot.ticker(k), qty=26,
                              status="canceled", filled=3.0, avg=100.0)
            fake.positions.append({"symbol": bot.ticker(k), "qty": "103"})
        decide(bot)
        sells = {b["symbol"]: b["qty"] for _, _, b, _ in fake.posts() if b["side"] == "sell"}
        assert sells == {bot.ticker(k): "3" for k in due}
    finally:
        bot.close()


# =====================================================================================================================
# M57: back to shadow makes no call to Alpaca, not even while it runs
# =====================================================================================================================
def test_back_to_shadow_makes_no_call_while_the_mirror_holds_shares(ten_days, research, costs, tmp_path):
    fake = FakeAlpaca()
    factory = CountingFactory(fake)
    bot, root, e = mirror_on(ten_days, research, costs, tmp_path, fake, NY(f"{T} 15:48"), factory=factory)
    try:
        decide(bot)
        posts = fake.posts()
        assert posts
        for _, _, body, _ in posts:                    # every buy filled in full
            fake.by_id[body["client_order_id"]] = {"id": "b", "status": "filled", "filled_qty": body["qty"],
                                                   "filled_avg_price": "100.0"}
            fake.positions.append({"symbol": body["symbol"], "qty": body["qty"]})
        rest_of(bot)
        holds = bot.mirror.holdings(e)
        assert holds and set(holds) == {b["symbol"] for _, _, b, _ in posts}
        calls, made = len(fake.calls), factory.calls   # every call the fake gets, as it is made, is in fake.calls
        out = bot.back_to_shadow("stop (test)", now=NY(f"{T} 20:00"))
        assert out["effective_session"] == "2026-11-20"
        assert fake.calls[calls:] == [] and factory.calls == made
        message = bot.ledger.messages("2026-11-20")[-1]
        assert "The Alpaca paper account still holds what the mirror bought" in message["body"]
    finally:
        bot.close()


# =====================================================================================================================
# M21: ten clean sessions IN A ROW, never ten clean in all
# =====================================================================================================================
@pytest.mark.parametrize("case", ["12 of 13, 1 in a row", "10 of 11, a not-clean one among the last ten"])
def test_the_promotion_needs_ten_clean_in_a_row_not_ten_in_all(ten_days, research, costs, tmp_path, case):
    bot = make_bot(copy_ten(ten_days, tmp_path / "x"), research, costs)
    try:
        if case.startswith("12"):
            for s in ("2026-10-30", "2026-11-03", "2026-11-04"):
                bot.ledger.set_session(s, True, [])
            bot.ledger.set_session("2026-11-17", False, ["not clean (test)"])
        else:
            bot.ledger.set_session("2026-11-04", True, [])
            bot.ledger.set_session("2026-11-12", False, ["not clean (test)"])
        c = bot.ledger.clean_counts()
        assert c["clean"] >= 10 and c["clean_in_a_row"] < 10
        ok, text = sb.promotion_check(bot, True, NY("2026-11-18 18:00"))
        assert not ok
        assert text == (f"refused: {c['clean_in_a_row']} clean session(s) in a row ({c['clean']} of {c['sessions']} in "
                        "all); ten in a row are needed, and the count restarts after any session that is not clean")
        with pytest.raises(sb.PromotionRefused):
            bot.promote_to_paper("yes (test)", now=NY("2026-11-18 18:00"))
        assert stage.events(bot.ledger) == [] and not (tmp_path / "x" / "paper.db").exists()
    finally:
        bot.close()


# =====================================================================================================================
# M58: an order that got no answer is looked up by its client id and never sent again
# =====================================================================================================================
def test_a_post_without_an_answer_is_looked_up_and_never_sent_again(tmp_path):
    fake = HookAlpaca()
    a, b = accepted("SNDK", "buy"), accepted("LRCX", "buy", ref=150.0)
    a_id = mirror.mirror_id("D09", T, "SNDK")
    fake.post_hook = lambda body: "raise" if body["client_order_id"] == a_id else None
    path, m = one_book(tmp_path, fake=fake)
    at = lambda: NY(f"{T} 15:48")                      # noqa: E731
    m.send_for_decision(T, 1, [a], equity_prev=9620.38, split_factor={}, now_fn=at)
    with paper.PaperBook(path, readonly=True) as book:
        row = book._rows("SELECT * FROM mirror_orders WHERE client_order_id=?", (a_id,))[0]
    assert row["status"] == "unknown" and row["why"] == "no answer from Alpaca (paper broker unreachable: ConnectionError)"

    def posts_of(cid):
        return [c for c in fake.calls if c[0] == "POST" and c[2]["client_order_id"] == cid]
    assert len(posts_of(a_id)) == 1
    m.send_for_decision(T, 1, [a], equity_prev=9620.38, split_factor={}, now_fn=at)        # the same step again
    m.send_for_decision(T, 1, [a, b], equity_prev=9620.38, split_factor={}, now_fn=at)     # and with a new order
    assert len(posts_of(a_id)) == 1 and len(posts_of(mirror.mirror_id("D09", T, "LRCX"))) == 1
    fake.by_id[a_id] = {"id": "b-9", "status": "filled", "filled_qty": "26", "filled_avg_price": "89.90"}
    fake.by_id[mirror.mirror_id("D09", T, "LRCX")] = {"id": "b-1", "status": "filled", "filled_qty": "16",
                                                      "filled_avg_price": "150.10"}
    m.sync(T, 1, official={}, model_bps={})
    lookups = [c for c in fake.calls if c[1].endswith("/v2/orders:by_client_order_id")]
    assert {"client_order_id": a_id} in [c[3] for c in lookups]
    with paper.PaperBook(path, readonly=True) as book:
        row = book._rows("SELECT * FROM mirror_orders WHERE client_order_id=?", (a_id,))[0]
        values = json.dumps(book.dump(), default=str)
    assert (row["status"], row["filled_qty"]) == ("filled", 26.0) and len(posts_of(a_id)) == 1
    assert KEY not in values and SECRET not in values


# =====================================================================================================================
# X4: a second paper stage never sells what the mirror bought in the first
# =====================================================================================================================
def test_a_second_paper_stage_never_sells_what_the_first_one_bought(ten_days, research, costs, tmp_path):
    fake = FakeAlpaca()
    off, first = promoted(ten_days, tmp_path / "M", research, costs)   # the mirror is off for a promotion (check 6)
    root, e1 = tmp_path / "M", first["epoch"]
    try:
        due = due_on_the_19th(off)
        for k in due:                                  # bought and filled in paper stage 1; the account holds them
            insert_mirror_row(root, epoch=e1, session="2026-11-18", key=k, ticker=off.ticker(k), qty=5,
                              status="filled", filled=5.0, avg=100.0)
            fake.positions.append({"symbol": off.ticker(k), "qty": "5"})
        assert off.back_to_shadow("stop (test)", now=NY("2026-11-18 18:30"))["ended_epoch"] == e1
        e2 = off.promote_to_paper("Yes again (test)", now=NY("2026-11-18 19:00"))["epoch"]
        assert e2 != e1 and off.stage_view(T).epoch == e2
    finally:
        off.close()
    bot = make_bot(root, research, costs, cfg=real_cfg(True), mirror_adapter_factory=factory_for(fake))
    bot.live_clock = lambda: NY(f"{T} 15:48")
    try:
        decide(bot)
        sells = paper_rows(root, "SELECT * FROM mirror_orders WHERE session=? AND side='sell'", (T,))
        assert {r["symbol"] for r in sells} == set(due) and all(r["epoch"] == e2 for r in sells)
        assert all(r["status"] == "not_sent" and r["why"] == mirror.WHY_NONE_HELD for r in sells)
        assert not [b for _, _, b, _ in fake.posts() if b["side"] == "sell"]
    finally:
        bot.close()


# =====================================================================================================================
# X6: promote, back, promote again is a sound record that acts in paper
# =====================================================================================================================
def test_promote_back_and_promote_again_is_a_sound_record(ten_days, research, costs, tmp_path):
    bot, first = promoted(ten_days, tmp_path / "B", research, costs)
    try:
        bot.back_to_shadow("stop (test)", now=NY("2026-11-18 18:30"))
        second = bot.promote_to_paper("Yes again (test)", now=NY("2026-11-18 19:00"))
        events = stage.events(bot.ledger)
        assert [(x["to_stage"], x["cause"], x["effective_session"]) for x in events] == [
            ("paper", "owner", "2026-11-19"), ("shadow", "owner", "2026-11-19"), ("paper", "owner", "2026-11-19")]
        assert [x["prev_sha"] for x in events] == ["", events[0]["sha"], events[1]["sha"]]
        assert bot.ledger.get_flag("stage_head") == {"id": events[2]["id"], "sha": events[2]["sha"]}
        assert stage.verify(bot.ledger, bot.cfg) == []
        view = bot.stage_view(T)
        assert (view.stage, view.acting, view.epoch, view.problems) == ("paper", "paper", second["epoch"], ())
        _run_days(bot, [T, "2026-11-20"])
        for s in (T, "2026-11-20"):
            det = json.loads(bot.ledger.phase(s, "DECIDE")["detail"])
            assert (det["stage"], det["epoch"]) == ("paper", second["epoch"])
            assert json.loads(bot.ledger.phase(s, "CHECK")["detail"])["paper"]["parity_ok"] is True
            assert bot.ledger.session_record(s)["clean"] is True
        assert not [a for a in bot.ledger.alerts(100) if a["cause"].startswith("stage:")]
        assert not [i for i in bot.ledger.incidents() if i["cause"].startswith("stage:")]
        with book_of(tmp_path / "B") as book:
            assert book.epoch(first["epoch"])["end_cause"] == "owner"
            assert {o["epoch"] for o in book.orders()} == {second["epoch"]}
    finally:
        bot.close()


# =====================================================================================================================
# X13: the send step itself refuses orders that were not all ACCEPTED
# =====================================================================================================================
@pytest.mark.parametrize("state", [OrderState.REJECTED, OrderState.PROPOSED])
def test_the_send_step_refuses_orders_not_all_accepted(tmp_path, state):
    fake = FakeAlpaca()
    alerts = []
    path, m = one_book(tmp_path, fake=fake, alerts=alerts)
    orders = [accepted("SNDK", "buy"), accepted("LRCX", "buy", ref=150.0, state=state)]
    report = m.send_for_decision(T, 1, orders, equity_prev=9620.38, split_factor={},
                                 now_fn=lambda: NY(f"{T} 15:48"))
    assert fake.calls == []
    assert report["why"] == mirror.WHY_ORDERS
    assert health(tmp_path, T)["preconditions"] == (0, mirror.WHY_ORDERS)
    assert alerts == []                                # the paper:orders alert covers it, not the mirror
    with paper.PaperBook(path, readonly=True) as book:
        assert book._rows("SELECT * FROM mirror_orders") == []
