"""Central risk manager. Every order from every bot passes through `check`.

It can do two things to an order: make it smaller, or block it. It can never make
an order bigger, and nothing in this file raises size to win back a loss.

Entries (buys) are held to more checks than exits (sells): a halt should stop new
risk being taken, never trap the book in positions it wants to leave.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, fields

from .. import config
from ..execution.broker import Order, Side

TRADING_STAGES = ("paper", "control")
EXIT_ONLY_STAGES = ("suspended", "retired")


@dataclass
class RiskLimits:
    virtual_equity: float = 10_000.0
    max_bot_capital_fraction: float = 0.25
    max_gross_exposure: float = 1.0
    daily_loss_halt: float = 0.01
    portfolio_drawdown_review: float = 0.05
    min_order_value: float = 1.0

    @classmethod
    def from_dict(cls, d: dict | None) -> "RiskLimits":
        known = {f.name for f in fields(cls)}
        lim = cls(**{k: float(v) for k, v in (d or {}).items() if k in known})
        if lim.virtual_equity <= 0:
            raise ValueError("virtual_equity must be positive")
        if not 0 < lim.max_bot_capital_fraction <= 1:
            raise ValueError("max_bot_capital_fraction must be in (0, 1]")
        if lim.max_gross_exposure > 1.0:
            raise ValueError("max_gross_exposure above 1.0 would be leverage; this lab does not use leverage")
        return lim


@dataclass
class BotRiskView:
    """What the risk manager needs to know about one bot at the moment of the check."""
    bot_id: str
    stage: str
    cash: float
    equity: float
    positions: dict[str, float] = field(default_factory=dict)       # symbol -> shares held
    risk_suspended: bool = False                                    # drawdown ladder says stop
    pending_buy_value: float = 0.0                                  # buys already accepted this phase
    pending_sell_value: float = 0.0                                 # sell proceeds expected this phase
    pending_sell_qty: dict[str, float] = field(default_factory=dict)


@dataclass
class RiskContext:
    """Portfolio-wide state for one phase of one session."""
    session: str
    phase: str
    is_session: bool                # the exchange is open today (holidays excluded)
    data_fresh: bool                # the data the decision used is current
    before_cutoff: bool             # there is still time to enter the auction
    kill: bool                      # var/KILL exists
    portfolio_equity: float
    portfolio_gross: float          # value of all open positions
    portfolio_pending_buys: float = 0.0
    portfolio_pending_sells: float = 0.0
    day_pnl_frac: float | None = None    # today's P&L / start-of-day equity, when it can be measured
    pnl_measurable: bool = True          # False when a held position has no fresh price to mark it with
    portfolio_review: bool = False       # the portfolio drawdown flag is set
    existing_order_ids: set = field(default_factory=set)
    mode: str = "paper"


@dataclass
class RiskDecision:
    approved: bool
    qty: float                  # quantity allowed; never more than was asked for
    checks: dict[str, bool]
    reasons: list[str]

    @property
    def reason(self) -> str:
        return "; ".join(self.reasons)


class RiskManager:
    def __init__(self, limits: RiskLimits | None = None):
        self.limits = limits or RiskLimits()

    # ------------------------------------------------------------------ sizing rules
    def capital_fraction(self, requested: float) -> tuple[float, bool]:
        """(fraction allowed, was it clipped). A bot never gets more than the cap."""
        cap = self.limits.max_bot_capital_fraction
        frac = max(0.0, float(requested))
        return (cap, True) if frac > cap else (frac, False)

    def sleeve_funding(self, requested_fraction: float) -> float:
        return self.capital_fraction(requested_fraction)[0] * self.limits.virtual_equity

    @staticmethod
    def drawdown_state(dd: float, dd_halve: float | None, dd_suspend: float | None) -> tuple[str, float]:
        """Drawdown ladder for one bot: ("ok", 1.0), ("halved", 0.5) or ("suspended", 0.0).
        The thresholds are written down before the bot goes live, from its backtest's
        bootstrap drawdown distribution."""
        if dd_suspend is not None and dd >= dd_suspend:
            return "suspended", 0.0
        if dd_halve is not None and dd >= dd_halve:
            return "halved", 0.5
        return "ok", 1.0

    def portfolio_needs_review(self, dd: float) -> bool:
        return dd >= self.limits.portfolio_drawdown_review

    def daily_loss_hit(self, day_pnl_frac: float | None) -> bool:
        return day_pnl_frac is not None and day_pnl_frac <= -self.limits.daily_loss_halt

    # ------------------------------------------------------------------ the gate
    def check(self, order: Order, bot: BotRiskView, ctx: RiskContext) -> RiskDecision:
        lim = self.limits
        checks: dict[str, bool] = {}
        reasons: list[str] = []
        is_buy = order.side is Side.BUY
        qty = float(order.qty)

        def gate(name: str, passed: bool, why: str) -> None:
            checks[name] = bool(passed)
            if not passed:
                reasons.append(why)

        gate("paper_mode", ctx.mode == "paper" and config.EXECUTION_MODE == "paper",
             "execution mode is not paper")
        gate("market_open_today", ctx.is_session, "the exchange is closed today")
        gate("data_fresh", ctx.data_fresh, "market data is stale or missing")
        gate("order_window", ctx.before_cutoff, "past the order cutoff for this auction")
        gate("not_duplicate", order.client_order_id not in ctx.existing_order_ids,
             "an order with this id already exists")
        price_ok = math.isfinite(order.ref_price) and order.ref_price > 0
        gate("sane_order", price_ok and (qty > 0 or order.sell_all) and math.isfinite(qty),
             "order has no usable price or quantity")
        if bot.stage in TRADING_STAGES:
            gate("stage", True, "")
        elif bot.stage in EXIT_ONLY_STAGES:
            gate("stage", not is_buy, f"bot is {bot.stage}: exits only")
        else:
            gate("stage", False, f"bot stage '{bot.stage}' does not send orders")

        if is_buy:
            gate("kill_switch", not ctx.kill, "kill switch is on: no new entries")
            gate("daily_loss_halt", not self.daily_loss_hit(ctx.day_pnl_frac),
                 f"daily loss limit of {lim.daily_loss_halt:.1%} reached: no new entries today")
            gate("pnl_measurable", ctx.pnl_measurable,
                 "today's P&L cannot be measured (a held position has no fresh price): no new entries")
            gate("portfolio_review", not ctx.portfolio_review,
                 f"portfolio drawdown review is open (limit {lim.portfolio_drawdown_review:.0%})")
            gate("bot_drawdown", not bot.risk_suspended, "bot is suspended by its drawdown limit")
            if price_ok and qty > 0:
                # no leverage inside the sleeve: a buy may use cash plus what this phase's sells will bring in
                available = bot.cash + bot.pending_sell_value - bot.pending_buy_value
                if qty * order.ref_price > available + 1e-9:
                    qty = max(available, 0.0) / order.ref_price
                gate("no_leverage", qty * order.ref_price >= lim.min_order_value,
                     "sleeve has no cash left for this buy")
                # no leverage across the account
                gross_after_others = ctx.portfolio_gross - ctx.portfolio_pending_sells + ctx.portfolio_pending_buys
                room = lim.max_gross_exposure * ctx.portfolio_equity - gross_after_others
                if qty * order.ref_price > room + 1e-9:
                    qty = max(room, 0.0) / order.ref_price
                gate("gross_exposure", qty * order.ref_price >= lim.min_order_value,
                     f"gross exposure would pass {lim.max_gross_exposure:.0%} of equity")
        else:
            held = bot.positions.get(order.symbol, 0.0) - bot.pending_sell_qty.get(order.symbol, 0.0)
            gate("no_short", held > 1e-9, "nothing held to sell (short selling is not allowed)")
            if held > 1e-9 and not order.sell_all and qty > held:
                qty = held   # never sell more than is held

        qty = min(qty, float(order.qty)) if not order.sell_all else float(order.qty)
        return RiskDecision(approved=not reasons, qty=qty if not reasons else 0.0, checks=checks, reasons=reasons)
