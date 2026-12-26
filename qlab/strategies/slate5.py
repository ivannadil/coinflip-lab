"""Slate 5: classes for the power checks of the weekly sprint of 2026-12-19. PAPER research only.

One class per draft card in research/drafts/slate-5/. No live bot uses any class here. Written to the letter of the
draft cards and research/CONVENTIONS.md (strict timing: a target decided after the close of t is traded at the next
opening auction).

Registration: added to incubator.REGISTRY at the bottom; slate4 imports this module at its bottom.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .. import cal
from . import incubator as _inc
from .base import Strategy


def _strict(target: pd.Series) -> tuple[pd.Series, pd.Series]:
    """As slate4._strict: day[t+1] and night[t+2] carry target[t]; nothing is held before the first decision."""
    return target.shift(2).fillna(0.0), target.shift(1).fillna(0.0)


class TreasuryMiddleMaturity(Strategy):
    """Draft card S5A: hold the middle-ranked of three Treasury funds, re-ranked twice a year.

    After the close of the last session of June and of December, rank the funds by their adjusted-close return over
    the last `lookback` sessions (to that close). The fund ranked in the middle is held from the next open until the
    next such decision. A fund with a missing return that day drops out of the ranking; with fewer than three ranked,
    nothing changes (the previous holding is kept; before the first full ranking, cash)."""
    name = "treasury_middle_maturity"
    defaults = {"funds": ["SHY", "IEF", "TLT"], "lookback": 126, "months": [6, 12]}

    def __init__(self, **params):
        super().__init__(**params)
        if len(self.params["funds"]) != 3:
            raise ValueError(f"{self.name}: needs exactly three funds")
        k = self.params["lookback"]
        if isinstance(k, bool) or not isinstance(k, (int, np.integer)) or k < 1:
            raise ValueError(f"{self.name}: lookback must be a whole number of at least 1, not {k!r}")

    @property
    def symbols(self):
        return list(self.params["funds"])

    def targets(self, panel) -> pd.DataFrame:
        funds = list(self.params["funds"])
        px = panel.fields["ac"][funds] if "ac" in panel.fields else panel.fields["c"][funds]
        ret = px / px.shift(int(self.params["lookback"])) - 1.0
        mp = cal.month_positions(panel.sessions)
        months = pd.Series(panel.sessions.month, index=panel.sessions)
        decide = (mp["from_end"].to_numpy() == 1) & months.isin(self.params["months"]).to_numpy()
        tgt = pd.DataFrame(np.nan, index=panel.sessions, columns=funds)
        for i in np.flatnonzero(decide):
            r = ret.iloc[i]
            if r.notna().sum() < 3:
                continue
            middle = r.sort_values().index[1]
            tgt.iloc[i] = 0.0
            tgt.iloc[i, funds.index(middle)] = 1.0
        return tgt.ffill().fillna(0.0)

    def weights(self, panel):
        tgt = self.targets(panel)
        wn, wd = self._zeros(panel)
        for f in self.params["funds"]:
            night, day = _strict(tgt[f])
            wn[f] = night.to_numpy()
            wd[f] = day.to_numpy()
        return wn, wd


class FomcBadNewsDrift(Strategy):
    """Draft card S5C: own SPY for `hold` sessions after a scheduled FOMC decision day on which SPY fell.

    After the close of a scheduled FOMC decision day d (data/reference/fomc_dates.csv, scheduled == 1) whose
    close-to-close adjusted return is below 0, the target is 1 for decisions d to d + hold - 1 (so SPY is held for
    `hold` sessions from the next open); a later qualifying day restarts the count. Otherwise cash."""
    name = "fomc_bad_news_drift"
    defaults = {"symbol": "SPY", "hold": 20}

    def __init__(self, **params):
        super().__init__(**params)
        k = self.params["hold"]
        if isinstance(k, bool) or not isinstance(k, (int, np.integer)) or k < 1:
            raise ValueError(f"{self.name}: hold must be a whole number of at least 1, not {k!r}")

    @property
    def symbols(self):
        return [self.params["symbol"]]

    def targets(self, panel) -> pd.Series:
        s = self.params["symbol"]
        px = panel.fields["ac"][s] if "ac" in panel.fields else panel.fields["c"][s]
        ret = px / px.shift(1) - 1.0
        fomc = pd.Index(panel.sessions.normalize()).isin(_inc.load_fomc_dates())
        bad = fomc & (ret.to_numpy() < 0)
        tgt = np.zeros(len(panel.sessions))
        left = 0
        for i in range(len(tgt)):
            if bad[i]:
                left = int(self.params["hold"])
            if left > 0:
                tgt[i] = 1.0
                left -= 1
        return pd.Series(tgt, index=panel.sessions)

    def weights(self, panel):
        night, day = _strict(self.targets(panel))
        wn, wd = self._zeros(panel)
        wn[self.params["symbol"]] = night.to_numpy()
        wd[self.params["symbol"]] = day.to_numpy()
        return wn, wd


SLATE5 = (TreasuryMiddleMaturity, FomcBadNewsDrift)
_inc.REGISTRY.update({cls.name: cls for cls in SLATE5})

from . import slate6 as _slate6  # noqa: E402,F401  (registers slate 6, the drafts of 2026-12-26)
