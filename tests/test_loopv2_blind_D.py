"""Blind tests of loop v2, part D: the critic reads every live bot; checkpoints in D09's form
(research/drafts/loop-v2/BUILD-SPEC.md, part D). PAPER research only.

Written from BUILD-SPEC.md, PLAN.md, the constitution, research/memory/build-lessons.md and the lab's code as it stood
before the build (critic.py, monitor.py, memory.py, the options bot's and the stack bot's ledgers and status functions,
qlab/cal.py, research/bank/D09-forward-test.md and the existing tests), without seeing the builder's critic.py, plans or
checkpoint file. New functions are reached through the module (critic.checkpoints), so before the build the tests that
need them fail, and after the merge a missing piece fails loudly.

Nothing here reads a live bot's ledger, the research ledger, a real operator switch or any file under var/. Each test
points the lab's home (qlab.config ROOT, VAR, DB_PATH, RESEARCH, LOGS, REPORTS) at a temporary folder that holds
made-up options-bot and stack-bot ledgers (built with the bots' own Ledger classes), a stack-bot configuration whose
switch the test sets itself (build lesson 1), a copy of the options bot's configuration and a copy of research/bank.
A fence refuses (and records) any write under the lab's folders, any open of a database under their var/ folders and
any network call. The bots' lock functions are replaced by ones that fail, so taking a lock fails the test.

Covered:
  1. D1, the new rows: O01 and O02 from the options bot's own Ledger(path, readonly=True) (cycles closed, the sum of the
     cycle leads, a flagged kill rule, the checkpoint state, "no cycles yet"); the stack bot (sessions booked, the
     result since the start against its control, the kill-level warning, the twelve-month notice, "not started");
     nothing written, no lock taken, every bot ledger opened read-only;
  2. D1, for every bot: an absent or unreadable ledger is said in its row and the other rows still appear; the fund
     and D09 lines are exactly what they were; `qlab critic` without --write prints the rows and writes nothing;
  3. D2, research/bank/checkpoints.yaml as the spec fixes it, and critic.checkpoints() on the exchange calendar;
  4. D2 and build lesson 27: at a checkpoint the line asks the owner and says nothing changes by itself; nothing does
     (no label, stage, ledger status, config or bot ledger changes; write() writes only its review and lessons);
  5. D3, the three new plans: D09's headings and sections, the first paragraph's five statements, "Proven" and
     "Retire" for the fund bots, no "Proven" for the stack bot, the dropped lines with their notes;
  6. D4, lessons: no duplicate of the most recent "Weekly critic:" text for an id, answers do not reopen it, and the
     module docstring documents both; the critic module calls no ledger writer and takes no lock.

Readings where the spec is open (the stricter one is taken each time):
  R1. Sessions are counted as the options bot counts them (qlab.optionsbot.clock.sessions_since; O01's card: "every
      252 sessions from the first live session (planned 2026-12-07; the first checkpoint then falls about 2027-12-07)"):
      the first live session is session 1, checkpoint N is the (252 x N)th session, "sessions so far" counts every
      session from the first through the given day. Days are chosen on weekends, so counting the day itself or not
      gives the same number.
  R2. A checkpoint stays "reached" after its session (the weekly critic runs on Saturdays and must not miss a
      checkpoint that fell on a weekday): three sessions after D09's 252nd session the line still says it.
  R3. critic.checkpoints() returns one dict per bot; the tests find a bot's dict by its id among the values and look for
      the numbers and the date among its values, so any key names pass.
  R4. "The row says so": the row's own line (critic.line), not only the "Could not be checked" list.
  R5. "Its current fund and D09 rows are unchanged" is read on the printed lines: away from a checkpoint, the fund line
      is qlab.reports.daily.forward_line's and the D09 line is the one critic.line printed before the build.
  R6. The twelve-month notice is shown when it is on (the made-up stack ledger has it on); a kill-level warning is
      shown when one applies (the made-up ledger has one both as a flag and as a drawdown past the 95% level).
  R7. "The same headings": the plans' "##" headings equal D09's, in order. "Every plan says, in its first paragraph":
      all five statements in each plan's first paragraph; "about 17 live sessions" in H004's and H007's.
  R8. A repeated flag adds no lesson even on a later date and even after an "Answer:" lesson; a different text, or the
      same text after a different one, adds one.
"""
from __future__ import annotations

import ast
import builtins
import hashlib
import io
import os
import re
import socket
import sqlite3
from argparse import ArgumentParser
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

import qlab.optionsbot.bot  # noqa: F401  (imported before any test points the lab's home elsewhere)
import qlab.optionsbot.config  # noqa: F401
import qlab.optionsbot.runner as options_runner
import qlab.stackbot.bot  # noqa: F401
import qlab.stackbot.config  # noqa: F401
import qlab.stackbot.runner as stack_runner
import qlab.stockbot.bot  # noqa: F401
import qlab.stockbot.cli  # noqa: F401
import qlab.stockbot.runner as stock_bot_runner
from qlab import cal, config
from qlab.optionsbot import ledger as options_ledger
from qlab.reports.daily import forward_line
from qlab.research import budget, critic, ledger, memory, monitor
from qlab.stackbot import ledger as stack_ledger

