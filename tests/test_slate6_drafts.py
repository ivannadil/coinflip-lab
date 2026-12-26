"""Slate 6 (the weekly sprint of 2026-12-26): the two classes behind the draft cards written for the power check. They
are never run on real returns; these tests pin their timing (the look-ahead scramble test) and their rules."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from qlab import cal
from qlab.backtest import leak
from qlab.strategies import incubator as inc
from qlab.strategies import slate4  # noqa: F401  (registers slate5 and slate6)

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(not (ROOT / "data" / "cache" / "daily" / "SPY.csv.gz").exists(),
                                reason="no daily data cache")


def _panel(strategy):
    from qlab.research.runner import panel_for
    return panel_for(strategy, strategy.symbols, "2021-12-31")


@pytest.mark.parametrize("name,params", [
    ("rebalance_threshold", {}), ("rebalance_threshold", {"lag": 1}),
    ("rebalance_threshold", {"bond": "TLT"}), ("last_week_reversal", {}), ("last_week_reversal", {"friday": 3}),
])
def test_leak_check_passes(name, params):
    s = inc.make(name, params)
    r = leak.check(s, _panel(s))
    assert r["ok"], r["failures"]


def test_threshold_rule_holds_at_most_one_fund():
    s = inc.make("rebalance_threshold", {})
    wn, wd = s.weights(_panel(s))
    assert set(np.unique(wd.sum(axis=1))) <= {0.0, 1.0} and (wd["IEF"] > 0).any() and (wd["SPY"] > 0).any()


def test_band_zero_is_the_days_own_drift():
    """With daily resets the signal is that day's drift from 60%, worked out here by hand."""
    s = inc.make("rebalance_threshold", {"bands": [0.0]})
    p = _panel(s)
    r = p.r_cc()[["SPY", "IEF"]].dropna()
    by_hand = 0.6 * (1 + r["SPY"]) / (0.6 * (1 + r["SPY"]) + 0.4 * (1 + r["IEF"])) - 0.6
    got = s.signal(p).reindex(r.index)
    assert np.allclose(got, by_hand, atol=1e-12)


def test_last_week_rule_recomputed_by_hand():
    s = inc.make("last_week_reversal", {})
    p = _panel(s)
    t = s.targets(p)
    px = (p.fields["ac"] if "ac" in p.fields else p.fields["c"])["SPY"]
    ends = p.sessions[(cal.month_positions(p.sessions)["from_end"] == 1).to_numpy()]
    checked = 0
    for e in ends[5:200]:
        month = pd.date_range(e.normalize().replace(day=1), e.normalize())
        fri = [d for d in month if d.weekday() == 4]
        if len(fri) < 4:
            continue
        ref = p.sessions[p.sessions.normalize() <= fri[3]][-1]
        want = 0.0 if ref == e else float(px[e] < px[ref])
        assert t[e] == want, e
        checked += 1
    assert checked > 150 and 0.2 < t.mean() < 0.7


def test_bad_params_are_refused():
    for name, bad in (("rebalance_threshold", {"lag": 2}), ("rebalance_threshold", {"bands": []}),
                      ("last_week_reversal", {"friday": 5})):
        with pytest.raises(ValueError):
            inc.make(name, bad)
