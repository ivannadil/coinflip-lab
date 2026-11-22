"""Central risk manager and the allocator. The property that matters most: risk can
shrink or block an order, and can never make one bigger."""
import math

import pytest

from qlab.execution.broker import TIF, Order, Position, Side, client_order_id
from qlab.portfolio import allocator
from qlab.portfolio.risk import BotRiskView, RiskContext, RiskLimits, RiskManager

RM = RiskManager(RiskLimits())


def ctx(**kw):
    base = dict(session="2026-11-23", phase="PRE_OPEN", is_session=True, data_fresh=True, before_cutoff=True,
                kill=False, portfolio_equity=10_000.0, portfolio_gross=0.0)
    base.update(kw)
    return RiskContext(**base)


def view(**kw):
    base = dict(bot_id="b1", stage="paper", cash=2_000.0, equity=2_000.0, positions={})
    base.update(kw)
    return BotRiskView(**base)


def buy(qty=10.0, ref=100.0, sym="SPY"):
    return Order(client_order_id("b1", "2026-11-23", "PRE_OPEN", sym), "b1", "2026-11-23", "PRE_OPEN", sym,
                 Side.BUY, qty, TIF.OPG, ref, 1.0, 1.0)


def sell(qty=10.0, ref=100.0, sym="SPY", sell_all=False):
    return Order(client_order_id("b1", "2026-11-23", "PRE_OPEN", sym), "b1", "2026-11-23", "PRE_OPEN", sym,
                 Side.SELL, qty, TIF.OPG, ref, 0.0, 0.0, sell_all=sell_all)


def test_a_normal_buy_passes_every_check():
    d = RM.check(buy(), view(), ctx())
    assert d.approved and d.qty == 10.0 and all(d.checks.values()) and d.reasons == []


@pytest.mark.parametrize("override, word", [
    (dict(is_session=False), "closed"),
    (dict(data_fresh=False), "stale"),
    (dict(before_cutoff=False), "cutoff"),
    (dict(kill=True), "kill"),
    (dict(day_pnl_frac=-0.0125), "daily loss"),
    (dict(portfolio_review=True), "review"),
    (dict(pnl_measurable=False), "cannot be measured"),
    (dict(mode="live"), "paper"),
    (dict(existing_order_ids={client_order_id("b1", "2026-11-23", "PRE_OPEN", "SPY")}), "already exists"),
])
def test_each_halt_blocks_a_new_entry(override, word):
    d = RM.check(buy(), view(), ctx(**override))
    assert not d.approved and d.qty == 0.0
    assert word in d.reason.lower()


def test_exits_stay_open_when_entries_are_halted():
    held = view(positions={"SPY": 10.0}, cash=0.0)
    for halt in (dict(kill=True), dict(day_pnl_frac=-0.05), dict(portfolio_review=True), dict(pnl_measurable=False)):
        assert RM.check(sell(), held, ctx(**halt)).approved
    assert RM.check(sell(), view(positions={"SPY": 10.0}, risk_suspended=True), ctx()).approved
    # but stale data or a closed market stops everything
    assert not RM.check(sell(), held, ctx(data_fresh=False)).approved
    assert not RM.check(sell(), held, ctx(is_session=False)).approved


def test_stage_rules():
    assert RM.check(buy(), view(stage="control"), ctx()).approved
    for stage in ("suspended", "retired"):
        assert not RM.check(buy(), view(stage=stage), ctx()).approved
        assert RM.check(sell(), view(stage=stage, positions={"SPY": 10.0}), ctx()).approved
    for stage in ("shadow", "incubator", ""):
        assert not RM.check(buy(), view(stage=stage), ctx()).approved
        assert not RM.check(sell(), view(stage=stage, positions={"SPY": 10.0}), ctx()).approved
    assert not RM.check(buy(), view(risk_suspended=True), ctx()).approved


def test_no_short_selling():
    assert not RM.check(sell(), view(positions={}), ctx()).approved
    d = RM.check(sell(qty=15.0), view(positions={"SPY": 10.0}), ctx())
    assert d.approved and d.qty == 10.0                               # cut to what is held
    again = RM.check(sell(qty=4.0), view(positions={"SPY": 10.0}, pending_sell_qty={"SPY": 10.0}), ctx())
    assert not again.approved                                         # already being sold this phase


def test_no_leverage_inside_the_sleeve_reduces_the_order():
    d = RM.check(buy(qty=30.0), view(cash=2_000.0), ctx())            # asks for 3,000 with 2,000 of cash
    assert d.approved and math.isclose(d.qty, 20.0)
    with_sell = RM.check(buy(qty=30.0), view(cash=0.0, pending_sell_value=1_500.0), ctx())
    assert with_sell.approved and math.isclose(with_sell.qty, 15.0)   # may use this phase's sale proceeds
    spent = RM.check(buy(qty=5.0), view(cash=2_000.0, pending_buy_value=2_000.0), ctx())
    assert not spent.approved and "cash" in spent.reason


def test_gross_exposure_cap_reduces_then_blocks():
    c = ctx(portfolio_equity=10_000.0, portfolio_gross=9_500.0)
    d = RM.check(buy(qty=10.0), view(cash=5_000.0), c)                # only 500 of room
    assert d.approved and math.isclose(d.qty, 5.0)
    full = RM.check(buy(qty=10.0), view(cash=5_000.0), ctx(portfolio_gross=10_000.0))
    assert not full.approved and "gross" in full.reason
    freed = RM.check(buy(qty=10.0), view(cash=5_000.0), ctx(portfolio_gross=10_000.0, portfolio_pending_sells=1_000.0))
    assert freed.approved and freed.qty == 10.0


