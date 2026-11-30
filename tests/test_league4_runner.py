"""League 4's round runner: reading the drafts and the finalist conditions (paper trading only)."""
import pytest

from qlab.research import league4
from qlab.research.league import LeagueError, slate


def test_reads_the_five_first_round_drafts_their_nineteen_runs_and_the_second_tries():
    drafts = league4.read_drafts()
    first = [d for d in drafts if not d["meta"].get("second_try")]
    tries = [d for d in drafts if d["meta"].get("second_try")]
    assert [d["meta"]["id"] for d in first] == ["D01", "D02", "D03", "D04", "D05"]
    runs = slate(first)
    assert len(runs) == 19
    assert sum(r["kind"] == "baseline" for r in runs) == 5
    # second tries: one run each, no neighbours, each answering a first-round draft
    assert [d["meta"]["id"] for d in tries] == ["D06", "D07", "D08"]
    assert all(not d["meta"].get("neighbors") for d in tries)
    assert [d["meta"]["responds_to"] for d in tries] == ["D04", "D01", "D03"]
    assert all(d["meta"]["engine"] == "stocks" and d["meta"]["null"] == "stock_swap" for d in drafts)


def test_refuses_a_draft_for_another_engine(tmp_path):
    (tmp_path / "D01-x.md").write_text("---\nid: D01\ntitle: t\nfamily: f\nstatus: DRAFT\nengine: intraday\n"
                                       "strategy: s\nparams: {}\n'null': stock_swap\n---\n")
    with pytest.raises(LeagueError):
        league4.read_drafts(tmp_path)


def test_refuses_an_unknown_twin(tmp_path):
    (tmp_path / "D01-x.md").write_text("---\nid: D01\ntitle: t\nfamily: f\nstatus: DRAFT\nengine: stocks\n"
                                       "strategy: s\nparams: {}\n'null': day_shuffle\n---\n")
    with pytest.raises(LeagueError):
        league4.read_drafts(tmp_path)


def test_finalist_conditions():
    good = {"look_ahead_ok": True, "mean_excess_annual": 0.02, "mean_at_double_cost": 0.01,
            "twin_applicable": True, "twin_p": 0.03}
    assert league4.failed_conditions(good, 1) == []
    assert league4.failed_conditions({**good, "mean_at_double_cost": -0.001}, 1) == ["made money at double cost"]
    assert league4.failed_conditions({**good, "mean_at_double_cost": -0.001}, 2) == []
    assert league4.failed_conditions({**good, "twin_p": 0.051}, 1) == ["beat its coin-flip twins"]
    assert league4.failed_conditions({**good, "twin_applicable": False}, 1) == ["beat its coin-flip twins"]
    assert league4.failed_conditions({**good, "look_ahead_ok": None}, 1) == ["look-ahead test"]
    assert league4.failed_conditions({**good, "mean_excess_annual": 0.0}, 2) == ["made money after costs"]
