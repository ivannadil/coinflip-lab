"""D09's paper stage, area E: the Alpaca paper mirror (SPEC section 5, 6.1, 6.2 and 9.E, tests T23 to T39), its
constants (Appendix A) and reason texts (Appendix B). Blind tests.

Written from research/drafts/d09-paper/SPEC.md as committed at 648ca9e and from the code and tests of main 9b93c30,
never from the build. Each test names the SPEC section it checks; where the SPEC leaves something open, the
docstring says how it was read.

Fake transport only: the only Alpaca here is FakeAlpaca, the keys are PKTEST1 / s3cr3t, a tripwire fails any test that
reaches for the network, and reading the real .env fails the test (tests/_d09_paper_spec_support.py).
"""
from __future__ import annotations

import ast
import dataclasses
import logging
import math
import random
import subprocess

import numpy as np
import pandas as pd
import pytest
import yaml

from qlab import cal
from qlab import config as lab_config
from qlab.execution.alpaca_paper import PAPER_URL, AlpacaPaper, AlpacaPaperError
from qlab.stockbot import bot as sb
from qlab.stockbot import clock

from ._d09_paper_spec_support import (BASE, D09_LABEL, D09_TITLE, FAKE_KEY, FAKE_SECRET, NY, REPO, Book,
                                      FactoryProbe, FakeAlpaca, SimClock, all_values, bot_at, cfg, copy_book, day,
                                      five_days, money, network_tripwire, never_the_real_env, new,  # noqa: F401
                                      no_live_notifier, ns, paper_mod, promote, query, run_phase,  # noqa: F401
                                      session_rows, shadow, side_of, spec_order, mirror_mod)
from .test_stockbot import FakeNotifier, _run_days, costs, research, ten_days  # noqa: F401

T19 = "2026-11-19"
PLAIN = {
    "WHY_SMALL": "less than one whole share at this size",
    "WHY_NONE_HELD": "the mirror holds none of it: it sells only what it bought",
    "WHY_ACCOUNT_NONE": "the paper account holds none of it",
    "WHY_UNCONFIRMED": "the mirror could not confirm what it holds",
    "WHY_NO_PRICE": "no 15:30 price to size it",
    "WHY_CASH": "not enough cash in the paper account (the mirror never borrows)",
    "WHY_SMALL_ACCOUNT": "the paper account's equity is under $60,000.00, the least this size needs",
    "WHY_ID": "its order id would not fit Alpaca's documented limits",
    "WHY_ALREADY": "already sent",
    "WHY_EARLY": "an early-close day: Alpaca does not document its closing-auction cutoff for these days",
    "WHY_KEYS": "no Alpaca paper keys are stored",
    "WHY_GUARD": "the paper-account guard refused the keys or the address",
    "WHY_FUND": ("the fund bots' Alpaca mirror is switched on in config/system.yaml (it treats the whole paper account "
                 "as its own)"),
    "WHY_KILL": "the kill switch is on",
    "WHY_NOT_TODAY": "the decision is not today's",
    "WHY_ORDERS": "the lab's own paper orders were not all recorded",
    "WHY_CLOCK_CLOSED": "the paper account's clock says the market is closed",
}
TEMPLATES = {
    "WHY_CUTOFF": (dict(t=NY("2026-11-19 15:49:31"), last=NY("2026-11-19 15:49:30"), cutoff=NY("2026-11-19 15:50")),
                   "it was 15:49:31 New York time, past 15:49:30, the last moment this bot sends before Alpaca's 15:50 "
                   "cutoff"),
    "WHY_REFUSED": (dict(code=403), "Alpaca refused it (HTTP 403)"),
    "WHY_UNREACHABLE": (dict(error="paper broker unreachable: ConnectionError"),
                        "no answer from Alpaca (paper broker unreachable: ConnectionError)"),
    "WHY_CLOCK_SKEW": (dict(s=6.0), "the paper account's clock is 6.0 s away from this Mac's"),
    "WHY_CLOCK_CLOSE": (dict(t=NY("2026-11-19 13:00"), c=NY("2026-11-19 16:00")),
                        "the paper account's clock says today's close is 13:00, not 16:00"),
    "WHY_ACCOUNT": (dict(status="ACTIVE", blocked=", trading blocked"),
                    "the paper account cannot trade now (status ACTIVE, trading blocked)"),
    "WHY_ACCOUNT_UNREACHABLE": (dict(error="paper broker returned HTTP 500 for GET /v2/clock"),
                                "the paper account could not be reached (paper broker returned HTTP 500 for GET "
                                "/v2/clock)"),
}
CUTOFF_1530 = "it was 15:49:30 New York time, past 15:49:30, the last moment this bot sends before Alpaca's 15:50 cutoff"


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


@pytest.fixture(autouse=True)
def never_the_fund_side_or_a_cancel(monkeypatch):
    """SPEC 5 and F6: the mirror never calls AlpacaPaper.mirror_targets or cancel."""
    def refuse(name):
        def fail(*a, **k):
            raise AssertionError(f"the mirror called AlpacaPaper.{name}")
        return fail
    monkeypatch.setattr(AlpacaPaper, "mirror_targets", refuse("mirror_targets"))
    monkeypatch.setattr(AlpacaPaper, "cancel", refuse("cancel"))


# ===================================================================================================== helpers
def _fake(clk: SimClock, **kw) -> FakeAlpaca:
    fake = FakeAlpaca(now=clk.peek, **kw)
    fake.readings = lambda: clk.count
    return fake


def _mirror_on(book: Book, fake: FakeAlpaca | None = None, *, probe=None, config=None, **kw):
    """SPEC 9: a new bot on B's root with the switch on and the factory."""
    probe = probe if probe is not None else FactoryProbe(fake)
    book.reopen(config=config if config is not None else cfg(mirror=True), mirror_adapter_factory=probe, **kw)
    return probe


def _decide(book: Book, T, clk: SimClock):
    """OPEN_BOOK at its time, then DECIDE with the bot's live clock set to `clk` (SPEC 9)."""
    run_phase(book.bot, T, "OPEN_BOOK")
    book.bot.live_clock = clk
    try:
        return book.bot.run_phase(T, "DECIDE", clk.t)
    finally:
        book.bot.live_clock = None


def _rest(book: Book, T, phases=("CLOSE_BOOK", "REFRESH", "CHECK")):
    for phase in phases:
        run_phase(book.bot, T, phase)


def _has(path, table) -> bool:
    return path.exists() and bool(query(path, "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
                                        (table,)))


def _rows(book: Book, T=T19) -> list[dict]:
    if not _has(book.paper_db, "mirror_orders"):
        return []
    return book.paper("SELECT * FROM mirror_orders WHERE session=? ORDER BY client_order_id", (day(T),))


def _health(book: Book, T=T19) -> dict:
    if not _has(book.paper_db, "mirror_health"):
        return {}
    return {r["check_name"]: r for r in book.paper("SELECT * FROM mirror_health WHERE session=?", (day(T),))}


def _mirror_alerts(book: Book, T=T19) -> list[dict]:
    return [a for a in book.alerts(T) if a["cause"].startswith("mirror:")]


def _mid(T, key) -> str:
    """SPEC 5.3's id, written here: qlab-{rule}-{YYYYMMDD}-DECIDE-{key}."""
    return f"qlab-D09-{pd.Timestamp(T):%Y%m%d}-DECIDE-{key}"


def _buys_sells(book: Book, T=T19):
    orders = book.orders(T)
    buys = sorted((o for o in orders if o["side"] == "buy"), key=lambda o: o["symbol"])
    sells = sorted((o for o in orders if o["side"] == "sell"), key=lambda o: o["symbol"])
    return buys, sells


def _q(o, equity_prev) -> int:
    """SPEC 5.3: floor(SCALE x traded_weight x equity_prev / ref_price + 1e-9)."""
    return math.floor(5 * o["traded_weight"] * equity_prev / o["ref_price"] + 1e-9)


def _decide_body(book: Book, T=T19) -> str:
    got = [m for m in book.note.sent if m[1].endswith(f", orders for the close, {day(T)}")]
    assert len(got) == 1, [m[1] for m in book.note.sent]
    return got[0][2]


def _reason_somewhere(book: Book, text: str, check: str, T=T19) -> bool:
    """A reason text recorded for the rows or for the health check (the SPEC names the texts, not always where)."""
    return any(text in (r["why"] or "") for r in _rows(book, T)) or text in (_health(book, T).get(check) or
                                                                             {}).get("detail", "")


def _assert_clean_day(book: Book, T=T19):
    """R5: the paper book and the clean count never depend on the mirror."""
    assert book.bot.ledger.phase_status(T, "CHECK") == "DONE"
    assert book.check_detail(T)["paper"]["parity_ok"] is True
    rec = book.bot.ledger.session_record(T)
    assert rec["clean"] is True and rec["why"] == []
    orders = book.orders(T)
    assert orders and all(o["state"] == "FILLED" for o in orders)


# ===================================================================================================== constants, texts
def test_the_mirrors_constants():
    """Appendix A."""
    m = mirror_mod()
    paper = paper_mod()

    def seconds(x):
        return float(x.total_seconds()) if hasattr(x, "total_seconds") else float(x)

    assert m.SCALE == 5 and isinstance(m.SCALE, int)
    assert m.EQUITY_FLOOR_FACTOR == 1.2
    assert m.EQUITY_FLOOR_FACTOR * m.SCALE * 10000.0 == pytest.approx(60000.0)
    assert seconds(m.ALPACA_CLS_CUTOFF) == 600.0 and seconds(m.SEND_MARGIN) == 30.0
    assert m.REQUEST_TIMEOUT == 5.0 and seconds(m.CLOCK_SKEW_LIMIT) == 5.0
    assert m.BUY_ALLOWANCE == 0.05
    assert getattr(m.ID_PATTERN, "pattern", m.ID_PATTERN) == r"^[A-Za-z0-9._-]{1,48}$"
    assert tuple(m.FINAL_STATUSES) == ("filled", "canceled", "expired", "rejected")
    assert m.ACCOUNT_STATUS_OK == "ACTIVE"
    assert paper.MONEY_TOL == 0.005 and paper.WEIGHT_TOL == 1e-12


