"""Shared helpers for the blind tests of D09's paper stage (tests/test_d09_paper_spec_*.py).

Written from research/drafts/d09-paper/SPEC.md as committed at 648ca9e, and from the code and tests that existed
before the build (main 9b93c30): never from the build itself. Where these helpers or the tests that use them read
something the SPEC leaves open, the test's docstring says how it was read.

Safety, for every test module that imports from here (SPEC R4, section 9):
  - `network_tripwire` (autouse): socket connects and every requests entry point fail the test, and an attempt that
    the code under test swallows is still caught when the test ends;
  - `never_the_real_env` (autouse): reading the lab's real .env (through alpaca_paper._read_env_file or the Discord
    notifier's reader) fails the test; the Alpaca and Discord variables are removed from the environment;
  - FakeAlpaca is the only Alpaca there is: a transport that answers the paper endpoints from memory;
  - every bot works in a temporary folder; the live folder is never touched.

The names the build adds are imported when a test runs (`new`), so these modules collect before the build exists
and each test then fails with an ImportError naming what is missing.
"""
from __future__ import annotations

import dataclasses
import importlib
import importlib.util
import json
import math
import shutil
import socket
import sqlite3
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from qlab import cal
from qlab import config as lab_config
from qlab.execution import broker
from qlab.execution.alpaca_paper import PAPER_URL, AlpacaPaper
from qlab.stockbot import bot as sb
from qlab.stockbot import clock
from qlab.stockbot.config import load as _load_config
from qlab.stocks import panel as panel_mod

from .test_stockbot import FakeNotifier, _config, _run_days

REPO = Path(__file__).resolve().parents[1]
BASE = "9b93c30"                     # main, the commit the SPEC was cut from (SPEC header)
FAKE_KEY, FAKE_SECRET = "PKTEST1", "s3cr3t"          # SPEC section 9: fake keys only
WORDS = "Yes, promote it (test)"                     # SPEC section 9, fixture B
PROMOTED_AT = "2026-11-18 18:00"
D09_LABEL = "D09 is UNPROVEN (failed these tests in the final: beat its coin-flip twins (p 0.078); t of at least 3 (t 1.44))."
D09_TITLE = "D09 UNPROVEN (failed these tests in the final: beat its coin-flip twins (p 0.078); t of at least 3 (t 1.44))"
CHECKS = ("session", "paper_mode", "stage", "fresh", "not_suspended", "tradable", "capital", "window", "kill_switch")
CHECKS_FOR_ALL = ("session", "paper_mode", "stage", "capital", "window", "kill_switch")
FIVE = ("2026-11-19", "2026-11-20", "2026-11-23", "2026-11-24", "2026-11-25")


# ================================================================================================ the build's names
def new(module: str, *names: str):
    """A module the build adds, or names it adds to a module, imported when a test runs (SPEC section 8). A missing
    one raises ImportError naming it, so each test fails loudly until the build exists."""
    try:
        mod = importlib.import_module(module)
    except ImportError as exc:
        raise ImportError(f"{module} is not built yet (SPEC section 8): {exc}") from exc
    if not names:
        return mod
    out = []
    for name in names:
        if not hasattr(mod, name):
            raise ImportError(f"{module}.{name} is not built yet (SPEC section 8)")
        out.append(getattr(mod, name))
    return out[0] if len(out) == 1 else tuple(out)


def stage_mod():
    return new("qlab.stockbot.stage")


def paper_mod():
    return new("qlab.stockbot.paper")


def mirror_mod():
    return new("qlab.stockbot.mirror")


def NY(text) -> pd.Timestamp:
    """SPEC section 9: NY(text) = pd.Timestamp(text, tz="America/New_York")."""
    return pd.Timestamp(text, tz="America/New_York")


def day(x) -> str:
    return f"{pd.Timestamp(x):%Y-%m-%d}"


