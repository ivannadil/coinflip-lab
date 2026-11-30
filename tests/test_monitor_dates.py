"""`qlab monitor` measures every bot from the day it joined the list, coin-flip controls included.

The first two controls were listed without a `promoted` date, so the monitor measured them from
the last session and always reported "0 sessions" (found in the week-1 review, 2026-11-27).
"""
import yaml

from qlab import config
from qlab.research.monitor import promoted_date
from qlab.research.promote import _control_entry

BOTS = [
    {"id": "h004_x_v1", "stage": "shadow", "card": "research/hypotheses/H004-x.md",
     "promoted": "2026-11-22T01:34:43+00:00"},
    {"id": "h004_x_v1_coin", "stage": "control", "card": "research/hypotheses/H004-x.md"},
    {"id": "h007_y_v1", "stage": "shadow", "card": "research/hypotheses/H007-y.md",
     "promoted": "2026-11-22T01:34:44+00:00"},
    {"id": "coin_spy", "stage": "control"},          # a plain coin-flip bot: twins nothing, no date
]


def test_a_control_without_a_date_takes_the_date_of_the_bot_it_twins():
    assert promoted_date(BOTS[1], BOTS) == BOTS[0]["promoted"]
    assert promoted_date(BOTS[0], BOTS) == BOTS[0]["promoted"]
    assert promoted_date(BOTS[3], BOTS) is None


def test_the_listed_controls_are_measured_from_their_bots_dates():
    bots = yaml.safe_load((config.ROOT / "config" / "bots.yaml").read_text())["bots"]
    by_id = {b["id"]: b for b in bots}
    controls = [b for b in bots if b.get("stage") == "control"]
    assert controls
    for b in controls:
        assert promoted_date(b, bots) == str(by_id[b["id"].removesuffix("_coin")]["promoted"])


def test_a_new_control_is_listed_with_its_bots_date():
    entry = {"id": "h099_z_v1", "strategy": "month_end_window", "params": {"symbol": "TLT", "window": 3},
             "stage": "shadow", "capital_fraction": 0.1, "card": "research/hypotheses/H099-z.md",
             "promoted": "2026-12-01T00:00:00+00:00"}
    c = _control_entry(entry, seed=12)
    assert c["id"] == "h099_z_v1_coin" and c["stage"] == "control" and c["promoted"] == entry["promoted"]
    assert c["control"] == {"mode": "auto", "seed": 12} and c["capital_fraction"] == 0.1
    assert c["params"] == entry["params"] and c["params"] is not entry["params"]



def test_a_result_above_its_range_is_flagged_as_well_as_one_below():
    """2026-11-30: the evening check-in saw H004 at +5.93% labelled "inside its expected range" while the range it
    printed ran from -0.88% to +1.56%."""
    from qlab.research.monitor import range_flags
    assert range_flags(0.005, -0.0088, 0.0156) == []
    (low,) = range_flags(-0.02, -0.0088, 0.0156)
    assert low.startswith("below the 5th percentile")
    (high,) = range_flags(0.0593, -0.0088, 0.0156)
    assert high.startswith("above the 95th percentile") and "suspect a bug or luck" in high
