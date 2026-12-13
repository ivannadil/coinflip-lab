"""The books (BOT-SPEC section 10): the card's book and the control book, $10,000 each, as signed weights of equity.

The whole path of each book is the research engine's: held weights from LSStockStack.held_weights (shares, netting,
the band, the cap, Rule 201, days without a bar, stopped trading) and the session fractions from
qlab.stocks.ls_engine.run_ls (contract addition A3: LSResult.components), on the live data without its blank last
session. dollars() turns one session into the dollar items of 10.2 from the weights, the segment returns and the rates
(the formulas written out by hand); the nightly engine identity (11.4) holds those fractions against run_ls's.

The money path never runs for a session on or before 2026-11-27, the last day of the card's lockbox window (rule R5):
NoLookError. Fills are at the official open (the daily bar's `o`), booked in the evening; fractional shares; a fill's
shares are |change of weight| x equity at the open / the official open, and the shares shown at a close are re-stated
from the weight (the engine re-applies weights at every segment boundary at no cost, 10.1).
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np
import pandas as pd

NO_BOOK_ON_OR_BEFORE = pd.Timestamp("2026-11-27")
MONEY_TOL, WEIGHT_TOL, RETURN_TOL = 0.005, 1e-12, 1e-12
BORROW_FEE_ANNUAL = 0.01
BOOKS = ("stack", "control")


class NoLookError(RuntimeError):
    """A return, a cost or an equity of the card asked for a session on or before 2026-11-27 (rule R5)."""


def guard(session) -> None:
    s = pd.Timestamp(session).normalize()
    if s <= NO_BOOK_ON_OR_BEFORE:
        raise NoLookError(f"no return of card H043 is computed for {s.date()}: the money path never runs on or before "
                          f"{NO_BOOK_ON_OR_BEFORE.date()}, the last day of the card's lockbox window (rule R5)")


_COSTS = {}


def lab_costs():
    """Card R8's trading charge on the full measured table (half_spread_bps_stocks.json, which also holds 2022 to 2026),
    conventions 1.4's open rule, never scaled (10.3; the card's R8.9 for every look after the counted run)."""
    from ..data import stocks
    from ..stocks.ls_engine import LSCosts
    path = stocks.SPREAD_SUMMARY
    key = (str(path), path.stat().st_mtime_ns if path.exists() else None)
    if key not in _COSTS:
        _COSTS.clear()
        _COSTS[key] = LSCosts.measured(path)
    return _COSTS[key]


def _as_dict(x) -> dict:
    if x is None:
        return {}
    if isinstance(x, pd.Series):
        return {str(k): float(v) for k, v in x.items()}
    if isinstance(x, Mapping):
        return {str(k): float(v) for k, v in x.items()}
    raise TypeError(f"expected a mapping of key -> number, not {type(x).__name__}")


def fill_kind(from_w: float, to_w: float) -> str:
    """buy, sell, short, cover, or flip when the sign changes."""
    if from_w > 0 and to_w < 0 or from_w < 0 and to_w > 0:
        return "flip"
    if to_w > from_w:
        return "buy" if from_w >= 0 else "cover"
    return "sell" if from_w > 0 else "short"


def fills(session, e_open: float, held_night, held_day, opens, rate_bps, tickers: Mapping | None = None) -> list[dict]:
    """The fills at the open of `session` (10.3): one per key whose weight changes, with from and to, the kind, the
    official open, value = |change| x equity at the open, shares = value / open, the rate and cost = value x rate."""
    guard(session)
    hn, hd, op, rb = _as_dict(held_night), _as_dict(held_day), _as_dict(opens), _as_dict(rate_bps)
    out = []
    for k in sorted(set(hn) | set(hd)):
        a, b = hn.get(k, 0.0), hd.get(k, 0.0)
        if abs(b - a) <= WEIGHT_TOL:
            continue
        value = abs(b - a) * float(e_open)
        o = op.get(k, float("nan"))
        rate = rb.get(k, float("nan"))
        out.append({"key": k, "ticker": (tickers or {}).get(k, k.split("_")[0]), "from_w": a, "to_w": b,
                    "kind": fill_kind(a, b), "open": o, "value": value,
                    "shares": value / o if np.isfinite(o) and o > 0 else float("nan"), "rate_bps": rate,
                    "cost": value * rate / 1e4})
    return out


def dollars(session, e_prev: float, held_night, held_day, night_ret, day_ret, rfn: float, cdays: float, rate_bps, *,
            opens=None, closes=None, close_weights=None, prev_day=None, close_rate_bps=None, failed=(),
            first: bool = False, borrow_fee_annual: float = BORROW_FEE_ANNUAL, bill_charge: float = 1.0,
            tickers: Mapping | None = None) -> dict:
    """One session of one book in dollars (10.2), from E_prev (the booked equity at the previous close, after any
    restatement), the night and day weights (H- and H, {key: weight}), the segment returns, the night's cash rate rfn =
    rf(s-1) x c(s) / 360, the calendar days c(s) and each key's rate in basis points per side:

        night_net = sum H- x night - L- x rfn - borrow - (a stopped stock's sale at the close before)
        E_open    = E_prev x (1 + night_net + rfn)        idle cash earns rfn; short proceeds earn nothing
        day_net   = sum H x day (- a failed stock's whole value) - trading cost
        E_close   = E_open x (1 + day_net)

    `first`: the first trade session, which has no night (E_open = E_prev). `prev_day` and `close_rate_bps`: the day
    weights of s-1 and the rates at its close, for a stopped stock's ending (night weight 0 after a day weight). `failed`:
    keys whose stock failed at this session's close (worth zero: their day books -H x (1 + day)). `close_weights`: the
    weights held into the next night (the day weights unless a holding ended at this close); the close's long value,
    short value, cash and positions use them. Returns every item of 10.2, the fractions, the fills and the positions."""
    guard(session)
    hn, hd = _as_dict(held_night), _as_dict(held_day)
    nr, dr, rb = _as_dict(night_ret), _as_dict(day_ret), _as_dict(rate_bps)
    cw = _as_dict(close_weights) if close_weights is not None else dict(hd)
    pdw, crb = _as_dict(prev_day), _as_dict(close_rate_bps)
    rfn, cdays, e_prev = float(rfn), float(cdays), float(e_prev)
    if first:
        if any(abs(v) > WEIGHT_TOL for v in hn.values()):
            raise ValueError("the first trade session holds nothing over its night")
        night_pos = interest_f = borrow_f = bill_f = stop_f = 0.0
        L_prev = S_prev = 0.0
        rfn_used = 0.0
    else:
        L_prev = sum(v for v in hn.values() if v > 0)
        S_prev = sum(-v for v in hn.values() if v < 0)
        night_pos = sum(w * nr.get(k, 0.0) for k, w in hn.items() if w != 0.0)
        interest_f = (1.0 - L_prev) * rfn
        borrow_f = borrow_fee_annual * cdays / 360.0 * S_prev
        bill_f = bill_charge * rfn * S_prev
        stop_f = sum(abs(pdw.get(k, 0.0) - hn.get(k, 0.0)) * crb.get(k, 0.0) / 1e4
                     for k in set(pdw) | set(hn) if abs(pdw.get(k, 0.0) - hn.get(k, 0.0)) > WEIGHT_TOL)
        rfn_used = rfn
    night_net = night_pos - L_prev * rfn_used - borrow_f - stop_f
    e_open = e_prev * (1.0 + night_net + rfn_used)
    trade_f = sum(abs(hd.get(k, 0.0) - hn.get(k, 0.0)) * rb.get(k, 0.0) / 1e4
                  for k in set(hd) | set(hn) if abs(hd.get(k, 0.0) - hn.get(k, 0.0)) > WEIGHT_TOL)
    day_pos = sum(w * dr.get(k, 0.0) for k, w in hd.items() if w != 0.0)
    for k in failed:
        w = hd.get(str(k), 0.0)
        if w != 0.0:
            day_pos -= w * (1.0 + dr.get(str(k), 0.0))
    day_net = day_pos - trade_f
    e_close = e_open * (1.0 + day_net)
    L = sum(v for v in cw.values() if v > WEIGHT_TOL)
    S = sum(-v for v in cw.values() if v < -WEIGHT_TOL)
    cl = _as_dict(closes)
    positions = []
    for k in sorted(cw):
        w = cw[k]
        if abs(w) <= WEIGHT_TOL:
            continue
        close = cl.get(k, float("nan"))
        value = w * e_close
        positions.append({"key": k, "ticker": (tickers or {}).get(k, k.split("_")[0]), "weight": w, "close": close,
                          "value": value, "shares": value / close if np.isfinite(close) and close > 0 else float("nan")})
    return {"session": f"{pd.Timestamp(session):%Y-%m-%d}", "first": bool(first), "e_prev": e_prev,
            "positions_night": e_prev * night_pos, "interest": e_prev * interest_f, "borrow_fee": e_prev * borrow_f,
            "bill_charge": e_prev * bill_f, "stop_cost": e_prev * stop_f, "e_open": e_open,
            "trading_cost": e_open * trade_f, "positions_day": e_open * day_pos, "e_close": e_close,
            "long_value": e_close * L, "short_value": e_close * S, "idle_cash": e_close * (1.0 - L),
            "short_proceeds": e_close * S, "cash": e_close * (1.0 - L) + e_close * S,
            "rfn": rfn_used, "night_net": night_net, "day_net": day_net,
            "daily_net": (1.0 + night_net) * (1.0 + day_net) - 1.0, "trading_cost_frac": trade_f,
            "borrow_frac": borrow_f, "bill_frac": bill_f, "stop_frac": stop_f, "night_positions_frac": night_pos,
            "day_positions_frac": day_pos, "long_prev": L_prev, "short_prev": S_prev, "long": L, "short": S,
            "n_long": sum(1 for v in cw.values() if v > WEIGHT_TOL),
            "n_short": sum(1 for v in cw.values() if v < -WEIGHT_TOL),
            "gross": L + S,
            "fills": fills(session, e_open, hn, hd, _as_dict(opens), rb, tickers),
            "positions": positions}


# ====================================================================================================== the engine's path
@dataclass
class BookPath:
    """One book's whole path on the run's live data: held weights over every session (the blank t+1 included), the
    targets in force at t+1, and (money path only) run_ls's result on the data without the blank, from the first trade."""
    book: str
    night: np.ndarray
    day: np.ndarray
    targets_next: np.ndarray
    start: int
    result: object | None = None

    def components(self):
        return None if self.result is None else self.result.components


def recompute(strategy, live, decisions: dict, first_trade: int, costs=None, money: bool = True,
              trunc=None, book: str = "stack") -> BookPath:
    """The book's path on the live data (10.4): held_weights(live, decisions, start=first trade) and run_ls(..., start=
    first trade, end=t) on the live data without its blank last session. The money path (run_ls) runs only when `money`
    and never for a session on or before 2026-11-27."""
    night, day = strategy.held_weights(live, decisions, start=int(first_trade))
    _, tday = strategy.targets(live, decisions)
    out = BookPath(book, night, day, np.array(tday[-1], copy=True), int(first_trade))
    last = live.D - 2
    if money and int(first_trade) <= last:
        guard(live.sessions[int(first_trade)])
        from ..stocks.ls_engine import run_ls
        trunc = trunc if trunc is not None else live.truncate(last)
        out.result = run_ls(night[:-1], day[:-1], trunc, costs if costs is not None else lab_costs(),
                            start=int(first_trade), end=last)
    return out
