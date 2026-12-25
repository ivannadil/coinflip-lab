"""The stock bot's Discord messages (docs/STOCK-BOT.md section 7): plain, short, every one labelled SHADOW, or PAPER for
a session the bot acted in stage paper (research/drafts/d09-paper/SPEC.md section 6; the lab's notifier adds the
PAPER label and footer to every message), and every one naming an UNPROVEN rule as such with the final's conditions
it failed. Each builder returns (severity, title, body)."""
from __future__ import annotations

import re

from .mirror import FINAL_STATUSES, SCALE

PREFIX = "Stock bot [SHADOW]"
PREFIX_PAPER = "Stock bot [PAPER]"         # every message about a session whose acted stage is paper
HOLDINGS_SHOWN = 25                     # a book's holdings listed one per line in the portfolio message; the rest counted

REASONS = {
    "night_winners_night_only": ("one of the best average nights over the last year", "the night trade ends at the open"),
    "predicted_dividend_run_up": ("ex-dividend date predicted ten sessions ahead", None),
    "trading_hours_residual_reversal": ("fell most against its sector over trading hours", "its holding period ended"),
    "sector_residual_reversal": ("fell most against its sector", "its holding period ended"),
    "dividend_run_up": ("ex-dividend date five sessions ahead", "the last close before the ex-date"),
    "rsi2_pullback_uptrend": ("a two-session pullback in an uptrend", "its exit signal"),
}


def buy_reason(strategy: str) -> str:
    return REASONS.get(strategy, ("picked by the rule", None))[0]


def sell_reason(strategy: str, before_exdate: bool = False) -> str:
    if strategy == "predicted_dividend_run_up":
        return "the last close before the ex-date" if before_exdate else "held ten sessions"
    return REASONS.get(strategy, (None, "the rule's exit"))[1] or "the rule's exit"


def _money(x: float) -> str:
    return f"${x:,.2f}"


def _price(p: float | None) -> str:
    """A price, or the words for one that does not exist (a stock with no official close that day)."""
    return _money(p) if p is not None and p == p else "(no official close)"


def _paid(p: float | None) -> str:
    return f"at {_money(p)}" if p is not None and p == p else "with no official close"


def _unproven_lines(rules) -> list[str]:
    return [f"{r.id} is {r.label}." for r in rules if not r.proven]


def _with_labels(lines: list[str], rules) -> str:
    out = list(lines)
    extra = _unproven_lines(rules)
    if extra:
        out += [""] + extra
    return "\n".join(out)


def _list(items: list[str], limit: int = 25) -> str:
    if len(items) <= limit:
        return ", ".join(items)
    return ", ".join(items[:limit]) + f" and {len(items) - limit} more"


def open_book(session: str, sales: dict, rules, *, prefix: str = PREFIX) -> tuple[str, str, str] | None:
    """sales: rule id -> {"rule": [(ticker, price)], "control": [(ticker, price)]}. None when nothing was sold."""
    lines = []
    for r in rules:
        got = sales.get(r.id) or {}
        if got.get("rule"):
            lines.append(f"{r.title}: sold {len(got['rule'])} at the open: "
                         + _list([f"{t} {_money(p)}" for t, p in got["rule"]]))
        if got.get("control"):
            lines.append(f"{r.id} coin-flip control: sold {len(got['control'])}: "
                         + _list([f"{t} {_money(p)}" for t, p in got["control"]]))
    if not lines:
        return None
    return "INFO", f"{prefix}: sold at the open, {session}", _with_labels(lines, rules)


def decide(session: str, rule, buys: list[tuple], sells: list[tuple], held_after: int, fail_closed: str | None,
           rules) -> tuple[str, str, str]:
    """buys: [(ticker, reason)]; sells: [(ticker, reason)]. One message per rule."""
    title = f"{PREFIX}: {rule.title}, decisions for the close, {session}"
    lines = []
    if fail_closed:
        lines.append(f"No new entries today: {fail_closed}.")
    if not buys and not sells:
        lines.append(f"No change. Holding {held_after} after the close.")
    else:
        if buys:
            lines.append(f"Buy at the close ({len(buys)}):")
            lines += [f"  {t}: {why}" for t, why in buys]
        if sells:
            lines.append(f"Sell at the close ({len(sells)}):")
            lines += [f"  {t}: {why}" for t, why in sells]
        lines.append(f"Holding {held_after} after the close.")
    return ("WARNING" if fail_closed else "INFO"), title, _with_labels(lines, rules)