REPO = Path(__file__).resolve().parents[1]
REAL_ROOT = Path(config.ROOT).resolve()
LIVE_ROOT = Path(os.path.expanduser("~/coinflip-lab")).resolve()       # where the bots run (stock_runner.LAB_FOLDER)
BANK = REPO / "research" / "bank"
CHECKPOINTS = BANK / "checkpoints.yaml"
D09_PLAN = BANK / "D09-forward-test.md"
PLANS = {"H004": BANK / "H004-forward-test.md", "H007": BANK / "H007-forward-test.md",
         "H043": BANK / "H043-forward-test.md"}
H043_CARD = REPO / "research" / "hypotheses" / "H043-long-short-stock-stack.md"
H004_ID, H007_ID, STACK_ID = "h004_month_end_rebalancing_flow_v1", "h007_month_end_treasuries_tlt_v1", "stackbot_H043"
BOT_IDS = {"D09", H004_ID, H007_ID, STACK_ID, "O01", "O02"}
ASKS = "the written plan asks the owner to decide; nothing changes by itself"
ABSENT = re.compile(r"absent|missing|no ledger|not found|does not exist|doesn't exist|not in place|cannot be read|"
                    r"can't be read|could not be read|couldn't be read|unreadable|not readable|no such", re.I)
UNREADABLE = re.compile(r"cannot be read|can't be read|could not be read|couldn't be read|unreadable|not readable|"
                        r"could not open|cannot open|not a (valid )?(ledger|database)|corrupt|error", re.I)
OPTIONS = re.compile(r"\bO0[12]\b|option", re.I)
STACK = re.compile(r"stack|H043", re.I)
# H004's and H007's promotion time in config/bots.yaml (copied here, never read from the file): the fund monitor
# counts live sessions after this date (monitor.check_bot: sessions after str(promoted)[:10]).
PROMOTED = "2026-11-22T01:34:43+00:00"


# ====================================================================================================== the fence
class Fence:
    """Refuses, for one test, every write under the lab's folders (the one qlab is imported from and ~/coinflip-lab,
    the live folder), every open of a database under their var/ folders and every network call. Each refusal is
    recorded as well as raised, so code that swallows the error still fails the test."""

    def __init__(self, allowed: Path):
        self.allowed = Path(allowed).resolve()
        self.roots = {REAL_ROOT, LIVE_ROOT}
        self.vars = {REAL_ROOT / "var", LIVE_ROOT / "var"}
        self.seen: list[str] = []

    @staticmethod
    def path(target) -> Path | None:
        if isinstance(target, int):
            return None
        try:
            text = os.fsdecode(target)
        except TypeError:
            return None
        if text.startswith("file:"):
            text = text[5:].split("?", 1)[0]
        if not text or text == ":memory:":
            return None
        p = Path(text).expanduser()
        if not p.is_absolute():
            p = Path.cwd() / p
        try:
            return p.resolve()
        except OSError:
            return p

    @staticmethod
    def under(p: Path, root: Path) -> bool:
        return p == root or root in p.parents

    def protected(self, target) -> bool:
        p = self.path(target)
        if p is None or self.under(p, self.allowed):
            return False
        return any(self.under(p, r) for r in self.roots)

    def in_var(self, target) -> bool:
        p = self.path(target)
        return p is not None and not self.under(p, self.allowed) and any(self.under(p, v) for v in self.vars)

    def refuse(self, what: str, target) -> None:
        self.seen.append(f"{what}: {target}")
        raise PermissionError(f"blind-test fence: {what} {target}")


@pytest.fixture(autouse=True)
def fence(tmp_path, monkeypatch):
    f = Fence(tmp_path)
    real_open, real_os_open, real_mkdir, real_connect = builtins.open, os.open, os.mkdir, sqlite3.connect

    def guarded_open(file, mode="r", *a, **k):
        if isinstance(file, (str, bytes, os.PathLike)) and set(str(mode)) & set("wax+") and f.protected(file):
            f.refuse("open for writing", file)
        return real_open(file, mode, *a, **k)

    def guarded_os_open(path, flags, *a, **k):
        if k.get("dir_fd") is None and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC) \
                and f.protected(path):
            f.refuse("os.open for writing", path)
        return real_os_open(path, flags, *a, **k)

    def guarded_mkdir(path, *a, **k):
        if k.get("dir_fd") is None and f.protected(path) and not os.path.exists(path):
            f.refuse("mkdir", path)
        return real_mkdir(path, *a, **k)

    def one(name, real):
        def guarded(path, *a, **k):
            if k.get("dir_fd") is None and f.protected(path):
                f.refuse(name, path)
            return real(path, *a, **k)
        return guarded

    def two(name, real):
        def guarded(src, dst, *a, **k):
            if k.get("src_dir_fd") is None and k.get("dst_dir_fd") is None and (f.protected(src) or f.protected(dst)):
                f.refuse(name, f"{src} -> {dst}")
            return real(src, dst, *a, **k)
        return guarded

    def guarded_connect(database, *a, **k):
        text = os.fsdecode(database) if isinstance(database, (str, bytes, os.PathLike)) else ""
        if f.in_var(text):
            f.refuse("a database under var/", text)
        if f.protected(text) and "mode=ro" not in text:
            f.refuse("a database opened for writing", text)
        return real_connect(database, *a, **k)

    def no_network(*a, **k):
        f.seen.append("a network call")
        raise OSError("blind-test fence: no network in these tests")

    def no_lock(*a, **k):
        f.seen.append("a bot's lock")
        raise AssertionError("blind-test fence: the critic must never take a bot's lock")

    monkeypatch.setattr(builtins, "open", guarded_open)
    monkeypatch.setattr(io, "open", guarded_open)
    monkeypatch.setattr(os, "open", guarded_os_open)
    monkeypatch.setattr(os, "mkdir", guarded_mkdir)
    for name in ("remove", "unlink", "rmdir"):
        monkeypatch.setattr(os, name, one(name, getattr(os, name)))
    for name in ("rename", "replace"):
        monkeypatch.setattr(os, name, two(name, getattr(os, name)))
    monkeypatch.setattr(sqlite3, "connect", guarded_connect)
    monkeypatch.setattr(socket.socket, "connect", no_network)
    monkeypatch.setattr(socket.socket, "connect_ex", no_network)
    monkeypatch.setattr(socket, "create_connection", no_network)
    for mod in (options_runner, stack_runner, stock_bot_runner):
        monkeypatch.setattr(mod, "bot_lock", no_lock)
    yield f
    assert not f.seen, "touched what these tests must never touch: " + "; ".join(f.seen[:6])


