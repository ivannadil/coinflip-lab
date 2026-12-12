"""`qlab stockbot status|replay|run-phase|tick|resume|promote-to-paper|back-to-shadow|mirror-check` (docs/STOCK-BOT.md
section 9; the paper stage: research/drafts/d09-paper/SPEC.md section 7). Paper only."""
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


def dry_run_root(paths, ledger=None) -> Path:
    """A temporary bot folder with copies of the live ledger (or of `ledger`), the paper book, the cache and the live
    ranking table. With `ledger`, a stockbot-paper.db beside it (the backup layout) is the paper book copied; the
    live one otherwise. The live files are only read."""
    tmp = Path(tempfile.mkdtemp(prefix="stockbot-dry-"))
    state = Path(ledger) if ledger is not None else paths.state_db
    if state.exists():
        shutil.copy2(state, tmp / "state.db")
    beside = state.with_name("stockbot-paper.db") if ledger is not None else None
    book = beside if beside is not None and beside.exists() else paths.paper_db
    if book.exists():
        shutil.copy2(book, tmp / "paper.db")
    if paths.top200_live.exists():
        shutil.copy2(paths.top200_live, tmp / "top200_live.csv")
    _clone_tree(paths.cache, tmp / "cache")
    return tmp


def _stage_message(bot, session, event_id) -> tuple[str, str] | None:
    """(title, body) of the stage-change message recorded for stage event `event_id`."""
    for m in bot.ledger.messages(session):
        if m["phase"] == "STAGE" and m["slot"] == f"event:{event_id}":
            return m["title"], m["body"]
    return None


def _print_dry_run(bot, today) -> None:
    """A dry run's paper orders and the mirror's intents, from the copy (nothing was sent)."""
    from .paper import PaperBook
    if not bot.paths.paper_db.exists():
        return
    book = PaperBook(bot.paths.paper_db, readonly=True)
    try:
        rows = book.orders(session=today)
    finally:
        book.close()
    print(f"paper orders recorded in the copy for {today:%Y-%m-%d}: {len(rows)}")
    for o in rows:
        ref = f"${o['ref_price']:,.2f}" if o["ref_price"] is not None else "none"
        qty = f"{o['qty']:.4f}" if o["qty"] is not None else "none"
        print(f"  {o['client_order_id']}: {o['side']} {o['ticker']}, weight {o['traded_weight']:.4f}, ref price {ref}, "
              f"indicative shares {qty}, {o['state']}")
    intents = getattr(bot.mirror, "last_intents", None) or []
    print(f"the Alpaca paper mirror's intents (dry run: nothing was sent): {len(intents)}")
    for it in intents:
        print(f"  {it.client_order_id}: {it.side} {it.qty} {it.ticker}, " + ("would send" if it.send else it.why))


def _table_rows(led, table: str, session) -> list[dict]:
    day = f"{pd.Timestamp(session):%Y-%m-%d}"
    q = f"SELECT * FROM {table}" + ("" if table == "positions" else " WHERE session=?")
    rows = [dict(r) for r in led.con.execute(q, () if table == "positions" else (day,)).fetchall()]
    for r in rows:
        r.pop("at", None)
    return sorted(rows, key=lambda r: repr(sorted(r.items())))


def _decision(led, session) -> dict:
    p = led.phase(session, "DECIDE")
    if p is None:
        return {}
    import json
    det = json.loads(p["detail"] or "{}")
    return {k: {"book": v.get("book"), "entries": sorted(v.get("entries") or [])} for k, v in det.items()
            if isinstance(v, dict) and "book" in v}


def _replay_compare(T, cfg, provider_for, sandbox_for) -> tuple[int, dict]:
    """`replay --compare`: the session in shadow and in paper, in two sandboxes from the same inputs (SPEC 7.5)."""
    from .bot import replay
    from .ledger import Ledger
    roots, ok = {}, True
    try:
        for stage in ("shadow", "paper"):
            roots[stage] = sandbox_for()
            print(f"--- the session in stage {stage} ---", flush=True)
            out = replay(T, cfg, roots[stage], PrintNotifier(), provider_for(), stage=stage)
            print({k: v.get("status") for k, v in out.items()})
        a, b = Ledger(roots["shadow"] / "state.db"), Ledger(roots["paper"] / "state.db")
        try:
            diffs = [t for t in ("targets", "decisions", "fills", "positions", "marks", "sessions")
                     if _table_rows(a, t, T) != _table_rows(b, t, T)]
            print("decisions: identical" if not diffs else "decisions: differ in " + ", ".join(diffs))
            ok &= not diffs
            check = b.phase(T, "CHECK")
            import json
            det = json.loads(check["detail"] or "{}") if check else {}
            paper = det.get("paper") or {}
            if paper.get("parity_ok"):
                print("books: paper equals shadow (parity matched)")
            else:
                ok = False
                print("books: the paper book differed from the shadow book: "
                      + ("; ".join(paper.get("differences") or []) or "the paper check did not run"))
            replayed = _decision(b, T)
        finally:
            a.close()
            b.close()
        return 0 if ok else 1, replayed
    finally:
        for root in roots.values():
            shutil.rmtree(root, ignore_errors=True)