def close_book(session: str, per_rule: dict, rules) -> tuple[str, str, str]:
    """per_rule: rule id -> {"bought": [(ticker, price)], "sold": [(ticker, price)], "pnl", "ret", "equity",
    "control_pnl", "control_ret", "control_equity", "held": [tickers]}."""
    lines = []
    for r in rules:
        x = per_rule.get(r.id)
        if x is None:
            continue
        lines.append(f"{r.title}:")
        if x["bought"]:
            lines.append(f"  bought {len(x['bought'])} at the close: " + _list([f"{t} {_price(p)}" for t, p in x["bought"]]))
        if x["sold"]:
            lines.append(f"  sold {len(x['sold'])} at the close: " + _list([f"{t} {_price(p)}" for t, p in x["sold"]]))
        if not x["bought"] and not x["sold"]:
            lines.append("  no trades at the close")
        lines.append(f"  today {x['pnl']:+,.2f} dollars ({x['ret']:+.2%}), equity {_money(x['equity'])}; "
                     f"coin-flip control {x['control_pnl']:+,.2f} ({x['control_ret']:+.2%}), "
                     f"equity {_money(x['control_equity'])}")
        lines.append(f"  holding {len(x['held'])}" + (f": {_list(x['held'])}" if x["held"] else ""))
    return "INFO", f"{PREFIX}: the close, {session}", _with_labels(lines, rules)


def _signed(x: float) -> str:
    return ("-" if x < 0 else "+") + _money(abs(x))


def _since_start(equity: float, start: float, since: str | None, today: float, today_word: str = "today") -> str:
    gain = equity - start
    share = f" ({gain / start:+.2%})" if start else ""
    when = f" on {since}" if since else ""
    return (f"  {_money(equity)} now: {_signed(gain)}{share} since it started with {_money(start)}{when}; "
            f"{_signed(today)} {today_word}")


def _bot_label(bot_id: str) -> str:
    """A fund bot's id in words: h004_month_end_rebalancing_flow_v1_coin -> month end rebalancing flow coin-flip
    control."""
    coin = bot_id.endswith("_coin")
    name = re.sub(r"^h\d+_", "", bot_id)
    name = re.sub(r"(_v\d+)?(_coin)?$", "", name).replace("_", " ").strip()
    return f"{name} coin-flip control" if coin else name


def _holding(session: str, t: str, entry: str, paid: float | None, close: float | None, change: float | None,
             split: bool) -> str:
    if entry == session:
        return f"    {t}: bought today {_paid(paid)}"
    if close is None:
        return f"    {t}: bought {entry} {_paid(paid)}, no close today"
    note = ", adjusted for a split" if split else ""
    since = f" ({change:+.1%}{note})" if change is not None else ""
    return f"    {t}: bought {entry} {_paid(paid)}, closed today at {_money(close)}{since}"


