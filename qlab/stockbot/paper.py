"""D09's paper book: var/stockbot/paper.db (research/drafts/d09-paper/SPEC.md, section 4). PAPER ONLY.

In stage paper each closing trade of a rule's own book becomes a closing-auction (cls) order in the lab's own
simulator. The orders use the order model of qlab/execution/broker.py (Order, OrderState, Side, TIF.CLS,
client_order_id and the lifecycle in its docstring). They are written right after the decision commits and fill in
CLOSE_BOOK at the official close with the shadow book's own arithmetic: each order's real size is a weight of the
book's equity, filled for that weight times the equity at the close, at a cost of that value times the key's
conventions-1.4 rate. So the paper book equals the shadow book, and CHECK proves it to the cent every night
(parity()). qlab/execution/sim.py is not used: its fills are in shares sized when an order is submitted, which cannot
equal the shadow book to the cent (SPEC F5, C1).

The file is created only by a promotion or by the seeding of a replay or dry-run copy; the bot never creates it in
shadow. It is never var/paper.db, the fund bots' book.

Tables (the mirror's three, mirror_orders, mirror_recon and mirror_health, are qlab.stockbot.mirror's)
  meta           key, value: mode paper, schema 1, created_at
  epochs         one row per paper stage: its number (the stage event's id), first session, the session its book was
                 taken over from, why it opened and, once it ended, from which session and why
  orders         one row per order, with its state (ACCEPTED, REJECTED, FILLED or EXPIRED) and fill
  fills          one row per filled order: weight, shares, official close, value, cost
  positions      what the book holds now, per paper stage and rule
  positions_eod  what it held after each session's close
  marks          the book's equity, cash and holdings value after each close (opening = 1 for the take-over)
  events         every step of every order's life and of the book's, in order (kind, detail JSON)
  parity         one row per comparison of the nightly check against the shadow book
"""
from __future__ import annotations

import json
import math
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from ..execution import broker
from ..execution.broker import TIF, Order, OrderState, Side

MONEY_TOL = 0.005            # dollars (prices too): the paper book must equal the shadow book within this
WEIGHT_TOL = 1e-12
CHECK_NAMES = ("session", "paper_mode", "stage", "fresh", "not_suspended", "tradable", "capital", "window",
               "kill_switch")
EVENT_KINDS = ("EPOCH_OPENED", "OPENING", "SIGNAL", "RISK_CHECK", "PROPOSED", "ACCEPTED", "REJECTED",
               "DUPLICATE_IGNORED", "FILLED", "EXPIRED", "POSITION_UPDATE", "PERFORMANCE_UPDATE", "ORDERS_FAILED",
               "EPOCH_ENDED", "PARITY")
