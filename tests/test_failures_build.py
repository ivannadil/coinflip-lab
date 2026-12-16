"""Loop v2, part A (research/drafts/loop-v2/BUILD-SPEC.md): the failure memory, G9's bar per family, the three read-only
memory commands and the registry's Why (group) column. PAPER research only.

The groups are proved from a committed fixture (tests/fixtures/loop_v2_failed_cards.json): the rows
qlab.research.failures.classify reads for the 67 failed cards, taken once from the read-only ledger copy of
2026-12-16. One test also reads that copy when QLAB_LEDGER_COPY names it, and skips otherwise; every other test runs
on the fixture or on made-up ledgers, and nothing here opens var/lab.db.
"""
from __future__ import annotations

import csv
import json
import math
import os
import re
import shutil
import sqlite3
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pytest
from scipy import stats as sps

from qlab import cli, config
from qlab.backtest import stats
from qlab.research import budget, failures, ledger

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "loop_v2_failed_cards.json"
DRAFTS = ROOT / "research" / "drafts" / "loop-v2"
COPY = Path(os.environ.get("QLAB_LEDGER_COPY", "/nonexistent"))   # a read-only copy of the ledger, if one is given
LABEL = {"no signal": "no_edge", "G9": "g9"}          # failures.csv's labels -> the module's groups (spec A1)
CSV_NUMBERS = {"net %/yr": "net", "gross %/yr (est.)": "gross", "t before costs (est.)": "t_gross",
               "net at 2x costs %/yr": "net2x", "t (HAC)": "t", "t hurdle": "hurdle", "twins p": "twin_p",
               "alpha t": "alpha_t", "DSR (family)": "dsr", "trials in family": "n_fam", "years judged": "years",
               "years for t hurdle at face value": "years_needed"}
V2_CARDS = {"H042": "H042-stack-of-cross-asset-fund-signals.md", "H043": "H043-long-short-stock-stack.md",
            "H044": "H044-halloween-five-equity-funds.md"}


# ------------------------------------------------------------------ helpers
def _fixture() -> dict:
    return json.loads(FIXTURE.read_text())


def _build(path: Path, rows: dict) -> Path:
    """A ledger with exactly these rows (ledger.SCHEMA), ids kept so that "the last one" stays the last one."""
    con = sqlite3.connect(path)
    con.executescript(ledger.SCHEMA)
    for h in rows.get("hypotheses", []):
        con.execute("INSERT INTO hypotheses (id, title, family, status, card_path, created_at) VALUES (?,?,?,?,?,?)",
                    (h["id"], h.get("title"), h["family"], h["status"], h.get("card_path"), h.get("created_at")))
    for s in rows.get("status_history", []):
        con.execute("INSERT INTO status_history (id, hyp_id, status, reason, at) VALUES (?,?,?,?,?)",
                    (s.get("id"), s["hyp_id"], s["status"], s["reason"], s["at"]))
    for v in rows.get("verdicts", []):
        g = v["gates"] if isinstance(v["gates"], str) else json.dumps(v["gates"])
        con.execute("INSERT INTO verdicts (id, hyp_id, stage, verdict, gates) VALUES (?,?,?,?,?)",
                    (v.get("id"), v["hyp_id"], v["stage"], v.get("verdict", "REJECTED"), g))
    for t in rows.get("trials", []):
        m = t["metrics"] if isinstance(t["metrics"], str) else json.dumps(t["metrics"])
        con.execute("INSERT INTO trials (id, hyp_id, family, kind, label, metrics) VALUES (?,?,?,?,?,?)",
                    (t.get("id"), t["hyp_id"], t.get("family"), t["kind"], t["label"], m))
    for hid in rows.get("lockbox_access", []):
        con.execute("INSERT INTO lockbox_access (hyp_id, at) VALUES (?, '2026-11-22T01:22:20+00:00')", (hid,))
    con.commit()
    con.close()
    return path


def _ro(path: Path) -> sqlite3.Connection:
    """A plain read-only connection (no row factory): classify must not depend on the caller's settings."""
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)


def _classify(path: Path, root: Path | None = None) -> list[dict]:
    con = _ro(path)
    try:
        return failures.classify(con, root)
    finally:
        con.close()


def _parsed(rows: dict) -> dict:
    out = {k: [dict(r) for r in v] for k, v in rows.items() if k != "about"}
    for v in out["verdicts"]:
        v["gates"] = json.loads(v["gates"]) if isinstance(v["gates"], str) else v["gates"]
    for t in out["trials"]:
        t["metrics"] = json.loads(t["metrics"]) if isinstance(t["metrics"], str) else t["metrics"]
    return out


def _csv() -> list[dict]:
    with (DRAFTS / "failures.csv").open() as f:
        return list(csv.DictReader(f))


def _gates(net=3.0, t=2.5, hurdle=2.0, p=0.01, net2x=2.5, alpha_t=2.5, dsr=0.97, n_fam=5, trades=100, years=20.0,
           failed=(), v2=False) -> list[dict]:
    """A pre-lockbox record in the gates' own words (qlab/research/gates.py), failing exactly the codes in `failed`."""
    def g(code, value, need):
        passed = None if (v2 and code == "G8") else code not in failed
        return {"gate": code, "name": code, "passed": passed, "value": value, "need": need, "note": ""}
    return [g("G0", 13, "decisions unchanged"),
            g("G1", f"{trades} trades, {years:.2f} years", ">= 60 trades and >= 10 years"),
            g("G2", f"mean {net:.2f}%/yr, t = {t:.2f}",
              "mean > 0 (v2: no t-hurdle)" if v2 else f"mean > 0 and t >= {hurdle:.1f}"),
            g("G3", f"p = {p:.4f} (same trades, shifted in time)", "p <= 0.05"),
            g("G4", f"{net2x:.2f}%/yr at 2x costs", "> 0"),
            g("G5", "dev 1%, val 1%, 60% of years up, top year 20% of profit", "both periods > 0"),
            g("G8", f"alpha 1.00%/yr, t = {alpha_t:.2f}, beta [0.1]", "alpha t >= 2.0"),
            g("G9", f"{dsr:.3f} with {n_fam} trials in the family (0.500 against all 99 lab trials)", ">= 0.95")]


