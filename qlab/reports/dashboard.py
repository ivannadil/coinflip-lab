"""One static HTML page that shows what the system is doing, with no server and no
external assets. Regenerated after every close and by `qlab dashboard`.

Everything on it is PAPER TRADING and says so at the top.
"""
from __future__ import annotations

import html
from datetime import datetime, timezone
from pathlib import Path

from ..data import store
from ..execution.sim import PORTFOLIO, SimBroker
from ..live.paths import Paths
from ..live.settings import Settings
from ..live.state import PHASES, StateStore
from . import daily

CSS = """
:root{--bg:#f6f5f1;--fg:#1c1b19;--muted:#6a675f;--card:#fffefb;--border:#dedad0;--accent:#2f5d8a;--pos:#2f7d4f;
--neg:#b23b3b;--warn:#a86a00;--banner:#3a2a00;--banner-bg:#f6d98a}
@media (prefers-color-scheme: dark){:root{--bg:#141413;--fg:#ecebe6;--muted:#a09d94;--card:#1d1d1b;--border:#34332f;
--accent:#8fb8de;--pos:#7cc79a;--neg:#e58b8b;--warn:#e0b060;--banner:#1a1300;--banner-bg:#d9b95c}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);
font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif}
.banner{background:var(--banner-bg);color:var(--banner);font-weight:700;text-align:center;padding:10px 16px;letter-spacing:.04em}
main{max-width:1040px;margin:0 auto;padding:20px 16px 48px}
h1{font-size:22px;margin:8px 0 2px}h2{font-size:16px;margin:28px 0 10px}
.sub{color:var(--muted);margin:0 0 16px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px}
.card{background:var(--card);border:1px solid var(--border);border-radius:8px;padding:12px 14px}
.card .k{color:var(--muted);font-size:12px;text-transform:uppercase;letter-spacing:.05em}
.card .v{font-size:20px;font-weight:650;font-variant-numeric:tabular-nums}
.pos{color:var(--pos)}.neg{color:var(--neg)}.warn{color:var(--warn)}
.scroll{overflow-x:auto;background:var(--card);border:1px solid var(--border);border-radius:8px}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th,td{padding:7px 10px;border-bottom:1px solid var(--border);text-align:right;white-space:nowrap}
th:first-child,td:first-child,td.l,th.l{text-align:left}th{color:var(--muted);font-weight:600;font-size:12px}
tr:last-child td{border-bottom:none}
svg{display:block;width:100%;height:auto}.chart{background:var(--card);border:1px solid var(--border);border-radius:8px;padding:8px}
.empty{color:var(--muted);padding:14px}
footer{color:var(--muted);font-size:12px;margin-top:28px}
"""


def _e(x) -> str:
    return html.escape(str(x))


def _money(x) -> str:
    return f"${float(x):,.2f}"


def _signed(x) -> str:
    v = float(x)
    cls = "pos" if v > 0 else ("neg" if v < 0 else "")
    return f'<span class="{cls}">${v:+,.2f}</span>'


def _pct(x, signed: bool = False) -> str:
    v = float(x)
    if not signed:
        return f"{v:.2%}"
    cls = "pos" if v > 0 else ("neg" if v < 0 else "")
    return f'<span class="{cls}">{v:+.2%}</span>'


def _chart(points: list[tuple[str, float]], title: str, color: str, fmt) -> str:
    if len(points) < 2:
        return f'<div class="chart"><div class="empty">{_e(title)}: not enough sessions yet.</div></div>'
    w, h, pad = 720, 170, 34
    ys = [p[1] for p in points]
    lo, hi = min(ys), max(ys)
    if hi - lo < 1e-12:
        lo, hi = lo - 1.0, hi + 1.0
    n = len(points)
    coords = " ".join(f"{pad + i * (w - 2 * pad) / (n - 1):.1f},{h - pad - (y - lo) / (hi - lo) * (h - 2 * pad):.1f}"
                      for i, y in enumerate(ys))
    return (f'<div class="chart"><svg viewBox="0 0 {w} {h}" role="img" aria-label="{_e(title)}">'
            f'<text x="{pad}" y="16" fill="var(--muted)" font-size="12">{_e(title)}</text>'
            f'<text x="{w - pad}" y="16" fill="var(--muted)" font-size="12" text-anchor="end">'
            f'high {_e(fmt(hi))} / low {_e(fmt(lo))}</text>'
            f'<polyline fill="none" stroke="var({color})" stroke-width="2" points="{coords}"/>'
            f'<text x="{pad}" y="{h - 8}" fill="var(--muted)" font-size="11">{_e(points[0][0])}</text>'
            f'<text x="{w - pad}" y="{h - 8}" fill="var(--muted)" font-size="11" text-anchor="end">{_e(points[-1][0])}</text>'
            f'</svg></div>')


