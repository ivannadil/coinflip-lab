"""Daily report for one session: a Markdown file to read and a JSON file for machines.

Everything in it is PAPER TRADING. Dollar figures are simulated and say nothing
about what real orders would have earned.
"""
from __future__ import annotations

import json
import math
import sqlite3
from datetime import datetime, timezone

import pandas as pd

from .. import cal
from ..data import store
from ..execution.broker import OrderState
from ..execution.sim import PORTFOLIO, SimBroker
from ..live.paths import Paths
from ..live.settings import Settings
from ..live.state import PHASES, StateStore

LABEL = "PAPER TRADING: simulated money only"


def _f(x, default=0.0) -> float:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return default
    return v if math.isfinite(v) else default


def research_counts(paths: Paths) -> dict | None:
    """Hypothesis counts by status from the research ledger, if it exists."""
    if not paths.lab_db.exists():
        return None
    try:
        conn = sqlite3.connect(f"file:{paths.lab_db}?mode=ro", uri=True)
        try:
            has = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='hypotheses'").fetchone()
            if not has:
                return None
            cols = [r[1] for r in conn.execute("PRAGMA table_info(hypotheses)")]
            if "status" not in cols:
                return None
            rows = conn.execute("SELECT status, COUNT(*) FROM hypotheses GROUP BY status").fetchall()
            return {str(s): int(n) for s, n in rows}
        finally:
            conn.close()
    except sqlite3.Error:
        return None


def market_conditions(session: str) -> dict:
    out: dict = {}
    day = pd.Timestamp(session)
    try:
        vix = store.load("VIX")["close"]
        if day in vix.index:
            out["vix_close"] = _f(vix.loc[day])
            hist = vix.loc[:day].tail(252)
            out["vix_percentile_1y"] = float((hist <= vix.loc[day]).mean())
    except Exception:  # noqa: BLE001
        pass
    try:
        spy = store.load("SPY")
        if day in spy.index:
            i = spy.index.get_loc(day)
            row = spy.iloc[i]
            out["spy_day_return"] = _f(row["close"] / row["open"] - 1.0)
            before = cal.previous_session(day)
            if before not in spy.index:                 # never the move since some earlier day (2026-12-23)
                out["spy_missing"] = str(before.date())
            else:
                prev = spy.loc[before]
                out["spy_night_return"] = _f((row["open"] + row["dividend"]) / prev["close"] - 1.0)
                out["spy_close_to_close"] = _f((row["close"] + row["dividend"]) / prev["close"] - 1.0)
    except Exception:  # noqa: BLE001
        pass
    return out


def stance(decisions: list[dict], segment: str) -> str:
    """What a bot's rules asked for in one segment of the day: 'SPY 100%', 'flat', or 'no decision logged'
    (its order window was skipped, or its data was stale)."""
    rows = [d for d in decisions if d["segment"] == segment]
    if not rows:
        return "no decision logged"
    held = [f"{d['symbol']} {_f(d['weight']):.0%}" for d in rows if _f(d["weight"]) > 0]
    return ", ".join(held) if held else "flat"


