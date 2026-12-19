"""Slate 4: the classes of the weekly sprint of 2026-12-12 (run on 2026-12-11). PAPER research only.

One class per card in research/hypotheses/ (H038 onward), written to the letter of the card and of
research/CONVENTIONS.md. No live bot uses any class here.

Registration: the classes are added to incubator.REGISTRY at the bottom of this file. slate3 imports this module
at its bottom (incubator -> slate2 -> slate3 -> slate4), so any module can be imported first.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .. import cal
from ..research import putmodel as _pm
from . import incubator as _inc
from .base import Strategy


def _strict(target: pd.Series) -> tuple[pd.Series, pd.Series]:
    """Weights decided after the close of t (target[t]) and traded at the next opening auction: day[t+1] and
    night[t+2] carry target[t] (CONVENTIONS, segments). Nothing is held before the first decision."""
    day = target.shift(1).fillna(0.0)
    night = target.shift(2).fillna(0.0)
    return night, day


class ProfitLossExits(Strategy):
    """Card H038: own one fund, but step aside after a gain or a loss from the price paid.

    After each close while the fund is held: gain = adjusted close / price paid - 1, where the price paid is the
    adjusted open of the session that bought it. At or above +take_profit, or at or below -stop_loss, the fund is
    sold at the next opening auction. The session of that sale is pause session 1; the slot holds cash for
    `pause_sessions` sessions and buys again at the opening auction of the session after them, whose adjusted open
    becomes the new price paid. The first decision (after the first session's close) is to buy. A missing close or
    price paid changes nothing that session. Strict timing; 100% of capital in the one slot."""
    name = "profit_loss_exits"
    defaults = {"symbol": "SPY", "take_profit": 0.10, "stop_loss": 0.05, "pause_sessions": 21}

    def __init__(self, **params):
        super().__init__(**params)
        tp, sl, pause = self.params["take_profit"], self.params["stop_loss"], self.params["pause_sessions"]
        for name, v in (("take_profit", tp), ("stop_loss", sl)):
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not np.isfinite(v) or v <= 0:
                raise ValueError(f"{self.name}: {name} must be a positive number, not {v!r}")
        if isinstance(pause, bool) or not isinstance(pause, (int, np.integer)) or pause < 1:
            raise ValueError(f"{self.name}: pause_sessions must be a whole number of at least 1, not {pause!r}")

    @property
    def symbols(self):
        return [self.params["symbol"]]

    def targets(self, panel) -> pd.Series:
        """The decision after each close: 1 = hold the fund into the next session, 0 = cash."""
        sym = self.params["symbol"]
        tp, sl = float(self.params["take_profit"]), float(self.params["stop_loss"])
        pause = int(self.params["pause_sessions"])
        o = panel.fields["o"][sym].to_numpy(dtype=float)
        c = panel.fields["c"][sym].to_numpy(dtype=float)
        n = len(c)
        target = np.zeros(n)
        paid = np.nan
        valid = np.flatnonzero(np.isfinite(c))
        # The first decision is made after the fund's first close (H038: "the test's first session (SPY's first)").
        resume = int(valid[0]) if len(valid) else n
        for t in range(n):
            held_today = t >= 1 and target[t - 1] == 1.0          # held through day[t]
            bought_today = held_today and (t < 2 or target[t - 2] == 0.0)
            if bought_today:
                paid = o[t]
            if held_today:
                gain = c[t] / paid - 1.0 if np.isfinite(c[t]) and np.isfinite(paid) and paid > 0 else np.nan
                if np.isfinite(gain) and (gain >= tp or gain <= -sl):
                    target[t] = 0.0                                # sell at the open of t+1 (pause session 1)
                    resume = t + pause                             # decisions t .. t+pause-1 are 0; t+pause buys
                else:
                    target[t] = 1.0
            else:
                target[t] = 1.0 if t >= resume else 0.0
        return pd.Series(target, index=panel.sessions)

    def weights(self, panel):
        sym = self.params["symbol"]
        night, day = _strict(self.targets(panel))
        wn, wd = self._zeros(panel)
        wn[sym] = night.to_numpy()
        wd[sym] = day.to_numpy()
        return wn, wd


class FixedRiskStack(Strategy):
    """A fixed combination of other cards' baseline rules (the signal-stacking card).

    params["components"] is a list of {"label", "strategy", "params", "vol"}. Each component's rule runs on the
    stack's own panel and window. Its sleeve gets a fixed share of capital proportional to 1 / vol (equal risk at
    the volatilities the card declares in advance, never measured on the components' results); shares sum to 1.
    The stack's weight in a fund is the sum over components of share x the component's weight. Long-only, at most
    fully invested, because every component is."""
    name = "fixed_risk_stack"
    # The card H041's baseline (SPEC: defaults = the card's baseline): fixed before any component was run.
    defaults = {"components": (
        {"label": "H038 SPY profit and loss exits", "strategy": "profit_loss_exits",
         "params": {"symbol": "SPY", "take_profit": 0.10, "stop_loss": 0.05, "pause_sessions": 21}, "vol": 0.15},
        {"label": "H039 Treasury carry", "strategy": "treasury_carry_slope",
         "params": {"fund": "IEF", "spread": "T10Y3M", "threshold": 0.0}, "vol": 0.065},
        {"label": "H040 trend-guarded put-writing (model)", "strategy": "trend_guarded_put_write",
         "params": {"series": "PUTMODEL_ATM", "signal": "SPY", "months": 10}, "vol": 0.10},
    )}

    def __init__(self, **params):
        super().__init__(**params)
        comps = list(self.params["components"] or ())
        if len(comps) < 2:
            raise ValueError(f"{self.name}: a stack needs at least two components")
        self._parts = []
        for c in comps:
            vol = c.get("vol")
            if isinstance(vol, bool) or not isinstance(vol, (int, float)) or not np.isfinite(vol) or vol <= 0:
                raise ValueError(f"{self.name}: component {c.get('label')!r} needs a positive declared vol")
            if c["strategy"] == self.name:
                raise ValueError(f"{self.name}: a stack cannot contain a stack")
            self._parts.append((str(c.get("label", c["strategy"])), _inc.make(c["strategy"], dict(c.get("params") or {})),
                                float(vol)))
        inv = np.array([1.0 / v for _, _, v in self._parts])
        self.shares = {label: float(x) for (label, _, _), x in zip(self._parts, inv / inv.sum())}
        self.near_close_proxy = any(getattr(st, "near_close_proxy", False) for _, st, _ in self._parts)

    @property
    def symbols(self):
        out: list[str] = []
        for _, st, _ in self._parts:
            out += [s for s in st.symbols if s not in out]
        return out

    def weights(self, panel):
        wn, wd = self._zeros(panel)
        for label, st, _ in self._parts:
            n, d = st.weights(panel)
            share = self.shares[label]
            for sym in st.symbols:
                wn[sym] = wn[sym].to_numpy() + share * n[sym].reindex(panel.sessions).fillna(0.0).to_numpy()
                wd[sym] = wd[sym].to_numpy() + share * d[sym].reindex(panel.sessions).fillna(0.0).to_numpy()
        return wn, wd


class TreasuryCarrySlope(Strategy):
    """Card H039: hold a Treasury fund for the month while the 10-year minus 3-month spread is above a threshold.

    The spread is a data-only column (weight always 0). After the close of the last session of each month the rule
    reads the spread of the session BEFORE that session (FRED's one-session publication lag), filled forward; above
    `threshold`: the fund for the coming month, otherwise cash. A missing spread reads as off. Strict timing."""
    name = "treasury_carry_slope"
    defaults = {"fund": "IEF", "spread": "T10Y3M", "threshold": 0.0}

    def __init__(self, **params):
        super().__init__(**params)
        th = self.params["threshold"]
        if isinstance(th, bool) or not isinstance(th, (int, float)) or not np.isfinite(th):
            raise ValueError(f"{self.name}: threshold must be a finite number, not {th!r}")

    @property
    def symbols(self):
        return [self.params["fund"], self.params["spread"]]

    def targets(self, panel) -> pd.Series:
        read = panel.fields["c"][self.params["spread"]].ffill().shift(1)
        on = (read > float(self.params["threshold"])).astype(float)       # NaN reads as off
        me = (cal.month_positions(panel.sessions)["from_end"] == 1)
        return on.where(me).ffill().fillna(0.0)

    def weights(self, panel):
        night, day = _strict(self.targets(panel))
        wn, wd = self._zeros(panel)
        wn[self.params["fund"]] = night.to_numpy()
        wd[self.params["fund"]] = day.to_numpy()
        return wn, wd


class TrendGuardedPutWrite(Strategy):
    """Card H040: hold a modelled put-writing series only in cycles that begin while SPY is above its average.

    Roll sessions are the standard monthly expiry sessions (third Friday, or the session before it). The decision
    for the cycle that starts at roll session r uses data up to the close of the session before r: the signal's
    adjusted close on that session against the mean of its adjusted closes on the last `months` month-end sessions
    up to and including that session (month-end sessions only; the session itself counts only if it is one). On
    when strictly above; off when fewer than `months` month-ends exist or a value is missing. The decision is the
    target for every session from r to the one before the next roll; before the first roll it is 0. Strict timing.
    The signal column is data only (weight 0)."""
    name = "trend_guarded_put_write"
    defaults = {"series": "PUTMODEL_ATM", "signal": "SPY", "months": 10}

    def __init__(self, **params):
        super().__init__(**params)
        k = self.params["months"]
        if isinstance(k, bool) or not isinstance(k, (int, np.integer)) or k < 1:
            raise ValueError(f"{self.name}: months must be a whole number of at least 1, not {k!r}")

    @property
    def symbols(self):
        return [self.params["series"], self.params["signal"]]

    def targets(self, panel) -> pd.Series:
        k = int(self.params["months"])
        sess = panel.sessions
        c = panel.fields["c"][self.params["signal"]].to_numpy(dtype=float)
        me_pos = np.flatnonzero((cal.month_positions(sess)["from_end"] == 1).to_numpy())
        me_vals = c[me_pos]
        avg = np.full(len(me_pos), np.nan)
        if len(me_pos) >= k:
            avg[k - 1:] = np.lib.stride_tricks.sliding_window_view(me_vals, k).mean(axis=1)   # NaN if any missing
        rolls = np.flatnonzero(sess.isin(_pm.expiry_sessions(sess)))
        target = np.zeros(len(sess))
        for j, r in enumerate(rolls):
            end = rolls[j + 1] if j + 1 < len(rolls) else len(sess)
            p = r - 1
            on = False
            if p >= 0:
                m = int(np.searchsorted(me_pos, p, side="right")) - 1
                if m >= 0 and np.isfinite(c[p]) and np.isfinite(avg[m]):
                    on = bool(c[p] > avg[m])
            target[r:end] = 1.0 if on else 0.0
        return pd.Series(target, index=sess)

    def weights(self, panel):
        night, day = _strict(self.targets(panel))
        wn, wd = self._zeros(panel)
        wn[self.params["series"]] = night.to_numpy()
        wd[self.params["series"]] = day.to_numpy()
        return wn, wd


SLATE4 = (ProfitLossExits, TreasuryCarrySlope, TrendGuardedPutWrite, FixedRiskStack)
_inc.REGISTRY.update({cls.name: cls for cls in SLATE4})


# Stack 1 (card H042) registers its class when imported; importing it from here keeps every import order working.
from . import stack1  # noqa: E402,F401
# Stack 2 (card H043) registers ls_stock_stack the same way.
from . import stack2  # noqa: E402,F401
# Stack 3 (card H044) registers halloween_funds the same way.
from . import stack3  # noqa: E402,F401

# Slate 5 (the 2026-12-19 sprint's power checks) registers its classes the same way.
from . import slate5  # noqa: E402,F401
# The overnight options research of 2026-12-19 (draft J2's power check) registers vix_high_put_write the same way.
from . import vrp_drafts  # noqa: E402,F401
