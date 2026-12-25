"""Blind tests of the stack bot, card H043's shadow bot (research/drafts/stack-2/BOT-SPEC.md, tests A to L).

Written from BOT-SPEC.md (aba09bc), BOT-SPEC-DECISIONS.md (616dfd9, which wins over the spec) and the card
research/hypotheses/H043-long-short-stock-stack.md (which wins over both), and from the research code at 616dfd9.
The builder's branch was never read. Every test starts by importing the bot's package, so on a branch without the
bot every test fails on import and on nothing else.

Made-up data only (tests/_stackbot_spec_support.py builds the worlds): no network (a tripwire fails any attempt), no
.env, no live folder (every bot runs in a throwaway project home). Where the spec leaves something open, the test's
docstring and tests/STACKBOT_TEST_NOTES.md say how it was read; every interface guess is in the support module.

Groups: A wiring and isolation; B clock; config; D decisions and the first run; E control; F books; C data; G checks,
counts, kill levels, notice and label; H status and line; I runner; K prompt.
"""
from __future__ import annotations

import ast
import fcntl
import importlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from qlab import cal

from . import _stackbot_spec_support as sp
from ._stackbot_spec_support import NY_, S, day, nxt, prv, run_time
from .live_fixtures import bot as fund_bot
from .live_fixtures import lab, make_settings, write_cache  # noqa: F401  (the fund tick's throwaway home)

W0_SEED = 7                       # a world whose nine sleeves are all live at the first run (N2 too)
BASE_END = "2027-05-28"           # 25 decision days after the first run (D8), holidays and early closes on the way
SNAPS = ("2026-12-16", "2026-12-17", "2026-12-18", "2026-12-30", "2027-01-08", "2027-01-11", "2027-01-12",
         "2027-01-13", "2027-01-14")
LABEL = "UNPROVEN"


@pytest.fixture(autouse=True)
def _guarded(tmp_path):
    """Every test: the network tripwire and the key guards, and an empty throwaway home as QLAB_HOME (never the repo,
    never the live folder)."""
    with sp.guards():
        home = sp.Home(tmp_path / "default-home")
        with home.activate():
            yield


# =====================================================================================================================
# the base run: world W0, first run 2026-12-15, every session to 2027-05-28
# =====================================================================================================================
@pytest.fixture(scope="module")
def W0():
    return sp.make_world(seed=W0_SEED)


@pytest.fixture(scope="module")
def base(tmp_path_factory, W0):
    """The bot run as live: the first run after the close of 2026-12-15 (16:18 New York), then one run a minute after
    each session's run time (13:18 on an early close) to 2027-05-28. The line is read a minute after each run, and
    the bot's folder is copied at the sessions in SNAPS for the scenarios."""
    sp.built()
    root = tmp_path_factory.mktemp("base")
    with sp.guards():
        home = sp.Home(root / "home", W0)
        sim = sp.Sim(home, W0)
        snaps, lines = {}, {}
        sim.session(sp.START)
        snaps["first"] = sim.snapshot(root / "snap-first")
        lines[sp.START] = sim.line(run_time(sp.START) + pd.Timedelta(minutes=2))
        for s in cal.sessions(nxt(sp.START), S(BASE_END)):
            sim.session(s)
            lines[day(s)] = sim.line(run_time(s) + pd.Timedelta(minutes=2))
            if day(s) in SNAPS:
                snaps[day(s)] = sim.snapshot(root / f"snap-{day(s)}")
        final = sp.files_sha(home.bot_root)
    oracle = sp.Oracle(W0, sp.START, BASE_END, sim.costs)
    return SimpleNamespace(home=home, sim=sim, snaps=snaps, lines=lines, oracle=oracle, world=W0, root=root,
                           final=final)


@pytest.fixture(scope="module")
def led(base):
    return base.sim.ledger()


def scenario(base, tmp_path, snap: str, world=None, name="scn", **home_kw) -> sp.Sim:
    """A new home whose bot folder is a copy of the base run's at `snap` (the bot's files must not depend on where
    they live: the dry run of section 16 copies them too), with `world` as the market from then on."""
    world = world if world is not None else base.world
    home = sp.Home(tmp_path / name, world, **home_kw)
    shutil.copytree(base.snaps[snap], home.bot_root)
    return sp.Sim(home, world, costs=base.sim.costs)


def booked_sessions(first=sp.START, last=BASE_END):
    return [day(s) for s in cal.sessions(nxt(first), S(last))]


# =====================================================================================================================
# A. wiring and isolation (spec 14.1, 14.2, rules R1 to R3, R9)
# =====================================================================================================================
def _fund_day(home_dir: Path, stack_mode: str, monkeypatch) -> dict:
    """One day of fund ticks (2026-12-16) in its own home, with one fund bot and recording D09 and options hooks.
    stack_mode: "raise" (STACK_BOT raises RuntimeError("boom")), "idle" (STACK_BOT returns {"idle": True}) or
    "none" (tick._stack_bot is lambda rt, now, out: None)."""
    from qlab.live import quotes as qmod
    from qlab.live import tick as tick_mod
    from qlab.live.paths import Paths
    from qlab.notify.discord import Notifier
    calls = []
    home = sp.Home(home_dir)
    outs = []
    with home.activate():
        with pytest.MonkeyPatch.context() as mp:
            mp.setattr(tick_mod, "STOCK_BOT", lambda now, notifier: calls.append(("stock", str(now))) or {"s": 1})
            mp.setattr(tick_mod, "OPTIONS_BOT", lambda now, notifier: calls.append(("options", str(now))) or {"o": 1})
            if stack_mode == "raise":
                def boom(now):
                    calls.append(("stack", str(now)))
                    raise RuntimeError("boom")
                mp.setattr(tick_mod, "STACK_BOT", boom)
            elif stack_mode == "idle":
                mp.setattr(tick_mod, "STACK_BOT", lambda now: calls.append(("stack", str(now))) or {"idle": True})
            else:
                mp.setattr(tick_mod, "_stack_bot", lambda rt, now, out: None)
            write_cache()
            settings = make_settings([fund_bot("night_spy", "overnight_hold", frac=0.2, params={"symbol": "SPY"})])
            paths = Paths.live().ensure()
            for t in ("08:45", "09:36", "15:30", "16:11", "16:18", "16:40"):
                now = NY_(f"2026-12-16 {t}")
                outs.append(tick_mod.tick(now, paths=paths, settings=settings,
                                          quotes=qmod.ReplayQuotes(now.tz_localize(None).normalize()), refresh=None,
                                          notifier=Notifier(paths, env={})))
        con = sqlite3.connect(paths.paper_db)
        try:
            dump = list(con.iterdump())
        finally:
            con.close()
        notes = paths.notifications.read_text() if paths.notifications.exists() else ""
        reports = {p.name: p.read_text() for p in sorted(paths.daily_reports.glob("*"))}
        stackdir = (home.root / "var" / "stackbot").exists()

    def norm(x):
        """The home's path and wall-clock stamps (today's real date, in any time zone) made neutral: the two labs
        run seconds apart in different folders."""
        text = json.dumps(x, sort_keys=True, default=str)
        for prefix in {str(home.root), str(home.root.resolve())}:
            text = text.replace(prefix, "<HOME>")
        real = pd.Timestamp.now(tz="UTC")
        dates = {f"{real + pd.Timedelta(days=k):%Y-%m-%d}" for k in (-1, 0, 1)}
        text = re.sub(r"(20\d\d-\d\d-\d\d)[T ]\d\d:\d\d:\d\d(\.\d+)?([+-]\d\d:\d\d|Z)?",
                      lambda m: "<WALL>" if m.group(1) in dates else m.group(0), text)
        return json.loads(text)
    return {"outs": norm(outs), "dump": norm(dump), "notes": norm(notes), "reports": norm(reports), "calls": calls,
            "stackdir": stackdir}


def _strip(out: dict) -> dict:
    return {k: v for k, v in out.items() if k != "stackbot"}


def test_A1_the_tick_calls_the_stack_hook_once_right_after_the_options_hook_with_the_same_time(tmp_path, monkeypatch):
    """A1 (14.1): in a sandbox with the three hooks set to recorders, tick(now=NY("2026-12-16 16:18")) calls each
    once, in the order stock, options, stack, with the same `now`; out["stackbot"] is the stack recorder's return.
    The stack hook takes (now) only, with no notifier (14.1's STACK_BOT)."""
    sp.built()
    from qlab.live import quotes as qmod
    from qlab.live import tick as tick_mod
    from qlab.live.paths import Paths
    from qlab.notify.discord import Notifier
    assert hasattr(tick_mod, "STACK_BOT") and tick_mod.STACK_BOT is None and callable(tick_mod._stack_bot)
    calls = []
    monkeypatch.setattr(tick_mod, "STOCK_BOT", lambda now, notifier: calls.append(("stock", now)) or {"s": 1})
    monkeypatch.setattr(tick_mod, "OPTIONS_BOT", lambda now, notifier: calls.append(("options", now)) or {"o": 1})
    monkeypatch.setattr(tick_mod, "STACK_BOT", lambda now: calls.append(("stack", now)) or {"stack": "recorded"})
    write_cache()
    sandbox = Paths.sandboxed("stack-a1").ensure()
    now = NY_("2026-12-16 16:18")
    out = tick_mod.tick(now, paths=sandbox, settings=make_settings([]),
                        quotes=qmod.ReplayQuotes(now.tz_localize(None).normalize()), refresh=None,
                        notifier=Notifier(sandbox, env={}))
    assert [c[0] for c in calls] == ["stock", "options", "stack"]
    assert all(c[1] == now for c in calls)
    assert out["stackbot"] == {"stack": "recorded"}


def test_A2_an_exception_in_the_stack_bot_is_kept_in_out_only_and_changes_nothing_else(tmp_path, monkeypatch):
    """A2 (14.1, R2, N11, decisions item 6): STACK_BOT raises RuntimeError("boom"). Every tick returns,
    out["stackbot"] == {"error": "RuntimeError: boom"}, and everything else equals a day whose hook does nothing:
    out["failed"] and the rest of out, the paper book (paper.db, its alerts table included: no alert about the stack
    bot), the notifications (no Discord message: the hook calls no _alert), the daily reports, and the D09 and
    options hooks' calls. cmd_tick's exit code is the same with and without the key."""
    sp.built()
    from qlab.live import cli_live
    from qlab.live import tick as tick_mod
    a = _fund_day(tmp_path / "raise", "raise", monkeypatch)
    b = _fund_day(tmp_path / "none", "none", monkeypatch)
    assert all(o["stackbot"] == {"error": "RuntimeError: boom"} for o in a["outs"])
    assert [_strip(o) for o in a["outs"]] == [_strip(o) for o in b["outs"]]
    assert [o["failed"] for o in a["outs"]] == [o["failed"] for o in b["outs"]]
    assert a["dump"] == b["dump"] and a["notes"] == b["notes"] and a["reports"] == b["reports"]
    assert "stack" not in a["notes"].lower()
    assert [c for c in a["calls"] if c[0] != "stack"] == b["calls"]
    for out in a["outs"]:
        codes = []
        for variant in (out, _strip(out)):
            monkeypatch.setattr(tick_mod, "tick", lambda *x, _v=variant, **k: dict(_v))
            codes.append(cli_live.cmd_tick(SimpleNamespace(verbose=False, process_started=None)))
        assert codes[0] == codes[1]


def test_A3_a_tick_whose_stack_hook_answers_idle_equals_one_without_the_hook(tmp_path, monkeypatch):
    """A3: two labs over a whole session, one with STACK_BOT returning {"idle": True}, the other with tick._stack_bot
    patched to lambda rt, now, out: None: the paper book, the notifications, the daily reports, out without
    "stackbot" and the D09 and options hooks' calls are identical."""
    sp.built()
    a = _fund_day(tmp_path / "idle", "idle", monkeypatch)
    b = _fund_day(tmp_path / "none", "none", monkeypatch)
    assert all(o["stackbot"] == {"idle": True} for o in a["outs"])
    assert [_strip(o) for o in a["outs"]] == [_strip(o) for o in b["outs"]]
    assert a["dump"] == b["dump"] and a["notes"] == b["notes"] and a["reports"] == b["reports"]
    assert [c for c in a["calls"] if c[0] != "stack"] == b["calls"]
    assert not a["stackdir"]


def test_A4_a_sandboxed_tick_never_starts_the_stack_bot(tmp_path, monkeypatch):
    """A4 (14.1): in a sandbox with STACK_BOT None, qlab.stackbot.runner.launch is never called (patched to raise),
    and out has no "stackbot"."""
    sp.built()
    from qlab.live import quotes as qmod
    from qlab.live import tick as tick_mod
    from qlab.live.paths import Paths
    from qlab.notify.discord import Notifier
    runner = sp.new("qlab.stackbot.runner")

    def never(*a, **k):
        raise AssertionError("the sandboxed tick started the stack bot")
    monkeypatch.setattr(runner, "launch", never)
    monkeypatch.setattr(tick_mod, "STACK_BOT", None)
    write_cache()
    sandbox = Paths.sandboxed("stack-a4").ensure()
    now = NY_("2026-12-16 16:30")
    out = tick_mod.tick(now, paths=sandbox, settings=make_settings([]),
                        quotes=qmod.ReplayQuotes(now.tz_localize(None).normalize()), refresh=None,
                        notifier=Notifier(sandbox, env={}))
    assert "stackbot" not in out


def test_A9_with_no_config_the_fund_tick_finds_the_stack_bot_off_and_creates_nothing(lab):  # noqa: F811
    """A9 (5, 14.2 step 1): the lab fixture without config/stackbot.yaml: out["stackbot"] == {"off": True}, and
    var/stackbot/ does not exist afterwards (the config's path comes from qlab.config.ROOT at call time)."""
    sp.built()
    write_cache()
    out = lab.tick("2026-12-16 16:30", make_settings([]))
    assert out["stackbot"] == {"off": True}
    assert not (Path(lab.home) / "var" / "stackbot").exists()


def test_A5_launch_starts_a_due_run_at_once_and_writes_only_last_start(tmp_path):
    """A5 (14.2 step 4): with the config in place and no ledger after the run time of the start session, launch
    returns {"started": pid, "due": [...]} within one second and writes only last_start.json in the bot's folder;
    the run itself is a separate process (the fake spawn records it)."""
    sp.built()
    runner = sp.new("qlab.stackbot.runner")
    home = sp.Home(tmp_path / "h")
    home.write_config()
    spawned = []
    with home.activate():
        t0 = time.monotonic()
        out = runner.launch(NY_("2026-12-15 16:30"), root=home.bot_root,
                            spawn=lambda: spawned.append(1) or SimpleNamespace(pid=4242))
        took = time.monotonic() - t0
    assert out.get("started") == 4242 and out.get("due") and spawned == [1]
    assert took < 1.0
    made = sorted(str(p.relative_to(home.bot_root)) for p in home.bot_root.rglob("*") if p.is_file())
    assert made == ["last_start.json"]


