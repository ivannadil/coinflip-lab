"""The improvement bank (research/bank/README.md): the register of changes and the guard that keeps it honest.

    qlab bank list | check | incidents | hurdle RULE

The guard (check) refuses a register that breaks the bank's rules:
  every entry    a unique id whose letter fits its lane (B fix, R rule, W watch, E evidence), the lane's fields, a
                 known status, dates as YYYY-MM-DD
  fix            a regression test that exists; touches code or data only, never the rule's params or components
  rule           exactly one change; its reason written (and dated) before any test; tested only on data that is not
                 spent for the rule (spent-data.yaml, or looked at by an earlier entry of the register) and did not
                 suggest the change; motivated by live data only after 60 sessions; adopted only at
                 p <= 0.05 / (the rule's rule-lane trials up to it) and t >= the rule's own t-hurdle, with its neighbours
                 checked
  watch          its sessions counted; promoted only after 60 sessions (or a published study) into a rule entry
  evidence       data never spent for the rule; at most one look
"""
from __future__ import annotations

import re
from pathlib import Path

import yaml

from .. import config as lab_config

LANES = {"fix": "B", "rule": "R", "watch": "W", "evidence": "E"}
STATUS = {"fix": {"open", "fixed"}, "rule": {"idea", "card", "testing", "adopted", "rejected"},
          "watch": {"watching", "promoted", "noise"}, "evidence": {"waiting", "registered", "done"}}
REQUIRED = {"fix": ("what_went_wrong", "one_change", "touches", "test", "source"),
            "rule": ("rule", "one_change", "touches", "mechanism", "mechanism_date", "motivated_by", "test_data",
                     "trials"),
            "watch": ("observed", "sessions", "source"),
            "evidence": ("rule", "test_data", "question", "plan", "looks")}
MIN_LIVE_SESSIONS = 60          # a live observation needs this many sessions before it can motivate a change
MAX_REVISIONS = 5               # tested changes per rule, at most: the guide the owner sent (2026-11-30) caps rewrites at
                                # 3 to 5; a rule that needs more has told us what we need to know
BASE_P = 0.05
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def bank_dir() -> Path:
    return lab_config.ROOT / "research" / "bank"


def load(path: Path | None = None) -> list[dict]:
    p = Path(path) if path is not None else bank_dir() / "bank.yaml"
    return list((yaml.safe_load(p.read_text()) or {}).get("entries") or [])


def load_data(path: Path | None = None) -> dict:
    p = Path(path) if path is not None else bank_dir() / "spent-data.yaml"
    return yaml.safe_load(p.read_text()) or {}


def _test_exists(node: str, root: Path) -> bool:
    if "::" not in str(node):
        return False
    file, name = str(node).split("::", 1)
    path = root / file
    return path.exists() and re.search(rf"^def {re.escape(name)}\(", path.read_text(), re.M) is not None


def t_hurdle(rule: str, root: Path | None = None) -> float | None:
    """The rule's own t-hurdle from its card (research/drafts/*/<rule>-*.md), or None."""
    root = root or lab_config.ROOT
    for card in sorted((root / "research" / "drafts").glob(f"*/{rule}-*.md")):
        text = card.read_text()
        if text.startswith("---"):
            head = yaml.safe_load(text.split("---", 2)[1]) or {}
            if str(head.get("id")) == rule and head.get("t_hurdle") is not None:
                return float(head["t_hurdle"])
    return None


def trials_of(entries: list[dict], rule: str) -> int:
    return sum(int(e.get("trials") or 0) for e in entries if e.get("lane") == "rule" and e.get("rule") == rule)


def hurdle(entries: list[dict], rule: str, root: Path | None = None) -> dict:
    """What the next rule-lane change of `rule` would need to be adopted: the p-value bar after this many trials (one
    more, the next one, included) and the rule's t-hurdle."""
    n = trials_of(entries, rule) + 1
    tested = sum(1 for e in entries if e.get("lane") == "rule" and e.get("rule") == rule
                 and e.get("status") in ("testing", "adopted", "rejected"))
    return {"rule": rule, "trials_so_far": n - 1, "p_at_most": BASE_P / n, "t_at_least": t_hurdle(rule, root),
            "changes_tested": tested, "changes_left": max(MAX_REVISIONS - tested, 0)}