def cfg(mirror: bool = False):
    """SPEC section 9: the real config/stockbot.yaml (the D09 entry with its sealed fingerprint), with the mirror
    switch set by the test: on with dataclasses.replace(c, mirror_enabled=True, mirror_owner_words="yes (test)"), off
    otherwise, whatever the real file says (the owner switches it on there with his words, SPEC section 13). The
    loader is the one bound when this module was imported, so tests that monkeypatch qlab.stockbot.config.load can
    still call cfg()."""
    c = _load_config(REPO / "config" / "stockbot.yaml")
    return dataclasses.replace(c, mirror_enabled=bool(mirror), mirror_owner_words="yes (test)" if mirror else None)


# ================================================================================================ safety fixtures
class NetworkTripped(BaseException):
    """Raised by the tripwire. A BaseException, so an `except Exception` in the code under test cannot swallow it."""


@pytest.fixture(autouse=True)
def network_tripwire(monkeypatch):
    """SPEC section 9: socket.socket.connect and requests.Session.request fail the test on any call (plus the other
    ways out). Attempts are also recorded, and checked when the test ends."""
    import requests
    attempts = []

    def trip(what):
        def fail(*args, **kwargs):
            attempts.append(what)
            raise NetworkTripped(f"a test reached for the network through {what}")
        return fail

    monkeypatch.setattr(socket.socket, "connect", trip("socket.socket.connect"))
    monkeypatch.setattr(socket.socket, "connect_ex", trip("socket.socket.connect_ex"))
    monkeypatch.setattr(socket, "create_connection", trip("socket.create_connection"))
    monkeypatch.setattr(requests.Session, "request", trip("requests.Session.request"))
    for name in ("request", "get", "post", "put", "delete", "patch", "head"):
        monkeypatch.setattr(requests, name, trip(f"requests.{name}"))
    yield attempts
    assert not attempts, f"the test reached for the network: {attempts}"


@pytest.fixture(autouse=True)
def never_the_real_env(monkeypatch):
    """R4: no test reads the lab's .env, and no real key can come from the environment."""
    from qlab.execution import alpaca_paper
    from qlab.notify import discord
    for name in ("ALPACA_PAPER_KEY_ID", "ALPACA_PAPER_SECRET_KEY", "APCA_API_KEY_ID", "APCA_API_SECRET_KEY",
                 "DISCORD_WEBHOOK_URL"):
        monkeypatch.delenv(name, raising=False)
    forbidden = set()
    for p in (REPO / ".env", Path(lab_config.ROOT) / ".env", Path.home() / "coinflip-lab" / ".env"):
        forbidden.add(p)
        try:
            forbidden.add(p.resolve())
        except OSError:
            pass
    reads = []

    def guarded(real):
        def read(path):
            p = Path(path).expanduser()
            try:
                rp = p.resolve()
            except OSError:
                rp = p
            if p in forbidden or rp in forbidden:
                reads.append(str(p))
                raise AssertionError(f"a test tried to read the lab's real keys file {p}")
            return real(path)
        return read

    monkeypatch.setattr(alpaca_paper, "_read_env_file", guarded(alpaca_paper._read_env_file))
    monkeypatch.setattr(discord, "_read_env_file", guarded(discord._read_env_file))
    if importlib.util.find_spec("qlab.stockbot.mirror") is not None:      # a name bound at its import, if any
        mod = importlib.import_module("qlab.stockbot.mirror")
        if hasattr(mod, "_read_env_file"):
            monkeypatch.setattr(mod, "_read_env_file", guarded(mod._read_env_file))
    yield reads
    assert not reads, f"the lab's real .env was read: {reads}"


@pytest.fixture
def no_live_notifier(monkeypatch):
    """For the commands: the live notifier (Discord, which reads the real .env) is a recording one."""
    from qlab.notify import discord
    from qlab.stockbot import runner
    note = FakeNotifier()
    monkeypatch.setattr(runner, "live_notifier", lambda: note)

    class NoDiscord(FakeNotifier):
        def __init__(self, *a, **k):
            super().__init__()

    monkeypatch.setattr(discord, "Notifier", NoDiscord)
    return note


# ================================================================================================ the fake Alpaca
class Resp:
    def __init__(self, status: int, payload):
        self.status_code, self._payload = status, payload

    def json(self):
        return self._payload


