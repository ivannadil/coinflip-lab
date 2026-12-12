"""D09's paper stage, area A: the stage (SPEC sections 3 and 9.A, tests T1 to T8). Blind tests.

Written from research/drafts/d09-paper/SPEC.md as committed at 648ca9e and from the code and tests of main 9b93c30
(the existing stock bot, its ledger and tests/test_stockbot.py's fixtures), never from the build. Each test names the
SPEC section it checks. Where the SPEC leaves something open, the docstring says how it was read.

Offline and in temporary folders only: see tests/_d09_paper_spec_support.py.
"""
from __future__ import annotations

import dataclasses
import json
import re
import sqlite3

import numpy as np
import pandas as pd
import pytest

from qlab.stockbot import bot as sb
from qlab.stockbot import clock, fingerprint
from qlab.stockbot.ledger import Ledger
from qlab.stocks import rules as rule_classes

from ._d09_paper_spec_support import (D09_LABEL, PROMOTED_AT, WORDS, NY, Book, bot_at, cfg, copy_book, copy_ledger,
                                      day, five_days, insert_stage_row, money, network_tripwire,  # noqa: F401
                                      never_the_real_env, new, promote, query, session_rows, shadow,  # noqa: F401
                                      stage_mod, stage_row, stage_sha, write)
from .test_stockbot import _config, _run_days, costs, research, ten_days  # noqa: F401

ISO_UTC = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+00:00")


@pytest.fixture
def B(tmp_path, ten_days, research, costs):
    """SPEC section 9: a copy of ten_days promoted at 2026-11-18 18:00 (effective 2026-11-19, epoch e)."""
    b = promote(tmp_path / "B", ten_days, research, costs)
    yield b
    b.close()


@pytest.fixture
def A(tmp_path, ten_days, research, costs):
    """SPEC section 9: the same copy, never promoted."""
    a = shadow(tmp_path / "A", ten_days, research, costs)
    yield a
    a.close()


def _refused():
    return new("qlab.stockbot.bot", "PromotionRefused")


# ===================================================================================================== the record
SPEC_STAGE_DDL = """
CREATE TABLE IF NOT EXISTS stage_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    at TEXT NOT NULL,
    to_stage TEXT NOT NULL,
    effective_session TEXT NOT NULL,
    cause TEXT NOT NULL,
    owner_yes INTEGER NOT NULL,
    owner_words TEXT NOT NULL,
    clean_in_a_row INTEGER NOT NULL,
    clean INTEGER NOT NULL,
    sessions INTEGER NOT NULL,
    last_booked_session TEXT,
    detail TEXT NOT NULL,
    prev_sha TEXT NOT NULL,
    sha TEXT NOT NULL);
"""


def _columns(con, table) -> list[tuple]:
    return [(r[1], str(r[2]).upper(), int(r[3]), int(r[5])) for r in con.execute(f"PRAGMA table_info({table})")]


def test_the_stage_events_table_is_in_the_ledger_schema_exactly_as_specified(tmp_path):
    """SPEC 3.2: created by Ledger.__init__ in its SCHEMA; the columns, types, NOT NULLs and key of the SQL given."""
    from qlab.stockbot import ledger as ledger_mod
    assert "stage_events" in ledger_mod.SCHEMA
    led = Ledger(tmp_path / "state.db")
    led.close()
    spec = sqlite3.connect(":memory:")
    spec.executescript(SPEC_STAGE_DDL)
    con = sqlite3.connect(tmp_path / "state.db")
    try:
        assert _columns(con, "stage_events") == _columns(spec, "stage_events")
        sql = con.execute("SELECT sql FROM sqlite_master WHERE name='stage_events'").fetchone()[0]
        assert "AUTOINCREMENT" in sql.upper()
    finally:
        con.close()
        spec.close()


def test_the_stage_modules_constants():
    """SPEC 3.2, 3.3 and Appendix A."""
    stage = stage_mod()
    assert tuple(stage.STAGES) == ("shadow", "paper")
    assert tuple(stage.CAUSES) == ("owner", "kill_switch", "parity_error", "paper_failure", "promotion_incomplete",
                                   "replay", "dry_run")
    assert stage.MIN_CLEAN == 10


def test_T1_an_empty_ledger_with_a_shadow_config_is_shadow_and_sound(tmp_path):
    """T1 (SPEC 3.3): stage_at = (shadow, shadow, None, no event, ()), and verify returns []. StageView is a frozen
    dataclass with the five fields of 3.3."""
    stage = stage_mod()
    led = Ledger(tmp_path / "state.db")
    try:
        v = stage.stage_at(led, cfg(), "2026-11-19")
        assert (v.stage, v.acting, v.epoch, v.event) == ("shadow", "shadow", None, None)
        assert isinstance(v.problems, tuple) and v.problems == ()
        assert dataclasses.is_dataclass(v)
        assert {f.name for f in dataclasses.fields(v)} == {"stage", "acting", "epoch", "event", "problems"}
        with pytest.raises(dataclasses.FrozenInstanceError):
            v.stage = "paper"
        assert stage.verify(led, cfg()) == []
        assert stage.events(led) == []
    finally:
        led.close()