@pytest.mark.parametrize("name", sorted(PLAIN) + sorted(TEMPLATES))
def test_the_mirrors_reason_texts(name):
    """Appendix B, exactly. A text with fields is a template: .format(**fields) (or a call) gives the text."""
    m = mirror_mod()
    value = getattr(m, name)
    if name in PLAIN:
        assert value == PLAIN[name]
    else:
        fields, text = TEMPLATES[name]
        assert (value(**fields) if callable(value) else value.format(**fields)) == text


def test_ids_last_send_moments_and_slippage():
    """SPEC 5.3, 5.4 and 5.6: mirror_id, last_send_moment (15:49:30 on a full day, in summer time too; None on an
    early close), slippage_bps (positive is worse for the book)."""
    m = mirror_mod()
    assert m.mirror_id("D09", pd.Timestamp("2026-12-14"), "SNDK") == "qlab-D09-20261214-DECIDE-SNDK"
    assert m.mirror_id("D09", pd.Timestamp(T19), "XEL_20231201") == "qlab-D09-20261119-DECIDE-XEL_20231201"
    assert pd.Timestamp(m.last_send_moment(pd.Timestamp(T19))) == NY("2026-11-19 15:49:30")
    assert pd.Timestamp(m.last_send_moment(pd.Timestamp("2026-07-01"))) == NY("2026-07-01 15:49:30")
    assert m.last_send_moment(pd.Timestamp("2026-11-27")) is None
    assert m.slippage_bps("buy", 89.91, 89.83) == pytest.approx((89.91 / 89.83 - 1) * 1e4, rel=1e-12)
    assert m.slippage_bps("buy", 89.91, 89.83) == pytest.approx(8.906, abs=5e-4)
    assert m.slippage_bps("sell", 89.75, 89.83) == pytest.approx((1 - 89.75 / 89.83) * 1e4, rel=1e-12)
    assert m.slippage_bps("sell", 89.75, 89.83) > 0 and m.slippage_bps("buy", 89.75, 89.83) < 0
    assert m.slippage_bps("sell", 89.91, 89.83) < 0


def test_the_intent_dataclass():
    """SPEC 5.4: Intent's fields."""
    m = mirror_mod()
    assert dataclasses.is_dataclass(m.Intent)
    assert {f.name for f in dataclasses.fields(m.Intent)} == {"sim_order_id", "client_order_id", "key", "ticker",
                                                               "side", "qty", "exact_qty", "ref_price", "send", "why"}


def test_the_mirror_switch_in_the_config():
    """SPEC 5.1 and R1: the block accepts only `enabled` (a bool) and `owner_words`, refuses enabled without words
    and every other key (a URL, a scale); the real file says stage shadow and has the switch off, or on with the
    owner's words (SPEC section 13: he turns it on in a commit that quotes him)."""
    from qlab.stockbot.config import BotConfig, StockBotConfigError, parse
    assert BotConfig().mirror_enabled is False and BotConfig().mirror_owner_words is None
    assert (cfg().stage, cfg().mirror_enabled, cfg().mirror_owner_words) == ("shadow", False, None)
    raw = yaml.safe_load((REPO / "config" / "stockbot.yaml").read_text())
    block = raw["alpaca_paper_mirror"]                     # the real file: off, or on with the owner's words (SPEC 13)
    assert raw["stage"] == "shadow" and set(block) == {"enabled", "owner_words"}
    assert block == {"enabled": False, "owner_words": None} or \
        block["enabled"] is True and isinstance(block["owner_words"], str) and block["owner_words"].strip()
    on = parse({"alpaca_paper_mirror": {"enabled": True, "owner_words": "yes, 2026-12-12 (test)"}})
    assert (on.mirror_enabled, on.mirror_owner_words) == (True, "yes, 2026-12-12 (test)")
    assert parse({"alpaca_paper_mirror": {"enabled": False, "owner_words": None}}).mirror_enabled is False
    assert parse({"stage": "paper", "rules": []}).stage == "paper"            # loads, so the hand edit is caught later
    for bad in ({"enabled": True}, {"enabled": True, "owner_words": ""}, {"enabled": True, "owner_words": None},
                {"enabled": True, "owner_words": 5}, {"enabled": "yes", "owner_words": "x"},
                {"enabled": False, "base_url": "https://api.alpaca.markets"}, {"enabled": False, "scale": 10}):
        with pytest.raises(StockBotConfigError):
            parse({"alpaca_paper_mirror": bad})


# ===================================================================================================== T23, T24
def _git_show(path: str) -> bytes:
    out = subprocess.run(["git", "-C", str(REPO), "show", f"{BASE}:{path}"], capture_output=True, timeout=60)
    assert out.returncode == 0, out.stderr.decode()[:300]
    return out.stdout


def test_T23_no_live_host_no_http_library_and_the_execution_code_unchanged():
    """T23 (R1, R3, SPEC 5): in qlab/stockbot/*.py the text api.alpaca.markets appears only inside
    paper-api.alpaca.markets; mirror.py imports no HTTP or socket library and never calls mirror_targets or cancel;
    qlab/execution/alpaca_paper.py, broker.py and sim.py are byte-identical to main 9b93c30."""
    mirror_mod()
    for path in sorted((REPO / "qlab" / "stockbot").glob("*.py")):
        assert "api.alpaca.markets" not in path.read_text().replace("paper-api.alpaca.markets", ""), path.name
    tree = ast.parse((REPO / "qlab" / "stockbot" / "mirror.py").read_text())
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            imported.add(node.module)
        elif isinstance(node, ast.Call) and getattr(node.func, "attr", getattr(node.func, "id", "")) in (
                "import_module", "__import__") and node.args and isinstance(node.args[0], ast.Constant):
            imported.add(str(node.args[0].value))
    banned = ("requests", "urllib", "urllib3", "http", "httpx", "socket", "aiohttp")
    assert not [m for m in imported if m.split(".")[0] in banned], imported
    used = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)} | \
        {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)}
    assert "mirror_targets" not in used and "cancel" not in used
    for path in ("qlab/execution/alpaca_paper.py", "qlab/execution/broker.py", "qlab/execution/sim.py"):
        assert (REPO / path).read_bytes() == _git_show(path), path


def test_the_package_docstring_names_the_only_path_to_alpaca():
    """SPEC 8 and C10: qlab/stockbot/__init__.py says mirror.py reaches Alpaca's paper host through AlpacaPaper."""
    import qlab.stockbot as pkg
    doc = pkg.__doc__ or ""
    assert "mirror.py" in doc and "AlpacaPaper" in doc


def test_T24_the_adapter_comes_from_the_environment_or_a_keys_file(tmp_path, monkeypatch):
    """T24 (SPEC 5.1, R4): adapter_from_env with fake keys only; the real .env is never read."""
    m = mirror_mod()
    fake = FakeAlpaca(now=lambda: NY("2026-11-19 15:48"))
    keys = {"ALPACA_PAPER_KEY_ID": "PKTEST1", "ALPACA_PAPER_SECRET_KEY": "s"}
    assert m.adapter_from_env(env={}) is None
    assert m.adapter_from_env(env={}, transport=fake) is None
    assert m.adapter_from_env(env={"ALPACA_PAPER_KEY_ID": "PKTEST1"}, transport=fake) is None
    assert m.adapter_from_env(env={"APCA_API_KEY_ID": "PKTEST1", "APCA_API_SECRET_KEY": "s"}, transport=fake) is None
    a = m.adapter_from_env(env=dict(keys), transport=fake)
    assert isinstance(a, AlpacaPaper) and a.base_url == PAPER_URL and a.timeout == m.REQUEST_TIMEOUT == 5.0
    a.account()
    assert fake.calls[-1]["timeout"] == 5.0 and fake.calls[-1]["url"] == PAPER_URL + "/v2/account"
    assert fake.calls[-1]["headers"]["APCA-API-KEY-ID"] == "PKTEST1"
    assert "PKTEST1" not in repr(a) and "s" + "3cr3t" not in repr(a)
    with pytest.raises(AlpacaPaperError) as exc:
        m.adapter_from_env(env={"ALPACA_PAPER_KEY_ID": "AKLIVE", "ALPACA_PAPER_SECRET_KEY": "s"}, transport=fake)
    assert "AKLIVE" not in str(exc.value)
    env_file = tmp_path / ".env"
    env_file.write_text("ALPACA_PAPER_KEY_ID=PKTESTFILE\nALPACA_PAPER_SECRET_KEY=file-secret\n")
    b = m.adapter_from_env(env={}, env_file=env_file, transport=fake)
    assert isinstance(b, AlpacaPaper)
    b.account()
    assert fake.calls[-1]["headers"]["APCA-API-KEY-ID"] == "PKTESTFILE"
    c = m.adapter_from_env(env={"ALPACA_PAPER_KEY_ID": "PKTESTENV"}, env_file=env_file, transport=fake)
    c.account()
    assert fake.calls[-1]["headers"]["APCA-API-KEY-ID"] == "PKTESTENV"            # the environment comes first
    assert fake.calls[-1]["headers"]["APCA-API-SECRET-KEY"] == "file-secret"      # the file fills what is missing
    assert m.adapter_from_env(env=dict(keys)) is None                             # under pytest, no transport
    assert m.adapter_from_env(env={}, env_file=env_file) is None
    monkeypatch.setenv("ALPACA_PAPER_KEY_ID", "PKTESTOS")
    monkeypatch.setenv("ALPACA_PAPER_SECRET_KEY", "os-secret")
    d = m.adapter_from_env(transport=fake)
    d.account()
    assert fake.calls[-1]["headers"]["APCA-API-KEY-ID"] == "PKTESTOS"
    assert m.adapter_from_env() is None


