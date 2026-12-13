"""Compare two runs of repro_failed_closed.py (research/drafts/d09-sale-reason/NOTE.md): the code before B037 and the
code with it, on the same made-up days. Reads only their JSON.

    python compare_reasons.py BEFORE.json AFTER.json

Session by session, then over the two runs' whole ledgers (state.db) and paper books (paper.db, the mirror's tables
included), it checks that everything is byte-identical once the decision's reason is set aside: the buys and sales,
their target weights, both books' targets and marks, the session records, every phase's record, the alerts and
incidents, the paper orders (every column but `reason`), their events (the reason inside a SIGNAL event aside), the
fills, parity rows and the mirror's rows. A message may differ only on a line that names a stock whose reason
changed, and only by that reason. It lists every reason that changed. Exit 0 only when the reasons are the only
difference.

Set aside as wall-clock records, not decisions: the stage events' time, hash chain and seeding detail (a seeded copy
records when it was seeded), the flag that holds the chain's head, and paper.db's `created_at` meta row.
"""
from __future__ import annotations

import json
import sys


def _j(x) -> str:
    return json.dumps(x, sort_keys=True, default=str)


def _read(path: str) -> dict:
    """A run's JSON, plain or gzipped (runs/*.json.gz)."""
    if path.endswith(".gz"):
        import gzip
        with gzip.open(path, "rt") as f:
            return json.load(f)
    with open(path) as f:
        return json.load(f)


def _no_reason(rows: list, idx=4) -> list:
    return [list(r[:idx]) + list(r[idx + 1:]) for r in rows]


def message_diffs(before: str, after: str, changed: dict) -> list[str]:
    """The lines on which two message texts differ that are NOT a stock's line whose reason changed."""
    a, b = (before or "").split("\n"), (after or "").split("\n")
    if len(a) != len(b):
        return [f"the texts have {len(a)} and {len(b)} lines"]
    bad = []
    for x, y in zip(a, b):
        if x == y:
            continue
        if not any(x.endswith(": " + old) and y.endswith(": " + new) and x[:-len(old)] == y[:-len(new)]
                   for old, new in changed.values()):
            bad.append(f"{x!r} -> {y!r}")
    return bad


