"""The stock bot's tests (docs/STOCK-BOT.md section 8). Paper only: no network (a replay provider serves cached
data as it stood at 15:47; Alpaca is never called) and no Discord (a fake notifier records the messages).

The replay runs every session from 2026-07-01 to 2026-11-27 for D06, D08 and D09 with their drafts' params. The bot
starts flat and never chases (the red-team memo, research/reports/league-4/D09-red-team.md): it takes only the
trades a rule opens from its first session on. So the reference is the research engine's weights for the rule on the
research panel with every trade that opened before 2026-07-01 removed, and the replay checks on every session:
  1. the holdings each rule takes for the night are the reference weights;
  2. the shadow ledger's daily return is the engine's daily net return on the reference weights (to 1e-9).
"""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from qlab import cal
from qlab.data import minute
from qlab.research.league import slate
from qlab.stocks import engine, rules
from qlab.stocks import panel as panel_mod
from qlab.stocks.costs import StockCostModel
from qlab.stockbot import bot as sb
from qlab.stockbot import clock, messages
from qlab.stockbot.config import StockBotConfigError, parse

DRAFTS = Path(__file__).resolve().parents[1] / "research" / "drafts" / "league-4"
RULE_IDS = ("D06", "D08", "D09")
FIRST, LAST = "2026-07-01", "2026-11-27"


class FakeNotifier:
    def __init__(self):
        self.sent = []

    def send(self, severity, title, body="", fields=None):
        self.sent.append((severity, title, body))
        return {"delivered": False}


def _runs() -> dict:
    drafts = [{"path": p, "meta": yaml.safe_load(p.read_text().split("---", 2)[1]), "sha": "x"}
              for p in sorted(DRAFTS.glob("D0*.md"))]
    return {r["id"]: (r, str(next(d["path"] for d in drafts if d["meta"]["id"] == r["draft"]))) for r in slate(drafts)}


def _config(ids=RULE_IDS, unproven=("D09",)):
    runs = _runs()
    items = []
    for rid in ids:
        run, card = runs[rid]
        item = {"id": rid, "strategy": run["strategy"], "params": run["params"], "capital_fraction": 1.0 / len(ids),
                "card": card}
        if rid in unproven:
            item.update(proven=False, failed_conditions=["t of at least 3"])
        items.append(item)
    return parse({"stage": "shadow", "capital": 10000.0, "rules": items, "control": {"seed": 11}})


@pytest.fixture(scope="module")
def research():
    try:
        return panel_mod.build_stock_panel("2026-06-01", "2026-12-04", history_from=sb.HISTORY_FROM)
    except (panel_mod.MissingStockData, FileNotFoundError, OSError) as exc:
        pytest.skip(f"the research caches are not stored: {exc}")


@pytest.fixture(scope="module")
def costs():
    return StockCostModel.measured(open_rule="rest_like_close")


@pytest.fixture(scope="module")
def replayed(research, costs, tmp_path_factory):
    """The whole replay, once: a ledger, the messages, and the research engine's weights and returns per rule."""
    root = tmp_path_factory.mktemp("stockbot-replay")
    cfg = _config()
    note = FakeNotifier()
    bot = sb.StockBot(cfg, sb.BotPaths(root), note, sb.ReplayProvider(research), costs=costs)
    sessions = cal.sessions(FIRST, LAST)
    twins_live, sb.LIVE_TWINS = sb.LIVE_TWINS, 40          # the weekly live twins test, smaller in the replay
    try:
        for T in sessions:
            for phase in clock.PHASES:
                res = bot.run_phase(T, phase, clock.times(T)[phase] + pd.Timedelta(minutes=1))
                assert res.get("status") == "DONE", (T, phase, res)
    finally:
        sb.LIVE_TWINS = twins_live
        bot.close()
    ref = {}
    for r in cfg.rules:
        W, N = rules.make(r.strategy, r.params).weights(research.for_rules())
        Wf, Nf = start_flat(W, N, research, FIRST)
        ref[r.id] = {"N": Nf, "N_rule": N, "excess": engine.run(Wf, Nf, research, costs).daily_excess}
    return {"root": root, "cfg": cfg, "notifier": note, "ref": ref, "sessions": sessions}


def start_flat(W, N, panel, first):
    """The rule's weights with every trade that opened before session `first` removed: what a bot that starts flat
    on `first` and takes only the rule's own entries holds."""
    g = engine.make_grid(panel)
    T = engine.checked(W, N, panel, g).copy()
    cut = pd.Timestamp(first)
    for k in range(T.shape[1]):
        held = T[:, k] > 0
        s = 0
        while s < len(held):
            if not held[s]:
                s += 1
                continue
            e = s
            while e + 1 < len(held) and held[e + 1]:
                e += 1
            if panel.days[int(g.tau[s])] < cut:
                T[s:e + 1, k] = 0.0
            s = e + 1
    return engine.from_slots(T, g)


def _ledger(replayed):
    from qlab.stockbot.ledger import Ledger
    return Ledger(Path(replayed["root"]) / "state.db")


# =====================================================================================================================
# 1 and 2. replay equivalence: holdings, then the daily P&L
# =====================================================================================================================
@pytest.mark.parametrize("rule_id", RULE_IDS)
def test_replay_holdings_equal_the_research_weights_on_every_session(replayed, research, rule_id):
    led = _ledger(replayed)
    try:
        checked = 0
        for T in cal.sessions(FIRST, LAST):
            d = research.days.get_loc(T)
            want = pd.Series(replayed["ref"][rule_id]["N"][d], index=research.keys)
            want = want[want > 0].sort_index()
            got = pd.Series({k: v[0] for k, v in led.targets(T, rule_id, "rule").items()}, dtype=float).sort_index()
            assert list(got.index) == list(want.index), (T.date(), sorted(set(got.index) ^ set(want.index))[:6])
            np.testing.assert_array_equal(got.to_numpy(), want.to_numpy())
            checked += 1
        assert checked == len(cal.sessions(FIRST, LAST)) >= 100
    finally:
        led.close()


@pytest.mark.parametrize("rule_id", RULE_IDS)
def test_replay_daily_pnl_equals_the_engines_daily_net_return(replayed, rule_id):
    led = _ledger(replayed)
    try:
        excess = replayed["ref"][rule_id]["excess"]
        worst = 0.0
        equity = None
        for T in cal.sessions(FIRST, LAST):
            m = led.mark(T, rule_id, "rule")
            assert m is not None
            worst = max(worst, abs(m["ret"] - float(excess.loc[T])))
            if equity is not None:                                      # the account also earns the cash rate
                assert abs(m["equity"] - equity * (1 + m["ret"] + m["cash"])) < 1e-6
                assert abs(m["pnl"] - equity * (m["ret"] + m["cash"])) < 1e-6
            equity = m["equity"]
        assert worst < 1e-9
        ctl = [led.mark(T, rule_id, "control") for T in cal.sessions(FIRST, LAST)]
        assert all(c is not None for c in ctl)                           # the coin-flip twin is booked every day
    finally:
        led.close()


def test_the_control_twin_follows_the_rules_trades_in_other_stocks(replayed):
    led = _ledger(replayed)
    try:
        T = pd.Timestamp("2026-11-25")
        for rid in RULE_IDS:
            rule_t = led.targets(T, rid, "rule")
            ctl_t = led.targets(T, rid, "control")
            assert len(ctl_t) == len(rule_t)
            assert sorted(v[2] for v in ctl_t.values()) == sorted(rule_t)        # one twin per rule position
            for k, (night, nxt, pair) in ctl_t.items():
                assert night == rule_t[pair][0] and nxt == rule_t[pair][1]
    finally:
        led.close()


@pytest.mark.parametrize("day", ["2026-09-08", "2026-10-01", "2026-11-27"])
def test_the_decision_panel_built_from_the_files_gives_the_same_holdings(research, day):
    """The full builder path (build_stock_panel(decision_day=...)) on a session after a holiday, the first of a
    month and an early close, against the research engine's weights."""
    T = pd.Timestamp(day)
    live = panel_mod.build_stock_panel(T, sb._future_end(T), history_from=sb.HISTORY_FROM, decision_day=T)
    assert live.meta["decision_day"] == day
    d, dr = live.days.get_loc(T), research.days.get_loc(T)
    runs = _runs()
    for rid in RULE_IDS:
        run = runs[rid][0]
        _, N = rules.make(run["strategy"], run["params"]).weights(live.for_rules())
        _, NR = rules.make(run["strategy"], run["params"]).weights(research.for_rules())
        a = pd.Series(N[d], index=live.keys)
        b = pd.Series(NR[dr], index=research.keys)
        assert a[a > 0].sort_index().equals(b[b > 0].sort_index()), rid
    # nothing after 15:30 is on the decision day, and nothing at all after it
    cut = int(panel_mod.decision_bars(live.n_bars[d:d + 1], 30)[0])
    assert np.isnan(live.C[d]).all() and np.isnan(live.V[d]).all() and np.isnan(live.H[d]).all()
    assert np.isnan(live.o[d, cut:]).all() and np.isnan(live.o[d + 1:]).all() and np.isnan(live.O[d + 1:]).all()
    assert np.isnan(live.ref["XLK"].C[d]) and np.isnan(live.ref["XLK"].o[d, cut:]).all()
    assert np.isfinite(live.O[d][live.U[d] == 1]).mean() > 0.95


# =====================================================================================================================
# 3. fail closed
# =====================================================================================================================
class _Broken(sb.ReplayProvider):
    def __init__(self, research, how):
        super().__init__(research)
        self.how = how

    def decision_panel(self, bot, session, now):
        if self.how == "alpaca":
            from qlab.stockbot.feed import FeedError
            raise FeedError("Alpaca data API answered HTTP 500 after its retries")
        p, report = super().decision_panel(bot, session, now)
        d = int(p.days.get_loc(pd.Timestamp(session)))
        last = int(panel_mod.decision_bars(p.n_bars[d:d + 1], 30)[0]) - 1
        if self.how == "bars":
            uni = np.flatnonzero(p.U[d] == 1)
            gone = uni[: int(0.15 * len(uni)) + 1]
            for name in panel_mod.BAR_FIELDS:
                getattr(p, name)[d, :, gone] = 0.0 if name in panel_mod.BAR_COUNT_FIELDS else np.nan
        if self.how == "fund":
            p.ref["XLE"].o[d, last] = np.nan
        if self.how == "stale_fund":                              # the store lacks yesterday for one fund
            p.ref["XLU"].O[d - 1] = np.nan
            p.ref["XLU"].C[d - 1] = np.nan
        return p, report

    def problems(self, bot, session):
        return ["the exchange calendar and the data disagree about today"] if self.how == "calendar" else []


def _run_days(bot, days):
    for T in days:
        for phase in clock.PHASES:
            bot.run_phase(T, phase, clock.times(pd.Timestamp(T))[phase] + pd.Timedelta(minutes=1))


@pytest.fixture(scope="module")
def ten_days(research, costs, tmp_path_factory):
    """A D09 ledger after ten normal sessions (2026-11-05 to 11-18): the copy every fail-closed case starts from."""
    root = tmp_path_factory.mktemp("ten-days")
    bot = sb.StockBot(_config(("D09",), unproven=()), sb.BotPaths(root), FakeNotifier(), sb.ReplayProvider(research),
                      costs=costs)
    try:
        _run_days(bot, cal.sessions("2026-11-05", "2026-11-18"))
    finally:
        bot.close()
    return root


@pytest.mark.parametrize("how", ["bars", "fund", "stale_fund", "alpaca", "calendar"])
def test_missing_or_stale_data_means_no_new_entries_and_one_alert(research, costs, tmp_path, ten_days, how):
    cfg = _config(("D09",), unproven=())
    note = FakeNotifier()
    shutil.copy(Path(ten_days) / "state.db", tmp_path / "state.db")
    bot = sb.StockBot(cfg, sb.BotPaths(tmp_path), note, sb.ReplayProvider(research), costs=costs)
    try:
        _run_days(bot, ["2026-11-19"])
        held = {k for k, v in bot.ledger.targets("2026-11-19", "D09", "rule").items() if v[1] > 0}
        assert len(held) >= 15
        bot.provider = _Broken(research, how)
        sent_before = len(note.sent)
        T = pd.Timestamp("2026-11-20")
        _run_days(bot, [T])
        after = bot.ledger.targets(T, "D09", "rule")
        assert set(after) <= held                                          # no new entries
        if how in ("bars", "fund", "stale_fund", "calendar"):
            acts = {x["key"]: x["action"] for x in bot.ledger.decisions(T, "D09") if x["book"] == "rule"}
            exits = held - set(after)
            assert all(acts[k] == "sell" for k in exits)                     # the rule's exits are still recorded
            assert any(a == "dropped" for a in acts.values())                # its new entries are not
            assert not any(a == "buy" for a in acts.values())
        else:
            assert set(after) == held                                       # nothing decided: carried
        alerts = [a for a in bot.ledger.alerts() if a["session"] == "2026-11-20"]
        assert len(alerts) == 1 and "no new entries" in alerts[0]["title"]
        if how == "stale_fund":
            assert "XLU's daily file lacks a recent session" in alerts[0]["body"]
        new = note.sent[sent_before:]
        assert sum(1 for m in new if "no new entries" in m[1]) == 1
        assert bot.ledger.phase_status(T, "DECIDE") == "DONE"
        assert bot.ledger.session_record(T)["clean"] is False
        # the day after, its picks are not bought late (never chase): a dropped pick is bought only if the rule, on
        # that day's data, enters it that day
        bot.provider = sb.ReplayProvider(research)
        _run_days(bot, ["2026-11-23"])
        nxt = bot.ledger.targets("2026-11-23", "D09", "rule")
        dropped = {x["key"] for x in bot.ledger.decisions(T, "D09") if x["action"] == "dropped"}
        _, N = rules.make(cfg.rules[0].strategy, cfg.rules[0].params).weights(research.for_rules())
        d1 = research.days.get_loc(pd.Timestamp("2026-11-23"))
        entered = {research.keys[j] for j in np.flatnonzero((N[d1] > 0) & (N[d1 - 1] <= 0))}
        assert (dropped & set(nxt)) <= entered
    finally:
        bot.close()


