"""The session state machine, end to end, on synthetic data in a throwaway home.

No network: quotes come from the synthetic cache, data refresh is off, and the
notifier can only write to a file. Times are New York times.
"""
import json
import math
import plistlib
import time
from pathlib import Path

import pandas as pd
import pytest

from qlab.execution.broker import TIF, OrderState, Side
from qlab.execution.sim import PORTFOLIO
from qlab.live import quotes as qmod
from qlab.live import tick as tick_mod
from qlab.live.control import ControlTwin
from qlab.live.paths import Paths

from .live_fixtures import bot, lab, make_settings, ny, write_cache, write_fomc  # noqa: F401

C = 1.5e-4          # default per-side cost: 0.5 bp half-spread + 1 bp slippage
T, T2 = "2026-11-23", "2026-11-24"      # a Monday and Tuesday; Thursday the 26th is Thanksgiving


def overnight(frac=0.2, sym="SPY", **kw):
    return bot("night_spy", "overnight_hold", frac=frac, params={"symbol": sym}, **kw)


def month_end(frac=0.2, sym="SPY", **kw):
    # holds the last 8 sessions of the month: 18 Nov to 30 Nov 2026
    return bot("mew", "month_end_window", frac=frac, params={"symbol": sym, "window": 8}, **kw)


class SkewedQuotes(qmod.ReplayQuotes):
    """Replay quotes with the near-close price of chosen symbols multiplied by a factor."""

    def __init__(self, session, scale: dict, lag_minutes: float = 1.0):
        super().__init__(session, lag_minutes)
        self.scale = scale

    def latest(self, symbols, now):
        out = super().latest(symbols, now)
        for s, k in self.scale.items():
            if s in out:
                out[s].price *= k
        return out


def statuses(lab_, session):
    st = lab_.state()
    try:
        return {p: st.phase_status(session, p) for p in ("PRE_OPEN", "POST_OPEN", "PRE_CLOSE", "POST_CLOSE")}
    finally:
        st.close()


# ---------------------------------------------------------------------- windows
def test_windows_follow_the_exchange_calendar():
    sched = make_settings([]).system["schedule"]
    w = tick_mod.windows(pd.Timestamp(T), sched)
    assert (w["pre_open"][0].strftime("%H:%M"), w["pre_open"][1].strftime("%H:%M")) == ("08:30", "09:18")
    assert w["post_open_from"].strftime("%H:%M") == "09:35"
    assert (w["pre_close"][0].strftime("%H:%M"), w["pre_close"][1].strftime("%H:%M")) == ("15:20", "15:45")
    assert w["close_cutoff"].strftime("%H:%M") == "15:48" and w["post_close_from"].strftime("%H:%M") == "16:10"
    early = tick_mod.windows(pd.Timestamp("2026-11-27"), sched)          # 1 p.m. close
    assert (early["pre_close"][0].strftime("%H:%M"), early["pre_close"][1].strftime("%H:%M")) == ("12:20", "12:45")
    assert early["close_cutoff"].strftime("%H:%M") == "12:48" and early["post_close_from"].strftime("%H:%M") == "13:10"


# ---------------------------------------------------------------------- a normal day
def test_normal_day_runs_each_phase_once_and_books_auction_prices(lab):  # noqa: F811
    write_cache()
    s = make_settings([overnight()])
    outs = lab.day(T, s)
    assert [o["ran"] for o in outs] == [[f"{T}:PRE_OPEN"], [f"{T}:POST_OPEN"], [f"{T}:PRE_CLOSE"], [f"{T}:POST_CLOSE"]]
    assert statuses(lab, T) == dict.fromkeys(("PRE_OPEN", "POST_OPEN", "PRE_CLOSE", "POST_CLOSE"), "DONE")

    b = lab.broker()
    (o,) = b.orders(session=T)
    close_t = lab.raw("SPY", T, "close")
    qty = 2_000.0 * 0.995 / close_t                       # 20% sleeve, 0.5% cash buffer, sized on the near-close quote
    assert o.side is Side.BUY and o.tif is TIF.CLS and o.state is OrderState.FILLED
    assert math.isclose(o.qty, qty) and math.isclose(o.raw_price, close_t) and math.isclose(o.fill_price, close_t * (1 + C))
    assert math.isclose(b.cash("night_spy"), 2_000.0 - qty * close_t * (1 + C))
    assert math.isclose(b.reserve(), 8_000.0)
    snap = b.snapshot(T, PORTFOLIO)
    assert math.isclose(snap["equity"], 10_000.0 - qty * close_t * C)      # the only loss so far is the entry cost
    kinds = [e["kind"] for e in b.events(order_id=o.client_order_id)]
    assert kinds == ["SIGNAL", "RISK_CHECK", "PROPOSED", "ACCEPTED", "FILLED", "POSITION_UPDATE"]
    b.close()

    # next morning the overnight bot sells in the opening auction
    lab.tick(f"{T2} 08:45", s)
    lab.tick(f"{T2} 09:36", s)
    b = lab.broker()
    open_t2 = lab.raw("SPY", T2, "open")
    assert b.positions("night_spy") == {}
    assert math.isclose(b.cash("night_spy"), 2_000.0 - qty * close_t * (1 + C) + qty * open_t2 * (1 - C))
    sell = [x for x in b.orders(session=T2) if x.side is Side.SELL][0]
    assert sell.tif is TIF.OPG and sell.sell_all and math.isclose(sell.raw_price, open_t2)
    b.close()