class FakeAlpaca:
    """SPEC section 9's FakeAlpaca: a transport `(method, url, headers=None, json=None, params=None, timeout=None)`
    that records every call and answers from memory. Defaults: an open market whose clock is the test's clock, an
    ACTIVE account with $100,000 of cash and equity, no positions, POST answered {"id": "b-<n>", "status":
    "accepted"}, and the by-client-id lookup answered from `by_id` (or, with `fill_all`, filled in full at $100).

    `now` is a callable returning the test's current clock without advancing it. `fail` may be a callable
    (method, path) -> an exception to raise, an HTTP status to answer, or None. Every request outside the five
    endpoints of SPEC 5 (A7) is recorded in `unexpected`."""

    ALLOWED = {("GET", "/v2/clock"), ("GET", "/v2/account"), ("GET", "/v2/positions"), ("POST", "/v2/orders"),
               ("GET", "/v2/orders:by_client_order_id")}

    def __init__(self, now=None, *, fill_all: bool = False):
        self.now = now
        self.calls: list[dict] = []
        self.unexpected: list[tuple] = []
        self.clock_override: dict = {}
        self.account = {"status": "ACTIVE", "trading_blocked": False, "account_blocked": False, "cash": "100000",
                        "equity": "100000"}
        self.positions: dict[str, float] = {}
        self.by_id: dict[str, dict] = {}
        self.fail = None
        self.fill_all = fill_all
        self.fill_plan: dict[str, dict] = {}        # client id -> {"status", "filled_qty", "price"} at the close
        self.apply_fills = False                    # keep positions in step with what fills
        self.n = 0
        self.posted: dict[str, dict] = {}
        self.post_hook = None                       # body -> None (accept), an HTTP status, or a fill plan
        self.readings = None                        # () -> how many times the test's clock was read so far

    # ------------------------------------------------------------------ helpers for tests
    def paths(self) -> list[tuple[str, str]]:
        return [(c["method"], c["path"]) for c in self.calls]

    def posts(self) -> list[dict]:
        return [c["json"] for c in self.calls if c["method"] == "POST"]

    def _now(self) -> pd.Timestamp:
        return pd.Timestamp(self.now()) if self.now is not None else pd.Timestamp.now(tz="America/New_York")

    # ------------------------------------------------------------------ the transport
    def __call__(self, method, url, headers=None, json=None, params=None, timeout=None):
        path = url[len(PAPER_URL):] if url.startswith(PAPER_URL + "/") else url
        at = self._now()
        self.calls.append({"method": method, "url": url, "path": path, "json": json, "params": dict(params or {}),
                           "timeout": timeout, "at": at, "headers": dict(headers or {}),
                           "readings": self.readings() if self.readings is not None else None})
        if not url.startswith(PAPER_URL + "/"):
            self.unexpected.append((method, url))
            return Resp(404, {"message": "not the paper host"})
        if (method, path) not in self.ALLOWED:
            self.unexpected.append((method, path))
        if self.fail is not None:
            what = self.fail(method, path)
            if isinstance(what, BaseException):
                raise what
            if isinstance(what, int):
                return Resp(what, {"message": f"HTTP {what}"})
        if method == "GET" and path == "/v2/clock":
            T = at.tz_convert("America/New_York").normalize().tz_localize(None)
            close = cal.session_close(T) if cal.is_session(T) else at
            ans = {"timestamp": at.isoformat(), "is_open": True, "next_close": close.isoformat(),
                   "next_open": (cal.session_open(cal.next_session(T))).isoformat()}
            ans.update(self.clock_override)
            if callable(self.clock_override.get("timestamp")):
                ans["timestamp"] = self.clock_override["timestamp"](at)
            return Resp(200, ans)
        if method == "GET" and path == "/v2/account":
            return Resp(200, dict(self.account))
        if method == "GET" and path == "/v2/positions":
            return Resp(200, [{"symbol": t, "qty": f"{q:g}", "side": "long" if q >= 0 else "short"}
                              for t, q in sorted(self.positions.items()) if q != 0])
        if method == "POST" and path == "/v2/orders":
            body = dict(json or {})
            cid = body.get("client_order_id")
            plan = self.post_hook(body) if self.post_hook is not None else None
            if isinstance(plan, int):
                return Resp(plan, {"message": f"HTTP {plan}"})
            if plan is not None:
                self.fill_plan[cid] = plan
            self.n += 1
            self.posted[cid] = body
            if self.apply_fills:
                plan = self.fill_plan.get(cid, {"status": "filled", "filled_qty": float(body["qty"]),
                                                "price": 100.0})
                q = float(plan["filled_qty"])
                sym = body["symbol"]
                self.positions[sym] = self.positions.get(sym, 0.0) + (q if body["side"] == "buy" else -q)
                assert self.positions[sym] >= -1e-9, f"the mirror sold {sym} short: {self.positions[sym]}"
            return Resp(200, {"id": f"b-{self.n}", "status": "accepted", "client_order_id": cid,
                              "symbol": body.get("symbol"), "qty": body.get("qty"), "side": body.get("side")})
        if method == "GET" and path == "/v2/orders:by_client_order_id":
            cid = (params or {}).get("client_order_id")
            if cid in self.by_id:
                return Resp(200, {"client_order_id": cid, **self.by_id[cid]})
            if cid in self.posted and (self.fill_all or cid in self.fill_plan):
                body = self.posted[cid]
                plan = self.fill_plan.get(cid, {"status": "filled", "filled_qty": float(body["qty"]),
                                                "price": 100.0})
                return Resp(200, {"client_order_id": cid, "status": plan["status"], "qty": body["qty"],
                                  "filled_qty": f"{float(plan['filled_qty']):g}",
                                  "filled_avg_price": None if not float(plan["filled_qty"]) else
                                  f"{float(plan['price']):.2f}", "symbol": body["symbol"], "side": body["side"]})
            return Resp(404, {"message": "order not found"})
        return Resp(404, {"message": "unknown endpoint"})


