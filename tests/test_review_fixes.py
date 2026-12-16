"""Tests for defects found by the code review of 2026-11-29 (other than the minute-data ones,
which are in test_minute_data.py)."""
from __future__ import annotations

import numpy as np
import pytest

from qlab.research import cards
from qlab.strategies import incubator as inc
from tests.synth import random_panel


def test_the_one_sided_twin_holds_whole_windows_and_not_a_subset_of_the_rules_own_trades():
    p = random_panel(end="2012-12-31", symbols=("SPY", "IEF"), seed=4)
    parent_n, parent_d = inc.make("rebalance_flow").weights(p)
    window = ((parent_d["SPY"] + parent_d["IEF"]) > 0)                       # the parent's sessions, either fund
    months = p.sessions.to_period("M")
    for side, own, other in (("stock", "SPY", "IEF"), ("bond", "IEF", "SPY")):
        st = inc.make("rebalance_flow_side", {"side": side})
        _, sd = st.weights(p)
        outside_own = 0
        seen_all, seen_none = False, False
        for seed in range(40):
            tn, td = st.null_weights(p, np.random.default_rng(seed))
            assert (td[other] == 0).all() and (tn[other] == 0).all()       # the other fund is never held
            held = td[own] > 0
            assert not (held & ~window).any()                              # never outside the parent's window
            outside_own += int((held & (sd[own] == 0)).sum())
            for m in months.unique():
                in_month = (months == m) & window.to_numpy()
                if not in_month.any():
                    continue
                share = held[in_month].mean()
                assert share in (0.0, 1.0), (side, seed, str(m))           # a whole window or nothing
                seen_all |= share == 1.0
                seen_none |= share == 0.0
        assert outside_own > 0, "the twin must be able to hold window sessions the rule itself skips"
        assert seen_all and seen_none
        a = st.null_weights(p, np.random.default_rng(1))[1]
        assert not np.allclose(a, sd)                                       # and it is not the rule itself


def test_the_one_sided_twin_is_fair_when_there_is_no_signal():
    """With prices that carry no information the rule should beat its twins about one time in twenty."""
    from qlab.backtest.engine import CostModel, run_backtest
    wins, trials = 0, 30
    for k in range(trials):
        p = random_panel(end="2010-12-31", symbols=("SPY", "IEF"), seed=100 + k, day_mu=0.0004)
        st = inc.make("rebalance_flow_side", {"side": "stock"})
        wn, wd = st.weights(p)
        actual = run_backtest(wn, wd, p, CostModel()).daily_excess.mean()
        rng = np.random.default_rng(k)
        twins = np.array([run_backtest(*st.null_weights(p, rng), p, CostModel()).daily_excess.mean() for _ in range(60)])
        wins += (1 + (twins >= actual).sum()) / 61 <= 0.05
    assert wins / trials <= 0.2, wins / trials                              # it was 17 of 40 with the old twin


def test_macro_event_day_refuses_a_misspelt_report_name():
    p = random_panel(start="2019-01-02", end="2019-12-31", symbols=("SPY",), seed=1)
    for bad in ("CPl", "PAYROLLS", "CPI,EMPSITT", ""):
        with pytest.raises(ValueError, match="unknown report"):
            inc.make("macro_event_day", {"reports": bad}).weights(p)
    for good in ("CPI", "EMPSIT", "CPI,EMPSIT", "EMPSIT, CPI"):
        inc.make("macro_event_day", {"reports": good}).weights(p)


def test_a_card_with_a_misspelt_twin_kind_is_refused(tmp_path):
    text = """---
id: H999
title: test card
family: test
status: CARD
novelty: test
strategy: dip_buy
params: {}
'null': %s
t_hurdle: 3.0
new_family: {reason: made up for a test, checked_by: the test}
power: {checked_on: '2026-12-16', sims: 200, p_all: 0.9, verdict: judgeable, source: made up, edge_annual: 0.05}
---

body
"""
    good = tmp_path / "H999-good.md"
    good.write_text(text % "custom")
    assert cards.parse(good).meta["null"] == "custom"
    bad = tmp_path / "H999-bad.md"
    bad.write_text(text % "costum")
    with pytest.raises(ValueError, match="unknown coin-flip twin"):
        cards.parse(bad)


def test_the_release_date_loader_refuses_names_it_does_not_know():
    assert len(inc.load_macro_dates("CPI")) == len(inc.load_macro_dates(("CPI",))) > 300     # a bare string is one name
    assert len(inc.load_macro_dates(("CPI", "EMPSIT"))) > len(inc.load_macro_dates(("CPI",)))
    for bad in (("cpi",), ("CPI", "PPI"), ()):
        with pytest.raises(ValueError, match="unknown report"):
            inc.load_macro_dates(bad)