# ===================================================================================================== T25 to T27
def test_T25_with_the_switch_off_the_mirror_never_calls_out(B):
    """T25 (SPEC 5.1, 5.4 step 1, 6.1): B with the switch off and a factory that must not be used. Nothing at
    DECIDE, CLOSE_BOOK or CHECK; nothing in mirror_orders; preconditions ok with detail off; the paper DECIDE message
    exactly as 6.1 builds it, with "Alpaca paper mirror: off."."""
    clk = SimClock(NY("2026-11-19 15:48:00"))
    fake = _fake(clk)
    fake.fail = lambda method, path: AssertionError(f"the mirror called {method} {path} with the switch off")
    probe = _mirror_on(B, fake, config=cfg())
    _decide(B, T19, clk)
    _rest(B, T19)
    assert fake.calls == [] and probe.calls == 0
    assert _rows(B) == []
    assert _health(B)["preconditions"]["ok"] == 1
    assert _health(B)["preconditions"]["detail"] in ("off", '"off"')
    assert _mirror_alerts(B) == []
    dec = {x["key"]: x for x in B.bot.ledger.decisions(T19, "D09") if x["book"] == "rule"}
    buys = sorted((B.bot.ticker(k), x["reason"]) for k, x in dec.items() if x["action"] == "buy")
    sells = sorted((B.bot.ticker(k), x["reason"]) for k, x in dec.items() if x["action"] == "sell")
    held = len(B.bot.ledger.targets(T19, "D09", "rule"))
    lines = ([f"Buy orders for the closing auction ({len(buys)}):"] + [f"  {t}: {r}" for t, r in buys] +
             [f"Sell orders for the closing auction ({len(sells)}):"] + [f"  {t}: {r}" for t, r in sells] +
             [f"Holding {held} after the close.",
              "These orders are in the lab's own paper simulator and fill at the official close.",
              "Alpaca paper mirror: off."])
    got = [m for m in B.note.sent if m[1] == f"Stock bot [PAPER]: {D09_TITLE}, orders for the close, {T19}"]
    assert len(got) == 1 and got[0][0] == "INFO"
    assert got[0][2] == "\n".join(lines) + "\n\n" + D09_LABEL
    _assert_clean_day(B)


def test_T26_in_shadow_the_mirror_never_calls_out_even_when_switched_on(A):
    """T26 (SPEC 5.1 precondition 1, 4.1): the shadow bot with the switch on: no call, no paper.db, and status says
    the mirror sends nothing."""
    clk = SimClock(NY("2026-11-19 15:48:00"))
    fake = _fake(clk)
    probe = _mirror_on(A, fake)
    _decide(A, T19, clk)
    _rest(A, T19)
    assert fake.calls == [] and probe.calls == 0
    assert not A.paper_db.exists()
    assert "Alpaca paper mirror: on in config/stockbot.yaml, but the stage is shadow: it sends nothing" in \
        sb.format_status(A.bot.status())


def test_T27_a_normal_send(B, caplog):
    """T27 (SPEC 5.3, 5.4, 6.1, R4): the switch on, the factory and the live clock at 15:48:00. The calls in order,
    the paper host only, the bodies, inherited sells not sent, one row per intent, the DECIDE message's mirror lines,
    and the key and secret nowhere."""
    caplog.set_level(logging.DEBUG)
    clk = SimClock(NY("2026-11-19 15:48:00"))
    fake = _fake(clk)
    probe = _mirror_on(B, fake)
    _decide(B, T19, clk)
    assert probe.calls == 1
    buys, sells = _buys_sells(B)
    assert len(buys) == 2 and len(sells) == 2
    eq = B.result["opening_equity"]["D09"]
    want_q = {o["symbol"]: _q(o, eq) for o in buys}
    assert all(q >= 1 for q in want_q.values())
    assert fake.paths() == [("GET", "/v2/clock"), ("GET", "/v2/account"), ("GET", "/v2/positions")] + \
        [("POST", "/v2/orders")] * len(buys)
    assert all(c["url"].startswith(PAPER_URL + "/") for c in fake.calls) and not fake.unexpected
    assert fake.posts() == [{"symbol": o["ticker"], "qty": str(want_q[o["symbol"]]), "side": "buy", "type": "market",
                             "time_in_force": "cls", "client_order_id": _mid(T19, o["symbol"])} for o in buys]
    rows = {r["client_order_id"]: r for r in _rows(B)}
    assert set(rows) == {_mid(T19, o["symbol"]) for o in buys + sells}
    for i, o in enumerate(buys):
        r = rows[_mid(T19, o["symbol"])]
        assert (r["sim_order_id"], r["epoch"], r["bot_id"], r["session"], r["symbol"], r["ticker"], r["side"]) == \
            (o["client_order_id"], B.e, "D09", T19, o["symbol"], o["ticker"], "buy")
        assert r["qty"] == want_q[o["symbol"]] and r["status"] == "accepted" and r["why"] == ""
        assert r["broker_id"] == f"b-{i + 1}" and r["sent_at"]
        assert r["exact_qty"] == pytest.approx(5 * 0.05 * eq / o["ref_price"], rel=1e-9)
    for o in sells:
        r = rows[_mid(T19, o["symbol"])]
        assert (r["status"], r["qty"], r["why"], r["side"]) == ("not_sent", 0, PLAIN["WHY_NONE_HELD"], "sell")
    health = _health(B)
    assert {"preconditions", "clock", "account", "send"} <= set(health)
    assert all(h["ok"] == 1 for h in health.values()) and _mirror_alerts(B) == []
    sent = ", ".join(f"buy {want_q[o['symbol']]} {o['ticker']}" for o in buys)
    lines = [f"Alpaca paper mirror: sent {len(buys)} closing-auction order(s) to the Alpaca paper account, at 5 times "
             f"this book's size in whole shares: {sent}."]
    lines += [f"  not sent: sell {o['ticker']} ({PLAIN['WHY_NONE_HELD']})" for o in sells]
    body = _decide_body(B)
    assert "\n".join(lines) + "\n\n" + D09_LABEL in body
    for secret in (FAKE_KEY, FAKE_SECRET):
        for sev, title, text in B.note.sent:
            assert secret not in title and secret not in text
        assert secret not in caplog.text
        assert not any(secret in r.getMessage() for r in caplog.records)
        assert not any(secret in v for v in all_values(B.paper_db))
        assert not any(secret in v for v in all_values(B.root / "state.db"))


# ===================================================================================================== T28 to T31
def test_T28_at_15_49_30_nothing_is_sent_and_the_session_stays_clean(B):
    """T28 (SPEC 5.4): at exactly the last send moment there is no call at all; every row is not_sent with the cutoff
    reason; one WARNING mirror:preconditions; the DECIDE message says nothing was sent; the session is clean."""
    clk = SimClock(NY("2026-11-19 15:49:30.000"))
    fake = _fake(clk)
    probe = _mirror_on(B, fake)
    _decide(B, T19, clk)
    assert fake.calls == []
    assert probe.calls == 0
    rows = _rows(B)
    assert len(rows) == len(B.orders(T19)) == 4
    assert all(r["status"] == "not_sent" and r["why"] == CUTOFF_1530 for r in rows)
    alerts = _mirror_alerts(B)
    assert [(a["cause"], a["severity"]) for a in alerts] == [("mirror:preconditions", "WARNING")]
    assert alerts[0]["title"] == f"Stock bot [PAPER]: Alpaca paper mirror: preconditions on {T19}"
    assert ". The lab's own paper book is not affected; the session still counts as clean if nothing else went wrong." \
        in alerts[0]["body"]
    assert (f"Alpaca paper mirror: nothing sent ({CUTOFF_1530}). The lab's own paper book is not affected.") in \
        _decide_body(B)
    _rest(B, T19)
    _assert_clean_day(B)


def test_T28_a_tenth_of_a_second_before_the_cutoff_orders_are_sent(B):
    """T28 (SPEC 5.4): at 15:49:29.900 the orders go."""
    clk = SimClock(NY("2026-11-19 15:49:29.900"))
    fake = _fake(clk)
    _mirror_on(B, fake)
    _decide(B, T19, clk)
    buys, _ = _buys_sells(B)
    assert len(fake.posts()) == len(buys) == 2


@pytest.mark.parametrize("start", ["15:49:10", "15:48:30"])
def test_T28_the_time_is_read_again_before_every_request(start, B):
    """T28 (SPEC 5.4): a clock that starts at `start` and moves 8 seconds at each reading. Every request is preceded
    by a reading of its own that is before 15:49:30, so no request starts at or after it; every buy not posted is
    not_sent with the cutoff reason, and some are (the clock passes 15:49:30 before all can go). 15:49:10 is the
    SPEC's start; 15:48:30 leaves room for some requests."""
    clk = SimClock(NY(f"2026-11-19 {start}"), step="8s")
    fake = _fake(clk)
    _mirror_on(B, fake)
    _decide(B, T19, clk)
    last = NY("2026-11-19 15:49:30")
    seen = 0
    for c in fake.calls:
        assert c["readings"] > seen, "a request without a reading of the time before it"
        seen = c["readings"]
        assert c["at"] < last, c
    posted = {p["client_order_id"] for p in fake.posts()}
    buys, _ = _buys_sells(B)
    rows = {r["client_order_id"]: r for r in _rows(B)}
    cut = 0
    for o in buys:
        r = rows[_mid(T19, o["symbol"])]
        if r["client_order_id"] in posted:
            assert r["status"] != "not_sent"
        else:
            assert r["status"] == "not_sent" and "past 15:49:30, the last moment this bot sends before Alpaca's " \
                                                "15:50 cutoff" in r["why"]
            cut += 1
    assert cut >= 1


def test_T29_nothing_is_sent_on_an_early_close_day(tmp_path, tmp_path_factory, ten_days, research, costs):
    """T29 (SPEC 5.1 precondition 4, A2): B after 2026-11-19 to 11-25 in paper; 2026-11-27 (13:00 close) with the
    switch on and the clock at 12:48: no call, every row not_sent with the early-close reason, preconditions ok
    (it is expected), no alert."""
    five = five_days(tmp_path_factory, ten_days, research, costs)
    root = copy_book(five["B"], tmp_path / "B")
    b = Book(root, bot_at(root, research, costs), research, costs, {"epoch": five["e"]})
    try:
        clk = SimClock(NY("2026-11-27 12:48:00"))
        fake = _fake(clk)
        probe = _mirror_on(b, fake)
        _decide(b, "2026-11-27", clk)
        assert fake.calls == [] and probe.calls == 0
        rows = _rows(b, "2026-11-27")
        assert rows and len(rows) == len(b.orders("2026-11-27"))
        assert all(r["status"] == "not_sent" and "early-close day" in r["why"] for r in rows)
        assert all(r["why"] == PLAIN["WHY_EARLY"] for r in rows)
        assert _health(b, "2026-11-27")["preconditions"]["ok"] == 1
        assert _mirror_alerts(b, "2026-11-27") == []
    finally:
        b.close()