def _bot_row(broker: SimBroker, state: StateStore, session: str, bot_id: str, spec, closes: dict) -> dict:
    snap = broker.snapshot(session, bot_id) or {}
    funded = broker.funded_amount(bot_id) if broker.is_funded(bot_id) else 0.0
    equity = _f(snap.get("equity"), funded) if funded else 0.0
    dd = broker.drawdown(bot_id) if funded else {"dd": 0.0, "hwm": funded}
    sells = [f for f in broker.fills(bot_id=bot_id) if f["side"] == "sell"]
    wins = [f for f in sells if f["realized_pnl"] > 0]
    today = broker.fills(session=session, bot_id=bot_id)
    orders = broker.orders(session=session, bot_id=bot_id)
    risk = state.bot_risk(bot_id)
    positions = [{"symbol": s, "qty": p.qty, "avg_price": p.avg_price, "value": p.qty * _f(closes.get(s), p.avg_price),
                  "target_weight": p.target_weight} for s, p in broker.positions(bot_id).items()]
    decisions = state.decisions(session, bot_id)
    logged = [{"phase": d["phase"], "segment": d["segment"], "target_session": d["target_session"],
               "symbol": d["symbol"], "weight": _f(d["strategy_weight"]), "action": d["action"]} for d in decisions]
    return {
        "id": bot_id,
        "strategy": spec.strategy if spec else "(not in bots.yaml)",
        "params": spec.params if spec else {},
        "stage": spec.stage if spec else "unlisted",
        "card": spec.card if spec else None,
        "funded": funded, "equity": equity, "cash": _f(snap.get("cash"), broker.cash(bot_id)),
        "pnl_day": _f(snap.get("pnl_day")), "pnl_total": equity - funded if funded else 0.0,
        "return_total": (equity / funded - 1.0) if funded else 0.0,
        "drawdown": _f(dd["dd"]), "risk_state": risk["state"], "size_mult": _f(risk["size_mult"], 1.0),
        "decisions_today": len(decisions),
        "decisions": logged, "decided_day": stance(logged, "day"), "decided_night": stance(logged, "night"),
        "orders_today": len(orders),
        "rejected_today": sum(1 for o in orders if o.state is OrderState.REJECTED),
        "fills_today": len(today),
        "closed_trades": len(sells), "wins": len(wins), "losses": len(sells) - len(wins),
        "win_rate": (len(wins) / len(sells)) if sells else None,
        "expectancy_per_closed_trade": (sum(f["realized_pnl"] for f in sells) / len(sells)) if sells else None,
        "costs_total": sum(f["cost"] for f in broker.fills(bot_id=bot_id)),
        "positions": positions,
    }


FORWARD_KEYS = ("id", "stage", "since", "through", "sessions", "status", "so_far", "realised", "expected_p5",
                "expected_p50",
                "expected_p95", "percentile_vs_own_history", "percentile_vs_shift_twins", "max_drawdown")


def forward_results(paths: Paths, check_all=None) -> list[dict] | None:
    """What each listed bot's rules have made since promotion, recomputed by the engine (`qlab monitor`, tier T5,
    net of costs, over cash). A shadow bot has no book, so without this the report shows it at $0.00 however its
    rules did. Only for the live paper book: a replay or a test has no promotion record of its own. A failure is
    reported in the rows and never breaks the report."""
    if paths.sandbox or paths.var != Paths.live().var:
        return None
    try:
        if check_all is None:
            from ..research.monitor import check_all
        rows = check_all()
    except Exception as exc:  # noqa: BLE001 - the report must still go out
        return [{"error": f"{type(exc).__name__}: {exc}"[:300]}]
    return [{k: r.get(k) for k in FORWARD_KEYS if k in r} for r in rows]


