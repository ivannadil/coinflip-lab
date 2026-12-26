"""The lab's memory (research/memory/README.md): one place to ask, before any new idea is proposed, "have we tried
this, what happened, in what kind of market, and what did we learn?"

It reads what the lab already records and never keeps a second copy of it:
  var/lab.db                  every idea, its status history, every trial (each counts) and every verdict
  research/hypotheses, research/drafts   the cards, with what each predicted before it ran
  research/reports/league-4   the stock rules' daily results by round
  research/bank/bank.yaml     the improvement bank (fixes, one-change ideas, watch items, evidence tests)
  research/reviews            the weekly critic's reviews
and adds two things of its own:
  research/memory/lessons.yaml        lessons, one entry each, with a date and a source
  research/memory/regimes/<id>.json   a result split by market regime (qlab/research/regime.py)

Reading the memory never opens a lockbox: a card whose lockbox look was not used is recomputed on data before
config.LOCKBOX_START only, and a recomputation of a counted baseline is not a new trial.

Loop v2 (research/drafts/loop-v2/BUILD-SPEC.md part A) adds three read-only actions, computed in
qlab/research/failures.py: `failures` (each failed card's group), `families` (G9's bar for a new card in each family)
and `scorecard` (the page the weekly sprint reads first).
"""
from __future__ import annotations

import argparse
import json
import sqlite3
from datetime import date
from pathlib import Path

import pandas as pd
import yaml

from .. import config


def _root(root: Path | None) -> Path:
    return Path(root) if root is not None else config.ROOT


def memory_dir(root: Path | None = None) -> Path:
    return _root(root) / "research" / "memory"


def _ro(db: Path | None) -> sqlite3.Connection:
    path = Path(db) if db is not None else config.DB_PATH
    if not path.exists():
        raise FileNotFoundError(f"no research ledger at {path}")
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=10)
    con.row_factory = sqlite3.Row
    return con


# ------------------------------------------------------------------ lessons
def load_lessons(root: Path | None = None) -> dict[str, list[dict]]:
    path = memory_dir(root) / "lessons.yaml"
    if not path.exists():
        return {}
    rows = (yaml.safe_load(path.read_text()) or {}).get("lessons") or []
    out: dict[str, list[dict]] = {}
    for r in rows:
        out.setdefault(str(r.get("id")), []).append(r)
    return out


def add_lesson(idea: str, text: str, source: str, when: str | None = None, root: Path | None = None) -> dict:
    """Append one lesson. Lessons are added, never edited: a later lesson can say an earlier one was wrong."""
    if not text.strip() or not source.strip():
        raise ValueError("a lesson needs its text and its source")
    path = memory_dir(root) / "lessons.yaml"
    entry = {"id": idea, "date": when or date.today().isoformat(), "source": source.strip(), "text": text.strip()}
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text("# What the lab has learned, one entry per lesson (research/memory/README.md). Append only.\n"
                        "lessons:\n")
    with path.open("a") as f:
        f.write(_entry_yaml(entry))
    return entry


def _entry_yaml(entry: dict) -> str:
    body = yaml.safe_dump([entry], sort_keys=False, allow_unicode=True, width=110)
    return "".join("  " + line + "\n" for line in body.splitlines())


# ------------------------------------------------------------------ records
def _bank(root: Path | None) -> list[dict]:
    path = _root(root) / "research" / "bank" / "bank.yaml"
    if not path.exists():
        return []
    return (yaml.safe_load(path.read_text()) or {}).get("entries") or []


def reviews_mentioning(idea: str, root: Path | None = None) -> list[str]:
    folder = _root(root) / "research" / "reviews"
    if not folder.exists():
        return []
    return [str(p.relative_to(_root(root))) for p in sorted(folder.glob("review-*.md")) if idea in p.read_text()]


