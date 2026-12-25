"""Command line for the lab. Run `qlab --help`.

Paper trading only: the program refuses to start in any other mode.
"""
from __future__ import annotations

import argparse
import json
import sys
import time

from . import config

_STARTED = time.time()  # when this process began; the tick warns when one run takes minutes


def _guard() -> None:
    if config.EXECUTION_MODE != "paper":
        sys.exit("refusing to start: this project supports paper trading only")


def cmd_data(args) -> int:
    from .data import store, validate
    if args.action == "refresh":
        print("downloading full history (adjusted prices are restated, so nothing is appended):")
        store.refresh()
    if args.action == "second-source":
        out = validate.second_source()
        for sym, r in out.items():
            if r.get("ok") is None:
                print(f"  {sym}: second source unavailable ({r.get('error')})")
            else:
                print(f"  {sym}: {r['close']['overlap']} days compared ({r['first']} .. {r['last']}); "
                      f"open differs >0.1% on {r['open']['bad_share']:.2%} of days (max {r['open']['max_rel_diff']:.2%}), "
                      f"close on {r['close']['bad_share']:.2%} (max {r['close']['max_rel_diff']:.2%})  {'OK' if r['ok'] else 'CHECK'}")
        return 0
    if args.action == "price-check":
        return _price_check(args)
    rep = validate.run_all()
    bad = [k for k, v in rep.items() if not v.get("ok")]
    for k, v in rep.items():
        notes = "; ".join(v.get("hard_failures", []) + v.get("warnings", []))
        print(f"  {'OK ' if v.get('ok') else 'BAD'} {k:14s} {v.get('first', '')} .. {v.get('last', '')}  {notes}")
    print("data quality:", "all series usable" if not bad else f"NOT usable: {bad}")
    return 1 if bad else 0


def _price_check(args) -> int:
    from .data import price_check
    if args.nightly:
        line = price_check.nightly()
        print(price_check.summary(line))
        return 1 if "error" in line else 0
    days = price_check.finished()
    if args.since:
        from . import cal
        days = cal.sessions(args.since, days[-1])
    try:
        got = price_check.compare(days)
    except price_check.PriceCheckError as exc:
        print(price_check.summary({"error": str(exc)}))
        return 1
    print("session     prices  the widest difference")
    for day, r in got["by_session"].items():
        w = r["widest"]
        print(f"{day}  {r['prices']:6d}  " + (f"{w['apart']:.3%}  {w['fund']} {w['what']}" if w else "nothing to compare"))
    print(price_check.summary(got))
    return 0


def _register() -> list:
    """Record every card in the ledger and return them all, except that a new card (any but H001 to H044,
    budget.GRANDFATHERED_IDS) that is not in the ledger yet is left out. Loop v2 records a new card only when its first
    run starts (runner.run_prelock, after the budget check), so a card the budget refuses leaves nothing in the ledger,
    and a card that is only waiting does not count against its family's two new cards a month."""
    from .research import budget, cards, ledger
    con = ledger.connect()
    out = cards.all_cards()
    known = {r[0] for r in con.execute("SELECT id FROM hypotheses")}
    for c in out:
        if c.id not in budget.GRANDFATHERED_IDS and c.id not in known:
            continue
        ledger.upsert_hypothesis(con, c.id, c.meta["title"], c.meta["family"],
                                 str(c.path.relative_to(config.ROOT)), status=c.meta["status"])
    con.close()
    return out


def _waiting(cs: list, recorded) -> list[str]:
    """The new cards that have a file but no row in the ledger yet: they are recorded when their first run starts."""
    recorded = set(recorded)
    return sorted(c.id for c in cs if c.id not in recorded)


