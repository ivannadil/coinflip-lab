"""Local paper broker: fills, costs, cash discipline, restart safety. Plus the
offline guards of the optional Alpaca paper adapter. No network anywhere."""
import math

import pytest

from qlab.backtest.engine import CostModel
from qlab.execution.alpaca_paper import PAPER_URL, AlpacaPaper, AlpacaPaperError, MirrorOrder
from qlab.execution.broker import TIF, Order, OrderState, Side, client_order_id
from qlab.execution.sim import PORTFOLIO, RESERVE, SimBroker

COST = CostModel(half_spread_bps=0.5, slippage_bps=1.0)   # 1.5 bps per side
C = 1.5e-4


def make(tmp_path, **kw):
    return SimBroker(tmp_path / "paper.db", 10_000.0, COST, **kw)


def order(bot="b1", session="2026-11-23", phase="PRE_OPEN", sym="SPY", side=Side.BUY, qty=10.0, tif=TIF.OPG,
          ref=100.0, w=1.0, sell_all=False):
    return Order(client_order_id(bot, session, phase, sym), bot, session, phase, sym, side, qty, tif, ref, w, w,
                 sell_all=sell_all)


def test_starts_with_virtual_equity_in_reserve(tmp_path):
    b = make(tmp_path)
    assert b.reserve() == 10_000.0 and b.cash() == 10_000.0 and b.equity() == 10_000.0
    assert b.fund_bot("b1", 2_000.0)
    assert b.cash("b1") == 2_000.0 and b.reserve() == 8_000.0 and b.equity() == 10_000.0
    assert not b.fund_bot("b1", 2_000.0)            # already funded
    assert not b.fund_bot("b2", 9_000.0)            # reserve cannot cover it
    assert not b.fund_bot(RESERVE, 1.0) and not b.fund_bot(PORTFOLIO, 1.0)


def test_buy_at_open_pays_the_cost_and_sell_at_close_receives_less(tmp_path):
    b = make(tmp_path)
    b.fund_bot("b1", 2_000.0)
    b.submit(order(qty=10.0))
    (f,) = b.fill_auction("2026-11-23", TIF.OPG, {"SPY": 100.0})
    assert f.raw_price == 100.0 and math.isclose(f.price, 100.0 * (1 + C))
    assert math.isclose(f.cost, 10 * 100.0 * C)
    assert math.isclose(b.cash("b1"), 2_000.0 - 10 * 100.0 * (1 + C))
    pos = b.positions("b1")["SPY"]
    assert pos.qty == 10.0 and math.isclose(pos.avg_price, 100.0 * (1 + C)) and pos.target_weight == 1.0

    b.submit(order(phase="PRE_CLOSE", side=Side.SELL, qty=10.0, tif=TIF.CLS, w=0.0, sell_all=True))
    (g,) = b.fill_auction("2026-11-23", TIF.CLS, {"SPY": 101.0})
    assert math.isclose(g.price, 101.0 * (1 - C))
    assert math.isclose(g.realized_pnl, 10 * (101.0 * (1 - C) - 100.0 * (1 + C)))
    assert b.positions("b1") == {}
    assert math.isclose(b.cash("b1"), 2_000.0 + g.realized_pnl)
    assert math.isclose(b.equity(), 10_000.0 + g.realized_pnl)


def test_only_the_matching_auction_fills(tmp_path):
    b = make(tmp_path)
    b.fund_bot("b1", 2_000.0)
    b.submit(order(tif=TIF.CLS, phase="PRE_CLOSE"))
    assert b.fill_auction("2026-11-23", TIF.OPG, {"SPY": 100.0}) == []
    assert b.fill_auction("2026-11-24", TIF.CLS, {"SPY": 100.0}) == []      # wrong session
    assert len(b.fill_auction("2026-11-23", TIF.CLS, {"SPY": 100.0})) == 1


def test_sells_fill_before_buys_so_a_rotation_works(tmp_path):
    b = make(tmp_path)
    b.fund_bot("b1", 1_000.0)
    b.submit(order(sym="SPY", qty=9.9))
    b.fill_auction("2026-11-23", TIF.OPG, {"SPY": 100.0})
    assert b.cash("b1") < 20.0                       # almost fully invested
    b.submit(order(session="2026-11-24", sym="TLT", qty=9.8, ref=100.0))               # buy listed first
    b.submit(order(session="2026-11-24", sym="SPY", side=Side.SELL, qty=9.9, w=0.0, sell_all=True))
    fills = b.fill_auction("2026-11-24", TIF.OPG, {"SPY": 100.0, "TLT": 100.0})
    assert [f.side for f in fills] == [Side.SELL, Side.BUY]
    assert set(b.positions("b1")) == {"TLT"} and b.cash("b1") >= 0


