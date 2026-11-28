"""VIX from Cboe: rows on closed days and extreme prints are reported, and never reach research.

Found in the week-1 review (2026-11-27): Cboe's own file has a row dated Thanksgiving 2026-11-26
and a 2026-11-23 low of 15.39 against an open of 31.38 and a close of 26.62.
"""
import numpy as np
import pandas as pd

from qlab import cal
from qlab.data import validate

from .live_fixtures import lab, write_cache  # noqa: F401


def _index_bars(start="2026-11-02", end="2026-11-25", extra=()):
    idx = cal.sessions(start, end).append(pd.DatetimeIndex(list(extra))).sort_values()
    df = pd.DataFrame({"open": 20.0, "high": 21.0, "low": 19.0, "close": 20.5}, index=idx)
    df.index.name = "date"
    return df


def test_index_check_reports_closed_day_rows_and_extreme_prints_without_failing():
    df = _index_bars(extra=["2026-11-26"])                      # Thanksgiving: the exchange was closed
    df.loc["2026-11-23", ["open", "high", "low", "close"]] = [31.38, 35.08, 15.39, 26.62]
    rep = validate.check_index("VIX", df)
    assert rep["ok"] and rep["hard_failures"] == []
    text = " | ".join(rep["warnings"])
    assert "1 rows on days the exchange was closed (latest 2026-11-26)" in text
    assert "1 bars with a high or low far outside" in text and "2026-11-23" in text


def test_index_check_fails_bars_that_cannot_be_real():
    df = _index_bars()
    df.loc["2026-11-10", "high"] = 18.0                         # below its own low
    df.loc["2026-11-12", "close"] = 0.0
    rep = validate.check_index("VIX", df)
    assert not rep["ok"]
    assert any("high < low" in h for h in rep["hard_failures"])
    assert any("non-positive" in h for h in rep["hard_failures"])


def test_research_panels_drop_vix_rows_for_closed_days(lab):  # noqa: F811
    from qlab import config
    from qlab.data.panel import build_panel

    write_cache()
    path = config.CACHE / "daily" / "VIX.csv.gz"
    vix = pd.read_csv(path, index_col=0, parse_dates=True)
    vix.loc[pd.Timestamp("2025-11-27")] = [99.0, 99.0, 99.0, 99.0]      # Thanksgiving 2025
    vix.sort_index().to_csv(path, compression="gzip", float_format="%.6f")
    panel = build_panel(["SPY"])
    v = panel.aux["VIX"]
    assert v.index.equals(panel.sessions) and pd.Timestamp("2025-11-27") not in v.index
    assert np.isclose(v.loc["2025-11-28"], vix.loc["2025-11-28", "close"])      # not the closed day's value
    assert not np.isclose(v, 99.0).any()
