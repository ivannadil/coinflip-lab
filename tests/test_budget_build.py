"""Loop v2, part C: the family budget and the card checks (qlab/research/budget.py, qlab/research/cards.py and
runner.check_budget; research/drafts/loop-v2/BUILD-SPEC.md part C). PAPER research only: made-up cards, temporary
ledgers and folders. Nothing here opens the lab's own ledger; a read-only copy of it is read only when the environment
names one (QLAB_LEDGER_COPY).

Covered:
- research/memory/families.yaml holds the ledger's 18 families, one plain line each, and every card H001 to H044 names
  one of them; families() refuses a list it cannot trust.
- cards.parse: H001 to H044 load exactly as before; a new card needs a listed family (or new_family with a reason and a
  checker) and a complete power: block, and still meets every older rule; each error names the field and points to
  research/drafts/loop-v2/PLAN.md; one card file per id.
- cards_this_month: the ledger's own created_at, in UTC, at the month and year boundaries.
- refusal: the power check, the family budget, reruns, H001 to H044, a ledger that is missing or cannot be read.
- runner.run_prelock: a refusal writes nothing at all (the whole temporary folder is compared byte for byte), on the
  fund path and before the hand-off to the stock and long-short runners; a valid new card goes on (one runs end to end
  on made-up prices); H044 and a new card's rerun go through exactly as today, with a temporary ledger.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import sqlite3
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
import yaml

from qlab import config
from qlab.research import budget, cards, ledger, ls_runner, runner, stock_runner
from tests.synth import random_panel

ROOT = Path(__file__).resolve().parents[1]
PLAN = "research/drafts/loop-v2/PLAN.md"
NOW = datetime(2026, 12, 20, 18, 0, tzinfo=timezone.utc)        # the fixed clock of every test that needs one
# A read-only copy of the lab's ledger (the copy of 2026-12-16 checks the counts below), named by the environment
LEDGER_COPY = Path(os.environ.get("QLAB_LEDGER_COPY") or "/nonexistent/lab-copy.db")

# The 18 distinct families of the hypotheses table in the ledger copy of 2026-12-16 (75 rows).
LEDGER_FAMILIES = {
    "bond_index_flows", "calendar_behavioural", "carry", "dividend_demand", "event_risk_premium",
    "forecast_combination", "intraday_momentum", "intraday_periodicity", "lead_lag", "liquidity_provision",
    "month_payment_cycle", "night_day_clientele", "options_hedging", "overnight_risk_transfer",
    "post_announcement_drift", "rebalancing_flows", "trend_following", "volatility_risk_premium"}

# Rows of that copy's hypotheses table, created_at exactly as stored: every row of December 2026 and the last ones of
# November.
LEDGER_ROWS = [
    ("D06", "night_day_clientele", "2026-11-30T04:36:59+00:00"),
    ("D07", "liquidity_provision", "2026-11-30T04:39:39+00:00"),
    ("D08", "dividend_demand", "2026-11-30T04:40:59+00:00"),
    ("D09", "liquidity_provision", "2026-11-30T04:43:07+00:00"),
    ("R001", "liquidity_provision", "2026-12-01T08:04:52+00:00"),
    ("H037", "event_risk_premium", "2026-12-04T22:19:21+00:00"),
    ("O01", "volatility_risk_premium", "2026-12-05T05:55:15+00:00"),
    ("O02", "volatility_risk_premium", "2026-12-05T05:55:15+00:00"),
    ("H038", "trend_following", "2026-12-11T23:17:16+00:00"),
    ("H039", "carry", "2026-12-11T23:17:16+00:00"),
    ("H040", "volatility_risk_premium", "2026-12-11T23:17:16+00:00"),
    ("H041", "forecast_combination", "2026-12-11T23:17:16+00:00"),
    ("O03", "volatility_risk_premium", "2026-12-11T23:18:34+00:00"),
    ("H042", "forecast_combination", "2026-12-12T21:45:09+00:00"),
    ("H043", "forecast_combination", "2026-12-13T04:31:15+00:00"),
    ("H044", "calendar_behavioural", "2026-12-13T18:01:21+00:00"),
]
DECEMBER = {"forecast_combination": 3, "volatility_risk_premium": 4, "calendar_behavioural": 1, "carry": 1,
            "event_risk_premium": 1, "liquidity_provision": 1, "trend_following": 1}

POWER_FUND = {"checked_on": "2026-12-18", "sims": 200, "p_all": 0.62, "verdict": "judgeable",
              "source": "research/papers/made-up-note.md, entry 1", "edge_annual": 0.03}
POWER_STOCK = {"checked_on": "2026-12-18", "sims": 200, "p_all": 0.71, "verdict": "judgeable",
               "source": "research/papers/made-up-note.md, entry 2", "sharpe_annual": 1.4}
NEW_FAMILY = {"reason": "a made-up mechanism that no listed family describes", "checked_by": "the reviewer"}


# ====================================================================================================== helpers
def fund_meta(hyp_id: str = "H045", **over) -> dict:
    meta = {"id": hyp_id, "title": "a made-up fund card for loop v2's tests", "family": "carry", "status": "CARD",
            "novelty": "none", "engine": "daily", "strategy": "random_windows",
            "params": {"symbol": "SPY", "k": 4, "seed": 123}, "null": "shift", "t_hurdle": 3.0,
            "power": dict(POWER_FUND)}
    meta.update(over)
    return {k: v for k, v in meta.items() if v is not None}


def stock_card_meta(hyp_id: str = "H046", **over) -> dict:
    return fund_meta(hyp_id, **{"title": "a made-up stock card", "family": "event_risk_premium", "engine": "stocks",
                                "strategy": "made_up_stock_rule", "params": {}, "null": "stock_swap", "t_hurdle": 2.0,
                                "power": dict(POWER_STOCK), **over})


def ls_card_meta(hyp_id: str = "H047", **over) -> dict:
    return fund_meta(hyp_id, **{"title": "a made-up long-short stack", "family": "forecast_combination",
                                "engine": "stocks_ls", "strategy": "made_up_stack", "params": {}, "null": "custom",
                                "gates": "v2", "power": dict(POWER_STOCK), **over})


def write_card(folder: Path, meta: dict, header: str | None = None) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{meta['id']}-made-up.md"
    text = header if header is not None else yaml.safe_dump(meta, sort_keys=False)
    path.write_text(f"---\n{text}---\nA made-up card for tests (PAPER research only).\n")
    return path


def make_ledger(path: Path, hypotheses=(), trials=()) -> Path:
    """A ledger with the real schema (ledger.SCHEMA), written with sqlite3 directly (ledger.connect would also make
    the lab's folders). With no trials it still holds one earlier trial of a family no test uses: the budget refuses a
    ledger with none, as a worktree's or a fresh copy's (BUILD-SPEC.md, Answers 14; test_a_ledger_with_no_earlier_trial_
    is_not_the_labs)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.executescript(ledger.SCHEMA)
    for hyp_id, family, created in hypotheses:
        con.execute("INSERT INTO hypotheses VALUES(?,?,?,?,?,?,?)",
                    (hyp_id, "t", family, "CARD", "x", created, created))
    for hyp_id, family, kind in (trials or [("H899", "a_family_no_test_uses", "baseline")]):
        con.execute("INSERT INTO trials(hyp_id,family,kind,label,strategy,params,data_until,data_fingerprint,code_sha,"
                    "card_sha,started_at,metrics) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                    (hyp_id, family, kind, kind, "s", "{}", "2021-12-31", "-", "-", "-", "2026-12-01T00:00:00+00:00",
                     json.dumps({"sr_daily": 0.01})))
    con.commit()
    con.close()
    return path


