"""`qlab stackbot status [--line] | tick | run --dry-run | seal` (BOT-SPEC section 16). Paper only, shadow only.

    Q stackbot status                 # the full state (13.2); reads only
    Q stackbot status --line          # one line (13.1); reads only; what the evening review copies
    Q stackbot tick                   # one run of whatever is due (the fund tick starts it)
    Q stackbot run --dry-run [--as-of "YYYY-MM-DD HH:MM"] [--no-download] [--positions-only] [--ledger PATH]
    Q stackbot seal                   # prints the behaviour fingerprint and the card's sha256; writes nothing
"""
from __future__ import annotations

import dataclasses
import os
import shutil
from pathlib import Path

import pandas as pd


def _now(text: str | None):
    from .clock import as_ny
    return as_ny(pd.Timestamp(text) if text else None)


def cmd_status(args) -> int:
    """The full state, or the one line (13.1). `--line` never fails: on any error, including one importing the bot's
    own code, it prints `Stack 2: ERROR: status unavailable (<ExceptionType>).` and exits 0, so the evening review
    always gets a line to copy (review SHOULD FIX 4)."""
    try:
        from . import messages
        from .bot import status
        now = _now(None)
        st = status(now, full=not args.line)
        if args.line:
            print(messages.line(st, now))
            return 0
        st["line"] = messages.line(st, now)
        print(messages.status_text(st))
        return 0
    except Exception as exc:  # noqa: BLE001 - the review reads the words; it must always get one line
        if args.line:
            print(f"Stack 2: ERROR: status unavailable ({type(exc).__name__}).")
            return 0
        print(f"Stack 2: ERROR: status unavailable ({type(exc).__name__}: {' '.join(str(exc).split())[:200]})")
        return 1


def cmd_tick(args) -> int:
    from .runner import run
    res = run()
    return 0 if not res.get("error") else 1


def cmd_seal(args) -> int:
    from .config import CARD_PATH, card_sha256, load
    from .fingerprint import behaviour_sha
    from .. import config as lab_config
    from ..research import cards
    try:
        cfg = load(check_start=False)
    except Exception:  # noqa: BLE001
        cfg = None
    path = cfg.card_file() if cfg is not None else lab_config.ROOT / CARD_PATH
    params = cards.parse(path).meta["params"]
    print(f"fingerprint: {behaviour_sha(dict(params))}")
    print(f"card_sha256: {card_sha256(path)}")
    print(f"card: {path.relative_to(lab_config.ROOT) if path.is_relative_to(lab_config.ROOT) else path}")
    return 0


def cmd_run(args) -> int:
    """A dry run on copies (16): the ledger (or the given backup) and the bot's files cloned (or, failing that, copied
    when the disk can spare it) into var/stackbot-dry-<pid>, removed afterwards; the clock set to --as-of (New York);
    everything due is run and printed. One that downloads keeps the bot's hours (never 07:50 to 16:17 New York on a
    session, by the wall clock)."""
    from . import clock, data as data_mod, messages
    from .bot import StackBot, default_root, status
    from .book import NO_BOOK_ON_OR_BEFORE
    from .config import StackConfigError, load
    if not args.dry_run:
        print("refused: `qlab stackbot run` runs only with --dry-run (on copies, printing what it would record); the "
              "only live run is `qlab stackbot tick`, which the fund tick starts")
        return 1
    now = _now(args.as_of)
    if now.tz_localize(None).normalize() <= NO_BOOK_ON_OR_BEFORE and not args.positions_only:
        print(f"refused: --as-of {now:%Y-%m-%d} is on or before {NO_BOOK_ON_OR_BEFORE:%Y-%m-%d}: only --positions-only "
              "may run there (rule R5: no return of card H043 is computed on its research or lockbox data)")
        return 1
    try:
        cfg = load(check_start=not args.positions_only)
    except StackConfigError as exc:
        print(f"refused: {exc}")
        return 1
    if cfg is None:
        print("config/stackbot.yaml is not in place: the stack bot is stopped")
        return 1
    if not args.no_download:
        quiet = clock.may_start(clock.as_ny(None))
        if quiet:
            print(f"refused: a dry run that downloads keeps the bot's hours ({quiet}); use --no-download")
            return 1
    live_root = default_root()
    tmp = live_root.parent / f"stackbot-dry-{os.getpid()}"
    try:
        why = _copy_for_dry_run(live_root, tmp)
        if why:
            print(f"refused: {why}")
            return 1
        if args.ledger:
            shutil.copy2(args.ledger, tmp / "state.db")
        if args.positions_only:
            t = clock.latest_due_session(now)
            start = pd.Timestamp(cfg.start)
            if t < start:
                cfg = dataclasses.replace(cfg, start=t)
        # USO and UUP as the bot reads them, when its copy has them: the lab's stored files of the two end in 2026-12
        own = all(data_mod.funds_path(tmp, s).exists() for s in data_mod.ALPACA_FUNDS)
        provider = data_mod.StoredProvider(own_funds=own) if args.no_download else data_mod.AlpacaProvider()
        bot = StackBot(cfg, tmp, provider, positions_only=args.positions_only)
        try:
            out = bot.run(now)
            _print_run(bot, out, now)
        finally:
            bot.close()
        st = status(now, root=tmp, cfg=dataclasses.replace(cfg, enabled=True))
        print("line: " + messages.line(st, now))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return 0