def cmd_research(args) -> int:
    from .research import cards, ledger, runner
    if args.action == "register":
        cs = _register()
        con = ledger.connect()
        waiting = _waiting(cs, (r[0] for r in con.execute("SELECT id FROM hypotheses")))
        con.close()
        print(f"{len(cs) - len(waiting)} cards registered" + (
            f"; {len(waiting)} new card(s) wait for their first run, which records them (loop v2): {', '.join(waiting)}"
            if waiting else ""))
        return 0
    if args.action == "run":
        from pathlib import Path
        from .research import budget
        ids = [c.id for c in cards.all_cards() if c.runnable] if args.all else args.ids
        refused = {}
        if args.all:       # loop v2: a new card that is not in form yet is not in all_cards(); say so, do not skip it quietly
            for h, why in cards.incomplete_cards().items():
                print(f"  {h}: skipped ({h}: not run, and nothing recorded (loop v2): {why})")
        if not Path(config.DB_PATH).exists():
            # Loop v2: _register() below would make an empty ledger, and a new card would then be run on it with
            # nothing before it counted (build lesson 3). Each new card is checked against the ledger as it stands
            # now, which is none, so runner.check_budget refuses it before anything is made.
            for h in ids:
                if h in budget.GRANDFATHERED_IDS:
                    continue
                try:
                    runner.check_budget(cards.find(h), rerun=args.rerun)
                except runner.PipelineError as exc:
                    refused[h] = exc
                except (KeyError, cards.IncompleteCard):
                    pass                       # run_prelock below says why, as it does with a ledger
        _register()
        ran = []
        for h in ids:
            if h in refused:
                print(f"  {h}: skipped ({refused[h]})")
                continue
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
        cs = _register()
        con = ledger.connect()
        rows = con.execute("SELECT id,title,family,status FROM hypotheses ORDER BY id").fetchall()
        waiting = _waiting(cs, (r["id"] for r in rows))
        try:   # each failed card's group in words (loop v2), read through a separate read-only connection
            from .research import failures
            why, why_error = failures.words_by_id(config.DB_PATH), ""
        except Exception as exc:  # noqa: BLE001 - the registry is still written; the page says why the column is empty
            why, why_error = {}, f"{type(exc).__name__}: {exc}"
        lines = ["# Strategy registry", "",
                 "Generated from the ledger by `qlab research status`. Do not edit by hand.", "",
                 "| Id | Hypothesis | Family | Status | Decided by | Why (group) |", "|---|---|---|---|---|---|"]
        for r in rows:
            hist = con.execute("SELECT reason FROM status_history WHERE hyp_id=? ORDER BY id DESC LIMIT 1", (r["id"],)).fetchone()
            reason = hist["reason"] if hist else ""
            print(f"  {r['id']}  {r['status']:26s} {r['title']}")
            lines.append(f"| {r['id']} | {r['title']} | {r['family']} | {r['status']} | {reason} "
                         f"| {why.get(r['id'], '')} |")
        lines += ["", f"Trials recorded so far: {ledger.count_trials(con)} (every backtest run counts).",
                  f"Lockbox looks used: {con.execute('SELECT COUNT(*) FROM lockbox_access').fetchone()[0]}."]
        if why_error:
            lines += ["", f"The Why (group) column could not be filled: {why_error}."]
        if waiting:
            lines += ["", f"New cards waiting for their first run, which records them in the ledger (loop v2): "
                          f"{', '.join(waiting)}."]
        incomplete = cards.incomplete_cards()
        if incomplete:
            lines += ["", "New cards not in form yet, so they cannot run (loop v2):"]
            lines += [f"- {h}: {why}" for h, why in sorted(incomplete.items())]
        (config.ROOT / "STRATEGY_REGISTRY.md").write_text("\n".join(lines) + "\n")
        con.close()
        return 0
    return 1


def cmd_noise(args) -> int:
    """The noise test. --gates v2 (gates v2, 2026-12-12) judges the no-edge strategies by the v2 set and writes only
    v2 files (research/reports/noise_test_v2.*, noise_test_stocks_v2.*); without it, exactly the v1 test."""
    if getattr(args, "stocks", False):
        return cmd_noise_stocks(args)
    if getattr(args, "twins", None) is not None:
        print("  --twins is for --stocks only (the fund noise test uses its own time-shift twins)")
        return 2
    from .research import runner
    version = getattr(args, "gates", "v1")
    out = runner.noise_test(args.n, **runner.gates_kwargs(version))
    if version == "v1":
        print(json.dumps(out, indent=1))
    else:
        print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1, default=str))
        print(f"  report: research/reports/{out['name']}.md"
              + ("" if out["official"] else " (a trial setting: not the calibration)"))
    return 0 if out["ok"] else 1