def test_an_older_ledger_opened_read_only_has_no_events(tmp_path):
    """SPEC 3.3: events(ledger) is [] for a ledger whose file lacks the table (an older ledger opened read-only)."""
    stage = stage_mod()
    path = tmp_path / "old.db"
    con = sqlite3.connect(path)
    con.executescript("CREATE TABLE phases (session TEXT, phase TEXT, status TEXT, attempts INTEGER DEFAULT 0, "
                      "at TEXT, detail TEXT, PRIMARY KEY (session, phase));"
                      "CREATE TABLE sessions (session TEXT PRIMARY KEY, clean INTEGER, why TEXT);"
                      "CREATE TABLE flags (name TEXT PRIMARY KEY, value TEXT);")
    con.close()
    before = path.read_bytes()
    led = Ledger(path, readonly=True)
    try:
        assert stage.events(led) == []
        assert stage.stage_at(led, cfg(), "2026-11-19").stage == "shadow"
    finally:
        led.close()
    assert path.read_bytes() == before


# ===================================================================================================== T2, T3
REFUSAL = {
    "a": ("refused: 7 clean session(s) in a row (9 of 10 in all); ten in a row are needed, and the count restarts "
          "after any session that is not clean"),
    "b": "refused: the bot is suspended by its stop rules",
    "c": ("refused: the stage record has a problem: config/stockbot.yaml says stage: paper; the stage is not set there "
          "and must say shadow"),
    "e": None,                                      # filled in from D06's strategy
    "f": "refused: D09's rule code is not sealed; only a sealed, unchanged rule can go to paper",
    "f2": "refused: D09's rule code is CHANGED; only a sealed, unchanged rule can go to paper",
    "g": ("refused: the Alpaca paper mirror is switched on in config/stockbot.yaml; switch it off for the promotion and "
          "turn it on later with its own yes"),
    "h": None,                                      # names the kill file
    "i": ("refused: 2026-11-18 CHECK is not done yet; promote between sessions (after the day's CHECK, about 16:50 New "
          "York time)"),
    "j": ("refused: the decision's run-up has started (15:32 New York); promote after today's CHECK (about 16:50 New "
          "York time)"),
    "k": "refused: the owner's yes is needed (pass --owner-yes only when the owner has said so)",
}


def _d06_sealed():
    c = _config(("D06",), unproven=())
    r = c.rules[0]
    return dataclasses.replace(c, rules=(dataclasses.replace(r, fingerprint=fingerprint.behaviour_sha(r.strategy,
                                                                                                        r.params)),))


def _setup(mods, root, ten_days, research, costs):
    """A copy of ten_days with the breaks of T2 applied: (root, bot, owner_yes, now, expected texts)."""
    copy_ledger(ten_days, root)
    config = cfg()
    if "e" in mods:
        config = _d06_sealed()
    if "f" in mods:
        config = _config(("D09",), unproven=())
    if "f2" in mods:
        c = _config(("D09",), unproven=())
        config = dataclasses.replace(c, rules=(dataclasses.replace(c.rules[0], fingerprint="0000000000000000"),))
    if "c" in mods:
        config = dataclasses.replace(config, stage="paper")
    if "g" in mods:
        config = dataclasses.replace(config, mirror_enabled=True, mirror_owner_words="yes (test)")
    owner_yes, now = True, NY(PROMOTED_AT)
    state = root / "state.db"
    if "a" in mods:
        assert write(state, "UPDATE sessions SET clean=0, why=? WHERE session='2026-11-09'",
                     (json.dumps(["broken for the test"]),)) == 1
    if "b" in mods:
        write(state, "INSERT OR REPLACE INTO flags VALUES ('suspended', ?)",
              (json.dumps({"session": "2026-11-18", "rule": "D09", "why": "test"}),))
    if "h" in mods:
        (root / "KILL").write_text("")
    if "i" in mods:
        assert write(state, "DELETE FROM phases WHERE session='2026-11-18' AND phase='CHECK'") == 1
    if "j" in mods:
        now = NY("2026-11-19 15:32")
    if "k" in mods:
        owner_yes = False
    bot = bot_at(root, research, costs, config=config)
    texts = dict(REFUSAL)
    texts["e"] = (f"refused: D06 sells at the open ({config.rules[0].strategy}); this build places closing-auction "
                  "orders only") if "e" in mods else None
    texts["h"] = f"refused: the kill switch is on ({root / 'KILL'})"
    return bot, owner_yes, now, texts


@pytest.mark.parametrize("case", ["a", "b", "c", "e", "f", "f2", "g", "h", "i", "j", "k", "l"])
def test_T2_each_refusal_has_its_own_text_and_writes_nothing(case, tmp_path, ten_days, research, costs):
    """T2 (SPEC 3.4): promotion_check(bot, True, now) on copies of ten_days, one thing broken each time; (l) is (a)
    and (k) together and gives (a)'s text. promote_to_paper refuses with the same text (PromotionRefused) and writes
    no stage event and no paper.db (SPEC 3.4: refusals come before the event)."""
    mods = ("a", "k") if case == "l" else (case,)
    root = tmp_path / case
    bot, owner_yes, now, texts = _setup(mods, root, ten_days, research, costs)
    want = texts["a" if case == "l" else case]
    try:
        if case == "e":                       # the SPEC's own test of a rule that sells at the open, checked here
            r = bot.cfg.rules[0]
            W, N = rule_classes.make(r.strategy, r.params).weights(fingerprint.fingerprint_panel().for_rules())
            assert not np.allclose(W[1:, 0, :], N[:-1, :], atol=1e-12, rtol=0)
        ok, text = sb.promotion_check(bot, owner_yes, now=now)
        assert ok is False
        assert text == want
        if case != "k":
            with pytest.raises(_refused()) as exc:
                bot.promote_to_paper(WORDS, now=now)
            assert str(exc.value) == want
        assert query(root / "state.db", "SELECT * FROM stage_events") == []
        assert bot.ledger.get_flag("stage_head") is None
        assert not (root / "paper.db").exists()
    finally:
        bot.close()