def _card(hid, gates, status="REJECTED", at="2026-12-01T10:00:00+00:00", lock=None, card_path=None, family="fam"):
    """The rows of one made-up gates card: its hypothesis, its last status, its verdict(s)."""
    rows = {"hypotheses": [{"id": hid, "family": family, "status": status, "card_path": card_path,
                            "created_at": at}],
            "status_history": [{"hyp_id": hid, "status": status, "reason": "failed by the gates", "at": at}],
            "verdicts": [{"hyp_id": hid, "stage": "pre_lockbox", "gates": gates}]}
    if lock is not None:
        rows["verdicts"].append({"hyp_id": hid, "stage": "lockbox", "gates": lock})
    return rows


def _merge(*parts: dict) -> dict:
    out: dict = {}
    for p in parts:
        for k, v in p.items():
            out.setdefault(k, []).extend(v)
    return out


def _v2_cards(root: Path) -> None:
    """The three gates v2 card files (read only inputs), where classify looks for their t hurdle."""
    (root / "research" / "hypotheses").mkdir(parents=True, exist_ok=True)
    for name in V2_CARDS.values():
        shutil.copy(ROOT / "research" / "hypotheses" / name, root / "research" / "hypotheses" / name)


@pytest.fixture
def fixture_db(tmp_path) -> Path:
    return _build(tmp_path / "fixture.db", _fixture())


@pytest.fixture
def home(tmp_path, monkeypatch) -> Path:
    """A lab folder with none of the memory's shared files; config.ROOT points at it."""
    root = tmp_path / "lab"
    (root / "research" / "memory").mkdir(parents=True)
    (root / "research" / "bank").mkdir(parents=True)
    monkeypatch.setattr(config, "ROOT", root)
    return root


LIQ_SR = [0.01, 0.04, -0.02]          # made-up trial Sharpes: the fixture holds no family trials (classify reads none)


@pytest.fixture
def bars_db(tmp_path) -> Path:
    """The fixture's ledger plus a few made-up family trials, so that G9's table has rows besides a new family's."""
    fx = _fixture()
    extra = [{"hyp_id": "H017", "family": "liquidity_provision", "kind": "baseline", "label": "baseline",
              "metrics": {"sr_daily": s}} for s in LIQ_SR]
    extra.append({"hyp_id": "H039", "family": "carry", "kind": "baseline", "label": "baseline",
                  "metrics": {"sr_daily": 0.02}})
    return _build(tmp_path / "bars.db", {**{k: fx[k] for k in ("hypotheses", "status_history", "verdicts")},
                                         "trials": fx["trials"] + extra})


# ------------------------------------------------------------------ A1: the fixture and the 67 groups
def test_the_fixture_holds_only_the_rows_classify_reads():
    fx = _fixture()
    ids = {h["id"] for h in fx["hypotheses"]}
    assert len(fx["hypotheses"]) == 67 and len(ids) == 67
    assert {h["status"] for h in fx["hypotheses"]} == {"REJECTED", "FAILED_FINAL"}
    assert all(set(h) == {"id", "family", "status", "card_path", "created_at"} for h in fx["hypotheses"])
    assert [s["hyp_id"] for s in fx["status_history"]] == [h["id"] for h in fx["hypotheses"]]      # the last one each
    assert all(set(s) == {"id", "hyp_id", "status", "reason", "at"} for s in fx["status_history"])
    assert {v["stage"] for v in fx["verdicts"]} == {"pre_lockbox", "lockbox"}
    pairs = [(v["hyp_id"], v["stage"]) for v in fx["verdicts"]]
    assert len(pairs) == len(set(pairs)) and {h for h, _ in pairs} <= ids                       # the last one each
    judged = {h for h, s in pairs if s == "pre_lockbox"}
    assert len(judged) == 39 and pairs.count(("H005", "lockbox")) == 1 and len(pairs) == 40
    assert {t["hyp_id"] for t in fx["trials"]} == ids - judged and len(fx["trials"]) == 28      # league and bank only
    assert all(set(t) == {"id", "hyp_id", "kind", "label", "metrics"} for t in fx["trials"])