def test_buy_is_cut_down_when_the_sleeve_cannot_pay(tmp_path):
    b = make(tmp_path)
    b.fund_bot("b1", 1_000.0)
    b.submit(order(qty=10.0, ref=100.0))
    (f,) = b.fill_auction("2026-11-23", TIF.OPG, {"SPY": 105.0})     # gapped up: 10 shares now cost 1050
    o = b.get_order(f.order_id)
    assert o.state is OrderState.PARTIAL and f.qty < 10.0 and o.gap_qty > 0
    assert abs(b.cash("b1")) < 1e-6 and b.cash("b1") >= -1e-9         # spent it all, never negative


def test_one_bot_cannot_spend_another_bots_cash(tmp_path):
    b = make(tmp_path)
    b.fund_bot("b1", 500.0)
    b.fund_bot("b2", 5_000.0)
    b.submit(order(bot="b1", qty=40.0, ref=100.0))
    (f,) = b.fill_auction("2026-11-23", TIF.OPG, {"SPY": 100.0})
    assert f.qty < 5.0 and math.isclose(b.cash("b2"), 5_000.0)


def test_whole_share_mode_rounds_down_and_reports_the_gap(tmp_path):
    b = make(tmp_path, fractional=False)
    b.fund_bot("b1", 2_000.0)
    o = b.submit(order(qty=3.7))
    assert o.state is OrderState.ACCEPTED and o.qty == 3.0 and math.isclose(o.gap_qty, 0.7)
    tiny = b.submit(order(sym="TLT", qty=0.4))
    assert tiny.state is OrderState.REJECTED and "whole share" in tiny.reason
    (f,) = b.fill_auction("2026-11-23", TIF.OPG, {"SPY": 100.0, "TLT": 100.0})
    assert f.qty == 3.0


def test_same_order_id_cannot_be_submitted_twice(tmp_path):
    b = make(tmp_path)
    b.fund_bot("b1", 5_000.0)
    first = b.submit(order(qty=5.0))
    again = b.submit(order(qty=50.0))                 # same bot, session, phase, symbol => same id
    assert again.client_order_id == first.client_order_id and again.qty == 5.0
    assert len(b.orders(session="2026-11-23")) == 1
    assert len(b.fill_auction("2026-11-23", TIF.OPG, {"SPY": 100.0})) == 1
    assert b.fill_auction("2026-11-23", TIF.OPG, {"SPY": 100.0}) == []      # a second pass fills nothing
    assert b.submit(order(qty=5.0)).state is OrderState.FILLED             # and a third submit changes nothing
    assert b.positions("b1")["SPY"].qty == 5.0
    _, is_new = b.record(order(qty=5.0))
    assert not is_new


def test_cancel_and_expire(tmp_path):
    b = make(tmp_path)
    b.fund_bot("b1", 5_000.0)
    b.submit(order(sym="SPY"))
    b.submit(order(sym="TLT"))
    assert b.cancel(client_order_id("b1", "2026-11-23", "PRE_OPEN", "SPY")).state is OrderState.CANCELLED
    assert b.fill_auction("2026-11-23", TIF.OPG, {"SPY": 100.0}) == []       # cancelled; TLT has no price
    expired = b.expire_open("2026-11-23", "not filled by the end of the session")
    assert [o.symbol for o in expired] == ["TLT"] and expired[0].state is OrderState.EXPIRED
    assert b.open_orders() == [] and b.positions() == {}
    assert b.cancel("no-such-order") is None


def test_no_short_selling(tmp_path):
    b = make(tmp_path)
    b.fund_bot("b1", 5_000.0)
    b.submit(order(qty=5.0))
    b.fill_auction("2026-11-23", TIF.OPG, {"SPY": 100.0})
    b.submit(order(phase="PRE_CLOSE", side=Side.SELL, qty=8.0, tif=TIF.CLS, w=0.0))     # more than held
    (f,) = b.fill_auction("2026-11-23", TIF.CLS, {"SPY": 100.0})
    assert f.qty == 5.0 and b.positions("b1") == {}
    b.submit(order(session="2026-11-24", side=Side.SELL, qty=1.0, w=0.0))               # nothing held
    assert b.fill_auction("2026-11-24", TIF.OPG, {"SPY": 100.0}) == []
    assert b.get_order(client_order_id("b1", "2026-11-24", "PRE_OPEN", "SPY")).state is OrderState.EXPIRED