def test_A6_the_package_has_no_order_path_no_notifier_and_one_network_path():
    """A6 (R1, R2, 3): an AST and text scan of qlab/stackbot/*.py: no import of qlab.notify, qlab.execution or
    requests; none of the strings paper-api, /v2/orders, /v2/positions, /v2/account, /v1/corporate-actions; the only
    network path is qlab.data.minute._get (directly or through qlab.stockbot.feed)."""
    pkg = Path(sp.new("qlab.stackbot").__file__).parent
    files = sorted(pkg.glob("*.py"))
    assert {"bot.py", "book.py", "clock.py", "config.py", "control.py", "data.py", "decide.py", "ledger.py",
            "messages.py", "runner.py", "cli.py"} <= {f.name for f in files}
    for f in files:
        text = f.read_text()
        names = []
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.Import):
                names += [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    pkg = ["qlab", "stackbot"][:max(0, 3 - node.level)]
                    base = ".".join(pkg + ([node.module] if node.module else []))
                else:
                    base = node.module or ""
                names += [base] + [f"{base}.{a.name}" for a in node.names]
        for bad in ("qlab.notify", "qlab.execution", "requests", "urllib.request", "http.client", "httpx",
                    "aiohttp", "socket"):
            hits = [n for n in names if n == bad or n.startswith(bad + ".")]
            assert not hits, f"{f.name} imports {hits}"
        for s in ("paper-api", "/v2/orders", "/v2/positions", "/v2/account", "/v1/corporate-actions"):
            assert s not in text, f"{f.name} contains {s!r}"


def test_A7_a_full_run_writes_only_its_own_folder_and_log(tmp_path, W0):
    """A7 (R9): a first run and four sessions with QLAB_HOME at a home whose data/cache is read-only while the bot runs
    (the harness refreshes the stored files before each run, as the fund tick does) write only under var/stackbot/
    and var/logs/stackbot.log; the stored files' sha256s are unchanged by the bot."""
    sp.built()
    home = sp.Home(tmp_path / "h", W0)
    sim = sp.Sim(home, W0)
    cache = home.root / "data" / "cache"
    wrote = set()
    for s in ["2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18", "2026-12-21"]:
        now = run_time(s) + pd.Timedelta(minutes=1)
        sim.refresh(now)
        before = sp.files_sha(home.root)
        modes = {}
        for p in [cache, *cache.rglob("*")]:
            modes[p] = p.stat().st_mode
            p.chmod(0o555 if p.is_dir() else 0o444)
        try:
            sim.run(now, refresh=False)
        finally:
            for p, m in modes.items():
                p.chmod(m)
        after = sp.files_sha(home.root)
        changed = {k for k in set(before) | set(after) if before.get(k) != after.get(k)}
        outside = [k for k in changed if not (k.startswith("var/stackbot/") or k == "var/logs/stackbot.log")]
        assert not outside, f"written outside var/stackbot and var/logs/stackbot.log: {sorted(outside)[:8]}"
        wrote |= changed
    assert any(k.startswith("var/stackbot/") for k in wrote), "the runs wrote nothing"


def test_A8_a_stack_bot_that_fails_to_import_leaves_the_other_commands_working(tmp_path, monkeypatch, capsys):
    """A8 (3, qlab/cli.py): with qlab.stackbot broken, `qlab optionsbot status` still works and the stack bot's
    commands say "qlab stackbot is unavailable (...)"."""
    sp.built()
    home = sp.Home(tmp_path / "h")
    for name in [m for m in list(sys.modules) if m == "qlab.stackbot" or m.startswith("qlab.stackbot.")]:
        monkeypatch.delitem(sys.modules, name)
    monkeypatch.setitem(sys.modules, "qlab.stackbot", None)
    code, out, err = sp.cli(home, "optionsbot", "status", capsys=capsys)
    assert code == 0
    assert "qlab stackbot is unavailable (" in out + err
    code2, out2, err2 = sp.cli(home, "stackbot", "status", "--line", capsys=capsys)
    assert code2 != 0 and "qlab stackbot is unavailable (" in out2 + err2


# =====================================================================================================================
# B. the clock (spec 6.1, 6.2, 8.1)
# =====================================================================================================================
def test_B1_B5_run_time_is_the_close_plus_17_minutes():
    """B1, B5: run_time(2026-12-16) is 16:17 New York (-05:00); 2026-12-24, an early close, 13:17; 2027-03-15 16:17
    at -04:00 (daylight saving)."""
    clock = sp.new("qlab.stackbot.clock")
    assert clock.run_time(S("2026-12-16")) == NY_("2026-12-16 16:17")
    assert clock.run_time(S("2026-12-16")).utcoffset() == pd.Timedelta(hours=-5)
    assert clock.run_time(S("2026-12-24")) == NY_("2026-12-24 13:17")
    assert clock.run_time(S("2027-03-15")) == NY_("2027-03-15 16:17")
    assert clock.run_time(S("2027-03-15")).utcoffset() == pd.Timedelta(hours=-4)
    assert clock.run_time("2026-11-27") == NY_("2026-11-27 13:17")


def test_B2_may_start_is_none_outside_the_forbidden_interval():
    """B2 (6.2): on 2026-12-16 may_start is None at 07:49, a reason at 07:50, 12:00 and 16:16, None at 16:17 and
    after; on Saturday 2026-12-19 10:00 and on Christmas Day noon it is None. On the early close of 2026-12-24 the
    interval runs from 07:50 to 13:17."""
    clock = sp.new("qlab.stackbot.clock")
    assert clock.may_start(NY_("2026-12-16 07:49")) is None
    for t in ("07:50", "09:30", "12:00", "16:00", "16:16"):
        why = clock.may_start(NY_(f"2026-12-16 {t}"))
        assert isinstance(why, str) and why, t
    for t in ("2026-12-16 16:17", "2026-12-16 23:59", "2026-12-17 00:00", "2026-12-19 10:00", "2026-12-25 12:00",
              "2026-12-24 13:17", "2026-12-24 15:00"):
        assert clock.may_start(NY_(t)) is None, t
    assert isinstance(clock.may_start(NY_("2026-12-24 13:16")), str)
    assert isinstance(clock.may_start(NY_("2026-12-24 07:50")), str)


def test_B3_the_decision_deadline_is_the_next_open_minus_100_minutes():
    """B3 (6.2): 2026-12-18 -> 2026-12-21 07:50; 2026-12-24 -> 2026-12-28 07:50; 2026-12-31 -> 2027-01-04 07:50;
    2027-01-15 -> 2027-01-19 07:50 (MLK day)."""
    clock = sp.new("qlab.stackbot.clock")
    for s, d in (("2026-12-18", "2026-12-21 07:50"), ("2026-12-24", "2026-12-28 07:50"),
                 ("2026-12-31", "2027-01-04 07:50"), ("2027-01-15", "2027-01-19 07:50"),
                 ("2027-03-12", "2027-03-15 07:50")):
        assert clock.decision_deadline(S(s)) == NY_(d), s


def test_B4_deciding_sleeves_follow_the_calendar_in_R6_order():
    """B4 (8.1): 2026-11-30 the eight monthly sleeves in R6 order; 2026-12-11 and 2026-12-24 ("N2",); 2026-12-31 all
    nine; 2026-12-16 (); 2027-03-25, the Thursday before Good Friday, ("N2",). is_month_end and is_week_end agree."""
    clock = sp.new("qlab.stackbot.clock")
    assert tuple(clock.deciding_sleeves(S("2026-11-30"))) == sp.MONTHLY
    assert tuple(clock.deciding_sleeves(S("2026-12-11"))) == ("N2",)
    assert tuple(clock.deciding_sleeves(S("2026-12-24"))) == ("N2",)
    assert tuple(clock.deciding_sleeves(S("2026-12-31"))) == sp.SLEEVES
    assert tuple(clock.deciding_sleeves(S("2026-12-16"))) == ()
    assert tuple(clock.deciding_sleeves(S("2027-03-25"))) == ("N2",)
    assert tuple(clock.deciding_sleeves(S("2027-03-31"))) == sp.MONTHLY
    assert clock.is_month_end(S("2026-12-31")) and clock.is_week_end(S("2026-12-31"))
    assert clock.is_week_end(S("2026-12-24")) and not clock.is_month_end(S("2026-12-24"))
    assert not clock.is_week_end(S("2026-12-23")) and not clock.is_month_end(S("2026-12-30"))
    assert S(clock.next_session(S("2026-12-31"))) == S("2027-01-04")
    assert S(clock.next_session(S("2027-01-15"))) == S("2027-01-19")


def test_B6_the_latest_due_session():
    """B6 (6.2): at NY("2026-12-16 16:16") it is 2026-12-15 and at 16:17 2026-12-16; on Saturday 2026-12-19 noon,
    2026-12-18; on 2026-12-24 at 13:17, 2026-12-24 (early close)."""
    clock = sp.new("qlab.stackbot.clock")
    assert S(clock.latest_due_session(NY_("2026-12-16 16:16"))) == S("2026-12-15")
    assert S(clock.latest_due_session(NY_("2026-12-16 16:17"))) == S("2026-12-16")
    assert S(clock.latest_due_session(NY_("2026-12-19 12:00"))) == S("2026-12-18")
    assert S(clock.latest_due_session(NY_("2026-12-24 13:17"))) == S("2026-12-24")
    assert S(clock.latest_due_session(NY_("2026-12-24 13:16"))) == S("2026-12-23")
    assert S(clock.latest_due_session(NY_("2027-01-04 07:00"))) == S("2026-12-31")


# =====================================================================================================================
# the config (spec 5), the switch and the stop
# =====================================================================================================================
def test_config_load_is_none_without_the_file_and_problems_is_empty_for_a_sound_one(tmp_path):
    """Spec 5: load() reads config/stackbot.yaml under qlab.config.ROOT at call time and gives None when the file is
    not in place; problems(cfg) is [] for the sealed config."""
    load, problems = sp.new("qlab.stackbot.config", "load", "problems")
    home = sp.Home(tmp_path / "h")
    with home.activate():
        assert load() is None
        home.write_config()
        cfg = load()
        assert cfg is not None
        assert day(cfg.start) == sp.START and float(cfg.capital) == 10000.0
        assert list(cfg.control_seed) == [43, 3] and cfg.card == "H043" and cfg.enabled is True
        assert problems(cfg) == []
        os.rename(home.config_path, str(home.config_path) + ".off")
        assert load() is None


@pytest.mark.parametrize("change", ["card_sha", "card_strategy", "seed", "capital", "fingerprint"])
def test_config_problems_gives_one_reason_for_each_failed_check(tmp_path, change):
    """Spec 5: problems(cfg) returns one reason for each check that fails: the card file's sha256, the card's
    strategy, control_seed [43, 3], capital 10000.0, the behaviour fingerprint (8.5)."""
    load, problems = sp.new("qlab.stackbot.config", "load", "problems")
    home = sp.Home(tmp_path / "h")
    over = {}
    if change == "card_sha":
        over["card_sha256"] = "0" * 64
    elif change == "card_strategy":
        card = home.root / sp.CARD_REL
        text = card.read_text().replace("\nstrategy: ls_stock_stack\n", "\nstrategy: ls_stock_stack_v2\n", 1)
        assert "ls_stock_stack_v2" in text
        card.write_text(text)
        over["card_sha256"] = __import__("hashlib").sha256(card.read_bytes()).hexdigest()
    elif change == "seed":
        over["control_seed"] = [43, 4]
    elif change == "capital":
        over["capital"] = 20000.0
    else:
        over["fingerprint"] = "0123456789abcdef"
    with home.activate():
        with sp.fast_fingerprint():
            home.write_config(**over)
            cfg = load()
            got = problems(cfg)
    assert isinstance(got, list) and len(got) == 1, got


def test_config_start_before_2026_11_30_is_refused(tmp_path):
    """Spec 5 and F10: `start` must be 2026-11-30 or later (rule R5); a config with start 2026-11-27 is refused (load
    raises, or problems names it). 2026-11-30 itself is accepted."""
    load, problems = sp.new("qlab.stackbot.config", "load", "problems")
    home = sp.Home(tmp_path / "h")
    with home.activate(), sp.fast_fingerprint():
        home.write_config(start="2026-11-27")
        try:
            cfg = load()
        except Exception:  # noqa: BLE001 - refused at load
            cfg = None
        if cfg is not None:
            assert problems(cfg), "a start on or before 2026-11-27 was accepted"
        home.write_config(start="2026-11-30")
        assert problems(load()) == []


def test_the_switch_and_the_stop_by_moving_the_config_aside(tmp_path):
    """Spec 5 and 14.2: launch returns {"off": True} and creates nothing while the config is absent, or with
    enabled: false; with the config in place a due run is started; moved aside (stackbot.yaml.off) the bot is stopped
    again, and its ledger and cache stay as they are."""
    runner = sp.new("qlab.stackbot.runner")
    home = sp.Home(tmp_path / "h")
    spawn = lambda: SimpleNamespace(pid=77)            # noqa: E731
    now = NY_("2026-12-15 16:30")
    with home.activate():
        assert runner.launch(now, root=home.bot_root, spawn=spawn) == {"off": True}
        assert not home.bot_root.exists()
        home.write_config(enabled=False)
        assert runner.launch(now, root=home.bot_root, spawn=spawn) == {"off": True}
        assert not home.bot_root.exists()
        home.write_config()
        assert runner.launch(now, root=home.bot_root, spawn=spawn).get("started") == 77
        (home.bot_root / "state.db").write_bytes(b"")
        kept = sp.files_sha(home.bot_root)
        os.rename(home.config_path, str(home.config_path) + ".off")
        assert runner.launch(NY_("2026-12-16 16:30"), root=home.bot_root, spawn=spawn) == {"off": True}
        assert sp.files_sha(home.bot_root) == kept


# =====================================================================================================================
# D. the first run and the decisions (spec 6.5, 8)
# =====================================================================================================================
def _dec_key(d):
    return (d["cash"], tuple(d["long"]), tuple(d["short"]), tuple(d["choice"]))


def _odec_key(o):
    return (o.cash, tuple(o.long), tuple(o.short), tuple(o.choice))


def test_D2_the_first_run_makes_the_decisions_in_force_buys_nothing_and_queues_the_open(base):
    """D2 (6.5): a first run after the close of Tuesday 2026-12-15 stores the month-end decisions of 2026-11-30 (the
    eight monthly sleeves) and the week-end decision of 2026-12-11 (N2), with first_run = 1, each equal to the
    research stack's decision on the whole history; the control drew for every spell; nothing is booked; the meta
    records the first run, the first trade (2026-12-16) and history_from, 320 sessions before 2026-11-30 (7.4); the
    queue at 2026-12-15 holds, for both books, the changes the open of 2026-12-16 makes: every target in force with |T|
    at least the band, against a held weight of zero (the lead's ruling of 2026-12-12 on 10.3)."""
    lv = sp.LedgerView(base.snaps["first"])
    want = {(s, "2026-11-30") for s in sp.MONTHLY} | {("N2", "2026-12-11")}
    for book, oracle_decs in (("stack", base.oracle.real), ("control", base.oracle.control)):
        decs = sp.decisions(lv, book)
        assert {(d["sleeve"], d["decide"]) for d in decs} == want, book
        for d in decs:
            assert str(d["first_run"]) in ("1", "True", "true"), (book, d["sleeve"])
            (o,) = [x for x in oracle_decs[d["sleeve"]] if x.decide == d["decide"]]
            assert _dec_key(d) == _odec_key(o), (book, d["sleeve"], d["decide"])
            assert d["trade"] == ("2026-12-01" if d["sleeve"] != "N2" else "2026-12-14")
    for table in ("marks", "fills", "positions", "held"):
        assert lv.rows(table) == [], table
    m = sp.meta(lv)
    vals = {str(v)[:10] for v in m.values()}
    hist = day(base.world.sessions[base.world.i("2026-11-30") - 320])
    assert {"2026-12-15", "2026-12-16", hist} <= vals, m
    for book in ("stack", "control"):
        q = sp.per_session(lv, "queued", book).get("2026-12-15", {})
        T = base.oracle.T(book, "2026-12-16")
        assert set(q) == {k for k, v in T.items() if abs(v) >= sp.BAND - 1e-12}, book
        assert len(q) < len(T), book            # the world has netting residuals under the band: they are not queued
        for key, row in q.items():
            assert abs(sp.num(row, "target", "target_w", "t", "target_weight") - T[key]) < 1e-12
            assert abs(sp.num(row, "held", "held_w", "h", "held_weight", "h_t")) < 1e-12


def test_H4_the_line_after_the_first_run_says_what_the_open_buys(base):
    """H4 (13.1, case "the first run is done and nothing is booked yet"): "Stack 2 [SHADOW, UNPROVEN] 2026-12-15:
    holds nothing yet; at the open of 2026-12-16 it buys <HOLDS of the queue>, its control <HOLDS of the control's
    queue>." HOLDS of the queue is what the open buys: the targets in force (10.3 with A4) at or above the band (the
    lead's ruling of 2026-12-12), which is also what each book holds at the close of 2026-12-16."""
    assert base.lines[sp.START] == base.oracle.first_run_line(LABEL)
    for book in ("stack", "control"):
        assert base.oracle.queue_holds_banded(book, sp.START) == base.oracle.holds(book, "2026-12-16"), book


def test_D1_every_stored_decision_is_the_research_decision_at_its_session(base, led):
    """D1 and J1 on made-up data (8.2): every decision the bot stored, from the first run to 2027-05-28, equals
    LSStockStack(**card params).decisions on the whole history at its session: legs, cash flag and choice set, by
    name; one decision per sleeve and decision day, in R6's sleeves."""
    decs = sp.decisions(led, "stack")
    got = {(d["sleeve"], d["decide"]): d for d in decs}
    want = {(s, o.decide): o for s, rows in base.oracle.real.items() for o in rows}
    assert set(got) == set(want)
    for k, o in want.items():
        assert _dec_key(got[k]) == _odec_key(o), k
        assert got[k]["trade"] == o.trade
    assert sum(1 for k in want if k[1] > sp.START) >= 25 * 1


def test_D1_decide_at_on_the_window_equals_the_decision_on_the_whole_history(W0):
    """D1 (8.2): for decision sessions d after the first 320 sessions, decide_at(strategy, as_of(full, d), d,
    deciding_sleeves(d)) gives, for each sleeve, the decision of LSStockStack.decisions(full) at d: legs, cash and
    choice (by key name). The window's last session is blank (A2). A sample: four month-ends and eight week-ends."""
    decide_at = sp.new("qlab.stackbot.decide", "decide_at")
    as_of, INPUT_SESSIONS = sp.new("qlab.stackbot.data", "as_of", "INPUT_SESSIONS")
    clock = sp.new("qlab.stackbot.clock")
    full = W0.data()
    want = {}
    for s, rows in sp.stack().all_decisions(full).items():
        for x in rows:
            want[(s, day(full.sessions[x.decide]))] = x
    pts = [day(d) for d in full.sessions[320:-2] if sp.sleeves_of(d)]
    me = [d for d in pts if sp.is_me(d)][:4]
    we = [d for d in pts if sp.is_we(d) and not sp.is_me(d)][::4][:8]
    assert len(me) == 4 and len(we) == 8
    for d in me + we:
        live = as_of(full, S(d))
        assert live.has_blank_last() and S(live.sessions[-1]) == nxt(d)
        got = sp.decided(decide_at(sp.stack(), live, S(d), tuple(clock.deciding_sleeves(S(d)))), live, d,
                         INPUT_SESSIONS)
        assert set(got) == set(sp.sleeves_of(d)), d
        for s, g in got.items():
            x = want[(s, d)]
            names = list(full.keys)
            exp = (bool(x.cash), tuple(sorted(names[i] for i in x.long)), tuple(sorted(names[i] for i in x.short)),
                   tuple(sorted(names[i] for i in x.choice)))
            assert g == exp, (s, d)


def test_D3_a_first_run_on_a_month_end_that_ends_a_week_makes_all_nine_decisions(tmp_path, W0):
    """D3 (6.5): with start 2026-12-31, a month-end and a week-end, the first run after its close makes all nine of
    that day's decisions (first_run = 1) and books nothing; the first trade is 2027-01-04."""
    sp.built()
    home = sp.Home(tmp_path / "h", W0)
    sim = sp.Sim(home, W0, cfg=home.cfg(start="2026-12-31"))
    sim.session("2026-12-31")
    lv = sim.ledger()
    decs = sp.decisions(lv, "stack")
    assert {(d["sleeve"], d["decide"]) for d in decs} == {(s, "2026-12-31") for s in sp.SLEEVES}
    real = sp.real_decisions(W0, "2026-12-31", "2026-12-31")
    for d in decs:
        assert _dec_key(d) == _odec_key(real[d["sleeve"]][0])
        assert d["trade"] == "2027-01-04"
    assert lv.rows("marks") == []
    assert "2027-01-04" in {str(v)[:10] for v in sp.meta(lv).values()}


def test_D8_inputs_are_stored_with_their_sha256_and_only_the_last_20_decision_days_kept(base, led):
    """D8 and 8.3: every decision day after the first run has an `inputs` row; after 25 of them only the last 20
    decision days' npz files remain in var/stackbot/inputs, and each kept file's sha256 is the ledger's."""
    rows = led.rows("inputs")
    by = {day(sp.col(r, "decide", "session")): r for r in rows}
    days_ = sorted({d for (s, d) in [(s, o.decide) for s, rs in base.oracle.real.items() for o in rs] if d > sp.START})
    assert len(days_) >= 25
    assert set(days_) <= set(by)
    files = sorted(p.stem for p in (base.home.bot_root / "inputs").glob("*.npz"))
    assert files == sorted(by)[-20:], (len(files), files[:3])
    for d in files:
        sha = sp.col(by[d], "sha256", "sha")
        assert __import__("hashlib").sha256((base.home.bot_root / "inputs" / f"{d}.npz").read_bytes()).hexdigest() \
            == sha


def test_D6_each_decision_day_replays_exactly_and_from_the_stored_data(base, led):
    """D6, 11.1, 11.2: each decision day after the first run has a replay_exact check that is ok; each decision day
    but the last has a replay_stored check, made by the next run, that is ok."""
    exact = {day(sp.col(r, "session")): sp.result_of(r) for r in sp.checks(led, "replay_exact")}
    stored = {day(sp.col(r, "session")): sp.result_of(r) for r in sp.checks(led, "replay_stored")}
    days_ = sorted({o.decide for rs in base.oracle.real.values() for o in rs if o.decide > sp.START})
    for d in days_:
        assert exact.get(d) == "ok", d
    for d in days_[:-1]:
        assert stored.get(d) == "ok", d


def test_D9_the_same_run_twice_changes_nothing_and_a_second_home_ends_with_the_same_ledger(tmp_path, W0, base):
    """D9 (6.3: every step is idempotent): a run repeated at the same time changes no table (but the runs table and
    the columns that hold wall-clock times); the same runs in a second home end with the same ledger."""
    sp.built()
    home = sp.Home(tmp_path / "a", W0)
    sim = sp.Sim(home, W0, costs=base.sim.costs)
    sim.session(sp.START)
    sim.through("2026-12-16", "2026-12-21")
    once = sim.ledger().dump(root=home.root)
    b = sp.LedgerView(base.snaps["first"])
    home2 = sp.Home(tmp_path / "b", W0)
    sim2 = sp.Sim(home2, W0, costs=base.sim.costs)
    sim2.session(sp.START)
    assert sim2.ledger().dump(root=home2.root) == b.dump(root=base.home.root)
    sim2.through("2026-12-16", "2026-12-21")
    assert sim2.ledger().dump(root=home2.root) == once
    sim.session("2026-12-21")
    assert sim.ledger().dump(root=home.root) == once


# =====================================================================================================================
# E. the control book (spec 9, decisions item 3)
# =====================================================================================================================
def test_E1_the_control_keys_equal_a_reference_draw_with_seed_43_3(base, led):
    """E1 (9.3, decisions item 3): a reference draw written from 9.3 (card order, numpy.random.default_rng([43, 3])
    for the bot's life, eligibility at the spell's start, no merging) on the bot's real decisions gives exactly the
    control's decisions, legs by name, for every decision from the first run to 2027-05-28."""
    got = {(d["sleeve"], d["decide"]): d for d in sp.decisions(led, "control")}
    want = {(s, o.decide): o for s, rows in base.oracle.control.items() for o in rows}
    assert set(got) == set(want)
    bad = [k for k, o in want.items() if (tuple(got[k]["long"]), tuple(got[k]["short"])) != (o.long, o.short)]
    assert not bad, f"{len(bad)} control decisions differ from the reference draw, first {sorted(bad)[:3]}"


def test_E1_the_generator_state_is_stored_before_and_after_each_draw_and_chains(base, led):
    """9.3: the generator's bit_generator.state is stored as JSON before and after each decision day's draws (table
    control_rng); the first state is default_rng([43, 3])'s, each day starts where the last ended, and the last state
    is the reference draw's after every draw to 2027-05-28."""
    rows = sorted(led.rows("control_rng"), key=lambda r: day(sp.col(r, "decide", "session")))
    assert rows
    seed = json.loads(json.dumps(np.random.default_rng([43, 3]).bit_generator.state))

    def st(v):
        return json.loads(v) if isinstance(v, str) else v

    first_before = st(sp.col(rows[0], "state_before", "before"))
    assert first_before == seed
    for a, b in zip(rows, rows[1:]):
        assert st(sp.col(b, "state_before", "before")) == st(sp.col(a, "state_after", "after"))
    assert st(sp.col(rows[-1], "state_after", "after")) == base.oracle.rng_state


def test_E2_every_drawn_key_was_eligible_at_its_start(base, led):
    """E2 (9.3): each control spell's key is in its sleeve's choice set at the spell's start and is not held by the
    control's same sleeve, on either side, at the sleeve's previous decision or at the start; the eligible counts
    are the reference draw's."""
    rows = led.rows("control_spells")
    assert len(rows) == len(base.oracle.spells)
    want = {(s["sleeve"], s["side"], s["real"], s["start"]): s for s in base.oracle.spells}
    for r in rows:
        k = (str(sp.col(r, "sleeve")), sp.side_of(sp.col(r, "side")), str(sp.col(r, "real_key", "real")),
             day(sp.col(r, "start_decide", "start", "decide")))
        assert k in want, k
        ck = sp.col(r, "control_key", "control", "key")
        assert (None if ck in (None, "") else str(ck)) == want[k]["control"], k
        assert int(sp.col(r, "eligible_count", "eligible", "n_eligible")) == want[k]["eligible"], k
    ctrl = {(s, o.decide): o for s, rs in base.oracle.control.items() for o in rs}
    prev = {}
    for s, rs in base.oracle.real.items():
        for o in rs:
            c = ctrl[(s, o.decide)]
            for sp_ in [x for x in base.oracle.spells if x["sleeve"] == s and x["start"] == o.decide]:
                if sp_["control"] is not None:
                    assert sp_["control"] in o.choice
                    assert sp_["control"] not in prev.get(s, set())
            assert len(set(c.long) | set(c.short)) == len(c.long) + len(c.short)
            prev[s] = set(c.long) | set(c.short)


def test_E3_a_control_spell_lasts_exactly_as_its_real_spell_and_outlives_its_choice_set(base, led):
    """E3 (9.1, 9.4): at every decision the control's leg has one key per active real spell (none dropped here), and
    a control key stays as long as its real spell does, even after it has left the sleeve's choice set (eligibility
    is checked only at the start: the lead's decision 3)."""
    got = {(d["sleeve"], d["decide"]): d for d in sp.decisions(led, "control")}
    outlived = 0
    for s, rows in base.oracle.real.items():
        for o in rows:
            g = got[(s, o.decide)]
            assert len(g["long"]) == len(o.long) and len(g["short"]) == len(o.short), (s, o.decide)
            outlived += sum(1 for k in g["long"] + g["short"] if k not in o.choice)
    assert outlived > 0, "the world never had a control key outlive its choice set: E3 would be vacuous"
    assert base.oracle.dropped == 0


def test_E5_cash_weeks_and_months_are_copied_from_the_real_stack(base, led):
    """E5 (9.1, 9.3): the control's decision has the real decision's decide, trade, cash flag and choice set; N2's
    cash weeks are the control's."""
    real = {(d["sleeve"], d["decide"]): d for d in sp.decisions(led, "stack")}
    ctrl = {(d["sleeve"], d["decide"]): d for d in sp.decisions(led, "control")}
    assert set(real) == set(ctrl)
    for k, r in real.items():
        c = ctrl[k]
        assert (c["trade"], c["cash"], c["choice"]) == (r["trade"], r["cash"], r["choice"]), k
        if r["cash"]:
            assert c["long"] == [] and c["short"] == []
    assert any(r["cash"] for k, r in real.items() if k[0] == "N2") and \
        any(not r["cash"] for k, r in real.items() if k[0] == "N2")


def test_E7_both_books_hold_the_engines_weights_every_session(base, led):
    """E7, 10.4 and J2 on made-up data: each book's held night and day weights, every booked session, equal
    LSStockStack.held_weights(full, decisions, start=first trade) on its own decisions (the control's from the
    reference draw), to 1e-12."""
    for book in ("stack", "control"):
        H = sp.held(led, book)
        for s in booked_sessions():
            got = H.get(s, {})
            want_n, want_d = base.oracle.Hn(book, s), base.oracle.H(book, s)
            keys = set(got) | set(want_n) | set(want_d)
            for k in keys:
                n, d = got.get(k, (0.0, 0.0))
                assert abs(n - want_n.get(k, 0.0)) < 1e-12 and abs(d - want_d.get(k, 0.0)) < 1e-12, (book, s, k)


# =====================================================================================================================
# F. the books (spec 10)
# =====================================================================================================================
E_OPEN = ("e_open", "equity_open", "open_equity", "eopen", "equity_at_open")
E_CLOSE = ("e_close", "equity_close", "close_equity", "equity", "eclose", "equity_at_close")
POS_NIGHT = ("positions_night", "pos_night", "night_positions", "night_pnl", "positions_night_pnl")
INTEREST = ("interest", "interest_idle", "idle_interest", "cash_interest", "interest_on_idle_cash", "interest_cash")
BORROW = ("borrow_fee", "borrow", "borrow_usd", "borrow_fee_usd", "borrow_dollars")
BILL = ("bill_charge", "bill", "bill_usd", "bill_charge_usd")
TRADING = ("trading_cost", "trading", "trading_usd", "trading_cost_usd", "cost")
POS_DAY = ("positions_day", "pos_day", "day_positions", "day_pnl", "positions_day_pnl")
LONG_V = ("long_value", "long_usd", "long_val", "value_long")
SHORT_V = ("short_value", "short_usd", "short_val", "value_short")
IDLE = ("idle_cash", "idle", "cash_idle")
PROCEEDS = ("short_proceeds", "proceeds", "short_cash")
CASH = ("cash", "cash_total", "total_cash")
ADJ = ("adjustment", "adj", "restatement_adjustment")


def test_F2_the_first_trade_session_has_no_night_and_pays_every_entry(base, led):
    """F2 (6.5, card R2, C3): on 2026-12-16 each book opens with $10,000.00 (no night, no interest, no borrow fee),
    buys every position in force at the open and pays its entry cost there: one fill per held key, from 0."""
    for book in ("stack", "control"):
        m = sp.marks(led, book)["2026-12-16"]
        assert abs(sp.num(m, *E_OPEN) - 10_000.0) < 1e-6
        for names in (POS_NIGHT, INTEREST, BORROW, BILL):
            assert abs(sp.num(m, *names)) < 1e-9, names
        f = sp.per_session(led, "fills", book)["2026-12-16"]
        H = base.oracle.H(book, "2026-12-16")
        assert set(f) == set(H)
        for k, row in f.items():
            assert abs(sp.num(row, "from_w", "from")) < 1e-15
            assert abs(sp.num(row, "value") - abs(H[k]) * 10_000.0) < 1e-6


def test_F9_every_session_s_fractions_are_the_engines_and_compound_to_its_daily_net(base, led):
    """F9, 11.4 and 10.2: for each book and booked session, night_net, day_net and daily_net equal run_ls's
    components (A3) to 1e-12, and (1 + night_net)(1 + day_net) - 1 = daily_net; rfn is rf(s-1) x c(s) / 360."""
    for book in ("stack", "control"):
        M = sp.marks(led, book)
        assert sorted(M) == booked_sessions()
        o = base.oracle
        for s, m in M.items():
            n, d, dn = sp.num(m, "night_net"), sp.num(m, "day_net"), sp.num(m, "daily_net")
            assert abs((1 + n) * (1 + d) - 1 - dn) < 1e-12
            if s != o.first_trade:
                assert abs(n - o.frac(book, s, "night_net")) < 1e-12, (book, s)
                assert abs(sp.num(m, "rfn") - o.frac(book, s, "rf_night")) < 1e-15, (book, s)
            assert abs(d - o.frac(book, s, "day_net")) < 1e-12, (book, s)
            assert abs(dn - o.frac(book, s, "daily_net")) < 1e-12, (book, s)


def test_F_the_equity_chain_is_10_2s_and_ends_on_the_engines_path(base, led):
    """10.2: E_open = E_prev x (1 + night_net + rfn) (idle cash earns rfn, short proceeds nothing),
    E_close = E_open x (1 + day_net), from $10,000.00 on the first trade's open, each book, to $0.000001."""
    for book in ("stack", "control"):
        M = sp.marks(led, book)
        for s in booked_sessions():
            eo, ec = base.oracle.E(book, s)
            assert abs(sp.num(M[s], *E_OPEN) - eo) < 1e-6, (book, s)
            assert abs(sp.num(M[s], *E_CLOSE) - ec) < 1e-6, (book, s)


def test_F8_every_booked_session_reconciles_to_half_a_cent(base, led):
    """F8, 11.3: each book, each session: E_open = E_prev(adjusted) + positions night + interest - borrow fee;
    E_close = E_open - trading cost + positions day; the fills' costs sum to the trading cost and their values to
    E_open x sum |H - H-|; cash + long value - short value = E_close, cash = idle cash + short proceeds; the positions'
    values sum to long minus short and their weights are the held day weights; reconcile and engine checks are ok."""
    for book in ("stack", "control"):
        M, F = sp.marks(led, book), sp.per_session(led, "fills", book)
        P, H = sp.per_session(led, "positions", book), sp.held(led, book)
        prev = None
        for s in booked_sessions():
            m = M[s]
            eo, ec = sp.num(m, *E_OPEN), sp.num(m, *E_CLOSE)
            if prev is not None:
                e_prev = prev * (1 + sp.num(m, *ADJ, default=0.0))
                assert abs(eo - (e_prev + sp.num(m, *POS_NIGHT) + sp.num(m, *INTEREST) - sp.num(m, *BORROW))) < 5e-3
            assert abs(ec - (eo - sp.num(m, *TRADING) + sp.num(m, *POS_DAY))) < 5e-3, (book, s)
            fills = F.get(s, {})
            assert abs(sum(sp.num(r, "cost") for r in fills.values()) - sp.num(m, *TRADING)) < 5e-3, (book, s)
            hs = H.get(s, {})
            traded = sum(abs(d - n) for n, d in hs.values())
            assert abs(sum(sp.num(r, "value") for r in fills.values()) - eo * traded) < 5e-3, (book, s)
            assert abs(sp.num(m, *CASH) + sp.num(m, *LONG_V) - sp.num(m, *SHORT_V) - ec) < 5e-3, (book, s)
            assert abs(sp.num(m, *CASH) - sp.num(m, *IDLE) - sp.num(m, *PROCEEDS)) < 5e-3, (book, s)
            pos = P.get(s, {})
            assert abs(sum(sp.num(r, "value") for r in pos.values())
                       - (sp.num(m, *LONG_V) - sp.num(m, *SHORT_V))) < 5e-3, (book, s)
            assert {k for k, (n, d) in hs.items() if abs(d) > 1e-12} == set(pos), (book, s)
            for k, r in pos.items():
                assert abs(sp.num(r, "weight") - hs[k][1]) < 1e-12
            prev = ec
    for kind in ("reconcile", "engine"):
        rows = sp.checks(led, kind)
        assert rows and all(sp.result_of(r) == "ok" for r in rows), kind
        assert {day(sp.col(r, "session")) for r in rows} >= set(booked_sessions()), kind


def test_F_fills_are_at_the_next_open_and_recorded_by_the_next_evening(base, led):
    """3, 6.1, 10.3: after the run of a decision day (2026-12-18) nothing of 2026-12-21 is recorded; the run of
    2026-12-21 records its fills, at the official open O[2026-12-21], with value |to - from| x E_open, shares value /
    open, the rate max(0.15, rest half-spread) + 0.35 bp (half a cent over the open without a measured value) and
    cost value x rate; the kinds buy, sell, short, cover and flip by the signs. The same holds every session."""
    early = sp.LedgerView(base.snaps["2026-12-18"])
    for table in ("marks", "fills", "positions"):
        assert "2026-12-21" not in {day(sp.col(r, "session")) for r in early.rows(table)}, table
    assert sp.per_session(early, "queued", "stack").get("2026-12-18")
    for book in ("stack", "control"):
        F = sp.per_session(led, "fills", book)
        for s in booked_sessions():
            want = base.oracle.fills(book, s)
            got = F.get(s, {})
            assert set(got) == set(want), (book, s)
            for k, w in want.items():
                r = got[k]
                assert abs(sp.num(r, "from_w", "from") - w["from"]) < 1e-12
                assert abs(sp.num(r, "to_w", "to") - w["to"]) < 1e-12
                assert str(sp.col(r, "kind")).lower() == w["kind"], (book, s, k)
                assert abs(sp.num(r, "open", "o", "open_price") - w["open"]) < 1e-9
                assert abs(sp.num(r, "value") - w["value"]) < 1e-6
                assert abs(sp.num(r, "shares") - w["shares"]) < 1e-6
                assert abs(sp.num(r, "rate_bps", "rate") - w["rate_bps"]) < 1e-9
                assert abs(sp.num(r, "cost") - w["cost"]) < 1e-6


def test_F_positions_are_restated_at_each_close_as_weight_times_equity(base, led):
    """10.1: the shares shown at a close are weight x E_close / official close; the value is weight x E_close."""
    P, M = sp.per_session(led, "positions", "stack"), sp.marks(led, "stack")
    w = base.world
    for s in booked_sessions()[::7]:
        ec = sp.num(M[s], *E_CLOSE)
        for k, r in P[s].items():
            c = w.C[w.i(s), w.k(k)]
            wt = sp.num(r, "weight")
            assert abs(sp.num(r, "close") - c) < 1e-9
            assert abs(sp.num(r, "value") - wt * ec) < 1e-6
            assert abs(sp.num(r, "shares") - wt * ec / c) < 1e-6


def test_F3_nights_accrue_calendar_days_over_weekends_and_holidays(base, led):
    """F3, 10.2, card R1: rfn = rf(s-1) x c(s) / 360 and the borrow fee 0.01 x c(s) / 360 on the value sold short
    over the night, with c the calendar days from s-1: 1 on most nights, 3 Friday to Monday, 4 from Thursday
    2026-12-24 to Monday 2026-12-28 and from Friday 2027-01-15 to Tuesday 2027-01-19 (MLK day)."""
    w = base.world
    M, H = sp.marks(led, "stack"), sp.held(led, "stack")
    seen = set()
    for s in booked_sessions()[1:]:
        c = (S(s) - prv(s)).days
        rf_prev = w.rf[w.i(prv(s))]
        m = M[s]
        assert abs(sp.num(m, "rfn") - rf_prev * c / 360.0) < 1e-15, s
        e_prev = sp.num(M[day(prv(s))], *E_CLOSE) * (1 + sp.num(m, *ADJ, default=0.0))
        short = sum(-n for n, d in H.get(s, {}).values() if n < 0)
        assert abs(sp.num(m, *BORROW) - e_prev * 0.01 * c / 360.0 * short) < 1e-6, s
        assert abs(sp.num(m, *BILL) - e_prev * rf_prev * c / 360.0 * short) < 1e-6, s
        seen.add(c)
    assert {1, 3, 4} <= seen
    assert (S("2027-01-19") - prv("2027-01-19")).days == 4 and (S("2026-12-28") - prv("2026-12-28")).days == 4


def test_F_holidays_and_weekends_have_no_session_and_no_run(base, led):
    """6.4: holidays and weekends have no session and no run: nothing is recorded for 2026-12-25, 2027-01-01,
    2027-01-18, 2027-02-15 or 2027-03-26 (Good Friday); the early close of 2026-12-24 is booked."""
    days_ = {day(sp.col(r, "session")) for r in led.rows("marks")} | set(sp.sessions(led))
    for h in ("2026-12-25", "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26"):
        assert h not in days_, h
    assert "2026-12-24" in days_


def test_H5_the_line_of_each_booked_session_has_the_exact_numbers(base):
    """H5 (13.1, the booked case): a minute after each run the line is "Stack 2 [SHADOW, UNPROVEN] <d>: <HOLDS>;
    today <r>% (control <rc>%); since start <R>% vs control <RC>% (since 2026-12-16)[; rebalances at the open of
    <d+1>]." with the engine's numbers: HOLDS from the held day weights, gross rounded to a percent, today to two
    decimals and since start to one, signed, never -0.00%. The rebalance clause follows the queue of changes at or
    above the band (the lead's ruling of 2026-12-12). Lines whose numbers sit on a rounding boundary are skipped (the
    oracle says Ambiguous)."""
    checked = 0
    for s in booked_sessions():
        try:
            want = base.oracle.booked_line(s, LABEL)
        except sp.Ambiguous:
            continue
        assert base.lines[s] == want, s
        checked += 1
    assert checked == len(booked_sessions()), checked
    assert any("; rebalances at the open of " in base.lines[s] for s in booked_sessions())
    assert any(base.oracle.residual_only(s) for s in booked_sessions())     # decision days with an empty queue
    assert base.lines["2026-12-24"].startswith("Stack 2 [SHADOW, UNPROVEN] 2026-12-24: ")


def test_G_every_session_of_a_normal_run_is_clean_and_counted(base, led):
    """11.5: in a run with nothing missed every booked session gets the verdict clean, written once; the sessions
    table says DONE for each booking and decision."""
    rows = sp.sessions(led)
    for s in booked_sessions()[:-1]:
        r = rows[s]
        assert sp.clean_of(r) is True, (s, r)
        assert sp.book_status(r) == "DONE", s
        if sp.sleeves_of(s):
            assert sp.decide_status(r) == "DONE", s


# =====================================================================================================================
# D. missed and failed decisions, early closes and holidays (spec 6.2, 6.4, 8.4, 7.6, decisions items 2 and 6)
# =====================================================================================================================
def _tail(o, s) -> str:
    """The booked line from HOLDS on (what follows "<d>: " and an ERROR clause)."""
    return o.booked_line(s, LABEL, rebalances=False).split(f"{day(s)}: ", 1)[1]


def _line_re(prefix: str, reason_re: str, tail: str) -> str:
    return "^" + re.escape(prefix) + reason_re + re.escape(tail) + "$"


def test_D4_a_decision_no_run_reached_before_its_deadline_is_skipped_and_its_sleeve_carries(base, tmp_path):
    """D4, 6.4, 8.4, decisions item 6: no run between the close of Friday 2026-12-18 (N2's week-end) and its deadline,
    Monday 07:50. The run of Monday 2026-12-21 books both sessions from the official prices, records 12-18's decision
    SKIPPED (never made late), and N2 carries its 12-11 decision (its `until` runs to the next made decision): both
    books' held weights are held_weights' with that carried decision, the control carrying with the book. 12-18 is
    not clean (booked after the open of 12-21, decision missed); the line of 12-21 says ERROR with the missed reason
    "no decision: missed (no run started before 07:50 New York on ...)" of 12-18, the earliest unclean session of
    the run."""
    sim = scenario(base, tmp_path, "2026-12-17")
    sim.session("2026-12-21")
    o = sp.Oracle(base.world, sp.START, "2026-12-21", sim.costs, missed=[("N2", "2026-12-18")])
    lv = sim.ledger()
    rows = sp.sessions(lv)
    assert sp.decide_status(rows["2026-12-18"]) == "SKIPPED"
    assert sp.clean_of(rows["2026-12-18"]) is False
    assert ("N2", "2026-12-18") not in {(d["sleeve"], d["decide"]) for d in sp.decisions(lv, "stack")}
    for book in ("stack", "control"):
        H = sp.held(lv, book)
        for s in ("2026-12-18", "2026-12-21"):
            want = o.H(book, s)
            assert set(H[s]) >= set(want) and all(abs(H[s][k][1] - v) < 1e-12 for k, v in want.items()), (book, s)
        M = sp.marks(lv, book)
        assert abs(sp.num(M["2026-12-21"], *E_CLOSE) - o.E(book, "2026-12-21")[1]) < 1e-6
    line = sim.line(run_time("2026-12-21") + pd.Timedelta(minutes=2))
    pat = _line_re("Stack 2 [SHADOW, UNPROVEN] 2026-12-21: ERROR: ",
                   r"no decision: missed \(no run started before 07:50 New York on 2026-12-(21|18)\); ",
                   _tail(o, "2026-12-21"))
    assert re.match(pat, line), line


def test_D5_inputs_still_incomplete_at_the_deadline_fail_the_decision_and_the_books_catch_up(base, tmp_path):
    """D5, 6.2, 7.6: on Friday 2026-12-18 four of the 150 wanted stocks (2.7%) have no daily bar at 16:18, at 20:00
    and at 07:30 on Monday. Each of those runs books nothing for 12-18 (more than MISSING_LIMIT 2%) and says ERROR
    "not booked (Alpaca had no daily bar for 4 of 150 stocks at <HH:MM> New York)". The bars arrive later; the run of
    12-21 books 12-18 and 12-21 from the official prices, but 12-18's decision was not made before its deadline: it is
    FAILED, N2 carries, and 12-18 is not clean."""
    o0 = base.oracle
    traded = sorted(k for k in o0.H("stack", "2026-12-18"))[:4]
    bad = sp.remove_bars(base.world.copy(), traded[0], ["2026-12-18"])
    for k in traded[1:]:
        bad = sp.remove_bars(bad, k, ["2026-12-18"])
    sim = scenario(base, tmp_path, "2026-12-17", world=bad)
    for t in ("2026-12-18 16:18", "2026-12-18 20:00", "2026-12-21 07:30"):
        sim.run(NY_(t), world=bad)
        line = sim.line(NY_(t))
        assert re.match(r"^Stack 2 \[SHADOW, UNPROVEN\] 2026-12-18: ERROR: not booked \(Alpaca had no daily bar for "
                        r"4 of 150 stocks at \d\d:\d\d New York\); last booked 2026-12-17: ", line), line
        assert line.endswith(o0.last_booked_tail("2026-12-17")), line
    assert "2026-12-18" not in sp.marks(sim.ledger())
    sim.session("2026-12-21", world=base.world)
    lv = sim.ledger()
    rows = sp.sessions(lv)
    assert sp.decide_status(rows["2026-12-18"]) == "FAILED"
    assert sp.clean_of(rows["2026-12-18"]) is False
    o = sp.Oracle(base.world, sp.START, "2026-12-21", sim.costs, missed=[("N2", "2026-12-18")])
    M = sp.marks(lv)
    for s in ("2026-12-18", "2026-12-21"):
        assert abs(sp.num(M[s], *E_CLOSE) - o.E("stack", s)[1]) < 1e-6, s
    line = sim.line(run_time("2026-12-21") + pd.Timedelta(minutes=2))
    assert line.startswith("Stack 2 [SHADOW, UNPROVEN] 2026-12-21: ERROR: ") and line.endswith(_tail(o, "2026-12-21"))


def test_C1_F5_up_to_2_percent_of_wanted_stocks_without_a_bar_is_a_halt_that_is_carried(base, tmp_path):
    """C1, F5, 7.5 (b), card R7 step 4 and R9: on 2027-01-11, an N2 trade session, three of the 150 wanted stocks
    (2%) have no daily bar, each one whose weight the open was to change. The session is booked: those keys are not
    traded (no fill), their weights are carried, a `blocked` row says no_bar, and the move across the gap counts in
    the next night (the engine's bridged night): both sessions equal run_ls on that world."""
    o0 = base.oracle
    moving = sorted(o0.fills("stack", "2027-01-11"))[:3]
    w = base.world.copy()
    for k in moving:
        w = sp.remove_bars(w, k, ["2027-01-11"])
    sim = scenario(base, tmp_path, "2027-01-08", world=w)
    sim.session("2027-01-11")
    sim.session("2027-01-12")
    o = sp.Oracle(w, sp.START, "2027-01-12", sim.costs)
    lv = sim.ledger()
    F = sp.per_session(lv, "fills", "stack")["2027-01-11"]
    B = sp.per_session(lv, "blocked", "stack").get("2027-01-11", {})
    H = sp.held(lv, "stack")
    for k in moving:
        assert k not in F
        assert str(sp.col(B[k], "why", "cause", "reason")) == "no_bar"
        n, d = H["2027-01-11"][k]
        assert abs(n - d) < 1e-15
    M = sp.marks(lv)
    for s in ("2027-01-11", "2027-01-12"):
        assert abs(sp.num(M[s], "daily_net") - o.frac("stack", s, "daily_net")) < 1e-12, s
        assert abs(sp.num(M[s], *E_CLOSE) - o.E("stack", s)[1]) < 1e-6, s
    assert sp.clean_of(sp.sessions(lv)["2027-01-11"]) is True


def test_C1_more_than_2_percent_of_wanted_stocks_without_a_bar_is_not_booked(base, tmp_path):
    """C1 and Appendix B: with four of the 150 wanted stocks without a bar on 2027-01-11 the session is not booked
    and the line says ERROR: not booked (Alpaca had no daily bar for 4 of 150 stocks at <HH:MM> New York)."""
    moving = sorted(base.oracle.fills("stack", "2027-01-11"))[:4]
    w = base.world.copy()
    for k in moving:
        w = sp.remove_bars(w, k, ["2027-01-11"])
    sim = scenario(base, tmp_path, "2027-01-08", world=w)
    sim.session("2027-01-11")
    assert "2027-01-11" not in sp.marks(sim.ledger())
    line = sim.line(run_time("2027-01-11") + pd.Timedelta(minutes=3))
    assert re.match(r"^Stack 2 \[SHADOW, UNPROVEN\] 2027-01-11: ERROR: not booked \(Alpaca had no daily bar for 4 of "
                    r"150 stocks at \d\d:\d\d New York\); last booked 2027-01-08: ", line), line
    assert line.endswith(base.oracle.last_booked_tail("2027-01-08"))


def test_C2_a_signal_fund_without_todays_bar_fails_the_decision_after_the_cutoff_and_never_late(base, tmp_path):
    """C2, 7.5 (e), decisions item 2: USO comes from Alpaca's daily bars. On Friday 2026-12-18 (N2's week-end) the
    feed has no USO bar: the session is booked, the decision waits (the line says ERROR: no decision (Alpaca had no
    daily bar for USO on 2026-12-18)), and past the cutoff before 17:00 New York it is FAILED; when the bar arrives
    at 18:00 the decision is still not made. N2 carries its 12-11 decision, and Monday's books are the engine's with
    that carry. Monday's data still lack Friday's price, and the month-end will need it, so Monday's line warns of it
    (decisions item 8, the owner's yes of 2026-12-25)."""
    bad = sp.fund_gap(base.world.copy(), "USO", "2026-12-18")
    sim = scenario(base, tmp_path, "2026-12-17", world=bad)
    sim.session("2026-12-18", world=bad)
    lv = sim.ledger()
    assert "2026-12-18" in sp.marks(lv)
    line = sim.line(NY_("2026-12-18 16:20"))
    assert line.startswith("Stack 2 [SHADOW, UNPROVEN] 2026-12-18: ERROR: no decision (Alpaca had no daily bar for "
                           "USO on 2026-12-18); "), line
    sim.run(NY_("2026-12-18 17:05"), world=bad)
    sim.run(NY_("2026-12-18 18:00"), world=base.world)
    lv = sim.ledger()
    assert sp.decide_status(sp.sessions(lv)["2026-12-18"]) == "FAILED"
    assert ("N2", "2026-12-18") not in {(d["sleeve"], d["decide"]) for d in sp.decisions(lv, "stack")}
    sim.session("2026-12-21")
    o = sp.Oracle(base.world, sp.START, "2026-12-21", sim.costs, missed=[("N2", "2026-12-18")])
    want = o.booked_line("2026-12-21", LABEL)
    assert sim.line(run_time("2026-12-21") + pd.Timedelta(minutes=2)) == \
        want[:-1] + "; WARNING: missing price: USO on 2026-12-18."


def test_C2_a_signal_fund_without_a_bar_on_a_day_without_a_decision_changes_nothing(base, tmp_path):
    """C2 and 7.6: a signal fund without a bar on 2026-12-17, which decides nothing, is booked as usual; the line is
    the base run's, with no ERROR."""
    bad = sp.fund_gap(base.world.copy(), "USO", "2026-12-17")
    sim = scenario(base, tmp_path, "2026-12-16", world=bad)
    sim.session("2026-12-17", world=bad)
    assert sim.line(run_time("2026-12-17") + pd.Timedelta(minutes=2)) == base.lines["2026-12-17"]


@pytest.mark.parametrize("variant", ["stored_XLK_lacks_the_day", "stored_USO_lacks_the_day", "feed_XLK_lacks_the_day"])
def test_the_funds_come_from_the_stored_files_but_USO_and_UUP_from_the_feed(base, tmp_path, variant):
    """Decisions item 2 (and card R1, "The shadow bot"): SPY, IEF, HYG, GLD and the nine sector SPDRs are read from
    the lab's stored files data/cache/daily/<SYMBOL>.csv.gz; only USO and UUP come from Alpaca's daily bars (here the
    SyntheticProvider). So on N2's week-end 2026-12-18: the stored XLK file without that day means no decision (FAILED
    past the cutoff) though the feed has XLK; the stored USO file without that day changes nothing, the decision is
    made and is the research decision; and the feed without XLK's bar changes nothing when the stored file has it."""
    w = base.world.copy()
    feed = base.world
    if variant == "stored_XLK_lacks_the_day":
        w.stored_skip = {"XLK": ["2026-12-18"]}
    elif variant == "stored_USO_lacks_the_day":
        w.stored_skip = {"USO": ["2026-12-18"]}
    else:
        feed = sp.fund_gap(base.world.copy(), "XLK", "2026-12-18")
    sim = scenario(base, tmp_path, "2026-12-17", world=w)
    sim.session("2026-12-18", world=feed)
    sim.run(NY_("2026-12-18 17:05"), world=feed)
    lv = sim.ledger()
    made = {(d["sleeve"], d["decide"]): d for d in sp.decisions(lv, "stack")}
    if variant == "stored_XLK_lacks_the_day":
        assert ("N2", "2026-12-18") not in made
        assert sp.decide_status(sp.sessions(lv)["2026-12-18"]) == "FAILED"
        assert "2026-12-18" in sp.marks(lv)
    else:
        (o,) = [x for x in base.oracle.real["N2"] if x.decide == "2026-12-18"]
        assert _dec_key(made[("N2", "2026-12-18")]) == _odec_key(o)
        assert sp.decide_status(sp.sessions(lv)["2026-12-18"]) == "DONE"


def test_the_bots_fund_frames_read_the_stored_files_but_USO_and_UUP_from_its_own_alpaca_files(tmp_path, W0):
    """Decisions item 2 where the build does it, on its live path (data.signal_fund_frames, which AlpacaProvider uses;
    its SyntheticProvider serves every fund from one world, so the scenario tests above get the stored-file funds
    from the harness). SPY, IEF, HYG, GLD and the nine sector funds come from the lab's stored files, USO and UUP from
    the bot's own Alpaca daily bars (var/stackbot/funds). Here the stored files lack XLK and USO on 2026-12-18 and hold
    USO 1% high on 2026-12-17; the bot's Alpaca files lack UUP on 2026-12-17."""
    signal_fund_frames = sp.new("qlab.stackbot.data", "signal_fund_frames")
    home = sp.Home(tmp_path / "h", W0)
    files = W0.copy()
    files.stored_skip = {"XLK": ["2026-12-18"], "USO": ["2026-12-18"]}
    files.stored_scale = {("USO", "2026-12-17"): 1.01}
    sp.write_stored_files(home, files, until="2026-12-18")
    sp.write_alpaca_fund_files(home.bot_root, W0, until="2026-12-18", skip={"UUP": ["2026-12-17"]})
    with home.activate():
        fr = signal_fund_frames(home.bot_root, S("2026-12-18"))
    assert set(fr) == set(sp.SIGNAL_FUNDS)

    def value(f, s):
        return float(np.asarray(fr[f]["adj_close"].loc[S(s)], dtype=float))
    for f in sp.SIGNAL_FUNDS:
        assert fr[f].index.max() <= S("2026-12-18"), f
    for f in sp.STORED_FUNDS:
        for s in ("2026-12-16", "2026-12-17") + (("2026-12-18",) if f != "XLK" else ()):
            assert abs(value(f, s) / W0.funds[f]["adj_close"][W0.i(s)] - 1.0) < 1e-9, (f, s)
    assert S("2026-12-18") not in fr["XLK"].index                     # the stored file lacks it
    assert abs(value("USO", "2026-12-18") / W0.funds["USO"]["adj_close"][W0.i("2026-12-18")] - 1.0) < 1e-9
    assert abs(value("USO", "2026-12-17") / W0.funds["USO"]["adj_close"][W0.i("2026-12-17")] - 1.0) < 1e-9
    assert S("2026-12-17") not in fr["UUP"].index                     # the bot's Alpaca file lacks it
    assert abs(value("UUP", "2026-12-18") / W0.funds["UUP"]["adj_close"][W0.i("2026-12-18")] - 1.0) < 1e-9


def test_C3_an_irx_file_not_refreshed_since_the_last_close_holds_the_booking(base, tmp_path):
    """C3, 7.5 (c), Appendix B: the manifest says ^IRX was retrieved before the close of 2027-01-08, so 2027-01-11
    cannot be booked: ERROR: not booked (the stored ^IRX file was last refreshed before the close of 2027-01-08; the
    book needs ^IRX through 2027-01-08). Once refreshed (16:10 on 01-11) the next run books it."""
    sim = scenario(base, tmp_path, "2027-01-08")
    sim.home.irx_retrieved = sp.utc_iso(NY_("2027-01-08 15:00"))
    sim.session("2027-01-11")
    assert "2027-01-11" not in sp.marks(sim.ledger())
    want = ("Stack 2 [SHADOW, UNPROVEN] 2027-01-11: ERROR: not booked (the stored ^IRX file was last refreshed before "
            "the close of 2027-01-08; the book needs ^IRX through 2027-01-08); "
            + base.oracle.last_booked_tail("2027-01-08"))
    assert sim.line(NY_("2027-01-11 16:30")) == want
    sim.home.irx_retrieved = sp.utc_iso(NY_("2027-01-11 16:10"))
    sim.run(NY_("2027-01-11 16:40"))
    assert "2027-01-11" in sp.marks(sim.ledger())
    assert sim.line(NY_("2027-01-11 16:45")) == base.lines["2027-01-11"]


def test_C4_month_end_sector_files_that_end_the_day_before_wait_then_fail_and_the_sleeves_carry(base, tmp_path):
    """C4, 7.5 (f), the example of 13.1, decisions item 2: on 2026-12-31 the stored files of the nine sector funds end
    on 2026-12-30. Booking goes ahead; the decision waits and the line is the spec's example: ERROR: no decision (the
    stored sector-fund files end 2026-12-30; month-end decisions need 2026-12-31) with that day's numbers and no
    rebalance. Past the cutoff it is FAILED and never made late; all nine sleeves carry into 2027-01-04."""
    w = base.world.copy()
    w.stored_skip = {f: ["2026-12-31"] for f in sp.SECTORS}
    sim = scenario(base, tmp_path, "2026-12-30", world=w)
    sim.session("2026-12-31")
    o = sp.Oracle(base.world, sp.START, "2027-01-04", sim.costs, missed=["2026-12-31"])
    want = o.booked_line("2026-12-31", LABEL, error="no decision (the stored sector-fund files end 2026-12-30; "
                                                    "month-end decisions need 2026-12-31)", rebalances=False)
    assert sim.line(NY_("2026-12-31 16:20")) == want
    sim.run(NY_("2026-12-31 17:05"))
    sim.run(NY_("2026-12-31 18:00"), files=base.world)
    lv = sim.ledger()
    assert sp.decide_status(sp.sessions(lv)["2026-12-31"]) == "FAILED"
    assert not [d for d in sp.decisions(lv, "stack") if d["decide"] == "2026-12-31"]
    sim.session("2027-01-04", files=base.world)
    lv = sim.ledger()
    for book in ("stack", "control"):
        assert abs(sp.num(sp.marks(lv, book)["2027-01-04"], *E_CLOSE) - o.E(book, "2027-01-04")[1]) < 1e-6, book


def test_C5_a_next_session_that_is_not_blank_stops_the_decision(base, tmp_path, monkeypatch):
    """C5, 7.4: as_of(full, t) makes t+1 blank (no bar, prices NaN) with t+1's universe, ranks and sectors; a live
    data whose t+1 has a finite close is refused: no decision, and the line says ERROR: no decision (the next
    session's market data was not blank)."""
    as_of = sp.new("qlab.stackbot.data", "as_of")
    full = base.world.data()
    live = as_of(full, S("2027-01-14"))
    i = base.world.i("2027-01-15")
    assert S(live.sessions[-1]) == S("2027-01-15") and live.D == i + 1
    assert not np.asarray(live.has_bar)[-1].any()
    for f in ("O", "H", "L", "C", "V", "night", "day"):
        assert np.isnan(np.asarray(getattr(live, f), dtype=float)[-1]).all(), f
    assert (np.asarray(live.U)[-1] == np.asarray(full.U)[i]).all()
    assert np.array_equal(np.asarray(live.sector)[-1], np.asarray(full.sector)[i])
    r1, r2 = np.asarray(live.rank, dtype=float)[-1], np.asarray(full.rank, dtype=float)[i]
    assert np.array_equal(np.isnan(r1), np.isnan(r2)) and np.allclose(r1[~np.isnan(r1)], r2[~np.isnan(r2)])
    assert np.array_equal(np.asarray(live.C)[:-1], np.asarray(full.C)[:i], equal_nan=True)
    edge = as_of(full, S("2027-01-29"))                       # a month-end: t+1 is in February
    j = base.world.i("2027-02-01")
    assert S(edge.sessions[-1]) == S("2027-02-01")
    assert (np.asarray(edge.U)[-1] == np.asarray(full.U)[j]).all()
    assert (np.asarray(edge.U)[-1] != np.asarray(full.U)[j - 1]).any()
    assert "2027-02" in edge.month_ranks

    def leaky(*a, **k):
        out = real(*a, **k)
        C = np.array(out.C, dtype=float)
        C[-1, 0] = 100.0
        out.C = C
        return out
    real = sp.patch_everywhere(monkeypatch, "qlab.stackbot.data", "as_of", leaky)
    sim = scenario(base, tmp_path, "2027-01-14")
    sim.session("2027-01-15")
    lv = sim.ledger()
    assert not [d for d in sp.decisions(lv, "stack") if d["decide"] == "2027-01-15"]
    assert "ERROR: no decision (the next session's market data was not blank)" in \
        sim.line(run_time("2027-01-15") + pd.Timedelta(minutes=2))


def test_C7_a_revised_close_is_a_revision_that_keeps_the_session_clean_and_restates_the_book(base, tmp_path):
    """C7, 7.7, 10.6: the run of 2027-01-14 downloads 01-13 again and finds one held stock's close 1% different from
    the day file it booked: a `revision` check that differs and an incident, 01-13 stays clean, and the book is
    restated with the cause "data revised" (the line says restated (see status)); afterwards the equity is the
    engine's on the revised data. A volume-only change is no incident."""
    key = sorted(base.oracle.H("stack", "2027-01-13"))[0]
    w = base.world.copy()
    k, t = w.k(key), w.i("2027-01-13")
    for a in ("C", "H"):
        getattr(w, a)[t, k] *= 1.01
    w = sp.recompute(w)
    sim = scenario(base, tmp_path, "2027-01-13", world=w)
    sim.session("2027-01-14", world=w)
    lv = sim.ledger()
    rev = [r for r in sp.checks(lv, "revision") if sp.result_of(r) == "differs"]
    assert rev and key in sp.text_of(rev)
    assert any("revis" in sp.text_of([r]).lower() for r in sp.incidents(lv))
    assert sp.clean_of(sp.sessions(lv)["2027-01-13"]) is True
    rs = lv.rows("restatements")
    assert rs and all(str(sp.col(r, "cause")) == "data revised" for r in rs)
    o = sp.Oracle(w, sp.START, "2027-01-14", sim.costs)
    assert abs(sp.num(sp.marks(lv)["2027-01-14"], *E_CLOSE) - o.E("stack", "2027-01-14")[1]) < 5e-3
    line = sim.line(run_time("2027-01-14") + pd.Timedelta(minutes=2))
    assert line.endswith("; restated (see status).") and "ERROR" not in line
    w2 = base.world.copy()
    w2.V[w2.i("2027-01-13"), w2.k(key)] *= 1.10
    sim2 = scenario(base, tmp_path, "2027-01-13", world=w2, name="volume")
    sim2.session("2027-01-14", world=w2)
    lv2 = sim2.ledger()
    assert not [r for r in sp.checks(lv2, "revision") if sp.result_of(r) == "differs"]
    assert not any("revis" in sp.text_of([r]).lower() for r in sp.incidents(lv2))
    assert lv2.rows("restatements") == []


def test_C8_the_vendor_check_compares_uso_and_uup_with_the_stored_files_and_never_unclean(base, tmp_path):
    """C8, 7.8, decisions item 2: the vendor check compares USO and UUP from Alpaca with the lab's stored files on the
    days they overlap. With 3% of those days' stored closes off by 1% it says differs, names the worst day and
    records an incident; the clean count is not affected. With identical series it says ok."""
    w = base.world.copy()
    days_ = [day(s) for s in w.sessions if S("2025-09-01") <= s <= S("2026-11-30")][::30]
    for s in days_:
        w.stored_scale[("USO", s)] = 1.01
    sim = scenario(base, tmp_path, "2026-12-17", world=w)
    sim.session("2026-12-18")
    lv = sim.ledger()
    vendor = sp.checks(lv, "vendor")
    assert vendor
    assert any(sp.result_of(r) == "differs" for r in vendor)
    assert any(s in sp.text_of(vendor) for s in days_)
    assert any("vendor" in sp.text_of([r]).lower() for r in sp.incidents(lv))
    assert sp.clean_of(sp.sessions(lv)["2026-12-17"]) is True
    line = sim.line(run_time("2026-12-18") + pd.Timedelta(minutes=2))
    assert "ERROR" not in line
    assert any(sp.result_of(r) == "ok" for r in sp.checks(sp.LedgerView(base.snaps["first"]), "vendor"))


def test_D6_a_stored_input_changed_before_its_replay_is_an_error_and_the_decision_stands(base, tmp_path,
                                                                                         monkeypatch):
    """D6, 8.6, 11.1: the decision's inputs are stored, then replayed from the file at once. A file changed between
    the two (its sha256 no longer the stored one) gives replay_exact `differs`, an incident, an unclean session and
    the line ERROR: self-check: the decision of 2026-12-18 did not replay identically. The decision stands as made."""
    def tamper(path, data, *a, **k):
        sha = real(path, data, *a, **k)
        z = dict(np.load(path, allow_pickle=False))
        for name, arr in z.items():
            if arr.dtype.kind == "f" and arr.ndim == 2 and arr.shape[0] >= 3:
                arr = arr.copy()
                arr[-2] = np.where(np.isfinite(arr[-2]), arr[-2] * 1.37, arr[-2])
                z[name] = arr
        np.savez_compressed(path, **z)
        return sha
    sp.new("qlab.stackbot.data", "save_inputs")
    real = sp.patch_everywhere(monkeypatch, "qlab.stackbot.data", "save_inputs", tamper)
    sim = scenario(base, tmp_path, "2026-12-17")
    sim.session("2026-12-18")
    lv = sim.ledger()
    rows = [r for r in sp.checks(lv, "replay_exact") if day(sp.col(r, "session")) == "2026-12-18"]
    assert rows and sp.result_of(rows[-1]) == "differs"
    assert sp.clean_of(sp.sessions(lv)["2026-12-18"]) is not True
    (o,) = [x for x in base.oracle.real["N2"] if x.decide == "2026-12-18"]
    made = {(d["sleeve"], d["decide"]): d for d in sp.decisions(lv, "stack")}
    assert _dec_key(made[("N2", "2026-12-18")]) == _odec_key(o)
    line = sim.line(run_time("2026-12-18") + pd.Timedelta(minutes=2))
    assert line.startswith("Stack 2 [SHADOW, UNPROVEN] 2026-12-18: ERROR: self-check: the decision of 2026-12-18 did "
                           "not replay identically; ")


def test_D6_a_strategy_that_is_not_deterministic_fails_the_exact_replay(base, tmp_path, monkeypatch):
    """D6, 8.6: a strategy patched to answer differently each time (on this world's data only, so the sealed
    fingerprint is untouched) gives replay_exact `differs` and an unclean session."""
    from qlab.strategies import stack2
    calls = {"n": 0}

    def wobble(orig):
        def f(self, data, *a, **k):
            out = orig(self, data, *a, **k)
            if pd.Timestamp(data.sessions[0]) < S("2024-01-01"):
                return out
            calls["n"] += 1
            if calls["n"] % 2 == 0:
                for s, rows in out.items():
                    for x in rows:
                        if not x.cash and len(x.long) > 1 and int(x.decide) == data.D - 2:
                            x.long = x.long[1:]
            return out
        return f
    monkeypatch.setattr(stack2.LSStockStack, "decisions", wobble(stack2.LSStockStack.decisions))
    monkeypatch.setattr(stack2.LSStockStack, "all_decisions", wobble(stack2.LSStockStack.all_decisions))
    sim = scenario(base, tmp_path, "2026-12-17")
    sim.session("2026-12-18")
    lv = sim.ledger()
    rows = [r for r in sp.checks(lv, "replay_exact") if day(sp.col(r, "session")) == "2026-12-18"]
    assert calls["n"] >= 2 and rows and sp.result_of(rows[-1]) == "differs"
    assert sp.clean_of(sp.sessions(lv)["2026-12-18"]) is not True


@pytest.mark.parametrize("problem,reason", [
    ("card", "no decision: the card file differs from the sealed one"),
    ("params", "no decision: the card's strategy or seeds differ from config/stackbot.yaml"),
    ("code", "no decision: the rule code changed since it was sealed")])
def test_D7_a_config_problem_stops_decisions_but_not_the_books(base, tmp_path, problem, reason):
    """D7, R4, 5, 7.6, Appendix B: a changed card sha, a seed that is not [43, 3], or a fingerprint that is not the
    code's: no decision on 2026-12-18 (N2's week-end), the line says ERROR with the Appendix B reason, and the books
    carry on (12-18 and 12-21 booked, N2 carrying its 12-11 decision); both sessions are not clean."""
    sim = scenario(base, tmp_path, "2026-12-17")
    over = {"card": {"card_sha256": "f" * 64}, "params": {"control_seed": [43, 4]},
            "code": {"fingerprint": "0123456789abcdef"}}[problem]
    bad = sim.home.cfg(**over)
    sim.session("2026-12-18", cfg=bad)
    lv = sim.ledger()
    assert not [d for d in sp.decisions(lv, "stack") if d["decide"] == "2026-12-18"]
    o = sp.Oracle(base.world, sp.START, "2026-12-21", sim.costs, missed=[("N2", "2026-12-18")])
    sim.cfg = bad
    assert sim.line(run_time("2026-12-18") + pd.Timedelta(minutes=2)) == \
        o.booked_line("2026-12-18", LABEL, error=reason, rebalances=False)
    sim.session("2026-12-21", cfg=bad)
    lv = sim.ledger()
    assert abs(sp.num(sp.marks(lv)["2026-12-21"], *E_CLOSE) - o.E("stack", "2026-12-21")[1]) < 1e-6
    rows = sp.sessions(lv)
    assert sp.clean_of(rows["2026-12-18"]) is False and sp.clean_of(rows["2026-12-21"]) is False


def test_G1_a_session_booked_after_the_next_open_is_not_clean_and_the_line_says_so(base, tmp_path):
    """G1, 11.5 (booked before the open of t+1), 13.1: no run for 2026-12-17 (no decision that day); the run of
    12-18 books 12-17 and 12-18. 12-17 is not clean (booked after the open of 12-18), 12-18 is booked in time; the
    line of 12-18 says ERROR with a reason that names 2026-12-17, the earliest unclean session of the run."""
    sim = scenario(base, tmp_path, "2026-12-16")
    sim.session("2026-12-18")
    rows = sp.sessions(sim.ledger())
    assert sp.clean_of(rows["2026-12-17"]) is False
    line = sim.line(run_time("2026-12-18") + pd.Timedelta(minutes=2))
    assert line.startswith("Stack 2 [SHADOW, UNPROVEN] 2026-12-18: ERROR: ") and "2026-12-17" in line.split(";")[0]
    o = base.oracle
    assert line.endswith(o.booked_line("2026-12-18", LABEL).split("2026-12-18: ", 1)[1])


def test_G1_an_unexplained_restatement_makes_the_session_not_clean(base, tmp_path):
    """G1, 10.6: the cost table of a key the book traded before 2027-01-11 (and the control never did) changes
    between runs. The recomputed path differs with no stop and no revision to explain it: a restatement of cause
    "unexplained", the session not clean, ERROR: a restatement of the card's book could not be explained (Appendix B's
    {book}: the build's word for the stack book), and the equity is then the recomputed one."""
    from qlab.stocks.ls_engine import LSCosts
    o0 = base.oracle
    traded = set()
    ctrl = set()
    for s in booked_sessions(last="2027-01-08"):
        traded |= set(o0.fills("stack", s))
        ctrl |= set(o0.fills("control", s))
    key = sorted(traded - ctrl)[0]
    table = json.loads(json.dumps(base.sim.costs.half_spread_table))
    table[key] = {"open": {"2025": 9.0, "2026": 9.0}, "rest": {"2025": 9.0, "2026": 9.0}}
    costs_b = LSCosts(half_spread_table=table)
    sim = scenario(base, tmp_path, "2027-01-08")
    sim.costs = costs_b
    sim.session("2027-01-11")
    lv = sim.ledger()
    rs = lv.rows("restatements")
    assert rs and {str(sp.col(r, "cause")) for r in rs} == {"unexplained"}
    assert {sp.book_of(sp.col(r, "book")) for r in rs} == {"stack"}
    assert sp.clean_of(sp.sessions(lv)["2027-01-11"]) is False
    o = sp.Oracle(base.world, sp.START, "2027-01-11", costs_b)
    assert abs(sp.num(sp.marks(lv)["2027-01-11"], *E_CLOSE) - o.E("stack", "2027-01-11")[1]) < 5e-3
    line = sim.line(run_time("2027-01-11") + pd.Timedelta(minutes=2))
    m = re.match(r"Stack 2 \[SHADOW, UNPROVEN\] 2027-01-11: ERROR: a restatement of the (.+?) book could not be "
                 r"explained; ", line)
    assert m and m.group(1) in sp.STACK_BOOK_WORDS, line
    assert "; restated (see status)" in line


def test_early_close_and_holiday_runs(base, tmp_path):
    """6.1, 6.4: on 2026-12-24 (early close) a run at 13:16 books nothing (its run is due at 13:17); the run at 13:18
    books 12-24 and makes N2's week-end decision; on Christmas Day a run does nothing; the run of Monday 2026-12-28
    books it with c = 4."""
    sim = scenario(base, tmp_path, "2026-12-18")
    sim.through("2026-12-21", "2026-12-23")
    sim.run(NY_("2026-12-24 13:16"))
    assert "2026-12-24" not in sp.marks(sim.ledger())
    sim.run(NY_("2026-12-24 13:18"))
    lv = sim.ledger()
    assert "2026-12-24" in sp.marks(lv)
    assert ("N2", "2026-12-24") in {(d["sleeve"], d["decide"]) for d in sp.decisions(lv, "stack")}
    before = lv.dump()
    sim.run(NY_("2026-12-25 12:00"))
    christmas = sim.ledger().dump()
    sim.session("2026-12-28")
    m = sp.marks(sim.ledger())["2026-12-28"]
    assert abs(sp.num(m, "rfn") - base.world.rf[base.world.i("2026-12-24")] * 4 / 360.0) < 1e-15
    assert christmas == before


# =====================================================================================================================
# E. the control: drops and restarts
# =====================================================================================================================
def _drop_world():
    """60 stocks, all listed, half in XLB and half in XLE; only those two sector funds are ever pressured, in the
    weeks ending 2026-12-11 (XLB falls against SPY: N2 long XLB, short XLE) and 2026-12-18 (XLE falls: N2 flips)."""
    w = sp.make_world(seed=21, K=60, n_list=60, nosector=0, pressure=0.0, sectors=(0, 1))
    for f, wk, fall in (("XLB", ("2026-12-07", "2026-12-11"), True), ("XLE", ("2026-12-07", "2026-12-11"), False),
                        ("XLB", ("2026-12-14", "2026-12-18"), False), ("XLE", ("2026-12-14", "2026-12-18"), True)):
        idx = [w.i(s) for s in cal.sessions(S(wk[0]), S(wk[1]))]
        w.funds[f]["volume"][idx] *= 2.2
        r = np.r_[1.0, w.funds[f]["adj_close"][1:] / w.funds[f]["adj_close"][:-1]]
        r[idx] *= (0.992 if fall else 1.008)
        w.funds[f]["adj_close"] = w.funds[f]["adj_close"][0] * np.cumprod(r)
    w._data = None
    return w


def test_E4_a_spell_with_no_eligible_key_is_dropped_for_its_life(tmp_path):
    """E4, 9.3, decisions item 3: on 2026-12-18 N2's legs flip (every real spell ends and 60 new ones start). The
    control's N2 held all 60 stocks of its choice set at its previous decision, so no key is eligible: every new
    spell is dropped and counted (control key null, eligible count 0), the control's N2 legs are empty, and its
    held weights are held_weights' on those decisions. The reference draw agrees."""
    sp.built()
    w = _drop_world()
    home = sp.Home(tmp_path / "h", w)
    sim = sp.Sim(home, w)
    sim.session(sp.START)
    sim.through("2026-12-16", "2026-12-21")
    o = sp.Oracle(w, sp.START, "2026-12-21", sim.costs)
    n2 = {d.decide: d for d in o.real["N2"]}
    assert not n2["2026-12-11"].cash and not n2["2026-12-18"].cash
    assert set(n2["2026-12-11"].long) == set(n2["2026-12-18"].short)
    assert o.dropped == 60
    lv = sim.ledger()
    rows = [r for r in lv.rows("control_spells") if str(sp.col(r, "sleeve")) == "N2"
            and day(sp.col(r, "start_decide", "start", "decide")) == "2026-12-18"]
    assert len(rows) == 60
    assert all(sp.col(r, "control_key", "control", "key") in (None, "") for r in rows)
    assert all(int(sp.col(r, "eligible_count", "eligible", "n_eligible")) == 0 for r in rows)
    ctrl = {(d["sleeve"], d["decide"]): d for d in sp.decisions(lv, "control")}
    assert ctrl[("N2", "2026-12-18")]["long"] == [] and ctrl[("N2", "2026-12-18")]["short"] == []
    H = sp.held(lv, "control")
    want = o.H("control", "2026-12-21")
    assert {k for k, (n, d) in H["2026-12-21"].items() if abs(d) > 1e-12} == set(want)
    for k, v in want.items():
        assert abs(H["2026-12-21"][k][1] - v) < 1e-12


def test_E6_a_run_stopped_in_the_middle_of_the_draws_restarts_to_the_same_draws(base, tmp_path, monkeypatch):
    """E6, 9.3: a run that stops inside the control's draws of 2026-12-18 (after the generator's "before" state is
    stored) and is started again gives the same control decisions, spells and generator state as the uninterrupted
    base run."""
    class Crash(BaseException):
        pass

    draw = sp.new("qlab.stackbot.control", "draw")
    hit = {"n": 0}

    def crashing(*a, **k):
        hit["n"] += 1
        raise Crash("the Mac went to sleep in the middle of the draws")
    sim = scenario(base, tmp_path, "2026-12-17")
    with pytest.MonkeyPatch.context() as mp:
        sp.patch_everywhere(mp, "qlab.stackbot.control", "draw", crashing)
        with pytest.raises(Crash):
            sim.session("2026-12-18")
    assert hit["n"] >= 1, "[adapter] the bot did not call qlab.stackbot.control.draw"
    assert draw is sp.new("qlab.stackbot.control", "draw")
    sim.run(NY_("2026-12-18 16:25"))
    lv, ref = sim.ledger(), sp.LedgerView(base.snaps["2026-12-18"])
    for book in ("stack", "control"):
        a = [(d["sleeve"], d["decide"], d["long"], d["short"]) for d in sp.decisions(lv, book)]
        b = [(d["sleeve"], d["decide"], d["long"], d["short"]) for d in sp.decisions(ref, book)]
        assert a == b, book
    assert lv.dump()["control_spells"] == ref.dump()["control_spells"]
    assert lv.dump()["control_rng"] == ref.dump()["control_rng"]


# =====================================================================================================================
# F. Rule 201, halts, stops, splits and dividends, costs, no look
# =====================================================================================================================
def _why(row) -> str:
    return str(sp.col(row, "why", "cause", "reason"))


def test_F4_rule_201_blocks_new_shorts_until_the_first_open_without_a_restriction_and_allows_covers(base, tmp_path):
    """F4, 10.3, 10.5, card R7 step 3 and R8.5: at the open of 2027-01-04 two new shorts are blocked, one by test (A)
    (its low on 2026-12-31 was 15% under the close before it) and one by test (B) (its night into 01-04 is -12%):
    no fill, `blocked` rows rule201_A and rule201_B, nothing queued for later; each short is placed at the first open
    without a restriction (the engine's path, day by day), and a cover in a restricted key is allowed."""
    o0 = base.oracle
    f = o0.fills("stack", "2027-01-04")
    new_shorts = sorted(k for k, v in f.items() if v["kind"] == "short" and abs(v["from"]) < 1e-15)
    covers = sorted(k for k, v in f.items() if v["kind"] == "cover")
    ka, kb, kc = new_shorts[0], new_shorts[1], covers[0]
    w = base.world.copy()
    sp.deep_low(w, ka, "2026-12-31", 0.85)
    sp.deep_low(w, kc, "2026-12-31", 0.85)
    w = sp.gap_down_open(w, kb, "2027-01-04", -0.12)
    sim = scenario(base, tmp_path, "2026-12-30", world=w)
    sim.through("2026-12-31", "2027-01-08")
    o = sp.Oracle(w, sp.START, "2027-01-08", sim.costs)
    lv = sim.ledger()
    B, F = sp.per_session(lv, "blocked", "stack"), sp.per_session(lv, "fills", "stack")
    assert _why(B["2027-01-04"][ka]) == "rule201_A" and _why(B["2027-01-04"][kb]) == "rule201_B"
    assert ka not in F["2027-01-04"] and kb not in F["2027-01-04"]
    assert str(sp.col(F["2027-01-04"][kc], "kind")) == "cover"
    sess = [day(s) for s in cal.sessions(S("2027-01-04"), S("2027-01-08"))]
    for k in (ka, kb):
        placed = next(s for s in sess if o.H("stack", s).get(k, 0.0) < 0)
        assert placed != "2027-01-04" and str(sp.col(F[placed][k], "kind")) == "short", (k, placed)
        for s in sess[:sess.index(placed)]:
            assert k in B.get(s, {}), (k, s)
    H = sp.held(lv, "stack")
    for s in sess:
        for k, v in o.H("stack", s).items():
            assert abs(H[s][k][1] - v) < 1e-12, (s, k)
        assert abs(sp.num(sp.marks(lv)[s], "daily_net") - o.frac("stack", s, "daily_net")) < 1e-12, s


@pytest.mark.parametrize("side,fate", [("long", "stopped"), ("long", "failed"), ("short", "failed")])
def test_F6_a_stock_that_stops_trading_is_restated_on_its_fifth_session_without_a_bar(base, tmp_path, side, fate):
    """F6, 10.5, 10.6, card R9: a held stock has its last bar on 2027-01-12 (L) and none after; on the fifth session
    without one (2027-01-20, MLK day on the way) the run finds the stop and restates the book with the cause
    "stopped trading": the holding ended at L's close (at its value, sold at that close's rate), or at zero for a
    failure (a long loses it, a short covered at zero gains it). A `stops` row records it; the line says restated
    (see status) and is not an ERROR; from then on the equity is run_ls's path to $0.005. No restatement before."""
    o0 = base.oracle
    H = o0.H("stack", "2027-01-12")
    key = max(H, key=H.get) if side == "long" else min(H, key=H.get)
    w = base.world.copy()
    k, L = w.k(key), w.i("2027-01-12")
    if fate == "failed":
        prev = w.C[L - 1, k]
        w.O[L, k], w.C[L, k] = prev * 0.98, prev * 0.35
        w.H[L, k], w.L[L, k] = prev * 0.99, prev * 0.34
        w = sp.recompute(w)
        w = sp.remove_bars(w, key, w.sessions[L + 1:])
    else:
        w = sp.remove_bars(w, key, w.sessions[L + 1:L + 8])
    sim = scenario(base, tmp_path, "2027-01-11", world=w)
    for s in ("2027-01-12", "2027-01-13", "2027-01-14", "2027-01-15", "2027-01-19"):
        sim.session(s)
        assert sim.ledger().rows("restatements") == [], s
    sim.session("2027-01-20")
    lv = sim.ledger()
    rs = [r for r in lv.rows("restatements") if sp.book_of(sp.col(r, "book")) == "stack"]
    assert rs and all(str(sp.col(r, "cause")) == "stopped trading" for r in lv.rows("restatements"))
    adj = sum(float(sp.col(r, "adjustment", "adj")) for r in rs)
    if fate == "failed":
        assert (adj < 0) if side == "long" else (adj > 0)
    stops = [r for r in lv.rows("stops") if str(sp.col(r, "key")) == key and sp.book_of(sp.col(r, "book")) == "stack"]
    assert len(stops) == 1
    assert day(sp.col(stops[0], "last_bar", "last", "l")) == "2027-01-12"
    assert str(sp.col(stops[0], "kind")) == fate
    assert day(sp.col(stops[0], "found", "found_on", "session")) == "2027-01-20"
    o = sp.Oracle(w, sp.START, "2027-01-20", sim.costs)
    for book in ("stack", "control"):
        assert abs(sp.num(sp.marks(lv, book)["2027-01-20"], *E_CLOSE) - o.E(book, "2027-01-20")[1]) < 5e-3, book
    line = sim.line(run_time("2027-01-20") + pd.Timedelta(minutes=2))
    assert line.endswith("; restated (see status).") and "ERROR" not in line
    sim.session("2027-01-21")
    assert abs(sp.num(sp.marks(sim.ledger())["2027-01-21"], *E_CLOSE) - o_next(w, sim)) < 5e-3


def o_next(w, sim):
    return sp.Oracle(w, sp.START, "2027-01-21", sim.costs).E("stack", "2027-01-21")[1]


def test_F7_a_split_and_a_dividend_on_one_ex_date_are_inside_a_shorts_night(base, tmp_path):
    """F7, 10.2 (dividends and splits are inside the total-return night; shorts pay dividends, card R8.4): a stock
    held short over the night into 2027-01-13 splits 2-for-1 and goes ex a dividend that day. The night equals
    run_ls's on that data, and an `events` row records each ex-date of the held key (kind, amount per share, the
    book's weight); there is no separate cash flow."""
    H = base.oracle.H("stack", "2027-01-12")
    key = min(H, key=H.get)
    w = sp.split_and_dividend(base.world.copy(), key, "2027-01-13", ratio=2.0)
    cash = float(w.dividend[w.i("2027-01-13"), w.k(key)])
    sim = scenario(base, tmp_path, "2027-01-12", world=w)
    sim.session("2027-01-13")
    sim.session("2027-01-14")
    o = sp.Oracle(w, sp.START, "2027-01-14", sim.costs)
    lv = sim.ledger()
    M = sp.marks(lv)
    for s in ("2027-01-13", "2027-01-14"):
        assert abs(sp.num(M[s], "night_net") - o.frac("stack", s, "night_net")) < 1e-12, s
        assert abs(sp.num(M[s], *E_CLOSE) - o.E("stack", s)[1]) < 1e-6, s
    ev = [r for r in lv.rows("events") if str(sp.col(r, "key")) == key and sp.book_of(sp.col(r, "book")) == "stack"
          and day(sp.col(r, "session")) == "2027-01-13"]
    kinds = {sp._norm(sp.col(r, "kind"))[:5]: r for r in ev}
    assert "divid" in kinds and "split" in kinds, [sp.col(r, "kind") for r in ev]
    assert abs(sp.num(kinds["divid"], "amount", "amount_per_share", "per_share") - cash) < 1e-9
    assert abs(sp.num(kinds["split"], "amount", "amount_per_share", "per_share", "ratio") - 2.0) < 1e-12
    for r in ev:
        assert abs(sp.num(r, "weight") - H[key]) < 1e-12
    c = w.C[w.i("2027-01-14"), w.k(key)]
    p = sp.per_session(lv, "positions", "stack")["2027-01-14"][key]
    assert abs(sp.num(p, "shares") - sp.num(p, "weight") * sp.num(M["2027-01-14"], *E_CLOSE) / c) < 1e-6


def test_F10_nothing_on_or_before_2026_11_27_is_ever_booked(tmp_path, W0):
    """F10 and R5 (4, 5, 10.2): book.NO_BOOK_ON_OR_BEFORE is 2026-11-27 and book.dollars raises book.NoLookError for
    a session on or before it (not for 2026-11-30). A config forced to start on 2026-11-20 is refused by the bot
    itself (section 4: "the config's start check" is skipped only with positions_only; section 5: "or the config is
    refused"): it decides and books nothing. A config on the earliest start allowed, 2026-11-30, makes its first run
    that evening (the decisions of 2026-11-30 and of the week-end 2026-11-27 in force) and books from 2026-12-01 on:
    nothing on or before 2026-11-27."""
    NO_BOOK, NoLookError = sp.new("qlab.stackbot.book", "NO_BOOK_ON_OR_BEFORE", "NoLookError")
    assert day(NO_BOOK) == "2026-11-27"
    assert issubclass(NoLookError, BaseException)
    for s in ("2026-11-27", "2026-11-20", "2021-06-30"):
        with pytest.raises(NoLookError):
            sp.call_dollars(s)
    sp.call_dollars("2026-11-30")
    home = sp.Home(tmp_path / "h", W0)
    early = sp.force_start(home.cfg(start="2026-11-30"), "2026-11-20")
    sim = sp.Sim(home, W0, cfg=early)
    for t_ in ("2026-11-20 16:30", "2026-11-23 16:30", "2026-11-24 16:30", "2026-11-25 16:30"):
        sim.refresh(NY_(t_))
        try:
            sim.run(NY_(t_), refresh=False)
        except Exception:  # noqa: BLE001 - the bot's refusal (its form is the build's)
            pass
    if (home.bot_root / "state.db").exists():
        lv = sim.ledger()
        for table in ("marks", "fills", "decisions", "held"):
            if table in lv.tables():
                assert lv.rows(table) == [], table
    home2 = sp.Home(tmp_path / "h2", W0)
    sim2 = sp.Sim(home2, W0, cfg=home2.cfg(start="2026-11-30"))
    for s in ("2026-11-30", "2026-12-01", "2026-12-02"):
        sim2.session(s)
    lv = sim2.ledger()
    decs = {(d["sleeve"], d["decide"]) for d in sp.decisions(lv, "stack")}
    assert decs == {(s, "2026-11-30") for s in sp.MONTHLY} | {("N2", "2026-11-27")}
    assert sorted(sp.marks(lv, None)) == ["2026-12-01", "2026-12-02"]


def test_R5_positions_only_runs_never_compute_a_return(tmp_path, monkeypatch):
    """R5, 4, J5: StackBot(..., positions_only=True) on made-up data of 2021 (dates the money path refuses) makes the
    decisions and the control's draws, with book.dollars and run_ls patched to raise: neither runs and nothing about a
    return is recorded (no marks); its decisions are the research stack's."""
    sp.built()
    w = sp.make_world(seed=5, start="2019-07-01", end="2021-06-30")
    home = sp.Home(tmp_path / "h", w)
    cfg = sp.force_start(home.cfg(start="2026-11-30"), "2021-03-16")

    def never(*a, **k):
        raise AssertionError("the money path ran in a positions-only run")
    from qlab.stocks import ls_engine
    monkeypatch.setattr(ls_engine, "run_ls", never)
    sp.patch_everywhere(monkeypatch, "qlab.stocks.ls_engine", "run_ls", never)
    book = sp.new("qlab.stackbot.book")
    if hasattr(book, "dollars"):
        sp.patch_everywhere(monkeypatch, "qlab.stackbot.book", "dollars", never)
    costs = sp.made_up_costs(w)      # the build loads its costs even on the position path; never the lab's table here
    for t in ("2021-03-16 16:30", "2021-03-17 16:30", "2021-03-18 16:30", "2021-03-19 16:30"):
        sp.write_stored_files(home, w, until=sp.latest_due(NY_(t)))
        with home.activate(), sp.fast_fingerprint():
            bot = sp.make_bot(cfg, home.bot_root, w, positions_only=True, costs=costs)
            try:
                sp.run_at(bot, NY_(t))
            finally:
                sp.close(bot)
    lv = sp.LedgerView(home.bot_root)
    assert lv.rows("marks") == []
    real = sp.real_decisions(w, "2021-03-16", "2021-03-19")
    got = {(d["sleeve"], d["decide"]): d for d in sp.decisions(lv, "stack")}
    for s, rows in real.items():
        for o in rows:
            assert _dec_key(got[(s, o.decide)]) == _odec_key(o), (s, o.decide)


def test_F11_trading_costs_follow_conventions_1_4_on_the_full_table(base, tmp_path):
    """F11, 10.3, card R8.1 and R8.9: per side max(0.15 bp, s) + 0.35 bp, s the key's rest half-spread for the
    trade's year or the nearest sampled year, the earlier on a tie; a key with no measured value pays half a cent
    over the open; a 2027 trade takes the 2026 sample. Checked on explicit numbers."""
    from qlab.stocks.ls_engine import LSCosts
    o0 = base.oracle
    first = sorted(o0.fills("stack", "2026-12-16"))
    jan = sorted(set(o0.fills("stack", "2027-01-04")) - set(first))
    w = base.world
    tie, low, none = first[0], first[1], first[2]
    y27 = jan[0]
    table = {tie: {"rest": {"2025": 0.30, "2027": 0.90}, "open": {"2025": 0.30, "2027": 0.90}},
             low: {"rest": {"2026": 0.05}, "open": {"2026": 0.05}},
             y27: {"rest": {"2025": 0.40, "2026": 0.60}, "open": {"2025": 0.40, "2026": 0.60}}}
    costs = LSCosts(half_spread_table=table)
    sim = scenario(base, tmp_path, "first")
    sim.costs = costs
    sim.through("2026-12-16", "2027-01-04")
    F = sp.per_session(sim.ledger(), "fills", "stack")
    rate = lambda s, k: sp.num(F[s][k], "rate_bps", "rate")       # noqa: E731
    assert abs(rate("2026-12-16", tie) - 0.65) < 1e-9
    assert abs(rate("2026-12-16", low) - 0.50) < 1e-9
    o = w.O[w.i("2026-12-16"), w.k(none)]
    assert abs(rate("2026-12-16", none) - (max(0.15, 0.5 * 0.01 / o * 1e4) + 0.35)) < 1e-9
    assert abs(rate("2027-01-04", y27) - 0.95) < 1e-9


def test_F11_the_default_costs_read_the_full_measured_table_never_cut_and_never_scaled(base, tmp_path, monkeypatch):
    """10.3 and card R8.9: with costs=None the bot uses LSCosts on StockCostModel.measured() (the full
    half_spread_bps_stocks.json, open_rule rest_like_close), not the table cut to 2021 and never scaled: a key with a
    2021 sample of 0.20 bp and a 2026 sample of 0.80 bp pays 1.15 bp a side on 2026-12-16, and the day's booked
    trading cost is the sum of its fills' costs."""
    from qlab.data import stocks
    key = sorted(base.oracle.fills("stack", "2026-12-16"))[0]
    body = {"note": "made up for a test", "keys": {key: {"open": {"2021": 0.2, "2026": 0.8},
                                                         "rest": {"2021": 0.2, "2026": 0.8}}}}
    sim = scenario(base, tmp_path, "first")
    for p in (sim.home.root / "data" / "reference" / "sp500" / "half_spread_bps_stocks.json",
              tmp_path / "half_spread_bps_stocks.json"):
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(body))
    monkeypatch.setattr(stocks, "SPREAD_SUMMARY", tmp_path / "half_spread_bps_stocks.json")
    now = run_time("2026-12-16") + pd.Timedelta(minutes=1)
    sim.refresh(now)
    with sim.home.activate(), sp.fast_fingerprint():
        bot = sp.make_bot(sim.cfg, sim.home.bot_root, base.world, costs=None)
        try:
            sp.run_at(bot, now)
        finally:
            sp.close(bot)
    F = sp.per_session(sim.ledger(), "fills", "stack")["2026-12-16"]
    assert abs(sp.num(F[key], "rate_bps", "rate") - 1.15) < 1e-9
    assert abs(sp.num(F[key], "cost") - sp.num(F[key], "value") * 1.15e-4) < 1e-9
    m = sp.marks(sim.ledger())["2026-12-16"]
    assert abs(sp.num(m, *TRADING) - sum(sp.num(r, "cost") for r in F.values())) < 5e-3