def test_report_dashboard_and_notifications_are_written_and_labelled_paper(lab):  # noqa: F811
    write_cache()
    s = make_settings([overnight()])
    lab.day(T, s)
    md, js = lab.paths.daily_reports / f"{T}.md", lab.paths.daily_reports / f"{T}.json"
    report = json.loads(js.read_text())
    assert "PAPER TRADING" in md.read_text() and report["label"].startswith("PAPER TRADING")
    assert report["system"]["phases"]["POST_CLOSE"] in ("DONE", "not run")   # written just before the phase is marked
    assert report["portfolio"]["virtual_start"] == 10_000.0 and len(report["trades"]) == 1
    assert report["parity"]["checked"] == 2 and report["parity"]["mismatches"] == []
    assert [b["id"] for b in report["bots"]] == ["night_spy"] and report["controls"] == []
    html = lab.paths.dashboard.read_text()
    assert "PAPER TRADING" in html and "night_spy" in html and "http" not in html.replace("http-equiv", "")
    notes = lab.notifications()
    titles = [n["title"] for n in notes]
    assert any("Pre-open check passed" in t for t in titles) and any("simulated fill" in t for t in titles)
    assert any("Daily paper report" in t for t in titles)
    assert all(n["payload"]["content"].startswith("[PAPER]") and n["delivered"] is False for n in notes)


# ---------------------------------------------------------------------- holidays and early closes
def test_holiday_and_weekend_nothing_happens(lab):  # noqa: F811
    write_cache()
    s = make_settings([overnight()])
    for when in ("2026-11-26 10:00", "2026-11-26 15:30", "2026-11-21 10:00", "2026-11-22 15:30"):
        out = lab.tick(when, s)
        assert out["market"] == "closed" and out["session"] is None and out["ran"] == [] and out["skipped"] == []
    b, st = lab.broker(), lab.state()
    assert b.orders() == [] and st.last_session() is None
    b.close()
    st.close()
    assert [n for n in lab.notifications() if n["severity"] != "INFO"] == []


def test_early_close_day_uses_the_real_close(lab):  # noqa: F811
    write_cache()
    s = make_settings([overnight()])
    day = "2026-11-27"                                   # closes at 13:00
    out = lab.tick(f"{day} 12:30", s)                    # inside 12:20-12:45
    assert f"{day}:PRE_CLOSE" in out["ran"]
    b = lab.broker()
    (o,) = b.orders(session=day)
    assert o.tif is TIF.CLS and o.state is OrderState.ACCEPTED
    b.close()
    assert lab.tick(f"{day} 13:05", s)["ran"] == []      # five minutes after the close: too early to book
    out = lab.tick(f"{day} 13:11", s)
    assert f"{day}:POST_CLOSE" in out["ran"]
    b = lab.broker()
    assert math.isclose(b.orders(session=day)[0].raw_price, lab.raw("SPY", day, "close"))
    b.close()


def test_early_close_day_orders_are_not_sent_after_the_window(lab):  # noqa: F811
    write_cache()
    s = make_settings([overnight()])
    day = "2026-11-27"
    out = lab.tick(f"{day} 12:50", s)                    # the normal-day window (15:20) would be far too late
    assert f"{day}:PRE_CLOSE" in out["skipped"]
    out = lab.tick(f"{day} 15:30", s)                    # a normal day's pre-close time: here the day is over
    assert f"{day}:POST_CLOSE" in out["ran"]
    b = lab.broker()
    assert b.orders() == [] and b.positions() == {}
    b.close()
    assert statuses(lab, day)["PRE_CLOSE"] == "SKIPPED"


def test_with_no_bots_and_no_positions_the_tick_stays_silent(lab):  # noqa: F811
    write_cache()
    s = make_settings([])
    for when in (f"{T} 08:45", f"{T} 09:36", f"{T} 15:30", f"{T} 16:11"):
        out = lab.tick(when, s)
        assert out.get("idle") is True and out["ran"] == [] and out["skipped"] == []
    st = lab.state()
    assert st.last_session() is None and st.flag("last_tick") is not None      # alive, with nothing to do
    st.close()
    assert lab.notifications() == [] and not (lab.paths.daily_reports / f"{T}.md").exists()


# ---------------------------------------------------------------------- restarts, duplicates, locking
def test_restart_mid_session_does_not_duplicate_orders(lab):  # noqa: F811
    write_cache()
    s = make_settings([overnight()])
    lab.tick(f"{T} 15:30", s)
    again = lab.tick(f"{T} 15:35", s)                    # a fresh process, same session
    assert again["ran"] == [] and again["skipped"] == []
    # worst case: the process died after sending the order but before recording that the phase ran
    st = lab.state()
    with st.conn:
        st.conn.execute("DELETE FROM phases WHERE session=? AND phase='PRE_CLOSE'", (T,))
    st.close()
    rerun = lab.tick(f"{T} 15:40", s)
    assert f"{T}:PRE_CLOSE" in rerun["ran"]
    b = lab.broker()
    assert len(b.orders(session=T)) == 1
    b.close()
    lab.tick(f"{T} 16:11", s)
    b = lab.broker()
    assert len(b.fills(session=T)) == 1 and len(b.positions("night_spy")) == 1
    b.close()


def test_only_one_tick_runs_at_a_time(lab):  # noqa: F811
    write_cache()
    s = make_settings([overnight()])
    with tick_mod._lock(lab.paths):
        out = lab.tick(f"{T} 15:30", s)
    assert out.get("busy") is True and out["ran"] == []
    assert f"{T}:PRE_CLOSE" in lab.tick(f"{T} 15:31", s)["ran"]


# ---------------------------------------------------------------------- the real clock
class FakeClock:
    """Stands in for the wall clock on a live run; a test moves `t` to make time pass."""

    def __init__(self, when: str):
        self.t = ny(when)

    def __call__(self):
        return self.t


def live_tick(lab_, settings, quotes=None, started=None):
    """A run the way the scheduler starts one: no `now`, so the tick reads the (fake) clock itself."""
    from qlab.notify.discord import Notifier

    q = quotes if quotes is not None else qmod.ReplayQuotes(pd.Timestamp(T))
    return tick_mod.tick(paths=lab_.paths, settings=settings, quotes=q, refresh=None,
                         notifier=Notifier(lab_.paths, env={}), started=started)