def check(entries: list[dict], data: dict, root: Path | None = None) -> list[str]:
    """Every way the register breaks the bank's rules (an empty list when it keeps them)."""
    root = Path(root) if root is not None else lab_config.ROOT
    problems = []
    base_spent = {s["id"]: set(s.get("spent_for") or []) for s in data.get("spent") or []}
    fresh = {s["id"] for s in data.get("fresh") or []}
    known_data = set(base_spent) | fresh
    # data a test has looked at (an evidence look, a tested rule change) is spent for that rule for every test after
    # that day; tests on the same day are one batch, registered together before any result
    looks = []                                    # (date, rule, data)
    for e in entries:
        when = e.get("looked") if e.get("lane") == "evidence" else e.get("tested")
        done = (e.get("lane") == "evidence" and int(e.get("looks") or 0) >= 1) or \
            (e.get("lane") == "rule" and e.get("status") in ("testing", "adopted", "rejected"))
        if done and when and e.get("rule"):
            data_of = e.get("test_data")
            for d in ([data_of] if isinstance(data_of, str) else list(data_of or [])):
                looks.append((str(when), str(e["rule"]), str(d)))

    def spent_for(rule: str, dataset: str, when) -> bool:
        if rule in base_spent.get(dataset, set()):
            return True
        return any(r == rule and d == dataset and (when is None or day < str(when)) for day, r, d in looks)
    ids = [str(e.get("id")) for e in entries]
    for dup in sorted({i for i in ids if ids.count(i) > 1}):
        problems.append(f"{dup}: the id is used twice")
    by_id = {str(e.get("id")): e for e in entries}
    for i, e in enumerate(entries):
        eid, lane = str(e.get("id")), e.get("lane")
        say = lambda msg: problems.append(f"{eid}: {msg}")  # noqa: E731
        if lane not in LANES:
            say(f"unknown lane {lane!r}")
            continue
        if not eid.startswith(LANES[lane]):
            say(f"a {lane} entry's id starts with {LANES[lane]}")
        for f in REQUIRED[lane]:
            if e.get(f) in (None, "", []):
                say(f"lacks {f}")
        if e.get("status") not in STATUS[lane]:
            say(f"status {e.get('status')!r} is not one of {sorted(STATUS[lane])}")
        for f in ("opened", "closed", "mechanism_date", "tested"):
            if e.get(f) is not None and not DATE.match(str(e[f])):
                say(f"{f} is not a date (YYYY-MM-DD)")
        touches = [str(t) for t in e.get("touches") or []]
        if lane == "fix":
            if e.get("test") and not _test_exists(e["test"], root):
                say(f"its regression test {e['test']} does not exist")
            bad = [t for t in touches if not (t.startswith("code:") or t.startswith("data:"))]
            if bad:
                say(f"a fix touches code or data only, never the rule ({', '.join(bad)})")
            if e.get("status") == "fixed" and not e.get("closed"):
                say("a fixed entry needs its closed date")
        elif lane == "rule":
            if len(touches) != 1:
                say(f"one change per entry: it touches {len(touches)} things")
            elif not (touches[0].startswith("params.") or touches[0].startswith("component:")):
                say("a rule change touches one param (params.x) or one component (component:x)")
            motivated = [str(x) for x in e.get("motivated_by") or []]
            tests = [str(x) for x in e.get("test_data") or []]
            tested_on = e.get("tested") if e.get("status") in ("testing", "adopted", "rejected") else None
            for t in tests:
                if t not in known_data:
                    say(f"test data {t} is not in spent-data.yaml")
                elif spent_for(str(e.get("rule")), t, tested_on):
                    say(f"test data {t} is spent for {e.get('rule')}: the rule was already judged on it")
                if t in motivated:
                    say(f"test data {t} also suggested the change")
            if any(m.startswith("live") for m in motivated) and int(e.get("observed_sessions") or 0) < MIN_LIVE_SESSIONS:
                say(f"motivated by live data over fewer than {MIN_LIVE_SESSIONS} sessions: it belongs in the watch "
                    "lane until then")
            if e.get("status") in ("testing", "adopted", "rejected"):
                if not e.get("tested"):
                    say("a tested change needs its tested date")
                elif e.get("mechanism_date") and str(e["mechanism_date"]) > str(e["tested"]):
                    say("its reason was written after the test")
                if int(e.get("trials") or 0) < 1:
                    say("a tested change counts at least one trial")
                k = sum(1 for x in entries[:i + 1] if x.get("lane") == "rule" and x.get("rule") == e.get("rule")
                        and x.get("status") in ("testing", "adopted", "rejected"))
                if k > MAX_REVISIONS:
                    say(f"change number {k} tested on {e.get('rule')}: the bank stops at {MAX_REVISIONS}; retire the "
                        "rule or write a new card")
            if e.get("status") == "adopted":
                n = trials_of(entries[:i + 1], str(e.get("rule")))      # the trials up to this one, not later ones
                bar = BASE_P / max(n, 1)
                th = t_hurdle(str(e.get("rule")), root)
                if e.get("p_value") is None or float(e["p_value"]) > bar:
                    say(f"adopted with p {e.get('p_value')}, above the bar {bar:.4f} after {n} trials of "
                        f"{e.get('rule')}")
                if th is not None and (e.get("t") is None or float(e["t"]) < th):
                    say(f"adopted with t {e.get('t')}, under {e.get('rule')}'s t-hurdle {th:g}")
                if e.get("neighbours_ok") is not True:
                    say("adopted without its neighbours checked (neighbours_ok: true)")
        elif lane == "watch":
            if int(e.get("sessions") or 0) < 0:
                say("sessions cannot be negative")
            if e.get("status") == "promoted":
                if int(e.get("sessions") or 0) < MIN_LIVE_SESSIONS and not e.get("research"):
                    say(f"promoted after fewer than {MIN_LIVE_SESSIONS} sessions with no published study behind it")
                target = by_id.get(str(e.get("promoted_to")))
                if target is None or target.get("lane") != "rule":
                    say("promoted_to must name a rule-lane entry")
        elif lane == "evidence":
            t = str(e.get("test_data"))
            looked_on = e.get("looked") if int(e.get("looks") or 0) >= 1 else None
            if t not in known_data:
                say(f"test data {t} is not in spent-data.yaml")
            elif spent_for(str(e.get("rule")), t, looked_on):        # its own look is not before itself
                say(f"test data {t} is spent for {e.get('rule')}: evidence needs data the rule has never seen")
            if int(e.get("looks") or 0) > 1:
                say("an evidence test is looked at once")
            if int(e.get("looks") or 0) >= 1 and not e.get("looked"):
                say("a look needs its date (looked)")
            if e.get("status") == "done" and not e.get("result"):
                say("a done evidence test needs its result")
    return problems