def portfolio(session: str, books: list[dict], fund: dict | None, rules, *, prefix: str = PREFIX) -> tuple[str, str, str]:
    """Everything held after the close, in plain words (docs/STOCK-BOT.md section 7): each rule's book and its
    coin-flip control, with every holding's price paid, today's close and the change since it was bought (the price
    alone, adjusted for splits, dividends not counted), what was sold today, and the fund account from its daily
    report.

    books: [{"rule": rule, "book": "rule" or "control", "start": dollars, "since": "YYYY-MM-DD" or None, "equity",
             "pnl" (today), "held": [(ticker, entry_session, price_paid, close or None, change or None, split)],
             "sold": [(ticker, entry_session, price_paid, sold_at, change, split)]}], oldest holding first; a
             price_paid of None (no official close the day it was bought) also gives no change.
    fund: None when there is no fund account to show, {"missing": True} before its report is written, else
          {"equity", "start", "pnl_day", "holdings": [{"symbol", "bot", "qty", "avg_price", "price"}]}."""
    lines = []
    by_rule: dict = {}
    for b in books:
        by_rule.setdefault(b["rule"].id, {})[b["book"]] = b
    for r in rules:
        pair = by_rule.get(r.id) or {}
        for book in ("rule", "control"):
            b = pair.get(book)
            if b is None:
                continue
            if book == "rule":
                lines.append(f"{r.id}, the rule's own picks:")
            else:
                lines.append(f"{r.id}'s coin-flip control (the same rules on random stocks that move about as much):")
            lines.append(_since_start(b["equity"], b["start"], b.get("since"), b["pnl"]))
            held = b["held"]
            if held:
                lines.append(f"  holding {len(held)}:")
                lines += [_holding(session, *h) for h in held[:HOLDINGS_SHOWN]]
                if len(held) > HOLDINGS_SHOWN:
                    lines.append(f"    and {len(held) - HOLDINGS_SHOWN} more")
            else:
                lines.append("  holding nothing: all cash")
            for t, entry, paid, sold_at, change, split in b["sold"]:
                note = ", adjusted for a split" if split else ""
                since = f" ({change:+.1%}{note})" if change is not None else ""
                lines.append(f"  sold today: {t}, bought {entry} {_paid(paid)}, sold at {_money(sold_at)}{since}")
        if "rule" in pair and "control" in pair:
            gap = round(pair["rule"]["equity"], 2) - round(pair["control"]["equity"], 2)    # as the two lines show
            if abs(gap) < 0.005:
                lines.append(f"  {r.id} is level with its coin-flip control.")
            else:
                lines.append(f"  {r.id} is {_money(abs(gap))} {'ahead of' if gap > 0 else 'behind'} its coin-flip "
                             "control since the start.")
    if fund is not None:
        if lines:
            lines.append("")
        lines.append("Fund account (the fund bots and their coin-flip controls):")
        if fund.get("missing"):
            lines.append("  its report for today is not written yet")
        else:
            lines.append(_since_start(fund["equity"], fund["start"], None, fund["pnl_day"]))
            held = fund["holdings"]
            if held:
                lines.append(f"  holding {len(held)}:")
                for h in held[:HOLDINGS_SHOWN]:
                    change = h["price"] / h["avg_price"] - 1.0 if h["avg_price"] > 0 else float("nan")
                    lines.append(f"    {h['symbol']} for the {_bot_label(h['bot'])}: {h['qty']:,.2f} shares bought at "
                                 f"{_money(h['avg_price'])} on average, {_money(h['price'])} at the close "
                                 f"({change:+.1%})")
                if len(held) > HOLDINGS_SHOWN:
                    lines.append(f"    and {len(held) - HOLDINGS_SHOWN} more")
            else:
                lines.append("  no positions: all cash")
    if not lines:
        lines.append("Nothing to show yet.")
    return "INFO", f"{prefix}: portfolio after the close, {session}", _with_labels(lines, rules)


def alert(severity: str, what: str, body: str, rules, *, prefix: str = PREFIX) -> tuple[str, str, str]:
    return severity, f"{prefix}: {what}", _with_labels([body], rules)


