"""B037 through the whole bot: the reason a sale gives after decisions that failed closed
(research/drafts/d09-sale-reason/NOTE.md).

PAPER ONLY. A thin wrapper around research/drafts/d09-year-end/repro_year_end.py, B036's harness: D09's own live
code path tick by tick, with the real config/stockbot.yaml (read only), stage paper seeded on a copy, the Alpaca paper
mirror recording only, Alpaca's answers made up after 2026-11-27, no network, no keys, and a fresh folder for the
bot's ledger, cache and paper book. The live var/ is never opened.

Main has B036, so its year-end decisions no longer fail closed. With --without-b036 the wrapper switches B036's helper
off (`feed._year_not_stored_yet` hands back the year as stored, which is what `LiveSource.year_bars` did before
B036). That brings back the six decisions that failed closed on main 72c2472 (2026-12-24, 12-28, 12-29, 12-30, 12-31
and 2027-01-04), the failure after which the misleading sale reason was seen. Nothing else is changed: the code that
decides is the tree the run starts in.

It records more than the harness does, so two runs can be compared field by field: each session's DECIDE message
text, its paper orders with every column and its mirror rows, and, at the end, the bot's whole ledger (state.db) and
paper book (paper.db, the mirror's tables included) without the wall-clock columns. compare_reasons.py reads two
such files.

    cd <a worktree whose data/cache is a copy, never a link>
    PYTHONPATH=$PWD /path/to/python <this file> --without-b036 --root <empty folder> --out <file>.json
"""
from __future__ import annotations

import importlib.util
import json
import sqlite3
import sys
from pathlib import Path

HERE = Path.cwd().resolve()
HARNESS = HERE / "research" / "drafts" / "d09-year-end" / "repro_year_end.py"
TIME_COLUMNS = ("created_at", "updated_at", "ts", "at", "opened_at", "ended_at", "sent_at")


def load_harness():
    """The year-end harness as a module (it switches the network off before it imports anything else)."""
    spec = importlib.util.spec_from_file_location("repro_year_end", HARNESS)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["repro_year_end"] = mod
    spec.loader.exec_module(mod)
    return mod


def rows(db: Path, query: str, args=()) -> list[dict]:
    if not db.exists():
        return []
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        return [{k: r[k] for k in r.keys() if k not in TIME_COLUMNS} for r in con.execute(query, args)]
    finally:
        con.close()


def dump(db: Path) -> dict:
    """Every table, rows sorted, without the wall-clock columns."""
    out = {}
    for t in rows(db, "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"):
        name = t["name"]
        out[name] = sorted(rows(db, f"SELECT * FROM {name}"), key=lambda r: json.dumps(r, sort_keys=True, default=str))
    return out


def main() -> int:
    without_b036 = "--without-b036" in sys.argv
    if without_b036:
        sys.argv.remove("--without-b036")
    harness = load_harness()
    from qlab.stockbot import feed

    if without_b036:
        assert hasattr(feed, "_year_not_stored_yet"), "this tree has no B036 to switch off"
        feed._year_not_stored_yet = lambda data, year: data      # LiveSource.year_bars as it was before B036
    original = harness.session_report

    def session_report(bot, T, rid):
        rep = original(bot, T, rid)
        day = f"{T:%Y-%m-%d}"
        rep["decide_messages"] = sorted([m["title"], m["body"]] for m in bot.ledger.messages(T) if m["phase"] == "DECIDE")
        rep["paper_orders_full"] = rows(bot.paths.paper_db, "SELECT * FROM orders WHERE session=? ORDER BY "
                                                            "client_order_id", (day,))
        rep["mirror_orders"] = rows(bot.paths.paper_db, "SELECT * FROM mirror_orders WHERE session=? ORDER BY "
                                                        "client_order_id", (day,))
        return rep

    harness.session_report = session_report
    out = Path(sys.argv[sys.argv.index("--out") + 1])
    root = Path(sys.argv[sys.argv.index("--root") + 1]).resolve()
    code = harness.main()
    log = json.loads(out.read_text())
    log["without_b036"] = without_b036
    log["state_db"] = dump(root / "state.db")
    log["paper_db"] = dump(root / "paper.db")
    out.write_text(json.dumps(log, indent=1, default=str))
    print(f"ledger and paper book dumped into {out}", flush=True)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
