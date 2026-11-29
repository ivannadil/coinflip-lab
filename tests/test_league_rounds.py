"""The league's round runner (qlab/research/league.py, "league 1 on real prices"), on synthetic
minutes and on the draft files only. No real price is read here."""
from __future__ import annotations

import json
import math

import numpy as np
import pandas as pd
import pytest

from qlab import cal
from qlab.intraday.costs import IntradayCostModel
from qlab.intraday.engine import run_intraday
from qlab.intraday.rules import RandomIntraday, make
from qlab.research import league
from tests.synth_minute import random_minute_panel


def test_the_slate_is_the_47_runs_of_the_drafts():
    drafts = league.read_drafts()
    runs = league.slate(drafts)
    assert len(drafts) == 16 and len(runs) == 47
    assert len({r["id"] for r in runs}) == 47
    assert sum(r["kind"] == "baseline" for r in runs) == 16
    by_id = {d["meta"]["id"]: d["meta"] for d in drafts}
    for r in runs:
        meta = by_id[r["draft"]]
        assert r["null"] == meta["null"] and r["family"] == meta["family"] and r["strategy"] == meta["strategy"]
        if r["kind"] == "baseline":
            assert r["params"] == meta["params"] and r["id"] == r["draft"]
        else:
            k = int(r["id"].split(".n")[1])
            nb = meta["neighbors"][k - 1]
            assert r["label"] == nb["label"]
            assert r["params"] == {**meta["params"], **nb["params"]}     # only the named settings change
        s = make(r["strategy"], r["params"])                              # every run builds its rule
        assert s.symbols


def _write(path, header: str) -> None:
    path.write_text(f"---\n{header}\n---\n\nbody\n")


GOOD = ("id: L99\ntitle: t\nfamily: f\nstatus: DRAFT\nengine: intraday\nstrategy: random_intraday\n"
        "params: {symbol: SPY}\n'null': day_shuffle")


@pytest.mark.parametrize("change, message", [
    ("engine: intraday", "engine"),
    ("'null': day_shuffle", "coin-flip twin"),
    ("status: DRAFT", "missing fields"),
])
def test_read_drafts_refuses_a_bad_header(tmp_path, change, message):
    bad = {"engine: intraday": GOOD.replace("engine: intraday", "engine: daily"),
           "'null': day_shuffle": GOOD.replace("'null': day_shuffle", "'null': day_shufle"),
           "status: DRAFT": GOOD.replace("status: DRAFT\n", "")}[change]
    _write(tmp_path / "L99-x.md", bad)
    with pytest.raises(league.LeagueError, match=message):
        league.read_drafts(tmp_path)


def test_read_drafts_refuses_five_neighbours_and_a_shared_id(tmp_path):
    five = GOOD + "\nneighbors:\n" + "".join(f"- label: n{k}\n  params: {{symbol: QQQ}}\n" for k in range(5))
    _write(tmp_path / "L99-x.md", five)
    with pytest.raises(league.LeagueError, match="four neighbours"):
        league.read_drafts(tmp_path)
    _write(tmp_path / "L99-x.md", GOOD)
    _write(tmp_path / "L98-y.md", GOOD)
    with pytest.raises(league.LeagueError, match="share an id"):
        league.read_drafts(tmp_path)
    (tmp_path / "L98-y.md").unlink()
    assert [d["meta"]["id"] for d in league.read_drafts(tmp_path)] == ["L99"]


def test_no_run_without_the_owners_approval(tmp_path):
    with pytest.raises(league.LeagueError, match="no approval"):
        league.approved_code(league.read_drafts(), approval=tmp_path / "APPROVED.md")


def test_the_round_windows():
    assert league.round_window(1) == ("2016-01-04", "2016-04-01", "2019-12-31")
    start, scored, end = league.round_window(2)
    assert scored == "2020-01-01" and end == "2021-12-31"
    assert len(cal.sessions(start, "2019-12-31")) == league.WARMUP_SESSIONS        # exactly 120 history sessions
    with pytest.raises(league.LeagueError):
        league.round_window(3)


