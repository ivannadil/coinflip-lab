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
    try:
        for T in sessions:
            for phase in clock.PHASES:
                res = bot.run_phase(T, phase, clock.times(T)[phase] + pd.Timedelta(minutes=1))
                assert res.get("status") == "DONE", (T, phase, res)
    finally:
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
            if equity is not None:
                assert abs(m["equity"] - equity * (1 + m["ret"])) < 1e-6
                assert abs(m["pnl"] - equity * m["ret"]) < 1e-6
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
    assert [t[p].strftime("%H:%M") for p in ("OPEN_BOOK", "DECIDE", "DECIDE_LAST", "CLOSE_BOOK", "REFRESH")] == \
        ["09:50", "15:47", "15:58", "16:20", "16:40"]
    e = clock.times("2026-11-27")                                          # the day after Thanksgiving: 13:00 close
    assert [e[p].strftime("%H:%M") for p in ("OPEN_BOOK", "DECIDE", "DECIDE_LAST", "CLOSE_BOOK", "REFRESH")] == \
        ["09:50", "12:47", "12:58", "13:20", "13:40"]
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
        ("2026-11-25", "CLOSE_BOOK", "run"), ("2026-11-25", "REFRESH", "run"), ("2026-11-27", "OPEN_BOOK", "run")]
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
    assert d09.title == "D09 UNPROVEN (failed the final: t of at least 3)" and d08.title == "D08"
    sev, title, body = messages.decide("2026-11-25", d09, [("GEV", "fell most against its sector over trading hours")],
                                       [("CRWD", "its holding period ended")], 20, None, cfg.rules)
    assert sev == "INFO"
    assert title == "Stock bot [SHADOW]: D09 UNPROVEN (failed the final: t of at least 3), decisions for the close, 2026-11-25"
    assert body == ("Buy at the close (1):\n  GEV: fell most against its sector over trading hours\n"
                    "Sell at the close (1):\n  CRWD: its holding period ended\nHolding 20 after the close.\n\n"
                    "D09 is UNPROVEN (failed the final: t of at least 3).")
    sev, title, body = messages.decide("2026-11-25", d08, [], [], 19, "the sector fund XLE has no bar or open today",
                                       cfg.rules)
    assert sev == "WARNING" and title == "Stock bot [SHADOW]: D08, decisions for the close, 2026-11-25"
    assert body == ("No new entries today: the sector fund XLE has no bar or open today.\n"
                    "No change. Holding 19 after the close.\n\nD09 is UNPROVEN (failed the final: t of at least 3).")
    assert messages.open_book("2026-11-25", {}, cfg.rules) is None
    sev, title, body = messages.open_book("2026-11-25", {"D08": {"rule": [("AAPL", 190.5)], "control": [("MSFT", 410.0)]}},
                                          cfg.rules)
    assert title == "Stock bot [SHADOW]: sold at the open, 2026-11-25"
    assert body == ("D08: sold 1 at the open: AAPL $190.50\nD08 coin-flip control: sold 1: MSFT $410.00\n\n"
                    "D09 is UNPROVEN (failed the final: t of at least 3).")
    sev, title, body = messages.close_book("2026-11-25", {"D09": {
        "bought": [("GEV", 600.0)], "sold": [], "pnl": -12.5, "ret": -0.0025, "equity": 4987.5, "control_pnl": 3.0,
        "control_ret": 0.0006, "control_equity": 5003.0, "held": ["GEV", "GOOG"]}}, cfg.rules)
    assert title == "Stock bot [SHADOW]: the close, 2026-11-25"
    assert body == ("D09 UNPROVEN (failed the final: t of at least 3):\n  bought 1 at the close: GEV $600.00\n"
                    "  today -12.50 dollars (-0.25%), equity $4,987.50; coin-flip control +3.00 (+0.06%), equity "
                    "$5,003.00\n  holding 2: GEV, GOOG\n\nD09 is UNPROVEN (failed the final: t of at least 3).")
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
        assert "UNPROVEN (failed the final: t of at least 3)" in m["title"] + m["body"]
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
    assert unproven.label == "UNPROVEN (failed the final: matched twins p at most 0.05; t of at least 2)"
    from qlab.stockbot.config import load
    real = load(Path(__file__).resolve().parents[1] / "config" / "stockbot.yaml")    # the owner's fallback: D09 only
    assert real.stage == "shadow" and real.capital == 10000.0 and real.control_seed == 11
    assert [(r.id, r.strategy, r.capital_fraction, r.proven) for r in real.rules] == \
        [("D09", "trading_hours_residual_reversal", 1.0, False)]
    assert real.rules[0].title == ("D09 UNPROVEN (failed the final: beat its coin-flip twins (p 0.078); "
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
        assert bot.run_due(_ny("2026-11-25 15:50")) == {"ran": [], "skipped": [], "failed": [], "idle": True}
        ok, why = sb.promotion_check(bot, owner_yes=True)
        assert not ok and why.startswith("refused")
    finally:
        bot.close()
    cfg = _config(("D09",))
    bot = sb.StockBot(cfg, sb.BotPaths(tmp_path / "b"), FakeNotifier(), sb.ReplayProvider(None))
    try:
        text = sb.format_status(bot.status())
        assert "D09 UNPROVEN (failed the final: t of at least 3)" in text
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
        assert all(p in ("/v2/stocks/bars", "/v1/corporate-actions") or (p.startswith("/v2/stocks/") and
                                                                          p.endswith("/bars")) for p in fake.paths)
        assert len(fake.paths) < 70                                   # two refreshes and two decisions in all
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


def test_the_stop_rules_flag_and_suspend_and_a_suspended_bot_only_sells(research, costs, tmp_path, ten_days):
    shutil.copy(Path(ten_days) / "state.db", tmp_path / "state.db")
    note = FakeNotifier()
    bot = sb.StockBot(_config(("D09",), unproven=()), sb.BotPaths(tmp_path), note, sb.ReplayProvider(research),
                      costs=costs)
    r = bot.cfg.rules[0]
    try:
        days = cal.sessions("2026-11-05", "2026-11-18")
        assert bot.stop_state(r, days[-1])["sessions"] == 10
        with bot.ledger.tx() as con:                       # make the book fall 12% from its peak by the tenth session
            for i, T in enumerate(days):
                eq = 10000.0 * (1.0 + 0.01 * i) if i < 9 else 10800.0 * 0.88
                bot.ledger.put_mark(con, T, r.id, "rule", eq, 0.0, 0.0, 0.0, 20)
        st = bot.stop_state(r, days[-1])
        assert st["flags"] and not st["suspend"] and abs(st["fall"] - 0.12) < 1e-9
        bot.apply_stop_rules(r, days[-1])
        assert not bot.ledger.get_flag("suspended") and any("stop-rule warning" in m[1] for m in note.sent)
        with bot.ledger.tx() as con:                       # 17% below its peak within ten sessions: suspend
            bot.ledger.put_mark(con, days[-1], r.id, "rule", 10800.0 * 0.83, 0.0, 0.0, 0.0, 20)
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
        with bot.ledger.tx() as con:
            for i, T in enumerate(days):                  # flat, then a 21% fall on the last session (130 and more)
                eq = 10000.0 if i < len(days) - 1 else 7900.0
                bot.ledger.put_mark(con, T, r.id, "rule", eq, 0.0, 0.0, 0.0, 20)
        st = bot.stop_state(r, days[-1])
        assert st["sessions"] > 126 and st["suspend"]
        assert any("ten sessions" in x for x in st["suspend"]) and not any("peak" in x for x in st["suspend"])
        assert any("peak" in x for x in st["flags"]) is False                # 21% is under the 42% flag at this age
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