def cmd_stockbot(args) -> int:
    from .bot import (BotPaths, PromotionRefused, ReplayProvider, StockBot, StoredProvider, format_status,
                      promotion_check, replay, seed_paper_stage)
    from .config import load
    from .runner import Busy, bot_lock
    owner_words = getattr(args, "owner_words", None)      # the new options; older namespaces lack them
    stage_opt = getattr(args, "stage", None)
    as_of = getattr(args, "as_of", None)
    ledger_opt = getattr(args, "ledger", None)
    compare = bool(getattr(args, "compare", False))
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
        stage = stage_opt or "shadow"
        live = BotPaths.live()
        if ledger_opt is not None:
            if not Path(ledger_opt).exists():
                print(f"refused: {ledger_opt} does not exist")
                return 2
            print(f"replaying {T.date()} from stored data only, from the ledger {ledger_opt} (nothing is downloaded "
                  "or sent)", flush=True)

            def sandbox():
                root = Path(tempfile.mkdtemp(prefix="stockbot-replay-"))
                shutil.copy2(ledger_opt, root / "state.db")
                if live.top200_live.exists():
                    shutil.copy2(live.top200_live, root / "top200_live.csv")
                _clone_tree(live.cache, root / "cache")
                return root

            provider_for = StoredProvider
        else:
            from ..stocks.panel import build_stock_panel
            from .bot import HISTORY_FROM, _future_end
            print(f"building the research panel to {_future_end(T).date()} (history from {HISTORY_FROM}) ...", flush=True)
            research = build_stock_panel(T, _future_end(T), history_from=HISTORY_FROM)

            def sandbox():
                return Path(tempfile.mkdtemp(prefix="stockbot-replay-"))

            def provider_for():
                return ReplayProvider(research)
        if compare:
            code, replayed = _replay_compare(T, cfg, provider_for, sandbox)
            if ledger_opt is not None and live.state_db.exists():
                from .ledger import Ledger
                led = Ledger(live.state_db, readonly=True)
                try:
                    actual = _decision(led, T)
                finally:
                    led.close()
                if actual:
                    same = actual == replayed
                    print("live decision: the replayed rule book and picks equal the live decision's" if same else
                          f"live decision: differs (live {actual}; replayed {replayed})")
                    code = code if same else 1
                else:
                    print(f"live decision: the live ledger has no decision of {T.date()} to compare with")
            return code
        root = sandbox()
        try:
            out = replay(T, cfg, root, PrintNotifier(), provider_for(), stage=stage)
            print({k: v.get("status") for k, v in out.items()})
        finally:
            shutil.rmtree(root, ignore_errors=True)
        return 0
    if args.action == "run-phase":
        phase = (args.arg or "").upper()
        if phase not in clock.PHASES:
            print(f"usage: qlab stockbot run-phase {{{','.join(clock.PHASES)}}} [--dry-run]")
            return 2
        if (stage_opt is not None or as_of is not None or ledger_opt is not None) and not args.dry_run:
            print("refused: --stage, --as-of and --ledger work only with --dry-run")
            return 2
        now = clock.as_ny(None)
        today = now.tz_localize(None).normalize()
        if not cal.is_session(today):
            print(f"{today.date()} is not a session")
            return 2
        live_clock = (lambda: clock.as_ny(None))
        if as_of is not None:
            try:
                hh, mm = (int(x) for x in str(as_of).split(":"))
                moment = pd.Timestamp(year=today.year, month=today.month, day=today.day, hour=hh, minute=mm,
                                      tz=clock.NY)
            except Exception:  # noqa: BLE001
                print(f"refused: --as-of takes HH:MM New York time, not {as_of!r}")
                return 2
            if now <= cal.session_close(today):
                print("refused: --as-of works only after today's close, when every bar of the day is in")
                return 2
            offset = moment - now
            live_clock = (lambda: clock.as_ny(None) + offset)
            now = moment
        if ledger_opt is not None and not Path(ledger_opt).exists():
            print(f"refused: {ledger_opt} does not exist")
            return 2
        why = clock.window_check(today, phase, now)
        if why and not args.dry_run:
            print(f"refused: {why}. The bot runs each phase on its own at its time; `--dry-run` shows what it would do "
                  "now on a copy, sending nothing.")
            return 1
        live = BotPaths.live()
        root = dry_run_root(live, ledger=ledger_opt) if args.dry_run else live.root
        if args.dry_run:
            if why:
                print(f"note: {why}; this dry run shows what the phase would do now, not what the bot will do")
            notifier = PrintNotifier()
        else:
            from .runner import live_notifier
            notifier = live_notifier()
        try:
            with bot_lock(root):
                bot = StockBot(cfg, BotPaths(root, kill_file=live.kill_file), notifier, dry_run=bool(args.dry_run))
                bot.live_clock = live_clock
                try:
                    if args.dry_run and stage_opt == "paper" and bot.stage_view(today).stage != "paper":
                        seed_paper_stage(bot, today, "dry_run")
                        print(f"the copy was put into stage paper from {today:%Y-%m-%d} (a dry run: the live ledger is "
                              "untouched)")
                    print(bot.run_phase(today, phase, now))
                    if args.dry_run:
                        _print_dry_run(bot, today)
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
        if not args.owner_yes:
            bot = StockBot(cfg, BotPaths.live(), PrintNotifier())
            try:
                ok, why = promotion_check(bot, False)
            finally:
                bot.close()
            print(why)
            return 1
        if not str(owner_words or "").strip():
            print("refused: quote the owner's words with --owner-words")
            return 1
        from .runner import live_notifier
        try:
            with bot_lock(BotPaths.live().root):
                bot = StockBot(cfg, BotPaths.live(), live_notifier())
                try:
                    res = bot.promote_to_paper(owner_words)
                    message = _stage_message(bot, res["effective_session"], res["event"])
                except PromotionRefused as exc:
                    print(str(exc))
                    return 1
                finally:
                    bot.close()
        except Busy:
            print("a stock-bot run is going; try again in a minute")
            return 1
        if message:
            print(f"{message[0]}\n{message[1]}")
        print(f"recorded: stage event {res['event']}, paper stage {res['epoch']}, effective {res['effective_session']}")
        return 0
    if args.action == "back-to-shadow":
        if not args.owner_yes:
            print("refused: pass --owner-yes only when the owner has said to stop the paper stage")
            return 1
        from .runner import live_notifier
        try:
            with bot_lock(BotPaths.live().root):
                bot = StockBot(cfg, BotPaths.live(), live_notifier())
                try:
                    res = bot.back_to_shadow(owner_words)
                    message = None if res.get("already") else _stage_message(bot, res["effective_session"],
                                                                              res["event"])
                finally:
                    bot.close()
        except Busy:
            print("a stock-bot run is going; try again in a minute")
            return 1
        if res.get("already"):
            print("already in shadow")
        elif message:
            print(f"{message[0]}\n{message[1]}")
        return 0
    if args.action == "mirror-check":
        return mirror_check(cfg)
    return 2