def test_a_crash_in_the_stock_bot_does_not_stop_the_fund_tick(lab, monkeypatch):  # noqa: F811
    from .live_fixtures import make_settings, write_cache
    from qlab.live import tick as tick_mod

    def boom(now, notifier):
        raise RuntimeError("the stock bot fell over")
    monkeypatch.setattr(tick_mod, "STOCK_BOT", boom)
    write_cache()
    s = make_settings([])
    out = lab.tick("2026-11-25 15:50", s)
    assert out["stockbot"]["error"].startswith("RuntimeError")
    assert out["failed"] == []
    titles = [n["title"] for n in lab.notifications()]
    assert any("Stock bot raised RuntimeError" in t for t in titles)
    out2 = lab.tick("2026-11-25 15:55", s)                                  # one alert a day for the same cause
    assert out2["stockbot"]["error"].startswith("RuntimeError")
    assert sum("Stock bot raised" in n["title"] for n in lab.notifications()) == 1


# =====================================================================================================================
# 4. idempotency
# =====================================================================================================================
def test_running_each_phase_twice_changes_nothing_and_sends_once(research, costs, tmp_path):
    cfg = _config(("D06", "D08"), unproven=())
    note = FakeNotifier()
    bot = sb.StockBot(cfg, sb.BotPaths(tmp_path), note, sb.ReplayProvider(research), costs=costs)
    try:
        days = ["2026-11-23", "2026-11-24"]
        _run_days(bot, days)
        def records():                                                     # the flags table only notes the first run
            return {k: v for k, v in bot.ledger.dump().items() if k != "flags"}
        first, sent = records(), list(note.sent)
        _run_days(bot, days)
        for T in days:                                                     # the tick's path too
            for phase in clock.PHASES:
                bot.run_due(clock.times(pd.Timestamp(T))[phase] + pd.Timedelta(minutes=2))
        assert records() == first
        assert note.sent == sent
        titles = [m[1] for m in sent]
        assert len(titles) == len(set(titles))
    finally:
        bot.close()


# =====================================================================================================================
# 5. times
# =====================================================================================================================
def _ny(text):
    return pd.Timestamp(text, tz=clock.NY)


def test_phase_times_on_full_and_early_close_days_and_across_daylight_saving():
    t = clock.times("2026-11-25")
    assert [t[p].strftime("%H:%M") for p in ("OPEN_BOOK", "DECIDE", "DECIDE_LAST", "CLOSE_BOOK", "REFRESH", "CHECK")] == \
        ["09:50", "15:47", "15:58", "16:20", "16:40", "16:50"]
    e = clock.times("2026-11-27")                                          # the day after Thanksgiving: 13:00 close
    assert [e[p].strftime("%H:%M") for p in ("OPEN_BOOK", "DECIDE", "DECIDE_LAST", "CLOSE_BOOK", "REFRESH", "CHECK")] == \
        ["09:50", "12:47", "12:58", "13:20", "13:40", "13:50"]
    # New York time, whatever the offset to UTC: before and after the clocks change
    assert clock.times("2026-10-30")["DECIDE"].tz_convert("UTC").strftime("%H:%M") == "19:47"
    assert clock.times("2026-11-02")["DECIDE"].tz_convert("UTC").strftime("%H:%M") == "20:47"
    assert clock.times("2026-03-06")["OPEN_BOOK"].tz_convert("UTC").strftime("%H:%M") == "14:50"
    assert clock.times("2026-03-09")["OPEN_BOOK"].tz_convert("UTC").strftime("%H:%M") == "13:50"


def test_what_is_due_and_what_is_skipped():
    done = {}

    def status(s, p):
        return done.get((f"{pd.Timestamp(s):%Y-%m-%d}", p))
    assert clock.due(_ny("2026-11-25 09:40"), lambda s, p: "DONE" if s < pd.Timestamp("2026-11-25") else None) == []
    due = clock.due(_ny("2026-11-25 15:50"), lambda s, p: "DONE" if s < pd.Timestamp("2026-11-25") else None)
    assert [(f"{s:%Y-%m-%d}", p, a) for s, p, a in due] == [("2026-11-25", "OPEN_BOOK", "run"), ("2026-11-25", "DECIDE", "run")]
    late = clock.due(_ny("2026-11-25 15:59"), lambda s, p: "DONE" if s < pd.Timestamp("2026-11-25") or p == "OPEN_BOOK" else None)
    assert [(p, a) for _, p, a in late] == [("DECIDE", "skip")]          # never chased after 15:58
    # the Mac slept through Wednesday's close: on Friday (an early close) the bookkeeping catches up first
    asleep = clock.due(_ny("2026-11-27 09:55"),
                       lambda s, p: "DONE" if s < pd.Timestamp("2026-11-25") or (s == pd.Timestamp("2026-11-25") and p in ("OPEN_BOOK", "DECIDE")) else None)
    assert [(f"{s:%Y-%m-%d}", p, a) for s, p, a in asleep] == [
        ("2026-11-25", "CLOSE_BOOK", "run"), ("2026-11-25", "REFRESH", "run"), ("2026-11-25", "CHECK", "run"),
        ("2026-11-27", "OPEN_BOOK", "run")]
    # a session after a holiday: Monday 2026-09-07 is Labor Day, Tuesday's previous session is Friday 09-04
    after = clock.due(_ny("2026-09-08 09:51"), lambda s, p: "DONE" if s < pd.Timestamp("2026-09-04") else None)
    assert [(f"{s:%Y-%m-%d}", p, a) for s, p, a in after][:4] == [
        ("2026-09-04", "OPEN_BOOK", "run"), ("2026-09-04", "DECIDE", "skip"), ("2026-09-04", "CLOSE_BOOK", "run"),
        ("2026-09-04", "REFRESH", "run")]
    assert ("2026-09-08", "OPEN_BOOK", "run") in [(f"{s:%Y-%m-%d}", p, a) for s, p, a in after]
    assert clock.due(_ny("2026-09-07 12:00"), lambda s, p: "DONE") == []          # the holiday itself: nothing


# =====================================================================================================================
# 6. messages
# =====================================================================================================================
def test_message_texts_are_fixed_and_name_an_unproven_rule():
    cfg = _config(("D08", "D09"))
    d08, d09 = cfg.rules
    assert d09.title == "D09 UNPROVEN (failed these tests in the final: t of at least 3)" and d08.title == "D08"
    sev, title, body = messages.decide("2026-11-25", d09, [("GEV", "fell most against its sector over trading hours")],
                                       [("CRWD", "its holding period ended")], 20, None, cfg.rules)
    assert sev == "INFO"
    assert title == "Stock bot [SHADOW]: D09 UNPROVEN (failed these tests in the final: t of at least 3), decisions for the close, 2026-11-25"
    assert body == ("Buy at the close (1):\n  GEV: fell most against its sector over trading hours\n"
                    "Sell at the close (1):\n  CRWD: its holding period ended\nHolding 20 after the close.\n\n"
                    "D09 is UNPROVEN (failed these tests in the final: t of at least 3).")
    sev, title, body = messages.decide("2026-11-25", d08, [], [], 19, "the sector fund XLE has no bar or open today",
                                       cfg.rules)
    assert sev == "WARNING" and title == "Stock bot [SHADOW]: D08, decisions for the close, 2026-11-25"
    assert body == ("No new entries today: the sector fund XLE has no bar or open today.\n"
                    "No change. Holding 19 after the close.\n\nD09 is UNPROVEN (failed these tests in the final: t of at least 3).")
    assert messages.open_book("2026-11-25", {}, cfg.rules) is None
    sev, title, body = messages.open_book("2026-11-25", {"D08": {"rule": [("AAPL", 190.5)], "control": [("MSFT", 410.0)]}},
                                          cfg.rules)
    assert title == "Stock bot [SHADOW]: sold at the open, 2026-11-25"
    assert body == ("D08: sold 1 at the open: AAPL $190.50\nD08 coin-flip control: sold 1: MSFT $410.00\n\n"
                    "D09 is UNPROVEN (failed these tests in the final: t of at least 3).")
    sev, title, body = messages.close_book("2026-11-25", {"D09": {
        "bought": [("GEV", 600.0)], "sold": [], "pnl": -12.5, "ret": -0.0025, "equity": 4987.5, "control_pnl": 3.0,
        "control_ret": 0.0006, "control_equity": 5003.0, "held": ["GEV", "GOOG"]}}, cfg.rules)
    assert title == "Stock bot [SHADOW]: the close, 2026-11-25"
    assert body == ("D09 UNPROVEN (failed these tests in the final: t of at least 3):\n  bought 1 at the close: GEV $600.00\n"
                    "  today -12.50 dollars (-0.25%), equity $4,987.50; coin-flip control +3.00 (+0.06%), equity "
                    "$5,003.00\n  holding 2: GEV, GOOG\n\nD09 is UNPROVEN (failed these tests in the final: t of at least 3).")
    sev, title, body = messages.alert("WARNING", "no new entries on 2026-11-25", "x.", cfg.rules)
    assert title == "Stock bot [SHADOW]: no new entries on 2026-11-25" and body.endswith("t of at least 3).")


def test_every_message_of_a_replayed_day_is_labelled(replayed):
    day = "2026-11-25"
    led = _ledger(replayed)
    try:
        msgs = led.messages(day)
    finally:
        led.close()
    assert {m["phase"] for m in msgs} >= {"OPEN_BOOK", "DECIDE", "CLOSE_BOOK"}
    for m in msgs:
        assert m["title"].startswith("Stock bot [SHADOW]")
        assert "UNPROVEN (failed these tests in the final: t of at least 3)" in m["title"] + m["body"]
    close = next(m for m in msgs if m["phase"] == "CLOSE_BOOK")
    assert "D06:" in close["body"] and "D08:" in close["body"] and "D09 UNPROVEN" in close["body"]
    assert "coin-flip control" in close["body"]


# =====================================================================================================================
# configuration, the data guard, the commands
# =====================================================================================================================
def test_the_configuration_refuses_what_it_does_not_understand(tmp_path):
    runs = _runs()
    run, card = runs["D08"]
    good = {"id": "D08", "strategy": run["strategy"], "params": run["params"], "capital_fraction": 0.5, "card": card}
    assert parse({"rules": [good]}).rules[0].label == ""
    with pytest.raises(StockBotConfigError, match="differ from its card"):
        parse({"rules": [{**good, "params": {**run["params"], "lead_sessions": 9}}]})
    with pytest.raises(StockBotConfigError, match="sum above 1"):
        parse({"rules": [good, {**good, "id": "D08b", "capital_fraction": 0.6}]})
    with pytest.raises(StockBotConfigError, match="stage"):
        parse({"stage": "live", "rules": []})
    with pytest.raises(StockBotConfigError, match="unknown keys"):
        parse({"rules": [{**good, "orders": True}]})
    with pytest.raises(StockBotConfigError, match="failed_conditions given for a proven rule"):
        parse({"rules": [{**good, "failed_conditions": ["x"]}]})
    unproven = parse({"rules": [{**good, "proven": False, "failed_conditions": ["matched twins p at most 0.05",
                                                                              "t of at least 2"]}]}).rules[0]
    assert unproven.label == "UNPROVEN (failed these tests in the final: matched twins p at most 0.05; t of at least 2)"
    from qlab.stockbot.config import load
    real = load(Path(__file__).resolve().parents[1] / "config" / "stockbot.yaml")    # the owner's fallback: D09 only
    assert real.stage == "shadow" and real.capital == 10000.0 and real.control_seed == 11
    assert [(r.id, r.strategy, r.capital_fraction, r.proven) for r in real.rules] == \
        [("D09", "trading_hours_residual_reversal", 1.0, False)]
    assert real.rules[0].title == ("D09 UNPROVEN (failed these tests in the final: beat its coin-flip twins (p 0.078); "
                                   "t of at least 3 (t 1.44))")


def test_the_data_guard_allows_the_corporate_actions_path_and_nothing_else():
    assert minute._PATH.fullmatch("/v1/corporate-actions")
    assert minute._PATH.fullmatch("/v2/stocks/AAPL/bars")
    for bad in ("/v2/orders", "/v2/account", "/v1/corporate-actions/announcements", "/v1beta1/corporate-actions",
                "/v2/positions"):
        assert not minute._PATH.fullmatch(bad)
    with pytest.raises(minute.MinuteDataError, match="refusing"):
        minute._get("/v2/orders", {})


def test_status_and_promotion_with_an_empty_configuration(tmp_path, capsys):
    from qlab.stockbot.config import BotConfig
    bot = sb.StockBot(BotConfig(), sb.BotPaths(tmp_path), FakeNotifier(), sb.ReplayProvider(None))
    try:
        text = sb.format_status(bot.status())
        assert "stage SHADOW (PAPER: no orders)" in text and "No rules configured" in text
        assert bot.run_due(_ny("2026-11-25 15:50")) == {"ran": [], "skipped": [], "failed": [], "deferred": [],
                                                         "idle": True}
        ok, why = sb.promotion_check(bot, owner_yes=True)
        assert not ok and why.startswith("refused")
    finally:
        bot.close()
    cfg = _config(("D09",))
    bot = sb.StockBot(cfg, sb.BotPaths(tmp_path / "b"), FakeNotifier(), sb.ReplayProvider(None))
    try:
        text = sb.format_status(bot.status())
        assert "D09 UNPROVEN (failed these tests in the final: t of at least 3)" in text
    finally:
        bot.close()


