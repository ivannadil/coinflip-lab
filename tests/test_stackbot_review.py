"""The independent review of the stack bot (card H043, qlab/stackbot): research/audits/stackbot-review.md.

PAPER only, SHADOW only. Two kinds of tests:
- passing tests that prove the isolation claims the review makes: what a failure, a hang, a slow run, a lock, its
  files, its Alpaca use and its timing can and cannot do to the fund tick, D09 (qlab/stockbot) and the options bot;
- one @pytest.mark.xfail(strict=True) test for each defect the review found and nobody has fixed yet. Each fails
  today. Once its defect is fixed it passes, strict xfail turns that into a failure, and its mark must be removed.

Made-up data and a fake market-data host only; the network tripwire of tests/test_stackbot_build.py fails any test
that reaches for a socket or a requests session. One test reads the lab's stored research caches (read only; prices
after 2026-11-27 are made up by the fake host; no return of card H043 is computed or printed) and skips when they are
absent. No .env is read and nothing touches the live folder: every home is a temporary folder.
"""
from __future__ import annotations

import hashlib
import io
import json
import logging
import re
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
from qlab.stackbot import bot as B
from qlab.stackbot import book, checks, clock, data as D, runner as R

from .live_fixtures import bot as fund_bot, lab, make_settings, write_cache  # noqa: F401
from .test_stackbot_build import (FakeAlpaca, _enabled_config, _held_at, at, cfg, days, full_copy, home,  # noqa: F401
                                  make_bot, no_network, ny)

ROOT = Path(__file__).resolve().parents[1]
BAD_CONFIG = "enabled: true\nstart: 2026-12-15\nenable: yes\n"        # a typo while switching it on: an unknown key


def _write_bad_config(home_dir: Path) -> None:
    (home_dir / "config").mkdir(parents=True, exist_ok=True)
    (home_dir / "config" / "stackbot.yaml").write_text(BAD_CONFIG)


def _failed_long(tmp_path: Path):
    """F6's scenario (tests/test_stackbot_build.py): a key the book holds long falls by more than half and has no bar
    after 2026-12-21, so the run of 2026-12-29 (its fifth session without a bar) restates the book (R9)."""
    key = _held_at(tmp_path, "2026-12-21", "long")[0]
    full = full_copy()
    sess = pd.DatetimeIndex(full.sessions)
    k = [str(x) for x in full.keys].index(key)
    L = int(sess.get_loc(pd.Timestamp("2026-12-21")))
    a = int(sess.get_loc(pd.Timestamp("2026-12-16")))
    for name in ("O", "H", "L", "C"):
        getattr(full, name)[a:L + 1, k] *= 0.4
    full.night[a, k] = full.O[a, k] / full.C[a - 1, k] - 1
    for name in ("O", "H", "L", "C", "V", "night", "day"):
        getattr(full, name)[L + 1:, k] = np.nan
    full.has_bar[L + 1:, k] = False
    return full, key


def _engine_equity(b, t: str) -> float:
    """The book's equity on the engine's path from the first trade to t (as test F6 of the build compounds it)."""
    live = b.provider.live_data(b, pd.Timestamp(t), pd.Timestamp(b.led.meta()["history_from"]))
    comp = b._paths(live, pd.Timestamp(t), money=True)["stack"].result.components
    eq = 10000.0
    for r in range(len(comp.night_net)):
        eq *= (1 + comp.night_net[r] + (comp.rf_night[r] if r else 0.0)) * (1 + comp.day_net[r])
    return eq