@pytest.mark.parametrize("case", ["6 s off", "closed", "13:00 close", "5 s off"])
def test_T30_the_clock_check(case, B):
    """T30 (SPEC 5.4 step 2): Alpaca's timestamp 6 s off, is_open false, or next_close 13:00 mean no POST and the
    clock check not ok (one WARNING mirror:clock); 5 s off sends."""
    clk = SimClock(NY("2026-11-19 15:48:00"))
    fake = _fake(clk)
    if case == "6 s off":
        fake.clock_override = {"timestamp": lambda at: (at + pd.Timedelta(seconds=6)).isoformat()}
    elif case == "5 s off":
        fake.clock_override = {"timestamp": lambda at: (at - pd.Timedelta(seconds=5)).isoformat()}
    elif case == "closed":
        fake.clock_override = {"is_open": False}
    else:
        fake.clock_override = {"next_close": "2026-11-19T13:00:00-05:00"}
    _mirror_on(B, fake)
    _decide(B, T19, clk)
    if case == "5 s off":
        assert len(fake.posts()) == 2 and _health(B)["clock"]["ok"] == 1
        return
    assert fake.posts() == [] and fake.paths() == [("GET", "/v2/clock")]
    assert _health(B)["clock"]["ok"] == 0
    assert [(a["cause"], a["severity"]) for a in _mirror_alerts(B)] == [("mirror:clock", "WARNING")]
    assert all(r["status"] == "not_sent" for r in _rows(B))
    text = {"6 s off": "the paper account's clock is 6.0 s away from this Mac's",
            "closed": PLAIN["WHY_CLOCK_CLOSED"],
            "13:00 close": "the paper account's clock says today's close is 13:00, not 16:00"}[case]
    assert _reason_somewhere(B, text, "clock")
    _rest(B, T19)
    _assert_clean_day(B)


@pytest.mark.parametrize("case", ["ACCOUNT_UPDATED", "trading blocked", "equity 59999.99", "cash for one buy"])
def test_T31_the_account_check(case, B, tmp_path_factory, ten_days, research, costs):
    """T31 (SPEC 5.4 step 3, 5.2, 5.5): a status other than ACTIVE or a block means no POST (account not ok); equity
    under $60,000 sends no buy (the reason names the equity); cash for the first planned buy only sends the first and
    not the second (the mirror never borrows). The 2026-11-19 buys and their sizes are read from T9's run of B."""
    clk = SimClock(NY("2026-11-19 15:48:00"))
    fake = _fake(clk)
    eq = B.result["opening_equity"]["D09"]
    _mirror_on(B, fake)
    five = five_days(tmp_path_factory, ten_days, research, costs)
    buys = sorted((o for o in query(five["B"] / "paper.db", "SELECT * FROM orders WHERE session=?", (T19,))
                   if o["side"] == "buy"), key=lambda o: o["symbol"])
    if case == "ACCOUNT_UPDATED":
        fake.account["status"] = "ACCOUNT_UPDATED"
    elif case == "trading blocked":
        fake.account["trading_blocked"] = True
    elif case == "equity 59999.99":
        fake.account["equity"] = "59999.99"
    else:
        first = _q(buys[0], eq) * buys[0]["ref_price"] * 1.05
        fake.account["cash"] = f"{first + 1.0:.2f}"
    _decide(B, T19, clk)
    rows = {r["client_order_id"]: r for r in _rows(B)}
    if case in ("ACCOUNT_UPDATED", "trading blocked"):
        assert fake.posts() == [] and _health(B)["account"]["ok"] == 0
        assert [(a["cause"], a["severity"]) for a in _mirror_alerts(B)] == [("mirror:account", "WARNING")]
        text = ("the paper account cannot trade now (status ACCOUNT_UPDATED)" if case == "ACCOUNT_UPDATED" else
                "the paper account cannot trade now (status ACTIVE, trading blocked)")
        assert _reason_somewhere(B, text, "account")
    elif case == "equity 59999.99":
        assert fake.posts() == []
        for o in buys:
            r = rows[_mid(T19, o["symbol"])]
            assert r["status"] == "not_sent" and r["why"] == PLAIN["WHY_SMALL_ACCOUNT"] and "equity" in r["why"]
    else:
        assert [p["client_order_id"] for p in fake.posts()] == [_mid(T19, buys[0]["symbol"])]
        r = rows[_mid(T19, buys[1]["symbol"])]
        assert r["status"] == "not_sent" and r["why"] == PLAIN["WHY_CASH"]
        assert _health(B)["send"]["ok"] == 0
        assert ("mirror:send", "WARNING") in [(a["cause"], a["severity"]) for a in _mirror_alerts(B)]
    _rest(B, T19)
    _assert_clean_day(B)


def test_buys_are_sized_by_cash_never_by_buying_power(B):
    """SPEC 5.5: a buy must fit in the account's cash, not its buying power. With no cash and $400,000 of buying
    power nothing is bought; the DECIDE message then says "sent nothing" and lists every intent not sent."""
    clk = SimClock(NY("2026-11-19 15:48:00"))
    fake = _fake(clk)
    fake.account.update({"cash": "0", "buying_power": "400000", "equity": "100000"})
    _mirror_on(B, fake)
    _decide(B, T19, clk)
    assert fake.posts() == []
    buys, sells = _buys_sells(B)
    lines = ["Alpaca paper mirror: sent nothing."]
    lines += [f"  not sent: sell {o['ticker']} ({PLAIN['WHY_NONE_HELD']})" for o in sells]
    lines += [f"  not sent: buy {o['ticker']} ({PLAIN['WHY_CASH']})" for o in buys]
    assert "\n".join(lines) + "\n\n" + D09_LABEL in _decide_body(B)


# ===================================================================================================== T32
def _plan(orders, **kw):
    m = mirror_mod()
    args = dict(equity_prev=9620.38, own={}, unconfirmed=set(), account_positions={}, account_cash=100000.0,
                account_equity=100000.0, capital=10000.0, split_factor={})
    args.update(kw)
    return m.plan(orders, **args)


def _one(intents):
    assert len(intents) == 1
    return intents[0]


SELLS = [
    ("a", dict(own={"X": 16}, account_positions={"X": 26}), 16, ""),
    ("b", dict(own={"X": 16}, account_positions={"X": 12}), 12, ""),
    ("c, account 0", dict(own={"X": 16}, account_positions={"X": 0}), 0, "WHY_ACCOUNT_NONE"),
    ("c, account missing", dict(own={"X": 16}, account_positions={}), 0, "WHY_ACCOUNT_NONE"),
    ("d, own 0", dict(own={"X": 0}, account_positions={"X": 26}), 0, "WHY_NONE_HELD"),
    ("d, own missing", dict(own={}, account_positions={"X": 26}), 0, "WHY_NONE_HELD"),
    ("e", dict(own={"X": 16}, split_factor={"X": 2.0}, account_positions={"X": 40}), 32, ""),
    ("k", dict(own={"X": 16}, account_positions={"X": 26}, unconfirmed={"X"}), 0, "WHY_UNCONFIRMED"),
    ("account short", dict(own={"X": 16}, account_positions={"X": -5}), 0, "WHY_ACCOUNT_NONE"),
    ("account under a share", dict(own={"X": 16}, account_positions={"X": 0.999}), 0, "WHY_ACCOUNT_NONE"),
    ("unconfirmed first", dict(own={}, account_positions={}, unconfirmed={"X"}), 0, "WHY_UNCONFIRMED"),
    ("none held before account", dict(own={"X": 0}, account_positions={}), 0, "WHY_NONE_HELD"),
    ("a small account sells", dict(own={"X": 16}, account_positions={"X": 26}, account_equity=1000.0), 16, ""),
]


@pytest.mark.parametrize("case, kw, qty, why", SELLS, ids=[c[0] for c in SELLS])
def test_T32_planning_a_sell(case, kw, qty, why):
    """T32 (a) to (e), (k) and the edges (SPEC 5.3, 5.4, 5.5): a sell never exceeds what the mirror bought (after
    splits) nor what the account holds, never goes short, and takes the first reason that applies."""
    i = _one(_plan([spec_order("X", "sell", ref=50.0)], **kw))
    assert side_of(i.side) == "sell" and i.key == "X" and i.ticker == "X"
    assert i.qty == qty and isinstance(i.qty, int)
    assert i.send is bool(qty) and i.why == (PLAIN[why] if why else "")
    assert i.sim_order_id == "D09:2026-11-19:DECIDE:X" and i.client_order_id == _mid(T19, "X")


BUYS = [
    ("f", "SNDK", 89.83, {}, 26, ""),
    ("g", "AZO", 3399.2, {}, 0, "WHY_SMALL"),
    ("h", "NAN", float("nan"), {}, 0, "WHY_NO_PRICE"),
    ("h, zero", "ZERO", 0.0, {}, 0, "WHY_NO_PRICE"),
    ("j", "BRK/B", 89.83, {}, 0, "WHY_ID"),
    ("small account", "SNDK", 89.83, dict(account_equity=59999.99), 0, "WHY_SMALL_ACCOUNT"),
    ("the floor itself", "SNDK", 89.83, dict(account_equity=60000.0), 26, ""),
    ("price before the account", "NAN", float("nan"), dict(account_equity=1000.0), 0, "WHY_NO_PRICE"),
    ("account before size", "AZO", 3399.2, dict(account_equity=1000.0), 0, "WHY_SMALL_ACCOUNT"),
    ("size before id", "BRK/B", 3399.2, {}, 0, "WHY_SMALL"),
    ("cash before id", "BRK/B", 89.83, dict(account_cash=100.0), 0, "WHY_CASH"),
    ("48 characters", "K" * 23, 89.83, {}, 26, ""),
    ("49 characters", "K" * 24, 89.83, {}, 0, "WHY_ID"),
]


