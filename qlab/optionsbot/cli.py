"""`qlab optionsbot status|tick|run-phase|resume` (research/drafts/options-1/SPEC.md section 12). Paper only."""
from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from .. import cal
from . import clock


class PrintNotifier:
    """Prints messages instead of sending them (dry runs)."""

    def __init__(self):
        self.sent = []

    def send(self, severity: str, title: str, body: str = "", fields=None) -> dict:
        self.sent.append((severity, title, body))
        print(f"[PAPER] {severity}: {title}\n{body}\n")
        return {"delivered": False}


def dry_run_root(paths) -> Path:
    """A temporary bot folder with copies of the live ledger and the inputs folder (removed afterwards)."""
    tmp = Path(tempfile.mkdtemp(prefix="optionsbot-dry-"))
    if paths.state_db.exists():
        shutil.copy2(paths.state_db, tmp / "state.db")
    if paths.inputs.exists():
        shutil.copytree(paths.inputs, tmp / "inputs")
    return tmp


def cmd_optionsbot(args) -> int:
    from .bot import BotPaths, OptionsBot, format_status
    from .config import load
    from .runner import Busy, bot_lock
    if args.action == "tick":                 # the options bot's own run (the fund tick starts it)
        from .runner import run
        res = run()
        return 0 if not res.get("error") else 1
    cfg = load()
    if args.action == "status":
        paths = BotPaths.live()
        if not paths.state_db.exists():
            tmp = Path(tempfile.mkdtemp(prefix="optionsbot-empty-"))
            try:
                bot = OptionsBot(cfg, BotPaths(tmp), PrintNotifier())
                try:
                    print(format_status(bot.status()))
                finally:
                    bot.close()
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
            print("(no ledger yet: the bot has not run)")
            return 0
        bot = OptionsBot(cfg, paths, PrintNotifier(), readonly=True)
        try:
            print(format_status(bot.status()))
        finally:
            bot.close()
        return 0
    if args.action == "run-phase":
        phase = (args.arg or "").upper()
        if phase not in clock.PHASES:
            print(f"usage: qlab optionsbot run-phase {{{','.join(clock.PHASES)}}} [--dry-run]")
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
                bot = OptionsBot(cfg, BotPaths(root), notifier)
                bot.live_clock = (lambda: clock.as_ny(None))
                try:
                    print(bot.run_phase(today, phase, now, force=bool(args.dry_run)))
                finally:
                    bot.close()
        except Busy:
            print("an options-bot run is going; try again in a minute")
            return 1
        finally:
            if args.dry_run:
                shutil.rmtree(root, ignore_errors=True)
        return 0
    if args.action == "resume":
        book = (args.arg or "").strip()
        if not book:
            print("usage: qlab optionsbot resume --owner-yes BOOK   (BOOK: O01 or O02)")
            return 2
        try:
            with bot_lock(BotPaths.live().root):
                bot = OptionsBot(cfg, BotPaths.live(), PrintNotifier())
                try:
                    ok, text = bot.resume(book, bool(args.owner_yes))
                finally:
                    bot.close()
        except Busy:
            print("an options-bot run is going; try again in a minute")
            return 1
        print(text)
        return 0 if ok else 1
    return 2


def register(sub) -> None:
    ob = sub.add_parser("optionsbot", help="the options bot, cards O01 and O02 (shadow: decisions and would-be fills, "
                                           "no orders)")
    ob.add_argument("action", choices=["status", "tick", "run-phase", "resume"])
    ob.add_argument("arg", nargs="?", help="a phase for run-phase; a book (O01 or O02) for resume")
    ob.add_argument("--dry-run", action="store_true", help="run-phase: on a copy of the ledger and the inputs folder, "
                                                           "printing the messages, at any time")
    ob.add_argument("--owner-yes", action="store_true", help="resume: only when the owner has said so")
    ob.set_defaults(fn=cmd_optionsbot)
