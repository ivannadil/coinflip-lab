"""Slate 5 (the weekly sprint of 2026-12-19): the two classes behind the draft cards that the power check refused
(research/memory/not-judgeable.yaml entries 1 and 2). They are never run on real returns; these tests pin their
timing (the look-ahead scramble test) and their basic shape, on the cached daily panel."""
from __future__ import annotations

from pathlib import Path

import pytest

from qlab.backtest import leak
from qlab.strategies import incubator as inc
from qlab.strategies import slate4  # noqa: F401  (registers slate5)

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(not (ROOT / "data" / "cache" / "daily" / "SPY.csv.gz").exists(),
                                reason="no daily data cache")


def _panel(strategy):
    from qlab.research.runner import panel_for
    return panel_for(strategy, strategy.symbols, "2021-12-31")


@pytest.mark.parametrize("name,params", [
    ("treasury_middle_maturity", {}), ("treasury_middle_maturity", {"lookback": 63, "months": [3, 6, 9, 12]}),
    ("fomc_bad_news_drift", {}), ("fomc_bad_news_drift", {"hold": 10}),
])
def test_leak_check_passes(name, params):
    s = inc.make(name, params)
    r = leak.check(s, _panel(s))
    assert r["ok"], r["failures"]


def test_middle_maturity_holds_one_fund_at_a_time():
    s = inc.make("treasury_middle_maturity", {})
    wn, wd = s.weights(_panel(s))
    assert (wd.sum(axis=1) <= 1.0 + 1e-12).all() and set(wd.columns[(wd > 0).any()]) <= {"SHY", "IEF", "TLT"}


def test_fomc_drift_holds_after_a_falling_decision_day_only():
    s = inc.make("fomc_bad_news_drift", {"hold": 5})
    t = s.targets(_panel(s))
    assert 0 < t.mean() < 0.5 and set(t.unique()) <= {0.0, 1.0}


def test_bad_params_are_refused():
    with pytest.raises(ValueError):
        inc.make("fomc_bad_news_drift", {"hold": 0})
    with pytest.raises(ValueError):
        inc.make("treasury_middle_maturity", {"funds": ["SHY", "IEF"]})
