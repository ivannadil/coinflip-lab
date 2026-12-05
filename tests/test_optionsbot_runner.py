"""The options bot's own process, the fund tick's hook, the command line and the live provider (research/drafts/
options-1/SPEC.md sections 12 and 12a; test 14.9). Offline: the provider's requests go to a fake `get`, the fund tick
runs in a throwaway project home, and no process is ever started."""
from __future__ import annotations

import json
import os
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

from qlab.data import minute
from qlab.optionsbot import bot as ob
from qlab.optionsbot import clock, feed

from .live_fixtures import lab  # noqa: F401  (the fund tick's throwaway project home)
from .optionsbot_fixtures import FakeMarket, FakeNotifier, make_bot, ny, real_config, run_session

SYM = "SPY261211P00725000"


# =====================================================================================================================
# the fund tick only starts the options bot's own run, and is never failed by it
# =====================================================================================================================
def test_the_fund_tick_only_starts_the_options_bots_own_run(monkeypatch):
    import logging
    from qlab.live import tick as tick_mod
    from qlab.optionsbot import runner
    calls = []
    monkeypatch.setattr(runner, "launch", lambda now, notifier=None: calls.append(now) or {"started": 42})
    rt = SimpleNamespace(paths=SimpleNamespace(sandbox=False), notifier=FakeNotifier(), log=logging.getLogger("t"))
    out = {}
    tick_mod._options_bot(rt, ny("2026-12-11 15:46"), out)
    assert out["optionsbot"] == {"started": 42} and len(calls) == 1
    sandbox = SimpleNamespace(paths=SimpleNamespace(sandbox=True), notifier=FakeNotifier(), log=logging.getLogger("t"))
    out = {}
    tick_mod._options_bot(sandbox, ny("2026-12-11 15:46"), out)
    assert out == {} and len(calls) == 1                                        # replays never touch it


def test_a_crash_in_the_options_bot_does_not_stop_the_fund_tick(lab, monkeypatch):  # noqa: F811
    from qlab.live import tick as tick_mod
    from .live_fixtures import make_settings, write_cache

    def boom(now, notifier):
        raise RuntimeError("the options bot fell over")
    monkeypatch.setattr(tick_mod, "OPTIONS_BOT", boom)
    write_cache()
    s = make_settings([])
    out = lab.tick("2026-12-11 15:50", s)
    assert out["optionsbot"]["error"].startswith("RuntimeError") and out["failed"] == []
    assert "stockbot" in out                                                     # the stock bot ran before it
    (alert,) = [n for n in lab.notifications() if "Options bot [SHADOW]: raised RuntimeError" in n["title"]]
    assert "UNPROVEN" in alert["payload"]["embeds"][0]["description"]
    out2 = lab.tick("2026-12-11 15:55", s)
    assert out2["optionsbot"]["error"].startswith("RuntimeError")
    assert sum("Options bot [SHADOW]: raised" in n["title"] for n in lab.notifications()) == 1      # once a day


def test_with_no_configuration_the_fund_tick_finds_the_options_bot_idle(lab):  # noqa: F811
    from .live_fixtures import make_settings, write_cache
    write_cache()
    out = lab.tick("2026-12-11 15:50", make_settings([]))
    assert out["optionsbot"] == {"idle": True}                                   # no config: nothing started