def cmd_planted(args) -> int:
    """The planted-edge test: made-up rules with an edge of a known size through the same gates
    (research/drafts/planted-edge/PLAN.md). No price file, no ledger, no gate change."""
    from .research import planted
    try:
        sizes = [float(s) / 100.0 for s in args.sizes.split(",")] if args.sizes else planted.SIZES
        out = planted.run(args.sims, args.seed, sizes, workers=args.workers)
    except ValueError as exc:
        print(f"  refused: {exc}")
        return 2
    print((config.RESEARCH / "reports" / f"{out['name']}.md").read_text())
    print(f"  report: research/reports/{out['name']}.md"
          + ("" if out["official"] else " (a trial setting: not the official run)"))
    return 0 if out["read"].get("check_ok", True) else 1


def cmd_noise_stocks(args) -> int:
    """The stock noise test (research/drafts/stock-gates/SPEC.md section 5): no-edge stock rules through the stock
    gates, one progress line a rule; a stopped run continues where it stopped."""
    from .research import stock_noise
    from .research.runner import PipelineError, gates_kwargs
    try:
        out = stock_noise.run(n=args.n, n_twins=args.twins if args.twins is not None else stock_noise.N_TWINS,
                              **gates_kwargs(getattr(args, "gates", "v1")))
    except PipelineError as exc:
        print(f"  refused: {exc}")
        return 1
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1, default=str))
    print(f"  report: research/reports/{out.get('name', stock_noise.NAME)}.md"
          + ("" if out.get("official", True) else " (a trial setting: not the calibration, nothing in the ledger)"))
    return 0 if out["ok"] else 1


def cmd_noise_stacks(args) -> int:
    """The stack noise test (research/drafts/stack-1/RULES-V2.md, item 9): no-edge stacks built as Stack 1 (card H042)
    through gates v2 (always: it calibrates v2 for stacks), one progress line a stack; a stopped run continues where
    it stopped. `--stacks` sets this handler itself (see main), so cmd_noise is unchanged."""
    from .research import stack_noise
    from .research.runner import PipelineError
    if getattr(args, "stocks", False) or getattr(args, "twins", None) is not None:
        print("  --stacks takes only --n (--stocks and --twins are for the stock noise test)")
        return 2
    try:
        out = stack_noise.run(n=args.n)
    except PipelineError as exc:
        print(f"  refused: {exc}")
        return 1
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1, default=str))
    print(f"  report: research/reports/{out.get('name', stack_noise.NAME)}.md"
          + ("" if out.get("official", True) else " (a trial setting: not the calibration, nothing in the ledger)"))
    return 0 if out["ok"] else 1


def cmd_noise_ls_stacks(args) -> int:
    """The long-short stack noise test of card H043 (qlab/research/ls_noise.py): chance stacks in the real stack's
    pattern, 200 twins each, through gates v2 (always), one progress line a stack; a stopped run continues where it
    stopped. `--ls-stacks` sets this handler itself (see main), so cmd_noise is unchanged."""
    from .research import ls_noise
    from .research.runner import PipelineError
    if getattr(args, "stocks", False) or getattr(args, "twins", None) is not None:
        print("  --ls-stacks takes only --n (--stocks and --twins are for the stock noise test)")
        return 2
    try:
        out = ls_noise.run(n=args.n)
    except PipelineError as exc:
        print(f"  refused: {exc}")
        return 1
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1, default=str))
    print(f"  report: research/reports/{out.get('name', ls_noise.NAME)}.md"
          + ("" if out.get("official", True) else " (a trial setting: not the calibration, nothing in the ledger)"))
    return 0 if out["ok"] else 1


