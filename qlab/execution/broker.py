"""Order, fill and broker contracts shared by the local simulator and the optional
paper-broker adapter. Paper trading only: there is no live implementation of this
interface in the project, on purpose.

Order lifecycle (every arrow is a row in the events table):

    SIGNAL -> RISK_CHECK -> PROPOSED -> ACCEPTED -> FILLED | PARTIAL | EXPIRED | CANCELLED
                                     -> REJECTED
                                                -> POSITION_UPDATE
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
from typing import Protocol


class OrderState(str, Enum):
    PROPOSED = "PROPOSED"
    REJECTED = "REJECTED"
    ACCEPTED = "ACCEPTED"
    FILLED = "FILLED"
    PARTIAL = "PARTIAL"
    EXPIRED = "EXPIRED"
    CANCELLED = "CANCELLED"


OPEN_STATES = (OrderState.PROPOSED, OrderState.ACCEPTED)


class Side(str, Enum):
    BUY = "buy"
    SELL = "sell"


class TIF(str, Enum):
    """Auction orders only: opening auction or closing auction."""
    OPG = "opg"
    CLS = "cls"


def client_order_id(bot_id: str, session: str, phase: str, symbol: str) -> str:
    """Deterministic id: the same bot, session, phase and symbol always give the same
    id, so running a phase twice cannot create a second order."""
    return f"{bot_id}:{session}:{phase}:{symbol}"


@dataclass
class Order:
    client_order_id: str
    bot_id: str
    session: str             # YYYY-MM-DD
    phase: str               # PRE_OPEN or PRE_CLOSE
    symbol: str
    side: Side
    qty: float
    tif: TIF
    ref_price: float         # price used for sizing when the order was made
    strategy_weight: float   # weight the strategy asked for
    target_weight: float     # weight after risk scaling (what the position should be)
    sell_all: bool = False   # exit the whole position whatever its size turns out to be
    state: OrderState = OrderState.PROPOSED
    reason: str = ""
    filled_qty: float = 0.0
    fill_price: float | None = None   # effective price per share, costs included
    raw_price: float | None = None    # the official auction print
    cost: float = 0.0                 # dollars of modelled trading cost
    gap_qty: float = 0.0              # shares wanted but not obtained (rounding, cash)
    created_at: str = ""
    updated_at: str = ""

    @property
    def value(self) -> float:
        return float(self.qty * self.ref_price)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["side"], d["tif"], d["state"] = self.side.value, self.tif.value, self.state.value
        return d


@dataclass
class Fill:
    order_id: str
    bot_id: str
    session: str
    symbol: str
    side: Side
    qty: float
    price: float          # effective, costs included
    raw_price: float      # official auction print
    cost: float
    realized_pnl: float   # for sells: against average cost; 0 for buys
    ts: str
    tif: TIF = TIF.OPG

    def to_dict(self) -> dict:
        d = asdict(self)
        d["side"], d["tif"] = self.side.value, self.tif.value
        return d


@dataclass
class Position:
    bot_id: str
    symbol: str
    qty: float
    avg_price: float
    target_weight: float = 0.0     # effective weight in force (after risk scaling)
    strategy_weight: float = 0.0   # the strategy's own weight behind it
    realized_pnl: float = 0.0


class Broker(Protocol):
    """What the tick needs from a broker. Implemented by execution.sim.SimBroker
    (the book of record) and, at net level, by execution.alpaca_paper.AlpacaPaper."""

    def submit(self, order: Order) -> Order: ...

    def cancel(self, client_order_id: str) -> Order | None: ...

    def positions(self, bot_id: str | None = None) -> dict: ...

    def cash(self, bot_id: str | None = None) -> float: ...

    def equity(self, prices: dict[str, float] | None = None, bot_id: str | None = None) -> float: ...

    def open_orders(self, session: str | None = None, tif: TIF | None = None) -> list[Order]: ...