def test_run_scored_scores_only_the_scored_sessions():
    p = random_minute_panel(n_days=60, n_slots=390, seed=4)
    rule = RandomIntraday(symbol="AAA", entries=2, minutes=30, seed=8)
    costs = IntradayCostModel()
    first = str(p.days[20].date())
    e = league.run_scored(rule, "day_shuffle", p, first, costs, n_twins=40, check_leak=False)
    assert e["history_sessions"] == 20 and e["scored_sessions"] == 40
    assert list(e["daily"].index) == list(p.days[20:])
    direct = run_intraday(rule.weights(p.for_rules())[20:], p.slice_days(20, 60), costs)
    assert np.allclose(e["daily"].to_numpy(), direct.daily_excess.to_numpy())
    assert e["metrics"]["sessions"] == 40
    assert math.isclose(e["mean_at_double_cost"],
                        run_intraday(rule.weights(p.for_rules())[20:], p.slice_days(20, 60), costs.scaled(2.0)).daily_excess.mean() * 252)
    assert e["twins"]["applicable"] and e["twins"]["n_twins"] == 40
    with pytest.raises(league.LeagueError):
        league.run_scored(rule, "day_shuffle", p, "2030-01-01", costs, n_twins=5, check_leak=False)


class _HistoryNull(RandomIntraday):
    """A rule whose custom twin is the rule's own holdings moved by a few days, and which notes
    how many sessions each call to its null was handed."""
    name = "history_null_for_tests"
    seen: list = []

    def null_weights(self, panel, rng):
        type(self).seen.append(len(panel.days))
        return np.roll(self.weights(panel), int(rng.integers(1, 5)), axis=0)


def test_a_custom_twin_is_drawn_on_the_whole_panel_and_cut_to_the_scored_sessions():
    p = random_minute_panel(n_days=50, n_slots=390, seed=6)
    rule = _HistoryNull(symbol="AAA", entries=1, minutes=60, seed=3)
    _HistoryNull.seen = []
    e = league.run_scored(rule, "custom", p, str(p.days[15].date()), IntradayCostModel(), n_twins=25, check_leak=False)
    assert _HistoryNull.seen and set(_HistoryNull.seen) == {50}          # the null always saw all 50 sessions
    assert e["twins"]["applicable"] and e["twins"]["n_twins"] == 25 and e["scored_sessions"] == 35


def test_run_scored_runs_the_look_ahead_test_on_the_whole_panel():
    p = random_minute_panel(n_days=30, n_slots=390, seed=2)
    e = league.run_scored(RandomIntraday(symbol="AAA", seed=1), "time_shift", p, str(p.days[5].date()),
                          IntradayCostModel(), n_twins=10, check_leak=True)
    assert e["leak"]["ok"] and e["leak"]["points_tested"] > 0


def _row(**kw):
    base = {"look_ahead_ok": True, "mean_excess_annual": 0.02, "mean_at_double_cost": 0.01,
            "twin_applicable": True, "twin_p": 0.01}
    return {**base, **kw}


def test_the_conditions_of_each_round():
    assert league.failed_conditions(_row(), 1) == [] and league.failed_conditions(_row(), 2) == []
    assert league.failed_conditions(_row(look_ahead_ok=False), 1) == ["look-ahead test"]
    assert league.failed_conditions(_row(look_ahead_ok=None), 1) == ["look-ahead test"]     # not run is not passed
    assert league.failed_conditions(_row(mean_excess_annual=0.0), 1) == ["made money after costs"]
    assert league.failed_conditions(_row(mean_at_double_cost=-0.01), 1) == ["made money at double cost"]
    assert league.failed_conditions(_row(mean_at_double_cost=-0.01), 2) == []                 # reported, not required
    assert league.failed_conditions(_row(twin_p=0.051), 1) == ["beat its coin-flip twins"]
    assert league.failed_conditions(_row(twin_p=0.05), 1) == []
    assert league.failed_conditions(_row(twin_applicable=False), 2) == ["beat its coin-flip twins"]
    assert league.failed_conditions(_row(twin_p=None), 1) == ["beat its coin-flip twins"]