class SimClock:
    """The bot's live clock in a test: each reading returns the current time and then moves it on by `step`.
    `peek` is the last reading (what FakeAlpaca's clock answers), without advancing."""

    def __init__(self, start, step=None):
        self.t = pd.Timestamp(start)
        self.step = pd.Timedelta(step) if step is not None else None
        self.last = self.t
        self.count = 0

    def __call__(self):
        v = self.t
        self.last, self.count = v, self.count + 1
        if self.step is not None:
            self.t = self.t + self.step
        return v

    def peek(self):
        return self.last


class FactoryProbe:
    """The mirror's adapter factory, counting its calls: SPEC 9's `lambda: AlpacaPaper("PKTEST1", "s3cr3t",
    transport=fake)`, or whatever `make` builds."""

    def __init__(self, fake: FakeAlpaca | None = None, make=None):
        self.fake = fake
        self.calls = 0
        self.make = make or (lambda: AlpacaPaper(FAKE_KEY, FAKE_SECRET, transport=self.fake))

    def __call__(self):
        self.calls += 1
        return self.make()


# ================================================================================================ bots and ledgers
def bot_at(root, research, costs, *, config=None, notifier=None, provider=None, **kw):
    """A bot as SPEC section 9's fixture B builds it: BotPaths(root, kill_file=root/"KILL"), a recording notifier,
    the replay provider on the research panel."""
    root = Path(root)
    new("qlab.stockbot.stage")                 # the build's stage module: an ImportError until it exists
    paths = sb.BotPaths(root, kill_file=root / "KILL")
    return sb.StockBot(config if config is not None else cfg(), paths,
                       notifier if notifier is not None else FakeNotifier(),
                       provider if provider is not None else sb.ReplayProvider(research), costs=costs, **kw)


def copy_ledger(ten_days, root) -> Path:
    """A copy of ten_days's state.db in `root` (SPEC section 9: B and A start from one)."""
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    shutil.copy(Path(ten_days) / "state.db", root / "state.db")
    return root


