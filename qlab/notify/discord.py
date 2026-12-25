"""Discord notifications through a webhook, with a local file as the fallback.

The webhook URL is a secret. It is read from the environment or from .env, used,
and never written anywhere: not to logs, not to the notification log, not into an
exception. Every message is labelled PAPER so a simulated profit can never be
mistaken for a real one.

With no webhook configured (or inside a replay sandbox) the same payload is
appended to logs/notifications.jsonl and nothing leaves the machine.

A message Discord did not take (no answer, too many messages, or its own error) is
kept in logs/unsent.jsonl, and the tick offers it again on every run (`resend`).
"""
from __future__ import annotations

import fcntl
import json
import os
import time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

SEVERITIES = ("INFO", "WARNING", "ERROR", "CRITICAL")
COLORS = {"INFO": 0x4C8BF5, "WARNING": 0xE8A317, "ERROR": 0xD64545, "CRITICAL": 0x7A0C0C}
ENV_NAME = "DISCORD_WEBHOOK_URL"
ALLOWED_PREFIXES = ("https://discord.com/api/webhooks/", "https://discordapp.com/api/webhooks/",
                    "https://canary.discord.com/api/webhooks/", "https://ptb.discord.com/api/webhooks/")
FOOTER = "PAPER TRADING: simulated money only. Not real profit or loss."

# Discord's documented limits
MAX_CONTENT, MAX_EMBEDS, MAX_TITLE, MAX_DESC = 2000, 10, 256, 4096
MAX_FIELDS, MAX_FIELD_NAME, MAX_FIELD_VALUE, MAX_FOOTER, MAX_TOTAL = 25, 256, 1024, 2048, 6000
UNSENT_HOURS = 48           # a message Discord did not take is offered again for this long
REFUSED = (400, 413)        # Discord will never take this very message (any other refusal is about the webhook: all wait)


def _cut(text, limit: int) -> str:
    text = "" if text is None else str(text)
    return text if len(text) <= limit else text[: max(limit - 1, 0)] + "…"


def _embed_chars(e: dict) -> int:
    n = len(e.get("title", "")) + len(e.get("description", "")) + len((e.get("footer") or {}).get("text", ""))
    n += len((e.get("author") or {}).get("name", ""))
    return n + sum(len(f.get("name", "")) + len(f.get("value", "")) for f in e.get("fields", []))


def clamp_payload(payload: dict) -> dict:
    """Force a payload inside Discord's limits by cutting text, never by failing."""
    out = {"content": _cut(payload.get("content", ""), MAX_CONTENT)}
    embeds = []
    for e in (payload.get("embeds") or [])[:MAX_EMBEDS]:
        ne = {k: v for k, v in e.items() if k not in ("title", "description", "fields", "footer")}
        if e.get("title"):
            ne["title"] = _cut(e["title"], MAX_TITLE)
        if e.get("description"):
            ne["description"] = _cut(e["description"], MAX_DESC)
        fields = []
        for f in (e.get("fields") or [])[:MAX_FIELDS]:
            fields.append({"name": _cut(f.get("name") or "-", MAX_FIELD_NAME),
                           "value": _cut(f.get("value") or "-", MAX_FIELD_VALUE), "inline": bool(f.get("inline", False))})
        if fields:
            ne["fields"] = fields
        if e.get("footer"):
            ne["footer"] = {"text": _cut(e["footer"].get("text", ""), MAX_FOOTER)}
        embeds.append(ne)
    # the 6000-character budget covers all embeds together: trim from the back
    budget = MAX_TOTAL
    kept = []
    for e in embeds:
        while _embed_chars(e) > budget and e.get("fields"):
            e["fields"].pop()
        if _embed_chars(e) > budget and e.get("description"):
            over = _embed_chars(e) - budget
            e["description"] = _cut(e["description"], max(len(e["description"]) - over, 1))
        if _embed_chars(e) > budget:
            break
        budget -= _embed_chars(e)
        kept.append(e)
    if kept:
        out["embeds"] = kept
    return out