def _bots_table(rows: list[dict]) -> str:
    if not rows:
        return '<div class="scroll"><div class="empty">None yet.</div></div>'
    head = ("<tr><th>Bot</th><th class='l'>Strategy</th><th class='l'>Stage</th><th>Equity</th><th>Day</th><th>Total</th>"
            "<th>Drawdown</th><th class='l'>Risk</th><th>Closed W/L</th><th class='l'>Holding</th></tr>")
    body = ""
    for b in rows:
        pos = ", ".join(f"{p['symbol']} {p['qty']:.3f}" for p in b["positions"]) or "flat"
        risk_cls = "" if b["risk_state"] == "ok" else "warn"
        body += (f"<tr><td>{_e(b['id'])}</td><td class='l'>{_e(b['strategy'])}</td><td class='l'>{_e(b['stage'])}</td>"
                 f"<td>{_money(b['equity']) if b['funded'] else 'not funded'}</td><td>{_signed(b['pnl_day'])}</td>"
                 f"<td>{_signed(b['pnl_total'])}</td>"
                 f"<td>{_pct(b['drawdown'])}</td><td class='l {risk_cls}'>{_e(b['risk_state'])}</td>"
                 f"<td>{b['wins']}/{b['losses']}</td><td class='l'>{_e(pos)}</td></tr>")
    return f'<div class="scroll"><table>{head}{body}</table></div>'


def _health(paths: Paths, settings: Settings, state: StateStore, session: str | None) -> list[tuple[str, str]]:
    rows: list[tuple[str, str]] = [("Mode", "PAPER (the only mode this code has)")]
    rows.append(("Last tick", state.flag("last_tick") or "never"))
    if session:
        rows.append((f"Phases, {session}", ", ".join(f"{p} {state.phase_status(session, p) or 'not run'}" for p in PHASES)))
    try:
        m = store.manifest()
        lasts = sorted({v["last"] for v in m.values()})
        rows.append(("Data", f"{len(m)} series cached, newest bar {lasts[-1]}" if lasts else "no data cached"))
    except Exception:  # noqa: BLE001
        rows.append(("Data", "cache not readable"))
    rows.append(("Kill switch", "ON: no new entries" if paths.kill_file.exists() else "off"))
    rows.append(("Portfolio review", state.flag("portfolio_review") or "none open"))
    from ..notify.discord import Notifier

    rows.append(("Discord", "webhook set" if Notifier(paths).webhook_configured() else "not set: messages go to the local log"))
    plist = Path.home() / "Library" / "LaunchAgents" / "com.coinfliplab.tick.plist"
    rows.append(("Scheduler", "launchd job installed" if plist.exists() else "not installed (run ops/install.sh --yes)"))
    mirror = (settings.system.get("execution", {}).get("alpaca_paper") or {}).get("enabled", False)
    rows.append(("Paper-broker mirror", "enabled in config" if mirror else "off (local simulator only)"))
    return rows


