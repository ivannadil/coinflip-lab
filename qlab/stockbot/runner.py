"""The stock bot's own process (docs/STOCK-BOT.md section 2a). PAPER ONLY.

Until 2026-11-30 the fund tick (qlab/live/tick.py) ran the stock bot inside its own run and lock, so a slow phase (a
REFRESH after a long sleep, a request that keeps failing) could hold up the fund bots' order windows: the scheduler
starts no new tick while one runs. Now the tick only looks at whether anything of the stock bot's is due and, if so,
starts `qlab stockbot tick` as a separate process (its own session, so it outlives the tick) and returns at once.
That process:
  - takes the stock bot's own lock, var/stockbot/lock (another run holding it: exit at once);
  - runs what is due (qlab.stockbot.bot.tick_hook): earlier missed decisions, today's decision, then bookkeeping;
  - starts no bookkeeping phase after SOFT_BUDGET seconds, nor inside the fund bots' order windows or the run-up to
    the decision (qlab.stockbot.clock.quiet);
  - is stopped by an alarm after HARD_BUDGET seconds; the phase it was in is tried again by the next run;
  - writes one line per run to var/logs/stockbot.log.
A later tick kills a run that has held the lock for more than STALE_LOCK seconds (a hang the alarm could not break)
and says so in Discord. Each start is written to var/stockbot/last_start.json and each finish (whatever its result) to
last_finish.json; a start with no finish after DIED_AFTER seconds means the run died before it could say anything (an
import error, a crash of the interpreter), and the next tick says so in Discord, once a day.
"""
from __future__ import annotations

import contextlib
import fcntl
import json
import logging
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd

from .. import config as lab_config

SOFT_BUDGET = 600.0          # seconds: no bookkeeping phase starts after this
DIED_AFTER = 900.0           # seconds: a run started this long ago that never wrote its finish line died
HARD_BUDGET = 1500.0         # seconds: the alarm stops the run
STALE_LOCK = 1800.0          # seconds: a later tick kills a run that has held the lock this long
LOG_NAME = "stockbot.log"
log = logging.getLogger("qlab.stockbot.runner")


def uptime() -> float:
    """Seconds the Mac has been awake since it started (macOS CLOCK_UPTIME_RAW: sleep is not counted), so a run that
    was asleep with the Mac does not look stuck."""
    clk = getattr(time, "CLOCK_UPTIME_RAW", None)
    return time.clock_gettime(clk) if clk is not None else time.monotonic()


class Busy(RuntimeError):
    """Another stock-bot run holds the lock."""


class OverBudget(BaseException):
    """The run's time is up (a BaseException, so no phase's `except Exception` can swallow it)."""


def lock_path(root: Path) -> Path:
    return Path(root) / "lock"


@contextlib.contextmanager
def bot_lock(root: Path):
    """The stock bot's own lock; the holder's pid and start time are written into the file."""
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    fh = open(lock_path(root), "a+")
    try:
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Busy("another stock-bot run holds the lock") from None
        fh.seek(0)
        fh.truncate()
        fh.write(json.dumps({"pid": os.getpid(), "started": time.time(), "uptime": uptime()}))
        fh.flush()
        yield
    finally:
        with contextlib.suppress(OSError):
            fcntl.flock(fh, fcntl.LOCK_UN)
        fh.close()


def holder(root: Path) -> dict | None:
    """The run holding the lock ({"pid", "started"}), or None when the lock is free."""
    path = lock_path(root)
    if not path.exists():
        return None
    with open(path, "a+") as fh:
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            fh.seek(0)
            try:
                return json.loads(fh.read() or "{}") or {}
            except ValueError:
                return {}
        fcntl.flock(fh, fcntl.LOCK_UN)
        return None


def _is_stockbot_run(pid: int) -> bool:
    """Whether `pid` is a `qlab.cli stockbot tick` process (never kill anything else)."""
    try:
        cmd = subprocess.run(["ps", "-p", str(int(pid)), "-o", "command="], capture_output=True, text=True,
                             timeout=5).stdout
    except Exception:  # noqa: BLE001
        return False
    return "qlab.cli" in cmd and "stockbot" in cmd and "tick" in cmd


def _log_line(text: str) -> None:
    stamp = pd.Timestamp.now(tz="America/New_York").strftime("%Y-%m-%d %H:%M:%S")
    print(f"{stamp} {text}", flush=True)