from .live_fixtures import lab  # noqa: E402,F401  (the fund tick's throwaway project home)


# =====================================================================================================================
# the live path itself, with Alpaca's answers served from the research caches (no network)
# =====================================================================================================================
class FakeAlpaca:
    """Answers qlab.data.minute._get's requests from the research caches, in Alpaca's response format, refusing any
    window that ends less than 15 minutes before `now` (the free feed's delay) and recording every path."""

    def __init__(self):
        from qlab.data import stocks
        self.stocks = stocks
        self.now = None
        self.paths = []
        self.no_open = set()              # tickers whose daily bar in progress has no open yet
        self.calls = []
        t = stocks.spells()
        self.keys = set(t["key"])
        self._daily, self._bars, self._events = {}, {}, {}

    def key(self, sym, asof):
        if asof:
            k = f"{sym}_{str(asof).replace('-', '')}"
            if k in self.keys:
                return k
        return sym

    def daily(self, key):
        if key not in self._daily:
            path = self.stocks.DAILY_DIR / f"{key}.csv.gz"
            df = pd.read_csv(path)
            alla = self.stocks.ALL_DIR / f"{key}.csv.gz"
            if alla.exists():
                df = df.merge(pd.read_csv(alla)[["t", "c_all"]], on="t", how="left")
            df["ts"] = pd.to_datetime(df["t"], utc=True, format="ISO8601")
            self._daily[key] = df
        return self._daily[key]

    def __call__(self, path, params, session=None):
        assert minute._PATH.fullmatch(path), path
        self.paths.append(path)
        self.calls.append((path, dict(params)))
        if path == "/v1/corporate-actions":
            return self.actions(params)
        if path == "/v2/stocks/bars":                     # the multi-symbol form: {"bars": {symbol: [bars]}}
            for sym in params["symbols"].split(","):
                minute._symbol(sym)
            return {"bars": {sym: self.rows(sym, params) for sym in params["symbols"].split(",")},
                    "next_page_token": None}
        return {"bars": self.rows(path.split("/")[3], params), "next_page_token": None}

    def rows(self, sym, params):
        key = self.key(sym, params.get("asof"))
        start, end = pd.Timestamp(params["start"]), pd.Timestamp(params["end"])
        assert end <= self.now.tz_convert("UTC") - pd.Timedelta(minutes=15), (sym, params["end"], self.now)
        year = start.tz_convert("America/New_York").year
        if params["timeframe"] == "15Min":
            if key not in self._bars:
                b = self.fund_bars(key, year) if key in panel_mod.FUNDS else (
                    pd.read_csv(self.stocks.BARS15_DIR / key / f"{year}.csv.gz")
                    if (self.stocks.BARS15_DIR / key / f"{year}.csv.gz").exists() else
                    pd.DataFrame(columns=["t", "o", "h", "l", "c", "v", "n", "vw"]))
                b["ts"] = pd.to_datetime(b["t"], utc=True, format="ISO8601")
                self._bars[key] = b
            df = self._bars[key]
        elif key in panel_mod.FUNDS:
            from qlab.data import store
            f = store.load(key)
            idx = f.index.tz_localize("America/New_York").tz_convert("UTC")
            df = pd.DataFrame({"t": idx.strftime("%Y-%m-%dT%H:%M:%SZ"), "o": f["open"].to_numpy(),
                               "h": f["high"].to_numpy(), "l": f["low"].to_numpy(), "c": f["close"].to_numpy(),
                               "v": f["volume"].to_numpy(), "n": 0, "vw": np.nan, "ts": idx})
        else:
            df = self.daily(key)
            col = {"raw": "c", "split": "c_split", "dividend": "c_div", "all": "c_all"}[params["adjustment"]]
            df = df.assign(c=df[col])
            if sym in self.no_open:
                df = df.assign(o=np.nan)
        t = df["ts"]
        rows = df[(t >= start) & (t <= end)]
        return rows[["t", "o", "h", "l", "c", "v", "n", "vw"]].to_dict("records")

    def fund_bars(self, fund, year):
        """A fund's one-minute bars added up into 15-minute bars, as Alpaca's own 15-minute bars are."""
        m = pd.read_csv(minute.MINUTE_DIR / fund / f"{year}.csv.gz")
        t = pd.to_datetime(m["t"], utc=True, format="ISO8601")
        m["k"] = t.dt.floor("15min")
        m["pv"] = m["vw"].fillna(m["c"]) * m["v"]
        g = m.groupby("k")
        out = pd.DataFrame({"o": g["o"].first(), "h": g["h"].max(), "l": g["l"].min(), "c": g["c"].last(),
                            "v": g["v"].sum(), "n": g["n"].sum() if "n" in m else 0, "pv": g["pv"].sum()})
        out["vw"] = out["pv"] / out["v"].where(out["v"] > 0)
        out["t"] = out.index.strftime("%Y-%m-%dT%H:%M:%SZ")
        return out.reset_index(drop=True)[["t", "o", "h", "l", "c", "v", "n", "vw"]]

    def actions(self, params):
        from qlab.stocks import actions as act
        start, end = pd.Timestamp(params["start"]), pd.Timestamp(params["end"])
        out = {"cash_dividends": [], "forward_splits": [], "spin_offs": []}
        for sym in params["symbols"].split(","):
            if sym not in self.keys:
                continue
            if sym not in self._events:
                self._events[sym] = act.corporate_actions(sym, require_spin_offs=False)
            ev = self._events[sym]
            ev = ev[(pd.to_datetime(ev["date"]) >= start) & (pd.to_datetime(ev["date"]) <= end)]
            for r in ev.itertuples():
                day = f"{pd.Timestamp(r.date):%Y-%m-%d}"
                if r.dividend > 0:
                    out["cash_dividends"].append({"symbol": sym, "rate": float(r.dividend), "ex_date": day})
                if r.split != 1:
                    out["forward_splits"].append({"symbol": sym, "new_rate": float(r.split), "old_rate": 1.0, "ex_date": day})
                if r.spin_value > 0:
                    out["spin_offs"].append({"source_symbol": sym, "new_symbol": "X", "ex_date": day})
        return {"corporate_actions": out, "next_page_token": None}


def test_the_live_path_from_alpacas_answers_and_the_bots_cache_gives_the_research_holdings(research, costs, tmp_path,
                                                                                          monkeypatch):
    """The research caches are made to end on 2026-11-20: REFRESH then stores 11-23 and 11-24 in the bot's cache from
    (fake) Alpaca answers, and DECIDE on 11-25 builds its panel from the research caches, the bot's cache and today's
    bars to 15:30. Each rule's holdings must be the research engine's."""
    from qlab.data import stocks
    from qlab.stockbot import feed
    monkeypatch.setattr(feed, "RESEARCH_END", pd.Timestamp("2026-11-20"))
    monkeypatch.setattr(feed, "OVERLAP_FROM", pd.Timestamp("2026-11-09"))
    fake = FakeAlpaca()
    top = stocks.top200()
    november = set(top.loc[top["month"] == "2026-11", "key"])
    monkeypatch.setattr(stocks, "members_on", lambda day, table=None: sorted(november))   # ranking is not tested here
    cfg = _config()
    bot = sb.StockBot(cfg, sb.BotPaths(tmp_path), FakeNotifier(), sb.AlpacaProvider(get=fake), costs=costs)
    try:
        for day in ("2026-11-23", "2026-11-24"):
            fake.now = clock.times(day)["REFRESH"] + pd.Timedelta(minutes=1)
            res = bot.provider.refresh(bot, pd.Timestamp(day), fake.now)
            assert res["error_count"] == 0, res
        assert bot.cache.missing_history("2026-11-25") == []
        T = pd.Timestamp("2026-11-25")
        fake.now = clock.times(T)["OPEN_BOOK"] + pd.Timedelta(minutes=1)
        before = len(fake.paths)
        bot.provider.opens(bot, T, sorted(bot.universe_keys(T)), list(panel_mod.FUNDS), fake.now)
        assert len(fake.paths) - before <= 6                        # OPEN_BOOK's opens: a few requests, not 220
        fake.now = clock.times(T)["DECIDE"] + pd.Timedelta(minutes=2)
        before = len(fake.paths)
        live, report = bot.provider.decision_panel(bot, T, fake.now)
        asked = fake.paths[before:]
        assert report["errors"] == [] and live.meta["panel_source"] == "LiveSource"
        # DECIDE: today's bars for about 200 stocks and the 9 sector funds, and the declared actions, in a handful
        # of requests (at most 170 a minute are allowed)
        assert asked.count("/v2/stocks/bars") <= 4 and asked.count("/v1/corporate-actions") <= 5
        assert len(asked) <= 9 and not any(p.endswith("/bars") and p != "/v2/stocks/bars" for p in asked)
        d, dr = live.days.get_loc(T), research.days.get_loc(T)
        for r in cfg.rules:
            _, N = rules.make(r.strategy, r.params).weights(live.for_rules())
            _, NR = rules.make(r.strategy, r.params).weights(research.for_rules())
            a, b = pd.Series(N[d], index=live.keys), pd.Series(NR[dr], index=research.keys)
            assert a[a > 0].sort_index().equals(b[b > 0].sort_index()), r.id
        # the sessions that came from the bot's cache are the research panel's sessions, for every key the bot keeps
        # (the universe here; a key that left the index and is not held is not downloaded any more)
        for day in ("2026-11-23", "2026-11-24"):
            i, ir = live.days.get_loc(pd.Timestamp(day)), research.days.get_loc(pd.Timestamp(day))
            kept = [k for k in live.keys if research.U[ir, research.keys.index(k)] == 1]
            assert len(kept) >= 195
            li = [live.keys.index(k) for k in kept]
            ri = [research.keys.index(k) for k in kept]
            for name in ("O", "C", "night", "dividend", "split", "U"):
                np.testing.assert_array_equal(getattr(live, name)[i, li], getattr(research, name)[ir, ri], err_msg=name)
            np.testing.assert_array_equal(live.o[i][:, li], research.o[ir][:, ri])
            for f in panel_mod.SECTOR_FUNDS:
                np.testing.assert_allclose(live.ref[f].c[i], research.ref[f].c[ir], rtol=0, atol=0)
        # today's open missing from Alpaca's daily bar in progress: the 09:30 bar's open stands in, and the
        # decision records which source it used; this alone does not close the decision
        some = sorted(bot.universe_keys(T))[:3]
        stored = bot.cache.opens(T)
        for k in some:
            stored.pop(k, None)
        (bot.cache.opens_path(T)).write_text(__import__("json").dumps(stored))
        fake.no_open = set(some)
        live2, report2 = bot.provider.decision_panel(bot, T, fake.now)
        assert sorted(report2["open_from_first_bar"]) == some
        for k in some:
            j = live2.keys.index(k)
            assert live2.O[d, j] == live2.o[d, 0, j] and live2.O[d, j] > 0
        assert bot._data_problems(live2, d, report2) == []
        fake.no_open = set()
        # the nightly self-check on the live path (review finding 1): DECIDE keeps the data it read, REFRESH stores the
        # day, and CHECK's two replays (with the decision's own data, and with the stored data) both give the live
        # decision, with no bar revised
        fake.now = clock.times(T)["DECIDE"] + pd.Timedelta(minutes=2)
        res = bot.run_phase(T, "DECIDE", fake.now)
        assert res["status"] == "DONE" and not res.get("fail_closed"), res
        kept = bot.cache.live_bars(T)
        assert kept is not None and kept["name"].nunique() >= 200 and len(kept) > 200 * 20
        fake.now = clock.times(T)["REFRESH"] + pd.Timedelta(minutes=1)
        res = bot.provider.refresh(bot, T, fake.now)
        assert res["error_count"] == 0, res
        cmp = bot._compare_with_replay(T)
        assert cmp["compared"] and cmp["exact_matched"] and cmp["differences"] == [], cmp
        assert cmp["bars_revised"] == [] and "explained" not in cmp
        assert all(p in ("/v2/stocks/bars", "/v1/corporate-actions") or (p.startswith("/v2/stocks/") and
                                                                          p.endswith("/bars")) for p in fake.paths)
        assert len(fake.paths) < 90                                   # three refreshes and two decisions in all
    finally:
        bot.close()


def test_which_request_failures_close_the_decision(research, costs, tmp_path):
    """A failed corporate-actions request closes the decision only for rules that read today's night or the ex-date
    flags (D09 reads neither); a sector fund's failure always does; a few stocks' failures do not (they just have no
    15:30 price), more than a tenth of them do."""
    T = pd.Timestamp("2026-11-25")
    p, _ = sb.ReplayProvider(research).decision_panel(None, T, None)
    d = int(p.days.get_loc(T))
    for ids, actions_matter in ((("D09",), False), (("D08",), True)):
        bot = sb.StockBot(_config(ids, unproven=()), sb.BotPaths(tmp_path / ids[0]), FakeNotifier(),
                          sb.ReplayProvider(research), costs=costs)
        try:
            assert bot._data_problems(p, d, {}) == []
            assert bool(bot._data_problems(p, d, {"action_errors": 1})) is actions_matter
            assert bot._data_problems(p, d, {"fund_errors": 1})
            assert bot._data_problems(p, d, {"key_errors": 3, "keys_asked": 200}) == []
            assert bot._data_problems(p, d, {"key_errors": 30, "keys_asked": 200})
        finally:
            bot.close()