def test_the_fixture_gives_the_memos_counts_and_every_cards_group(fixture_db):
    cards = _classify(fixture_db)
    c = failures.counts(cards)
    assert c["group"] == {"no_edge": 23, "costs": 6, "twins": 28, "power": 8, "market": 1, "g9": 1, "other": 0}
    assert c["where"] == {"backtest": 62, "held-back years": 4, "fresh stocks": 1}
    assert c["status"] == {"REJECTED": 64, "FAILED_FINAL": 3} and c["total"] == 67
    ref = _csv()
    assert [r["id"] for r in cards] == [r["id"] for r in ref]          # created_at, then id: the reference's order
    for got, want in zip(cards, ref):
        assert got["group"] == LABEL.get(want["why (fixed order)"], want["why (fixed order)"]), got["id"]
        assert got["group_words"] == failures.GROUP_WORDS[got["group"]]
        assert (got["family"], got["status"], got["where"], got["look"]) == (
            want["family"], want["status"], want["where it failed"], want["the look"]), got["id"]
        assert got["near_miss"] == want["near_miss"] and "; ".join(got["failed"]) == want["failed tests"]
        assert got["ledger_reason"] == want["ledger_reason"] and got["note"] == ""
        assert ("" if got["twins_fail"] is None else str(got["twins_fail"])) == want["below median twin (lockbox L2)"]
        for col, key in CSV_NUMBERS.items():                           # the memo rounds to three decimals
            if want[col] == "":
                assert got[key] is None, (got["id"], key)
            else:
                assert got[key] == pytest.approx(float(want[col]), abs=5.01e-4), (got["id"], key)


def test_every_field_the_spec_names_is_there():
    words = {"no_edge": "no edge at all", "costs": "costs ate a clear edge",
             "twins": "no better than its coin-flip twins", "power": "too little data to tell",
             "market": "mostly market exposure", "g9": "G9's trial count alone", "other": "other"}
    assert failures.GROUP_WORDS == words and failures.GROUPS == tuple(words)
    assert failures.WHERE == ("backtest", "held-back years", "fresh stocks")


def test_each_card_is_judged_at_the_look_where_it_failed(fixture_db):
    cards = {r["id"]: r for r in _classify(fixture_db)}
    held = {k for k, r in cards.items() if r["where"] == "held-back years"}
    assert held == {"H005", "D06", "D08", "D09"} and cards["R001"]["where"] == "fresh stocks"
    h005 = cards["H005"]       # passed every pre-lockbox gate: judged on its lockbox numbers, costs from the pre run
    assert h005["look"] == "lockbox (2022 on)" and h005["failed"] == ["L1", "L2"]
    assert h005["net"] == -0.21 and h005["years"] == 4.87 and h005["twins_fail"] is True
    assert h005["hurdle"] is None and h005["dsr"] is None and h005["twin_p"] is None
    assert h005["gross"] == pytest.approx(-0.21 + (1.84 - 1.61)) and h005["group"] == "no_edge"
    assert cards["D09"]["look"] == "league final (2022 on)" and cards["D09"]["hurdle"] == 3.0
    assert cards["L08"]["look"] == "league round 2 (2020-21)"
    assert cards["L08"]["years"] == pytest.approx(1.996, abs=1e-3)
    assert cards["R001"]["look"] == "bank bar, ranks 201-400" and cards["R001"]["hurdle"] == 3.0
    assert cards["H039"]["failed"] == ["G1", "G3", "G8", "G9"] and cards["H039"]["g1_ok"] is False


def test_v2_cards_take_their_hurdle_from_the_card_file(fixture_db, tmp_path):
    cards = {r["id"]: r for r in _classify(fixture_db)}
    assert {h: cards[h]["hurdle"] for h in V2_CARDS} == {"H042": 3.0, "H043": 3.0, "H044": 2.0}
    root = tmp_path / "elsewhere"                      # the card files are not there: those three cannot be judged
    (root / "research" / "hypotheses").mkdir(parents=True)
    for h in ("H042", "H043"):
        shutil.copy(ROOT / "research" / "hypotheses" / V2_CARDS[h], root / "research" / "hypotheses" / V2_CARDS[h])
    moved = {r["id"]: r for r in _classify(fixture_db, root)}
    assert moved["H042"]["group"] == "twins" and moved["H043"]["group"] == "no_edge"
    assert moved["H044"]["group"] == "other" and "could not be read" in moved["H044"]["note"]
    assert moved["H044"]["where"] == "backtest" and moved["H044"]["net"] is None
    assert {k: v["group"] for k, v in moved.items() if k != "H044"} == {k: v["group"] for k, v in cards.items()
                                                                       if k != "H044"}


# ------------------------------------------------------------------ A1: the fixed order and bad rows, on made-up cards
def test_a_card_goes_in_the_first_group_whose_question_it_fails(tmp_path):
    lock_l2 = [{"gate": "L1", "passed": True, "value": "1.50%/yr (t = 1.10) over 4.87 years", "need": "> 0"},
               {"gate": "L2", "passed": False, "value": "better than 40% of twins", "need": ">= 50%"},
               {"gate": "L3", "passed": True, "value": "5% vs 6% before", "need": "<= 1.5x"}]
    rows = _merge(
        _card("H901", _gates(net=-1.0, net2x=-1.5, p=0.5, failed=("G2", "G3", "G4", "G9"))),   # a loss before costs
        _card("H902", _gates(net=0.5, net2x=-1.0, t=0.5, p=0.4, failed=("G2", "G3", "G4"))),   # t before costs ~2.0
        _card("H903", _gates(p=0.30, failed=("G3", "G9"))),
        _card("H904", _gates(t=1.5, failed=("G2", "G8", "G9"), alpha_t=1.0)),
        _card("H905", _gates(trades=7, failed=("G1", "G9"))),
        _card("H906", _gates(alpha_t=1.0, failed=("G8", "G9"))),
        _card("H907", _gates(dsr=0.945, failed=("G9",))),
        _card("H908", _gates(failed=("G5",))),
        _card("H909", _gates(t=3.5, alpha_t=1.0, failed=("G9",), v2=True), card_path="h909.md"),   # v2: G8 reported
        _card("H910", _gates(net=3.0, net2x=2.5, t=3.1, p=0.07, failed=("G3",))),
        _card("H911", _gates(), lock=lock_l2))
    root = tmp_path / "lab"
    root.mkdir()
    (root / "h909.md").write_text("---\nid: H909\nt_hurdle: 3.0\ngates: v2\n---\n")
    got = {r["id"]: r for r in _classify(_build(tmp_path / "order.db", rows), root)}
    assert {k: r["group"] for k, r in got.items()} == {
        "H901": "no_edge", "H902": "costs", "H903": "twins", "H904": "power", "H905": "power", "H906": "market",
        "H907": "g9", "H908": "other", "H909": "g9", "H910": "twins", "H911": "twins"}
    assert got["H902"]["t_gross"] == pytest.approx(2.0)
    assert got["H908"]["note"] == "none of the six questions fits: its record shows failed G5"
    assert got["H909"]["hurdle"] == 3.0 and got["H909"]["near_miss"] == ""
    assert got["H907"]["near_miss"] == "DSR 0.945" and got["H910"]["near_miss"] == "twins p 0.070"
    assert got["H911"]["where"] == "held-back years" and got["H911"]["twins_fail"] is True
    assert got["H911"]["gross"] == pytest.approx(2.0) and got["H911"]["net2x"] == pytest.approx(1.0)
    assert all(r["where"] == "backtest" for k, r in got.items() if k != "H911")


