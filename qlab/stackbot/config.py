"""The stack bot's configuration, config/stackbot.yaml (BOT-SPEC section 5). PAPER only, SHADOW only.

    enabled: true
    card: H043
    card_path: research/hypotheses/H043-long-short-stock-stack.md
    card_sha256: <the card file's sha256>
    strategy: ls_stock_stack          # params are read from the card's YAML header, never from this file
    start: 2026-12-15                 # the earliest session the first run may be for
    capital: 10000.0                  # each book
    control_seed: [43, 3]
    fingerprint: <16 hex, printed by `qlab stackbot seal`>

The file absent, or `enabled: false`: the bot is stopped (load() returns None, or a config with enabled False). A start
before 2026-11-30 is refused (StackConfigError; rule R5), except for a positions-only run on stored research data,
which never books a session (parse(..., check_start=False)). problems(cfg) lists what is not sound: a problem means no
decision, an ERROR on the line and bookkeeping that carries on (R4). The bot never writes the file.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd
import yaml

from .. import config as lab_config

CARD_ID = "H043"
STRATEGY = "ls_stock_stack"
CONTROL_SEED = (43, 3)
CAPITAL = 10000.0
EARLIEST_START = pd.Timestamp("2026-11-30")      # rule R5: nothing is booked on or before 2026-11-27
CARD_PATH = "research/hypotheses/H043-long-short-stock-stack.md"
KEYS = ("enabled", "card", "card_path", "card_sha256", "strategy", "start", "capital", "control_seed", "fingerprint")


class StackConfigError(ValueError):
    """config/stackbot.yaml is not a configuration the bot can run (unknown keys, a start before 2026-11-30, ...)."""


def config_file() -> Path:
    """config/stackbot.yaml under the project home as it is now (read at call time: tests point the home elsewhere)."""
    return lab_config.ROOT / "config" / "stackbot.yaml"


@dataclass(frozen=True)
class StackConfig:
    enabled: bool = True
    card: str = CARD_ID
    card_path: str = CARD_PATH
    card_sha256: str | None = None
    strategy: str = STRATEGY
    start: pd.Timestamp = pd.Timestamp("2026-12-15")
    capital: float = CAPITAL
    control_seed: tuple = CONTROL_SEED
    fingerprint: str | None = None
    path: Path | None = None
    raw: dict = field(default_factory=dict)

    def card_file(self) -> Path:
        p = Path(self.card_path)
        return p if p.is_absolute() else lab_config.ROOT / p

    def card_meta(self) -> dict:
        from ..research import cards
        return dict(cards.parse(self.card_file()).meta)

    def params(self) -> dict:
        """The card's params, read from its YAML header (never from this file)."""
        return dict(self.card_meta()["params"])


def card_sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def parse(raw: dict, path: Path | None = None, check_start: bool = True) -> StackConfig:
    raw = dict(raw or {})
    unknown = set(raw) - set(KEYS)
    if unknown:
        raise StackConfigError(f"unknown keys in config/stackbot.yaml: {sorted(unknown)}")
    if "start" not in raw or raw["start"] in (None, ""):
        raise StackConfigError("config/stackbot.yaml has no start")
    try:
        start = pd.Timestamp(str(raw["start"])).normalize()
    except (TypeError, ValueError):
        raise StackConfigError(f"start is not a date: {raw['start']!r}") from None
    if check_start and start < EARLIEST_START:
        raise StackConfigError(f"refused: start {start.date()} is before {EARLIEST_START.date()} (rule R5: nothing is "
                               "booked on or before 2026-11-27, the last day of the card's lockbox window)")
    seed = raw.get("control_seed", list(CONTROL_SEED))
    if not isinstance(seed, (list, tuple)) or not all(isinstance(x, int) and not isinstance(x, bool) for x in seed):
        raise StackConfigError(f"control_seed must be a list of whole numbers, not {seed!r}")
    try:
        capital = float(raw.get("capital", CAPITAL))
    except (TypeError, ValueError):
        raise StackConfigError(f"capital is not a number: {raw.get('capital')!r}") from None
    enabled = raw.get("enabled", True)
    if not isinstance(enabled, bool):
        raise StackConfigError(f"enabled must be true or false, not {enabled!r}")
    fp = raw.get("fingerprint")
    sha = raw.get("card_sha256")
    return StackConfig(enabled=enabled, card=str(raw.get("card", CARD_ID)), card_path=str(raw.get("card_path", CARD_PATH)),
                       card_sha256=str(sha) if sha else None, strategy=str(raw.get("strategy", STRATEGY)), start=start,
                       capital=capital, control_seed=tuple(int(x) for x in seed),
                       fingerprint=str(fp) if fp else None, path=path, raw=raw)


def load(path: Path | str | None = None, check_start: bool = True) -> StackConfig | None:
    """The configuration, or None when the file is not in place (the bot is stopped)."""
    path = Path(path) if path is not None else config_file()
    if not path.exists():
        return None
    try:
        raw = yaml.safe_load(path.read_text()) or {}
    except yaml.YAMLError as exc:
        raise StackConfigError(f"{path.name} is not valid YAML: {' '.join(str(exc).split())}") from None
    except OSError as exc:
        raise StackConfigError(f"{path.name} could not be read: {type(exc).__name__}") from None
    if not isinstance(raw, dict):
        raise StackConfigError(f"{path.name} is not a mapping")
    return parse(raw, path, check_start=check_start)


def check_start(cfg: StackConfig) -> None:
    """Refuse a configuration whose start is before 2026-11-30 (rule R5)."""
    if pd.Timestamp(cfg.start) < EARLIEST_START:
        raise StackConfigError(f"refused: start {pd.Timestamp(cfg.start).date()} is before {EARLIEST_START.date()} "
                               "(rule R5)")


def problems(cfg: StackConfig, fingerprint_now: str | None = None) -> list[str]:
    """[] when the configuration is sound; otherwise one reason (Appendix B) for each check that fails: the card file's
    sha256, the card's strategy, the control seed, the capital, and the behaviour fingerprint of the code (computed
    here unless given)."""
    from .messages import REASONS
    out: list[str] = []
    meta = None
    try:
        if cfg.card_sha256 is None or card_sha256(cfg.card_file()) != cfg.card_sha256:
            out.append(REASONS["NO_DECISION_CARD"])
        meta = cfg.card_meta()
    except Exception:  # noqa: BLE001 - an unreadable card is a card that differs from the sealed one
        if REASONS["NO_DECISION_CARD"] not in out:
            out.append(REASONS["NO_DECISION_CARD"])
    params_ok = (cfg.strategy == STRATEGY and cfg.card == CARD_ID and tuple(cfg.control_seed) == CONTROL_SEED
                 and meta is not None and meta.get("strategy") == STRATEGY and meta.get("id") == CARD_ID)
    if not params_ok:
        out.append(REASONS["NO_DECISION_PARAMS"])
    if float(cfg.capital) != CAPITAL:
        out.append(REASONS["NO_DECISION_CAPITAL"])
    if meta is not None:
        try:
            if fingerprint_now is None:
                from .fingerprint import behaviour_sha
                fingerprint_now = behaviour_sha(dict(meta["params"]))
        except Exception:  # noqa: BLE001 - code that cannot even run on the made-up data has changed
            fingerprint_now = "error"
        if cfg.fingerprint is None or fingerprint_now != cfg.fingerprint:
            out.append(REASONS["NO_DECISION_CODE"])
    elif REASONS["NO_DECISION_CODE"] not in out:
        out.append(REASONS["NO_DECISION_CODE"])
    return out