# ====================================================================================================== the fund tick's side
def pending(now, root: Path | None = None) -> list:
    """What a stock-bot run would do now (read only: the fund tick's look before starting one)."""
    from .bot import BotPaths, StockBot
    from .config import load
    cfg = load()
    if not cfg.rules:
        return []
    paths = BotPaths(Path(root)) if root is not None else BotPaths.live()
    if not paths.state_db.exists():
        return [("first run", "", "")]
    bot = StockBot(cfg, paths, None, readonly=True)
    try:
        return bot.plan(now, live=True)
    finally:
        bot.close()


def launch(now, notifier=None, root: Path | None = None, spawn=None) -> dict:
    """Called by the fund tick every run: start a stock-bot run when something is due and none is running. Returns
    at once; never raises for the stock bot's sake (the tick wraps it as well)."""
    from .bot import BotPaths
    root = Path(root) if root is not None else BotPaths.live().root
    h = holder(root)
    if h is not None:
        now_up = uptime()
        if h.get("uptime") is not None and float(h["uptime"]) <= now_up:
            age = now_up - float(h["uptime"])                 # awake time only: a sleep does not make a run stuck
        else:                                                 # an older lock file, or the Mac restarted since
            age = time.time() - float(h.get("started") or time.time())
        pid = h.get("pid")
        if age > STALE_LOCK and pid and _is_stockbot_run(int(pid)):
            with contextlib.suppress(ProcessLookupError):
                os.kill(int(pid), signal.SIGKILL)
            _alert_killed(root, notifier, int(pid), age)
            _write_json(Path(root) / "last_finish.json", {"pid": int(pid), "at": time.time(), "killed": True})
            return {"killed": int(pid), "age_seconds": round(age)}
        return {"busy": True, "age_seconds": round(age)}
    died = _died(root)
    if died is not None:
        _report(root, notifier, "runner:died", "a run died before it finished",
                f"The stock-bot run started at {died['at']} (process {died.get('pid')}) never wrote its finish line: it "
                "died before it could say why (see var/logs/stockbot.log). The fund bots were not affected; the next "
                "run tries again.")
        _write_json(Path(root) / "last_finish.json", {"pid": died.get("pid"), "at": time.time(), "died": True})
    try:
        todo = pending(now, root)
    except Exception as exc:  # noqa: BLE001 - a ledger left mid-commit: the run's own open repairs it
        log.warning("the read-only look at the stock bot failed (%s); starting a run anyway", exc)
        todo = [(f"look failed: {type(exc).__name__}", "", "")]
    if not todo:
        return {"idle": True}
    proc = (spawn or _spawn)()
    pid = getattr(proc, "pid", None)
    _write_json(Path(root) / "last_start.json", {"pid": pid, "at": time.time()})
    return {"started": pid, "due": [f"{pd.Timestamp(s):%Y-%m-%d}:{p}" if p else str(s) for s, p, _ in todo[:6]]}


def _write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    scratch = path.with_name(path.name + ".tmp")
    scratch.write_text(json.dumps(value))
    os.replace(scratch, path)