def ro(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)


def snapshot(folder: Path) -> dict:
    """Every folder and file under `folder`, each file with the hash of its bytes."""
    return {str(p.relative_to(folder)): (hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else "folder")
            for p in sorted(folder.rglob("*"))}


def all_rows(path: Path) -> dict:
    con = sqlite3.connect(path)
    try:
        return {t: con.execute(f"SELECT * FROM {t} ORDER BY rowid").fetchall()          # noqa: S608 (fixed names)
                for t in ("hypotheses", "status_history", "trials", "verdicts", "lockbox_access")}
    finally:
        con.close()


class NoLedger:
    """A connection that fails the test if anything reads it."""

    def execute(self, *a, **k):
        raise AssertionError("the ledger was read")


class Reached(Exception):
    """Raised by a stand-in for the first step after the refusal: the run went on."""


# ====================================================================================================== the constants
def test_the_owners_numbers_are_unchanged():
    assert budget.POWER_MIN == 0.50 and budget.FAMILY_CARDS_PER_MONTH == 2 and budget.RULES_FROM == "2026-12-17"
    assert budget.GRANDFATHERED_IDS == frozenset(f"H{i:03d}" for i in range(1, 45))
    assert budget.FAMILIES_FILE == ROOT / "research" / "memory" / "families.yaml"


# ==================================================================================================== C1. families.yaml
def test_the_list_holds_the_18_families_of_the_ledger_one_plain_line_each():
    """The list is closed: adding a family is a deliberate change that updates this test."""
    fams = budget.families()
    assert set(fams) == LEDGER_FAMILIES and len(fams) == 18
    for fid, means in fams.items():
        assert means and "\n" not in means and len(means) <= 160, fid
    text = budget.FAMILIES_FILE.read_text()
    assert text.count("\n    means: ") == 18                    # each meaning on its own single line in the file
    raw = yaml.safe_load(text)["families"]
    assert [r["id"] for r in raw] == sorted(r["id"] for r in raw) and all(set(r) == {"id", "means"} for r in raw)


@pytest.mark.skipif(not LEDGER_COPY.exists(), reason="no ledger copy named by QLAB_LEDGER_COPY")
def test_the_list_is_every_family_of_the_ledger_copy():
    con = ro(LEDGER_COPY)
    try:
        found = {r[0] for r in con.execute("SELECT DISTINCT family FROM hypotheses")}
    finally:
        con.close()
    assert found == set(budget.families()) == LEDGER_FAMILIES


def test_every_card_names_a_listed_family():
    fams = budget.families()
    for card in cards.all_cards():           # a card added later may name a new family with its written reason
        new = card.id not in budget.GRANDFATHERED_IDS and cards.new_family(card)
        assert card.meta["family"] in fams or new, card.id


def test_families_reads_another_folder_or_a_file(tmp_path):
    folder = tmp_path / "lab" / "research" / "memory"
    folder.mkdir(parents=True)
    (folder / "families.yaml").write_text("families:\n  - id: a_b\n    means: >-\n      one\n      line\n")
    assert budget.families(tmp_path / "lab") == {"a_b": "one line"}
    assert budget.families(folder / "families.yaml") == {"a_b": "one line"}
    with pytest.raises(FileNotFoundError):
        budget.families(tmp_path / "elsewhere")


@pytest.mark.parametrize("text", ["", "families: []\n", "families: carry\n", "[a, b]\n", "families:\n  - carry\n",
                                  "families:\n  - id: carry\n", "families:\n  - id: carry\n    means: ''\n",
                                  "families:\n  - id: ' carry'\n    means: x\n", "families:\n  - id: 7\n    means: x\n",
                                  "families:\n  - {id: a, means: x}\n  - {id: a, means: y}\n", "families: [\n"],
                         ids=["empty", "no list", "text", "not a mapping", "a bare name", "no means", "empty means",
                              "spaces", "a number", "twice", "not yaml"])