# =====================================================================================================================
# the lock, the budgets, a run that died
# =====================================================================================================================
def test_the_options_bot_has_its_own_lock_and_a_stuck_run_is_killed_only_if_it_is_one(tmp_path, monkeypatch):
    import fcntl
    import time as _time
    from qlab.optionsbot import runner
    assert runner._is_optionsbot_run(os.getpid()) is False                      # pytest is not one: never killed
    with runner.bot_lock(tmp_path):
        assert runner.holder(tmp_path)["pid"] == os.getpid()
        with pytest.raises(runner.Busy):
            with runner.bot_lock(tmp_path):
                pass
    assert runner.holder(tmp_path) is None
    started = []
    monkeypatch.setattr(runner, "pending", lambda now, root=None: [])
    assert runner.launch(ny("2026-12-11 10:00"), root=tmp_path, spawn=lambda: started.append(1)) == {"idle": True}
    monkeypatch.setattr(runner, "pending", lambda now, root=None: [(pd.Timestamp("2026-12-11"), "OPEN_BOOK", "run")])
    out = runner.launch(ny("2026-12-11 10:00"), root=tmp_path, spawn=lambda: type("P", (), {"pid": 7})())
    assert out == {"started": 7, "due": ["2026-12-11:OPEN_BOOK"]}
    assert json.loads((tmp_path / "last_start.json").read_text())["pid"] == 7
    fh = open(runner.lock_path(tmp_path), "a+")
    fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    fh.seek(0)
    fh.truncate()
    fh.write(json.dumps({"pid": 99999999, "started": _time.time() - 2400}))
    fh.flush()
    killed = []
    monkeypatch.setattr(runner.os, "kill", lambda pid, sig: killed.append(pid))
    out = runner.launch(ny("2026-12-11 10:00"), root=tmp_path, spawn=lambda: started.append(1))
    assert out.get("busy") and not killed                                        # not an options-bot process
    monkeypatch.setattr(runner, "_is_optionsbot_run", lambda pid: True)
    note = FakeNotifier()
    out = runner.launch(ny("2026-12-11 10:00"), notifier=note, root=tmp_path, spawn=lambda: started.append(1))
    assert out["killed"] == 99999999 and killed == [99999999]
    assert sum("stuck run" in t for _, t, _ in note.sent) == 1 and "UNPROVEN" in note.sent[0][2]
    fcntl.flock(fh, fcntl.LOCK_UN)
    fh.close()
    assert not started


def test_a_run_over_its_time_budget_is_stopped_and_alerted_once_and_errors_too(tmp_path):
    import time as _time
    from qlab.optionsbot import runner
    from qlab.optionsbot.ledger import Ledger
    note = FakeNotifier()

    def slow(now, notifier, live_clock=None, deadline=None, root=None):
        _time.sleep(3)
        return {"ran": ["never"]}
    t0 = _time.monotonic()
    assert runner.run(notifier=note, root=tmp_path, hook=slow, hard_budget=0.3) == {"over_budget": True}
    assert _time.monotonic() - t0 < 2.5
    runner.run(notifier=note, root=tmp_path, hook=slow, hard_budget=0.3)
    assert sum("time budget" in t for _, t, _ in note.sent) == 1
    led = Ledger(tmp_path / "state.db")
    try:
        assert any(i["cause"] == "runner:over_budget" for i in led.incidents())
    finally:
        led.close()

    def broken(now, notifier, live_clock=None, deadline=None, root=None):
        raise KeyError("boom")
    assert runner.run(notifier=note, root=tmp_path, hook=broken)["error"].startswith("KeyError")
    runner.run(notifier=note, root=tmp_path, hook=broken)
    assert sum("raised KeyError" in t for _, t, _ in note.sent) == 1
    assert json.loads((tmp_path / "last_finish.json").read_text())["pid"] == os.getpid()


def test_a_run_that_died_before_its_finish_line_is_reported_once(tmp_path, monkeypatch):
    import time as _time
    from qlab.optionsbot import runner
    note = FakeNotifier()
    monkeypatch.setattr(runner, "pending", lambda now, root=None: [])
    runner._write_json(tmp_path / "last_start.json", {"pid": 4242, "at": _time.time() - 60})
    runner.launch(ny("2026-12-11 10:00"), notifier=note, root=tmp_path)
    assert note.sent == []                                                       # one minute: still running
    runner._write_json(tmp_path / "last_start.json", {"pid": 4242, "at": _time.time() - 2000})
    runner.launch(ny("2026-12-11 10:00"), notifier=note, root=tmp_path)
    runner.launch(ny("2026-12-11 10:02"), notifier=note, root=tmp_path)
    assert sum("died" in t for _, t, _ in note.sent) == 1