# ====================================================================================================== the lab's home
def write_stack_config(root: Path, enabled: bool = True, start: str = "2026-12-01") -> Path:
    """config/stackbot.yaml with the switch set by the test (build lesson 1); the card is read where it is, read only;
    no fingerprint, so its status reads "not sealed" and computes nothing."""
    sha = hashlib.sha256(H043_CARD.read_bytes()).hexdigest()
    path = root / "config" / "stackbot.yaml"
    path.write_text(f"enabled: {'true' if enabled else 'false'}\ncard: H043\ncard_path: {H043_CARD}\n"
                    f"card_sha256: {sha}\nstrategy: ls_stock_stack\nstart: {start}\ncapital: 10000.0\n"
                    "control_seed: [43, 3]\n")
    return path


@pytest.fixture
def home(tmp_path, monkeypatch):
    """A temporary lab home: var/ for the made-up bot ledgers, config/ with an empty fund bot list, a copy of the
    options bot's configuration (stage shadow, the cards read where they are) and a stack bot configuration switched
    on by the test, and a copy of research/bank (read only)."""
    root = tmp_path / "lab"
    for d in ("var", "config", "research/memory", "research/bank", "docs"):
        (root / d).mkdir(parents=True, exist_ok=True)
    for p in BANK.iterdir():
        if p.is_file():
            (root / "research" / "bank" / p.name).write_bytes(p.read_bytes())
    for name in ("OPTIONS-BOT.md", "STACK-BOT.md"):
        if (REPO / "docs" / name).exists():
            (root / "docs" / name).write_bytes((REPO / "docs" / name).read_bytes())
    (root / "config" / "bots.yaml").write_text("bots: []\n")
    raw = yaml.safe_load((REPO / "config" / "optionsbot.yaml").read_text())
    raw["stage"] = "shadow"
    for c in raw.get("cards") or []:
        c["card"] = str(REPO / c["card"])
    (root / "config" / "optionsbot.yaml").write_text(yaml.safe_dump(raw, sort_keys=False))
    write_stack_config(root)
    for name, value in (("ROOT", root), ("VAR", root / "var"), ("DB_PATH", root / "var" / "lab.db"),
                        ("LOGS", root / "var" / "logs"), ("RESEARCH", root / "research"),
                        ("REPORTS", root / "reports")):
        monkeypatch.setattr(config, name, value)
    return root


# ================================================================================================= made-up bot ledgers
O01_LEADS = (("2026-12-07", "2026-12-09", 0.005), ("2026-12-09", "2026-12-11", -0.002),
             ("2026-12-11", "2026-12-15", 0.009))          # three cycles closed; the leads add up to +1.2%


def make_options_ledger(root: Path, cycles=O01_LEADS, flags=(("kill:O01:X:flag", {"since": "2026-12-11"}),)) -> Path:
    """The options bot's ledger, written by its own Ledger class: O01 with three closed cycles and kill rule X flagged,
    O02 with none."""
    path = root / "var" / "optionsbot" / "state.db"
    led = options_ledger.Ledger(path)
    with led.tx() as con:
        for start, end, lead in cycles:
            led.put_cycle(con, "O01", start, end, 0.01 + lead, 0.01, lead, 0.0002, {"made_up": True})
    for name, value in flags:
        led.set_flag(name, value)
    led.close()
    return path


STACK_BOOKED = (("2026-12-02", 0.010, -0.005), ("2026-12-03", 0.077, -0.010), ("2026-12-04", 0.045, -0.027))
KILL_TEXT = "3.0% below its peak, past the counted run's 95% one-year level (2.0%); a review is due"
NOTICE_TEXT = "behind its control at 12 month-ends running; a review is due"