TIME_COLUMNS = ("created_at", "updated_at", "ts", "at", "opened_at", "ended_at", "sent_at")
SCHEMA = """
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
TABLES = ("meta", "epochs", "orders", "fills", "positions", "positions_eod", "marks", "events", "parity",
          "mirror_orders", "mirror_recon", "mirror_health")


@dataclass
class PaperOrder(Order):
    """broker.Order with the two things the paper book also keeps: the exchange ticker (Order.symbol is the lab's
    key) and the order's real size, a weight of the book's equity (qty is indicative shares only)."""
    ticker: str = ""
    traded_weight: float = 0.0


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _day(session) -> str:
    return f"{pd.Timestamp(session):%Y-%m-%d}"


def _num(x) -> float | None:
    """A finite float, or None (stored as NULL)."""
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def _positive(x) -> bool:
    v = _num(x)
    return v is not None and v > 0


def _side(x) -> str:
    return str(getattr(x, "value", x))


def _get(obj, name: str, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _money(x) -> str:
    v = _num(x)
    return "none" if v is None else f"${v:,.2f}"


# ====================================================================================================== pure functions
def trade_orders(rule_id: str, session, trades, equity_prev: float) -> list[Order]:
    """The paper orders for one rule's trades at the session's close (pure: no file, no clock).

    trades: dicts {"key", "ticker", "side" ("buy" or "sell"), "traded_weight" (a buy's target weight; a sell's weight
    held going into the session), "ref_price" (the last 15:30 bar close, NaN when none), "reason"}. A buy's target
    and strategy weights are its traded weight; a sell's are 0 and it sells all. qty is indicative shares only,
    traded_weight x equity_prev / ref_price, and None without a positive reference price."""
    day = _day(session)
    out = []
    for t in trades:
        key = str(_get(t, "key"))
        side = Side(_side(_get(t, "side")))
        traded = float(_get(t, "traded_weight", _get(t, "weight", 0.0)))
        ref = _num(_get(t, "ref_price"))
        qty = traded * float(equity_prev) / ref if ref is not None and ref > 0 else None
        buy = side == Side.BUY
        out.append(PaperOrder(
            client_order_id=broker.client_order_id(rule_id, day, "DECIDE", key), bot_id=rule_id, session=day,
            phase="DECIDE", symbol=key, side=side, qty=qty, tif=TIF.CLS,
            ref_price=ref if ref is not None else float("nan"),
            strategy_weight=traded if buy else 0.0, target_weight=traded if buy else 0.0, sell_all=not buy,
            reason=str(_get(t, "reason", "") or ""), ticker=str(_get(t, "ticker") or key), traded_weight=traded))
    return out


def pre_order_checks(orders, *, is_session: bool, paper_mode: bool, acting_paper: bool, epoch_open: bool,
                     fail_closed, suspended: bool, kill_switch: bool, finished_in_window: bool, targets_sum: float,
                     tradable: dict) -> dict[str, dict[str, bool]]:
    """Per order id, the named pre-order checks (MASTER-PROMPT section 12), True when passed. fresh, not_suspended
    and tradable apply to buys only: a sale is always fresh and tradable, and a suspended bot still sells. A buy
    whose key `tradable` does not name fails closed."""
    out = {}
    capital = 0.0 <= float(targets_sum) <= 1.0 + 1e-9
    for o in orders:
        buy = _side(_get(o, "side")) == Side.BUY.value
        key = _get(o, "symbol")
        out[_get(o, "client_order_id")] = {
            "session": bool(is_session),
            "paper_mode": bool(paper_mode),
            "stage": bool(acting_paper and epoch_open),
            "fresh": (not fail_closed) if buy else True,
            "not_suspended": (not suspended) if buy else True,
            "tradable": bool((tradable or {}).get(key, False)) if buy else True,
            "capital": bool(capital),
            "window": bool(finished_in_window),
            "kill_switch": not kill_switch,
        }
    return out


# ====================================================================================================== the book
class PaperBook:
    def __init__(self, path, readonly: bool = False, clock=None):
        """readonly: open an existing file for reading only; a missing file then means "no paper book" (an empty
        book in memory, never a file). Otherwise the file is created when missing: only a promotion or a seeding
        does that."""
        self.path = Path(path)
        self.readonly = readonly
        self.clock = clock or _utc_now
        self.exists = self.path.exists()
        if readonly:
            if self.exists:
                self.con = sqlite3.connect(f"{self.path.resolve().as_uri()}?mode=ro", uri=True, timeout=10)
            else:
                self.con = sqlite3.connect(":memory:")
                self.con.executescript(SCHEMA)
            self.con.row_factory = sqlite3.Row
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.con = sqlite3.connect(str(self.path), timeout=30)
        self.con.row_factory = sqlite3.Row
        self.con.executescript(SCHEMA)
        for k, v in (("mode", "paper"), ("schema", "1"), ("created_at", self.clock())):
            self.con.execute("INSERT OR IGNORE INTO meta VALUES (?, ?)", (k, v))
        self.con.commit()
        self.exists = True

    def close(self) -> None:
        self.con.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    @contextmanager
    def tx(self):
        try:
            yield self.con
            self.con.commit()
        except BaseException:
            self.con.rollback()
            raise

    def _event(self, con, kind: str, *, epoch=None, session=None, bot_id=None, order_id=None, detail=None) -> None:
        con.execute("INSERT INTO events (ts, epoch, session, bot_id, order_id, kind, detail) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (self.clock(), epoch, None if session is None else _day(session), bot_id, order_id, kind,
                     json.dumps(detail or {}, sort_keys=True, default=str)))

    def event(self, kind: str, *, epoch=None, session=None, bot_id=None, order_id=None, detail=None) -> None:
        with self.tx() as con:
            self._event(con, kind, epoch=epoch, session=session, bot_id=bot_id, order_id=order_id, detail=detail)

    def _rows(self, q: str, args=()) -> list[dict]:
        return [dict(r) for r in self.con.execute(q, args).fetchall()]

    # ------------------------------------------------------------------ paper stages (epochs)
    def open_epoch(self, epoch: int, *, first_session, opened_from, cause: str, mark_session, books: dict) -> None:
        """Open paper stage `epoch` from a shadow book, in one transaction. books: bot_id -> {"equity": the shadow
        mark's equity, "positions": {key: {weight, shares, entry_session, entry_price}}, "tickers": {key: ticker}}.
        Each position is also written to positions_eod for `mark_session`, with its close unknown, beside the
        opening mark (ret, cash accrual, P&L and cost all 0)."""
        mark_day = _day(mark_session)
        with self.tx() as con:
            if con.execute("SELECT 1 FROM epochs WHERE epoch=?", (int(epoch),)).fetchone():
                raise ValueError(f"paper stage {epoch} is already open in {self.path.name}")
            con.execute("INSERT INTO epochs (epoch, first_session, opened_from, opened_at, cause) VALUES (?, ?, ?, ?, ?)",
                        (int(epoch), _day(first_session), opened_from, self.clock(), cause))
            for bot_id, b in books.items():
                equity = float(b["equity"])
                pos = b.get("positions") or {}
                tickers = b.get("tickers") or {}
                value = 0.0
                for key, p in sorted(pos.items()):
                    weight, shares = float(p["weight"]), float(p["shares"])
                    entry_price = _num(p.get("entry_price"))
                    con.execute("INSERT INTO positions VALUES (?, ?, ?, ?, ?, ?, ?)",
                                (int(epoch), bot_id, key, weight, shares, p["entry_session"], entry_price))
                    con.execute("INSERT INTO positions_eod VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                                (int(epoch), mark_day, bot_id, key, weight, shares, None, p["entry_session"],
                                 entry_price))
                    value += weight * equity
                    self._event(con, "OPENING", epoch=int(epoch), session=mark_day, bot_id=bot_id,
                                detail={"symbol": key, "ticker": tickers.get(key, key), "weight": weight,
                                        "shares": shares, "entry_session": p["entry_session"],
                                        "entry_price": entry_price})
                con.execute("INSERT INTO marks VALUES (?, ?, ?, ?, ?, ?, 0, 0, 0, 0, ?, 1)",
                            (int(epoch), mark_day, bot_id, equity, equity - value, value, len(pos)))
            self._event(con, "EPOCH_OPENED", epoch=int(epoch), session=_day(first_session),
                        detail={"first_session": _day(first_session), "opened_from": opened_from, "cause": cause,
                                "opening": {bot_id: {"equity": float(b["equity"]),
                                                     "positions": len(b.get("positions") or {})}
                                            for bot_id, b in books.items()}})

    def end_epoch(self, epoch: int, *, ended_from, cause: str) -> bool:
        """Mark paper stage `epoch` ended from session `ended_from`; False when it was not open."""
        with self.tx() as con:
            row = con.execute("SELECT ended_from FROM epochs WHERE epoch=?", (int(epoch),)).fetchone()
            if row is None or row["ended_from"] is not None:
                return False
            con.execute("UPDATE epochs SET ended_from=?, ended_at=?, end_cause=? WHERE epoch=?",
                        (_day(ended_from), self.clock(), cause, int(epoch)))
            self._event(con, "EPOCH_ENDED", epoch=int(epoch), session=_day(ended_from),
                        detail={"ended_from": _day(ended_from), "cause": cause})
        return True

    def epoch(self, epoch) -> dict | None:
        if epoch is None:
            return None
        row = self.con.execute("SELECT * FROM epochs WHERE epoch=?", (int(epoch),)).fetchone()
        return dict(row) if row else None

    def epochs(self) -> list[dict]:
        return self._rows("SELECT * FROM epochs ORDER BY epoch")

    def epoch_open(self, epoch, session) -> bool:
        """Whether paper stage `epoch` is open for `session`: recorded, and not ended from that session or before."""
        e = self.epoch(epoch)
        return bool(e) and (e["ended_from"] is None or _day(session) < e["ended_from"])

    # ------------------------------------------------------------------ reads
    def orders(self, epoch=None, session=None, bot_id=None) -> list[dict]:
        q, args = "SELECT * FROM orders WHERE 1=1", []
        for col, v in (("epoch", epoch), ("session", None if session is None else _day(session)), ("bot_id", bot_id)):
            if v is not None:
                q += f" AND {col}=?"
                args.append(v)
        return self._rows(q + " ORDER BY session, bot_id, side, symbol", args)

    def order(self, client_order_id: str) -> dict | None:
        row = self.con.execute("SELECT * FROM orders WHERE client_order_id=?", (client_order_id,)).fetchone()
        return dict(row) if row else None

    def fills(self, epoch=None, session=None, bot_id=None) -> list[dict]:
        q, args = "SELECT * FROM fills WHERE 1=1", []
        for col, v in (("epoch", epoch), ("session", None if session is None else _day(session)), ("bot_id", bot_id)):
            if v is not None:
                q += f" AND {col}=?"
                args.append(v)
        return self._rows(q + " ORDER BY session, bot_id, symbol", args)

    def positions(self, epoch, bot_id: str) -> dict:
        return {r["symbol"]: r for r in self._rows("SELECT * FROM positions WHERE epoch=? AND bot_id=?",
                                                    (int(epoch), bot_id))}

    def positions_eod(self, epoch, session, bot_id: str) -> dict:
        return {r["symbol"]: r for r in self._rows("SELECT * FROM positions_eod WHERE epoch=? AND session=? AND "
                                                    "bot_id=?", (int(epoch), _day(session), bot_id))}

    def mark(self, epoch, session, bot_id: str, opening: int | None = None) -> dict | None:
        q = "SELECT * FROM marks WHERE epoch=? AND session=? AND bot_id=?"
        args = [int(epoch), _day(session), bot_id]
        if opening is not None:
            q += " AND opening=?"
            args.append(int(opening))
        row = self.con.execute(q, args).fetchone()
        return dict(row) if row else None

    def marks(self, epoch, bot_id: str) -> list[dict]:
        return self._rows("SELECT * FROM marks WHERE epoch=? AND bot_id=? ORDER BY session", (int(epoch), bot_id))

    def last_mark(self, epoch, bot_id: str, before=None) -> dict | None:
        if before is None:
            row = self.con.execute("SELECT * FROM marks WHERE epoch=? AND bot_id=? ORDER BY session DESC LIMIT 1",
                                   (int(epoch), bot_id)).fetchone()
        else:
            row = self.con.execute("SELECT * FROM marks WHERE epoch=? AND bot_id=? AND session<? ORDER BY session DESC "
                                   "LIMIT 1", (int(epoch), bot_id, _day(before))).fetchone()
        return dict(row) if row else None

    def events(self, epoch=None, session=None, kind=None, order_id=None) -> list[dict]:
        q, args = "SELECT * FROM events WHERE 1=1", []
        for col, v in (("epoch", epoch), ("session", None if session is None else _day(session)), ("kind", kind),
                       ("order_id", order_id)):
            if v is not None:
                q += f" AND {col}=?"
                args.append(v)
        return [{**r, "detail": json.loads(r["detail"] or "{}")} for r in self._rows(q + " ORDER BY id", args)]

    def parity_rows(self, session=None, bot_id=None) -> list[dict]:
        q, args = "SELECT * FROM parity WHERE 1=1", []
        for col, v in (("session", None if session is None else _day(session)), ("bot_id", bot_id)):
            if v is not None:
                q += f" AND {col}=?"
                args.append(v)
        return self._rows(q + " ORDER BY session, bot_id, item, symbol, field", args)

    def dump(self) -> dict:
        """Every table's rows without the time columns (for idempotency tests)."""
        out = {}
        for table in TABLES:
            rows = self._rows(f"SELECT * FROM {table}")
            for r in rows:
                for col in TIME_COLUMNS:
                    r.pop(col, None)
            out[table] = sorted(rows, key=lambda r: json.dumps(r, sort_keys=True, default=str))
        return out

    # ------------------------------------------------------------------ DECIDE: the orders
    def record_orders(self, epoch, session, orders, checks) -> list[Order]:
        """Record one session's orders in one transaction, after their pre-order checks. An id already recorded is
        left untouched (DUPLICATE_IGNORED); otherwise SIGNAL, RISK_CHECK, PROPOSED, then ACCEPTED when every check
        passed or REJECTED naming the failed ones. Returns the orders in their recorded state."""
        day = _day(session)
        now = self.clock()
        out = []
        with self.tx() as con:
            for o in orders:
                oid = o.client_order_id
                old = con.execute("SELECT * FROM orders WHERE client_order_id=?", (oid,)).fetchone()
                if old is not None:
                    self._event(con, "DUPLICATE_IGNORED", epoch=int(epoch), session=day, bot_id=o.bot_id, order_id=oid,
                                detail={"state": old["state"]})
                    o.state = OrderState(old["state"])
                    o.reason = old["reason"]
                    out.append(o)
                    continue
                side = _side(o.side)
                ticker = str(getattr(o, "ticker", "") or o.symbol)
                traded = getattr(o, "traded_weight", None)
                if traded is None:
                    traded = o.target_weight if side == Side.BUY.value else 0.0
                named = dict((checks or {}).get(oid) or {})
                failed = [k for k, ok in named.items() if not ok] or ([] if named else ["no checks were run"])
                self._event(con, "SIGNAL", epoch=int(epoch), session=day, bot_id=o.bot_id, order_id=oid,
                            detail={"symbol": o.symbol, "ticker": ticker, "side": side, "traded_weight": traded,
                                    "reason": o.reason})
                self._event(con, "RISK_CHECK", epoch=int(epoch), session=day, bot_id=o.bot_id, order_id=oid,
                            detail={"checks": named})
                self._event(con, "PROPOSED", epoch=int(epoch), session=day, bot_id=o.bot_id, order_id=oid,
                            detail={"qty": _num(o.qty), "ref_price": _num(o.ref_price), "tif": _side(o.tif)})
                if failed:
                    o.state, o.reason = OrderState.REJECTED, "failed pre-order check(s): " + ", ".join(failed)
                    self._event(con, "REJECTED", epoch=int(epoch), session=day, bot_id=o.bot_id, order_id=oid,
                                detail={"failed": failed})
                else:
                    o.state = OrderState.ACCEPTED
                    self._event(con, "ACCEPTED", epoch=int(epoch), session=day, bot_id=o.bot_id, order_id=oid)
                o.created_at = o.updated_at = now
                con.execute("INSERT INTO orders (client_order_id, epoch, bot_id, session, phase, symbol, ticker, side, "
                            "qty, tif, ref_price, strategy_weight, target_weight, traded_weight, sell_all, state, "
                            "reason, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, "
                            "?, ?)",
                            (oid, int(epoch), o.bot_id, day, o.phase, o.symbol, ticker, side, _num(o.qty),
                             _side(o.tif), _num(o.ref_price), float(o.strategy_weight), float(o.target_weight),
                             float(traded), int(bool(o.sell_all)), o.state.value, o.reason, now, now))
                out.append(o)
        return out

    # ------------------------------------------------------------------ CLOSE_BOOK: fills, positions, the mark
    def _close_result(self, epoch, session, bot_id: str) -> dict:
        day = _day(session)
        filled, expired = [], []
        for o in self.orders(epoch=epoch, session=day, bot_id=bot_id):
            if o["state"] == OrderState.FILLED.value:
                filled.append((o["ticker"], o["side"], o["raw_price"]))
            elif o["state"] == OrderState.EXPIRED.value:
                expired.append((o["ticker"], o["reason"]))
        m = self.mark(epoch, day, bot_id, opening=0)
        return {"filled": filled, "expired": expired, "equity": m["equity"] if m else None,
                "held": m["held"] if m else None}

    def book_close(self, epoch, session, *, bot_id: str, closes: dict, on_panel, equity: float, ret: float,
                   cash_accrual: float, cost_frac: float, rates: dict) -> dict:
        """Fill the session's accepted orders at the official close with the shadow book's arithmetic, update the
        positions and write the session's snapshot and mark, in one transaction. Idempotent: a session already
        marked returns its stored result. All inputs come from the shadow computation just made: closes (key -> the
        official close, NaN when there is none), the close panel's keys, the equity, return, cash accrual and cost
        the shadow mark gets, and each key's cost rate per side."""
        day = _day(session)
        epoch = int(epoch)
        if self.mark(epoch, day, bot_id, opening=0) is not None:
            return self._close_result(epoch, day, bot_id)
        on_panel = set(on_panel or ())
        equity = float(equity)
        now = self.clock()
        prev = self.last_mark(epoch, bot_id, before=day)
        equity_prev = float(prev["equity"]) if prev else equity / (1.0 + float(ret) + float(cash_accrual))
        with self.tx() as con:
            pos = {r["symbol"]: dict(r) for r in con.execute("SELECT * FROM positions WHERE epoch=? AND bot_id=?",
                                                              (epoch, bot_id)).fetchall()}
            touched = set()
            for o in [dict(r) for r in con.execute("SELECT * FROM orders WHERE epoch=? AND bot_id=? AND state=? "
                                                   "ORDER BY session, side, symbol",
                                                   (epoch, bot_id, OrderState.ACCEPTED.value)).fetchall()]:
                oid, key = o["client_order_id"], o["symbol"]
                if o["session"] < day:
                    why = "not filled at its own close"
                elif o["session"] > day:
                    continue
                elif key not in on_panel:
                    why = "not on today's close panel"
                elif not _positive(closes.get(key)):
                    why = "no official close today"
                else:
                    why = None
                if why is not None:
                    con.execute("UPDATE orders SET state=?, reason=?, updated_at=? WHERE client_order_id=?",
                                (OrderState.EXPIRED.value, why, now, oid))
                    self._event(con, "EXPIRED", epoch=epoch, session=o["session"], bot_id=bot_id, order_id=oid,
                                detail={"reason": why})
                    continue
                price = float(closes[key])
                if key not in rates or _num(rates[key]) is None:
                    raise ValueError(f"no cost rate for {key} on {day}")
                rate = float(rates[key])
                notional = float(o["traded_weight"]) * equity
                qty = notional / price
                cost = notional * rate
                buy = o["side"] == Side.BUY.value
                fill_price = price * (1.0 + rate) if buy else price * (1.0 - rate)
                con.execute("UPDATE orders SET state=?, filled_qty=?, fill_price=?, raw_price=?, cost=?, notional=?, "
                            "cost_rate=?, gap_qty=0, updated_at=? WHERE client_order_id=?",
                            (OrderState.FILLED.value, qty, fill_price, price, cost, notional, rate, now, oid))
                con.execute("INSERT OR REPLACE INTO fills VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                            (oid, epoch, bot_id, day, "CLOSE_BOOK", key, o["side"], float(o["traded_weight"]), qty,
                             price, "official close", notional, cost, rate, now))
                self._event(con, "FILLED", epoch=epoch, session=day, bot_id=bot_id, order_id=oid,
                            detail={"qty": qty, "price": price, "fill_price": fill_price, "notional": notional,
                                    "cost": cost, "cost_rate": rate, "price_source": "official close"})
                if buy:
                    pos[key] = {"epoch": epoch, "bot_id": bot_id, "symbol": key, "weight": float(o["target_weight"]),
                                "shares": qty, "entry_session": day, "entry_price": price}
                    detail = {"symbol": key, "ticker": o["ticker"], "opened": True, "weight": float(o["target_weight"]),
                              "shares": qty, "entry_price": price}
                else:
                    gone = pos.pop(key, None)
                    detail = {"symbol": key, "ticker": o["ticker"], "closed": True,
                              "shares": gone["shares"] if gone else None}
                touched.add(key)
                self._event(con, "POSITION_UPDATE", epoch=epoch, session=day, bot_id=bot_id, order_id=oid, detail=detail)
            for key, p in pos.items():                    # every other holding is re-stated at today's close
                if key in touched:
                    continue
                if _positive(closes.get(key)):
                    p["shares"] = float(p["weight"]) * equity / float(closes[key])
            con.execute("DELETE FROM positions WHERE epoch=? AND bot_id=?", (epoch, bot_id))
            con.execute("DELETE FROM positions_eod WHERE epoch=? AND session=? AND bot_id=?", (epoch, day, bot_id))
            value = 0.0
            for key, p in sorted(pos.items()):
                close = float(closes[key]) if _positive(closes.get(key)) else None
                con.execute("INSERT INTO positions VALUES (?, ?, ?, ?, ?, ?, ?)",
                            (epoch, bot_id, key, float(p["weight"]), float(p["shares"]), p["entry_session"],
                             _num(p["entry_price"])))
                con.execute("INSERT INTO positions_eod VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                            (epoch, day, bot_id, key, float(p["weight"]), float(p["shares"]), close,
                             p["entry_session"], _num(p["entry_price"])))
                value += float(p["weight"]) * equity
            pnl = equity_prev * (float(ret) + float(cash_accrual))
            con.execute("INSERT INTO marks VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)",
                        (epoch, day, bot_id, equity, equity - value, value, float(ret), float(cash_accrual), pnl,
                         float(cost_frac), len(pos)))
            self._event(con, "PERFORMANCE_UPDATE", epoch=epoch, session=day, bot_id=bot_id,
                        detail={"equity": equity, "cash": equity - value, "positions_value": value, "ret": float(ret),
                                "cash_accrual": float(cash_accrual), "pnl": pnl, "cost_frac": float(cost_frac),
                                "held": len(pos)})
        return self._close_result(epoch, day, bot_id)