# ------------------------------------------------------------------------------------------------ the worked example
WORKED = ("AAA", "BBB", "CCC", "DDD", "EEE")
MARKER = "QQWORKEDF1"            # a key that marks this world, so the patched stack methods act on it only


def _worked_world():
    """10.7's five stocks inside a made-up market of 60 (so every sleeve is live and the rules decide as usual): the
    first trade on Tuesday 2026-12-15 (s-1) ends at exactly $10,000.00 (AAA's day return pays the entry costs), the
    worked session is Wednesday 2026-12-16 (s), ^IRX 3.60 throughout; then two sessions shaped for 13.1's rounding:
    2026-12-17 ends 0.04% under the start and 2026-12-18 0.004% under 2026-12-17."""
    w = sp.make_world(seed=3, start="2025-03-03", end="2027-01-29", K=60, n_list=60, nosector=0)
    names = list(w.keys)
    new = list(WORKED) + [MARKER]
    rename = {names[i]: n for i, n in enumerate(new)}
    for i, n in enumerate(names[len(new):], start=len(new)):
        if n in new:
            rename[n] = n + "X"
    w.keys = [rename.get(k, k) for k in names]
    w.month_ranks = {m: {rename.get(k, k): r for k, r in lst.items()} for m, lst in w.month_ranks.items()}
    cols = [w.k(k) for k in WORKED]
    base_px = np.array([100.0, 50.0, 80.0, 123.0, 40.0])
    for a in ("O", "H", "L", "C"):
        getattr(w, a)[:, cols] = base_px[None, :]
    w.V[:, cols] = 1e6
    w.dividend[:, cols] = 0.0
    w.split[:, cols] = 1.0
    w.rf[:] = 0.036
    a_, b_, c_, d_, e_ = cols
    i1, i2 = w.i("2026-12-15"), w.i("2026-12-16")
    w.O[i1, a_] = 100.0 / (1.0 + (0.15 * 0.85e-4 + 0.10 * 0.90e-4 + 0.20 * 1.00e-4) / 0.15)
    w.O[i2, cols] = [101.00, 49.75, 81.192, 124.00, 40.00]
    w.C[i2, cols] = [100.798, 49.75, 80.38008, 124.992, 40.20]
    w.dividend[i2, c_] = 0.40
    D = len(w.sessions)
    for t in range(i2 + 1, D):
        w.O[t, cols], w.C[t, cols] = w.C[i2, cols], w.C[i2, cols]
    e_prev = 10_000.0 * (1 - 0.0030305555555555557 + 0.0001) * (1 + 0.0023798)
    rfn, borrow = 0.0001, 0.01 / 360 * 0.25
    for s, target in (("2026-12-17", 10_000.0 * (1 - 0.0004)), ("2026-12-18", 10_000.0 * (1 - 0.0004) * (1 - 0.00004))):
        t = w.i(s)
        e_open = e_prev * (1 + rfn * (1 - 0.27) - borrow)
        r = (target / e_open - 1) / 0.15
        w.O[t:, a_] = w.C[t - 1, a_]
        w.C[t:, a_] = w.O[t, a_] * (1 + r)
        w.O[t + 1:, a_] = w.C[t, a_]
        e_prev = target
    for k in cols:
        w.H[:, k] = np.maximum(w.O[:, k], w.C[:, k]) * 1.001
        w.L[:, k] = np.minimum(w.O[:, k], w.C[:, k]) * 0.999
    return sp.recompute(w)