@pytest.mark.parametrize("mods, first", [(("a", "b"), "a"), (("b", "c"), "b"), (("c", "e"), "c"), (("e", "g"), "e"),
                                         (("g", "h"), "g"), (("h", "i"), "h"), (("i", "j"), "i"), (("j", "k"), "j")])
def test_T2_the_checks_run_in_the_specified_order(mods, first, tmp_path, ten_days, research, costs):
    """SPEC 3.4: promotion_check returns the first failed check, in the order 1 to 10."""
    root = tmp_path / "-".join(mods)
    bot, owner_yes, now, texts = _setup(mods, root, ten_days, research, costs)
    try:
        assert sb.promotion_check(bot, owner_yes, now=now) == (False, texts[first])
    finally:
        bot.close()


def test_T2d_a_promoted_bot_is_already_in_the_paper_stage(B):
    """T2 (d) (SPEC 3.4, check 4): after a promotion. A second promote_to_paper is refused and records nothing."""
    want = "refused: the bot is already in the paper stage (since 2026-11-19)"
    assert sb.promotion_check(B.bot, True, now=NY(PROMOTED_AT)) == (False, want)
    with pytest.raises(_refused()) as exc:
        B.bot.promote_to_paper(WORDS, now=NY("2026-11-18 18:30"))
    assert str(exc.value) == want
    assert len(B.events()) == 1


def test_nine_clean_sessions_in_a_row_are_not_enough(tmp_path, ten_days, research, costs):
    """SPEC 3.4 check 1 (MIN_CLEAN = 10): the first session not clean leaves nine in a row."""
    root = copy_ledger(ten_days, tmp_path / "nine")
    write(root / "state.db", "UPDATE sessions SET clean=0 WHERE session='2026-11-05'")
    bot = bot_at(root, research, costs)
    try:
        assert sb.promotion_check(bot, True, now=NY(PROMOTED_AT)) == (False, (
            "refused: 9 clean session(s) in a row (9 of 10 in all); ten in a row are needed, and the count restarts "
            "after any session that is not clean"))
    finally:
        bot.close()


def test_a_promotion_after_todays_decision_waits_for_its_bookkeeping(tmp_path, ten_days, research, costs):
    """SPEC 3.4 check 8: today's DECIDE has a record, so today is covered, and its first unfinished phase is named."""
    root = copy_ledger(ten_days, tmp_path / "today")
    bot = bot_at(root, research, costs)
    try:
        for phase in ("OPEN_BOOK", "DECIDE"):
            bot.run_phase("2026-11-19", phase, None)
        assert sb.promotion_check(bot, True, now=NY("2026-11-19 16:05")) == (False, (
            "refused: 2026-11-19 CLOSE_BOOK is not done yet; promote between sessions (after the day's CHECK, about "
            "16:50 New York time)"))
    finally:
        bot.close()