def test_families_refuses_a_list_it_cannot_trust(tmp_path, text):
    path = tmp_path / "families.yaml"
    path.write_text(text)
    with pytest.raises(ValueError):
        budget.families(path)


# ====================================================================================================== C2. cards.parse
def test_h001_to_h044_load_exactly_as_before():
    """Each of the 44 card files of 2026-12-16 loads as a plain read of its header (cards added later are new cards)."""
    files = [p for p in sorted((ROOT / "research" / "hypotheses").glob("H*.md"))
             if p.name[:4] in budget.GRANDFATHERED_IDS]
    loaded = [c for c in cards.all_cards() if c.id in budget.GRANDFATHERED_IDS]
    assert [c.id for c in loaded] == sorted(budget.GRANDFATHERED_IDS) and len(files) == len(loaded) == 44
    for path, card in zip(files, loaded):
        _, header, body = path.read_text().split("---", 2)
        assert card.path == path and card.meta == yaml.safe_load(header) and card.body == body.strip(), path.name
        # none of them carries the new blocks: the exemption by id is what lets each one load
        assert "power" not in card.meta and "new_family" not in card.meta and cards.new_family(card) is None
        with pytest.raises(ValueError):
            budget.check_power_block(card.meta)


def test_a_grandfathered_id_is_read_without_the_new_checks(tmp_path):
    meta = fund_meta("H044", family="a_family_nowhere_on_the_list", power=None)
    assert cards.parse(write_card(tmp_path, meta)).meta == meta


def test_a_new_card_needs_a_listed_family(tmp_path):
    path = write_card(tmp_path, fund_meta(family="made_up_family"))
    with pytest.raises(ValueError, match=r"^H045-made-up\.md: family 'made_up_family' is not in "
                                         r"research/memory/families\.yaml") as err:
        cards.parse(path)
    assert PLAN in str(err.value) and "new_family" in str(err.value)


def test_a_new_card_needs_a_power_block(tmp_path):
    with pytest.raises(ValueError, match=r"^H045-made-up\.md: power is missing") as err:
        cards.parse(write_card(tmp_path, fund_meta(power=None)))
    assert PLAN in str(err.value) and "qlab power" in str(err.value)


@pytest.mark.parametrize("meta", [fund_meta(), stock_card_meta(), ls_card_meta(),
                                  fund_meta(family="made_up_family", new_family=dict(NEW_FAMILY))],
                         ids=["fund", "stock", "long-short", "new family"])
def test_a_complete_new_card_loads(tmp_path, meta):
    card = cards.parse(write_card(tmp_path, meta))
    assert card.meta == meta and card.id == meta["id"]
    assert cards.new_family(card) == (NEW_FAMILY["reason"] if "new_family" in meta else None)


def test_new_family_gives_the_reason_on_one_line():
    card = cards.Card(Path("x.md"), {"new_family": {"reason": " two\n  lines ", "checked_by": "r"}}, "")
    assert cards.new_family(card) == "two lines" and cards.new_family(card.meta) == "two lines"
    for block in (None, "text", {"checked_by": "r"}, {"reason": "  "}):
        assert cards.new_family({"new_family": block}) is None


def test_an_unquoted_date_in_the_header_is_a_date(tmp_path):
    header = yaml.safe_dump({k: v for k, v in fund_meta().items() if k != "power"}, sort_keys=False)
    header += ("power:\n  checked_on: 2026-12-18\n  sims: 200\n  p_all: 0.62\n  verdict: judgeable\n"
               "  source: a note\n  edge_annual: 0.03\n")
    card = cards.parse(write_card(tmp_path, fund_meta(), header=header))
    assert card.meta["power"]["checked_on"] == date(2026, 12, 18)


@pytest.mark.parametrize("change,message", [
    ({"neighbors": [{"label": str(i), "params": {"k": i}} for i in range(5)]}, "at most four"),
    ({"null": "shfit"}, "unknown coin-flip twin"),
    ({"gates": "V2"}, "is not a gate set"),
    ({"t_hurdle": None}, "missing fields"),
], ids=["five neighbours", "twin", "gate set", "a required field"])
def test_a_new_card_still_meets_every_older_rule(tmp_path, change, message):
    with pytest.raises(ValueError, match=message):
        cards.parse(write_card(tmp_path, fund_meta(**change)))


def test_two_files_with_one_id_are_refused(tmp_path, monkeypatch):
    real = ROOT / "research" / "hypotheses" / "H044-halloween-five-equity-funds.md"
    (tmp_path / real.name).write_text(real.read_text())
    write_card(tmp_path, fund_meta("H044", family="made_up_family", power=None))   # a new card under a frozen id
    monkeypatch.setattr(cards, "CARD_DIR", tmp_path)
    with pytest.raises(ValueError, match="the id H044 is already H044-halloween-five-equity-funds.md's"):
        cards.all_cards()
    with pytest.raises(ValueError):
        cards.find("H044")


# ====================================================================================================== check_family
def test_a_listed_family_passes_and_nothing_else_does_without_new_family():
    for fid in LEDGER_FAMILIES:
        budget.check_family({"family": fid})
    for bad in (None, "", "  ", 7, ["carry"], "made_up_family"):
        with pytest.raises(ValueError, match="family") as err:
            budget.check_family({"family": bad})
        assert PLAN in str(err.value)


@pytest.mark.parametrize("block,field", [
    ("a reason", "new_family must hold"), ({"checked_by": "r"}, "new_family.reason"),
    ({"reason": "", "checked_by": "r"}, "new_family.reason"), ({"reason": "why"}, "new_family.checked_by"),
    ({"reason": "why", "checked_by": "  "}, "new_family.checked_by"),
    ({"reason": 3, "checked_by": "r"}, "new_family.reason"),
], ids=["text", "no reason", "empty reason", "no checker", "blank checker", "a number"])
def test_new_family_needs_a_reason_and_a_checker(block, field):
    with pytest.raises(ValueError, match=field) as err:
        budget.check_family({"family": "made_up_family", "new_family": block})
    assert PLAN in str(err.value)
    budget.check_family({"family": "made_up_family", "new_family": dict(NEW_FAMILY)})


