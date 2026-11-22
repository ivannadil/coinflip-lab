"""Optional mirror to an Alpaca PAPER account. Off by default.

The local simulator stays the book of record. When this adapter is enabled, the net
position the paper-stage bots should hold after each auction is mirrored to Alpaca's
paper endpoint as whole-share auction orders, so their fills can be compared with
the simulator's.

Hard rules, checked every time and not configurable:
  * the base URL must be exactly https://paper-api.alpaca.markets
  * the key id must start with "PK" (Alpaca's paper prefix; live keys start "AK")
  * every request URL is re-checked against the paper host before it is sent
There is no live-trading code path in this project. Key values are never logged,
printed, or put in an exception message.

Alpaca's paper fills are optimistic (no queue, no impact, no dividends), and its
auction orders must be whole shares: read them as a sanity check, not as truth.
This adapter has not been run against the real service yet: it needs keys the
owner creates. Until then only its guards and payloads are tested, offline.
"""
from __future__ import annotations

import math
import os
from dataclasses import dataclass

PAPER_URL = "https://paper-api.alpaca.markets"
KEY_ENV = "ALPACA_PAPER_KEY_ID"
SECRET_ENV = "ALPACA_PAPER_SECRET_KEY"


class AlpacaPaperError(RuntimeError):
    pass


@dataclass
class MirrorOrder:
    symbol: str
    side: str            # "buy" | "sell"
    qty: int             # whole shares sent
    gap: float           # fractional shares the simulator holds that could not be mirrored
    tif: str             # "opg" | "cls"
    client_order_id: str
    broker_id: str = ""
    status: str = "not_sent"
    note: str = ""


def _read_env_file(path) -> dict[str, str]:
    out: dict[str, str] = {}
    try:
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip().strip('"').strip("'")
    except OSError:
        pass
    return out


class AlpacaPaper:
    def __init__(self, key_id: str, secret: str, base_url: str = PAPER_URL, transport=None, timeout: float = 15.0):
        if base_url.rstrip("/") != PAPER_URL:
            raise AlpacaPaperError("refusing to start: the base URL is not Alpaca's paper endpoint")
        if not key_id or not secret:
            raise AlpacaPaperError("refusing to start: paper API keys are missing")
        if not key_id.startswith("PK"):
            raise AlpacaPaperError("refusing to start: the key id is not a paper key (paper keys start with PK)")
        self._key_id, self._secret = key_id, secret
        self.base_url = PAPER_URL
        self._transport = transport
        self.timeout = timeout

    def __repr__(self) -> str:   # never show credentials
        return "AlpacaPaper(paper endpoint, key=PK***)"

    @classmethod
    def from_config(cls, system_cfg: dict, env: dict | None = None, env_file=None, transport=None) -> "AlpacaPaper | None":
        """None when the mirror is off or keys are absent. Raises on a non-paper URL or key."""
        cfg = (system_cfg.get("execution") or {}).get("alpaca_paper") or {}
        if not cfg.get("enabled", False):
            return None
        env = dict(os.environ if env is None else env)
        if env_file is not None:
            for k, v in _read_env_file(env_file).items():
                env.setdefault(k, v)
        key_id, secret = env.get(KEY_ENV, ""), env.get(SECRET_ENV, "")
        if not key_id or not secret:
            return None
        return cls(key_id, secret, base_url=cfg.get("base_url", PAPER_URL), transport=transport)

    # ------------------------------------------------------------------ transport
    def _request(self, method: str, path: str, json_body: dict | None = None, params: dict | None = None):
        url = self.base_url + path
        if not url.startswith(PAPER_URL + "/"):
            raise AlpacaPaperError("refusing request: not the paper endpoint")
        headers = {"APCA-API-KEY-ID": self._key_id, "APCA-API-SECRET-KEY": self._secret}
        try:
            if self._transport is not None:
                resp = self._transport(method, url, headers=headers, json=json_body, params=params, timeout=self.timeout)
            else:
                import requests

                resp = requests.request(method, url, headers=headers, json=json_body, params=params, timeout=self.timeout)
        except Exception as exc:  # noqa: BLE001 - network failure must not leak headers
            raise AlpacaPaperError(f"paper broker unreachable: {type(exc).__name__}") from None
        status = getattr(resp, "status_code", 0)
        if status >= 400:
            raise AlpacaPaperError(f"paper broker returned HTTP {status} for {method} {path}")
        if status == 204:
            return None
        try:
            return resp.json()
        except Exception:  # noqa: BLE001
            return None

    # ------------------------------------------------------------------ broker-level reads
    def account(self) -> dict:
        return self._request("GET", "/v2/account") or {}

    def cash(self, bot_id: str | None = None) -> float:
        return float(self.account().get("cash", 0.0))

    def equity(self, prices=None, bot_id: str | None = None) -> float:
        return float(self.account().get("equity", 0.0))

    def positions(self, bot_id: str | None = None) -> dict[str, float]:
        """Net whole-account positions: {symbol: shares}. The broker knows nothing about bots."""
        rows = self._request("GET", "/v2/positions") or []
        return {r["symbol"]: float(r["qty"]) for r in rows}

    def open_orders(self, session=None, tif=None) -> list[dict]:
        return self._request("GET", "/v2/orders", params={"status": "open", "limit": 500}) or []

    def order_by_client_id(self, client_order_id: str) -> dict | None:
        try:
            return self._request("GET", "/v2/orders:by_client_order_id", params={"client_order_id": client_order_id})
        except AlpacaPaperError:
            return None

    def cancel(self, broker_order_id: str):
        return self._request("DELETE", f"/v2/orders/{broker_order_id}")

    # ------------------------------------------------------------------ writes
    def submit(self, order: MirrorOrder) -> MirrorOrder:
        """Send one whole-share auction market order to the paper endpoint."""
        if order.qty < 1:
            order.status, order.note = "skipped", "less than one whole share"
            return order
        if order.tif not in ("opg", "cls") or order.side not in ("buy", "sell"):
            raise AlpacaPaperError("only whole-share opg/cls buy or sell orders are mirrored")
        body = {"symbol": order.symbol, "qty": str(int(order.qty)), "side": order.side, "type": "market",
                "time_in_force": order.tif, "client_order_id": order.client_order_id}
        resp = self._request("POST", "/v2/orders", json_body=body) or {}
        order.broker_id, order.status = str(resp.get("id", "")), str(resp.get("status", "sent"))
        return order

    def mirror_targets(self, desired: dict[str, float], session: str, phase: str, tif: str) -> list[MirrorOrder]:
        """Bring the paper account's net positions to floor(desired shares) per symbol.

        desired: shares the simulator's paper-stage bots should hold after this auction.
        Working from targets (not from individual orders) keeps the two books from
        drifting apart: any earlier mismatch is corrected by the next order.
        """
        held = self.positions()
        out: list[MirrorOrder] = []
        for sym in sorted(set(desired) | set(held)):
            want_exact = max(float(desired.get(sym, 0.0)), 0.0)
            want = math.floor(want_exact + 1e-9)
            delta = want - int(round(held.get(sym, 0.0)))
            if delta == 0:
                continue
            side = "buy" if delta > 0 else "sell"
            coid = f"net:{session}:{phase}:{sym}"
            mo = MirrorOrder(sym, side, abs(int(delta)), want_exact - want, tif, coid)
            out.append(self.submit(mo))
        return out