def _worked_weights(data, worked_s1="2026-12-15", worked_s="2026-12-16"):
    sess = pd.DatetimeIndex(data.sessions)
    keys = [str(k) for k in data.keys]
    night, dayw = np.zeros((len(sess), len(keys))), np.zeros((len(sess), len(keys)))
    first = {"AAA": 0.15, "BBB": 0.10, "CCC": -0.20}
    then = {"AAA": 0.15, "DDD": 0.12, "CCC": -0.20, "EEE": -0.05}
    for t, s in enumerate(sess):
        if s < S(worked_s1):
            continue
        row = first if s == S(worked_s1) else then
        for k, v in row.items():
            dayw[t, keys.index(k)] = v
        if t > 0:
            night[t] = dayw[t - 1]
    night[sess.get_indexer([S(worked_s1)])[0]] = 0.0
    return night, dayw


def test_F1_F2_H10_the_worked_example_of_10_7_to_the_millionth_of_a_dollar(tmp_path, monkeypatch):
    """F1 (10.7's worked example), F2 and H10, through the bot's own books: held weights AAA +0.15, BBB +0.10,
    CCC -0.20 over the night into Wednesday 2026-12-16 and AAA +0.15, DDD +0.12, CCC -0.20, EEE -0.05 from its open
    (LSStockStack.held_weights and targets patched to give them, for this world only; both books hold them), ^IRX
    3.60, the rates of the example. Every dollar figure to $0.000001 and every fraction to 1e-10, the fills, the
    positions at the close and the line; the first trade session (2026-12-15) opens at $10,000.00, pays every entry
    and has no night. Then run_ls on a 2-session LSData gives the same fractions (A3). Then 13.1's rounding: a day of
    -0.004% prints today +0.00%, a total of -0.04% prints +0.0%."""
    sp.built()
    from qlab.stocks.ls_engine import LSCosts, run_ls
    from qlab.strategies import stack2
    w = _worked_world()
    real_hw, real_tg = stack2.LSStockStack.held_weights, stack2.LSStockStack.targets

    def mine(data):
        return MARKER in set(map(str, data.keys))

    def hw(self, data, decisions=None, start=None):
        return _worked_weights(data) if mine(data) else real_hw(self, data, decisions, start)

    def tg(self, data, decisions=None):
        return _worked_weights(data) if mine(data) else real_tg(self, data, decisions)
    monkeypatch.setattr(stack2.LSStockStack, "held_weights", hw)
    monkeypatch.setattr(stack2.LSStockStack, "targets", tg)
    table = {k: {"rest": {"2026": v}, "open": {"2026": v}} for k, v in
             (("AAA", 0.50), ("BBB", 0.55), ("CCC", 0.65), ("DDD", 0.75))}
    costs = LSCosts(half_spread_table=table)
    home = sp.Home(tmp_path / "h", w)
    sim = sp.Sim(home, w, cfg=home.cfg(start="2026-12-14"), costs=costs)
    sim.through("2026-12-14", "2026-12-18")
    lv = sim.ledger()
    m1 = sp.marks(lv)["2026-12-15"]
    assert abs(sp.num(m1, *E_OPEN) - 10_000.0) < 1e-6 and abs(sp.num(m1, *POS_NIGHT)) < 1e-9
    assert abs(sp.num(m1, *E_CLOSE) - 10_000.0) < 1e-6
    f1 = sp.per_session(lv, "fills", "stack")["2026-12-15"]
    assert set(f1) == {"AAA", "BBB", "CCC"}
    assert abs(sp.num(f1["CCC"], "value") - 2_000.0) < 1e-6 and str(sp.col(f1["CCC"], "kind")) == "short"
    m = sp.marks(lv)["2026-12-16"]
    dollars = {POS_NIGHT: -30.000000, INTEREST: 0.750000, BORROW: 0.055556, BILL: 0.200000, E_OPEN: 9970.694444,
               TRADING: 0.301115, POS_DAY: 24.029374, E_CLOSE: 9994.422703, LONG_V: 2698.494130,
               SHORT_V: 2498.605676, IDLE: 7295.928573, PROCEEDS: 2498.605676, CASH: 9794.534249}
    for names, v in dollars.items():
        assert abs(sp.num(m, *names) - v) < 1.0e-6, (names[0], sp.num(m, *names), v)
    for name, v in (("night_net", -0.0030305556), ("day_net", 0.0023798), ("daily_net", -0.0006579677),
                    ("rfn", 0.0001)):
        assert abs(sp.num(m, name) - v) < 1e-10, (name, sp.num(m, name))
    F = sp.per_session(lv, "fills", "stack")["2026-12-16"]
    assert set(F) == {"BBB", "DDD", "EEE"}
    for k, kind, value, o, shares, rate, cost in (("BBB", "sell", 997.069444, 49.75, 20.041597, 0.90, 0.089736),
                                                  ("DDD", "buy", 1196.483333, 124.00, 9.649059, 1.10, 0.131613),
                                                  ("EEE", "short", 498.534722, 40.00, 12.463368, 1.60, 0.079766)):
        r = F[k]
        assert str(sp.col(r, "kind")) == kind
        assert abs(sp.num(r, "value") - value) < 1e-6 and abs(sp.num(r, "open", "o", "open_price") - o) < 1e-12
        assert abs(sp.num(r, "shares") - shares) < 1e-6 and abs(sp.num(r, "rate_bps", "rate") - rate) < 1e-9
        assert abs(sp.num(r, "cost") - cost) < 1e-6
    P = sp.per_session(lv, "positions", "stack")["2026-12-16"]
    for k, value, close, shares in (("AAA", 1499.163405, 100.798, 14.872948), ("DDD", 1199.330724, 124.992, 9.595260),
                                    ("CCC", -1998.884541, 80.38008, -24.867909), ("EEE", -499.721135, 40.20,
                                                                                -12.430874)):
        assert abs(sp.num(P[k], "value") - value) < 1e-6 and abs(sp.num(P[k], "close") - close) < 1e-12
        assert abs(sp.num(P[k], "shares") - shares) < 1e-6, k
    lines = {s: sim.line(run_time(s) + pd.Timedelta(minutes=2)) for s in ("2026-12-16", "2026-12-17", "2026-12-18")}
    assert lines["2026-12-16"] == ("Stack 2 [SHADOW, UNPROVEN] 2026-12-16: 2 long / 2 short (gross 52%); today -0.06% "
                                   "(control -0.06%); since start -0.1% vs control -0.1% (since 2026-12-15).")
    assert lines["2026-12-17"] == ("Stack 2 [SHADOW, UNPROVEN] 2026-12-17: 2 long / 2 short (gross 52%); today +0.02% "
                                   "(control +0.02%); since start +0.0% vs control +0.0% (since 2026-12-15).")
    assert lines["2026-12-18"] == ("Stack 2 [SHADOW, UNPROVEN] 2026-12-18: 2 long / 2 short (gross 52%); today +0.00% "
                                   "(control +0.00%); since start +0.0% vs control +0.0% (since 2026-12-15).")
    data = w.data().truncate(w.i("2026-12-16"))
    night, dayw = _worked_weights(data)
    res = run_ls(night, dayw, data, costs, start=w.i("2026-12-15"), end=w.i("2026-12-16"))
    comp = res.components
    assert abs(comp.night_net[-1] - -0.0030305556) < 1e-10 and abs(comp.day_net[-1] - 0.0023798) < 1e-10
    assert abs(comp.trading_cost[-1] - 0.0000302) < 1e-12


