"""D09's optional Alpaca paper mirror (research/drafts/d09-paper/SPEC.md, section 5). PAPER ONLY. Off by default.

In stage paper, with `alpaca_paper_mirror: {enabled: true}` in config/stockbot.yaml, the paper orders of a decision are
copied to Alpaca's paper account as whole-share closing-auction (cls) market orders at a fixed SCALE times the book.
Everything goes through qlab.execution.alpaca_paper.AlpacaPaper and its guards, unchanged: the base URL must be
exactly https://paper-api.alpaca.markets, the key id must start PK, and every call's URL is checked again. This
module imports no network library of its own and never calls AlpacaPaper.mirror_targets or cancel.

What it never does:
- send at or after last_send_moment(T), 15:49:30 on a full day (30 seconds before Alpaca's 15:50 cutoff), or on an
  early-close day (Alpaca does not document that day's cutoff);
- send an order twice: the id is fixed by the rule, the session and the key, a row is written (status `sending`)
  before the call, and an id with a row is never sent again;
- sell what it did not buy, go short, or borrow: a sale never exceeds its own filled shares or what the account holds,
  and a buy must fit in the account's cash with a 5% allowance;
- touch the paper book or the clean-session count: every mirror problem is a warning, recorded as mirror health.

Dry runs and replays use RecordingMirror, which plans the same way and sends nothing.
"""
from __future__ import annotations

import logging
import math
import os
import re
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from .. import cal
from .. import config as lab_config
from ..execution import alpaca_paper
from ..execution.alpaca_paper import PAPER_URL, AlpacaPaper, AlpacaPaperError, MirrorOrder

SCALE = 5                                         # fixed before any mirror result; a change needs the owner's yes
EQUITY_FLOOR_FACTOR = 1.2                         # no buy below 1.2 x SCALE x the book's capital ($60,000)
ALPACA_CLS_CUTOFF = pd.Timedelta(minutes=10)      # Alpaca rejects cls orders after 15:50 (10 minutes before the close)
SEND_MARGIN = pd.Timedelta(seconds=30)            # the last send starts by 15:49:30
REQUEST_TIMEOUT = 5.0                             # seconds, for the connect and for each read
CLOCK_SKEW_LIMIT = pd.Timedelta(seconds=5)        # this Mac's clock against Alpaca's
BUY_ALLOWANCE = 0.05                              # the auction may move: a buy must fit in cash with 5% to spare
ID_PATTERN = r"^[A-Za-z0-9._-]{1,48}$"            # our own margin inside Alpaca's documented 128 characters
FINAL_STATUSES = ("filled", "canceled", "expired", "rejected")
ACCOUNT_STATUS_OK = "ACTIVE"
DRY_RUN_CASH = 100_000.0                          # a dry run assumes a fresh paper account with this much cash
NY = "America/New_York"
_ID = re.compile(ID_PATTERN)
_HTTP = re.compile(r"HTTP (\d{3})")
READ_STATUSES = ("filled", "partially_filled", "canceled", "expired")   # rows whose fills have been read
OWN_FINAL = ("not_sent", "not_received")          # never reached Alpaca: nothing to confirm
log = logging.getLogger("qlab.stockbot")


def _money(x: float) -> str:
    return f"${x:,.2f}"


def _line(text: str, *args) -> None:
    """One line per mirror step in the stock bot's log (a run's output goes to var/logs/stockbot.log). Never a key."""
    line = text % args if args else text
    log.info(line)
    print(f"{pd.Timestamp.now(tz=NY):%Y-%m-%d %H:%M:%S} {line}", flush=True)


def why_small_account(capital: float) -> str:
    return (f"the paper account's equity is under {_money(EQUITY_FLOOR_FACTOR * SCALE * float(capital))}, the least "
            "this size needs")


# the reasons an order is not sent (Appendix B); the ones with {...} are filled in
WHY_SMALL = "less than one whole share at this size"
WHY_NONE_HELD = "the mirror holds none of it: it sells only what it bought"
WHY_ACCOUNT_NONE = "the paper account holds none of it"
WHY_UNCONFIRMED = "the mirror could not confirm what it holds"
WHY_NO_PRICE = "no 15:30 price to size it"
WHY_CASH = "not enough cash in the paper account (the mirror never borrows)"
WHY_SMALL_ACCOUNT = why_small_account(10_000.0)   # D09's $10,000 book: $60,000.00
WHY_ID = "its order id would not fit Alpaca's documented limits"
WHY_CUTOFF = ("it was {t:%H:%M:%S} New York time, past {last:%H:%M:%S}, the last moment this bot sends before "
              "Alpaca's {cutoff:%H:%M} cutoff")
WHY_REFUSED = "Alpaca refused it (HTTP {code})"
WHY_UNREACHABLE = "no answer from Alpaca ({error})"
WHY_ALREADY = "already sent"
WHY_EARLY = "an early-close day: Alpaca does not document its closing-auction cutoff for these days"
WHY_KEYS = "no Alpaca paper keys are stored"
WHY_GUARD = "the paper-account guard refused the keys or the address"
WHY_FUND = ("the fund bots' Alpaca mirror is switched on in config/system.yaml (it treats the whole paper account as "
            "its own)")