class Book:
    """One bot folder (A or B of SPEC section 9) and the bot open on it."""

    def __init__(self, root: Path, bot, research, costs, result=None):
        self.root, self.bot, self.research, self.costs, self.result = Path(root), bot, research, costs, result

    @property
    def e(self) -> int:
        return int(self.result["epoch"])

    @property
    def note(self):
        return self.bot.notifier

    @property
    def paper_db(self) -> Path:
        return self.root / "paper.db"

    def reopen(self, **kw):
        """Close the bot and open a new one on the same folder (e.g. with the mirror switched on)."""
        notifier = kw.pop("notifier", None)
        self.bot.close()
        self.bot = bot_at(self.root, self.research, self.costs, notifier=notifier or FakeNotifier(), **kw)
        return self.bot

    def close(self):
        self.bot.close()

    # ------------------------------------------------------------------ reading the files
    def paper(self, sql: str, args=()) -> list[dict]:
        return query(self.paper_db, sql, args)

    def state(self, sql: str, args=()) -> list[dict]:
        return query(self.root / "state.db", sql, args)

    def orders(self, session=None) -> list[dict]:
        if session is None:
            return self.paper("SELECT * FROM orders ORDER BY client_order_id")
        return self.paper("SELECT * FROM orders WHERE session=? ORDER BY client_order_id", (day(session),))

    def events(self) -> list[dict]:
        return self.state("SELECT * FROM stage_events ORDER BY id")

    def alerts(self, session=None, cause=None) -> list[dict]:
        rows = self.state("SELECT * FROM alerts ORDER BY rowid")
        return [a for a in rows if (session is None or a["session"] == day(session))
                and (cause is None or a["cause"] == cause)]

    def decide_detail(self, session) -> dict:
        p = self.bot.ledger.phase(session, "DECIDE")
        return json.loads(p["detail"] or "{}") if p else {}

    def check_detail(self, session) -> dict:
        p = self.bot.ledger.phase(session, "CHECK")
        return json.loads(p["detail"] or "{}") if p else {}


def query(path, sql: str, args=()) -> list[dict]:
    con = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True, timeout=30)
    con.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in con.execute(sql, args).fetchall()]
    finally:
        con.close()


def write(path, sql: str, args=()) -> int:
    con = sqlite3.connect(str(path), timeout=30)
    try:
        cur = con.execute(sql, args)
        con.commit()
        return cur.rowcount
    finally:
        con.close()


def promote(root, ten_days, research, costs, *, config=None, words=WORDS, at=PROMOTED_AT, **kw) -> Book:
    """SPEC section 9's B: a copy of ten_days promoted at 2026-11-18 18:00 New York (effective 2026-11-19)."""
    copy_ledger(ten_days, root)
    bot = bot_at(root, research, costs, config=config, **kw)
    try:
        res = bot.promote_to_paper(words, now=NY(at))
    except BaseException:
        bot.close()
        raise
    return Book(root, bot, research, costs, res)


def shadow(root, ten_days, research, costs, *, config=None, **kw) -> Book:
    """SPEC section 9's A: the same copy, never promoted."""
    copy_ledger(ten_days, root)
    return Book(root, bot_at(root, research, costs, config=config, **kw), research, costs)


def run_phase(bot, T, phase, minutes: int = 1):
    """One phase of session T at its time + `minutes` (as _run_days runs it)."""
    return bot.run_phase(T, phase, clock.times(pd.Timestamp(T))[phase] + pd.Timedelta(minutes=minutes))


def run_day(bot, T, decide_at: str | None = None, phases=clock.PHASES):
    """A session, each phase at its time + 1 minute; with `decide_at` ("HH:MM:SS"), DECIDE runs with the bot's live
    clock fixed at that New York time on T (SPEC section 9: set bot.live_clock before a mirror DECIDE)."""
    out = {}
    for phase in phases:
        if phase == "DECIDE" and decide_at is not None:
            moment = NY(f"{day(T)} {decide_at}")
            bot.live_clock = lambda m=moment: m
            try:
                out[phase] = bot.run_phase(T, phase, moment)
            finally:
                bot.live_clock = None
        else:
            out[phase] = run_phase(bot, T, phase)
    return out


def table_rows(path, table: str, where: str = "", args=()) -> list[dict]:
    return query(path, f"SELECT * FROM {table} {where}", args)


