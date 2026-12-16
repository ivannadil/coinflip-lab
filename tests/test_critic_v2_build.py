"""Loop v2 part D (research/drafts/loop-v2/BUILD-SPEC.md): the weekly critic reads every live bot, read-only, and the
checkpoints fixed in advance in research/bank/checkpoints.yaml. PAPER only.

Every bot ledger here is made up in a temporary folder with the bot's own Ledger class; no test opens a live ledger,
the live research ledger or a bot's lock, and none reads an operator switch. A checkpoint only asks the owner: a test
reaches one and checks that no label, stage, ledger or research status changes.
"""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import shutil
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from qlab import cal
from qlab.research import critic, memory

ROOT = Path(__file__).resolve().parents[1]
CARDS = {"O01": "research/drafts/options-1/O01-weekly-cash-secured-put.md",
         "O02": "research/drafts/options-1/O02-one-session-put.md"}
KILL = {"A": {"flag": 0.09, "review": 0.18, "suspend": 0.27},
        "C": {"sessions": [60, 252], "flag": [-0.04, -0.08], "review": [-0.06, -0.12]},
        "K": {"cycles": 50, "flag": 0.00024, "review": 0.00048},
        "X": {"fills": 100, "flag": 10, "review": 25}}
REACHED_1 = "checkpoint 1 reached: the written plan asks the owner to decide; nothing changes by itself"
FUND_IDS = ("h004_month_end_rebalancing_flow_v1", "h007_month_end_treasuries_tlt_v1")


