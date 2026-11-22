"""Command line for the lab. Run `qlab --help`.

Paper trading only: the program refuses to start in any other mode.
"""
from __future__ import annotations

import argparse
import json
import sys

from . import config


def _guard() -> None:
    if config.EXECUTION_MODE != "paper":
        sys.exit("refusing to start: this project supports paper trading only")


def cmd_data(args) -> int:
    from .data import store, validate
    if args.action == "refresh":
        print("downloading full history (adjusted prices are restated, so nothing is appended):")
        store.refresh()
    rep = validate.run_all()
    bad = [k for k, v in rep.items() if not v.get("ok")]
    for k, v in rep.items():
        notes = "; ".join(v.get("hard_failures", []) + v.get("warnings", []))
        print(f"  {'OK ' if v.get('ok') else 'BAD'} {k:14s} {v.get('first', '')} .. {v.get('last', '')}  {notes}")
    print("data quality:", "all series usable" if not bad else f"NOT usable: {bad}")
    return 1 if bad else 0


def _register() -> list:
    from .research import cards, ledger
    con = ledger.connect()
    out = cards.all_cards()
    for c in out:
        ledger.upsert_hypothesis(con, c.id, c.meta["title"], c.meta["family"],
                                 str(c.path.relative_to(config.ROOT)), status=c.meta["status"])
    con.close()
    return out


def cmd_research(args) -> int:
    from .research import cards, ledger, runner
    if args.action == "register":
        cs = _register()
        print(f"{len(cs)} cards registered")
        return 0
    if args.action == "run":
        _register()
        ids = [c.id for c in cards.all_cards() if c.runnable] if args.all else args.ids
        ran = []
        for h in ids:
            try:
                r = runner.run_prelock(h, rerun=args.rerun)
                m = r["evidence"]["metrics"]
                print(f"  {h}: {r['verdict']:28s} mean {m['mean_excess_annual']:+.2%}  Sharpe {m['sharpe']:.2f}  t {m['t_hac']:.2f}"
                      f"  twins p {r['evidence']['twins'].get('p_value', float('nan')):.3f}  failed {','.join(r['failed_gates']) or '-'}")
                ran.append(h)
            except runner.PipelineError as exc:
                print(f"  {h}: skipped ({exc})")
        if ran and not args.no_fdr:
            fdr = runner.run_fdr(ran)
            print("batch false-discovery check (Benjamini-Hochberg):")
            for h, f in fdr.items():
                print(f"  {h}: p {f['p']:.4f}  q {f['bh_q']:.3f}  {'ok' if f['passes_fdr'] else 'fails G10'}")
        return 0
    if args.action == "lockbox":
        for h in args.ids:
            try:
                r = runner.run_lockbox(h)
                m = r["evidence"]["metrics"]
                print(f"  {h}: {r['verdict']}  lockbox mean {m['mean_excess_annual']:+.2%}  Sharpe {m['sharpe']:.2f}  t {m['t_hac']:.2f}")
            except runner.PipelineError as exc:
                print(f"  {h}: refused ({exc})")
        return 0
    if args.action == "refresh-derived":
        for h in args.ids:
            d = runner.refresh_derived(h, args.note or "no note")
            print(f"  {h}: one-year drawdown p50 {d['p50']:.1%}  p95 {d['p95']:.1%}  p99 {d['p99']:.1%}")
        return 0
    if args.action == "status":
        _register()
        con = ledger.connect()
        rows = con.execute("SELECT id,title,family,status FROM hypotheses ORDER BY id").fetchall()
        lines = ["# Strategy registry", "",
                 "Generated from the ledger by `qlab research status`. Do not edit by hand.", "",
                 "| Id | Hypothesis | Family | Status | Decided by |", "|---|---|---|---|---|"]
        for r in rows:
            hist = con.execute("SELECT reason FROM status_history WHERE hyp_id=? ORDER BY id DESC LIMIT 1", (r["id"],)).fetchone()
            reason = hist["reason"] if hist else ""
            print(f"  {r['id']}  {r['status']:26s} {r['title']}")
            lines.append(f"| {r['id']} | {r['title']} | {r['family']} | {r['status']} | {reason} |")
        lines += ["", f"Trials recorded so far: {ledger.count_trials(con)} (every backtest run counts).",
                  f"Lockbox looks used: {con.execute('SELECT COUNT(*) FROM lockbox_access').fetchone()[0]}."]
        (config.ROOT / "STRATEGY_REGISTRY.md").write_text("\n".join(lines) + "\n")
        con.close()
        return 0
    return 1


def cmd_noise(args) -> int:
    from .research import runner
    out = runner.noise_test(args.n)
    print(json.dumps(out, indent=1))
    return 0 if out["ok"] else 1


def main(argv: list[str] | None = None) -> int:
    _guard()
    ap = argparse.ArgumentParser(prog="qlab", description="Coin-Flip Lab (paper trading only)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("data", help="download or check market data")
    d.add_argument("action", choices=["refresh", "check"])
    d.set_defaults(fn=cmd_data)

    r = sub.add_parser("research", help="run hypothesis cards through the gates")
    r.add_argument("action", choices=["register", "run", "lockbox", "status", "refresh-derived"])
    r.add_argument("ids", nargs="*")
    r.add_argument("--all", action="store_true", help="every runnable card")
    r.add_argument("--rerun", action="store_true", help="allow a second baseline run (it is counted as a trial)")
    r.add_argument("--no-fdr", action="store_true")
    r.add_argument("--note", default="", help="reason, for refresh-derived")
    r.set_defaults(fn=cmd_research)

    n = sub.add_parser("noise-test", help="calibrate the gates on strategies with no edge")
    n.add_argument("--n", type=int, default=200)
    n.set_defaults(fn=cmd_noise)

    try:  # live / operations commands
        from .live import cli_live
        cli_live.register(sub)
    except ImportError:
        pass

    args = ap.parse_args(argv)
    return int(args.fn(args) or 0)


if __name__ == "__main__":
    raise SystemExit(main())