def cmd_noise_h044(args) -> int:
    """The noise test of card H044 (qlab/research/h044_noise.py): 200 chance rules in the card's shape (its five funds for
    six calendar months a year, at random phases), 2,000 twins each, through gates v2 (always), one progress line a
    rule; the card's counted run waits for it. `--h044` sets this handler itself (see main), so cmd_noise is
    unchanged."""
    from .research import h044_noise
    from .research.runner import PipelineError
    if getattr(args, "stocks", False) or getattr(args, "twins", None) is not None:
        print("  --h044 takes only --n (--stocks and --twins are for the stock noise test)")
        return 2
    try:
        out = h044_noise.run(n=args.n)
    except PipelineError as exc:
        print(f"  refused: {exc}")
        return 1
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1, default=str))
    print(f"  report: research/reports/{out.get('name', h044_noise.NAME)}.md"
          + ("" if out.get("official", True) else " (a trial setting: not the official run, nothing in the ledger)"))
    return 0 if out["ok"] else 1


def cmd_promote(args) -> int:
    from .research import promote, runner
    if args.seal:
        sealed = promote.seal()
        print("  sealed: " + ", ".join(sealed) if sealed else "  every listed bot already has a behaviour fingerprint")
        for bot_id, state in promote.frozen_report().items():
            print(f"  {bot_id}: rules {state}")
        return 0
    if not args.id:
        print("  usage: qlab promote H0xx   (or: qlab promote --seal)")
        return 2
    try:
        for e in promote.promote(args.id, capital_fraction=args.capital, with_control=not args.no_control, control_seed=args.seed):
            print(f"  added {e['id']} ({e['stage']}, {e['capital_fraction']:.0%} of virtual capital)")
    except runner.PipelineError as exc:
        print(f"  refused: {exc}")
        return 1
    return 0


def cmd_monitor(args) -> int:
    from .research import monitor
    rows = monitor.check_all(args.since)
    if not rows:
        print("no bots in shadow, paper or control")
        return 0
    print("PAPER / SHADOW. Engine-computed returns since promotion, net of costs, in excess of cash.")
    for r in rows:
        if "realised" not in r:
            print(f"  {r['id']:42s} {r['stage']:8s} {r['status']}")
            continue
        print(f"  {r['id']:42s} {r['stage']:8s} {r['sessions']:4d} sessions  {r['realised']:+.2%}  "
              f"(history says {r['expected_p5']:+.2%} to {r['expected_p95']:+.2%}; beats {r['percentile_vs_shift_twins']:.0f}% of twins)  "
              f"drawdown {r['max_drawdown']:.1%}  -> {r['status']}")
    return 0


def cmd_note(args) -> int:
    """Append an operator note to reports/ops/notes.md and send it as a notification.

    `--text -` reads the note from standard input. The check-ins pass it through a quoted
    heredoc, because inside double quotes the shell turned "$10,029.77" into ",029.77"
    (the evening note of 2026-11-25).
    """
    from datetime import datetime, timezone
    text = sys.stdin.read().strip() if args.text == "-" else args.text
    if not text.strip():
        print("refusing: the note is empty")
        return 2
    path = config.REPORTS / "ops" / "notes.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).isoformat(timespec="minutes")
    with path.open("a") as fh:
        fh.write(f"\n## {stamp} {args.kind} [{args.level}] (PAPER)\n\n{text}\n")
    try:
        from .live.paths import Paths
        from .notify.discord import Notifier
        res = Notifier(Paths.live().ensure()).send(args.level, f"{args.kind.capitalize()} note", text)
        print("note recorded;", "sent to Discord" if res.get("delivered") else "written to the local notification log")
    except Exception as exc:  # noqa: BLE001 - a notification problem must not lose the note
        print(f"note recorded; notification failed ({exc})")
    return 0


def cmd_brief(args) -> int:
    """The daily message: every bot in one small table, what each did, and what went wrong. It only reads; with --send
    it is also recorded in reports/ops/notes.md and sent, once for each session."""
    import pandas as pd
    from . import cal
    from .live.paths import Paths
    from .reports import brief
    paths, now = Paths.live(), pd.Timestamp.now(tz=brief.NY)
    today = now.tz_localize(None).normalize()
    if args.send:
        if args.date:
            print("refused: only the latest message can be sent; leave --date out")
            return 2
        code, said = brief.send(args.kind, paths, now, again=args.again)
        print(said)
        return code
    day = brief.latest_close(now) if args.kind == "evening" else today
    if args.date:
        try:
            day, last = pd.Timestamp(args.date).normalize(), day
        except ValueError:
            print(f"refused: {args.date!r} is no date (YYYY-MM-DD)")
            return 2
        if day > last:
            print(f"refused: {args.date} is not over yet" if args.kind == "evening" else f"refused: {args.date} has not begun")
            return 2
    if not cal.is_session(day):
        print(f"The market is closed on {day:%Y-%m-%d}; the session before it was {cal.previous_session(day):%Y-%m-%d}, the "
              f"next is {cal.next_session(day):%Y-%m-%d}.")
        return 2 if args.date else 0
    m = {"evening": brief.evening, "morning": brief.morning}[args.kind](paths, day, now)
    print(f"[{m.level}] {m.title}\n\n{m.text}")
    return 0