def make_stack_ledger(root: Path, booked=STACK_BOOKED, first_run: str | None = "2026-12-01",
                      flags=(("kill_p95", KILL_TEXT), ("notice", NOTICE_TEXT))) -> Path:
    """The stack bot's ledger, written by its own Ledger class: three booked sessions (the book +4.5% since the start
    and 3.0% below its peak, the control -2.7%), the kill levels (95%: 2%, 99%: 4%), a kill-level warning and the
    twelve-month notice."""
    path = root / "var" / "stackbot" / "state.db"
    led = stack_ledger.Ledger(path)
    at = "2026-12-04T21:30:00+00:00"
    with led.tx() as con:
        meta = {"card": "H043", "start": "2026-12-01", "capital": 10000.0, "kill_p95": 0.02, "kill_p99": 0.04,
                "kill_source": "prelock.json"}
        if first_run:
            meta.update(first_run=first_run, first_trade=booked[0][0] if booked else None)
        led.set_meta(con, **meta)
        prev = {"stack": 10000.0, "control": 10000.0}
        for i, (s, stack_total, control_total) in enumerate(booked):
            con.execute("INSERT INTO sessions (session, monthly, weekly, first_run, data_status, book_status, "
                        "decide_status, check_status, clean, booked_at, booked_by) VALUES "
                        "(?, 0, 0, 0, 'DONE', 'DONE', 'NONE', 'DONE', 1, ?, ?)", (s, at, s))
            for book, total in (("stack", stack_total), ("control", control_total)):
                e = 10000.0 * (1.0 + total)
                daily = e / prev[book] - 1.0
                con.execute("INSERT INTO marks VALUES (" + ",".join("?" * 27) + ")",
                            (s, book, prev[book], 0.0, 0.0, 0.0, 0.1, 0.0, 0.0, prev[book], 1.0, 0.0, e, 5000.0,
                             -5000.0, 0.0, 5000.0, e, 0.0001, daily / 2, daily / 2, daily, total, 20, 20, 1.0,
                             int(i == 0)))
                prev[book] = e
        for name, value in flags:
            led.set_flag(con, name, value, at)
    led.close()
    return path


def make_research_ledger(root: Path) -> Path:
    """A made-up research ledger with the live bots' cards and their statuses (H043 REJECTED)."""
    path = root / "var" / "lab.db"
    con = sqlite3.connect(path)
    con.executescript(ledger.SCHEMA)
    for hid, fam, status in (("H004", "rebalancing_flows", "SHADOW"), ("H007", "bond_index_flows", "SHADOW"),
                             ("H043", "forecast_combination", "REJECTED"), ("D09", "liquidity_provision",
                                                                           "FAILED_FINAL")):
        con.execute("INSERT INTO hypotheses VALUES (?,?,?,?,?,?,?)",
                    (hid, f"made-up {hid}", fam, status, f"research/hypotheses/{hid}.md", "2026-11-01T00:00:00+00:00",
                     "2026-11-02T00:00:00+00:00"))
        con.execute("INSERT INTO status_history (hyp_id, status, reason, at) VALUES (?,?,?,?)",
                    (hid, status, "made up", "2026-11-02T00:00:00+00:00"))
    con.commit()
    con.close()
    return path


def dump(db: Path) -> dict:
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        return {t: sorted(map(repr, con.execute(f"SELECT * FROM {t}").fetchall())) for t in tables}
    finally:
        con.close()


def sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def snapshot(folder: Path) -> dict:
    return {str(p.relative_to(folder)): sha(p) for p in sorted(folder.rglob("*")) if p.is_file()}


# ====================================================================================================== rows to inject
def d09_row(n: int = 15, live=0.0006):
    hist = pd.Series(np.random.default_rng(5).normal(0.0006, 0.01, 1500))
    return critic.stock_row("D09", [live] * n, [0.0] * n, hist, [])


def fund_row(bot_id: str, sessions: int = 19) -> dict:
    return {"id": bot_id, "stage": "shadow", "kind": "fund bot", "since": "2026-11-22", "sessions": sessions,
            "through": "2026-12-18", "realised": 0.004, "expected_p5": -0.031, "expected_p95": 0.036,
            "expected_p50": 0.002, "percentile_vs_own_history": 55.0, "percentile_vs_shift_twins": 61.0,
            "flags": [], "status": "inside its expected range"}


def old_stock_line(r: dict) -> str:
    """critic.line for a stock-bot row as it was before loop v2 (qlab/research/critic.py at 51e9dcb)."""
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


def run_review(when: str, funds=None, stocks=None) -> dict:
    funds = [fund_row(H004_ID), fund_row(H007_ID)] if funds is None else funds
    stocks = [d09_row()] if stocks is None else stocks
    return critic.review(when, funds=lambda: [dict(r) for r in funds], stocks=lambda: [dict(r) for r in stocks])


def lines_of(rv: dict) -> list[str]:
    return [critic.line(r) for r in rv["rows"]]


def matching(lines: list[str], pattern) -> list[str]:
    rx = pattern if hasattr(pattern, "search") else re.compile(pattern, re.I)
    return [x for x in lines if rx.search(x)]


