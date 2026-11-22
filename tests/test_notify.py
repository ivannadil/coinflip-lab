"""Notifier: Discord limits, rate-limit handling, file fallback, and the two rules
that must never break: every message says PAPER, and the webhook URL is never written."""
import json

from .live_fixtures import lab  # noqa: F401  (pytest fixture)
from qlab.notify import discord
from qlab.notify.discord import Notifier, build_payload, clamp_payload

URL = "https://discord.com/api/webhooks/123456/SECRET-TOKEN-VALUE"


class Resp:
    def __init__(self, status, headers=None, body=None):
        self.status_code, self.headers, self._body = status, headers or {}, body or {}

    def json(self):
        return self._body


class FakePost:
    def __init__(self, responses):
        self.responses, self.calls = list(responses), []

    def __call__(self, url, json=None, params=None, timeout=None):
        self.calls.append({"url": url, "json": json, "params": params})
        return self.responses.pop(0)


def lines(paths):
    return [json.loads(x) for x in paths.notifications.read_text().splitlines()]


def test_no_webhook_writes_the_payload_to_the_local_log(lab):  # noqa: F811
    n = Notifier(lab.paths, env={})
    res = n.send("INFO", "System started", "all checks passed")
    assert res["delivered"] is False and res["attempts"] == 0 and not n.webhook_configured()
    (line,) = lines(lab.paths)
    assert line["channel"] == "file" and line["severity"] == "INFO" and line["payload"] == res["payload"]


def test_every_message_says_paper(lab):  # noqa: F811
    n = Notifier(lab.paths, env={})
    n.send("CRITICAL", "Data outage")
    n.trades("2026-11-23", "POST_OPEN", [{"side": "buy", "symbol": "SPY", "bot_id": "b1", "qty": 2.5, "price": 690.1,
                                          "raw_price": 690.0, "cost": 0.26, "tif": "opg", "realized_pnl": 0.0}])
    n.digest({"session": "2026-11-23", "portfolio": {"start_equity": 10000, "end_equity": 10012, "pnl_day": 12,
                                                     "ret_day": 0.0012, "pnl_total": 12, "ret_total": 0.0012,
                                                     "drawdown": 0.0, "exposure": 0.2},
              "bots": [], "controls": [], "trades": [], "rejected_orders": [], "risk": {}, "parity": {}, "system": {}})
    out = lines(lab.paths)
    assert len(out) == 3
    for line in out:
        p = line["payload"]
        assert p["content"].startswith("[PAPER]")
        assert "PAPER" in p["embeds"][0]["footer"]["text"]


def test_delivers_to_discord_and_never_writes_the_url(lab):  # noqa: F811
    post = FakePost([Resp(204)])
    n = Notifier(lab.paths, env={discord.ENV_NAME: URL}, post=post)
    res = n.send("WARNING", "Strategy suspended", "dd limit")
    assert res["delivered"] and res["status"] == 204 and post.calls[0]["url"] == URL
    assert post.calls[0]["params"] == {"wait": "true"}
    text = lab.paths.notifications.read_text()
    assert "SECRET-TOKEN-VALUE" not in text and "webhooks" not in text
    assert lines(lab.paths)[0]["channel"] == "discord"
    assert "SECRET-TOKEN-VALUE" not in json.dumps(res)


def test_rate_limit_waits_for_retry_after_then_sends(lab):  # noqa: F811
    slept = []
    post = FakePost([Resp(429, {"Retry-After": "2.5"}), Resp(429, {}, {"retry_after": 0.4}), Resp(200)])
    n = Notifier(lab.paths, env={discord.ENV_NAME: URL}, post=post, sleep=slept.append)
    res = n.send("INFO", "hello")
    assert res["delivered"] and res["attempts"] == 3 and slept == [2.5, 0.4]


