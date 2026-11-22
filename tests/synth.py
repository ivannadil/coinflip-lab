"""Synthetic panels for tests. Synthetic data proves the software works; it is never
evidence about markets."""
from __future__ import annotations

import numpy as np
import pandas as pd

from qlab import cal
from qlab.data.panel import Panel


def panel_from_prices(sessions: pd.DatetimeIndex, opens: dict, closes: dict, rf: float = 0.0, vix=None) -> Panel:
    o = pd.DataFrame(opens, index=sessions, dtype=float)
    c = pd.DataFrame(closes, index=sessions, dtype=float)
    fields = {"o": o, "c": c, "h": np.maximum(o, c) * 1.001, "l": np.minimum(o, c) * 0.999,
              "v": pd.DataFrame(1e6, index=sessions, columns=o.columns), "raw_o": o.copy(), "raw_c": c.copy()}
    aux = {"RF": pd.Series(rf, index=sessions),
           "VIX": pd.Series(20.0 if vix is None else vix, index=sessions, dtype=float)}
    return Panel(sessions, fields, aux)


def random_panel(start="2000-01-03", end="2015-12-31", symbols=("AAA",), seed=0, night_mu=0.0, day_mu=0.0,
                 vol=0.008, bonus: pd.Series | None = None, rf: float = 0.0) -> Panel:
    """Random-walk prices on the real exchange calendar. `bonus` adds a known extra
    return to chosen sessions' day segment (a planted edge)."""
    sess = cal.sessions(start, end)
    rng = np.random.default_rng(seed)
    opens, closes = {}, {}
    for s in symbols:
        rn = rng.normal(night_mu, vol * 0.6, len(sess))
        rd = rng.normal(day_mu, vol, len(sess))
        if bonus is not None:
            rd = rd + bonus.reindex(sess).fillna(0.0).to_numpy()
        o = np.empty(len(sess))
        c = np.empty(len(sess))
        prev = 100.0
        for i in range(len(sess)):
            o[i] = prev * (1 + rn[i])
            c[i] = o[i] * (1 + rd[i])
            prev = c[i]
        opens[s], closes[s] = o, c
    vix = 15 + 10 * np.abs(np.sin(np.arange(len(sess)) / 50.0))
    return panel_from_prices(sess, opens, closes, rf=rf, vix=vix)
