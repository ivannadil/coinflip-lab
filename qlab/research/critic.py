"""The weekly critic (research/memory/README.md): Step 6 of the guide the owner sent on 2026-11-30. Once a week it
holds what each live bot actually did against what its own backtest said to expect, its coin-flip control and its
written stop rules, and writes the plain truth to research/reviews/review-<date>.md. PAPER only.

Every live bot has a row (loop v2, research/drafts/loop-v2/BUILD-SPEC.md part D):
  - the fund bots, through `qlab monitor`, and each rule of the stock bot (D09), as before;
  - the options bot's two baselines, O01 and O02, read with the options bot's own Ledger(path, readonly=True): the
    cycles closed, the sum of their leads over the delta-matched control, the card's noise per cycle when the bot's
    config states it, each kill rule (A, C, K, X, E, F) that is flagged, and the forward test's checkpoints;
  - the stack bot (card H043, REJECTED: forward evidence only), read with its own read-only Ledger, never through its
    lock: the sessions booked, the result since the start against its control, the kill-level warnings and the
    twelve-month notice; "not started" before its first booked session.
A bot whose ledger is absent or cannot be read still gets a row, which says so; the other rows still appear.

Checkpoints (research/bank/checkpoints.yaml, fixed on 2026-12-16 from each bot's written plan; no live result was
used): a bot's live record is read once every `look_every` sessions, counting its first live session as session 1 on
the exchange calendar (as the options bot's rule F counts), at most ten times. At a checkpoint the bot's line reads
"checkpoint N reached: the written plan asks the owner to decide; nothing changes by itself", until an answer for that
bot is dated on or after the checkpoint. A checkpoint only asks: the critic never changes a label, a stage, a ledger or
a bot, and never reopens a rejected card.

It never changes a bot (constitution 5: paper results are for monitoring and stopping, never for tuning). Its findings
go into the memory, research/memory/lessons.yaml:
  - No duplicates. A flagged bot gets the lesson "Weekly critic: <status>." only when the most recent "Weekly critic:"
    lesson for that id does not have the same text. A flag that repeats week after week is recorded once.
  - Answers count. An answer is a lesson for the same id whose text starts with "Answer:". Anyone records one with
    `qlab memory lesson ID "Answer: ..." --source ...`. `qlab memory scorecard` lists the critic's flags that have no
    later answer, and an answer dated on or after a checkpoint closes that checkpoint's question here.
Anything worth testing later goes into the improvement bank's watch lane by hand, where it waits for 60 sessions.
"""
from __future__ import annotations

import sqlite3
from datetime import date
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from .. import cal, config
from ..backtest import stats

MIN_SESSIONS = 5
N_BOOT = 4000
LOOKS_MAX = 10             # D09's plan: "at most ten checkpoints over ten years" (the options cards' checkpoints_max)
E_SESSIONS = 5             # kill rule E is read over the review's week: its last five sessions
STACK_ID = "stackbot_H043"
CHECKPOINTS = Path("research") / "bank" / "checkpoints.yaml"
REACHED = "checkpoint {n} reached: the written plan asks the owner to decide; nothing changes by itself"


def band(history: np.ndarray, n: int, n_boot: int = N_BOOT, seed: int = 29) -> dict:
    """What the backtest says a stretch of n sessions looks like: block-bootstrapped compound returns of its own daily
    series (as `qlab monitor` does for the fund bots)."""
    rng = np.random.default_rng(seed)
    x = np.asarray(history, dtype=float)
    out = np.empty(n_boot)
    for b in range(n_boot):
        idx = stats.stationary_bootstrap_indices(len(x), 10.0, rng)[:n]
        out[b] = float(np.prod(1.0 + x[idx]) - 1.0)
    return {"p5": float(np.percentile(out, 5)), "p50": float(np.percentile(out, 50)),
            "p95": float(np.percentile(out, 95)), "draws": out}