def test_a_run_that_is_slow_to_start_acts_on_the_real_time(lab, monkeypatch):  # noqa: F811
    # 2026-11-23: a run launched at 15:11 took 13 minutes to get going, still believed it was 15:11,
    # and did nothing; no other run started before 15:50, so the closing window passed.
    write_cache()
    s = make_settings([overnight()])
    clock = FakeClock(f"{T} 15:11")
    monkeypatch.setattr(tick_mod, "_wall_clock", clock)
    real_build = tick_mod.build_runtime

    def slow_build(*a, **kw):
        clock.t = ny(f"{T} 15:24")                     # thirteen minutes pass while the run starts up
        return real_build(*a, **kw)

    monkeypatch.setattr(tick_mod, "build_runtime", slow_build)
    out = live_tick(lab, s)
    assert f"{T}:PRE_CLOSE" in out["ran"] and out["now"].startswith(f"{T}T15:24")
    b = lab.broker()
    (o,) = b.orders(session=T)
    assert o.tif is TIF.CLS and o.state is OrderState.ACCEPTED
    b.close()


def test_a_close_order_is_refused_when_the_cutoff_passes_during_the_phase(lab, monkeypatch):  # noqa: F811
    write_cache()
    s = make_settings([overnight()])
    clock = FakeClock(f"{T} 15:44")                    # inside the window (15:20 to 15:45)
    monkeypatch.setattr(tick_mod, "_wall_clock", clock)

    class SlowQuotes(qmod.ReplayQuotes):
        def latest(self, symbols, now):
            clock.t = ny(f"{T} 15:49")                 # the quotes took five minutes: past the 15:48 cutoff
            return super().latest(symbols, now)

    out = live_tick(lab, s, quotes=SlowQuotes(pd.Timestamp(T)))
    detail = out["detail"][f"{T}:PRE_CLOSE"]
    assert detail["orders"] == 0 and detail["rejected"] == 1
    b = lab.broker()
    (o,) = b.orders(session=T)
    assert o.state is OrderState.REJECTED and "cutoff" in o.reason
    b.close()


def test_a_slow_run_warns_once_a_day_and_a_quick_one_says_nothing(lab, monkeypatch):  # noqa: F811
    write_cache()
    s = make_settings([overnight()])
    monkeypatch.setattr(tick_mod, "_wall_clock", FakeClock(f"{T} 11:00"))      # nothing is due at 11:00
    quick = live_tick(lab, s)
    assert quick["seconds"] < tick_mod.SLOW_TICK_SECONDS
    assert not [n for n in lab.notifications() if "Slow tick" in n["title"]]
    for _ in range(2):
        assert live_tick(lab, s, started=time.time() - 13 * 60)["seconds"] >= 13 * 60
    slow = [n for n in lab.notifications() if "Slow tick" in n["title"]]
    assert len(slow) == 1 and slow[0]["severity"] == "WARNING" and "13 minutes" in slow[0]["title"]


def test_the_scheduler_job_runs_often_at_app_priority():
    tpl = Path(__file__).resolve().parents[1] / "ops" / "launchd" / "com.coinfliplab.tick.plist.template"
    job = plistlib.loads(tpl.read_text().replace("__REPO__", "/tmp/lab").encode())
    assert job["ProcessType"] == "Interactive"         # Background let one run take 13 minutes (2026-11-23)
    assert job["StartInterval"] <= 120                 # about twelve runs inside each 25-minute order window


def test_refuses_any_mode_but_paper(lab, monkeypatch):  # noqa: F811
    write_cache()
    live = make_settings([overnight()], execution={"mode": "live"})
    with pytest.raises(SystemExit):
        lab.tick(f"{T} 15:30", live)
    import qlab.config as config

    monkeypatch.setattr(config, "EXECUTION_MODE", "live")
    with pytest.raises(SystemExit):
        lab.tick(f"{T} 15:30", make_settings([overnight()]))
    monkeypatch.setattr(config, "EXECUTION_MODE", "paper")
    # a non-paper broker URL in the config stops the system even with paper-looking keys
    lab.paths.env_file.write_text("ALPACA_PAPER_KEY_ID=PKTESTONLY\nALPACA_PAPER_SECRET_KEY=x\n")
    bad = make_settings([overnight()], execution={"alpaca_paper": {"enabled": True, "base_url": "https://api.alpaca.markets"}})
    with pytest.raises(SystemExit):
        lab.tick(f"{T} 15:30", bad)
    b = lab.broker()
    assert b.orders() == []
    b.close()


# ---------------------------------------------------------------------- failing closed
def test_stale_data_fails_closed_at_the_open(lab):  # noqa: F811
    write_cache(end="2026-11-19")                        # Friday the 20th is missing
    s = make_settings([overnight(), month_end()])
    out = lab.tick(f"{T} 08:45", s)
    assert f"{T}:PRE_OPEN" in out["pending"] and out["ran"] == []
    lab.tick(f"{T} 08:50", s)
    assert statuses(lab, T)["PRE_OPEN"] == "RETRY"
    out = lab.tick(f"{T} 09:25", s)                      # window over: the phase fails for good
    assert f"{T}:PRE_OPEN" in out["skipped"] and statuses(lab, T)["PRE_OPEN"] == "FAILED"
    b = lab.broker()
    assert b.orders() == [] and b.bots() == []
    b.close()
    waiting = [n for n in lab.notifications() if "PRE_OPEN waiting" in n["title"]]
    assert len(waiting) == 1 and waiting[0]["severity"] == "WARNING" and "stale" in waiting[0]["title"]


def test_old_quotes_fail_closed_at_the_close(lab):  # noqa: F811
    write_cache()
    s = make_settings([overnight()])
    old = qmod.ReplayQuotes(pd.Timestamp(T), quote_lag_minutes=60)      # an hour old; the limit is 15 minutes
    out = lab.tick(f"{T} 15:30", s, quotes=old)
    assert f"{T}:PRE_CLOSE" in out["pending"]
    b = lab.broker()
    assert b.orders() == []
    b.close()
    q = qmod.Quote("SPY", 100.0, ny(f"{T} 15:00"), "test")
    assert not qmod.is_fresh(q, ny(f"{T} 15:30"), 900) and qmod.is_fresh(q, ny(f"{T} 15:10"), 900)
    assert not qmod.is_fresh(qmod.Quote("SPY", float("nan"), ny(f"{T} 15:29"), "t"), ny(f"{T} 15:30"), 900)
    assert not qmod.is_fresh(None, ny(f"{T} 15:30"), 900)


