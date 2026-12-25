"""What the stack bot says (BOT-SPEC section 13 and Appendix B): the one line `qlab stackbot status --line` prints for the
evening review, and the full state of `qlab stackbot status`. The bot sends nothing anywhere: the review copies the
line word for word into its note.

line(status, now) and status_text(status) are pure functions of the dict that qlab.stackbot.bot.status() reads (the
config, the ledger, the lock and its run files, var/lab.db for the label); they write and download nothing.
"""
from __future__ import annotations

import pandas as pd

NY = "America/New_York"

# Appendix B, exact; the names after the blank line are this build's additions (BOT-BUILD-NOTES.md)
REASONS = {
    "NOT_BOOKED_BARS": "not booked (Alpaca had no daily bar for {n} of {m} stocks at {HH_MM} New York)",
    "NOT_BOOKED_FEED": "not booked (Alpaca could not be reached: {error})",
    "NOT_BOOKED_IRX": "not booked (the stored ^IRX file was last refreshed before the close of {prev}; the book needs "
                      "^IRX through {prev})",
    "NOT_BOOKED_PANEL": "not booked (the data could not be assembled: {error})",
    "NO_DECISION_FUND": "no decision (Alpaca had no daily bar for {fund} on {d})",
    "NO_DECISION_SECTORS": "no decision (the stored sector-fund files end {last}; month-end decisions need {d})",
    "NO_DECISION_LIST": "no decision (the top-200 list of {month} could not be made: {error})",
    "NO_DECISION_BLANK": "no decision (the next session's market data was not blank)",
    "NO_DECISION_CARD": "no decision: the card file differs from the sealed one",
    "NO_DECISION_PARAMS": "no decision: the card's strategy or seeds differ from config/stackbot.yaml",
    "NO_DECISION_CODE": "no decision: the rule code changed since it was sealed",
    "MISSED": "no decision: missed (no run started before {HH_MM} New York on {d})",
    "FAILED": "no decision: its inputs were still incomplete at {HH_MM} New York on {d}",
    "REPLAY": "self-check: the decision of {d} did not replay identically",
    "RECONCILE": "self-check: the {book} book does not reconcile",
    "ENGINE": "self-check: the {book} book differs from the engine",
    "UNEXPLAINED": "a restatement of the {book} book could not be explained",
    "NO_RUN": "no run has started for {d} (due {HH_MM} New York)",
    "DIED": "a run started at {HH_MM} New York died before it finished",
    "KILLED": "a run started at {HH_MM} New York hung and was stopped",
    "LEDGER": "its ledger could not be read (var/stackbot/state.db)",
    "WARN_P95": "{dd:.1f}% below its peak, past the counted run's 95% one-year level ({p95:.1f}%); a review is due",
    "WARN_P99": "{dd:.1f}% below its peak, past the counted run's 99% one-year level ({p99:.1f}%); a review is due",
    "WARN_NOTICE": "behind its control at 12 month-ends running; a review is due",

    "NO_DECISION_CAPITAL": "no decision: config/stackbot.yaml's capital is not 10000.0",
    "NO_DECISION_STORED_FUND": "no decision (the stored file of {fund} has no row for {d})",
    "NO_DECISION_SHARE_BASIS": "no decision for N2: the stored volume of {fund} is not shown to be on one share basis "
                               "across its split of {split}",
    "NOT_BOOKED_WAITS": "not booked (it waits for {d}: {why})",
    "NO_DECISION_EARLIER": "no decision ({what})",
    "NO_DECISION_VOLUME": "no decision for N2 ({what})",
    "LATE": "{d} was booked after the open of {n}",
    "CONFIG": "config/stackbot.yaml could not be read ({error})",
    "PATH": "self-check: the {book} book's equity does not follow its accepted path",
    "RUN_ERROR": "a run for {d} raised {error}",
    "NOT_BOOKED_BUDGET": "not booked (the run's time budget ran out before {d} was booked; the next run continues)",
}


def _short(text) -> str:
    """At most 160 characters of an error's text, on one line."""
    return " ".join(str(text).split())[:160]


def reason(name: str, **kw) -> str:
    return REASONS[name].format(**{("HH_MM" if k == "HH:MM" else k): v for k, v in kw.items()})


