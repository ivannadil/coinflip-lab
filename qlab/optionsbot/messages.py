"""The options bot's Discord messages (research/drafts/options-1/SPEC.md section 11): plain and short. Every title
starts "Options bot [SHADOW]", and every message ends by saying PAPER in its own text (card O01, rule 12; the lab's
notifier adds its own PAPER label and footer as well) and by naming each card that is not proven as UNPROVEN. Each
builder returns (severity, title, body)."""
from __future__ import annotations

import pandas as pd

from . import engine

PREFIX = "Options bot [SHADOW]"
KINDS = {"next_week_last": "the weekly put", "next_session": "the one-session put",
         "second_session": "the two-session put", "next_monthly": "the monthly put"}
STEP_WORDS = {"close_out": "its expiry day", "take_profit": "the ask fell to half the credit or less (take profit)",
              "stop": "the ask rose to twice the credit or more (stop)"}
SALE_WORDS = {"week_last": "the week's last session", "every": "every session is a sale session",
              "monthly_expiry": "the monthly expiry session", "single_night": "a session before an ordinary night"}


def money(x: float) -> str:
    return f"${x:,.2f}"


def signed(x: float) -> str:
    return ("-" if x < -0.004999 else "+") + money(abs(x))


def contract(symbol: str) -> str:
    """SPY261211P00725000 -> "SPY put, strike 725, expiring Fri 11 Dec"."""
    o = engine.parse_occ(symbol)
    kind = "put" if o.kind == "P" else "call"
    d = pd.Timestamp(o.expiry)
    return f"{o.root} {kind}, strike {o.strike:g}, expiring {d:%a} {d.day} {d:%b}"


def card_kind(card) -> str:
    return KINDS.get(card.params.get("expiry"), "the put")


def _labels(cards) -> list[str]:
    if not cards:
        return ["The options bot's cards are UNPROVEN: judged only forward, in shadow, against a control."]
    ids = [c.id for c in cards if not c.proven]
    if not ids:
        return []
    names = ids[0] if len(ids) == 1 else ", ".join(ids[:-1]) + " and " + ids[-1]
    return [f"{names} {'is' if len(ids) == 1 else 'are'} UNPROVEN: judged only forward, in shadow, against a control."]


PAPER_LINE = "PAPER trading, SHADOW stage: no order was sent anywhere."


def _with_labels(lines: list[str], cards) -> str:
    extra = [PAPER_LINE] + _labels(cards)
    return "\n".join(list(lines) + [""] + extra)


def _action_line(a: dict, reason: str) -> str:
    n = int(a["n"])
    value = a["price"] * engine.MULTIPLIER * n
    what = contract(a["symbol"])
    if a["side"] == "sell":
        return f"  sold {n} {what}, at {money(a['price'])} (the bid): a credit of {money(value)} ({reason})"
    return f"  bought back {n} {what}, at {money(a['price'])} (the ask): a debit of {money(value)} ({reason})"


def decide(session: str, at: str, rows: list[dict], cards) -> tuple[str, str, str]:
    """After DECIDE. rows: per baseline {"card", "actions", "fees", "problems", "notes", "put_after", "reasons"}
    (reasons: step -> words), in the cards' order."""
    lines, warn = [], False
    for x in rows:
        card = x["card"]
        lines.append(f"{card.title}, {card_kind(card)}:")
        for a in x["actions"]:
            lines.append(_action_line(a, (x.get("reasons") or {}).get(a["step"]) or STEP_WORDS.get(a["step"], "")))
        if x["actions"]:
            lines.append(f"  fees {money(x['fees'])}")
        else:
            held = x.get("put_after")
            lines.append("  no change: " + (f"holding {held['n']} {contract(held['symbol'])}" if held else "all cash"))
        for p in x["problems"]:
            warn = True
            lines.append(f"  fail closed: {p}")
        if "bid below intrinsic" in x.get("notes", []):
            lines.append("  note: its put's bid is below the put's value if exercised now (an early assignment the "
                         "shadow book does not simulate; counted)")
    title = f"{PREFIX}: decisions at {at}, {session}"
    return ("WARNING" if warn else "INFO"), title, _with_labels(lines or ["No books to decide for."], cards)


def open_book(session: str, rows: list[dict], cards) -> tuple[str, str, str] | None:
    """After OPEN_BOOK. rows: per baseline that sold assigned shares {"card", "shares", "price", "cost"}; None when
    nothing was sold."""
    if not rows:
        return None
    lines = []
    for x in rows:
        lines.append(f"{x['card'].title}: sold the {x['shares']:,.0f} shares its put's assignment left, at the "
                     f"official open {money(x['price'])} ({money(x['shares'] * x['price'])}, cost {money(x['cost'])})")
    return "INFO", f"{PREFIX}: assigned shares sold at the open, {session}", _with_labels(lines, cards)


