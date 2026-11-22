"""Local paper broker: the book of record for every simulated order.

All money here is virtual. The account starts with `virtual_equity` in a reserve;
each bot is given its own sleeve of cash, so one bot can never spend another's.

Fills are deliberately plain and a little pessimistic:
  * auction orders only. "opg" fills at the session's official open, "cls" at the
    official close. No intraday fills, no limit orders yet.
  * every fill pays the CostModel's per-side cost: buys fill higher, sells lower.
  * sells are processed before buys in the same auction, so a rotation works, but a
    buy that the sleeve's cash cannot cover is cut down (PARTIAL) or dropped (EXPIRED).
  * cash dividends are credited on the ex-date to whoever held at the previous close.
  * idle cash earns nothing.

State lives in SQLite, so a restart resumes exactly where the last run stopped.
"""
from __future__ import annotations

import json
import math
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from ..backtest.engine import CostModel
from .broker import OPEN_STATES, TIF, Fill, Order, OrderState, Position, Side

EPS = 1e-9
RESERVE = "__reserve__"
PORTFOLIO = "__portfolio__"

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS cash (account TEXT PRIMARY KEY, amount REAL NOT NULL);
CREATE TABLE IF NOT EXISTS sleeves (bot_id TEXT PRIMARY KEY, funded REAL NOT NULL, funded_at TEXT NOT NULL,
    released_at TEXT);
CREATE TABLE IF NOT EXISTS orders (client_order_id TEXT PRIMARY KEY, bot_id TEXT, session TEXT, phase TEXT,
    symbol TEXT, side TEXT, qty REAL, tif TEXT, ref_price REAL, strategy_weight REAL, target_weight REAL,
    sell_all INTEGER, state TEXT, reason TEXT, filled_qty REAL, fill_price REAL, raw_price REAL, cost REAL,
    gap_qty REAL, created_at TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS fills (id INTEGER PRIMARY KEY AUTOINCREMENT, order_id TEXT, bot_id TEXT, session TEXT,
    symbol TEXT, side TEXT, qty REAL, price REAL, raw_price REAL, cost REAL, realized_pnl REAL, ts TEXT, tif TEXT);
CREATE TABLE IF NOT EXISTS positions (bot_id TEXT, symbol TEXT, qty REAL, avg_price REAL, target_weight REAL,
    strategy_weight REAL, realized_pnl REAL, updated_at TEXT, PRIMARY KEY (bot_id, symbol));
CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, session TEXT, bot_id TEXT,
    order_id TEXT, kind TEXT, detail TEXT);
CREATE TABLE IF NOT EXISTS dividends (session TEXT, bot_id TEXT, symbol TEXT, qty REAL, per_share REAL,
    amount REAL, PRIMARY KEY (session, bot_id, symbol));
CREATE TABLE IF NOT EXISTS positions_eod (session TEXT, bot_id TEXT, symbol TEXT, qty REAL, price REAL,
    PRIMARY KEY (session, bot_id, symbol));
CREATE TABLE IF NOT EXISTS snapshots (session TEXT, account TEXT, equity REAL, cash REAL, positions_value REAL,
    pnl_day REAL, PRIMARY KEY (session, account));