def test_risk_never_increases_an_order():
    for q in (0.5, 3.0, 19.0, 500.0):
        for cash in (10.0, 400.0, 5_000.0):
            d = RM.check(buy(qty=q), view(cash=cash), ctx(portfolio_gross=4_000.0))
            assert d.qty <= q + 1e-12


def test_bad_orders_are_rejected():
    assert not RM.check(buy(qty=0.0), view(), ctx()).approved
    assert not RM.check(buy(ref=0.0), view(), ctx()).approved
    assert not RM.check(buy(ref=float("nan")), view(), ctx()).approved
    assert not RM.check(buy(qty=0.001), view(), ctx()).approved       # ten cents: under the minimum order


def test_capital_fraction_is_capped():
    assert RM.capital_fraction(0.20) == (0.20, False)
    assert RM.capital_fraction(0.60) == (0.25, True)
    assert math.isclose(RM.sleeve_funding(0.60), 2_500.0)
    with pytest.raises(ValueError):
        RiskLimits.from_dict({"max_gross_exposure": 2.0})             # leverage is not configurable
    assert RiskLimits.from_dict({"virtual_equity": 5000, "unknown_key": 1}).virtual_equity == 5000.0


def test_drawdown_ladder():
    assert RiskManager.drawdown_state(0.01, 0.06, 0.10) == ("ok", 1.0)
    assert RiskManager.drawdown_state(0.06, 0.06, 0.10) == ("halved", 0.5)
    assert RiskManager.drawdown_state(0.12, 0.06, 0.10) == ("suspended", 0.0)
    assert RiskManager.drawdown_state(0.50, None, None) == ("ok", 1.0)   # no ladder configured
    assert RM.portfolio_needs_review(0.05) and not RM.portfolio_needs_review(0.049)
    assert RM.daily_loss_hit(-0.01) and not RM.daily_loss_hit(-0.009) and not RM.daily_loss_hit(None)


# ------------------------------------------------------------------ allocator
def plan(desired, positions=None, mult=1.0, equity=2_000.0, prices=None):
    return allocator.plan_orders("b1", "2026-11-23", "PRE_OPEN", TIF.OPG, desired, mult, equity, positions or {},
                                 prices or {"SPY": 100.0, "TLT": 50.0}, cash_buffer=0.005)


def pos(sym, qty, w=1.0, sw=1.0):
    return {sym: Position("b1", sym, qty, 100.0, w, sw)}


def test_fresh_entry_is_sized_from_the_weight_with_a_small_cash_buffer():
    orders, rows = plan({"SPY": 1.0})
    (o,) = orders
    assert o.side is Side.BUY and math.isclose(o.qty, 2_000.0 * 0.995 / 100.0) and o.target_weight == 1.0
    assert rows[0]["action"] == "buy" and rows[0]["order_id"] == o.client_order_id


def test_unchanged_weight_means_no_order_even_after_prices_drift():
    orders, rows = plan({"SPY": 1.0}, pos("SPY", 19.9), prices={"SPY": 140.0})
    assert orders == [] and rows[0]["action"] == "hold"
    assert plan({"SPY": 0.0})[0] == [] and plan({})[0] == []


def test_exit_sells_everything_and_goes_first():
    orders, _ = plan({"SPY": 0.0, "TLT": 1.0}, pos("SPY", 19.9))
    assert [(o.side, o.symbol) for o in orders] == [(Side.SELL, "SPY"), (Side.BUY, "TLT")]
    assert orders[0].sell_all and orders[0].qty == 19.9
    leftover, _ = plan({"TLT": 0.0}, pos("SPY", 5.0))                 # held symbol the strategy no longer lists
    assert len(leftover) == 1 and leftover[0].sell_all


def test_risk_cut_shrinks_now_but_a_restored_limit_never_tops_up():
    cut, _ = plan({"SPY": 1.0}, pos("SPY", 20.0, w=1.0, sw=1.0), mult=0.5)
    assert len(cut) == 1 and cut[0].side is Side.SELL and math.isclose(cut[0].qty, 10.0)
    assert cut[0].target_weight == 0.5 and cut[0].strategy_weight == 1.0
    restored, rows = plan({"SPY": 1.0}, pos("SPY", 10.0, w=0.5, sw=1.0), mult=1.0)
    assert restored == [] and "no top-up" in rows[0]["note"]
    assert plan({"SPY": 1.0}, mult=7.0)[0][0].target_weight == 1.0    # a multiplier above 1 is ignored


def test_weight_change_between_two_nonzero_values_trades_the_difference():
    orders, _ = plan({"SPY": 0.5}, pos("SPY", 19.9, w=1.0, sw=1.0))
    (o,) = orders
    assert o.side is Side.SELL and math.isclose(o.qty, 19.9 - 0.5 * 2_000.0 * 0.995 / 100.0)
    up, _ = plan({"SPY": 1.0}, pos("SPY", 5.0, w=0.5, sw=0.5))
    assert up[0].side is Side.BUY and math.isclose(up[0].qty, 19.9 - 5.0)


def test_missing_price_sends_nothing():
    orders, rows = plan({"XYZ": 1.0})
    assert orders == [] and rows[0]["action"] == "no_price"
    orders, rows = plan({"SPY": 1.0}, prices={"SPY": float("nan")})
    assert orders == [] and rows[0]["action"] == "no_price"
    orders, _ = plan({"SPY": float("nan"), "TLT": -0.3})              # garbage weights count as zero
    assert orders == []