def records(db: Path | None = None, root: Path | None = None) -> list[dict]:
    """One record per idea in the research ledger, with everything the lab knows about it."""
    con = _ro(db)
    try:
        hist: dict[str, list[dict]] = {}
        for r in con.execute("SELECT hyp_id, status, reason, at FROM status_history ORDER BY id"):
            hist.setdefault(r["hyp_id"], []).append({"status": r["status"], "reason": r["reason"], "at": r["at"]})
        trials: dict[str, list[dict]] = {}
        for r in con.execute("SELECT hyp_id, kind, label, metrics, started_at FROM trials ORDER BY id"):
            m = json.loads(r["metrics"]) if r["metrics"] else {}
            trials.setdefault(r["hyp_id"], []).append({
                "kind": r["kind"], "label": r["label"], "at": r["started_at"], "t": m.get("t_hac"),
                "sharpe": m.get("sharpe"), "sr_daily": m.get("sr_daily"),
                "mean_excess_annual": m.get("mean_excess_annual")})
        lockbox = {r["hyp_id"]: r["at"] for r in con.execute("SELECT hyp_id, at FROM lockbox_access")}
        verdicts: dict[str, dict] = {}
        for r in con.execute("SELECT hyp_id, stage, verdict, gates, at FROM verdicts ORDER BY id"):
            verdicts[r["hyp_id"]] = {"stage": r["stage"], "verdict": r["verdict"], "at": r["at"],
                                     "gates": json.loads(r["gates"]) if r["gates"] else []}
        hyps = con.execute("SELECT id, title, family, status, card_path FROM hypotheses ORDER BY id").fetchall()
    finally:
        con.close()
    lessons = load_lessons(root)
    bank = _bank(root)
    out = []
    for h in hyps:
        hid = h["id"]
        tr = trials.get(hid, [])
        ts = [x["t"] for x in tr if x["t"] is not None]
        hs = hist.get(hid, [])
        out.append({
            "id": hid, "title": h["title"], "family": h["family"], "status": h["status"], "card": h["card_path"],
            "decided_by": hs[-1]["reason"] if hs else "", "history": hs, "trials": len(tr), "trial_rows": tr,
            "best_t": max(ts) if ts else None, "lockbox": lockbox.get(hid), "verdict": verdicts.get(hid),
            "lessons": lessons.get(hid, []),
            "bank": [{k: e.get(k) for k in ("id", "lane", "status", "one_change", "question", "observed")}
                     for e in bank if str(e.get("rule")) == hid],
        })
    return out


def _card_text(card: str | None, root: Path | None) -> str:
    if not card:
        return ""
    path = _root(root) / card
    return path.read_text() if path.exists() else ""


def _plain(text: str) -> str:
    """Lower case, with hyphens, underscores and line breaks as single spaces: "lead_lag" is found by "lead lag"."""
    return " ".join(text.lower().replace("-", " ").replace("_", " ").split())


def search(words: list[str], status: str | None = None, family: str | None = None, db: Path | None = None,
           root: Path | None = None) -> list[dict]:
    """Ideas whose id, title, family, status, deciding reason, lessons or card text hold every word (or quoted phrase).
    Hyphens and underscores count as spaces."""
    words = [w for w in map(_plain, words) if w]
    hits = []
    for r in records(db, root):
        if status and not str(r["status"]).lower().startswith(status.lower()):
            continue
        if family and family.lower() not in str(r["family"]).lower():
            continue
        text = _plain(" ".join([r["id"], r["title"] or "", r["family"] or "", r["status"] or "", r["decided_by"] or ""]
                               + [str(x.get("text")) for x in r["lessons"]]))
        if all(w in text for w in words):
            hits.append({**r, "found_in": "record"})
        elif words and all(w in text + " " + _plain(_card_text(r["card"], root)) for w in words):
            hits.append({**r, "found_in": "card"})
    return sorted(hits, key=lambda r: r["found_in"] != "record")     # direct matches first, then card mentions


def find(idea: str, db: Path | None = None, root: Path | None = None) -> dict:
    for r in records(db, root):
        if r["id"] == idea:
            return r
    raise KeyError(f"{idea} is not in the research ledger")


