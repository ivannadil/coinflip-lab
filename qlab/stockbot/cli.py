"""`qlab stockbot status|replay|run-phase|tick|resume|promote-to-paper` (docs/STOCK-BOT.md section 9). Paper only."""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd

from .. import cal, config as lab_config
from . import clock


class PrintNotifier:
    """Prints messages instead of sending them (replays and dry runs)."""

    def __init__(self):
        self.sent = []

    def send(self, severity: str, title: str, body: str = "", fields=None) -> dict:
        self.sent.append((severity, title, body))
        print(f"[PAPER] {severity}: {title}\n{body}\n")
        return {"delivered": False}


def _clone_tree(src: Path, dst: Path) -> None:
    """A private copy of the bot's cache for a dry run: APFS clones (instant, no space) where the disk allows,
    else an ordinary copy. Nothing a dry run writes reaches the live files."""
    if not src.exists():
        return
    try:
        subprocess.run(["cp", "-cR", str(src), str(dst)], check=True, capture_output=True, timeout=600)
    except Exception:  # noqa: BLE001 - not APFS, or no `cp -c`: copy
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(src, dst)


def dry_run_root(paths) -> Path:
    """A temporary bot folder with copies of the live ledger, cache and live ranking table."""
    tmp = Path(tempfile.mkdtemp(prefix="stockbot-dry-"))
    if paths.state_db.exists():
        shutil.copy2(paths.state_db, tmp / "state.db")
    if paths.top200_live.exists():
        shutil.copy2(paths.top200_live, tmp / "top200_live.csv")
    _clone_tree(paths.cache, tmp / "cache")
    return tmp


def cmd_stockbot(args) -> int:
    from .bot import BotPaths, ReplayProvider, StockBot, format_status, promotion_check, replay
    from .config import load
    from .runner import Busy, bot_lock
    if args.action == "tick":                 # the stock bot's own run (the fund tick starts it)
        from .runner import run
        res = run()
        return 0 if not res.get("error") else 1
    cfg = load()
    if args.action == "status":
        bot = StockBot(cfg, BotPaths.live(), PrintNotifier())
        try:
            print(format_status(bot.status()))
        finally:
            bot.close()
        return 0
    if args.action == "replay":
        if not args.arg:
            print("usage: qlab stockbot replay YYYY-MM-DD")
            return 2
        T = pd.Timestamp(args.arg).normalize()
        if not cal.is_session(T):
            print(f"{T.date()} is not a session")
            return 2
        if not cfg.rules:
            print("no rules in config/stockbot.yaml: nothing to replay")
            return 0
        from ..stocks.panel import build_stock_panel
        from .bot import HISTORY_FROM, _future_end
        print(f"building the research panel to {_future_end(T).date()} (history from {HISTORY_FROM}) ...", flush=True)
        research = build_stock_panel(T, _future_end(T), history_from=HISTORY_FROM)
        root = Path(tempfile.mkdtemp(prefix="stockbot-replay-"))
        try:
            out = replay(T, cfg, root, PrintNotifier(), ReplayProvider(research))
            print({k: v.get("status") for k, v in out.items()})
        finally:
            shutil.rmtree(root, ignore_errors=True)
        return 0
    if args.action == "run-phase":
        phase = (args.arg or "").upper()
        if phase not in clock.PHASES:
            print(f"usage: qlab stockbot run-phase {{{','.join(clock.PHASES)}}} [--dry-run]")
            return 2
        now = clock.as_ny(None)
        today = now.tz_localize(None).normalize()
        if not cal.is_session(today):
            print(f"{today.date()} is not a session")
            return 2
        why = clock.window_check(today, phase, now)
        if why and not args.dry_run:
            print(f"refused: {why}. The bot runs each phase on its own at its time; `--dry-run` shows what it would do "
                  "now on a copy, sending nothing.")
            return 1
        live = BotPaths.live()
        root = dry_run_root(live) if args.dry_run else live.root
        if args.dry_run:
            if why:
                print(f"note: {why}; this dry run shows what the phase would do now, not what the bot will do")
            notifier = PrintNotifier()
        else:
            from .runner import live_notifier
            notifier = live_notifier()
        try:
            with bot_lock(root):
                bot = StockBot(cfg, BotPaths(root), notifier)
                bot.live_clock = (lambda: clock.as_ny(None))
                try:
                    print(bot.run_phase(today, phase, now))
                finally:
                    bot.close()
        except Busy:
            print("a stock-bot run is going; try again in a minute")
            return 1
        finally:
            if args.dry_run:
                shutil.rmtree(root, ignore_errors=True)
        return 0
    if args.action == "resume":
        try:
            with bot_lock(BotPaths.live().root):
                bot = StockBot(cfg, BotPaths.live(), PrintNotifier())
                try:
                    s = bot.ledger.get_flag("suspended")
                    if not s:
                        print("the bot is not suspended")
                        return 0
                    if not args.owner_yes:
                        print(f"suspended since {s['session']} ({s['why']}); refused: pass --owner-yes only when the "
                              "owner has said to restart it")
                        return 1
                    base = None
                    for r in cfg.rules:
                        m = bot.ledger.last_mark(r.id, "rule")
                        if m and (base is None or m["session"] > base):
                            base = m["session"]
                    bot.ledger.set_flag("suspended", None)
                    # the stop rules start again from here: a fall that led to the suspension does not suspend again
                    bot.ledger.set_flag("resumed", {"after": s, "at": str(clock.as_ny(None)), "base_session": base})
                    for r in cfg.rules:
                        for kind in ("flag", "review", "beta"):
                            bot.ledger.set_flag(f"stop_active:{r.id}:{kind}", {})
                    for cause in ("sectors", "costs"):
                        bot.ledger.set_flag(f"retire_active:{cause}", None)
                    print(f"resumed (it was suspended since {s['session']}); new entries start again at the next "
                          f"decision; stop rules A and B count from {base or 'the start'}, C and D keep the whole "
                          "record")
                finally:
                    bot.close()
        except Busy:
            print("a stock-bot run is going; try again in a minute")
            return 1
        return 0
    if args.action == "promote-to-paper":
        bot = StockBot(cfg, BotPaths.live(), PrintNotifier())
        try:
            ok, why = promotion_check(bot, bool(args.owner_yes))
        finally:
            bot.close()
        print(why)
        return 0 if ok else 1
    return 2


def register(sub) -> None:
    sb = sub.add_parser("stockbot", help="league 4's daily stock bot (shadow: decisions and would-be fills, no orders)")
    sb.add_argument("action", choices=["status", "replay", "run-phase", "tick", "resume", "promote-to-paper"])
    sb.add_argument("arg", nargs="?", help="a date for replay (YYYY-MM-DD), a phase for run-phase")
    sb.add_argument("--dry-run", action="store_true", help="run-phase: on a copy of the ledger and cache, printing "
                                                           "messages, at any time")
    sb.add_argument("--owner-yes", action="store_true",
                    help="resume, promote-to-paper: only when the owner has said so")
    sb.set_defaults(fn=cmd_stockbot)