@pytest.mark.parametrize("case, key, ref, kw, qty, why", BUYS, ids=[c[0] for c in BUYS])
def test_T32_planning_a_buy(case, key, ref, kw, qty, why):
    """T32 (f), (g), (h), (j) and the edges (SPEC 5.2, 5.3, 5.4): whole shares at 5 times the book, nothing under
    one share, nothing without a price, nothing in a small account, ids within ^[A-Za-z0-9._-]{1,48}$."""
    i = _one(_plan([spec_order(key, "buy", ref=ref)], **kw))
    assert side_of(i.side) == "buy" and i.key == key and i.qty == qty and isinstance(i.qty, int)
    assert i.send is bool(qty) and i.why == (PLAIN[why] if why else "")
    if case == "f":
        assert i.exact_qty == pytest.approx(26.7738, abs=1e-4)
        assert i.ref_price == 89.83 and i.client_order_id == "qlab-D09-20261119-DECIDE-SNDK"


def test_T32i_sells_by_key_then_buys_by_key():
    """T32 (i) (SPEC 5.4)."""
    orders = [spec_order("BBB", "buy", ref=89.83), spec_order("SS2", "sell"), spec_order("AAA", "buy", ref=89.83),
              spec_order("SS1", "sell")]
    intents = _plan(orders, own={"SS1": 5, "SS2": 5}, account_positions={"SS1": 5, "SS2": 5})
    assert [i.key for i in intents] == ["SS1", "SS2", "AAA", "BBB"]
    assert [side_of(i.side) for i in intents] == ["sell", "sell", "buy", "buy"]


def test_T32_cash_is_counted_over_the_buys_planned_so_far():
    """SPEC 5.4 buy reason 4: the cumulative qty x ref x 1.05 of the buys planned so far must fit in the cash; a later,
    smaller buy may still fit."""
    orders = [spec_order("AAA", "buy", ref=89.83), spec_order("BBB", "buy", ref=50.0),
              spec_order("CCC", "buy", ref=1000.0)]
    cost = {"AAA": 26 * 89.83 * 1.05, "BBB": 48 * 50.0 * 1.05, "CCC": 2 * 1000.0 * 1.05}
    intents = _plan(orders, account_cash=cost["AAA"] + cost["CCC"] + 1.0)
    got = {i.key: (i.send, i.qty, i.why) for i in intents}
    assert got == {"AAA": (True, 26, ""), "BBB": (False, 0, PLAIN["WHY_CASH"]), "CCC": (True, 2, "")}


def test_T32_a_sell_never_exceeds_what_was_bought_or_what_the_account_holds():
    """SPEC 5.3 and 5.5, over many random cases: a sale is never more than min(floor(own x split + 1e-9),
    floor(max(account, 0))) and never negative; with nothing of its own or less than a share in the account it is
    not sent; otherwise, at a share or more, it is exactly that size. (Own holdings that come to less than one share
    after the split have no reason in the SPEC; only the bound is checked for them.)"""
    rng = random.Random(20261211)
    for _ in range(300):
        own = rng.choice([0, 0.0, 1, 3, 16, 38, rng.uniform(0, 60)])
        acct = rng.choice([None, -10, 0, 0.5, 1, 12, 26, rng.uniform(-5, 80)])
        split = rng.choice([1.0, 2.0, 0.5, 3.0, 1.5])
        positions = {} if acct is None else {"X": acct}
        i = _one(_plan([spec_order("X", "sell")], own={"X": own}, split_factor={"X": split},
                       account_positions=positions))
        cap = min(math.floor(own * split + 1e-9), math.floor(max(acct or 0, 0)))
        case = (own, acct, split, i.qty, i.send, i.why)
        assert isinstance(i.qty, int) and 0 <= i.qty <= max(cap, 0), case
        if own <= 0:
            assert not i.send and i.why == PLAIN["WHY_NONE_HELD"], case
        elif (acct or 0) < 1:
            assert not i.send and i.why == PLAIN["WHY_ACCOUNT_NONE"], case
        elif cap >= 1:
            assert i.send and i.qty == cap and i.why == "", case
        if not i.send:
            assert i.qty == 0, case


# ===================================================================================================== T33 to T37
def test_T33_a_mirror_order_is_sent_at_most_once(B, monkeypatch):
    """T33 (SPEC 5.3, 5.4 step 7, A5): calling send_for_decision again for 2026-11-19 with the same orders makes no
    POST and writes no second row."""
    m = mirror_mod()
    calls = []
    real = m.Mirror.send_for_decision

    def spy(self, *args, **kwargs):
        calls.append((self, args, kwargs))
        return real(self, *args, **kwargs)

    monkeypatch.setattr(m.Mirror, "send_for_decision", spy)
    clk = SimClock(NY("2026-11-19 15:48:00"))
    fake = _fake(clk)
    _mirror_on(B, fake)
    _decide(B, T19, clk)
    assert len(calls) == 1 and len(fake.posts()) == 2
    rows = _rows(B)
    self_, args, kwargs = calls[0]
    real(self_, *args, **kwargs)
    assert len(fake.posts()) == 2
    assert [r["client_order_id"] for r in _rows(B)] == [r["client_order_id"] for r in rows]


def test_T33_a_row_still_sending_stops_its_id_being_posted(B, tmp_path_factory, ten_days, research, costs):
    """T33 (SPEC 5.4 step 7): a hand-inserted row with status `sending` for one buy's id: that id is skipped, never
    posted, and gets no second row; the other buy goes."""
    five = five_days(tmp_path_factory, ten_days, research, costs)
    buys = sorted((o for o in query(five["B"] / "paper.db", "SELECT * FROM orders WHERE session=?", (T19,))
                   if o["side"] == "buy"), key=lambda o: o["symbol"])
    stuck = buys[0]
    import sqlite3
    con = sqlite3.connect(B.paper_db)
    con.executescript(SPEC_MIRROR_DDL)
    con.execute("INSERT INTO mirror_orders (client_order_id, sim_order_id, epoch, bot_id, session, symbol, ticker, "
                "side, qty, exact_qty, ref_price, status, why, updated_at) VALUES (?, ?, ?, 'D09', ?, ?, ?, 'buy', 11, "
                "11.5, ?, 'sending', '', '2026-11-19T20:48:00+00:00')",
                (_mid(T19, stuck["symbol"]), stuck["client_order_id"], B.e, T19, stuck["symbol"], stuck["ticker"],
                 stuck["ref_price"]))
    con.commit()
    con.close()
    clk = SimClock(NY("2026-11-19 15:48:00"))
    fake = _fake(clk)
    _mirror_on(B, fake)
    _decide(B, T19, clk)
    assert [p["client_order_id"] for p in fake.posts()] == [_mid(T19, buys[1]["symbol"])]
    stuck_rows = [r for r in _rows(B) if r["client_order_id"] == _mid(T19, stuck["symbol"])]
    assert len(stuck_rows) == 1 and stuck_rows[0]["status"] == "sending"


@pytest.mark.parametrize("failure", ["ConnectionError", "HTTP 500", "HTTP 403 on POST", "no answer on POST"])
def test_T34_mirror_failures_never_touch_the_book(failure, B, A, caplog):
    """T34 (R5, SPEC 5.4 steps 7 and 8): a transport that fails. DECIDE is DONE, the paper orders ACCEPTED and the
    state.db of 2026-11-19 equal to A's; one WARNING (mirror:clock) after DECIDE when the account cannot be reached;
    CLOSE_BOOK books the paper fills; CHECK is DONE, parity ok, the session clean. HTTP 403 on POST makes the rows
    rejected ("Alpaca refused it (HTTP 403)"); an error with no HTTP code leaves them unknown, never sent again, and
    an error text holding the key and secret never shows them."""
    caplog.set_level(logging.DEBUG)
    clk = SimClock(NY("2026-11-19 15:48:00"))
    fake = _fake(clk)
    if failure == "ConnectionError":
        fake.fail = lambda method, path: ConnectionError("the network is down (test)")
    elif failure == "HTTP 500":
        fake.fail = lambda method, path: 500
    elif failure == "HTTP 403 on POST":
        fake.fail = lambda method, path: 403 if method == "POST" else None
    else:
        fake.fail = lambda method, path: (RuntimeError(f"socket closed after {FAKE_KEY} {FAKE_SECRET} (test)")
                                          if method == "POST" else None)
    _mirror_on(B, fake)
    assert _decide(B, T19, clk)["status"] == "DONE"
    assert B.bot.ledger.phase_status(T19, "DECIDE") == "DONE"
    assert all(o["state"] == "ACCEPTED" for o in B.orders(T19))
    buys, _ = _buys_sells(B)
    rows = {r["client_order_id"]: r for r in _rows(B)}
    if failure in ("ConnectionError", "HTTP 500"):
        error = ("paper broker unreachable: ConnectionError" if failure == "ConnectionError" else
                 "paper broker returned HTTP 500 for GET /v2/clock")
        assert fake.posts() == [] and _health(B)["clock"]["ok"] == 0
        assert [(a["cause"], a["severity"]) for a in _mirror_alerts(B)] == [("mirror:clock", "WARNING")]
        assert rows and all(r["status"] == "not_sent" and r["why"] == f"the paper account could not be reached "
                                                                       f"({error})" for r in rows.values())
    elif failure == "HTTP 403 on POST":
        for o in buys:
            r = rows[_mid(T19, o["symbol"])]
            assert r["status"] == "rejected" and r["why"] == "Alpaca refused it (HTTP 403)"
    else:
        for o in buys:
            r = rows[_mid(T19, o["symbol"])]
            assert r["status"] == "unknown"
            assert r["why"] == "no answer from Alpaca (paper broker unreachable: RuntimeError)"
    _rest(B, T19)
    assert len([c for c in fake.calls if c["method"] == "POST"]) <= len(buys)    # nothing sent twice
    _run_days(A.bot, [T19])
    assert session_rows(B.root, T19, ("targets", "decisions", "fills", "marks", "sessions")) == \
        session_rows(A.root, T19, ("targets", "decisions", "fills", "marks", "sessions"))
    _assert_clean_day(B)
    for secret in (FAKE_KEY, FAKE_SECRET):
        assert secret not in caplog.text
        assert not any(secret in t + b for _, t, b in B.note.sent)
        assert not any(secret in v for v in all_values(B.paper_db) + all_values(B.root / "state.db"))