# ------------------------------------------------------------------ results by regime
def daily_returns(idea: str, db: Path | None = None, root: Path | None = None) -> tuple[pd.Series, str]:
    """The idea's daily returns after costs, over cash, and where they came from. Never opens a lockbox."""
    base = _root(root)
    if idea.startswith("D"):
        parts = []
        for name in ("round1", "round2", "final"):
            f = base / "research" / "reports" / "league-4" / f"{name}_daily.csv"
            if f.exists():
                d = pd.read_csv(f, index_col=0, parse_dates=True)
                if idea in d.columns:
                    parts.append(d[idea].astype(float))
        if not parts:
            raise LookupError(f"no stored daily results for {idea}")
        s = pd.concat(parts).sort_index()
        return s[~s.index.duplicated(keep="last")], "league 4's stored results, every round it was scored in"
    if idea.startswith("H"):
        from ..backtest.engine import CostModel, run_backtest
        from ..strategies import incubator
        from . import cards
        from .runner import scored_panel
        rec = find(idea, db, root)
        card = cards.find(idea)
        strategy = incubator.make(card.meta["strategy"], card.meta.get("params") or {})
        if rec["lockbox"]:
            end, why = str(rec["lockbox"])[:10], f"through its one lockbox look on {str(rec['lockbox'])[:10]}"
        else:
            end = (pd.Timestamp(config.LOCKBOX_START) - pd.Timedelta(days=1)).date().isoformat()
            why = f"before {config.LOCKBOX_START} only (its lockbox was never opened)"
        strategy, panel = scored_panel(strategy, [], end)    # a history-reading card: its own scored window
        wn, wd = strategy.weights(panel)
        res = run_backtest(wn, wd, panel, CostModel())
        return res.daily_excess, f"the card's baseline recomputed by the engine, {why}; not a new trial"
    raise LookupError(f"no daily results are kept for {idea} (only H cards and league-4 D rules)")


def regimes(idea: str, save: bool = False, db: Path | None = None, root: Path | None = None) -> dict:
    from . import regime
    rets, source = daily_returns(idea, db, root)
    rets = rets[rets.index >= rets.ne(0).idxmax()] if rets.ne(0).any() else rets    # from its first position on
    labels = regime.spy_labels(end=str(rets.index[-1].date()))
    market = regime.spy_excess(end=str(rets.index[-1].date()))
    beta = regime.market_beta(rets, market)
    out = {"id": idea, "source": source, "first": str(rets.index[0].date()), "last": str(rets.index[-1].date()),
           "sessions": int(len(rets)), "definitions": regime.VERSION, "beta": beta,
           "rows": regime.breakdown(rets, labels, market, beta), "computed": date.today().isoformat()}
    if save:
        folder = memory_dir(root) / "regimes"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{idea}.json").write_text(json.dumps(out, indent=1) + "\n")
    return out


def saved_regimes(idea: str, root: Path | None = None) -> dict | None:
    path = memory_dir(root) / "regimes" / f"{idea}.json"
    return json.loads(path.read_text()) if path.exists() else None


# ------------------------------------------------------------------ the command
def _line(r: dict) -> str:
    t = f"best t {r['best_t']:+.2f}" if r["best_t"] is not None else "no t recorded"
    where = " (only its card mentions it)" if r.get("found_in") == "card" else ""
    return f"  {r['id']:6s} {r['status']:18s} {r['trials']:2d} trials, {t:16s} {r['title'][:90]}{where}"


def _num(x, fmt: str = "+.2f") -> str:
    return "n/a" if x is None else format(float(x), fmt)


