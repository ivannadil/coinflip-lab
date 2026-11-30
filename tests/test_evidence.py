"""E001 (research/bank/E001-plan.md): the band is ranked by the very rule that made the top 200, the five listed
conditions decide (the t-statistic is only reported), and the look cannot be taken before its plan, its band, its
costs and its code are committed."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from qlab.data import stocks as stockdata
from qlab.research import evidence
from qlab.research.league import LeagueError

ROW = {"look_ahead_ok": True, "mean_excess_annual": 0.05, "mean_at_double_cost": 0.02, "twin_applicable": True,
       "twin_p": 0.03, "trades": 2500, "t_hac": 1.9, "twin_mean_annual": 0.02, "beta_spy": 1.2, "alpha_annual": 0.03,
       "alpha_t": 1.1, "max_drawdown": 0.3, "gross_mean_excess_annual": 0.07}


def test_the_band_is_ranked_by_the_top_200_rule():
    if not stockdata.TOP_FILE.exists() or not stockdata.DAILY_DIR.exists():
        pytest.skip("needs the stock caches (data/cache/stocks) and top200.csv")
    top = stockdata.top200()
    mine = evidence.ranked(1, 200)
    cols = ["month", "first_session", "rank", "key", "ticker", "median_dollar_volume"]
    pd.testing.assert_frame_equal(mine[cols].reset_index(drop=True), top[cols].reset_index(drop=True),
                                  check_dtype=False)
    band = evidence.ranked(201, 205)
    assert set(band["rank"]) == {201, 202, 203, 204, 205}
    assert not set(zip(band["month"], band["key"])) & set(zip(top["month"], top["key"]))   # never in that month's 200


def test_the_five_listed_conditions_decide_and_the_t_statistic_is_only_reported():
    v = evidence.verdict(ROW)
    assert v["passed"] and not v["failed"] and v["t_reported"] == {"t": 1.9, "hurdle": 3.0, "reached": False}
    assert "Supported" in v["label"] and not v["retire_signal"]
    for change, why in (({"look_ahead_ok": False}, "look-ahead test"),
                        ({"mean_excess_annual": -0.01}, "made money after costs"),
                        ({"mean_at_double_cost": -0.01}, "made money at double cost"),
                        ({"twin_p": 0.06}, "beat its coin-flip twins"),
                        ({"trades": 299}, "at least 300 trades")):
        v = evidence.verdict({**ROW, **change})
        assert not v["passed"] and v["failed"] == [why], (change, v["failed"])
    v = evidence.verdict({**ROW, "twin_p": 0.62})
    assert v["retire_signal"] and "retire condition" in v["label"]
    v = evidence.verdict({**ROW, "twin_p": 0.2})
    assert not v["retire_signal"] and "stays UNPROVEN" in v["label"]


def test_the_report_says_what_was_found():
    rep = {"band": [201, 400], "plan": "research/bank/E001-plan.md", "scored_from": "2016-04-01",
           "scored_to": "2026-11-27", "n_twins": 500, "row": {**ROW, "keys": 512}, "verdict": evidence.verdict(ROW)}
    md = evidence.markdown(rep)
    assert "**Passed.**" in md and "| Twin p (needs at most 0.05) | 0.030 |" in md and "512 stocks" in md
    assert "not a condition" in md


def test_the_look_refuses_until_its_plan_band_costs_and_code_are_committed(monkeypatch):
    from qlab.research import cards
    monkeypatch.setattr(cards, "is_committed", lambda path: path != evidence.SUMMARY)
    monkeypatch.setattr(evidence, "SUMMARY", Path(__file__))          # exists, but "not committed"
    monkeypatch.setattr(evidence, "TABLE", Path(__file__))
    monkeypatch.setattr(evidence, "PLAN", Path(__file__))
    with pytest.raises(LeagueError, match="is not committed"):
        evidence.run()
    monkeypatch.setattr(cards, "is_committed", lambda path: True)
    monkeypatch.setattr(cards, "code_sha", lambda: "abc1234-dirty")
    with pytest.raises(LeagueError, match="uncommitted changes"):
        evidence.run()


def test_a_band_keeps_its_own_spread_files(tmp_path):
    samples = tmp_path / "samples.csv"
    pd.DataFrame({"key": ["AAA"] * 4, "symbol": ["AAA"] * 4, "date": ["2016-05-02", "2016-05-02", "2016-05-02", "2017-03-01"],
                  "moment": ["09:31", "10:30", "15:30", "10:30"], "spread_bps": [20.0, 8.0, 6.0, 10.0]}).to_csv(samples, index=False)
    out = tmp_path / "summary.json"
    before = stockdata.SPREAD_SUMMARY.read_bytes() if stockdata.SPREAD_SUMMARY.exists() else None
    got = stockdata.summarise_spreads(samples=samples, summary=out)
    assert got["AAA"]["open"] == {2016: 10.0} and got["AAA"]["rest"] == {2016: 3.5, 2017: 5.0}
    assert json.loads(out.read_text())["keys"]["AAA"]["windows"] == 4
    after = stockdata.SPREAD_SUMMARY.read_bytes() if stockdata.SPREAD_SUMMARY.exists() else None
    assert before == after                                              # the top 200's file is untouched