def stock_row(rule: str, live: list[float], control: list[float], backtest: pd.Series | None, stops: list[str],
              twins: dict | None = None, clean: dict | None = None) -> dict:
    """One stock-bot rule's week: its live result since the start against its backtest's range for that many sessions,
    against its coin-flip control, and its stop rules."""
    n = len(live)
    row = {"id": rule, "kind": "stock bot", "sessions": n, "stops": list(stops or []), "twins": twins or {},
           "clean": clean or {}}
    if n == 0:
        row["status"] = "no sessions yet"
        return row
    got = float(np.prod(1.0 + np.asarray(live)) - 1.0)
    ctl = float(np.prod(1.0 + np.asarray(control)) - 1.0) if control else None
    row.update({"realised": got, "control": ctl, "vs_control": None if ctl is None else got - ctl})
    if n < MIN_SESSIONS or backtest is None or not len(backtest):
        row["status"] = f"too early to judge: {n} session(s) (need {MIN_SESSIONS})" if n < MIN_SESSIONS else \
            "no backtest series to compare with"
        return row
    b = band(backtest.to_numpy(), n)
    row.update({"expected_p5": b["p5"], "expected_p50": b["p50"], "expected_p95": b["p95"],
                "percentile_vs_backtest": float((b["draws"] < got).mean() * 100.0)})
    flags = []
    if got < b["p5"]:
        flags.append("below the 5th percentile of its backtest for a stretch this long")
    if got > b["p95"]:
        flags.append("above the 95th percentile of its backtest: suspect a bug or luck before celebrating")
    flags += [f"stop rule: {s}" for s in stops or []]
    row["flags"] = flags
    row["status"] = "inside the range its backtest gave" if not flags else "; ".join(flags)
    return row


def fund_rows(check_all=None) -> list[dict]:
    if check_all is None:
        from .monitor import check_all
    rows = []
    for r in check_all():
        rows.append({**r, "kind": "fund bot"})
    return rows


def _where(path: Path) -> str:
    """A path as the operator knows it: relative to the lab's root when it is inside it."""
    try:
        return str(Path(path).resolve().relative_to(Path(config.ROOT).resolve()))
    except ValueError:
        return str(path)


def _err(exc: BaseException) -> str:
    return f"{type(exc).__name__}: {' '.join(str(exc).split())[:160]}"


def _unread(bot_id: str, kind: str, why: str, **extra) -> dict:
    """The row of a bot that could not be read: it says why and is listed under "Could not be checked"."""
    return {"id": bot_id, "kind": kind, "status": why, "unreadable": True, "sessions": 0, **extra}


def _stock_rows(root: Path | None = None) -> list[dict]:
    """Every rule of the live stock bot (read only). A ledger that is absent or cannot be read gives a row per rule
    that says so."""
    from ..stockbot.bot import BotPaths, StockBot
    from ..stockbot.cli import PrintNotifier
    from ..stockbot.config import load
    from .memory import daily_returns
    cfg = load()
    paths = BotPaths(root) if root is not None else BotPaths.live()
    if not paths.state_db.exists():
        return [_unread(r.id, "stock bot", f"its ledger is absent ({_where(paths.state_db)})") for r in cfg.rules]
    try:
        bot = StockBot(cfg, paths, PrintNotifier(), readonly=True)
    except sqlite3.Error as exc:
        return [_unread(r.id, "stock bot", f"its ledger could not be read ({_where(paths.state_db)}: {_err(exc)})")
                for r in cfg.rules]
    try:
        try:
            st = bot.status()
        except sqlite3.Error as exc:
            return [_unread(r.id, "stock bot", f"its ledger could not be read ({_where(paths.state_db)}: "
                                               f"{_err(exc)})") for r in cfg.rules]
        out = []
        for r in cfg.rules:
            live = [float(m["ret"]) for m in bot.ledger.marks_of(r.id, "rule")]
            ctl = [float(m["ret"]) for m in bot.ledger.marks_of(r.id, "control")]
            try:
                hist, _ = daily_returns(r.id)
            except Exception:  # noqa: BLE001 - no stored series: the row says so
                hist = None
            out.append({**stock_row(r.id, live, ctl, hist, st["stops"].get(r.id, []), st["live_twins"].get(r.id),
                                    st.get("clean")), "stage": st["stage"]})
        return out
    finally:
        bot.close()