def test_T3_a_promotion_records_one_event_and_takes_over_the_book(tmp_path, ten_days, research, costs):
    """T3 (SPEC 3.2, 3.4, 4.2, 6.6): acceptance on ten_days at 2026-11-18 18:00."""
    stage = stage_mod()
    root = copy_ledger(ten_days, tmp_path / "B")
    bot = bot_at(root, research, costs)
    try:
        now = NY(PROMOTED_AT)
        ok, text = sb.promotion_check(bot, True, now=now)
        assert ok is True
        assert text == ("ready: 10 clean sessions in a row (10 of 10 in all), not suspended, nothing waiting to be "
                        "booked; the paper stage would start with the decision of 2026-11-19")
        held = bot.ledger.positions("D09", "rule")
        mark = bot.ledger.mark("2026-11-18", "D09", "rule")
        assert len(held) == 19 and mark is not None
        res = bot.promote_to_paper(WORDS, now=now)
        e = res["event"]
        assert res["epoch"] == e
        assert res["effective_session"] == "2026-11-19" and res["last_booked_session"] == "2026-11-18"
        assert res["opening_equity"] == {"D09": pytest.approx(mark["equity"], abs=0.005)}
        assert res["positions"] == {"D09": len(held)}
        # ------------------------------------------------------------------ the event
        rows = query(root / "state.db", "SELECT * FROM stage_events ORDER BY id")
        assert len(rows) == 1
        r = rows[0]
        assert r["id"] == e
        assert (r["to_stage"], r["cause"], r["owner_yes"], r["owner_words"]) == ("paper", "owner", 1, WORDS)
        assert (r["clean_in_a_row"], r["clean"], r["sessions"]) == (10, 10, 10)
        assert (r["effective_session"], r["last_booked_session"]) == ("2026-11-19", "2026-11-18")
        assert ISO_UTC.fullmatch(r["at"])
        detail = json.loads(r["detail"])
        assert r["detail"] == json.dumps(detail, sort_keys=True)
        assert set(detail) == {"opening_equity", "positions", "now"}
        assert detail["opening_equity"] == {"D09": pytest.approx(mark["equity"], abs=0.005)}
        assert detail["positions"] == {"D09": len(held)}
        assert pd.Timestamp(detail["now"]) == now and detail["now"].endswith("-05:00")
        assert r["prev_sha"] == "" and r["sha"] == stage_sha("", e, r)
        assert re.fullmatch(r"[0-9a-f]{64}", r["sha"])
        assert bot.ledger.get_flag("stage_head") == {"id": e, "sha": r["sha"]}
        dumped = bot.ledger.dump()["stage_events"]
        assert len(dumped) == 1 and "at" not in dumped[0] and dumped[0]["sha"] == r["sha"]
        # ------------------------------------------------------------------ the paper book
        pdb = root / "paper.db"
        assert pdb.exists()
        meta = {m["key"]: m["value"] for m in query(pdb, "SELECT * FROM meta")}
        assert meta["mode"] == "paper" and meta["schema"] == "1"
        assert pd.Timestamp(meta["created_at"]).utcoffset() == pd.Timedelta(0)        # a UTC ISO time
        (ep,) = query(pdb, "SELECT * FROM epochs")
        assert (ep["epoch"], ep["first_session"], ep["opened_from"]) == (e, "2026-11-19", "2026-11-18")
        assert ep["cause"] == "owner" and ep["ended_from"] is None and ep["end_cause"] is None
        pos = {p["symbol"]: p for p in query(pdb, "SELECT * FROM positions WHERE epoch=? AND bot_id='D09'", (e,))}
        assert set(pos) == set(held)
        for k, h in held.items():
            assert abs(pos[k]["weight"] - h["weight"]) <= 1e-12
            assert pos[k]["shares"] == h["shares"] and pos[k]["entry_session"] == h["entry_session"]
            assert abs(pos[k]["entry_price"] - h["entry_price"]) <= 0.005
        eod = query(pdb, "SELECT * FROM positions_eod WHERE epoch=? AND session='2026-11-18' AND bot_id='D09'", (e,))
        assert {p["symbol"] for p in eod} == set(held) and all(p["close"] is None for p in eod)
        (m,) = query(pdb, "SELECT * FROM marks WHERE epoch=?", (e,))
        assert (m["session"], m["bot_id"], m["opening"], m["held"]) == ("2026-11-18", "D09", 1, len(held))
        assert abs(m["equity"] - mark["equity"]) <= 0.005
        weights = sum(h["weight"] for h in held.values())
        assert abs(m["positions_value"] - weights * m["equity"]) <= 0.005
        assert abs(m["cash"] - m["equity"] * (1.0 - weights)) <= 0.005
        assert (m["ret"], m["cash_accrual"], m["pnl"], m["cost_frac"]) == (0, 0, 0, 0)
        kinds = [x["kind"] for x in query(pdb, "SELECT kind FROM events ORDER BY id")]
        assert kinds.count("OPENING") == len(held) and kinds.count("EPOCH_OPENED") == 1
        assert set(kinds) == {"OPENING", "EPOCH_OPENED"}
        # ------------------------------------------------------------------ the stage it gives
        assert stage.stage_at(bot.ledger, cfg(), "2026-11-18").stage == "shadow"
        v = stage.stage_at(bot.ledger, cfg(), "2026-11-19")
        assert (v.stage, v.acting, v.epoch, v.problems) == ("paper", "paper", e, ())
        assert v.event["id"] == e and v.event["to_stage"] == "paper"
        assert stage.verify(bot.ledger, cfg()) == []
        assert bot.stage_view("2026-11-19").acting == "paper"
        # ------------------------------------------------------------------ the message (6.6), once, recorded
        assert len(bot.notifier.sent) == 1
        sev, title, body = bot.notifier.sent[0]
        assert sev == "INFO" and title == "Stock bot [PAPER]: D09 moves to the paper stage from 2026-11-19"
        assert body == (
            "From the decision of 2026-11-19 on, D09's closing trades become orders in the lab's own paper simulator "
            "(var/stockbot/paper.db) and fill at the official close, exactly as the shadow book books them; a nightly "
            "check proves the two books equal to the cent.\n"
            f"Why now: 10 clean sessions in a row (10 of 10 in all), not suspended; the owner said: \"{WORDS}\".\n"
            f"The book carries over: {len(held)} position(s), equity {money(mark['equity'])} at the close of "
            "2026-11-18.\n"
            "The Alpaca paper mirror is off; turning it on needs its own yes.\n"
            "To stop: `qlab stockbot back-to-shadow --owner-yes`.\n\n" + D09_LABEL)
        stored = [x for x in bot.ledger.messages("2026-11-19") if x["phase"] == "STAGE"]
        assert [(x["slot"], x["title"]) for x in stored] == [(f"event:{e}", title)]
    finally:
        bot.close()


@pytest.mark.parametrize("words", ["", "  "])
def test_T3_the_owners_words_must_be_quoted(words, tmp_path, ten_days, research, costs):
    """T3 and SPEC 3.4: empty or blank words are refused, after the checks pass, and nothing is written."""
    root = copy_ledger(ten_days, tmp_path / "w")
    bot = bot_at(root, research, costs)
    try:
        with pytest.raises(_refused()) as exc:
            bot.promote_to_paper(words, now=NY(PROMOTED_AT))
        assert str(exc.value) == "refused: quote the owner's words with --owner-words"
        assert query(root / "state.db", "SELECT * FROM stage_events") == []
        assert not (root / "paper.db").exists() and bot.notifier.sent == []
    finally:
        bot.close()


def test_the_owners_words_are_kept_exactly_and_hashed_by_the_specified_formula(tmp_path, ten_days, research, costs):
    """SPEC 3.2: owner_words quoted exactly, and sha = sha256 of json.dumps([...], separators=(",", ":")) (json's
    default ensure_ascii) of the stored values. Words relayed from a chat carry curly quotes and dashes."""
    words = "Yes — “go to paper”, 2026-11-18 ✓ (test)"
    b = promote(tmp_path / "B", ten_days, research, costs, words=words)
    try:
        (r,) = b.events()
        assert r["owner_words"] == words
        assert r["sha"] == stage_sha("", r["id"], r)
        assert stage_mod().verify(b.bot.ledger, cfg()) == []
        assert f'the owner said: "{words}".' in b.note.sent[0][2]
    finally:
        b.close()