def build_payload(severity: str, title: str, body: str = "", fields: list[dict] | None = None) -> dict:
    if severity not in SEVERITIES:
        raise ValueError(f"severity must be one of {SEVERITIES}")
    embed = {"title": title, "color": COLORS[severity], "footer": {"text": FOOTER},
             "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    if body:
        embed["description"] = body
    if fields:
        embed["fields"] = fields
    return clamp_payload({"content": f"[PAPER] {severity}: {title}", "embeds": [embed]})


def _packed(name: str, lines: list[str]) -> list[dict]:
    """Fields that hold every line whole: as many as it takes, each inside Discord's limit. (One field for all of them
    cut the fourth bot's line off every day of December 2026.)"""
    parts: list[list[str]] = [[]]
    for line in (_cut(x, MAX_FIELD_VALUE) for x in lines):
        if parts[-1] and len("\n".join([*parts[-1], line])) > MAX_FIELD_VALUE:
            parts.append([])
        parts[-1].append(line)
    return [{"name": f"{name} (continued)" if i else name, "value": "\n".join(x)} for i, x in enumerate(parts) if x]


def _read_env_file(path) -> dict[str, str]:
    out: dict[str, str] = {}
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip().strip('"').strip("'")
    except OSError:
        pass
    return out


class Notifier:
    def __init__(self, paths, enabled: bool = True, post=None, sleep=None, env: dict | None = None,
                 max_retries: int = 3, max_wait: float = 30.0, trade_batch_max: int = 20):
        self.paths = paths
        self.enabled = enabled
        self._post = post
        self._sleep = sleep or time.sleep
        self._env = env
        self.max_retries = max_retries
        self.max_wait = max_wait
        self.trade_batch_max = min(int(trade_batch_max), MAX_FIELDS - 1)

    # ------------------------------------------------------------------ secret handling
    def _webhook(self) -> str | None:
        """The URL, or None. Never store the return value on the object or in a log."""
        if not self.enabled or getattr(self.paths, "sandbox", False):
            return None
        env = os.environ if self._env is None else self._env
        url = env.get(ENV_NAME) or _read_env_file(self.paths.env_file).get(ENV_NAME)
        if url and url.startswith(ALLOWED_PREFIXES):
            return url
        return None

    def webhook_configured(self) -> bool:
        return self._webhook() is not None

    # ------------------------------------------------------------------ delivery
    def _deliver(self, payload: dict) -> tuple[bool, int | None, int]:
        url = self._webhook()
        if url is None:
            return False, None, 0
        post = self._post
        if post is None:
            import requests

            post = requests.post
        status, attempts = None, 0
        while attempts < self.max_retries:
            attempts += 1
            try:
                resp = post(url, json=payload, params={"wait": "true"}, timeout=10)
            except Exception:  # noqa: BLE001 - never let the URL escape through a traceback
                status = None
                break
            status = getattr(resp, "status_code", None)
            if status is not None and 200 <= status < 300:
                return True, status, attempts
            if status == 429:
                wait = _retry_after(resp)
                self._sleep(min(max(wait, 0.0), self.max_wait))
                continue
            break
        return False, status, attempts

    def _log(self, severity: str, title: str, payload: dict, delivered: bool, status: int | None) -> None:
        self.paths.logs.mkdir(parents=True, exist_ok=True)
        line = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), "severity": severity, "title": title,
                "delivered": delivered, "channel": "discord" if delivered else "file", "http_status": status,
                "payload": payload}
        with open(self.paths.notifications, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(line, sort_keys=True) + "\n")

    def send(self, severity: str, title: str, body: str = "", fields: list[dict] | None = None) -> dict:
        payload = build_payload(severity, title, body, fields)
        delivered, status, attempts = self._deliver(payload)
        self._log(severity, title, payload, delivered, status)
        kept = attempts > 0 and not delivered and (status is None or status == 429 or status >= 500)
        if kept:
            self._keep(severity, title, payload)        # it may well go through in two minutes: `resend`
        return {"delivered": delivered, "status": status, "attempts": attempts, "kept": kept, "payload": payload}

    # ------------------------------------------------------------------ messages Discord did not take
    @property
    def unsent_file(self):
        return self.paths.logs / "unsent.jsonl"

    def _keep(self, severity: str, title: str, payload: dict) -> None:
        row = {"first_tried": datetime.now(timezone.utc).isoformat(timespec="seconds"), "severity": severity,
               "title": title, "payload": payload}
        with open(self.unsent_file, "a", encoding="utf-8") as fh:
            fcntl.flock(fh, fcntl.LOCK_EX)              # each bot's process writes here, and the tick rewrites it
            fh.write(json.dumps(row, sort_keys=True) + "\n")

    def resend(self, now: datetime | None = None) -> dict:
        """Offer Discord again what it did not take, oldest first, each marked with when it was first tried. The tick
        calls this on every run. It stops at the first message that fails again and keeps the rest; a message Discord
        refuses for itself (REFUSED) or older than UNSENT_HOURS is given up (notifications.jsonl has them all). The file
        is rewritten after each message, so a run that dies repeats at most one. Returns {"sent", "left", "given_up"}."""
        out = {"sent": 0, "left": 0, "given_up": 0}
        path = self.unsent_file
        if not path.exists() or not path.stat().st_size or not self.webhook_configured():
            return out
        now = now or datetime.now(timezone.utc)
        with open(path, "r+", encoding="utf-8") as fh:
            fcntl.flock(fh, fcntl.LOCK_EX)
            lines = [x for x in fh.read().splitlines() if x.strip()]
            while lines:
                try:
                    row = json.loads(lines[0])
                    first = datetime.fromisoformat(row["first_tried"])
                    old = now - first > timedelta(hours=UNSENT_HOURS)
                    severity, title, payload = row["severity"], row["title"], dict(row["payload"])
                except (KeyError, TypeError, ValueError):   # cut off while it was written, or not ours: it must not hold
                    old = True                              # up the rest
                if old:
                    out["given_up"] += 1
                else:
                    at = first.astimezone(ZoneInfo("America/New_York"))
                    late = clamp_payload({**payload, "content": f"{payload.get('content', '')} (sent late: first tried "
                                          f"{at:%Y-%m-%d %H:%M} New York time)"})
                    delivered, status, _ = self._deliver(late)
                    if delivered:
                        self._log(severity, title, late, True, status)
                        out["sent"] += 1
                    elif status in REFUSED:
                        out["given_up"] += 1
                    else:
                        break
                lines.pop(0)
                fh.seek(0)
                fh.truncate()
                fh.write("".join(f"{x}\n" for x in lines))
                fh.flush()
        out["left"] = len(lines)
        return out

    # ------------------------------------------------------------------ message shapes
    def trades(self, session: str, phase: str, fills: list[dict]) -> dict | None:
        """One message for all fills of an auction (never one message per fill)."""
        if not fills:
            return None
        fields = []
        for f in fills[: self.trade_batch_max]:
            name = f"{str(f.get('side', '')).upper()} {f.get('symbol', '')}  ({f.get('bot_id', '')})"
            value = (f"{f.get('qty', 0):.4f} sh at ${f.get('price', 0):,.2f} (print ${f.get('raw_price', 0):,.2f}), "
                     f"cost ${f.get('cost', 0):.2f}, {_order_type(f.get('tif'))}")
            if f.get("strategy"):
                value += f"\nstrategy: {f['strategy']}"
            if f.get("reason"):
                value += f"\nwhy: {f['reason']}"
            if f.get("side") == "sell" and f.get("realized_pnl") is not None:
                value += f"\nsimulated P&L on this exit: ${f['realized_pnl']:+,.2f}"
            fields.append({"name": name, "value": value})
        if len(fills) > self.trade_batch_max:
            fields.append({"name": "More", "value": f"+{len(fills) - self.trade_batch_max} more fills in the daily report"})
        label = "opening auction" if phase == "POST_OPEN" else "closing auction"
        return self.send("INFO", f"{len(fills)} simulated fill(s), {label}, {session}", fields=fields)

    def digest(self, report: dict) -> dict:
        p = report.get("portfolio", {})
        lines = [
            f"Virtual equity: ${p.get('start_equity', 0):,.2f} -> ${p.get('end_equity', 0):,.2f}",
            f"Day: ${p.get('pnl_day', 0):+,.2f} ({p.get('ret_day', 0):+.2%})   Since start: ${p.get('pnl_total', 0):+,.2f} "
            f"({p.get('ret_total', 0):+.2%})",
            f"Drawdown from peak: {p.get('drawdown', 0):.2%}   Exposure at close: {p.get('exposure', 0):.0%}",
        ]
        fields = []
        for group, label in (("bots", "Bots"), ("controls", "Coin-flip controls")):
            fields += _packed(label, [
                f"{b['id']} [{b['stage']}] day ${b.get('pnl_day', 0):+,.2f}, total ${b.get('pnl_total', 0):+,.2f}, "
                f"dd {b.get('drawdown', 0):.1%}, fills {b.get('fills_today', 0)}" for b in report.get(group) or []])
        fwd = report.get("forward") or []
        if fwd:
            from ..reports.daily import forward_line
            fields += _packed("Each bot as if it had traded since promotion (engine, net of costs, over cash)",
                              [forward_line(x) for x in fwd])
        decided = [f"{b['id']} [{b['stage']}]: {b['decided_night']}"
                   for group in ("bots", "controls") for b in (report.get(group) or []) if b.get("decided_night")]
        fields += _packed("Held overnight by each bot's rules (shadow = logged only)", decided)
        trades = report.get("trades") or []
        fields.append({"name": "Trades today", "value": f"{len(trades)} fill(s); {len(report.get('rejected_orders') or [])} order(s) rejected"})
        risk = report.get("risk", {})
        if risk.get("events"):
            fields.append({"name": "Risk events", "value": "\n".join(str(e) for e in risk["events"][:8])})
        par = report.get("parity", {})
        fields.append({"name": "Decision check", "value": f"{par.get('checked', 0)} decisions re-computed on final data, "
                                                           f"{len(par.get('mismatches') or [])} mismatch(es)"})
        phases = report.get("system", {}).get("phases", {})
        if phases:
            fields.append({"name": "System", "value": ", ".join(f"{k}: {v}" for k, v in phases.items())})
        missed = any(v in ("FAILED", "SKIPPED") for v in phases.values())
        severity = "WARNING" if (par.get("mismatches") or risk.get("events") or missed) else "INFO"
        return self.send(severity, f"Daily paper report, {report.get('session', '')}", "\n".join(lines), fields)


def _order_type(tif) -> str:
    return {"opg": "market-on-open", "cls": "market-on-close"}.get(str(tif), str(tif))


def _retry_after(resp) -> float:
    try:
        headers = getattr(resp, "headers", {}) or {}
        if headers.get("Retry-After") is not None:
            return float(headers["Retry-After"])
        return float((resp.json() or {}).get("retry_after", 1.0))
    except Exception:  # noqa: BLE001
        return 1.0