# =====================================================================================================================
# G. kill levels, the twelve-month notice, the label (spec 11.6, 11.7, 11.8)
# =====================================================================================================================
def _near(x, level, rel=0.03):
    return abs(x - level) <= rel * level


@pytest.mark.parametrize("source", ["prelock_json", "prelock_daily_csv"])
def test_G2_kill_levels_flag_a_review_and_never_stop_the_bot(base, tmp_path, source):
    """G2, 11.6, N8, decisions item 6: the levels are prelock.json's evidence.drawdown_1y p95 and p99, or, without
    it, bootstrap_max_drawdown(prelock_daily.csv's net_excess, horizon=252) (n_boot 2000, mean block 10, seed 11).
    The measure is the fall from the running peak of prod(1 + daily_net) since the first trade. At or past p95 the
    line ends WARNING: <dd>% below its peak, past the counted run's 95% one-year level (<p95>%); a review is due; at
    or past p99 the 99% text; under the level again, no warning. The bot keeps deciding and booking, and keeps the
    levels in meta with the file's sha256."""
    from qlab.backtest.stats import bootstrap_max_drawdown
    sim = scenario(base, tmp_path, "2027-01-08")
    reports = sim.home.root / "research" / "reports" / "H043"
    reports.mkdir(parents=True, exist_ok=True)
    if source == "prelock_json":
        p95, p99 = 0.004, 0.006
        f = reports / "prelock.json"
        f.write_text(json.dumps({"evidence": {"drawdown_1y": {"p50": 0.002, "p95": p95, "p99": p99}}}))
    else:
        x = np.random.default_rng(5).normal(0.00004, 0.00025, 1239)
        days_ = cal.sessions("2017-02-01", "2021-12-31")[:1239]
        pd.DataFrame({"net_excess": x}, index=pd.Index([day(d) for d in days_], name="date")).to_csv(
            reports / "prelock_daily.csv", float_format="%.10g")
        (reports / "prelock.json").write_text(json.dumps({"evidence": {}}))
        f = reports / "prelock_daily.csv"
        back = pd.read_csv(f, index_col=0)["net_excess"].to_numpy()
        lv_ = bootstrap_max_drawdown(back, horizon=252)
        p95, p99 = lv_["p95"], lv_["p99"]
    dd = sp.drawdown(base.oracle.daily_net("stack"))
    checked = {"p95": 0, "p99": 0, "none": 0}
    for s in [day(x) for x in cal.sessions(S("2027-01-11"), S("2027-02-12"))]:
        sim.session(s)
        line = sim.line(run_time(s) + pd.Timedelta(minutes=2))
        x = float(dd[S(s)])
        if _near(x, p95) or _near(x, p99):
            continue
        try:
            base_line = base.oracle.booked_line(s, LABEL)
        except sp.Ambiguous:
            base_line = None
        if x >= p99:
            assert "WARNING: " in line and sp.warn_p99(x, p99) in line, (s, line)
            checked["p99"] += 1
        elif x >= p95:
            if base_line is not None:
                assert line == base_line[:-1] + "; WARNING: " + sp.warn_p95(x, p95) + ".", (s, line)
            else:
                assert line.endswith("; WARNING: " + sp.warn_p95(x, p95) + "."), (s, line)
            checked["p95"] += 1
        else:
            assert "WARNING" not in line, (s, line)
            if base_line is not None:
                assert line == base_line
            checked["none"] += 1
    assert min(checked.values()) >= 1, checked
    lv = sim.ledger()
    assert {d["decide"] for d in sp.decisions(lv, "stack")} >= {"2027-01-15", "2027-01-22", "2027-01-29",
                                                                 "2027-02-05", "2027-02-12"}
    shas = [__import__("hashlib").sha256(x.read_bytes()).hexdigest() for x in reports.glob("prelock*")]
    meta_text = sp.text_of(lv.rows("meta"))
    assert any(s in meta_text or s[:16] in meta_text for s in shas)