def spy_ledgers(monkeypatch) -> list:
    """Records every opening of a bot ledger by the bots' own classes: (which, path, readonly)."""
    opened = []
    o_init, s_init = options_ledger.Ledger.__init__, stack_ledger.Ledger.__init__

    def o_spy(self, path, readonly=False):
        opened.append(("options", Path(path), bool(readonly)))
        return o_init(self, path, readonly)

    def s_spy(self, path, readonly=False):
        opened.append(("stack", Path(path), bool(readonly)))
        return s_init(self, path, readonly)
    monkeypatch.setattr(options_ledger.Ledger, "__init__", o_spy)
    monkeypatch.setattr(stack_ledger.Ledger, "__init__", s_spy)
    return opened


# ====================================================================================================== 1. the new rows
def test_the_critic_reads_the_options_and_stack_bots_read_only_with_their_numbers(home, monkeypatch):
    """D1: O01 (three cycles, leads summing to +1.2%, kill rule X flagged, its checkpoint state), O02 ("no cycles
    yet") and the stack bot (3 sessions booked, +4.5% against its control's -2.7%, the kill-level warning, the
    twelve-month notice), read with the bots' own read-only openers; nothing written and no lock taken."""
    o_db, s_db = make_options_ledger(home), make_stack_ledger(home)
    before = {"options": sha(o_db), "stack": sha(s_db), "var": snapshot(home / "var")}
    opened = spy_ledgers(monkeypatch)
    rv = run_review("2026-12-19")
    lines = lines_of(rv)

    o01 = matching(lines, r"\bO01\b")
    assert o01, f"no row for O01 in {lines}"
    o01 = o01[0]
    assert re.search(r"\b3\b[^;]*cycle|cycles?\D{0,30}\b3\b", o01, re.I), o01
    assert re.search(r"(?<![\d.])\+?1\.20*%", o01), f"the leads' sum (+1.2%) is not in {o01!r}"
    assert re.search(r"\bX\b", o01) and re.search(r"kill|rule", o01, re.I), f"kill rule X is not shown: {o01!r}"
    assert "checkpoint" in o01.lower(), f"the forward-test checkpoint state is not shown: {o01!r}"
    o02 = matching(lines, r"\bO02\b")
    assert o02 and "no cycles yet" in o02[0].lower(), o02

    stack = matching(lines, STACK)
    assert stack, f"no row for the stack bot in {lines}"
    s = " ".join(stack)
    assert re.search(r"\b3\b", s) and "session" in s.lower(), f"sessions booked (3) not shown: {s!r}"
    assert re.search(r"4\.50*%", s), f"its result since the start (+4.5%) is not shown: {s!r}"
    assert re.search(r"2\.70*%|7\.20*%", s), f"its control (-2.7%, or the gap of 7.2 points) is not shown: {s!r}"
    assert re.search(r"kill|95%|peak|warn", s, re.I), f"the kill-level warning is not shown: {s!r}"
    assert re.search(r"notice|twelve|12[- ]month", s, re.I), f"the twelve-month notice is not shown: {s!r}"

    assert sha(o_db) == before["options"] and sha(s_db) == before["stack"], "a bot ledger changed"
    assert snapshot(home / "var") == before["var"], "a file appeared or changed under var/"
    mine = [o for o in opened if o[1].resolve() in (o_db.resolve(), s_db.resolve())]
    assert {"options", "stack"} <= {o[0] for o in mine}, f"a bot was not read with its own Ledger: {opened}"
    assert all(o[2] for o in mine), f"a bot ledger was opened for writing: {mine}"


def test_the_stack_bot_without_a_booked_session_is_not_started(home):
    make_options_ledger(home)
    write_stack_config(home, enabled=True, start="2027-06-01")
    make_stack_ledger(home, booked=(), first_run=None, flags=())
    stack = matching(lines_of(run_review("2026-12-19")), STACK)
    assert stack and any("not started" in x.lower() for x in stack), stack


def test_absent_ledgers_are_said_in_their_rows_and_the_other_rows_still_appear(home):
    """D1 "For every bot" (R4): no options ledger and no stack ledger."""
    rv = run_review("2026-12-19")
    lines = lines_of(rv)
    assert any(ABSENT.search(x) for x in matching(lines, OPTIONS)), f"the options bot's row does not say: {lines}"
    assert any(ABSENT.search(x) for x in matching(lines, STACK)), f"the stack bot's row does not say: {lines}"
    assert forward_line(fund_row(H004_ID)) in lines and forward_line(fund_row(H007_ID)) in lines
    assert old_stock_line(d09_row()) in lines
    assert not (home / "var" / "optionsbot").exists() and not (home / "var" / "stackbot").exists()


@pytest.mark.parametrize("broken", ["options", "stack"])
def test_an_unreadable_ledger_is_said_in_its_row_and_the_other_rows_still_appear(home, broken):
    o_db, s_db = make_options_ledger(home), make_stack_ledger(home)
    bad = o_db if broken == "options" else s_db
    for p in bad.parent.glob(bad.name + "*"):
        p.unlink()
    bad.write_bytes(b"this is not a ledger, only bytes")
    before = sha(bad)
    lines = lines_of(run_review("2026-12-19"))
    if broken == "options":
        assert any(UNREADABLE.search(x) for x in matching(lines, OPTIONS)), lines
        assert re.search(r"4\.50*%", " ".join(matching(lines, STACK))), "the stack bot's row went missing"
    else:
        assert any(UNREADABLE.search(x) for x in matching(lines, STACK)), lines
        o01 = matching(lines, r"\bO01\b")
        assert o01 and re.search(r"(?<![\d.])\+?1\.20*%", o01[0]), "the options bot's row went missing"
    assert forward_line(fund_row(H004_ID)) in lines and old_stock_line(d09_row()) in lines
    assert sha(bad) == before