# ===================================================================================================== T4
def test_T4_the_effective_session(tmp_path, ten_days):
    """T4 (SPEC 3.3): today when today is a session with no DECIDE record (and, before_runup, before 15:32);
    otherwise the first session after today."""
    stage = stage_mod()
    root = copy_ledger(ten_days, tmp_path / "A")
    led = Ledger(root / "state.db")
    try:
        def es(t, before_runup):
            return day(stage.effective_session(led, NY(t), before_runup=before_runup))
        assert es("2026-11-19 09:00", True) == "2026-11-19"
        assert es("2026-11-19 15:31:59", True) == "2026-11-19"
        assert es("2026-11-19 15:32:00", True) == "2026-11-20"      # the run-up has started
        assert es("2026-11-18 18:00", True) == "2026-11-19"          # 11-18 has its DECIDE
        assert es("2026-11-21 10:00", True) == "2026-11-23"          # a Saturday
        assert es("2026-11-26 10:00", True) == "2026-11-27"          # Thanksgiving
        assert es("2026-11-19 15:50", False) == "2026-11-19"
        led.set_phase("2026-11-19", "DECIDE", "DONE", {})
        assert es("2026-11-19 15:50", False) == "2026-11-20"
        assert es("2026-11-19 09:00", True) == "2026-11-20"
    finally:
        led.close()


def test_T4_an_early_close_day_and_its_run_up(tmp_path, tmp_path_factory, ten_days, research, costs):
    """T4 (SPEC 3.3, 3.4 check 9): on A after 2026-11-19 to 11-25 in shadow (fifteen clean, all booked), the
    early-close day 2026-11-27: ready at 12:31:59, refused at 12:32:00 naming 12:32 (not the time it is)."""
    stage = stage_mod()
    five = five_days(tmp_path_factory, ten_days, research, costs)
    root = copy_book(five["A"], tmp_path / "A")
    bot = bot_at(root, research, costs)
    try:
        assert bot.ledger.clean_counts() == {"sessions": 15, "clean": 15, "clean_in_a_row": 15}
        assert day(stage.effective_session(bot.ledger, NY("2026-11-27 12:31:59"), before_runup=True)) == "2026-11-27"
        assert sb.promotion_check(bot, True, now=NY("2026-11-27 12:31:59")) == (True, (
            "ready: 15 clean sessions in a row (15 of 15 in all), not suspended, nothing waiting to be booked; the "
            "paper stage would start with the decision of 2026-11-27"))
        for t in ("2026-11-27 12:32:00", "2026-11-27 12:40:00"):
            ok, text = sb.promotion_check(bot, True, now=NY(t))
            assert not ok and text == ("refused: the decision's run-up has started (12:32 New York); promote after "
                                       "today's CHECK (about 16:50 New York time)")
    finally:
        bot.close()


# ===================================================================================================== T5
def test_T5_back_to_shadow_on_the_owners_word(B):
    """T5 (SPEC 3.5, 6.6): effective 2026-11-19, cause owner, the words recorded, the epoch ended, the message."""
    stage = stage_mod()
    words = "Stop the paper stage (test)"
    res = B.bot.back_to_shadow(words, now=NY("2026-11-19 10:00"))
    rows = B.events()
    assert len(rows) == 2
    r = rows[1]
    assert res == {"event": r["id"], "effective_session": "2026-11-19", "ended_epoch": B.e}
    assert (r["to_stage"], r["cause"], r["owner_yes"], r["owner_words"], r["effective_session"]) == \
        ("shadow", "owner", 1, words, "2026-11-19")
    assert r["prev_sha"] == rows[0]["sha"] and r["sha"] == stage_sha(rows[0]["sha"], r["id"], r)
    assert B.bot.ledger.get_flag("stage_head") == {"id": r["id"], "sha": r["sha"]}
    (ep,) = B.paper("SELECT * FROM epochs WHERE epoch=?", (B.e,))
    assert (ep["ended_from"], ep["end_cause"]) == ("2026-11-19", "owner") and ep["ended_at"]
    v = stage.stage_at(B.bot.ledger, cfg(), "2026-11-19")
    assert (v.stage, v.acting, v.epoch) == ("shadow", "shadow", None)
    assert stage.verify(B.bot.ledger, cfg()) == []
    title = "Stock bot [SHADOW]: D09 is back in shadow from 2026-11-19"
    got = [m for m in B.note.sent if m[1] == title]
    assert len(got) == 1 and got[0][0] == "INFO"
    assert got[0][2] == (f'On the owner\'s word ("{words}"), the paper stage ends: from the decision of 2026-11-19 on, '
                         "no orders, only decisions and would-be fills, as before.\n\n" + D09_LABEL)
    # the session then runs as a shadow session: no orders, shadow titles
    _run_days(B.bot, ["2026-11-19"])
    assert B.orders("2026-11-19") == []
    det = B.decide_detail("2026-11-19")
    assert det.get("stage", "shadow") == "shadow" and "stage_problems" not in det and "epoch" not in det
    assert all(m["title"].startswith("Stock bot [SHADOW]") for m in B.bot.ledger.messages("2026-11-19")
               if m["phase"] != "STAGE")
    assert B.bot.ledger.session_record("2026-11-19")["clean"] is True


