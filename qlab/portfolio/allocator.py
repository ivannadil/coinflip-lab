"""Turn a bot's target weights into auction orders.

The rule that keeps live trading equal to the backtest: a position changes only
when its target weight changes. An unchanged weight means no order, however far
prices have drifted (the backtest charges costs on weight changes and nothing else).

Risk scaling (`size_mult`, from the drawdown ladder) is applied here:
  * a lower multiplier shrinks an existing position at once;
  * a higher multiplier is used only for the next fresh entry. An open position is
    never topped up because a drawdown eased.
"""
from __future__ import annotations

import math

from ..execution.broker import TIF, Order, Position, Side, client_order_id

W_EPS = 1e-9


def plan_orders(bot_id: str, session: str, phase: str, tif: TIF, desired: dict[str, float], size_mult: float,
                sleeve_equity: float, positions: dict[str, Position], ref_prices: dict[str, float],
                cash_buffer: float = 0.005, min_order_value: float = 1.0) -> tuple[list[Order], list[dict]]:
    """Returns (orders, decisions). decisions has one row per symbol considered,
    whether or not it produced an order, for the audit trail."""
    size_mult = min(max(float(size_mult), 0.0), 1.0)      # scaling can only reduce
    orders: list[Order] = []
    decisions: list[dict] = []
    for sym in sorted(set(desired) | set(positions)):
        w_s = float(desired.get(sym, 0.0) or 0.0)
        if not math.isfinite(w_s) or w_s < 0:
            w_s = 0.0
        w_eff = w_s * size_mult
        pos = positions.get(sym)
        held = pos.qty if pos else 0.0
        in_force = pos.target_weight if pos else 0.0
        in_force_s = pos.strategy_weight if pos else 0.0
        px = ref_prices.get(sym)
        row = {"symbol": sym, "strategy_weight": w_s, "effective_weight": w_eff, "in_force_weight": in_force,
               "ref_price": px, "action": "hold", "order_id": None, "note": ""}
        decisions.append(row)

        def order(side: Side, qty: float, sell_all: bool = False) -> None:
            o = Order(client_order_id(bot_id, session, phase, sym), bot_id, session, phase, sym, side, float(qty),
                      tif, float(px), w_s, w_eff, sell_all=sell_all)
            orders.append(o)
            row["action"], row["order_id"] = side.value, o.client_order_id

        if held <= W_EPS and w_eff <= W_EPS:
            row["action"] = "flat"
            continue
        if px is None or not math.isfinite(float(px)) or float(px) <= 0:
            row["action"], row["note"] = "no_price", "no reference price: nothing sent"
            continue
        px = float(px)
        if held > W_EPS and w_eff <= W_EPS:                       # exit
            order(Side.SELL, held, sell_all=True)
            continue
        target_qty = w_eff * sleeve_equity * (1.0 - cash_buffer) / px
        if held <= W_EPS:                                          # fresh entry
            if target_qty * px >= min_order_value:
                order(Side.BUY, target_qty)
            else:
                row["note"] = "entry below minimum order value"
            continue
        if abs(w_s - in_force_s) <= W_EPS:                         # strategy unchanged
            if w_eff < in_force - W_EPS and in_force > 0:          # risk cut the size: shrink now
                cut = held * (1.0 - w_eff / in_force)
                if cut * px >= min_order_value:
                    order(Side.SELL, cut)
            elif w_eff > in_force + W_EPS:
                row["note"] = "size limit eased: applies to the next entry, no top-up"
            continue
        delta = target_qty - held                                  # strategy moved between two non-zero weights
        if abs(delta) * px < min_order_value:
            row["note"] = "change below minimum order value"
        elif delta > 0:
            order(Side.BUY, delta)
        else:
            order(Side.SELL, -delta)
    orders.sort(key=lambda o: (o.side is Side.BUY, o.symbol))      # exits first
    return orders, decisions