# ====================================================================================================== CHECK: parity
def _key_ticker(key: str) -> str:
    return str(key).split("_")[0]


def parity(book: PaperBook, ledger, *, bot_id: str, epoch, session, ticker=None) -> dict:
    """The nightly check that the paper book equals the shadow book (SPEC 4.7, P1 to P9): money and prices within
    MONEY_TOL, weights within WEIGHT_TOL. Writes one parity row per comparison and one PARITY event. Returns {"ok",
    "differences": [plain sentences naming the ticker], "rows"}."""
    day = _day(session)
    epoch = int(epoch)
    name = ticker or _key_ticker
    rows, differences = [], []

    def compare(item, symbol, field, paper_v, shadow_v, ok, text=None):
        rows.append((day, epoch, bot_id, item, symbol, field, None if paper_v is None else str(paper_v),
                     None if shadow_v is None else str(shadow_v), int(bool(ok))))
        if not ok and text:
            differences.append(text)

    # the shadow side (state.db, the rule's own book)
    sfills = [f for f in ledger.fills(day) if f["rule"] == bot_id and f["book"] == "rule"
              and f["phase"] in ("CLOSE_BOOK", "OPEN_BOOK")]
    held = {k: v for k, v in ledger.targets(day, bot_id, "rule").items() if v[0] and v[0] > 0}
    entries = ledger.entries(day, bot_id, "rule")
    smark = ledger.mark(day, bot_id, "rule")
    # the paper side (paper.db, this paper stage and rule)
    porders = {o["client_order_id"]: o for o in book.orders(epoch=epoch, session=day, bot_id=bot_id)}
    pfills = {f["client_order_id"]: f for f in book.fills(epoch=epoch, session=day, bot_id=bot_id)}
    peod = book.positions_eod(epoch, day, bot_id)
    pmark = book.mark(epoch, day, bot_id, opening=0)

    def tick(key, order=None):
        if order and order.get("ticker"):
            return order["ticker"]
        try:
            return name(key)
        except Exception:  # noqa: BLE001
            return _key_ticker(key)

    matched = set()
    for f in sfills:
        key, side, phase = f["key"], f["side"], f["phase"]
        where = "close" if phase == "CLOSE_BOOK" else "open"
        verb = "bought" if side == "buy" else "sold"
        oid = broker.client_order_id(bot_id, day, "DECIDE" if phase == "CLOSE_BOOK" else "OPEN_BOOK", key)
        o = porders.get(oid)
        t = tick(key, o)
        if not _positive(f["price"]):
            compare("fill", key, "shadow_price", None, f["price"], False,
                    f"{t}: the shadow book {verb} it at the {where} without a price (no official close), so the "
                    "paper book cannot match it")
            if o is not None:
                matched.add(oid)
            continue
        compare("order", key, "exists", oid if o else None, oid, o is not None,
                f"{t}: the shadow book {verb} it at the {where} but the paper book has no order for it")
        if o is None:
            continue
        matched.add(oid)
        compare("order", key, "state", o["state"], OrderState.FILLED.value, o["state"] == OrderState.FILLED.value,
                None)
        if o["state"] != OrderState.FILLED.value:
            continue                                     # its state is a difference below (P2)
        pf = pfills.get(oid)
        if pf is None:
            compare("fill", key, "exists", None, f["price"], False, f"{t}: the paper order is FILLED but has no fill row")
            continue
        sp = float(f["price"])
        compare("fill", key, "side", pf["side"], side, pf["side"] == side,
                f"{t}: the paper fill is a {pf['side']} but the shadow book's is a {side}")
        ok = abs(float(pf["traded_weight"]) - float(f["weight"])) <= WEIGHT_TOL
        compare("fill", key, "weight", repr(float(pf["traded_weight"])), repr(float(f["weight"])), ok,
                f"{t}: the paper fill's weight {float(pf['traded_weight']):.12g} differs from the shadow fill's "
                f"{float(f['weight']):.12g}")
        ok = abs(float(pf["price"]) - sp) <= MONEY_TOL
        compare("fill", key, "price", pf["price"], sp, ok,
                f"{t}: the paper fill price {_money(pf['price'])} differs from the shadow price {_money(sp)}")
        pv, sv = float(pf["qty"]) * sp, float(f["shares"]) * sp
        compare("fill", key, "value", pv, sv, abs(pv - sv) <= MONEY_TOL,
                f"{t}: the paper fill's shares are worth {_money(pv)} at the close against the shadow fill's "
                f"{_money(sv)} (a difference of ${abs(pv - sv):.4f})")
        ok = abs(float(pf["cost"]) - float(f["cost"])) <= MONEY_TOL
        compare("fill", key, "cost", pf["cost"], f["cost"], ok,
                f"{t}: the paper fill's cost ${float(pf['cost']):.4f} differs from the shadow cost "
                f"${float(f['cost']):.4f}")
    for oid, o in sorted(porders.items()):
        t = tick(o["symbol"], o)
        if o["state"] in (OrderState.EXPIRED.value, OrderState.REJECTED.value):
            compare("order", o["symbol"], "state", o["state"], OrderState.FILLED.value, False,
                    f"{t}: the paper order was {o['state']} ({o['reason']})")
        elif o["state"] in (OrderState.PROPOSED.value, OrderState.ACCEPTED.value):
            compare("order", o["symbol"], "stray", o["state"], None, False,
                    f"{t}: the paper order is still {o['state']} after the close")
        elif o["state"] == OrderState.FILLED.value and oid not in matched:
            compare("order", o["symbol"], "stray", o["state"], None, False,
                    f"{t}: the paper book {'bought' if o['side'] == 'buy' else 'sold'} it but the shadow book has no "
                    "fill for it")
    # P8, the holdings
    shadow_keys, paper_keys = set(held), set(peod)
    for key in sorted(shadow_keys - paper_keys):
        compare("position", key, "exists", None, held[key][0], False,
                f"{tick(key)}: the shadow book holds it after the close but the paper book does not")
    for key in sorted(paper_keys - shadow_keys):
        compare("position", key, "exists", peod[key]["weight"], None, False,
                f"{tick(key)}: the paper book holds it after the close but the shadow book does not")
    for key in sorted(shadow_keys & paper_keys):
        p = peod[key]
        t = tick(key)
        sw = float(held[key][0])
        ok = abs(float(p["weight"]) - sw) <= WEIGHT_TOL
        compare("position", key, "weight", repr(float(p["weight"])), repr(sw), ok,
                f"{t}: the paper book holds {float(p['weight']):.12g} of its equity in it, the shadow book {sw:.12g}")
        se = entries.get(key)
        compare("position", key, "entry_session", p["entry_session"], se, p["entry_session"] == se,
                f"{t}: the paper book bought it on {p['entry_session']}, the shadow book on {se}")
        if se:
            buy = next((f for f in ledger.fills(se, "CLOSE_BOOK") if f["rule"] == bot_id and f["book"] == "rule"
                        and f["key"] == key and f["side"] == "buy"), None)
            if buy is not None and _positive(buy["price"]):
                ok = _num(p["entry_price"]) is not None and abs(float(p["entry_price"]) - float(buy["price"])) <= MONEY_TOL
                compare("position", key, "entry_price", p["entry_price"], buy["price"], ok,
                        f"{t}: the paper book's entry price {_money(p['entry_price'])} differs from the shadow "
                        f"book's {_money(buy['price'])}")
    # P9, the mark
    if smark is None:
        compare("mark", "", "equity", pmark["equity"] if pmark else None, None, False,
                f"the shadow book has no mark for {day}")
    elif pmark is None:
        compare("mark", "", "equity", None, smark["equity"], False, f"the paper book has no mark for {day}")
    else:
        se = float(smark["equity"])
        ok = abs(float(pmark["equity"]) - se) <= MONEY_TOL
        compare("mark", "", "equity", pmark["equity"], se, ok,
                f"the paper book's equity {_money(pmark['equity'])} differs from the shadow book's {_money(se)}")
        scash = se * (1.0 - sum(float(v[0]) for v in held.values()))
        ok = abs(float(pmark["cash"]) - scash) <= MONEY_TOL
        compare("mark", "", "cash", pmark["cash"], scash, ok,
                f"the paper book's cash {_money(pmark['cash'])} differs from the shadow book's {_money(scash)}")
    ok = not differences
    with book.tx() as con:
        con.execute("DELETE FROM parity WHERE session=? AND bot_id=?", (day, bot_id))
        con.executemany("INSERT OR REPLACE INTO parity VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)
        book._event(con, "PARITY", epoch=epoch, session=day, bot_id=bot_id,
                    detail={"ok": ok, "differences": differences[:20], "rows": len(rows)})
    return {"ok": ok, "differences": differences, "rows": len(rows)}


def parity_failed(book: PaperBook, *, bot_id: str, epoch, session, why: str) -> dict:
    """The parity result when the paper book of a session could not be written at all."""
    day = _day(session)
    differences = [why]
    try:
        with book.tx() as con:
            con.execute("DELETE FROM parity WHERE session=? AND bot_id=?", (day, bot_id))
            con.execute("INSERT OR REPLACE INTO parity VALUES (?, ?, ?, 'mark', '', 'written', NULL, NULL, 0)",
                        (day, int(epoch), bot_id))
            book._event(con, "PARITY", epoch=int(epoch), session=day, bot_id=bot_id,
                        detail={"ok": False, "differences": differences, "rows": 1})
    except Exception:  # noqa: BLE001 - the file itself may be what failed
        pass
    return {"ok": False, "differences": differences, "rows": 1}
