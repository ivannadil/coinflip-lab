"""Spread sampling (qlab/data/quotes.py). Offline: the quotes API is replaced by a fake."""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from qlab import cal
from qlab.data import minute, quotes


def q(ts: str, bid: float, ask: float) -> dict:
    return {"t": ts, "bp": bid, "ap": ask, "bs": 1, "as": 1}


def test_spread_is_weighted_by_how_long_each_quote_stood():
    end = pd.Timestamp("2024-01-02T15:30:10Z")
    frame = pd.DataFrame([q("2024-01-02T15:30:00Z", 99.99, 100.01),      # 2 cents for 8 seconds
                          q("2024-01-02T15:30:08Z", 99.98, 100.02)])     # 4 cents for 2 seconds
    out = quotes.time_weighted_spread(frame, end)
    assert out["quotes"] == 2
    assert out["spread_cents"] == pytest.approx(0.8 * 2 + 0.2 * 4)
    assert out["spread_bps"] == pytest.approx((0.8 * 0.02 + 0.2 * 0.04) / 100.0 * 1e4)
    assert out["mid"] == pytest.approx(100.0)


def test_bad_quotes_are_dropped_and_an_empty_window_gives_nothing():
    end = pd.Timestamp("2024-01-02T15:30:10Z")
    frame = pd.DataFrame([q("2024-01-02T15:30:00Z", 100.02, 100.00),     # crossed: dropped
                          q("2024-01-02T15:30:01Z", 0.0, 100.00),        # no bid: dropped
                          q("2024-01-02T15:30:02Z", 99.99, 100.01)])
    out = quotes.time_weighted_spread(frame, end)
    assert out["quotes"] == 1 and out["spread_cents"] == pytest.approx(2.0)
    assert quotes.time_weighted_spread(frame.iloc[:2], end) is None
    assert quotes.time_weighted_spread(pd.DataFrame(columns=["t", "bp", "ap"]), end) is None


def test_sample_sessions_are_full_days_spread_over_every_quarter():
    days = quotes.sample_sessions(start="2023-01-01", end="2023-12-31", per_quarter=2, seed=7)
    assert len(days) == 8 and days == sorted(days)
    assert [d.quarter for d in days] == [1, 1, 2, 2, 3, 3, 4, 4]
    assert not any(cal.is_early_close(d) for d in days)
    assert days == quotes.sample_sessions(start="2023-01-01", end="2023-12-31", per_quarter=2, seed=7)   # repeatable


def test_window_asks_for_ten_seconds_in_new_york_time_and_follows_pages(monkeypatch):
    asked = []
    pages = [{"quotes": [q("2024-07-01T14:30:00Z", 99.99, 100.01)], "next_page_token": "p2"},
             {"quotes": [q("2024-07-01T14:30:05Z", 99.99, 100.03)], "next_page_token": None}]
    monkeypatch.setattr(minute, "_get", lambda path, params, session=None: asked.append((path, dict(params))) or pages[len(asked) - 1])
    out = quotes.window("SPY", pd.Timestamp("2024-07-01"), "10:30")
    assert asked[0][0] == "/v2/stocks/SPY/quotes"
    assert asked[0][1]["start"] == "2024-07-01T14:30:00Z" and asked[0][1]["end"] == "2024-07-01T14:30:10Z"   # summer time
    assert asked[1][1]["page_token"] == "p2" and out["complete"] is True
    assert out["spread_cents"] == pytest.approx(0.5 * 2 + 0.5 * 4)


def test_a_window_cut_at_the_page_limit_is_marked_incomplete(monkeypatch):
    calls = []
    def fake(path, params, session=None):
        calls.append(1)
        return {"quotes": [q(f"2024-01-02T15:30:0{len(calls)}Z", 99.99, 100.01)], "next_page_token": "more"}
    monkeypatch.setattr(minute, "_get", fake)
    out = quotes.window("SPY", pd.Timestamp("2024-01-02"), "10:30")
    assert len(calls) == quotes.MAX_PAGES and out["complete"] is False


def test_measure_skips_windows_already_saved_and_the_summary_halves_the_median(tmp_path, monkeypatch):
    monkeypatch.setattr(quotes, "SAMPLES", tmp_path / "samples.csv")
    monkeypatch.setattr(quotes, "SUMMARY", tmp_path / "summary.json")
    monkeypatch.setattr(quotes, "sample_sessions", lambda per_quarter=2: [pd.Timestamp("2024-01-02"), pd.Timestamp("2025-01-02")])
    monkeypatch.setattr(quotes, "_first_stored_day", lambda symbol: None)
    seen = []
    def fake_window(symbol, day, moment):
        seen.append((symbol, str(day.date()), moment))
        width = 2.0 if day.year == 2024 else 6.0
        return {"quotes": 5, "spread_bps": width, "spread_cents": width, "mid": 100.0, "complete": True}
    monkeypatch.setattr(quotes, "window", fake_window)
    df = quotes.measure(["SPY"], verbose=False)
    assert len(df) == 2 * len(quotes.MOMENTS) and len(seen) == len(df)
    quotes.measure(["SPY"], verbose=False)
    assert len(seen) == 2 * len(quotes.MOMENTS)                           # nothing was fetched twice
    out = quotes.summarise()
    assert out["SPY"]["half_spread_bps"] == {2024: 1.0, 2025: 3.0}
    assert json.loads(quotes.SUMMARY.read_text())["symbols"]["SPY"]["windows"] == len(df)


def test_quote_times_with_and_without_fractions_of_a_second_are_both_read():
    """The API writes whole seconds without a fraction (2016-02-29T14:31:06Z) and others with up to
    nine digits. A real run on 2026-11-29 failed on exactly this mix."""
    end = pd.Timestamp("2016-02-29T14:31:10Z")
    frame = pd.DataFrame([q("2016-02-29T14:31:00.123456789Z", 99.99, 100.01),
                          q("2016-02-29T14:31:06Z", 99.98, 100.02),
                          q("2016-02-29T14:31:08.5Z", 99.99, 100.01)])
    out = quotes.time_weighted_spread(frame, end)
    assert out["quotes"] == 3
    seconds = np.array([6 - 0.123456789, 2.5, 1.5])
    assert out["spread_cents"] == pytest.approx(float((np.array([2.0, 4.0, 2.0]) * seconds).sum() / seconds.sum()))


def test_window_reads_a_page_with_mixed_time_formats(monkeypatch):
    page = {"quotes": [q("2016-02-29T14:31:00Z", 99.99, 100.01), q("2016-02-29T14:31:05.25Z", 99.99, 100.03)],
            "next_page_token": None}
    monkeypatch.setattr(minute, "_get", lambda path, params, session=None: page)
    out = quotes.window("SPY", pd.Timestamp("2016-02-29"), "09:31")
    assert out["quotes"] == 2 and out["complete"] is True