def _sha(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _files(folder) -> set:
    return {p.name for p in Path(folder).iterdir()}


# ------------------------------------------------------------------ made-up bots
def _options_cfg(noise: dict | None = None):
    """The options bot's two cards as a parsed configuration, built here (never from config/optionsbot.yaml)."""
    from qlab.optionsbot import config as oc
    cards = []
    for cid, card in CARDS.items():
        head = yaml.safe_load((ROOT / card).read_text().split("---", 2)[1])
        cards.append({"id": cid, "card": card, "params": dict(head["params"]),
                      "checkpoint_t": float(head["checkpoint_t"]), "proven": False, "kill": KILL})
    cfg = oc.parse({"stage": "shadow", "first_session": "2026-12-07", "feed": "indicative", "cards": cards})
    if noise:                                  # what a config that stated a noise per cycle would carry
        for item in cfg.raw["cards"]:
            if item["id"] in noise:
                item["noise_per_cycle"] = noise[item["id"]]
    return cfg


def _options_ledger(folder: Path, cycles=(), flags=None, sessions=None, points=()) -> Path:
    from qlab.optionsbot.ledger import Ledger
    folder.mkdir(parents=True, exist_ok=True)
    led = Ledger(folder / "state.db")
    with led.tx() as con:
        for book, start, end, lead in cycles:
            led.put_cycle(con, book, start, end, 0.01 + lead, 0.01, lead, 0.0001, {})
        for card, number, session, t, result in points:
            led.put_checkpoint(con, card, number, session, t, 1, False, result, {})
    for name, value in (flags or {}).items():
        led.set_flag(name, value)
    for s, why in (sessions or {}).items():
        if why:
            led.not_clean(s, [why])
        else:
            led.ensure_session(s)
    led.close()
    return folder / "state.db"


def _stack_ledger(folder: Path, nets=(), control=(), days=None, meta=None, flags=None) -> Path:
    """A stack-bot ledger with marks for both books: `nets` and `control` are daily net returns on `days`."""
    from qlab.stackbot.ledger import Ledger
    folder.mkdir(parents=True, exist_ok=True)
    led = Ledger(folder / "state.db")
    days = list(days or [f"{s:%Y-%m-%d}" for s in cal.sessions("2026-12-16", "2027-06-30")][:len(nets)])
    with led.tx() as con:
        led.set_meta(con, **{"first_run": "2026-12-15", "first_trade": days[0] if days else "2026-12-16",
                             "capital": "10000.0", "positions_only": "0", "kill_p95": "0.0442",
                             "kill_p99": "0.0547", **(meta or {})})
        for book, series in (("stack", nets), ("control", control)):
            eq = 10000.0 * np.cumprod(1.0 + np.asarray(series, dtype=float))
            for i, (s, r) in enumerate(zip(days, series)):
                con.execute("INSERT INTO marks (session, book, e_close, daily_net, total_return, first) VALUES "
                            "(?, ?, ?, ?, ?, ?)", (s, book, float(eq[i]), float(r), float(eq[i] / 10000.0 - 1.0),
                                                   int(i == 0)))
        for name, text in (flags or {}).items():
            led.set_flag(con, name, text, "2026-12-16T16:20:00-05:00")
    led.close()
    return folder / "state.db"


def _lab_db(path: Path, status: str = "REJECTED") -> Path:
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE hypotheses (id TEXT PRIMARY KEY, status TEXT)")
    con.execute("INSERT INTO hypotheses VALUES ('H043', ?)", (status,))
    con.commit()
    con.close()
    return path


def _lab_root(tmp_path: Path) -> Path:
    """A lab root holding a copy of the real checkpoints.yaml and an empty lessons file."""
    root = tmp_path / "lab"
    (root / "research" / "bank").mkdir(parents=True)
    shutil.copy(ROOT / "research" / "bank" / "checkpoints.yaml", root / "research" / "bank" / "checkpoints.yaml")
    (root / "research" / "memory").mkdir(parents=True)
    (root / "research" / "memory" / "lessons.yaml").write_text("lessons:\n")
    return root


def _fund(bot_id: str, status: str = "inside its expected range", flags=()) -> dict:
    return {"id": bot_id, "stage": "shadow", "kind": "fund bot", "since": "2026-11-22", "through": "2027-12-20",
            "sessions": 270, "realised": 0.031, "expected_p5": -0.05, "expected_p95": 0.09,
            "percentile_vs_shift_twins": 61.0, "status": status, "flags": list(flags)}


def _d09() -> dict:
    hist = pd.Series(np.random.default_rng(6).normal(0.0006, 0.01, 1500))
    return critic.stock_row("D09", [0.0006] * 20, [0.0] * 20, hist, [])


# ------------------------------------------------------------------ the options bot
def test_options_rows_read_cycles_leads_and_every_flagged_kill_rule(tmp_path):
    folder = tmp_path / "optionsbot"
    _options_ledger(folder,
                    cycles=[("O02", "2026-12-07", "2026-12-08", 0.0010), ("O02", "2026-12-08", "2026-12-09", -0.0004),
                            ("O02", "2026-12-09", "2026-12-10", 0.0024), ("O02.n1", "2026-12-07", "2026-12-08", 0.5)],
                    flags={"kill:O01:A:flag": {"since": "2026-12-15"}, "kill:O01:C60:review": {"since": "2026-12-15"},
                           "kill:O01:K:flag": {"since": "2026-12-15"}, "kill:O01:X:review": {"since": "2026-12-15"},
                           "kill:O01:C252:flag": None, "kill:O01.n1:A:flag": {"since": "2026-12-15"},
                           "suspended:O02": {"session": "2026-12-14",
                                             "why": "kill rule F: t is -2.10, at or below -2.0"}},
                    sessions={"2026-12-08": "a skipped decision", "2026-12-15": "a carried mark", "2026-12-16": None})
    rows = critic._options_rows(root=folder, when="2026-12-16", cfg=_options_cfg())
    o1, o2 = rows
    assert [r["id"] for r in rows] == ["O01", "O02"] and all(r["kind"] == "options bot" for r in rows)
    assert o1["cycles"] == 0 and o1["lead_sum"] is None and "no cycles yet" in critic.line(o1)
    assert o1["flags"] == ["kill rule A: flagged", "kill rule C over 60 sessions: asks the owner to decide",
                           "kill rule K: flagged", "kill rule X: asks the owner to decide",
                           "kill rule E: not clean on 2026-12-15"]       # 12-08 is outside the review's week
    assert o2["cycles"] == 3 and o2["lead_sum"] == pytest.approx(0.0030)   # its neighbour's cycles are not its own
    assert o2["flags"] == ["kill rule E: not clean on 2026-12-15",
                           "kill rule F: suspended since 2026-12-14, exits only until the owner restarts it"]
    text = critic.line(o2)
    assert text.startswith("O02 [options bot, shadow, UNPROVEN]: 3 cycle(s) closed; its cycle leads over its "
                           "delta-matched control sum to +0.30%")
    assert o1["noise_per_cycle"] is None and "noise per cycle" not in critic.line(o1)


def test_options_rows_say_no_cycles_and_show_recorded_checkpoints_and_a_stated_noise(tmp_path):
    folder = tmp_path / "optionsbot"
    _options_ledger(folder, points=[("O02", 1, "2027-12-07", -2.3, "retire")], sessions={"2026-12-16": None})
    o1, o2 = critic._options_rows(root=folder, when="2026-12-16", cfg=_options_cfg(noise={"O01": 0.0035}))
    assert o1["status"] == "no kill rule flagged" and not o1["flags"]
    assert "no cycles yet" in critic.line(o1) and "the card's noise per cycle, as its config states it: 0.0035" in \
        critic.line(o1)
    assert o2["flags"] == ["kill rule F: a retire condition at a checkpoint; the owner decides"]
    assert "forward test: checkpoint 1 recorded on 2027-12-07 (t -2.30, retire)" in critic.line(o2)


def test_an_absent_or_damaged_options_ledger_gives_rows_that_say_so_and_the_others_still_appear(tmp_path):
    cfg = _options_cfg()
    absent = critic.review("2026-12-16", funds=lambda: [_fund(FUND_IDS[0])], stocks=lambda: [_d09()],
                           options=lambda: critic._options_rows(root=tmp_path / "none", when="2026-12-16", cfg=cfg),
                           stack=lambda: [], schedule=lambda: [])
    assert [r["id"] for r in absent["rows"]] == [FUND_IDS[0], "D09", "O01", "O02"]
    assert all("its ledger is absent" in critic.line(r) for r in absent["rows"][2:])
    assert sum("its ledger is absent" in e for e in absent["errors"]) == 2
    assert "## Could not be checked" in critic.render(absent) and not (tmp_path / "none").exists()
    bad = tmp_path / "bad"
    bad.mkdir()
    (bad / "state.db").write_bytes(b"this is not a database at all" * 200)
    before = _sha(bad / "state.db")
    rows = critic._options_rows(root=bad, when="2026-12-16", cfg=cfg)
    assert [r["id"] for r in rows] == ["O01", "O02"]
    assert all(r["unreadable"] and "its ledger could not be read" in r["status"] for r in rows)
    assert _sha(bad / "state.db") == before and _files(bad) == {"state.db"}


def test_an_options_config_that_cannot_be_read_or_has_no_cards_is_a_row(tmp_path, monkeypatch):
    from qlab.optionsbot import config as oc

    def broken(*a, **k):
        raise oc.OptionsBotConfigError("unknown keys in card O01: ['noise_per_cycle']")
    monkeypatch.setattr(oc, "load", broken)
    rows = critic._options_rows(root=tmp_path, when="2026-12-16")
    assert rows[0]["unreadable"] and "its config could not be read" in critic.line(rows[0])
    idle = critic._options_rows(root=tmp_path, when="2026-12-16", cfg=oc.OptionsBotConfig())
    assert idle[0]["status"] == "no cards in config/optionsbot.yaml: the bot is idle"


# ------------------------------------------------------------------ the stock bot (D09)
def test_the_stock_bot_rows_say_when_its_ledger_is_absent_or_cannot_be_read(tmp_path, monkeypatch):
    from qlab.stockbot import config as sc
    raw = yaml.safe_load((ROOT / "config" / "stockbot.yaml").read_text())
    raw["alpaca_paper_mirror"] = {"enabled": False, "owner_words": None}   # the test sets the switch itself
    for rule in raw["rules"]:
        rule["fingerprint"] = None                                         # not needed to read a ledger
    (tmp_path / "stockbot.yaml").write_text(yaml.safe_dump(raw))
    cfg = sc.load(tmp_path / "stockbot.yaml")
    monkeypatch.setattr(sc, "load", lambda *a, **k: cfg)
    ids = [r.id for r in cfg.rules]
    gone = critic._stock_rows(root=tmp_path / "nowhere")
    assert [r["id"] for r in gone] == ids and "D09" in ids and not (tmp_path / "nowhere").exists()
    assert critic.line(gone[ids.index("D09")]) == "D09 [stock bot, shadow]: its ledger is absent (" + str(
        tmp_path / "nowhere" / "state.db") + ")"
    bad = tmp_path / "bad"
    bad.mkdir()
    (bad / "state.db").write_bytes(b"this is not a ledger" * 300)
    worse = critic._stock_rows(root=bad)
    assert [r["id"] for r in worse] == ids and all(r["unreadable"] for r in worse)
    assert all("its ledger could not be read" in r["status"] and not r.get("flags") for r in worse)
    rv = critic.review("2026-12-16", funds=lambda: [_fund(FUND_IDS[0])], stocks=lambda: worse, options=lambda: [],
                       stack=lambda: [], schedule=lambda: [])
    assert len(rv["rows"]) == 1 + len(ids) and not rv["flagged"] and "## Could not be checked" in critic.render(rv)


# ------------------------------------------------------------------ the stack bot
def test_the_stack_row_shows_sessions_result_against_control_and_no_warning(tmp_path):
    folder = tmp_path / "stackbot"
    _stack_ledger(folder, nets=[0.002, -0.001, 0.003], control=[0.001, 0.0, -0.002])
    lab = _lab_db(tmp_path / "lab.db")
    (row,) = critic._stack_rows(root=folder, db=lab)
    assert row["id"] == "stackbot_H043" and row["sessions"] == 3 and row["since"] == "2026-12-16"
    got = (1.002 * 0.999 * 1.003) - 1.0
    ctl = (1.001 * 1.0 * 0.998) - 1.0
    assert row["realised"] == pytest.approx(got) and row["vs_control"] == pytest.approx(got - ctl)
    assert not row["flags"] and row["status"] == "no kill-level warning and no notice"
    text = critic.line(row)
    assert text.startswith("stackbot_H043 [stack bot, shadow, UNPROVEN; card H043 REJECTED, forward evidence only]: "
                           "3 session(s) booked since 2026-12-16")
    assert f"since start {got:+.2%} vs its control {ctl:+.2%}" in text and "better" in text
    assert "95% at 4.4%, 99% at 5.5%" in text and "behind its control at 0 of the last 12 month-ends" in text


def test_the_stack_row_says_not_started_absent_or_unreadable(tmp_path):
    folder = tmp_path / "stackbot"
    _stack_ledger(folder)
    (row,) = critic._stack_rows(root=folder, db=tmp_path / "no-lab.db")
    assert row["status"].startswith("not started: no session booked yet") and not row.get("flags")
    assert "[stack bot, shadow, UNPROVEN; card H043, forward evidence only]: not started" in critic.line(row)
    (gone,) = critic._stack_rows(root=tmp_path / "nowhere", db=tmp_path / "no-lab.db")
    assert gone["unreadable"] and "its ledger is absent" in critic.line(gone) and not (tmp_path / "nowhere").exists()
    bad = tmp_path / "bad"
    bad.mkdir()
    (bad / "state.db").write_bytes(b"not sqlite" * 500)
    (worse,) = critic._stack_rows(root=bad, db=tmp_path / "no-lab.db")
    assert worse["unreadable"] and "its ledger could not be read" in worse["status"]
    rv = critic.review("2026-12-16", funds=lambda: [_fund(FUND_IDS[0])], stocks=lambda: [],
                       options=lambda: [], stack=lambda: [worse], schedule=lambda: [])
    assert len(rv["rows"]) == 2 and any(e.startswith("stackbot_H043: its ledger could not be read")
                                        for e in rv["errors"])


@pytest.mark.parametrize("nets, want", [
    ([0.0, -0.046], "kill level: past the counted run's 95% one-year drawdown level; a review is due"),
    ([0.0, -0.06], "kill level: past the counted run's 99% one-year drawdown level; a review is due"),
])
def test_the_stack_row_warns_at_the_kill_levels(tmp_path, nets, want):
    folder = tmp_path / "stackbot"
    _stack_ledger(folder, nets=nets, control=[0.0] * len(nets))
    (row,) = critic._stack_rows(root=folder, db=tmp_path / "no-lab.db")
    assert row["flags"] == [want] and row["status"] == want


def test_the_stack_row_takes_the_bots_own_warning_flag_even_when_its_marks_do_not(tmp_path):
    folder = tmp_path / "stackbot"
    _stack_ledger(folder, nets=[0.001], control=[0.0], flags={"kill_p95": "4.5% below its peak, past ...",
                                                               "notice": "behind its control ..."})
    (row,) = critic._stack_rows(root=folder, db=tmp_path / "no-lab.db")
    assert row["flags"] == ["kill level: past the counted run's 95% one-year drawdown level; a review is due",
                            "the twelve-month notice: behind its control at 12 month-ends running; a review is due"]


@pytest.mark.parametrize("behind, notice", [(12, True), (11, False)])
def test_the_stack_row_reads_the_twelve_month_notice_from_its_month_ends(tmp_path, behind, notice):
    days = cal.sessions("2026-01-01", "2026-12-31")
    month_ends = [f"{s:%Y-%m-%d}" for s in pd.Series(days, index=days).groupby(days.month).max()]
    assert len(month_ends) == 12 and month_ends[-1] == "2026-12-31"
    nets = [0.0] * 12
    control = [0.001 if i < behind else -0.5 for i in range(12)]   # the book trails its control at `behind` month-ends
    folder = tmp_path / "stackbot"
    _stack_ledger(folder, nets=nets, control=control, days=month_ends)
    (row,) = critic._stack_rows(root=folder, db=tmp_path / "no-lab.db")
    assert row["notice_below"] == behind
    assert ("the twelve-month notice: behind its control at 12 month-ends running; a review is due" in row["flags"]) \
        is notice


# ------------------------------------------------------------------ read only, never a lock
def test_reading_the_bots_writes_nothing_opens_only_read_only_and_takes_no_lock(tmp_path, monkeypatch):
    opt = _options_ledger(tmp_path / "optionsbot", cycles=[("O02", "2026-12-07", "2026-12-08", 0.001)],
                          flags={"kill:O02:A:flag": {"since": "2026-12-08"}}, sessions={"2026-12-08": None})
    stk = _stack_ledger(tmp_path / "stackbot", nets=[0.0, -0.05], control=[0.0, 0.0])
    lab = _lab_db(tmp_path / "lab.db")
    cfg = _options_cfg()
    before = {p: (_sha(p), p.stat().st_mtime_ns) for p in (opt, stk, lab)}
    folders = {f: _files(f) for f in (opt.parent, stk.parent)}
    opened = []
    real_connect = sqlite3.connect

    def connect(target, *a, **k):
        opened.append(str(target))
        assert "mode=ro" in str(target) and k.get("uri"), f"opened for writing: {target}"
        return real_connect(target, *a, **k)

    def no_lock(*a, **k):
        raise AssertionError("the critic must never take a bot's lock")
    monkeypatch.setattr(sqlite3, "connect", connect)
    monkeypatch.setattr(fcntl, "flock", no_lock)
    rows = critic._options_rows(root=opt.parent, when="2026-12-16", cfg=cfg) + \
        critic._stack_rows(root=stk.parent, db=lab)
    assert [r["id"] for r in rows] == ["O01", "O02", "stackbot_H043"] and rows[2]["flags"]
    assert any(str(opt) in x for x in opened) and any(str(stk) in x for x in opened)
    assert {p: (_sha(p), p.stat().st_mtime_ns) for p in (opt, stk, lab)} == before
    assert {f: _files(f) for f in folders} == folders                        # no journal, no -wal, no lock file


# ------------------------------------------------------------------ checkpoints
def test_the_checkpoint_file_is_fixed_from_the_plans_and_the_bots_records():
    text = (ROOT / "research" / "bank" / "checkpoints.yaml").read_text()
    assert text.startswith("# Fixed 2026-12-16 from each bot's backtest and its written plan only; no live result "
                           "was used.")
    bots = {b["id"]: b for b in yaml.safe_load(text)["bots"]}
    assert list(bots) == ["D09", *FUND_IDS, "stackbot_H043", "O01", "O02"]
    assert {k: bots[k]["first_live_session"] for k in bots} == {
        "D09": "2026-11-30", FUND_IDS[0]: "2026-11-23", FUND_IDS[1]: "2026-11-23", "stackbot_H043": "2026-12-16",
        "O01": "2026-12-07", "O02": "2026-12-07"}
    assert all(cal.is_session(b["first_live_session"]) and b["look_every"] == 252 for b in bots.values())
    assert [bots[k]["proven_p"] for k in ("D09", *FUND_IDS)] == [0.005] * 3
    assert bots["stackbot_H043"]["proven_p"] is None and bots["O01"]["proven_p"] is None
    assert all((ROOT / b["plan"]).exists() for b in bots.values())
    assert bots["O01"]["plan"] == bots["O02"]["plan"] == "docs/OPTIONS-BOT.md"
    # H004 and H007: the first session after the fund monitor's start date (the date part of `promoted`, which only a
    # promotion writes; a bot no longer listed is not checked here). Nothing below reads an operator switch.
    listed = {b["id"]: str(b["promoted"])[:10] for b in (yaml.safe_load((ROOT / "config" / "bots.yaml").read_text())
                                                         or {}).get("bots") or [] if b.get("promoted")}
    assert all(listed[k] == "2026-11-22" for k in FUND_IDS if k in listed)
    assert f"{cal.next_session('2026-11-22'):%Y-%m-%d}" == "2026-11-23" == bots[FUND_IDS[0]]["first_live_session"]
    # the options bot's first session is the one its own configuration gave when it started (2026-12-07)
    raw = yaml.safe_load((ROOT / "config" / "optionsbot.yaml").read_text()) or {}
    assert str(raw.get("first_session", "2026-12-07"))[:10] == "2026-12-07" == bots["O01"]["first_live_session"]


def test_checkpoints_count_sessions_on_the_exchange_calendar(tmp_path):
    rows = {c["id"]: c for c in critic.checkpoints("2026-12-16", root=_lab_root(tmp_path))}
    assert {k: rows[k]["sessions"] for k in rows} == {"D09": 13, FUND_IDS[0]: 17, FUND_IDS[1]: 17,
                                                     "stackbot_H043": 1, "O01": 8, "O02": 8}
    for c in rows.values():
        assert c["sessions"] == len(cal.sessions(c["first_live_session"], "2026-12-16"))
        assert c["reached"] == 0 and not c["asks_owner"] and c["next"] == 1 and c["next_session"] == 252
        assert c["sessions_to_next"] == 252 - c["sessions"]
    assert {k: rows[k]["next_date"] for k in rows} == {
        "D09": "2027-11-30", FUND_IDS[0]: "2027-11-23", FUND_IDS[1]: "2027-11-23", "stackbot_H043": "2027-12-16",
        "O01": "2027-12-07", "O02": "2027-12-07"}
    # the same count as the options bot's own rule F: its checkpoint falls on the 252nd session from its first
    from qlab.optionsbot import clock as oclock
    t = pd.Timestamp(rows["O01"]["next_date"]).tz_localize("America/New_York") + pd.Timedelta(hours=17)
    assert len(oclock.sessions_since("2026-12-07", t)) == 252
    before = critic.checkpoints("2026-11-01", root=_lab_root(tmp_path / "b"))
    assert before[0]["sessions"] == 0 and before[0]["line"].startswith("D09: its first live session is 2026-11-30")


def test_a_checkpoint_past_the_lab_calendar_still_gets_its_date(tmp_path):
    root = _lab_root(tmp_path)
    late = {c["id"]: c for c in critic.checkpoints("2031-06-02", root=root)}
    c = late["stackbot_H043"]
    assert c["reached"] == 4 and c["next"] == 5 and c["next_session"] == 1260
    import exchange_calendars as xcals
    days = xcals.get_calendar("XNYS", start="2026-01-01", end="2033-12-31").sessions
    i = days.get_loc(pd.Timestamp("2026-12-16"))
    assert c["next_date"] == f"{days[i + 1259]:%Y-%m-%d}" and c["sessions"] == len(
        days[(days >= pd.Timestamp("2026-12-16")) & (days <= pd.Timestamp("2031-06-02"))])
    done = {c["id"]: c for c in critic.checkpoints("2038-06-01", root=root)}["D09"]      # past an eleventh year
    assert done["sessions"] // 252 == 11
    assert done["reached"] == 10 and done["next"] is None and "all 10 checkpoints are past" in done["line"]


def test_a_checkpoint_asks_until_an_answer_is_dated_on_or_after_it(tmp_path):
    root = _lab_root(tmp_path)
    c = {x["id"]: x for x in critic.checkpoints("2027-12-20", root=root)}["D09"]
    assert c["reached"] == 1 and c["reached_date"] == "2027-11-30" and c["asks_owner"]
    assert REACHED_1 in c["line"]
    memory.add_lesson("D09", "Answer: an earlier flag, checked.", "the owner", "2027-11-29", root)
    assert {x["id"]: x for x in critic.checkpoints("2027-12-20", root=root)}["D09"]["asks_owner"]
    memory.add_lesson("D09", "Weekly critic: not an answer.", "review", "2027-12-04", root)
    assert {x["id"]: x for x in critic.checkpoints("2027-12-20", root=root)}["D09"]["asks_owner"]
    memory.add_lesson("D09", "Answer: checkpoint 1 read; it keeps running as it is.", "the owner", "2027-12-04", root)
    c = {x["id"]: x for x in critic.checkpoints("2027-12-20", root=root)}["D09"]
    assert not c["asks_owner"] and c["answered"] == "2027-12-04" and REACHED_1 not in c["line"]
    assert "checkpoint 1 reached on 2027-11-30; the owner's answer is recorded (2027-12-04)" in c["line"]


def test_a_missing_or_broken_checkpoint_file_never_hides_the_rows(tmp_path):
    with pytest.raises(FileNotFoundError):
        critic.checkpoints("2026-12-16", root=tmp_path)
    rv = critic.review("2026-12-16", funds=lambda: [_fund(FUND_IDS[0])], stocks=lambda: [_d09()],
                       options=lambda: [], stack=lambda: [], root=tmp_path)
    assert len(rv["rows"]) == 2 and rv["errors"][0].startswith("checkpoints: FileNotFoundError")
    assert "None listed." in critic.render(rv)
    root = _lab_root(tmp_path / "x")
    (root / "research" / "bank" / "checkpoints.yaml").write_text(
        "bots:\n  - id: D09\n    plan: p\n    first_live_session: '2026-11-28'\n    look_every: 252\n")
    with pytest.raises(ValueError, match="not a session"):
        critic.checkpoints("2026-12-16", root=root)


# ------------------------------------------------------------------ a checkpoint reached changes nothing
def test_reaching_a_checkpoint_only_asks_the_owner_and_changes_no_label_stage_or_ledger(tmp_path):
    root = _lab_root(tmp_path)
    opt = _options_ledger(tmp_path / "optionsbot", cycles=[("O02", "2027-12-06", "2027-12-07", 0.001)],
                          sessions={"2027-12-17": None})
    stk = _stack_ledger(tmp_path / "stackbot", nets=[0.001, 0.0], control=[0.0, 0.0])
    lab = _lab_db(tmp_path / "lab.db")
    cfg = _options_cfg()
    guarded = [opt, stk, lab] + [p for p in (ROOT / "config" / n for n in ("bots.yaml", "optionsbot.yaml",
                                                                          "stackbot.yaml", "stockbot.yaml")) if p.exists()]
    before = {p: _sha(p) for p in guarded}

    def stages():
        return {b["id"]: b.get("stage") for b in (yaml.safe_load((ROOT / "config" / "bots.yaml").read_text()) or {})
                .get("bots") or []}
    stages_before = stages()
    sources = {"funds": lambda: [_fund(FUND_IDS[0]), _fund(FUND_IDS[0] + "_coin"), _fund(FUND_IDS[1])],
               "stocks": lambda: [_d09()],
               "options": lambda: critic._options_rows(root=opt.parent, when="2027-12-20", cfg=cfg),
               "stack": lambda: critic._stack_rows(root=stk.parent, db=lab)}
    rv = critic.review("2027-12-20", root=root, **sources)
    lines = {r["id"]: critic.line(r) for r in rv["rows"]}
    for bot_id in ("D09", *FUND_IDS, "stackbot_H043", "O01", "O02"):
        assert REACHED_1 in lines[bot_id], bot_id
    assert REACHED_1 not in lines[FUND_IDS[0] + "_coin"]                  # a control has no checkpoints
    assert {r["id"] for r in rv["flagged"]} == {"D09", *FUND_IDS, "stackbot_H043", "O01", "O02"}
    assert lines[FUND_IDS[0]].endswith("inside its expected range; " + REACHED_1)
    assert "O01 [options bot, shadow, UNPROVEN]" in lines["O01"] and "UNPROVEN" in lines["stackbot_H043"]
    text = critic.render(rv)
    assert text.count(REACHED_1) >= 12              # each row, its "Needs a look" line and its checkpoint line
    critic.write(rv, root)
    critic.write(rv, root)                                                  # a repeat adds no lesson
    lessons = memory.load_lessons(root)
    assert set(lessons) == {"D09", *FUND_IDS, "stackbot_H043", "O01", "O02"}
    assert all(len(v) == 1 and REACHED_1 in v[0]["text"] for v in lessons.values())
    # nothing else changed: the bots' ledgers, the research status, the labels and the stages
    assert {p: _sha(p) for p in guarded} == before
    con = sqlite3.connect(f"file:{lab}?mode=ro", uri=True)
    assert con.execute("SELECT status FROM hypotheses WHERE id='H043'").fetchone()[0] == "REJECTED"
    con.close()
    assert all(not c.proven and c.label == "UNPROVEN" for c in cfg.cards)
    assert stages() == stages_before


# ------------------------------------------------------------------ lessons: no duplicates; answers count
def test_a_repeated_flag_adds_no_duplicate_lesson_but_a_changed_one_does(tmp_path):
    root = tmp_path / "lab"

    def run(day, status):
        row = {"id": FUND_IDS[0], "kind": "fund bot", "stage": "shadow", "status": status, "flags": [status]}
        rv = critic.review(day, funds=lambda: [row], stocks=lambda: [], options=lambda: [], stack=lambda: [],
                           schedule=lambda: [])
        critic.write(rv, root)
        return [x["text"] for x in memory.load_lessons(root).get(FUND_IDS[0], [])]
    a = "above the 95th percentile of its own history for a window this long: suspect a bug or luck"
    b = "drawdown has reached the written halve level"
    assert run("2026-12-04", a) == [f"Weekly critic: {a}."]
    assert run("2026-12-11", a) == [f"Weekly critic: {a}."]                 # the repeat of 12-11 adds nothing
    memory.add_lesson(FUND_IDS[0], "Answer: checked; the SPY rally of 11-20 to 11-30.", "the owner", "2026-12-12",
                      root)
    assert run("2026-12-18", a)[-1].startswith("Answer:")                   # an answer is not a critic lesson
    assert run("2026-12-25", b)[-1] == f"Weekly critic: {b}."
    assert run("2027-01-01", a)[-1] == f"Weekly critic: {a}."               # the most recent critic lesson was b
    assert len(run("2027-01-08", a)) == 4                                    # a, the answer, b, a


def test_an_old_duplicate_in_the_lessons_file_is_not_repeated_a_third_time(tmp_path):
    root = tmp_path / "lab"
    text = "above the 95th percentile of its own history for a window this long: suspect a bug or luck before " \
           "reading anything into it"
    for day in ("2026-12-04", "2026-12-11"):
        memory.add_lesson(FUND_IDS[0], f"Weekly critic: {text}.", f"research/reviews/review-{day}.md", day, root)
    row = {"id": FUND_IDS[0], "kind": "fund bot", "stage": "shadow", "status": text, "flags": [text]}
    rv = critic.review("2026-12-18", funds=lambda: [row], stocks=lambda: [], options=lambda: [], stack=lambda: [],
                       schedule=lambda: [])
    critic.write(rv, root)
    assert len(memory.load_lessons(root)[FUND_IDS[0]]) == 2
    assert critic.last_critic_text(memory.load_lessons(root)[FUND_IDS[0]]) == f"Weekly critic: {text}."


def test_the_module_says_how_duplicates_and_answers_work():
    doc = critic.__doc__
    assert '"Weekly critic:"' in doc and "most recent" in doc and "duplicate" in doc
    assert '"Answer:"' in doc and 'qlab memory lesson ID "Answer: ..." --source' in doc
    assert "never changes a label" in doc and "never reopens a" in doc


# ------------------------------------------------------------------ the three plans, copied from D09's
PLANS = {"H004": ("research/bank/H004-forward-test.md", FUND_IDS[0]),
         "H007": ("research/bank/H007-forward-test.md", FUND_IDS[1]),
         "H043": ("research/bank/H043-forward-test.md", "stackbot_H043")}


def _flat(text: str) -> str:
    return " ".join(text.split())


def test_the_three_plans_are_copies_of_d09s_with_their_own_checkpoints(tmp_path):
    d09 = (ROOT / "research" / "bank" / "D09-forward-test.md").read_text()
    sections = [x for x in d09.splitlines() if x.startswith("## ")]
    due = {c["id"]: c for c in critic.checkpoints("2026-12-16", root=_lab_root(tmp_path))}
    for card, (path, bot_id) in PLANS.items():
        text = (ROOT / path).read_text()
        assert text.startswith(f"# {card}'s forward test")
        assert [x for x in text.splitlines() if x.startswith("## ")] == sections, card
        first = _flat(text.split("\n\n")[1])                               # the first paragraph
        for words in ("Written on 2026-12-16", "copied mechanically from D09's plan",
                      "No live result was used, although H004 and H007 had about 17 live sessions then",
                      "until the owner decides otherwise", "A checkpoint only asks the owner to decide",
                      "Paper research only"):
            assert words in first, (card, words)
        flat = _flat(text)
        assert "every 252 sessions from the first live session" in flat and "at most ten checkpoints" in flat
        assert f"so the first is around {due[bot_id]['next_date']}" in flat, card
        # D09's lines that do not apply are named in a note under the list, never kept as bullets in it
        assert "Dropped from D09's list: \"Supported\", which needs E001" in flat and "rule F's quoted spreads" in flat
        assert "**Supported.**" not in flat
        assert "The single coin-flip control being ahead or behind. One control is noisy." in flat
    for card in ("H004", "H007"):
        flat = _flat((ROOT / PLANS[card][0]).read_text())
        assert "each checkpoint needs the twins p-value at or below 0.005" in flat
        assert "**Proven.** A checkpoint finds the live twins p-value at or below 0.005" in flat
        assert "a kill rule suspends the bot and the owner does not restart it" in flat
        assert "two checkpoints in a row find the live record below the median of its twins" in flat
    h043 = _flat((ROOT / PLANS["H043"][0]).read_text())
    assert "\"Proven\", because the stack bot has no live twins" in h043 and "**Proven.**" not in h043
    assert "REJECTED" in _flat(h043.split("##")[0])
    assert "a kill level" in h043 and "the twelve-month notice" in h043 and "Neither stops the bot by itself" in h043
    assert "each checkpoint needs" not in h043


def test_kill_rule_e_reads_the_review_week_across_holidays_and_the_year_boundary():
    assert critic._week("2026-11-28") == ["2026-11-20", "2026-11-23", "2026-11-24", "2026-11-25", "2026-11-27"]
    assert critic._week("2026-12-28") == ["2026-12-21", "2026-12-22", "2026-12-23", "2026-12-24", "2026-12-28"]
    assert critic._week("2027-01-04") == ["2026-12-28", "2026-12-29", "2026-12-30", "2026-12-31", "2027-01-04"]


# ------------------------------------------------------------------ the fund and D09 rows are as they were
def _old_stock_line(r: dict) -> str:
    """The stock row's line as the critic wrote it before loop v2 (commit 51e9dcb), for comparison."""
    head = f"{r['id']} [stock bot, shadow]"
    vs = (f"; its coin-flip control {r['control']:+.2%}, so {r['vs_control']:+.2%} better" if r["vs_control"] >= 0
          else f"; its coin-flip control {r['control']:+.2%}, so {-r['vs_control']:.2%} worse")
    rng = (f"; its backtest gives {r['expected_p5']:+.1%} to {r['expected_p95']:+.1%} for {r['sessions']} sessions "
           f"(this is its {r['percentile_vs_backtest']:.0f}th percentile)")
    return f"{head}: {r['realised']:+.2%} over {r['sessions']} sessions{vs}{rng}; {r['status']}"


def test_the_fund_and_d09_rows_are_unchanged_before_a_checkpoint(tmp_path):
    from qlab.reports.daily import forward_line
    fund, d09 = _fund(FUND_IDS[0]), _d09()
    want = {FUND_IDS[0]: forward_line(dict(fund)), "D09": _old_stock_line(dict(d09))}
    rv = critic.review("2026-12-16", funds=lambda: [dict(fund)], stocks=lambda: [dict(d09)], options=lambda: [],
                       stack=lambda: [], root=_lab_root(tmp_path))
    assert {r["id"]: critic.line(r) for r in rv["rows"]} == want and not rv["flagged"] and not rv["errors"]
    assert all(r["checkpoint"]["next"] == 1 for r in rv["rows"])


def test_qlab_critic_without_write_prints_every_row_and_writes_nothing(tmp_path, monkeypatch, capsys):
    rows = {"funds": [_fund(FUND_IDS[0])], "stocks": [_d09()],
            "options": [{"id": "O01", "kind": "options bot", "stage": "shadow", "label": "UNPROVEN", "cycles": 0,
                         "lead_sum": None, "status": "no kill rule flagged", "flags": []}],
            "stack": [{"id": "stackbot_H043", "kind": "stack bot", "stage": "shadow", "label": "UNPROVEN",
                       "sessions": 0, "status": "not started: no session booked yet"}]}
    monkeypatch.setattr(critic, "fund_rows", lambda: rows["funds"])
    monkeypatch.setattr(critic, "_stock_rows", lambda: rows["stocks"])
    monkeypatch.setattr(critic, "_options_rows", lambda when=None: rows["options"])
    monkeypatch.setattr(critic, "_stack_rows", lambda: rows["stack"])
    monkeypatch.setattr(critic, "checkpoints", lambda when, root=None: [])
    reviews = sorted((ROOT / "research" / "reviews").glob("*.md"))
    assert critic.cmd_critic(argparse.Namespace(date="2026-12-16", write=False, send=False)) == 0
    out = capsys.readouterr().out
    for r in [x for v in rows.values() for x in v]:
        assert f"- {critic.line(r)}" in out
    assert "O01 [options bot, shadow, UNPROVEN]: no cycles yet" in out
    assert "stackbot_H043 [stack bot, shadow, UNPROVEN; card H043, forward evidence only]: not started" in out
    assert "written:" not in out and sorted((ROOT / "research" / "reviews").glob("*.md")) == reviews