WHY_KILL = "the kill switch is on"
WHY_NOT_TODAY = "the decision is not today's"
WHY_ORDERS = "the lab's own paper orders were not all recorded"
WHY_CLOCK_SKEW = "the paper account's clock is {s:.1f} s away from this Mac's"
WHY_CLOCK_CLOSED = "the paper account's clock says the market is closed"
WHY_CLOCK_CLOSE = "the paper account's clock says today's close is {t:%H:%M}, not {c:%H:%M}"
WHY_ACCOUNT = "the paper account cannot trade now (status {status}{blocked})"
WHY_ACCOUNT_UNREACHABLE = "the paper account could not be reached ({error})"
WHY_DRY_RUN = "dry run"
UNSENT_OK = (WHY_SMALL, WHY_NONE_HELD, WHY_ACCOUNT_NONE, WHY_ALREADY)   # not a warning when unsent for these


@dataclass
class Intent:
    sim_order_id: str
    client_order_id: str
    key: str
    ticker: str
    side: str
    qty: int
    exact_qty: float | None
    ref_price: float | None
    send: bool
    why: str


# ====================================================================================================== small helpers
def _day(session) -> str:
    return f"{pd.Timestamp(session):%Y-%m-%d}"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _get(obj, name: str, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _side(x) -> str:
    return str(getattr(x, "value", x))


def _num(x) -> float | None:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def _ny(ts) -> pd.Timestamp:
    t = pd.Timestamp(ts)
    return t.tz_localize(NY) if t.tzinfo is None else t.tz_convert(NY)


def mirror_id(rule_id: str, session, key: str) -> str:
    """The mirror order's client_order_id: qlab-D09-20261214-DECIDE-SNDK. Deterministic, so a rerun can never create
    a second order."""
    return f"qlab-{rule_id}-{pd.Timestamp(session):%Y%m%d}-DECIDE-{key}"


def valid_id(client_order_id: str) -> bool:
    return bool(_ID.fullmatch(str(client_order_id)))


def last_send_moment(session) -> pd.Timestamp | None:
    """The last moment a mirror order may start on `session`: the close less Alpaca's cutoff and the margin (15:49:30
    on a full day). None on an early-close day: nothing is sent."""
    if cal.is_early_close(session):
        return None
    return cal.session_close(session) - ALPACA_CLS_CUTOFF - SEND_MARGIN


def fund_mirror_on(root=None) -> bool:
    """Whether the fund side's mirror (execution.alpaca_paper.enabled in config/system.yaml) is on. A file that
    cannot be read counts as on."""
    try:
        import yaml
        path = Path(root or lab_config.ROOT) / "config" / "system.yaml"
        cfg = yaml.safe_load(path.read_text())
        mirror_cfg = (cfg.get("execution") or {}).get("alpaca_paper") or {}
        return bool(mirror_cfg.get("enabled", False))
    except Exception:  # noqa: BLE001 - unreadable: assume on (the mirror then sends nothing)
        return True


def adapter_from_env(env=None, env_file=None, transport=None) -> AlpacaPaper | None:
    """The paper adapter from ALPACA_PAPER_KEY_ID and ALPACA_PAPER_SECRET_KEY: the environment (or `env`), then
    missing names from `env_file`. None without both keys, and None under pytest without a transport (a second fence
    against the network in tests). AlpacaPaper itself refuses a key that does not start PK."""
    values = dict(os.environ if env is None else env)
    if env_file is not None:
        for k, v in alpaca_paper._read_env_file(env_file).items():
            values.setdefault(k, v)
    key_id, secret = values.get(alpaca_paper.KEY_ENV, ""), values.get(alpaca_paper.SECRET_ENV, "")
    if not key_id or not secret:
        return None
    if transport is None and ("PYTEST_CURRENT_TEST" in os.environ or "PYTEST_CURRENT_TEST" in values):
        return None
    return AlpacaPaper(key_id, secret, base_url=PAPER_URL, transport=transport, timeout=REQUEST_TIMEOUT)


def slippage_bps(side: str, price: float, official: float) -> float:
    """The fill against the official close in basis points; positive is worse for the book."""
    if _side(side) == "buy":
        return (float(price) / float(official) - 1.0) * 1e4
    return (1.0 - float(price) / float(official)) * 1e4


# ====================================================================================================== the plan
def plan(orders, *, equity_prev: float, own: dict, unconfirmed, account_positions: dict, account_cash: float,
         account_equity: float, capital: float, split_factor: dict) -> list[Intent]:
    """What to send for one decision's paper orders (pure: no network). Sells first, then buys, each by key; each
    intent takes the first reason that applies (Appendix B), or is sent."""
    unconfirmed = set(unconfirmed or ())
    own = own or {}
    account_positions = account_positions or {}
    split_factor = split_factor or {}
    sells, buys = [], []
    for o in orders:
        (buys if _side(_get(o, "side")) == "buy" else sells).append(o)
    sells.sort(key=lambda o: str(_get(o, "symbol")))
    buys.sort(key=lambda o: str(_get(o, "symbol")))
    out = []

    def intent(o, qty, exact, send, why):
        key = str(_get(o, "symbol"))
        ref = _num(_get(o, "ref_price"))
        return Intent(str(_get(o, "client_order_id")), mirror_id(_get(o, "bot_id"), _get(o, "session"), key), key,
                      str(_get(o, "ticker") or key), _side(_get(o, "side")), int(qty), exact, ref, bool(send),
                      "" if send else why)

    for o in sells:
        key = str(_get(o, "symbol"))
        ticker = str(_get(o, "ticker") or key)
        held = float(_num(own.get(key)) or 0.0)
        acct = _num(account_positions.get(ticker, account_positions.get(key))) or 0.0
        factor = _num(split_factor.get(key)) or 1.0
        cid = mirror_id(_get(o, "bot_id"), _get(o, "session"), key)
        if key in unconfirmed:
            out.append(intent(o, 0, None, False, WHY_UNCONFIRMED))
        elif held <= 0:
            out.append(intent(o, 0, None, False, WHY_NONE_HELD))
        elif acct < 1:
            out.append(intent(o, 0, None, False, WHY_ACCOUNT_NONE))
        elif not valid_id(cid):
            out.append(intent(o, 0, None, False, WHY_ID))
        else:
            exact = held * factor
            qty = min(math.floor(exact + 1e-9), math.floor(max(acct, 0.0)))
            out.append(intent(o, qty, exact, True, "") if qty >= 1 else intent(o, 0, exact, False, WHY_NONE_HELD))
    floor = EQUITY_FLOOR_FACTOR * SCALE * float(capital)
    spent = 0.0
    for o in buys:
        key = str(_get(o, "symbol"))
        ref = _num(_get(o, "ref_price"))
        weight = _num(_get(o, "traded_weight"))
        if weight is None:
            weight = _num(_get(o, "target_weight")) or 0.0
        cid = mirror_id(_get(o, "bot_id"), _get(o, "session"), key)
        if ref is None or ref <= 0:
            out.append(intent(o, 0, None, False, WHY_NO_PRICE))
            continue
        exact = SCALE * weight * float(equity_prev) / ref
        qty = math.floor(exact + 1e-9)
        if (_num(account_equity) or 0.0) < floor:
            out.append(intent(o, 0, exact, False, why_small_account(capital)))
        elif qty < 1:
            out.append(intent(o, 0, exact, False, WHY_SMALL))
        elif spent + qty * ref * (1.0 + BUY_ALLOWANCE) > (_num(account_cash) or 0.0):
            out.append(intent(o, 0, exact, False, WHY_CASH))
        elif not valid_id(cid):
            out.append(intent(o, 0, exact, False, WHY_ID))
        else:
            spent += qty * ref * (1.0 + BUY_ALLOWANCE)
            out.append(intent(o, qty, exact, True, ""))
    return out


# ====================================================================================================== the mirror
class _CutOff(Exception):
    def __init__(self, why: str):
        super().__init__(why)
        self.why = why


class Mirror:
    """The live mirror. `factory` is a function with no arguments that returns an AlpacaPaper, or None when no keys
    are stored; it is called only when an order may be sent or a fill read. `alert(session, cause, severity, what,
    body)` is the bot's alert."""
    dry_run = False

    def __init__(self, book_path, cfg, factory=None, *, kill_file=None, alert=None, root=None):
        self.path = Path(book_path)
        self.cfg = cfg
        self.factory = factory
        self.kill_file = Path(kill_file) if kill_file is not None else None
        self.alert = alert
        self.root = root
        self.last_intents: list[Intent] = []

    # ------------------------------------------------------------------ the file
    @contextmanager
    def _book(self, readonly: bool = False):
        from .paper import PaperBook
        book = PaperBook(self.path, readonly=readonly)
        try:
            yield book
        finally:
            book.close()

    @staticmethod
    def rows(book, session=None, epoch=None) -> list[dict]:
        q, args = "SELECT * FROM mirror_orders WHERE 1=1", []
        if session is not None:
            q += " AND session=?"
            args.append(_day(session))
        if epoch is not None:
            q += " AND epoch=?"
            args.append(int(epoch))
        return [dict(r) for r in book.con.execute(q + " ORDER BY session, side DESC, symbol", args).fetchall()]

    @staticmethod
    def _exists(book, client_order_id: str) -> bool:
        return book.con.execute("SELECT 1 FROM mirror_orders WHERE client_order_id=?",
                                (client_order_id,)).fetchone() is not None

    @staticmethod
    def _insert(book, *, client_order_id, sim_order_id, epoch, bot_id, session, symbol, ticker, side, qty, exact_qty,
                ref_price, status, why) -> bool:
        """One row, never a second for the same id. Returns whether it was written."""
        with book.tx() as con:
            cur = con.execute("INSERT OR IGNORE INTO mirror_orders (client_order_id, sim_order_id, epoch, bot_id, "
                              "session, symbol, ticker, side, qty, exact_qty, ref_price, status, why, updated_at) "
                              "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                              (client_order_id, sim_order_id, int(epoch), bot_id, _day(session), symbol, ticker, side,
                               int(qty), _num(exact_qty), _num(ref_price), status, why, _utc_now()))
            return cur.rowcount > 0

    @staticmethod
    def _update(book, client_order_id: str, **values) -> None:
        values["updated_at"] = _utc_now()
        cols = ", ".join(f"{k}=?" for k in values)
        with book.tx() as con:
            con.execute(f"UPDATE mirror_orders SET {cols} WHERE client_order_id=?", (*values.values(), client_order_id))

    def _health(self, book, session, check: str, ok: bool, detail: str, *, alert: bool = True,
                severity: str = "WARNING", cause: str | None = None) -> None:
        """Record one health check (a check that was not ok earlier in the session stays not ok) and, when it is not
        ok, one warning per cause and session."""
        day = _day(session)
        with book.tx() as con:
            old = con.execute("SELECT ok FROM mirror_health WHERE session=? AND check_name=?", (day, check)).fetchone()
            if old is not None and not old["ok"] and ok:
                pass                                   # keep the earlier problem
            else:
                con.execute("INSERT OR REPLACE INTO mirror_health VALUES (?, ?, ?, ?, ?)",
                            (day, check, int(bool(ok)), str(detail), _utc_now()))
        if not ok and alert and self.alert is not None:
            if cause == "mirror:guard":
                self.alert(session, "mirror:guard", "ERROR", f"Alpaca paper mirror refused its keys or address on {day}",
                           f"{detail}. Nothing was sent. Only a paper key (PK...) and {PAPER_URL} are ever used; "
                           "check what ops/set-secret.sh stored.")
            else:
                self.alert(session, cause or f"mirror:{check}", severity, f"Alpaca paper mirror: {check} on {day}",
                           f"{detail}. The lab's own paper book is not affected; the session still counts as clean if "
                           "nothing else went wrong.")

    # ------------------------------------------------------------------ what the mirror holds
    def own_holdings(self, book, epoch, bot_id: str | None = None) -> dict:
        """key -> the shares the mirror bought in this paper stage and still holds by its own records (only rows
        whose fills were read count)."""
        out: dict = {}
        for r in self.rows(book, epoch=epoch):
            if bot_id is not None and r["bot_id"] != bot_id:
                continue
            if r["status"] not in READ_STATUSES or not r["filled_qty"]:
                continue
            q = float(r["filled_qty"])
            out[r["symbol"]] = out.get(r["symbol"], 0.0) + (q if r["side"] == "buy" else -q)
        return {k: v for k, v in out.items() if abs(v) > 1e-9}

    def unconfirmed(self, book, epoch, bot_id: str | None = None) -> set:
        """Keys with a row that may still change what the mirror holds: sending, unknown, or an Alpaca status that is
        not final."""
        out = set()
        for r in self.rows(book, epoch=epoch):
            if bot_id is not None and r["bot_id"] != bot_id:
                continue
            if r["status"] in OWN_FINAL or r["status"] in FINAL_STATUSES:
                continue
            out.add(r["symbol"])
        return out

    def first_buys(self, epoch, bot_id: str | None = None) -> dict:
        """key -> the session of the mirror's first filled buy of it in this paper stage (for split adjustment)."""
        if not self.path.exists():
            return {}
        with self._book(readonly=True) as book:
            out: dict = {}
            for r in self.rows(book, epoch=epoch):
                if r["side"] == "buy" and r["filled_qty"] and (bot_id is None or r["bot_id"] == bot_id):
                    out.setdefault(r["symbol"], r["session"])
            return out

    def holdings(self, epoch) -> dict:
        """ticker -> shares the mirror holds by its own records in this paper stage (for messages and status)."""
        if epoch is None or not self.path.exists():
            return {}
        with self._book(readonly=True) as book:
            tickers = {r["symbol"]: r["ticker"] for r in self.rows(book, epoch=epoch)}
            return {tickers.get(k, k): v for k, v in sorted(self.own_holdings(book, epoch).items()) if v > 0}

    # ------------------------------------------------------------------ the adapter
    def _adapter(self):
        """(adapter, why, guard_error): the paper adapter, or the reason there is none; guard_error is the guard's
        refusal (AlpacaPaperError, which never shows a key) when that is the reason."""
        if self.factory is None:
            return None, WHY_KEYS, None
        try:
            a = self.factory()
        except AlpacaPaperError as exc:
            return None, WHY_GUARD, str(exc)[:200]
        if a is None:
            return None, WHY_KEYS, None
        return a, "", None

    # ------------------------------------------------------------------ DECIDE: the send step
    def _report(self, status: str, **kw) -> dict:
        base = {"status": status, "enabled": bool(getattr(self.cfg, "mirror_enabled", False)),
                "dry_run": self.dry_run, "intents": [], "sent": [], "not_sent": []}
        base.update(kw)
        return base

    def _unsent_all(self, book, session, epoch, orders, why: str, *, equity_prev=None) -> list[dict]:
        out = []
        for o in orders:
            key = str(_get(o, "symbol"))
            bot_id = _get(o, "bot_id")
            ref = _num(_get(o, "ref_price"))
            side = _side(_get(o, "side"))
            exact = None
            weight = _num(_get(o, "traded_weight"))
            if side == "buy" and ref and ref > 0 and equity_prev is not None and weight is not None:
                exact = SCALE * weight * float(equity_prev) / ref
            self._insert(book, client_order_id=mirror_id(bot_id, session, key), sim_order_id=_get(o, "client_order_id"),
                         epoch=epoch, bot_id=bot_id, session=session, symbol=key, ticker=str(_get(o, "ticker") or key),
                         side=side, qty=0, exact_qty=exact, ref_price=ref, status="not_sent", why=why)
            out.append({"side": side, "ticker": str(_get(o, "ticker") or key), "why": why})
        return out

    def send_for_decision(self, session, epoch, orders, *, equity_prev, split_factor, now_fn,
                          catching_up: bool = False) -> dict:
        """Copy one decision's paper orders to the Alpaca paper account (SPEC 5.4). Runs right after the paper orders
        commit. `orders` is None when they could not be recorded. Never raises for Alpaca's sake: every problem is a
        mirror-health warning."""
        day = _day(session)
        if epoch is None or not self.path.exists():
            return self._report("off")
        with self._book() as book:
            if orders is None or any(_side(_get(o, "state")) != "ACCEPTED" for o in orders):
                self._health(book, day, "preconditions", False, WHY_ORDERS, alert=False)
                return self._report("orders_failed", why=WHY_ORDERS)
            if not getattr(self.cfg, "mirror_enabled", False):
                self._health(book, day, "preconditions", True, "off")
                return self._report("off")
            orders = list(orders)
            if not orders:
                self._health(book, day, "preconditions", True, "no orders")
                return self._report("nothing")
            if all(self._exists(book, mirror_id(_get(o, "bot_id"), day, str(_get(o, "symbol")))) for o in orders):
                return self._report("sent", not_sent=[{"side": _side(_get(o, "side")), "ticker": str(_get(o, "ticker")
                                                       or _get(o, "symbol")), "why": WHY_ALREADY} for o in orders],
                                    already=True)
            why, guard, adapter = self._preconditions(day, now_fn, catching_up)
            if why is None:
                adapter, why, guard = self._adapter()
                why = why or None
            if why is not None:
                early = why == WHY_EARLY
                unsent = self._unsent_all(book, day, epoch, orders, why, equity_prev=equity_prev)
                self._health(book, day, "preconditions", early, guard or why, alert=not early,
                             cause="mirror:guard" if guard else None)
                _line("mirror: sent 0, not sent %d (%s)", len(unsent), why)
                return self._report("stopped", why=why, not_sent=unsent)
            self._health(book, day, "preconditions", True, "met")    # SPEC 5.8: every check has its row
            return self._send(book, day, epoch, orders, adapter, equity_prev=equity_prev,
                              split_factor=split_factor or {}, now_fn=now_fn)

    def _preconditions(self, day: str, now_fn, catching_up: bool):
        """(why, guard, None): the first precondition (3 to 7 of SPEC 5.1) that fails, or why None."""
        t = _ny(now_fn())
        if f"{t:%Y-%m-%d}" != day or catching_up:
            return WHY_NOT_TODAY, False, None
        if cal.is_early_close(day):
            return WHY_EARLY, False, None
        if fund_mirror_on():
            return WHY_FUND, False, None
        if self.kill_file is not None and self.kill_file.exists():
            return WHY_KILL, False, None
        last = last_send_moment(day)
        if last is None:
            return WHY_EARLY, False, None
        if t >= last:
            return WHY_CUTOFF.format(t=t, last=last, cutoff=last + SEND_MARGIN), False, None
        return None, False, None

    def _time(self, day: str, now_fn) -> pd.Timestamp:
        """The time now; raises _CutOff at or after the last send moment."""
        t = _ny(now_fn())
        last = last_send_moment(day)
        if last is None:
            raise _CutOff(WHY_EARLY)
        if t >= last:
            raise _CutOff(WHY_CUTOFF.format(t=t, last=last, cutoff=last + SEND_MARGIN))
        return t

    def _send(self, book, day, epoch, orders, adapter, *, equity_prev, split_factor, now_fn) -> dict:
        unsent = []
        try:
            # 2. the account's clock
            t1 = self._time(day, now_fn)
            try:
                clk = adapter._request("GET", "/v2/clock") or {}
            except AlpacaPaperError as exc:
                return self._unreachable(book, day, epoch, orders, "clock", exc, equity_prev)
            t2 = self._time(day, now_fn)
            why = self._clock_problem(day, clk, t1, t2)
            if why:
                unsent = self._unsent_all(book, day, epoch, orders, why, equity_prev=equity_prev)
                self._health(book, day, "clock", False, why)
                return self._report("stopped", why=why, not_sent=unsent)
            self._health(book, day, "clock", True, "market open; the close and the time agree")
            # 3. the account
            self._time(day, now_fn)
            try:
                acct = adapter.account() or {}
            except AlpacaPaperError as exc:
                return self._unreachable(book, day, epoch, orders, "account", exc, equity_prev)
            why = self._account_problem(acct)
            if why:
                unsent = self._unsent_all(book, day, epoch, orders, why, equity_prev=equity_prev)
                self._health(book, day, "account", False, why)
                return self._report("stopped", why=why, not_sent=unsent)
            cash, equity = _num(acct.get("cash")) or 0.0, _num(acct.get("equity")) or 0.0
            # 4. what the whole account holds
            self._time(day, now_fn)
            try:
                account_positions = adapter.positions() or {}
            except AlpacaPaperError as exc:
                return self._unreachable(book, day, epoch, orders, "account", exc, equity_prev)
            self._health(book, day, "account", True, f"status {acct.get('status')}, equity {_money(equity)}, cash "
                                                     f"{_money(cash)}")
            # 5. holdings not yet confirmed: look the earlier orders up
            bot_ids = {_get(o, "bot_id") for o in orders}
            sells = {str(_get(o, "symbol")) for o in orders if _side(_get(o, "side")) == "sell"}
            for r in self.rows(book, epoch=epoch):
                if r["symbol"] in sells and r["bot_id"] in bot_ids and r["status"] not in OWN_FINAL \
                        and r["status"] not in FINAL_STATUSES:
                    self._time(day, now_fn)
                    try:
                        self._read_one(book, adapter, r)
                    except Exception as exc:  # noqa: BLE001 - a lookup that fails stops the step: nothing is sent
                        return self._lookup_failed(book, day, epoch, orders, r, exc, equity_prev)
        except _CutOff as cut:
            unsent = self._unsent_all(book, day, epoch, orders, cut.why, equity_prev=equity_prev)
            self._health(book, day, "send", False, cut.why)
            return self._report("stopped", why=cut.why, not_sent=unsent)
        # 6. the plan
        intents = []
        for bot_id in sorted(bot_ids):
            mine = [o for o in orders if _get(o, "bot_id") == bot_id]
            intents += plan(mine, equity_prev=equity_prev, own=self.own_holdings(book, epoch, bot_id),
                            unconfirmed=self.unconfirmed(book, epoch, bot_id), account_positions=account_positions,
                            account_cash=cash, account_equity=equity, capital=self.cfg.capital,
                            split_factor=split_factor)
        self.last_intents = intents
        # 7. sending, in plan order
        sent, cut_why = [], None
        problems = []
        by_id = {_get(o, "client_order_id"): o for o in orders}
        for it in intents:
            o = by_id.get(it.sim_order_id)
            row = dict(client_order_id=it.client_order_id, sim_order_id=it.sim_order_id, epoch=epoch,
                       bot_id=_get(o, "bot_id"), session=day, symbol=it.key, ticker=it.ticker, side=it.side,
                       exact_qty=it.exact_qty, ref_price=it.ref_price)
            if self._exists(book, it.client_order_id):
                unsent.append({"side": it.side, "ticker": it.ticker, "why": WHY_ALREADY})
                continue
            if not it.send:
                self._insert(book, qty=0, status="not_sent", why=it.why, **row)
                unsent.append({"side": it.side, "ticker": it.ticker, "why": it.why})
                if it.why not in UNSENT_OK:
                    problems.append(f"{it.side} {it.ticker}: {it.why}")
                continue
            if cut_why is None:
                try:
                    self._time(day, now_fn)
                except _CutOff as cut:
                    cut_why = cut.why
            if cut_why is not None:
                self._insert(book, qty=0, status="not_sent", why=cut_why, **row)
                unsent.append({"side": it.side, "ticker": it.ticker, "why": cut_why})
                problems.append(f"{it.side} {it.ticker}: {cut_why}")
                continue
            if not self._insert(book, qty=it.qty, status="sending", why="", **row):
                unsent.append({"side": it.side, "ticker": it.ticker, "why": WHY_ALREADY})
                continue
            try:                                       # the time again right before the call: the write may be slow
                self._time(day, now_fn)
            except _CutOff as cut:
                cut_why = cut.why
                self._update(book, it.client_order_id, status="not_sent", qty=0, why=cut_why)
                unsent.append({"side": it.side, "ticker": it.ticker, "why": cut_why})
                problems.append(f"{it.side} {it.ticker}: {cut_why}")
                continue
            gap = (it.exact_qty - it.qty) if it.exact_qty is not None else 0.0
            try:
                res = adapter.submit(MirrorOrder(it.ticker, it.side, it.qty, gap=gap, tif="cls",
                                                 client_order_id=it.client_order_id))
                self._update(book, it.client_order_id, status=str(res.status or "sent"), broker_id=res.broker_id or None,
                             sent_at=_utc_now())
                sent.append({"side": it.side, "qty": it.qty, "ticker": it.ticker,
                             "client_order_id": it.client_order_id, "status": str(res.status)})
            except Exception as exc:  # noqa: BLE001 - AlpacaPaperError, or anything else: the order may be out there
                m = _HTTP.search(str(exc))
                if m:
                    why = WHY_REFUSED.format(code=m.group(1))
                    self._update(book, it.client_order_id, status="rejected", why=why)
                else:
                    why = WHY_UNREACHABLE.format(error=str(exc)[:200])
                    self._update(book, it.client_order_id, status="unknown", why=why)
                unsent.append({"side": it.side, "ticker": it.ticker, "why": why})
                problems.append(f"{it.side} {it.ticker}: {why}")
        self._health(book, day, "send", not problems,
                     "; ".join(problems)[:600] if problems else f"sent {len(sent)}, not sent {len(unsent)}")
        _line("mirror: sent %d, not sent %d (%s)", len(sent), len(unsent),
              "; ".join(sorted({u["why"] for u in unsent}))[:300] or "nothing held back")
        return self._report("sent", intents=intents, sent=sent, not_sent=unsent)

    def _lookup_failed(self, book, day, epoch, orders, r: dict, exc, equity_prev) -> dict:
        """A failed look-up of an earlier order (step 5): the step stops, every order of the session gets a not_sent
        row and `send` is not ok, with one warning. The earlier row is left as it was, still unconfirmed."""
        error = str(exc)[:200] if isinstance(exc, AlpacaPaperError) else f"{type(exc).__name__}: {str(exc)[:160]}"
        why = WHY_ACCOUNT_UNREACHABLE.format(error=error)
        unsent = self._unsent_all(book, day, epoch, orders, why, equity_prev=equity_prev)
        self._health(book, day, "send", False, f"looking up the earlier order {r['client_order_id']} failed: {why}")
        _line("mirror: sent 0, not sent %d (%s)", len(unsent), why)
        return self._report("stopped", why=why, not_sent=unsent)

    def _unreachable(self, book, day, epoch, orders, check: str, exc, equity_prev) -> dict:
        why = WHY_ACCOUNT_UNREACHABLE.format(error=str(exc)[:200])
        unsent = self._unsent_all(book, day, epoch, orders, why, equity_prev=equity_prev)
        self._health(book, day, check, False, why)
        _line("mirror: sent 0, not sent %d (%s)", len(unsent), why)
        return self._report("stopped", why=why, not_sent=unsent)

    @staticmethod
    def _clock_problem(day: str, clk: dict, t1: pd.Timestamp, t2: pd.Timestamp) -> str | None:
        if not clk.get("is_open"):
            return WHY_CLOCK_CLOSED
        try:
            stamp = _ny(clk["timestamp"])
        except Exception:  # noqa: BLE001 - no usable time: as far away as can be
            return WHY_CLOCK_SKEW.format(s=float("inf"))
        # Alpaca's time was read between t1 and t2 on this Mac's clock: the disagreement is how far it falls outside
        lo, hi = min(t1, t2), max(t1, t2)
        skew = (lo - stamp) if stamp < lo else (stamp - hi) if stamp > hi else pd.Timedelta(0)
        if skew > CLOCK_SKEW_LIMIT:
            return WHY_CLOCK_SKEW.format(s=skew.total_seconds())
        close = cal.session_close(day)
        try:
            nxt = _ny(clk["next_close"])
        except Exception:  # noqa: BLE001
            return WHY_CLOCK_CLOSE.format(t=pd.Timestamp(0, tz=NY), c=close)
        if nxt.floor("min") != close.floor("min"):
            return WHY_CLOCK_CLOSE.format(t=nxt, c=close)
        return None

    @staticmethod
    def _account_problem(acct: dict) -> str | None:
        status = acct.get("status")
        tb, ab = bool(acct.get("trading_blocked")), bool(acct.get("account_blocked"))
        if status == ACCOUNT_STATUS_OK and not tb and not ab:
            return None
        blocked = (", trading blocked" if tb else "") + (", account blocked" if ab else "")
        return WHY_ACCOUNT.format(status=status, blocked=blocked)

    # ------------------------------------------------------------------ CLOSE_BOOK and CHECK: reading the fills
    @staticmethod
    def _needs_read(r: dict) -> bool:
        return r["status"] not in OWN_FINAL and r["status"] not in FINAL_STATUSES

    def _read_one(self, book, adapter, r: dict) -> None:
        """Look one order up by its client id and record what Alpaca says."""
        try:
            got = adapter._request("GET", "/v2/orders:by_client_order_id",
                                   params={"client_order_id": r["client_order_id"]}) or {}
        except AlpacaPaperError as exc:
            if "HTTP 404" in str(exc) and r["status"] in ("sending", "unknown"):
                self._update(book, r["client_order_id"], status="not_received", filled_qty=0.0,
                             why="Alpaca has no order with this id: it never arrived")
                return
            raise
        status = str(got.get("status") or r["status"])
        self._update(book, r["client_order_id"], status=status, filled_qty=_num(got.get("filled_qty")),
                     filled_avg_price=_num(got.get("filled_avg_price")),
                     broker_id=str(got.get("id")) if got.get("id") else r.get("broker_id"))

    def sync(self, session, epoch, *, official, model_bps, at_check: bool = False) -> dict:
        """Read the fills of the session's orders that are not final, then work out each filled row's official close,
        slippage and the model's cost (SPEC 5.6). Reads only: it runs even if the switch was turned off since."""
        day = _day(session)
        if epoch is None or not self.path.exists():
            return {"rows": [], "read": 0}
        with self._book() as book:
            rows = self.rows(book, session=day, epoch=epoch)
            if not rows:
                return {"rows": [], "read": 0}
            todo = [r for r in rows if self._needs_read(r)]
            problem = None
            read = 0
            if todo:
                adapter, why, guard = self._adapter()
                if adapter is None:
                    problem = why
                else:
                    for r in todo:
                        try:
                            self._read_one(book, adapter, r)
                            read += 1
                        except AlpacaPaperError as exc:
                            problem = WHY_ACCOUNT_UNREACHABLE.format(error=str(exc)[:200])
                            break
            official, model_bps = official or {}, model_bps or {}
            for r in self.rows(book, session=day, epoch=epoch):
                if not r["filled_qty"] or float(r["filled_qty"]) <= 0:
                    continue
                close = _num(official.get(r["sim_order_id"], official.get(r["symbol"])))
                model = _num(model_bps.get(r["sim_order_id"], model_bps.get(r["symbol"])))
                values = {}
                if close and close > 0:
                    values["official_close"] = close
                    if _num(r["filled_avg_price"]):
                        values["slippage_bps"] = slippage_bps(r["side"], float(r["filled_avg_price"]), close)
                if model is not None:
                    values["model_bps"] = model
                if values:
                    self._update(book, r["client_order_id"], **values)
            rows = self.rows(book, session=day, epoch=epoch)
            if at_check:
                waiting = [r for r in rows if self._needs_read(r)]
                if problem or waiting:
                    detail = problem or ""
                    if waiting:
                        detail = (detail + "; " if detail else "") + "no final fill yet for " + ", ".join(
                            f"{r['side']} {r['ticker']} (status {r['status']})" for r in waiting)
                    self._health(book, day, "fills", False, detail)
                else:
                    self._health(book, day, "fills", True, f"{len(rows)} order(s) read")
            elif problem:
                _line("mirror: the fills of %s could not be read yet (%s)", day, problem)
            if read:
                _line("mirror: read %d order(s) of %s", read, day)
            return {"rows": rows, "read": read, "problem": problem}

    # ------------------------------------------------------------------ CHECK: reconciliation
    def reconcile(self, session, epoch, *, book_shares, tickers=None, sold_on=None) -> dict:
        """Compare what the mirror holds by its own records with the account and with SCALE times the book (SPEC 5.7):
        one row per ticker, reported and never raised as an error."""
        day = _day(session)
        if epoch is None or not self.path.exists():
            return {"skipped": True}
        with self._book() as book:
            own = {k: v for k, v in self.own_holdings(book, epoch).items() if v > 0}
            if not getattr(self.cfg, "mirror_enabled", False) and not own:
                return {"skipped": True}
            names = {r["symbol"]: r["ticker"] for r in self.rows(book, epoch=epoch)}
            names.update(tickers or {})
            adapter, why, guard = self._adapter()
            if adapter is None:
                self._health(book, day, "recon", False, guard or why, cause="mirror:guard" if guard else None)
                return {"error": why}
            try:
                account = adapter.positions() or {}
            except AlpacaPaperError as exc:
                why = WHY_ACCOUNT_UNREACHABLE.format(error=str(exc)[:200])
                self._health(book, day, "recon", False, why)
                return {"error": why}
            book_shares = book_shares or {}
            keys = sorted(set(own) | {k for k, v in book_shares.items() if v and v > 0})
            out, fewer = [], []
            for k in keys:
                t = names.get(k, k.split("_")[0])
                mine = float(own.get(k, 0.0))
                acct = float(_num(account.get(t, account.get(k))) or 0.0)
                scaled = SCALE * float(book_shares.get(k) or 0.0)
                if mine > 0:                       # the notes in the order of SPEC 5.7
                    if acct + 1e-9 < mine:
                        note = "the account holds fewer shares than the mirror bought"
                        fewer.append(f"{t}: the mirror bought {mine:g}, the account holds {acct:g}")
                    elif acct > mine + 1e-9:
                        note = "the account holds more than the mirror bought; the rest is not the mirror's and is left alone"
                    elif k not in book_shares or not book_shares.get(k):
                        when = (sold_on or {}).get(k) or "an earlier session"
                        note = f"the mirror still holds it but the book sold it on {when}"
                    else:
                        note = "matches"
                else:
                    note = ("the book holds it but the mirror does not (bought before the mirror started, too small, "
                            "not sent, or not filled)")
                out.append((day, t, mine, acct, scaled, note))
            with book.tx() as con:
                con.executemany("INSERT OR REPLACE INTO mirror_recon VALUES (?, ?, ?, ?, ?, ?)", out)
            self._health(book, day, "recon", not fewer, "; ".join(fewer) if fewer else f"{len(out)} ticker(s) compared")
            return {"rows": [dict(zip(("session", "ticker", "mirror_qty", "account_qty", "book_scaled_qty", "note"), r))
                             for r in out]}


