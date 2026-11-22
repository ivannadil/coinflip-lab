"""Load config/system.yaml, config/risk.yaml and config/bots.yaml with safe defaults."""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from ..portfolio.risk import RiskLimits
from .paths import Paths

STAGES = ("shadow", "paper", "control", "suspended", "retired")

DEFAULT_SYSTEM: dict = {
    "execution": {
        "mode": "paper", "broker": "sim", "fractional_shares": True, "cash_buffer": 0.005,
        "alpaca_paper": {"enabled": False, "base_url": "https://paper-api.alpaca.markets"},
    },
    "costs": {"half_spread_bps": 0.5, "slippage_bps": 1.0},
    "data": {"refresh_on_tick": True, "quote_provider": "yahoo", "max_quote_age_seconds": 900},
    "schedule": {
        "pre_open_start_min": 60, "pre_open_end_min": 12, "post_open_delay_min": 5,
        "pre_close_start_min": 40, "pre_close_end_min": 15, "order_cutoff_before_close_min": 12,
        "post_close_delay_min": 10,
    },
    "notifications": {"discord_enabled": True, "trade_batch_max": 20, "daily_digest": True},
}


@dataclass
class BotSpec:
    id: str
    strategy: str
    params: dict = field(default_factory=dict)
    stage: str = "shadow"
    capital_fraction: float = 0.10
    dd_halve: float | None = None
    dd_suspend: float | None = None
    card: str | None = None
    control: dict | None = None      # for stage "control": {"mode": auto|null|shift|coin, "seed": int}

    @property
    def sends_orders(self) -> bool:
        return self.stage in ("paper", "control")


@dataclass
class Settings:
    system: dict
    limits: RiskLimits
    bots: list[BotSpec]

    def bot(self, bot_id: str) -> BotSpec | None:
        return next((b for b in self.bots if b.id == bot_id), None)


def _merge(base: dict, over: dict | None) -> dict:
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def _yaml(path: Path) -> dict:
    if not path.exists():
        return {}
    data = yaml.safe_load(path.read_text()) or {}
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a mapping")
    return data


def parse_bots(raw: list | None) -> list[BotSpec]:
    bots: list[BotSpec] = []
    seen: set[str] = set()
    for entry in raw or []:
        if not isinstance(entry, dict) or "id" not in entry or "strategy" not in entry:
            raise ValueError(f"bot entry needs at least id and strategy: {entry!r}")
        bot = BotSpec(
            id=str(entry["id"]), strategy=str(entry["strategy"]), params=dict(entry.get("params") or {}),
            stage=str(entry.get("stage", "shadow")), capital_fraction=float(entry.get("capital_fraction", 0.10)),
            dd_halve=None if entry.get("dd_halve") is None else float(entry["dd_halve"]),
            dd_suspend=None if entry.get("dd_suspend") is None else float(entry["dd_suspend"]),
            card=entry.get("card"), control=entry.get("control"),
        )
        if bot.id in seen:
            raise ValueError(f"duplicate bot id {bot.id!r}")
        if bot.id.startswith("__") or ":" in bot.id:
            raise ValueError(f"bot id {bot.id!r} may not start with '__' or contain ':'")
        if bot.stage not in STAGES:
            raise ValueError(f"bot {bot.id}: unknown stage {bot.stage!r} (use one of {STAGES})")
        if not 0 < bot.capital_fraction <= 1:
            raise ValueError(f"bot {bot.id}: capital_fraction must be in (0, 1]")
        if bot.dd_halve is not None and bot.dd_suspend is not None and bot.dd_halve > bot.dd_suspend:
            raise ValueError(f"bot {bot.id}: dd_halve must not exceed dd_suspend")
        seen.add(bot.id)
        bots.append(bot)
    return bots


def load(paths: Paths, bots: list[BotSpec] | None = None, bots_file: Path | str | None = None,
         system_overrides: dict | None = None) -> Settings:
    system = _merge(_merge(DEFAULT_SYSTEM, _yaml(paths.config_dir / "system.yaml")), system_overrides)
    limits = RiskLimits.from_dict(_yaml(paths.config_dir / "risk.yaml"))
    if bots is None:
        raw = _yaml(Path(bots_file) if bots_file else paths.config_dir / "bots.yaml").get("bots")
        bots = parse_bots(raw)
    return Settings(system=system, limits=limits, bots=list(bots))