# =====================================================================================================================
# 1. Isolation: what the stack bot can and cannot do to the fund tick, D09 and the options bot (passing)
# =====================================================================================================================
def test_iso_the_real_launch_in_the_fund_tick_is_quick_last_and_starts_runs_only_outside_the_forbidden_interval(
        lab, monkeypatch):  # noqa: F811
    """The real hook and the real runner.launch inside the real fund tick (only the process start is faked): it runs
    after the stock and options hooks, takes well under a second, starts a run only after the close (never 07:50 to
    16:17 New York, never before the session of 2026-12-15) and writes nothing but var/stackbot/last_start.json."""
    from qlab import config as lab_config
    from qlab.live import tick as tick_mod
    write_cache()
    _enabled_config(lab.home)
    spawned, order, took = [], [], []
    monkeypatch.setattr(R, "_spawn", lambda: spawned.append(1) or SimpleNamespace(pid=4000 + len(spawned)))
    monkeypatch.setattr(tick_mod, "STOCK_BOT", lambda now, notifier: order.append("stock") or {"idle": True})
    monkeypatch.setattr(tick_mod, "OPTIONS_BOT", lambda now, notifier: order.append("options") or {"idle": True})
    real = tick_mod._stack_bot

    def timed(rt, now, out):
        order.append("stack")
        t0 = time.monotonic()
        real(rt, now, out)
        took.append(time.monotonic() - t0)
    monkeypatch.setattr(tick_mod, "_stack_bot", timed)
    s = make_settings([])
    started = {}
    for when in ("2026-12-14 16:30", "2026-12-15 07:49", "2026-12-15 07:50", "2026-12-15 09:36", "2026-12-15 12:00",
                 "2026-12-15 15:47", "2026-12-15 16:16", "2026-12-15 16:17", "2026-12-15 23:00", "2026-12-16 07:49",
                 "2026-12-16 07:50", "2026-12-16 15:50"):
        n = len(spawned)
        out = lab.tick(when, s)
        started[when] = len(spawned) - n
        assert "error" not in out["stackbot"], out["stackbot"]
    assert [w for w, n in started.items() if n] == ["2026-12-15 16:17", "2026-12-15 23:00", "2026-12-16 07:49"]
    for w in started:
        assert (started[w] > 0) == (clock.may_start(ny(w)) is None and clock.latest_due_session(ny(w)) >=
                                    pd.Timestamp("2026-12-15")), w
    assert order == ["stock", "options", "stack"] * len(started)
    assert max(took) < 1.0, took
    root = lab_config.VAR / "stackbot"
    assert sorted(p.name for p in root.rglob("*")) == ["last_start.json"]
    others = [p for p in lab.home.rglob("*") if "stackbot" in p.name and root not in p.parents and p != root]
    assert others == [p for p in others if p.name == "stackbot.yaml"]


def test_iso_launch_with_a_ledger_is_a_quick_read_only_look(tmp_path):
    """With a real ledger, launch's look (pending, plan) takes well under a second and changes no byte of it."""
    root = tmp_path / "var" / "stackbot"
    b = make_bot(root)
    for d in days("2026-12-15", "2026-12-18"):
        b.run(at(d))
    b.close()
    db = root / "state.db"
    sha = hashlib.sha256(db.read_bytes()).hexdigest()
    with home(tmp_path):
        _enabled_config(tmp_path)
        took = []
        for when, want in ((at("2026-12-18", "16:40"), "idle"), (at("2026-12-21", "12:00"), "idle"),
                           (at("2026-12-21", "16:18"), "started")):
            t0 = time.monotonic()
            out = R.launch(when, root=root, spawn=lambda: SimpleNamespace(pid=1))
            took.append(time.monotonic() - t0)
            assert want in out, (when, out)
    assert max(took) < 1.0, took
    assert hashlib.sha256(db.read_bytes()).hexdigest() == sha


def test_iso_a_stack_config_that_cannot_be_read_never_breaks_the_fund_tick_or_sends_anything(lab, monkeypatch):  # noqa: F811
    """A typo in config/stackbot.yaml makes launch raise at every tick: the hook catches it, the fund side's phases,
    the stock and options hooks and the tick's result are untouched, and nothing reaches Discord or the alerts."""
    from qlab import config as lab_config
    from qlab.live import tick as tick_mod
    from qlab.live.state import StateStore
    write_cache()
    _write_bad_config(lab.home)
    calls = []
    monkeypatch.setattr(tick_mod, "STOCK_BOT", lambda now, notifier: calls.append("stock") or {"idle": True})
    monkeypatch.setattr(tick_mod, "OPTIONS_BOT", lambda now, notifier: calls.append("options") or {"idle": True})
    s = make_settings([fund_bot("night_spy", "overnight_hold", frac=0.2, params={"symbol": "SPY"})])
    outs = [lab.tick(t, s) for t in ("2026-11-23 08:45", "2026-11-23 09:36", "2026-11-23 15:30", "2026-11-23 16:11",
                                     "2026-11-23 16:20")]
    assert all(o["stackbot"]["error"].startswith("StackConfigError") for o in outs)
    assert all(o["failed"] == [] for o in outs)
    assert calls == ["stock", "options"] * len(outs)
    plain = lambda x: json.dumps(x).replace(str(lab.home), "HOME").lower()  # noqa: E731 - the test's folder says "stack"
    assert lab.notifications() and not any("stack" in plain(n) for n in lab.notifications())
    st = StateStore(lab.paths.paper_db)
    try:
        assert not any("stack" in plain(a) for a in st.alerts(limit=500))
    finally:
        st.close()
    assert not (lab_config.VAR / "stackbot").exists()