def test_what_the_fund_tick_sees_is_due(tmp_path, monkeypatch):
    from qlab.optionsbot import runner
    from qlab.optionsbot import config as cfg_mod
    monkeypatch.setattr(cfg_mod, "load", lambda path=None: real_config())
    assert runner.pending(ny("2026-12-07 09:51"), root=tmp_path) == [("first run", "", "")]
    bot, m, _ = make_bot(tmp_path)
    run_session(bot, m, "2026-12-07")
    bot.close()
    assert runner.pending(ny("2026-12-07 23:00"), root=tmp_path) == []
    assert runner.pending(ny("2026-12-08 09:51"), root=tmp_path) == [(pd.Timestamp("2026-12-08"), "OPEN_BOOK", "run")]
    assert runner.pending(ny("2026-12-08 15:35"), root=tmp_path) == []            # due, but a quiet window
    monkeypatch.setattr(cfg_mod, "load", lambda path=None: cfg_mod.OptionsBotConfig())
    assert runner.pending(ny("2026-12-08 09:51"), root=tmp_path) == []            # no books: idle


# =====================================================================================================================
# the command line
# =====================================================================================================================
def test_run_phase_refuses_outside_its_window_and_a_dry_run_never_touches_the_live_files(tmp_path, monkeypatch, capsys):
    from qlab.optionsbot import cli as obcli
    live = tmp_path / "live"
    bot, m, _ = make_bot(live)
    run_session(bot, m, "2026-12-07")
    bot.close()
    before = {p: p.read_bytes() for p in live.rglob("*") if p.is_file()}
    monkeypatch.setattr(ob.BotPaths, "live", classmethod(lambda cls: cls(live)))
    monkeypatch.setattr(clock, "as_ny", lambda now=None: ny("2026-12-08 10:00") if now is None else
                        (pd.Timestamp(now).tz_convert(clock.NY) if pd.Timestamp(now).tzinfo else
                         pd.Timestamp(now).tz_localize(clock.NY)))
    monkeypatch.setattr("qlab.optionsbot.config.load", lambda *a, **k: real_config())
    args = SimpleNamespace(action="run-phase", arg="DECIDE", dry_run=False, owner_yes=False)
    assert obcli.cmd_optionsbot(args) == 1 and "refused" in capsys.readouterr().out
    args = SimpleNamespace(action="run-phase", arg="CLOSE_BOOK", dry_run=False, owner_yes=False)
    assert obcli.cmd_optionsbot(args) == 1                                       # 10:00: not before 16:20
    seen = {}

    def fake_run_phase(self, session, phase, now=None, force=False):
        seen["root"], seen["force"] = self.paths.root, force
        self.ledger.set_phase(session, phase, "DONE", {})
        (self.paths.inputs / "x.json.gz").write_bytes(b"x")
        return {"status": "DONE"}
    monkeypatch.setattr(ob.OptionsBot, "run_phase", fake_run_phase)
    args = SimpleNamespace(action="run-phase", arg="DECIDE", dry_run=True, owner_yes=False)
    assert obcli.cmd_optionsbot(args) == 0
    assert seen["force"] is True and seen["root"] != live and not Path(seen["root"]).exists()
    after = {p: p.read_bytes() for p in live.rglob("*") if p.is_file() and p.name != "lock"}
    assert after == {p: b for p, b in before.items() if p.name != "lock"}