@pytest.mark.parametrize("family", ["Carry", "carry ", "liquidity-provision", "Liquidity Provision", "TREND_FOLLOWING"])
def test_a_listed_family_written_differently_is_not_new(family):
    """A relabel must not restart G9's count, so a listed name written another way is refused, new_family or not."""
    for meta in ({"family": family}, {"family": family, "new_family": dict(NEW_FAMILY)}):
        with pytest.raises(ValueError, match="written differently"):
            budget.check_family(meta)


def test_new_family_on_a_listed_family_is_refused():
    with pytest.raises(ValueError, match="new_family is only for a family that is not on the list"):
        budget.check_family({"family": "carry", "new_family": dict(NEW_FAMILY)})


@pytest.mark.parametrize("text", [None, "families: [\n", "families: []\n"], ids=["missing", "not yaml", "empty"])
def test_a_list_that_cannot_be_read_refuses_every_new_family(tmp_path, monkeypatch, text):
    path = tmp_path / "families.yaml"
    if text is not None:
        path.write_text(text)
    monkeypatch.setattr(budget, "FAMILIES_FILE", path)
    for meta in ({"family": "carry"}, {"family": "made_up_family", "new_family": dict(NEW_FAMILY)}):
        with pytest.raises(ValueError, match="the list of families cannot be read"):
            budget.check_family(meta)


# ==================================================================================================== check_power_block
@pytest.mark.parametrize("field", ["checked_on", "sims", "p_all", "verdict", "source", "edge_annual"])
def test_each_field_of_a_fund_cards_block_is_needed(field):
    meta = fund_meta()
    del meta["power"][field]
    with pytest.raises(ValueError, match=rf"^power\.{field} is missing") as err:
        budget.check_power_block(meta)
    assert PLAN in str(err.value)


@pytest.mark.parametrize("meta", [stock_card_meta(), ls_card_meta(),
                                  fund_meta(null="stock_swap", power=dict(POWER_STOCK))],
                         ids=["stocks", "stocks_ls", "a stock_swap twin"])
def test_a_stock_card_gives_its_published_sharpe_ratio(meta):
    budget.check_power_block(meta)
    meta["power"]["edge_annual"] = 0.02
    del meta["power"]["sharpe_annual"]
    with pytest.raises(ValueError, match=r"power\.sharpe_annual is missing: it must be a number on a stock card"):
        budget.check_power_block(meta)


def test_a_fund_card_gives_its_edge_not_a_sharpe_ratio():
    meta = fund_meta()
    meta["power"]["sharpe_annual"] = 0.8
    budget.check_power_block(meta)
    del meta["power"]["edge_annual"]
    with pytest.raises(ValueError, match=r"power\.edge_annual is missing: it must be a number above 0 and at most 1 "
                                         r"on a fund card"):
        budget.check_power_block(meta)


BAD_VALUES = [("checked_on", v) for v in ("2026-13-01", "2026-12-18T10:00", "20261218", "18 December 2026", "",
                                          20261218, None)] + \
             [("sims", v) for v in (0, -5, 1, 199, 200.0, True, "200", None)] + \
             [("p_all", v) for v in (-0.01, 1.01, math.nan, math.inf, True, "0.6", None)] + \
             [("verdict", v) for v in ("Judgeable", "judgeable ", "yes", True, None)] + \
             [("source", v) for v in ("", "   ", 3, None)] + \
             [("edge_annual", v) for v in (math.nan, -math.inf, "3%", True, None, 0, -0.01, 1.01, 2.0)]


@pytest.mark.parametrize("field,value", BAD_VALUES, ids=[f"{f}={v!r}" for f, v in BAD_VALUES])
def test_each_bad_value_is_refused_and_named(field, value):
    meta = fund_meta()
    meta["power"][field] = value
    with pytest.raises(ValueError, match=rf"^power\.{field} must be") as err:
        budget.check_power_block(meta)
    assert PLAN in str(err.value)


@pytest.mark.parametrize("block", ["judgeable", ["judgeable"], 0.6], ids=["text", "a list", "a number"])
def test_a_power_block_that_is_not_a_mapping_is_refused(block):
    with pytest.raises(ValueError, match="^power must hold"):
        budget.check_power_block(fund_meta(power=block))


@pytest.mark.parametrize("field,value", [("checked_on", date(2026, 12, 18)), ("p_all", 0), ("p_all", 1),
                                         ("verdict", "not_judgeable"), ("edge_annual", 0.0001), ("edge_annual", 1.0),
                                         ("sims", 200), ("sims", 5000)])
def test_the_edges_of_each_field_are_in_form(field, value):
    meta = fund_meta()
    meta["power"][field] = value
    budget.check_power_block(meta)                   # form only: whether it may run is refusal()'s question


# ===================================================================================================== cards_this_month
@pytest.fixture()
def copy_rows(tmp_path):
    return ro(make_ledger(tmp_path / "rows.db", LEDGER_ROWS))


def test_december_2026_as_the_ledger_stores_it(copy_rows):
    for fam in LEDGER_FAMILIES:
        assert budget.cards_this_month(copy_rows, fam, now=NOW) == DECEMBER.get(fam, 0), fam
    nov = datetime(2026, 11, 30, 23, 59, 59, tzinfo=timezone.utc)
    assert budget.cards_this_month(copy_rows, "liquidity_provision", now=nov) == 2          # D07, D09
    assert budget.cards_this_month(copy_rows, "forecast_combination", now=nov) == 0
    a_year_on = datetime(2027, 12, 5, tzinfo=timezone.utc)
    assert budget.cards_this_month(copy_rows, "forecast_combination", now=a_year_on) == 0


