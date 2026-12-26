"""The research loop's memory, market regimes and weekly critic (research/memory/README.md): the memory answers
"have we tried this?" from what the lab already records, never opens a lockbox, and keeps lessons append-only; a
regime label never uses later prices; the critic judges a bot against its own backtest and never changes it."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from qlab import config
from qlab.research import critic, ledger, memory, regime

ROOT = Path(__file__).resolve().parents[1]


# ------------------------------------------------------------------ regimes
def _prices(seed: int = 1) -> pd.Series:
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("2015-01-01", periods=900)
    r = np.r_[rng.normal(0.0015, 0.006, 400),          # a calm rise (about 10% a year of volatility)
              rng.normal(-0.002, 0.006, 250),          # a calm slide
              rng.normal(0.0, 0.03, 50),               # a storm (about 48% a year)
              rng.normal(0.0, 0.006, 200)]             # sideways
    return pd.Series(100 * np.cumprod(1 + r), index=days)


def test_regime_labels_follow_the_written_rules_and_never_use_later_prices():
    close = _prices()
    lab = regime.label_sessions(close)
    assert set(lab.unique()) <= set(regime.LABELS) | {"unlabelled"}
    assert (lab.iloc[:199] == "unlabelled").all() and (lab.iloc[199:] != "unlabelled").all()
    assert (lab.iloc[300:400] == "trending_up").mean() > 0.8 and not (lab.iloc[200:650] == "high_vol").any()
    assert (lab.iloc[580:650] == "trending_down").mean() > 0.8
    assert (lab.iloc[670:700] == "high_vol").all()
    for k in (300, 520, 660, 800):                     # cutting the future off changes no earlier label
        assert regime.label_sessions(close.iloc[:k]).equals(lab.iloc[:k])


def test_a_result_is_split_by_regime_with_every_session_counted_once():
    close = _prices()
    lab = regime.label_sessions(close)
    rets = pd.Series(np.where(np.arange(len(close)) % 3 == 0, 0.0, 0.001), index=close.index)
    rows = regime.breakdown(rets, lab)
    assert sum(r["sessions"] for r in rows) == len(rets)
    assert sum(r["share"] for r in rows) == pytest.approx(1.0)
    up = next(r for r in rows if r["regime"] == "trending_up")
    assert up["up_days"] == 1.0 and up["mean_daily_bps"] > 0 and "after_market_annual" not in up
    assert regime.format_rows(rows)[0].split()[0] == "regime"
    # a rule that is only 1.5 times the market: rich in rising markets, nothing left after the market's move
    market = close.pct_change().fillna(0.0)
    noise = pd.Series(np.random.default_rng(2).normal(0, 0.0005, len(close)), index=close.index)
    levered = 1.5 * market + noise
    beta = regime.market_beta(levered, market)
    assert beta == pytest.approx(1.5, abs=0.02)
    rows = regime.breakdown(levered, lab, market, beta)
    up = next(r for r in rows if r["regime"] == "trending_up")
    assert up["annual"] > 0.2 and abs(up["after_market_annual"]) < 0.03
    assert "after the market" in regime.format_rows(rows)[0]
    assert regime.market_beta(levered.iloc[:30], market.iloc[:30]) is None          # too few sessions to say


# ------------------------------------------------------------------ memory
def _lab_db(path: Path) -> Path:
    con = sqlite3.connect(path)
    con.executescript(ledger.SCHEMA)
    rows = [("H001", "Hold SPY overnight only", "overnight_risk_transfer", "REJECTED", "research/hypotheses/H001-x.md"),
            ("H004", "Lean against month-end rebalancing", "rebalancing_flows", "SHADOW", "research/hypotheses/H004-x.md"),
            ("D09", "Buy the two stocks that fell most against their sector", "liquidity_provision", "FAILED_FINAL",
             "research/drafts/league-4/D09-x.md")]
    for hid, title, fam, status, card in rows:
        con.execute("INSERT INTO hypotheses (id, title, family, status, card_path, created_at, updated_at) "
                    "VALUES (?,?,?,?,?,?,?)", (hid, title, fam, status, card, "2026-11-01", "2026-11-01"))
        con.execute("INSERT INTO status_history (hyp_id, status, reason, at) VALUES (?,?,?,?)",
                    (hid, status, f"{hid} decided", "2026-11-02"))
    for hid, t in (("H001", 0.4), ("H001", 1.1), ("D09", 1.44)):
        con.execute("INSERT INTO trials (hyp_id, family, kind, label, strategy, params, data_until, data_fingerprint, "
                    "code_sha, card_sha, started_at, metrics) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (hid, "f", "prelock", "baseline", "s", "{}", "2021-12-31", "x", "c", "k", "2026-11-02",
                     json.dumps({"t_hac": t, "sharpe": t / 3})))
    con.execute("INSERT INTO lockbox_access (hyp_id, at, card_sha, code_sha) VALUES ('H004', '2026-11-10', 'k', 'c')")
    con.commit()
    con.close()
    return path


def _root(tmp_path: Path) -> Path:
    root = tmp_path / "lab"
    (root / "research" / "memory").mkdir(parents=True)
    (root / "research" / "hypotheses").mkdir(parents=True)
    (root / "research" / "hypotheses" / "H001-x.md").write_text("---\nid: H001\n---\nThe overnight premium in SPY.")
    (root / "research" / "bank").mkdir(parents=True)
    (root / "research" / "bank" / "bank.yaml").write_text(yaml.safe_dump({"entries": [
        {"id": "R001", "lane": "rule", "rule": "D09", "status": "idea", "one_change": "skip earnings weeks"}]}))
    (root / "research" / "memory" / "lessons.yaml").write_text(
        "lessons:\n  - id: D09\n    date: '2026-11-30'\n    source: the final\n    text: mostly market exposure\n")
    return root


def test_the_memory_answers_have_we_tried_this(tmp_path):
    db, root = _lab_db(tmp_path / "lab.db"), _root(tmp_path)
    recs = {r["id"]: r for r in memory.records(db, root)}
    assert recs["H001"]["trials"] == 2 and recs["H001"]["best_t"] == pytest.approx(1.1)
    assert recs["H004"]["lockbox"] == "2026-11-10" and recs["H001"]["lockbox"] is None
    assert recs["D09"]["lessons"][0]["text"] == "mostly market exposure"
    assert recs["D09"]["bank"][0]["id"] == "R001"
    assert [r["id"] for r in memory.search(["overnight"], db=db, root=root)] == ["H001"]
    (hit,) = memory.search(["premium"], db=db, root=root)                                   # found in the card
    assert hit["id"] == "H001" and hit["found_in"] == "card"
    assert memory.search(["overnight"], db=db, root=root)[0]["found_in"] == "record"
    assert [r["id"] for r in memory.search(["market", "exposure"], db=db, root=root)] == ["D09"]   # in a lesson
    assert [r["id"] for r in memory.search([], status="rej", db=db, root=root)] == ["H001"]
    assert [r["id"] for r in memory.search([], family="liquidity", db=db, root=root)] == ["D09"]
    assert memory.search(["nothing-like-this"], db=db, root=root) == []
    # hyphens and underscores count as spaces, both ways (2026-12-26: "lead lag" missed the family lead_lag)
    for words in (["overnight risk"], ["overnight-risk"], ["overnight_risk"]):
        assert [r["id"] for r in memory.search(words, db=db, root=root)] == ["H001"], words
    with pytest.raises(KeyError):
        memory.find("H999", db, root)


def test_lessons_are_appended_and_stay_readable(tmp_path):
    root = _root(tmp_path)
    before = (root / "research" / "memory" / "lessons.yaml").read_text()
    e = memory.add_lesson("H001", "costs ate it", "a review", "2026-12-04", root)
    text = (root / "research" / "memory" / "lessons.yaml").read_text()
    assert text.startswith(before) and e["date"] == "2026-12-04"
    got = memory.load_lessons(root)
    assert got["H001"][0]["text"] == "costs ate it" and got["D09"][0]["source"] == "the final"
    with pytest.raises(ValueError):
        memory.add_lesson("H001", "", "x", root=root)
    fresh = tmp_path / "fresh"
    memory.add_lesson("D09", "first one", "owner", "2026-12-01", fresh)
    assert memory.load_lessons(fresh)["D09"][0]["text"] == "first one"


def test_stored_stock_results_are_joined_across_rounds(tmp_path):
    root = tmp_path / "lab"
    rep = root / "research" / "reports" / "league-4"
    rep.mkdir(parents=True)
    pd.DataFrame({"D09": [0.0, 0.01]}, index=pd.to_datetime(["2016-01-04", "2016-01-05"])).to_csv(rep / "round1_daily.csv")
    pd.DataFrame({"D09": [0.02]}, index=pd.to_datetime(["2022-01-03"])).to_csv(rep / "final_daily.csv")
    s, source = memory.daily_returns("D09", root=root)
    assert list(s.round(3)) == [0.0, 0.01, 0.02] and "league 4" in source
    with pytest.raises(LookupError):
        memory.daily_returns("D01", root=root)
    with pytest.raises(LookupError):
        memory.daily_returns("L01", root=root)


def test_reading_the_memory_never_opens_a_lockbox(tmp_path, monkeypatch):
    """An H card whose lockbox was never used is recomputed only on data before the lockbox; one that was used, only
    up to its one look."""
    db, root = _lab_db(tmp_path / "lab.db"), _root(tmp_path)
    ends = []

    class Strat:
        symbols = ["SPY"]

        def weights(self, panel):
            return None, None

    class Res:
        daily_excess = pd.Series([0.0, 0.001], index=pd.to_datetime(["2020-01-02", "2020-01-03"]))

    from qlab.backtest import engine
    from qlab.research import cards, runner
    from qlab.strategies import incubator
    monkeypatch.setattr(cards, "find", lambda hid: type("C", (), {"meta": {"strategy": "x", "params": {}}})())
    monkeypatch.setattr(incubator, "make", lambda name, params: Strat())
    monkeypatch.setattr(runner, "panel_for", lambda s, b, end: ends.append(end))
    monkeypatch.setattr(engine, "run_backtest", lambda wn, wd, panel, costs: Res())
    _, why = memory.daily_returns("H001", db, root)
    assert ends[-1] < config.LOCKBOX_START and "never opened" in why and "not a new trial" in why
    _, why = memory.daily_returns("H004", db, root)
    assert ends[-1] == "2026-11-10" and "one lockbox look" in why


def test_the_real_memory_keeps_its_rules():
    rows = (yaml.safe_load((ROOT / "research" / "memory" / "lessons.yaml").read_text()) or {})["lessons"]
    assert rows and all(r.get("id") and r.get("date") and r.get("source") and r.get("text") for r in rows)
    assert {"D09"} <= {r["id"] for r in rows}
    agents = (ROOT / ".claude" / "agents" / "mechanism-analyst.md").read_text()
    assert "research/memory/lessons.yaml" in agents and "memory_checked" in agents
    assert "research/memory/regimes/" in agents            # card writers are told not to open the results
    assert "STRATEGY_REGISTRY.md" in (ROOT / ".claude" / "agents" / "literature-scout.md").read_text()


# ------------------------------------------------------------------ critic
def test_the_critic_judges_a_bot_by_its_own_backtest():
    rng = np.random.default_rng(5)
    hist = pd.Series(rng.normal(0.0006, 0.01, 1500))
    assert critic.stock_row("D09", [], [], hist, [])["status"] == "no sessions yet"
    early = critic.stock_row("D09", [0.01, -0.002], [0.0, 0.001], hist, [])
    assert early["status"].startswith("too early to judge: 2 session") and early["vs_control"] == pytest.approx(
        (1.01 * 0.998 - 1) - (1.0 * 1.001 - 1))
    normal = critic.stock_row("D09", [0.0006] * 20, [0.0] * 20, hist, [])
    assert normal["status"] == "inside the range its backtest gave" and not normal["flags"]
    bad = critic.stock_row("D09", [-0.03] * 20, [0.0] * 20, hist, ["A: its book is 40% below its peak"])
    assert "below the 5th percentile" in bad["status"] and "stop rule: A:" in bad["status"]
    good = critic.stock_row("D09", [0.03] * 20, [0.0] * 20, hist, [])
    assert "suspect a bug" in good["status"]
    assert "better" in critic.line(normal) and "worse" in critic.line(bad) and "percentile" in critic.line(bad)


def test_the_critic_writes_its_review_and_a_lesson_only_for_what_needs_a_look(tmp_path):
    hist = pd.Series(np.random.default_rng(6).normal(0.0006, 0.01, 1500))
    fund = {"id": "h007_x", "stage": "shadow", "kind": "fund bot", "status": "too early: 4 sessions since promotion "
            "(need 5)", "sessions": 4}
    rows = [critic.stock_row("D09", [-0.03] * 20, [0.0] * 20, hist, [])]

    def broken():
        raise RuntimeError("no ledger")
    # loop v2 added the options bot, the stack bot and the checkpoints to the review; this test pins the fund and
    # stock rows only, so it gives the other sources nothing rather than reading the real bots' files
    quiet = {"options": lambda: [], "stack": lambda: [], "schedule": lambda: []}
    rv = critic.review("2026-12-04", funds=lambda: [fund], stocks=lambda: rows, **quiet)
    assert [r["id"] for r in rv["flagged"]] == ["D09"] and not rv["errors"]
    text = critic.render(rv)
    assert "## Needs a look" in text and "D09:" in text and "h007_x [shadow]: too early" in text
    root = tmp_path / "lab"
    path = critic.write(rv, root)
    assert path == root / "research" / "reviews" / "review-2026-12-04.md" and path.read_text() == text
    lessons = memory.load_lessons(root)
    assert list(lessons) == ["D09"] and lessons["D09"][0]["source"] == "research/reviews/review-2026-12-04.md"
    half = critic.review("2026-12-04", funds=lambda: [fund], stocks=broken, **quiet)
    assert half["errors"] == ["stock bot: RuntimeError: no ledger"] and len(half["rows"]) == 1
    assert "## Could not be checked" in critic.render(half)