def test_resume_and_status_from_the_command_line(tmp_path, monkeypatch, capsys):
    from qlab.optionsbot import cli as obcli
    live = tmp_path / "live"
    bot, m, _ = make_bot(live)
    run_session(bot, m, "2026-12-07")
    bot.ledger.set_flag("suspended:O01", {"session": "2026-12-07", "why": "kill rule A: made up"})
    bot.close()
    monkeypatch.setattr(ob.BotPaths, "live", classmethod(lambda cls: cls(live)))
    monkeypatch.setattr("qlab.optionsbot.config.load", lambda *a, **k: real_config())
    assert obcli.cmd_optionsbot(SimpleNamespace(action="status", arg=None, dry_run=False, owner_yes=False)) == 0
    text = capsys.readouterr().out
    assert "stage SHADOW (PAPER: no orders)" in text and "SUSPENDED O01" in text and "O02.n4.control" in text
    assert obcli.cmd_optionsbot(SimpleNamespace(action="resume", arg="O01", dry_run=False, owner_yes=False)) == 1
    assert "refused" in capsys.readouterr().out
    assert obcli.cmd_optionsbot(SimpleNamespace(action="resume", arg="O01", dry_run=False, owner_yes=True)) == 0
    assert "resumed" in capsys.readouterr().out
    bot2 = ob.OptionsBot(real_config(), ob.BotPaths(live), FakeNotifier(), FakeMarket())
    try:
        assert not bot2.ledger.get_flag("suspended:O01")
        assert bot2.ledger.get_flag("resumed:O01")["base_session"] == "2026-12-07"
    finally:
        bot2.close()


def test_the_command_is_registered_and_a_broken_package_never_stops_other_commands(lab, monkeypatch, capsys):  # noqa: F811
    from qlab import cli
    from qlab.optionsbot import cli as obcli
    with pytest.raises(SystemExit) as ok:
        cli.main(["optionsbot", "--help"])
    assert ok.value.code == 0 and "run-phase" in capsys.readouterr().out

    def broken(sub):
        raise RuntimeError("the options package is broken")
    monkeypatch.setattr(obcli, "register", broken)
    with pytest.raises(SystemExit) as other:
        cli.main(["stockbot", "--help"])                                         # the other commands still build
    assert other.value.code == 0
    err = capsys.readouterr().err
    assert "qlab optionsbot is unavailable (RuntimeError" in err
    assert (lab.paths.logs / "optionsbot-import.log").exists()


# =====================================================================================================================
# the live provider: every read through the data fence, the requests it sends
# =====================================================================================================================
def pd_ts(text):
    return pd.Timestamp(text, tz="America/New_York")


def test_the_options_bot_reads_only_through_the_fence():
    """The live provider calls qlab.data.minute._get (looked up at call time) and nothing else: every path it asks
    for is one the fence admits."""
    import inspect
    src = inspect.getsource(feed)
    assert "import requests" not in src and "https://" not in src           # no other way out
    asked = []

    def fake_get(path, params, session=None):
        assert minute._PATH.fullmatch(path), path
        if path in minute._OPTION_MULTI:
            for name in params["symbols"].split(","):
                minute._option_symbol(name)
        asked.append(path)
        return {"snapshots": {}, "bars": [], "trades": {}, "corporate_actions": {"cash_dividends": []}}
    p = feed.AlpacaProvider(get=fake_get)
    p.chain("2026-12-11", 677.1, 735.4, "2026-12-11", "2027-01-25")
    p.snapshots([SYM])
    p.option_trades(SYM, "2026-12-11 15:40", "2026-12-11 15:50")
    p.spy_minute_bars("2026-12-11", pd_ts("2026-12-11 15:30"))
    p.spy_bar_close_at(pd_ts("2026-12-11 15:43:10"))
    p.spy_dividend("2026-12-18")
    assert sorted(set(asked)) == ["/v1/corporate-actions", "/v1beta1/options/snapshots",
                                  "/v1beta1/options/snapshots/SPY", "/v1beta1/options/trades", "/v2/stocks/SPY/bars"]