def test_the_bot_starts_flat_and_takes_only_each_days_new_picks(replayed, research):
    """On its first session the bot buys the rule's entries of that day only, never the rest of the rule's book."""
    led = _ledger(replayed)
    try:
        d = research.days.get_loc(pd.Timestamp(FIRST))
        n_rule = replayed["ref"]["D09"]["N_rule"]
        book = {research.keys[j] for j in np.flatnonzero(n_rule[d] > 0)}
        before = {research.keys[j] for j in np.flatnonzero(n_rule[d - 1] > 0)}
        first = led.targets(FIRST, "D09", "rule")
        assert set(first) == book - before and len(first) <= 2               # D09 picks two a session
        assert len(book) == 20
        buys = [x for x in led.decisions(FIRST, "D09") if x["book"] == "rule" and x["action"] == "buy"]
        assert {x["key"] for x in buys} == set(first)
        tenth = cal.sessions(FIRST, LAST)[9]
        assert len(led.targets(tenth, "D09", "rule")) >= 15                  # the ten-session hold fills the book
        assert all(r["clean"] for r in [led.session_record(T) for T in cal.sessions(FIRST, LAST)])
    finally:
        led.close()


# =====================================================================================================================
# never chase, the stop rules, the fingerprint
# =====================================================================================================================
def test_a_missed_decision_is_skipped_its_picks_are_never_bought_and_its_exits_go_at_the_next_one(research, costs,
                                                                                                   tmp_path, ten_days):
    shutil.copy(Path(ten_days) / "state.db", tmp_path / "state.db")
    note = FakeNotifier()
    bot = sb.StockBot(_config(("D09",), unproven=()), sb.BotPaths(tmp_path), note, sb.ReplayProvider(research),
                      costs=costs)
    try:
        bot.ledger.set_flag("first_session", "2026-11-05")
        S, S1 = pd.Timestamp("2026-11-19"), pd.Timestamp("2026-11-20")
        held = {k for k, v in bot.ledger.targets("2026-11-18", "D09", "rule").items() if v[1] > 0}
        bot.run_phase(S, "OPEN_BOOK", clock.times(S)["OPEN_BOOK"])
        out = bot.run_due(clock.times(S)["DECIDE_LAST"] + pd.Timedelta(minutes=1))   # the Mac slept through 15:47-15:58
        assert f"{S:%Y-%m-%d}:DECIDE" in out["skipped"]
        assert set(bot.ledger.targets(S, "D09", "rule")) == held                      # carried
        assert bot.ledger.session_record(S)["clean"] is False
        _run_days(bot, [S, S1])
        _, N = rules.make("trading_hours_residual_reversal", bot.cfg.rules[0].params).weights(research.for_rules())
        dS = research.days.get_loc(S)
        picks_S = {research.keys[j] for j in np.flatnonzero((N[dS] > 0) & (N[dS - 1] <= 0))}
        exits_S = {k for k in held if N[dS, research.keys.index(k)] <= 0}
        nxt = bot.ledger.targets(S1, "D09", "rule")
        assert picks_S and not (picks_S & set(nxt))                                  # never bought late
        acts = {x["key"]: (x["action"], x["reason"]) for x in bot.ledger.decisions(S1, "D09") if x["book"] == "rule"}
        assert exits_S and all(acts[k][0] == "sell" for k in exits_S)                 # sold at the next decision
        assert all("due out at an earlier decision that was missed" in acts[k][1] for k in exits_S)
        assert sum("DECIDE missed" in m[1] for m in note.sent) == 1
    finally:
        bot.close()


def _marks_from_equity(bot, r, days, equity, book="rule"):
    """Marks whose net returns (the series the stop rules read) take the book along `equity` from 10,000."""
    prev = 10000.0
    with bot.ledger.tx() as con:
        for T, eq in zip(days, equity):
            bot.ledger.put_mark(con, T, r.id, book, eq, eq / prev - 1.0, eq - prev, 0.0, 20)
            prev = eq


def test_the_stop_rules_flag_and_suspend_and_a_suspended_bot_only_sells(research, costs, tmp_path, ten_days):
    shutil.copy(Path(ten_days) / "state.db", tmp_path / "state.db")
    note = FakeNotifier()
    bot = sb.StockBot(_config(("D09",), unproven=()), sb.BotPaths(tmp_path), note, sb.ReplayProvider(research),
                      costs=costs)
    r = bot.cfg.rules[0]
    try:
        days = cal.sessions("2026-11-05", "2026-11-18")
        assert bot.stop_state(r, days[-1])["sessions"] == 10
        # make the book fall 12% from its peak by the tenth session
        _marks_from_equity(bot, r, days, [10000.0 * (1.0 + 0.01 * i) if i < 9 else 10800.0 * 0.88 for i in range(10)])
        st = bot.stop_state(r, days[-1])
        assert st["flags"] and not st["suspend"] and abs(st["fall"] - 0.12) < 1e-9
        bot.apply_stop_rules(r, days[-1])
        assert not bot.ledger.get_flag("suspended") and any("stop-rule warning" in m[1] for m in note.sent)
        # 17% below its peak within ten sessions: suspend
        _marks_from_equity(bot, r, days, [10000.0 * (1.0 + 0.01 * i) if i < 9 else 10800.0 * 0.83 for i in range(10)])
        st = bot.apply_stop_rules(r, days[-1])
        assert st["suspend"] and bot.ledger.get_flag("suspended")["rule"] == "D09"
        assert any("suspended by its stop rules" in m[1] for m in note.sent)
        assert all("UNPROVEN" not in m[2] for m in note.sent)                  # this test's D09 is not marked
        _run_days(bot, ["2026-11-19"])                     # suspended: exits only
        acts = [x["action"] for x in bot.ledger.decisions("2026-11-19", "D09") if x["book"] == "rule"]
        assert "buy" not in acts and "dropped" in acts
        assert "SUSPENDED since 2026-11-18" in sb.format_status(bot.status())
        ok, why = sb.promotion_check(bot, owner_yes=True)
        assert not ok
    finally:
        bot.close()
    # a ten-session loss beyond 17.1% suspends at any age; the fall from the peak is judged by the bot's age
    bot = sb.StockBot(_config(("D09",), unproven=()), sb.BotPaths(tmp_path / "b"), FakeNotifier(),
                      sb.ReplayProvider(research), costs=costs)
    try:
        days = cal.sessions("2026-05-01", "2026-11-18")
        # flat, then a 21% fall on the last session (130 sessions and more)
        _marks_from_equity(bot, r, days, [10000.0 if i < len(days) - 1 else 7900.0 for i in range(len(days))])
        st = bot.stop_state(r, days[-1])
        assert st["sessions"] > 126 and st["suspend"]
        assert any("ten sessions" in x for x in st["suspend"].values()) and \
            not any("peak" in x for x in st["suspend"].values())
        assert any("peak" in x for x in st["flags"].values()) is False        # 21% is under the 42% flag at this age
    finally:
        bot.close()


def test_the_rules_behaviour_fingerprint_is_sealed_and_a_change_is_refused(research, costs, tmp_path, monkeypatch):
    from qlab.stockbot import fingerprint as fp
    from qlab.stockbot.config import load
    real = load(Path(__file__).resolve().parents[1] / "config" / "stockbot.yaml").rules[0]
    assert fp.behaviour_sha(real.strategy, real.params) == real.fingerprint == "60019a4486f13fcd"
    assert fp.trades_on_fingerprint_panel(real.strategy, real.params) > 100     # it trades on the made-up history
    assert fp.behaviour_sha(real.strategy, {**real.params, "hold_sessions": 9}) != real.fingerprint
    cfg = parse({"rules": [{"id": "D09", "strategy": real.strategy, "params": real.params, "capital_fraction": 1.0,
                            "card": real.card, "fingerprint": real.fingerprint}]})
    bot = sb.StockBot(cfg, sb.BotPaths(tmp_path), FakeNotifier(), sb.ReplayProvider(research), costs=costs)
    try:
        assert bot.fingerprint_state(cfg.rules[0]) == "unchanged"
        assert "rule code unchanged" in sb.format_status(bot.status())
        # the rule's code drifts (here: it ranks on the raw return instead of the residual)
        cls = rules.REGISTRY["trading_hours_residual_reversal"]
        original = cls.weights

        def drifted(self, panel):
            self.params["signal"] = "raw"
            try:
                return original(self, panel)
            finally:
                self.params["signal"] = "residual"
        monkeypatch.setattr(cls, "weights", drifted)
        assert bot.fingerprint_state(cfg.rules[0]) == "CHANGED"
        assert "rule code CHANGED" in sb.format_status(bot.status())
        _run_days(bot, ["2026-11-18"])
        acts = [x["action"] for x in bot.ledger.decisions("2026-11-18", "D09") if x["book"] == "rule"]
        assert "buy" not in acts
        assert any("fingerprint no longer matches" in a["body"] for a in bot.ledger.alerts())
    finally:
        bot.close()


def test_a_failing_multi_symbol_request_falls_back_to_one_ticker_at_a_time():
    from qlab.stockbot import feed
    calls = []

    def get(path, params, session=None):
        calls.append(path)
        if path == "/v2/stocks/bars":
            raise minute.MinuteDataError("Alpaca data API answered HTTP 400: invalid symbol")
        sym = path.split("/")[3]
        if sym == "BAD":
            raise minute.MinuteDataError("Alpaca data API answered HTTP 404: not found")
        return {"bars": [{"t": "2026-11-25T14:30:00Z", "o": 1.0, "h": 1.0, "l": 1.0, "c": 1.0, "v": 10, "n": 1,
                          "vw": 1.0}], "next_page_token": None}
    got, failed = feed.multi_bars(["AAPL", "BAD", "MSFT"], None, "15Min", pd.Timestamp("2026-11-25 09:30", tz=clock.NY),
                                  pd.Timestamp("2026-11-25 10:00", tz=clock.NY), get=get)
    assert failed == ["BAD"] and set(got) == {"AAPL", "MSFT"} and len(got["AAPL"]) == 1
    assert calls == ["/v2/stocks/bars", "/v2/stocks/AAPL/bars", "/v2/stocks/BAD/bars", "/v2/stocks/MSFT/bars"]


# =====================================================================================================================
# the independent review's fixes
# =====================================================================================================================
@pytest.mark.parametrize("times, why", [(["15:59:10"], "about to start"),
                                        (["15:57:30", "15:58:30"], "ready to book")])
def test_a_live_decision_past_the_windows_end_is_skipped_and_nothing_is_booked(research, costs, tmp_path, ten_days,
                                                                               times, why):
    shutil.copy(Path(ten_days) / "state.db", tmp_path / "state.db")
    note = FakeNotifier()
    bot = sb.StockBot(_config(("D09",), unproven=()), sb.BotPaths(tmp_path), note, sb.ReplayProvider(research),
                      costs=costs)
    try:
        S = pd.Timestamp("2026-11-19")
        bot.run_phase(S, "OPEN_BOOK", clock.times(S)["OPEN_BOOK"])
        held = {k for k, v in bot.ledger.targets("2026-11-18", "D09", "rule").items() if v[1] > 0}
        seq = [pd.Timestamp(f"2026-11-19 {t}", tz=clock.NY) for t in times]
        bot.live_clock = lambda: seq.pop(0) if len(seq) > 1 else seq[0]
        res = bot.run_phase(S, "DECIDE", clock.times(S)["DECIDE"])
        assert "skipped" in res
        assert bot.ledger.phase_status(S, "DECIDE") == "SKIPPED"
        assert set(bot.ledger.targets(S, "D09", "rule")) == held                 # carried, no decision booked
        assert bot.ledger.decisions(S, "D09") == []
        assert any(why in a["body"] for a in bot.ledger.alerts())
        assert not any("decisions for the close" in m[1] for m in note.sent)
    finally:
        bot.close()


def test_the_15_minute_bars_are_asked_for_up_to_15_29_59():
    from qlab.stockbot import feed
    seen = []

    def get(path, params, session=None):
        seen.append(params)
        return {"bars": {} if path == "/v2/stocks/bars" else [], "next_page_token": None}
    for day, until, end in (("2026-11-25", "15:30", "2026-11-25T20:29:59Z"),      # New York is UTC-5 in November
                            ("2026-11-27", "12:30", "2026-11-27T17:29:59Z"),      # an early close
                            ("2026-07-01", "15:30", "2026-07-01T19:29:59Z")):     # summer time, UTC-4
        seen.clear()
        u = pd.Timestamp(f"{day} {until}", tz=clock.NY)
        assert u == cal.session_close(day) - pd.Timedelta(minutes=30)
        feed.bars_until("AAPL", None, day, u, get=get)
        feed.bars_until_many(["AAPL", "MSFT"], None, day, u, get=get)
        assert [p["end"] for p in seen] == [end, end]
        assert all(p["timeframe"] == "15Min" for p in seen)


def test_close_book_waits_for_the_previous_close_to_be_booked(research, costs, tmp_path, ten_days):
    shutil.copy(Path(ten_days) / "state.db", tmp_path / "state.db")
    bot = sb.StockBot(_config(("D09",), unproven=()), sb.BotPaths(tmp_path), FakeNotifier(), sb.ReplayProvider(research),
                      costs=costs)
    try:
        S, S1 = pd.Timestamp("2026-11-19"), pd.Timestamp("2026-11-20")
        for T in (S, S1):
            for phase in ("OPEN_BOOK", "DECIDE"):
                bot.run_phase(T, phase, clock.times(T)[phase] + pd.Timedelta(minutes=1))
        assert bot.ledger.phase_status(S, "OPEN_BOOK") == "DONE"
        res = bot.run_phase(S1, "CLOSE_BOOK", clock.times(S1)["CLOSE_BOOK"])
        assert res["status"] == "RETRY" and "2026-11-19 is not booked yet" in res["why"]
        assert bot.run_phase(S, "CLOSE_BOOK", clock.times(S)["CLOSE_BOOK"])["status"] == "DONE"
        assert bot.run_phase(S1, "CLOSE_BOOK", clock.times(S1)["CLOSE_BOOK"])["status"] == "DONE"
    finally:
        bot.close()


