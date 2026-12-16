"""Loop v2, part C (the family budget and the card checks): blind tests written from
research/drafts/loop-v2/BUILD-SPEC.md alone, plus the existing code (cards.py, runner.py, ledger.py, the existing tests'
fakes). No builder's code was read.

PAPER research only. Every card here is made up and lives in a temporary folder, except the real H001, H043 and H044
card files, which are only read. Every ledger is a temporary SQLite file in tmp_path: never var/, never the live folder.
No run here reads a price: a run that gets past the refusal stops at a sentinel (_WorkStarted) when it asks for its
panel, and the stock runners are replaced by a sentinel (_Dispatched).

Numbers are pinned only where the spec states them (POWER_MIN 0.50, two cards per family a month, H001 to H044, 18
families); everything else is built from budget's own constants.

Readings of the spec (the stricter one where it was open; for the lead to settle under "Answers"):
- C2: a fund card's power block needs `edge_annual` and a stock or long-short card's (`engine: stocks` or
  `stocks_ls`) needs `sharpe_annual`; the other key alone does not do.
- C2: "The error text ... points to research/drafts/loop-v2/PLAN.md" is checked on every cards.parse refusal of the
  new rules, the family's included; check_family and check_power_block need only name the field.
- C2: `source` must be a non-empty string; a `new_family` reason or checker made only of spaces is empty;
  `verdict` is exactly `judgeable` or `not_judgeable`; `p_all` may be any number from 0 to 1 inclusive.
- C2: a grandfathered card is parsed exactly as before, even with a broken `power:` block or an unlisted family;
  cards.new_family(card) is None for a card without `new_family`.
- C3: the refusal also covers new stock and long-short cards, so it must come before run_prelock hands them to
  stock_runner or ls_runner (otherwise their runners write first).
- C3: "before the runner's write connection opens" is checked as: ledger.connect is never called and the ledger file's
  bytes do not change.
- C3: rerun=True exempts only a card already in the ledger (a hypotheses row and a baseline trial); rerun=True on a
  card the ledger has never seen is a first run and is still checked.
- C3: a grandfathered card runs as today even when no ledger file exists yet (today the runner creates it).
- C4: cards_this_month counts every hypothesis of the family whose created_at is in now's calendar month in UTC
  (grandfathered ones included); `now` is a datetime and is converted to UTC; `exclude` is one hypothesis id.
- C4: families(root) reads <root>/research/memory/families.yaml (root is the lab's root, as in memory.py).
- C2 and C3: the rules bind every card outside H001 to H044 whatever today's date; the spec never mentions
  budget.RULES_FROM, so nothing here waits for it.
- C3: the PipelineError of a refused run contains the very text budget.refusal returns for that card.
"""
from __future__ import annotations

import hashlib
import sqlite3
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest
import yaml

from qlab import cli, config
from qlab.data import store
from qlab.research import budget, cards, ledger, ls_runner, memory, runner, stock_runner

ROOT = Path(__file__).resolve().parents[1]
REAL_CARDS = ROOT / "research" / "hypotheses"
PLAN = "research/drafts/loop-v2/PLAN.md"

# Every distinct `family` in the hypotheses table of the ledger copy of 2026-12-16 (spec C1: "the lab's 18 families"),
# read once, read-only, from that copy.
LEDGER_FAMILIES = (
    "bond_index_flows", "calendar_behavioural", "carry", "dividend_demand", "event_risk_premium",
    "forecast_combination", "intraday_momentum", "intraday_periodicity", "lead_lag", "liquidity_provision",
    "month_payment_cycle", "night_day_clientele", "options_hedging", "overnight_risk_transfer",
    "post_announcement_drift", "rebalancing_flows", "trend_following", "volatility_risk_premium",
)
POWER_FIELDS = ("checked_on", "sims", "p_all", "verdict", "source")
FAMILY = "liquidity_provision"          # named by the spec (A2), so it is on the list
OTHER_FAMILY = "carry"
UNLISTED = "zz_blind_not_a_family"
DROP = object()                         # marks a key to leave out


# ------------------------------------------------------------------ made-up cards
def _power(**over) -> dict:
    p = {"checked_on": date(2026, 12, 15), "sims": 200, "p_all": 0.62, "verdict": "judgeable", "edge_annual": 0.03,
         "source": "research/papers/blind-note.md (a made-up literature note for the blind tests)"}
    p.update(over)
    return {k: v for k, v in p.items() if v is not DROP}


def _meta(hyp_id: str = "H990", **over) -> dict:
    """A complete new fund card (null: shift, no engine field)."""
    m = {"id": hyp_id, "title": f"{hyp_id}: a made-up card for the loop v2 blind tests", "family": FAMILY,
         "status": "CARD", "novelty": "replication", "strategy": "random_windows",
         "params": {"symbol": "SPY", "k": 4, "seed": 123}, "null": "shift", "t_hurdle": 2.0, "power": _power()}
    m.update(over)
    return {k: v for k, v in m.items() if v is not DROP}