def test_T5_back_to_shadow_without_words_and_on_a_shadow_ledger(B, A):
    """SPEC 3.5, 6.6: without words the event keeps '' and the sentence starts "On the owner's word, the paper stage
    ends"; on a shadow ledger the answer is {"already": "shadow"} and nothing is written or sent."""
    res = B.bot.back_to_shadow(None, now=NY("2026-11-19 10:00"))
    r = B.events()[-1]
    assert r["owner_words"] == "" and r["owner_yes"] == 1 and res["effective_session"] == "2026-11-19"
    body = [m for m in B.note.sent if m[1] == "Stock bot [SHADOW]: D09 is back in shadow from 2026-11-19"][0][2]
    assert body.startswith("On the owner's word, the paper stage ends: from the decision of 2026-11-19 on, no orders, "
                           "only decisions and would-be fills, as before.")
    assert B.bot.back_to_shadow("again", now=NY("2026-11-19 10:05")) == {"already": "shadow"}
    assert len(B.events()) == 2
    assert A.bot.back_to_shadow("stop (test)", now=NY("2026-11-19 10:00")) == {"already": "shadow"}
    assert A.events() == [] and not A.paper_db.exists() and A.note.sent == []


def test_two_events_on_one_effective_session_the_later_wins(B):
    """SPEC 3.2: a promotion and an immediate back-to-shadow share 2026-11-19; the later event wins."""
    stage = stage_mod()
    B.bot.back_to_shadow("changed my mind (test)", now=NY("2026-11-18 18:30"))
    rows = B.events()
    assert [r["effective_session"] for r in rows] == ["2026-11-19", "2026-11-19"]
    assert stage.stage_at(B.bot.ledger, cfg(), "2026-11-19").stage == "shadow"
    assert stage.stage_at(B.bot.ledger, cfg(), "2026-11-25").stage == "shadow"


def test_paper_sessions_before_E_finish_their_bookkeeping_as_paper(B):
    """SPEC 3.3 and 3.5: back to shadow after 2026-11-19's DECIDE acted in paper takes effect from 11-20; 11-19's
    CLOSE_BOOK and CHECK follow its acted stage (paper fills, parity), and 11-20 has no orders."""
    for phase in ("OPEN_BOOK", "DECIDE"):
        B.bot.run_phase("2026-11-19", phase, None)
    assert B.decide_detail("2026-11-19")["stage"] == "paper"
    res = B.bot.back_to_shadow("stop after today (test)", now=NY("2026-11-19 15:55"))
    assert res["effective_session"] == "2026-11-20"
    for phase in ("CLOSE_BOOK", "REFRESH", "CHECK"):
        B.bot.run_phase("2026-11-19", phase, None)
    orders = B.orders("2026-11-19")
    assert orders and all(o["state"] == "FILLED" for o in orders)
    assert B.check_detail("2026-11-19")["paper"]["parity_ok"] is True
    _run_days(B.bot, ["2026-11-20"])
    assert B.orders("2026-11-20") == []
    assert len(B.events()) == 2


# ===================================================================================================== T6, T7
def _assert_acted_in_shadow_with_a_problem(book: Book, T: str, naming: str):
    """What SPEC 3.3 says a stage problem does to session T."""
    det = book.decide_detail(T)
    assert det.get("stage") == "shadow"
    assert det.get("stage_problems") and any(naming in p for p in det["stage_problems"]), det.get("stage_problems")
    rec = book.bot.ledger.session_record(T)
    assert rec["clean"] is False and any(w.startswith("stage record problem") for w in rec["why"])
    alerts = book.alerts(T, "stage:problem")
    assert len(alerts) == 1 and alerts[0]["severity"] == "ERROR"
    assert alerts[0]["title"] == f"Stock bot [SHADOW]: the stage record has a problem on {T}"
    assert (f". The bot acts in shadow (no orders) until this is fixed, and {T} does not count as clean. The stage is "
            "set only by qlab stockbot promote-to-paper --owner-yes and back-to-shadow --owner-yes; "
            "config/stockbot.yaml must say stage: shadow.") in alerts[0]["body"]
    assert any(i["cause"] == "stage:problem" for i in book.bot.ledger.incidents() if i["session"] == T)
    if book.paper_db.exists():
        assert book.orders(T) == []


def test_T6_a_hand_edit_in_the_config_is_caught_and_never_gives_orders(tmp_path, ten_days, research, costs):
    """T6 (SPEC 3.3): a copy of ten_days, config `stage: paper`, no events, 2026-11-19 run."""
    stage = stage_mod()
    edited = dataclasses.replace(cfg(), stage="paper")
    b = shadow(tmp_path / "edit", ten_days, research, costs, config=edited)
    a = shadow(tmp_path / "A", ten_days, research, costs)
    try:
        problems = stage.verify(b.bot.ledger, edited)
        assert any(p.startswith("config/stockbot.yaml says stage: paper; the stage is not set there and must say "
                                "shadow") for p in problems)
        assert stage.stage_at(b.bot.ledger, edited, "2026-11-19").acting == "shadow"
        _run_days(b.bot, ["2026-11-19"])
        _run_days(a.bot, ["2026-11-19"])
        assert not b.paper_db.exists()
        _assert_acted_in_shadow_with_a_problem(b, "2026-11-19", "config/stockbot.yaml")
        for phase in clock.PHASES:                      # the tick's path again, at each phase time + 2 minutes
            b.bot.run_due(clock.times(pd.Timestamp("2026-11-19"))[phase] + pd.Timedelta(minutes=2))
        assert len(b.alerts("2026-11-19", "stage:problem")) == 1
        assert session_rows(b.root, "2026-11-19") == session_rows(a.root, "2026-11-19")
    finally:
        b.close()
        a.close()