def test_a_buy_that_would_put_the_book_above_100_percent_is_skipped(research, costs, tmp_path, ten_days):
    shutil.copy(Path(ten_days) / "state.db", tmp_path / "state.db")
    bot = sb.StockBot(_config(("D09",), unproven=()), sb.BotPaths(tmp_path), FakeNotifier(), sb.ReplayProvider(research),
                      costs=costs)
    try:
        S = pd.Timestamp("2026-11-19")
        _, N = rules.make("trading_hours_residual_reversal", bot.cfg.rules[0].params).weights(research.for_rules())
        d = research.days.get_loc(S)
        # twenty holdings the rule's book never had (as live data could make): kept until their sessions are up
        outside = [k for j, k in enumerate(research.keys) if research.U[d, j] == 1 and not (N[d - 10:d + 1, j] > 0).any()]
        with bot.ledger.tx() as con:
            bot.ledger.put_targets(con, "2026-11-18", "D09", "rule", {k: (0.05, 0.05, None, "2026-11-18")
                                                                       for k in outside[:20]})
        bot.run_phase(S, "DECIDE", clock.times(S)["DECIDE"] + pd.Timedelta(minutes=1))
        t = bot.ledger.targets(S, "D09", "rule")
        assert abs(sum(v[0] for v in t.values()) - 1.0) < 1e-12 and set(t) == set(outside[:20])
        acts = [x for x in bot.ledger.decisions(S, "D09") if x["book"] == "rule"]
        full = [x for x in acts if x["action"] == "dropped" and "the book is full" in x["reason"]]
        entries = {research.keys[j] for j in np.flatnonzero((N[d] > 0) & (N[d - 1] <= 0))}
        assert entries and {x["key"] for x in full} == entries
        assert not any(x["action"] == "buy" for x in acts)
    finally:
        bot.close()


def test_the_bots_own_files_are_written_whole(tmp_path):
    from qlab.stockbot import feed
    cache = feed.BotCache(tmp_path)
    cache.store_opens("2026-11-30", {"AAPL": 190.5, "XLK": float("nan")})
    cache.store_opens("2026-11-30", {"MSFT": 410.0})
    assert cache.opens("2026-11-30") == {"AAPL": 190.5, "MSFT": 410.0}
    assert not list((tmp_path / "today").glob("*.tmp"))


# =====================================================================================================================
# the fixes of 2026-11-30 (the independent review's findings 2, 3, 8, 10-13 and the red team's stop rules C-F)
# =====================================================================================================================
@pytest.fixture(scope="module")
def october(research, costs, tmp_path_factory):
    """A D09 ledger that ran normally from 2026-10-15 to 10-29 (eleven sessions)."""
    root = tmp_path_factory.mktemp("october")
    bot = sb.StockBot(_config(("D09",), unproven=()), sb.BotPaths(root), FakeNotifier(), sb.ReplayProvider(research),
                      costs=costs)
    try:
        bot.ledger.set_flag("first_session", "2026-10-15")
        _run_days(bot, cal.sessions("2026-10-15", "2026-10-29"))
    finally:
        bot.close()
    return root


def test_a_long_sleep_is_caught_up_in_full_the_book_is_kept_and_one_summary_is_sent(research, costs, tmp_path,
                                                                                     october):
    """Review finding 3: after more than five missed sessions the oldest were never processed and an 18-position book
    went to 0. Now every session since the last finished one is caught up, in order, and the messages of the earlier
    sessions go out as one summary."""
    shutil.copy(Path(october) / "state.db", tmp_path / "state.db")
    note = FakeNotifier()
    bot = sb.StockBot(_config(("D09",), unproven=()), sb.BotPaths(tmp_path), note, sb.ReplayProvider(research),
                      costs=costs)
    try:
        held = {k: v for k, v in bot.ledger.targets("2026-10-29", "D09", "rule").items() if v[1] > 0}
        assert len(held) >= 15
        missed = cal.sessions("2026-10-30", "2026-11-09")               # seven sessions, none of them run
        assert len(missed) == 7
        out = bot.run_due(_ny("2026-11-10 10:00"))
        assert [x for x in out["skipped"]] == [f"{s:%Y-%m-%d}:DECIDE" for s in missed]
        for s in missed:
            assert bot.ledger.phase_status(s, "CLOSE_BOOK") == "DONE" and bot.ledger.phase_status(s, "CHECK") == "DONE"
            assert bot.ledger.mark(s, "D09", "rule") is not None
            t = bot.ledger.targets(s, "D09", "rule")
            assert set(t) == set(held)                               # carried: no decision, so no trade at all
        assert bot.ledger.phase_status("2026-11-10", "OPEN_BOOK") == "DONE"
        assert len(bot.ledger.positions("D09", "rule")) == len(held)
        digests = [m for m in note.sent if "caught up 7 session(s)" in m[1]]
        assert len(digests) == 1 and len(note.sent) <= 3                 # not one message per phase
        assert "2026-10-30" in digests[0][2] and "DECIDE missed" in digests[0][2]
        assert not any("portfolio after the close" in m[1] + m[2] for m in note.sent)   # no portfolio per caught-up day
        # the decision of 11-10 sells what was due out while the bot slept, and says so
        _run_days(bot, ["2026-11-10"])
        sells = [x for x in bot.ledger.decisions("2026-11-10", "D09") if x["book"] == "rule" and x["action"] == "sell"]
        assert sells and all("missed" in x["reason"] or "sessions are up" in x["reason"] or "holding period" in x["reason"]
                             for x in sells)
    finally:
        bot.close()


def test_todays_decision_comes_before_older_bookkeeping_and_quiet_windows_hold_bookkeeping(research, costs, tmp_path,
                                                                                           october):
    shutil.copy(Path(october) / "state.db", tmp_path / "state.db")
    bot = sb.StockBot(_config(("D09",), unproven=()), sb.BotPaths(tmp_path), FakeNotifier(),
                      sb.ReplayProvider(research), costs=costs)
    try:
        S = pd.Timestamp("2026-10-30")
        for phase in ("OPEN_BOOK", "DECIDE", "CLOSE_BOOK"):
            bot.run_phase("2026-10-29", phase, clock.times("2026-10-29")[phase])
        bot.ledger.set_phase("2026-10-29", "REFRESH", "RETRY", {"error": "Alpaca answered HTTP 500"})
        bot.ledger.con.execute("UPDATE phases SET at='2026-10-29T12:00:00+00:00' WHERE phase='REFRESH'")
        bot.ledger.con.commit()
        bot.run_phase(S, "OPEN_BOOK", clock.times(S)["OPEN_BOOK"])
        at = clock.times(S)["DECIDE"] + pd.Timedelta(minutes=1)
        plan = [(f"{s:%Y-%m-%d}", p, a) for s, p, a in bot.plan(at)]
        assert plan[0] == ("2026-10-30", "DECIDE", "run")                 # first, not behind yesterday's REFRESH
        assert ("2026-10-29", "REFRESH", "run") in plan
        live = [(f"{s:%Y-%m-%d}", p, a) for s, p, a in bot.plan(at, live=True)]
        assert live == [("2026-10-30", "DECIDE", "run")]                  # 15:48: the run-up to the decision is quiet
        assert clock.quiet(at) and clock.quiet(_ny("2026-10-30 15:25")) and clock.quiet(_ny("2026-10-30 08:45"))
        assert clock.quiet(_ny("2026-10-30 10:30")) is None and clock.quiet(_ny("2026-10-30 16:45")) is None
        # a run whose time is used up starts no bookkeeping, but still skips a missed decision
        out = bot.run_due(clock.times(S)["CHECK"] + pd.Timedelta(hours=1), deadline=0.0)
        assert out["deferred"] and not out["ran"]
    finally:
        bot.close()


def test_a_decision_that_raised_is_skipped_with_the_real_reason(research, costs, tmp_path):
    bot = sb.StockBot(_config(("D09",), unproven=()), sb.BotPaths(tmp_path), FakeNotifier(),
                      sb.ReplayProvider(research), costs=costs)
    try:
        T = pd.Timestamp("2026-11-18")
        bot.ledger.set_phase(T, "DECIDE", "RETRY", {"error": "ValueError: the panel ends too soon"})
        bot.skip_decide(T)
        why = json.loads(bot.ledger.phase(T, "DECIDE")["detail"])["why"]
        assert "raised an error" in why and "ValueError" in why and "No run happened" not in why
        other = pd.Timestamp("2026-11-19")
        bot.skip_decide(other)
        assert "no run happened" in json.loads(bot.ledger.phase(other, "DECIDE")["detail"])["why"]
    finally:
        bot.close()


def test_a_sale_says_missed_only_when_a_decision_was_missed(research, costs, tmp_path):
    bot = sb.StockBot(_config(("D09",), unproven=()), sb.BotPaths(tmp_path), FakeNotifier(),
                      sb.ReplayProvider(research), costs=costs)
    try:
        for day in ("2026-11-10", "2026-11-11", "2026-11-12"):
            bot.ledger.set_phase(day, "DECIDE", "DONE", {})
        assert not bot._missed_since("2026-11-10", "2026-11-13")
        bot.ledger.set_phase("2026-11-12", "DECIDE", "SKIPPED", {"why": "asleep"})
        assert bot._missed_since("2026-11-10", "2026-11-13")
        assert not bot._missed_since("2026-11-12", "2026-11-13")          # nothing between the entry and today
    finally:
        bot.close()


def test_run_phase_refuses_outside_its_window_and_a_dry_run_never_touches_the_live_files(tmp_path, monkeypatch,
                                                                                         capsys):
    from types import SimpleNamespace
    from qlab.stockbot import cli as sbcli
    live = tmp_path / "live"
    (live / "cache" / "today").mkdir(parents=True)
    (live / "cache" / "today" / "2026-11-25.json").write_text('{"AAPL": 1.0}')
    from qlab.stockbot.ledger import Ledger
    Ledger(live / "state.db").close()
    before = {p: p.read_bytes() for p in live.rglob("*") if p.is_file()}
    monkeypatch.setattr(sb.BotPaths, "live", classmethod(lambda cls: cls(live)))
    monkeypatch.setattr(clock, "as_ny", lambda now=None: _ny("2026-11-25 10:00") if now is None else
                        (pd.Timestamp(now).tz_convert(clock.NY) if pd.Timestamp(now).tzinfo else
                         pd.Timestamp(now).tz_localize(clock.NY)))
    monkeypatch.setattr("qlab.stockbot.config.load", lambda *a, **k: _config(("D09",), unproven=()))
    args = SimpleNamespace(action="run-phase", arg="DECIDE", dry_run=False, owner_yes=False)
    assert sbcli.cmd_stockbot(args) == 1
    assert "refused" in capsys.readouterr().out
    args = SimpleNamespace(action="run-phase", arg="CLOSE_BOOK", dry_run=False, owner_yes=False)
    assert sbcli.cmd_stockbot(args) == 1                                 # 10:00: the close is not booked yet
    seen = {}

    def fake_run_phase(self, session, phase, now=None):                 # what a dry run's phase writes stays in its copy
        seen["root"] = self.paths.root
        self.cache.store_opens(session, {"MSFT": 2.0})
        self.ledger.set_phase(session, phase, "DONE", {})
        return {"status": "DONE"}
    monkeypatch.setattr(sb.StockBot, "run_phase", fake_run_phase)
    args = SimpleNamespace(action="run-phase", arg="DECIDE", dry_run=True, owner_yes=False)
    assert sbcli.cmd_stockbot(args) == 0
    assert seen["root"] != live and not Path(seen["root"]).exists()      # a copy, removed afterwards
    after = {p: p.read_bytes() for p in live.rglob("*") if p.is_file() and p.name != "lock"}
    assert after == {p: b for p, b in before.items() if p.name != "lock"}


def test_the_stock_bot_has_its_own_lock_and_a_stuck_run_is_killed_only_if_it_is_one(tmp_path, monkeypatch):
    import fcntl
    import time as _time
    from qlab.stockbot import runner
    with runner.bot_lock(tmp_path):
        h = runner.holder(tmp_path)
        assert h["pid"] == os.getpid()
        with pytest.raises(runner.Busy):
            with runner.bot_lock(tmp_path):
                pass
    assert runner.holder(tmp_path) is None
    # the fund tick's side: nothing due, nothing started; something due, one run started and the tick returns
    started = []
    monkeypatch.setattr(runner, "pending", lambda now, root=None: [])
    assert runner.launch(_ny("2026-11-25 10:00"), root=tmp_path, spawn=lambda: started.append(1)) == {"idle": True}
    monkeypatch.setattr(runner, "pending", lambda now, root=None: [(pd.Timestamp("2026-11-25"), "OPEN_BOOK", "run")])
    out = runner.launch(_ny("2026-11-25 10:00"), root=tmp_path, spawn=lambda: type("P", (), {"pid": 7})())
    assert out["started"] == 7 and out["due"] == ["2026-11-25:OPEN_BOOK"]
    # a run holding the lock for 40 minutes: killed only when the process really is a stock-bot run
    fh = open(runner.lock_path(tmp_path), "a+")
    fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    fh.seek(0)
    fh.truncate()
    fh.write(json.dumps({"pid": 99999999, "started": _time.time() - 2400}))
    fh.flush()
    killed = []
    monkeypatch.setattr(runner.os, "kill", lambda pid, sig: killed.append(pid))
    out = runner.launch(_ny("2026-11-25 10:00"), root=tmp_path, spawn=lambda: started.append(1))
    assert out.get("busy") and not killed                              # not a stock-bot process: left alone
    monkeypatch.setattr(runner, "_is_stockbot_run", lambda pid: True)
    note = FakeNotifier()
    monkeypatch.setattr("qlab.stockbot.config.load", lambda *a, **k: _config(("D09",), unproven=()))
    out = runner.launch(_ny("2026-11-25 10:00"), notifier=note, root=tmp_path, spawn=lambda: started.append(1))
    assert out["killed"] == 99999999 and killed == [99999999]
    assert sum("stuck run" in m[1] for m in note.sent) == 1
    fcntl.flock(fh, fcntl.LOCK_UN)
    fh.close()
    assert not started