def _notice_world():
    """60 stocks; on 2026-12-17 every stock the stack holds more of than its control (by the reference draw) falls
    30% at the open and every one it holds less of rises 30%, so the book is far behind its control from then on."""
    w = sp.make_world(seed=31, K=60, n_list=60, nosector=0)
    o = sp.Oracle(w, sp.START, "2026-12-16", sp.made_up_costs(w))
    t = w.i("2026-12-17")
    for key in w.keys:
        diff = o.H("stack", "2026-12-16").get(key, 0.0) - o.H("control", "2026-12-16").get(key, 0.0)
        if abs(diff) < 1e-12:
            continue
        f = 0.7 if diff > 0 else 1.3
        k = w.k(key)
        for a in ("O", "H", "L", "C"):
            getattr(w, a)[t:, k] *= f
        w.dividend[t + 1:, k] *= f
    return sp.recompute(w)


def test_G3_H9_twelve_month_ends_behind_the_control_raise_the_notice_with_the_kill_level(tmp_path):
    """G3, 11.7, N9, decisions item 6, and H9 (two warnings joined with " and "): the bot is run once each month-end
    (a catch-up of the month, its week-end decisions missed), from the first run on 2026-12-15 to 2027-11-30. The
    book is behind its control at every month-end; at the 12th, 2027-11-30, the line's WARNING joins the kill level
    (prelock p95 5%) and "behind its control at 12 month-ends running; a review is due"; at the 11th there is no
    notice. (One month-end at or above the control turning it off needs 2027-12-31, beyond qlab.cal's calendar
    today: tests/STACKBOT_TEST_NOTES.md.)"""
    sp.built()
    w = _notice_world()
    home = sp.Home(tmp_path / "h", w)
    reports = home.root / "research" / "reports" / "H043"
    reports.mkdir(parents=True)
    (reports / "prelock.json").write_text(json.dumps({"evidence": {"drawdown_1y": {"p95": 0.05, "p99": 0.9}}}))
    sim = sp.Sim(home, w)
    me = [day(s) for s in cal.sessions(S("2026-12-31"), S("2027-11-30")) if sp.is_me(s)]
    assert len(me) == 12
    sim.session(sp.START)
    lines = {}
    for s in me:
        sim.session(s)
        lines[s] = sim.line(run_time(s) + pd.Timedelta(minutes=2))
    made = set(me) | {"2026-11-30", "2026-12-11"}
    missed = [day(s) for s in cal.sessions(S("2026-12-16"), S("2027-11-30")) if sp.sleeves_of(s) and day(s) not in made]
    o = sp.Oracle(w, sp.START, "2027-11-30", sim.costs, missed=missed)
    behind = [o.E("stack", s)[1] < o.E("control", s)[1] for s in me]
    if not all(behind):
        raise sp.Ambiguous(f"the made-up book is not behind its control at every month-end: {behind}")
    dd = sp.drawdown(o.daily_net("stack"))
    kill = sp.warn_p95(float(dd[S("2027-11-30")]), 0.05)
    assert float(dd[S("2027-11-30")]) >= 0.05
    assert sp.WARN_NOTICE not in lines[me[-2]] and "WARNING: " in lines[me[-2]]
    end = lines[me[-1]]
    assert end.endswith("; WARNING: " + kill + " and " + sp.WARN_NOTICE + ".") or \
        end.endswith("; WARNING: " + sp.WARN_NOTICE + " and " + kill + "."), end