def test_missed_window_is_skipped_never_chased(lab):  # noqa: F811
    write_cache()
    s = make_settings([month_end()])                     # wants to be long from the open
    out = lab.tick(f"{T} 10:00", s)                      # first tick of the day comes after the open
    assert f"{T}:PRE_OPEN" in out["skipped"] and f"{T}:POST_OPEN" in out["ran"]
    lab.tick(f"{T} 10:05", s)
    b = lab.broker()
    assert b.orders() == [] and b.positions() == {}
    b.close()
    assert statuses(lab, T)["PRE_OPEN"] == "SKIPPED"
    skipped = [n for n in lab.notifications() if "PRE_OPEN skipped" in n["title"]]
    assert len(skipped) == 1                             # told once, not every five minutes
    # the bot simply joins at the next auction it is on time for
    assert f"{T}:PRE_CLOSE" in lab.tick(f"{T} 15:30", s)["ran"]
    b = lab.broker()
    assert [o.tif for o in b.orders(session=T)] == [TIF.CLS]
    b.close()


def test_a_close_missed_while_asleep_is_booked_on_the_next_tick(lab):  # noqa: F811
    write_cache()
    s = make_settings([overnight()])
    lab.tick(f"{T} 15:30", s)                            # order is in for the close; then the lid shuts
    out = lab.tick(f"{T2} 08:45", s)                     # next morning
    assert out["ran"] == [f"{T}:POST_CLOSE", f"{T2}:PRE_OPEN"]
    b = lab.broker()
    buy = b.orders(session=T)[0]
    assert buy.state is OrderState.FILLED and math.isclose(buy.raw_price, lab.raw("SPY", T, "close"))
    (sell,) = b.orders(session=T2)                       # and today's decision already knows about the position
    assert sell.side is Side.SELL and sell.tif is TIF.OPG
    assert b.snapshot(T, PORTFOLIO) is not None
    b.close()
    assert (lab.paths.daily_reports / f"{T}.md").exists()


def test_no_new_orders_while_an_earlier_close_is_unbooked(lab):  # noqa: F811
    from qlab import config

    write_cache()
    s = make_settings([overnight(), bot("night_tlt", "overnight_hold", frac=0.2, params={"symbol": "TLT"})])
    lab.tick(f"{T} 15:30", s)                             # both bots have closing orders in; no tick after the close
    spy = config.CACHE / "daily" / "SPY.csv.gz"
    df = pd.read_csv(spy, index_col=0, parse_dates=True)
    df.drop(pd.Timestamp(T)).to_csv(spy, compression="gzip", float_format="%.8f")     # the vendor never delivers SPY's bar
    out = lab.tick(f"{T2} 08:45", s)
    assert f"{T}:POST_CLOSE" in out["pending"] and f"{T2}:PRE_OPEN" in out["pending"] and out["ran"] == []
    b = lab.broker()
    assert b.orders(session=T2) == []                     # TLT's data is fine, but the book is not: nobody trades
    assert all(o.state is OrderState.ACCEPTED for o in b.orders(session=T))
    b.close()
    assert any("is not booked yet" in n["title"] for n in lab.notifications())


# ---------------------------------------------------------------------- stages
def test_shadow_bot_logs_decisions_and_sends_nothing(lab):  # noqa: F811
    write_cache()
    s = make_settings([month_end(stage="shadow")])
    lab.day(T, s)
    b, st = lab.broker(), lab.state()
    assert b.orders() == [] and b.bots() == [] and b.reserve() == 10_000.0
    rows = st.decisions(T)
    assert [(r["phase"], r["segment"], r["action"], r["strategy_weight"]) for r in rows] == [
        ("PRE_OPEN", "day", "shadow", 1.0), ("PRE_CLOSE", "night", "shadow", 1.0)]
    assert all(p["matched"] for p in st.parity(T)) and len(st.parity(T)) == 2
    b.close()
    st.close()
    # the daily report and the digest say what the shadow bot would hold, even though nothing was bought
    report = json.loads((lab.paths.daily_reports / f"{T}.json").read_text())
    (row,) = report["bots"]
    assert row["decided_day"] == "SPY 100%" and row["decided_night"] == "SPY 100%" and row["positions"] == []
    assert "| mew | shadow | SPY 100% | SPY 100% |" in (lab.paths.daily_reports / f"{T}.md").read_text()
    digest = [n for n in lab.notifications() if n["title"].startswith("Daily paper report")][-1]
    held = [f for f in digest["payload"]["embeds"][0]["fields"] if f["name"].startswith("Held overnight")]
    assert held and held[0]["value"] == "mew [shadow]: SPY 100%"


def test_report_stance_wording():
    from qlab.reports.daily import stance

    rows = [{"segment": "day", "symbol": "SPY", "weight": 0.0}, {"segment": "day", "symbol": "IEF", "weight": 1.0},
            {"segment": "night", "symbol": "SPY", "weight": 0.0}, {"segment": "night", "symbol": "IEF", "weight": 0.0}]
    assert stance(rows, "day") == "IEF 100%" and stance(rows, "night") == "flat"
    assert stance([r for r in rows if r["segment"] == "night"], "day") == "no decision logged"   # e.g. a skipped window


