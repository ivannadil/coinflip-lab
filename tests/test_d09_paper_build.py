"""D09's paper stage, the builder's own tests (research/drafts/d09-paper/SPEC.md). Paper only: no test reaches the
network (a tripwire fails any socket connect or HTTP call), Alpaca is a fake transport, and the keys are fake PKTEST
ones. The research caches are needed for the bot's runs; those tests skip when the caches are absent."""
from __future__ import annotations

import ast
import dataclasses
import hashlib
import json
import math
import os
import re
import shutil
import socket
import sqlite3
import subprocess
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from qlab import cal
from qlab import config as lab_config
from qlab.execution.alpaca_paper import PAPER_URL, AlpacaPaper, AlpacaPaperError
from qlab.execution.broker import TIF, Order, OrderState, Side, client_order_id
from qlab.stockbot import bot as sb
from qlab.stockbot import clock, messages, mirror, paper, stage
from qlab.stockbot.config import StockBotConfigError, load, parse
from qlab.stockbot.ledger import Ledger

from .test_stockbot import FakeNotifier, _Broken, _config, _run_days, costs, research, ten_days  # noqa: F401

REPO = Path(__file__).resolve().parents[1]
KEY, SECRET = "PKTEST1", "s3cr3t-test-only"
WEEK = ["2026-11-19", "2026-11-20", "2026-11-23", "2026-11-24", "2026-11-25"]


# =====================================================================================================================
# fences and fixtures
# =====================================================================================================================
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


def NY(text):
    return pd.Timestamp(text, tz="America/New_York")


def real_cfg(mirror_on: bool = False):
    """The real config/stockbot.yaml (D09's sealed entry) with the mirror switch set by the test, whatever the real
    file says: the owner switches it on there with his words (SPEC section 13)."""
    c = load(REPO / "config" / "stockbot.yaml")
    return dataclasses.replace(c, mirror_enabled=bool(mirror_on), mirror_owner_words="yes (test)" if mirror_on else None)


class Resp:
    def __init__(self, status, body):
        self.status_code = status
        self._body = body

    def json(self):
        return self._body


class FakeAlpaca:
    """Alpaca's paper API as a transport: records every call and answers from what the test sets."""

    def __init__(self, clock_fn=None, session="2026-11-19"):
        self.calls = []
        self.clock_fn = clock_fn
        self.session = session
        self.account = {"status": "ACTIVE", "trading_blocked": False, "account_blocked": False, "cash": "100000",
                        "equity": "100000"}
        self.positions = []
        self.by_id = {}
        self.clock_answer = None
        self.raise_on = None            # "all", or a method
        self.status_on = {}             # (method, path) -> HTTP status
        self.n = 0

    def __call__(self, method, url, headers=None, json=None, params=None, timeout=None):
        assert url.startswith(PAPER_URL + "/"), url
        assert headers["APCA-API-KEY-ID"].startswith("PK") and timeout == mirror.REQUEST_TIMEOUT
        self.calls.append((method, url, json, params))
        path = url[len(PAPER_URL):]
        if self.raise_on in ("all", method):
            raise ConnectionError("no route")
        code = self.status_on.get((method, path)) or self.status_on.get(("*", "*"))
        if code:
            return Resp(code, {})
        if path == "/v2/clock":
            if self.clock_answer is not None:
                return Resp(200, self.clock_answer)
            now = self.clock_fn() if self.clock_fn else NY(f"{self.session} 15:48")
            return Resp(200, {"timestamp": now.isoformat(), "is_open": True,
                              "next_close": f"{self.session}T16:00:00-05:00", "next_open": "x"})
        if path == "/v2/account":
            return Resp(200, dict(self.account))
        if path == "/v2/positions":
            return Resp(200, list(self.positions))
        if path == "/v2/orders" and method == "POST":
            self.n += 1
            return Resp(200, {"id": f"b-{self.n}", "status": "accepted"})
        if path == "/v2/orders:by_client_order_id":
            cid = params["client_order_id"]
            if cid not in self.by_id:
                return Resp(404, {})
            return Resp(200, self.by_id[cid])
        return Resp(404, {})

    def posts(self):
        return [c for c in self.calls if c[0] == "POST"]


def factory_for(fake):
    return lambda: AlpacaPaper(KEY, SECRET, transport=fake, timeout=mirror.REQUEST_TIMEOUT)