def _lab_db(home: sp.Home, status):
    path = home.root / "var" / "lab.db"
    if path.exists():
        path.unlink()
    if status is None:
        return path
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE hypotheses (id TEXT PRIMARY KEY, status TEXT, title TEXT)")
    if status != "no row":
        con.execute("INSERT INTO hypotheses VALUES ('H043', ?, 'Stack 2')", (status,))
    con.execute("INSERT INTO hypotheses VALUES ('H042', 'PASSED_LOCKBOX', 'Stack 1')")
    con.commit()
    con.close()
    return path


@pytest.mark.parametrize("status,label", [("CARD", "UNPROVEN"), ("REJECTED", "UNPROVEN"),
                                          ("PASSED_GATES_PENDING_FDR", "UNPROVEN"),
                                          ("PASSED_PRE_LOCKBOX", "PASSED PRE-LOCKBOX"),
                                          ("PASSED_LOCKBOX", "PASSED LOCKBOX"), ("no row", "UNPROVEN"),
                                          (None, "UNPROVEN"), ("garbage", "UNPROVEN")])
def test_G4_H2_the_label_comes_from_lab_db_read_only(tmp_path, capsys, status, label):
    """G4, 11.8, H2: the label is PASSED PRE-LOCKBOX for PASSED_PRE_LOCKBOX, PASSED LOCKBOX for PASSED_LOCKBOX and
    UNPROVEN for anything else (CARD, REJECTED, PASSED_GATES_PENDING_FDR, no row, no file, a file that cannot be
    read). Shown in the "not started" line (no ledger, before the first run is due); lab.db's sha256 is unchanged."""
    sp.built()
    home = sp.Home(tmp_path / "h")
    home.write_config(start="2027-06-01")
    path = _lab_db(home, None if status in (None, "garbage") else status)
    if status == "garbage":
        path.write_bytes(b"this is not a database")
    before = path.read_bytes() if path.exists() else None
    code, out, err = sp.cli(home, "stackbot", "status", "--line", capsys=capsys)
    assert code == 0
    assert out.strip() == f"Stack 2 [SHADOW, {label}]: not started; its first run is after the close of 2027-06-01."
    assert (path.read_bytes() if path.exists() else None) == before