@pytest.mark.parametrize("edit", ["a", "b", "c"])
def test_T7_a_hand_edit_in_the_ledger_is_caught(edit, B):
    """T7 (a), (b), (c) (SPEC 3.3, verify rules 2 and 3), each on a fresh B before 2026-11-19 runs: then 11-19 acts
    in shadow, gives no order, sends one stage:problem alert and is not clean."""
    stage = stage_mod()
    con = B.bot.ledger.con
    e = B.e
    if edit == "a":
        con.execute("UPDATE stage_events SET owner_words='changed'")
        con.commit()
        want = [f"the stage record was changed outside the bot (event {e})"]
    elif edit == "b":
        con.execute("DELETE FROM flags WHERE name='stage_head'")
        con.commit()
        want = [f"the stage record was changed outside the bot (its last event is {e}, the bot recorded none)"]
    else:
        rid = insert_stage_row(con, stage_row(to_stage="shadow", effective_session="2026-11-20", cause="owner",
                                              owner_words="hand-made (test)"), sha="x", prev_sha="x", head=False)
        want = [f"the stage record was changed outside the bot (event {rid})",
                f"the stage record was changed outside the bot (its last event is {rid}, the bot recorded {e})"]
    problems = stage.verify(B.bot.ledger, cfg())
    for w in want:
        assert any(p.startswith(w) for p in problems), (w, problems)
    v = B.bot.stage_view("2026-11-19")
    assert v.acting == "shadow" and v.problems
    _run_days(B.bot, ["2026-11-19"])
    _assert_acted_in_shadow_with_a_problem(B, "2026-11-19", "changed outside the bot")


def test_T7_a_forged_but_consistent_event_without_its_paper_book_is_not_obeyed(A):
    """SPEC 3.3: an event inserted by hand with a correct hash chain and stage_head looks sound to verify, but the bot
    adds "the paper book var/stockbot/paper.db has no paper stage <epoch>" and acts in shadow; it never creates
    paper.db in shadow (SPEC 4.1)."""
    stage = stage_mod()
    rid = insert_stage_row(A.bot.ledger.con, stage_row())
    assert stage.verify(A.bot.ledger, cfg()) == []
    assert stage.stage_at(A.bot.ledger, cfg(), "2026-11-19").stage == "paper"
    v = A.bot.stage_view("2026-11-19")
    assert v.acting == "shadow"
    assert f"the paper book var/stockbot/paper.db has no paper stage {rid}" in v.problems
    _run_days(A.bot, ["2026-11-19"])
    assert not A.paper_db.exists()
    _assert_acted_in_shadow_with_a_problem(A, "2026-11-19", "has no paper stage")


def test_a_deleted_paper_book_is_a_stage_problem(B):
    """SPEC 3.3: stage paper with no epochs row for the epoch in paper.db acts in shadow, and the bot does not create
    the file again."""
    B.bot.close()
    B.paper_db.unlink()
    B.reopen()
    v = B.bot.stage_view("2026-11-19")
    assert v.stage == "paper" and v.acting == "shadow"
    assert f"the paper book var/stockbot/paper.db has no paper stage {B.e}" in v.problems
    _run_days(B.bot, ["2026-11-19"])
    assert not B.paper_db.exists()
    _assert_acted_in_shadow_with_a_problem(B, "2026-11-19", "has no paper stage")


def test_T7d_seeding_refuses_the_live_ledger_and_a_replay_event_there_is_a_problem(A, monkeypatch):
    """T7 (d) (SPEC 3.3 rule 5, 7.4): with BotPaths.live pointing at the bot's own folder, seed_paper_stage raises
    RuntimeError("never on the live ledger") and writes nothing; a hand-inserted replay or dry_run event there gives
    "stage event <id> came from a <cause> and does not belong in the live ledger"."""
    stage = stage_mod()
    seed = new("qlab.stockbot.bot", "seed_paper_stage")
    root = A.root
    monkeypatch.setattr(sb.BotPaths, "live", classmethod(lambda cls: cls(root, kill_file=root / "KILL")))
    for cause in ("replay", "dry_run"):
        with pytest.raises(RuntimeError, match="never on the live ledger"):
            seed(A.bot, "2026-11-19", cause)
    assert A.events() == [] and not A.paper_db.exists()
    rid = insert_stage_row(A.bot.ledger.con, stage_row(cause="replay", owner_yes=0, owner_words=""))
    assert any(p.startswith(f"stage event {rid} came from a replay and does not belong in the live ledger")
               for p in stage.verify(A.bot.ledger, cfg()))
    rid2 = insert_stage_row(A.bot.ledger.con, stage_row(cause="dry_run", owner_yes=0, owner_words="",
                                                        effective_session="2026-11-20"))
    assert any(p.startswith(f"stage event {rid2} came from a dry_run and does not belong in the live ledger")
               for p in stage.verify(A.bot.ledger, cfg()))


@pytest.mark.parametrize("why, over", [
    ("to_stage not in STAGES", {"to_stage": "live"}),
    ("cause not in CAUSES", {"cause": "the_owner_said_so"}),
    ("a paper event from an automatic cause", {"cause": "kill_switch", "owner_yes": 0, "owner_words": ""}),
    ("a paper owner event without the yes", {"owner_yes": 0}),
    ("a paper owner event without words", {"owner_words": ""}),
    ("a paper owner event with nine clean sessions", {"clean_in_a_row": 9}),
    ("an effective session that is not a session", {"effective_session": "2026-11-21"}),
])
def test_verify_names_an_event_the_bot_would_never_write(why, over, tmp_path):
    """SPEC 3.3 verify rule 4: "stage event <id> is not one the bot writes (<reason>)", even with a correct chain."""
    stage = stage_mod()
    led = Ledger(tmp_path / "state.db")
    try:
        rid = insert_stage_row(led.con, stage_row(**over))
        problems = stage.verify(led, cfg())
        assert any(p.startswith(f"stage event {rid} is not one the bot writes (") for p in problems), (why, problems)
        v = stage.stage_at(led, cfg(), "2026-11-23")
        assert v.acting == "shadow" and v.problems
    finally:
        led.close()