def mirror_check(cfg) -> int:
    """`qlab stockbot mirror-check` (SPEC 7.3): reads the Alpaca paper account and sends nothing. Exit 0 when the
    account is reachable, ACTIVE, not blocked and has the equity this size needs."""
    from .. import config as lab_config
    from ..execution.alpaca_paper import PAPER_URL, AlpacaPaperError
    from . import mirror
    from .bot import BotPaths
    from .ledger import Ledger
    from .stage import stage_at
    live = BotPaths.live()
    ids = ", ".join(r.id for r in cfg.rules) or "stock bot"
    print("Alpaca paper mirror check (reads only; sends nothing)")
    print("switch: on in config/stockbot.yaml" + (f" (the owner said: \"{cfg.mirror_owner_words}\")"
                                                   if cfg.mirror_owner_words else "")
          if cfg.mirror_enabled else "switch: off in config/stockbot.yaml")
    today = clock.as_ny(None).tz_localize(None).normalize()
    stage, epoch = "shadow", None
    if live.state_db.exists():
        led = Ledger(live.state_db, readonly=True)
        try:
            view = stage_at(led, cfg, today)
            stage, epoch = view.acting, view.epoch
        finally:
            led.close()
    print(f"stage: {stage}")
    try:
        adapter = mirror.adapter_from_env(env_file=lab_config.ROOT / ".env")
    except AlpacaPaperError as exc:
        print(f"keys: refused by the paper-account guard ({exc})")
        return 1
    if adapter is None:
        print("keys: not found (store them with ops/set-secret.sh)")
        return 1
    print("keys: found (values never shown)")
    print(f"endpoint: {PAPER_URL} (the paper host; nothing else is ever called)")
    ok = True
    try:
        t1 = clock.as_ny(None)
        clk = adapter._request("GET", "/v2/clock") or {}
        t2 = clock.as_ny(None)
        stamp = pd.Timestamp(clk.get("timestamp")).tz_convert(clock.NY)
        lo, hi = min(t1, t2), max(t1, t2)
        skew = (lo - stamp) if stamp < lo else (stamp - hi) if stamp > hi else pd.Timedelta(0)
        nxt = pd.Timestamp(clk.get("next_close")).tz_convert(clock.NY)
        print(f"clock: market {'open' if clk.get('is_open') else 'closed'}, next close {nxt:%Y-%m-%d %H:%M} New York; "
              f"this Mac's clock is {skew.total_seconds():.1f} s from Alpaca's")
        acct = adapter.account() or {}
        tb, ab = bool(acct.get("trading_blocked")), bool(acct.get("account_blocked"))
        equity, cash = float(acct.get("equity") or 0.0), float(acct.get("cash") or 0.0)
        allowed = "trading allowed" if not tb and not ab else ", ".join(
            x for x, on in (("trading blocked", tb), ("account blocked", ab)) if on)
        print(f"account: status {acct.get('status')}, {allowed}, equity ${equity:,.2f}, cash ${cash:,.2f}")
        floor = mirror.EQUITY_FLOOR_FACTOR * mirror.SCALE * float(cfg.capital)
        fits = equity >= floor
        print(f"fit: at {mirror.SCALE} times the {ids} book the account needs equity of at least ${floor:,.2f}: "
              + ("OK" if fits else "NOT ENOUGH"))
        ok = acct.get("status") == mirror.ACCOUNT_STATUS_OK and not tb and not ab and fits
        positions = adapter.positions() or {}
    except Exception as exc:  # noqa: BLE001 - unreachable, or an answer that does not parse
        print(f"account: could not be read ({str(exc)[:200]})")
        return 1
    holds = {}
    if epoch is not None and live.paper_db.exists():
        holds = mirror.Mirror(live.paper_db, cfg).holdings(epoch)
    print("positions the mirror bought: " + (", ".join(f"{t} {q:g}" for t, q in holds.items()) if holds else "none"))
    print(f"other positions in the account (never touched): {sum(1 for t in positions if t not in holds)}")
    return 0 if ok else 1