def _stock_meta(hyp_id: str = "H991", engine: str = "stocks", **power_over) -> dict:
    power = _power(**{"edge_annual": DROP, "sharpe_annual": 1.4, **power_over})
    return _meta(hyp_id, engine=engine, null="stock_swap" if engine == "stocks" else "custom",
                 strategy="blind_stock_rule", params={}, power=power)


def _write_card(folder: Path, meta: dict) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{meta.get('id', 'HXXX')}-blind-test-card.md"
    path.write_text("---\n" + yaml.safe_dump(meta, sort_keys=False, allow_unicode=True) + "---\n\n"
                    "A made-up card for the loop v2 blind tests. PAPER research only.\n")
    return path


def _real_card_file(hyp_id: str) -> Path:
    hits = sorted(REAL_CARDS.glob(f"{hyp_id}-*.md"))
    assert len(hits) == 1, f"expected one card file for {hyp_id} in research/hypotheses, found {hits}"
    return hits[0]


def _old_parse(path: Path) -> tuple[dict, str]:
    """cards.parse as it was before loop v2 (base commit), for a card that passes it: the header and the body."""
    _, header, body = path.read_text().split("---", 2)
    return yaml.safe_load(header), body.strip()


def _raises_naming(fn, *names: str, plan: bool = False) -> str:
    with pytest.raises(ValueError) as exc:
        fn()
    text = str(exc.value)
    assert any(n in text for n in names), f"the error does not name {' or '.join(names)}: {text!r}"
    if plan:
        assert PLAN in text, f"the error does not point to {PLAN}: {text!r}"
    return text