MINUTE_FUNDS = ["SPY", "QQQ", "IWM", "DIA", "EFA", "EEM", "XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU",
                "XLV", "XLY", "IEF", "TLT", "SHY", "LQD", "HYG", "GLD"]


def cmd_minute(args) -> int:
    """One-minute bars (Alpaca market data, data only). Research use: never run during a session."""
    from .data import minute
    symbols = [s.upper() for s in (args.symbols or MINUTE_FUNDS)]
    try:
        if args.action == "download":
            print(f"downloading one-minute bars since {args.start} (all-exchange feed, raw prices):")
            for sym, rows in minute.download(symbols, start=args.start).items():
                print(f"  {sym}: {rows:,} bars stored")
            return 0
        if args.action == "spreads":
            from .data import quotes
            print("sampling quoted spreads (a few sessions a quarter, four moments a session):")
            quotes.measure(symbols)
            for sym, row in quotes.summarise().items():
                years = row["half_spread_bps"]
                first, last = min(years), max(years)
                print(f"  {sym:5s} half-spread {years[first]:.2f} bp in {first}, {years[last]:.2f} bp in {last} ({row['windows']} windows)")
            return 0
        bad = 0
        for sym in symbols:
            r = minute.check(sym)
            bad += not r["ok"]
            splits = f"; splits {r['splits_since_start']}" if r["splits_since_start"] else ""
            print(f"  {'OK ' if r['ok'] else 'LOOK'} {sym:5s} {r['first']} .. {r['last']}  {r['share_of_expected_minutes']:.2%} of minutes, "
                  f"{r['sessions_with_no_bars']} empty sessions; within 10 bp of the daily bar on "
                  f"{r['share_of_days_within_10bps']['close']:.1%} of closes and {r['share_of_days_within_10bps']['open']:.1%} of opens "
                  f"(within 50 bp: {r['share_of_days_within_50bps']['close']:.1%}, {r['share_of_days_within_50bps']['open']:.1%}); "
                  f"volume {r['volume_vs_daily_median']:.0%} of the daily figure{splits}", flush=True)
        return 1 if bad else 0
    except minute.MinuteDataError as exc:
        print(f"  refused: {exc}")
        return 1
    except FileNotFoundError as exc:
        print(f"  refused: {exc}")
        return 1


def cmd_stocks(args) -> int:
    """League 4's stocks: the dated S&P 500 list, daily bars, the monthly top 200, minute bars (data only)."""
    from .data import minute, stocks
    try:
        if args.action == "download":
            out = stocks.run_all()
            m = out["minute"]
            print(f"done: {m['fetched']} key-years fetched, {m['rows']:,} minute bars stored, {len(m['refused'])} refused; "
                  f"{len(out['daily']['empty'])} spells without daily bars")
            return 0
        t = stocks.spells()
        print(f"{len(t)} membership spells; {len(stocks.top200()) if stocks.TOP_FILE.exists() else 0} ranked rows")
        return 0
    except (stocks.StockDataError, minute.MinuteDataError, FileNotFoundError) as exc:
        print(f"  refused: {exc}")
        return 1