def test_iso_the_stack_bots_lock_is_its_own(tmp_path):
    """The stack bot's lock never blocks the tick's, D09's or the options bot's, and theirs never block it."""
    from qlab.live import tick as tick_mod
    from qlab.optionsbot import runner as OR
    from qlab.stockbot import runner as SR
    with home(tmp_path):
        from qlab.live.paths import Paths
        paths = Paths.live()
        stack, stock, opts = tmp_path / "var" / "stackbot", tmp_path / "var" / "stockbot", tmp_path / "var" / "optionsbot"
        with R.bot_lock(stack):
            with tick_mod._lock(paths), SR.bot_lock(stock), OR.bot_lock(opts):
                assert R.holder(stack) is not None
        with tick_mod._lock(paths), SR.bot_lock(stock), OR.bot_lock(opts):
            with R.bot_lock(stack):
                assert SR.holder(stock) is not None and OR.holder(opts) is not None


def test_iso_the_stack_run_is_spawned_as_its_own_session_with_its_own_log_and_no_inherited_lock(tmp_path, monkeypatch):
    """The run outlives the tick in a session of its own, logs to var/logs/stackbot.log, closes every inherited file
    (so it never holds the tick's lock) and runs the lab's own interpreter on the lab's home."""
    seen = {}

    def fake_popen(args, **kw):
        seen["args"], seen["kw"] = list(args), kw
        return SimpleNamespace(pid=99)
    monkeypatch.setattr(R.subprocess, "Popen", fake_popen)
    with home(tmp_path) as lab_config:
        assert R._spawn().pid == 99
        kw = seen["kw"]
        assert seen["args"] == [sys.executable, "-m", "qlab.cli", "stackbot", "tick"]
        assert kw["start_new_session"] is True and kw["close_fds"] is True and kw["stdin"] == subprocess.DEVNULL
        assert Path(kw["stdout"].name) == lab_config.LOGS / "stackbot.log" and kw["stderr"] is kw["stdout"]
        assert kw["cwd"] == str(lab_config.ROOT) and kw["env"]["QLAB_HOME"] == str(lab_config.ROOT)


def test_iso_no_stack_run_is_alive_in_an_order_window_or_d09s_decision_window_in_awake_time():
    """For every session to the calendar's end: the latest start (07:49:59) plus the alarm (25 minutes), and plus the
    stale-lock kill (30 minutes) and one tick, end before the fund bots' pre-open window (08:30); the first start of
    the evening (16:17, 13:17 on an early close) is after D09's decision window and the fund bots' pre-close window.
    Awake time only: a run frozen by sleep resumes where it stopped (NOTE 2 of the review)."""
    from qlab.stockbot import clock as SC
    sch = SC.fund_schedule(ROOT / "config" / "system.yaml")
    for s in cal.sessions("2026-12-14", pd.Timestamp.today() + pd.Timedelta(days=300)):
        o, c = cal.session_open(s), cal.session_close(s)
        last_start = o - clock.LAST_START_BEFORE_OPEN - pd.Timedelta(seconds=1)
        assert clock.may_start(last_start) is None and clock.may_start(last_start + pd.Timedelta(seconds=1)) is not None
        pre_open = o - pd.Timedelta(minutes=sch["pre_open_start_min"])
        assert last_start + pd.Timedelta(seconds=R.HARD_BUDGET) < pre_open, s
        assert last_start + pd.Timedelta(seconds=R.STALE_LOCK + 120) < pre_open, s
        first_start = clock.run_time(s)
        assert clock.may_start(first_start) is None and clock.may_start(first_start - pd.Timedelta(seconds=1))
        assert first_start > SC.times(s)["DECIDE_LAST"] and first_start > c - pd.Timedelta(minutes=sch["pre_close_end_min"])