CREATE INDEX IF NOT EXISTS idx_orders_session ON orders (session, tif, state);
CREATE INDEX IF NOT EXISTS idx_events_session ON events (session);
"""

_ORDER_COLS = ("client_order_id", "bot_id", "session", "phase", "symbol", "side", "qty", "tif", "ref_price",
               "strategy_weight", "target_weight", "sell_all", "state", "reason", "filled_qty", "fill_price",
               "raw_price", "cost", "gap_qty", "created_at", "updated_at")


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class SimBroker:
    def __init__(self, db_path: Path | str, virtual_equity: float = 10_000.0, costs: CostModel | None = None,
                 fractional: bool = True, clock=None):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self.costs = costs or CostModel()
        self.fractional = fractional
        self.clock = clock or _utc_now
        row = self.conn.execute("SELECT value FROM meta WHERE key='virtual_equity'").fetchone()
        if row is None:
            with self.conn:
                self.conn.execute("INSERT INTO meta VALUES ('virtual_equity', ?)", (repr(float(virtual_equity)),))
                self.conn.execute("INSERT INTO meta VALUES ('mode', 'paper')")
                self.conn.execute("INSERT INTO cash VALUES (?, ?)", (RESERVE, float(virtual_equity)))
            self.virtual_equity = float(virtual_equity)
        else:
            # the starting balance is fixed when the book is created; config changes do not rewrite history
            self.virtual_equity = float(row["value"])

    def close(self) -> None:
        self.conn.close()

    # ------------------------------------------------------------------ events
    def log_event(self, kind: str, session: str = "", bot_id: str = "", order_id: str = "", **detail) -> None:
        self.conn.execute(
            "INSERT INTO events (ts, session, bot_id, order_id, kind, detail) VALUES (?,?,?,?,?,?)",
            (self.clock(), session, bot_id, order_id, kind, json.dumps(detail, default=str, sort_keys=True)),
        )

    def events(self, session: str | None = None, order_id: str | None = None, kind: str | None = None) -> list[dict]:
        q, args = "SELECT * FROM events WHERE 1=1", []
        for col, val in (("session", session), ("order_id", order_id), ("kind", kind)):
            if val is not None:
                q += f" AND {col}=?"
                args.append(val)
        out = []
        for r in self.conn.execute(q + " ORDER BY id", args):
            d = dict(r)
            d["detail"] = json.loads(d["detail"] or "{}")
            out.append(d)
        return out

    # ------------------------------------------------------------------ cash and sleeves
    def _cash(self, account: str) -> float:
        row = self.conn.execute("SELECT amount FROM cash WHERE account=?", (account,)).fetchone()
        return float(row["amount"]) if row else 0.0

    def _set_cash(self, account: str, amount: float) -> None:
        self.conn.execute("INSERT INTO cash VALUES (?, ?) ON CONFLICT(account) DO UPDATE SET amount=excluded.amount",
                          (account, float(amount)))

    def reserve(self) -> float:
        return self._cash(RESERVE)

    def cash(self, bot_id: str | None = None) -> float:
        if bot_id is not None:
            return self._cash(bot_id)
        return float(self.conn.execute("SELECT COALESCE(SUM(amount), 0) AS s FROM cash").fetchone()["s"])

    def is_funded(self, bot_id: str) -> bool:
        row = self.conn.execute("SELECT released_at FROM sleeves WHERE bot_id=?", (bot_id,)).fetchone()
        return row is not None and row["released_at"] is None

    def funded_amount(self, bot_id: str) -> float:
        row = self.conn.execute("SELECT funded FROM sleeves WHERE bot_id=?", (bot_id,)).fetchone()
        return float(row["funded"]) if row else 0.0

    def fund_bot(self, bot_id: str, amount: float, session: str = "") -> bool:
        """Move cash from the reserve into a bot's sleeve. False when already funded
        or when the reserve cannot cover it (the bot then simply does not trade)."""
        if bot_id in (RESERVE, PORTFOLIO) or amount <= 0 or self.is_funded(bot_id):
            return False
        if amount > self.reserve() + 1e-6:
            with self.conn:
                self.log_event("FUNDING_REFUSED", session, bot_id, amount=amount, reserve=self.reserve())
            return False
        with self.conn:
            self._set_cash(RESERVE, self.reserve() - amount)
            self._set_cash(bot_id, self._cash(bot_id) + amount)
            self.conn.execute(
                "INSERT INTO sleeves VALUES (?,?,?,NULL) ON CONFLICT(bot_id) DO UPDATE SET funded=excluded.funded,"
                " funded_at=excluded.funded_at, released_at=NULL", (bot_id, float(amount), self.clock()))
            self.log_event("FUNDED", session, bot_id, amount=amount)
        return True

    def release_bot(self, bot_id: str, session: str = "") -> bool:
        """Return a flat bot's cash to the reserve (used when a bot is retired)."""
        if not self.is_funded(bot_id) or self.positions(bot_id):
            return False
        with self.conn:
            amount = self._cash(bot_id)
            self._set_cash(RESERVE, self.reserve() + amount)
            self._set_cash(bot_id, 0.0)
            self.conn.execute("UPDATE sleeves SET released_at=? WHERE bot_id=?", (self.clock(), bot_id))
            self.log_event("RELEASED", session, bot_id, amount=amount)
        return True

    def bots(self, include_released: bool = False) -> list[str]:
        q = "SELECT bot_id FROM sleeves" + ("" if include_released else " WHERE released_at IS NULL")
        return [r["bot_id"] for r in self.conn.execute(q + " ORDER BY bot_id")]

    # ------------------------------------------------------------------ positions
    def _position(self, bot_id: str, symbol: str) -> Position:
        r = self.conn.execute("SELECT * FROM positions WHERE bot_id=? AND symbol=?", (bot_id, symbol)).fetchone()
        if r is None:
            return Position(bot_id, symbol, 0.0, 0.0)
        return Position(bot_id, symbol, float(r["qty"]), float(r["avg_price"]), float(r["target_weight"]),
                        float(r["strategy_weight"]), float(r["realized_pnl"]))

    def _save_position(self, p: Position) -> None:
        self.conn.execute(
            "INSERT INTO positions VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(bot_id, symbol) DO UPDATE SET"
            " qty=excluded.qty, avg_price=excluded.avg_price, target_weight=excluded.target_weight,"
            " strategy_weight=excluded.strategy_weight, realized_pnl=excluded.realized_pnl,"
            " updated_at=excluded.updated_at",
            (p.bot_id, p.symbol, p.qty, p.avg_price, p.target_weight, p.strategy_weight, p.realized_pnl, self.clock()))

    def positions(self, bot_id: str | None = None) -> dict:
        """Open positions. One bot: {symbol: Position}. All bots: {(bot_id, symbol): Position}."""
        if bot_id is not None:
            rows = self.conn.execute("SELECT symbol FROM positions WHERE bot_id=? AND qty>? ORDER BY symbol",
                                     (bot_id, EPS))
            return {r["symbol"]: self._position(bot_id, r["symbol"]) for r in rows.fetchall()}
        rows = self.conn.execute("SELECT bot_id, symbol FROM positions WHERE qty>? ORDER BY bot_id, symbol", (EPS,))
        return {(r["bot_id"], r["symbol"]): self._position(r["bot_id"], r["symbol"]) for r in rows.fetchall()}

    def equity(self, prices: dict[str, float] | None = None, bot_id: str | None = None) -> float:
        """Cash plus positions marked at `prices` (average cost when a price is missing)."""
        prices = prices or {}
        if bot_id is not None:
            pos = self.positions(bot_id).values()
            return self._cash(bot_id) + sum(p.qty * float(prices.get(p.symbol, p.avg_price)) for p in pos)
        pos = self.positions().values()
        return self.cash() + sum(p.qty * float(prices.get(p.symbol, p.avg_price)) for p in pos)

    def positions_value(self, prices: dict[str, float] | None = None, bot_id: str | None = None) -> float:
        prices = prices or {}
        pos = self.positions(bot_id).values() if bot_id is not None else self.positions().values()
        return float(sum(p.qty * float(prices.get(p.symbol, p.avg_price)) for p in pos))

    # ------------------------------------------------------------------ orders
    def _row_to_order(self, r: sqlite3.Row) -> Order:
        return Order(
            client_order_id=r["client_order_id"], bot_id=r["bot_id"], session=r["session"], phase=r["phase"],
            symbol=r["symbol"], side=Side(r["side"]), qty=float(r["qty"]), tif=TIF(r["tif"]),
            ref_price=float(r["ref_price"]), strategy_weight=float(r["strategy_weight"]),
            target_weight=float(r["target_weight"]), sell_all=bool(r["sell_all"]), state=OrderState(r["state"]),
            reason=r["reason"] or "", filled_qty=float(r["filled_qty"] or 0.0),
            fill_price=None if r["fill_price"] is None else float(r["fill_price"]),
            raw_price=None if r["raw_price"] is None else float(r["raw_price"]),
            cost=float(r["cost"] or 0.0), gap_qty=float(r["gap_qty"] or 0.0),
            created_at=r["created_at"] or "", updated_at=r["updated_at"] or "")

    def _save_order(self, o: Order) -> None:
        o.updated_at = self.clock()
        if not o.created_at:
            o.created_at = o.updated_at
        d = o.to_dict()
        d["sell_all"] = int(o.sell_all)
        cols = ",".join(_ORDER_COLS)
        marks = ",".join("?" for _ in _ORDER_COLS)
        updates = ",".join(f"{c}=excluded.{c}" for c in _ORDER_COLS if c not in ("client_order_id", "created_at"))
        self.conn.execute(
            f"INSERT INTO orders ({cols}) VALUES ({marks}) ON CONFLICT(client_order_id) DO UPDATE SET {updates}",
            [d[c] for c in _ORDER_COLS])

    def get_order(self, client_order_id: str) -> Order | None:
        r = self.conn.execute("SELECT * FROM orders WHERE client_order_id=?", (client_order_id,)).fetchone()
        return self._row_to_order(r) if r else None

    def orders(self, session: str | None = None, bot_id: str | None = None, state: OrderState | None = None,
               tif: TIF | None = None) -> list[Order]:
        q, args = "SELECT * FROM orders WHERE 1=1", []
        for col, val in (("session", session), ("bot_id", bot_id),
                         ("state", state.value if state else None), ("tif", TIF(tif).value if tif else None)):
            if val is not None:
                q += f" AND {col}=?"
                args.append(val)
        return [self._row_to_order(r) for r in self.conn.execute(q + " ORDER BY created_at, client_order_id", args)]

    def open_orders(self, session: str | None = None, tif: TIF | None = None) -> list[Order]:
        return [o for o in self.orders(session=session, tif=tif) if o.state in OPEN_STATES]

    def record(self, order: Order) -> tuple[Order, bool]:
        """Write a new order as PROPOSED. Returns (order, is_new). An id that already
        exists is returned untouched: this is what makes a re-run harmless."""
        existing = self.get_order(order.client_order_id)
        if existing is not None:
            with self.conn:
                self.log_event("DUPLICATE_IGNORED", order.session, order.bot_id, order.client_order_id,
                               state=existing.state.value)
            return existing, False
        order.state = OrderState.PROPOSED
        with self.conn:
            self._save_order(order)
            self.log_event("PROPOSED", order.session, order.bot_id, order.client_order_id, side=order.side.value,
                           symbol=order.symbol, qty=order.qty, tif=order.tif.value, ref_price=order.ref_price,
                           strategy_weight=order.strategy_weight, target_weight=order.target_weight,
                           sell_all=order.sell_all)
        return order, True

    def reject(self, order: Order, reason: str) -> Order:
        current = self.get_order(order.client_order_id)
        if current is None:
            current, _ = self.record(order)
        if current.state is not OrderState.PROPOSED:
            return current
        current.state, current.reason = OrderState.REJECTED, reason
        with self.conn:
            self._save_order(current)
            self.log_event("REJECTED", current.session, current.bot_id, current.client_order_id, reason=reason)
        return current

    def submit(self, order: Order) -> Order:
        """Accept an order into the book (the risk manager has already said yes).
        Submitting an id that is already past PROPOSED changes nothing."""
        current = self.get_order(order.client_order_id)
        if current is None:
            current, _ = self.record(order)
        if current.state is not OrderState.PROPOSED:
            return current
        current.qty = float(order.qty)   # the risk manager may have reduced it
        if not self.fractional and not current.sell_all:
            whole = math.floor(current.qty + 1e-9)
            current.gap_qty = current.qty - whole
            current.qty = float(whole)
            if whole < 1:
                return self.reject(current, "less than one whole share (whole-share mode)")
        if current.qty <= EPS and not current.sell_all:
            return self.reject(current, "zero quantity")
        current.state = OrderState.ACCEPTED
        with self.conn:
            self._save_order(current)
            self.log_event("ACCEPTED", current.session, current.bot_id, current.client_order_id, qty=current.qty,
                           gap_qty=current.gap_qty)
        return current

    def cancel(self, client_order_id: str) -> Order | None:
        o = self.get_order(client_order_id)
        if o is None or o.state not in OPEN_STATES:
            return o
        o.state, o.reason = OrderState.CANCELLED, "cancelled"
        with self.conn:
            self._save_order(o)
            self.log_event("CANCELLED", o.session, o.bot_id, o.client_order_id)
        return o

    def expire_open(self, session: str, reason: str, tif: TIF | None = None) -> list[Order]:
        out = []
        with self.conn:
            for o in self.open_orders(session=session, tif=tif):
                o.state, o.reason, o.gap_qty = OrderState.EXPIRED, reason, o.qty
                self._save_order(o)
                self.log_event("EXPIRED", o.session, o.bot_id, o.client_order_id, reason=reason)
                out.append(o)
        return out

    # ------------------------------------------------------------------ fills
    def fill_auction(self, session: str, tif: TIF | str, prices: dict[str, float]) -> list[Fill]:
        """Fill every accepted order for this auction at the official print.
        Orders whose symbol has no price stay open (they expire at the end of the day)."""
        tif = TIF(tif)
        accepted = [o for o in self.orders(session=session, tif=tif) if o.state is OrderState.ACCEPTED]
        accepted.sort(key=lambda o: (o.side is Side.BUY, o.created_at, o.client_order_id))   # sells first
        fills: list[Fill] = []
        with self.conn:
            for o in accepted:
                px = prices.get(o.symbol)
                if px is None or not math.isfinite(float(px)) or float(px) <= 0:
                    continue
                f = self._fill_one(o, float(px))
                if f is not None:
                    fills.append(f)
        return fills

    def _fill_one(self, o: Order, px: float) -> Fill | None:
        c = self.costs.side_cost(o.symbol)
        pos = self._position(o.bot_id, o.symbol)
        cash = self._cash(o.bot_id)
        if o.side is Side.BUY:
            eff = px * (1.0 + c)
            afford = max(cash, 0.0) / eff
            if not self.fractional:
                afford = math.floor(afford + 1e-9)
            qty = min(o.qty, afford)
            if qty <= EPS:
                o.state, o.reason, o.gap_qty, o.raw_price = OrderState.EXPIRED, "sleeve has no cash for this buy", o.qty, px
                self._save_order(o)
                self.log_event("EXPIRED", o.session, o.bot_id, o.client_order_id, reason=o.reason)
                return None
            new_qty = pos.qty + qty
            pos.avg_price = (pos.avg_price * pos.qty + eff * qty) / new_qty
            pos.qty = new_qty
            pos.target_weight, pos.strategy_weight = o.target_weight, o.strategy_weight
            self._set_cash(o.bot_id, cash - qty * eff)
            realized = 0.0
            full = qty >= o.qty - 1e-9
        else:
            qty = pos.qty if o.sell_all else min(o.qty, pos.qty)
            if qty <= EPS:
                o.state, o.reason, o.raw_price = OrderState.EXPIRED, "nothing to sell", px
                self._save_order(o)
                self.log_event("EXPIRED", o.session, o.bot_id, o.client_order_id, reason=o.reason)
                return None
            eff = px * (1.0 - c)
            realized = (eff - pos.avg_price) * qty
            self._set_cash(o.bot_id, cash + qty * eff)
            pos.qty -= qty
            pos.realized_pnl += realized
            full = o.sell_all or qty >= o.qty - 1e-9
            if pos.qty <= 1e-9:
                pos.qty, pos.avg_price, pos.target_weight, pos.strategy_weight = 0.0, 0.0, 0.0, 0.0
            else:
                pos.target_weight, pos.strategy_weight = o.target_weight, o.strategy_weight
        o.filled_qty, o.fill_price, o.raw_price, o.cost = qty, eff, px, qty * px * c
        o.gap_qty = o.gap_qty + (0.0 if full else o.qty - qty)
        o.state = OrderState.FILLED if full else OrderState.PARTIAL
        if not full:
            o.reason = "filled what the sleeve's cash covered" if o.side is Side.BUY else "sold what was held"
        fill = Fill(o.client_order_id, o.bot_id, o.session, o.symbol, o.side, qty, eff, px, o.cost, realized,
                    self.clock(), o.tif)
        self._save_order(o)
        self._save_position(pos)
        self.conn.execute(
            "INSERT INTO fills (order_id, bot_id, session, symbol, side, qty, price, raw_price, cost, realized_pnl,"
            " ts, tif) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (fill.order_id, fill.bot_id, fill.session, fill.symbol, fill.side.value, fill.qty, fill.price,
             fill.raw_price, fill.cost, fill.realized_pnl, fill.ts, fill.tif.value))
        self.log_event(o.state.value, o.session, o.bot_id, o.client_order_id, qty=qty, price=eff, raw_price=px,
                       cost=o.cost, gap_qty=o.gap_qty)
        self.log_event("POSITION_UPDATE", o.session, o.bot_id, o.client_order_id, symbol=o.symbol, qty=pos.qty,
                       avg_price=pos.avg_price, cash=self._cash(o.bot_id), realized_pnl=realized)
        return fill

    def fills(self, session: str | None = None, bot_id: str | None = None, limit: int | None = None) -> list[dict]:
        q, args = "SELECT * FROM fills WHERE 1=1", []
        for col, val in (("session", session), ("bot_id", bot_id)):
            if val is not None:
                q += f" AND {col}=?"
                args.append(val)
        q += " ORDER BY id DESC" if limit else " ORDER BY id"
        if limit:
            q += f" LIMIT {int(limit)}"
        return [dict(r) for r in self.conn.execute(q, args)]

    # ------------------------------------------------------------------ dividends and end of day
    def credit_dividends(self, session: str, per_share: dict[str, float]) -> list[dict]:
        """Credit cash dividends with ex-date `session` to holders at the previous close.
        Safe to call twice: each (session, bot, symbol) is credited once."""
        prev = self.conn.execute("SELECT MAX(session) AS s FROM positions_eod WHERE session<?", (session,)).fetchone()["s"]
        if prev is None:
            return []
        out = []
        with self.conn:
            rows = self.conn.execute("SELECT bot_id, symbol, qty FROM positions_eod WHERE session=? AND qty>?",
                                     (prev, EPS)).fetchall()
            for r in rows:
                d = float(per_share.get(r["symbol"], 0.0) or 0.0)
                if not math.isfinite(d) or d <= 0:
                    continue
                done = self.conn.execute("SELECT 1 FROM dividends WHERE session=? AND bot_id=? AND symbol=?",
                                         (session, r["bot_id"], r["symbol"])).fetchone()
                if done:
                    continue
                amount = float(r["qty"]) * d
                self._set_cash(r["bot_id"], self._cash(r["bot_id"]) + amount)
                self.conn.execute("INSERT INTO dividends VALUES (?,?,?,?,?,?)",
                                  (session, r["bot_id"], r["symbol"], float(r["qty"]), d, amount))
                self.log_event("DIVIDEND", session, r["bot_id"], symbol=r["symbol"], per_share=d, amount=amount)
                out.append({"bot_id": r["bot_id"], "symbol": r["symbol"], "amount": amount})
        return out

    def _last_equity(self, account: str, before: str) -> float | None:
        r = self.conn.execute("SELECT equity FROM snapshots WHERE account=? AND session<? ORDER BY session DESC LIMIT 1",
                              (account, before)).fetchone()
        return float(r["equity"]) if r else None

    def snapshot_eod(self, session: str, prices: dict[str, float]) -> dict:
        """Mark every sleeve and the whole account at the official closes. Idempotent."""
        out = {"session": session, "bots": {}}
        with self.conn:
            self.conn.execute("DELETE FROM positions_eod WHERE session=?", (session,))
            total_cash, total_value = self.reserve(), 0.0
            for bot_id in self.bots(include_released=True):
                cash = self._cash(bot_id)
                if not self.is_funded(bot_id) and abs(cash) < EPS and not self.positions(bot_id):
                    continue   # retired and emptied: its history ends at the release
                value = 0.0
                for sym, p in self.positions(bot_id).items():
                    px = float(prices.get(sym, p.avg_price))
                    value += p.qty * px
                    self.conn.execute("INSERT INTO positions_eod VALUES (?,?,?,?,?)", (session, bot_id, sym, p.qty, px))
                equity = cash + value
                prev = self._last_equity(bot_id, session)
                base = prev if prev is not None else self.funded_amount(bot_id)
                self.conn.execute(
                    "INSERT INTO snapshots VALUES (?,?,?,?,?,?) ON CONFLICT(session, account) DO UPDATE SET"
                    " equity=excluded.equity, cash=excluded.cash, positions_value=excluded.positions_value,"
                    " pnl_day=excluded.pnl_day", (session, bot_id, equity, cash, value, equity - base))
                out["bots"][bot_id] = {"equity": equity, "cash": cash, "positions_value": value, "pnl_day": equity - base}
                total_cash += cash
                total_value += value
            total = total_cash + total_value
            prev = self._last_equity(PORTFOLIO, session)
            base = prev if prev is not None else self.virtual_equity
            self.conn.execute(
                "INSERT INTO snapshots VALUES (?,?,?,?,?,?) ON CONFLICT(session, account) DO UPDATE SET"
                " equity=excluded.equity, cash=excluded.cash, positions_value=excluded.positions_value,"
                " pnl_day=excluded.pnl_day", (session, PORTFOLIO, total, total_cash, total_value, total - base))
            out["portfolio"] = {"equity": total, "cash": total_cash, "positions_value": total_value,
                                "pnl_day": total - base, "start_equity": base}
        return out

    def history(self, account: str = PORTFOLIO) -> list[tuple[str, float]]:
        rows = self.conn.execute("SELECT session, equity FROM snapshots WHERE account=? ORDER BY session", (account,))
        return [(r["session"], float(r["equity"])) for r in rows]

    def snapshot(self, session: str, account: str = PORTFOLIO) -> dict | None:
        r = self.conn.execute("SELECT * FROM snapshots WHERE session=? AND account=?", (session, account)).fetchone()
        return dict(r) if r else None

    def last_snapshot(self, account: str = PORTFOLIO) -> dict | None:
        r = self.conn.execute("SELECT * FROM snapshots WHERE account=? ORDER BY session DESC LIMIT 1", (account,)).fetchone()
        return dict(r) if r else None

    def drawdown(self, account: str = PORTFOLIO) -> dict:
        """Latest end-of-day equity, its high-water mark, and the drawdown between them."""
        base = self.virtual_equity if account == PORTFOLIO else self.funded_amount(account)
        hist = [e for _, e in self.history(account)]
        if not hist:
            return {"equity": base, "hwm": base, "dd": 0.0}
        hwm = max([base] + hist)
        eq = hist[-1]
        return {"equity": eq, "hwm": hwm, "dd": float(1.0 - eq / hwm) if hwm > 0 else 0.0}