def all_values(path) -> list[str]:
    """Every value in every table of an SQLite file, as text (for the key check of R4)."""
    out = []
    con = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True, timeout=30)
    try:
        for (name,) in con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
            for row in con.execute(f"SELECT * FROM \"{name}\"").fetchall():
                out += [str(v) for v in row]
    finally:
        con.close()
    return out


def state_tables(root, tables=("targets", "decisions", "fills", "positions", "marks", "sessions", "costs")) -> dict:
    """Ledger.dump() of the given state.db tables (SPEC T9)."""
    from qlab.stockbot.ledger import Ledger
    led = Ledger(Path(root) / "state.db", readonly=True)
    try:
        d = led.dump()
    finally:
        led.close()
    return {t: d[t] for t in tables}


def session_rows(root, session, tables=("targets", "decisions", "fills", "marks")) -> dict:
    """One session's rows of the given state.db tables (SPEC T6, T16, T34: equal to A's)."""
    out = {}
    for t in tables:
        rows = query(Path(root) / "state.db", f"SELECT * FROM {t} WHERE session=?", (day(session),))
        out[t] = sorted(rows, key=lambda r: json.dumps(r, sort_keys=True, default=str))
    return out


def rule_fills(book: Book, session, phases=("CLOSE_BOOK", "OPEN_BOOK")) -> list[dict]:
    return [f for f in book.bot.ledger.fills(session) if f["rule"] == "D09" and f["book"] == "rule"
            and f["phase"] in phases]


def ref_price(panel, T, key) -> float:
    """SPEC 4.3: the decision panel's last finite 30-minute bar close for the key on day d, over bars 0 ..
    decision_bars - 1 (they end by 15:30); NaN when there is none."""
    d = int(panel.days.get_loc(pd.Timestamp(T)))
    nb = int(panel_mod.decision_bars(panel.n_bars[d:d + 1], panel.bar_minutes)[0])
    j = list(panel.keys).index(key)
    c = panel.c[d, :nb, j]
    c = c[np.isfinite(c)]
    return float(c[-1]) if len(c) else float("nan")


def money(x: float) -> str:
    return f"${x:,.2f}"


def finite(x) -> bool:
    try:
        return x is not None and math.isfinite(float(x))
    except (TypeError, ValueError):
        return False


def seconds(x) -> float:
    """A duration constant as seconds, whether it is a timedelta or a number of seconds."""
    if hasattr(x, "total_seconds"):
        return float(x.total_seconds())
    return float(x)


def side_of(x) -> str:
    return str(getattr(x, "value", x))


@dataclasses.dataclass
class SpecOrder(broker.Order):
    """An order as the paper book makes it (SPEC 4.3): broker.Order plus the paper columns `ticker` and
    `traded_weight` (and `key`, the lab's key, which is `symbol`). It also reads like a row (o["ticker"]), since the
    SPEC does not say whether the mirror's `orders` are objects or rows."""
    ticker: str = ""
    traded_weight: float = 0.0

    @property
    def key(self) -> str:
        return self.symbol

    def __getitem__(self, name):
        v = getattr(self, name)
        return v.value if hasattr(v, "value") else v

    def get(self, name, default=None):
        try:
            return self[name]
        except AttributeError:
            return default

    def keys(self):
        return [f.name for f in dataclasses.fields(self)] + ["key"]


def spec_order(key, side, *, session="2026-11-19", ticker=None, weight=0.05, ref=100.0, reason="test",
               state=broker.OrderState.ACCEPTED) -> SpecOrder:
    """A buy (`weight` = its target) or a sell (`weight` = the weight it held) as SPEC 4.3 builds them."""
    buy = side == "buy"
    return SpecOrder(client_order_id=broker.client_order_id("D09", session, "DECIDE", key), bot_id="D09",
                     session=session, phase="DECIDE", symbol=key, side=broker.Side.BUY if buy else broker.Side.SELL,
                     qty=(weight * 10000.0 / ref) if finite(ref) and ref > 0 else float("nan"), tif=broker.TIF.CLS,
                     ref_price=ref, strategy_weight=weight if buy else 0.0, target_weight=weight if buy else 0.0,
                     sell_all=not buy, state=state, reason=reason, ticker=ticker or key, traded_weight=weight)