def test_iso_nothing_runs_before_the_session_of_2026_12_15_or_while_switched_off(tmp_path):
    """pending() is empty at every tick before the first run's due time, and launch creates nothing while off."""
    with home(tmp_path):
        _enabled_config(tmp_path)
        root = tmp_path / "var" / "stackbot"
        for t in [*pd.date_range(ny("2026-12-13 00:00"), ny("2026-12-15 16:10"), freq="10min"), ny("2026-12-15 16:16")]:
            assert R.pending(t, root) == [], t
        assert R.pending(ny("2026-12-15 16:17"), root) == [("first run", "2026-12-15")]
        (tmp_path / "config" / "stackbot.yaml").write_text(
            (tmp_path / "config" / "stackbot.yaml").read_text().replace("enabled: true", "enabled: false"))
        assert R.launch(ny("2026-12-15 16:20"), root=root, spawn=lambda: 1 / 0) == {"off": True}
        assert not root.exists()


def test_iso_the_line_is_bounded_when_its_ledger_is_locked(tmp_path, monkeypatch, capsys):
    """The evening review's command never hangs on a ledger a run is committing: SQLite's 5-second wait, then one
    line with ERROR and exit code 0 (the review writes it into the note at WARNING)."""
    from qlab.stackbot import cli as SC
    root = tmp_path / "var" / "stackbot"
    b = make_bot(root)
    for d in days("2026-12-15", "2026-12-16"):
        b.run(at(d))
    b.close()
    with home(tmp_path):
        _enabled_config(tmp_path)
        monkeypatch.setattr(SC, "_now", lambda text=None: ny("2026-12-16 16:25"))
        holder = sqlite3.connect(str(root / "state.db"), timeout=1, isolation_level=None)
        holder.execute("BEGIN EXCLUSIVE")
        try:
            t0 = time.monotonic()
            code = SC.cmd_status(SimpleNamespace(line=True))
            took = time.monotonic() - t0
        finally:
            holder.execute("ROLLBACK")
            holder.close()
        out = capsys.readouterr().out.strip().splitlines()
    assert code == 0 and len(out) == 1 and "ERROR" in out[0] and out[0].endswith("."), out
    assert took < 15, took


def test_iso_the_evening_line_is_one_line_with_exit_0_before_the_start_switched_off_and_on_an_error_day(
        tmp_path, monkeypatch, capsys):
    """What step 7 of the evening review copies: exactly one line ending with a period and exit code 0, with ERROR
    only when something is wrong (before the first run and while switched off it is not)."""
    from qlab.stackbot import cli as SC

    def line_at(when):
        monkeypatch.setattr(SC, "_now", lambda text=None: ny(when))
        code = SC.cmd_status(SimpleNamespace(line=True))
        out = capsys.readouterr().out.strip().splitlines()
        assert code == 0 and len(out) == 1 and out[0].endswith("."), out
        return out[0]
    with home(tmp_path):
        assert "stopped (config/stackbot.yaml is not in place)" in line_at("2026-12-14 16:25")
        _enabled_config(tmp_path)
        before = line_at("2026-12-14 16:25")
        assert before.endswith("not started; its first run is after the close of 2026-12-15.") and "ERROR" not in before
    root = tmp_path / "var" / "stackbot"                 # the bot runs outside the home: its card path is the repo's
    b = make_bot(root, fail={"fund": {"2026-12-18": ["SPY"]}})
    for when in (at("2026-12-15"), at("2026-12-16"), at("2026-12-17")):
        b.run(when)
    with home(tmp_path):
        normal = line_at("2026-12-17 16:25")
        assert "ERROR" not in normal and "today " in normal and "since start " in normal, normal
    for when in (at("2026-12-18"), at("2026-12-18", "17:05")):
        b.run(when)
    b.close()
    with home(tmp_path):
        failed = line_at("2026-12-18 17:10")
        assert "ERROR: no decision: its inputs were still incomplete at 16:55 New York on 2026-12-18" in failed, failed
        (tmp_path / "config" / "stackbot.yaml").write_text(
            (tmp_path / "config" / "stackbot.yaml").read_text().replace("enabled: true", "enabled: false"))
        off = line_at("2026-12-18 17:10")
        assert "stopped (switched off in config/stackbot.yaml)" in off and "ERROR" not in off