def test_the_last_verdict_and_the_last_status_decide(tmp_path):
    """Order by row id, as the ledger appends: a rerun's verdict replaces the first, even with an older clock."""
    rows = _card("H920", _gates(p=0.30, failed=("G3",)), at="2026-12-10T00:00:00+00:00")
    rows["verdicts"] = [{"id": 1, "hyp_id": "H920", "stage": "pre_lockbox",
                         "gates": _gates(net=float("nan"), failed=("G2", "G9"))},
                        {"id": 2, "hyp_id": "H920", "stage": "pre_lockbox", "gates": _gates(t=1.5, failed=("G2",))}]
    rows["status_history"] = [{"id": 1, "hyp_id": "H920", "status": "CARD", "reason": "card registered",
                               "at": "2026-12-12T00:00:00+00:00"},
                              {"id": 2, "hyp_id": "H920", "status": "REJECTED", "reason": "failed G2",
                               "at": "2026-12-11T00:00:00+00:00"}]
    (r,) = _classify(_build(tmp_path / "last.db", rows))
    assert r["group"] == "power" and r["t"] == 1.5 and r["ledger_reason"] == "failed G2"
    assert r["decided_at"] == "2026-12-11T00:00:00+00:00"


def test_a_card_whose_numbers_cannot_be_read_is_other_with_a_note(tmp_path):
    league = {"hypotheses": [{"id": "L901", "family": "fam", "status": "REJECTED", "card_path": None,
                              "created_at": "2026-11-29T00:00:00+00:00"},
                             {"id": "L902", "family": "fam", "status": "REJECTED", "card_path": None,
                              "created_at": "2026-11-29T00:00:00+00:00"}],
              "status_history": [{"hyp_id": h, "status": "REJECTED", "at": "2026-11-29T00:00:00+00:00",
                                  "reason": "league 1 round 1: failed beat its coin-flip twins"}
                                 for h in ("L901", "L902")],
              "trials": [{"hyp_id": "L902", "kind": "league1_r1_baseline", "label": "baseline",
                          "metrics": '{"mean_excess_annual": 0.02, "cost_annual": 0.01, "mean_at_double_cost": 0.01, '
                                     '"t_hac": NaN, "twin_p": 0.5, "first": "2016-01-04", "last": "2019-12-31"}'}]}
    rows = _merge(_card("H930", _gates(net=float("nan"), failed=("G2", "G9"))),          # "mean nan%/yr"
                  _card("H931", "this is not JSON"),
                  _card("H932", _gates(failed=("G9",), v2=True), card_path="research/hypotheses/H932-gone.md"),
                  _card("H933", _gates(dsr=0.5, failed=("G9",))),                          # a good card beside them
                  league)
    got = {r["id"]: r for r in _classify(_build(tmp_path / "bad.db", rows), tmp_path)}
    assert got["H933"]["group"] == "g9" and got["H933"]["note"] == ""
    for hid in ("H930", "H931", "H932", "L901", "L902"):
        r = got[hid]
        assert r["group"] == "other" and r["group_words"] == "other", hid
        assert r["note"].startswith("its numbers could not be read"), hid
        assert r["where"] in failures.WHERE and r["net"] is None and r["near_miss"] == "", hid
    assert "not in the ledger" in got["L901"]["note"] and "t is nan" in got["L902"]["note"]
    assert got["L901"]["look"] == "league round 1 (2016-19)" and got["H931"]["look"] == "pre-lockbox gates"


def test_a_ledger_with_no_failed_cards_gives_none_everywhere(tmp_path, home):
    rows = _card("H004", _gates(), status="SHADOW")
    db = _build(tmp_path / "none.db", rows)
    assert _classify(db) == []
    text = failures.failures_text([])
    assert "0 failed cards" in text and "  none" in text
    con = _ro(db)
    try:
        page = failures.scorecard(con, since=date(2026, 12, 9), today=date(2026, 12, 16))
        fams = failures.family_bars(con)
    finally:
        con.close()
    assert page.split("## All weeks\n\n")[1].startswith("none\n")
    assert page.split("## Since 2026-12-09\n\n")[1].startswith("none\n")
    assert [r["family"] for r in fams] == ["(a new family)"]


