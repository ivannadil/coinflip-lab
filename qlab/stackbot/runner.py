"""The stack bot's own process (BOT-SPEC section 14; the options bot's design, qlab/optionsbot/runner.py, with the
notifier removed and incidents written to the stack bot's ledger). PAPER ONLY.

The fund tick (qlab/live/tick.py, the STACK_BOT hook) never runs the stack bot inside its own run. It calls launch(),
which returns at once: with config/stackbot.yaml not in place or switched off it creates and opens nothing; inside the
forbidden interval (07:50 to 16:17 New York on a session; clock.may_start) it starts nothing, whatever else is wrong;
otherwise it looks, read-only, at whether a run is due and, if so, starts `qlab stackbot tick` as a separate process
(its own session, so it outlives the tick). It fails closed: a look that raises starts no run (the error goes to the
hook, which logs one line a day). The run checks the forbidden interval again itself, so a `qlab stackbot tick` typed
by hand at noon does nothing. That process:
  - takes the stack bot's own lock, var/stackbot/lock (another run holding it: exit at once);
  - runs what is due (qlab.stackbot.bot.tick_hook), no step after SOFT_BUDGET seconds;
  - is stopped by an alarm after HARD_BUDGET seconds (an OverBudget BaseException; the next run continues);
  - writes one line per run to var/logs/stackbot.log.
A later tick kills a run that has held the lock for more than STALE_LOCK seconds of awake time, only if `ps` shows a
`qlab.cli stackbot tick`. Each start is written to var/stackbot/last_start.json and each finish to last_finish.json; a
start with no finish after DIED_AFTER seconds is recorded once a day. Nothing is ever sent anywhere: failures are
incidents in the ledger and show on the line.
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

SOFT_BUDGET = 600.0          # seconds: no step starts after this
DIED_AFTER = 900.0           # seconds: a run started this long ago that never wrote its finish line died
HARD_BUDGET = 1500.0         # seconds: the alarm stops the run
STALE_LOCK = 1800.0          # seconds of awake time: a later tick kills a run that has held the lock this long
LOG_NAME = "stackbot.log"
log = logging.getLogger("qlab.stackbot.runner")


def uptime() -> float:
    """Seconds the Mac has been awake since it started (sleep is not counted)."""
    clk = getattr(time, "CLOCK_UPTIME_RAW", None)
    return time.clock_gettime(clk) if clk is not None else time.monotonic()


class Busy(RuntimeError):
    """Another stack-bot run holds the lock."""


class OverBudget(BaseException):
    """The run's time is up (a BaseException, so no step's `except Exception` can swallow it)."""


class LookFailed(RuntimeError):
    """The launcher's read-only look raised: no run is started (fail closed); the next tick looks again."""


def default_root() -> Path:
    return lab_config.VAR / "stackbot"


def lock_path(root: Path) -> Path:
    return Path(root) / "lock"


