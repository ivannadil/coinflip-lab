"""The options bot's pure part (research/drafts/options-1/SPEC.md section 4). PAPER ONLY, stage shadow.

No I/O, no clock, no randomness: every function here is deterministic, and each rule of the cards is written here
once. The cards (O01, O02) decide every trading rule; the exchange calendar (qlab.cal) is read as fixed data.

    parse_occ, occ_symbol                   OCC option symbols (root, YYMMDD, C/P, strike x 1000 in 8 digits)
    standard_monthly_expiry, is_sale_session, choose_expiry, choose_strike, expiry_session
    quote_problem, contracts_for, day_fees, exit_signal, expiry_outcome, night_interest
    bs_put, implied_vol, put_exposure, time_to_expiry    the control's delta (Black-Scholes, European)
    reference_price, quote_from_snapshot, listed_quotes, adjusted_roots, inputs_from_record
    decide(spec, state, inputs) -> Decision              the cards' rule 3, step by step

Dates are datetime.date or anything pandas.Timestamp accepts; prices are floats in dollars; times are tz-aware.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal

import pandas as pd

from .. import cal

# ---------------------------------------------------------------------------------------------------------- constants
FEE_ORF = 0.015          # per contract, buys and sells (Alpaca's schedule revised 2026-11-17; the cards' rule 7)
FEE_OCC = 0.025          # per contract, buys and sells (charged in December 2026 too, per the cards)
FEE_CAT = 0.0003         # per contract, buys and sells
SEC_RATE = 0.0000206     # times the sale value, sells only
TAF_FROM = date(2027, 1, 1)
TAF_PER_CONTRACT = 0.00329   # sells only, from TAF_FROM; 0 before
SHARES_COST_BP = 1.5     # selling assigned shares at the official open (the lab's fund cost, research/CONVENTIONS.md)
MULTIPLIER = 100
STRIKE_SLACK = 0.01      # no listed strike within 1% below the target: fail closed
CLOCK_ALLOWANCE = pd.Timedelta(seconds=5)   # a quote may be stamped this much after the moment: Alpaca's clock
                                           # against the Mac's (the cards' clarification of 2026-12-05)
IV_LOW, IV_HIGH, IV_TOL = 0.01, 5.0, 0.0001
IV_MAX_STEPS = 200       # bisection halves [0.01, 5] far below a cent of price long before this
ROOT = "SPY"             # the cards' rule 1: standard SPY puts only, OCC root exactly SPY
SIDES = ("buy", "sell")
STEPS = ("close_out", "take_profit", "stop", "sale")

_OCC = re.compile(r"([A-Z]{1,6})([0-9]{2})([0-9]{2})([0-9]{2})([CP])([0-9]{8})")
_ROOT = re.compile(r"[A-Z]{1,6}")
_TAIL = re.compile(r"[0-9]{6}[CP][0-9]{8}")


# ---------------------------------------------------------------------------------------------------------- helpers
def as_date(x) -> date:
    """A calendar date from a date, a datetime, a Timestamp (its own time zone's date) or a string."""
    if isinstance(x, datetime):
        return x.date() if not isinstance(x, pd.Timestamp) else x.date()
    if isinstance(x, date):
        return x
    return pd.Timestamp(x).date()


def as_utc(t) -> pd.Timestamp:
    """A tz-aware UTC timestamp (a naive one is read as UTC)."""
    ts = pd.Timestamp(t)
    return ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")


def _session(x) -> pd.Timestamp:
    return pd.Timestamp(as_date(x))


def _finite(x) -> bool:
    try:
        return x is not None and math.isfinite(float(x))
    except (TypeError, ValueError):
        return False


# ---------------------------------------------------------------------------------------------------------- OCC symbols
@dataclass(frozen=True)
class Occ:
    root: str
    expiry: date
    kind: str
    strike: float


def parse_occ(symbol) -> Occ:
    """SPY261211P00725000 -> Occ("SPY", 2026-12-11, "P", 725.0). The last 15 characters are YYMMDD, C or P and 8
    digits (the strike times 1000); the root is everything before them, 1 to 6 capital letters. Anything else raises
    ValueError."""
    if not isinstance(symbol, str):
        raise ValueError(f"not an OCC option symbol: {symbol!r}")
    m = _OCC.fullmatch(symbol)
    if m is None:
        raise ValueError(f"not an OCC option symbol: {symbol!r}")
    root, yy, mm, dd, kind, milli = m.groups()
    try:
        expiry = date(2000 + int(yy), int(mm), int(dd))
    except ValueError:
        raise ValueError(f"not an OCC option symbol (no such date): {symbol!r}") from None
    return Occ(root, expiry, kind, int(milli) / 1000.0)


def occ_symbol(root: str, expiry, kind: str, strike: float) -> str:
    """The inverse of parse_occ (the strike rounded to the nearest 0.001)."""
    if not isinstance(root, str) or not _ROOT.fullmatch(root):
        raise ValueError(f"an OCC root is 1 to 6 capital letters, not {root!r}")
    if kind not in ("C", "P"):
        raise ValueError(f"kind is C or P, not {kind!r}")
    d = as_date(expiry)
    if not 2000 <= d.year <= 2099:
        raise ValueError(f"an OCC expiry is in 2000-2099, not {d}")
    milli = int(Decimal(str(strike)).scaleb(3).quantize(Decimal(1), rounding=ROUND_HALF_UP))
    if not 0 <= milli <= 99_999_999:
        raise ValueError(f"a strike of {strike!r} does not fit in eight digits")
    return f"{root}{d:%y%m%d}{kind}{milli:08d}"


# ---------------------------------------------------------------------------------------------------------- sessions
def standard_monthly_expiry(year: int, month: int) -> date:
    """The third Friday of the month, or the last session before it when that Friday is not a session."""
    first = date(int(year), int(month), 1)
    third = first + timedelta(days=(4 - first.weekday()) % 7 + 14)
    if cal.is_session(third):
        return third
    return pd.Timestamp(cal.previous_session(third)).date()


def is_sale_session(rule: str, session) -> bool:
    """`sale_sessions`: "every" session; "week_last", the last session of its calendar week (Monday to Friday);
    "monthly_expiry", the standard monthly expiry session; "single_night", a session whose next session is the next
    calendar day."""
    s = _session(session)
    if rule not in ("every", "week_last", "monthly_expiry", "single_night"):
        raise ValueError(f"unknown sale_sessions rule {rule!r}")
    if not cal.is_session(s):
        return False
    if rule == "every":
        return True
    if rule == "monthly_expiry":
        return s.date() == standard_monthly_expiry(s.year, s.month)
    nxt = pd.Timestamp(cal.next_session(s))
    if rule == "week_last":
        return tuple(nxt.isocalendar())[:2] != tuple(s.isocalendar())[:2]
    return (nxt - s).days == 1


def choose_expiry(rule: str, session, listed, max_days=None) -> date | None:
    """The expiry a sale uses, from the listed expiry dates; None when nothing qualifies.
    next_week_last: the latest listed date in the calendar week (Monday to Friday) after the session's week;
    next_session / second_session: the earliest / second-earliest listed date after the session (None past max_days
    calendar days); next_monthly: the standard monthly expiry of the month after the session's month, if listed."""
    s = as_date(session)
    dates = sorted({as_date(d) for d in listed})
    if rule == "next_week_last":
        monday = s - timedelta(days=s.weekday()) + timedelta(days=7)
        week = [d for d in dates if monday <= d <= monday + timedelta(days=4)]
        return week[-1] if week else None
    if rule in ("next_session", "second_session"):
        later = [d for d in dates if d > s]
        i = 0 if rule == "next_session" else 1
        if len(later) <= i:
            return None
        d = later[i]
        if max_days is not None and (d - s).days > int(max_days):
            return None
        return d
    if rule == "next_monthly":
        year, month = (s.year + 1, 1) if s.month == 12 else (s.year, s.month + 1)
        d = standard_monthly_expiry(year, month)
        return d if d in dates else None
    raise ValueError(f"unknown expiry rule {rule!r}")


def choose_strike(target: float, strikes) -> float | None:
    """The highest strike at or below `target`; None if there is none or it is more than STRIKE_SLACK below it."""
    t = float(target)
    below = [float(k) for k in strikes if float(k) <= t]
    if not below:
        return None
    k = max(below)
    return None if k < t * (1.0 - STRIKE_SLACK) else k


def expiry_session(expiry) -> date:
    """The session a put expires at: its expiry date, or (should the calendar no longer count that date as a session)
    the last session before it, as exchanges move an expiry off a closed day."""
    d = as_date(expiry)
    return d if cal.is_session(d) else pd.Timestamp(cal.previous_session(d)).date()


# ---------------------------------------------------------------------------------------------------------- quotes, size, fees
def quote_problem(quote, moment, side: str, n: int, max_age_min: float) -> str | None:
    """None when `quote` can be filled on `side` for `n` contracts at `moment`, otherwise a short reason. Usable: a bid
    and an ask with 0 <= bid <= ask and ask > 0; stamped from `max_age_min` minutes before the moment up to
    CLOCK_ALLOWANCE (5 seconds) after it (the moment is when the decision's reads have returned: the cards'
    clarification of 2026-12-05); at least `n` on the side used (the ask for a buy, the bid for a sale); for a sale, a
    bid of at least $0.01."""
    if side not in SIDES:
        raise ValueError(f"side is buy or sell, not {side!r}")
    if quote is None:
        return "no quote"
    bid, ask = quote.get("bid"), quote.get("ask")
    if not _finite(bid) or not _finite(ask):
        return "no bid or no ask"
    bid, ask = float(bid), float(ask)
    if not (0.0 <= bid <= ask and ask > 0.0):
        return f"not a usable quote (bid {bid:g}, ask {ask:g})"
    if quote.get("t") is None:
        return "no quote time"
    t, m = as_utc(quote["t"]), as_utc(moment)
    if t > m + CLOCK_ALLOWANCE:
        return "stamped after the decision moment"
    if t < m - pd.Timedelta(minutes=float(max_age_min)):
        return f"older than {float(max_age_min):g} minutes"
    size = quote.get("ask_size" if side == "buy" else "bid_size")
    if (float(size) if _finite(size) else 0.0) < int(n):                       # a missing size counts as none
        return f"{'no size' if not _finite(size) else f'only {float(size):g}'} on the {'ask' if side == 'buy' else 'bid'}"
    if side == "sell" and bid < 0.01:
        return "bid below $0.01"
    return None


def contracts_for(cash: float, strike: float) -> int:
    """Whole contracts the cash secures: floor(cash / (100 x strike)), at least 0."""
    if not _finite(strike) or float(strike) <= 0 or not _finite(cash):
        return 0
    return max(0, int(math.floor(float(cash) / (MULTIPLIER * float(strike)))))


def _up(x: Decimal) -> Decimal:
    return x.quantize(Decimal("0.01"), rounding=ROUND_CEILING)


def day_fees(fills, session) -> dict:
    """One book's fees for one session (the cards' rule 7). fills: [{"side": "sell" | "buy", "n", "price"}]. Per
    contract ORF, OCC and CAT on every fill; on sales the SEC fee (SEC_RATE x price x 100 x n) and, from TAF_FROM, the
    FINRA TAF. Each fee type is summed over the list and rounded up to the next cent. Expiry, exercise and assignment
    are not fills and cost nothing."""
    d = as_date(session)
    orf = occ = cat = sec = taf = Decimal(0)
    for f in fills:
        side, n = f["side"], int(f["n"])
        if side not in SIDES:
            raise ValueError(f"side is buy or sell, not {side!r}")
        orf += Decimal(str(FEE_ORF)) * n
        occ += Decimal(str(FEE_OCC)) * n
        cat += Decimal(str(FEE_CAT)) * n
        if side == "sell":
            sec += Decimal(str(SEC_RATE)) * Decimal(repr(float(f["price"]))) * MULTIPLIER * n
            if d >= TAF_FROM:
                taf += Decimal(str(TAF_PER_CONTRACT)) * n
    parts = {"orf": _up(orf), "occ": _up(occ), "cat": _up(cat), "sec": _up(sec), "taf": _up(taf)}
    out = {k: float(v) for k, v in parts.items()}
    out["total"] = float(sum(parts.values()))
    return out


def exit_signal(take_profit, stop_multiple, sale_price: float, ask: float) -> str | None:
    """The owner's exits (O01's neighbour 4): "take_profit" when the ask is at or below take_profit x the sale price;
    else "stop" when it is at or above stop_multiple x the sale price; else None."""
    if take_profit is not None and float(ask) <= float(take_profit) * float(sale_price):
        return "take_profit"
    if stop_multiple is not None and float(ask) >= float(stop_multiple) * float(sale_price):
        return "stop"
    return None


def expiry_outcome(strike: float, official_close: float) -> str:
    """A put held through its expiry: "assigned" when SPY's official close is below the strike by at least $0.01
    (Alpaca's automatic-exercise threshold), else "expired"."""
    close = Decimal(repr(float(official_close)))
    return "assigned" if close <= Decimal(repr(float(strike))) - Decimal("0.01") else "expired"


def night_interest(cash: float, annual_rate: float, days: float) -> float:
    """T-bill interest on cash over `days` calendar days (research/CONVENTIONS.md: rate x days / 360)."""
    return float(cash) * float(annual_rate) * float(days) / 360.0


# ---------------------------------------------------------------------------------------------------------- Black-Scholes
def _ncdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _d1(S: float, K: float, T: float, r: float, q: float, sigma: float) -> float:
    return (math.log(S / K) + (r - q + 0.5 * sigma * sigma) * T) / (sigma * math.sqrt(T))


def bs_put(S: float, K: float, T: float, r: float, q: float, sigma: float) -> float:
    """The Black-Scholes price of a European put; T in years, r and q continuous annual rates."""
    if T <= 0 or sigma <= 0:
        T = max(T, 0.0)
        return max(K * math.exp(-r * T) - S * math.exp(-q * T), 0.0)
    d1 = _d1(S, K, T, r, q, sigma)
    d2 = d1 - sigma * math.sqrt(T)
    return K * math.exp(-r * T) * _ncdf(-d2) - S * math.exp(-q * T) * _ncdf(-d1)


def implied_vol(price: float, S: float, K: float, T: float, r: float, q: float) -> float:
    """The sigma that makes bs_put match `price`: bisection on [IV_LOW, IV_HIGH] until the price error is at most
    IV_TOL; a price below the price at IV_LOW gives IV_LOW, above the price at IV_HIGH gives IV_HIGH."""
    lo, hi = IV_LOW, IV_HIGH
    if price <= bs_put(S, K, T, r, q, lo):
        return lo
    if price >= bs_put(S, K, T, r, q, hi):
        return hi
    mid = 0.5 * (lo + hi)
    for _ in range(IV_MAX_STEPS):
        mid = 0.5 * (lo + hi)
        p = bs_put(S, K, T, r, q, mid)
        if abs(p - price) <= IV_TOL:
            return mid
        if p < price:
            lo = mid
        else:
            hi = mid
    return mid


def put_exposure(S: float, K: float, T: float, r: float, q: float, sigma: float) -> float:
    """exp(-q T) x N(-d1): the shares per share of contract that a short put is long (between 0 and 1)."""
    if T <= 0 or sigma <= 0:
        return 1.0 if S < K else 0.0
    return math.exp(-q * T) * _ncdf(-_d1(S, K, T, r, q, sigma))


def time_to_expiry(quote_t, expiry) -> float:
    """Calendar days from the quote's time to the official close of the expiry session, divided by 365."""
    close = cal.session_close(pd.Timestamp(expiry_session(expiry)))
    return (close - as_utc(quote_t)).total_seconds() / 86400.0 / 365.0


# ---------------------------------------------------------------------------------------------------------- the decision's inputs
def reference_price(bars, close) -> float | None:
    """The cards' rule 2a: the close of SPY's one-minute bar that ends exactly 30 minutes before the close (the bar
    starting at 15:29); if it is missing, the close of the latest bar that ends after 40 minutes before the close
    (15:20); else None (fail closed). A bar ending after close - 30 min is never read."""
    c = as_utc(close)
    end, floor = c - pd.Timedelta(minutes=30), c - pd.Timedelta(minutes=40)
    exact, later = None, []
    for b in bars or []:
        try:
            start = as_utc(b["t"])
            price = float(b["c"])
        except (KeyError, TypeError, ValueError):
            continue
        stop = start + pd.Timedelta(minutes=1)
        if stop > end or not math.isfinite(price) or price <= 0:
            continue
        if stop == end:
            exact = price
        elif stop > floor:
            later.append((start, price))
    if exact is not None:
        return exact
    return max(later)[1] if later else None


def quote_from_snapshot(snap) -> dict | None:
    """A snapshot's latestQuote as {"bid", "ask", "bid_size", "ask_size", "t" (UTC)}; None without one."""
    q = (snap or {}).get("latestQuote") if isinstance(snap, dict) else None
    if not isinstance(q, dict):
        return None

    def num(key):
        v = q.get(key)
        return float(v) if _finite(v) else None
    try:
        t = as_utc(q["t"]) if q.get("t") else None
    except (TypeError, ValueError):
        t = None
    return {"bid": num("bp"), "ask": num("ap"), "bid_size": num("bs"), "ask_size": num("as"), "t": t}


def listed_quotes(snapshots: dict) -> dict:
    """OCC symbol -> quote (or None) for every listed standard SPY put (root exactly SPY, a put) among the
    snapshots."""
    out = {}
    for sym in sorted(snapshots or {}):
        try:
            o = parse_occ(sym)
        except ValueError:
            continue
        if o.root == ROOT and o.kind == "P":
            out[sym] = quote_from_snapshot(snapshots[sym])
    return out


def adjusted_roots(symbols) -> tuple:
    """Roots that start with SPY but are not SPY (for example SPY1): contracts adjusted after a corporate action (a
    split or a special distribution). Their presence in SPY's chain means SPY's options were adjusted."""
    roots = set()
    for sym in symbols or ():
        if isinstance(sym, str) and len(sym) > 15 and _TAIL.fullmatch(sym[-15:]):
            root = sym[:-15]
            if root != ROOT and root.startswith(ROOT):
                roots.add(root)
    return tuple(sorted(roots))


# ---------------------------------------------------------------------------------------------------------- the decision
@dataclass(frozen=True)
class BookSpec:
    book: str
    card: str
    params: dict
    kill_rules_apply: bool


@dataclass
class BookState:
    """A book before the decision. `put` is None or {"symbol", "strike", "expiry", "n", "sale_price", "sale_session"};
    `shares` are assigned shares not yet sold (normally 0). `no_sale` (the bot's, optional): why this book may sell
    nothing this session even if its rules would (a changed configuration or fingerprint, bookkeeping not yet run, a
    failed chain request); exits and close-outs still run."""
    cash: float
    put: dict | None = None
    shares: float = 0.0
    suspended: bool = False
    no_sale: str | None = None


@dataclass
class DecisionInputs:
    """What the decision reads, all stored before it runs. `quotes`: OCC symbol -> quote or None for every listed SPY
    put. `adjusted` (optional): the adjusted SPY roots the chain listed (see adjusted_roots)."""
    session: object
    moment: object
    reference: float | None
    quotes: dict
    rate: float | None
    adjusted: tuple = ()


@dataclass
class Decision:
    actions: list = field(default_factory=list)
    fees: dict = field(default_factory=dict)
    cash_after: float = 0.0
    put_after: dict | None = None
    problems: list = field(default_factory=list)
    notes: list = field(default_factory=list)


def _put(put) -> dict | None:
    if put is None:
        return None
    return {"symbol": str(put["symbol"]), "strike": float(put["strike"]), "expiry": as_date(put["expiry"]),
            "n": int(put["n"]), "sale_price": float(put["sale_price"]), "sale_session": as_date(put["sale_session"])}


def _action(step: str, symbol: str, side: str, n: int, price: float, quote_t) -> dict:
    return {"step": step, "symbol": symbol, "side": side, "n": int(n), "price": float(price),
            "quote_t": as_utc(quote_t)}


def _sale(p: dict, session: date, quotes: dict, cash: float, reference: float, moment, max_age: float):
    """Step 3 of the cards' rule 3 for one book: (action, put) or (None, the reason nothing was sold)."""
    parsed = {}
    for sym in quotes:
        try:
            o = parse_occ(sym)
        except ValueError:
            continue
        if o.root == ROOT and o.kind == "P":
            parsed[sym] = o
    expiry = choose_expiry(p["expiry"], session, sorted({o.expiry for o in parsed.values()}),
                           p.get("max_expiry_calendar_days"))
    if expiry is None:
        return None, f"no listed expiry fits its rule ({p['expiry']})"
    if not cal.is_session(expiry):
        return None, f"the exchange calendar and the chain disagree: {expiry} is listed as an expiry but is not a session"
    target = float(reference) * (1.0 - float(p.get("moneyness") or 0.0))
    strike = choose_strike(target, sorted({o.strike for o in parsed.values() if o.expiry == expiry}))
    if strike is None:
        return None, f"no listed strike within 1% below the target {target:.2f} at the {expiry} expiry"
    same = sorted(s for s, o in parsed.items() if o.expiry == expiry and o.strike == strike)
    if len(same) != 1:
        return None, f"{len(same)} listed contracts at strike {strike:g} expiring {expiry}: the chain is not trusted"
    symbol = same[0]
    n = contracts_for(cash, strike)
    if n == 0:
        return None, "one contract does not fit"
    q = quotes.get(symbol)
    why = quote_problem(q, moment, "sell", n, max_age)
    if why:
        return None, f"the quote of {symbol} cannot be sold into ({why})"
    action = _action("sale", symbol, "sell", n, q["bid"], q["t"])
    return (action, {"symbol": symbol, "strike": strike, "expiry": expiry, "n": n, "sale_price": float(q["bid"]),
                     "sale_session": session}), None


def decide(spec: BookSpec, state: BookState, inputs: DecisionInputs) -> Decision:
    """One book's decision at 15:45 (12:45), exactly the cards' rule 3:
      1. close-out: a put expiring today is bought back at the ask; with no usable quote it is kept, the problem
         recorded, nothing is sold, and the decision stops;
      2. exits (only with take_profit or stop_multiple): an open put before its expiry is bought back when
         exit_signal says so; a book that exited does not sell the same session;
      3. sale: on a sale session, with no put open and a reference price, sell n puts at the bid (expiry by
         choose_expiry, strike by choose_strike, n by contracts_for on the cash after step 1);
      4. a suspended book (and every book when SPY's options look adjusted) does step 1, then buys back any open put
         at a usable ask instead of steps 2 and 3;
      5. cash: + bid x 100 x n per sale, - ask x 100 x n per buy, - the day's fees once;
      6. notes: "bid below intrinsic" for an open put whose stored bid is below strike - reference.
    A quote stamped after inputs.moment is unusable, so nothing stamped after the decision moment can change it."""
    p = dict(spec.params)
    session = as_date(inputs.session)
    moment = as_utc(inputs.moment)
    max_age = float(p.get("quote_max_age_min", 20))
    quotes = dict(inputs.quotes or {})
    put = _put(state.put)
    cash = float(state.cash)
    actions, problems, notes = [], [], []
    adjusted = tuple(getattr(inputs, "adjusted", ()) or ())
    exits_only = bool(state.suspended) or bool(adjusted)
    if adjusted:
        problems.append(f"SPY's options look adjusted ({', '.join(adjusted)} listed): nothing new is sold and an open "
                        "put is bought back")

    def buy_back(step: str) -> str | None:
        q = quotes.get(put["symbol"])
        why = quote_problem(q, moment, "buy", put["n"], max_age)
        if why is None:
            actions.append(_action(step, put["symbol"], "buy", put["n"], q["ask"], q["t"]))
        return why

    halted = False
    if put is not None and expiry_session(put["expiry"]) == session:                     # 1. close-out
        why = buy_back("close_out")
        if why:
            problems.append(f"the expiring put {put['symbol']} could not be bought back ({why}): it is kept and "
                            "nothing is sold")
            halted = True
        else:
            put = None
    if not halted:
        if exits_only:                                                                   # 4. exits only
            if put is not None:
                why = buy_back("close_out")
                if why:
                    problems.append(f"the open put {put['symbol']} could not be bought back ({why}): it is kept")
                else:
                    put = None
        else:
            exited = False
            tp, sm = p.get("take_profit"), p.get("stop_multiple")
            if put is not None and (tp is not None or sm is not None) and session < expiry_session(put["expiry"]):
                q = quotes.get(put["symbol"])                                            # 2. the owner's exits
                if quote_problem(q, moment, "buy", put["n"], max_age) is None:
                    signal = exit_signal(tp, sm, put["sale_price"], q["ask"])
                    if signal:
                        actions.append(_action(signal, put["symbol"], "buy", put["n"], q["ask"], q["t"]))
                        put, exited = None, True
            if put is None and not exited and is_sale_session(p["sale_sessions"], session):  # 3. sale
                if state.no_sale:
                    problems.append(str(state.no_sale))
                elif inputs.reference is None:
                    problems.append("no reference price (no SPY bar ending 30 to 40 minutes before the close)")
                else:
                    after_step_1 = cash - sum(a["price"] * MULTIPLIER * a["n"] for a in actions if a["side"] == "buy")
                    got, why = _sale(p, session, quotes, after_step_1, inputs.reference, moment, max_age)
                    if why:
                        problems.append(why)
                    else:
                        actions.append(got[0])
                        put = got[1]
    fees = day_fees([{"side": a["side"], "n": a["n"], "price": a["price"]} for a in actions], session)
    flow = sum((1.0 if a["side"] == "sell" else -1.0) * a["price"] * MULTIPLIER * a["n"] for a in actions)
    if put is not None and inputs.reference is not None:                                # 6. notes
        q = quotes.get(put["symbol"])
        # only a quote the decision could read: one stamped after the moment (plus the clock allowance) is never looked at
        known = q is not None and q.get("t") is not None and as_utc(q["t"]) <= as_utc(moment) + CLOCK_ALLOWANCE
        if known and _finite(q.get("bid")) and float(q["bid"]) < put["strike"] - float(inputs.reference):
            notes.append("bid below intrinsic")
    return Decision(actions=actions, fees=fees, cash_after=cash + flow - fees["total"], put_after=put,
                    problems=problems, notes=notes)


def inputs_from_record(rec: dict) -> DecisionInputs:
    """The decision's inputs rebuilt from its stored file (var/optionsbot/inputs/<day>.json.gz): the live decision and
    every later replay read them through this one function. The reference price is recomputed from the stored bars."""
    snaps = {**(rec.get("chain") or {}), **(rec.get("extra") or {})}
    return DecisionInputs(session=as_date(rec["session"]), moment=as_utc(rec["moment"]),
                          reference=reference_price(rec.get("bars") or [], rec["close"]),
                          quotes=listed_quotes(snaps), rate=rec.get("rate"), adjusted=adjusted_roots(snaps))


# ---------------------------------------------------------------------------------------------------------- storage forms
def put_to_json(put) -> dict | None:
    p = _put(put)
    if p is None:
        return None
    return {**p, "expiry": p["expiry"].isoformat(), "sale_session": p["sale_session"].isoformat()}


def state_to_json(state: BookState) -> dict:
    return {"cash": float(state.cash), "put": put_to_json(state.put), "shares": float(state.shares),
            "suspended": bool(state.suspended), "no_sale": state.no_sale}


def state_from_json(d: dict) -> BookState:
    return BookState(cash=float(d["cash"]), put=_put(d.get("put")), shares=float(d.get("shares") or 0.0),
                     suspended=bool(d.get("suspended")), no_sale=d.get("no_sale"))


def decision_to_json(dec: Decision) -> dict:
    return {"actions": [{**a, "quote_t": as_utc(a["quote_t"]).isoformat()} for a in dec.actions],
            "fees": dict(dec.fees), "cash_after": float(dec.cash_after), "put_after": put_to_json(dec.put_after),
            "problems": list(dec.problems), "notes": list(dec.notes)}


def decision_from_json(d: dict) -> Decision:
    return Decision(actions=[{**a, "quote_t": as_utc(a["quote_t"])} for a in d.get("actions") or []],
                    fees=dict(d.get("fees") or {}), cash_after=float(d["cash_after"]), put_after=_put(d.get("put_after")),
                    problems=list(d.get("problems") or []), notes=list(d.get("notes") or []))


def spec_to_json(spec: BookSpec) -> dict:
    return {"book": spec.book, "card": spec.card, "params": dict(spec.params), "kill_rules_apply": spec.kill_rules_apply}


def spec_from_json(d: dict) -> BookSpec:
    return BookSpec(str(d["book"]), str(d["card"]), dict(d["params"]), bool(d["kill_rules_apply"]))
