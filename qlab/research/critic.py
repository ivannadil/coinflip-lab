"""The weekly critic (research/memory/README.md): Step 6 of the guide the owner sent on 2026-11-30. Once a week it
holds what each live bot actually did against what its own backtest said to expect, its coin-flip control and its
written stop rules, and writes the plain truth to research/reviews/review-<date>.md.

It never changes a bot (constitution 5: paper results are for monitoring and stopping, never for tuning). Its findings
go into the memory: a bot outside the range its backtest gave becomes a lesson, and anything worth testing later goes
into the improvement bank's watch lane by hand, where it waits for 60 sessions.
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from .. import config
from ..backtest import stats

MIN_SESSIONS = 5
N_BOOT = 4000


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


def _stock_rows(root: Path | None = None) -> list[dict]:
    """Every rule of the live stock bot (read only)."""
    from ..stockbot.bot import BotPaths, StockBot
    from ..stockbot.cli import PrintNotifier
    from ..stockbot.config import load
    from .memory import daily_returns
    cfg = load()
    paths = BotPaths(root) if root is not None else BotPaths.live()
    if not paths.state_db.exists():
        return []
    bot = StockBot(cfg, paths, PrintNotifier(), readonly=True)
    try:
        st = bot.status()
        out = []
        for r in cfg.rules:
            live = [float(m["ret"]) for m in bot.ledger.marks_of(r.id, "rule")]
            ctl = [float(m["ret"]) for m in bot.ledger.marks_of(r.id, "control")]
            try:
                hist, _ = daily_returns(r.id)
            except Exception:  # noqa: BLE001 - no stored series: the row says so
                hist = None
            out.append(stock_row(r.id, live, ctl, hist, st["stops"].get(r.id, []), st["live_twins"].get(r.id),
                                 st.get("clean")))
        return out
    finally:
        bot.close()


def line(r: dict) -> str:
    """One bot in words."""
    if r.get("kind") == "fund bot":
        from ..reports.daily import forward_line
        return forward_line(r)
    head = f"{r['id']} [stock bot, shadow]"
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


def review(when: str | None = None, funds=None, stocks=None) -> dict:
    when = when or date.today().isoformat()
    out = {"date": when, "rows": [], "errors": []}
    for name, get in (("fund bots", funds or fund_rows), ("stock bot", stocks or _stock_rows)):
        try:
            out["rows"] += get()
        except Exception as exc:  # noqa: BLE001 - one side failing must not hide the other
            out["errors"].append(f"{name}: {type(exc).__name__}: {str(exc)[:200]}")
    out["flagged"] = [r for r in out["rows"] if r.get("flags")]
    return out


def render(rv: dict) -> str:
    L = [f"# Weekly review, {rv['date']}", "",
         "PAPER. The critic holds each live bot against what its own backtest said to expect for a stretch this long, "
         "against its coin-flip control and against its written stop rules. It never changes a bot: decisions follow "
         "the written kill rules, and a changed bot is a new version that starts the whole pipeline again.", ""]
    L += ["## Each bot", ""] + [f"- {line(r)}" for r in rv["rows"]] + [""]
    if rv["flagged"]:
        L += ["## Needs a look", ""] + [f"- {r['id']}: {r['status']}" for r in rv["flagged"]] + [""]
    else:
        L += ["## Needs a look", "", "Nothing: every bot old enough to judge is inside the range its backtest gave.", ""]
    if rv["errors"]:
        L += ["## Could not be checked", ""] + [f"- {e}" for e in rv["errors"]] + [""]
    L += ["## How to read this", "",
          "A week is far too short to prove anything. The range is where the backtest put 90% of stretches this long; "
          "being outside it once is a reason to look, not to change the rule. A live result far above the range is "
          "suspected as a bug first.", ""]
    return "\n".join(L)


def write(rv: dict, root: Path | None = None) -> Path:
    """The review file, plus one lesson in the memory for each flagged bot."""
    from .memory import add_lesson
    base = Path(root) if root is not None else config.ROOT
    path = base / "research" / "reviews" / f"review-{rv['date']}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render(rv))
    for r in rv["flagged"]:
        add_lesson(r["id"], f"Weekly critic: {r['status']}.", f"research/reviews/{path.name}", rv["date"], root)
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