# =====================================================================================================================
# H. the line's other cases, the status (spec 13)
# =====================================================================================================================
def test_H1_a_config_not_in_place_or_switched_off_stops_the_bot_and_says_so(base, tmp_path, capsys):
    """H1 (13.1, first case): without config/stackbot.yaml the line is "Stack 2 [SHADOW, UNPROVEN]: stopped
    (config/stackbot.yaml is not in place)." and, once a session was booked, it goes on "; last booked <d>: since
    start <R>% vs control <RC>% (since <first trade>)."; with enabled: false it says "(switched off in
    config/stackbot.yaml)". The command exits 0."""
    home = sp.Home(tmp_path / "empty")
    code, out, _ = sp.cli(home, "stackbot", "status", "--line", capsys=capsys)
    assert code == 0 and out.strip() == "Stack 2 [SHADOW, UNPROVEN]: stopped (config/stackbot.yaml is not in place)."
    home2 = sp.Home(tmp_path / "booked", base.world)
    shutil.copytree(base.snaps["2027-01-14"], home2.bot_root)
    tail = "last booked 2027-01-14: " + base.oracle.total_text("2027-01-14") + "."
    code, out, _ = sp.cli(home2, "stackbot", "status", "--line", capsys=capsys)
    assert code == 0 and out.strip() == ("Stack 2 [SHADOW, UNPROVEN]: stopped (config/stackbot.yaml is not in place); "
                                         + tail)
    home2.write_config(enabled=False)
    code, out, _ = sp.cli(home2, "stackbot", "status", "--line", capsys=capsys)
    assert code == 0 and out.strip() == ("Stack 2 [SHADOW, UNPROVEN]: stopped (switched off in config/stackbot.yaml); "
                                         + tail)


def test_H3_a_ledger_that_cannot_be_read_is_an_error_line_and_exit_0(tmp_path, capsys):
    """H3 (13.1, Appendix B LEDGER): with the config in place and var/stackbot/state.db unreadable, the line is "Stack
    2 [SHADOW, UNPROVEN]: ERROR: its ledger could not be read (var/stackbot/state.db)." and the command exits 0."""
    sp.built()
    home = sp.Home(tmp_path / "h")
    home.write_config()
    home.bot_root.mkdir(parents=True)
    (home.bot_root / "state.db").write_bytes(b"SQLite format 3\x00 but not really" * 40)
    code, out, _ = sp.cli(home, "stackbot", "status", "--line", capsys=capsys)
    assert code == 0
    assert out.strip() == "Stack 2 [SHADOW, UNPROVEN]: ERROR: its ledger could not be read (var/stackbot/state.db)."


def test_H6_H7_H8_a_session_not_booked_yet(base, tmp_path):
    """H6, H7, H8 (13.1): the ledger as it stood after the run of 2026-12-17. At 16:18 on 12-18, its run due at 16:17
    and none started, the line is "...2026-12-18: not booked yet (due at 16:17 New York); last booked 2026-12-17:
    <HOLDS>; <TOTAL>."; at 16:25, "ERROR: no run has started for 2026-12-18 (due 16:17 New York)"; while a run holds
    the lock, "not booked yet (a run started at <HH:MM> New York is still going)"; after a start at 16:18 with no
    finish for more than 15 minutes, "ERROR: a run started at 16:18 New York died before it finished"."""
    runner = sp.new("qlab.stackbot.runner")
    sim = scenario(base, tmp_path, "2026-12-17")
    tail = base.oracle.last_booked_tail("2026-12-17")
    pre = "Stack 2 [SHADOW, UNPROVEN] 2026-12-18: "
    assert sim.line(NY_("2026-12-18 16:18")) == pre + "not booked yet (due at 16:17 New York); " + tail
    assert sim.line(NY_("2026-12-18 16:25")) == \
        pre + "ERROR: no run has started for 2026-12-18 (due 16:17 New York); " + tail
    with sp.sim_time(NY_("2026-12-18 16:19")):
        with sim.home.activate(), runner.bot_lock(sim.home.bot_root):
            started = runner.holder(sim.home.bot_root)["started"]
            hhmm = pd.Timestamp(float(started), unit="s", tz="UTC").tz_convert(sp.NY).strftime("%H:%M")
            line = sim.line(NY_("2026-12-18 16:22"))
    assert line == pre + f"not booked yet (a run started at {hhmm} New York is still going); " + tail
    sim.home.write_config()
    with sp.sim_time(NY_("2026-12-18 16:18")):
        with sim.home.activate():
            out = runner.launch(NY_("2026-12-18 16:18"), root=sim.home.bot_root,
                                spawn=lambda: SimpleNamespace(pid=4242))
    assert out.get("started") == 4242
    with sp.sim_time(NY_("2026-12-18 16:40")):
        line = sim.line(NY_("2026-12-18 16:40"))
    assert line == pre + "ERROR: a run started at 16:18 New York died before it finished; " + tail


def test_H11_H12_status_and_the_line_read_only_and_the_status_has_every_part(base, tmp_path, capsys):
    """H11, H12, 13.1, 13.2: `qlab stackbot status --line` prints exactly one line ending with a period and exits 0;
    `qlab stackbot status` prints every prefix of 13.2 (kill levels not set before the counted run); neither changes
    any file nor makes a request."""
    home = sp.Home(tmp_path / "h", base.world)
    shutil.copytree(base.snaps["2027-01-14"], home.bot_root)
    home.write_config()
    before = sp.files_sha(home.root)
    code, out, _ = sp.cli(home, "stackbot", "status", "--line", capsys=capsys)
    assert code == 0 and len(out.strip().splitlines()) == 1 and out.strip().endswith(".")
    assert out.startswith("Stack 2 [SHADOW, UNPROVEN]")
    code, out, _ = sp.cli(home, "stackbot", "status", capsys=capsys)
    assert code == 0
    lines = out.splitlines()
    for prefix in ("Stack 2 (card H043): PAPER, SHADOW, UNPROVEN", "config: ", "first run: ", "last booked: ",
                   "book:", "control:", "costs since the first trade: ", "sleeves:", "next open (", "self-checks: ",
                   "data: ", "kill levels: ", "notice: ", "restatements: ", "control draws: ", "last runs:",
                   "incidents:"):
        assert any(x.startswith(prefix) for x in lines), prefix
    assert any(x.startswith("kill levels: not set (no counted run yet)") for x in lines)
    assert any(x.startswith("first run: 2026-12-15") for x in lines)
    assert any(x.startswith("last booked: 2027-01-14") for x in lines)
    assert sp.files_sha(home.root) == before


# =====================================================================================================================
# I. the runner (spec 14.2, 14.3, 6.6)
# =====================================================================================================================
def test_I1_a_second_launch_finds_the_lock_and_returns_busy(base, tmp_path):
    """I1: while a run holds the bot's lock, launch returns {"busy": True, ...} and starts nothing."""
    runner = sp.new("qlab.stackbot.runner")
    sim = scenario(base, tmp_path, "first")
    sim.home.write_config()
    spawned = []
    with sim.home.activate(), runner.bot_lock(sim.home.bot_root):
        out = runner.launch(NY_("2026-12-16 16:30"), root=sim.home.bot_root, spawn=lambda: spawned.append(1))
    assert out.get("busy") is True and not spawned


def test_I2_a_lock_held_31_minutes_is_killed_only_if_ps_shows_a_stack_bot_tick(base, tmp_path, monkeypatch):
    """I2 (14.2 step 2): a lock held for more than STALE_LOCK (1,800 s) of awake time by a process that ps shows as
    `qlab.cli stackbot tick` is killed, the incident runner:killed is recorded, last_finish.json says killed; held by
    another command, it is left alone (busy)."""
    runner = sp.new("qlab.stackbot.runner")
    assert runner.STALE_LOCK == 1800 and runner.HARD_BUDGET == 1500 and runner.SOFT_BUDGET == 600
    assert runner.DIED_AFTER == 900
    sim = scenario(base, tmp_path, "first")
    sim.home.write_config()
    root = sim.home.bot_root
    killed = []
    monkeypatch.setattr(os, "kill", lambda pid, sig: killed.append(pid))
    for cmd, expect_kill in (("/usr/bin/python3 -m qlab.cli optionsbot tick", False),
                             ("/x/.venv/bin/python -m qlab.cli stackbot tick", True)):
        real_run = subprocess.run

        def fake_run(args, *a, _cmd=cmd, **k):
            if args and str(args[0]).endswith("ps"):
                return subprocess.CompletedProcess(args, 0, stdout=_cmd + "\n", stderr="")
            return real_run(args, *a, **k)
        monkeypatch.setattr(subprocess, "run", fake_run)
        monkeypatch.setattr(subprocess, "check_output", lambda args, *a, _cmd=cmd, **k: _cmd + "\n")
        lock = root / "lock"
        fh = open(lock, "a+")
        fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fh.seek(0)
        fh.truncate()
        up = runner.uptime() if hasattr(runner, "uptime") else None
        fh.write(json.dumps({"pid": 99999999, "started": time.time() - 31 * 60,
                             **({"uptime": up - 31 * 60} if up is not None else {})}))
        fh.flush()
        try:
            with sim.home.activate():
                out = runner.launch(NY_("2026-12-16 16:30"), root=root, spawn=lambda: SimpleNamespace(pid=1))
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)
            fh.close()
        if expect_kill:
            assert out.get("killed") == 99999999 and killed == [99999999]
            assert any("runner:killed" in sp.text_of([r]) for r in sp.incidents(sim.ledger()))
            assert "killed" in (root / "last_finish.json").read_text()
        else:
            assert out.get("busy") is True and not killed


def test_I3_a_run_that_died_is_one_incident_a_day(base, tmp_path):
    """I3 (14.2 step 3): a start with no finish after DIED_AFTER (15 minutes) records the incident runner:died once a
    day and writes last_finish.json with died."""
    runner = sp.new("qlab.stackbot.runner")
    sim = scenario(base, tmp_path, "2026-12-17")
    sim.home.write_config()
    root = sim.home.bot_root
    with sp.sim_time(NY_("2026-12-18 16:18")), sim.home.activate():
        runner.launch(NY_("2026-12-18 16:18"), root=root, spawn=lambda: SimpleNamespace(pid=4242))
    for t in ("2026-12-18 16:40", "2026-12-18 17:05"):
        with sp.sim_time(NY_(t)), sim.home.activate():
            runner.launch(NY_(t), root=root, spawn=lambda: SimpleNamespace(pid=4243))
        assert "died" in (root / "last_finish.json").read_text(), t
    died = [r for r in sp.incidents(sim.ledger()) if "runner:died" in sp.text_of([r])]
    assert len(died) == 1


def test_I4_a_run_over_its_hard_budget_is_stopped(tmp_path):
    """I4 (14.3): run() sets SIGALRM at HARD_BUDGET; a hook that outlives a scaled-down budget is stopped (OverBudget,
    a BaseException), the run returns, and last_finish.json is written once the lock is free."""
    runner = sp.new("qlab.stackbot.runner")
    home = sp.Home(tmp_path / "h")
    home.write_config()

    def slow(*a, **k):
        time.sleep(3)
        return {"ran": ["never"]}
    with home.activate():
        t0 = time.monotonic()
        res = runner.run(root=home.bot_root, hook=slow, hard_budget=0.3)
        took = time.monotonic() - t0
    assert took < 2.5 and isinstance(res, dict) and res.get("ran") != ["never"]
    assert (home.bot_root / "last_finish.json").exists()
    assert runner.holder(home.bot_root) is None


def test_I5_retries_five_times_at_each_tick_then_every_20_minutes(base, tmp_path):
    """I5, 6.6: a session whose inputs stay incomplete (4 of 150 stocks without a bar on 2026-12-16) is tried at each
    tick for its first five attempts; after the fifth, pending is empty until 20 minutes after the last attempt."""
    runner = sp.new("qlab.stackbot.runner")
    moving = sorted(base.oracle.H("stack", "2026-12-16"))[:4]
    w = base.world.copy()
    for k in moving:
        w = sp.remove_bars(w, k, ["2026-12-16"])
    sim = scenario(base, tmp_path, "first", world=w)
    sim.home.write_config()
    times = ["16:18", "16:20", "16:22", "16:24", "16:26"]
    for t in times:
        with sim.home.activate():
            assert runner.pending(NY_(f"2026-12-16 {t}"), root=sim.home.bot_root), t
        sim.run(NY_(f"2026-12-16 {t}"))
    rows = sp.sessions(sim.ledger())
    assert int(sp.col(rows["2026-12-16"], "attempts")) == 5
    with sim.home.activate():
        assert runner.pending(NY_("2026-12-16 16:28"), root=sim.home.bot_root) == []
        assert runner.pending(NY_("2026-12-16 16:40"), root=sim.home.bot_root) == []
        assert runner.pending(NY_("2026-12-16 16:47"), root=sim.home.bot_root)


def test_I6_pending_is_empty_inside_the_forbidden_interval(tmp_path):
    """I6, 6.2, 14.2: with the config in place and no ledger, pending gives [("first run", ...)] at 16:30 on
    2026-12-15 and at 07:49 on 12-16 (before the first run's deadline), and [] from 07:50 to 16:16 on 12-16; [] before
    the start session's run time."""
    runner = sp.new("qlab.stackbot.runner")
    home = sp.Home(tmp_path / "h")
    home.write_config()
    with home.activate():
        assert runner.pending(NY_("2026-12-15 16:16"), root=home.bot_root) == []
        first = runner.pending(NY_("2026-12-15 16:30"), root=home.bot_root)
        assert first and str(first[0][0]) == "first run"
        assert runner.pending(NY_("2026-12-16 07:49"), root=home.bot_root)
        for t in ("07:50", "09:30", "12:00", "16:16"):
            assert runner.pending(NY_(f"2026-12-16 {t}"), root=home.bot_root) == [], t
        assert runner.pending(NY_("2026-12-14 20:00"), root=home.bot_root) == []


# =====================================================================================================================
# K. the evening review's prompt (spec 15.1)
# =====================================================================================================================
def test_K1_the_evening_review_copies_the_line_word_for_word():
    """K1 (15.1): prompts/evening-review.md has the changed lines 7 and 8, the changed step 2, the new step 7 exactly,
    the step-8 placeholder and its level sentence, and steps renumbered to 9."""
    sp.built()
    text = (sp.REPO / "prompts" / "evening-review.md").read_text()
    flat = " ".join(text.split())

    def has(s):
        return " ".join(s.split()) in flat
    assert has("(nor any `optionsbot` command but `optionsbot status`, nor any `stackbot` command but "
               "`stackbot status --line`)")
    assert has("do steps 6 and 7 (the options bot and the stack bot), record one WARNING note covering all three")
    step7 = """7. The stack bot: card H043, "Stack 2", a long-short stock stack that runs in SHADOW only, on paper, with no orders
   anywhere (its page is `docs/STACK-BOT.md`). Run `.venv/bin/python -m qlab.cli stackbot status --line`. It prints
   exactly one line. Put that line into the note word for word, as one sentence of its own: do not shorten, reword,
   round, translate or explain it, and say nothing else about the stack bot. If the command fails or prints nothing,
   write instead the one sentence "Stack 2: the status command failed." The stack bot's part sets the note's level
   only this way: a line that contains "ERROR" or "WARNING", or a failed command, makes the note at least WARNING;
   otherwise it leaves the level as the other steps set it. Its gain or loss, today or since the start, says nothing
   yet about the card: its rules are frozen and are never changed because of its results."""
    assert step7 in text
    assert has("<five to ten plain sentences: one to four of them on the options bot, and one, the stack bot's line "
               "from step 7, word for word>")
    assert has("for the options bot, step 6 gives the level, and for the stack bot, step 7")
    nums = [int(m.group(1)) for m in re.finditer(r"(?m)^(\d+)\. ", text)]
    assert nums[:9] == list(range(1, 10))


# =====================================================================================================================
# last: the scenarios ran on copies
# =====================================================================================================================
def test_zz_no_scenario_wrote_into_the_base_runs_folder(base):
    """The scenarios run on copies of the base run's bot folder in other homes (as the dry run of section 16 copies
    the ledger and the cache to a temporary folder): nothing they did reached the original, so the ledger holds no
    path that ties it to one folder. Run last."""
    assert sp.files_sha(base.home.bot_root) == base.final