# ====================================================================================================== the options bot
def _week(when, n: int = E_SESSIONS) -> list[str]:
    """The last n sessions up to `when` (inclusive), as dates."""
    day = pd.Timestamp(when if when is not None else date.today()).normalize()
    return [f"{s:%Y-%m-%d}" for s in _sessions(day - pd.Timedelta(days=3 * n + 10), day)[-n:]]


def _kill_text(rule: str, level: str) -> str:
    """A kill-rule level of the options bot in words that stay the same while it lasts (so a repeat is no new lesson):
    rule is A, C60, C252, K or X (the ledger's flag kill:<book>:<rule>:<level>), level flag or review."""
    over = f" over {rule[1:]} sessions" if rule[1:].isdigit() else ""
    return f"kill rule {rule[:1]}{over}: " + ("flagged" if level == "flag" else "asks the owner to decide")


def options_row(card, led, stage: str = "shadow", when=None, raw: dict | None = None) -> dict:
    """One options-bot baseline (O01 or O02) from its own ledger, read only: its cycles and the sum of their leads over
    the delta-matched control, the kill rules flagged (A, C, K, X from the bot's own flags; E from the review week's
    sessions that are not clean; F and A's suspension from its suspension flag and its recorded checkpoints), and the
    forward test's recorded checkpoints."""
    cyc = led.cycles(card.id)
    leads = [float(c["lead"]) for c in cyc]
    noise = (raw or {}).get("noise_per_cycle", getattr(card, "noise_per_cycle", None))
    row = {"id": card.id, "kind": "options bot", "stage": stage, "label": card.label, "cycles": len(cyc),
           "lead_sum": float(sum(leads)) if leads else None, "noise_per_cycle": noise,
           "clean": led.clean_counts()}
    flags = []
    active = sorted(name for name, v in led.flags(f"kill:{card.id}:").items() if v)
    order = {"A": 0, "C": 1, "K": 2, "X": 3}
    for name in sorted(active, key=lambda n: (order.get(n.split(":")[2][:1], 9), n)):
        _, _, rule, level = name.split(":")
        flags.append(_kill_text(rule, level))
    bad = [s for s in _week(when) if (rec := led.session_record(s)) is not None and not rec["clean"]]
    if bad:
        flags.append("kill rule E: not clean on " + ", ".join(bad))
    sus = led.get_flag(f"suspended:{card.id}")
    recorded = led.checkpoints(card.id)
    if sus:
        why = str(sus.get("why") or "")
        rule = "F" if why.startswith("kill rule F") else "A" if why.startswith("kill rule A") else "?"
        flags.append(f"kill rule {rule}: suspended since {sus.get('session')}, exits only until the owner restarts it")
    elif any(c["result"] == "retire" for c in recorded):
        flags.append("kill rule F: a retire condition at a checkpoint; the owner decides")
    row["recorded_checkpoints"] = [{"number": c["number"], "session": c["session"], "t": c["t"],
                                    "result": c["result"]} for c in recorded]
    row["flags"] = flags
    row["status"] = "; ".join(flags) if flags else "no kill rule flagged"
    return row


def _options_rows(root: Path | None = None, when=None, cfg=None) -> list[dict]:
    """The options bot's baselines (read only, with its own Ledger(path, readonly=True); nothing is written)."""
    from ..optionsbot.bot import BotPaths
    from ..optionsbot.config import OptionsBotConfigError, load
    from ..optionsbot.ledger import Ledger
    try:
        cfg = cfg if cfg is not None else load()
    except (OptionsBotConfigError, OSError) as exc:
        return [_unread("optionsbot", "options bot", f"its config could not be read ({_err(exc)})")]
    if not cfg.cards:
        return [{"id": "optionsbot", "kind": "options bot", "stage": cfg.stage, "sessions": 0,
                 "status": "no cards in config/optionsbot.yaml: the bot is idle"}]
    db = (BotPaths(Path(root)) if root is not None else BotPaths.live()).state_db

    def unread(why: str) -> list[dict]:
        return [_unread(c.id, "options bot", why, stage=cfg.stage, label=c.label) for c in cfg.cards]
    if not db.exists():
        return unread(f"its ledger is absent ({_where(db)})")
    try:
        led = Ledger(db, readonly=True)
    except sqlite3.Error as exc:
        return unread(f"its ledger could not be read ({_where(db)}: {_err(exc)})")
    raw = {str(i.get("id")): i for i in (cfg.raw.get("cards") or []) if isinstance(i, dict)}
    try:
        rows = []
        for c in cfg.cards:
            try:
                rows.append(options_row(c, led, cfg.stage, when, raw.get(c.id)))
            except sqlite3.Error:
                raise
            except Exception as exc:  # noqa: BLE001 - one card's odd record never hides the other card's row
                rows.append(_unread(c.id, "options bot", f"its record could not be read ({_where(db)}: "
                                    f"{type(exc).__name__}: {_err(exc)})", stage=cfg.stage, label=c.label))
        return rows
    except sqlite3.Error as exc:                     # a damaged file opens, then fails on its first read
        return unread(f"its ledger could not be read ({_where(db)}: {_err(exc)})")
    finally:
        led.close()