def test_the_fund_and_d09_lines_are_unchanged_away_from_a_checkpoint(home):
    """D1 (R5): "Its current fund and D09 rows are unchanged"."""
    make_options_ledger(home)
    make_stack_ledger(home)
    funds = [fund_row(H004_ID), fund_row(H007_ID), {"id": "h007_x", "stage": "shadow", "kind": "fund bot",
                                                   "status": "too early: 4 sessions since promotion (need 5)",
                                                   "sessions": 4}]
    stocks = [d09_row(), d09_row(n=20, live=-0.03)]
    rv = run_review("2026-12-19", funds=funds, stocks=stocks)
    lines = lines_of(rv)
    for r in funds:
        assert forward_line(r) in lines, f"the fund line changed: {forward_line(r)!r} not in {lines}"
    for r in stocks:
        assert old_stock_line(r) in lines, f"the D09 line changed: {old_stock_line(r)!r} not in {lines}"
    assert [r["id"] for r in rv["flagged"] if r["id"] == "D09"] == ["D09"]       # the bad D09 row still needs a look


def test_qlab_critic_without_write_prints_the_rows_and_writes_nothing(home, capsys):
    """D1: `qlab critic` without --write (and never --send) prints every bot's row; nothing is written anywhere."""
    make_options_ledger(home)
    make_stack_ledger(home)
    research_before = snapshot(home / "research")
    ap = ArgumentParser(prog="qlab")
    sub = ap.add_subparsers(dest="cmd", required=True)
    critic.register(sub)
    args = ap.parse_args(["critic", "--date", "2026-12-19"])
    assert not getattr(args, "write", False) and not getattr(args, "send", False)
    rc = (getattr(args, "fn", None) or getattr(args, "func"))(args)
    out = capsys.readouterr().out
    assert rc in (0, None)
    assert re.search(r"\bO01\b", out) and re.search(r"\bO02\b", out) and STACK.search(out), out
    assert "no cycles yet" in out.lower()
    assert snapshot(home / "research") == research_before, "the critic wrote without --write"
    assert not (home / "research" / "reviews").exists()


# ====================================================================================================== 2. checkpoints
def first_live_of_fund_bots() -> str:
    """The first session after promotion, from the fund monitor's own start date (monitor.check_bot counts the sessions
    after str(promoted)[:10])."""
    promoted = monitor.promoted_date({"id": H004_ID, "stage": "shadow", "promoted": PROMOTED}, [])
    return str(cal.next_session(str(promoted)[:10]).date())


def test_checkpoints_yaml_is_fixed_as_the_spec_says():
    text = CHECKPOINTS.read_text()
    assert "Fixed 2026-12-16" in text and "no live result was used" in text
    data = yaml.safe_load(text)
    bots = {str(b["id"]): b for b in data["bots"]}
    assert set(bots) == BOT_IDS
    assert first_live_of_fund_bots() == "2026-11-23"
    want = {"D09": ("research/bank/D09-forward-test.md", "2026-11-30", 0.005),
            H004_ID: ("research/bank/H004-forward-test.md", "2026-11-23", 0.005),
            H007_ID: ("research/bank/H007-forward-test.md", "2026-11-23", 0.005),
            STACK_ID: ("research/bank/H043-forward-test.md", "2026-12-16", None)}
    for bot, (plan, first, p) in want.items():
        b = bots[bot]
        assert b["plan"] == plan and (REPO / plan).exists()
        assert str(b["first_live_session"]) == first and cal.is_session(first)
        assert b["look_every"] == 252
        assert b.get("proven_p", "absent") == p if p is None else b["proven_p"] == pytest.approx(p)
    assert "proven_p" in bots[STACK_ID] and bots[STACK_ID]["proven_p"] is None
    for bot in ("O01", "O02"):
        assert bots[bot]["plan"] == "docs/OPTIONS-BOT.md" and (REPO / "docs" / "OPTIONS-BOT.md").exists()


def flat(obj) -> list:
    if isinstance(obj, dict):
        return [v for x in obj.values() for v in flat(x)]
    if isinstance(obj, (list, tuple)):
        return [v for x in obj for v in flat(x)]
    return [obj]


def entry(cps: list[dict], bot: str) -> dict:
    found = [d for d in cps if bot in [str(v) for v in flat(d) if isinstance(v, str)]]
    assert len(found) == 1, f"{bot}: {len(found)} entries in {cps}"
    return found[0]


def nth_session(first: str, n: int):
    s = cal.sessions(first, pd.Timestamp(first) + pd.Timedelta(days=int(n * 1.6) + 30))
    return s[n - 1].date() if len(s) >= n else None