@pytest.mark.skipif(not LEDGER_COPY.exists(), reason="no ledger copy named by QLAB_LEDGER_COPY")
def test_the_ledger_copy_read_only():
    before = LEDGER_COPY.read_bytes()
    con = ro(LEDGER_COPY)
    try:
        for fam in LEDGER_FAMILIES:
            direct = con.execute("SELECT COUNT(*) FROM hypotheses WHERE family=? AND created_at LIKE '2026-12-%'",
                                 (fam,)).fetchone()[0]
            assert budget.cards_this_month(con, fam, now=NOW) == direct == DECEMBER.get(fam, 0), fam
    finally:
        con.close()
    assert LEDGER_COPY.read_bytes() == before


def test_the_month_and_the_year_turn_in_utc(tmp_path):
    con = ro(make_ledger(tmp_path / "l.db", [("H101", "carry", "2026-12-31T23:59:59+00:00"),
                                             ("H102", "carry", "2027-01-01T00:00:00+00:00"),
                                             ("H103", "carry", "2026-12-01T01:00:00+02:00")]))   # 2026-11-30 23:00 UTC
    count = lambda now: budget.cards_this_month(con, "carry", now=now)  # noqa: E731
    assert count(datetime(2026, 12, 31, 23, 59, 59, tzinfo=timezone.utc)) == 1
    assert count(datetime(2027, 1, 1, tzinfo=timezone.utc)) == 1
    assert count(datetime(2026, 11, 15, tzinfo=timezone.utc)) == 1                    # H103, by its UTC time
    # New Year's Eve at 6 pm in California is already 2027 in UTC, the ledger's clock
    assert count(datetime(2026, 12, 31, 18, 0, tzinfo=ZoneInfo("America/Los_Angeles"))) == 1
    assert count(datetime(2026, 12, 31, 18, 0)) == 1                                  # no zone: read as UTC
    assert count(date(2027, 1, 31)) == 1 and count("2026-12-20T09:00:00+00:00") == 1 and count("2027-01-02") == 1


def test_the_cards_own_row_and_other_families_are_left_out(copy_rows):
    assert budget.cards_this_month(copy_rows, "forecast_combination", now=NOW, exclude="H043") == 2
    assert budget.cards_this_month(copy_rows, "forecast_combination", now=NOW, exclude=["H042", "H043"]) == 1
    assert budget.cards_this_month(copy_rows, "volatility_risk_premium", now=NOW, exclude=("H099",)) == 4
    assert budget.cards_this_month(copy_rows, "made_up_family", now=NOW) == 0


@pytest.mark.parametrize("created", [None, "", "yesterday", "2026-13-40T00:00:00+00:00"])
def test_a_time_that_cannot_be_read_counts(tmp_path, created):
    con = ro(make_ledger(tmp_path / "l.db", [("H101", "carry", created)]))
    assert budget.cards_this_month(con, "carry", now=NOW) == 1


def test_the_default_clock_is_utc(tmp_path, monkeypatch):
    clock = budget._now()
    assert clock.utcoffset() == timedelta(0) and abs(clock - datetime.now(timezone.utc)) < timedelta(seconds=5)
    con = ro(make_ledger(tmp_path / "l.db", [("H101", "carry", "2027-01-01T00:30:00+00:00")]))
    monkeypatch.setattr(budget, "_now", lambda: datetime(2027, 1, 1, 0, 45, tzinfo=timezone.utc))
    assert budget.cards_this_month(con, "carry") == 1                  # no `now`: the clock, in UTC
    monkeypatch.setattr(budget, "_now", lambda: datetime(2026, 12, 31, 23, 59, tzinfo=timezone.utc))
    assert budget.cards_this_month(con, "carry") == 0


# ====================================================================================================== C3. refusal
def card(meta: dict) -> cards.Card:
    return cards.Card(Path(f"{meta['id']}.md"), meta, "body")


def this_month(n: int, family: str = "carry", start: int = 101) -> list:
    return [(f"H{start + i}", family, f"2026-12-{1 + i:02d}T12:00:00+00:00") for i in range(n)]


@pytest.mark.parametrize("hyp_id", sorted(budget.GRANDFATHERED_IDS))
def test_h001_to_h044_are_never_refused_and_the_ledger_is_not_read(hyp_id):
    meta = fund_meta(hyp_id, family="made_up_family", power={"verdict": "not_judgeable"})
    assert budget.refusal(card(meta), NoLedger(), now=NOW) is None
    assert budget.refusal(card(meta), None, now=NOW, rerun=True) is None


def test_a_power_check_that_cannot_judge_the_card_is_refused(tmp_path):
    con = ro(make_ledger(tmp_path / "l.db"))
    for power in ({**POWER_FUND, "verdict": "not_judgeable"}, {**POWER_FUND, "p_all": 0.49},
                  {**POWER_FUND, "p_all": budget.POWER_MIN - 1e-9},
                  {**POWER_FUND, "verdict": "not_judgeable", "p_all": 0.9}):
        reason = budget.refusal(card(fund_meta(power=power)), con, now=NOW)
        assert reason.startswith("H045: not run, and nothing recorded (loop v2): its power check says"), power
        assert f"verdict {power['verdict']}" in reason and "qlab power CARD --refuse" in reason
        assert f"{PLAN} item 2" in reason
    assert budget.refusal(card(fund_meta(power={**POWER_FUND, "p_all": budget.POWER_MIN})), con, now=NOW) is None
    assert budget.refusal(card(stock_card_meta(power={**POWER_STOCK, "verdict": "not_judgeable"})), con, now=NOW)