def test_clean_makes_results_json_safe():
    x = league._clean({"a": np.float64("nan"), "b": np.int64(3), "c": [np.float32(1.5), float("inf")],
                       "d": np.bool_(True), "e": pd.Timestamp("2020-01-02")})
    assert x == {"a": None, "b": 3, "c": [1.5, None], "d": True, "e": "2020-01-02"}
    json.dumps(x, allow_nan=False)


def test_the_round_report_renders():
    row = {"id": "L01", "draft": "L01", "kind": "baseline", "label": "baseline", "title": "A rule",
           "mean_excess_annual": -0.01, "gross_mean_excess_annual": 0.005, "cost_annual": 0.015, "sharpe": -0.3,
           "trades_per_day": 0.5, "mean_at_double_cost": -0.025, "twin_p": 0.4, "look_ahead_ok": True,
           "by_year": {"2016": -0.01}, "failed": ["made money after costs", "beat its coin-flip twins"]}
    nb = {**row, "id": "L01.n1", "kind": "neighbour", "label": "IWM"}
    field = {"entrants": 2, "years": 3.75, "best_sharpe": -0.3, "luck_sharpe": 0.4,
             "spa": {"p_consistent": 0.9}, "reality_check": {"p_value": 0.95}}
    report = {"round": 1, "rows": {"L01": row, "L01.n1": nb}, "field": field, "field_baselines_only": field,
              "scored_from": "2016-04-01", "scored_to": "2019-12-31", "approval": "x/APPROVED.md", "code_sha": "abc",
              "runs": 2, "scored_sessions": 945, "history_from": "2016-01-04", "n_twins": 500, "finalists": []}
    text = league.round_markdown(report)
    assert "No rule met all four conditions" in text and "| L01 A rule |" in text and "| L01.n1 | IWM |" in text
    assert "-1.00%" in text and "SPA test, p = 0.900" in text


def test_the_minute_fingerprint_depends_on_the_symbols_and_years():
    a = league.minute_fingerprint(["SPY"], "2016-01-04", "2019-12-31")
    assert a == league.minute_fingerprint(["SPY"], "2016-01-04", "2019-12-31")
    assert a != league.minute_fingerprint(["QQQ"], "2016-01-04", "2019-12-31")
    assert a != league.minute_fingerprint(["SPY"], "2016-01-04", "2020-12-31")


def test_read_drafts_can_leave_out_other_engines_and_drafts_awaiting_data(tmp_path):
    _write(tmp_path / "S01-a.md", GOOD.replace("id: L99", "id: S01"))
    _write(tmp_path / "S02-b.md", GOOD.replace("id: L99", "id: S02").replace("engine: intraday", "engine: daily"))
    _write(tmp_path / "S03-c.md", GOOD.replace("id: L99", "id: S03").replace("status: DRAFT", "status: AWAITING_DATA"))
    got = league.read_drafts(tmp_path, "S[0-9][0-9]-*.md", only_intraday=True)
    assert [d["meta"]["id"] for d in got] == ["S01"]
    with pytest.raises(league.LeagueError, match="engine"):
        league.read_drafts(tmp_path, "S[0-9][0-9]-*.md")            # strict, as for league 1


def test_league_2_will_not_run_without_its_own_approval(monkeypatch, tmp_path):
    monkeypatch.setitem(league.LEAGUES, 2, {**league.LEAGUES[2], "drafts": tmp_path, "reports": tmp_path / "out"})
    _write(tmp_path / "S01-a.md", GOOD.replace("id: L99", "id: S01"))
    with pytest.raises(league.LeagueError, match="no approval"):
        league.run_round(1, league=2)
    with pytest.raises(league.LeagueError, match="no league"):
        league.run_round(1, league=99)
    assert not (tmp_path / "out").exists()                              # nothing written by a refused run