def test_control_bots_trade_like_paper_and_are_reported_apart(lab):  # noqa: F811
    write_cache()
    coin = bot("coin_tlt", "coin_flip_control", stage="control", frac=0.1, params={"symbol": "TLT", "p": 1.0, "seed": 3})
    twin = bot("mew_twin", "month_end_window", stage="control", frac=0.1, params={"symbol": "SPY", "window": 8},
               control={"mode": "auto", "seed": 4})
    s = make_settings([month_end(), coin, twin])
    lab.day(T, s)
    report = json.loads((lab.paths.daily_reports / f"{T}.json").read_text())
    assert [b["id"] for b in report["bots"]] == ["mew"]
    assert sorted(b["id"] for b in report["controls"]) == ["coin_tlt", "mew_twin"]
    b = lab.broker()
    assert "TLT" in b.positions("coin_tlt") and "SPY" in b.positions("mew")
    b.close()
    assert "Coin-flip controls" in (lab.paths.daily_reports / f"{T}.md").read_text()


def test_control_twins_are_deterministic_and_use_no_new_information(lab):  # noqa: F811
    from qlab.data.panel import build_panel
    from qlab.strategies import incubator

    write_cache()
    panel = build_panel(["SPY", "IEF"]).truncate("2026-11-20")
    tom = incubator.make("turn_of_month", {"symbol": "SPY"})
    twin = ControlTwin(tom, seed=5)
    assert twin.mode == "shift" and twin.near_close_proxy is False and 5 <= twin.shift <= 62
    p = build_panel(["SPY"]).truncate("2026-11-20")
    wn, wd = tom.weights(p)
    tn, td = twin.weights(p)
    assert tn.equals(wn.shift(twin.shift).fillna(0.0)) and td.sum().sum() > 0
    assert ControlTwin(tom, seed=5).weights(p)[1].equals(td)                     # same seed, same twin
    assert ControlTwin(incubator.make("overnight_hold", {"symbol": "SPY"}), seed=1).mode == "coin"
    reb = ControlTwin(incubator.make("rebalance_flow", {}), seed=2)
    assert reb.mode == "null"
    a, _ = reb.weights(panel)
    b_, _ = reb.weights(panel.extend(1))                                         # one more (empty) day changes no earlier flip
    assert a.equals(b_.iloc[:-1])
    with pytest.raises(ValueError):
        ControlTwin(tom, mode="null").weights(p)                                 # this strategy has no twin of its own


def test_suspended_and_retired_bots_only_exit(lab):  # noqa: F811
    write_cache()
    lab.day(T, make_settings([month_end()]))                                    # long from the open
    lab.day(T2, make_settings([month_end(stage="retired")]))                    # then retired in bots.yaml
    b = lab.broker()
    (exit_order,) = b.orders(session=T2)
    assert exit_order.side is Side.SELL and exit_order.tif is TIF.OPG and exit_order.state is OrderState.FILLED
    assert b.positions() == {} and not b.is_funded("mew")                       # cash went back to the reserve
    assert math.isclose(b.reserve(), b.equity())
    b.close()


# ---------------------------------------------------------------------- risk in the loop
def test_kill_switch_stops_entries_and_flattens(lab):  # noqa: F811
    write_cache()
    s = make_settings([month_end()])
    lab.tick(f"{T} 08:45", s)
    lab.tick(f"{T} 09:36", s)
    b = lab.broker()
    assert "SPY" in b.positions("mew")
    b.close()
    lab.paths.kill_file.write_text("test\n")
    lab.tick(f"{T} 15:30", s)
    lab.tick(f"{T} 16:11", s)
    b, st = lab.broker(), lab.state()
    assert b.positions() == {}
    night = [d for d in st.decisions(T) if d["phase"] == "PRE_CLOSE"][0]
    assert night["strategy_weight"] == 1.0 and night["effective_weight"] == 0.0 and night["action"] == "sell"
    b.close()
    st.close()
    lab.tick(f"{T2} 08:45", s)                           # still on: the strategy wants in, nothing is sent
    b = lab.broker()
    assert b.orders(session=T2) == []
    b.close()
    lab.paths.kill_file.unlink()
    lab.tick(f"{T2} 15:30", s)                           # off again: back in at the next auction
    b = lab.broker()
    (o,) = b.orders(session=T2)
    assert o.side is Side.BUY and o.tif is TIF.CLS
    b.close()


def test_daily_loss_limit_blocks_new_entries_but_not_the_book(lab):  # noqa: F811
    write_cache()
    s = make_settings([month_end(frac=0.25), bot("night_tlt", "overnight_hold", frac=0.25, params={"symbol": "TLT"})])
    lab.tick(f"{T} 08:45", s)
    lab.tick(f"{T} 09:36", s)
    crash = SkewedQuotes(pd.Timestamp(T), {"SPY": 0.90})                 # SPY marked 10% down near the close
    lab.tick(f"{T} 15:30", s, quotes=crash)
    b = lab.broker()
    (rej,) = [o for o in b.orders(session=T) if o.bot_id == "night_tlt"]
    assert rej.state is OrderState.REJECTED and "daily loss" in rej.reason
    assert "SPY" in b.positions("mew")                                   # the loser is not dumped by the halt
    checks = [e for e in b.events(order_id=rej.client_order_id, kind="RISK_CHECK")][0]["detail"]
    assert checks["approved"] is False and checks["checks"]["daily_loss_halt"] is False
    b.close()
    assert any("Daily loss limit reached" in n["title"] for n in lab.notifications())


def test_missing_quote_for_a_held_position_blocks_other_bots_entries(lab):  # noqa: F811
    class NoSpy(qmod.ReplayQuotes):
        def latest(self, symbols, now):
            return {s: q for s, q in super().latest(symbols, now).items() if s != "SPY"}

    write_cache()
    s = make_settings([month_end(frac=0.25), bot("night_tlt", "overnight_hold", frac=0.25, params={"symbol": "TLT"})])
    lab.tick(f"{T} 08:45", s)
    lab.tick(f"{T} 09:36", s)                                             # mew now holds SPY
    lab.tick(f"{T} 15:30", s, quotes=NoSpy(pd.Timestamp(T)))              # and SPY has no quote near the close
    b = lab.broker()
    (rej,) = [o for o in b.orders(session=T) if o.bot_id == "night_tlt"]
    assert rej.state is OrderState.REJECTED and "cannot be measured" in rej.reason
    assert "SPY" in b.positions("mew")
    b.close()