def test_iso_the_evening_reviews_steps_run_1_to_9_and_each_reference_points_to_the_right_step():
    """prompts/evening-review.md after the new step 7: steps 1 to 9 in order; step 6's 'go to step 7' now leads to
    the stack bot (a stopped options bot still reaches the stack bot's line); step 2 does steps 6 and 7; step 8 records
    the note with the stack bot's line; step 9 replies."""
    text = (ROOT / "prompts" / "evening-review.md").read_text()
    steps = [(int(m.group(1)), m.start()) for m in re.finditer(r"(?m)^(\d+)\. ", text)]
    assert [n for n, _ in steps] == list(range(1, 10))
    body = {n: text[a:(steps[i + 1][1] if i + 1 < len(steps) else len(text))] for i, (n, a) in enumerate(steps)}
    assert "do steps 6 and 7 (the options bot and the stack bot)" in body[2]
    assert "go to step 7" in body[6] and body[7].startswith("7. The stack bot")
    assert "stackbot status --line" in body[7] and "Stack 2: the status command failed." in body[7]
    assert body[8].startswith("8. Record it.") and "the stack bot's line from step 7, word for word" in body[8]
    assert "for the stack bot, step 7" in body[8] and body[9].startswith("9. Reply")
    assert set(re.findall(r"\bsteps? (\d+)", text)) <= {str(n) for n in range(1, 10)}


HAVE_CACHES = False
try:
    from qlab.data import stocks as _stocks
    HAVE_CACHES = (_stocks.DAILY_DIR.exists() and any(_stocks.DAILY_DIR.glob("*.csv.gz")) and _stocks.MANIFEST15.exists())
except Exception:  # noqa: BLE001
    HAVE_CACHES = False


@pytest.mark.skipif(not HAVE_CACHES, reason="the research caches are not stored here")
def test_iso_live_runs_on_the_stored_caches_write_only_their_own_folder_and_ask_alpaca_for_a_few_bars(tmp_path,
                                                                                                    monkeypatch):
    """The live provider (D09's feed functions) on the real research caches against a fake Alpaca host (made-up prices
    after 2026-11-27; nothing of H043 is returned): the first run and an ordinary day. Every code path that writes the
    lab's research caches is made to raise, the research bar cache's files keep their bytes, the bot's folder holds
    only its own files, and Alpaca is asked only for stock bars, never for data newer than the feed's delay."""
    from qlab.data import stocks, store
    from qlab.stocks import panel as panel_mod

    def forbidden(name):
        def f(*a, **k):
            raise AssertionError(f"the stack bot called {name}, which writes the lab's research caches")
        return f
    for mod, name in ((store, "_write"), (store, "refresh"), (stocks, "_write"), (stocks, "_note"),
                      (stocks, "download_bars15"), (stocks, "download_daily"), (stocks, "rank"),
                      (panel_mod, "load_year_bars")):
        monkeypatch.setattr(mod, name, forbidden(f"{mod.__name__}.{name}"))
    bars30 = {p: (p.stat().st_size, p.stat().st_mtime_ns) for p in panel_mod._cache_dir(30).glob("*.npz")}
    real_frames = D.signal_fund_frames

    def extended(r, t, stored_only=False):          # the stored fund files end before the runs: made-up rows after
        out = real_frames(r, t, stored_only)
        for sym, f in out.items():
            if len(f) and f.index[-1] < pd.Timestamp(t) and sym not in D.ALPACA_FUNDS:
                extra = cal.sessions(f.index[-1] + pd.Timedelta(days=1), t)
                out[sym] = pd.concat([f, pd.DataFrame([f.iloc[-1].to_dict()] * len(extra), index=extra)])
        return out
    monkeypatch.setattr(D, "signal_fund_frames", extended)
    fake = FakeAlpaca()
    prov = D.AlpacaProvider(get=fake)
    prov.irx = lambda bot, s: {"retrieved": clock.run_time(s), "last": pd.Timestamp(s)}
    root = tmp_path / "stackbot"
    b = B.StackBot(cfg(), root, prov)
    counts = {}
    try:
        for d in ("2026-12-15", "2026-12-16"):
            n, now = len(fake.calls), at(d)
            out = b.run(now)
            calls = fake.calls[n:]
            counts[d] = len(calls)
            assert {p for p, _ in calls} == {"/v2/stocks/bars"}
            assert all(pd.Timestamp(c["end"]) <= now - pd.Timedelta(minutes=16) for _, c in calls)
        assert out["booked"] == ["2026-12-16"]
    finally:
        b.close()
    assert counts["2026-12-15"] <= 30 and counts["2026-12-16"] <= 20, counts
    assert {p: (p.stat().st_size, p.stat().st_mtime_ns) for p in panel_mod._cache_dir(30).glob("*.npz")} == bars30
    assert {p.name for p in root.iterdir()} <= {"state.db", "cache", "funds", "days", "inputs", "top200_live.csv"}
    size = sum(p.stat().st_size for p in root.rglob("*") if p.is_file())
    assert size < 100 * 2 ** 20, size