def cmd_league4(args) -> int:
    """League 4, the stock scanner (research/drafts/league-4/APPROVED.md)."""
    from .research import league4
    from .research.league import LeagueError
    try:
        if args.round == "final":
            report = league4.run_final(n_twins=args.twins)
            f = report["field"]
            print(f"league 4 final: {report['runs']} rules, {report['scored_from']} to {report['scored_to']}; "
                  f"SPA p {f['spa']['p_consistent']}, Reality Check p {f['reality_check']['p_value']}")
            print(f"  passed the final: {', '.join(report['passed']) or 'none'}")
            print("  report: research/reports/league-4/final.md")
            return 0
        report = league4.run_round(int(args.round), n_twins=args.twins)
    except LeagueError as exc:
        print(f"  refused: {exc}")
        return 1
    f = report["field"]
    print(f"league 4 round {report['round']}: {report['runs']} runs, {report['scored_from']} to {report['scored_to']}; "
          f"SPA p {f['spa']['p_consistent']}, Reality Check p {f['reality_check']['p_value']}")
    key = "finalists" if report["round"] == 1 else "held_up_and_history_rule"
    print(f"  {key.replace('_', ' ')}: {', '.join(report[key]) or 'none'}")
    print(f"  report: research/reports/league-4/round{report['round']}.md")
    return 0


def cmd_league(args) -> int:
    """League 1, the contest between intraday rules (research/drafts/league-1/APPROVED.md)."""
    from .research import league
    try:
        report = league.run_round(int(args.round), n_twins=args.twins, league=int(args.league))
    except league.LeagueError as exc:
        print(f"  refused: {exc}")
        return 1
    f = report["field"]
    print(f"league {report['league']} round {report['round']}: {report['runs']} runs, {report['scored_from']} to {report['scored_to']}; "
          f"SPA p {f['spa']['p_consistent']}, Reality Check p {f['reality_check']['p_value']}")
    key = "finalists" if report["round"] == 1 else "held_up_and_history_rule"
    print(f"  {key.replace('_', ' ')}: {', '.join(report[key]) or 'none'}")
    print(f"  report: research/reports/league-{report['league']}/round{report['round']}.md")
    return 0


def _stockbot_unavailable(exc: BaseException) -> None:
    """The stock bot's commands could not be registered: say so on stderr and in the log; everything else runs."""
    import logging
    msg = f"qlab stockbot is unavailable ({type(exc).__name__}: {str(exc)[:200]}); the other commands are not affected"
    print(msg, file=sys.stderr)
    try:
        from .live.paths import Paths
        paths = Paths.live()
        paths.logs.mkdir(parents=True, exist_ok=True)
        with open(paths.logs / "stockbot-import.log", "a", encoding="utf-8") as fh:
            fh.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}\n")
    except Exception:  # noqa: BLE001 - reporting must not fail either
        logging.getLogger("qlab").warning(msg)


def _optionsbot_unavailable(exc: BaseException) -> None:
    """The options bot's commands could not be registered: say so on stderr and in the log; everything else runs."""
    import logging
    msg = f"qlab optionsbot is unavailable ({type(exc).__name__}: {str(exc)[:200]}); the other commands are not affected"
    print(msg, file=sys.stderr)
    try:
        from .live.paths import Paths
        paths = Paths.live()
        paths.logs.mkdir(parents=True, exist_ok=True)
        with open(paths.logs / "optionsbot-import.log", "a", encoding="utf-8") as fh:
            fh.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}\n")
    except Exception:  # noqa: BLE001 - reporting must not fail either
        logging.getLogger("qlab").warning(msg)


def _stackbot_unavailable(exc: BaseException) -> None:
    """The stack bot's commands could not be registered: say so on stderr and in the log; everything else runs."""
    import logging
    msg = f"qlab stackbot is unavailable ({type(exc).__name__}: {str(exc)[:200]}); the other commands are not affected"
    print(msg, file=sys.stderr)
    try:
        from .live.paths import Paths
        paths = Paths.live()
        paths.logs.mkdir(parents=True, exist_ok=True)
        with open(paths.logs / "stackbot-import.log", "a", encoding="utf-8") as fh:
            fh.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}\n")
    except Exception:  # noqa: BLE001 - reporting must not fail either
        logging.getLogger("qlab").warning(msg)