def _and(names) -> str:
    names = [str(n) for n in names]
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def _days(days) -> str:
    """"2026-12-14"; "2026-12-14 and 2026-12-15"; "2026-12-14 and 2 more days"."""
    days = sorted(set(days))
    return _and(days) if len(days) <= 2 else f"{days[0]} and {len(days) - 1} more days"


def missing(what: str, gaps: dict, many: str) -> str | None:
    """Which prices (or volumes) are missing, in a few words, from {name: [days]}; None when none is:
    "missing price: XLK on 2026-12-16"; "missing prices: 13 funds on 2026-12-22 (GLD, HYG, IEF and 10 more)". Names
    that lack different days are never said to lack them all: "missing prices: GLD on 2026-11-10 and SPY on 2026-03-02"."""
    gaps = {k: sorted(set(v)) for k, v in (gaps or {}).items() if v}
    if not gaps:
        return None
    names = sorted(gaps)
    first = gaps[names[0]]
    same = all(v == first for v in gaps.values())
    if len(names) <= 2:
        who = f"{_and(names)} on {_days(first)}" if same else _and(f"{n} on {_days(gaps[n])}" for n in names)
    else:
        some = _and(names if len(names) <= 4 else [*names[:3], f"{len(names) - 3} more"])
        who = f"{len(names)} {many} on {_days(first)} ({some})" if same else \
            f"{len(names)} {many}, not all on the same day: {_days(d for v in gaps.values() for d in v)} ({some})"
    return f"missing {what}{'' if len(names) == 1 and len(first) == 1 else 's'}: {who}"


def thin(days: dict) -> str | None:
    """The same for {day: (stocks without a bar, stocks wanted)}: "missing prices: 6 of 200 stocks on 2026-12-18"."""
    if not days:
        return None
    first = min(days)
    n, m = days[first]
    more = f" and {len(days) - 1} more day{'s' if len(days) > 2 else ''}" if len(days) > 1 else ""
    return f"missing prices: {n} of {m} stocks on {first}{more}"


def unread(days) -> str | None:
    return f"the stored day{'s' if len(days) > 1 else ''} {_days(days)} could not be read" if days else None


def joined(*texts) -> str | None:
    return " and ".join(x for x in texts if x) or None


def failed(hhmm: str, day: str, what: str | None = None) -> str:
    """A decision that failed on incomplete inputs; `what` names a price missing on an earlier day."""
    return reason("FAILED", HH_MM=hhmm, d=day) + (f" ({what})" if what else "")


def pct(x: float, decimals: int) -> str:
    """A fraction as a signed percentage; a value that rounds to zero prints +0.00% or +0.0%, never -0.00%."""
    text = f"{100.0 * float(x):+.{decimals}f}"
    if float(text) == 0.0:
        text = "+" + f"{0.0:.{decimals}f}"
    return text + "%"


def holds(n_long: int, n_short: int, gross: float) -> str:
    return f"{int(n_long)} long / {int(n_short)} short (gross {int(round(100.0 * float(gross)))}%)"


def today(r: float, rc: float) -> str:
    return f"today {pct(r, 2)} (control {pct(rc, 2)})"


def total(R: float, RC: float, since: str) -> str:
    return f"since start {pct(R, 1)} vs control {pct(RC, 1)} (since {since})"


def _hhmm(ts) -> str:
    """HH:MM New York of a time, or of epoch seconds (the lock file's and the run files' times)."""
    if isinstance(ts, (int, float)) and not isinstance(ts, bool):
        t = pd.Timestamp(float(ts), unit="s", tz="UTC")
    else:
        t = pd.Timestamp(ts)
    t = t.tz_localize(NY) if t.tzinfo is None else t.tz_convert(NY)
    return f"{t:%H:%M}"


def prefix(status: dict) -> str:
    return f"Stack 2 [SHADOW, {status.get('label') or 'UNPROVEN'}]"


def _last_booked_tail(status: dict) -> str:
    lb = status.get("last_booked")
    if not lb:
        return "nothing booked yet"
    if lb.get("positions_only"):
        return f"last booked {lb['session']}: {holds(*lb['holds'])} (positions only)"
    return f"last booked {lb['session']}: {holds(*lb['holds'])}; {total(*lb['total'], lb['since'])}"


