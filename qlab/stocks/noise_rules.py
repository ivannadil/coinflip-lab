"""The stock noise test's no-edge rule (research/drafts/stock-gates/SPEC.md section 5). Paper research only.

RandomStockWindows holds random top-200 stocks over random windows placed uniformly over the sessions. It exists to
calibrate the stock gates (qlab.research.stock_noise): it is never in a registry a card or a bot can name (not in
qlab.stocks.rules, not in qlab.research.stock_runner.RULES, not in the strategy incubator).

The windows. For the session at position d of the panel, a generator made from (seed, d) alone,
numpy.random.default_rng([seed, d]), draws how many windows start that session, Poisson with mean
windows_per_year / 252, and then, window by window, its holding length h, uniform in 1 to hold_max sessions
(integers(1, hold_max + 1)), and a number u, uniform in [0, 1) (random()). So the windows depend on nothing but the
seed and the session's position.

The holdings. At the close of a window's start session d the rule buys the key at position floor(u x n) among the n
keys that are in the universe that day (U = 1), have traded by 15:30 (a bar close in the bars that end by the 15:30
cut, 12:30 on an early close) and are not held, ordered by key name; windows starting the same session are filled one
after another. It sells at the close of d + h. Each holding is 1 / places of capital; when all places are taken, or no
key qualifies, the window is skipped. At each close the holdings due are sold first, so their places (and keys) are
free for that close's windows; a key sold and picked again at the same close simply stays held.

It reads no price, return or volume beyond "traded by 15:30" and the universe, so it passes the look-ahead test and
its weights do not change when every return in the panel changes while the universe and the trading flags stay.
"""
from __future__ import annotations

import numpy as np

from .base import StockStrategy
from .panel import StockPanel, decision_bars
from .rules import _bars_from_nights, _check_bars, last_trade_by, name_order

SESSIONS_PER_YEAR = 252


def _number(value) -> float:
    """value as a float; NaN for anything that is not a number (a bool is not one)."""
    if isinstance(value, (bool, str, bytes)):
        return float("nan")
    try:
        return float(value)
    except (TypeError, ValueError, OverflowError):
        return float("nan")


def _whole(value, name: str, low: int) -> int:
    v = _number(value)
    if not (np.isfinite(v) and v.is_integer() and v >= low):
        raise ValueError(f"random_stock_windows: {name} must be a whole number of at least {low}, not {value!r}")
    return int(v)


class RandomStockWindows(StockStrategy):
    name = "random_stock_windows"
    version = "1"
    defaults = {"bar_minutes": 30, "seed": 0, "windows_per_year": 252, "hold_max": 10, "places": 20}

    def __init__(self, **params):
        super().__init__(**params)
        if _number(self.params["bar_minutes"]) not in (15.0, 30.0):
            raise ValueError("random_stock_windows: bar_minutes must be 30 or 15")
        self.bar_minutes = int(self.params["bar_minutes"])
        _whole(self.params["seed"], "seed", 0)
        _whole(self.params["hold_max"], "hold_max", 1)
        _whole(self.params["places"], "places", 1)
        wpy = _number(self.params["windows_per_year"])
        if not (np.isfinite(wpy) and wpy > 0):
            raise ValueError("random_stock_windows: windows_per_year must be a number above 0, not "
                             f"{self.params['windows_per_year']!r}")

    def windows(self, n_sessions: int) -> list[list[tuple[int, float]]]:
        """For each session position d from 0 to n_sessions - 1: the windows that start there, each (h, u)."""
        seed, hold_max = int(self.params["seed"]), int(self.params["hold_max"])
        mean = float(self.params["windows_per_year"]) / SESSIONS_PER_YEAR
        out = []
        for d in range(int(n_sessions)):
            rng = np.random.default_rng([seed, d])
            starts = []
            for _ in range(int(rng.poisson(mean))):
                h = int(rng.integers(1, hold_max + 1))
                u = float(rng.random())
                starts.append((h, u))
            out.append(starts)
        return out

    def traded_by_cut(self, panel: StockPanel) -> np.ndarray:
        """D x K: the key traded in a bar that ends by the 15:30 cut (12:30 on an early close)."""
        last = decision_bars(panel.n_bars, panel.bar_minutes) - 1
        return np.isfinite(last_trade_by(panel.c, last))

    def weights(self, panel: StockPanel):
        _check_bars(self, panel)
        D, B, K = panel.o.shape
        W, N = self._zeros(panel)
        if D == 0 or K == 0:
            return W, N
        ok = (panel.U == 1) & self.traded_by_cut(panel)
        by_name = np.argsort(name_order(panel.keys), kind="stable")      # key positions in name order
        places = int(self.params["places"])
        size = 1.0 / places
        sell = np.full(K, -1, dtype=np.int64)                            # the close each held key is sold at
        for d, starts in enumerate(self.windows(D)):
            sell[sell == d] = -1                                         # sold at this close
            for h, u in starts:
                held = sell >= 0
                if int(held.sum()) >= places:
                    continue                                             # every place taken: the window is skipped
                pool = by_name[(ok[d] & ~held)[by_name]]
                if not len(pool):
                    continue
                sell[pool[min(int(np.floor(u * len(pool))), len(pool) - 1)]] = d + h
            N[d] = np.where(sell > d, size, 0.0)
        return _bars_from_nights(N, panel), N