def test_lifecycle_is_recorded_in_order(tmp_path):
    b = make(tmp_path)
    b.fund_bot("b1", 5_000.0)
    o = order(qty=5.0)
    b.record(o)
    b.submit(o)
    b.fill_auction("2026-11-23", TIF.OPG, {"SPY": 100.0})
    kinds = [e["kind"] for e in b.events(order_id=o.client_order_id)]
    assert kinds == ["PROPOSED", "ACCEPTED", "FILLED", "POSITION_UPDATE"]
    rej = order(sym="TLT")
    b.record(rej)
    assert b.reject(rej, "kill switch is on").state is OrderState.REJECTED
    assert [e["kind"] for e in b.events(order_id=rej.client_order_id)] == ["PROPOSED", "REJECTED"]
    assert b.submit(rej).state is OrderState.REJECTED            # a rejected order cannot be revived


def test_dividend_goes_to_whoever_held_at_the_previous_close_once(tmp_path):
    b = make(tmp_path)
    b.fund_bot("b1", 5_000.0)
    b.submit(order(qty=10.0))
    b.fill_auction("2026-11-23", TIF.OPG, {"SPY": 100.0})
    b.snapshot_eod("2026-11-23", {"SPY": 100.0})
    cash = b.cash("b1")
    assert b.credit_dividends("2026-11-23", {"SPY": 1.5}) == []          # no earlier close on record
    got = b.credit_dividends("2026-11-24", {"SPY": 1.5, "TLT": 9.9})
    assert len(got) == 1 and math.isclose(got[0]["amount"], 15.0)
    assert math.isclose(b.cash("b1"), cash + 15.0)
    assert b.credit_dividends("2026-11-24", {"SPY": 1.5}) == []          # second call credits nothing
    assert math.isclose(b.cash("b1"), cash + 15.0)


def test_end_of_day_snapshot_and_drawdown(tmp_path):
    b = make(tmp_path)
    b.fund_bot("b1", 2_000.0)
    b.submit(order(qty=10.0))
    b.fill_auction("2026-11-23", TIF.OPG, {"SPY": 100.0})
    s1 = b.snapshot_eod("2026-11-23", {"SPY": 110.0})
    assert math.isclose(s1["bots"]["b1"]["equity"], b.cash("b1") + 1_100.0)
    assert math.isclose(s1["portfolio"]["equity"], 10_000.0 + 10 * (110.0 - 100.0 * (1 + C)))
    s2 = b.snapshot_eod("2026-11-24", {"SPY": 99.0})
    assert math.isclose(s2["bots"]["b1"]["pnl_day"], -110.0)
    dd = b.drawdown("b1")
    assert math.isclose(dd["hwm"], s1["bots"]["b1"]["equity"]) and dd["dd"] > 0.05
    again = b.snapshot_eod("2026-11-24", {"SPY": 99.0})                  # idempotent
    assert math.isclose(again["bots"]["b1"]["pnl_day"], -110.0)
    assert [s for s, _ in b.history(PORTFOLIO)] == ["2026-11-23", "2026-11-24"]


def test_state_survives_a_restart(tmp_path):
    b = make(tmp_path)
    b.fund_bot("b1", 2_000.0)
    b.submit(order(qty=10.0))
    b.close()
    b2 = SimBroker(tmp_path / "paper.db", 99_999.0, COST)               # a different config value must not rewrite history
    assert b2.virtual_equity == 10_000.0 and b2.is_funded("b1")
    assert len(b2.open_orders(session="2026-11-23")) == 1
    assert len(b2.fill_auction("2026-11-23", TIF.OPG, {"SPY": 100.0})) == 1
    b2.close()
    b3 = SimBroker(tmp_path / "paper.db", 10_000.0, COST)
    assert b3.positions("b1")["SPY"].qty == 10.0 and b3.open_orders() == []


def test_release_returns_a_flat_sleeve_to_the_reserve(tmp_path):
    b = make(tmp_path)
    b.fund_bot("b1", 2_000.0)
    b.submit(order(qty=10.0))
    b.fill_auction("2026-11-23", TIF.OPG, {"SPY": 100.0})
    assert not b.release_bot("b1")                                        # still holding
    b.submit(order(phase="PRE_CLOSE", side=Side.SELL, qty=10.0, tif=TIF.CLS, w=0.0, sell_all=True))
    b.fill_auction("2026-11-23", TIF.CLS, {"SPY": 100.0})
    b.snapshot_eod("2026-11-23", {"SPY": 100.0})
    assert b.release_bot("b1") and b.cash("b1") == 0.0 and not b.is_funded("b1")
    assert math.isclose(b.reserve(), b.equity())
    later = b.snapshot_eod("2026-11-24", {"SPY": 100.0})
    assert "b1" not in later["bots"] and b.snapshot("2026-11-24", "b1") is None     # no phantom loss after release
    assert math.isclose(later["portfolio"]["pnl_day"], 0.0, abs_tol=1e-9)


