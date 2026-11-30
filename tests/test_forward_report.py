"""A shadow bot holds nothing in the paper book, so the daily report and its Discord message judge it by what its
rules would have made since promotion (`qlab monitor`), next to its coin-flip control, instead of showing $0.00."""
import json

from .live_fixtures import lab  # noqa: F401  (pytest fixture)
from qlab.live.paths import Paths
from qlab.notify.discord import Notifier
from qlab.reports import daily

ROW = {"id": "h007_month_end_treasuries_tlt_v1", "stage": "shadow", "since": "2026-11-20", "through": "2026-11-27",
       "sessions": 5, "status": "inside its expected range", "realised": 0.0042, "expected_p5": -0.012,
       "expected_p50": 0.001, "expected_p95": 0.019, "percentile_vs_own_history": 63.0,
       "percentile_vs_shift_twins": 71.0, "max_drawdown": 0.003, "tier": "T5", "flags": [], "trades": 1}
EARLY = {"id": "h004_month_end_rebalancing_flow_v1_coin", "stage": "control", "since": "2026-11-20", "sessions": 4,
         "status": "too early: 4 sessions since promotion (need 5)", "tier": "T5"}


def test_only_the_live_book_is_measured_and_a_failure_never_breaks_the_report(tmp_path):
    assert daily.forward_results(Paths.sandboxed("forward-test"), check_all=lambda: [ROW]) is None
    other = Paths(tmp_path, tmp_path / "var", tmp_path / "logs", tmp_path / "reports", tmp_path / "config",
                  tmp_path / "lab.db")
    assert daily.forward_results(other, check_all=lambda: [ROW]) is None
    assert daily.forward_results(Paths.live(), check_all=lambda: [ROW, EARLY]) == [
        {k: ROW[k] for k in daily.FORWARD_KEYS if k in ROW}, {k: EARLY[k] for k in daily.FORWARD_KEYS if k in EARLY}]

    def boom():
        raise RuntimeError("no prices")
    (err,) = daily.forward_results(Paths.live(), check_all=boom)
    assert err == {"error": "RuntimeError: no prices"}
    assert daily.forward_line(err) == "could not be computed: RuntimeError: no prices"


def test_a_shadow_bot_is_reported_by_its_would_be_result():
    line = daily.forward_line(ROW)
    assert line.startswith("h007_month_end_treasuries_tlt_v1 [shadow]: +0.42% over 5 sessions since 2026-11-20")
    assert "data through 2026-11-27" in line and "-1.2% to +1.9%" in line and "beats 71%" in line
    assert daily.forward_line(EARLY) == ("h004_month_end_rebalancing_flow_v1_coin [control]: too early: 4 sessions "
                                         "since promotion (need 5)")
    young = {**EARLY, "stage": "shadow", "so_far": -0.0031, "through": "2026-11-27"}
    assert daily.forward_line(young) == ("h004_month_end_rebalancing_flow_v1_coin [shadow]: -0.31% over 4 sessions "
                                         "since 2026-11-20 (data through 2026-11-27); too early: 4 sessions since "
                                         "promotion (need 5)")
    md = daily.forward_markdown([ROW, EARLY])
    assert md[0] == "## Each bot as if it had traded since promotion" and md[-2] == f"- {daily.forward_line(EARLY)}"
    assert daily.forward_markdown(None) == [] and daily.forward_markdown([]) == []
    odd = {"id": "h004_x", "stage": "shadow", "realised": 0.01, "status": "inside its expected range"}   # no range
    assert daily.forward_line(odd) == "h004_x [shadow]: inside its expected range"


def test_discord_carries_the_would_be_results(lab):  # noqa: F811
    n = Notifier(lab.paths, env={})
    base = {"session": "2026-11-30", "portfolio": {"start_equity": 10000, "end_equity": 10012, "pnl_day": 12,
                                                   "ret_day": 0.0012, "pnl_total": 12, "ret_total": 0.0012,
                                                   "drawdown": 0.0, "exposure": 0.2},
            "bots": [], "controls": [], "trades": [], "rejected_orders": [], "risk": {}, "parity": {}, "system": {}}
    n.digest({**base, "forward": [ROW, EARLY]})
    n.digest(base)                                            # an older report without the rows still goes out
    with_rows, without = [json.loads(x)["payload"] for x in lab.paths.notifications.read_text().splitlines()]
    (field,) = [f for f in with_rows["embeds"][0]["fields"] if f["name"].startswith("Each bot as if")]
    assert field["value"] == daily.forward_line(ROW) + "\n" + daily.forward_line(EARLY)
    assert not [f for f in without["embeds"][0]["fields"] if f["name"].startswith("Each bot as if")]