def test_a_run_over_its_time_budget_is_stopped_and_alerted_once(tmp_path, monkeypatch):
    import time as _time
    from qlab.stockbot import runner
    monkeypatch.setattr("qlab.stockbot.config.load", lambda *a, **k: _config(("D09",), unproven=()))
    note = FakeNotifier()

    def slow(now, notifier, live_clock=None, deadline=None, root=None):
        _time.sleep(3)
        return {"ran": ["never"]}
    t0 = _time.monotonic()
    out = runner.run(notifier=note, root=tmp_path, hook=slow, hard_budget=0.3)
    assert out == {"over_budget": True} and _time.monotonic() - t0 < 2.5
    assert sum("time budget" in m[1] for m in note.sent) == 1
    runner.run(notifier=note, root=tmp_path, hook=slow, hard_budget=0.3)
    assert sum("time budget" in m[1] for m in note.sent) == 1          # once a day
    from qlab.stockbot.ledger import Ledger
    led = Ledger(tmp_path / "state.db")
    try:
        assert any(i["cause"] == "runner:over_budget" for i in led.incidents())
    finally:
        led.close()

    def broken(now, notifier, live_clock=None, deadline=None, root=None):
        raise KeyError("boom")
    assert runner.run(notifier=note, root=tmp_path, hook=broken)["error"].startswith("KeyError")
    assert sum("raised KeyError" in m[1] for m in note.sent) == 1


def test_the_fund_tick_only_starts_the_stock_bots_own_run(monkeypatch):
    import logging
    from types import SimpleNamespace
    from qlab.live import tick as tick_mod
    from qlab.stockbot import runner
    calls = []
    monkeypatch.setattr(runner, "launch", lambda now, notifier=None: calls.append(now) or {"started": 42})
    rt = SimpleNamespace(paths=SimpleNamespace(sandbox=False), notifier=FakeNotifier(), log=logging.getLogger("t"))
    out = {}
    tick_mod._stock_bot(rt, _ny("2026-11-25 15:48"), out)
    assert out["stockbot"] == {"started": 42} and len(calls) == 1


def test_the_nightly_self_check_matches_the_replays_and_finds_a_live_decision_that_differs(replayed, research, costs,
                                                                                           tmp_path, ten_days):
    led = _ledger(replayed)
    try:
        for T in replayed["sessions"]:
            det = json.loads(led.phase(T, "CHECK")["detail"])
            assert led.phase_status(T, "CHECK") == "DONE" and det["compared"] and det["differences"] == [], T
    finally:
        led.close()
    shutil.copy(Path(ten_days) / "state.db", tmp_path / "state.db")
    note = FakeNotifier()
    bot = sb.StockBot(_config(("D09",), unproven=()), sb.BotPaths(tmp_path), note, sb.ReplayProvider(research),
                      costs=costs)
    try:
        T = pd.Timestamp("2026-11-18")
        p = bot.ledger.phase(T, "DECIDE")
        det = json.loads(p["detail"])
        det["D09"]["book"]["ZZZ_19990101"] = 0.05                          # the live decision held one more stock
        bot.ledger.set_phase(T, "DECIDE", "DONE", det)
        bot.ledger.con.execute("DELETE FROM phases WHERE session=? AND phase='CHECK'", (f"{T:%Y-%m-%d}",))
        bot.ledger.con.commit()
        res = bot.run_phase(T, "CHECK", clock.times(T)["CHECK"])
        assert res["status"] == "DONE" and res["match"] is False
        assert any("self-check" in m[1] for m in note.sent)
        assert bot.ledger.session_record(T)["clean"] is False
        assert any(i["cause"] == "check:mismatch" for i in bot.ledger.incidents())
        body = next(m[2] for m in note.sent if "self-check" in m[1])
        assert "so this may be a bug" in body and "likely cause" not in body
        # a decision that had failed closed on data that arrived later: that is the likely cause (2026-12-23's message
        # said "may be a bug" with nothing about it)
        bot.ledger.set_phase(T, "DECIDE", "DONE", {**det, "fail_closed": "the sector funds were not current"})
        bot.ledger.con.execute("DELETE FROM phases WHERE session=? AND phase='CHECK'", (f"{T:%Y-%m-%d}",))
        bot.ledger.con.execute("DELETE FROM alerts WHERE cause='check:mismatch'")
        bot.ledger.con.commit()
        bot.run_phase(T, "CHECK", clock.times(T)["CHECK"])
        body = [m[2] for m in note.sent if "self-check" in m[1]][-1]
        assert "failed closed (the sector funds were not current)" in body and "likely cause and not a bug" in body
        assert "may be a bug" not in body and bot.ledger.session_record(T)["clean"] is False
        # a decision made before the self-check existed (no book in its record): its picks are compared
        del det["D09"]["book"], det["D09"]["entries"]
        bot.ledger.set_phase(T, "DECIDE", "DONE", det)
        bot.ledger.con.execute("DELETE FROM phases WHERE session=? AND phase='CHECK'", (f"{T:%Y-%m-%d}",))
        bot.ledger.con.commit()
        res = bot.run_phase(T, "CHECK", clock.times(T)["CHECK"])
        assert res["match"] is True and res["compared"] is True
    finally:
        bot.close()


def test_the_pretend_account_earns_the_cash_rate_from_its_second_session(replayed):
    led = _ledger(replayed)
    try:
        for r in replayed["cfg"].rules:
            marks = led.marks_of(r.id, "rule")
            assert marks[0]["cash"] == 0.0                                  # the account opens at the first close
            assert all(m["cash"] > 0 for m in marks[1:])                    # the cash rate was above 0 in 2026
            eq = 10000.0 * r.capital_fraction
            for m in marks:
                eq *= 1.0 + m["ret"] + m["cash"]
                assert abs(eq - m["equity"]) < 1e-6
            friday, monday = (next(m for m in marks if m["session"] == d) for d in ("2026-11-13", "2026-11-16"))
            assert abs(monday["cash"] / friday["cash"] - 3.0) < 0.05        # a weekend is three nights
    finally:
        led.close()


def test_stop_rule_c_flags_then_asks_the_owner_when_the_rule_trails_its_control(research, costs, tmp_path):
    note = FakeNotifier()
    bot = sb.StockBot(_config(("D09",), unproven=()), sb.BotPaths(tmp_path), note, sb.ReplayProvider(research),
                      costs=costs)
    r = bot.cfg.rules[0]
    try:
        days = cal.sessions("2026-07-01", "2026-11-18")[-60:]
        _marks_from_equity(bot, r, days, [10000.0] * 60)
        _marks_from_equity(bot, r, days, [10000.0 * 1.001 ** (i + 1) for i in range(60)], book="control")
        st = bot.apply_stop_rules(r, days[-1])                              # behind by 5.8%: a flag
        assert "C60" in st["flags"] and not st["review"] and not st["suspend"]
        assert sum("stop-rule warning" in m[1] for m in note.sent) == 1
        bot.apply_stop_rules(r, days[-1])
        assert sum("stop-rule warning" in m[1] for m in note.sent) == 1     # said when it starts, not every day
        _marks_from_equity(bot, r, days, [10000.0 * 1.0016 ** (i + 1) for i in range(60)], book="control")
        st = bot.apply_stop_rules(r, days[-1])                              # behind by 9.1%: the owner decides
        assert "C60" in st["review"] and not bot.ledger.get_flag("suspended")
        assert any("owner's review is needed" in m[1] for m in note.sent)
    finally:
        bot.close()


def test_stop_rule_d_asks_for_a_review_when_the_rule_trails_1_27_times_spy(research, costs, tmp_path):
    from qlab.data import store
    note = FakeNotifier()
    bot = sb.StockBot(_config(("D09",), unproven=()), sb.BotPaths(tmp_path), note, sb.ReplayProvider(research),
                      costs=costs)
    r = bot.cfg.rules[0]
    try:
        days = cal.sessions("2025-09-01", "2026-11-25")[-260:]
        spy = store.load("SPY")
        fac = spy["adj_close"] / spy["close"]
        ao, ac = spy["open"] * fac, spy["adj_close"]
        night, day = (ao / ac.shift(1) - 1.0).reindex(days), (ac / ao - 1.0).reindex(days)
        dd = pd.DatetimeIndex(days)
        rfn = engine.rf_night(type("D", (), {"days": dd, "aux": panel_mod._aux(dd)})())
        spy_x = ((1.0 + night.to_numpy() - rfn) * (1.0 + day.to_numpy()) - 1.0)
        rets = sb.BETA_BENCH * np.nan_to_num(spy_x) - 0.0007               # about 16% a year behind 1.27 x SPY
        with bot.ledger.tx() as con:
            for T, x in zip(days, rets):
                bot.ledger.put_mark(con, T, r.id, "rule", 10000.0, float(x), 0.0, 0.0, 20)
        out = bot._vs_beta_bench(r, days[-1])
        assert out["gap_252"] < sb.VS_BETA_252 and not bot.ledger.get_flag("suspended")
        assert sum("behind 1.27 x SPY" in m[1] for m in note.sent) == 1
    finally:
        bot.close()


def test_stop_rule_f_retires_on_sectorless_stocks_or_costs_above_the_model(research, costs, tmp_path, ten_days):
    shutil.copy(Path(ten_days) / "state.db", tmp_path / "state.db")

    class NoSectors(sb.ReplayProvider):
        def decision_panel(self, bot, session, now):
            p, rep = super().decision_panel(bot, session, now)
            d = int(p.days.get_loc(pd.Timestamp(session)))
            uni = np.flatnonzero(p.U[d] == 1)
            p.sector = p.sector.copy()
            p.sector[d, uni[:45]] = -1
            return p, rep
    note = FakeNotifier()
    bot = sb.StockBot(_config(("D09",), unproven=()), sb.BotPaths(tmp_path), note, NoSectors(research), costs=costs)
    try:
        _run_days(bot, ["2026-11-19"])
        s = bot.ledger.get_flag("suspended")
        assert s and "retire condition" in s["why"] and "no sector" in s["why"]
        assert any("retire condition" in m[1] for m in note.sent)
        acts = [x["action"] for x in bot.ledger.decisions("2026-11-20", "D09")]
        _run_days(bot, ["2026-11-20"])
        acts = [x["action"] for x in bot.ledger.decisions("2026-11-20", "D09") if x["book"] == "rule"]
        assert "buy" not in acts
        assert sum("retire condition" in m[1] for m in note.sent) == 1        # said when it starts, not daily
    finally:
        bot.close()
    # the cost condition: the quoted half-spread over the last 100 trades above 1.5 times the model's
    bot = sb.StockBot(_config(("D09",), unproven=()), sb.BotPaths(tmp_path / "c"), FakeNotifier(),
                      sb.ReplayProvider(research), costs=costs)
    r = bot.cfg.rules[0]
    try:
        with bot.ledger.tx() as con:
            con.executemany("INSERT INTO costs VALUES (?, ?, ?, ?, ?, ?, ?)",
                            [(f"2026-11-{1 + i // 10:02d}", "D09", "rule", f"K{i}", "buy", 3.2, 2.0) for i in range(100)])
        out = bot._cost_check(r, pd.Timestamp("2026-11-18"))
        assert out["ratio"] == pytest.approx(1.6) and "retire" in bot.ledger.get_flag("suspended")["why"]
    finally:
        bot.close()


def test_resume_restarts_the_stop_rules_from_the_owners_restart(research, costs, tmp_path, monkeypatch, capsys):
    from types import SimpleNamespace
    from qlab.stockbot import cli as sbcli
    root = tmp_path / "live"
    bot = sb.StockBot(_config(("D09",), unproven=()), sb.BotPaths(root), FakeNotifier(), sb.ReplayProvider(research),
                      costs=costs)
    r = bot.cfg.rules[0]
    days = cal.sessions("2026-11-05", "2026-11-18")
    try:
        _marks_from_equity(bot, r, days, [10000.0] * 9 + [8000.0])          # 20% down in ten sessions: suspended
        bot.apply_stop_rules(r, days[-1])
        assert bot.ledger.get_flag("suspended")
    finally:
        bot.close()
    monkeypatch.setattr(sb.BotPaths, "live", classmethod(lambda cls: cls(root)))
    monkeypatch.setattr("qlab.stockbot.config.load", lambda *a, **k: _config(("D09",), unproven=()))
    assert sbcli.cmd_stockbot(SimpleNamespace(action="resume", arg=None, dry_run=False, owner_yes=True)) == 0
    bot = sb.StockBot(_config(("D09",), unproven=()), sb.BotPaths(root), FakeNotifier(), sb.ReplayProvider(research),
                      costs=costs)
    try:
        nxt = pd.Timestamp("2026-11-19")
        _marks_from_equity(bot, r, [nxt], [8000.0])                          # a flat day after the restart
        with bot.ledger.tx() as con:
            con.execute("UPDATE marks SET ret=0 WHERE session='2026-11-19'")
        st = bot.apply_stop_rules(r, nxt)
        assert not st["suspend"] and not bot.ledger.get_flag("suspended") and st["sessions"] == 1
    finally:
        bot.close()


