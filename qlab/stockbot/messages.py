"""The stock bot's Discord messages (docs/STOCK-BOT.md section 7): plain, short, every one labelled SHADOW (the
lab's notifier adds the PAPER label and footer to every message), and every one naming an UNPROVEN rule as such with
the final's conditions it failed. Each builder returns (severity, title, body)."""
from __future__ import annotations

import re

PREFIX = "Stock bot [SHADOW]"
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


def open_book(session: str, sales: dict, rules) -> tuple[str, str, str] | None:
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
    return "INFO", f"{PREFIX}: sold at the open, {session}", _with_labels(lines, rules)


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
            lines.append(f"  bought {len(x['bought'])} at the close: " + _list([f"{t} {_money(p)}" for t, p in x["bought"]]))
        if x["sold"]:
            lines.append(f"  sold {len(x['sold'])} at the close: " + _list([f"{t} {_money(p)}" for t, p in x["sold"]]))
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


def _holding(session: str, t: str, entry: str, paid: float, close: float | None, change: float | None,
             split: bool) -> str:
    if entry == session:
        return f"    {t}: bought today at {_money(paid)}"
    if close is None or change is None:
        return f"    {t}: bought {entry} at {_money(paid)}, no close today"
    note = ", adjusted for a split" if split else ""
    return f"    {t}: bought {entry} at {_money(paid)}, closed today at {_money(close)} ({change:+.1%}{note})"


def portfolio(session: str, books: list[dict], fund: dict | None, rules) -> tuple[str, str, str]:
    """Everything held after the close, in plain words (docs/STOCK-BOT.md section 7): each rule's book and its
    coin-flip control, with every holding's price paid, today's close and the change since it was bought (the price
    alone, adjusted for splits, dividends not counted), what was sold today, and the fund account from its daily
    report.

    books: [{"rule": rule, "book": "rule" or "control", "start": dollars, "since": "YYYY-MM-DD" or None, "equity",
             "pnl" (today), "held": [(ticker, entry_session, price_paid, close or None, change or None, split)],
             "sold": [(ticker, entry_session, price_paid, sold_at, change, split)]}], oldest holding first.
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
                lines.append(f"  sold today: {t}, bought {entry} at {_money(paid)}, sold at {_money(sold_at)} "
                             f"({change:+.1%}{note})")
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
    return "INFO", f"{PREFIX}: portfolio after the close, {session}", _with_labels(lines, rules)


def alert(severity: str, what: str, body: str, rules) -> tuple[str, str, str]:
    return severity, f"{PREFIX}: {what}", _with_labels([body], rules)


def weekly(session: str, summary: dict, rules) -> tuple[str, str, str]:
    """The week's summary, on its last session: each rule against its coin-flip control and 500 random twins, the
    self-checks, the clean-session count and any stop-rule warnings."""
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
    lines.append(f"Self-checks this week: {summary.get('checks_matched', 0)} of {summary.get('checks', 0)} matched a replay "
                 f"on the stored data. Clean sessions in a row: {c.get('clean_in_a_row', 0)} (ten are needed before "
                 "paper).")
    if summary.get("suspended"):
        s_ = summary["suspended"]
        lines.append(f"SUSPENDED since {s_['session']}: {s_['why']}. Exits only until the owner restarts it.")
    return "INFO", f"{PREFIX}: the week to {session}", _with_labels(lines, rules)
