"""New strategy classes from the 2026-11-28 sprint: look-ahead scramble test and the
behaviour each card states. Synthetic prices prove the software, never the market."""
from __future__ import annotations

import numpy as np
import pandas as pd

from qlab import cal
from qlab.backtest import leak
from qlab.strategies import incubator as inc
from tests.synth import random_panel


def test_new_classes_pass_the_leak_test():
    p2 = random_panel(end="2006-12-29", symbols=("SPY", "IEF"), seed=4)
    for side in ("stock", "bond"):
        for lag in (0, 1):
            out = leak.check(inc.make("rebalance_flow_side", {"side": side, "lag": lag}), p2, n_dates=5)
            assert out["ok"], (side, lag, out["failures"])
    p = random_panel(end="2006-12-29", symbols=("SPY",), seed=7)
    for params in ({}, {"reports": "CPI", "segment": "day"}, {"reports": "EMPSIT", "segment": "night"}):
        out = leak.check(inc.make("macro_event_day", params), p, n_dates=6)
        assert out["ok"], (params, out["failures"])
    out = leak.check(inc.make("monthly_trend", {}), p, n_dates=6)
    assert out["ok"], out["failures"]


def test_one_side_is_the_parent_with_the_other_side_in_cash():
    p = random_panel(end="2006-12-29", symbols=("SPY", "IEF"), seed=4)
    pn, pd_ = inc.make("rebalance_flow").weights(p)
    sn, sd = inc.make("rebalance_flow_side", {"side": "stock"}).weights(p)
    bn, bd = inc.make("rebalance_flow_side", {"side": "bond"}).weights(p)
    assert (sd["SPY"] == pd_["SPY"]).all() and (sd["IEF"] == 0).all()
    assert (bd["IEF"] == pd_["IEF"]).all() and (bd["SPY"] == 0).all()
    assert ((sd + bd) == pd_).all().all() and ((sn + bn) == pn).all().all()
    tn, td = inc.make("rebalance_flow_side", {"side": "stock"}).null_weights(p, np.random.default_rng(1))
    assert (td["IEF"] == 0).all() and td["SPY"].sum() > 0


def test_macro_days_are_the_release_sessions_held_close_to_close():
    p = random_panel(start="2019-01-02", end="2019-12-31", symbols=("SPY",), seed=1)
    wn, wd = inc.make("macro_event_day", {"reports": "EMPSIT"}).weights(p)
    held = list(wd.index[wd["SPY"] > 0].strftime("%Y-%m-%d"))
    assert "2019-02-01" in held and "2019-03-08" in held and len(held) == 12
    assert (wn["SPY"] == wd["SPY"]).all()                         # night before plus the day itself
    dates = inc.load_macro_dates(("CPI",))
    assert pd.Timestamp("2013-10-30") not in dates               # delayed release, scheduled == 0, left out


def test_monthly_trend_switches_only_at_the_first_open_of_a_month():
    p = random_panel(end="2006-12-29", symbols=("SPY",), seed=7)
    wn, wd = inc.make("monthly_trend", {}).weights(p)
    mp = cal.month_positions(p.sessions)
    change = wd["SPY"].diff().fillna(0) != 0
    assert (mp["from_start"][change] == 1).all()
    assert (wn["SPY"] == wd["SPY"].shift(1).fillna(0)).all()
    assert wd["SPY"].iloc[:200].sum() == 0                        # needs ten month-ends first