def weekly(session: str, summary: dict, rules, *, prefix: str = PREFIX, paper: dict | None = None) -> tuple[str, str, str]:
    """The week's summary, on its last session: each rule against its coin-flip control and 500 random twins, the
    self-checks, the clean-session count and any stop-rule warnings. With `paper` (a week in stage paper: {"since",
    "placed", "filled", "not_filled", "sessions", "matched", "mirror": None or its week}), the clean count names the
    paper stage, and the paper orders and the Alpaca paper mirror get a line each."""
    lines = []
    for r in rules:
        x = (summary.get("rules") or {}).get(r.id)
        if not x:
            continue
        lines.append(f"{r.title}, {x['sessions']} session(s) since the start:")
        lines.append(f"  the bot {x['growth']:+.2%} (equity {_money(x['equity'])}); its coin-flip control "
                     f"{x['control_growth']:+.2%}")
        tw = x.get("twins") or {}
        if tw.get("p_value") is not None and tw.get("applicable", True) and tw.get("percentile") == tw.get("percentile"):
            lines.append(f"  against {500} random twins with the same trades: it did better than {tw['percentile']:.0f}% "
                         f"of them (p = {tw['p_value']:.2f}). Proof needs 95% or more, held for years: at the backtest's "
                         "edge, telling skill from luck takes about nine years of live data, so this is for watching.")
        elif tw.get("error"):
            lines.append(f"  the test against 500 random twins could not run this week ({tw['error'][:80]})")
        else:
            lines.append("  the test against 500 random twins starts once the bot has traded")
        for w in x.get("stop") or []:
            lines.append(f"  stop-rule warning: {w}")
    c = summary.get("clean") or {}
    if paper is None:
        lines.append(f"Self-checks this week: {summary.get('checks_matched', 0)} of {summary.get('checks', 0)} matched a "
                     f"replay on the stored data. Clean sessions in a row: {c.get('clean_in_a_row', 0)} (ten are needed "
                     "before paper).")
    else:
        lines.append(f"Self-checks this week: {summary.get('checks_matched', 0)} of {summary.get('checks', 0)} matched a "
                     f"replay on the stored data. Clean sessions in a row: {c.get('clean_in_a_row', 0)} (paper stage "
                     f"since {paper.get('since')}).")
        lines.append(f"Paper orders this week: {paper.get('placed', 0)} placed, {paper.get('filled', 0)} filled, "
                     f"{paper.get('not_filled', 0)} not filled; the paper book matched the shadow book on "
                     f"{paper.get('matched', 0)} of {paper.get('sessions', 0)} session(s).")
        lines.append(mirror_week_line(paper.get("mirror")))
    if summary.get("suspended"):
        s_ = summary["suspended"]
        lines.append(f"SUSPENDED since {s_['session']}: {s_['why']}. Exits only until the owner restarts it.")
    return "INFO", f"{prefix}: the week to {session}", _with_labels(lines, rules)


# ====================================================================================================== stage paper
# research/drafts/d09-paper/SPEC.md section 6: the messages of a session the bot acted in stage paper, the Alpaca paper
# mirror's lines and the stage changes. Shadow messages above keep their exact text.
def decide_paper(session: str, rule, buys: list[tuple], sells: list[tuple], held_after: int, fail_closed: str | None,
                 rules, mirror_lines: list[str] | None = None) -> tuple[str, str, str]:
    """The decision in stage paper: its orders for the closing auction. buys, sells: [(ticker, reason)]."""
    title = f"{PREFIX_PAPER}: {rule.title}, orders for the close, {session}"
    lines = []
    if fail_closed:
        lines.append(f"No new entries today: {fail_closed}.")
    if not buys and not sells:
        lines.append(f"No orders today. Holding {held_after} after the close.")
    else:
        if buys:
            lines.append(f"Buy orders for the closing auction ({len(buys)}):")
            lines += [f"  {t}: {why}" for t, why in buys]
        if sells:
            lines.append(f"Sell orders for the closing auction ({len(sells)}):")
            lines += [f"  {t}: {why}" for t, why in sells]
        lines.append(f"Holding {held_after} after the close.")
        lines.append("These orders are in the lab's own paper simulator and fill at the official close.")
    lines += list(mirror_lines or [])
    return ("WARNING" if fail_closed else "INFO"), title, _with_labels(lines, rules)