# ====================================================================================================== the stack bot
def _num(x) -> float | None:
    try:
        return None if x is None else float(x)
    except (TypeError, ValueError):
        return None


def stack_row(led, base: dict | None = None) -> dict:
    """The stack bot from its own read-only ledger: the sessions booked, the result since its first trade against its
    control, the drawdown against the counted run's kill levels, and the twelve-month notice. A warning is the bot's
    own flag, or the same test on its marks when the flag is not set (the stricter of the two)."""
    from ..stackbot import checks
    from ..stackbot import clock as stack_clock
    from ..stackbot.messages import REASONS
    meta = led.meta()
    ms = led.marks("stack")
    mc = {m["session"]: m for m in led.marks("control")}
    row = {"id": STACK_ID, "kind": "stack bot", "stage": "shadow", "label": "UNPROVEN", **(base or {}),
           "sessions": len(ms), "first_run": meta.get("first_run"), "since": meta.get("first_trade")}
    if meta.get("positions_only") == "1":
        row["status"] = "positions only: no money path to judge"
        return row
    if not ms:
        first = f" (its first run was {meta['first_run']}; nothing is booked before the next open)" \
            if meta.get("first_run") else ""
        row["status"] = f"not started: no session booked yet{first}"
        return row
    last = ms[-1]
    ctl = mc.get(last["session"])
    got = float(last["total_return"])
    other = None if ctl is None else float(ctl["total_return"])
    dd = checks.drawdown([m["daily_net"] for m in ms])
    p95, p99 = _num(meta.get("kill_p95")), _num(meta.get("kill_p99"))
    marked = led.flags()
    warn = []
    if marked.get("kill_p99") or (p99 is not None and dd >= p99 - 1e-15):
        warn.append("kill level: past the counted run's 99% one-year drawdown level; a review is due")
    elif marked.get("kill_p95") or (p95 is not None and dd >= p95 - 1e-15):
        warn.append("kill level: past the counted run's 95% one-year drawdown level; a review is due")
    by_day = {m["session"]: m for m in ms}
    records = [(s, by_day[s]["e_close"] < mc[s]["e_close"]) for s in sorted(by_day)
               if s in mc and stack_clock.is_month_end(s)]
    on, below = checks.notice(records)
    if on or marked.get("notice"):
        warn.append("the twelve-month notice: " + REASONS["WARN_NOTICE"])
    row.update({"realised": got, "control": other, "vs_control": None if other is None else got - other,
                "last_session": last["session"], "drawdown": dd, "kill_p95": p95, "kill_p99": p99,
                "notice_below": below, "flags": warn})
    row["status"] = "; ".join(warn) if warn else "no kill-level warning and no notice"
    return row