MIN_FREE_AFTER_COPY = 2 * 2 ** 30         # bytes the disk must keep free after a plain (not cloned) dry-run copy


def _copy_for_dry_run(src: Path, dst: Path) -> str | None:
    """The dry run's copy of the bot's folder, next to it (never the system temp folder): an APFS clone, which takes
    no space until a file changes; or else, when cloning is not possible, a plain copy only if the disk keeps
    MIN_FREE_AFTER_COPY free after it. The lock and scratch files are left out. Returns why not, or None."""
    import subprocess
    dst.mkdir(parents=True, exist_ok=False)
    items = [p for p in sorted(src.iterdir()) if p.name != "lock" and not p.name.endswith(".tmp")] \
        if src.exists() else []
    if not items:
        return None
    try:
        subprocess.run(["cp", "-c", "-R", *[str(p) for p in items], str(dst)], check=True, capture_output=True,
                       timeout=600)
        return None
    except (OSError, subprocess.SubprocessError):
        shutil.rmtree(dst, ignore_errors=True)
        dst.mkdir(parents=True)
    size = sum(f.stat().st_size for p in items for f in ([p] if p.is_file() else p.rglob("*")) if f.is_file())
    free = shutil.disk_usage(dst).free
    if free - size < MIN_FREE_AFTER_COPY:
        return (f"the dry run's copy of {src} ({size / 2 ** 20:.0f} MB) would leave under "
                f"{MIN_FREE_AFTER_COPY / 2 ** 30:.0f} GB free on its disk ({free / 2 ** 30:.1f} GB free now)")
    for p in items:
        if p.is_dir():
            shutil.copytree(p, dst / p.name)
        else:
            shutil.copy2(p, dst / p.name)
    return None


def _print_run(bot, out: dict, now) -> None:
    print(f"dry run at {now:%Y-%m-%d %H:%M} New York ({'positions only' if bot.positions_only else 'with the books'}); "
          "nothing below was kept")
    for k, v in out.items():
        if k != "notes":
            print(f"  {k}: {v}")
    for note in bot.notes:
        print(f"  - {note}")
    for d in bot.led.decisions("stack"):
        legs = "cash" if d["cash"] else f"{len(d['long'])} long / {len(d['short'])} short"
        print(f"  decision {d['decide']} {d['sleeve']}: {legs} (choice set {d['n_choice']})")
    spells = bot.led.spells()
    print(f"  control draws: {len(spells)} spells, {sum(1 for s in spells if s['control_key'] is None)} dropped")
    for b in ("stack", "control"):
        q = bot.led._rows("SELECT * FROM queued WHERE book=? AND session=(SELECT MAX(session) FROM queued)", (b,))
        print(f"  queue ({b}): {len(q)} keys change at the next open")
    for c in bot.led.checks():
        print(f"  check {c['session']} {c['kind']}: {c['result']}")


def register(sub) -> None:
    sb = sub.add_parser("stackbot", help="the stack bot, card H043 (shadow: a pretend $10,000 book and its coin-flip "
                                         "control; no orders)")
    sp = sb.add_subparsers(dest="stackbot_cmd", required=True)
    st = sp.add_parser("status", help="its full state; --line: the one line the evening review copies (reads only)")
    st.add_argument("--line", action="store_true")
    st.set_defaults(fn=cmd_status)
    tk = sp.add_parser("tick", help="one run of whatever is due (the fund tick starts it)")
    tk.set_defaults(fn=cmd_tick)
    rn = sp.add_parser("run", help="a dry run on copies of its files, printing what it would record")
    rn.add_argument("--dry-run", action="store_true")
    rn.add_argument("--as-of", default=None, help='New York time, "YYYY-MM-DD HH:MM" (default: now)')
    rn.add_argument("--no-download", action="store_true", help="stored data only (the research caches, the bot's "
                                                                 "copied cache and the stored fund files)")
    rn.add_argument("--positions-only", action="store_true", help="decisions, control draws and held weights only; "
                                                                    "required on or before 2026-11-27")
    rn.add_argument("--ledger", default=None, help="a ledger backup to start from")
    rn.set_defaults(fn=cmd_run)
    se = sp.add_parser("seal", help="print the behaviour fingerprint and the card's sha256 (writes nothing)")
    se.set_defaults(fn=cmd_seal)