def close_book_paper(session: str, per_rule: dict, rules, mirror_lines: list[str] | None = None) -> tuple[str, str, str]:
    """The close in stage paper. per_rule: the shadow close_book dict plus "expired": [(ticker, reason)] and
    "paper_error": the error when the paper book could not be updated, else None."""
    lines = []
    for r in rules:
        x = per_rule.get(r.id)
        if x is None:
            continue
        lines.append(f"{r.title}:")
        bought, sold, expired = x.get("bought") or [], x.get("sold") or [], x.get("expired") or []
        if bought:
            lines.append(f"  orders filled at the close, bought {len(bought)}: "
                         + _list([f"{t} {_price(p)}" for t, p in bought]))
        if sold:
            lines.append(f"  orders filled at the close, sold {len(sold)}: " + _list([f"{t} {_price(p)}" for t, p in sold]))
        for t, why in expired:
            lines.append(f"  order not filled: {t} ({why})")
        if not bought and not sold and not expired:
            lines.append("  no orders at the close")
        if x.get("paper_error"):
            lines.append(f"  the paper book could not be updated ({x['paper_error']}); it is tried again at the "
                         "self-check")
        lines.append(f"  today {x['pnl']:+,.2f} dollars ({x['ret']:+.2%}), equity {_money(x['equity'])}; "
                     f"coin-flip control {x['control_pnl']:+,.2f} ({x['control_ret']:+.2%}), "
                     f"equity {_money(x['control_equity'])}")
        lines.append(f"  holding {len(x['held'])}" + (f": {_list(x['held'])}" if x["held"] else ""))
    lines += list(mirror_lines or [])
    return "INFO", f"{PREFIX_PAPER}: the close, {session}", _with_labels(lines, rules)


def _field(x, name: str, index: int | None = None, default=None):
    """A field of a dict, an object, or a tuple (sent: (side, qty, ticker); not sent: (side, ticker, why))."""
    if isinstance(x, dict):
        return x.get(name, default)
    if isinstance(x, (tuple, list)):
        return x[index] if index is not None and index < len(x) else default
    return getattr(x, name, default)


def _count(q) -> str:
    try:
        f = float(q)
    except (TypeError, ValueError):
        return str(q)
    return str(int(f)) if f == int(f) else f"{f:g}"


def _sent_list(items) -> str:
    return ", ".join(f"{_field(x, 'side', 0)} {_count(_field(x, 'qty', 1))} {_field(x, 'ticker', 2)}" for x in items)


def mirror_decide_lines(report: dict | None) -> list[str]:
    """The Alpaca paper mirror's lines in the decision's message, from what Mirror.send_for_decision returned:
    {"status": "off" | "nothing" | "stopped" | "sent" | "dry_run" | "orders_failed", "enabled", "why", "sent": [{side,
    qty, ticker}] in send order, "not_sent": [{side, ticker, why}] in plan order, "would_send" (a dry run), "intents"}."""
    r = report or {}
    status = r.get("status")
    intents = list(r.get("intents") or [])
    sent, not_sent = r.get("sent"), r.get("not_sent")
    if sent is None:
        sent = [i for i in intents if _field(i, "send")]
    if not_sent is None:
        not_sent = [i for i in intents if not _field(i, "send")]
    sent, not_sent = list(sent or []), list(not_sent or [])
    unsent = [f"  not sent: {_field(x, 'side', 0)} {_field(x, 'ticker', 1)} ({_field(x, 'why', 2)})" for x in not_sent]
    if status == "orders_failed" or r.get("orders_failed"):
        return ["The orders could not all be recorded in the lab's paper simulator: nothing was sent anywhere, and the "
                "paper stage ends after today (see the alert)."]
    if status == "dry_run" or r.get("dry_run"):
        would = r.get("would_send")
        if would is None:
            would = [i for i in intents if _field(i, "send")] if intents else sent
        listed = _sent_list(would) or "nothing"
        if r.get("enabled", True):
            return [f"Alpaca paper mirror (dry run, nothing sent; assuming a paper account with $100,000 of cash holding "
                    f"only what the mirror bought): would send {listed}."] + unsent
        return [f"Alpaca paper mirror: off (dry run: if it were on it would send {listed})."]
    if status == "off" or r.get("enabled") is False:
        return ["Alpaca paper mirror: off."]
    if status == "nothing" or (status is None and not sent and not not_sent and not r.get("why")):
        return ["Alpaca paper mirror: nothing to send."]
    if status == "stopped" or (status is None and r.get("why") and not sent):
        return [f"Alpaca paper mirror: nothing sent ({r.get('why')}). The lab's own paper book is not affected."]
    if sent:
        first = (f"Alpaca paper mirror: sent {len(sent)} closing-auction order(s) to the Alpaca paper account, at "
                 f"{SCALE} times this book's size in whole shares: {_sent_list(sent)}.")
    else:
        first = "Alpaca paper mirror: sent nothing."
    return [first] + unsent


