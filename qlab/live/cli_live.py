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
import os
import shutil
import subprocess
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from .. import cal
from ..data import store
from ..execution.sim import PORTFOLIO, SimBroker
from ..notify.discord import Notifier
from ..reports import daily, dashboard
from ..strategies import incubator
from . import tick as tick_mod
from .paths import Paths
from .settings import load as load_settings
from .state import PHASES, StateStore

TICK_LABEL = "com.coinfliplab.tick"


def _paths(args) -> Paths:
    return (Paths.sandboxed("replay") if getattr(args, "sandbox", False) else Paths.live()).ensure()


def cmd_tick(args) -> int:
    out = tick_mod.tick(started=getattr(args, "process_started", None))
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


def _ago(iso: str | None, now: pd.Timestamp) -> str:
    """' (12 min ago)' for a stored timestamp, or '' when it cannot be read."""
    if not iso:
        return ""
    try:
        mins = (now - pd.Timestamp(iso)).total_seconds() / 60.0
    except (TypeError, ValueError):
        return ""
    if mins < 0:
        return ""
    if mins < 90:
        return f" ({mins:.0f} min ago)"
    if mins < 48 * 60:
        return f" ({mins / 60:.1f} h ago)"
    return f" ({mins / 1440:.0f} days ago)"


def _calendar_lines(now: pd.Timestamp, schedule: dict) -> tuple[list[str], pd.Timestamp]:
    """What today is on the exchange calendar, and the last session whose daily bar should exist by now."""
    today = now.tz_localize(None).normalize()
    lines = [f"now:           {now:%Y-%m-%d %H:%M} New York"]
    if cal.is_session(today):
        o, c = cal.session_open(today), cal.session_close(today)
        lines.append(f"today:         trading session, open {o:%H:%M}, close {c:%H:%M} New York"
                     + (" (early close)" if cal.is_early_close(today) else ""))
        booked_by_now = now >= tick_mod.windows(today, schedule)["post_close_from"]
        expected = today if booked_by_now else cal.previous_session(today)
    else:
        lines.append(f"today:         market closed (next session {cal.next_session(today):%Y-%m-%d})")
        expected = cal.previous_session(today)
    return lines, pd.Timestamp(expected).tz_localize(None).normalize()


def _data_line(settings, expected: pd.Timestamp) -> str:
    """The oldest last priced day among the symbols the listed bots use, against what should exist, and any day without
    a price in the month and a half before it. A row without a price does not count: on 2026-12-23 the files held a blank
    row for the 22nd, this line read its date and said "current", and the tick was refusing to trade on it. Both closes
    count, as they do for the tick: the one traded and the adjusted one the rules read."""
    symbols: set[str] = set()
    for b in settings.bots:
        try:
            symbols |= set(incubator.make(b.strategy, b.params).symbols)
        except Exception:  # noqa: BLE001 - a bot that cannot be built is reported by the tick, not here
            continue
    if not symbols:
        return "data through:  no bot symbols to check"
    last: dict[str, pd.Timestamp | None] = {}
    holes: set[pd.Timestamp] = set()
    recent = cal.sessions(expected - pd.Timedelta(days=60), expected)[-tick_mod.RECENT_SESSIONS:]
    for sym in sorted(symbols):
        try:
            priced = store.load(sym)[["close", "adj_close"]].dropna().index
            last[sym] = pd.Timestamp(priced[-1])
            holes |= set(recent[(recent > priced[0]) & (recent < priced[-1])].difference(priced))
        except Exception:  # noqa: BLE001 - no cache for a symbol is a finding, not a crash
            last[sym] = None
    missing = [s for s, d in last.items() if d is None]
    if missing:
        return f"data through:  MISSING for {', '.join(missing)}"
    oldest = min(last.values())
    verdict = "current" if oldest >= expected else f"BEHIND: the last completed session is {expected:%Y-%m-%d}"
    if holes:
        verdict = (verdict if oldest < expected else "NOT WHOLE") + "; no price for " + ", ".join(
            f"{d:%Y-%m-%d}" for d in sorted(holes))
    return f"data through:  {oldest:%Y-%m-%d} for {', '.join(sorted(symbols))} ({verdict})"