def ns(**kw) -> SimpleNamespace:
    """A command namespace: the old attributes (F10) plus whatever a test adds."""
    base = {"action": None, "arg": None, "dry_run": False, "owner_yes": False}
    base.update(kw)
    return SimpleNamespace(**base)


# ================================================================================================ the five-day run
_SHARED: dict = {}


def five_days(tmp_path_factory, ten_days, research, costs) -> dict:
    """T9's run, built once per test process and shared read-only: A (shadow) and B (promoted at 2026-11-18 18:00)
    over 2026-11-19, 11-20, 11-23, 11-24 and 11-25. Returns their folders and what their notifiers received. A test
    that runs anything more copies the folders first (copy_book)."""
    if "five" in _SHARED:
        return _SHARED["five"]
    base = tmp_path_factory.mktemp("d09-paper-five-days")
    a = shadow(base / "A", ten_days, research, costs)
    try:
        b = promote(base / "B", ten_days, research, costs)
    except BaseException:
        a.close()
        raise
    try:
        for T in FIVE:
            _run_days(a.bot, [T])
            _run_days(b.bot, [T])
        out = {"A": base / "A", "B": base / "B", "e": b.e, "A_sent": list(a.note.sent), "B_sent": list(b.note.sent)}
    finally:
        a.close()
        b.close()
    _SHARED["five"] = out
    return out


def copy_book(src: Path, dst: Path) -> Path:
    dst.mkdir(parents=True, exist_ok=True)
    for name in ("state.db", "paper.db"):
        if (Path(src) / name).exists():
            shutil.copy(Path(src) / name, dst / name)
    return dst


def stage_row(**over) -> dict:
    """A stage_events row with every field set, as the bot writes them (SPEC 3.2), for hand-made records."""
    row = {"at": "2026-11-18T23:00:00+00:00", "to_stage": "paper", "effective_session": "2026-11-19",
           "cause": "owner", "owner_yes": 1, "owner_words": "forged (test)", "clean_in_a_row": 10, "clean": 10,
           "sessions": 10, "last_booked_session": "2026-11-18", "detail": json.dumps({}, sort_keys=True)}
    row.update(over)
    return row


def stage_sha(prev_sha: str, rid: int, row: dict) -> str:
    """SPEC 3.2's formula, computed here independently of the build."""
    import hashlib
    text = json.dumps([prev_sha, rid, row["at"], row["to_stage"], row["effective_session"], row["cause"],
                       row["owner_yes"], row["owner_words"], row["clean_in_a_row"], row["clean"], row["sessions"],
                       row["last_booked_session"], row["detail"]], separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def insert_stage_row(con, row: dict, *, chain: bool = True, head: bool = True, sha: str | None = None,
                     prev_sha: str | None = None) -> int:
    """Hand-insert a stage event (a hand edit). With `chain`, prev_sha and sha follow SPEC 3.2's formula, and with
    `head` the flag stage_head is set to it: a forgery the hash chain alone cannot tell apart."""
    last = con.execute("SELECT id, sha FROM stage_events ORDER BY id DESC LIMIT 1").fetchone()
    prev = (last[1] if last else "") if prev_sha is None else prev_sha
    cols = ["at", "to_stage", "effective_session", "cause", "owner_yes", "owner_words", "clean_in_a_row", "clean",
            "sessions", "last_booked_session", "detail"]
    cur = con.execute(f"INSERT INTO stage_events ({', '.join(cols)}, prev_sha, sha) VALUES "
                      f"({', '.join('?' for _ in cols)}, ?, '')", [row[c] for c in cols] + [prev])
    rid = int(cur.lastrowid)
    value = stage_sha(prev, rid, row) if (chain and sha is None) else (sha if sha is not None else "")
    con.execute("UPDATE stage_events SET sha=? WHERE id=?", (value, rid))
    if head:
        con.execute("INSERT OR REPLACE INTO flags VALUES (?, ?)", ("stage_head", json.dumps({"id": rid, "sha": value})))
    con.commit()
    return rid