def cmd_memory(args) -> int:
    from . import regime
    if args.action == "search":
        hits = search(args.words, args.status, args.family)
        if not hits:
            print("nothing in the memory matches: no idea like this has been recorded")
            return 0
        direct = sum(1 for r in hits if r["found_in"] == "record")
        print(f"{len(hits)} idea(s) in the memory match ({direct} directly, {len(hits) - direct} only in their card). "
              "A rejected idea is not proposed again unless you can say what has changed since; a changed rule is a "
              "new card with a new id.")
        for r in hits[:args.limit]:
            print(_line(r))
            print(f"         decided by: {r['decided_by'] or '(nothing yet)'}")
            for x in r["lessons"]:
                print(f"         lesson ({x.get('date')}, {x.get('source')}): {x.get('text')}")
        if len(hits) > args.limit:
            print(f"  ... and {len(hits) - args.limit} more (--limit)")
        return 0
    if args.action == "show":
        if not args.words:
            print("usage: qlab memory show ID")
            return 2
        r = find(args.words[0])
        print(f"{r['id']}: {r['title']}")
        print(f"  family {r['family']}; status {r['status']} ({r['decided_by'] or 'not decided'})")
        print(f"  card {r['card']}")
        print("  history: " + " -> ".join(f"{h['status']} ({h['at'][:10]})" for h in r["history"]))
        print(f"  trials: {r['trials']} (every run counts)" + "".join(
            f"\n    {x['at'][:10]} {x['kind']}/{x['label']}: t {_num(x['t'])}, Sharpe {_num(x['sharpe'])}"
            for x in r["trial_rows"]))
        print(f"  lockbox: {'used ' + str(r['lockbox'])[:10] if r['lockbox'] else 'never opened'}")
        v = r["verdict"]
        if v:
            failed = [g["gate"] + " " + g["name"] for g in v["gates"] if g.get("passed") is False]
            print(f"  last verdict: {v['stage']} {v['verdict']} ({v['at'][:10]})"
                  + (f"; failed {', '.join(failed)}" if failed else ""))
            for g in v["gates"]:
                if g.get("gate") == "G9":
                    print(f"  deflated Sharpe (G9): {g.get('value')} (needs {g.get('need')})")
        for x in r["lessons"]:
            print(f"  lesson ({x.get('date')}, {x.get('source')}): {x.get('text')}")
        for b in r["bank"]:
            print(f"  bank {b['id']} [{b['lane']}, {b['status']}]: {b.get('one_change') or b.get('question') or b.get('observed')}")
        reg = saved_regimes(r["id"])
        if reg:
            b = "" if reg.get("beta") is None else f"; it moves {reg['beta']:.2f} times SPY"
            print(f"  by market regime ({reg['source']}, {reg['first']} to {reg['last']}{b}):")
            print("\n".join(regime.format_rows(reg["rows"])))
        else:
            print(f"  by market regime: not computed (qlab memory regimes {r['id']} --save)")
        for path in reviews_mentioning(r["id"]):
            print(f"  review: {path}")
        return 0
    if args.action == "regimes":
        if not args.words:
            print("usage: qlab memory regimes ID [--save]")
            return 2
        out = regimes(args.words[0], save=args.save)
        b = "" if out["beta"] is None else f"; it moves {out['beta']:.2f} times SPY"
        print(f"{out['id']} by market regime: {out['source']}, {out['first']} to {out['last']} "
              f"({out['sessions']} sessions); {out['definitions']}{b}")
        print("\n".join(regime.format_rows(out["rows"])))
        print("Descriptive only: a rule that trades only in some regimes would be a new card on fresh data.")
        return 0
    if args.action == "lesson":
        if len(args.words) < 2 or not args.source:
            print('usage: qlab memory lesson ID "what we learned" --source "where it came from"')
            return 2
        e = add_lesson(args.words[0], " ".join(args.words[1:]), args.source)
        print(f"recorded: {e}")
        return 0
    if args.action in ("failures", "families", "scorecard"):    # loop v2 (qlab/research/failures.py); read only
        from . import failures
        return failures.run_action(args)
    return 2


def _iso_day(text: str) -> date:
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not a date: write it as YYYY-MM-DD") from None


def register(sub) -> None:
    m = sub.add_parser("memory", help="what the lab has tried, how it went, in what market, and what it learned")
    m.add_argument("action", choices=["search", "show", "regimes", "lesson", "failures", "families", "scorecard"])
    m.add_argument("words", nargs="*", help="search words; or an id (show, regimes); or an id and a lesson")
    m.add_argument("--status", help="search: only this status (prefix, e.g. REJECTED, SHADOW)")
    m.add_argument("--family", help="search: only this mechanism family")
    m.add_argument("--limit", type=int, default=25, help="search: show at most this many (default 25)")
    m.add_argument("--save", action="store_true", help="regimes: keep the split in research/memory/regimes")
    m.add_argument("--source", help="lesson: where it came from (a report, a review, the owner)")
    m.add_argument("--since", type=_iso_day,
                   help="failures: list only cards whose last status change is on or after this date (the counts stay "
                        "all-time); scorecard: the start of its first section (default 7 days ago). YYYY-MM-DD")
    m.add_argument("--ledger", help="failures, families, scorecard: the research ledger to read, opened read only "
                                    "(default var/lab.db)")
    m.add_argument("--write", help="scorecard: write the page to this path instead of printing it")
    m.set_defaults(fn=cmd_memory)