def test_refresh_downloads_no_15_minute_bars_for_members_outside_the_universe(tmp_path, monkeypatch):
    from qlab.stockbot import feed
    calls = []

    def fake(path, params):
        calls.append((path, dict(params)))
        if path == "/v2/stocks/bars":
            return {"bars": {s: [] for s in params["symbols"].split(",")}, "next_page_token": None}
        return {"bars": [], "next_page_token": None}
    bot = sb.StockBot(_config(("D09",), unproven=()), sb.BotPaths(tmp_path), FakeNotifier(), sb.AlpacaProvider(get=fake))
    try:
        monkeypatch.setattr(bot.cache, "store_daily", lambda *a, **k: None)
        errors = bot.provider.store_session(bot, pd.Timestamp("2026-11-25"), ["MMM", "AOS", "ABT"], [],
                                            with_adjusted=False, now=_ny("2026-11-25 16:41"), with_bars=False)
        assert errors == []
        assert calls and not any(c[1].get("timeframe") == "15Min" for c in calls)
        assert all(c[1].get("adjustment") == "raw" for c in calls)
    finally:
        bot.close()


def test_the_twins_can_match_on_volatility_measured_with_history(research, costs):
    from qlab.stocks import twins
    from qlab.research import league4
    r = _config(("D09",), unproven=()).rules[0]
    i0, i1 = research.days.get_loc(pd.Timestamp("2026-03-02")), research.days.get_loc(pd.Timestamp("2026-07-01"))
    p = research.slice_days(i0, i1)
    WF, NF = rules.make(r.strategy, r.params).weights(research.for_rules())
    WF, NF, _ = league4.start_flat(WF, NF, research, i0)
    W, N = WF[i0:i1], NF[i0:i1]
    a = twins.twin_test(W, N, p, costs, n=30, seed=3)
    b = twins.twin_test(W, N, p, costs, n=30, seed=3, quintiles=twins.vol_quintiles(p))
    assert a["applicable"] and a["p_value"] == b["p_value"] and a["twin_mean_annual"] == b["twin_mean_annual"]
    c = twins.twin_test(W, N, p, costs, n=30, seed=3, quintiles=twins.vol_quintiles(research)[i0:i1])
    assert c["applicable"] and c["actual_annual"] == a["actual_annual"]
    with pytest.raises(ValueError):
        twins.twin_test(W, N, p, costs, n=5, quintiles=np.zeros((3, 3)))
    # the slice alone leaves its first sessions without a volatility; the whole history does not
    q_slice = twins.vol_quintiles(p)
    q_full = twins.vol_quintiles(research)[research.days.get_loc(p.days[0]):][:len(p.days)]
    assert (q_slice[:20][p.U[:20] == 1] == 0).all() and (q_full[:20][p.U[:20] == 1] > 0).mean() > 0.95
    seen = {}
    real = twins.twin_test
    monkey = pytest.MonkeyPatch()
    span = research.slice_days(research.days.get_loc(pd.Timestamp("2025-09-02")), i1)
    try:
        monkey.setattr(twins, "twin_test", lambda *a_, **k: seen.update(k) or real(*a_, **k))
        league4.run_scored(rules.make(r.strategy, r.params), "stock_swap", span, "2026-05-01", costs, n_twins=5,
                           check_leak=False)
        n_scored = len(span.days) - span.days.get_loc(pd.Timestamp("2026-05-01"))
        assert "quintiles" in seen and seen["quintiles"].shape[0] == n_scored
        assert (seen["quintiles"][:20][span.U[-n_scored:][:20] == 1] > 0).mean() > 0.95
        seen.clear()
        league4.run_scored(rules.make(r.strategy, r.params), "stock_swap", span, "2026-05-01", costs, n_twins=5,
                           check_leak=False, twin_vol_history=False)
        assert "quintiles" not in seen
    finally:
        monkey.undo()


def test_a_run_that_died_before_its_finish_line_is_reported_once(tmp_path, monkeypatch):
    import time as _time
    from qlab.stockbot import runner
    monkeypatch.setattr("qlab.stockbot.config.load", lambda *a, **k: _config(("D09",), unproven=()))
    monkeypatch.setattr(runner, "pending", lambda now, root=None: [])
    note = FakeNotifier()
    runner._write_json(tmp_path / "last_start.json", {"pid": 4242, "at": _time.time() - 60})
    runner.launch(_ny("2026-12-01 10:00"), notifier=note, root=tmp_path)
    assert not note.sent                                                    # still young: it may be running
    runner._write_json(tmp_path / "last_start.json", {"pid": 4242, "at": _time.time() - 2000})
    runner.launch(_ny("2026-12-01 10:00"), notifier=note, root=tmp_path)
    runner.launch(_ny("2026-12-01 10:02"), notifier=note, root=tmp_path)
    assert sum("died before it finished" in m[1] for m in note.sent) == 1
    # a run that finished writes its finish line, so nothing is reported for it
    runner._write_json(tmp_path / "last_start.json", {"pid": 4243, "at": _time.time() - 2000})
    out = runner.run(notifier=note, root=tmp_path, hook=lambda *a, **k: {"ran": []})
    assert out == {"ran": []} and runner._died(tmp_path) is None


# ---------------------------------------------------------------- the second independent review's findings (11-30)
def _two_replays(bot, monkeypatch, exact_out, stored_out, revised):
    """The self-check's classification alone: the exact replay gives `exact_out`, the stored-data replay `stored_out`
    (rule id -> (book, entries)), and the bars revised after 15:47 are `revised`."""
    T = pd.Timestamp("2026-11-18")
    bot.provider.replay = False
    bot.cache.store_live_bars(T, {"AAPL": pd.DataFrame({"t": ["2026-11-18T14:30:00Z"], "o": [1.0], "h": [1.0],
                                                        "l": [1.0], "c": [1.0], "v": [1], "n": [1], "vw": [1.0]})})
    monkeypatch.setattr(bot.provider, "check_panel", lambda b, s, exact=False: ("exact" if exact else "stored",
                                                                                 {"inputs": {}}))
    monkeypatch.setattr(bot, "_rule_outputs", lambda panel, s: exact_out if panel == "exact" else stored_out)
    monkeypatch.setattr(bot, "_revised_bars", lambda s: (revised, []))
    return T


def test_the_self_check_tells_a_data_revision_from_a_bug(research, costs, tmp_path, ten_days, monkeypatch):
    shutil.copy(Path(ten_days) / "state.db", tmp_path / "state.db")
    note = FakeNotifier()
    bot = sb.StockBot(_config(("D09",), unproven=()), sb.BotPaths(tmp_path), note, sb.ReplayProvider(research),
                      costs=costs)
    try:
        T = pd.Timestamp("2026-11-18")
        det = json.loads(bot.ledger.phase(T, "DECIDE")["detail"])["D09"]
        live = {"D09": ({k: float(v) for k, v in det["book"].items()}, sorted(det["entries"]))}
        other = {"D09": ({**live["D09"][0], "ZZZ_19990101": 0.05}, live["D09"][1])}

        def run_check():
            bot.ledger.con.execute("DELETE FROM phases WHERE session=? AND phase='CHECK'", (f"{T:%Y-%m-%d}",))
            bot.ledger.con.execute("DELETE FROM alerts WHERE session=?", (f"{T:%Y-%m-%d}",))
            bot.ledger.set_session(T, True, [])
            return bot.run_phase(T, "CHECK", clock.times(T)["CHECK"])
        # 1. the decision follows from the data it read, and the bars were revised afterwards: a known difference
        _two_replays(bot, monkeypatch, live, other, ["AAPL"])
        res = run_check()
        assert res["match"] is False and bot.ledger.session_record(T)["clean"] is True
        assert any(i["cause"] == "check:data_revised" for i in bot.ledger.incidents())
        assert not any("self-check" in a["title"] for a in bot.ledger.alerts())
        # 2. the same, but no bar was revised: the live and stored data paths differ, a bug
        _two_replays(bot, monkeypatch, live, other, [])
        run_check()
        assert bot.ledger.session_record(T)["clean"] is False
        assert any("data paths differ" in a["body"] for a in bot.ledger.alerts())
        # 3. the decision does not even follow from the data it read: a bug, whatever the bars did
        _two_replays(bot, monkeypatch, other, other, ["AAPL"])
        run_check()
        assert bot.ledger.session_record(T)["clean"] is False
        assert any("with the very data it read" in a["body"] for a in bot.ledger.alerts())
    finally:
        bot.close()


def test_a_catch_up_summary_is_never_dropped(research, costs, tmp_path):
    note = FakeNotifier()
    bot = sb.StockBot(_config(("D09",), unproven=()), sb.BotPaths(tmp_path), note, sb.ReplayProvider(research),
                      costs=costs)
    try:
        for _ in range(2):                                  # two runs the same day, the same sessions
            bot.digest = [("2026-11-18", "ERROR", "Stock bot [SHADOW]: D09 suspended by its stop rules", "x")]
            bot._send_digest(pd.Timestamp("2026-11-20"))
        assert sum("caught up 1 session(s)" in m[1] for m in note.sent) == 2
    finally:
        bot.close()


def test_a_run_asleep_with_the_mac_is_not_stuck(tmp_path, monkeypatch):
    import fcntl
    import time as _time
    from qlab.stockbot import runner
    fh = open(runner.lock_path(tmp_path), "a+")
    fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    fh.write(json.dumps({"pid": 1234, "started": _time.time() - 7200, "uptime": runner.uptime() - 120}))
    fh.flush()
    killed = []
    monkeypatch.setattr(runner, "_is_stockbot_run", lambda pid: True)
    monkeypatch.setattr(runner.os, "kill", lambda pid, sig: killed.append(pid))
    out = runner.launch(_ny("2026-12-01 10:00"), root=tmp_path, spawn=lambda: None)
    assert out.get("busy") and not killed               # two hours of wall time, two minutes awake: not stuck
    fcntl.flock(fh, fcntl.LOCK_UN)
    fh.close()


def test_a_waiting_or_stopped_phase_backs_off_and_a_booked_decision_is_never_undone(research, costs, tmp_path,
                                                                                     ten_days):
    from qlab.stockbot import runner
    shutil.copy(Path(ten_days) / "state.db", tmp_path / "state.db")

    class Failing(sb.ReplayProvider):
        def refresh(self, bot, session, now):
            raise RuntimeError("Alpaca answered HTTP 500")

        def close_panel(self, bot, session, keys, now=None):
            raise runner.OverBudget("the run took more than 25 minutes")
    note = FakeNotifier()
    bot = sb.StockBot(_config(("D09",), unproven=()), sb.BotPaths(tmp_path), note, Failing(research), costs=costs)
    try:
        bot.ledger.set_flag("first_session", "2026-11-05")
        S = pd.Timestamp("2026-11-19")
        bot.run_phase(S, "OPEN_BOOK", clock.times(S)["OPEN_BOOK"])
        bot.run_phase(S, "DECIDE", clock.times(S)["DECIDE"])
        with pytest.raises(runner.OverBudget):                   # the run's time is up inside CLOSE_BOOK
            bot.run_due(clock.times(S)["CLOSE_BOOK"] + pd.Timedelta(minutes=1))
        assert bot.ledger.phase_status(S, "CLOSE_BOOK") == "RETRY"
        assert bot.plan(clock.times(S)["CLOSE_BOOK"] + pd.Timedelta(minutes=5)) == []   # backs off
        # a decision that is booked and then fails to post stays booked (review finding 12)
        T = pd.Timestamp("2026-11-20")
        bot.provider = sb.ReplayProvider(research)
        bot.run_phase(S, "CLOSE_BOOK", clock.times(S)["CLOSE_BOOK"])
        bot.run_phase(T, "OPEN_BOOK", clock.times(T)["OPEN_BOOK"])

        class Down:
            def send(self, *a, **k):
                raise OSError("No space left on device")
        bot.notifier = Down()
        out = bot.run_due(clock.times(T)["DECIDE"] + pd.Timedelta(minutes=1))
        assert f"{T:%Y-%m-%d}:DECIDE" in out["failed"]
        assert bot.ledger.phase_status(T, "DECIDE") == "DONE" and bot.ledger.targets(T, "D09", "rule")
        assert any(i["cause"] == "error:DECIDE" and i["detail"]["booked"] for i in bot.ledger.incidents())
    finally:
        bot.close()


def test_the_cost_model_of_a_stock_never_measured_is_what_the_engine_charges(research, costs, tmp_path):
    bot = sb.StockBot(_config(("D09",), unproven=()), sb.BotPaths(tmp_path), FakeNotifier(),
                      sb.ReplayProvider(research), costs=costs)
    try:
        assert bot._model_half_bps("ZZZZ_NEVER_MEASURED", "2026-12-01", 100.0) == pytest.approx(0.5)  # half a cent
        rate = bot._rate("ZZZZ_NEVER_MEASURED", "2026-12-01", 100.0)
        assert rate == pytest.approx((0.5 + costs.extra_bps) / 1e4)
    finally:
        bot.close()


