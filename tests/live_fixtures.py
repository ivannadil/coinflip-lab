"""Shared helpers for the live-side tests.

Every test gets a throwaway project home (QLAB_HOME pointed at a temp folder) with
synthetic prices on the real exchange calendar. Nothing touches the real paper
book, and nothing touches the network: quotes come from the synthetic cache and
the notifier is built with an empty environment, so it can only write to a file.

Synthetic prices are for testing the software. They are not market evidence.
"""
from __future__ import annotations

import importlib
import json
import os

import numpy as np
import pandas as pd
import pytest

NY = "America/New_York"


def ny(text: str) -> pd.Timestamp:
    return pd.Timestamp(text, tz=NY)


def write_cache(symbols=("SPY", "TLT", "IEF"), start="2025-06-02", end="2026-12-31", seed=1,
                shocks: dict | None = None, dividends: dict | None = None) -> None:
    """Random-walk daily bars for each symbol, plus VIX and the T-bill series.

    shocks: {(symbol, "YYYY-MM-DD"): open-to-close return} to force a move on a day.
    dividends: {(symbol, "YYYY-MM-DD"): cash per share} with that ex-date.
    """
    from qlab import cal, config

    sess = cal.sessions(start, end)
    n = len(sess)
    rng = np.random.default_rng(seed)
    folder = config.CACHE / "daily"
    folder.mkdir(parents=True, exist_ok=True)
    shocks, dividends = shocks or {}, dividends or {}
    for k, sym in enumerate(symbols):
        r_night = rng.normal(0.0002, 0.004, n)
        r_day = rng.normal(0.0002, 0.007, n)
        div = np.zeros(n)
        for i, d in enumerate(sess):
            key = (sym, d.strftime("%Y-%m-%d"))
            if key in shocks:
                r_day[i] = shocks[key]
            if key in dividends:
                div[i] = dividends[key]
        open_, close = np.empty(n), np.empty(n)
        prev = 100.0 * (k + 1)
        for i in range(n):
            open_[i] = (prev - div[i]) * (1.0 + r_night[i])
            close[i] = open_[i] * (1.0 + r_day[i])
            prev = close[i]
        factor = np.ones(n)
        for i in range(n - 1, 0, -1):
            factor[i - 1] = factor[i] * (1.0 - div[i] / close[i - 1]) if div[i] > 0 else factor[i]
        df = pd.DataFrame({
            "open": open_, "high": np.maximum(open_, close) * 1.002, "low": np.minimum(open_, close) * 0.998,
            "close": close, "adj_close": close * factor, "volume": 1_000_000.0, "dividend": div, "split": 0.0,
        }, index=sess)
        df.index.name = "date"
        df.to_csv(folder / f"{sym}.csv.gz", compression="gzip", float_format="%.8f")
    vix = pd.DataFrame({"open": 18.0, "high": 19.0, "low": 17.0, "close": 18.0 + rng.normal(0, 1.0, n)}, index=sess)
    vix.index.name = "date"
    vix.to_csv(folder / "VIX.csv.gz", compression="gzip", float_format="%.6f")
    irx = pd.DataFrame({"open": 4.0, "high": 4.0, "low": 4.0, "close": 4.0, "adj_close": 4.0, "volume": 0.0,
                        "dividend": 0.0, "split": 0.0}, index=sess)
    irx.index.name = "date"
    irx.to_csv(folder / "_IRX.csv.gz", compression="gzip", float_format="%.6f")


def write_fomc(dates: list[str]) -> None:
    from qlab import config

    config.REFERENCE.mkdir(parents=True, exist_ok=True)
    rows = ["date,scheduled,kind,source_url"] + [f"{d},1,meeting,test" for d in dates]
    (config.REFERENCE / "fomc_dates.csv").write_text("\n".join(rows) + "\n")


def make_settings(bots, **system_overrides):
    from qlab.live.settings import DEFAULT_SYSTEM, Settings, _merge
    from qlab.portfolio.risk import RiskLimits

    return Settings(system=_merge(DEFAULT_SYSTEM, system_overrides), limits=RiskLimits(), bots=list(bots))


def bot(bot_id: str, strategy: str, stage: str = "paper", frac: float = 0.2, **kw):
    from qlab.live.settings import BotSpec

    params = kw.pop("params", {})
    return BotSpec(id=bot_id, strategy=strategy, params=params, stage=stage, capital_fraction=frac, **kw)


class Lab:
    def __init__(self, home):
        from qlab.live.paths import Paths

        self.home = home
        self.paths = Paths.live().ensure()

    def tick(self, when: str, settings, quotes=None):
        from qlab.live import quotes as qmod
        from qlab.live import tick as tick_mod
        from qlab.notify.discord import Notifier

        now = ny(when)
        if quotes is None:
            quotes = qmod.ReplayQuotes(now.tz_localize(None).normalize())
        return tick_mod.tick(now, paths=self.paths, settings=settings, quotes=quotes, refresh=None,
                             notifier=Notifier(self.paths, env={}))

    def day(self, date: str, settings, times=("08:45", "09:36", "15:30", "16:11"), quotes=None):
        return [self.tick(f"{date} {t}", settings, quotes) for t in times]

    def broker(self):
        from qlab.execution.sim import SimBroker

        return SimBroker(self.paths.paper_db)

    def state(self):
        from qlab.live.state import StateStore

        return StateStore(self.paths.paper_db)

    def notifications(self) -> list[dict]:
        if not self.paths.notifications.exists():
            return []
        return [json.loads(line) for line in self.paths.notifications.read_text().splitlines() if line.strip()]

    def raw(self, symbol: str, date: str, col: str) -> float:
        from qlab.data import store

        return float(store.load(symbol).loc[pd.Timestamp(date), col])


@pytest.fixture
def lab(tmp_path):
    """A temp QLAB_HOME with qlab.config pointed at it for the length of one test."""
    old_env = os.environ.get("QLAB_HOME")
    os.environ["QLAB_HOME"] = str(tmp_path)
    import qlab.config as config

    importlib.reload(config)
    from qlab.data import store

    old_manifest = store.MANIFEST
    store.MANIFEST = config.CACHE / "manifest.json"
    config.ensure_dirs()
    try:
        yield Lab(tmp_path)
    finally:
        if old_env is None:
            os.environ.pop("QLAB_HOME", None)
        else:
            os.environ["QLAB_HOME"] = old_env
        importlib.reload(config)
        store.MANIFEST = old_manifest