# =====================================================================================================================
# 2. Defects found by the review and not fixed (strict xfail: each fails today)
# =====================================================================================================================
@pytest.mark.xfail(strict=True, reason="review SHOULD FIX 1: launch() starts a run 'anyway' when its look raises, and "
                                       "the look raises before it has checked the forbidden interval")
def test_sf1_launch_starts_nothing_inside_the_forbidden_interval_when_its_look_fails(tmp_path, monkeypatch):
    with home(tmp_path):
        _enabled_config(tmp_path)
        root = tmp_path / "var" / "stackbot"
        monkeypatch.setitem(sys.modules, "qlab.stackbot.bot", None)      # the look cannot import the bot's code
        spawned = []
        when = ny("2026-12-16 15:47")                                    # D09's decision window
        assert clock.may_start(when) is not None
        out = R.launch(when, root=root, spawn=lambda: spawned.append(1) or SimpleNamespace(pid=7))
    assert spawned == [] and out == {"idle": True}, out


@pytest.mark.xfail(strict=True, reason="review SHOULD FIX 1: only the launcher's look checks the forbidden interval; "
                                       "`qlab stackbot tick` started by hand (or by a failed look) does its work at "
                                       "15:47")
def test_sf1_a_stack_run_started_inside_the_forbidden_interval_does_no_work(tmp_path, monkeypatch):
    b = make_bot(tmp_path)
    b.run(at("2026-12-15"))
    asked = []
    real = b.provider.refresh
    monkeypatch.setattr(b.provider, "refresh", lambda *a, **k: asked.append(a[1]) or real(*a, **k))
    when = at("2026-12-16", "15:47")
    assert clock.may_start(when) is not None
    b.run(when)
    b.close()
    assert asked == [], f"a run at 15:47 New York refreshed its data for {asked}"


@pytest.mark.xfail(strict=True, reason="review SHOULD FIX 2: status() reads a config that is in place but cannot be "
                                       "parsed as 'absent', so the line says 'not in place' with no ERROR")
def test_sf2_a_config_in_place_that_cannot_be_read_is_an_error_on_the_line(tmp_path, monkeypatch, capsys):
    from qlab.stackbot import cli as SC
    with home(tmp_path):
        _write_bad_config(tmp_path)
        monkeypatch.setattr(SC, "_now", lambda text=None: ny("2026-12-16 16:25"))
        code = SC.cmd_status(SimpleNamespace(line=True))
        line = capsys.readouterr().out.strip()
    assert code == 0 and "ERROR" in line and "not in place" not in line, line


@pytest.mark.xfail(strict=True, reason="review SHOULD FIX 2: the hook logs a whole traceback (17 lines, about 930 "
                                       "bytes) at every tick, where BOT-SPEC R2 says one line; a config typo rotates "
                                       "the fund side's lines out of tick.log in about six days")
def test_sf2_a_failing_stack_hook_writes_one_line_to_the_tick_log(tmp_path):
    from qlab.live import tick as tick_mod
    buf = io.StringIO()
    log = logging.getLogger("review.stackbot.tick")
    handler = logging.StreamHandler(buf)
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(handler)
    log.propagate = False
    try:
        with home(tmp_path):
            _write_bad_config(tmp_path)
            out = {}
            tick_mod._stack_bot(SimpleNamespace(paths=SimpleNamespace(sandbox=False), log=log),
                                ny("2026-12-16 03:00"), out)
    finally:
        log.removeHandler(handler)
    text = buf.getvalue()
    assert out["stackbot"]["error"].startswith("StackConfigError")
    assert text.count("\n") == 1, f"{text.count(chr(10))} lines and {len(text.encode())} bytes at every tick"