# ------------------------------------------------------------------ A2: G9's bar
def test_g9_bar_is_where_the_lab_s_deflated_sharpe_ratio_reaches_g9(tmp_path):
    def normal_sample(sessions, sharpe_per_session):
        z = sps.norm.ppf((np.arange(sessions) + 0.5) / sessions)
        return sharpe_per_session + (z - z.mean()) / z.std(ddof=1)
    spread = list(np.random.default_rng(1).normal(0.02, 0.05, 67))
    for sessions, n, srs in ((5040, 5, []), (7270, 72, spread), (1259, 24, [0.01, 0.03, -0.02, 0.05])):
        bar = failures.g9_bar(sessions, n, srs)
        dsr = [stats.dsr(normal_sample(sessions, bar * k / math.sqrt(252)), n, srs or None) for k in (0.99, 1, 1.01)]
        assert dsr[0] < 0.95 <= dsr[2] and dsr[1] == pytest.approx(0.95, abs=0.002)
    with pytest.raises(ValueError):
        failures.g9_bar(1, 5, [])


def test_g9_bar_from_the_count_alone_matches_the_memo():
    """The bottom table of g9_bars.out.txt needs no ledger: the spread at chance level."""
    text = (DRAFTS / "g9_bars.out.txt").read_text()
    found = re.findall(r"(\d+) trials: funds 20y ([\d.]+), funds 29y ([\d.]+), stocks 5y ([\d.]+)", text)
    assert len(found) == 6
    for n, f20, f29, s5 in found:
        assert failures.g9_bar(5040, int(n), []) == pytest.approx(float(f20), abs=0.0051)
        assert failures.g9_bar(7270, int(n), []) == pytest.approx(float(f29), abs=0.0051)
        assert failures.g9_bar(1259, int(n), []) == pytest.approx(float(s5), abs=0.0051)
    assert failures.g9_bar(7270, failures.NEW_CARD_TRIALS, []) == pytest.approx(0.53, abs=0.01)   # a new family


def test_family_bars_count_trials_as_g9_does(tmp_path):
    srs = [0.01, 0.05, -0.03, 0.08]
    trials = [{"hyp_id": "H950", "family": "alpha", "kind": "baseline", "label": "baseline",
               "metrics": {"sr_daily": s}} for s in srs]
    trials += [{"hyp_id": "H950", "family": "alpha", "kind": "smoke", "label": "smoke", "metrics": {"note": "x"}},
               {"hyp_id": "H950", "family": "alpha", "kind": "lockbox", "label": "lockbox",
                "metrics": {"sr_daily": 9.0}},
               {"hyp_id": "H951", "family": "beta", "kind": "baseline", "label": "baseline",
                "metrics": {"sr_daily": 0.0}}]
    hyps = [{"id": h, "family": f, "status": "REJECTED", "created_at": "x"} for h, f in
            (("H950", "alpha"), ("H952", "alpha"), ("H951", "beta"))]
    con = _ro(_build(tmp_path / "fam.db", {"hypotheses": hyps, "trials": trials}))
    try:
        rows = failures.family_bars(con, {"w": 1259})
    finally:
        con.close()
    assert [r["family"] for r in rows] == ["alpha", "beta", "(a new family)"]
    alpha, beta, new = rows
    assert (alpha["trials"], alpha["cards"], beta["trials"], beta["cards"]) == (5, 2, 1, 1)      # no lockbox look
    assert alpha["bars"]["w"] == pytest.approx(failures.g9_bar(1259, 5 + 5, srs))               # smoke: counted, no SR
    assert alpha["set_by_spread"] is True and beta["set_by_spread"] is False
    assert new["bars"]["w"] == pytest.approx(failures.g9_bar(1259, 5, [])) and new["trials"] == 0


# ------------------------------------------------------------------ the ledger copy (skipped when it is not here)
@pytest.mark.skipif(not COPY.is_file(), reason="QLAB_LEDGER_COPY does not name the ledger copy of 2026-12-16")
def test_on_the_ledger_copy_the_fixture_is_exact_and_g9_s_bars_match_the_memo():
    con = _ro(COPY)
    try:
        assert _parsed(failures.read_rows(con)) == _parsed(_fixture())       # the fixture is what classify reads
        cards = failures.classify(con)
        rows = {r["family"]: r for r in failures.family_bars(con)}
    finally:
        con.close()
    assert [LABEL.get(r["why (fixed order)"], r["why (fixed order)"]) for r in _csv()] == [r["group"] for r in cards]
    table = [ln for ln in (DRAFTS / "g9_bars.out.txt").read_text().splitlines() if ln.count("|") == 4][1:]
    assert len(table) == 19 and len(rows) == 19
    for ln in table:
        head, s5, f20, f29, spread = [x.strip() for x in ln.split("|")]
        fam, trials, n_cards = head.rsplit(None, 2)
        r = rows[fam]
        assert (r["trials"], r["cards"]) == (int(trials), int(n_cards)), fam
        for name, want in (("stocks 5y", s5), ("funds 20y", f20), ("funds 29y", f29)):
            assert r["bars"][name] == pytest.approx(float(want), abs=0.01), (fam, name)
        assert r["set_by_spread"] == (spread == "yes"), fam
    assert rows["liquidity_provision"]["bars"]["funds 29y"] == pytest.approx(2.24, abs=0.01)
    assert rows["(a new family)"]["bars"]["funds 29y"] == pytest.approx(0.53, abs=0.01)


