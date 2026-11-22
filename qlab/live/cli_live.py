"""Command-line entry points for the live (paper) side.

    from qlab.live import cli_live
    cli_live.register(subparsers)        # adds the commands below
    ...
    raise SystemExit(args.func(args))    # every handler returns an exit code

Commands: tick, replay, status, report, dashboard, notify-test, kill, unkill, review-clear.
Runs on its own too:  python -m qlab.live.cli_live status
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from ..execution.sim import PORTFOLIO, SimBroker
from ..notify.discord import Notifier
from ..reports import daily, dashboard
from . import tick as tick_mod
from .paths import Paths
from .settings import load as load_settings
from .state import PHASES, StateStore


def _paths(args) -> Paths:
    return (Paths.sandboxed("replay") if getattr(args, "sandbox", False) else Paths.live()).ensure()


def cmd_tick(args) -> int:
    out = tick_mod.tick()
    if out.get("busy"):
        return 0
    if out["ran"] or out["skipped"] or out["failed"] or args.verbose:
        print(json.dumps({k: out[k] for k in ("now", "session", "market", "ran", "skipped", "pending", "failed")}))
    return 1 if out["failed"] else 0


def cmd_replay(args) -> int:
    out = tick_mod.replay(args.date, to=args.to, bots_file=args.bots, fresh=args.fresh)
    for day in out["sessions"]:
        print(f"{day['session']}: ran {len(day['ran'])}, skipped {len(day['skipped'])}, "
              f"pending {len(day['pending'])}, failed {len(day['failed'])}")
    print("sandbox book: ", out["paper_db"])
    print("daily reports:", out["reports"])
    print("notifications:", out["notifications"])
    print("dashboard:    ", out["dashboard"])
    return 1 if any(d["failed"] for d in out["sessions"]) else 0


def cmd_status(args) -> int:
    paths = _paths(args)
    settings = load_settings(paths)
    broker, state = SimBroker(paths.paper_db, settings.limits.virtual_equity), StateStore(paths.paper_db)
    try:
        dd = broker.drawdown(PORTFOLIO)
        print("PAPER TRADING: simulated money only" + ("  [replay sandbox]" if paths.sandbox else ""))
        print(f"kill switch:   {'ON' if paths.kill_file.exists() else 'off'}")
        print(f"review flag:   {state.flag('portfolio_review') or 'none'}")
        print(f"last tick:     {state.flag('last_tick') or 'never'}")
        session = state.last_session()
        if session:
            print(f"last session:  {session}  " + ", ".join(f"{p}={state.phase_status(session, p) or '-'}" for p in PHASES))
        print(f"virtual equity ${dd['equity']:,.2f}  (start ${broker.virtual_equity:,.2f}, drawdown {dd['dd']:.2%}, "
              f"reserve ${broker.reserve():,.2f})")
        if not settings.bots:
            print("bots:          none configured (config/bots.yaml is empty)")
        for b in settings.bots:
            risk = state.bot_risk(b.id)
            funded = broker.funded_amount(b.id) if broker.is_funded(b.id) else 0.0
            pos = ", ".join(f"{s} {p.qty:.3f}" for s, p in broker.positions(b.id).items()) or "flat"
            print(f"  {b.id:24s} {b.stage:9s} {b.strategy:26s} funded ${funded:,.0f}  risk {risk['state']:9s} {pos}")
        open_orders = broker.open_orders()
        print(f"open orders:   {len(open_orders)}")
        print(f"discord:       {'webhook set' if Notifier(paths).webhook_configured() else 'not set (messages go to the local log)'}")
        plist = Path.home() / "Library" / "LaunchAgents" / "com.coinfliplab.tick.plist"
        print(f"scheduler:     {'launchd job installed' if plist.exists() else 'not installed'}")
        return 0
    finally:
        broker.close()
        state.close()


def cmd_report(args) -> int:
    paths = _paths(args)
    settings = load_settings(paths)
    state = StateStore(paths.paper_db)
    session = args.date or state.last_session()
    state.close()
    if not session:
        print("no session on record yet")
        return 1
    md, js, _ = daily.write_report(paths, session, settings)
    print(md)
    print(js)
    return 0


def cmd_dashboard(args) -> int:
    paths = _paths(args)
    print(dashboard.write_dashboard(paths, load_settings(paths)))
    return 0


def cmd_notify_test(args) -> int:
    paths = _paths(args)
    settings = load_settings(paths)
    n = Notifier(paths, enabled=bool(settings.system["notifications"]["discord_enabled"]))
    res = n.send("INFO", "Test message from Coin-Flip Lab",
                 "If you can read this in Discord, notifications work. This is a paper-trading system.")
    if res["delivered"]:
        print("delivered to Discord")
    else:
        print(f"not delivered to Discord (webhook {'set' if n.webhook_configured() else 'not set'}, "
              f"HTTP status {res['status']}); written to {paths.notifications}")
    return 0


def cmd_kill(args) -> int:
    paths = _paths(args)
    paths.kill_file.write_text(f"{datetime.now(timezone.utc).isoformat(timespec='seconds')} {args.reason}\n")
    print(f"kill switch ON ({paths.kill_file}). No new entries; open positions are closed at the next auction.")
    return 0


def cmd_unkill(args) -> int:
    paths = _paths(args)
    if paths.kill_file.exists():
        paths.kill_file.unlink()
        print("kill switch off")
    else:
        print("kill switch was not on")
    return 0


def cmd_review_clear(args) -> int:
    paths = _paths(args)
    state = StateStore(paths.paper_db)
    try:
        session = state.last_session() or ""
        if args.bot:
            risk = state.bot_risk(args.bot)
            state.set_bot_risk(args.bot, "ok", 1.0, False, float(risk.get("dd") or 0.0), "cleared by operator")
            state.record_alert(session, "INFO", f"Drawdown suspension cleared for {args.bot}", args.note)
            print(f"{args.bot}: suspension cleared")
        else:
            state.set_flag("portfolio_review", None)
            state.record_alert(session, "INFO", "Portfolio drawdown review cleared", args.note)
            print("portfolio review cleared")
        return 0
    finally:
        state.close()


def register(subparsers) -> None:
    def add(name: str, func, help_text: str):
        p = subparsers.add_parser(name, help=help_text)
        p.set_defaults(func=func)
        return p

    p = add("tick", cmd_tick, "run whatever phase is due now (the scheduler calls this every 5 minutes)")
    p.add_argument("--verbose", action="store_true", help="print a line even when nothing was due")
    p = add("replay", cmd_replay, "re-run past session(s) from cached data in a sandbox (never the real book)")
    p.add_argument("--date", required=True, help="first session, YYYY-MM-DD")
    p.add_argument("--to", help="last session, YYYY-MM-DD (default: same as --date)")
    p.add_argument("--bots", help="bots YAML to use instead of config/bots.yaml")
    p.add_argument("--fresh", action="store_true", help="wipe the sandbox first")
    for name, func, text in (("status", cmd_status, "show the paper book, bots, switches and health"),
                             ("report", cmd_report, "write the daily report for a session"),
                             ("dashboard", cmd_dashboard, "rebuild reports/dashboard.html"),
                             ("notify-test", cmd_notify_test, "send a test notification"),
                             ("unkill", cmd_unkill, "turn the kill switch off")):
        p = add(name, func, text)
        p.add_argument("--sandbox", action="store_true", help="act on the replay sandbox instead of the real paper book")
        if name == "report":
            p.add_argument("--date", help="session, YYYY-MM-DD (default: the last one on record)")
    p = add("kill", cmd_kill, "turn the kill switch on: no new entries, positions closed at the next auction")
    p.add_argument("--reason", default="manual", help="why (stored in the kill file)")
    p.add_argument("--sandbox", action="store_true")
    p = add("review-clear", cmd_review_clear, "clear the portfolio drawdown review, or one bot's suspension")
    p.add_argument("--bot", help="bot id to un-suspend (default: clear the portfolio review flag)")
    p.add_argument("--note", default="", help="what the review found")
    p.add_argument("--sandbox", action="store_true")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="qlab-live", description="Coin-Flip Lab live side. Paper trading only.")
    register(parser.add_subparsers(dest="command", required=True))
    args = parser.parse_args(argv)
    return int(args.func(args) or 0)


if __name__ == "__main__":
    raise SystemExit(main())