def test_data_refresh_runs_once_per_tick_and_a_failure_blocks_orders(lab):  # noqa: F811
    from qlab.notify.discord import Notifier

    write_cache()
    s = make_settings([overnight()])
    calls = []
    out = tick_mod.tick(ny(f"{T} 15:30"), paths=lab.paths, settings=s, quotes=qmod.ReplayQuotes(pd.Timestamp(T)),
                        refresh=lambda: calls.append(1), notifier=Notifier(lab.paths, env={}))
    assert f"{T}:PRE_CLOSE" in out["ran"]

    def broken():
        calls.append(1)
        raise ConnectionError("vendor down")

    n = len(calls)
    out = tick_mod.tick(ny(f"{T2} 08:45"), paths=lab.paths, settings=s, quotes=qmod.ReplayQuotes(pd.Timestamp(T2)),
                        refresh=broken, notifier=Notifier(lab.paths, env={}))
    assert len(calls) == n + 1                                            # catch-up and pre-open shared one attempt
    assert out["ran"] == [] and f"{T2}:PRE_OPEN" in out["pending"] and f"{T}:POST_CLOSE" in out["pending"]
    b = lab.broker()
    assert b.orders(session=T2) == []                                     # no refresh, no orders
    b.close()


def test_drawdown_ladder_halves_then_a_person_must_clear_a_suspension(lab):  # noqa: F811
    from qlab.live import cli_live

    write_cache(shocks={("SPY", T): -0.03, ("SPY", T2): -0.06})
    s = make_settings([month_end(frac=0.25, dd_halve=0.02, dd_suspend=0.045)])
    lab.day(T, s)                                                         # -3% on the sleeve: halved
    st = lab.state()
    assert st.bot_risk("mew")["state"] == "halved" and st.bot_risk("mew")["size_mult"] == 0.5
    st.close()
    b = lab.broker()
    full = b.positions("mew")["SPY"].qty
    b.close()
    lab.tick(f"{T2} 08:45", s)
    lab.tick(f"{T2} 09:36", s)
    b = lab.broker()
    assert math.isclose(b.positions("mew")["SPY"].qty, full / 2)          # cut in half at the next auction
    b.close()
    lab.tick(f"{T2} 15:30", s)
    lab.tick(f"{T2} 16:11", s)                                            # -6% on the half that is left: past 4.5%
    st = lab.state()
    assert st.bot_risk("mew")["state"] == "suspended" and st.bot_risk("mew")["suspended"] == 1
    st.close()
    assert any(n["severity"] == "CRITICAL" and "suspended" in n["title"] for n in lab.notifications())
    lab.day("2026-11-25", s)
    b, st = lab.broker(), lab.state()
    assert b.positions() == {} and st.bot_risk("mew")["state"] == "suspended"   # flat, and it stays suspended
    b.close()
    st.close()
    assert cli_live.main(["review-clear", "--bot", "mew", "--note", "test"]) == 0
    st = lab.state()
    assert st.bot_risk("mew")["state"] == "ok" and st.bot_risk("mew")["suspended"] == 0
    st.close()


def test_portfolio_drawdown_opens_a_review_that_blocks_entries(lab):  # noqa: F811
    write_cache(shocks={("SPY", T): -0.05})
    s = make_settings([month_end(frac=0.25), bot("night_tlt", "overnight_hold", frac=0.25, params={"symbol": "TLT"})])
    s.limits.portfolio_drawdown_review = 0.01                             # -5% on a quarter of the book is -1.2%
    lab.tick(f"{T} 08:45", s)
    lab.tick(f"{T} 09:36", s)
    lab.tick(f"{T} 16:11", s)
    st = lab.state()
    assert st.flag("portfolio_review") is not None
    st.close()
    lab.tick(f"{T2} 15:30", s)                                            # the overnight bot wants to buy
    b = lab.broker()
    (rej,) = [o for o in b.orders(session=T2) if o.bot_id == "night_tlt"]
    assert rej.state is OrderState.REJECTED and "review" in rej.reason
    b.close()
    assert any(n["severity"] == "CRITICAL" and "review required" in n["title"] for n in lab.notifications())


def test_capital_fraction_is_cut_to_the_cap(lab):  # noqa: F811
    write_cache()
    s = make_settings([month_end(frac=0.60)])
    lab.tick(f"{T} 08:45", s)
    b = lab.broker()
    assert math.isclose(b.funded_amount("mew"), 2_500.0) and math.isclose(b.reserve(), 7_500.0)
    b.close()
    assert any("capital fraction cut" in n["title"] for n in lab.notifications())


def test_whole_share_mode_rounds_down(lab):  # noqa: F811
    write_cache()
    s = make_settings([month_end()], execution={"fractional_shares": False})
    lab.tick(f"{T} 08:45", s)
    b = lab.broker()
    (o,) = b.orders(session=T)
    assert float(o.qty).is_integer() and 0 <= o.gap_qty < 1
    b.close()


# ---------------------------------------------------------------------- dividends and the parity check
def test_dividend_is_credited_on_the_ex_date_and_decisions_still_match(lab):  # noqa: F811
    write_cache(dividends={("SPY", T2): 1.25})
    cond = bot("cond", "conditional_overnight", frac=0.2, params={"symbol": "SPY", "condition": "down_day"})
    s = make_settings([month_end(), cond])
    lab.day(T, s)
    b = lab.broker()
    held = b.positions("mew")["SPY"].qty
    cash = b.cash("mew")
    b.close()
    lab.day(T2, s)
    b, st = lab.broker(), lab.state()
    rows = [dict(r) for r in b.conn.execute("SELECT * FROM dividends WHERE session=? AND bot_id='mew'", (T2,))]
    assert len(rows) == 1 and math.isclose(rows[0]["amount"], held * 1.25)
    assert math.isclose(b.cash("mew"), cash + held * 1.25)
    par = st.parity(T2)
    assert par and all(p["matched"] for p in par)                         # ex-date prices did not fool the near-close bot
    proxies = [p["proxy_bps"] for p in par if p["proxy_bps"] is not None]
    assert proxies and max(abs(x) for x in proxies) < 1e-6
    b.close()
    st.close()