# ------------------------------------------------------------------ A3: the commands
def test_memory_failures_lists_since_a_date_and_keeps_the_counts_all_time(fixture_db, home, capsys):
    _v2_cards(home)
    assert cli.main(["memory", "failures", "--ledger", str(fixture_db)]) == 0
    out = capsys.readouterr().out
    assert out.startswith("PAPER research.") and "67 failed cards (REJECTED 64, FAILED_FINAL 3)" in out
    for words, n in (("no edge at all", 23), ("costs ate a clear edge", 6), ("no better than its coin-flip twins", 28),
                     ("too little data to tell", 8), ("mostly market exposure", 1), ("G9's trial count alone", 1),
                     ("backtest", 62), ("held-back years", 4), ("fresh stocks", 1)):
        assert re.search(rf"^  {re.escape(words)} +{n}$", out, re.M), words
    listed = re.findall(r"^  ([HLDSR]\d{2,3}) ", out, re.M)
    assert len(listed) == 67 and listed[0] == "H001"
    assert cli.main(["memory", "failures", "--ledger", str(fixture_db), "--since", "2026-12-12"]) == 0
    out = capsys.readouterr().out
    assert re.findall(r"^  ([HLDSR]\d{2,3}) ", out, re.M) == ["H039", "H041", "H042", "H043", "H044"]
    assert "5 of 67. The counts above stay all-time." in out and re.search(r"^  no edge at all +23$", out, re.M)
    h044 = next(ln for ln in out.splitlines() if ln.startswith("  H044"))
    assert "no better than its coin-flip twins" in h044 and "twins p 0.077" in h044 and "t +2.55 vs 2.0" in h044


def test_memory_families_shows_each_meaning_when_the_file_exists(bars_db, home, tmp_path, capsys, monkeypatch):
    assert cli.main(["memory", "families", "--ledger", str(bars_db)]) == 0
    out = capsys.readouterr().out
    assert "(a new family)" in out and "research/memory/families.yaml is not there" in out and "means:" not in out
    assert [ln.split()[0] for ln in out.splitlines() if ln.count("|") == 4][1:] == [
        "carry", "liquidity_provision", "(a"]
    (home / "research" / "memory" / "families.yaml").write_text(
        "families:\n  - id: liquidity_provision\n    means: someone pays to trade now; the rule is paid to wait\n")
    assert cli.main(["memory", "families", "--ledger", str(bars_db)]) == 0
    out = capsys.readouterr().out
    lines = out.splitlines()
    i = next(k for k, ln in enumerate(lines) if ln.startswith("liquidity_provision"))
    assert lines[i + 1] == "    means: someone pays to trade now; the rule is paid to wait"
    assert "is not there" not in out
    elsewhere = tmp_path / "families.yaml"                  # budget's constant moved by a caller is used as it is
    elsewhere.write_text("families:\n  - id: carry\n    means: the slope pays for waiting\n")
    monkeypatch.setattr(budget, "FAMILIES_FILE", elsewhere)
    assert failures.family_meanings() == {"carry": "the slope pays for waiting"}


def _files(root: Path, today: date) -> None:
    """The three shared files, as parts B and D and the critic write them."""
    (root / "research" / "memory" / "not-judgeable.yaml").write_text(
        "refused:\n"
        "  - date: '2026-12-01'\n    card: research/drafts/old.md\n    family: carry\n    p_all: 0.2\n"
        "    reason: too few years\n"
        "  - date: '2026-12-15'\n    card: research/drafts/new.md\n    family: lead_lag\n    p_all: 0.31\n"
        "    reason: G9's bar is above what the published edge can reach\n")
    (root / "research" / "bank" / "checkpoints.yaml").write_text(
        "bots:\n"
        "  - id: soon_bot\n    plan: research/bank/x.md\n    first_live_session: '2026-12-21'\n    look_every: 10\n"
        "  - id: far_bot\n    plan: research/bank/y.md\n    first_live_session: '2026-11-30'\n    look_every: 252\n"
        "    proven_p: 0.005\n"
        "  - id: O01\n    plan: docs/OPTIONS-BOT.md\n")
    (root / "research" / "memory" / "lessons.yaml").write_text(
        "lessons:\n"
        "  - id: botA\n    date: '2026-12-04'\n    source: review-1\n    text: 'Weekly critic: above its range.'\n"
        "  - id: botA\n    date: '2026-12-05'\n    source: owner\n    text: 'Answer: the SPY rally, checked.'\n"
        "  - id: botA\n    date: '2026-12-11'\n    source: review-2\n    text: 'Weekly critic: above its range.'\n"
        "  - id: botB\n    date: '2026-12-11'\n    source: review-2\n    text: 'Weekly critic: below its range.'\n"
        "  - id: botB\n    date: '2026-12-11'\n    source: owner\n    text: 'Answer: a data fault, fixed.'\n"
        "  - id: botC\n    date: '2026-12-11'\n    source: x\n    text: 'An ordinary lesson.'\n")