def mirror_close_lines(rows, scale=SCALE) -> list[str]:
    """The Alpaca paper mirror's fills in the close message: one line per row that was sent (nothing when none was),
    then the whole-share gap of the buys. Alpaca's paper fills are at its quote near the close: a rough check."""
    sent = [r for r in rows or [] if str(_field(r, "status")) != "not_sent"]
    if not sent:
        return []
    lines = ["Alpaca paper mirror, its fills (Alpaca fills paper closing orders at its own quote near the close, not at "
             "the auction price, so this is a rough check):"]
    gap, value, bought = 0.0, 0.0, False
    for r in sent:
        side, ticker, status = _field(r, "side"), _field(r, "ticker"), str(_field(r, "status"))
        qty = _field(r, "qty") or 0
        filled = float(_field(r, "filled_qty") or 0.0)
        close = _field(r, "official_close")
        if filled > 0:
            avg, slip, model = _field(r, "filled_avg_price"), _field(r, "slippage_bps"), _field(r, "model_bps")
            if close is None or slip is None:
                line = (f"  {side} {ticker}: {filled:g} of {_count(qty)} at {_money(float(avg or 0.0))}; the official "
                        "close is not known yet")
            else:
                x = round(float(slip), 1)
                word = "worse" if x > 0 else "better" if x < 0 else "level"
                line = (f"  {side} {ticker}: {filled:g} of {_count(qty)} at {_money(float(avg))}; official close "
                        f"{_money(float(close))}: {abs(x):.1f} bp {word}; the model charges {float(model or 0.0):.1f} bp")
            if filled < float(qty):
                line += " (a partial fill)"
        elif status in FINAL_STATUSES or status == "not_received":
            line = f"  {side} {ticker}: not filled ({status})"
        else:
            line = f"  {side} {ticker}: no fill reported yet (status {status}); checked again at the self-check"
        lines.append(line)
        if side == "buy":
            bought = True
            exact = _field(r, "exact_qty")
            if exact is not None:
                g = float(exact) - float(qty)
                gap += g
                price = close if close is not None else _field(r, "ref_price")
                value += g * float(price or 0.0)
    if bought:
        lines.append(f"  whole shares left {gap:.2f} share(s) of {scale} times the book unbought (about {_money(value)} "
                     "at the close)")
    return lines


def mirror_week_line(week: dict | None) -> str:
    """The weekly summary's mirror line. week: None when the mirror is off, else {"sent", "filled_full", "partial",
    "unfilled", "not_sent", "median_bps" (None with no fill), "model_bps", "warned", "sessions"}."""
    if not week:
        return "Alpaca paper mirror this week: off."
    if week.get("median_bps") is None:
        gap = "no fill to measure"
    else:
        gap = (f"median gap to the official close {float(week['median_bps']):+.1f} bp against the model's "
               f"{float(week.get('model_bps') or 0.0):.1f} bp")
    return (f"Alpaca paper mirror this week: {week.get('sent', 0)} order(s) sent, {week.get('filled_full', 0)} filled in "
            f"full, {week.get('partial', 0)} partly, {week.get('unfilled', 0)} not filled, {week.get('not_sent', 0)} not "
            f"sent; {gap}; sessions with a mirror warning: {week.get('warned', 0)} of {week.get('sessions', 0)}.")


