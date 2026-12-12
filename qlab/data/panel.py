"""The Panel: aligned daily data on the exchange calendar, with the two return
segments every session has.

    night[t] = adjusted open[t]  / adjusted close[t-1] - 1   (close -> next open)
    day[t]   = adjusted close[t] / adjusted open[t]    - 1   (open -> close)

"Adjusted" means total-return: each day's OHLC is scaled by adj_close/close, so a
dividend shows up in the night segment that crosses the ex-date instead of looking
like an overnight loss.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .. import cal
from . import store

PRICE_FIELDS = ("o", "h", "l", "c")


@dataclass
class Panel:
    sessions: pd.DatetimeIndex
    fields: dict[str, pd.DataFrame]            # o, h, l, c (adjusted), v, raw_o, raw_c, dividend (cash, ex-date)
    aux: dict[str, pd.Series] = field(default_factory=dict)  # VIX (close), RF (annual, decimal)

    @property
    def symbols(self) -> list[str]:
        return list(self.fields["c"].columns)

    def r_night(self) -> pd.DataFrame:
        return self.fields["o"] / self.fields["c"].shift(1) - 1.0

    def r_day(self) -> pd.DataFrame:
        return self.fields["c"] / self.fields["o"] - 1.0

    def r_cc(self) -> pd.DataFrame:
        return self.fields["c"] / self.fields["c"].shift(1) - 1.0

    def copy(self) -> "Panel":
        return Panel(self.sessions.copy(), {k: v.copy() for k, v in self.fields.items()},
                     {k: v.copy() for k, v in self.aux.items()})

    def truncate(self, end) -> "Panel":
        end = pd.Timestamp(end)
        keep = self.sessions[self.sessions <= end]
        return Panel(keep, {k: v.loc[keep] for k, v in self.fields.items()},
                     {k: v.loc[keep] for k, v in self.aux.items()})

    def window(self, start, end) -> "Panel":
        keep = self.sessions[(self.sessions >= pd.Timestamp(start)) & (self.sessions <= pd.Timestamp(end))]
        return Panel(keep, {k: v.loc[keep] for k, v in self.fields.items()},
                     {k: v.loc[keep] for k, v in self.aux.items()})

    def extend(self, n: int = 1) -> "Panel":
        """Append the next n calendar sessions with empty (NaN) data.

        Live decisions for a session are made before its data exists; a strategy
        that obeys the information rules gives the same answer on an empty row.
        """
        future = cal.sessions(self.sessions[-1] + pd.Timedelta(days=1), self.sessions[-1] + pd.Timedelta(days=10 + 2 * n))[:n]
        idx = self.sessions.append(future)
        return Panel(idx, {k: v.reindex(idx) for k, v in self.fields.items()},
                     {k: v.reindex(idx) for k, v in self.aux.items()})

    def first_valid(self, symbol: str) -> pd.Timestamp:
        return self.fields["c"][symbol].first_valid_index()


def build_panel(symbols: list[str], start: str | None = None, end: str | None = None) -> Panel:
    frames = {s: store.load(s) for s in symbols}
    first = min(f.index[0] for f in frames.values())
    last = max(f.index[-1] for f in frames.values())
    lo = max(pd.Timestamp(start), first) if start else first
    hi = min(pd.Timestamp(end), last) if end else last
    sess = cal.sessions(lo, hi)

    cols: dict[str, dict[str, pd.Series]] = {k: {} for k in (*PRICE_FIELDS, "v", "raw_o", "raw_c", "dividend")}
    for sym, f in frames.items():
        f = f.reindex(sess)
        factor = f["adj_close"] / f["close"]
        cols["o"][sym] = f["open"] * factor
        cols["h"][sym] = f["high"] * factor
        cols["l"][sym] = f["low"] * factor
        cols["c"][sym] = f["adj_close"]
        cols["v"][sym] = f["volume"]
        cols["raw_o"][sym] = f["open"]
        cols["raw_c"][sym] = f["close"]
        # cash per share on the ex-date, as stored (card H042's XA09 reads it); data only, never a price
        cols["dividend"][sym] = f["dividend"] if "dividend" in f.columns else pd.Series(np.nan, index=sess)
    fields = {k: pd.DataFrame(v, index=sess) for k, v in cols.items()}

    aux: dict[str, pd.Series] = {}
    try:
        aux["VIX"] = store.load("VIX")["close"].reindex(sess)
    except Exception:  # noqa: BLE001 - optional series
        aux["VIX"] = pd.Series(np.nan, index=sess)
    try:
        irx = store.load("^IRX")["close"].reindex(sess).ffill()
        aux["RF"] = (irx / 100.0).clip(lower=0.0)
    except Exception:  # noqa: BLE001
        aux["RF"] = pd.Series(0.0, index=sess)
    return Panel(sess, fields, aux)