def test_the_scorecard_has_six_sections_in_order_and_reads_its_files(bars_db, home):
    _v2_cards(home)
    con = _ro(bars_db)
    try:
        bare = failures.scorecard(con, since=date(2026, 12, 12), today=date(2026, 12, 16))
        _files(home, date(2026, 12, 16))
        before = (bars_db.read_bytes(), (home / "research" / "bank" / "checkpoints.yaml").read_text())
        full = failures.scorecard(con, since=date(2026, 12, 12), today=date(2027, 1, 5))   # soon_bot's checkpoint 1
    finally:
        con.close()
    heads = ["## Since 2026-12-12", "## All weeks", "## G9's bar for a new card", "## Ideas the power check refused",
             "## Live checkpoints", "## Critic flags without an answer"]
    for page in (bare, full):
        assert [ln for ln in page.splitlines() if ln.startswith("## ")] == heads
    assert "research/memory/not-judgeable.yaml is missing" in bare
    assert "research/bank/checkpoints.yaml is missing" in bare
    assert bare.split("## Critic flags without an answer\n\n")[1].startswith("none\n")
    since = full.split("## Since 2026-12-12\n\n")[1].split("\n\n")[0].splitlines()
    assert [ln.split()[1] for ln in since] == ["H039", "H041", "H042", "H043", "H044"]
    assert "H044 (calendar_behavioural, REJECTED 2026-12-13): no better than its coin-flip twins" in since[-1]
    assert "near miss: twins p 0.077" in since[-1]
    assert "| no edge at all | 23 |" in full and "| held-back years | 4 |" in full
    bars = full.split("## G9's bar for a new card")[1].split("## Ideas")[0]
    assert "| Family | Trials | Cards | funds 20y | stocks 5y |" in bars and "funds 29y" not in bars
    n_liq = sum(h["family"] == "liquidity_provision" for h in _fixture()["hypotheses"])
    b20, b5 = (failures.g9_bar(n, 3 + 5, LIQ_SR) for n in (5040, 1259))
    assert f"| liquidity_provision | 3 | {n_liq} | {b20:.2f} | {b5:.2f} |" in bars
    assert "| (a new family) | 0 | 0 | 0.63 | 1.27 |" in bars and "| carry | 1 | 1 |" in bars
    refused = full.split("## Ideas the power check refused\n\n")[1].split("\n## ")[0]
    assert "research/drafts/new.md" in refused and "research/drafts/old.md" not in refused
    assert "1 since 2026-12-12, 2 in the register in all." in refused
    cps = full.split("## Live checkpoints\n\n")[1].split("\n## ")[0]
    # 2026-12-21 is session 1; 12-24 (early close) counts; 12-25 and 2027-01-01 are holidays: session 10 is 01-05
    assert "- soon_bot: 10 sessions so far; checkpoint 1 at session 10, 2027-01-05 (REACHED today) **SOON**" in cps
    assert "- far_bot: 25 sessions so far; checkpoint 1 at session 252, 2027-11-30 (in 227 sessions)" in cps
    assert "far_bot" in cps and "**SOON**" not in cps.split("far_bot")[1].splitlines()[0]
    assert "- O01: its checkpoints are in its own plan (docs/OPTIONS-BOT.md)" in cps
    assert "nothing changes by itself" in cps
    flags = full.split("## Critic flags without an answer\n\n")[1].splitlines()
    assert [ln for ln in flags if ln.startswith("- ")] == [
        "- botA (2026-12-11, review-2): Weekly critic: above its range."]
    assert (bars_db.read_bytes(), (home / "research" / "bank" / "checkpoints.yaml").read_text()) == before


def test_a_shared_file_that_cannot_be_read_is_named_and_the_page_still_renders(fixture_db, home, capsys):
    (home / "research" / "memory" / "not-judgeable.yaml").write_text("- a list, not a register\n")
    (home / "research" / "bank" / "checkpoints.yaml").write_text(
        "bots:\n  - id: x\n    first_live_session: 'soon'\n    look_every: 252\n")
    (home / "research" / "memory" / "families.yaml").write_text("families: {liquidity_provision: x}\n")
    con = _ro(fixture_db)
    try:
        page = failures.scorecard(con, since=date(2026, 12, 12), today=date(2026, 12, 16))
    finally:
        con.close()
    assert ("research/memory/not-judgeable.yaml could not be read (ValueError: not-judgeable.yaml does not hold a "
            "`refused:` list).") in page
    (line,) = [ln for ln in page.splitlines() if ln.startswith("research/bank/checkpoints.yaml could not be read (")]
    assert "soon" in line          # the critic's schedule (critic.checkpoints) names the date it cannot read
    assert len([ln for ln in page.splitlines() if ln.startswith("## ")]) == 6
    assert cli.main(["memory", "families", "--ledger", str(fixture_db)]) == 0
    out = capsys.readouterr().out
    assert out.startswith("research/memory/families.yaml could not be read (ValueError: families.yaml does not hold "
                          "a `families:` list)\nPAPER research.") and "is not there" not in out


def test_a_checkpoint_ten_sessions_away_is_flagged_and_eleven_is_not(home):
    (home / "research" / "bank" / "checkpoints.yaml").write_text(
        "bots:\n  - id: bot\n    first_live_session: '2026-12-21'\n    look_every: 10\n")
    (row,) = failures.checkpoint_rows(date(2026, 12, 18))          # a Friday before the first session
    assert (row["sessions_so_far"], row["due_in"], row["soon"], row["date"]) == (0, 10, True, "2027-01-05")
    (home / "research" / "bank" / "checkpoints.yaml").write_text(
        "bots:\n  - id: bot\n    first_live_session: '2026-12-21'\n    look_every: 11\n")
    (row,) = failures.checkpoint_rows(date(2026, 12, 18))
    assert (row["due_in"], row["soon"], row["date"]) == (11, False, "2027-01-06")
    (row,) = failures.checkpoint_rows(date(2026, 12, 25))          # Christmas: no session, nothing counted for it
    assert row["sessions_so_far"] == 4