def line(status: dict, now=None) -> str:
    """Exactly one line, ending with a period (13.1); the first case that applies."""
    p = prefix(status)
    cfg = status.get("config") or {}
    if cfg.get("state") == "error":                     # in place but unreadable (review SHOULD FIX 2)
        return f"{p}: ERROR: {REASONS['CONFIG'].format(error=_short(status.get('config_error') or 'unknown'))}."
    if cfg.get("state") in ("absent", "off"):
        why = "config/stackbot.yaml is not in place" if cfg.get("state") == "absent" else \
            "switched off in config/stackbot.yaml"
        lb = status.get("last_booked")
        tail = f"; last booked {lb['session']}: {total(*lb['total'], lb['since'])}" if lb and "total" in lb else ""
        return f"{p}: stopped ({why}){tail}."
    if status.get("ledger") == "unreadable":
        return f"{p}: ERROR: {REASONS['LEDGER']}."
    if status.get("not_started"):
        return f"{p}: not started; its first run is after the close of {status['start']}."
    d = status.get("due")
    if status.get("first_run_line"):
        q = status["first_run_line"]
        err = f"ERROR: {q['error']}; " if q.get("error") else ""      # not in 13.1's table: BOT-BUILD-NOTES reading 12
        return (f"{p} {d}: {err}holds nothing yet; at the open of {q['next']} it buys {holds(*q['stack'])}, its control "
                f"{holds(*q['control'])}.")
    booked = status.get("booked")
    if booked:
        parts = []
        if booked.get("error"):
            parts.append(f"ERROR: {booked['error']}")
        parts.append(holds(*booked["holds"]))
        if booked.get("positions_only"):               # stored research data: no return is computed or shown (R5)
            parts.append("positions only (no money path)")
        else:
            parts.append(today(*booked["today"]))
            parts.append(total(*booked["total"], booked["since"]))
        if booked.get("rebalance"):
            parts.append(f"rebalances at the open of {booked['next']}")
        if booked.get("restated"):
            parts.append("restated (see status)")
        if booked.get("warnings"):
            parts.append("WARNING: " + " and ".join(booked["warnings"]))
        return f"{p} {d}: " + "; ".join(parts) + "."
    tail = _last_booked_tail(status)
    lock = status.get("lock")
    if lock and lock.get("started") is not None:
        return f"{p} {d}: not booked yet (a run started at {_hhmm(lock['started'])} New York is still going); {tail}."
    due_at = pd.Timestamp(status["due_at"])
    now = pd.Timestamp(now) if now is not None else pd.Timestamp(status.get("now"))
    now = now.tz_localize(NY) if now.tzinfo is None else now.tz_convert(NY)
    if now < due_at + pd.Timedelta(minutes=5) and not status.get("due_error"):
        return f"{p} {d}: not booked yet (due at {_hhmm(due_at)} New York); {tail}."
    why = status.get("due_error") or REASONS["NO_RUN"].format(d=d, HH_MM=_hhmm(due_at))
    return f"{p} {d}: ERROR: {why}; {tail}."


def _money(x) -> str:
    return f"${float(x):,.2f}"