@pytest.mark.parametrize("row", [
    {"to_stage": "shadow", "cause": "kill_switch", "owner_yes": 0, "owner_words": ""},
    {"to_stage": "shadow", "cause": "parity_error", "owner_yes": 0, "owner_words": ""},
    {"to_stage": "shadow", "cause": "paper_failure", "owner_yes": 0, "owner_words": ""},
    {"to_stage": "shadow", "cause": "promotion_incomplete", "owner_yes": 0, "owner_words": ""},
    {"to_stage": "paper", "cause": "replay", "owner_yes": 0, "owner_words": ""},
    {"to_stage": "paper", "cause": "dry_run", "owner_yes": 0, "owner_words": ""},
])
def test_verify_accepts_every_event_the_bot_writes_off_the_live_ledger(row, tmp_path):
    """SPEC 3.3, the counterpart of rules 4 and 5: the events the bot itself writes, with a correct chain and head,
    on a ledger that is not the live one, are sound."""
    stage = stage_mod()
    led = Ledger(tmp_path / "state.db")
    try:
        insert_stage_row(led.con, stage_row(**row))
        assert stage.verify(led, cfg()) == []
    finally:
        led.close()


def test_a_chain_broken_by_a_deleted_first_event_is_caught(B):
    """SPEC 3.3 verify rule 2: the first remaining row's prev_sha is no longer ''."""
    stage = stage_mod()
    B.bot.back_to_shadow("stop (test)", now=NY("2026-11-18 18:30"))
    con = B.bot.ledger.con
    con.execute("DELETE FROM stage_events WHERE id=?", (B.e,))
    con.commit()
    problems = stage.verify(B.bot.ledger, cfg())
    assert any(p.startswith("the stage record was changed outside the bot (event ") for p in problems)


# ===================================================================================================== T8
def test_T8_the_kill_switch_ends_the_paper_stage_and_closes_nothing(B, A):
    """T8 (SPEC 3.6, 6.6): run 2026-11-19 in paper, create the kill file, run 11-20. The bot goes back to shadow from
    11-20 by itself, sells nothing it did not decide, stays clean, and removing the file does not restore paper."""
    stage = stage_mod()
    _run_days(B.bot, ["2026-11-19"])
    kill = B.root / "KILL"
    kill.write_text("")
    _run_days(B.bot, ["2026-11-20"])
    rows = B.events()
    assert len(rows) == 2
    r = rows[1]
    assert (r["to_stage"], r["cause"], r["effective_session"], r["owner_yes"], r["owner_words"]) == \
        ("shadow", "kill_switch", "2026-11-20", 0, "")
    assert r["sha"] == stage_sha(rows[0]["sha"], r["id"], r)
    assert B.orders("2026-11-20") == []
    title = "Stock bot [SHADOW]: D09 is back in shadow from 2026-11-20: the kill switch is on"
    got = [m for m in B.note.sent if "the kill switch is on" in m[1]]
    assert len(got) == 1 and got[0][0] == "WARNING" and got[0][1] == title
    assert got[0][2].startswith(
        f"The kill switch file ({kill}) was there at the decision of 2026-11-20, so no order was placed and the paper "
        "stage ended. The shadow book goes on as before; nothing was sold because of it. A return to paper needs ten "
        "clean sessions in a row and the owner's yes.")
    assert B.bot.ledger.session_record("2026-11-20")["clean"] is True
    (ep,) = B.paper("SELECT * FROM epochs WHERE epoch=?", (B.e,))
    assert ep["end_cause"] == "kill_switch" and ep["ended_from"] == "2026-11-20" and ep["ended_at"]
    assert B.check_detail("2026-11-19")["paper"]["parity_ok"] is True
    det = B.decide_detail("2026-11-20")
    assert det.get("stage", "shadow") == "shadow" and "stage_problems" not in det and "epoch" not in det
    assert all(m["title"].startswith("Stock bot [SHADOW]") for m in B.bot.ledger.messages("2026-11-20"))
    # nothing was closed: the shadow book decided 11-20 as an unpromoted bot does, and the paper book sold nothing
    _run_days(A.bot, ["2026-11-19", "2026-11-20"])
    assert session_rows(B.root, "2026-11-20") == session_rows(A.root, "2026-11-20")
    held_19 = {p["symbol"] for p in B.paper("SELECT symbol FROM positions_eod WHERE epoch=? AND session='2026-11-19'",
                                            (B.e,))}
    assert {p["symbol"] for p in B.paper("SELECT symbol FROM positions WHERE epoch=?", (B.e,))} == held_19
    # removing the kill file (qlab unkill) does not bring paper back; nothing does by itself
    kill.unlink()
    _run_days(B.bot, ["2026-11-23"])
    assert B.orders("2026-11-23") == [] and len(B.events()) == 2
    assert stage.stage_at(B.bot.ledger, cfg(), "2026-11-23").stage == "shadow"
    assert stage.verify(B.bot.ledger, cfg()) == []