def copy_ten(ten_days, root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    shutil.copy(Path(ten_days) / "state.db", root / "state.db")
    return root


def make_bot(root, research, costs, cfg=None, note=None, **kw):
    return sb.StockBot(cfg or real_cfg(), sb.BotPaths(root, kill_file=Path(root) / "KILL"), note or FakeNotifier(),
                       sb.ReplayProvider(research), costs=costs, **kw)


def promoted(ten_days, root, research, costs, **kw):
    bot = make_bot(copy_ten(ten_days, root), research, costs, **kw)
    res = bot.promote_to_paper("Yes, promote it (test)", now=NY("2026-11-18 18:00"))
    return bot, res


def book_of(root) -> paper.PaperBook:
    return paper.PaperBook(Path(root) / "paper.db", readonly=True)


# =====================================================================================================================
# the stage record (no research data needed)
# =====================================================================================================================
def test_an_empty_ledger_is_shadow_and_sound(tmp_path):
    led = Ledger(tmp_path / "state.db")
    try:
        v = stage.stage_at(led, real_cfg(), "2026-11-19")
        assert (v.stage, v.acting, v.epoch, v.event, v.problems) == ("shadow", "shadow", None, None, ())
        assert stage.verify(led, real_cfg()) == []
        assert stage.MIN_CLEAN == 10 and stage.STAGES == ("shadow", "paper")
    finally:
        led.close()


def _counts(led, n):
    for i, s in enumerate(cal.sessions("2026-11-05", "2026-11-30")[:n]):
        led.set_session(s, True, [])


def test_a_recorded_event_is_chained_and_hand_edits_are_found(tmp_path, monkeypatch):
    led = Ledger(tmp_path / "state.db")
    try:
        _counts(led, 10)
        ev = stage.record(led, to_stage="paper", effective_session="2026-11-19", cause="owner", owner_yes=1,
                          owner_words="yes", detail={"b": 1, "a": 2})
        row = stage.events(led)[0]
        text = json.dumps([row["prev_sha"], row["id"], row["at"], row["to_stage"], row["effective_session"],
                           row["cause"], row["owner_yes"], row["owner_words"], row["clean_in_a_row"], row["clean"],
                           row["sessions"], row["last_booked_session"], row["detail"]], separators=(",", ":"))
        assert row["sha"] == hashlib.sha256(text.encode()).hexdigest() == ev["sha"] and row["prev_sha"] == ""
        assert row["detail"] == json.dumps({"b": 1, "a": 2}, sort_keys=True)
        assert led.get_flag("stage_head") == {"id": ev["id"], "sha": ev["sha"]}
        assert stage.verify(led, real_cfg()) == []
        v = stage.stage_at(led, real_cfg(), "2026-11-19")
        assert (v.stage, v.acting, v.epoch) == ("paper", "paper", ev["id"])
        assert stage.stage_at(led, real_cfg(), "2026-11-18").stage == "shadow"
        ev2 = stage.record(led, to_stage="shadow", effective_session="2026-11-19", cause="owner", owner_yes=1)
        assert stage.events(led)[1]["prev_sha"] == ev["sha"]
        assert stage.stage_at(led, real_cfg(), "2026-11-19").stage == "shadow"        # the later one wins
        assert led.dump()["stage_events"][0].get("at") is None
        # hand edits
        led.con.execute("UPDATE stage_events SET owner_words='changed' WHERE id=?", (ev["id"],))
        led.con.commit()
        assert f"the stage record was changed outside the bot (event {ev['id']})" in stage.verify(led, real_cfg())
        v = stage.stage_at(led, real_cfg(), "2026-11-19")
        assert v.acting == "shadow" and v.problems
        led.con.execute("DELETE FROM flags WHERE name='stage_head'")
        led.con.commit()
        assert any(p.startswith("the stage record was changed outside the bot (its last event is "
                                f"{ev2['id']}, the bot recorded none)") for p in stage.verify(led, real_cfg()))
        bad = dataclasses.replace(real_cfg(), stage="paper")
        assert stage.verify(led, bad)[0] == ("config/stockbot.yaml says stage: paper; the stage is not set there and "
                                             "must say shadow")
    finally:
        led.close()


def test_events_the_bot_never_writes_are_problems(tmp_path, monkeypatch):
    led = Ledger(tmp_path / "state.db")
    try:
        _counts(led, 3)
        ev = stage.record(led, to_stage="paper", effective_session="2026-11-19", cause="owner", owner_yes=1,
                          owner_words="yes")
        assert any(p.startswith(f"stage event {ev['id']} is not one the bot writes (")
                   for p in stage.verify(led, real_cfg()))                      # three clean sessions only
        ev = stage.record(led, to_stage="paper", effective_session="2026-11-21", cause="kill_switch")
        assert sum(p.startswith(f"stage event {ev['id']} is not one the bot writes (") for p in
                   stage.verify(led, real_cfg())) == 1
        ev = stage.record(led, to_stage="paper", effective_session="2026-11-20", cause="replay")
        assert not any("does not belong in the live ledger" in p for p in stage.verify(led, real_cfg()))
        monkeypatch.setattr(sb.BotPaths, "live", classmethod(lambda cls: cls(tmp_path)))
        assert f"stage event {ev['id']} came from a replay and does not belong in the live ledger" in \
            stage.verify(led, real_cfg())
    finally:
        led.close()


def test_the_effective_session(tmp_path):
    led = Ledger(tmp_path / "state.db")
    try:
        f = stage.effective_session
        assert f(led, NY("2026-11-19 09:00"), before_runup=True) == pd.Timestamp("2026-11-19")
        assert f(led, NY("2026-11-19 15:31:59"), before_runup=True) == pd.Timestamp("2026-11-19")
        assert f(led, NY("2026-11-19 15:32:00"), before_runup=True) == pd.Timestamp("2026-11-20")
        assert f(led, NY("2026-11-19 15:50"), before_runup=False) == pd.Timestamp("2026-11-19")
        assert f(led, NY("2026-11-21 10:00"), before_runup=True) == pd.Timestamp("2026-11-23")
        assert f(led, NY("2026-11-27 12:31:59"), before_runup=True) == pd.Timestamp("2026-11-27")
        assert f(led, NY("2026-11-27 12:32:00"), before_runup=True) == pd.Timestamp("2026-11-30")
        led.set_phase("2026-11-19", "DECIDE", "DONE", {})
        assert f(led, NY("2026-11-19 15:50"), before_runup=False) == pd.Timestamp("2026-11-20")
    finally:
        led.close()


def test_bot_paths_and_the_kill_file():
    assert sb.BotPaths(Path("/x")).paper_db == Path("/x/paper.db")
    live = sb.BotPaths.live()
    assert live.paper_db == lab_config.VAR / "stockbot" / "paper.db" and live.kill_file == lab_config.VAR / "KILL"


def test_the_mirror_switch_in_the_configuration():
    good = {"stage": "shadow", "rules": []}
    c = parse({**good, "alpaca_paper_mirror": {"enabled": False, "owner_words": None}})
    assert c.mirror_enabled is False and c.mirror_owner_words is None
    c = parse({**good, "alpaca_paper_mirror": {"enabled": True, "owner_words": "yes, 2026-12-12"}})
    assert c.mirror_enabled is True and c.mirror_owner_words == "yes, 2026-12-12"
    for bad in ({"enabled": True}, {"enabled": True, "owner_words": "  "}, {"enabled": "yes", "owner_words": "x"},
                {"enabled": False, "scale": 8}):
        with pytest.raises(StockBotConfigError):
            parse({**good, "alpaca_paper_mirror": bad})
    real = load(REPO / "config" / "stockbot.yaml")          # the real file, as it is: off, or on with his words
    assert real.stage == "shadow" and real.rules[0].fingerprint == "60019a4486f13fcd"
    assert real.mirror_enabled is False and real.mirror_owner_words is None or \
        real.mirror_enabled is True and str(real.mirror_owner_words or "").strip()
    assert real_cfg().mirror_enabled is False and real_cfg(True).mirror_enabled is True


# =====================================================================================================================
# pure parts: orders, checks, plan, messages
# =====================================================================================================================
def _orders():
    trades = [{"key": "SNDK", "ticker": "SNDK", "side": "buy", "traded_weight": 0.05, "ref_price": 89.83,
               "reason": "fell most"},
              {"key": "COIN", "ticker": "COIN", "side": "sell", "traded_weight": 0.05, "ref_price": 250.0,
               "reason": "its holding period ended"}]
    return paper.trade_orders("D09", "2026-12-14", trades, 9620.38)


def test_trade_orders_and_the_pre_order_checks():
    buy, sell = _orders()
    assert buy.client_order_id == "D09:2026-12-14:DECIDE:SNDK" == client_order_id("D09", "2026-12-14", "DECIDE", "SNDK")
    assert (buy.tif, buy.phase, buy.side, buy.traded_weight, buy.target_weight, buy.strategy_weight, buy.sell_all) == \
        (TIF.CLS, "DECIDE", Side.BUY, 0.05, 0.05, 0.05, False)
    assert (sell.side, sell.traded_weight, sell.target_weight, sell.strategy_weight, sell.sell_all) == \
        (Side.SELL, 0.05, 0.0, 0.0, True)
    assert math.isclose(buy.qty, 0.05 * 9620.38 / 89.83, rel_tol=1e-12) and isinstance(buy, Order)
    nan = paper.trade_orders("D09", "2026-12-14", [{"key": "X", "side": "buy", "traded_weight": 0.05,
                                                    "ref_price": float("nan")}], 9620.38)[0]
    assert nan.qty is None
    good = dict(is_session=True, paper_mode=True, acting_paper=True, epoch_open=True, fail_closed=False,
                suspended=False, kill_switch=False, finished_in_window=True, targets_sum=1.0,
                tradable={"SNDK": True})
    ok = paper.pre_order_checks([buy, sell], **good)
    assert all(all(v.values()) for v in ok.values()) and set(ok[buy.client_order_id]) == set(paper.CHECK_NAMES)
    c = paper.pre_order_checks([buy, sell], **{**good, "fail_closed": True})
    assert not c[buy.client_order_id]["fresh"] and all(c[sell.client_order_id].values())
    c = paper.pre_order_checks([buy, sell], **{**good, "suspended": True})
    assert not c[buy.client_order_id]["not_suspended"] and all(c[sell.client_order_id].values())
    for k, v, name in (("kill_switch", True, "kill_switch"), ("is_session", False, "session"),
                       ("acting_paper", False, "stage"), ("finished_in_window", False, "window"),
                       ("targets_sum", 1.0000001, "capital"), ("paper_mode", False, "paper_mode")):
        c = paper.pre_order_checks([buy, sell], **{**good, k: v})
        assert not c[buy.client_order_id][name] and not c[sell.client_order_id][name]
    c = paper.pre_order_checks([buy, sell], **{**good, "tradable": {"SNDK": False}})
    assert not c[buy.client_order_id]["tradable"] and c[sell.client_order_id]["tradable"]


def test_recording_orders_twice_keeps_one_row_each(tmp_path):
    book = paper.PaperBook(tmp_path / "paper.db")
    try:
        book.open_epoch(7, first_session="2026-12-14", opened_from="2026-12-11", cause="owner",
                        mark_session="2026-12-11", books={"D09": {"equity": 9620.38, "positions": {}}})
        orders = _orders()
        checks = {o.client_order_id: {n: True for n in paper.CHECK_NAMES} for o in orders}
        first = book.record_orders(7, "2026-12-14", orders, checks)
        assert [o.state for o in first] == [OrderState.ACCEPTED] * 2
        again = book.record_orders(7, "2026-12-14", _orders(), checks)
        assert len(book.orders(epoch=7)) == 2 and [o.state for o in again] == [OrderState.ACCEPTED] * 2
        kinds = [e["kind"] for e in book.events(order_id=orders[0].client_order_id)]
        assert kinds == ["SIGNAL", "RISK_CHECK", "PROPOSED", "ACCEPTED", "DUPLICATE_IGNORED"]
        assert len(book.events(kind="DUPLICATE_IGNORED")) == 2
        bad = paper.trade_orders("D09", "2026-12-15", [{"key": "LRCX", "side": "buy", "traded_weight": 0.05,
                                                        "ref_price": 150.0}], 9620.38)
        rej = book.record_orders(7, "2026-12-15", bad, {bad[0].client_order_id: {**{n: True for n in
                                                                                     paper.CHECK_NAMES}, "tradable": False}})
        assert rej[0].state == OrderState.REJECTED and rej[0].reason == "failed pre-order check(s): tradable"
        assert {"meta", "epochs", "orders", "fills", "mirror_orders"} <= set(book.dump())
        assert all("created_at" not in r for r in book.dump()["orders"])
    finally:
        book.close()


def test_a_missing_paper_book_read_only_is_no_book_and_no_file(tmp_path):
    book = paper.PaperBook(tmp_path / "paper.db", readonly=True)
    try:
        assert book.exists is False and book.orders() == [] and book.epochs() == []
    finally:
        book.close()
    assert not (tmp_path / "paper.db").exists()


def _o(key, side, ref=89.83, weight=0.05, session="2026-11-19"):
    return Order(client_order_id=client_order_id("D09", session, "DECIDE", key), bot_id="D09", session=session,
                 phase="DECIDE", symbol=key, side=Side(side), qty=1.0, tif=TIF.CLS, ref_price=ref,
                 strategy_weight=weight if side == "buy" else 0.0, target_weight=weight if side == "buy" else 0.0,
                 sell_all=side == "sell", state=OrderState.ACCEPTED)


def _plan(orders, **kw):
    args = dict(equity_prev=9620.38, own={}, unconfirmed=set(), account_positions={}, account_cash=100000.0,
                account_equity=100000.0, capital=10000.0, split_factor={})
    args.update(kw)
    return mirror.plan(orders, **args)


def test_the_mirror_plan():
    assert _plan([_o("X", "sell")], own={"X": 16}, account_positions={"X": 26})[0].qty == 16
    assert _plan([_o("X", "sell")], own={"X": 16}, account_positions={"X": 12})[0].qty == 12
    for acct in ({"X": 0}, {}):
        i = _plan([_o("X", "sell")], own={"X": 16}, account_positions=acct)[0]
        assert not i.send and i.why == mirror.WHY_ACCOUNT_NONE and i.qty == 0
    assert _plan([_o("X", "sell")], own={"X": 0}, account_positions={"X": 9})[0].why == mirror.WHY_NONE_HELD
    assert _plan([_o("X", "sell")], own={"X": 16}, split_factor={"X": 2.0}, account_positions={"X": 40})[0].qty == 32
    b = _plan([_o("X", "buy")])[0]
    assert b.send and b.qty == 26 and abs(b.exact_qty - 26.7738) < 1e-4
    assert b.client_order_id == "qlab-D09-20261119-DECIDE-X" and b.sim_order_id == "D09:2026-11-19:DECIDE:X"
    assert _plan([_o("X", "buy", ref=3399.2)])[0].why == mirror.WHY_SMALL
    assert _plan([_o("X", "buy", ref=float("nan"))])[0].why == mirror.WHY_NO_PRICE
    order = [(i.side, i.key) for i in _plan([_o("B", "buy"), _o("Z", "sell"), _o("A", "buy"), _o("C", "sell")],
                                            own={"Z": 5, "C": 5}, account_positions={"Z": 5, "C": 5})]
    assert order == [("sell", "C"), ("sell", "Z"), ("buy", "A"), ("buy", "B")]
    assert _plan([_o("BRK/B", "buy")])[0].why == mirror.WHY_ID
    assert _plan([_o("X", "sell")], own={"X": 16}, account_positions={"X": 26}, unconfirmed={"X"})[0].why == \
        mirror.WHY_UNCONFIRMED
    small = _plan([_o("X", "buy")], account_equity=59999.99)[0]
    assert not small.send and "equity" in small.why and small.why == mirror.WHY_SMALL_ACCOUNT
    two = _plan([_o("A", "buy"), _o("B", "buy")], account_cash=26 * 89.83 * 1.05 + 1)
    assert [i.send for i in two] == [True, False] and two[1].why == mirror.WHY_CASH


def test_mirror_constants_ids_and_the_last_moment():
    assert mirror.SCALE == 5 and mirror.EQUITY_FLOOR_FACTOR == 1.2 and mirror.BUY_ALLOWANCE == 0.05
    assert mirror.FINAL_STATUSES == ("filled", "canceled", "expired", "rejected")
    assert mirror.mirror_id("D09", "2026-12-14", "SNDK") == "qlab-D09-20261214-DECIDE-SNDK"
    assert re.fullmatch(mirror.ID_PATTERN, mirror.mirror_id("D09", "2026-12-14", "SNDK"))
    assert mirror.last_send_moment("2026-11-19") == NY("2026-11-19 15:49:30")
    assert mirror.last_send_moment("2026-11-27") is None
    assert mirror.WHY_SMALL_ACCOUNT == ("the paper account's equity is under $60,000.00, the least this size needs")
    assert abs(mirror.slippage_bps("buy", 89.91, 89.83) - 8.906) < 1e-3
    assert abs(mirror.slippage_bps("sell", 89.75, 89.83) - 8.906) < 1e-3


def test_the_fund_switch_and_the_adapter_from_the_environment(tmp_path):
    (tmp_path / "config").mkdir()
    sysyaml = tmp_path / "config" / "system.yaml"
    sysyaml.write_text("execution: {alpaca_paper: {enabled: true}}\n")
    assert mirror.fund_mirror_on(tmp_path) is True
    sysyaml.write_text("execution: {alpaca_paper: {enabled: false}}\n")
    assert mirror.fund_mirror_on(tmp_path) is False
    sysyaml.write_text(":::not yaml[")
    assert mirror.fund_mirror_on(tmp_path) is True
    assert mirror.fund_mirror_on(tmp_path / "nowhere") is True
    assert mirror.fund_mirror_on() is False                                   # this repository's own file
    assert mirror.adapter_from_env(env={}) is None
    fake = FakeAlpaca()
    a = mirror.adapter_from_env(env={"ALPACA_PAPER_KEY_ID": KEY, "ALPACA_PAPER_SECRET_KEY": "s"}, transport=fake)
    assert isinstance(a, AlpacaPaper) and a.base_url == PAPER_URL and a.timeout == mirror.REQUEST_TIMEOUT
    assert KEY not in repr(a)
    with pytest.raises(AlpacaPaperError):
        mirror.adapter_from_env(env={"ALPACA_PAPER_KEY_ID": "AKLIVE", "ALPACA_PAPER_SECRET_KEY": "s"}, transport=fake)
    env_file = tmp_path / "fake.env"
    env_file.write_text(f"ALPACA_PAPER_KEY_ID={KEY}\nALPACA_PAPER_SECRET_KEY=s\n")
    assert isinstance(mirror.adapter_from_env(env={}, env_file=env_file, transport=fake), AlpacaPaper)
    assert mirror.adapter_from_env(env={}, env_file=env_file) is None              # under pytest, no transport: None


def test_message_examples_are_exact():
    cfg = _config(("D08", "D09"))
    d09 = cfg.rules[1]
    sev, title, body = messages.decide_paper("2026-11-25", d09, [("GEV", "fell most against its sector over trading "
                                                                  "hours")], [("CRWD", "its holding period ended")],
                                             20, None, cfg.rules, ["Alpaca paper mirror: off."])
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
    sev, title, body = messages.decide_paper("2026-11-25", d09, [], [], 19, "the sector fund XLE has no bar or open "
                                             "today", cfg.rules, ["Alpaca paper mirror: off."])
    assert sev == "WARNING"
    assert body == ("No new entries today: the sector fund XLE has no bar or open today.\n"
                    "No orders today. Holding 19 after the close.\n"
                    "Alpaca paper mirror: off.\n"
                    "\n"
                    "D09 is UNPROVEN (failed these tests in the final: t of at least 3).")
    lines = messages.mirror_decide_lines({"status": "sent", "sent": [{"side": "sell", "qty": 12, "ticker": "COIN"},
                                                                    {"side": "buy", "qty": 26, "ticker": "SNDK"}],
                                          "not_sent": [{"side": "buy", "ticker": "AZO", "why": mirror.WHY_SMALL}]})
    assert lines == ["Alpaca paper mirror: sent 2 closing-auction order(s) to the Alpaca paper account, at 5 times this "
                     "book's size in whole shares: sell 12 COIN, buy 26 SNDK.",
                     "  not sent: buy AZO (less than one whole share at this size)"]
    assert messages.mirror_decide_lines({"status": "off"}) == ["Alpaca paper mirror: off."]
    assert messages.mirror_decide_lines({"status": "nothing"}) == ["Alpaca paper mirror: nothing to send."]
    assert messages.mirror_decide_lines({"status": "stopped", "why": "x"}) == [
        "Alpaca paper mirror: nothing sent (x). The lab's own paper book is not affected."]
    sev, title, body = messages.close_book_paper("2026-11-25", {"D09": {
        "bought": [("GEV", 600.0)], "sold": [("CRWD", 52.0)], "expired": [], "pnl": -12.5, "ret": -0.0025,
        "equity": 4987.5, "control_pnl": 3.0, "control_ret": 0.0006, "control_equity": 5003.0, "held": ["GEV", "GOOG"],
        "paper_error": None}}, cfg.rules)
    assert title == "Stock bot [PAPER]: the close, 2026-11-25"
    assert body == ("D09 UNPROVEN (failed these tests in the final: t of at least 3):\n"
                    "  orders filled at the close, bought 1: GEV $600.00\n"
                    "  orders filled at the close, sold 1: CRWD $52.00\n"
                    "  today -12.50 dollars (-0.25%), equity $4,987.50; coin-flip control +3.00 (+0.06%), equity "
                    "$5,003.00\n"
                    "  holding 2: GEV, GOOG\n"
                    "\n"
                    "D09 is UNPROVEN (failed these tests in the final: t of at least 3).")
    rows = [dict(side="buy", ticker="SNDK", qty=26, exact_qty=26.77, filled_qty=26, filled_avg_price=89.91,
                 official_close=89.83, slippage_bps=8.906, model_bps=2.3, status="filled"),
            dict(side="buy", ticker="LRCX", qty=6, exact_qty=6.40, filled_qty=3, filled_avg_price=150.10,
                 official_close=150.00, slippage_bps=6.667, model_bps=1.8, status="canceled"),
            dict(side="sell", ticker="COIN", qty=12, filled_qty=0, status="canceled")]
    assert messages.mirror_close_lines(rows) == [
        "Alpaca paper mirror, its fills (Alpaca fills paper closing orders at its own quote near the close, "
        "not at the auction price, so this is a rough check):",
        "  buy SNDK: 26 of 26 at $89.91; official close $89.83: 8.9 bp worse; the model charges 2.3 bp",
        "  buy LRCX: 3 of 6 at $150.10; official close $150.00: 6.7 bp worse; the model charges 1.8 bp "
        "(a partial fill)",
        "  sell COIN: not filled (canceled)",
        "  whole shares left 1.17 share(s) of 5 times the book unbought (about $129.17 at the close)"]
    assert messages.mirror_close_lines([dict(side="buy", ticker="X", qty=0, status="not_sent")]) == []


def test_the_weekly_stage_change_and_shadow_texts():
    cfg = _config(("D08", "D09"))
    summary = {"rules": {}, "clean": {"clean_in_a_row": 15}, "checks_matched": 5, "checks": 5}
    _, title, body = messages.weekly("2026-11-25", summary, cfg.rules, prefix=messages.PREFIX_PAPER,
                                     paper={"since": "2026-11-19", "placed": 10, "filled": 10, "not_filled": 0,
                                            "sessions": 5, "matched": 5, "mirror": None})
    assert title == "Stock bot [PAPER]: the week to 2026-11-25"
    for line in ("Clean sessions in a row: 15 (paper stage since 2026-11-19).",
                 "Paper orders this week: 10 placed, 10 filled, 0 not filled; the paper book matched the shadow book "
                 "on 5 of 5 session(s).", "Alpaca paper mirror this week: off."):
        assert line in body
    _, title, body = messages.weekly("2026-11-25", summary, cfg.rules)
    assert title == "Stock bot [SHADOW]: the week to 2026-11-25" and "(ten are needed before paper)." in body
    kw = dict(rule_ids=["D09"], effective="2026-11-19", rules=cfg.rules)
    titles = {k: messages.stage_change(k, **kw)[1] for k in ("promoted", "owner", "kill_switch", "parity_error",
                                                              "paper_failure")}
    assert titles == {
        "promoted": "Stock bot [PAPER]: D09 moves to the paper stage from 2026-11-19",
        "owner": "Stock bot [SHADOW]: D09 is back in shadow from 2026-11-19",
        "kill_switch": "Stock bot [SHADOW]: D09 is back in shadow from 2026-11-19: the kill switch is on",
        "parity_error": "Stock bot [SHADOW]: D09 is back in shadow from 2026-11-19: the paper book differed from the "
                        "shadow book",
        "paper_failure": "Stock bot [SHADOW]: D09 is back in shadow from 2026-11-19: its paper orders could not be placed"}
    sev, _, body = messages.stage_change("promoted", words="Yes (test)", counts={"clean_in_a_row": 10, "clean": 10,
                                                                                 "sessions": 10},
                                         opening={"positions": {"D09": 19}, "equity": {"D09": 9620.38},
                                                  "session": "2026-11-18"}, **kw)
    assert sev == "INFO" and body.startswith("From the decision of 2026-11-19 on, D09's closing trades become orders in "
                                             "the lab's own paper simulator (var/stockbot/paper.db) and fill at the "
                                             "official close")
    assert "\nWhy now: 10 clean sessions in a row (10 of 10 in all), not suspended; the owner said: \"Yes (test)\".\n" \
           in body and "The book carries over: 19 position(s), equity $9,620.38 at the close of 2026-11-18." in body
    assert "To stop: `qlab stockbot back-to-shadow --owner-yes`." in body
    _, _, body = messages.stage_change("owner", words="stop it", mirror_holdings={"SNDK": 26}, **kw)
    assert body.startswith("On the owner's word (\"stop it\"), the paper stage ends: from the decision of 2026-11-19 on")
    assert "The Alpaca paper account still holds what the mirror bought: SNDK 26. It stays there" in body
    assert messages.alert("WARNING", "x", "y", cfg.rules)[1] == "Stock bot [SHADOW]: x"
    assert messages.alert("WARNING", "x", "y", cfg.rules, prefix=messages.PREFIX_PAPER)[1] == "Stock bot [PAPER]: x"


def test_static_paper_only_checks():
    for p in (REPO / "qlab" / "stockbot").glob("*.py"):
        text = p.read_text()
        assert "api.alpaca.markets" not in text.replace("paper-api.alpaca.markets", ""), p
    tree = ast.parse((REPO / "qlab" / "stockbot" / "mirror.py").read_text())
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            names.add(node.module or "")
    for banned in ("requests", "urllib", "http.client", "httpx", "socket"):
        assert not any(n == banned or n.startswith(banned + ".") for n in names), banned
    src = (REPO / "qlab" / "stockbot" / "mirror.py").read_text()
    assert "mirror_targets(" not in src and ".cancel(" not in src


ACCEPTANCE_REASON = ("an acceptance check of the paper build against main 9b93c30 (SPEC section 10), run before the "
                     "merge; once the build is on main it would flag every later change to these files, so it runs only "
                     "with QLAB_D09_PAPER_ACCEPTANCE=1")


@pytest.mark.skipif(os.environ.get("QLAB_D09_PAPER_ACCEPTANCE") != "1", reason=ACCEPTANCE_REASON)
def test_the_execution_layer_is_byte_identical_to_main_before_the_build():
    for name in ("alpaca_paper.py", "broker.py", "sim.py"):
        rel = f"qlab/execution/{name}"
        try:
            base = subprocess.run(["git", "show", f"9b93c30:{rel}"], cwd=REPO, capture_output=True, check=True).stdout
        except (subprocess.CalledProcessError, FileNotFoundError):
            pytest.skip("git history is not available")
        assert (REPO / rel).read_bytes() == base, rel


def test_the_backup_copies_the_paper_book_when_it_exists(tmp_path):
    from qlab import backup

    def db(path, rows):
        path.parent.mkdir(parents=True, exist_ok=True)
        con = sqlite3.connect(path)
        con.execute("CREATE TABLE t(x INTEGER)")
        con.executemany("INSERT INTO t VALUES (?)", [(i,) for i in range(rows)])
        con.commit()
        con.close()
    root = tmp_path / "lab"
    for rel, n in (("var/lab.db", 5), ("var/paper.db", 2), ("var/stockbot/state.db", 7)):
        db(root / rel, n)
    m = backup.make_backup(root, tmp_path / "d1", day="2026-12-11")
    assert m["ledgers"]["stockbot-paper.db"]["status"] == "missing" and m["ok"] is True
    paper.PaperBook(root / "var/stockbot/paper.db").close()
    m = backup.make_backup(root, tmp_path / "d2", day="2026-12-11")
    got = m["ledgers"]["stockbot-paper.db"]
    assert (got["status"], got["integrity"], got["optional"]) == ("ok", "ok", True) and m["ok"] is True
    assert (tmp_path / "d2/2026-12-11/stockbot-paper.db").exists()
    (root / "var/stockbot/paper.db").write_bytes(b"not a database at all" * 200)
    m = backup.make_backup(root, tmp_path / "d3", day="2026-12-11")
    assert m["ok"] is False and (tmp_path / "d3/2026-12-11/lab.db").exists()
    assert backup.OPTIONAL_LEDGERS["stockbot-paper.db"] == "var/stockbot/paper.db"
    assert "stockbot-paper.db" not in backup.LEDGERS


def test_old_cli_namespaces_still_work_and_options_need_a_dry_run(tmp_path, monkeypatch, capsys):
    from qlab.stockbot import cli as sbcli
    monkeypatch.setattr(sb.BotPaths, "live", classmethod(lambda cls: cls(tmp_path / "live")))
    monkeypatch.setattr("qlab.stockbot.config.load", lambda *a, **k: _config(("D09",), unproven=()))
    monkeypatch.setattr(clock, "as_ny", lambda now=None: NY("2026-11-25 10:00") if now is None else
                        (pd.Timestamp(now).tz_convert(clock.NY) if pd.Timestamp(now).tzinfo else
                         pd.Timestamp(now).tz_localize(clock.NY)))
    assert sbcli.cmd_stockbot(SimpleNamespace(action="status", arg=None, dry_run=False, owner_yes=False)) == 0
    out = capsys.readouterr().out
    assert "stage SHADOW (PAPER: no orders)" in out and "Stage record: verified; shadow since the start" in out
    assert "Alpaca paper mirror: off" in out
    for extra in ({"stage": "paper"}, {"as_of": "15:47"}, {"ledger": "x.db"}):
        ns = SimpleNamespace(action="run-phase", arg="DECIDE", dry_run=False, owner_yes=False, **extra)
        assert sbcli.cmd_stockbot(ns) == 2
        assert "refused: --stage, --as-of and --ledger work only with --dry-run" in capsys.readouterr().out
    ns = SimpleNamespace(action="back-to-shadow", arg=None, dry_run=False, owner_yes=False)
    assert sbcli.cmd_stockbot(ns) == 1 and "refused: pass --owner-yes" in capsys.readouterr().out
    ns = SimpleNamespace(action="promote-to-paper", arg=None, dry_run=False, owner_yes=True)
    assert sbcli.cmd_stockbot(ns) == 1 and "quote the owner's words" in capsys.readouterr().out
    ns = SimpleNamespace(action="promote-to-paper", arg=None, dry_run=False, owner_yes=False)
    assert sbcli.cmd_stockbot(ns) == 1 and "refused" in capsys.readouterr().out


def test_mirror_check_reads_only(tmp_path, monkeypatch, capsys):
    from qlab.stockbot import cli as sbcli
    monkeypatch.setattr(sb.BotPaths, "live", classmethod(lambda cls: cls(tmp_path / "live")))
    monkeypatch.setattr("qlab.stockbot.config.load", lambda *a, **k: real_cfg())
    fake = FakeAlpaca(clock_fn=lambda: pd.Timestamp.now(tz="America/New_York"))
    monkeypatch.setattr(mirror, "adapter_from_env", lambda **kw: factory_for(fake)())
    ns = SimpleNamespace(action="mirror-check", arg=None, dry_run=False, owner_yes=False)
    assert sbcli.cmd_stockbot(ns) == 0
    out = capsys.readouterr().out
    assert "keys: found (values never shown)" in out and "fit: at 5 times the D09 book" in out and ": OK" in out
    assert KEY not in out and SECRET not in out and not fake.posts()
    fake.account["equity"] = "50000"
    assert sbcli.cmd_stockbot(ns) == 1
    monkeypatch.setattr(mirror, "adapter_from_env", lambda **kw: None)
    assert sbcli.cmd_stockbot(ns) == 1 and "keys: not found" in capsys.readouterr().out


# =====================================================================================================================
# the bot in stage paper (research data)
# =====================================================================================================================
@pytest.fixture(scope="module")
def week(research, costs, ten_days, tmp_path_factory):
    """A (shadow) and B (promoted on 2026-11-18, paper from 2026-11-19) over the same five sessions."""
    base = tmp_path_factory.mktemp("paper-week")
    nb, na = FakeNotifier(), FakeNotifier()
    B, res = promoted(ten_days, base / "B", research, costs, note=nb)
    A = make_bot(copy_ten(ten_days, base / "A"), research, costs, note=na)
    try:
        _run_days(A, WEEK)
        _run_days(B, WEEK)
    finally:
        A.close()
        B.close()
    return {"A": base / "A", "B": base / "B", "res": res, "nb": nb, "na": na}


def test_the_promotion_records_one_event_and_opens_the_paper_book(week, ten_days):
    res = week["res"]
    assert res["effective_session"] == "2026-11-19" and res["last_booked_session"] == "2026-11-18"
    assert res["event"] == res["epoch"]
    led = Ledger(week["B"] / "state.db")
    shadow = Ledger(Path(ten_days) / "state.db")
    try:
        ev = stage.events(led)[0]
        assert (ev["to_stage"], ev["cause"], ev["owner_yes"], ev["owner_words"], ev["clean_in_a_row"]) == \
            ("paper", "owner", 1, "Yes, promote it (test)", 10)
        e = res["epoch"]
        with book_of(week["B"]) as book:
            ep = book.epoch(e)
            assert (ep["first_session"], ep["opened_from"], ep["cause"]) == ("2026-11-19", "2026-11-18", "owner")
            opening = book.mark(e, "2026-11-18", "D09", opening=1)
            smark = shadow.mark("2026-11-18", "D09", "rule")
            pos = shadow.positions("D09", "rule")
            assert abs(opening["equity"] - smark["equity"]) < 0.005
            assert abs(opening["cash"] - smark["equity"] * (1 - sum(p["weight"] for p in pos.values()))) < 0.005
            eod = book.positions_eod(e, "2026-11-18", "D09")
            assert set(eod) == set(pos) and all(eod[k]["close"] is None for k in eod)
            for k, p in pos.items():
                assert abs(eod[k]["weight"] - p["weight"]) < 1e-12 and eod[k]["shares"] == p["shares"]
                assert eod[k]["entry_session"] == p["entry_session"]
            assert len(book.events(kind="OPENING")) == len(pos) and len(book.events(kind="EPOCH_OPENED")) == 1
    finally:
        led.close()
        shadow.close()
    assert week["nb"].sent[0][1] == "Stock bot [PAPER]: D09 moves to the paper stage from 2026-11-19"


def test_paper_decides_and_books_exactly_as_shadow(week):
    a, b = Ledger(week["A"] / "state.db"), Ledger(week["B"] / "state.db")
    try:
        da, db = a.dump(), b.dump()
        for t in ("targets", "decisions", "fills", "positions", "marks", "sessions", "costs"):
            assert da[t] == db[t], t
        sells = 0
        with book_of(week["B"]) as book:
            for T in WEEK:
                det = json.loads(b.phase(T, "CHECK")["detail"])
                assert det["paper"]["parity_ok"] is True, (T, det["paper"])
                assert json.loads(b.phase(T, "DECIDE")["detail"])["stage"] == "paper"
                want = {client_order_id("D09", T, "DECIDE", f["key"]) for f in b.fills(T, "CLOSE_BOOK")
                        if f["rule"] == "D09" and f["book"] == "rule"}
                got = book.orders(session=T)
                assert {o["client_order_id"] for o in got} == want and all(o["state"] == "FILLED" for o in got)
                sells += sum(o["side"] == "sell" for o in got)
                assert b.session_record(T)["clean"] is True
        assert sells >= 1
        for m in b.messages():
            if m["session"] >= "2026-11-19":
                assert m["title"].startswith("Stock bot [PAPER]"), m["title"]
        assert not any("[PAPER]" in m["title"] for m in a.messages())
    finally:
        a.close()
        b.close()


def test_the_first_paper_session_orders_their_sizes_and_events(week, research):
    e = week["res"]["epoch"]
    led = Ledger(week["B"] / "state.db")
    try:
        T = "2026-11-19"
        bot = SimpleNamespace(cache=None)
        panel, _ = sb.ReplayProvider(research).decision_panel(bot, T, None)
        d = int(panel.days.get_loc(pd.Timestamp(T)))
        col = {k: j for j, k in enumerate(panel.keys)}
        prev = led.targets("2026-11-18", "D09", "rule")
        sfills = {f["key"]: f for f in led.fills(T, "CLOSE_BOOK") if f["rule"] == "D09" and f["book"] == "rule"}
        with book_of(week["B"]) as book:
            opening = book.mark(e, "2026-11-18", "D09", opening=1)["equity"]
            for o in book.orders(session=T):
                assert (o["tif"], o["phase"], o["bot_id"]) == ("cls", "DECIDE", "D09")
                if o["side"] == "buy":
                    assert (o["traded_weight"], o["target_weight"], o["sell_all"]) == (0.05, 0.05, 0)
                else:
                    assert o["traded_weight"] == prev[o["symbol"]][0] and o["target_weight"] == 0 and o["sell_all"] == 1
                assert o["ref_price"] == sb._ref_price(panel, d, col[o["symbol"]])
                assert math.isclose(o["qty"], o["traded_weight"] * opening / o["ref_price"], rel_tol=1e-9)
                f = sfills[o["symbol"]]
                assert o["raw_price"] == f["price"] and abs(o["filled_qty"] * o["raw_price"] - f["shares"] * f["price"]) < 0.005
                assert abs(o["cost"] - f["cost"]) < 0.005
                kinds = [x["kind"] for x in book.events(order_id=o["client_order_id"])]
                assert kinds == ["SIGNAL", "RISK_CHECK", "PROPOSED", "ACCEPTED", "FILLED", "POSITION_UPDATE"]
            assert len([x for x in book.events(session=T, kind="PERFORMANCE_UPDATE") if x["bot_id"] == "D09"]) == 1
    finally:
        led.close()


def test_reruns_change_nothing_and_send_nothing(week, research, costs, tmp_path):
    root = tmp_path / "B"
    shutil.copytree(week["B"], root)
    note = FakeNotifier()
    bot = make_bot(root, research, costs, note=note)
    try:
        before = ({k: v for k, v in bot.ledger.dump().items() if k != "flags"}, book_of(root).dump())
        _run_days(bot, WEEK)
        for T in WEEK:
            for phase in clock.PHASES:
                bot.run_due(clock.times(pd.Timestamp(T))[phase] + pd.Timedelta(minutes=2))
        after = ({k: v for k, v in bot.ledger.dump().items() if k != "flags"}, book_of(root).dump())
        assert after == before and note.sent == []
    finally:
        bot.close()


def test_status_in_paper_and_with_a_hand_edit(week, research, costs, tmp_path):
    bot = make_bot(week["B"], research, costs)
    try:
        text = sb.format_status(bot.status())
    finally:
        bot.close()
    e = week["res"]["epoch"]
    for want in ("stage PAPER since 2026-11-19", f"paper stage {e}", "Alpaca paper mirror: off", "Paper book: equity $",
                 "Stage record: verified; promoted on the owner's yes (\"Yes, promote it (test)\")",
                 "(paper stage since 2026-11-19)", "Paper book against the shadow book: matched on 5 of 5"):
        assert want in text, want
    root = tmp_path / "edit"
    shutil.copytree(week["B"], root)
    bot = make_bot(root, research, costs, cfg=dataclasses.replace(real_cfg(), stage="paper"))
    try:
        assert "STAGE RECORD PROBLEM" in sb.format_status(bot.status())
    finally:
        bot.close()


def test_refusals_come_first_in_their_order(ten_days, research, costs, tmp_path):
    now = NY("2026-11-18 18:00")

    def check(name, cfg=None, setup=None, at=now, yes=True):
        bot = make_bot(copy_ten(ten_days, tmp_path / name), research, costs, cfg=cfg)
        try:
            if setup:
                setup(bot)
            return sb.promotion_check(bot, yes, at)
        finally:
            bot.close()
    ok, text = check("ok")
    assert ok and text.startswith("ready: 10 clean sessions in a row") and text.endswith("decision of 2026-11-19")
    cases = {
        "not_clean": (dict(setup=lambda b: b.ledger.set_session("2026-11-09", False, ["x"])),
                      "refused: 7 clean session(s) in a row"),
        "suspended": (dict(setup=lambda b: b.ledger.set_flag("suspended", {"session": "x", "rule": "D09", "why": "y"})),
                      "refused: the bot is suspended"),
        "yaml": (dict(cfg=dataclasses.replace(real_cfg(), stage="paper")), "refused: the stage record has a problem"),
        "unsealed": (dict(cfg=_config(("D09",), unproven=())), "refused: D09's rule code is not sealed"),
        "changed": (dict(cfg=dataclasses.replace(_config(("D09",), unproven=()), rules=(dataclasses.replace(
            _config(("D09",), unproven=()).rules[0], fingerprint="0000000000000000"),))), "refused: D09's rule code is CHANGED"),
        "mirror": (dict(cfg=real_cfg(mirror_on=True)), "refused: the Alpaca paper mirror is switched on"),
        "kill": (dict(setup=lambda b: Path(b.paths.kill_file).write_text("x")), "refused: the kill switch is on"),
        "check": (dict(setup=lambda b: b.ledger.con.execute("DELETE FROM phases WHERE session='2026-11-18' AND "
                                                            "phase='CHECK'") and b.ledger.con.commit()),
                  "refused: 2026-11-18 CHECK is not done yet"),
        "runup": (dict(at=NY("2026-11-19 15:32")), "refused: the decision's run-up has started (15:32 New York)"),
        "yes": (dict(yes=False), "refused: the owner's yes is needed"),
        "both": (dict(yes=False, setup=lambda b: b.ledger.set_session("2026-11-09", False, ["x"])),
                 "refused: 7 clean session(s) in a row"),
    }
    for name, (kw, start) in cases.items():
        ok, text = check(name, **kw)
        assert not ok and text.startswith(start), (name, text)
    d06 = _config(("D06",), unproven=())
    from qlab.stockbot import fingerprint
    r = d06.rules[0]
    d06 = dataclasses.replace(d06, rules=(dataclasses.replace(r, fingerprint=fingerprint.behaviour_sha(r.strategy,
                                                                                                      r.params)),))
    ok, text = check("d06", cfg=d06)
    assert not ok and text.startswith("refused: D06 sells at the open"), text
    bot, _ = promoted(ten_days, tmp_path / "twice", research, costs)
    try:
        ok, text = sb.promotion_check(bot, True, now)
        assert not ok and text.startswith("refused: the bot is already in the paper stage (since 2026-11-19)")
        with pytest.raises(sb.PromotionRefused):
            bot.promote_to_paper("  ", now=now)
    finally:
        bot.close()


def test_back_to_shadow_on_the_owners_word(ten_days, research, costs, tmp_path):
    note = FakeNotifier()
    bot, res = promoted(ten_days, tmp_path / "B", research, costs, note=note)
    try:
        out = bot.back_to_shadow("stop (test)", now=NY("2026-11-19 10:00"))
        assert out["effective_session"] == "2026-11-19" and out["ended_epoch"] == res["epoch"]
        ev = stage.events(bot.ledger)[-1]
        assert (ev["cause"], ev["owner_words"], ev["to_stage"]) == ("owner", "stop (test)", "shadow")
        with book_of(tmp_path / "B") as book:
            ep = book.epoch(res["epoch"])
            assert (ep["ended_from"], ep["end_cause"]) == ("2026-11-19", "owner")
        assert bot.stage_view("2026-11-19").stage == "shadow"
        assert note.sent[-1][1] == "Stock bot [SHADOW]: D09 is back in shadow from 2026-11-19"
        assert bot.back_to_shadow(now=NY("2026-11-19 11:00")) == {"already": "shadow"}
        assert len(stage.events(bot.ledger)) == 2
        text = sb.format_status(bot.status())
        assert "Stage record: verified; shadow since 2026-11-19 (the owner's word)" in text
        assert f"Paper stage {res['epoch']}: 2026-11-19 to 2026-11-19, 0 order(s)" in text
        from qlab.stockbot import runner
        assert runner._stage_prefix(bot.ledger, pd.Timestamp("2026-11-19")) == "Stock bot [SHADOW]"
        assert messages.PREFIX_PAPER == "Stock bot [PAPER]"
    finally:
        bot.close()


def test_a_hand_edit_in_the_configuration_acts_in_shadow(ten_days, research, costs, tmp_path):
    root = copy_ten(ten_days, tmp_path / "x")
    bot = make_bot(root, research, costs, cfg=dataclasses.replace(real_cfg(), stage="paper"))
    try:
        _run_days(bot, ["2026-11-19"])
        for phase in clock.PHASES:
            bot.run_due(clock.times(pd.Timestamp("2026-11-19"))[phase] + pd.Timedelta(minutes=2))
        assert not (root / "paper.db").exists()
        det = json.loads(bot.ledger.phase("2026-11-19", "DECIDE")["detail"])
        assert det["stage"] == "shadow" and "config/stockbot.yaml" in det["stage_problems"][0]
        rec = bot.ledger.session_record("2026-11-19")
        assert rec["clean"] is False and any(w.startswith("stage record problem") for w in rec["why"])
        assert sum(a["cause"] == "stage:problem" for a in bot.ledger.alerts(50) if a["session"] == "2026-11-19") == 1
    finally:
        bot.close()


@pytest.mark.parametrize("edit", ["owner_words", "head", "row"])
def test_a_hand_edit_in_the_ledger_acts_in_shadow(ten_days, research, costs, tmp_path, edit):
    bot, res = promoted(ten_days, tmp_path / "B", research, costs)
    e = res["epoch"]
    try:
        con = bot.ledger.con
        if edit == "owner_words":
            con.execute("UPDATE stage_events SET owner_words='changed'")
        elif edit == "head":
            con.execute("DELETE FROM flags WHERE name='stage_head'")
        else:
            row = dict(stage.events(bot.ledger)[0])
            con.execute("INSERT INTO stage_events (at, to_stage, effective_session, cause, owner_yes, owner_words, "
                        "clean_in_a_row, clean, sessions, last_booked_session, detail, prev_sha, sha) VALUES "
                        "(?, 'shadow', '2026-11-20', 'owner', 1, 'x', 10, 10, 10, '2026-11-18', '{}', 'x', 'x')",
                        (row["at"],))
        con.commit()
        problems = stage.verify(bot.ledger, bot.cfg)
        assert any("changed outside the bot" in p for p in problems)
        if edit == "owner_words":
            assert f"the stage record was changed outside the bot (event {e})" in problems
        _run_days(bot, ["2026-11-19"])
        with book_of(tmp_path / "B") as book:
            assert book.orders(session="2026-11-19") == []
        assert sum(a["cause"] == "stage:problem" for a in bot.ledger.alerts(50)) == 1
        assert bot.ledger.session_record("2026-11-19")["clean"] is False
    finally:
        bot.close()


def test_seeding_never_touches_the_live_ledger(tmp_path, monkeypatch, research, costs):
    bot = make_bot(tmp_path, research, costs)
    try:
        monkeypatch.setattr(sb.BotPaths, "live", classmethod(lambda cls: cls(tmp_path)))
        with pytest.raises(RuntimeError, match="never on the live ledger"):
            sb.seed_paper_stage(bot, "2026-11-19", "dry_run")
    finally:
        bot.close()


def test_the_kill_switch_ends_the_paper_stage_at_the_next_decision(ten_days, research, costs, tmp_path):
    note = FakeNotifier()
    bot, res = promoted(ten_days, tmp_path / "B", research, costs, note=note)
    try:
        from qlab.stockbot import runner
        assert runner._stage_prefix(bot.ledger, pd.Timestamp("2026-11-19")) == "Stock bot [PAPER]"
        assert runner._stage_prefix(bot.ledger, pd.Timestamp("2026-11-18")) == "Stock bot [SHADOW]"
        _run_days(bot, ["2026-11-19"])
        (tmp_path / "B" / "KILL").write_text("stop")
        _run_days(bot, ["2026-11-20"])
        ev = stage.events(bot.ledger)[-1]
        assert (ev["to_stage"], ev["cause"], ev["effective_session"], ev["owner_yes"]) == \
            ("shadow", "kill_switch", "2026-11-20", 0)
        with book_of(tmp_path / "B") as book:
            assert book.orders(session="2026-11-20") == []
            assert book.epoch(res["epoch"])["end_cause"] == "kill_switch"
        assert sum(m[0] == "WARNING" and "the kill switch is on" in m[1] for m in note.sent) == 1
        assert bot.ledger.session_record("2026-11-20")["clean"] is True
        assert json.loads(bot.ledger.phase("2026-11-19", "CHECK")["detail"])["paper"]["parity_ok"] is True
    finally:
        bot.close()


def test_a_rejected_order_ends_the_paper_stage_and_fails_parity(ten_days, research, costs, tmp_path, monkeypatch):
    note = FakeNotifier()
    bot, res = promoted(ten_days, tmp_path / "B", research, costs, note=note)
    real = paper.pre_order_checks

    def first_buy_untradable(orders, **kw):
        out = real(orders, **kw)
        buys = [o for o in orders if o.side.value == "buy"]
        if buys and buys[0].session == "2026-11-20":
            out[buys[0].client_order_id]["tradable"] = False
        return out
    try:
        _run_days(bot, ["2026-11-19"])
        monkeypatch.setattr(paper, "pre_order_checks", first_buy_untradable)
        _run_days(bot, ["2026-11-20"])
        with book_of(tmp_path / "B") as book:
            states = [o["state"] for o in book.orders(session="2026-11-20")]
            assert states.count("REJECTED") == 1
            assert "tradable" in next(o["reason"] for o in book.orders(session="2026-11-20") if o["state"] == "REJECTED")
        assert any(a["cause"] == "paper:orders" and a["severity"] == "ERROR" for a in bot.ledger.alerts(50))
        events = stage.events(bot.ledger)
        assert [(e["cause"], e["effective_session"]) for e in events[1:]] == [("paper_failure", "2026-11-23")]
        assert json.loads(bot.ledger.phase("2026-11-20", "CHECK")["detail"])["paper"]["parity_ok"] is False
        assert bot.ledger.session_record("2026-11-20")["clean"] is False
        _run_days(bot, ["2026-11-23"])
        with book_of(tmp_path / "B") as book:
            assert book.orders(session="2026-11-23") == []
        assert all(m["title"].startswith("Stock bot [SHADOW]") for m in bot.ledger.messages("2026-11-23"))
        assert len(stage.events(bot.ledger)) == 2
    finally:
        bot.close()


def test_a_paper_close_that_fails_once_is_booked_at_the_self_check(ten_days, research, costs, tmp_path, monkeypatch):
    note = FakeNotifier()
    bot, res = promoted(ten_days, tmp_path / "B", research, costs, note=note)
    real = paper.PaperBook.book_close
    calls = []

    def once(self, *a, **k):
        calls.append(1)
        if len(calls) == 1:
            raise OSError("disk full (test)")
        return real(self, *a, **k)
    try:
        monkeypatch.setattr(paper.PaperBook, "book_close", once)
        _run_days(bot, ["2026-11-19"])
        assert bot.ledger.phase_status("2026-11-19", "CLOSE_BOOK") == "DONE"
        assert sum(a["cause"] == "paper:close_book" and a["severity"] == "WARNING" for a in bot.ledger.alerts(50)) == 1
        close = next(m for m in bot.ledger.messages("2026-11-19") if m["phase"] == "CLOSE_BOOK" and m["slot"] == "close")
        assert "the paper book could not be updated" in close["body"]
        assert json.loads(bot.ledger.phase("2026-11-19", "CHECK")["detail"])["paper"]["parity_ok"] is True
        assert bot.ledger.session_record("2026-11-19")["clean"] is True
    finally:
        bot.close()


def test_a_suspended_or_failed_closed_paper_decision_sells_only_and_matches(ten_days, research, costs, tmp_path):
    for name in ("suspended", "bars"):
        bot, res = promoted(ten_days, tmp_path / name, research, costs)
        try:
            _run_days(bot, ["2026-11-19"])
            if name == "suspended":
                bot.ledger.set_flag("suspended", {"session": "2026-11-19", "rule": "D09", "why": "test"})
            else:
                bot.provider = _Broken(research, "bars")
            _run_days(bot, ["2026-11-20"])
            with book_of(tmp_path / name) as book:
                sides = [o["side"] for o in book.orders(session="2026-11-20")]
            assert sides and set(sides) == {"sell"}, (name, sides)
            assert json.loads(bot.ledger.phase("2026-11-20", "CHECK")["detail"])["paper"]["parity_ok"] is True
        finally:
            bot.close()


class _NoClose(sb.ReplayProvider):
    """The close panel of 2026-11-20 without an official close for one key."""

    def __init__(self, research, key):
        super().__init__(research)
        self.key = key

    def close_panel(self, bot, session, keys, now=None):
        p = super().close_panel(bot, session, keys, now)
        if pd.Timestamp(session) == pd.Timestamp("2026-11-20"):
            p.C[int(p.days.get_loc(pd.Timestamp(session))), p.keys.index(self.key)] = np.nan
        return p


def test_a_missing_official_close_expires_the_order_and_ends_the_paper_stage(ten_days, research, costs, tmp_path):
    bot, res = promoted(ten_days, tmp_path / "B", research, costs)
    try:
        _run_days(bot, ["2026-11-19"])
        T = "2026-11-20"
        for phase in ("OPEN_BOOK", "DECIDE"):
            bot.run_phase(T, phase, clock.times(pd.Timestamp(T))[phase] + pd.Timedelta(minutes=1))
        with book_of(tmp_path / "B") as book:
            key = book.orders(session=T)[0]["symbol"]
        bot.provider = _NoClose(research, key)
        for phase in ("CLOSE_BOOK", "REFRESH", "CHECK"):
            bot.run_phase(T, phase, clock.times(pd.Timestamp(T))[phase] + pd.Timedelta(minutes=1))
        with book_of(tmp_path / "B") as book:
            o = next(x for x in book.orders(session=T) if x["symbol"] == key)
        assert (o["state"], o["reason"]) == ("EXPIRED", "no official close today")
        assert json.loads(bot.ledger.phase(T, "CHECK")["detail"])["paper"]["parity_ok"] is False
        assert [(e["cause"], e["effective_session"]) for e in stage.events(bot.ledger)[1:]] == \
            [("parity_error", "2026-11-23")]
    finally:
        bot.close()


@pytest.mark.parametrize("plant,ok", [("fill_price_001", False), ("fill_price_0004", True), ("qty_0006", False),
                                      ("qty_0004", True), ("cost_0006", False), ("eod_deleted", False),
                                      ("weight", False), ("equity", False), ("cash", False), ("stray", False),
                                      ("open_sale", False)])
def test_planted_differences_are_found_to_the_cent(ten_days, research, costs, tmp_path, plant, ok):
    note = FakeNotifier()
    bot, res = promoted(ten_days, tmp_path / "B", research, costs, note=note)
    e = res["epoch"]
    T = "2026-11-19"
    try:
        for phase in ("OPEN_BOOK", "DECIDE", "CLOSE_BOOK", "REFRESH"):
            bot.run_phase(T, phase, clock.times(pd.Timestamp(T))[phase] + pd.Timedelta(minutes=1))
        con = sqlite3.connect(tmp_path / "B" / "paper.db")
        f = con.execute("SELECT client_order_id, qty, price FROM fills WHERE session=? ORDER BY symbol LIMIT 1",
                        (T,)).fetchone()
        if plant == "fill_price_001":
            con.execute("UPDATE fills SET price=price+0.01 WHERE client_order_id=?", (f[0],))
        elif plant == "fill_price_0004":
            con.execute("UPDATE fills SET price=price+0.004 WHERE client_order_id=?", (f[0],))
        elif plant in ("qty_0006", "qty_0004"):
            move = 0.006 if plant == "qty_0006" else 0.004
            con.execute("UPDATE fills SET qty=? WHERE client_order_id=?", (f[1] + move / f[2], f[0]))
        elif plant == "cost_0006":
            con.execute("UPDATE fills SET cost=cost+0.006 WHERE client_order_id=?", (f[0],))
        elif plant == "eod_deleted":
            con.execute("DELETE FROM positions_eod WHERE rowid IN (SELECT rowid FROM positions_eod WHERE session=? "
                        "LIMIT 1)", (T,))
        elif plant == "weight":
            con.execute("UPDATE positions_eod SET weight=weight+1e-9 WHERE rowid IN (SELECT rowid FROM positions_eod "
                        "WHERE session=? LIMIT 1)", (T,))
        elif plant == "equity":
            con.execute("UPDATE marks SET equity=equity+0.01 WHERE session=? AND opening=0", (T,))
        elif plant == "cash":
            con.execute("UPDATE marks SET cash=cash+0.006 WHERE session=? AND opening=0", (T,))
        elif plant == "stray":
            con.execute("INSERT INTO orders (client_order_id, epoch, bot_id, session, phase, symbol, ticker, side, tif, "
                        "strategy_weight, target_weight, traded_weight, sell_all, state, reason, created_at, updated_at) "
                        "VALUES ('D09:2026-11-19:DECIDE:ZZZZ', ?, 'D09', ?, 'DECIDE', 'ZZZZ', 'ZZZZ', 'buy', 'cls', "
                        "0.05, 0.05, 0.05, 0, 'FILLED', 'planted', 'x', 'x')", (e, T))
        con.commit()
        con.close()
        if plant == "open_sale":
            held = sorted(k for k, v in bot.ledger.targets(T, "D09", "rule").items() if v[0] > 0)[0]
            with bot.ledger.tx() as c:
                c.execute("INSERT INTO fills VALUES (?, 'OPEN_BOOK', 'D09', 'rule', ?, 'sell', 0.05, 1.0, 10.0, "
                          "'official open', 0.0)", (T, held))
        bot.run_phase(T, "CHECK", clock.times(pd.Timestamp(T))["CHECK"] + pd.Timedelta(minutes=1))
        det = json.loads(bot.ledger.phase(T, "CHECK")["detail"])
        assert bot.ledger.phase_status(T, "CHECK") == "DONE" and det["paper"]["parity_ok"] is ok, det["paper"]
        assert bot.ledger.session_record(T)["clean"] is ok
        causes = [a["cause"] for a in bot.ledger.alerts(50) if a["session"] == T]
        returns = [x for x in stage.events(bot.ledger) if x["cause"] == "parity_error"]
        if ok:
            assert "paper:parity" not in causes and not returns
        else:
            assert causes.count("paper:parity") == 1
            assert [x["cause"] for x in bot.ledger.incidents() if x["cause"] == "paper:parity"] == ["paper:parity"]
            assert [x["effective_session"] for x in returns] == ["2026-11-20"]
            if plant == "open_sale":
                assert any("has no order for it" in d and d.startswith(bot.ticker(held)) for d in det["paper"]["differences"])
            _run_days(bot, ["2026-11-20"])
            with book_of(tmp_path / "B") as book:
                assert book.orders(session="2026-11-20") == []
            assert all(m["title"].startswith("Stock bot [SHADOW]") for m in bot.ledger.messages("2026-11-20"))
    finally:
        bot.close()


# =====================================================================================================================
# the Alpaca paper mirror, on a fake transport only
# =====================================================================================================================
def mirror_bot(week_or_ten, research, costs, tmp_path, fake, clock_at, mirror_on=True, root_name="M"):
    root = tmp_path / root_name
    if isinstance(week_or_ten, Path) and (week_or_ten / "paper.db").exists():
        shutil.copytree(week_or_ten, root)
        bot = make_bot(root, research, costs, cfg=real_cfg(mirror_on), mirror_adapter_factory=factory_for(fake))
    else:
        b, _ = promoted(week_or_ten, root, research, costs)
        b.close()
        bot = make_bot(root, research, costs, cfg=real_cfg(mirror_on), mirror_adapter_factory=factory_for(fake))
    bot.live_clock = clock_at if callable(clock_at) else (lambda: clock_at)
    return bot, root


def test_with_the_switch_off_the_mirror_makes_no_call(ten_days, research, costs, tmp_path):
    fake = FakeAlpaca()
    fake.raise_on = "all"
    bot, root = mirror_bot(ten_days, research, costs, tmp_path, fake, NY("2026-11-19 15:48"), mirror_on=False)
    try:
        bot.live_clock = None
        _run_days(bot, ["2026-11-19"])
        assert fake.calls == []
        msg = next(m for m in bot.ledger.messages("2026-11-19") if m["phase"] == "DECIDE")
        assert "Alpaca paper mirror: off." in msg["body"]
    finally:
        bot.close()
    shadow = make_bot(copy_ten(ten_days, tmp_path / "A"), research, costs, cfg=real_cfg(True),
                      mirror_adapter_factory=factory_for(fake))
    try:
        _run_days(shadow, ["2026-11-19"])
        assert fake.calls == [] and not (tmp_path / "A" / "paper.db").exists()
    finally:
        shadow.close()


def test_a_normal_send_and_that_nothing_is_sent_twice(ten_days, research, costs, tmp_path, caplog):
    import logging
    caplog.set_level(logging.DEBUG)
    fake = FakeAlpaca()
    bot, root = mirror_bot(ten_days, research, costs, tmp_path, fake, NY("2026-11-19 15:48:00"))
    try:
        T = "2026-11-19"
        bot.run_phase(T, "OPEN_BOOK", NY(f"{T} 09:51"))
        bot.run_phase(T, "DECIDE", NY(f"{T} 15:48"))
        methods = [(c[0], c[1][len(PAPER_URL):]) for c in fake.calls]
        assert methods[:3] == [("GET", "/v2/clock"), ("GET", "/v2/account"), ("GET", "/v2/positions")]
        assert all(c[1].startswith(PAPER_URL + "/") for c in fake.calls)
        with book_of(root) as book:
            e = book.epochs()[0]["epoch"]
            opening = book.mark(e, "2026-11-18", "D09", opening=1)["equity"]
            orders = book.orders(session=T)
            rows = {r["client_order_id"]: r for r in book._rows("SELECT * FROM mirror_orders")}
        assert len(rows) == len(orders)
        posts = fake.posts()
        assert posts and len(posts) == sum(o["side"] == "buy" for o in orders)
        for _, _, body, _ in posts:
            o = next(x for x in orders if x["ticker"] == body["symbol"])
            q = math.floor(5 * 0.05 * opening / o["ref_price"] + 1e-9)
            assert body == {"symbol": o["ticker"], "qty": str(q), "side": "buy", "type": "market",
                            "time_in_force": "cls", "client_order_id": f"qlab-D09-20261119-DECIDE-{o['symbol']}"}
        for o in orders:
            if o["side"] == "sell":
                assert rows[f"qlab-D09-20261119-DECIDE-{o['symbol']}"]["why"] == \
                    "the mirror holds none of it: it sells only what it bought"
        n = len(fake.calls)
        accepted = [paper.PaperOrder(client_order_id=o["client_order_id"], bot_id="D09", session=T, phase="DECIDE",
                                     symbol=o["symbol"], side=Side(o["side"]), qty=o["qty"], tif=TIF.CLS,
                                     ref_price=o["ref_price"], strategy_weight=o["strategy_weight"],
                                     target_weight=o["target_weight"], sell_all=bool(o["sell_all"]),
                                     state=OrderState.ACCEPTED, ticker=o["ticker"], traded_weight=o["traded_weight"])
                    for o in orders]
        bot.mirror.send_for_decision(T, e, accepted, equity_prev=opening, split_factor={},
                                     now_fn=lambda: NY(f"{T} 15:48:30"))
        assert len(fake.posts()) == len(posts) and len(fake.calls) == n
        # the keys appear nowhere
        texts = [m["body"] + m["title"] for m in bot.ledger.messages()] + [r.getMessage() for r in caplog.records]
        for db in (root / "paper.db", root / "state.db"):
            texts.append(db.read_bytes().decode("latin-1"))
        assert not any(KEY in t or SECRET in t for t in texts)
    finally:
        bot.close()


def test_a_hand_inserted_sending_row_stops_that_id(ten_days, research, costs, tmp_path):
    fake = FakeAlpaca()
    bot, root = mirror_bot(ten_days, research, costs, tmp_path, fake, NY("2026-11-19 15:48:00"))
    try:
        T = "2026-11-19"
        bot.run_phase(T, "OPEN_BOOK", NY(f"{T} 09:51"))
        con = sqlite3.connect(root / "paper.db")
        e = con.execute("SELECT epoch FROM epochs").fetchone()[0]
        held = bot.ledger.targets("2026-11-18", "D09", "rule")
        con.close()
        # the decision's first buy is not known before it runs: block every key of the universe that could be bought
        with sqlite3.connect(root / "paper.db") as con2:
            for k in list(bot.universe_keys(T))[:400]:
                if k not in held:
                    con2.execute("INSERT INTO mirror_orders (client_order_id, sim_order_id, epoch, bot_id, session, "
                                 "symbol, ticker, side, qty, status, why, updated_at) VALUES (?, 'x', ?, 'D09', ?, ?, ?, "
                                 "'buy', 1, 'sending', '', 'x')", (mirror.mirror_id("D09", T, k), e, T, k, k))
        bot.run_phase(T, "DECIDE", NY(f"{T} 15:48"))
        assert fake.posts() == []
    finally:
        bot.close()


@pytest.mark.parametrize("when,sends", [("15:49:30", False), ("15:49:29.900", True)])
def test_the_cutoff(ten_days, research, costs, tmp_path, when, sends):
    fake = FakeAlpaca(clock_fn=lambda: NY(f"2026-11-19 {when}"))
    bot, root = mirror_bot(ten_days, research, costs, tmp_path, fake, NY(f"2026-11-19 {when}"))
    try:
        T = "2026-11-19"
        for phase in ("OPEN_BOOK", "DECIDE"):
            bot.run_phase(T, phase, clock.times(pd.Timestamp(T))[phase] + pd.Timedelta(minutes=1))
        with book_of(root) as book:
            rows = book._rows("SELECT * FROM mirror_orders")
        if sends:
            assert fake.posts()
        else:
            assert fake.calls == [] and rows and all(r["status"] == "not_sent" and "15:49:30" in r["why"] for r in rows)
        _run_days(bot, [T])                            # the rest of the session (the CHECK reconciles: the switch is on)
        if not sends:
            assert [a["cause"] for a in bot.ledger.alerts(50) if a["cause"].startswith("mirror:")] == \
                ["mirror:preconditions"]
        assert bot.ledger.session_record(T)["clean"] is True
    finally:
        bot.close()


def test_a_clock_that_moves_on_stops_before_the_cutoff(ten_days, research, costs, tmp_path):
    readings = []

    def moving():
        t = NY("2026-11-19 15:49:10") + pd.Timedelta(seconds=8 * len(readings))
        readings.append(t)
        return t
    fake = FakeAlpaca(clock_fn=lambda: readings[-1] if readings else NY("2026-11-19 15:49:10"))
    bot, root = mirror_bot(ten_days, research, costs, tmp_path, fake, moving)
    try:
        bot.run_phase("2026-11-19", "OPEN_BOOK", NY("2026-11-19 09:51"))
        readings.clear()
        bot.run_phase("2026-11-19", "DECIDE", NY("2026-11-19 15:49:10"))
        assert fake.posts() == []
        cut = NY("2026-11-19 15:49:30")
        # no request started at or after the cutoff: every request came right after a reading before it
        assert len(fake.calls) <= sum(1 for t in readings if t < cut)
        with book_of(root) as book:
            rows = book._rows("SELECT * FROM mirror_orders")
        assert rows and all(r["status"] == "not_sent" for r in rows)
        assert any("15:49:30" in r["why"] for r in rows)
    finally:
        bot.close()


@pytest.mark.parametrize("case,posts", [("skew6", False), ("closed", False), ("early", False), ("skew5", True)])
def test_the_clock_check(ten_days, research, costs, tmp_path, case, posts):
    fake = FakeAlpaca()
    t = NY("2026-11-19 15:48")
    fake.clock_answer = {"timestamp": t.isoformat(), "is_open": True, "next_close": "2026-11-19T16:00:00-05:00"}
    if case == "skew6":
        fake.clock_answer["timestamp"] = (t + pd.Timedelta(seconds=6)).isoformat()
    elif case == "skew5":
        fake.clock_answer["timestamp"] = (t - pd.Timedelta(seconds=5)).isoformat()
    elif case == "closed":
        fake.clock_answer["is_open"] = False
    else:
        fake.clock_answer["next_close"] = "2026-11-19T13:00:00-05:00"
    bot, root = mirror_bot(ten_days, research, costs, tmp_path, fake, t)
    try:
        bot.run_phase("2026-11-19", "OPEN_BOOK", NY("2026-11-19 09:51"))
        bot.run_phase("2026-11-19", "DECIDE", t)
        assert bool(fake.posts()) is posts
        with book_of(root) as book:
            health = {h["check_name"]: h["ok"] for h in book._rows("SELECT * FROM mirror_health")}
        assert health["clock"] == int(posts)
    finally:
        bot.close()


@pytest.mark.parametrize("case", ["status", "blocked", "equity", "cash"])
def test_the_account_check(ten_days, research, costs, tmp_path, case):
    fake = FakeAlpaca()
    if case == "status":
        fake.account["status"] = "ACCOUNT_UPDATED"
    elif case == "blocked":
        fake.account["trading_blocked"] = True
    elif case == "equity":
        fake.account["equity"] = "59999.99"
    bot, root = mirror_bot(ten_days, research, costs, tmp_path, fake, NY("2026-11-19 15:48"))
    try:
        bot.run_phase("2026-11-19", "OPEN_BOOK", NY("2026-11-19 09:51"))
        if case == "cash":
            # the account's cash is enough for the first planned buy only
            orig = mirror.plan

            def with_cash(orders, **kw):
                probe = [i for i in orig(orders, **kw) if i.side == "buy" and i.send]
                kw["account_cash"] = probe[0].qty * probe[0].ref_price * 1.05 + 1.0
                return orig(orders, **kw)
            mirror.plan = with_cash
            try:
                bot.run_phase("2026-11-19", "DECIDE", NY("2026-11-19 15:48"))
            finally:
                mirror.plan = orig
            with book_of(root) as book:
                rows = [r for r in book._rows("SELECT * FROM mirror_orders WHERE side='buy' ORDER BY symbol")]
            assert len(fake.posts()) == 1
            assert [r["why"] for r in rows if r["status"] == "not_sent"] == [mirror.WHY_CASH]
            return
        bot.run_phase("2026-11-19", "DECIDE", NY("2026-11-19 15:48"))
        if case == "equity":
            with book_of(root) as book:
                rows = book._rows("SELECT * FROM mirror_orders WHERE side='buy'")
            assert rows and all(r["status"] == "not_sent" and "equity" in r["why"] for r in rows)
        else:
            assert fake.posts() == []
    finally:
        bot.close()


@pytest.mark.parametrize("failure", ["connection", "http500", "http403_post"])
def test_mirror_failures_never_touch_the_book(ten_days, research, costs, tmp_path, failure):
    fake = FakeAlpaca()
    if failure == "connection":
        fake.raise_on = "all"
    elif failure == "http500":
        fake.status_on[("*", "*")] = 500
    else:
        fake.status_on[("POST", "/v2/orders")] = 403
    bot, root = mirror_bot(ten_days, research, costs, tmp_path, fake, NY("2026-11-19 15:48"))
    shadow = make_bot(copy_ten(ten_days, tmp_path / "A"), research, costs)
    try:
        _run_days(shadow, ["2026-11-19"])
        _run_days(bot, ["2026-11-19"])
        T = "2026-11-19"
        assert bot.ledger.phase_status(T, "DECIDE") == "DONE" and bot.ledger.phase_status(T, "CHECK") == "DONE"
        for t in ("targets", "decisions", "fills", "marks"):
            assert bot.ledger.dump()[t] == shadow.ledger.dump()[t]
        with book_of(root) as book:
            assert all(o["state"] == "FILLED" for o in book.orders(session=T))
            health = {h["check_name"]: h["ok"] for h in book._rows("SELECT * FROM mirror_health")}
            rows = book._rows("SELECT * FROM mirror_orders")
        assert json.loads(bot.ledger.phase(T, "CHECK")["detail"])["paper"]["parity_ok"] is True
        assert bot.ledger.session_record(T)["clean"] is True
        if failure == "http403_post":
            assert [r["why"] for r in rows if r["status"] == "rejected"] and \
                all(r["why"] == "Alpaca refused it (HTTP 403)" for r in rows if r["status"] == "rejected")
        else:
            assert health["clock"] == 0
            decide_warnings = [a for a in bot.ledger.alerts(50) if a["cause"] == "mirror:clock"]
            assert len(decide_warnings) == 1 and decide_warnings[0]["severity"] == "WARNING"
    finally:
        bot.close()
        shadow.close()


def test_a_guard_refusal_is_an_error_and_sends_nothing(ten_days, research, costs, tmp_path):
    fake = FakeAlpaca()
    root = tmp_path / "G"
    b, _ = promoted(ten_days, root, research, costs)
    b.close()

    def live_key():
        return AlpacaPaper("AKLIVE-not-a-paper-key", SECRET, transport=fake, timeout=mirror.REQUEST_TIMEOUT)
    bot = make_bot(root, research, costs, cfg=real_cfg(True), mirror_adapter_factory=live_key)
    bot.live_clock = lambda: NY("2026-11-19 15:48")
    try:
        T = "2026-11-19"
        for phase in ("OPEN_BOOK", "DECIDE"):
            bot.run_phase(T, phase, clock.times(pd.Timestamp(T))[phase] + pd.Timedelta(minutes=1))
        with book_of(root) as book:
            rows = book._rows("SELECT * FROM mirror_orders")
        assert fake.calls == [] and rows and all(r["why"] == mirror.WHY_GUARD for r in rows)
        guard = [a for a in bot.ledger.alerts(50) if a["cause"] == "mirror:guard"]
        assert len(guard) == 1 and guard[0]["severity"] == "ERROR" and "AKLIVE" not in guard[0]["body"]
        assert bot.ledger.session_record(T)["clean"] is True
    finally:
        bot.close()


def test_reading_fills_and_reconciling(ten_days, research, costs, tmp_path):
    fake = FakeAlpaca()
    bot, root = mirror_bot(ten_days, research, costs, tmp_path, fake, NY("2026-11-19 15:48"))
    try:
        T = "2026-11-19"
        for phase in ("OPEN_BOOK", "DECIDE"):
            bot.run_phase(T, phase, clock.times(pd.Timestamp(T))[phase] + pd.Timedelta(minutes=1))
        posts = fake.posts()
        assert len(posts) >= 2
        a, b = posts[0][2], posts[1][2]
        fake.by_id[a["client_order_id"]] = {"id": "b-1", "status": "filled", "filled_qty": a["qty"],
                                            "filled_avg_price": "89.91"}
        fake.by_id[b["client_order_id"]] = {"id": "b-2", "status": "canceled", "filled_qty": "1",
                                            "filled_avg_price": "100.0"}
        bot.run_phase(T, "CLOSE_BOOK", clock.times(pd.Timestamp(T))["CLOSE_BOOK"] + pd.Timedelta(minutes=1))
        with book_of(root) as book:
            rows = {r["client_order_id"]: r for r in book._rows("SELECT * FROM mirror_orders")}
            orders = {o["client_order_id"]: o for o in book.orders(session=T)}
        ra = rows[a["client_order_id"]]
        oa = orders[ra["sim_order_id"]]
        assert ra["status"] == "filled" and ra["official_close"] == oa["raw_price"]
        assert abs(ra["slippage_bps"] - (89.91 / oa["raw_price"] - 1) * 1e4) < 1e-9
        assert abs(ra["model_bps"] - oa["cost_rate"] * 1e4) < 1e-12
        close = next(m for m in bot.ledger.messages(T) if m["phase"] == "CLOSE_BOOK" and m["slot"] == "close")
        assert "Alpaca paper mirror, its fills" in close["body"] and "(a partial fill)" in close["body"]
        # the account holds fewer shares of the first than the mirror bought
        fake.positions = [{"symbol": a["symbol"], "qty": str(int(a["qty"]) - 1)}]
        bot.run_phase(T, "REFRESH", clock.times(pd.Timestamp(T))["REFRESH"] + pd.Timedelta(minutes=1))
        bot.run_phase(T, "CHECK", clock.times(pd.Timestamp(T))["CHECK"] + pd.Timedelta(minutes=1))
        with book_of(root) as book:
            recon = {r["ticker"]: r for r in book._rows("SELECT * FROM mirror_recon")}
        assert recon[a["symbol"]]["note"] == "the account holds fewer shares than the mirror bought"
        assert any(x["cause"] == "mirror:recon" and x["severity"] == "WARNING" for x in bot.ledger.alerts(50))
        assert bot.ledger.session_record(T)["clean"] is True
        det = json.loads(bot.ledger.phase(T, "CHECK")["detail"])
        assert det["mirror"]["health"]["recon"] is False and det["mirror"]["sent"] == len(posts)
    finally:
        bot.close()


def test_an_early_close_day_sends_nothing(week, research, costs, tmp_path):
    fake = FakeAlpaca()
    bot, root = mirror_bot(week["B"], research, costs, tmp_path, fake, NY("2026-11-27 12:48"), root_name="F")
    try:
        T = "2026-11-27"
        for phase in ("OPEN_BOOK", "DECIDE"):
            bot.run_phase(T, phase, clock.times(pd.Timestamp(T))[phase] + pd.Timedelta(minutes=1))
        with book_of(root) as book:
            rows = book._rows("SELECT * FROM mirror_orders WHERE session='2026-11-27'")
            health = {h["check_name"]: (h["ok"], h["detail"]) for h in book._rows("SELECT * FROM mirror_health WHERE "
                                                                                  "session='2026-11-27'")}
        assert fake.calls == []                        # (the CHECK reconciles, the switch being on: a read)
        assert rows and all("early-close day" in r["why"] for r in rows)
        assert health["preconditions"][0] == 1 and "early-close day" in health["preconditions"][1]
        assert not [a for a in bot.ledger.alerts(50) if a["cause"].startswith("mirror:")]
    finally:
        bot.close()


def test_the_fund_switch_on_stops_the_mirror(ten_days, research, costs, tmp_path, monkeypatch):
    fake = FakeAlpaca()
    monkeypatch.setattr(mirror, "fund_mirror_on", lambda root=None: True)
    bot, root = mirror_bot(ten_days, research, costs, tmp_path, fake, NY("2026-11-19 15:48"))
    try:
        T = "2026-11-19"
        for phase in ("OPEN_BOOK", "DECIDE"):
            bot.run_phase(T, phase, clock.times(pd.Timestamp(T))[phase] + pd.Timedelta(minutes=1))
        with book_of(root) as book:
            rows = book._rows("SELECT * FROM mirror_orders")
        assert fake.calls == [] and rows and all("the fund bots' Alpaca mirror" in r["why"] for r in rows)
        _run_days(bot, [T])
        assert bot.ledger.session_record(T)["clean"] is True
    finally:
        bot.close()


# =====================================================================================================================
# dry runs and replays never send
# =====================================================================================================================
def test_a_dry_run_in_stage_paper_prints_the_orders_and_sends_nothing(ten_days, research, costs, tmp_path,
                                                                     monkeypatch, capsys):
    from qlab.stockbot import cli as sbcli
    live = tmp_path / "live"
    shutil.copytree(ten_days, live)
    before = {p: p.read_bytes() for p in live.rglob("*") if p.is_file()}
    monkeypatch.setattr(sb.BotPaths, "live", classmethod(lambda cls: cls(live)))
    monkeypatch.setattr(clock, "as_ny", lambda now=None: NY("2026-11-19 17:00") if now is None else
                        (pd.Timestamp(now).tz_convert(clock.NY) if pd.Timestamp(now).tzinfo else
                         pd.Timestamp(now).tz_localize(clock.NY)))
    monkeypatch.setattr(sb, "AlpacaProvider", lambda *a, **k: sb.ReplayProvider(research))
    monkeypatch.setattr("qlab.stockbot.config.load", lambda *a, **k: real_cfg(True))
    monkeypatch.setattr(mirror, "adapter_from_env", lambda **kw: pytest.fail("a dry run read the keys"))
    ns = SimpleNamespace(action="run-phase", arg="DECIDE", dry_run=True, owner_yes=False, stage="paper",
                         as_of="15:47", ledger=None)
    assert sbcli.cmd_stockbot(ns) == 0
    out = capsys.readouterr().out
    assert "would send" in out and "paper orders recorded in the copy for 2026-11-19" in out
    assert "Stock bot [PAPER]" in out
    after = {p: p.read_bytes() for p in live.rglob("*") if p.is_file() and p.name != "lock"}
    assert after == {p: b for p, b in before.items() if p.name != "lock"}
    assert not (live / "paper.db").exists()


def test_a_replay_in_stage_paper_sends_nothing(research, tmp_path, monkeypatch, capsys):
    from qlab.stockbot.cli import PrintNotifier
    called = []
    monkeypatch.setattr(mirror, "adapter_from_env", lambda **kw: called.append(1))
    out = sb.replay("2026-11-19", real_cfg(True), tmp_path / "r", PrintNotifier(), sb.ReplayProvider(research),
                    stage="paper")
    assert all(v.get("status") == "DONE" for v in out.values())
    assert "would send" in capsys.readouterr().out and called == []
    led = Ledger(tmp_path / "r" / "state.db")
    try:
        assert stage.events(led)[0]["cause"] == "replay"
        assert json.loads(led.phase("2026-11-19", "CHECK")["detail"])["paper"]["parity_ok"] is True
    finally:
        led.close()


def test_promote_and_stop_from_the_command_line(ten_days, tmp_path, monkeypatch, capsys):
    from qlab.stockbot import cli as sbcli
    live = tmp_path / "live"
    shutil.copytree(ten_days, live)
    monkeypatch.setattr(sb.BotPaths, "live", classmethod(lambda cls: cls(live)))
    monkeypatch.setattr(clock, "as_ny", lambda now=None: NY("2026-11-18 18:00") if now is None else
                        (pd.Timestamp(now).tz_convert(clock.NY) if pd.Timestamp(now).tzinfo else
                         pd.Timestamp(now).tz_localize(clock.NY)))
    monkeypatch.setattr("qlab.stockbot.config.load", lambda *a, **k: real_cfg())
    monkeypatch.setattr("qlab.stockbot.runner.live_notifier", lambda: FakeNotifier())
    ns = SimpleNamespace(action="promote-to-paper", arg=None, dry_run=False, owner_yes=False)
    assert sbcli.cmd_stockbot(ns) == 1 and "refused" in capsys.readouterr().out
    ns = SimpleNamespace(action="promote-to-paper", arg=None, dry_run=False, owner_yes=True, owner_words="Yes (test)")
    assert sbcli.cmd_stockbot(ns) == 0
    out = capsys.readouterr().out
    assert "moves to the paper stage from 2026-11-19" in out and "recorded: stage event" in out
    assert (live / "paper.db").exists()
    ns = SimpleNamespace(action="back-to-shadow", arg=None, dry_run=False, owner_yes=True, owner_words=None)
    assert sbcli.cmd_stockbot(ns) == 0 and "is back in shadow from 2026-11-19" in capsys.readouterr().out
    assert sbcli.cmd_stockbot(ns) == 0 and "already in shadow" in capsys.readouterr().out