def test_the_third_new_card_of_a_family_in_a_month_is_refused(tmp_path):
    for n in (0, 1):
        con = ro(make_ledger(tmp_path / f"room{n}.db", this_month(n)))
        assert budget.refusal(card(fund_meta()), con, now=NOW) is None
    con = ro(make_ledger(tmp_path / "full.db", this_month(2)))
    reason = budget.refusal(card(fund_meta()), con, now=NOW)
    assert reason == (
        "H045: not run, and nothing recorded (loop v2): the family carry already has 2 other new cards first recorded "
        "in 2026-12 (UTC, the ledger's created_at): H101 (2026-12-01T12:00:00+00:00), "
        "H102 (2026-12-02T12:00:00+00:00). At most 2 new cards a family a calendar month, so that G9's bar for the "
        f"family stays reachable; the next month starts 2027-01-01 UTC. See {PLAN} item 3")
    assert budget.refusal(card(fund_meta(family="trend_following")), con, now=NOW) is None      # another family
    assert budget.refusal(card(fund_meta()), con, now=datetime(2027, 1, 2, tzinfo=timezone.utc)) is None   # next month


def test_the_cards_own_registration_is_not_counted(tmp_path):
    """`qlab research run` registers every card (cli._register) before it runs one: the card's own row is left out."""
    rows = this_month(1) + [("H045", "carry", "2026-12-20T17:59:00+00:00")]
    assert budget.refusal(card(fund_meta()), ro(make_ledger(tmp_path / "l.db", rows)), now=NOW) is None


def test_the_ledger_copys_december_would_refuse_a_new_forecast_combination_card(copy_rows):
    meta = fund_meta(family="forecast_combination")
    assert "already has 3 other new cards" in budget.refusal(card(meta), copy_rows, now=NOW)
    assert budget.refusal(card(fund_meta(family="calendar_behavioural")), copy_rows, now=NOW) is None


@pytest.mark.parametrize("kind", ["baseline", "rerun"])
def test_a_rerun_of_a_card_already_run_is_never_refused(tmp_path, kind):
    con = ro(make_ledger(tmp_path / "l.db", this_month(3), trials=[("H045", "carry", kind)]))
    meta = fund_meta(power={**POWER_FUND, "verdict": "not_judgeable", "p_all": 0.1})
    for rerun in (True, False):          # without rerun the runner itself refuses: "already has a baseline run"
        assert budget.refusal(card(meta), con, now=NOW, rerun=rerun) is None


def test_the_rerun_flag_alone_does_not_skip_the_rules(tmp_path):
    """A card that was registered, and even smoke-tested, but never had its baseline run is on its first run."""
    con = ro(make_ledger(tmp_path / "l.db", [("H045", "carry", "2026-12-02T00:00:00+00:00")] + this_month(2),
                         trials=[("H045", "carry", "smoke"), ("H045", "carry", "lockbox")]))
    assert "already has 2 other new cards" in budget.refusal(card(fund_meta()), con, now=NOW, rerun=True)
    meta = fund_meta(power={**POWER_FUND, "verdict": "not_judgeable"})
    assert "its power check says" in budget.refusal(card(meta), con, now=NOW, rerun=True)


def test_a_ledger_that_is_missing_or_unreadable_is_refused(tmp_path):
    reason = budget.refusal(card(fund_meta()), None, now=NOW)
    assert reason.endswith("the ledger does not exist, so the family's new cards this month cannot be counted; run "
                           "from the lab's own folder, whose var/lab.db holds every card so far")
    bad = {**POWER_FUND, "verdict": "not_judgeable"}       # with no ledger the power check is still reported first
    assert "its power check says" in budget.refusal(card(fund_meta(power=bad)), None, now=NOW)
    empty = tmp_path / "empty.db"
    sqlite3.connect(empty).close()                         # a database with no tables
    assert "the ledger cannot be read" in budget.refusal(card(fund_meta()), ro(empty), now=NOW)
    junk = tmp_path / "junk.db"
    junk.write_text("not a database")
    assert "the ledger cannot be read" in budget.refusal(card(fund_meta()), ro(junk), now=NOW)


@pytest.mark.parametrize("meta,words", [(fund_meta(power=None), "power is missing"),
                                        (fund_meta(family="made_up_family"), "is not in research/memory"),
                                        (fund_meta(power={**POWER_FUND, "p_all": "high"}), "power.p_all must be")],
                         ids=["no power block", "unlisted family", "a bad field"])
def test_a_card_made_without_its_blocks_is_refused(tmp_path, meta, words):
    reason = budget.refusal(card(meta), ro(make_ledger(tmp_path / "l.db")), now=NOW)
    assert reason.startswith("H045: not run, and nothing recorded (loop v2): ") and words in reason


def test_refusal_never_writes(tmp_path):
    path = make_ledger(tmp_path / "l.db", this_month(2))
    before = path.read_bytes()
    con = ro(path)
    for meta in (fund_meta(), fund_meta(family="trend_following"), fund_meta(power=None)):
        budget.refusal(card(meta), con, now=NOW)
    con.close()
    assert path.read_bytes() == before


# ====================================================================================================== C3. the runner
@pytest.fixture()
def lab(tmp_path, monkeypatch):
    """A temporary lab: card folder, ledger path, report folder; every card committed; the clock fixed at NOW. The
    first step after the refusal on each path is a stand-in that records the call and stops the run: the fund path's
    ledger.connect, and the stock and long-short runners."""
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.setattr(config, "RESEARCH", tmp_path / "research")
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "var" / "lab.db")
    for name in ("VAR", "LOGS", "REPORTS"):
        monkeypatch.setattr(config, name, tmp_path / name.lower())
    monkeypatch.setattr(cards, "CARD_DIR", tmp_path / "research" / "hypotheses")
    monkeypatch.setattr(cards, "is_committed", lambda path: True)
    monkeypatch.setattr(budget, "_now", lambda: NOW)
    reached = []

    def stand_in(where):
        def stop(*a, **k):
            reached.append((where, a, k))
            raise Reached(where)
        return stop

    monkeypatch.setattr(ledger, "connect", stand_in("ledger.connect"))
    monkeypatch.setattr(stock_runner, "run_prelock", stand_in("stock runner"))
    monkeypatch.setattr(ls_runner, "run_prelock", stand_in("long-short runner"))

    class Lab:
        tmp = tmp_path
        db = tmp_path / "var" / "lab.db"
        cards_dir = tmp_path / "research" / "hypotheses"

        @staticmethod
        def card(meta):
            return write_card(tmp_path / "research" / "hypotheses", meta)

    Lab.reached = reached
    return Lab