def close_book(session: str, spy_close: float, rows: list[dict], cards) -> tuple[str, str, str]:
    """After CLOSE_BOOK. rows: per baseline {"card", "put", "mark", "carried", "value", "change", "control_value",
    "control_change", "lead", "expiry": None | ("assigned" | "expired", put), "shares"}."""
    lines = [f"SPY's official close: {money(spy_close)}."]
    for x in rows:
        card = x["card"]
        lines.append(f"{card.title}:")
        if x.get("expiry"):
            outcome, put = x["expiry"]
            if outcome == "assigned":
                lines.append(f"  its {contract(put['symbol'])} was held to its expiry and assigned: "
                             f"{put['n'] * engine.MULTIPLIER} shares bought at {money(put['strike'])}, sold at the next "
                             "open")
            else:
                lines.append(f"  its {contract(put['symbol'])} was held to its expiry and expired worthless")
        if x.get("put"):
            mark = "no mark yet" if x.get("mark") is None else f"marked at {money(x['mark'])}"
            lines.append(f"  holding {x['put']['n']} {contract(x['put']['symbol'])}, {mark}"
                         + (" (carried: no usable quote at the close)" if x.get("carried") else ""))
        elif x.get("shares"):
            lines.append(f"  holding {x['shares']:,.0f} assigned shares until the next open")
        else:
            lines.append("  all cash")
        lines.append(f"  the book {money(x['value'])} ({signed(x['change'])} today); its control "
                     f"{money(x['control_value'])} ({signed(x['control_change'])} today)")
        lead = x["lead"]
        if abs(lead) < 0.005:
            lines.append("  level with its control since the start")
        else:
            lines.append(f"  {money(abs(lead))} {'ahead of' if lead > 0 else 'behind'} its control since the start")
    return "INFO", f"{PREFIX}: the close, {session}", _with_labels(lines, cards)


def alert(severity: str, what: str, body: str, cards) -> tuple[str, str, str]:
    return severity, f"{PREFIX}: {what}", _with_labels([body], cards)


def weekly(session: str, summary: dict, cards) -> tuple[str, str, str]:
    """The week's summary, on its last session after CHECK. summary: {"books": {book: {...}}, "clean": {...},
    "kill": {card: [lines]}, "suspended": [books], "spy": {"close", "first", "first_close", "week_from",
    "week_from_close"} or None}."""
    lines = []
    spy = summary.get("spy")
    if spy:
        lines.append(f"SPY: {money(spy['close'])} at the close, {spy['close'] / spy['week_from_close'] - 1:+.2%} this "
                     f"week, {spy['close'] / spy['first_close'] - 1:+.2%} since the bot's first close "
                     f"({money(spy['first_close'])} on {spy['first']}; the price alone).")
    for card in cards:
        books = [b for b in summary["books"] if summary["books"][b]["card"] == card.id]
        lines.append(f"{card.title}, {card_kind(card)}:")
        for book in books:
            x = summary["books"][book]
            name = "baseline" if book == card.id else f"neighbour {book.split('.n')[-1]} ({x['label']})"
            lines.append(f"  {book} {name}: {money(x['value'])} ({signed(x['value'] - x['start'])} since the start); "
                         f"control {money(x['control_value'])}; {x['cycles']} cycle(s), lead {x['lead_sum']:+.3%}"
                         + (f", median cost {x['median_cost']:.4%}" if x.get("median_cost") is not None else ""))
        base = summary["books"].get(card.id)
        if base:
            cc = base.get("control_costs") or {}
            if cc:
                lead = base["value"] - base["control_value"]
                lines.append(f"  {card.id} against its control at other control costs (description only): "
                             f"{signed(lead)} at half a cent a share (the card's), "
                             f"{signed(lead + cc['half_cent'] - cc['bp_1_5'])} at 1.5 bp, "
                             f"{signed(lead + cc['half_cent'])} at no cost")
            lines.append(f"  bids below intrinsic value at a decision so far: {base.get('below_intrinsic', 0)}")
        f = summary.get("fills", {}).get(card.id) or {}
        lines.append(f"  fill checks: {_checks(f)}")
        near = summary.get("neighbour_fills", {}).get(card.id)
        if near and near.get("books"):
            lines.append(f"  fill checks of its {near['books']} neighbours: {_checks(near)}")
        for w in summary.get("kill", {}).get(card.id) or []:
            lines.append(f"  kill rule: {w}")
        if card.id in (summary.get("suspended") or []):
            lines.append(f"  SUSPENDED: exits only until the owner restarts it (`qlab optionsbot resume --owner-yes "
                         f"{card.id}`)")
    c = summary.get("clean") or {}
    lines.append(f"Clean sessions: {c.get('clean', 0)} of {c.get('sessions', 0)}, {c.get('clean_in_a_row', 0)} in a "
                 "row.")
    return "INFO", f"{PREFIX}: the week to {session}", _with_labels(lines, cards)


def _checks(f: dict) -> str:
    return (f"{f.get('pass', 0)} passed, {f.get('fail', 0)} failed, {f.get('unchecked', 0)} unchecked, "
            f"{f.get('error', 0)} not read")


def checkpoint(session: str, card, number: int, result: dict, cards) -> tuple[str, str, str]:
    """A forward-test checkpoint (every 252 sessions, at most ten)."""
    t = result.get("t")
    lines = [f"Checkpoint {number} of {card.checkpoints_max} for {card.title}: {result['cycles']} completed cycle(s), "
             f"t = {'n/a' if t is None else f'{t:.2f}'} (proof needs {card.checkpoint_t:.2f} with the neighbours "
             f"agreeing); the neighbours {'agree' if result['agreement'] else 'do not agree'}.",
             result["verdict"]]
    sev = "WARNING" if result.get("retire") else "INFO"
    return sev, f"{PREFIX}: forward-test checkpoint {number}, {card.id}, {session}", _with_labels(lines, cards)