def build_report(paths: Paths, session: str, settings: Settings, broker: SimBroker | None = None,
                 state: StateStore | None = None) -> dict:
    own = broker is None or state is None
    broker = broker or SimBroker(paths.paper_db, settings.limits.virtual_equity)
    state = state or StateStore(paths.paper_db)
    try:
        closes = {r["symbol"]: r["price"] for r in broker.conn.execute(
            "SELECT symbol, price FROM positions_eod WHERE session=?", (session,))}
        snap = broker.snapshot(session, PORTFOLIO)
        ve = broker.virtual_equity
        if snap is None:
            last = broker.last_snapshot(PORTFOLIO) or {"equity": ve, "cash": ve, "positions_value": 0.0}
            snap = {"equity": last["equity"], "cash": last["cash"], "positions_value": last["positions_value"], "pnl_day": 0.0}
        end_eq = _f(snap["equity"], ve)
        start_eq = end_eq - _f(snap["pnl_day"])
        dd = broker.drawdown(PORTFOLIO)

        specs = {b.id: b for b in settings.bots}
        ids = list(specs) + [b for b in broker.bots() if b not in specs]
        rows = [_bot_row(broker, state, session, bid, specs.get(bid), closes) for bid in ids]
        controls = [r for r in rows if r["stage"] == "control"]
        bots = [r for r in rows if r["stage"] != "control"]

        orders = broker.orders(session=session)
        rejected = [{"id": o.client_order_id, "bot_id": o.bot_id, "symbol": o.symbol, "side": o.side.value,
                     "state": o.state.value, "reason": o.reason}
                    for o in orders if o.state in (OrderState.REJECTED, OrderState.EXPIRED)]
        phases = {p: (state.phase_status(session, p) or "not run") for p in PHASES}
        post = state.phase(session, "POST_CLOSE") or {"detail": {}}
        alerts = [{"severity": a["severity"], "title": a["title"], "body": a["body"]} for a in state.alerts(session)]
        par = state.parity(session)
        mism = [p for p in par if not p["matched"]]
        proxies = [abs(p["proxy_bps"]) for p in par if p["proxy_bps"] is not None]
        ranked = sorted([b for b in bots if b["funded"]], key=lambda b: b["pnl_day"])
        gross = _f(snap["positions_value"])
        report = {
            "label": LABEL,
            "session": session,
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "system": {
                "mode": "paper", "phases": phases, "alerts": alerts,
                "active_bots": sum(1 for b in settings.bots if b.stage in ("paper", "shadow", "control")),
                "kill_switch": paths.kill_file.exists(),
                "portfolio_review_open": state.flag("portfolio_review"),
                "sandbox": paths.sandbox,
            },
            "portfolio": {
                "virtual_start": ve, "start_equity": start_eq, "end_equity": end_eq,
                "pnl_day": _f(snap["pnl_day"]), "ret_day": (_f(snap["pnl_day"]) / start_eq) if start_eq else 0.0,
                "pnl_total": end_eq - ve, "ret_total": end_eq / ve - 1.0 if ve else 0.0,
                "drawdown": _f(dd["dd"]), "high_water_mark": _f(dd["hwm"]),
                "cash": _f(snap["cash"]), "positions_value": gross,
                "exposure": gross / end_eq if end_eq else 0.0,
                "capital_utilization": sum(b["funded"] for b in rows) / ve if ve else 0.0,
                "reserve": broker.reserve(),
            },
            "bots": bots,
            "controls": controls,
            "best_bot": ranked[-1]["id"] if ranked else None,
            "worst_bot": ranked[0]["id"] if ranked else None,
            "trades": broker.fills(session=session),
            "rejected_orders": rejected,
            "dividends": [dict(r) for r in broker.conn.execute("SELECT * FROM dividends WHERE session=?", (session,))],
            "risk": {
                "events": post["detail"].get("risk_events", []),
                "limits": {"daily_loss_halt": settings.limits.daily_loss_halt,
                           "portfolio_drawdown_review": settings.limits.portfolio_drawdown_review,
                           "max_bot_capital_fraction": settings.limits.max_bot_capital_fraction,
                           "max_gross_exposure": settings.limits.max_gross_exposure},
                "usage": {"day_loss_vs_limit": max(-_f(snap["pnl_day"]) / start_eq, 0.0) / settings.limits.daily_loss_halt
                          if start_eq else 0.0,
                          "drawdown_vs_limit": _f(dd["dd"]) / settings.limits.portfolio_drawdown_review},
                "open_reconciliation": post["detail"].get("open_reconciliation", []),
            },
            "parity": {"checked": len(par), "mismatches": mism,
                       "max_proxy_bps": max(proxies) if proxies else 0.0},
            "mirror": state.mirror_rows(session),
            "forward": forward_results(paths),
            "market": market_conditions(session),
            "research": research_counts(paths),
        }
        return report
    finally:
        if own:
            broker.close()
            state.close()


def _money(x) -> str:
    return f"${_f(x):,.2f}"


def _signed(x) -> str:
    return f"${_f(x):+,.2f}"


def _bot_table(rows: list[dict]) -> list[str]:
    if not rows:
        return ["None.", ""]
    out = ["| Bot | Strategy | Stage | Equity | Day | Total | Drawdown | Risk | Decisions | Fills | Closed W/L | Positions |",
           "|---|---|---|---:|---:|---:|---:|---|---:|---:|---|---|"]
    for b in rows:
        pos = ", ".join(f"{p['symbol']} {p['qty']:.3f}" for p in b["positions"]) or "flat"
        wl = f"{b['wins']}/{b['losses']}"
        equity = _money(b["equity"]) if b["funded"] else "not funded"
        out.append(f"| {b['id']} | {b['strategy']} | {b['stage']} | {equity} | {_signed(b['pnl_day'])} | "
                   f"{_signed(b['pnl_total'])} | {b['drawdown']:.2%} | {b['risk_state']} | {b['decisions_today']} | "
                   f"{b['fills_today']} | {wl} | {pos} |")
    return out + [""]


