"""Summarise one or two runs of repro_year_end.py (research/drafts/d09-year-end/NOTE.md). Reads only their JSON.

    python compare_runs.py BEFORE.json [AFTER.json]

One run: a line per session (each phase's status, why DECIDE failed closed, clean or not, buys and sells, holdings,
paper orders and parity, alerts). Two runs: the same for each, then, session by session, whether D09's decisions,
its two books' targets and marks, the session's record and the paper orders are byte-identical.
"""
from __future__ import annotations

import json
import sys


def _short(text, n=110):
    text = "" if text is None else str(text)
    return text if len(text) <= n else text[:n - 3] + "..."


def summary(run: dict) -> list[str]:
    out = [f"code {run['code']}, {run['seconds']:.0f} s, {run['fake_calls']} fake Alpaca calls"]
    for s in run["sessions"]:
        ph = s["phases"]
        status = " ".join(f"{k[:5]}={(v or {}).get('status', '-')}"
                          + (f"x{v['attempts']}" if v and v.get("attempts", 0) > 1 else "") for k, v in ph.items())
        dec = (ph.get("DECIDE") or {}).get("detail") or {}
        rule = [d for d in s["decisions"] if d[0] == "rule"]
        buys = [d[1] for d in rule if d[2] == "buy"]
        sells = [d[1] for d in rule if d[2] == "sell"]
        held = len([k for k, v in s["targets"]["rule"].items() if v[1] > 0])
        paper = s.get("paper") or {}
        parity = paper.get("parity_rows")
        out.append(f"{s['session']}  {status}  clean={s['clean']}  held={held} buys={len(buys)} sells={len(sells)}  "
                   f"paper orders={len(paper.get('orders') or [])} parity={parity}")
        if dec.get("fail_closed"):
            out.append(f"    DECIDE failed closed: {_short(dec['fail_closed'], 160)}")
        for name in ("CLOSE_BOOK", "CHECK"):
            d = (ph.get(name) or {}).get("detail") or {}
            if d.get("error"):
                out.append(f"    {name} error: {_short(d['error'], 160)}")
        if s["why"]:
            out.append(f"    not clean: {_short('; '.join(s['why']), 200)}")
        for a in s.get("alerts") or []:
            out.append(f"    alert {a['severity']}: {_short(a['title'], 120)}")
        if sells:
            out.append(f"    sold: {', '.join(sells)}; reasons: "
                       f"{_short('; '.join(sorted({d[4] for d in rule if d[2] == 'sell'})), 160)}")
    out.append(f"stage events: {run.get('stage_events')}")
    out.append(f"incidents: {[(i['session'], i['cause']) for i in run.get('incidents') or []]}")
    out.append(f"clean counts: {run.get('clean_counts')}")
    return out


def same(a: dict, b: dict) -> list[str]:
    """The parts of one session's record that differ between two runs (empty: byte-identical)."""
    diff = []
    for part in ("decisions", "targets", "marks", "clean", "why"):
        if json.dumps(a[part], sort_keys=True) != json.dumps(b[part], sort_keys=True):
            diff.append(part)
    if json.dumps((a.get("paper") or {}).get("orders"), sort_keys=True) != \
            json.dumps((b.get("paper") or {}).get("orders"), sort_keys=True):
        diff.append("paper orders")
    return diff


def main(argv) -> int:
    runs = [json.loads(open(p).read()) for p in argv[1:]]
    for p, run in zip(argv[1:], runs):
        print(f"== {p}")
        print("\n".join(summary(run)))
    if len(runs) == 2:
        a = {s["session"]: s for s in runs[0]["sessions"]}
        b = {s["session"]: s for s in runs[1]["sessions"]}
        print("== session by session (decisions, both books' targets and marks, the session record, paper orders)")
        for day in sorted(set(a) | set(b)):
            if day not in a or day not in b:
                print(f"{day}  only in one run")
                continue
            d = same(a[day], b[day])
            print(f"{day}  {'byte-identical' if not d else 'differs: ' + ', '.join(d)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