KINDS = {"fund": (fund_meta, "ledger.connect"), "stock": (stock_card_meta, "stock runner"),
         "long-short": (ls_card_meta, "long-short runner")}


@pytest.mark.parametrize("kind", list(KINDS))
@pytest.mark.parametrize("why", ["family full", "not judgeable", "below the minimum"])
def test_a_refused_run_writes_nothing_at_all(lab, kind, why):
    make_meta, _ = KINDS[kind]
    meta = make_meta()
    family = meta["family"]
    power = {"family full": meta["power"], "not judgeable": {**meta["power"], "verdict": "not_judgeable"},
             "below the minimum": {**meta["power"], "p_all": 0.3}}[why]
    lab.card(make_meta(power=power))
    make_ledger(lab.db, this_month(2, family) + [(meta["id"], family, "2026-12-20T17:00:00+00:00")],
                trials=[("H101", family, "baseline")])
    before, rows = snapshot(lab.tmp), all_rows(lab.db)
    with pytest.raises(runner.PipelineError, match=rf"^{meta['id']}: not run, and nothing recorded \(loop v2\)") as err:
        runner.run_prelock(meta["id"])
    assert ("already has 2 other new cards" in str(err.value)) == (why == "family full")
    assert lab.reached == []                               # never reached the ledger's write connection or a runner
    assert snapshot(lab.tmp) == before and all_rows(lab.db) == rows      # not a byte changed, no file or folder added


@pytest.mark.parametrize("kind", list(KINDS))
def test_no_ledger_means_no_run_and_no_ledger_is_made(lab, kind):
    make_meta, _ = KINDS[kind]
    meta = make_meta()
    lab.card(meta)
    before = snapshot(lab.tmp)
    with pytest.raises(runner.PipelineError, match=r"the ledger does not exist") as err:
        runner.run_prelock(meta["id"])
    assert str(lab.db) in str(err.value)
    assert not lab.db.exists() and not lab.db.parent.exists() and snapshot(lab.tmp) == before and lab.reached == []


@pytest.mark.parametrize("kind", list(KINDS))
def test_a_judgeable_card_with_room_goes_on(lab, kind):
    make_meta, where = KINDS[kind]
    meta = make_meta()
    lab.card(meta)
    make_ledger(lab.db, this_month(1, meta["family"]))
    with pytest.raises(Reached, match=where):
        runner.run_prelock(meta["id"])
    assert [r[0] for r in lab.reached] == [where]


@pytest.mark.parametrize("kind", list(KINDS))
def test_a_new_cards_rerun_goes_through_whatever_its_family_and_power(lab, kind):
    make_meta, where = KINDS[kind]
    meta = make_meta(power={**make_meta()["power"], "verdict": "not_judgeable", "p_all": 0.05})
    lab.card(meta)
    make_ledger(lab.db, this_month(4, meta["family"]), trials=[(meta["id"], meta["family"], "baseline")])
    with pytest.raises(Reached, match=where):
        runner.run_prelock(meta["id"], rerun=True)
    if kind != "fund":
        assert lab.reached[0][1:] == ((meta["id"],), {"rerun": True})


def test_h044_goes_through_exactly_as_today_with_a_temporary_ledger(lab, monkeypatch):
    """H044's own card (no power block; its family full this month in a temporary ledger) reaches the ledger's write
    connection exactly as before: check_budget returns before opening or reading anything."""
    real = ROOT / "research" / "hypotheses" / "H044-halloween-five-equity-funds.md"
    lab.cards_dir.mkdir(parents=True)
    (lab.cards_dir / real.name).write_text(real.read_text())
    reports = lab.tmp / "research" / "reports"
    reports.mkdir(parents=True)
    for name in (*runner.V2_NOISE_REPORTS, runner.H044_NOISE_REPORT):     # its two waits, as they stand in the lab
        (reports / f"{name}.json").write_text((ROOT / "research" / "reports" / f"{name}.json").read_text())
    make_ledger(lab.db, this_month(3, "calendar_behavioural") + [("H044", "calendar_behavioural",
                                                                   "2026-12-13T18:01:21+00:00")])
    monkeypatch.setattr(runner, "sqlite3", None)                         # opening the ledger here would fail
    monkeypatch.setattr(budget, "refusal", lambda *a, **k: pytest.fail("H044 was checked"))
    before = snapshot(lab.tmp)
    for rerun in (False, True):
        with pytest.raises(Reached, match="ledger.connect"):
            runner.run_prelock("H044", rerun=rerun)
    assert len(lab.reached) == 2 and snapshot(lab.tmp) == before
    card44 = cards.find("H044")
    assert "power" not in card44.meta and card44.meta["family"] == "calendar_behavioural"


