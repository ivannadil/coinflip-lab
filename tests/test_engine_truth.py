"""Truth tests: cases where the right answer is known in advance."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from qlab import cal
from qlab.backtest import leak, metrics, stats
from qlab.backtest.engine import CostModel, episodes, run_backtest
from qlab.strategies import incubator as inc
from qlab.strategies.base import Strategy

from .synth import panel_from_prices, random_panel


def _w(panel, night, day, sym="AAA"):
    return (pd.DataFrame({sym: night}, index=panel.sessions, dtype=float),
            pd.DataFrame({sym: day}, index=panel.sessions, dtype=float))


def test_hand_computed_portfolio_matches_to_the_cent():
    sess = cal.sessions("2024-03-04", "2024-03-07")            # Mon..Thu, 4 sessions
    p = panel_from_prices(sess, {"AAA": [100, 101, 100, 105]}, {"AAA": [100, 102, 104, 103]})
    # hold: night+day of session 1, nothing on the night into session 2, day of session 2, flat on session 3
    wn, wd = _w(p, [0, 1, 0, 0], [0, 1, 1, 0])
    res = run_backtest(wn, wd, p, CostModel(half_spread_bps=0, slippage_bps=10))   # 10 bps per side
    c = 0.0010
    exp_d1 = (1 + (101 / 100 - 1) - c) * (1 + (102 / 101 - 1)) - 1                # buy at close of day 0
    exp_d2 = (1 + 0 - c) * (1 + (104 / 100 - 1) - c) - 1                            # sell at open, buy back at open
    exp_d3 = (1 + 0 - c) * (1 + 0) - 1                                              # sell at the close of day 2
    np.testing.assert_allclose(res.daily_excess.to_numpy(), [0.0, exp_d1, exp_d2, exp_d3], atol=1e-12)
    # $10,000 through the three days, to the cent
    assert round(10_000 * float(res.equity.iloc[-1]), 2) == round(10_000 * (1 + exp_d1) * (1 + exp_d2) * (1 + exp_d3), 2)
    ep = episodes(res, CostModel(0, 10))
    assert len(ep) == 2 and ep["segments"].tolist() == [2, 1]


def test_cash_scores_zero_and_interest_accrues_over_the_weekend():
    sess = cal.sessions("2024-03-07", "2024-03-12")            # Thu, Fri, Mon, Tue
    p = panel_from_prices(sess, {"AAA": [100, 100, 100, 100]}, {"AAA": [100, 100, 100, 100]}, rf=0.036)
    wn, wd = _w(p, [0, 0, 0, 0], [0, 0, 0, 0])
    res = run_backtest(wn, wd, p, CostModel(0, 0))
    assert np.allclose(res.daily_excess, 0.0)                    # cash earns the T-bill rate: zero excess
    assert res.daily_total.iloc[2] == pytest.approx(0.036 * 3 / 360)   # Friday close -> Monday open: 3 nights
    wn, wd = _w(p, [0, 0, 1, 0], [0, 0, 0, 0])                   # hold a flat asset over the weekend
    res = run_backtest(wn, wd, p, CostModel(0, 0))
    assert res.daily_excess.iloc[2] == pytest.approx(-0.036 * 3 / 360)  # it gave up three nights of interest


def test_long_only_and_no_leverage_are_enforced():
    p = random_panel(end="2000-06-30")
    wn, wd = _w(p, 1.5, 0.0)
    with pytest.raises(ValueError):
        run_backtest(wn, wd, p)
    wn, wd = _w(p, -0.5, 0.0)
    with pytest.raises(ValueError):
        run_backtest(wn, wd, p)


class _CheatsWithTodaysClose(Strategy):
    """Day weight uses the same day's close: impossible in real life."""
    name = "cheat_same_day"
    defaults = {}
    symbols = ["AAA"]

    def weights(self, panel):
        wn, wd = self._zeros(panel)
        wd["AAA"] = (panel.r_day()["AAA"] > 0).astype(float).to_numpy()
        return wn, wd


class _UsesPrevCloseUndeclared(Strategy):
    """Night weight reads the previous close without declaring near_close_proxy."""
    name = "undeclared_near_close"
    defaults = {}
    symbols = ["AAA"]

    def weights(self, panel):
        wn, wd = self._zeros(panel)
        wn["AAA"] = (panel.r_day()["AAA"] < 0).shift(1).fillna(False).astype(float).to_numpy()
        return wn, wd