def test_scorecard_writes_its_page_and_starts_seven_days_back(fixture_db, home, tmp_path, capsys):
    target = tmp_path / "out" / "scorecard.md"
    first = date.today()
    assert cli.main(["memory", "scorecard", "--ledger", str(fixture_db), "--write", str(target)]) == 0
    last = date.today()
    assert capsys.readouterr().out.strip() == f"scorecard written to {target}"
    page = target.read_text()
    assert page.startswith("# Scorecard, ") and "(PAPER research)" in page.splitlines()[0]
    assert any(f"## Since {(d - timedelta(days=7)).isoformat()}" in page for d in (first, last))
    assert cli.main(["memory", "scorecard", "--ledger", str(fixture_db), "--since", "2026-12-12"]) == 0
    assert "## Since 2026-12-12" in capsys.readouterr().out


def test_the_commands_never_write_the_ledger_and_refuse_a_missing_one(fixture_db, home, tmp_path, capsys):
    def state():
        return fixture_db.read_bytes(), fixture_db.stat().st_mtime_ns, sorted(p.name for p in fixture_db.parent.iterdir())
    before = state()
    for action in ("failures", "families", "scorecard"):
        assert cli.main(["memory", action, "--ledger", str(fixture_db)]) == 0
    assert state() == before                                       # no byte, no clock, no journal file
    capsys.readouterr()
    gone = tmp_path / "no-such" / "lab.db"
    for action in ("failures", "families", "scorecard"):
        assert cli.main(["memory", action, "--ledger", str(gone)]) == 1
        assert capsys.readouterr().out.startswith(f"refused: no research ledger at {gone}")
    assert not gone.parent.exists()
    with pytest.raises(SystemExit):
        cli.main(["memory", "failures", "--since", "12-01"])


# ------------------------------------------------------------------ A4: the registry's Why (group) column
def _registry_home(tmp_path, monkeypatch) -> tuple[Path, Path]:
    fx = _fixture()
    keep = {"H001", "H005", "H044", "D09", "R001"}
    rows = {"hypotheses": [dict(h, title=f"Rule {h['id']}") for h in fx["hypotheses"] if h["id"] in keep]}
    rows.update({k: [r for r in fx[k] if r["hyp_id"] in keep] for k in ("status_history", "verdicts", "trials")})
    rows["hypotheses"] += [{"id": "H004", "title": "Lean against month-end", "family": "rebalancing_flows",
                            "status": "SHADOW", "card_path": None, "created_at": "2026-11-21T00:00:00+00:00"},
                           {"id": "H045", "title": "A new card", "family": "carry", "status": "CARD",
                            "card_path": None, "created_at": "2026-12-17T00:00:00+00:00"}]
    rows["status_history"] += [{"id": 900, "hyp_id": "H004", "status": "SHADOW", "reason": "promoted to shadow",
                                "at": "2026-11-23T00:00:00+00:00"}]
    rows["lockbox_access"] = ["H005"]
    root = tmp_path / "lab"
    (root / "research" / "hypotheses").mkdir(parents=True)
    shutil.copy(ROOT / "research" / "hypotheses" / V2_CARDS["H044"], root / "research" / "hypotheses")
    db = _build(tmp_path / "registry.db", rows)
    monkeypatch.setattr(config, "ROOT", root)
    monkeypatch.setattr(config, "DB_PATH", db)
    monkeypatch.setattr(config, "ensure_dirs", lambda: None)
    monkeypatch.setattr(cli, "_register", lambda: [])               # the real cards stay out of the made-up ledger
    return root, db


def test_research_status_adds_the_why_column_and_keeps_the_rest(tmp_path, monkeypatch, capsys):
    root, _ = _registry_home(tmp_path, monkeypatch)
    assert cli.main(["research", "status"]) == 0
    words = {"H001": "costs ate a clear edge", "H005": "no edge at all", "H044": "no better than its coin-flip twins",
             "D09": "no better than its coin-flip twins", "R001": "no better than its coin-flip twins"}
    fx = {h["id"]: h for h in _fixture()["hypotheses"]}
    last = {s["hyp_id"]: s["reason"] for s in _fixture()["status_history"]}
    rows = [(hid, f"Rule {hid}", fx[hid]["family"], fx[hid]["status"], last[hid]) for hid in words]
    rows += [("H004", "Lean against month-end", "rebalancing_flows", "SHADOW", "promoted to shadow"),
             ("H045", "A new card", "carry", "CARD", "")]
    want = ["# Strategy registry", "", "Generated from the ledger by `qlab research status`. Do not edit by hand.", "",
            "| Id | Hypothesis | Family | Status | Decided by | Why (group) |", "|---|---|---|---|---|---|"]
    want += [f"| {i} | {t} | {f} | {s} | {r} | {words.get(i, '')} |" for i, t, f, s, r in sorted(rows)]
    want += ["", "Trials recorded so far: 2 (every backtest run counts).", "Lockbox looks used: 1."]
    assert (root / "STRATEGY_REGISTRY.md").read_text() == "\n".join(want) + "\n"
    printed = capsys.readouterr().out.splitlines()
    assert printed[-len(rows):] == [f"  {i}  {s:26s} {t}" for i, t, f, s, r in sorted(rows)]   # console as before


def test_research_status_writes_the_registry_even_when_groups_cannot_be_read(tmp_path, monkeypatch):
    root, _ = _registry_home(tmp_path, monkeypatch)

    def broken(*a, **k):
        raise sqlite3.OperationalError("database is locked")
    monkeypatch.setattr(failures, "words_by_id", broken)
    assert cli.main(["research", "status"]) == 0
    text = (root / "STRATEGY_REGISTRY.md").read_text()
    assert "| H001 | Rule H001 | overnight_risk_transfer | REJECTED | failed G2, G4, G5, G7, G8, G9 |  |" in text
    assert text.endswith("The Why (group) column could not be filled: OperationalError: database is locked.\n")