class RecordingMirror(Mirror):
    """The mirror of a dry run or a replay: it plans with the same plan(), assuming a paper account with $100,000 of
    cash and equity that holds only what the copied mirror_orders say, writes `not_sent` rows with why `dry run`
    into the copy, and never calls a factory, never reads a key and never builds an AlpacaPaper."""
    dry_run = True

    def __init__(self, book_path, cfg, *, kill_file=None, alert=None, root=None):
        super().__init__(book_path, cfg, None, kill_file=kill_file, alert=alert, root=root)

    def _adapter(self):                                  # never: a dry run reads no key
        return None, WHY_DRY_RUN, None

    def send_for_decision(self, session, epoch, orders, *, equity_prev, split_factor, now_fn,
                          catching_up: bool = False) -> dict:
        day = _day(session)
        if epoch is None or not self.path.exists():
            return self._report("off")
        if orders is None or any(_side(_get(o, "state")) != "ACCEPTED" for o in orders):
            return self._report("orders_failed", why=WHY_ORDERS)
        orders = list(orders)
        with self._book() as book:
            intents = []
            for bot_id in sorted({_get(o, "bot_id") for o in orders}):
                own = self.own_holdings(book, epoch, bot_id)
                names = {r["symbol"]: r["ticker"] for r in self.rows(book, epoch=epoch)}
                held = {names.get(k, k): v for k, v in own.items() if v > 0}
                mine = [o for o in orders if _get(o, "bot_id") == bot_id]
                intents += plan(mine, equity_prev=equity_prev, own=own, unconfirmed=self.unconfirmed(book, epoch, bot_id),
                                account_positions=held, account_cash=DRY_RUN_CASH, account_equity=DRY_RUN_CASH,
                                capital=self.cfg.capital, split_factor=split_factor or {})
            self.last_intents = intents
            if getattr(self.cfg, "mirror_enabled", False):
                by_id = {_get(o, "client_order_id"): o for o in orders}
                for it in intents:
                    self._insert(book, client_order_id=it.client_order_id, sim_order_id=it.sim_order_id, epoch=epoch,
                                 bot_id=_get(by_id.get(it.sim_order_id), "bot_id"), session=day, symbol=it.key,
                                 ticker=it.ticker, side=it.side, qty=0, exact_qty=it.exact_qty, ref_price=it.ref_price,
                                 status="not_sent", why=WHY_DRY_RUN)
        would = [{"side": it.side, "qty": it.qty, "ticker": it.ticker, "client_order_id": it.client_order_id}
                 for it in intents if it.send]
        unsent = [{"side": it.side, "ticker": it.ticker, "why": it.why} for it in intents if not it.send]
        return self._report("dry_run", intents=intents, would_send=would, sent=[], not_sent=unsent)

    def sync(self, session, epoch, *, official, model_bps, at_check: bool = False) -> dict:
        return {"rows": [], "read": 0, "dry_run": True}

    def reconcile(self, session, epoch, *, book_shares, tickers=None, sold_on=None) -> dict:
        return {"skipped": True, "dry_run": True}