def test_checkpoints_counts_sessions_and_dates_on_the_exchange_calendar(home):
    """D2 (R1, R3) on Saturday 2026-12-19: D09 has had 15 sessions, H004 and H007 19, the stack bot 3; each next
    checkpoint is session 252, D09's on 2027-11-30 and the fund bots' on 2027-11-23."""
    cps = critic.checkpoints(today="2026-12-19")
    assert {b for b in BOT_IDS if any(b in [str(v) for v in flat(d) if isinstance(v, str)] for d in cps)} == BOT_IDS
    for bot, first, so_far in (("D09", "2026-11-30", 15), (H004_ID, "2026-11-23", 19), (H007_ID, "2026-11-23", 19),
                               (STACK_ID, "2026-12-16", 3)):
        assert len(cal.sessions(first, "2026-12-19")) == so_far
        values = flat(entry(cps, bot))
        nums = [v for v in values if isinstance(v, (int, float, np.integer, np.floating)) and not isinstance(v, bool)]
        assert so_far in nums, f"{bot}: {so_far} sessions so far not among {values}"
        assert 252 in nums, f"{bot}: the next checkpoint's session number (252) not among {values}"
        day = nth_session(first, 252)
        if day is not None:                       # qlab.cal reaches 360 days ahead of today; the stack bot's is later
            assert str(day) in [str(v)[:10] for v in values], f"{bot}: {day} not among {values}"
    assert nth_session("2026-11-30", 252) == pd.Timestamp("2027-11-30").date()
    assert nth_session("2026-11-23", 252) == pd.Timestamp("2027-11-23").date()


def test_checkpoints_runs_for_today_without_an_argument(home):
    cps = critic.checkpoints()
    assert isinstance(cps, list) and len(cps) == len(BOT_IDS)


def test_at_a_checkpoint_the_line_asks_the_owner_and_nothing_changes(home):
    """D2 and build lesson 27 (R2): Saturday 2027-12-04 is three sessions after D09's 252nd session and eight after
    H004's and H007's. Each line says the checkpoint was reached and asks the owner; the stack bot (session 246) does
    not. Nothing changes: the research ledger's statuses, the bots' ledgers, the configurations, the checkpoint file and
    every other file stay as they were; write() adds only its review and its lessons."""
    make_options_ledger(home)
    make_stack_ledger(home)
    lab = make_research_ledger(home)
    before_db = dump(lab)
    before_files = snapshot(home)
    real_checkpoints = sha(CHECKPOINTS)
    rv = run_review("2027-12-04")
    lines = lines_of(rv)
    for bot in ("D09", H004_ID, H007_ID):
        got = [x for x in matching(lines, re.escape(bot)) if f"checkpoint 1 reached: {ASKS}" in x]
        assert got, f"{bot}: no line says 'checkpoint 1 reached: {ASKS}' in {lines}"
    assert not any("checkpoint 1 reached" in x for x in matching(lines, STACK))
    path = critic.write(rv, home)
    assert dump(lab) == before_db, "the research ledger changed"
    after = snapshot(home)
    changed = {k for k in set(before_files) | set(after) if before_files.get(k) != after.get(k)}
    allowed = {str(path.relative_to(home)), "research/memory/lessons.yaml"}
    assert changed <= allowed, f"files other than the review and its lessons changed: {sorted(changed - allowed)}"
    assert sha(CHECKPOINTS) == real_checkpoints
    assert f"checkpoint 1 reached: {ASKS}" in path.read_text()


def test_before_a_checkpoint_no_line_says_it_was_reached(home):
    """Saturday 2027-11-20: D09 has had 246 sessions and H004 250, so no checkpoint has been reached."""
    lines = lines_of(run_review("2027-11-20"))
    assert not any("checkpoint 1 reached" in x for x in lines), lines
    assert len(cal.sessions("2026-11-30", "2027-11-20")) == 246 and len(cal.sessions("2026-11-23", "2027-11-20")) == 250


# ====================================================================================================== 3. the plans
def sections(text: str) -> dict[str, str]:
    out, name = {}, None
    for line in text.splitlines():
        if line.startswith("## "):
            name = line[3:].strip()
            out[name] = ""
        elif name is not None:
            out[name] += line + "\n"
    return out


def first_paragraph(text: str) -> str:
    lines = text.splitlines()
    i = next(k for k, x in enumerate(lines) if x.startswith("# ")) + 1
    while i < len(lines) and not lines[i].strip():
        i += 1
    para = []
    while i < len(lines) and lines[i].strip() and not lines[i].startswith("#"):
        para.append(lines[i].strip())
        i += 1
    return " ".join(para)


D09_NOT_CHANGE_FIRST = "- A day, a week or a month of results, in either direction."


@pytest.mark.parametrize("card", sorted(PLANS))
def test_each_new_plan_is_copied_from_d09s(card):
    """D3 (R7): D09's headings in order, its two label sections, its p bar and its spacing, the first paragraph's
    statements, and D09's lines that do not apply dropped with a note (E001, rule F)."""
    d09 = D09_PLAN.read_text()
    text = PLANS[card].read_text()
    heads = lambda t: [x.strip() for x in t.splitlines() if x.startswith("## ")]   # noqa: E731
    assert heads(text) == heads(d09)
    assert sum(1 for x in text.splitlines() if x.startswith("# ")) == 1
    sec = sections(text)
    assert D09_NOT_CHANGE_FIRST in sec["What would not change anything"]
    assert "252" in text
    if card != "H043":
        assert "0.005" in text
    para = first_paragraph(text)
    assert "2026-12-16" in para, para
    assert "D09" in para and re.search(r"cop(y|ied)", para, re.I), para
    assert "live result" in para.lower(), para
    assert "until the owner decides otherwise" in para, para
    assert re.search(r"only (ever )?asks the owner", para, re.I), para
    if card in ("H004", "H007"):
        assert re.search(r"\b17\b", para), para
    assert "E001" in text and "rule F" in text, "D09's dropped lines need their notes (E001, rule F's spreads)"
    assert not re.search(r"^\s*-\s*\*\*Supported\.\*\*", text, re.M), "D09's E001 'Supported' rule was copied as a rule"