def test_gives_up_after_retries_and_falls_back_to_the_file(lab):  # noqa: F811
    slept = []
    post = FakePost([Resp(429, {"Retry-After": "999"})] * 3)
    n = Notifier(lab.paths, env={discord.ENV_NAME: URL}, post=post, sleep=slept.append)
    res = n.send("ERROR", "x")
    assert not res["delivered"] and res["status"] == 429 and slept == [30.0, 30.0, 30.0]   # waits are capped
    assert lines(lab.paths)[0]["channel"] == "file"
    hard = Notifier(lab.paths, env={discord.ENV_NAME: URL}, post=FakePost([Resp(404)]))
    assert hard.send("ERROR", "y")["attempts"] == 1                                         # no retry on a dead webhook


def test_network_errors_do_not_escape_or_leak(lab):  # noqa: F811
    def boom(url, **kw):
        raise ConnectionError(f"could not reach {url}")

    n = Notifier(lab.paths, env={discord.ENV_NAME: URL}, post=boom)
    res = n.send("ERROR", "network down")
    assert res["delivered"] is False
    assert "SECRET-TOKEN-VALUE" not in lab.paths.notifications.read_text()


def test_only_real_discord_webhook_urls_are_used(lab):  # noqa: F811
    for bad in ("http://discord.com/api/webhooks/1/x", "https://evil.example/api/webhooks/1/x", "not a url"):
        post = FakePost([Resp(204)])
        n = Notifier(lab.paths, env={discord.ENV_NAME: bad}, post=post)
        assert not n.webhook_configured() and n.send("INFO", "t")["delivered"] is False and post.calls == []


def test_reads_the_webhook_from_dot_env_and_respects_the_off_switch(lab):  # noqa: F811
    lab.paths.env_file.write_text(f"# secrets\n{discord.ENV_NAME}={URL}\n")
    post = FakePost([Resp(204)])
    assert Notifier(lab.paths, env={}, post=post).send("INFO", "t")["delivered"]
    off = FakePost([Resp(204)])
    assert not Notifier(lab.paths, enabled=False, env={}, post=off).send("INFO", "t")["delivered"] and off.calls == []


def test_a_replay_sandbox_never_sends(lab):  # noqa: F811
    from qlab.live.paths import Paths

    sandbox = Paths.sandboxed("replay").ensure()
    post = FakePost([Resp(204)])
    n = Notifier(sandbox, env={discord.ENV_NAME: URL}, post=post)
    assert not n.webhook_configured()
    assert n.send("INFO", "replayed fill")["delivered"] is False and post.calls == []
    assert sandbox.notifications.exists()


def test_payloads_are_forced_inside_discord_limits():
    fields = [{"name": "n" * 400, "value": "v" * 3000} for _ in range(40)]
    p = build_payload("INFO", "T" * 600, "D" * 9000, fields)
    assert len(p["content"]) <= 2000 and len(p["embeds"]) == 1
    e = p["embeds"][0]
    assert len(e["title"]) <= 256 and len(e["description"]) <= 4096 and len(e.get("fields", [])) <= 25
    assert all(len(f["name"]) <= 256 and len(f["value"]) <= 1024 for f in e.get("fields", []))
    assert discord._embed_chars(e) <= 6000
    many = clamp_payload({"content": "c" * 5000, "embeds": [{"title": "t", "description": "d" * 1500} for _ in range(14)]})
    assert len(many["content"]) == 2000 and len(many["embeds"]) <= 10
    assert sum(discord._embed_chars(x) for x in many["embeds"]) <= 6000


def test_trade_messages_are_batched_into_one(lab):  # noqa: F811
    n = Notifier(lab.paths, env={}, trade_batch_max=5)
    fills = [{"side": "sell", "symbol": f"S{i}", "bot_id": "b1", "qty": 1.0, "price": 10.0, "raw_price": 10.0,
              "cost": 0.01, "tif": "cls", "realized_pnl": -1.5, "reason": "exit"} for i in range(12)]
    res = n.trades("2026-11-23", "POST_CLOSE", fills)
    assert n.trades("2026-11-23", "POST_CLOSE", []) is None
    f = res["payload"]["embeds"][0]["fields"]
    assert len(f) == 6 and "+7 more" in f[-1]["value"]
    assert "market-on-close" in f[0]["value"] and "simulated P&L" in f[0]["value"]
    assert len(lines(lab.paths)) == 1                                  # twelve fills, one message