@pytest.mark.parametrize("hyp_id,engine", [("H037", "stocks"), ("H043", "stocks_ls")])
def test_grandfathered_stock_cards_are_handed_on_without_a_look_at_the_ledger(lab, monkeypatch, hyp_id, engine):
    real = next((ROOT / "research" / "hypotheses").glob(f"{hyp_id}-*.md"))
    lab.cards_dir.mkdir(parents=True)
    (lab.cards_dir / real.name).write_text(real.read_text())
    assert cards.find(hyp_id).meta["engine"] == engine
    monkeypatch.setattr(runner, "sqlite3", None)                         # no ledger here at all, and none is opened
    with pytest.raises(Reached):
        runner.run_prelock(hyp_id)
    assert not lab.db.exists() and len(lab.reached) == 1


def test_the_other_refusals_of_a_fund_card_still_come_first(lab):
    """The fund path's own checks (runnable, committed) keep their place and their words; the budget is checked last,
    right before the ledger is opened for writing."""
    lab.card(fund_meta(status="AWAITING_DATA", power={**POWER_FUND, "verdict": "not_judgeable"}))
    make_ledger(lab.db, this_month(2))
    with pytest.raises(runner.PipelineError, match="H045 is AWAITING_DATA: not runnable"):
        runner.run_prelock("H045")
    assert lab.reached == []


def test_a_valid_new_card_runs_end_to_end_and_a_rerun_after_the_family_fills(tmp_path, monkeypatch):
    """The whole fund pipeline on made-up prices: a judgeable new card with room in its family runs once and is
    recorded; a second run needs rerun; once two more cards of its family are in the ledger, its rerun still goes
    through, while a third new card of the family is refused with nothing written."""
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.setattr(config, "RESEARCH", tmp_path / "research")
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "var" / "lab.db")
    for name in ("VAR", "LOGS", "REPORTS"):
        monkeypatch.setattr(config, name, tmp_path / name.lower())
    monkeypatch.setattr(cards, "CARD_DIR", tmp_path / "research" / "hypotheses")
    monkeypatch.setattr(cards, "is_committed", lambda path: True)
    monkeypatch.setattr(cards, "code_sha", lambda: "abc1234")
    monkeypatch.setattr(runner, "build_panel", lambda symbols, *a, **k: random_panel(
        "2010-01-04", "2021-12-31", symbols=tuple(sorted(symbols)), seed=7))
    monkeypatch.setattr(runner.store, "dataset_fingerprint", lambda names: "synthetic")
    monkeypatch.setattr(runner, "N_TWINS_SHIFT", 100)
    monkeypatch.setattr(budget, "_now", lambda: NOW)
    monkeypatch.setattr(ledger, "now", lambda: "2026-12-20T18:00:00+00:00")    # the ledger's clock, fixed
    folder = tmp_path / "research" / "hypotheses"
    write_card(folder, fund_meta())
    make_ledger(config.DB_PATH, trials=[("H001", "overnight_risk_transfer", "baseline")])    # the lab's kind
    rep = runner.run_prelock("H045")
    assert rep["id"] == "H045" and (tmp_path / "research" / "reports" / "H045" / "prelock.json").exists()
    con = ro(config.DB_PATH)
    assert con.execute("SELECT family FROM hypotheses WHERE id='H045'").fetchone()[0] == "carry"
    assert con.execute("SELECT kind FROM trials WHERE hyp_id='H045'").fetchall() == [("baseline",)]
    con.close()
    with pytest.raises(runner.PipelineError, match="already has a baseline run"):
        runner.run_prelock("H045")
    for hyp_id in ("H046", "H047"):                     # two more cards of the family, registered this month
        write_card(folder, fund_meta(hyp_id))
        con = sqlite3.connect(config.DB_PATH)
        con.execute("INSERT INTO hypotheses VALUES(?,?,?,?,?,?,?)",
                    (hyp_id, "t", "carry", "CARD", "x", "2026-12-20T18:00:00+00:00", "2026-12-20T18:00:00+00:00"))
        con.commit()
        con.close()
    assert runner.run_prelock("H045", rerun=True)["id"] == "H045"
    before, rows = snapshot(tmp_path), all_rows(config.DB_PATH)
    with pytest.raises(runner.PipelineError, match=r"the family carry already has 2 other new cards first recorded in "
                                                   r"2026-12 \(UTC, the ledger's created_at\): H045 .*, H047 "):
        runner.run_prelock("H046")
    assert snapshot(tmp_path) == before and all_rows(config.DB_PATH) == rows


def test_a_stock_cards_block_may_say_nothing_was_simulated():
    """A stock card's answer is worked out from its Sharpe ratio, not simulated: its block may say sims 0, and needs no
    edge (BUILD-SPEC.md, Answers 14)."""
    meta = stock_card_meta(power={**POWER_STOCK, "sims": 0})
    budget.check_power_block(meta)
    with pytest.raises(ValueError, match=r"power\.sims must be a whole number"):
        budget.check_power_block(stock_card_meta(power={**POWER_STOCK, "sims": -1}))


def test_a_ledger_with_no_earlier_trial_is_not_the_labs(tmp_path):
    """Review finding 1: a ledger that holds no earlier trial (only lockbox looks, or none) is a worktree's or a fresh
    copy's, as `qlab research status` would make one there. A new card is refused on it, before anything is written."""
    path = tmp_path / "var" / "lab.db"
    path.parent.mkdir(parents=True)
    con = sqlite3.connect(path)
    con.executescript(ledger.SCHEMA)
    con.execute("INSERT INTO trials(hyp_id,family,kind,label,strategy,params,data_until,data_fingerprint,code_sha,"
                "card_sha,started_at,metrics) VALUES('H004','rebalancing_flows','lockbox','lockbox','s','{}',"
                "'2021-12-31','-','-','-','2026-12-01T00:00:00+00:00','{}')")
    con.commit()
    con.close()
    before = path.read_bytes()
    c = ro(path)
    why = budget.refusal(card(fund_meta()), c, now=NOW)
    c.close()
    assert why.startswith("H045: not run, and nothing recorded (loop v2): the ledger holds no earlier trial")
    assert path.read_bytes() == before