def test_a_decision_made_before_the_self_check_gets_its_first_bar_opens_back(research, costs, tmp_path):
    from qlab.data import stocks
    bot = sb.StockBot(_config(("D09",), unproven=()), sb.BotPaths(tmp_path), FakeNotifier(),
                      sb.ReplayProvider(research), costs=costs)
    try:
        T = pd.Timestamp("2026-11-25")
        uni = sorted(bot.universe_keys(T))
        k = uni[0]
        bot.cache.store_opens(T, {x: 100.0 for x in uni[1:]} | {"XLK": 50.0})
        bot.cache.store_bars(k, pd.DataFrame({"t": ["2026-11-25T14:30:00Z", "2026-11-25T14:45:00Z"],
                                              "o": [99.5, 99.7], "h": [100.0, 100.0], "l": [99.0, 99.0],
                                              "c": [99.6, 99.8], "v": [10, 10], "n": [1, 1], "vw": [99.6, 99.8]}))
        got = bot._legacy_inputs(T)
        assert got["opens"][k] == 99.5 and got["open_from_first_bar"] == [k]
        assert got["fund_opens"] == {"XLK": 50.0} and "XLK" not in got["opens"]
        assert len(stocks.top200()) > 0
    finally:
        bot.close()


def test_a_stock_back_on_the_list_after_years_away_gets_the_years_in_between(tmp_path, monkeypatch):
    """B032 (the self-check's dry run, 2026-11-30): XEL came back in December 2026, last ranked in December 2023. The
    panel needs every year from its first ranked month to its last, nothing had downloaded 2024 to 2026, and the next
    decision could not have been built. The month-end REFRESH now fetches those years into the research cache."""
    from qlab.data import stocks as stockdata
    from qlab.stockbot import feed
    bars = tmp_path / "bars15"
    for key, years in (("XEL", (2023,)), ("AAPL", range(2016, 2027))):
        (bars / key).mkdir(parents=True, exist_ok=True)
        for y in years:
            (bars / key / f"{y}.csv.gz").write_text("stored")
    row = lambda m, k, r: {"month": m, "first_session": f"{m}-01", "rank": r, "key": k, "ticker": k,  # noqa: E731
                           "median_dollar_volume": 1}
    research = pd.DataFrame([row("2023-12", "XEL", 194), row("2023-12", "AAPL", 1), row("2026-11", "AAPL", 1)])
    live = pd.DataFrame([row("2026-12", "XEL", 181), row("2026-12", "AAPL", 1)])
    got = feed.missing_history(live, research_top=research, bars_dir=bars)
    assert list(got["key"]) == ["XEL"] and list(got.iloc[0]["years"]) == [2024, 2025, 2026]
    assert feed.missing_history(None, research_top=research, bars_dir=bars).empty
    assert feed.missing_history(research, research_top=research, bars_dir=bars).empty        # no live month yet
    # the REFRESH hook downloads exactly that plan, and reports problems instead of raising
    bot = sb.StockBot(_config(("D09",), unproven=()), sb.BotPaths(tmp_path / "bot"), FakeNotifier(),
                      sb.AlpacaProvider(get=lambda p, q: {"bars": [], "next_page_token": None}))
    try:
        calls = []
        monkeypatch.setattr(feed, "missing_history", lambda live_top, **k: got)
        monkeypatch.setattr(stockdata, "download_bars15", lambda plan, verbose=True: calls.append(plan) or
                            {"jobs": 3, "refused": []})
        assert bot.provider.backfill_history(bot) == [] and calls == [got]
        monkeypatch.setattr(stockdata, "download_bars15", lambda plan, verbose=True:
                            {"jobs": 3, "refused": [{"key": "XEL", "year": 2025, "error": "HTTP 500"}]})
        assert bot.provider.backfill_history(bot) == ["history backfill refused XEL 2025: HTTP 500"]

        def boom(plan, verbose=True):
            raise stockdata.StockDataError("the market is open: bars are downloaded only when it is closed")
        monkeypatch.setattr(stockdata, "download_bars15", boom)
        (err,) = bot.provider.backfill_history(bot)
        assert err.startswith("history backfill: StockDataError: the market is open")
        monkeypatch.setattr(feed, "missing_history", lambda live_top, **k: feed.pd.DataFrame(columns=feed.PLAN_COLUMNS))
        assert bot.provider.backfill_history(bot) == []                                  # nothing missing: no call
    finally:
        bot.close()


# =====================================================================================================================
# the portfolio message after the close (the owner's request of 2026-12-01)
# =====================================================================================================================
def test_the_portfolio_message_text_is_fixed():
    cfg = _config(("D09",))
    d09 = cfg.rules[0]
    books = [
        {"rule": d09, "book": "rule", "start": 10000.0, "since": "2026-11-30", "equity": 10023.6427, "pnl": 23.6427,
         "held": [("SNDK", "2026-11-30", 89.83, 93.87, 93.87 / 89.83 - 1, False),
                  ("WDC", "2026-11-30", 400.0, 210.0, 210.0 * 2 / 400.0 - 1, True),
                  ("COIN", "2026-12-01", 109.59, 109.59, None, False)],
         "sold": [("CRWD", "2026-11-17", 50.0, 52.0, 52.0 / 50.0 - 1, False)]},
        {"rule": d09, "book": "control", "start": 10000.0, "since": "2026-11-30", "equity": 10020.7649,
         "pnl": 20.7649, "held": [], "sold": []},
    ]
    fund = {"equity": 10020.14, "start": 10000.0, "pnl_day": -2.5,
            "holdings": [{"symbol": "IEF", "bot": "h004_month_end_rebalancing_flow_v1_coin", "qty": 21.713,
                          "avg_price": 91.31, "price": 92.22}]}
    sev, title, body = messages.portfolio("2026-12-01", books, fund, cfg.rules)
    assert sev == "INFO" and title == "Stock bot [SHADOW]: portfolio after the close, 2026-12-01"
    assert body == (
        "D09, the rule's own picks:\n"
        "  $10,023.64 now: +$23.64 (+0.24%) since it started with $10,000.00 on 2026-11-30; +$23.64 today\n"
        "  holding 3:\n"
        "    SNDK: bought 2026-11-30 at $89.83, closed today at $93.87 (+4.5%)\n"
        "    WDC: bought 2026-11-30 at $400.00, closed today at $210.00 (+5.0%, adjusted for a split)\n"
        "    COIN: bought today at $109.59\n"
        "  sold today: CRWD, bought 2026-11-17 at $50.00, sold at $52.00 (+4.0%)\n"
        "D09's coin-flip control (the same rules on random stocks that move about as much):\n"
        "  $10,020.76 now: +$20.76 (+0.21%) since it started with $10,000.00 on 2026-11-30; +$20.76 today\n"
        "  holding nothing: all cash\n"
        "  D09 is $2.88 ahead of its coin-flip control since the start.\n"
        "\n"
        "Fund account (the fund bots and their coin-flip controls):\n"
        "  $10,020.14 now: +$20.14 (+0.20%) since it started with $10,000.00; -$2.50 today\n"
        "  holding 1:\n"
        "    IEF for the month end rebalancing flow coin-flip control: 21.71 shares bought at $91.31 on average, "
        "$92.22 at the close (+1.0%)\n"
        "\n"
        "D09 is UNPROVEN (failed these tests in the final: t of at least 3).")
    _, _, body = messages.portfolio("2026-12-01", books[:1], {"missing": True}, cfg.rules)
    assert "Fund account (the fund bots and their coin-flip controls):\n  its report for today is not written yet" in body
    assert "coin-flip control (the same rules" not in body and "ahead of" not in body      # one book: no comparison
    _, _, body = messages.portfolio("2026-12-01", books, None, cfg.rules)
    assert "Fund account" not in body
    _, _, body = messages.portfolio("2026-12-01", [dict(books[0], equity=9990.0), books[1]], None, cfg.rules)
    assert "  D09 is $30.76 behind its coin-flip control since the start." in body
    _, _, body = messages.portfolio("2026-12-01", [dict(books[0], equity=10000.0), dict(books[1], equity=10000.001)],
                                    None, cfg.rules)
    assert "  D09 is level with its coin-flip control." in body
    many = dict(books[1], held=[(f"K{i:02d}", "2026-11-30", 10.0, 11.0, 0.1, False) for i in range(30)])
    _, _, body = messages.portfolio("2026-12-01", [many], None, cfg.rules)
    assert "holding 30:" in body and "    K24:" in body and "    K25:" not in body and "    and 5 more" in body
    assert messages._bot_label("h007_month_end_treasuries_tlt_v1") == "month end treasuries tlt"


def test_a_price_after_a_split_is_put_on_the_entry_days_scale():
    from types import SimpleNamespace
    days = pd.DatetimeIndex(["2026-11-20", "2026-11-23", "2026-11-24", "2026-11-25"])
    split = np.ones((4, 2))
    split[2, 0] = 2.0                                   # key 0 splits 2-for-1 before the open of 11-24
    split[3, 1] = 3.0
    p = SimpleNamespace(days=days, split=split)
    assert sb._split_since(p, 3, 0, "2026-11-20") == 2.0          # bought before the split
    assert sb._split_since(p, 3, 0, "2026-11-23") == 2.0          # bought at the last close before it
    assert sb._split_since(p, 3, 0, "2026-11-24") == 1.0          # bought at the split day's close: already new shares
    assert sb._split_since(p, 1, 0, "2026-11-20") == 1.0          # as of 11-23 nothing has split yet
    assert sb._split_since(p, 3, 1, "2026-11-20") == 3.0
    assert sb._split_since(p, 3, 0, "2026-11-02") == 2.0          # bought before the panel: only its own days are seen


def _fund_report(folder: Path, session: str) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    rep = {"session": session, "portfolio": {"end_equity": 10031.5, "virtual_start": 10000.0, "pnl_day": 4.25},
           "bots": [{"id": "h004_month_end_rebalancing_flow_v1", "positions": []}],
           "controls": [{"id": "h007_month_end_treasuries_tlt_v1_coin",
                         "positions": [{"symbol": "TLT", "qty": 12.5, "avg_price": 80.0, "value": 1025.0},
                                       {"symbol": "IEF", "qty": 0.0, "avg_price": 90.0, "value": 0.0}]}]}
    (folder / f"{session}.json").write_text(json.dumps(rep))


def test_the_portfolio_message_follows_the_close_once_and_matches_the_book(research, costs, tmp_path, ten_days):
    shutil.copy(Path(ten_days) / "state.db", tmp_path / "state.db")
    T = "2026-11-19"
    _fund_report(tmp_path / "fund", T)
    note = FakeNotifier()
    bot = sb.StockBot(_config(("D09",), unproven=()), sb.BotPaths(tmp_path, tmp_path / "fund"), note,
                      sb.ReplayProvider(research), costs=costs)
    try:
        _run_days(bot, [T])
        titles = [m[1] for m in note.sent]
        at = titles.index(f"Stock bot [SHADOW]: the close, {T}")
        assert titles.index(f"Stock bot [SHADOW]: portfolio after the close, {T}") == at + 1
        body = note.sent[at + 1][2]
        d = research.days.get_loc(pd.Timestamp(T))
        col = {k: j for j, k in enumerate(research.keys)}
        held_somewhere = False
        for book, head in (("rule", "D09, the rule's own picks:\n"), ("control", "D09's coin-flip control (")):
            assert head in body
            m = bot.ledger.mark(T, "D09", book)
            assert f"  {messages._money(m['equity'])} now: " in body
            pos = bot.ledger.positions("D09", book)
            held_somewhere |= bool(pos)
            for k, p in pos.items():
                t, paid = bot.ticker(k), messages._money(p["entry_price"])
                if p["entry_session"] == T:
                    assert f"    {t}: bought today at {paid}\n" in body
                else:
                    j = col[k]
                    close = float(research.C[d, j])
                    change = close * sb._split_since(research, d, j, p["entry_session"]) / p["entry_price"] - 1
                    assert (f"    {t}: bought {p['entry_session']} at {paid}, closed today at "
                            f"{messages._money(close)} ({change:+.1%}") in body
        assert held_somewhere
        gone = 0                                             # every stock that left a book at today's close is named
        for book in ("rule", "control"):
            left = set(bot.ledger.positions("D09", book))
            keys = {f["key"] for f in bot.ledger.fills(T, "CLOSE_BOOK")
                    if f["book"] == book and f["side"] == "sell" and f["key"] not in left}
            for k in keys:
                assert f"  sold today: {bot.ticker(k)}, bought " in body
            gone += len(keys)
        assert gone and body.count("  sold today: ") == gone
        assert ("Fund account (the fund bots and their coin-flip controls):\n"
                "  $10,031.50 now: +$31.50 (+0.32%) since it started with $10,000.00; +$4.25 today\n"
                "  holding 1:\n"
                "    TLT for the month end treasuries tlt coin-flip control: 12.50 shares bought at $80.00 on average, "
                "$82.00 at the close (+2.5%)") in body
        sent = list(note.sent)
        _run_days(bot, [T])                                          # once a session, however often the phases run
        assert note.sent == sent
    finally:
        bot.close()


def test_a_portfolio_message_that_cannot_be_built_never_stops_the_close(research, costs, tmp_path, ten_days,
                                                                         monkeypatch):
    shutil.copy(Path(ten_days) / "state.db", tmp_path / "state.db")

    def broken(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(messages, "portfolio", broken)
    note = FakeNotifier()
    bot = sb.StockBot(_config(("D09",), unproven=()), sb.BotPaths(tmp_path), note, sb.ReplayProvider(research),
                      costs=costs)
    try:
        T = "2026-11-19"
        _run_days(bot, [T])
        _run_days(bot, [T])
        for phase in clock.PHASES:
            assert bot.ledger.phase_status(T, phase) == "DONE", phase
        titles = [m[1] for m in note.sent]
        assert f"Stock bot [SHADOW]: the close, {T}" in titles
        assert not any("portfolio after the close" in t for t in titles)
        assert sum(f"no portfolio message on {T}" in t for t in titles) == 1
        assert bot.ledger.mark(T, "D09", "rule") is not None
    finally:
        bot.close()