def _fill(cid_status: str, filled: str, avg: str | None) -> dict:
    return {"status": cid_status, "filled_qty": filled, "filled_avg_price": avg}


def test_T35_reading_fills_reports_slippage_partials_and_the_whole_share_gap(B):
    """T35 (SPEC 5.6, 6.2, 5.8): at CLOSE_BOOK the mirror reads each sent order by its client id and keeps status,
    filled_qty and filled_avg_price, the official close (the paper order's raw_price), the slippage and the model's
    cost; the close message carries 6.2's lines; CHECK's record counts them."""
    clk = SimClock(NY("2026-11-19 15:48:00"))
    fake = _fake(clk)
    _mirror_on(B, fake)
    _decide(B, T19, clk)
    buys, sells = _buys_sells(B)
    eq = B.result["opening_equity"]["D09"]
    d = int(B.research.days.get_loc(pd.Timestamp(T19)))
    close = {o["symbol"]: float(B.research.C[d, B.research.keys.index(o["symbol"])]) for o in buys}
    a, b = buys
    qa, qb = _q(a, eq), _q(b, eq)
    avg_a = close[a["symbol"]] * (1 + 8.906e-4)                    # 8.9 bp above the official close
    fake.by_id[_mid(T19, a["symbol"])] = _fill("filled", f"{qa}", f"{avg_a:.6f}")
    fake.by_id[_mid(T19, b["symbol"])] = _fill("canceled", f"{qb // 2}", f"{close[b['symbol']]:.2f}")
    run_phase(B.bot, T19, "CLOSE_BOOK")
    rows = {r["symbol"]: r for r in _rows(B)}
    paper_orders = {o["symbol"]: o for o in B.orders(T19)}
    m = mirror_mod()
    for o, status, filled, avg in ((a, "filled", qa, round(avg_a, 6)),
                                   (b, "canceled", qb // 2, round(close[b["symbol"]], 2))):
        r = rows[o["symbol"]]
        po = paper_orders[o["symbol"]]
        assert (r["status"], r["filled_qty"]) == (status, filled)
        assert r["filled_avg_price"] == pytest.approx(avg)
        assert r["official_close"] == po["raw_price"]
        assert r["slippage_bps"] == pytest.approx(m.slippage_bps("buy", avg, po["raw_price"]), rel=1e-9)
        assert r["model_bps"] == pytest.approx(po["cost_rate"] * 1e4, rel=1e-9)
    assert rows[a["symbol"]]["slippage_bps"] == pytest.approx(8.906, abs=0.01)
    lines = ["Alpaca paper mirror, its fills (Alpaca fills paper closing orders at its own quote near the close, not at "
             "the auction price, so this is a rough check):"]
    gap, value = 0.0, 0.0
    for o in buys:
        r = rows[o["symbol"]]
        rr = round(r["slippage_bps"], 1)
        word = "worse" if rr > 0 else "better" if rr < 0 else "level"
        line = (f"  buy {o['ticker']}: {r['filled_qty']:g} of {r['qty']} at {money(r['filled_avg_price'])}; official "
                f"close {money(r['official_close'])}: {abs(rr):.1f} bp {word}; the model charges "
                f"{r['model_bps']:.1f} bp")
        lines.append(line + (" (a partial fill)" if r["filled_qty"] < r["qty"] else ""))
        gap += r["exact_qty"] - r["qty"]
        value += (r["exact_qty"] - r["qty"]) * r["official_close"]
    lines.append(f"  whole shares left {gap:.2f} share(s) of 5 times the book unbought (about {money(value)} at the "
                 "close)")
    assert "8.9 bp worse" in lines[1] and lines[2].endswith(" (a partial fill)")
    close_msg = [x for x in B.note.sent if x[1] == f"Stock bot [PAPER]: the close, {T19}"]
    assert len(close_msg) == 1 and "\n".join(lines) in close_msg[0][2]
    for phase in ("REFRESH", "CHECK"):
        run_phase(B.bot, T19, phase)
    rec = B.check_detail(T19)["mirror"]
    assert (rec["sent"], rec["filled_full"], rec["partial"], rec["unfilled"], rec["not_sent"]) == \
        (2, 1, 1, 0, len(sells))
    assert isinstance(rec["health"], dict)
    _assert_clean_day(B)


def test_T35_a_fill_not_final_at_check_is_a_warning(B):
    """T35 (SPEC 5.6): a status still `new` at CHECK gives one WARNING mirror:fills; the close message said no fill
    was reported yet; the session stays clean."""
    clk = SimClock(NY("2026-11-19 15:48:00"))
    fake = _fake(clk)
    _mirror_on(B, fake)
    _decide(B, T19, clk)
    buys, _ = _buys_sells(B)
    eq = B.result["opening_equity"]["D09"]
    fake.by_id[_mid(T19, buys[0]["symbol"])] = _fill("filled", str(_q(buys[0], eq)), "100.00")
    fake.by_id[_mid(T19, buys[1]["symbol"])] = _fill("new", "0", None)
    run_phase(B.bot, T19, "CLOSE_BOOK")
    close_msg = [x for x in B.note.sent if x[1] == f"Stock bot [PAPER]: the close, {T19}"][0][2]
    assert (f"  buy {buys[1]['ticker']}: no fill reported yet (status new); checked again at the self-check") in \
        close_msg
    for phase in ("REFRESH", "CHECK"):
        run_phase(B.bot, T19, phase)
    assert ("mirror:fills", "WARNING") in [(a["cause"], a["severity"]) for a in _mirror_alerts(B)]
    assert len(B.alerts(T19, "mirror:fills")) == 1
    _assert_clean_day(B)


SPEC_MIRROR_DDL = """
CREATE TABLE IF NOT EXISTS mirror_orders (client_order_id TEXT PRIMARY KEY, sim_order_id TEXT NOT NULL,
    epoch INTEGER NOT NULL, bot_id TEXT NOT NULL, session TEXT NOT NULL, symbol TEXT NOT NULL, ticker TEXT NOT NULL,
    side TEXT NOT NULL, qty INTEGER NOT NULL, exact_qty REAL, ref_price REAL, status TEXT NOT NULL,
    why TEXT NOT NULL, broker_id TEXT, sent_at TEXT, filled_qty REAL, filled_avg_price REAL, official_close REAL,
    slippage_bps REAL, model_bps REAL, updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS mirror_recon (session TEXT NOT NULL, ticker TEXT NOT NULL, mirror_qty REAL,
    account_qty REAL, book_scaled_qty REAL, note TEXT NOT NULL, PRIMARY KEY (session, ticker));
CREATE TABLE IF NOT EXISTS mirror_health (session TEXT NOT NULL, check_name TEXT NOT NULL, ok INTEGER NOT NULL,
    detail TEXT NOT NULL, at TEXT NOT NULL, PRIMARY KEY (session, check_name));
"""


@pytest.mark.parametrize("account", ["fewer", "more"])
def test_T36_reconciliation(account, B):
    """T36 (SPEC 5.7, 5.8, 3.7): the mirror holds what it bought by its own records; the account holds fewer (a
    WARNING mirror:recon) or more (left alone, no warning). A book position the mirror does not hold has its own
    note. The session is clean either way. The mirror's tables have the specified columns; status shows the mirror's
    holdings."""
    clk = SimClock(NY("2026-11-19 15:48:00"))
    fake = _fake(clk)
    _mirror_on(B, fake)
    _decide(B, T19, clk)
    buys, _ = _buys_sells(B)
    eq = B.result["opening_equity"]["D09"]
    a, b = buys
    qa = _q(a, eq)
    fake.by_id[_mid(T19, a["symbol"])] = _fill("filled", str(qa), "100.00")
    fake.by_id[_mid(T19, b["symbol"])] = _fill("canceled", "0", None)
    run_phase(B.bot, T19, "CLOSE_BOOK")
    fake.positions = {a["ticker"]: qa - 6 if account == "fewer" else qa + 4}
    for phase in ("REFRESH", "CHECK"):
        run_phase(B.bot, T19, phase)
    recon = {r["ticker"]: r for r in B.paper("SELECT * FROM mirror_recon WHERE session=?", (T19,))}
    shares = {p["symbol"]: p["shares"] for p in B.paper("SELECT * FROM positions WHERE epoch=?", (B.e,))}
    r = recon[a["ticker"]]
    assert r["mirror_qty"] == qa and r["account_qty"] == (qa - 6 if account == "fewer" else qa + 4)
    assert r["book_scaled_qty"] == pytest.approx(5 * shares[a["symbol"]], rel=1e-9)
    alerts = B.alerts(T19, "mirror:recon")
    if account == "fewer":
        assert r["note"] == "the account holds fewer shares than the mirror bought"
        assert len(alerts) == 1 and alerts[0]["severity"] == "WARNING"
    else:
        assert r["note"] == "the account holds more than the mirror bought; the rest is not the mirror's and is left alone"
        assert alerts == []
    not_held = ("the book holds it but the mirror does not (bought before the mirror started, too small, not sent, or "
                "not filled)")
    assert recon[b["ticker"]]["note"] == not_held
    inherited = sorted(set(shares) - {a["symbol"], b["symbol"]})[0]
    assert recon[B.bot.ticker(inherited)]["note"] == not_held
    _assert_clean_day(B)
    import sqlite3
    spec = sqlite3.connect(":memory:")
    spec.executescript(SPEC_MIRROR_DDL)
    con = sqlite3.connect(B.paper_db.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        for t in ("mirror_orders", "mirror_recon", "mirror_health"):
            got = [(x[1], str(x[2]).upper(), int(x[3]), int(x[5])) for x in con.execute(f"PRAGMA table_info({t})")]
            want = [(x[1], str(x[2]).upper(), int(x[3]), int(x[5])) for x in spec.execute(f"PRAGMA table_info({t})")]
            assert got == want, t
    finally:
        con.close()
        spec.close()
    if account == "more":
        line = [x for x in sb.format_status(B.bot.status()).split("\n")
                if x.startswith("Alpaca paper mirror: on, 5 times the book in whole shares; it holds what it bought: ")]
        assert len(line) == 1 and f"{a['ticker']} {qa}" in line[0] and "; sessions without a mirror warning: " in line[0]


def test_T37_the_fund_sides_switch_is_read_at_call_time_and_fails_closed(tmp_path, monkeypatch):
    """T37 (SPEC 5.1 precondition 5): fund_mirror_on reads (root or qlab.config.ROOT)/config/system.yaml when called;
    enabled true -> True, false -> False, missing or unreadable -> True (on)."""
    m = mirror_mod()

    def lab(name, text=None, folder=False):
        root = tmp_path / name
        (root / "config").mkdir(parents=True)
        if folder:
            (root / "config" / "system.yaml").mkdir()
        elif text is not None:
            (root / "config" / "system.yaml").write_text(text)
        return root

    on = lab("on", "execution:\n  alpaca_paper:\n    enabled: true\n")
    off = lab("off", "execution:\n  alpaca_paper:\n    enabled: false\n")
    assert m.fund_mirror_on(on) is True and m.fund_mirror_on(off) is False
    assert m.fund_mirror_on(lab("missing")) is True
    assert m.fund_mirror_on(lab("folder", folder=True)) is True
    assert m.fund_mirror_on(lab("broken", "execution: [unclosed\n")) is True
    assert m.fund_mirror_on(REPO) is False                         # the lab's own file: the fund mirror is off
    monkeypatch.setattr(lab_config, "ROOT", on)
    assert m.fund_mirror_on() is True
    monkeypatch.setattr(lab_config, "ROOT", off)
    assert m.fund_mirror_on() is False


def test_T37_d09s_mirror_sends_nothing_while_the_fund_mirror_is_on(B, monkeypatch):
    """T37 (SPEC 5.1 precondition 5, 13 item 3): with mirror.fund_mirror_on returning True, a paper DECIDE with the
    switch on makes no call and its rows give the fund-mirror reason."""
    m = mirror_mod()
    monkeypatch.setattr(m, "fund_mirror_on", lambda root=None: True)
    clk = SimClock(NY("2026-11-19 15:48:00"))
    fake = _fake(clk)
    probe = _mirror_on(B, fake)
    _decide(B, T19, clk)
    assert fake.calls == [] and probe.calls == 0
    rows = _rows(B)
    assert len(rows) == 4 and all(r["status"] == "not_sent" and r["why"] == PLAIN["WHY_FUND"] for r in rows)
    assert all("the fund bots' Alpaca mirror" in r["why"] for r in rows)
    _rest(B, T19)
    _assert_clean_day(B)


# ===================================================================================================== T38
def test_T38_a_dry_run_sends_nothing_and_never_touches_the_live_files(tmp_path, ten_days, research, monkeypatch,
                                                                      capsys, no_live_notifier):
    """T38 (SPEC 5.9, 7.4): run-phase DECIDE --dry-run --stage paper --as-of 15:47 on a copy of ten_days standing in
    for the live folder, the mirror switched on, adapter_from_env failing the test if called. Exit 0, "would send"
    printed with the paper orders and the mirror's intents, the live files byte-identical, no paper.db there."""
    from qlab.stockbot import cli as sbcli
    m = mirror_mod()
    live = tmp_path / "live"
    live.mkdir()
    import shutil
    shutil.copy(ten_days / "state.db", live / "state.db")
    before = {p: p.read_bytes() for p in live.rglob("*") if p.is_file()}
    monkeypatch.setattr(sb.BotPaths, "live", classmethod(lambda cls: cls(live, kill_file=live / "KILL")))
    monkeypatch.setattr(clock, "as_ny", lambda now=None: NY("2026-11-19 17:00") if now is None else (
        pd.Timestamp(now).tz_convert(clock.NY) if pd.Timestamp(now).tzinfo else pd.Timestamp(now).tz_localize(clock.NY)))
    monkeypatch.setattr(sb, "AlpacaProvider", lambda *a, **k: sb.ReplayProvider(research))
    monkeypatch.setattr("qlab.stockbot.config.load", lambda *a, **k: cfg(mirror=True))
    called = []
    monkeypatch.setattr(m, "adapter_from_env", lambda *a, **k: called.append(1) or pytest.fail("a key was read"))
    code = sbcli.cmd_stockbot(ns(action="run-phase", arg="DECIDE", dry_run=True, stage="paper", as_of="15:47",
                                 ledger=None))
    out = capsys.readouterr().out
    assert code == 0, out
    assert "would send" in out
    assert "D09:2026-11-19:DECIDE:" in out and "qlab-D09-20261119-DECIDE-" in out
    assert not called
    after = {p: p.read_bytes() for p in live.rglob("*") if p.is_file() and p.name != "lock"}
    assert after == {p: b for p, b in before.items() if p.name != "lock"}
    assert not (live / "paper.db").exists()
    assert no_live_notifier.sent == []


def test_T38_a_replay_in_stage_paper_sends_nothing(tmp_path, research, monkeypatch, capsys):
    """T38 (SPEC 5.9, 7.5): replay("2026-11-19", <mirror on>, tmp2, PrintNotifier(), ReplayProvider(research),
    stage="paper") prints the dry run's would-send line, records `dry run` rows in its own copy, and never calls a
    factory."""
    from qlab.stockbot.cli import PrintNotifier
    m = mirror_mod()
    called = []
    monkeypatch.setattr(m, "adapter_from_env", lambda *a, **k: called.append(1) or pytest.fail("a key was read"))
    root = tmp_path / "replay"
    sb.replay(T19, cfg(mirror=True), root, PrintNotifier(), sb.ReplayProvider(research), stage="paper")
    out = capsys.readouterr().out
    assert not called
    assert "would send" in out
    (ev,) = query(root / "state.db", "SELECT * FROM stage_events")
    assert (ev["cause"], ev["to_stage"], ev["effective_session"]) == ("replay", "paper", T19)
    orders = query(root / "paper.db", "SELECT * FROM orders WHERE session=?", (T19,))
    buys = sorted((o for o in orders if o["side"] == "buy"), key=lambda o: o["symbol"])
    assert buys and not [o for o in orders if o["side"] == "sell"]                 # a fresh sandbox starts flat
    sent = ", ".join(f"buy {math.floor(5 * 0.05 * 10000.0 / o['ref_price'] + 1e-9)} {o['ticker']}" for o in buys)
    assert ("Alpaca paper mirror (dry run, nothing sent; assuming a paper account with $100,000 of cash holding only "
            f"what the mirror bought): would send {sent}.") in out
    rows = query(root / "paper.db", "SELECT * FROM mirror_orders WHERE session=?", (T19,))
    assert rows and all(r["status"] == "not_sent" and r["why"] == "dry run" for r in rows)


def test_a_dry_run_bot_never_calls_its_factory(B):
    """SPEC 5.1 and 5.9: with dry_run=True the mirror is the recording one: no factory, no key, no request; rows are
    not_sent with why `dry run`; the message lists what it would send."""
    clk = SimClock(NY("2026-11-19 15:48:00"))
    fake = _fake(clk)
    probe = _mirror_on(B, fake, dry_run=True)
    _decide(B, T19, clk)
    assert probe.calls == 0 and fake.calls == []
    rows = _rows(B)
    assert len(rows) == 4 and all(r["status"] == "not_sent" and r["why"] == "dry run" for r in rows)
    buys, sells = _buys_sells(B)
    eq = B.result["opening_equity"]["D09"]
    sent = ", ".join(f"buy {_q(o, eq)} {o['ticker']}" for o in buys)
    body = _decide_body(B)
    assert ("Alpaca paper mirror (dry run, nothing sent; assuming a paper account with $100,000 of cash holding only "
            f"what the mirror bought): would send {sent}.") in body
    for o in sells:
        assert f"  not sent: sell {o['ticker']} ({PLAIN['WHY_NONE_HELD']})" in body


# ===================================================================================================== T39 and R5
def _guard(fake):
    return FactoryProbe(make=lambda: AlpacaPaper("AKLIVE123", FAKE_SECRET, transport=fake))


MODES = ["guard refused the key", "no keys", "account blocked", "market closed", "unreachable", "cutoff",
         "fund mirror on", "kill file after the orders"]


@pytest.mark.parametrize("mode", MODES)
def test_T39_a_session_whose_only_problem_is_the_mirror_stays_clean(mode, B, monkeypatch):
    """T39 and R5 (SPEC 5.1, 5.4, 5.8, 6.7): each mirror-only failure is a mirror warning (a guard refusal an ERROR
    mirror:guard), never sends, never writes the sessions table, and never touches the paper book: the day ends
    clean, parity ok, every paper order filled. A precondition that fails gives every order a not_sent row with the
    session-level reason."""
    m = mirror_mod()
    paper = paper_mod()
    clk = SimClock(NY("2026-11-19 15:49:45" if mode == "cutoff" else "2026-11-19 15:48:00"))
    fake = _fake(clk)
    probe = None
    reason = None
    if mode == "guard refused the key":
        probe = _guard(fake)
        reason = PLAIN["WHY_GUARD"]
    elif mode == "no keys":
        probe = FactoryProbe(make=lambda: None)
        reason = PLAIN["WHY_KEYS"]
    elif mode == "account blocked":
        fake.account["account_blocked"] = True
    elif mode == "market closed":
        fake.clock_override = {"is_open": False}
    elif mode == "unreachable":
        fake.fail = lambda method, path: ConnectionError("down (test)")
        reason = "the paper account could not be reached (paper broker unreachable: ConnectionError)"
    elif mode == "cutoff":
        reason = ("it was 15:49:45 New York time, past 15:49:30, the last moment this bot sends before Alpaca's 15:50 "
                  "cutoff")
    elif mode == "fund mirror on":
        monkeypatch.setattr(m, "fund_mirror_on", lambda root=None: True)
        reason = PLAIN["WHY_FUND"]
    else:
        real = paper.PaperBook.record_orders
        kill = B.root / "KILL"

        def then_kill(self, *args, **kwargs):
            out = real(self, *args, **kwargs)
            kill.write_text("")
            return out

        monkeypatch.setattr(paper.PaperBook, "record_orders", then_kill)
        reason = PLAIN["WHY_KILL"]
    _mirror_on(B, fake, probe=probe)
    _decide(B, T19, clk)
    if mode == "kill file after the orders":
        (B.root / "KILL").unlink()
    assert fake.posts() == []
    if mode in ("guard refused the key", "no keys", "cutoff", "fund mirror on", "kill file after the orders"):
        assert fake.calls == []
    rows = _rows(B)
    assert rows and all(r["status"] == "not_sent" for r in rows)
    if reason is not None:
        assert all(r["why"] == reason for r in rows), {r["why"] for r in rows}
    alerts = _mirror_alerts(B)
    if mode == "guard refused the key":
        assert [(a["cause"], a["severity"]) for a in alerts] == [("mirror:guard", "ERROR")]
        assert alerts[0]["title"] == f"Stock bot [PAPER]: Alpaca paper mirror refused its keys or address on {T19}"
        assert (". Nothing was sent. Only a paper key (PK...) and https://paper-api.alpaca.markets are ever used; "
                "check what ops/set-secret.sh stored.") in alerts[0]["body"]
        assert not any("AKLIVE123" in v for v in all_values(B.paper_db) + all_values(B.root / "state.db"))
        assert not any("AKLIVE123" in t + b for _, t, b in B.note.sent)
    else:
        assert alerts and all(a["severity"] == "WARNING" for a in alerts)
        assert len({a["cause"] for a in alerts}) == len(alerts)
    _rest(B, T19)
    _assert_clean_day(B)
    assert len(B.events()) == 1


def test_off_the_live_root_there_is_no_adapter_unless_one_is_given(B, monkeypatch):
    """SPEC 5.1 "Which adapter a bot uses": the default factory (adapter_from_env with the lab's .env) is used only
    when paths.root is the live root; a test folder without a factory has no adapter, so nothing is sent and no key is
    read (WHY_KEYS)."""
    m = mirror_mod()
    called = []
    monkeypatch.setattr(m, "adapter_from_env", lambda *a, **k: called.append(1) or pytest.fail("a key was read"))
    B.reopen(config=cfg(mirror=True))
    clk = SimClock(NY("2026-11-19 15:48:00"))
    _decide(B, T19, clk)
    assert not called
    rows = _rows(B)
    assert rows and all(r["status"] == "not_sent" and r["why"] == PLAIN["WHY_KEYS"] for r in rows)
    _rest(B, T19)
    _assert_clean_day(B)


def test_a_clock_from_another_day_never_sends(B):
    """SPEC 5.1 precondition 3: T must be the New York date of the bot's own clock."""
    clk = SimClock(NY("2026-11-18 15:48:00"))
    fake = _fake(clk)
    probe = _mirror_on(B, fake)
    _decide(B, T19, clk)
    assert fake.calls == [] and probe.calls == 0
    rows = _rows(B)
    assert rows and all(r["status"] == "not_sent" and r["why"] == PLAIN["WHY_NOT_TODAY"] for r in rows)


def test_orders_not_all_recorded_mean_no_mirror_and_no_mirror_alert(B, monkeypatch):
    """SPEC 4.3 and 5.4 step 1 (WHY_ORDERS): when a paper order is rejected the mirror sends nothing and its
    precondition is not ok, but only the paper:orders alert goes out."""
    paper = paper_mod()
    real = paper.pre_order_checks

    def patched(orders, **kwargs):
        out = real(orders, **kwargs)
        buys = [o for o in orders if side_of(o.side) == "buy"]
        out[buys[0].client_order_id]["tradable"] = False
        return out

    monkeypatch.setattr(paper, "pre_order_checks", patched)
    clk = SimClock(NY("2026-11-19 15:48:00"))
    fake = _fake(clk)
    probe = _mirror_on(B, fake)
    _decide(B, T19, clk)
    assert fake.calls == [] and probe.calls == 0
    assert _health(B)["preconditions"]["ok"] == 0
    assert _mirror_alerts(B) == []
    assert len(B.alerts(T19, "paper:orders")) == 1
    assert ("The orders could not all be recorded in the lab's paper simulator: nothing was sent anywhere, and the "
            "paper stage ends after today (see the alert).") in _decide_body(B)


def test_back_to_shadow_leaves_the_mirrors_shares_alone_and_says_so(B):
    """SPEC 3.5, 3.7, 6.6 and 11: after the mirror bought, back to shadow lists what the paper account still holds;
    from E on nothing is sent and nothing is sold."""
    clk = SimClock(NY("2026-11-19 15:48:00"))
    fake = _fake(clk, fill_all=True)
    _mirror_on(B, fake)
    _decide(B, T19, clk)
    buys, _ = _buys_sells(B)
    eq = B.result["opening_equity"]["D09"]
    _rest(B, T19)
    held = [f"{o['ticker']} {_q(o, eq)}" for o in buys]
    res = B.bot.back_to_shadow("stop the paper stage (test)", now=NY("2026-11-19 17:00"))
    assert res["effective_session"] == "2026-11-20"
    msg = [x for x in B.note.sent if x[1] == "Stock bot [SHADOW]: D09 is back in shadow from 2026-11-20"]
    assert len(msg) == 1
    body = msg[0][2]
    assert " The Alpaca paper account still holds what the mirror bought: " in body
    assert all(h in body for h in held)
    assert ". It stays there until the owner closes it in Alpaca's dashboard; the bot sends nothing more." in body
    status = sb.format_status(B.bot.status())
    assert f"The Alpaca paper account still holds what the mirror bought in paper stage {B.e}: " in status
    assert "The bot sends nothing more; the owner can close them in Alpaca's dashboard." in status
    n = len(fake.calls)
    clk.t = NY("2026-11-20 15:48:00")
    _decide(B, "2026-11-20", clk)
    _rest(B, "2026-11-20")
    assert len(fake.calls) == n and B.orders("2026-11-20") == []


def test_the_mirror_sells_only_what_it_bought_never_the_owners_and_never_short(tmp_path, research, costs):
    """SPEC 5.3, 5.5 and 5.6 over a whole holding period: a paper stage seeded on a flat book at 2026-11-05 with the
    mirror on, and a FakeAlpaca whose account follows its fills. The first buy of 11-05 fills 3 shares only; the owner
    holds 100 shares of the second buy's stock himself; the owner sells 2 shares of 11-06's first buy by hand; 11-06's
    second buy is refused (HTTP 403). When D09 sells them (11-19, 11-20) the mirror sells 3, exactly what it bought of
    the second (never the owner's 100), what is left of the third, and nothing of the fourth. Every session stays
    clean and parity holds."""
    seed = new("qlab.stockbot.bot", "seed_paper_stage")
    clk = SimClock(NY("2026-11-05 15:48:00"))
    fake = _fake(clk, fill_all=True)
    fake.apply_fills = True
    count: dict = {}
    keys: dict = {}

    def hook(body):
        sess = body["client_order_id"].split("-")[2]
        n = count.get((sess, body["side"]), 0)
        count[(sess, body["side"])] = n + 1
        keys[(sess, body["side"], n)] = (body["symbol"], int(body["qty"]))
        if body["side"] == "buy" and sess == "20261105" and n == 0:
            assert int(body["qty"]) > 3
            return {"status": "canceled", "filled_qty": 3, "price": 100.0}
        if body["side"] == "buy" and sess == "20261105" and n == 1:
            fake.positions[body["symbol"]] = fake.positions.get(body["symbol"], 0.0) + 100.0
            return None
        if body["side"] == "buy" and sess == "20261106" and n == 1:
            return 403
        if body["side"] == "sell" and sess == "20261120" and n == 0:
            return {"status": "canceled", "filled_qty": 0, "price": 100.0}
        return None

    fake.post_hook = hook
    probe = FactoryProbe(fake)
    root = tmp_path / "life"
    book = Book(root, bot_at(root, research, costs, config=cfg(mirror=True), mirror_adapter_factory=probe), research,
                costs)
    try:
        seed(book.bot, "2026-11-05", "replay")
        days = [day(s) for s in cal.sessions("2026-11-05", "2026-11-20")]
        posts_by_day = {}
        for T in days:
            clk.t = NY(f"{T} 15:48:00")
            before = len(fake.posts())
            _decide(book, T, clk)
            posts_by_day[T] = fake.posts()[before:]
            _rest(book, T)
            if T == "2026-11-06":
                third = keys[("20261106", "buy", 0)][0]
                fake.positions[third] -= 2.0                     # the owner sells two by hand
            assert book.check_detail(T)["paper"]["parity_ok"] is True, T
            assert book.bot.ledger.session_record(T)["clean"] is True, (T, book.bot.ledger.session_record(T))
        (t1, q1), (t2, q2) = keys[("20261105", "buy", 0)], keys[("20261105", "buy", 1)]
        (t3, q3), (t4, _q4) = keys[("20261106", "buy", 0)], keys[("20261106", "buy", 1)]
        sells_19 = {p["symbol"]: int(p["qty"]) for p in posts_by_day["2026-11-19"] if p["side"] == "sell"}
        sells_20 = {p["symbol"]: int(p["qty"]) for p in posts_by_day["2026-11-20"] if p["side"] == "sell"}
        assert sells_19 == {t1: 3, t2: q2}
        assert sells_20 == {t3: q3 - 2}
        assert fake.positions.get(t1, 0) == 0 and fake.positions[t2] == 100.0 and fake.positions[t3] == q3 - 2
        assert all(v >= 0 for v in fake.positions.values())
        rows_20 = {r["ticker"]: r for r in book.paper("SELECT * FROM mirror_orders WHERE session='2026-11-20' AND "
                                                      "side='sell'")}
        assert rows_20[t4]["status"] == "not_sent" and rows_20[t4]["why"] == PLAIN["WHY_NONE_HELD"]
        close_20 = [x for x in book.note.sent if x[1] == "Stock bot [PAPER]: the close, 2026-11-20"][0][2]
        assert f"  sell {t3}: not filled (canceled)" in close_20
        assert not fake.unexpected
    finally:
        book.close()