# ------------------------------------------------------------------ made-up ledgers
def _new_ledger(path: Path) -> Path:
    """A made-up ledger with the lab's schema and one earlier trial of a family no test uses: the budget refuses a
    ledger that holds no earlier trial, as a worktree's or a fresh copy's would (BUILD-SPEC.md, Answers 14)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.executescript(ledger.SCHEMA)
    con.execute("INSERT INTO trials(hyp_id,family,kind,label,strategy,params,data_until,data_fingerprint,code_sha,"
                "card_sha,started_at,metrics) VALUES('H899','a_family_no_test_uses','baseline','baseline','made_up',"
                "'{}','2021-12-31','synthetic','abc1234','000000000000','2026-11-01T00:00:00+00:00',"
                "'{\"sr_daily\": 0.0}')")
    con.commit()
    con.close()
    return path


def _add_hyp(path: Path, hyp_id: str, family: str, created_at: str, status: str = "REJECTED") -> None:
    con = sqlite3.connect(path)
    con.execute("INSERT INTO hypotheses VALUES(?,?,?,?,?,?,?)",
                (hyp_id, f"{hyp_id}: made up", family, status, f"research/hypotheses/{hyp_id}-made-up.md",
                 created_at, created_at))
    con.execute("INSERT INTO status_history(hyp_id,status,reason,at) VALUES(?,?,?,?)",
                (hyp_id, status, "made up for the blind tests", created_at))
    con.commit()
    con.close()


def _add_baseline(path: Path, hyp_id: str, family: str, at: str) -> None:
    con = sqlite3.connect(path)
    con.execute("INSERT INTO trials(hyp_id,family,kind,label,strategy,params,data_until,data_fingerprint,code_sha,"
                "card_sha,started_at,metrics) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                (hyp_id, family, "baseline", "baseline", "random_windows", "{}", config.VALIDATION_END, "synthetic",
                 "abc1234", "0" * 12, at, '{"sr_daily": 0.01, "t_hac": 0.5}'))
    con.commit()
    con.close()


def _iso(dt: datetime) -> str:
    """A timestamp as the ledger stores it (ledger.now(): UTC, seconds)."""
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds")


def _utc(*a) -> datetime:
    return datetime(*a, tzinfo=timezone.utc)


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _count(path: Path, sql: str, *args) -> int:
    con = sqlite3.connect(path)
    try:
        return int(con.execute(sql, args).fetchone()[0])
    finally:
        con.close()


def _refusal(card, db: Path, **kw):
    con = memory._ro(db)                 # the read-only opener the spec points to (memory.py::_ro)
    try:
        return budget.refusal(card, con, **kw)
    finally:
        con.close()


def _this_month(db: Path, family: str, **kw) -> int:
    con = memory._ro(db)
    try:
        return budget.cards_this_month(con, family, **kw)
    finally:
        con.close()


def _says_power(reason: str) -> bool:
    return "power" in reason.lower() or "p_all" in reason


# ================================================================== the constants (spec part C, budget.py)
def test_budget_keeps_the_owners_numbers():
    assert budget.POWER_MIN == 0.50
    assert budget.FAMILY_CARDS_PER_MONTH == 2
    assert budget.GRANDFATHERED_IDS == frozenset(f"H{i:03d}" for i in range(1, 45))
    assert {"H001", "H044"} <= budget.GRANDFATHERED_IDS and not {"H000", "H045"} & budget.GRANDFATHERED_IDS
    assert Path(budget.FAMILIES_FILE) == config.ROOT / "research" / "memory" / "families.yaml"


# ================================================================== C1: families.yaml
def _families_doc() -> dict:
    path = Path(budget.FAMILIES_FILE)
    assert path.exists(), f"part C writes {path}"
    doc = yaml.safe_load(path.read_text())
    assert isinstance(doc, dict) and isinstance(doc.get("families"), list), "families.yaml holds `families:`, a list"
    return doc


def test_families_file_lists_exactly_the_18_ledger_families_each_with_one_plain_line():
    rows = _families_doc()["families"]
    ids = [r.get("id") for r in rows]
    assert len(ids) == 18 and len(set(ids)) == 18, f"18 families, each once: {ids}"
    assert set(ids) == set(LEDGER_FAMILIES), (f"no new family and none missing: extra {set(ids) - set(LEDGER_FAMILIES)}, "
                                              f"missing {set(LEDGER_FAMILIES) - set(ids)}")
    for r in rows:
        means = r.get("means")
        assert isinstance(means, str) and means.strip(), f"{r.get('id')}: `means` is one plain line"
        assert "\n" not in means.strip(), f"{r.get('id')}: `means` is one line, got {means!r}"


def test_families_returns_each_id_with_its_meaning():
    rows = _families_doc()["families"]
    assert budget.families() == {r["id"]: r["means"] for r in rows}


def test_families_reads_the_file_under_another_root(tmp_path):
    folder = tmp_path / "research" / "memory"
    folder.mkdir(parents=True)
    (folder / "families.yaml").write_text(yaml.safe_dump({"families": [
        {"id": "blind_alpha", "means": "a made-up family"}, {"id": "blind_beta", "means": "another made-up one"}]}))
    assert budget.families(tmp_path) == {"blind_alpha": "a made-up family", "blind_beta": "another made-up one"}


# ================================================================== C2 and C4: check_family
def test_check_family_accepts_a_listed_family():
    assert budget.check_family(_meta(family=FAMILY)) is None


def test_check_family_refuses_an_unlisted_family_without_a_reason():
    _raises_naming(lambda: budget.check_family(_meta(family=UNLISTED)), "family")


def test_check_family_accepts_a_new_family_with_its_reason_and_checker():
    meta = _meta(family=UNLISTED, new_family={"reason": "a mechanism none of the 18 covers", "checked_by": "reviewer"})
    assert budget.check_family(meta) is None


@pytest.mark.parametrize("new_family", [
    {"reason": "", "checked_by": "reviewer"},
    {"reason": "a reason", "checked_by": ""},
    {"reason": "   ", "checked_by": "reviewer"},
    {"reason": "a reason", "checked_by": "  "},
    {"reason": "a reason"},
    {"checked_by": "reviewer"},
    {"reason": None, "checked_by": "reviewer"},
    "a reason written as plain text",
    None,
], ids=["empty-reason", "empty-checker", "blank-reason", "blank-checker", "no-checker", "no-reason", "null-reason",
        "not-a-mapping", "null"])
def test_check_family_refuses_an_incomplete_new_family(new_family):
    meta = _meta(family=UNLISTED, new_family=new_family)
    _raises_naming(lambda: budget.check_family(meta), "new_family", "reason", "checked_by", "family")


# ================================================================== C2 and C4: check_power_block
@pytest.mark.parametrize("meta", [
    _meta(),
    _meta(engine="daily"),
    _meta(null="custom"),
    _meta(power=_power(p_all=0, verdict="not_judgeable")),
    _meta(power=_power(p_all=1.0)),
    _meta(power=_power(p_all=budget.POWER_MIN)),
    _stock_meta(engine="stocks"),
    _stock_meta(engine="stocks_ls"),
], ids=["fund", "fund-daily-engine", "fund-custom-twins", "p_all-0", "p_all-1", "p_all-at-POWER_MIN", "stock",
        "long-short"])
def test_check_power_block_accepts_a_complete_block(meta):
    assert budget.check_power_block(meta) is None


@pytest.mark.parametrize("power", [DROP, None, "judgeable", ["p_all", 0.6]], ids=["absent", "null", "text", "list"])
def test_check_power_block_refuses_a_missing_block(power):
    _raises_naming(lambda: budget.check_power_block(_meta(power=power)), "power")


@pytest.mark.parametrize("field", POWER_FIELDS)
def test_check_power_block_names_each_missing_field(field):
    _raises_naming(lambda: budget.check_power_block(_meta(power=_power(**{field: DROP}))), field)


def test_check_power_block_needs_an_edge_or_a_sharpe():
    meta = _meta(power=_power(edge_annual=DROP))
    _raises_naming(lambda: budget.check_power_block(meta), "edge_annual", "sharpe_annual")


@pytest.mark.parametrize("field,value", [
    ("p_all", 1.5), ("p_all", -0.01), ("p_all", "high"), ("p_all", None),
    ("sims", 20.5), ("sims", "200"), ("sims", None),
    ("verdict", "maybe"), ("verdict", "Judgeable"), ("verdict", None),
    ("checked_on", "soon"), ("checked_on", "2026-13-45"), ("checked_on", None),
    ("source", ""), ("source", None),
    ("edge_annual", "two percent"), ("edge_annual", None),
])
def test_check_power_block_names_each_invalid_field(field, value):
    _raises_naming(lambda: budget.check_power_block(_meta(power=_power(**{field: value}))), field)


@pytest.mark.parametrize("meta,needs", [
    (_meta(power=_power(edge_annual=DROP, sharpe_annual=1.2)), "edge_annual"),
    (_stock_meta(engine="stocks", edge_annual=0.03, sharpe_annual=DROP), "sharpe_annual"),
    (_stock_meta(engine="stocks_ls", edge_annual=0.03, sharpe_annual=DROP), "sharpe_annual"),
], ids=["fund-card-with-a-sharpe-only", "stock-card-with-an-edge-only", "long-short-card-with-an-edge-only"])
def test_a_fund_card_needs_its_edge_and_a_stock_card_its_sharpe(meta, needs):
    _raises_naming(lambda: budget.check_power_block(meta), needs)


def test_check_power_block_refuses_a_stock_sharpe_that_is_not_a_number():
    _raises_naming(lambda: budget.check_power_block(_stock_meta(sharpe_annual="high")), "sharpe_annual")


# ================================================================== C2: cards.parse, new cards
def test_parse_accepts_a_complete_new_card(tmp_path):
    card = cards.parse(_write_card(tmp_path, _meta("H990")))
    assert card.id == "H990" and card.meta["power"]["verdict"] == "judgeable"
    assert cards.new_family(card) is None


def test_parse_accepts_a_new_stock_card_with_its_sharpe(tmp_path):
    card = cards.parse(_write_card(tmp_path, _stock_meta("H991")))
    assert card.meta["power"]["sharpe_annual"] == 1.4


def test_parse_accepts_a_new_family_and_new_family_gives_its_reason(tmp_path):
    reason = "options market makers hedging a product the 18 families do not cover"
    meta = _meta("H990", family=UNLISTED, new_family={"reason": reason, "checked_by": "the independent reviewer"})
    card = cards.parse(_write_card(tmp_path, meta))
    assert card.meta["family"] == UNLISTED
    assert cards.new_family(card) == reason


@pytest.mark.parametrize("hyp_id", ["H045", "H100", "H990"])
def test_parse_refuses_a_new_card_without_a_power_block(tmp_path, hyp_id):
    path = _write_card(tmp_path, _meta(hyp_id, power=DROP))
    _raises_naming(lambda: cards.parse(path), "power", plan=True)


@pytest.mark.parametrize("field", POWER_FIELDS + ("edge_annual",))
def test_parse_names_a_missing_power_field_and_points_to_the_plan(tmp_path, field):
    path = _write_card(tmp_path, _meta("H990", power=_power(**{field: DROP})))
    names = (field,) if field != "edge_annual" else ("edge_annual", "sharpe_annual")
    _raises_naming(lambda: cards.parse(path), *names, plan=True)


@pytest.mark.parametrize("over,names", [
    ({"power": _power(p_all=1.5)}, ("p_all",)),
    ({"power": _power(p_all="high")}, ("p_all",)),
    ({"power": _power(sims=20.5)}, ("sims",)),
    ({"power": _power(verdict="maybe")}, ("verdict",)),
    ({"power": _power(checked_on="soon")}, ("checked_on",)),
    ({"power": _power(source="")}, ("source",)),
    ({"family": UNLISTED}, ("family",)),
    ({"family": UNLISTED, "new_family": {"reason": "a reason", "checked_by": ""}}, ("new_family", "checked_by")),
    ({"family": UNLISTED, "new_family": {"reason": "", "checked_by": "reviewer"}}, ("new_family", "reason")),
], ids=["p_all-above-1", "p_all-text", "sims-not-int", "verdict-unknown", "checked_on-not-a-date", "source-empty",
        "family-unlisted", "new_family-no-checker", "new_family-no-reason"])
def test_parse_names_an_invalid_field_and_points_to_the_plan(tmp_path, over, names):
    path = _write_card(tmp_path, _meta("H990", **over))
    _raises_naming(lambda: cards.parse(path), *names, plan=True)


@pytest.mark.parametrize("over", [
    {"t_hurdle": DROP},
    {"neighbors": [{"label": f"n{i}", "params": {"k": i}} for i in range(5)]},
    {"null": "coin"},
    {"gates": "v1"},
], ids=["missing-t_hurdle", "five-neighbours", "unknown-twin-kind", "gates-v1-written-out"])
def test_parse_still_applies_todays_rules_to_a_new_card(tmp_path, over):
    path = _write_card(tmp_path, _meta("H990", **over))
    with pytest.raises(ValueError):
        cards.parse(path)


# ================================================================== C2: grandfathered cards are judged as before
@pytest.mark.parametrize("hyp_id,over", [
    ("H010", {"family": UNLISTED, "power": DROP}),
    ("H044", {"power": DROP}),
    ("H001", {"power": {"p_all": 7, "verdict": "surely"}}),
    ("H043", {"family": UNLISTED, "new_family": {"reason": "", "checked_by": ""}}),
], ids=["H010-unlisted-family-no-power", "H044-no-power", "H001-broken-power-block", "H043-empty-new_family"])
def test_parse_judges_a_grandfathered_card_exactly_as_before(tmp_path, hyp_id, over):
    path = _write_card(tmp_path, _meta(hyp_id, **over))
    card = cards.parse(path)
    meta, body = _old_parse(path)
    assert card.meta == meta and card.body == body


def test_parse_still_refuses_a_grandfathered_card_that_breaks_todays_rules(tmp_path):
    path = _write_card(tmp_path, _meta("H010", power=DROP,
                                       neighbors=[{"label": f"n{i}", "params": {"k": i}} for i in range(5)]))
    with pytest.raises(ValueError):
        cards.parse(path)


def test_every_real_card_parses_and_h001_to_h044_parse_exactly_as_before():
    real = cards.all_cards()                            # every card in research/hypotheses, new ones included
    by_id = {c.id: c for c in real}
    assert set(budget.GRANDFATHERED_IDS) <= set(by_id), "every card H001 to H044 is still in research/hypotheses"
    for hyp_id in sorted(budget.GRANDFATHERED_IDS):
        meta, body = _old_parse(by_id[hyp_id].path)
        assert by_id[hyp_id].meta == meta and by_id[hyp_id].body == body, f"{hyp_id} is parsed differently now"


# ================================================================== C3 and C4: cards_this_month, month boundaries
@pytest.fixture()
def months_db(tmp_path) -> Path:
    db = _new_ledger(tmp_path / "months.db")
    for hyp_id, fam, at in (("A901", FAMILY, "2026-12-31T23:59:59+00:00"),
                            ("A902", FAMILY, "2027-01-01T00:00:00+00:00"),
                            ("A903", FAMILY, "2027-01-15T12:00:00+00:00"),
                            ("A904", FAMILY, "2027-01-31T23:59:59+00:00"),
                            ("A905", FAMILY, "2027-02-01T00:00:00+00:00"),
                            ("A906", OTHER_FAMILY, "2027-01-10T00:00:00+00:00"),
                            ("A907", FAMILY, "2026-01-20T00:00:00+00:00"),       # the same month a year earlier
                            ("H044", FAMILY, "2027-01-05T00:00:00+00:00")):     # grandfathered ids count too
        _add_hyp(db, hyp_id, fam, at)
    return db


def test_cards_this_month_counts_by_calendar_month_in_utc(months_db):
    before = _digest(months_db)
    assert _this_month(months_db, FAMILY, now=_utc(2027, 1, 31, 23, 59, 59)) == 4     # A902, A903, A904, H044
    assert _this_month(months_db, OTHER_FAMILY, now=_utc(2027, 1, 31, 23, 59, 59)) == 1
    assert _this_month(months_db, FAMILY, now=_utc(2026, 12, 31, 23, 59, 59)) == 1    # A901 only
    assert _this_month(months_db, FAMILY, now=_utc(2027, 2, 1, 0, 0, 0)) == 1         # A905 only
    assert _this_month(months_db, FAMILY, now=_utc(2026, 1, 31, 12, 0, 0)) == 1       # A907: the year counts
    assert _this_month(months_db, FAMILY, now=_utc(2026, 11, 30, 12, 0, 0)) == 0
    assert _this_month(months_db, "bond_index_flows", now=_utc(2027, 1, 31, 23, 59, 59)) == 0
    assert _digest(months_db) == before, "counting wrote to the ledger"


def test_cards_this_month_leaves_out_the_excluded_id(months_db):
    assert _this_month(months_db, FAMILY, now=_utc(2027, 1, 31, 23, 59, 59), exclude="A903") == 3
    assert _this_month(months_db, FAMILY, now=_utc(2027, 1, 31, 23, 59, 59), exclude="A905") == 4


def test_cards_this_month_takes_now_in_utc(months_db):
    # 20:00 in California on 31 January is 04:00 UTC on 1 February: the ledger's UTC month is February.
    pacific = datetime(2027, 1, 31, 20, 0, 0, tzinfo=ZoneInfo("America/Los_Angeles"))
    assert _this_month(months_db, FAMILY, now=pacific) == 1


def test_cards_this_month_defaults_to_the_current_utc_month(tmp_path):
    db = _new_ledger(tmp_path / "now.db")
    start = datetime.now(timezone.utc)
    _add_hyp(db, "A911", FAMILY, _iso(start))
    _add_hyp(db, "A912", FAMILY, _iso(start))
    _add_hyp(db, "A913", FAMILY, _iso(start - timedelta(days=40)))   # always another month
    got = _this_month(db, FAMILY)
    if datetime.now(timezone.utc).strftime("%Y-%m") != start.strftime("%Y-%m"):
        pytest.skip("the month turned during the test")
    assert got == 2


def test_cards_this_month_on_an_empty_ledger_is_zero(tmp_path):
    db = _new_ledger(tmp_path / "empty.db")
    assert _this_month(db, FAMILY, now=_utc(2027, 1, 15)) == 0


# ================================================================== C3 and C4: refusal
NOW = _utc(2027, 1, 20, 12, 0, 0)
IN_MONTH = ("2027-01-02T09:00:00+00:00", "2027-01-11T15:30:00+00:00", "2027-01-19T23:59:59+00:00")


def _card(tmp_path, meta: dict):
    return cards.parse(_write_card(tmp_path / "cards", meta))


def _family_rows(db: Path, family: str, n: int, ats=IN_MONTH, prefix: str = "B9") -> None:
    for i in range(n):
        _add_hyp(db, f"{prefix}{i:02d}", family, ats[i % len(ats)])


def test_refusal_lets_a_judgeable_card_with_room_in_its_family_go(tmp_path):
    db = _new_ledger(tmp_path / "lab.db")
    _family_rows(db, FAMILY, budget.FAMILY_CARDS_PER_MONTH - 1)
    assert _refusal(_card(tmp_path, _meta("H990")), db, now=NOW) is None


def test_refusal_lets_p_all_exactly_at_power_min_go(tmp_path):
    db = _new_ledger(tmp_path / "lab.db")
    card = _card(tmp_path, _meta("H990", power=_power(p_all=budget.POWER_MIN)))
    assert _refusal(card, db, now=NOW) is None


def test_refusal_refuses_a_card_its_power_check_calls_not_judgeable(tmp_path):
    db = _new_ledger(tmp_path / "lab.db")
    card = _card(tmp_path, _meta("H990", power=_power(verdict="not_judgeable", p_all=0.30)))
    reason = _refusal(card, db, now=NOW)
    assert isinstance(reason, str) and reason.strip() and _says_power(reason), reason


def test_refusal_refuses_p_all_below_power_min_even_when_judgeable(tmp_path):
    db = _new_ledger(tmp_path / "lab.db")
    meta = _meta("H990", power=_power(p_all=round(budget.POWER_MIN - 0.01, 4)))
    card = cards.Card(_write_card(tmp_path / "cards", meta), meta, "made up")   # built directly: no parse check
    reason = _refusal(card, db, now=NOW)
    assert isinstance(reason, str) and reason.strip() and _says_power(reason), reason


def test_refusal_refuses_a_full_family_this_month_and_names_the_family(tmp_path):
    db = _new_ledger(tmp_path / "lab.db")
    _family_rows(db, FAMILY, budget.FAMILY_CARDS_PER_MONTH)
    reason = _refusal(_card(tmp_path, _meta("H990")), db, now=NOW)
    assert isinstance(reason, str) and FAMILY in reason, reason


def test_refusal_counts_only_this_calendar_month(tmp_path):
    db = _new_ledger(tmp_path / "lab.db")
    card = _card(tmp_path, _meta("H990"))
    _add_hyp(db, "B801", FAMILY, "2026-12-31T23:59:59+00:00")      # the month before
    _add_hyp(db, "B802", FAMILY, "2027-02-01T00:00:00+00:00")      # the month after
    _add_hyp(db, "B803", FAMILY, "2026-01-15T00:00:00+00:00")      # January a year earlier
    _family_rows(db, FAMILY, budget.FAMILY_CARDS_PER_MONTH - 1)
    _family_rows(db, OTHER_FAMILY, budget.FAMILY_CARDS_PER_MONTH + 1, prefix="C9")
    assert _refusal(card, db, now=NOW) is None
    assert _refusal(card, db, now=_utc(2026, 12, 31, 23, 59, 59)) is None     # December: B801 alone
    _add_hyp(db, "B804", FAMILY, "2026-12-01T00:00:00+00:00")
    assert _refusal(card, db, now=_utc(2026, 12, 31, 23, 59, 59)) is not None  # December now holds two
    assert _refusal(card, db, now=_utc(2027, 1, 1, 0, 0, 1)) is None            # one second into January


def test_refusal_does_not_count_the_card_itself(tmp_path):
    db = _new_ledger(tmp_path / "lab.db")
    _add_hyp(db, "H990", FAMILY, "2027-01-03T00:00:00+00:00", status="CARD")    # registered, never run
    _family_rows(db, FAMILY, budget.FAMILY_CARDS_PER_MONTH - 1)
    assert _refusal(_card(tmp_path, _meta("H990")), db, now=NOW) is None


@pytest.mark.parametrize("hyp_id", ["H001", "H043", "H044"])
def test_refusal_never_refuses_a_grandfathered_card(tmp_path, hyp_id):
    card = cards.parse(_real_card_file(hyp_id))          # the real card: no power block, a full family
    db = _new_ledger(tmp_path / "lab.db")
    _family_rows(db, card.meta["family"], budget.FAMILY_CARDS_PER_MONTH + 1)
    assert _refusal(card, db, now=NOW) is None
    assert _refusal(card, db, now=NOW, rerun=True) is None


def test_refusal_never_refuses_a_rerun_of_a_card_already_in_the_ledger(tmp_path):
    db = _new_ledger(tmp_path / "lab.db")
    _add_hyp(db, "H990", FAMILY, "2027-01-03T00:00:00+00:00")
    _add_baseline(db, "H990", FAMILY, "2027-01-03T00:00:05+00:00")
    _family_rows(db, FAMILY, budget.FAMILY_CARDS_PER_MONTH + 1)
    card = _card(tmp_path, _meta("H990", power=_power(verdict="not_judgeable", p_all=0.10)))
    assert _refusal(card, db, now=NOW, rerun=True) is None


def test_refusal_checks_a_first_run_even_with_the_rerun_flag(tmp_path):
    db = _new_ledger(tmp_path / "lab.db")          # the ledger has never seen H990: this is its first run
    card = _card(tmp_path, _meta("H990", power=_power(verdict="not_judgeable", p_all=0.10)))
    reason = _refusal(card, db, now=NOW, rerun=True)
    assert isinstance(reason, str) and _says_power(reason), reason


def test_refusal_writes_nothing_to_the_ledger(tmp_path):
    db = _new_ledger(tmp_path / "lab.db")
    _family_rows(db, FAMILY, budget.FAMILY_CARDS_PER_MONTH)
    before = _digest(db)
    for meta in (_meta("H990"), _meta("H990", power=_power(verdict="not_judgeable", p_all=0.1))):
        _refusal(_card(tmp_path / meta["power"]["verdict"], meta), db, now=NOW)
    _refusal(cards.parse(_real_card_file("H044")), db, now=NOW)
    assert _digest(db) == before
    assert sorted(p.name for p in db.parent.iterdir() if p.name.startswith("lab.db")) == ["lab.db"]


# ================================================================== C3: the hook in runner.run_prelock
class _WorkStarted(Exception):
    """The run got past every refusal and asked for prices: stopped here, before any price is read."""


class _Dispatched(Exception):
    """run_prelock handed the card to the stock or long-short runner."""


@pytest.fixture()
def runlab(tmp_path, monkeypatch):
    """A temporary lab root: its own research/hypotheses (made-up cards), families.yaml with the 18 families, a ledger
    path under its own var/, the commit check and the fingerprint faked, every price request a sentinel, both stock
    runners a sentinel, and a spy on ledger.connect (the runner's write connection)."""
    root = tmp_path / "lab"
    hyp_dir = root / "research" / "hypotheses"
    mem = root / "research" / "memory"
    hyp_dir.mkdir(parents=True)
    mem.mkdir(parents=True)
    fam_file = mem / "families.yaml"
    fam_file.write_text(yaml.safe_dump({"families": [{"id": f, "means": f"made-up meaning of {f}"}
                                                     for f in LEDGER_FAMILIES]}, sort_keys=False))
    var = root / "var"
    monkeypatch.setattr(config, "ROOT", root)
    monkeypatch.setattr(config, "RESEARCH", root / "research")
    monkeypatch.setattr(config, "VAR", var)
    monkeypatch.setattr(config, "LOGS", var / "logs")
    monkeypatch.setattr(config, "DB_PATH", var / "lab.db")
    monkeypatch.setattr(cards, "CARD_DIR", hyp_dir)
    monkeypatch.setattr(budget, "FAMILIES_FILE", fam_file)
    monkeypatch.setattr(budget, "NOT_JUDGEABLE_FILE", mem / "not-judgeable.yaml")
    monkeypatch.setattr(budget, "CHECKPOINTS_FILE", root / "research" / "bank" / "checkpoints.yaml")
    monkeypatch.setattr(cards, "is_committed", lambda path: True)
    monkeypatch.setattr(cards, "code_sha", lambda: "abc1234")
    monkeypatch.setattr(store, "dataset_fingerprint", lambda names: "synthetic")

    def no_prices(*a, **k):
        raise _WorkStarted("the run asked for prices")
    monkeypatch.setattr(store, "load", no_prices)
    monkeypatch.setattr(runner, "build_panel", no_prices)
    monkeypatch.setattr(runner, "scored_panel", no_prices)
    monkeypatch.setattr(runner, "check_v2_in_force", lambda: None)        # H044 is a gates v2 card
    monkeypatch.setattr(runner, "check_h044_noise", lambda card: None)    # and waits for its own noise test

    def dispatched(*a, **k):
        raise _Dispatched("run_prelock handed the card to its own runner")
    monkeypatch.setattr(stock_runner, "run_prelock", dispatched)
    monkeypatch.setattr(ls_runner, "run_prelock", dispatched)
    connects = []
    real_connect = ledger.connect

    def connect(*a, **k):
        connects.append(True)
        return real_connect(*a, **k)
    monkeypatch.setattr(ledger, "connect", connect)
    return SimpleNamespace(root=root, hyp_dir=hyp_dir, db=var / "lab.db", connects=connects)


def _now_iso() -> str:
    return _iso(datetime.now(timezone.utc))


def _ledger_with(lab, family: str, others: int) -> Path:
    db = _new_ledger(lab.db)
    for i in range(others):
        _add_hyp(db, f"B7{i:02d}", family, _now_iso())
    return db


def _assert_nothing_written(lab, hyp_id: str, before: str) -> None:
    assert _digest(lab.db) == before, "the refused run wrote to the ledger"
    assert not lab.connects, "the refused run opened the runner's write connection (ledger.connect)"
    assert _count(lab.db, "SELECT COUNT(*) FROM hypotheses WHERE id=?", hyp_id) == 0
    assert not (lab.root / "research" / "reports" / hyp_id).exists(), "the refused run wrote a report"


@pytest.mark.parametrize("case", ["not-judgeable", "full-family"])
def test_run_prelock_refuses_a_new_card_before_anything_is_written(runlab, case):
    if case == "not-judgeable":
        meta, others = _meta("H990", power=_power(verdict="not_judgeable", p_all=0.30)), 0
    else:
        meta, others = _meta("H990"), budget.FAMILY_CARDS_PER_MONTH
    _write_card(runlab.hyp_dir, meta)
    db = _ledger_with(runlab, FAMILY, others)
    before = _digest(db)
    with pytest.raises(runner.PipelineError) as exc:
        runner.run_prelock("H990")
    _assert_nothing_written(runlab, "H990", before)
    reason = _refusal(cards.find("H990"), db)
    assert reason and reason in str(exc.value), f"the run's error {str(exc.value)!r} does not give the reason {reason!r}"


def test_run_prelock_lets_a_judgeable_card_with_room_start(runlab):
    _write_card(runlab.hyp_dir, _meta("H990"))
    _ledger_with(runlab, FAMILY, budget.FAMILY_CARDS_PER_MONTH - 1)
    with pytest.raises(_WorkStarted):
        runner.run_prelock("H990")
    assert runlab.connects, "the run should have opened the ledger after passing the refusal"
    assert _count(runlab.db, "SELECT COUNT(*) FROM hypotheses WHERE id='H990'") == 1


def test_run_prelock_runs_h044_as_today_with_a_full_family(runlab):
    """Spec C3: "Grandfathered cards and reruns go through exactly as today. A test must prove it with H044's card and
    a temporary ledger." H044's real card file, copied unchanged; its family already has more than the budget."""
    src = _real_card_file("H044")
    (runlab.hyp_dir / src.name).write_bytes(src.read_bytes())
    _ledger_with(runlab, cards.find("H044").meta["family"], budget.FAMILY_CARDS_PER_MONTH + 1)
    with pytest.raises(_WorkStarted):
        runner.run_prelock("H044")
    assert _count(runlab.db, "SELECT COUNT(*) FROM hypotheses WHERE id='H044'") == 1


def test_run_prelock_runs_h044_as_today_when_no_ledger_exists_yet(runlab):
    src = _real_card_file("H044")
    (runlab.hyp_dir / src.name).write_bytes(src.read_bytes())
    assert not runlab.db.exists()
    with pytest.raises(_WorkStarted):
        runner.run_prelock("H044")
    assert runlab.db.exists() and _count(runlab.db, "SELECT COUNT(*) FROM hypotheses WHERE id='H044'") == 1


def test_run_prelock_reruns_a_card_already_in_the_ledger(runlab):
    _write_card(runlab.hyp_dir, _meta("H990", power=_power(verdict="not_judgeable", p_all=0.10)))
    db = _ledger_with(runlab, FAMILY, budget.FAMILY_CARDS_PER_MONTH + 1)
    _add_hyp(db, "H990", FAMILY, _now_iso())
    _add_baseline(db, "H990", FAMILY, _now_iso())
    with pytest.raises(_WorkStarted):
        runner.run_prelock("H990", rerun=True)


@pytest.mark.parametrize("engine", ["stocks", "stocks_ls"])
def test_run_prelock_refuses_a_new_stock_card_before_its_own_runner(runlab, engine):
    _write_card(runlab.hyp_dir, _stock_meta("H991", engine=engine, verdict="not_judgeable", p_all=0.20))
    db = _ledger_with(runlab, FAMILY, 0)
    before = _digest(db)
    with pytest.raises(runner.PipelineError):
        runner.run_prelock("H991")
    _assert_nothing_written(runlab, "H991", before)


def test_cli_research_run_prints_the_refusal_and_records_no_trial(runlab, capsys):
    _write_card(runlab.hyp_dir, _meta("H990", power=_power(verdict="not_judgeable", p_all=0.30)))
    _ledger_with(runlab, FAMILY, 0)
    assert cli.main(["research", "run", "H990", "--no-fdr"]) == 0
    line = next((x for x in capsys.readouterr().out.splitlines() if "H990" in x and "skipped" in x), "")
    assert line and _says_power(line), f"no refusal line for H990: {line!r}"
    assert _count(runlab.db, "SELECT COUNT(*) FROM trials WHERE hyp_id='H990'") == 0
    assert _count(runlab.db, "SELECT COUNT(*) FROM verdicts WHERE hyp_id='H990'") == 0
    assert _count(runlab.db, "SELECT COUNT(*) FROM status_history WHERE hyp_id='H990' AND status!='CARD'") == 0


def test_cli_research_run_does_not_count_the_card_it_just_registered(runlab):
    """`qlab research run` registers every card first (cli._register), so the card's own row is in the ledger, dated
    now, when run_prelock asks: with one other card of the family this month there is still room."""
    _write_card(runlab.hyp_dir, _meta("H992"))
    _ledger_with(runlab, FAMILY, budget.FAMILY_CARDS_PER_MONTH - 1)
    with pytest.raises(_WorkStarted):
        cli.main(["research", "run", "H992", "--no-fdr"])
