"""The slow trend sleeve (card H022): look-ahead scramble test and the behaviour the
card states. Synthetic prices prove the software, never the market."""
from __future__ import annotations

import numpy as np

from qlab import cal
from qlab.backtest import leak
from qlab.strategies import incubator as inc
from tests.synth import random_panel

FUNDS = ("SPY", "EFA", "EEM", "IEF", "GLD")


def test_the_basket_passes_the_leak_test_and_is_strict():
    p = random_panel(end="2008-12-31", symbols=FUNDS, seed=11)
    for params in ({}, {"months": 12}, {"months": 8}, {"symbols": ["SPY", "EFA", "IEF", "GLD"]}):
        st = inc.make("monthly_trend_basket", params)
        assert st.near_close_proxy is False
        out = leak.check(st, p, n_dates=6)
        assert out["ok"], (params, out["failures"])


def test_each_fund_follows_the_single_fund_rule_in_its_own_slot():
    p = random_panel(end="2008-12-31", symbols=FUNDS, seed=11)
    bn, bd = inc.make("monthly_trend_basket", {}).weights(p)
    for sym in FUNDS:
        sn, sd = inc.make("monthly_trend", {"symbol": sym}).weights(p)
        assert np.allclose(bd[sym], 0.2 * sd[sym]) and np.allclose(bn[sym], 0.2 * sn[sym])
    total = bd.sum(axis=1)
    assert total.max() <= 1.0 + 1e-12 and total.min() >= 0.0
    assert set(np.round(bd.to_numpy().ravel(), 10)) <= {0.0, 0.2}
    assert 0.2 < total.mean() < 0.9                     # some funds on, some off, most of the time


def test_slots_switch_only_at_the_first_open_of_a_month_and_wait_for_ten_month_ends():
    p = random_panel(end="2008-12-31", symbols=FUNDS, seed=11)
    wn, wd = inc.make("monthly_trend_basket", {}).weights(p)
    mp = cal.month_positions(p.sessions)
    for sym in FUNDS:
        change = wd[sym].diff().fillna(0) != 0
        assert (mp["from_start"][change] == 1).all()
        assert (wn[sym] == wd[sym].shift(1).fillna(0)).all()   # a night carries the day before it
    first_ten = (mp["from_end"] == 1).cumsum() < 10            # sessions before the tenth month-end
    assert wd[first_ten.to_numpy()].to_numpy().sum() == 0


def test_a_basket_of_four_uses_quarter_slots():
    p = random_panel(end="2008-12-31", symbols=FUNDS, seed=11)
    _, wd = inc.make("monthly_trend_basket", {"symbols": ["SPY", "EFA", "IEF", "GLD"]}).weights(p)
    assert list(wd.columns) == ["SPY", "EFA", "IEF", "GLD"]
    assert set(np.round(wd.to_numpy().ravel(), 10)) <= {0.0, 0.25}