@pytest.mark.xfail(strict=True, reason="review SHOULD FIX 3: _restate commits the restated path before the session "
                                       "is booked; a run that fails in between loses the adjustment for good")
def test_sf3_a_restatement_survives_a_run_that_fails_before_it_books(tmp_path, monkeypatch):
    full, key = _failed_long(tmp_path)
    b = make_bot(tmp_path / "bot", full=full)
    for d in days("2026-12-15", "2026-12-28"):
        b.run(at(d))
    real = D.write_day_file

    def disk_full(*a, **k):
        raise OSError(28, "No space left on device")
    monkeypatch.setattr(D, "write_day_file", disk_full)
    with pytest.raises(OSError):
        b.run(at("2026-12-29"))
    assert any(r["cause"] == "stopped trading" and r["found"] == "2026-12-29" for r in b.led.restatements()
               if r["book"] == "stack"), "the restatement was recorded before the run failed"
    monkeypatch.setattr(D, "write_day_file", real)
    b.run(at("2026-12-29", "16:40"))
    b.run(at("2026-12-30"))
    booked = float(b.led.mark("2026-12-30", "stack")["e_close"])
    engine = _engine_equity(b, "2026-12-30")
    b.close()
    assert abs(booked - engine) < book.MONEY_TOL, f"booked ${booked:.4f}, the engine's path ${engine:.4f}"


@pytest.mark.xfail(strict=True, reason="review SHOULD FIX 4: cmd_status imports the bot (and with it the research "
                                       "stack) outside its try, so an import error ends `status --line` with a "
                                       "traceback and exit 1")
def test_sf4_the_line_says_error_and_exits_0_when_the_bots_code_cannot_be_imported(tmp_path, monkeypatch, capsys):
    from qlab.stackbot import cli as SC
    with home(tmp_path):
        _enabled_config(tmp_path)
        monkeypatch.setitem(sys.modules, "qlab.stackbot.bot", None)
        code = SC.cmd_status(SimpleNamespace(line=True))
        out = capsys.readouterr().out.strip().splitlines()
    assert code == 0 and len(out) == 1 and "ERROR" in out[0], out


@pytest.mark.xfail(strict=True, reason="review SHOULD FIX 5: the first run has no fund cutoff, so on a decision day "
                                       "it makes that day's decision after 16:55 (the lead's item 2)")
def test_sf5_a_first_run_on_a_decision_day_never_makes_that_days_decision_after_the_fund_cutoff(tmp_path):
    b = make_bot(tmp_path, fail={"fund": {"2026-12-18": (["SPY"], 1)}}, conf=cfg(start=pd.Timestamp("2026-12-18")))
    first = b.run(at("2026-12-18", "16:18"))
    assert first.get("first_run") == "waiting", first
    late = at("2026-12-18", "17:05")
    assert late > clock.fund_cutoff("2026-12-18")
    b.run(late)
    made = [d["sleeve"] for d in b.led.decisions("stack") if d["decide"] == "2026-12-18"]
    b.close()
    assert made == [], f"{made} decided at 17:05 New York, after the 16:55 cutoff"


@pytest.mark.xfail(strict=True, reason="review NOTE 4: the kill levels measure prod(1 + daily_net) of the booked "
                                       "marks, which a restatement never edits, so a restated loss is left out")
def test_note4_the_kill_level_measure_includes_a_restated_loss(tmp_path):
    full, key = _failed_long(tmp_path)
    b = make_bot(tmp_path / "bot", full=full)
    for d in days("2026-12-15", "2026-12-30"):
        b.run(at(d))
    marks = b.led.marks("stack")
    acc = b.led.accepted("stack")
    b.close()
    measured = float(np.prod([1.0 + m["daily_net"] for m in marks]))
    restated = float(np.prod([(1.0 + a["night_net"]) * (1.0 + a["day_net"]) for _, a in sorted(acc.items())]))
    assert [m["session"] for m in marks] == sorted(acc)
    assert abs(measured - restated) < 1e-9, f"measured {measured:.6f} against the restated path's {restated:.6f}"
