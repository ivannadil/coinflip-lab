"""E001 (research/bank/E001-plan.md): the band is ranked by the very rule that made the top 200, the five listed
conditions decide (the t-statistic is only reported), and the look cannot be taken before its plan, its band, its
costs and its code are committed."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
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


# ------------------------------------------------------------------ the checks before the look (2026-11-30 evening)
def test_one_security_listed_twice_in_a_month_counts_once():
    start = {"KORS_20180918": pd.Timestamp("2013-11-13"), "CPRI_20200511": pd.Timestamp("2016-01-04"),
             "AAA": pd.Timestamp("2010-01-04")}
    fp = {"KORS_20180918": "same", "CPRI_20200511": "same", "AAA": "other"}
    assert evidence._once(["CPRI_20200511", "AAA", "KORS_20180918"], fp, start) == ["AAA", "KORS_20180918"]
    assert evidence._once(["AAA"], fp, start) == ["AAA"]
    frame = pd.DataFrame({"o": [1.0, 2.0], "h": [1.0, 2.0], "l": [1.0, 2.0], "c": [1.5, 2.5], "v": [10, 20]},
                         index=pd.DatetimeIndex(["2016-01-04", "2016-01-05"], name="date"))
    assert evidence._fingerprint(frame) == evidence._fingerprint(frame.copy())
    assert evidence._fingerprint(frame) != evidence._fingerprint(frame.assign(c=[1.5, 2.6]))
    if not evidence.TABLE.exists() or not stockdata.DAILY_DIR.exists():
        pytest.skip("needs the band table and the daily caches")
    band = evidence.load_band()
    prints = {k: evidence._fingerprint(stockdata.load_daily(k)) for k in band["key"].unique()}
    twice = band.assign(fp=band["key"].map(prints)).groupby(["month", "fp"])["key"].nunique()
    assert (twice == 1).all(), twice[twice > 1]
    assert band.groupby("month")["rank"].agg(["min", "max", "count"]).eq([201, 400, 200]).all().all()


def test_a_key_whose_file_turns_into_another_company_ends_the_day_before(monkeypatch):
    from qlab.stocks.panel import PanelSource
    days = pd.DatetimeIndex(["2020-03-30", "2020-03-31", "2020-04-01", "2020-04-02"], name="date")
    frame = pd.DataFrame({"o": [16.76, 16.23, 15.0, 7.31], "c": [16.4, 16.06, 6.92, 6.21]}, index=days)
    monkeypatch.setattr(PanelSource, "daily", lambda self, key: frame)
    src = evidence.band_source()
    assert list(src.daily("ARNC_20200405").index) == list(days[:2])
    assert len(src.daily("HWM")) == 4                                  # every other key is untouched
    K = np.array(["AAA", "ARNC_20200405"], dtype=object)
    data = {"days": days.as_unit("s").asi8, "keys": K, "funds": np.array([], dtype=object),
            "k_o": np.ones((4, 2, 2)), "k_v": np.full((4, 2, 2), 5.0)}
    out = evidence.cut_bars(data)
    assert np.isnan(out["k_o"][2:, :, 1]).all() and (out["k_v"][2:, :, 1] == 0).all()
    assert (out["k_o"][:2, :, 1] == 1).all() and (out["k_o"][:, :, 0] == 1).all() and (out["k_v"][:, :, 0] == 5).all()
    assert (data["k_o"] == 1).all()                                    # the cached arrays are not changed
    assert evidence.cut_bars({**data, "keys": np.array(["AAA", "BBB"], dtype=object)}) is not None


def test_every_spy_night_correction_gives_spy_s_night_and_the_share_class_swap_gives_each_class_its_own():
    from qlab.data import store
    from qlab.intraday.panel import exact_daily_returns
    from qlab.stocks import actions
    if not actions.CORRECTIONS_FILE.exists() or not stockdata.DAILY_DIR.exists():
        pytest.skip("needs the corrections table and the daily caches")
    try:
        spy = exact_daily_returns(store.load("SPY"))[0]
    except Exception:
        pytest.skip("needs SPY's daily file")

    def frame(key):
        f = stockdata.load_daily(key)
        f.index = pd.DatetimeIndex(f.index).normalize()
        return f

    def implied(key, day, split, spin):
        f = frame(key)
        i = f.index.get_loc(day)
        ev = actions.derive(f["c"], f["c_split"], f["c_div"], actions.load_all_adjusted(key))
        div = float(ev.loc[pd.to_datetime(ev["date"]).dt.normalize() == day, "dividend"].sum())
        return f["o"].iloc[i] / ((f["c"].iloc[i - 1] - div - spin) / split) - 1

    table = actions.corrections()
    checked = 0
    for row in table.itertuples():
        day = pd.Timestamp(row.date)
        if not (stockdata.DAILY_DIR / f"{row.key}.csv.gz").exists():
            continue
        night = implied(row.key, day, row.split, row.spin_value)
        if "SPY's night" in row.method:
            assert abs(night - spy.loc[day]) < 1e-4, (row.key, row.date, night, spy.loc[day])
            checked += 1
        if "two classes" in row.method:
            other = "UAA_20220620" if row.key == "UA_20220620" else "UA_20220620"
            own = frame(row.key)["o"].loc[day] / frame(other)["c"].shift(1).loc[day] - 1
            assert abs(night - own) < 1e-9, (row.key, night, own)
            checked += 1
    assert checked >= 18