def _live_unavailable(exc: BaseException) -> None:
    """The live commands (`tick`, `status` and the rest) could not be registered, so no bot runs: say so on stderr, in
    the log and, once a day, on Discord. The command itself then ends with an error."""
    import contextlib
    msg = f"qlab's live commands are unavailable ({type(exc).__name__}: {str(exc)[:200]}): no bot runs until it is fixed"
    print(msg, file=sys.stderr)
    with contextlib.suppress(Exception):         # reporting must not fail either
        from .live.paths import Paths
        paths = Paths.live()
        paths.logs.mkdir(parents=True, exist_ok=True)
        log = paths.logs / "live-import.log"
        told = log.exists() and any(line.startswith(time.strftime("%Y-%m-%d")) for line in log.read_text().splitlines()[-1000:])
        with open(log, "a", encoding="utf-8") as fh:
            fh.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}\n")
        if not told:
            from .notify.discord import Notifier
            Notifier(paths).send("ERROR", "No bot can run: the lab's own program does not load", msg)


def main(argv: list[str] | None = None) -> int:
    _guard()
    ap = argparse.ArgumentParser(prog="qlab", description="Coin-Flip Lab (paper trading only)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    mi = sub.add_parser("minute", help="one-minute bars from Alpaca's data API (data only; needs the paper keys)")
    mi.add_argument("action", choices=["download", "check", "spreads"])
    mi.add_argument("symbols", nargs="*", help="default: the lab's 21 funds")
    mi.add_argument("--start", default="2016-01-01")
    mi.set_defaults(fn=cmd_minute)

    l4 = sub.add_parser("league4", help="run a round of league 4, the stock scanner (needs research/drafts/league-4/APPROVED.md)")
    l4.add_argument("round", choices=["1", "2", "final"])
    l4.add_argument("--twins", type=int, default=500)
    l4.set_defaults(fn=cmd_league4)

    st = sub.add_parser("stocks", help="league 4's stocks: member list, daily bars, monthly top 200, minute bars (data only)")
    st.add_argument("action", choices=["download", "status"])
    st.set_defaults(fn=cmd_stocks)

    lg = sub.add_parser("league", help="run a round of a league (intraday rules on past prices; needs the league's APPROVED.md)")
    lg.add_argument("round", choices=["1", "2"])
    lg.add_argument("--twins", type=int, default=500)
    lg.add_argument("--league", choices=["1", "2", "3"], default="1")
    lg.set_defaults(fn=cmd_league)

    d = sub.add_parser("data", help="download or check market data")
    d.add_argument("action", choices=["refresh", "check", "second-source", "price-check"])
    d.add_argument("--since", default=None, metavar="YYYY-MM-DD", help="price-check: compare every session from this one")
    d.add_argument("--nightly", action="store_true", help="price-check: also record the night and tell what is new (the "
                                                          "nightly job runs this)")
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
    n.add_argument("--stacks", action="store_const", dest="fn", const=cmd_noise_stacks,
                   help="gates v2 on no-edge stacks built as Stack 1, card H042 (research/drafts/stack-1/RULES-V2.md)")
    n.add_argument("--ls-stacks", action="store_const", dest="fn", const=cmd_noise_ls_stacks,
                   help="gates v2 on chance stacks built as Stack 2, card H043 (its long-short twin generator)")
    n.add_argument("--h044", action="store_const", dest="fn", const=cmd_noise_h044,
                   help="gates v2 on chance rules in card H044's shape (its funds for six months a year, at random "
                        "phases); its counted run waits for this")
    n.add_argument("--stocks", action="store_true",
                   help="the stock gates instead: no-edge top-200 stock rules (research/drafts/stock-gates/SPEC.md)")
    n.add_argument("--twins", type=int, default=None, help="stock-swap twins a rule, with --stocks (default 100)")
    n.add_argument("--gates", choices=["v1", "v2"], default="v1",
                   help="the gate set to calibrate (default v1); v2 writes noise_test_v2 or noise_test_stocks_v2 and "
                        "never a v1 report (qlab/research/gates.py, gates v2)")
    n.set_defaults(fn=cmd_noise)

    pe = sub.add_parser("planted-edge", help="how often do the gates turn away a real edge of a known size? made-up "
                                             "prices only (research/drafts/planted-edge/PLAN.md)")
    pe.add_argument("--sims", type=int, default=1000, help="made-up markets for each kind of rule (default 1000)")
    pe.add_argument("--seed", type=int, default=0)
    pe.add_argument("--sizes", default="", help="edges in percent a year, for example 0,30 (default: the plan's)")
    pe.add_argument("--workers", type=int, default=3)
    pe.set_defaults(fn=cmd_planted)

    pr = sub.add_parser("promote", help="add a hypothesis that passed lockbox, audit and red team to the bot list (shadow)")
    pr.add_argument("id", nargs="?")
    pr.add_argument("--seal", action="store_true",
                    help="fingerprint listed bots that have none (never replaces one); shows whether each bot's rules changed")
    pr.add_argument("--capital", type=float, default=0.20, help="share of virtual capital (max 0.25)")
    pr.add_argument("--no-control", action="store_true", help="do not add a coin-flip control bot")
    pr.add_argument("--seed", type=int, default=11)
    pr.set_defaults(fn=cmd_promote)

    mo = sub.add_parser("monitor", help="each bot since promotion against its own history and its coin-flip twins")
    mo.add_argument("--since", help="measure from this date instead of each bot's promotion date")
    mo.set_defaults(fn=cmd_monitor)

    nt = sub.add_parser("note", help="record an operator note and send it as a notification")
    nt.add_argument("--kind", default="note")
    nt.add_argument("--level", default="INFO", choices=["INFO", "WARNING", "ERROR", "CRITICAL"])
    nt.add_argument("--text", required=True,
                    help="the note, or - to read it from standard input (pass it with a quoted heredoc, <<'NOTE')")
    nt.set_defaults(fn=cmd_note)

    br = sub.add_parser("brief", help="the daily message: every bot beside the market, what each did, what went wrong")
    br.add_argument("--kind", default="evening", choices=["evening", "morning"])
    br.add_argument("--date", help="print the message of a past session (never sent)")
    br.add_argument("--send", action="store_true", help="record it in reports/ops/notes.md and send it, once a session")
    br.add_argument("--again", action="store_true", help="with --send: send it although it was sent already")
    br.set_defaults(fn=cmd_brief)

    try:  # live / operations commands
        from .live import cli_live
        cli_live.register(sub)
    except Exception as exc:  # noqa: BLE001 - the other commands still run
        _live_unavailable(exc)

    try:  # league 4's daily stock bot (shadow, no orders): a broken stockbot package must never stop other commands
        from .stockbot import cli as stockbot_cli
        stockbot_cli.register(sub)
    except Exception as exc:  # noqa: BLE001
        _stockbot_unavailable(exc)
    try:  # the options bot, cards O01 and O02 (shadow, no orders): like the stock bot, never allowed to stop others
        from .optionsbot import cli as optionsbot_cli
        optionsbot_cli.register(sub)
    except Exception as exc:  # noqa: BLE001
        _optionsbot_unavailable(exc)
    try:  # the stack bot, card H043 (shadow, no orders, sends nothing): like the options bot, never allowed to stop others
        from .stackbot import cli as stackbot_cli
        stackbot_cli.register(sub)
    except Exception as exc:  # noqa: BLE001
        _stackbot_unavailable(exc)
    try:  # the improvement bank (research/bank): like the stock bot, never allowed to stop other commands
        from .research import bank as bank_mod
        bank_mod.register(sub)
    except Exception as exc:  # noqa: BLE001
        print(f"qlab bank is unavailable ({type(exc).__name__}: {str(exc)[:200]}); the other commands are not affected")
    for name in ("memory", "critic", "evidence", "r001", "power"):   # the research loop's memory, critic, looks and
        # power check (loop v2): like the bank, a broken one never stops the other commands
        try:
            __import__(f"qlab.research.{name}", fromlist=["register"]).register(sub)
        except Exception as exc:  # noqa: BLE001
            print(f"qlab {name} is unavailable ({type(exc).__name__}: {str(exc)[:200]}); the other commands are not "
                  "affected")

    args = ap.parse_args(argv)
    args.process_started = _STARTED
    handler = getattr(args, "fn", None) or getattr(args, "func")
    return int(handler(args) or 0)


if __name__ == "__main__":
    raise SystemExit(main())