def _holdings_text(holdings) -> str:
    items = holdings.items() if isinstance(holdings, dict) else list(holdings or [])
    return ", ".join(f"{t} {_count(q)}" for t, q in items)


def _total(x) -> float:
    if isinstance(x, dict):
        return float(sum(float(v) for v in x.values()))
    return float(x or 0.0)


def stage_change(kind: str, *, rule_ids, effective, words=None, counts=None, opening=None, differences=None,
                 mirror_holdings=None, rules, session=None, reason=None, path=None) -> tuple[str, str, str]:
    """A change of stage. kind: promoted, owner (back to shadow on the owner's word), kill_switch, parity_error or
    paper_failure. counts: the clean counts ({"clean_in_a_row", "clean", "sessions"}); opening: the book carried over
    ({"positions", "equity", "session"}); session: the session where an automatic return happened; reason: why the
    paper orders could not be recorded; path: the kill switch file."""
    ids = ", ".join(rule_ids)
    E = str(effective)[:10]
    if session is None:
        from .. import cal
        T = f"{cal.previous_session(effective):%Y-%m-%d}"
    else:
        T = str(session)[:10]
    held = ""
    if mirror_holdings:
        held = (f" The Alpaca paper account still holds what the mirror bought: {_holdings_text(mirror_holdings)}. It "
                "stays there until the owner closes it in Alpaca's dashboard; the bot sends nothing more.")
    first = "; ".join(list(differences or [])[:3])
    if kind == "promoted":
        c = counts or {}
        o = opening or {}
        body = (f"From the decision of {E} on, {ids}'s closing trades become orders in the lab's own paper simulator "
                "(var/stockbot/paper.db) and fill at the official close, exactly as the shadow book books them; a "
                "nightly check proves the two books equal to the cent.\n"
                f"Why now: {c.get('clean_in_a_row', 0)} clean sessions in a row ({c.get('clean', 0)} of "
                f"{c.get('sessions', 0)} in all), not suspended; the owner said: \"{words or ''}\".\n"
                f"The book carries over: {int(_total(o.get('positions')))} position(s), equity "
                f"{_money(_total(o.get('equity')))} at the close of {o.get('session')}.\n"
                "The Alpaca paper mirror is off; turning it on needs its own yes.\n"
                "To stop: `qlab stockbot back-to-shadow --owner-yes`.")
        return "INFO", f"{PREFIX_PAPER}: {ids} moves to the paper stage from {E}", _with_labels([body], rules)
    if kind == "owner":
        said = f" (\"{words}\")" if words else ""
        body = (f"On the owner's word{said}, the paper stage ends: from the decision of {E} on, no orders, only "
                "decisions and would-be fills, as before." + held)
        return "INFO", f"{PREFIX}: {ids} is back in shadow from {E}", _with_labels([body], rules)
    if kind == "kill_switch":
        body = (f"The kill switch file ({path or 'var/KILL'}) was there at the decision of {E}, so no order was placed "
                "and the paper stage ended. The shadow book goes on as before; nothing was sold because of it. A return "
                "to paper needs ten clean sessions in a row and the owner's yes." + held)
        return "WARNING", f"{PREFIX}: {ids} is back in shadow from {E}: the kill switch is on", _with_labels([body], rules)
    rest = (f" That is a bug in the paper path or its data, so the paper stage ended and {T} does not count as clean. "
            "A return to paper needs a fix, ten clean sessions in a row and the owner's yes.")
    if kind == "parity_error":
        body = f"The nightly check of {T} found: {first}." + rest + held
        return ("ERROR", f"{PREFIX}: {ids} is back in shadow from {E}: the paper book differed from the shadow book",
                _with_labels([body], rules))
    if kind == "paper_failure":
        body = f"The orders of {T} could not all be recorded ({reason or 'see the alert'})." + rest + held
        return ("ERROR", f"{PREFIX}: {ids} is back in shadow from {E}: its paper orders could not be placed",
                _with_labels([body], rules))
    raise ValueError(f"unknown stage change {kind!r}")
