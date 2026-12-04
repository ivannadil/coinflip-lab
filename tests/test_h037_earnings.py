"""H037 (research/hypotheses/H037-earnings-announcement-premium.md): the predicted-earnings window rule, on synthetic
markets only. Paper research only. Nothing here reads real prices.

Checked: the calendar (starts, the 364-day prediction), entry and exit by hand, the quiet and cycle checks, the
places and their order, the look-ahead test with the filing flags (and a planted rule that reads the next session's
flags is caught), and that filings accepted after a moment never change a decision before it.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from qlab.stocks import leak, news
from qlab.stocks.earnings_rules import PredictedEarningsWindow
from tests.test_league4_spec import random_reversal_market, weights

NY = "America/New_York"


def rule(**over):
    return PredictedEarningsWindow(**over)


def blank_panel(n_days=330, n_keys=12, seed=5):
    panel = random_reversal_market(seed=seed, n_days=n_days, n_keys=n_keys, extras=False).panel()
    D, K = panel.U.shape
    for name in news.FLAGS:
        panel.known[name] = np.zeros((D, K))
    panel.U[:] = 1.0
    return panel


def quarterly_flags(panel, offsets, every=63):
    D, K = panel.U.shape
    f = np.zeros((D, K))
    for k, off in enumerate(offsets):
        f[off::every, k] = 1.0
    panel.known["sec_202"] = f
    return f


def predicted_session(panel, e, days=364):
    return int(np.searchsorted(panel.days, panel.days[e] + pd.Timedelta(days=days)))


# ====================================================================================================== by hand
def test_starts_skip_flags_inside_the_cluster_gap():
    panel = blank_panel()
    f = np.zeros(panel.U.shape)
    f[[10, 15, 40, 61], 0] = 1.0
    S = rule().starts(f)
    assert list(np.flatnonzero(S[:, 0])) == [10, 40, 61]        # 15 is 5 after 10; 61 is 21 after 40


def test_entry_five_sessions_before_the_prediction_and_exit_on_the_actual_report():
    panel = blank_panel()
    f = quarterly_flags(panel, [3] + [500] * 11)                 # key 0 reports every 63 sessions from session 3
    e = 3
    p = predicted_session(panel, e)
    actual = [s for s in np.flatnonzero(f[:, 0]) if s > p - 5][0]
    _, N = weights(rule(), panel)
    held = np.flatnonzero(N[:, 0] > 0)
    first = held[0]
    assert first == p - 5
    run_end = first
    while N[run_end + 1, 0] > 0:
        run_end += 1
    # held overnight from the entry close to the night before the report session; sold at that session's close
    assert run_end + 1 == min(actual, p + 5)
    assert N[first, 0] == pytest.approx(1 / 40)


def test_without_a_report_it_gives_up_after_the_late_cap():
    panel = blank_panel()
    f = np.zeros(panel.U.shape)
    f[[3, 66, 129, 192], 0] = 1.0                                # the cycle stops after session 192
    panel.known["sec_202"] = f
    p = predicted_session(panel, 3)
    assert p > 192 + 50 and p < len(panel.days) - 10
    for late in (0, 2, 5):
        _, N = weights(rule(late_cap_sessions=late), panel)
        held = np.flatnonzero(N[:, 0] > 0)
        assert held[0] == p - 5
        assert held[-1] == p + late - 1                          # sold at the close of p + late


def test_a_report_already_out_this_quarter_blocks_the_entry():
    panel = blank_panel()
    f = np.zeros(panel.U.shape)
    f[[3, 66, 129, 192], 0] = 1.0
    p = predicted_session(panel, 3)
    f[p - 20, 0] = 1.0                                           # reported 15 sessions before the entry day
    panel.known["sec_202"] = f
    _, N = weights(rule(), panel)
    assert not (N[p - 5, 0] > 0)


def test_a_firm_off_its_quarterly_cycle_is_not_bought():
    panel = blank_panel()
    f = np.zeros(panel.U.shape)
    f[[3, 66], 0] = 1.0                                          # nothing for months before the predicted date
    panel.known["sec_202"] = f
    p = predicted_session(panel, 3)
    assert p - 66 > 75
    _, N = weights(rule(), panel)
    assert not (N[:, 0] > 0).any()


def test_places_fill_by_rank_then_name():
    panel = blank_panel(n_keys=12)
    quarterly_flags(panel, [3] * 12)                             # every key reports on the same sessions
    panel.rank[:] = np.arange(12, 0, -1)[None, :]                # key 11 is the most traded
    _, N = weights(rule(places=5), panel)
    p = predicted_session(panel, 3)
    bought = np.flatnonzero(N[p - 5] > 0)
    assert list(bought) == [7, 8, 9, 10, 11]
    assert (N.sum(axis=1) <= 1.0 + 1e-12).all()


def test_out_of_the_universe_on_the_entry_day_means_no_entry():
    panel = blank_panel()
    quarterly_flags(panel, [3] + [500] * 11)
    p = predicted_session(panel, 3)
    panel.U[p - 5, 0] = 0.0
    _, N = weights(rule(), panel)
    assert not (N[p - 5, 0] > 0)


def test_bad_parameters_are_refused():
    for bad in ({"lead_sessions": 0}, {"places": 0}, {"late_cap_sessions": -1}, {"cycle_min": 80},
                {"quiet_sessions": 5}, {"lead_sessions": 2.5}, {"nonsense": 1}):
        with pytest.raises(ValueError):
            rule(**bad)


def test_a_panel_without_the_flags_is_refused():
    panel = random_reversal_market(seed=5, n_days=60, n_keys=6, extras=False).panel()
    with pytest.raises(ValueError):
        weights(rule(), panel)


# ====================================================================================================== look-ahead
def leak_panel(seed=31):
    rng = np.random.default_rng(seed)
    panel = random_reversal_market(seed=seed, n_days=300, n_keys=8).panel()
    D, K = panel.U.shape
    for name in news.FLAGS:
        panel.known[name] = np.zeros((D, K))
    f = np.zeros((D, K))
    for k in range(K):
        f[int(rng.integers(0, 60))::int(rng.integers(60, 66)), k] = 1.0
    f[rng.random((D, K)) < 0.01] = 1.0                           # stray filings
    panel.known["sec_202"] = f
    return panel


def test_h037_passes_the_look_ahead_test():
    panel = leak_panel()
    _, N = weights(rule(), panel)
    assert N.sum() > 0
    for over in ({}, {"lead_sessions": 2, "late_cap_sessions": 0}):
        out = leak.check(rule(**over), panel, n_points=6, deep_days=1, idle_days=1, max_change_points=24, seed=5)
        assert out["ok"], out["failures"][:4]
        assert out["change_points_total"] > 0


class _ReadsTomorrow(PredictedEarningsWindow):
    """A planted leak: the exit looks at the next session's flag."""
    name = "planted_earnings_leak"

    def weights(self, panel):
        saved = panel.known["sec_202"]
        ahead = np.zeros_like(saved)
        ahead[:-1] = saved[1:]
        panel.known["sec_202"] = np.maximum(saved, ahead)
        try:
            return super().weights(panel)
        finally:
            panel.known["sec_202"] = saved


