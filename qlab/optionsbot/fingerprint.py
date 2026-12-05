"""A behaviour fingerprint for the options bot (as qlab/stockbot/fingerprint.py does for the stock bot): what
engine.decide does for each of a card's books on a fixed made-up set of sessions, chains and states. It changes when
the decision code or the card's params change, and for no other reason. The prices are made up only to make the check
repeatable; they are not market evidence.

config/optionsbot.yaml stores each card's fingerprint. If the code's behaviour changes, the bot sells nothing new and
says so once (`qlab optionsbot status` shows it). A change is a new version: it is never sealed over silently."""
from __future__ import annotations

import hashlib
import json
from datetime import date

import pandas as pd

from .. import cal
from . import engine

# sessions chosen to cover a Monday, a mid-week day, the week's last session, the monthly expiry, an early close
# (Christmas Eve), the year's last session (the TAF starts the next day), a Friday holiday's Thursday (Good Friday
# 2027) and the day after a holiday
SESSIONS = ("2026-12-07", "2026-12-09", "2026-12-11", "2026-12-18", "2026-12-24", "2026-12-31", "2027-01-04",
            "2027-03-25")


def _chain(session: str, k: int) -> tuple[float, pd.Timestamp, dict]:
    """(reference, moment, quotes) for one made-up session: a put every dollar from 94% to 101% of the reference, at
    every session in the next 40 days and today; a few quotes made unusable on purpose."""
    s = pd.Timestamp(session)
    close = cal.session_close(s)
    moment = (close - pd.Timedelta(minutes=15)).tz_convert("UTC")
    ref = round(700.0 + 3.7 * k + 0.41 * (k % 3), 2)
    expiries = [d.date() for d in cal.sessions(s, s + pd.Timedelta(days=40))]
    quotes = {}
    for j, exp in enumerate(expiries):
        days = max((pd.Timestamp(exp) - s).days, 0) + 0.25
        for strike in range(int(ref * 0.94), int(ref * 1.01) + 2):
            price = engine.bs_put(ref, float(strike), days / 365.0, 0.04, 0.01, 0.14 + 0.01 * (j % 4))
            bid, ask = round(max(price - 0.02, 0.0), 2), round(price + 0.02, 2)
            sym = engine.occ_symbol("SPY", exp, "P", strike)
            t = moment - pd.Timedelta(minutes=3 + (strike % 5))
            if (strike + j + k) % 41 == 0:
                t = moment + pd.Timedelta(seconds=30)          # stamped after the moment: unusable
            elif (strike + j + k) % 43 == 0:
                t = moment - pd.Timedelta(minutes=25)          # too old
            quotes[sym] = {"bid": bid, "ask": ask, "bid_size": 5.0 + (strike % 3), "ask_size": 5.0, "t": t}
    return ref, moment, quotes


def _states(session: str, ref: float, quotes: dict) -> list[engine.BookState]:
    day = date.fromisoformat(session)
    today = sorted(s for s in quotes if engine.parse_occ(s).expiry == day)
    later = sorted(s for s in quotes if engine.parse_occ(s).expiry > day)
    near = min(today, key=lambda s: abs(engine.parse_occ(s).strike - ref)) if today else None
    held = min(later, key=lambda s: abs(engine.parse_occ(s).strike - ref * 0.99)) if later else None

    def put(sym, sale_price):
        o = engine.parse_occ(sym)
        return {"symbol": sym, "strike": o.strike, "expiry": o.expiry, "n": 1, "sale_price": sale_price,
                "sale_session": "2026-12-01"}
    out = [engine.BookState(100000.0), engine.BookState(50000.0),
           engine.BookState(100000.0, no_sale="the bookkeeping of the previous session has not run")]
    if near:
        out.append(engine.BookState(100500.0, put(near, 5.0)))
        missing = {**put(near, 5.0), "symbol": engine.occ_symbol("SPY", day, "P", 1.0)}
        out.append(engine.BookState(100500.0, missing))                # its quote is not listed: the close-out fails
    if held:
        ask = quotes[held]["ask"]
        out += [engine.BookState(100500.0, put(held, round(ask * 2.5, 2))),     # take profit (n4)
                engine.BookState(100500.0, put(held, round(ask / 2.2, 2))),     # stop (n4)
                engine.BookState(100500.0, put(held, 3.0), suspended=True)]
    return out


def _cases(params: dict, neighbors) -> list[engine.BookSpec]:
    specs = [engine.BookSpec("base", "X", dict(params), True)]
    for i, (_label, nb) in enumerate(neighbors, start=1):
        specs.append(engine.BookSpec(f"n{i}", "X", {**params, **nb}, False))
    return specs


def _round(x):
    if isinstance(x, float):
        return round(x, 6) + 0.0
    if isinstance(x, dict):
        return {k: _round(v) for k, v in sorted(x.items())}
    if isinstance(x, (list, tuple)):
        return [_round(v) for v in x]
    if isinstance(x, (date, pd.Timestamp)):
        return str(x)
    return x


def outcomes(params: dict, neighbors) -> list:
    """Every decision of the made-up set, as plain data (what the sha is taken of)."""
    out = []
    for k, session in enumerate(SESSIONS):
        ref, moment, quotes = _chain(session, k)
        inputs = engine.DecisionInputs(session=session, moment=moment, reference=ref, quotes=quotes, rate=0.04)
        for spec in _cases(params, neighbors):
            for i, state in enumerate(_states(session, ref, quotes)):
                d = engine.decide(spec, state, inputs)
                out.append([spec.book, session, i, _round(engine.decision_to_json(d))])
    return out


_CACHE: dict = {}          # one process computes a card's fingerprint once (a test that changes decide clears it)


def behaviour_sha(params: dict, neighbors=()) -> str:
    """16 hex characters: the decisions of the made-up set for a card's baseline and neighbours, with the params."""
    neighbors = [(label, dict(p)) for label, p in neighbors]
    key = json.dumps({"params": params, "neighbors": neighbors}, sort_keys=True, default=str)
    if key not in _CACHE:
        h = hashlib.sha256(key.encode())
        h.update(json.dumps(outcomes(params, neighbors), sort_keys=True, default=str).encode())
        _CACHE[key] = h.hexdigest()[:16]
    return _CACHE[key]


def trades_in_set(params: dict, neighbors=()) -> dict:
    """How many sales, buy-backs and fail-closed books the made-up set produces (a fingerprint of code that never
    trades would prove nothing)."""
    counts = {"sale": 0, "buy": 0, "problems": 0}
    for _book, _s, _i, d in outcomes(params, [(lb, dict(p)) for lb, p in neighbors]):
        counts["sale"] += sum(a["side"] == "sell" for a in d["actions"])
        counts["buy"] += sum(a["side"] == "buy" for a in d["actions"])
        counts["problems"] += bool(d["problems"])
    return counts