@pytest.mark.parametrize("card", ["H004", "H007"])
def test_the_fund_bots_plans_say_proven_and_retire_as_the_spec_does(card):
    label = sections(PLANS[card].read_text())["What would change the label"]
    proven = [x for x in label.splitlines() if "Proven" in x]
    assert proven and "0.005" in " ".join(proven) and "twins" in " ".join(proven).lower(), label
    assert "Retire" in label
    assert re.search(r"(kill|stop) rule", label, re.I) and re.search(r"not restart", label, re.I), label
    assert "two checkpoints in a row" in label and "median of its twins" in label, label


def test_the_stack_bots_plan_has_no_proven_and_retires_by_its_own_rules_only():
    text = PLANS["H043"].read_text()
    label = sections(text)["What would change the label"]
    assert not re.search(r"^\s*-\s*\*\*Proven", label, re.M), "the stack bot has no live twins: no Proven"
    assert "Retire" in label and re.search(r"kill[- ]level", label, re.I), label
    assert re.search(r"twelve-month notice|12-month notice|notice", label, re.I), label
    assert re.search(r"rejected", text, re.I) and re.search(r"twins", text, re.I)


# ====================================================================================================== 4. lessons
def weekly(root: Path, bot: str) -> list[str]:
    return [str(x["text"]) for x in memory.load_lessons(root).get(bot, []) if str(x.get("text")).startswith(
        "Weekly critic:")]


def test_a_repeated_flag_adds_no_duplicate_lesson_and_an_answer_does_not_reopen_it(home):
    """D4 (R8): only a text that differs from the most recent "Weekly critic:" lesson for that id is added."""
    hist = pd.Series(np.random.default_rng(6).normal(0.0006, 0.01, 1500))
    low = critic.stock_row("D09", [-0.03] * 20, [0.0] * 20, hist, [])
    low_stop = critic.stock_row("D09", [-0.03] * 20, [0.0] * 20, hist, ["A: its book is 40% below its peak"])
    fund = {**fund_row(H007_ID), "flags": ["below the 5th percentile of its own history for a window this long"],
            "status": "below the 5th percentile of its own history for a window this long", "realised": -0.05}
    assert low["status"] != low_stop["status"]

    def week(when, d09, funds=(fund,)):
        critic.write(run_review(when, funds=list(funds), stocks=[d09]), home)

    week("2026-12-19", low)
    assert len(weekly(home, "D09")) == 1 and len(weekly(home, H007_ID)) == 1
    week("2026-12-26", low)                                            # the same flag a week later: nothing new
    assert len(weekly(home, "D09")) == 1 and len(weekly(home, H007_ID)) == 1
    memory.add_lesson("D09", "Answer: checked; the fall was the market's, the rule is as written", "the owner",
                      "2026-12-27", home)
    week("2027-01-02", low)                                            # an answer does not reopen the same flag
    assert len(weekly(home, "D09")) == 1
    week("2027-01-09", low_stop, funds=())                             # a different text: one more
    assert len(weekly(home, "D09")) == 2
    week("2027-01-16", low, funds=())                         # back to the first text: it differs from the last
    texts = weekly(home, "D09")
    assert len(texts) == 3 and texts[0] == texts[2] != texts[1]
    answers = [x for x in memory.load_lessons(home)["D09"] if str(x["text"]).startswith("Answer:")]
    assert len(answers) == 1


def test_the_module_docstring_documents_the_lesson_rules():
    doc = critic.__doc__ or ""
    assert "Weekly critic:" in doc and "Answer:" in doc


def test_the_critic_calls_no_ledger_writer_and_takes_no_lock():
    """Section 0: the critic never writes a bot's ledger or the research ledger, never takes a lock, never promotes
    or relabels (read in its source)."""
    tree = ast.parse(Path(critic.__file__).read_text())
    bad_names = {"set_status", "record_verdict", "upsert_hypothesis", "record_trial", "record_lockbox", "add_paper",
                 "set_flag", "put_checkpoint", "set_meta", "set_phase", "put_cycle", "bot_lock", "resume",
                 "promote_to_paper"}
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and (node.attr in bad_names or (
                isinstance(node.value, ast.Name) and node.value.id == "ledger" and node.attr == "connect")):
            found.add(node.attr)
        elif isinstance(node, ast.Name) and node.id in bad_names:
            found.add(node.id)
        elif isinstance(node, ast.ImportFrom):
            found |= {a.name for a in node.names if a.name in bad_names | {"promote"}}
            if (node.module or "").endswith("promote"):
                found.add(node.module)
    assert not found, f"critic.py names writers, locks or promotion: {sorted(found)}"
    assert budget.CHECKPOINTS_FILE.name == "checkpoints.yaml"