def test_the_providers_requests_and_answers():
    asked = []
    pages = {}

    def fake_get(path, params, session=None):
        asked.append((path, dict(params)))
        key = (path, params.get("page_token"))
        return pages.get(key, {})
    p = feed.AlpacaProvider(get=fake_get)
    snap = {"latestQuote": {"bp": 6.0, "ap": 6.1, "bs": 1, "as": 2, "t": "2026-12-11T20:44:00Z"}}
    pages[("/v1beta1/options/snapshots/SPY", None)] = {"snapshots": {SYM: snap}, "next_page_token": "p2"}
    pages[("/v1beta1/options/snapshots/SPY", "p2")] = {"snapshots": {"SPY261211P00726000": snap}}
    got = p.chain(pd.Timestamp("2026-12-11"), 677.11449, 735.36081, pd.Timestamp("2026-12-11").date(),
                  pd.Timestamp("2027-01-25").date())
    assert set(got) == {SYM, "SPY261211P00726000"} and got[SYM] == snap
    path, params = asked[0]
    assert path == "/v1beta1/options/snapshots/SPY" and params == {
        "feed": "indicative", "type": "put", "expiration_date_gte": "2026-12-11", "expiration_date_lte": "2027-01-25",
        "strike_price_gte": "677.11", "strike_price_lte": "735.37", "limit": 1000}
    assert asked[1][1]["page_token"] == "p2" and len(p.responses) == 2
    asked.clear()
    syms = [f"SPY261211P00{k:03d}000" for k in range(600, 750)]
    p.snapshots(syms)
    assert [len(a[1]["symbols"].split(",")) for a in asked] == [100, 50]
    assert all(a[1]["feed"] == "indicative" for a in asked)
    asked.clear()
    pages[("/v1beta1/options/trades", None)] = {"trades": {SYM: [{"t": "2026-12-11T20:45:00Z", "p": 6.05, "s": 1,
                                                                  "x": "C", "c": "I"}]}}
    assert p.option_trades(SYM, pd_ts("2026-12-11 15:40"), pd_ts("2026-12-11 15:50")) == [
        {"t": "2026-12-11T20:45:00Z", "p": 6.05, "s": 1}]
    assert asked[0][1] == {"symbols": SYM, "start": "2026-12-11T20:40:00Z", "end": "2026-12-11T20:50:00Z",
                           "limit": 10000, "sort": "asc"}
    asked.clear()
    pages[("/v2/stocks/SPY/bars", None)] = {"bars": [
        {"t": "2026-12-11T20:28:00Z", "o": 1, "h": 1, "l": 1, "c": 700.1, "v": 5},
        {"t": "2026-12-11T20:29:00Z", "o": 1, "h": 1, "l": 1, "c": 700.2, "v": 5},
        {"t": "2026-12-11T20:30:00Z", "o": 1, "h": 1, "l": 1, "c": 999.0, "v": 5}]}      # ends 15:31: dropped
    bars = p.spy_minute_bars(pd.Timestamp("2026-12-11"), pd_ts("2026-12-11 15:30"))
    assert [b["c"] for b in bars] == [700.1, 700.2]
    assert asked[0][1]["end"] == "2026-12-11T20:29:59Z" and asked[0][1]["start"] == "2026-12-11T14:30:00Z"
    assert asked[0][1]["feed"] == "sip" and asked[0][1]["timeframe"] == "1Min"
    assert p.spy_bar_close_at(pd.Timestamp("2026-12-11T20:29:41Z")) == 700.2
    assert asked[-1][1]["start"] == "2026-12-11T20:29:00Z" and asked[-1][1]["end"] == "2026-12-11T20:29:59Z"
    assert p.spy_bar_close_at(pd.Timestamp("2026-12-11T20:05:00Z")) is None
    pages[("/v1/corporate-actions", None)] = {"corporate_actions": {"cash_dividends": [
        {"symbol": "SPY", "ex_date": "2026-12-18", "rate": 1.95}, {"symbol": "SPY", "ex_date": "2026-12-19", "rate": 9}]}}
    assert p.spy_dividend(pd.Timestamp("2026-12-18")) == 1.95
    assert asked[-1][1] == {"symbols": "SPY", "types": "cash_dividend", "start": "2026-12-18", "end": "2027-03-20",
                            "limit": 1000}

    def failing(path, params, session=None):
        raise minute.MinuteDataError("HTTP 500: busy")
    q = feed.AlpacaProvider(get=failing)
    for call in (lambda: q.chain("2026-12-11", 1, 2, "2026-12-11", "2026-12-12"), lambda: q.snapshots([SYM]),
                 lambda: q.option_trades(SYM, pd_ts("2026-12-11 15:40"), pd_ts("2026-12-11 15:50")),
                 lambda: q.spy_minute_bars("2026-12-11", pd_ts("2026-12-11 15:30")),
                 lambda: q.spy_bar_close_at(pd_ts("2026-12-11 15:40"))):
        with pytest.raises(feed.FeedError):
            call()