def forward_line(x: dict) -> str:
    """One bot's would-be result since promotion, in words (Discord and the Markdown report). A row of an unexpected
    shape gives a plain line rather than an error: the daily report must always go out."""
    try:
        return _forward_line(x)
    except Exception:  # noqa: BLE001
        return f"{x.get('id', '?')} [{x.get('stage', '?')}]: {x.get('status') or 'no result to show'}"


def _forward_line(x: dict) -> str:
    if x.get("error"):
        return f"could not be computed: {x['error']}"
    if x.get("realised") is None:
        if x.get("so_far") is not None:
            return (f"{x['id']} [{x['stage']}]: {x['so_far']:+.2%} over {x['sessions']} sessions since {x['since']} "
                    f"(data through {x.get('through')}); {x.get('status')}")
        return f"{x.get('id')} [{x.get('stage')}]: {x.get('status')}"
    return (f"{x['id']} [{x['stage']}]: {x['realised']:+.2%} over {x['sessions']} sessions since {x['since']} "
            f"(data through {x.get('through')}); its own history gives {x['expected_p5']:+.1%} to "
            f"{x['expected_p95']:+.1%} for a stretch this long; it beats {x['percentile_vs_shift_twins']:.0f}% of "
            f"its time-shifted twins; {x['status']}")


def forward_markdown(rows) -> list[str]:
    if not rows:
        return []
    return (["## Each bot as if it had traded since promotion", "",
             "Recomputed by the engine from the bot's rules on market data (`qlab monitor`, tier T5): net of costs, "
             "over cash. This is how a shadow bot is judged, since it holds nothing in the paper book.", ""]
            + [f"- {forward_line(x)}" for x in rows] + [""])