def incidents_untaken(entries: list[dict], ledger_path: Path | None = None) -> list[dict]:
    """The stock bot's incidents that no bank entry has taken up yet (entries list them as "YYYY-MM-DD:cause")."""
    from ..stockbot.ledger import Ledger
    path = Path(ledger_path) if ledger_path is not None else lab_config.VAR / "stockbot" / "state.db"
    if not path.exists():
        return []
    taken = {str(x) for e in entries for x in (e.get("incidents") or [])}
    led = Ledger(path, readonly=True)
    try:
        rows = led.incidents()
    finally:
        led.close()
    return [r for r in rows if f"{r['session']}:{r['cause']}" not in taken]


# ====================================================================================================== command line
def cmd_bank(args) -> int:
    entries, data = load(), load_data()
    if args.action == "check":
        problems = check(entries, data)
        if problems:
            print(f"the bank breaks {len(problems)} rule(s):")
            for p in problems:
                print(f"  {p}")
            return 1
        print(f"the bank keeps its rules: {len(entries)} entries")
        return 0
    if args.action == "list":
        for lane in LANES:
            rows = [e for e in entries if e.get("lane") == lane]
            if not rows:
                continue
            print(f"{lane} lane ({len(rows)}):")
            for e in rows:
                text = e.get("one_change") or e.get("observed") or e.get("question") or ""
                print(f"  {e['id']} [{e.get('status')}] {str(text)[:110]}")
        return 0
    if args.action == "incidents":
        rows = incidents_untaken(entries)
        if not rows:
            print("no incident waits for the bank")
            return 0
        print(f"{len(rows)} incident(s) wait for the bank (write an entry that lists them as SESSION:CAUSE):")
        for r in rows:
            print(f"  {r['session']}:{r['cause']}  {r['what']}")
        return 0
    if args.action == "hurdle":
        if not args.arg:
            print("usage: qlab bank hurdle RULE")
            return 2
        h = hurdle(entries, args.arg)
        t = f"; t at least {h['t_at_least']:g} (its card)" if h["t_at_least"] is not None else ""
        print(f"{h['rule']}: {h['trials_so_far']} rule-lane trial(s) so far; the next change needs p at most "
              f"{h['p_at_most']:.4f}{t}, its neighbours checked, and data the rule was never judged on; "
              f"{h['changes_left']} of {MAX_REVISIONS} tested changes left")
        return 0
    return 2


def register(sub) -> None:
    b = sub.add_parser("bank", help="the improvement bank (research/bank): its register, guard and incidents")
    b.add_argument("action", choices=["list", "check", "incidents", "hurdle"])
    b.add_argument("arg", nargs="?", help="a rule id for hurdle")
    b.set_defaults(fn=cmd_bank)