def status_text(st: dict) -> str:
    """The full state (13.2): one fact per line, each line starting with the prefix the spec names."""
    lines = []
    cfg = st.get("config") or {}
    research = st.get("research_status") or "not readable"
    lines.append(f"Stack 2 (card H043): PAPER, SHADOW, {st.get('label') or 'UNPROVEN'} (research status {research} in "
                 "var/lab.db, read-only)")
    state = {"on": "enabled", "off": "switched off", "absent": "not in place",
             "error": "ERROR: " + REASONS["CONFIG"].format(error=_short(st.get("config_error") or "unknown"))
             }.get(cfg.get("state"), "not in place")
    lines.append(f"config: {cfg.get('path', 'config/stackbot.yaml')}, {state}; start {cfg.get('start', '-')}; card sha "
                 f"{cfg.get('card_sha', '-')}; rules {cfg.get('rules', '-')}")
    if st.get("ledger") == "unreadable":
        lines.append(f"ledger: ERROR: {REASONS['LEDGER']}")
        return "\n".join(lines)
    fr = st.get("first") or {}
    if fr.get("first_run"):
        lines.append(f"first run: {fr['first_run']} (decisions of {' and '.join(fr.get('in_force') or [])} in force); "
                     f"first trade {fr.get('first_trade')}; history from {fr.get('history_from')}")
    else:
        lines.append(f"first run: not yet (its first run is after the close of {st.get('start') or cfg.get('start')})")
    lb = st.get("last_booked")
    lines.append(f"last booked: {lb['session']} (finished {lb.get('finished') or '-'} New York)" if lb else
                 "last booked: none yet")
    for book in ("book", "control"):
        b = (st.get("books") or {}).get(book)
        name = "book:   " if book == "book" else "control:"
        if not b:
            lines.append(f"{name} nothing booked yet")
            continue
        lines.append(f"{name} {_money(b['equity'])} ({pct(b['since_start'], 1)}); today {pct(b['today'], 2)}; "
                     f"{b['n_long']} long / {b['n_short']} short, gross {int(round(100 * b['gross']))}%; long "
                     f"{_money(b['long'])}, short {_money(b['short'])}; cash {_money(b['cash'])} (idle "
                     f"{_money(b['idle'])} earns T-bills; short proceeds {_money(b['proceeds'])} earn nothing)")
    c = st.get("costs") or {}
    if c:
        lines.append("costs since the first trade: " + "; ".join(
            f"{'book' if k == 'stack' else 'control'} trading {_money(v['trading'])}, borrow {_money(v['borrow'])}, "
            f"bill charge {_money(v['bill'])}" for k, v in c.items()))
    else:
        lines.append("costs since the first trade: none yet")
    for s in st.get("sleeves") or []:
        lines.append(f"sleeves: {s}")
    if not st.get("sleeves"):
        lines.append("sleeves: no decision yet")
    lines.append(f"next open ({st.get('next_open_day') or '-'}): {st.get('next_open') or 'no change'}")
    ck = st.get("checks") or {}
    cc = st.get("clean") or {}
    lines.append(f"self-checks: clean sessions {cc.get('in_a_row', 0)} in a row ({cc.get('clean', 0)} of "
                 f"{cc.get('judged', 0)} since the first run); last exact replay {ck.get('replay_exact', '-')}; last "
                 f"stored replay {ck.get('replay_stored', '-')}; books reconcile {ck.get('reconcile', '-')}; engine "
                 f"{ck.get('engine', '-')}")
    dd = st.get("data") or {}
    lines.append(f"data: {dd.get('session', '-')}: {dd.get('keys_with_bar', '-')} of {dd.get('keys_wanted', '-')} stocks "
                 f"with a bar; signal funds {dd.get('funds', '-')} of 15; ^IRX to {dd.get('irx_last', '-')}; lists to "
                 f"{dd.get('lists_to', '-')} (own copy from {dd.get('own_from', '-')}); vendor check "
                 f"{dd.get('vendor', '-')}; revisions {dd.get('revisions', 0)} (last {dd.get('revision_last', '-')}); "
                 f"{dd.get('missing') or 'no price missing'}")
    kl = st.get("kill") or {}
    if kl.get("set"):
        lines.append(f"kill levels: drawdown {100 * kl.get('drawdown', 0.0):.1f}% (95% level {100 * kl['p95']:.1f}%, 99% "
                     f"level {100 * kl['p99']:.1f}%; from {kl.get('source')})")
    else:
        lines.append("kill levels: not set (no counted run yet)")
    lines.append(f"notice: below its control at {st.get('notice_below', 0)} of the last 12 month-ends")
    rs = st.get("restatements") or []
    if rs:
        r = rs[-1]
        lines.append(f"restatements: {len(rs)} (latest: {r['found']} {r['book']} {r['cause']} "
                     f"{100 * r['adjustment']:+.6f}%); the line says it from one cent up")
    else:
        lines.append("restatements: none")
    cd = st.get("control_draws") or {}
    lines.append(f"control draws: {cd.get('open', 0)} spells open, {cd.get('dropped', 0)} dropped since the start; "
                 f"generator state stored for {cd.get('state_for') or '-'}")
    for r in st.get("runs") or []:
        lines.append(f"last runs: {r}")
    if not st.get("runs"):
        lines.append("last runs: none")
    for i in st.get("incidents") or []:
        lines.append(f"incidents: {i}")
    if not st.get("incidents"):
        lines.append("incidents: none")
    if st.get("line"):
        lines.append(f"line: {st['line']}")
    return "\n".join(lines)