def render_markdown(r: dict) -> str:
    p, s = r["portfolio"], r["system"]
    L = [f"# Daily report, {r['session']}", "", f"**{r['label']}.** Nothing below is real profit or loss.", ""]
    if s.get("sandbox"):
        L += ["_This is a replay in a sandbox, not the forward paper record._", ""]
    L += ["## System", "",
          "Phases: " + ", ".join(f"{k} {v}" for k, v in s["phases"].items()) + ".",
          f"Bots running: {s['active_bots']}. Kill switch: {'ON' if s['kill_switch'] else 'off'}. "
          f"Portfolio review: {s['portfolio_review_open'] or 'none open'}.", ""]
    if s["alerts"]:
        L += ["Alerts:", ""] + [f"- {a['severity']}: {a['title']}" + (f" ({a['body']})" if a["body"] else "") for a in s["alerts"]] + [""]
    L += ["## Portfolio (paper)", "",
          f"- Virtual equity: {_money(p['start_equity'])} at the start of the day, {_money(p['end_equity'])} at the close",
          f"- Day: {_signed(p['pnl_day'])} ({p['ret_day']:+.2%})",
          f"- Since the start ({_money(p['virtual_start'])}): {_signed(p['pnl_total'])} ({p['ret_total']:+.2%})",
          f"- Drawdown from the high-water mark: {p['drawdown']:.2%}",
          f"- Exposure at the close: {p['exposure']:.0%}; capital handed to bots: {p['capital_utilization']:.0%}; "
          f"reserve {_money(p['reserve'])}", ""]
    L += ["## Bots", ""] + _bot_table(r["bots"])
    if r.get("best_bot") and r["best_bot"] != r.get("worst_bot"):
        L += [f"Best today: {r['best_bot']}. Worst today: {r['worst_bot']}.", ""]
    L += ["## Coin-flip controls", "",
          "Same instruments, sizing and costs as the real bots, with the signal replaced by chance. "
          "A real bot that cannot beat these has shown nothing.", ""] + _bot_table(r["controls"])
    decided = [b for b in r["bots"] + r["controls"] if "decided_day" in b]
    if decided:
        L += ["## What each bot decided", "",
              "The share of its own sleeve each bot's rules asked for. Shadow bots are logged only: nothing is bought "
              "for them, and their results are measured by `qlab monitor`. A control bot's choice is a coin flip.", "",
              "| Bot | Stage | Today, open to close | Overnight, into the next session |", "|---|---|---|---|"]
        L += [f"| {b['id']} | {b['stage']} | {b['decided_day']} | {b['decided_night']} |" for b in decided] + [""]
    L += forward_markdown(r.get("forward"))
    L += ["## Trades (simulated fills)", ""]
    if r["trades"]:
        L += ["| Bot | Side | Symbol | Shares | Fill | Official print | Cost | Auction | P&L on exit |", "|---|---|---|---:|---:|---:|---:|---|---:|"]
        for f in r["trades"]:
            pnl = _signed(f["realized_pnl"]) if f["side"] == "sell" else ""
            L.append(f"| {f['bot_id']} | {f['side']} | {f['symbol']} | {f['qty']:.4f} | {_money(f['price'])} | "
                     f"{_money(f['raw_price'])} | {_money(f['cost'])} | {'open' if f['tif'] == 'opg' else 'close'} | {pnl} |")
        L.append("")
    else:
        L += ["No fills today. Doing nothing is a valid outcome.", ""]
    if r["rejected_orders"]:
        L += ["Orders that did not trade:", ""] + [f"- {o['id']}: {o['state']}, {o['reason']}" for o in r["rejected_orders"]] + [""]
    if r["dividends"]:
        L += ["Dividends credited: " + ", ".join(f"{d['symbol']} {_money(d['amount'])} ({d['bot_id']})" for d in r["dividends"]) + ".", ""]
    risk = r["risk"]
    L += ["## Risk", "",
          f"- Daily loss used: {risk['usage']['day_loss_vs_limit']:.0%} of the {risk['limits']['daily_loss_halt']:.1%} limit",
          f"- Drawdown used: {risk['usage']['drawdown_vs_limit']:.0%} of the {risk['limits']['portfolio_drawdown_review']:.0%} review level"]
    L += [f"- {e}" for e in risk["events"]] or ["- No risk events."]
    if risk["open_reconciliation"]:
        L += [f"- Opening fill booked {x['bps']:+.1f} bps off the official open: {x['symbol']} ({x['bot_id']})" for x in risk["open_reconciliation"]]
    L.append("")
    par = r["parity"]
    L += ["## Decision check", "",
          f"{par['checked']} decision(s) were re-computed after the close on final data; "
          f"{len(par['mismatches'])} differed. Largest gap between a near-close stand-in price and the official "
          f"close: {par['max_proxy_bps']:.1f} bps.", ""]
    for m in par["mismatches"]:
        L.append(f"- {m['bot_id']} {m['symbol']} ({m['segment']}): decided {m['decided']:.3f}, final data says {m['recomputed']:.3f}")
    if par["mismatches"]:
        L.append("")
    if r.get("mirror"):
        L += ["## Paper-broker mirror", ""] + [
            f"- {m['side']} {m['qty']} {m['symbol']} ({m['tif']}): {m['status']}"
            + (f", broker fill ${m['fill_price']:,.2f}" if m.get("fill_price") else "") for m in r["mirror"]] + [""]
    m = r["market"]
    if m:
        L += ["## Market", ""]
        if "vix_close" in m:
            L.append(f"- VIX closed at {m['vix_close']:.2f} (higher than {m.get('vix_percentile_1y', 0):.0%} of the past year)")
        if "spy_close_to_close" in m:
            L.append(f"- SPY: {m['spy_close_to_close']:+.2%} close to close ({m.get('spy_night_return', 0):+.2%} overnight, "
                     f"{m.get('spy_day_return', 0):+.2%} during the day)")
        elif "spy_missing" in m:
            L.append(f"- SPY: {m.get('spy_day_return', 0):+.2%} from the open to the close. No close-to-close move: the "
                     f"stored prices lack {m['spy_missing']}.")
        L.append("")
    if r.get("research"):
        L += ["## Research pipeline", "", ", ".join(f"{k}: {v}" for k, v in sorted(r["research"].items())) + ".", ""]
    return "\n".join(L)


def write_report(paths: Paths, session: str, settings: Settings, broker: SimBroker | None = None,
                 state: StateStore | None = None):
    """Writes reports/daily/<session>.md and .json. Returns (md_path, json_path, report)."""
    report = build_report(paths, session, settings, broker, state)
    paths.daily_reports.mkdir(parents=True, exist_ok=True)
    md, js = paths.daily_reports / f"{session}.md", paths.daily_reports / f"{session}.json"
    md.write_text(render_markdown(report), encoding="utf-8")
    js.write_text(json.dumps(report, indent=1, default=str, sort_keys=True), encoding="utf-8")
    return md, js, report