@contextlib.contextmanager
def bot_lock(root: Path):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    fh = open(lock_path(root), "a+")
    try:
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Busy("another stack-bot run holds the lock") from None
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
    """The run holding the lock ({"pid", "started", "uptime"}), or None when the lock is free (or never made)."""
    path = lock_path(root)
    if not path.exists():
        return None
    with open(path, "r") as fh:
        try:
            fcntl.flock(fh, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except BlockingIOError:
            fh.seek(0)
            try:
                return json.loads(fh.read() or "{}") or {}
            except ValueError:
                return {}
        fcntl.flock(fh, fcntl.LOCK_UN)
        return None


def _is_stackbot_run(pid: int) -> bool:
    """Whether `pid` is a `qlab.cli stackbot tick` process (never kill anything else)."""
    try:
        cmd = subprocess.run(["ps", "-p", str(int(pid)), "-o", "command="], capture_output=True, text=True,
                             timeout=5).stdout
    except Exception:  # noqa: BLE001
        return False
    return "qlab.cli" in cmd and "stackbot" in cmd and "tick" in cmd


def _log_line(text: str) -> None:
    stamp = pd.Timestamp.now(tz="America/New_York").strftime("%Y-%m-%d %H:%M:%S")
    print(f"{stamp} {text}", flush=True)


# ====================================================================================================== the fund tick's side
def _config():
    from .config import load
    return load()


def pending(now, root: Path | None = None) -> list:
    """What a stack-bot run would do now (read-only: the fund tick's look before starting one)."""
    from .bot import StackBot
    cfg = _config()
    if cfg is None or not cfg.enabled:
        return []
    root = Path(root) if root is not None else default_root()
    from . import clock
    now = clock.as_ny(now)
    if clock.may_start(now):
        return []
    t = clock.latest_due_session(now)
    first = pd.Timestamp(cfg.start).normalize()
    from .. import cal
    first = first if cal.is_session(first) else clock.next_session(first)
    if t < first:
        return []
    if not (root / "state.db").exists():
        if now >= clock.decision_deadline(t):
            return []
        return [("first run", f"{t:%Y-%m-%d}")]
    bot = StackBot(cfg, root, None, readonly=True)
    try:
        return bot.plan(now)
    finally:
        bot.close()


def launch(now, root: Path | None = None, spawn=None) -> dict:
    """Called by the fund tick every run: start a stack-bot run when one is due and none is running. Returns at once and
    creates nothing when the bot is stopped (config/stackbot.yaml not in place, or enabled: false); a config in place
    that cannot be read raises (the hook records it). A run stuck past STALE_LOCK is killed at any hour; otherwise,
    inside the forbidden interval nothing happens, and a look that raises starts nothing (LookFailed)."""
    from .clock import may_start
    cfg = _config()
    if cfg is None or not cfg.enabled:
        return {"off": True}
    root = Path(root) if root is not None else default_root()
    h = holder(root)
    if h is not None:
        now_up = uptime()
        if h.get("uptime") is not None and float(h["uptime"]) <= now_up:
            age = now_up - float(h["uptime"])
        else:
            age = time.time() - float(h.get("started") or time.time())
        pid = h.get("pid")
        if age > STALE_LOCK and pid and _is_stackbot_run(int(pid)):
            with contextlib.suppress(ProcessLookupError):
                os.kill(int(pid), signal.SIGKILL)
            _incident(root, "runner:killed", {"pid": int(pid), "minutes": round(age / 60)})
            _write_json(Path(root) / "last_finish.json", {"pid": int(pid), "at": time.time(), "killed": True})
            return {"killed": int(pid), "age_seconds": round(age)}
        return {"busy": True, "age_seconds": round(age)}
    if may_start(now):
        return {"idle": True}                   # the forbidden interval: no look, no start, nothing written
    died = _died(root)
    if died is not None:
        _incident(root, "runner:died", died)
        _write_json(Path(root) / "last_finish.json", {"pid": died.get("pid"), "at": time.time(), "died": True})
    try:
        todo = pending(now, root)
    except Exception as exc:  # noqa: BLE001 - fail closed (review SHOULD FIX 1): no run; the next tick looks again
        raise LookFailed(f"the read-only look failed ({type(exc).__name__}: {str(exc)[:160]}); no run started") from None
    if not todo:
        return {"idle": True}
    proc = (spawn or _spawn)()
    pid = getattr(proc, "pid", None)
    _write_json(Path(root) / "last_start.json", {"pid": pid, "at": time.time()})
    return {"started": pid, "due": [f"{a}:{b}" if b else str(a) for a, b in todo[:6]]}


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
        return subprocess.Popen([sys.executable, "-m", "qlab.cli", "stackbot", "tick"], cwd=str(lab_config.ROOT),
                                stdin=subprocess.DEVNULL, stdout=out, stderr=out, start_new_session=True,
                                close_fds=True, env={**os.environ, "QLAB_HOME": str(lab_config.ROOT)})
    finally:
        out.close()


def _incident(root: Path, cause: str, detail: dict) -> None:
    """At most one incident per cause per day, in the stack bot's own ledger (nothing is sent anywhere)."""
    from .ledger import Ledger
    day = pd.Timestamp.now(tz="America/New_York").tz_localize(None).normalize()
    with contextlib.suppress(Exception):
        led = Ledger(Path(root) / "state.db")
        try:
            with led.tx() as con:
                led.incident(con, day, cause, detail, pd.Timestamp.now(tz="America/New_York").isoformat())
        finally:
            led.close()


# ====================================================================================================== the stack bot's run
def _on_alarm(signum, frame):  # noqa: ARG001
    raise OverBudget(f"the run took more than {HARD_BUDGET / 60:.0f} minutes")


def run(root: Path | None = None, clock_fn=None, hard_budget: float = HARD_BUDGET, soft_budget: float = SOFT_BUDGET,
        hook=None) -> dict:
    """One stack-bot run (`qlab stackbot tick`): the lock, the time budget, whatever is due. Inside the forbidden
    interval it does nothing (whoever started it); `clock_fn` (the run's clock) is the tests' override."""
    from .clock import as_ny, may_start
    root = Path(root) if root is not None else default_root()
    started = time.monotonic()
    quiet = may_start((clock_fn or (lambda: as_ny(None)))())
    if quiet:
        _log_line(f"refused: {quiet}")
        start = _read_json(Path(root) / "last_start.json") or {}
        if start.get("pid") == os.getpid():     # the launcher's own start, just before 07:50: not a run that died
            _write_json(Path(root) / "last_finish.json", {"pid": os.getpid(), "at": time.time(), "quiet": True})
        return {"quiet": quiet}
    try:
        return _run(root, clock_fn, hard_budget, soft_budget, hook, started)
    finally:
        if holder(root) is None:
            _write_json(Path(root) / "last_finish.json", {"pid": os.getpid(), "at": time.time()})


def _run(root, clock_fn, hard_budget, soft_budget, hook, started) -> dict:
    from .bot import tick_hook
    from .clock import as_ny
    try:
        with bot_lock(root):
            old = signal.signal(signal.SIGALRM, _on_alarm)
            signal.setitimer(signal.ITIMER_REAL, float(hard_budget))
            try:
                fn = hook or tick_hook
                res = fn(live_clock=clock_fn or (lambda: as_ny(None)), deadline=started + float(soft_budget),
                         root=root)
            finally:
                signal.setitimer(signal.ITIMER_REAL, 0)
                signal.signal(signal.SIGALRM, old)
    except Busy:
        return {"busy": True}
    except OverBudget as exc:
        _incident(root, "runner:over_budget", {"what": str(exc)})
        _log_line(f"over budget after {time.monotonic() - started:.0f} s")
        return {"over_budget": True}
    except Exception as exc:  # noqa: BLE001 - recorded; the next run tries again
        log.exception("stack bot run failed")
        _incident(root, "runner:error", {"error": f"{type(exc).__name__}: {str(exc)[:400]}"})
        _log_line(f"error {type(exc).__name__}: {str(exc)[:200]}")
        return {"error": f"{type(exc).__name__}: {str(exc)[:200]}"}
    took = time.monotonic() - started
    notes = res.pop("notes", None) if isinstance(res, dict) else None
    _log_line(f"finished in {took:.1f} s: " + json.dumps({k: v for k, v in res.items() if v}, default=str)[:600]
              + (f" | {'; '.join(notes)[:900]}" if notes else ""))
    return res