def render(paths: Paths, settings: Settings, broker: SimBroker, state: StateStore) -> str:
    session = state.last_session()
    report = daily.build_report(paths, session, settings, broker, state) if session else None
    hist = broker.history(PORTFOLIO)
    ve = broker.virtual_equity
    eq = hist[-1][1] if hist else ve
    dd = broker.drawdown(PORTFOLIO)
    day = report["portfolio"]["pnl_day"] if report else 0.0
    cards = [
        ("Virtual account value", _money(eq)),
        ("Last session", _signed(day)),
        ("Since start", f"{_signed(eq - ve)} ({_pct(eq / ve - 1.0, True)})"),
        ("Drawdown from peak", _pct(dd["dd"])),
        ("Virtual cash", _money(broker.cash())),
    ]
    peak, dd_points = ve, []
    for s, e in hist:
        peak = max(peak, e)
        dd_points.append((s, -(1.0 - e / peak) * 100.0))

    parts = [f"<!doctype html><html lang='en'><head><meta charset='utf-8'>"
             f"<meta name='viewport' content='width=device-width,initial-scale=1'>"
             f"<title>Coin-Flip Lab: paper dashboard</title><style>{CSS}</style></head><body>",
             "<div class='banner'>PAPER TRADING. Simulated money only. Nothing here is real profit or loss.</div><main>",
             "<h1>Coin-Flip Lab</h1>",
             f"<p class='sub'>{'Replay sandbox. ' if paths.sandbox else ''}Last session on record: {_e(session or 'none yet')}. "
             f"Page built {_e(datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC'))}.</p>",
             "<div class='grid'>" + "".join(f"<div class='card'><div class='k'>{_e(k)}</div><div class='v'>{v}</div></div>"
                                            for k, v in cards) + "</div>",
             "<h2>Virtual equity</h2>", _chart(hist, "Account value at each close (paper)", "--accent", _money),
             "<h2>Drawdown</h2>", _chart(dd_points, "Percent below the high-water mark", "--neg", lambda v: f"{v:.2f}%"),
             "<h2>Bots</h2>", _bots_table(report["bots"] if report else []),
             "<h2>Coin-flip controls</h2>",
             "<p class='sub'>Same instruments, sizing and costs, with the signal replaced by chance. The bar every real bot has to clear.</p>",
             _bots_table(report["controls"] if report else [])]

    fills = broker.fills(limit=40)
    parts.append("<h2>Recent simulated fills</h2>")
    if fills:
        rows = "".join(
            f"<tr><td>{_e(f['session'])}</td><td class='l'>{_e(f['bot_id'])}</td><td class='l'>{_e(f['side'])}</td>"
            f"<td class='l'>{_e(f['symbol'])}</td><td>{f['qty']:.4f}</td><td>{_money(f['price'])}</td>"
            f"<td>{_money(f['raw_price'])}</td><td>{_money(f['cost'])}</td><td class='l'>{'open' if f['tif'] == 'opg' else 'close'}</td>"
            f"<td>{_signed(f['realized_pnl']) if f['side'] == 'sell' else ''}</td></tr>" for f in fills)
        parts.append("<div class='scroll'><table><tr><th>Session</th><th class='l'>Bot</th><th class='l'>Side</th>"
                     "<th class='l'>Symbol</th><th>Shares</th><th>Fill</th><th>Print</th><th>Cost</th>"
                     f"<th class='l'>Auction</th><th>P&amp;L on exit</th></tr>{rows}</table></div>")
    else:
        parts.append("<div class='scroll'><div class='empty'>No fills yet.</div></div>")

    counts = daily.research_counts(paths)
    parts.append("<h2>Research pipeline</h2>")
    if counts:
        parts.append("<div class='grid'>" + "".join(
            f"<div class='card'><div class='k'>{_e(k)}</div><div class='v'>{v}</div></div>"
            for k, v in sorted(counts.items())) + "</div>")
    else:
        parts.append("<div class='scroll'><div class='empty'>The research ledger has no hypotheses yet.</div></div>")

    parts.append("<h2>System health</h2><div class='scroll'><table>" + "".join(
        f"<tr><td>{_e(k)}</td><td class='l'>{_e(v)}</td></tr>" for k, v in _health(paths, settings, state, session))
        + "</table></div>")
    alerts = state.alerts(limit=12)
    if alerts:
        parts.append("<h2>Recent alerts</h2><div class='scroll'><table>" + "".join(
            f"<tr><td>{_e(a['session'])}</td><td class='l'>{_e(a['severity'])}</td><td class='l'>{_e(a['title'])}</td></tr>"
            for a in alerts) + "</table></div>")
    parts.append("<footer>Local file, not served anywhere. Daily reports are in reports/daily/.</footer></main></body></html>")
    return "".join(parts)


def write_dashboard(paths: Paths, settings: Settings, broker: SimBroker | None = None,
                    state: StateStore | None = None) -> Path:
    own = broker is None or state is None
    broker = broker or SimBroker(paths.paper_db, settings.limits.virtual_equity)
    state = state or StateStore(paths.paper_db)
    try:
        paths.reports.mkdir(parents=True, exist_ok=True)
        paths.dashboard.write_text(render(paths, settings, broker, state), encoding="utf-8")
        return paths.dashboard
    finally:
        if own:
            broker.close()
            state.close()