def _read_json(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def _died(root: Path) -> dict | None:
    """The last start, if it is older than DIED_AFTER and no finish (or lock) came after it."""
    start = _read_json(Path(root) / "last_start.json")
    if not start or start.get("at") is None:
        return None
    finish = _read_json(Path(root) / "last_finish.json") or {}
    if finish.get("at") is not None and float(finish["at"]) >= float(start["at"]):
        return None
    if time.time() - float(start["at"]) < DIED_AFTER:
        return None
    return {"pid": start.get("pid"), "at": pd.Timestamp(float(start["at"]), unit="s", tz="UTC")
            .tz_convert("America/New_York").strftime("%Y-%m-%d %H:%M:%S New York")}


def _spawn():
    logs = lab_config.LOGS
    logs.mkdir(parents=True, exist_ok=True)
    out = open(logs / LOG_NAME, "ab")
    try:
        return subprocess.Popen([sys.executable, "-m", "qlab.cli", "stockbot", "tick"], cwd=str(lab_config.ROOT),
                                stdin=subprocess.DEVNULL, stdout=out, stderr=out, start_new_session=True,
                                close_fds=True, env={**os.environ, "QLAB_HOME": str(lab_config.ROOT)})
    finally:
        out.close()


def _stage_prefix(led, day) -> str:
    """The message prefix of the stage at `day`, read best-effort: PAPER in stage paper, SHADOW otherwise."""
    from . import messages
    try:
        from .config import load
        from .stage import stage_at
        return messages.PREFIX_PAPER if stage_at(led, load(), day).acting == "paper" else messages.PREFIX
    except Exception:  # noqa: BLE001 - the alert goes out whatever the stage record says
        return messages.PREFIX


def _alert_killed(root: Path, notifier, pid: int, age: float) -> None:
    from .ledger import Ledger
    from . import messages
    from .config import load
    day = pd.Timestamp.now(tz="America/New_York").tz_localize(None).normalize()
    with contextlib.suppress(Exception):
        led = Ledger(Path(root) / "state.db")
        try:
            sev, title, text = messages.alert("ERROR", "a stuck run was stopped",
                                              f"A stock-bot run (process {pid}) had held its lock for {age / 60:.0f} "
                                              "minutes and was stopped. The phase it was in is tried again by the next "
                                              "run; the fund bots were not affected.", load().rules,
                                              prefix=_stage_prefix(led, day))
            if led.alert_once(day, "runner:killed", sev, title, text) and notifier is not None:
                notifier.send(sev, title, text)
            led.incident(day, "runner:killed", "a stock-bot run hung and was killed", {"pid": pid, "minutes": age / 60})
        finally:
            led.close()


# ====================================================================================================== the stock bot's run
def _on_alarm(signum, frame):  # noqa: ARG001
    raise OverBudget(f"the run took more than {HARD_BUDGET / 60:.0f} minutes")


def live_notifier():
    from ..live.paths import Paths
    from ..live.settings import load as load_settings
    from ..notify.discord import Notifier
    paths = Paths.live().ensure()
    try:
        system = load_settings(paths).system
        return Notifier(paths, enabled=bool(system["notifications"]["discord_enabled"]),
                        trade_batch_max=int(system["notifications"]["trade_batch_max"]))
    except Exception:  # noqa: BLE001 - the settings are the fund tick's; the webhook alone decides delivery
        return Notifier(paths, enabled=True)


def run(notifier=None, root: Path | None = None, clock_fn=None, hard_budget: float = HARD_BUDGET,
        soft_budget: float = SOFT_BUDGET, hook=None) -> dict:
    """One stock-bot run (`qlab stockbot tick`): the lock, the time budget, whatever is due."""
    from .bot import BotPaths, tick_hook
    from .clock import as_ny
    root = Path(root) if root is not None else BotPaths.live().root
    started = time.monotonic()
    try:
        return _run(root, notifier, clock_fn, hard_budget, soft_budget, hook, started)
    finally:
        if holder(root) is None:
            _write_json(Path(root) / "last_finish.json", {"pid": os.getpid(), "at": time.time()})


def _run(root, notifier, clock_fn, hard_budget, soft_budget, hook, started) -> dict:
    from .bot import tick_hook
    from .clock import as_ny
    try:
        with bot_lock(root):
            notifier = notifier if notifier is not None else live_notifier()
            old = signal.signal(signal.SIGALRM, _on_alarm)
            signal.setitimer(signal.ITIMER_REAL, float(hard_budget))
            try:
                fn = hook or tick_hook
                res = fn(None, notifier, live_clock=clock_fn or (lambda: as_ny(None)),
                         deadline=started + float(soft_budget), root=root)
            finally:
                signal.setitimer(signal.ITIMER_REAL, 0)
                signal.signal(signal.SIGALRM, old)
    except Busy:
        return {"busy": True}
    except OverBudget as exc:
        _report(root, notifier, "runner:over_budget", "a run was stopped by its time budget",
                f"{exc}. The phase it was in is tried again by the next run; the fund bots were not affected.")
        _log_line(f"over budget after {time.monotonic() - started:.0f} s")
        return {"over_budget": True}
    except Exception as exc:  # noqa: BLE001 - say so once a day and let the next run try again
        log.exception("stock bot run failed")
        _report(root, notifier, "runner:error", f"the stock bot raised {type(exc).__name__}",
                f"{str(exc)[:400]} The fund bots were not affected; the stock bot tries again on the next run.")
        _log_line(f"error {type(exc).__name__}: {str(exc)[:200]}")
        return {"error": f"{type(exc).__name__}: {str(exc)[:200]}"}
    took = time.monotonic() - started
    _log_line(f"finished in {took:.1f} s: " + json.dumps({k: v for k, v in res.items() if v}, default=str)[:600])
    return res


def _report(root: Path, notifier, cause: str, what: str, body: str) -> None:
    from .ledger import Ledger
    from . import messages
    from .config import load
    day = pd.Timestamp.now(tz="America/New_York").tz_localize(None).normalize()
    with contextlib.suppress(Exception):
        led = Ledger(Path(root) / "state.db")
        try:
            sev, title, text = messages.alert("ERROR", what, body, load().rules, prefix=_stage_prefix(led, day))
            if led.alert_once(day, cause, sev, title, text):
                (notifier or live_notifier()).send(sev, title, text)
            led.incident(day, cause, what, {"body": body})
        finally:
            led.close()