def _stack_rows(root: Path | None = None, db: Path | None = None) -> list[dict]:
    """The stack bot (read only, with its own Ledger(path, readonly=True); its lock is never touched). Its label comes
    from var/lab.db, opened read-only by the bot's own checks.label()."""
    from ..stackbot import checks
    from ..stackbot.ledger import Ledger
    path = (Path(root) if root is not None else config.VAR / "stackbot") / "state.db"
    lab, research = checks.label(db)
    base = {"stage": "shadow", "label": lab, "research_status": research}
    if not path.exists():
        return [_unread(STACK_ID, "stack bot", f"its ledger is absent ({_where(path)})", **base)]
    try:
        led = Ledger(path, readonly=True)
    except sqlite3.Error as exc:
        return [_unread(STACK_ID, "stack bot", f"its ledger could not be read ({_where(path)}: {_err(exc)})", **base)]
    try:
        return [stack_row(led, base)]
    except sqlite3.Error as exc:
        return [_unread(STACK_ID, "stack bot", f"its ledger could not be read ({_where(path)}: {_err(exc)})", **base)]
    except Exception as exc:  # noqa: BLE001 - an odd record becomes this row's words, never a stopped review
        return [_unread(STACK_ID, "stack bot", f"its record could not be read ({_where(path)}: "
                        f"{type(exc).__name__}: {_err(exc)})", **base)]
    finally:
        led.close()


# ====================================================================================================== checkpoints
@lru_cache(maxsize=1)
def _xnys():
    """The same exchange calendar as qlab.cal (XNYS), built far enough ahead for ten yearly checkpoints: qlab.cal's own
    copy reaches only about a year past today."""
    import exchange_calendars as xcals
    return xcals.get_calendar("XNYS", start="2000-01-01", end=f"{pd.Timestamp.today().year + 15}-12-31")


def _sessions(first, last) -> pd.DatetimeIndex:
    """The sessions from `first` to `last`, both included: qlab.cal's, or the same calendar further ahead."""
    first, last = pd.Timestamp(first).normalize(), pd.Timestamp(last).normalize()
    if last < first:
        return pd.DatetimeIndex([])
    known = cal.sessions(first, "2200-01-01")           # every session qlab.cal knows from `first` (it stops there)
    if len(known) and last <= known[-1]:
        return known[known <= last]
    c = _xnys()
    if last > c.last_session.tz_localize(None):
        raise ValueError(f"{last.date()} is past the exchange calendar's end ({c.last_session.date()})")
    return pd.DatetimeIndex(c.sessions_in_range(first, last)).tz_localize(None)


def _nth(first, k: int) -> str:
    """The date of session number k, counting `first` as session 1."""
    first = pd.Timestamp(first).normalize()
    days = _sessions(first, first + pd.Timedelta(days=int(k * 1.6) + 40))
    return f"{days[k - 1]:%Y-%m-%d}"


def _answered(entries: list[dict], since: str) -> str | None:
    """The latest date of a lesson starting "Answer:" dated on or after `since`, or None."""
    dates = [str(x.get("date")) for x in entries if str(x.get("text") or "").lstrip().startswith("Answer:")
             and str(x.get("date") or "") >= since]
    return max(dates) if dates else None