def test_the_look_ahead_test_catches_a_rule_that_reads_the_next_sessions_filings():
    panel = leak_panel()
    out = leak.check(_ReadsTomorrow(), panel, n_points=6, deep_days=1, idle_days=1, max_change_points=40, seed=5)
    assert not out["ok"]


def test_filings_after_a_moment_never_change_the_decisions_before_it():
    rng = np.random.default_rng(11)
    panel = blank_panel(n_days=330, n_keys=10, seed=7)
    days = panel.days
    keys = list(panel.keys)
    m = pd.DataFrame({"key": keys, "cik": np.arange(1, len(keys) + 1),
                      "valid_from": pd.Timestamp("2015-01-01"), "valid_to": pd.Timestamp("2099-12-31")})
    rows = []
    for k in range(len(keys)):
        start = int(rng.integers(0, 60))
        for s in range(start, len(days), 63):
            when = days[s].tz_localize(NY) + pd.Timedelta(hours=float(rng.choice([7.0, 16.5])))
            rows.append({"cik": k + 1, "accession": f"a{k}-{s}", "form": "8-K", "items": "2.02,9.01",
                         "accepted_utc": when.tz_convert("UTC")})
    f = pd.DataFrame(rows)
    for name, arr in news.flags(days, keys, m, f).items():
        panel.known[name] = arr
    _, N = weights(rule(), panel)
    assert N.sum() > 0
    cuts = news.cuts(days)
    for T_index in (270, 290, 310):
        T = cuts[T_index] + pd.Timedelta(minutes=7)
        later = f["accepted_utc"] > T
        g = f[~later].copy()
        moved = f[later].sample(frac=0.5, random_state=T_index).copy()
        moved["accepted_utc"] = moved["accepted_utc"] + pd.Timedelta(days=3)
        extra = pd.DataFrame({"cik": rng.integers(1, len(keys) + 1, 30), "accession": [f"y{T_index}-{i}" for i in range(30)],
                              "form": "8-K", "items": "2.02", "accepted_utc": [T + pd.Timedelta(minutes=1 + 60 * i) for i in range(30)]})
        g = pd.concat([g, moved, extra], ignore_index=True)
        for name, arr in news.flags(days, keys, m, g).items():
            panel.known[name] = arr
        _, N2 = weights(rule(), panel)
        known_by = int(np.searchsorted(cuts.asi8, T.value, side="right"))
        assert np.array_equal(N2[:known_by], N[:known_by]), f"a decision before {T} changed"