# ------------------------------------------------------------------ Alpaca paper adapter guards (offline)
class FakeResponse:
    def __init__(self, status=200, body=None):
        self.status_code, self._body = status, body

    def json(self):
        return self._body


class FakeTransport:
    def __init__(self, positions=None):
        self.calls, self.positions = [], positions or []

    def __call__(self, method, url, headers=None, json=None, params=None, timeout=None):
        self.calls.append({"method": method, "url": url, "json": json, "headers": headers})
        if url.endswith("/v2/positions"):
            return FakeResponse(200, self.positions)
        if url.endswith("/v2/orders") and method == "POST":
            return FakeResponse(200, {"id": "broker-1", "status": "accepted"})
        return FakeResponse(200, {})


def test_alpaca_adapter_refuses_anything_that_is_not_paper():
    with pytest.raises(AlpacaPaperError):
        AlpacaPaper("PKTESTKEY", "secret", base_url="https://api.alpaca.markets")      # the live endpoint
    with pytest.raises(AlpacaPaperError):
        AlpacaPaper("AKLIVEKEY", "secret")                                              # a live-style key
    with pytest.raises(AlpacaPaperError):
        AlpacaPaper("", "")
    ok = AlpacaPaper("PKTESTKEY", "secret", transport=FakeTransport())
    assert ok.base_url == PAPER_URL
    assert "PKTESTKEY" not in repr(ok) and "secret" not in repr(ok)


def test_alpaca_adapter_is_off_unless_enabled_and_keyed():
    env = {"ALPACA_PAPER_KEY_ID": "PKTESTKEY", "ALPACA_PAPER_SECRET_KEY": "s"}
    off = {"execution": {"alpaca_paper": {"enabled": False, "base_url": PAPER_URL}}}
    on = {"execution": {"alpaca_paper": {"enabled": True, "base_url": PAPER_URL}}}
    assert AlpacaPaper.from_config(off, env=env) is None
    assert AlpacaPaper.from_config(on, env={}) is None
    assert AlpacaPaper.from_config({}, env=env) is None
    assert isinstance(AlpacaPaper.from_config(on, env=env, transport=FakeTransport()), AlpacaPaper)
    live = {"execution": {"alpaca_paper": {"enabled": True, "base_url": "https://api.alpaca.markets"}}}
    with pytest.raises(AlpacaPaperError):
        AlpacaPaper.from_config(live, env=env)
    with pytest.raises(AlpacaPaperError):
        AlpacaPaper.from_config(on, env={"ALPACA_PAPER_KEY_ID": "AKLIVE", "ALPACA_PAPER_SECRET_KEY": "s"})


def test_alpaca_mirror_sends_whole_share_auction_orders_to_the_paper_host_only():
    t = FakeTransport(positions=[{"symbol": "TLT", "qty": "4"}])
    a = AlpacaPaper("PKTESTKEY", "secret", transport=t)
    sent = a.mirror_targets({"SPY": 3.7, "TLT": 0.0, "IEF": 0.4}, "2026-11-23", "PRE_OPEN", "opg")
    by_sym = {m.symbol: m for m in sent}
    assert by_sym["SPY"].qty == 3 and by_sym["SPY"].side == "buy" and math.isclose(by_sym["SPY"].gap, 0.7)
    assert by_sym["TLT"].qty == 4 and by_sym["TLT"].side == "sell"
    assert "IEF" not in by_sym                                         # under one share: nothing to send
    posts = [c for c in t.calls if c["method"] == "POST"]
    assert all(c["url"].startswith(PAPER_URL + "/") for c in t.calls)
    assert all(c["json"]["time_in_force"] == "opg" and c["json"]["type"] == "market" for c in posts)
    assert all(float(c["json"]["qty"]).is_integer() for c in posts)
    skipped = a.submit(MirrorOrder("SPY", "buy", 0, 0.4, "opg", "net:x"))
    assert skipped.status == "skipped"


def test_alpaca_errors_never_contain_the_keys():
    def boom(method, url, **kw):
        raise RuntimeError(f"connection failed with headers {kw.get('headers')}")

    a = AlpacaPaper("PKSECRETKEYID", "TOPSECRET", transport=boom)
    with pytest.raises(AlpacaPaperError) as err:
        a.account()
    assert "PKSECRETKEYID" not in str(err.value) and "TOPSECRET" not in str(err.value)
    a2 = AlpacaPaper("PKSECRETKEYID", "TOPSECRET", transport=lambda *x, **k: FakeResponse(403, {"m": "no"}))
    with pytest.raises(AlpacaPaperError) as err2:
        a2.positions()
    assert "403" in str(err2.value) and "TOPSECRET" not in str(err2.value)