def _schedule(e: dict, day: pd.Timestamp, lessons: dict) -> dict:
    if not isinstance(e, dict) or not str(e.get("id") or "").strip():
        raise ValueError("each bot in research/bank/checkpoints.yaml needs an id")
    bid = str(e["id"]).strip()
    row = {"id": bid, "plan": e.get("plan"), "proven_p": e.get("proven_p"), "note": e.get("note"),
           "first_live_session": None, "look_every": None, "sessions": None, "reached": 0, "reached_session": None,
           "reached_date": None, "answered": None, "asks_owner": False, "next": None, "next_session": None,
           "next_date": None, "sessions_to_next": None}
    if e.get("first_live_session") is None or e.get("look_every") is None:
        row["line"] = f"{bid}: no schedule in {CHECKPOINTS} (its plan: {row['plan']})"
        return row
    first = pd.Timestamp(str(e["first_live_session"])).normalize()
    if first not in _sessions(first, first):
        raise ValueError(f"{bid}: first_live_session {first.date()} is not a session")
    every = int(e["look_every"])
    if every <= 0:
        raise ValueError(f"{bid}: look_every must be a positive number of sessions")
    n = len(_sessions(first, day))
    reached = min(n // every, LOOKS_MAX)
    nxt = reached + 1 if reached < LOOKS_MAX else None
    row.update({"first_live_session": f"{first:%Y-%m-%d}", "look_every": every, "sessions": n, "reached": reached,
                "next": nxt})
    if reached:
        row["reached_session"] = reached * every
        row["reached_date"] = _nth(first, reached * every)
        row["answered"] = _answered(lessons.get(bid, []), row["reached_date"])
        row["asks_owner"] = row["answered"] is None
    if nxt:
        row.update({"next_session": nxt * every, "next_date": _nth(first, nxt * every),
                    "sessions_to_next": nxt * every - n})
    row["line"] = _schedule_line(row)
    return row


def _schedule_line(c: dict) -> str:
    head = (f"{c['id']}: {c['sessions']} session(s) since its first live session ({c['first_live_session']})"
            if c["sessions"] else f"{c['id']}: its first live session is {c['first_live_session']}")
    parts = [head]
    if c["reached"] and c["asks_owner"]:
        parts.append(REACHED.format(n=c["reached"]) + f" (session {c['reached_session']}, {c['reached_date']})")
    elif c["reached"]:
        parts.append(f"checkpoint {c['reached']} reached on {c['reached_date']}; the owner's answer is recorded "
                     f"({c['answered']})")
    parts.append(f"next: checkpoint {c['next']} at session {c['next_session']}, {c['next_date']} (in "
                 f"{c['sessions_to_next']} session(s))" if c["next"] else f"all {LOOKS_MAX} checkpoints are past")
    if c["proven_p"] is not None:
        parts.append(f"\"proven\" needs the live twins p-value at or below {float(c['proven_p']):g}")
    elif c.get("note"):
        parts.append(str(c["note"]))
    return "; ".join(parts) + (f" (plan: {c['plan']})" if c.get("plan") else "")


def checkpoints(today=None, root: Path | None = None, lessons: dict | None = None, path: Path | None = None
                ) -> list[dict]:
    """Every bot's checkpoints from research/bank/checkpoints.yaml, as of `today` (default: today). For each bot: the
    sessions so far (its first live session is session 1; today counts when it is a session), the latest checkpoint
    reached and its date, whether it still asks the owner (no answer dated on or after it), and the next checkpoint's
    session number, its date on the exchange calendar and the sessions left until it. Reads only."""
    base = Path(root) if root is not None else config.ROOT
    path = Path(path) if path is not None else base / CHECKPOINTS
    if not path.exists():
        raise FileNotFoundError(f"no checkpoint file at {_where(path)}")
    doc = yaml.safe_load(path.read_text()) or {}
    bots = doc.get("bots") if isinstance(doc, dict) else None
    if not isinstance(bots, list):
        raise ValueError(f"{path.name} has no list of bots")
    if lessons is None:
        from .memory import load_lessons
        lessons = load_lessons(root)
    day = pd.Timestamp(today if today is not None else date.today()).tz_localize(None).normalize()
    return [_schedule(e, day, lessons) for e in bots]


def _attach(rows: list[dict], points: list[dict]) -> None:
    """Each row's checkpoint; a checkpoint that still asks the owner is a flag, added to the row's status."""
    by_id = {c["id"]: c for c in points}
    for r in rows:
        c = by_id.get(r.get("id"))
        if c is None:
            continue
        r["checkpoint"] = c
        if c.get("asks_owner"):
            text = REACHED.format(n=c["reached"])
            r["flags"] = list(r.get("flags") or []) + [text]
            r["status"] = f"{r['status']}; {text}" if r.get("status") else text


# ====================================================================================================== the review
def _options_line(r: dict) -> str:
    tag = ", ".join(x for x in ("options bot", r.get("stage") or "shadow", r.get("label")) if x)
    head = f"{r['id']} [{tag}]"
    if r.get("unreadable") or "cycles" not in r:
        return f"{head}: {r['status']}"
    parts = ["no cycles yet" if not r["cycles"] else
             f"{r['cycles']} cycle(s) closed; its cycle leads over its delta-matched control sum to {r['lead_sum']:+.2%}"]
    if r.get("noise_per_cycle") is not None:
        parts.append(f"the card's noise per cycle, as its config states it: {r['noise_per_cycle']}")
    parts.append(r["status"])
    rec = r.get("recorded_checkpoints") or []
    if rec:
        x = rec[-1]
        t = "n/a" if x["t"] is None else f"{float(x['t']):.2f}"
        parts.append(f"forward test: checkpoint {x['number']} recorded on {x['session']} (t {t}, {x['result']})")
    c = r.get("checkpoint")
    if c and c.get("next"):
        parts.append(f"next checkpoint {c['next']} at session {c['next_session']} ({c['next_date']})")
    return f"{head}: " + "; ".join(parts)


def _stack_line(r: dict) -> str:
    card = f"card H043 {r['research_status']}" if r.get("research_status") else "card H043"
    head = f"{r['id']} [stack bot, {r.get('stage') or 'shadow'}, {r.get('label') or 'UNPROVEN'}; {card}, forward " \
           "evidence only]"
    if r.get("realised") is None:
        return f"{head}: {r['status']}"
    parts = [f"{r['sessions']} session(s) booked since {r['since']} (last {r['last_session']})"]
    if r.get("vs_control") is None:
        parts.append(f"since start {r['realised']:+.2%}; no control mark for that session")
    else:
        way = "better" if r["vs_control"] >= 0 else "worse"
        parts.append(f"since start {r['realised']:+.2%} vs its control {r['control']:+.2%}, so "
                     f"{abs(r['vs_control']):.2%} {way}")
    lv = "" if r.get("kill_p95") is None or r.get("kill_p99") is None else \
        f" (the counted run's one-year kill levels: 95% at {r['kill_p95']:.1%}, 99% at {r['kill_p99']:.1%})"
    parts.append(f"{r['drawdown']:.1%} below its peak{lv}")
    parts.append(f"behind its control at {r['notice_below']} of the last 12 month-ends")
    parts.append(r["status"])
    c = r.get("checkpoint")
    if c and c.get("next"):
        parts.append(f"next checkpoint {c['next']} at session {c['next_session']} ({c['next_date']})")
    return f"{head}: " + "; ".join(parts)


def line(r: dict) -> str:
    """One bot in words."""
    if r.get("kind") == "fund bot":
        from ..reports.daily import forward_line
        return forward_line(r)
    if r.get("kind") == "options bot":
        return _options_line(r)
    if r.get("kind") == "stack bot":
        return _stack_line(r)
    head = f"{r['id']} [stock bot, {r.get('stage') or 'shadow'}]"
    if r.get("realised") is None:
        return f"{head}: {r['status']}"
    vs = "" if r.get("vs_control") is None else (f"; its coin-flip control {r['control']:+.2%}, so "
                                                 f"{r['vs_control']:+.2%} better" if r["vs_control"] >= 0 else
                                                 f"; its coin-flip control {r['control']:+.2%}, so "
                                                 f"{-r['vs_control']:.2%} worse")
    rng = "" if r.get("expected_p5") is None else (f"; its backtest gives {r['expected_p5']:+.1%} to "
                                                   f"{r['expected_p95']:+.1%} for {r['sessions']} sessions "
                                                   f"(this is its {r['percentile_vs_backtest']:.0f}th percentile)")
    return f"{head}: {r['realised']:+.2%} over {r['sessions']} sessions{vs}{rng}; {r['status']}"


def review(when: str | None = None, funds=None, stocks=None, options=None, stack=None, schedule=None,
           root: Path | None = None) -> dict:
    """Every live bot's row, its checkpoints and what needs a look. Each source is a callable returning rows (the
    defaults read the live bots, read-only); one source failing never hides the others. `schedule` returns the
    checkpoints (default: checkpoints(when) from research/bank/checkpoints.yaml under `root`)."""
    when = when or date.today().isoformat()
    out = {"date": when, "rows": [], "errors": [], "checkpoints": []}
    sources = (("fund bots", funds or fund_rows), ("stock bot", stocks or _stock_rows),
               ("options bot", options or (lambda: _options_rows(when=when))), ("stack bot", stack or _stack_rows))
    for name, get in sources:
        try:
            out["rows"] += get()
        except Exception as exc:  # noqa: BLE001 - one side failing must not hide the other
            out["errors"].append(f"{name}: {type(exc).__name__}: {str(exc)[:200]}")
    out["errors"] += [f"{r['id']}: {r['status']}" for r in out["rows"] if r.get("unreadable")]
    try:
        out["checkpoints"] = list((schedule or (lambda: checkpoints(when, root)))())
    except Exception as exc:  # noqa: BLE001 - the rows still appear
        out["errors"].append(f"checkpoints: {type(exc).__name__}: {str(exc)[:200]}")
    _attach(out["rows"], out["checkpoints"])
    out["flagged"] = [r for r in out["rows"] if r.get("flags")]
    return out


def render(rv: dict) -> str:
    L = [f"# Weekly review, {rv['date']}", "",
         "PAPER. The critic holds each live bot against what its own backtest said to expect for a stretch this long, "
         "against its coin-flip control and against its written stop rules. It never changes a bot: decisions follow "
         "the written kill rules, and a changed bot is a new version that starts the whole pipeline again.", ""]
    L += ["## Each bot", ""] + [f"- {line(r)}" for r in rv["rows"]] + [""]
    L += ["## Checkpoints", "",
          "Fixed in advance in `research/bank/checkpoints.yaml`: each bot's live record is judged only at these "
          "checkpoints, counted in sessions from its first live session, at most ten. A checkpoint only asks the owner "
          "to decide; it never changes a label, a stage or a bot by itself.", ""]
    L += [f"- {c['line']}" for c in rv.get("checkpoints") or []] or ["None listed."]
    L += [""]
    if rv["flagged"]:
        L += ["## Needs a look", ""] + [f"- {r['id']}: {r['status']}" for r in rv["flagged"]] + [""]
    else:
        L += ["## Needs a look", "", "Nothing: every bot old enough to judge is inside the range its backtest gave, no "
              "kill rule or warning is flagged and no checkpoint is waiting for the owner.", ""]
    if rv["errors"]:
        L += ["## Could not be checked", ""] + [f"- {e}" for e in rv["errors"]] + [""]
    L += ["## How to read this", "",
          "A week is far too short to prove anything. The range is where the backtest put 90% of stretches this long; "
          "being outside it once is a reason to look, not to change the rule. A live result far above the range is "
          "suspected as a bug first.", ""]
    return "\n".join(L)


def _same(a, b) -> bool:
    return " ".join(str(a).split()) == " ".join(str(b).split())


def last_critic_text(entries: list[dict]) -> str | None:
    """The text of the most recent "Weekly critic:" lesson among one id's lessons (by date, then by order in the file;
    the file is append-only), or None."""
    found = [(str(x.get("date") or ""), i, str(x.get("text") or "")) for i, x in enumerate(entries)
             if str(x.get("text") or "").lstrip().startswith("Weekly critic:")]
    return max(found)[2] if found else None


def write(rv: dict, root: Path | None = None) -> Path:
    """The review file, plus one lesson in the memory for each flagged bot, unless the most recent "Weekly critic:"
    lesson for that bot already has the same text."""
    from .memory import add_lesson, load_lessons
    base = Path(root) if root is not None else config.ROOT
    path = base / "research" / "reviews" / f"review-{rv['date']}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render(rv))
    lessons = load_lessons(root)
    for r in rv["flagged"]:
        text = f"Weekly critic: {r['status']}."
        if _same(last_critic_text(lessons.get(r["id"], [])) or "", text):
            continue
        entry = add_lesson(r["id"], text, f"research/reviews/{path.name}", rv["date"], root)
        lessons.setdefault(r["id"], []).append(entry)
    return path


def cmd_critic(args) -> int:
    rv = review(args.date)
    print(render(rv))
    if args.write:
        print(f"written: {write(rv)}")
    if args.send:
        from ..stockbot.runner import live_notifier
        body = "\n".join(line(r) for r in rv["rows"])[:3500]
        title = f"Weekly review, {rv['date']}: " + (f"{len(rv['flagged'])} bot(s) need a look" if rv["flagged"]
                                                     else "nothing outside its range")
        live_notifier().send("WARNING" if rv["flagged"] else "INFO", title, body)
    return 0


def register(sub) -> None:
    c = sub.add_parser("critic", help="the weekly review: each live bot against its backtest, its control and its stops")
    c.add_argument("--date", help="the review's date (default today)")
    c.add_argument("--write", action="store_true", help="save research/reviews/review-<date>.md and its lessons")
    c.add_argument("--send", action="store_true", help="post the summary to the lab's Discord channel")
    c.set_defaults(fn=cmd_critic)