def _alert_lines(state: StateStore) -> list[str]:
    """Anything above INFO from the last two sessions on record."""
    rows = state.alerts(limit=200)                       # newest first
    sessions = sorted({r["session"] for r in rows if r["session"]})[-2:]
    if not sessions:
        return ["alerts:        none on record"]
    recent = [r for r in rows if r["session"] in sessions and r["severity"] != "INFO"]
    if not recent:
        return [f"alerts:        nothing above INFO for {', '.join(sessions)}"]
    counts = Counter(r["severity"] for r in recent)
    head = ", ".join(f"{counts[k]} {k}" for k in ("CRITICAL", "ERROR", "WARNING") if counts[k])
    lines = [f"alerts:        {head} for {', '.join(sessions)}"]
    lines += [f"    {r['session']} {r['severity']}: {r['title']}" for r in reversed(recent[:8])]
    if len(recent) > 8:
        lines.append(f"    ... and {len(recent) - 8} older")
    return lines


def _scheduler_line() -> str:
    plist = Path.home() / "Library" / "LaunchAgents" / f"{TICK_LABEL}.plist"
    if not plist.exists():
        return "scheduler:     not installed"
    try:
        res = subprocess.run(["/bin/launchctl", "print", f"gui/{os.getuid()}/{TICK_LABEL}"],
                             capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return "scheduler:     launchd job installed"
    if res.returncode == 0:
        return "scheduler:     launchd job installed and loaded"
    return "scheduler:     launchd job installed but NOT loaded (ops/install.sh --yes loads it)"


def cmd_status(args) -> int:
    paths = _paths(args)
    settings = load_settings(paths)
    broker, state = SimBroker(paths.paper_db, settings.limits.virtual_equity), StateStore(paths.paper_db)
    try:
        now = pd.Timestamp.now(tz=tick_mod.NY)
        dd = broker.drawdown(PORTFOLIO)
        print("PAPER TRADING: simulated money only" + ("  [replay sandbox]" if paths.sandbox else ""))
        calendar, expected = _calendar_lines(now, settings.system["schedule"])
        print("\n".join(calendar))
        print(f"kill switch:   {'ON' if paths.kill_file.exists() else 'off'}")
        print(f"review flag:   {state.flag('portfolio_review') or 'none'}")
        last_tick = state.flag("last_tick")
        print(f"last tick:     {last_tick or 'never'}{_ago(last_tick, now)}")
        session = state.last_session()
        if session:
            print(f"last session:  {session}  " + ", ".join(f"{p}={state.phase_status(session, p) or '-'}" for p in PHASES))
        print(_data_line(settings, expected))
        print("\n".join(_alert_lines(state)))
        print(f"virtual equity ${dd['equity']:,.2f}  (start ${broker.virtual_equity:,.2f}, drawdown {dd['dd']:.2%}, "
              f"reserve ${broker.reserve():,.2f})")
        if not settings.bots:
            print("bots:          none configured (config/bots.yaml is empty)")
        try:
            from ..research import promote

            frozen = promote.frozen_report(paths.config_dir / "bots.yaml")
        except Exception as exc:  # noqa: BLE001 - a broken check is a finding, not a reason to hide the book
            frozen = {b.id: f"could not be checked ({type(exc).__name__})" for b in settings.bots}
        for b in settings.bots:
            risk = state.bot_risk(b.id)
            is_funded = broker.is_funded(b.id)
            funded = broker.funded_amount(b.id) if is_funded else 0.0
            bot_dd = broker.drawdown(b.id)["dd"] if is_funded else 0.0
            ladder = (f"halves at {b.dd_halve:.1%}, suspended at {b.dd_suspend:.1%}"
                      if b.dd_halve is not None and b.dd_suspend is not None else "no drawdown ladder")
            pos = ", ".join(f"{s} {p.qty:.3f}" for s, p in broker.positions(b.id).items()) or "flat"
            print(f"  {b.id}  [{b.stage}]  {b.strategy}  (rules {frozen.get(b.id, 'not sealed')} since promotion)")
            print(f"      funded ${funded:,.0f}, drawdown {bot_dd:.1%} ({ladder}), risk {risk['state']}, {pos}")
            if session:
                asked = [{"segment": d["segment"], "symbol": d["symbol"], "weight": d["strategy_weight"]}
                         for d in state.decisions(session, b.id)]
                print(f"      rules asked for on {session}: open to close {daily.stance(asked, 'day')}; "
                      f"overnight {daily.stance(asked, 'night')}")
        open_orders = broker.open_orders()
        print(f"open orders:   {len(open_orders)}")
        print(f"discord:       {'webhook set' if Notifier(paths).webhook_configured() else 'not set (messages go to the local log)'}")
        print(_scheduler_line())
        print(f"disk free:     {shutil.disk_usage(paths.root).free / 1e9:.1f} GB")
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

    p = add("tick", cmd_tick, "run whatever phase is due now (the scheduler calls this every 2 minutes)")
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