def register(sub) -> None:
    sb = sub.add_parser("stockbot", help="league 4's daily stock bot (shadow: decisions and would-be fills, no orders)")
    sb.add_argument("action", choices=["status", "replay", "run-phase", "tick", "resume", "promote-to-paper",
                                       "back-to-shadow", "mirror-check"])
    sb.add_argument("arg", nargs="?", help="a date for replay (YYYY-MM-DD), a phase for run-phase")
    sb.add_argument("--dry-run", action="store_true", help="run-phase: on a copy of the ledger and cache, printing "
                                                           "messages, at any time")
    sb.add_argument("--owner-yes", action="store_true",
                    help="resume, promote-to-paper, back-to-shadow: only when the owner has said so")
    sb.add_argument("--owner-words", dest="owner_words", metavar="TEXT", default=None,
                    help="promote-to-paper, back-to-shadow: the owner's words, quoted exactly, with their date")
    sb.add_argument("--stage", dest="stage", choices=["shadow", "paper"], default=None,
                    help="replay, run-phase --dry-run: run the copy in this stage (paper is seeded on the copy)")
    sb.add_argument("--as-of", dest="as_of", metavar="HH:MM", default=None,
                    help="run-phase --dry-run: after today's close, run as if it were HH:MM New York time today")
    sb.add_argument("--ledger", dest="ledger", metavar="PATH", default=None,
                    help="replay, run-phase --dry-run: a copy of state.db (a daily backup) instead of the live ledger")
    sb.add_argument("--compare", dest="compare", action="store_true",
                    help="replay: run the session in shadow and in paper and compare them")
    sb.set_defaults(fn=cmd_stockbot)
