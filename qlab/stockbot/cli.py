"""`qlab stockbot status|replay|run-phase|promote-to-paper` (docs/STOCK-BOT.md section 9). Paper only."""
from __future__ import annotations

import shutil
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


def cmd_stockbot(args) -> int:
    from .bot import BotPaths, ReplayProvider, StockBot, format_status, promotion_check, replay
    from .config import load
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
        from ..live.paths import Paths
        from ..live.tick import TickBusy, _lock
        now = clock.as_ny(None)
        today = now.tz_localize(None).normalize()
        if not cal.is_session(today):
            print(f"{today.date()} is not a session")
            return 2
        paths = BotPaths.live()
        if args.dry_run:
            tmp = Path(tempfile.mkdtemp(prefix="stockbot-dry-"))
            if paths.state_db.exists():
                shutil.copy2(paths.state_db, tmp / "state.db")
            if paths.cache.exists():
                (tmp / "cache").symlink_to(paths.cache, target_is_directory=True)
            paths = BotPaths(tmp)
            notifier = PrintNotifier()
        else:
            from ..notify.discord import Notifier
            lp = Paths.live()
            notifier = Notifier(lp, enabled=True)
        try:
            with _lock(Paths.live()):
                bot = StockBot(cfg, paths, notifier)
                try:
                    print(bot.run_phase(today, phase, now))
                finally:
                    bot.close()
        except TickBusy:
            print("a tick is running; try again in a minute")
            return 1
        return 0
    if args.action == "resume":
        bot = StockBot(cfg, BotPaths.live(), PrintNotifier())
        try:
            s = bot.ledger.get_flag("suspended")
            if not s:
                print("the bot is not suspended")
                return 0
            if not args.owner_yes:
                print(f"suspended since {s['session']} ({s['why']}); refused: pass --owner-yes only when the owner "
                      "has said to restart it")
                return 1
            bot.ledger.set_flag("suspended", None)
            bot.ledger.set_flag("resumed", {"after": s, "at": str(clock.as_ny(None))})
            print(f"resumed (it was suspended since {s['session']}); new entries start again at the next decision")
        finally:
            bot.close()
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
    sb.add_argument("action", choices=["status", "replay", "run-phase", "resume", "promote-to-paper"])
    sb.add_argument("arg", nargs="?", help="a date for replay (YYYY-MM-DD), a phase for run-phase")
    sb.add_argument("--dry-run", action="store_true", help="run-phase: on a copy of the ledger, printing messages")
    sb.add_argument("--owner-yes", action="store_true",
                    help="resume, promote-to-paper: only when the owner has said so")
    sb.set_defaults(fn=cmd_stockbot)