def main(argv) -> int:
    A, B = (_read(p) for p in argv[1:3])
    unexpected, reasons = [], []
    a = {s["session"]: s for s in A["sessions"]}
    b = {s["session"]: s for s in B["sessions"]}
    print(f"before: {argv[1]} (code {A['code']}, without B036: {A.get('without_b036')})")
    print(f"after:  {argv[2]} (code {B['code']}, without B036: {B.get('without_b036')})")
    print("== session by session")
    for day in sorted(set(a) | set(b)):
        if day not in a or day not in b:
            unexpected.append(f"{day}: only in one run")
            print(f"{day}  only in one run")
            continue
        x, y = a[day], b[day]
        diff = []
        dx, dy = x["decisions"], y["decisions"]
        if _j(_no_reason(dx)) != _j(_no_reason(dy)):
            diff.append("decisions (actions, keys or targets)")
        changed = {}
        if len(dx) == len(dy):
            for r, s in zip(dx, dy):
                if r[4] != s[4]:
                    changed[(r[0], r[1], r[2])] = (r[4], s[4])
                    reasons.append((day, r[0], r[1], r[2], r[4], s[4]))
        for part in ("targets", "marks", "clean", "why", "alerts"):
            if _j(x.get(part)) != _j(y.get(part)):
                diff.append(part)
        if _j({k: (v or {}).get("status") for k, v in x["phases"].items()}) != \
                _j({k: (v or {}).get("status") for k, v in y["phases"].items()}):
            diff.append("phase statuses")
        if _j(x["phases"]) != _j(y["phases"]):
            diff.append("phase records")
        po = [{k: v for k, v in o.items() if k != "reason"} for o in x.get("paper_orders_full") or []]
        qo = [{k: v for k, v in o.items() if k != "reason"} for o in y.get("paper_orders_full") or []]
        if _j(po) != _j(qo):
            diff.append("paper orders")
        for o, q in zip(x.get("paper_orders_full") or [], y.get("paper_orders_full") or []):
            if o["reason"] != q["reason"] and changed.get(("rule", o["symbol"], o["side"])) != (o["reason"], q["reason"]):
                diff.append(f"paper order reason of {o['symbol']} changed where the decision's did not")
        if _j(x.get("mirror_orders")) != _j(y.get("mirror_orders")):
            diff.append("mirror orders")
        if _j(x.get("paper")) != _j(y.get("paper")):
            diff.append("paper summary (orders, fills, parity rows, epochs)")
        if [m[0] for m in x.get("decide_messages") or []] != [m[0] for m in y.get("decide_messages") or []]:
            diff.append("message titles")
        for m, n in zip(x.get("decide_messages") or [], y.get("decide_messages") or []):
            bad = message_diffs(m[1], n[1], changed)
            if bad:
                diff.append("DECIDE message: " + "; ".join(bad[:3]))
        if x.get("messages") != y.get("messages"):
            diff.append("messages sent")
        unexpected += [f"{day}: {d}" for d in diff]
        status = "byte-identical" if not diff and not changed else \
            ("identical but the reason of " + ", ".join(f"{k[1]} ({k[2]})" for k in changed) if not diff
             else "DIFFERS: " + ", ".join(diff))
        print(f"{day}  {status}")
    print("== every reason that changed")
    for day, book, key, action, old, new in reasons:
        print(f"{day} {book} {key} {action}:\n    before: {old}\n    after:  {new}")
    if not reasons:
        print("(none)")

    print("== the whole ledgers and paper books")
    changed_all = {(d, bk, k, act): (o, n) for d, bk, k, act, o, n in reasons}
    for db in ("state_db", "paper_db"):
        X, Y = A.get(db) or {}, B.get(db) or {}
        for table in sorted(set(X) | set(Y)):
            rx, ry = X.get(table), Y.get(table)
            if rx is None or ry is None:
                unexpected.append(f"{db}.{table}: only in one run")
                continue
            if table == "stage_events":
                keep = ("id", "to_stage", "effective_session", "cause", "owner_yes", "owner_words", "clean_in_a_row",
                        "clean", "sessions", "last_booked_session")
                rx = [{k: r.get(k) for k in keep} for r in rx]
                ry = [{k: r.get(k) for k in keep} for r in ry]
            if db == "state_db" and table == "flags":
                rx = [r for r in rx if r["name"] != "stage_head"]
                ry = [r for r in ry if r["name"] != "stage_head"]
            if db == "paper_db" and table == "meta":
                rx = [r for r in rx if r["key"] != "created_at"]
                ry = [r for r in ry if r["key"] != "created_at"]
            if db == "state_db" and table == "decisions":         # rows matched by their primary key
                pk = ("session", "phase", "rule", "book", "key")
                sx = {tuple(r[k] for k in pk): r for r in rx}
                sy = {tuple(r[k] for k in pk): r for r in ry}
                for key in sorted(set(sx) & set(sy)):
                    r, s = sx[key], sy[key]
                    if r["reason"] != s["reason"]:
                        which = (r["session"], r["book"], r["key"], r["action"])
                        if r["phase"] != "DECIDE" or changed_all.get(which) != (r["reason"], s["reason"]):
                            unexpected.append(f"state_db.decisions: {key} reason changed outside the DECIDE records")
                rx = [{k: v for k, v in r.items() if k != "reason"} for r in rx]
                ry = [{k: v for k, v in r.items() if k != "reason"} for r in ry]
            if db == "state_db" and table == "messages":          # rows matched by their primary key
                pk = ("session", "phase", "slot")
                sx = {tuple(r[k] for k in pk): r for r in rx}
                sy = {tuple(r[k] for k in pk): r for r in ry}
                for key in sorted(set(sx) & set(sy)):
                    r, s = sx[key], sy[key]
                    if r["body"] != s["body"]:
                        per = {k: v for k, v in changed_all.items() if k[0] == r["session"]}
                        bad = message_diffs(r["body"], s["body"], {(k[1], k[2], k[3]): v for k, v in per.items()})
                        if bad:
                            unexpected.append(f"state_db.messages {key}: " + "; ".join(bad[:3]))
                rx = [{k: v for k, v in r.items() if k != "body"} for r in rx]
                ry = [{k: v for k, v in r.items() if k != "body"} for r in ry]
            if db == "paper_db" and table == "orders":
                rx = [{k: v for k, v in r.items() if k != "reason"} for r in rx]
                ry = [{k: v for k, v in r.items() if k != "reason"} for r in ry]
            if db == "paper_db" and table == "events":
                def strip(r):
                    if r["kind"] != "SIGNAL":
                        return r
                    return {**r, "detail": _j({**json.loads(r["detail"]), "reason": None})}
                rx, ry = [strip(r) for r in rx], [strip(r) for r in ry]
            rx, ry = sorted(rx, key=_j), sorted(ry, key=_j)    # sorted again: the dumps were sorted with the reasons in
            same = _j(rx) == _j(ry)
            if not same:
                unexpected.append(f"{db}.{table}: differs beyond the reason")
            print(f"{db}.{table}: {len(rx)} rows, " + ("identical" + (" (reason set aside)" if table in (
                "decisions", "messages", "orders", "events") else "") if same else "DIFFERS"))
    print("== verdict")
    if unexpected:
        print("NOT only the reason:")
        for u in unexpected:
            print("  " + u)
        return 1
    print(f"only the reason differs: {len(reasons)} sale reason(s) changed; every buy, sale, target, fill, mark, "
          "session record, phase record, paper order and mirror row is byte-identical")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