def test_a_live_decision_through_the_provider_stores_every_raw_answer_once(tmp_path):
    """The live path end to end with Alpaca's answers made up (no network): bars, a chain of two pages, the decision,
    and the inputs file, where each raw answer is kept and each snapshot is stored once."""
    import gzip
    from qlab import cal
    from qlab.optionsbot import engine

    def snap(sym):
        o = engine.parse_occ(sym)
        T = (cal.session_close(pd.Timestamp(engine.expiry_session(o.expiry))) - pd_ts("2026-12-11 15:44")).days + 0.3
        p = engine.bs_put(700.4, o.strike, max(T, 0.01) / 365, 0.04, 0.01, 0.3)
        return {"latestQuote": {"bp": round(max(p - 0.02, 0), 2), "ap": round(p + 0.02, 2), "bs": 10, "as": 10,
                                "bx": "C", "ax": "C", "t": "2026-12-11T20:44:00.123456789Z"},
                "greeks": {"delta": -0.5}, "impliedVolatility": 0.3}

    def fake_get(path, params, session=None):
        assert minute._PATH.fullmatch(path), path
        if path == "/v2/stocks/SPY/bars":
            start, end = pd.Timestamp(params["start"]), pd.Timestamp(params["end"])
            n = int((end - start).total_seconds() // 60) + 1
            return {"bars": [{"t": (start + pd.Timedelta(minutes=i)).strftime("%Y-%m-%dT%H:%M:%SZ"), "o": 700.4,
                              "h": 700.4, "l": 700.4, "c": 700.4, "v": 100, "n": 1, "vw": 700.4} for i in range(n)]}
        if path == "/v1beta1/options/snapshots/SPY":
            syms = sorted(engine.occ_symbol("SPY", d.date(), "P", k)
                          for d in cal.sessions(params["expiration_date_gte"], params["expiration_date_lte"])
                          for k in range(int(float(params["strike_price_gte"])) + 1,
                                         int(float(params["strike_price_lte"])) + 1))
            half = len(syms) // 2
            if params.get("page_token") is None:
                return {"snapshots": {s: snap(s) for s in syms[:half]}, "next_page_token": "p2"}
            return {"snapshots": {s: snap(s) for s in syms[half:]}, "next_page_token": None}
        if path == "/v1beta1/options/snapshots":
            return {"snapshots": {s: snap(s) for s in params["symbols"].split(",")}}
        raise AssertionError(f"unexpected request {path}")
    p = feed.AlpacaProvider(get=fake_get)
    p.tbill_asof = lambda session: (0.04, "2026-12-10")
    bot = ob.OptionsBot(real_config("2026-12-11"), ob.BotPaths(tmp_path), FakeNotifier(), p)
    try:
        assert bot.run_phase("2026-12-11", "OPEN_BOOK", ny("2026-12-11 09:51"))["status"] == "DONE"
        assert bot.run_phase("2026-12-11", "DECIDE", ny("2026-12-11 15:46"))["status"] == "DONE"
        rec = json.loads(gzip.decompress((tmp_path / "inputs" / "2026-12-11.json.gz").read_bytes()))
        assert rec["reference"] == 700.4 and rec["rate"] == 0.04 and rec["rate_asof"] == "2026-12-10"
        raw_chain = [r for r in rec["raw"] if r["path"] == "/v1beta1/options/snapshots/SPY"]
        assert len(raw_chain) == 2 and raw_chain[0]["body"]["next_page_token"] == "p2"
        assert raw_chain[0]["params"]["feed"] == "indicative" and raw_chain[0]["params"]["type"] == "put"
        assert all(isinstance(r["body"]["snapshots"], list) for r in raw_chain)
        assert sorted(raw_chain[0]["body"]["snapshots"] + raw_chain[1]["body"]["snapshots"]) == sorted(rec["chain"])
        assert rec["chain"]["SPY261218P00700000"]["latestQuote"]["t"] == "2026-12-11T20:44:00.123456789Z"
        raw_bars = [r for r in rec["raw"] if r["path"] == "/v2/stocks/SPY/bars"]
        assert raw_bars[0]["params"]["end"] == "2026-12-11T20:29:59Z" and len(raw_bars[0]["body"]["bars"]) == 360
        assert len(rec["bars"]) == 360 and rec["bars"][-1]["t"] == "2026-12-11T20:29:00Z"
        sold = {f["book"]: f["symbol"] for f in bot.fills("2026-12-11") if f["step"] == "sale"}
        assert sold["O01"] == "SPY261218P00700000" and sold["O02"] == "SPY261214P00700000"
        assert "APCA" not in json.dumps(rec) and "PK" not in json.dumps(rec.get("requests"))   # no key stored
    finally:
        bot.close()


def test_alpacas_dividend_is_found_when_its_interval_runs_on_the_payable_date():
    """The review's case: Alpaca's corporate actions filter on `process_date`, the payable date (about six weeks after
    the ex-date). A one-day window on the ex-date found nothing; the 92-day window finds it, across pages, once."""
    action = {"id": "a1", "symbol": "SPY", "ex_date": "2026-12-18", "record_date": "2026-12-18",
              "payable_date": "2027-01-29", "process_date": "2027-01-29", "rate": 1.95}
    other = {**action, "id": "a2", "ex_date": "2026-09-18", "process_date": "2026-10-30", "rate": 1.89}

    def fake_get(path, params, session=None):
        assert path == "/v1/corporate-actions" and params["types"] == "cash_dividend"
        start, end = params["start"], params["end"]
        found = [x for x in (action, other) if start <= x["process_date"] <= end]
        if params.get("page_token") is None:                                  # two pages, the action on both
            return {"corporate_actions": {"cash_dividends": found}, "next_page_token": "p2"}
        return {"corporate_actions": {"cash_dividends": found}, "next_page_token": None}
    p = feed.AlpacaProvider(get=fake_get)
    assert p.spy_dividend(pd.Timestamp("2026-12-18")) == 1.95                 # counted once, not twice
    assert p.spy_dividend(pd.Timestamp("2026-12-17")) == 0.0                  # an ex-date match, not a window match
    narrow = [x for x in (action, other) if "2026-12-18" <= x["process_date"] <= "2026-12-18"]
    assert narrow == []                                                       # what the old one-day window saw


def test_the_daily_spy_file_is_the_record_of_spys_dividends(lab, monkeypatch):  # noqa: F811
    from .live_fixtures import write_cache
    write_cache(end="2026-12-18", dividends={("SPY", "2026-12-18"): 1.90})
    p = feed.AlpacaProvider(get=lambda path, params, session=None: (_ for _ in ()).throw(
        minute.MinuteDataError("HTTP 500")))
    assert p.tbill(pd.Timestamp("2026-12-11")) == pytest.approx(0.04)
    assert p.tbill_asof(pd.Timestamp("2026-12-12")) == (pytest.approx(0.04), "2026-12-11")
    assert p.spy_dividend_file(pd.Timestamp("2026-12-18")) == pytest.approx(1.90)      # the ex-date's row
    assert p.spy_dividend_file(pd.Timestamp("2026-12-17")) == 0.0                     # covered, no dividend: 0
    assert p.spy_dividend_file(pd.Timestamp("2026-12-21")) is None                     # not reached yet: unknown
    with pytest.raises(feed.FeedError):                                               # Alpaca down: no number
        p.spy_dividend(pd.Timestamp("2026-12-18"))