def test_parity_check_catches_a_decision_the_final_data_disagrees_with(lab):  # noqa: F811
    write_cache(shocks={("SPY", T): -0.0005})                             # a slightly down day
    s = make_settings([bot("cond", "conditional_overnight", frac=0.2, params={"symbol": "SPY", "condition": "down_day"})])
    lab.tick(f"{T} 08:45", s)
    lab.tick(f"{T} 09:36", s)
    lab.tick(f"{T} 15:30", s, quotes=SkewedQuotes(pd.Timestamp(T), {"SPY": 1.002}))   # the 3:30 price looked up
    out = lab.tick(f"{T} 16:11", s)
    assert out["detail"][f"{T}:POST_CLOSE"]["parity_mismatches"] == 1
    st = lab.state()
    (night,) = [p for p in st.parity(T) if p["segment"] == "night"]
    assert night["decided"] == 0.0 and night["recomputed"] == 1.0 and not night["matched"]
    assert math.isclose(night["proxy_bps"], 20.0, abs_tol=0.01)
    dec = [d for d in st.decisions(T) if d["phase"] == "PRE_CLOSE"][0]
    assert dec["proxy"] == 1
    st.close()
    assert any("Decision check" in n["title"] and n["severity"] == "WARNING" for n in lab.notifications())


def test_paper_broker_mirror_gets_net_whole_share_orders_for_paper_bots_only(lab):  # noqa: F811
    from qlab.execution.alpaca_paper import PAPER_URL, AlpacaPaper
    from qlab.notify.discord import Notifier

    class Resp:
        def __init__(self, body):
            self.status_code, self._body = 200, body

        def json(self):
            return self._body

    calls = []

    def transport(method, url, headers=None, json=None, params=None, timeout=None):
        calls.append({"method": method, "url": url, "json": json, "params": params})
        if url.endswith("/v2/positions"):
            return Resp([])
        if method == "POST":
            return Resp({"id": "broker-1", "status": "accepted"})
        return Resp({"status": "filled", "filled_avg_price": "101.25"})

    write_cache()
    coin = bot("coin", "coin_flip_control", stage="control", frac=0.25, params={"symbol": "TLT", "p": 1.0, "seed": 3})
    s = make_settings([month_end(frac=0.25), coin])
    rt = tick_mod.build_runtime(lab.paths, s, quotes=qmod.ReplayQuotes(pd.Timestamp(T)), refresh=None,
                                notifier=Notifier(lab.paths, env={}))
    rt.mirror = AlpacaPaper("PKTESTONLY", "x", transport=transport)
    try:
        tick_mod._tick_locked(rt, ny(f"{T} 08:45"))
        posts = [c for c in calls if c["method"] == "POST"]
        assert len(posts) == 1 and posts[0]["url"] == PAPER_URL + "/v2/orders"       # the control bot is not mirrored
        body = posts[0]["json"]
        b = rt.broker
        sim_qty = b.orders(session=T, bot_id="mew")[0].qty
        assert body["symbol"] == "SPY" and body["side"] == "buy" and body["time_in_force"] == "opg"
        assert int(body["qty"]) == math.floor(sim_qty) and body["client_order_id"] == f"net:{T}:PRE_OPEN:SPY"
        tick_mod._tick_locked(rt, ny(f"{T} 09:36"))
        (row,) = rt.state.mirror_rows(T)
        assert row["status"] == "filled" and row["fill_price"] == 101.25 and 0 <= row["gap"] < 1
    finally:
        rt.close()


# ---------------------------------------------------------------------- replay
def test_replay_runs_in_a_sandbox_and_leaves_the_real_book_alone(lab):  # noqa: F811
    write_cache()
    write_fomc(["2026-11-24"])
    bots = [bot("tom", "turn_of_month", frac=0.2, params={"symbol": "SPY"}),
            bot("fomc", "event_day", frac=0.2, params={"symbol": "TLT", "events": "fomc"}),
            month_end()]
    out = tick_mod.replay(T, to="2026-11-25", bots=bots, fresh=True)
    assert [d["session"] for d in out["sessions"]] == [T, T2, "2026-11-25"]
    assert all(len(d["ran"]) == 4 and not d["skipped"] and not d["failed"] and not d["pending"] for d in out["sessions"])
    sandbox = Paths.sandboxed("replay")
    assert out["paper_db"] == str(sandbox.paper_db) and sandbox.paper_db.exists()
    for day in (T, T2, "2026-11-25"):
        assert (sandbox.daily_reports / f"{day}.md").exists() and (sandbox.daily_reports / f"{day}.json").exists()
    assert sandbox.notifications.exists() and sandbox.dashboard.exists()
    assert "sandbox" in (sandbox.daily_reports / f"{T}.md").read_text()
    assert not lab.paths.paper_db.exists() and not lab.paths.notifications.exists()   # the real book was never opened
    report = json.loads((sandbox.daily_reports / f"{T2}.json").read_text())
    fomc = [b for b in report["bots"] if b["id"] == "fomc"][0]
    assert fomc["closed_trades"] == 1                                    # in at Monday's close, out at Tuesday's
    assert report["parity"]["mismatches"] == []
    with pytest.raises(ValueError):
        tick_mod.replay(T, bots=bots, paths=lab.paths)                   # never against the real book
    again = tick_mod.replay(T, bots=bots, fresh=True)                    # --fresh starts the sandbox over
    assert len(again["sessions"]) == 1


