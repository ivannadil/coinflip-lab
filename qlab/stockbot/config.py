"""The stock bot's configuration, config/stockbot.yaml (docs/STOCK-BOT.md section 1). Paper only.

    stage: shadow            # decisions and would-be fills, no orders
    capital: 10000.0         # pretend dollars
    rules:
      - id: D08
        strategy: predicted_dividend_run_up
        params: {...}        # exactly the draft's params (checked against the card when `card` is given)
        capital_fraction: 1.0
        card: research/drafts/league-4/D08-predicted-dividend-run-up.md
        proven: false                         # optional; default true
        failed_conditions: ["t of at least 2"]  # shown with every message of an unproven rule
        fingerprint: 60019a4486f13fcd         # the rule's behaviour (qlab.stockbot.fingerprint): a change is refused
    control: {seed: 11}
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .. import config as lab_config

def config_file() -> Path:
    """config/stockbot.yaml under the project home as it is now (tests point the home elsewhere)."""
    return lab_config.ROOT / "config" / "stockbot.yaml"
STAGES = ("shadow", "paper")        # paper only after promote-to-paper; this build sends no orders in either


class StockBotConfigError(ValueError):
    pass


@dataclass(frozen=True)
class RuleSpec:
    id: str
    strategy: str
    params: dict
    capital_fraction: float
    card: str | None = None
    proven: bool = True
    failed_conditions: tuple = ()
    fingerprint: str | None = None

    @property
    def label(self) -> str:
        """"" for a rule that passed the final; "UNPROVEN (failed the final: ...)" otherwise."""
        if self.proven:
            return ""
        if self.failed_conditions:
            return "UNPROVEN (failed the final: " + "; ".join(self.failed_conditions) + ")"
        return "UNPROVEN"

    @property
    def title(self) -> str:
        return f"{self.id} {self.label}".strip()


@dataclass(frozen=True)
class BotConfig:
    stage: str = "shadow"
    capital: float = 10000.0
    rules: tuple = ()
    control_seed: int = 11
    path: Path | None = None
    raw: dict = field(default_factory=dict)

    def rule(self, rule_id: str) -> RuleSpec:
        for r in self.rules:
            if r.id == rule_id:
                return r
        raise KeyError(rule_id)


def _card_header(card: str) -> dict:
    path = Path(card)
    if not path.is_absolute():
        path = lab_config.ROOT / path
    if not path.exists():
        raise StockBotConfigError(f"rule card {card} does not exist")
    text = path.read_text()
    if not text.startswith("---"):
        raise StockBotConfigError(f"rule card {card} has no header")
    return yaml.safe_load(text.split("---", 2)[1]) or {}


def parse(raw: dict, path: Path | None = None, check_cards: bool = True) -> BotConfig:
    """Validate a configuration dict. Refuses anything it does not understand: a bot that runs the wrong rule is
    worse than no bot."""
    from ..stocks import rules as rule_classes
    raw = dict(raw or {})
    unknown = set(raw) - {"stage", "capital", "rules", "control"}
    if unknown:
        raise StockBotConfigError(f"unknown keys in the stock bot's configuration: {sorted(unknown)}")
    stage = str(raw.get("stage", "shadow"))
    if stage not in STAGES:
        raise StockBotConfigError(f"stage must be one of {STAGES}, not {stage!r}")
    capital = float(raw.get("capital", 10000.0))
    if not capital > 0:
        raise StockBotConfigError("capital must be above 0")
    specs = []
    seen = set()
    for item in raw.get("rules") or []:
        if not isinstance(item, dict):
            raise StockBotConfigError("each rule must be a mapping")
        extra = set(item) - {"id", "strategy", "params", "capital_fraction", "card", "proven", "failed_conditions",
                             "fingerprint"}
        if extra:
            raise StockBotConfigError(f"unknown keys in rule {item.get('id')}: {sorted(extra)}")
        rid = str(item.get("id", "")).strip()
        if not rid or rid in seen:
            raise StockBotConfigError(f"rule ids must be present and distinct ({rid!r})")
        seen.add(rid)
        strategy = str(item.get("strategy", ""))
        if strategy not in rule_classes.REGISTRY:
            raise StockBotConfigError(f"rule {rid}: unknown strategy {strategy!r}")
        params = dict(item.get("params") or {})
        fraction = float(item.get("capital_fraction", 0.0))
        if not 0 < fraction <= 1:
            raise StockBotConfigError(f"rule {rid}: capital_fraction must be in (0, 1]")
        card = item.get("card")
        if card and check_cards:
            head = _card_header(str(card))
            if str(head.get("strategy")) != strategy or dict(head.get("params") or {}) != params:
                raise StockBotConfigError(f"rule {rid}: strategy or params differ from its card {card}")
        proven = bool(item.get("proven", True))
        failed = tuple(str(x) for x in (item.get("failed_conditions") or []))
        if proven and failed:
            raise StockBotConfigError(f"rule {rid}: failed_conditions given for a proven rule")
        rule_classes.make(strategy, params)                      # refuses unknown or out-of-range params
        sha = item.get("fingerprint")
        specs.append(RuleSpec(rid, strategy, params, fraction, str(card) if card else None, proven, failed,
                              str(sha) if sha else None))
    if sum(r.capital_fraction for r in specs) > 1.0 + 1e-9:
        raise StockBotConfigError("the rules' capital fractions sum above 1")
    control = dict(raw.get("control") or {})
    if set(control) - {"seed"}:
        raise StockBotConfigError(f"unknown keys in control: {sorted(set(control) - {'seed'})}")
    return BotConfig(stage, capital, tuple(specs), int(control.get("seed", 11)), path, raw)


def load(path: Path | str | None = None, check_cards: bool = True) -> BotConfig:
    path = Path(path) if path is not None else config_file()
    if not path.exists():
        return BotConfig(path=path)
    return parse(yaml.safe_load(path.read_text()) or {}, path, check_cards=check_cards)
