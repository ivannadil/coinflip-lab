"""Stack 3 (card H044): own five equity index funds from November to April only (the Halloween effect), cash from May
to October. PAPER research only. No bot uses this class; nothing here sends an order or computes a return.

Written to the letter of research/hypotheses/H044-halloween-five-equity-funds.md (rules R1 to R5 and the four
neighbours) and the build contract research/drafts/stack-3/BUILD-CONTRACT.md (section 1). research/CONVENTIONS.md
applies where the card is silent.

The rule (R3). On every session whose New York calendar month is in the season, the strategy holds 1/n of capital in
each of the n listed funds over both segments of that session: the night from the previous session's close to its open,
and its day from the open to the close. On every other session it holds nothing and the capital earns the T-bill rate.
The season runs from `first_month` to `last_month` inclusive, wrapping over the year end when first_month > last_month
(the card's 11 to 4: November to April); when the two are equal it is that one month. As trades, each fund is bought
in the closing auction of the last session before the season and sold in the closing auction of the season's last
session; the engine charges costs only when a weight changes, so nothing within a season is charged.

It reads only panel.sessions: no price, volume or other series. The lab's sessions are tz-naive New York dates
(qlab.cal), so a session's month is its New York calendar month.

It sets neither `reads_history` nor its own `null_weights`: the card takes the fund runner's standard path (the window
from the first session on which every fund has a stored close, runner.panel_for) and the generic time-shift twins
(`null: shift`).

Registration: HalloweenFunds is added to incubator.REGISTRY at the bottom of this file; slate4 imports this module at
its bottom (incubator -> slate2 -> slate3 -> slate4 -> stack1, stack2, stack3), so any module can be imported first.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..data.panel import Panel
from . import incubator as _inc
from .base import Strategy

CARD_ID = "H044"
FUNDS = ("SPY", "DIA", "QQQ", "IWM", "EFA")       # the card's baseline funds, in its order


# ====================================================================================================== validation
def _bad(msg: str):
    raise ValueError(f"halloween_funds: {msg}")


def check_funds(funds) -> list[str]:
    """The funds as a list of tickers: a list or tuple of non-blank strings, at least one, none twice. ValueError with a
    plain message otherwise."""
    if isinstance(funds, (str, bytes)) or not isinstance(funds, (list, tuple)):
        _bad(f"funds must be a list or tuple of tickers, not {funds!r}")
    if not len(funds):
        _bad("funds is empty: name at least one fund")
    for f in funds:
        if not isinstance(f, str) or not f.strip():
            _bad(f"funds must be a list or tuple of tickers (text), and {f!r} is not one")
    names = [str(f) for f in funds]
    twice = sorted({f for f in names if names.count(f) > 1})
    if twice:
        _bad(f"funds names {', '.join(twice)} more than once")
    return names


def check_month(where: str, v) -> int:
    """A month number: a whole number from 1 to 12. True and False are not months, and neither is 11.0. ValueError with a
    plain message otherwise."""
    if isinstance(v, (bool, np.bool_)) or not isinstance(v, (int, np.integer)) or not 1 <= v <= 12:
        _bad(f"{where} must be a month, a whole number from 1 to 12, not {v!r}")
    return int(v)


def season_months(first_month, last_month) -> tuple[int, ...]:
    """The season's months: first_month to last_month inclusive, wrapping over the year end when first_month >
    last_month, and the one month when they are equal (11, 4 -> 11, 12, 1, 2, 3, 4)."""
    a, b = check_month("first_month", first_month), check_month("last_month", last_month)
    if a <= b:
        return tuple(range(a, b + 1))
    return tuple(range(a, 13)) + tuple(range(1, b + 1))


def session_months(sessions) -> np.ndarray:
    """Each session's New York calendar month (1 to 12). The lab's sessions are tz-naive New York dates; a tz-aware index
    is read by its wall dates, never converted."""
    idx = pd.DatetimeIndex(sessions)
    if idx.tz is not None:
        idx = idx.tz_localize(None)
    return np.asarray(idx.month, dtype=int)


def held_frames(sessions, funds, held) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(w_night, w_day): two frames indexed by the sessions with one column a fund (in the given order), holding 1/n in
    every fund (n = the number of funds) on each session where `held` is true and 0 on every other, the same in both
    segments."""
    funds = list(funds)
    held = np.asarray(held, dtype=bool)
    if held.shape != (len(sessions),):
        raise ValueError(f"held must give one flag a session ({len(sessions)}), not shape {held.shape}")
    w = np.where(held, 1.0 / len(funds), 0.0)
    night = pd.DataFrame(np.repeat(w[:, None], len(funds), axis=1), index=sessions, columns=funds)
    return night, night.copy()


# ====================================================================================================== the class
class HalloweenFunds(Strategy):
    """Card H044: 1/n of capital in each fund, night and day, on every session whose New York calendar month is in the
    season (first_month to last_month, wrapping over the year end); nothing on every other session (module docstring).
    Calendar only: it reads panel.sessions and nothing else."""

    name = "halloween_funds"
    version = "1"
    defaults = {"funds": FUNDS, "first_month": 11, "last_month": 4}

    def __init__(self, **params):
        super().__init__(**params)                    # unknown parameters are refused here
        given = self.params["funds"]
        names = check_funds(given)
        self.params["funds"] = tuple(names) if isinstance(given, tuple) else names     # a copy, in the given form
        for key in ("first_month", "last_month"):
            self.params[key] = check_month(key, self.params[key])

    @property
    def symbols(self) -> list[str]:
        return list(self.params["funds"])

    @property
    def months(self) -> tuple[int, ...]:
        """The season's months, in season order (11, 12, 1, 2, 3, 4 for the card)."""
        return season_months(self.params["first_month"], self.params["last_month"])

    def in_season(self, sessions) -> np.ndarray:
        """True for each session whose New York calendar month is in the season."""
        return np.isin(session_months(sessions), self.months)

    def weights(self, panel: Panel) -> tuple[pd.DataFrame, pd.DataFrame]:
        return held_frames(panel.sessions, self.symbols, self.in_season(panel.sessions))


_inc.REGISTRY.update({HalloweenFunds.name: HalloweenFunds})