def test_planted_lookahead_is_caught_and_honest_strategies_pass():
    p = random_panel(end="2006-12-29")
    cheat = _CheatsWithTodaysClose()
    wn, wd = cheat.weights(p)
    assert metrics.summarize(run_backtest(wn, wd, p))["sharpe"] > 5      # looks like a money machine
    assert not leak.check(cheat, p, n_dates=6)["ok"]                      # and is flagged
    assert not leak.check(_UsesPrevCloseUndeclared(), p, n_dates=6)["ok"]
    for name, params in [("turn_of_month", {"symbol": "AAA"}), ("dip_buy", {"symbol": "AAA"}),
                         ("conditional_overnight", {"symbol": "AAA"}),
                         ("event_day", {"symbol": "AAA", "events": "opex_week"}),
                         ("event_day", {"symbol": "AAA", "events": "pre_holiday", "vix_min_pct": 0.5}),
                         ("month_end_window", {"symbol": "AAA"}), ("coin_flip_control", {"symbol": "AAA"}),
                         ("random_windows", {"symbol": "AAA"})]:
        st = inc.make(name, params)
        out = leak.check(st, p, n_dates=6)
        assert out["ok"], (name, out["failures"])


def test_two_asset_and_sector_strategies_pass_the_leak_test():
    p = random_panel(end="2006-12-29", symbols=("SPY", "IEF"), seed=4)
    for lag in (0, 1):
        out = leak.check(inc.make("rebalance_flow", {"lag": lag}), p, n_dates=5)
        assert out["ok"], out["failures"]
    p9 = random_panel(end="2005-12-30", symbols=tuple(inc.SECTORS), seed=5)
    out = leak.check(inc.make("sector_intramonth_momentum"), p9, n_dates=4)
    assert out["ok"], out["failures"]


def test_planted_edge_is_found_by_the_twins():
    sess = cal.sessions("2000-01-03", "2015-12-31")
    mp = cal.month_positions(sess)
    in_window = (mp["from_end"] <= 1) | (mp["from_start"] <= 3)
    bonus = pd.Series(np.where(in_window, 0.0015, 0.0), index=sess)       # +15 bps a day inside the window
    p = random_panel(bonus=bonus, seed=11)
    st = inc.make("turn_of_month", {"symbol": "AAA"})
    wn, wd = st.weights(p)
    res = run_backtest(wn, wd, p)
    tw = stats.shift_twins(res.W, res.X, res.cost, n=1000)
    assert tw["p_value"] < 0.01
    assert metrics.summarize(res)["t_hac"] > 3


def test_noise_rarely_beats_the_twins():
    """With no edge in the data, twin p-values should be roughly uniform."""
    hits, n = 0, 60
    p = random_panel(seed=21)
    for i in range(n):
        st = inc.make("random_windows", {"symbol": "AAA", "k": 1 + i % 8, "seed": 100 + i})
        wn, wd = st.weights(p)
        res = run_backtest(wn, wd, p)
        hits += stats.shift_twins(res.W, res.X, res.cost, n=300, seed=i)["p_value"] <= 0.05
    assert hits / n <= 0.15          # expected about 5%; generous bound for 60 draws


def test_always_on_strategy_has_no_shift_twins():
    p = random_panel(end="2003-12-31")
    wn, wd = inc.make("overnight_hold", {"symbol": "AAA"}).weights(p)
    res = run_backtest(wn, wd, p)
    assert stats.shift_twins(res.W, res.X, res.cost)["applicable"] is False


def test_dividend_shows_up_in_the_night_segment_not_as_a_loss(monkeypatch):
    from qlab.data import panel as panel_mod
    sess = cal.sessions("2024-03-04", "2024-03-06")
    # $1 dividend, ex-date on the second session: price drops from 100 to 99 at the open
    raw = pd.DataFrame({"open": [100.0, 99.0, 99.0], "high": [100.5, 99.5, 99.5], "low": [99.5, 98.5, 98.5],
                        "close": [100.0, 99.0, 99.0], "adj_close": [99.0, 99.0, 99.0], "volume": [1e6] * 3,
                        "dividend": [0.0, 1.0, 0.0], "split": [0.0] * 3}, index=sess)
    monkeypatch.setattr(panel_mod.store, "load", lambda name: raw if name == "AAA" else (_ for _ in ()).throw(KeyError(name)))
    p = panel_mod.build_panel(["AAA"])
    assert p.r_night()["AAA"].iloc[1] == pytest.approx(0.0, abs=1e-9)     # holder is whole: 99 + 1 dividend
    assert p.fields["raw_o"]["AAA"].iloc[1] == 99.0