def test_status_and_kill_commands(lab, capsys):  # noqa: F811
    from qlab.live import cli_live

    write_cache()
    assert cli_live.main(["status"]) == 0
    text = capsys.readouterr().out
    assert "PAPER TRADING" in text and "none configured" in text
    for label in ("now:", "today:", "last tick:", "data through:", "alerts:", "scheduler:", "disk free:"):
        assert label in text                                             # the facts the daily check-ins read
    assert cli_live.main(["kill", "--reason", "test"]) == 0 and lab.paths.kill_file.exists()
    assert cli_live.main(["unkill"]) == 0 and not lab.paths.kill_file.exists()
    assert cli_live.main(["dashboard"]) == 0 and lab.paths.dashboard.exists()
    assert cli_live.main(["report"]) == 1                                # nothing on record yet


def test_status_shows_each_bots_ladder_and_decisions(lab, capsys):  # noqa: F811
    from qlab.live import cli_live
    from qlab.live.settings import load as load_settings

    write_cache()
    lab.paths.config_dir.mkdir(parents=True, exist_ok=True)
    (lab.paths.config_dir / "bots.yaml").write_text(
        "bots:\n- id: mew\n  strategy: month_end_window\n  params: {symbol: SPY, window: 8}\n  stage: shadow\n"
        "  capital_fraction: 0.2\n  dd_halve: 0.06\n  dd_suspend: 0.10\n")
    lab.day(T, load_settings(lab.paths), times=("08:45", "09:36"))       # the morning only: no night decision yet
    assert cli_live.main(["status"]) == 0
    text = capsys.readouterr().out
    assert "mew  [shadow]  month_end_window" in text
    assert "drawdown 0.0% (halves at 6.0%, suspended at 10.0%), risk ok, flat" in text
    assert f"rules asked for on {T}: open to close SPY 100%; overnight no decision logged" in text
    assert f"last session:  {T}  PRE_OPEN=DONE, POST_OPEN=DONE, PRE_CLOSE=-, POST_CLOSE=-" in text
    assert "for SPY (" in text and "alerts:        none on record" in text    # a clean morning records no alert


def test_status_calendar_lines():
    from qlab.live import cli_live
    from qlab.live.settings import DEFAULT_SYSTEM

    sched = DEFAULT_SYSTEM["schedule"]
    lines, expected = cli_live._calendar_lines(ny("2026-11-23 08:45"), sched)
    assert lines[0] == "now:           2026-11-23 08:45 New York"
    assert "trading session, open 09:30, close 16:00" in lines[1] and "early close" not in lines[1]
    assert expected == pd.Timestamp("2026-11-20")                        # before the close, Friday's bar is the latest due
    _, expected = cli_live._calendar_lines(ny("2026-11-23 16:09"), sched)
    assert expected == pd.Timestamp("2026-11-20")                        # the close is not due to be booked yet
    _, expected = cli_live._calendar_lines(ny("2026-11-23 16:10"), sched)
    assert expected == pd.Timestamp("2026-11-23")                        # from the post-close phase on, today's bar is due
    lines, expected = cli_live._calendar_lines(ny("2026-11-26 10:00"), sched)        # Thanksgiving
    assert "market closed (next session 2026-11-27)" in lines[1] and expected == pd.Timestamp("2026-11-25")
    lines, expected = cli_live._calendar_lines(ny("2026-11-27 13:10"), sched)        # early close, 13:00
    assert "close 13:00" in lines[1] and "early close" in lines[1] and expected == pd.Timestamp("2026-11-27")
    lines, expected = cli_live._calendar_lines(ny("2026-11-21 23:00"), sched)        # a Saturday
    assert "market closed (next session 2026-11-23)" in lines[1] and expected == pd.Timestamp("2026-11-20")


def test_status_data_alert_and_age_lines(lab):  # noqa: F811
    from qlab.live import cli_live

    write_cache(end="2026-11-20")
    tlt = make_settings([bot("me", "month_end_window", stage="shadow", params={"symbol": "TLT", "window": 3})])
    assert "2026-11-20 for TLT (current)" in cli_live._data_line(tlt, pd.Timestamp("2026-11-20"))
    assert "BEHIND: the last completed session is 2026-11-23" in cli_live._data_line(tlt, pd.Timestamp("2026-11-23"))
    qqq = make_settings([bot("x", "month_end_window", params={"symbol": "QQQ"})])
    assert "MISSING for QQQ" in cli_live._data_line(qqq, pd.Timestamp("2026-11-20"))
    assert "no bot symbols" in cli_live._data_line(make_settings([]), pd.Timestamp("2026-11-20"))

    state = lab.state()
    try:
        assert cli_live._alert_lines(state) == ["alerts:        none on record"]
        state.record_alert("2026-11-19", "INFO", "Pre-open check passed, 2026-11-19")
        assert cli_live._alert_lines(state) == ["alerts:        nothing above INFO for 2026-11-19"]
        state.record_alert("2026-11-20", "WARNING", "PRE_OPEN skipped for 2026-11-20")
        state.record_alert("2026-11-20", "ERROR", "Daily report could not be written")
        lines = cli_live._alert_lines(state)
        assert lines[0] == "alerts:        1 ERROR, 1 WARNING for 2026-11-19, 2026-11-20" and len(lines) == 3
        assert lines[1] == "    2026-11-20 WARNING: PRE_OPEN skipped for 2026-11-20"       # oldest first
        state.record_alert("2026-11-23", "INFO", "Pre-open check passed, 2026-11-23")
        state.record_alert("2026-11-24", "INFO", "Pre-open check passed, 2026-11-24")
        assert cli_live._alert_lines(state) == ["alerts:        nothing above INFO for 2026-11-23, 2026-11-24"]
    finally:
        state.close()

    now = ny("2026-11-23 08:45")
    assert cli_live._ago("2026-11-23T08:40:00-05:00", now) == " (5 min ago)"
    assert cli_live._ago("2026-11-22T08:45:00-05:00", now) == " (24.0 h ago)"
    assert cli_live._ago("2026-11-13T08:45:00-05:00", now) == " (10 days ago)"
    assert cli_live._ago(None, now) == "" and cli_live._ago("not a time", now) == ""
    assert cli_live._ago("2026-11-23T09:00:00-05:00", now) == ""        # a time in the future is not an age
