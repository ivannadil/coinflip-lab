"""The options bot's configuration, config/optionsbot.yaml (research/drafts/options-1/SPEC.md section 12). Paper only.

    stage: shadow                 # decisions and would-be fills, no orders (the only stage this build knows)
    first_session: 2026-12-07     # nothing before it is ever due
    feed: indicative              # Alpaca's free options feed (the only one the owner's yes covers)
    cards:
      - id: O01
        card: research/drafts/options-1/O01-weekly-cash-secured-put.md
        params: {...}             # must equal the card's YAML params exactly (checked at every load)
        checkpoint_t: 2.84        # must equal the card's
        proven: false             # the label UNPROVEN changes only by the owner's decision
        kill: {A: ..., C: ..., K: ..., X: ...}   # the numbers of the card's "Kill rules" table
        fingerprint: ...          # what decide does on a fixed made-up set (qlab.optionsbot.fingerprint)

The books, in this order: each card's baseline (its id), then its four neighbours `<id>.n1` to `<id>.n4` in the card's
`neighbors` order, each with the card's params updated with the neighbour's. A configuration whose params differ from
its card is not an error: the card's own params are used, its books sell nothing new, and one alert goes out. A file
the bot does not understand (unknown keys, a stage other than shadow, a card that does not exist, missing kill
numbers) raises OptionsBotConfigError.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import pandas as pd
import yaml

from .. import cal, config as lab_config
from .engine import BookSpec

STAGES = ("shadow",)
FEEDS = ("indicative",)
EXPIRY_RULES = ("next_week_last", "next_session", "second_session", "next_monthly")
SALE_RULES = ("every", "week_last", "monthly_expiry", "single_night")
NEEDED_PARAMS = ("underlying", "moneyness", "expiry", "sale_sessions", "take_profit", "stop_multiple",
                 "quote_max_age_min", "capital", "dividend_yield", "control_cost_per_share")
KILL_SHAPE = {"A": ("flag", "review", "suspend"), "C": ("sessions", "flag", "review"),
              "K": ("cycles", "flag", "review"), "X": ("fills", "flag", "review")}


def config_file() -> Path:
    """config/optionsbot.yaml under the project home as it is now (tests point the home elsewhere)."""
    return lab_config.ROOT / "config" / "optionsbot.yaml"


class OptionsBotConfigError(ValueError):
    pass


@dataclass(frozen=True)
class CardSpec:
    id: str
    card: str                      # the card's path, as written in the configuration
    params: dict                   # the card's own params: the rules the books follow
    config_params: dict            # the params as written in config/optionsbot.yaml
    matches: bool                  # the configuration's params and checkpoint_t equal the card's
    mismatch: str | None           # what differs, when they do not
    neighbors: tuple               # ((label, params), ...) in the card's order
    kill: dict
    checkpoint_t: float
    checkpoint_sessions: int = 252
    checkpoints_max: int = 10
    t_hurdle: float = 2.0
    proven: bool = False
    fingerprint: str | None = None

    @property
    def label(self) -> str:
        return "" if self.proven else "UNPROVEN"

    @property
    def title(self) -> str:
        return f"{self.id} {self.label}".strip()

    @property
    def books(self) -> list[str]:
        return [self.id] + [f"{self.id}.n{i}" for i in range(1, len(self.neighbors) + 1)]


@dataclass(frozen=True)
class OptionsBotConfig:
    stage: str = "shadow"
    first_session: date | None = None
    feed: str = "indicative"
    books: tuple = ()
    cards: tuple = ()
    path: Path | None = None
    raw: dict = field(default_factory=dict)

    def card(self, card_id: str) -> CardSpec:
        for c in self.cards:
            if c.id == card_id:
                return c
        raise KeyError(card_id)

    def book(self, book_id: str) -> BookSpec:
        for b in self.books:
            if b.book == book_id:
                return b
        raise KeyError(book_id)


def _card_header(card: str) -> dict:
    path = Path(card)
    if not path.is_absolute():
        path = lab_config.ROOT / path
    if not path.exists():
        raise OptionsBotConfigError(f"card {card} does not exist")
    text = path.read_text()
    if not text.startswith("---"):
        raise OptionsBotConfigError(f"card {card} has no YAML header")
    head = yaml.safe_load(text.split("---", 2)[1]) or {}
    if not isinstance(head, dict) or not isinstance(head.get("params"), dict):
        raise OptionsBotConfigError(f"card {card} has no params in its header")
    return head


def _check_params(where: str, p: dict) -> None:
    missing = [k for k in NEEDED_PARAMS if k not in p]
    if missing:
        raise OptionsBotConfigError(f"{where}: params lack {missing}")
    if p["underlying"] != "SPY":
        raise OptionsBotConfigError(f"{where}: only SPY puts are known to this bot, not {p['underlying']!r}")
    if p["expiry"] not in EXPIRY_RULES:
        raise OptionsBotConfigError(f"{where}: unknown expiry rule {p['expiry']!r}")
    if p["sale_sessions"] not in SALE_RULES:
        raise OptionsBotConfigError(f"{where}: unknown sale_sessions rule {p['sale_sessions']!r}")
    for k in ("moneyness", "quote_max_age_min", "capital", "dividend_yield", "control_cost_per_share"):
        if not isinstance(p[k], (int, float)) or isinstance(p[k], bool):
            raise OptionsBotConfigError(f"{where}: {k} must be a number")
    if not p["capital"] > 0:
        raise OptionsBotConfigError(f"{where}: capital must be above 0")
    for k in ("take_profit", "stop_multiple", "max_expiry_calendar_days"):
        if p.get(k) is not None and (not isinstance(p[k], (int, float)) or isinstance(p[k], bool)):
            raise OptionsBotConfigError(f"{where}: {k} must be a number or null")


def _kill(where: str, raw) -> dict:
    if not isinstance(raw, dict) or set(raw) != set(KILL_SHAPE):
        raise OptionsBotConfigError(f"{where}: kill needs exactly the rules {sorted(KILL_SHAPE)}")
    out = {}
    for rule, keys in KILL_SHAPE.items():
        item = raw[rule]
        if not isinstance(item, dict) or set(item) != set(keys):
            raise OptionsBotConfigError(f"{where}: kill rule {rule} needs exactly {list(keys)}")
        out[rule] = {}
        for k in keys:
            v = item[k]
            vals = v if isinstance(v, list) else [v]
            if not vals or not all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in vals):
                raise OptionsBotConfigError(f"{where}: kill rule {rule} {k} must be numbers")
            out[rule][k] = [float(x) for x in vals] if isinstance(v, list) else float(v)
    c = out["C"]
    if not (isinstance(c["sessions"], list) and isinstance(c["flag"], list) and isinstance(c["review"], list)
            and len(c["sessions"]) == len(c["flag"]) == len(c["review"])):
        raise OptionsBotConfigError(f"{where}: kill rule C needs one flag and one review number per window")
    return out


def parse(raw: dict, path: Path | None = None) -> OptionsBotConfig:
    raw = dict(raw or {})
    unknown = set(raw) - {"stage", "first_session", "feed", "cards"}
    if unknown:
        raise OptionsBotConfigError(f"unknown keys in the options bot's configuration: {sorted(unknown)}")
    stage = str(raw.get("stage", "shadow"))
    if stage not in STAGES:
        raise OptionsBotConfigError(f"stage must be one of {STAGES}, not {stage!r}: this build sends no orders")
    feed = str(raw.get("feed", "indicative"))
    if feed not in FEEDS:
        raise OptionsBotConfigError(f"feed must be one of {FEEDS}, not {feed!r} (another feed needs the owner's yes)")
    if raw.get("first_session") is None:
        raise OptionsBotConfigError("first_session is missing")
    try:
        first = pd.Timestamp(raw["first_session"]).normalize().date()
    except (TypeError, ValueError):
        raise OptionsBotConfigError(f"first_session is not a date: {raw['first_session']!r}") from None
    if not cal.is_session(first):
        raise OptionsBotConfigError(f"first_session {first} is not a session")
    cards, books, seen = [], [], set()
    for item in raw.get("cards") or []:
        if not isinstance(item, dict):
            raise OptionsBotConfigError("each card must be a mapping")
        extra = set(item) - {"id", "card", "params", "checkpoint_t", "proven", "kill", "fingerprint"}
        if extra:
            raise OptionsBotConfigError(f"unknown keys in card {item.get('id')}: {sorted(extra)}")
        cid = str(item.get("id", "")).strip()
        if not cid or cid in seen or "." in cid:
            raise OptionsBotConfigError(f"card ids must be present, distinct and without dots ({cid!r})")
        seen.add(cid)
        if not item.get("card"):
            raise OptionsBotConfigError(f"card {cid}: the card's path is missing")
        head = _card_header(str(item["card"]))
        if str(head.get("id")) != cid:
            raise OptionsBotConfigError(f"card {cid}: the file {item['card']} is card {head.get('id')}")
        card_params = dict(head["params"])
        _check_params(f"card {cid}", card_params)
        config_params = dict(item.get("params") or {})
        if "checkpoint_t" not in item:
            raise OptionsBotConfigError(f"card {cid}: checkpoint_t is missing")
        checkpoint_t = float(item["checkpoint_t"])
        diffs = []
        if config_params != card_params:
            keys = sorted(k for k in set(config_params) | set(card_params)
                          if config_params.get(k, "<none>") != card_params.get(k, "<none>"))
            diffs.append("params differ from the card's (" + ", ".join(keys) + ")")
        if head.get("checkpoint_t") is not None and float(head["checkpoint_t"]) != checkpoint_t:
            diffs.append(f"checkpoint_t {checkpoint_t:g} differs from the card's {float(head['checkpoint_t']):g}")
        neighbors = []
        for i, nb in enumerate(head.get("neighbors") or [], start=1):
            if not isinstance(nb, dict) or not isinstance(nb.get("params"), dict):
                raise OptionsBotConfigError(f"card {cid}: neighbour {i} has no params")
            p = {**card_params, **nb["params"]}
            _check_params(f"card {cid} neighbour {i}", p)
            neighbors.append((str(nb.get("label") or f"neighbour {i}"), dict(nb["params"])))
        spec = CardSpec(id=cid, card=str(item["card"]), params=card_params, config_params=config_params,
                        matches=not diffs, mismatch="; ".join(diffs) or None, neighbors=tuple(neighbors),
                        kill=_kill(f"card {cid}", item.get("kill")),
                        checkpoint_t=float(head["checkpoint_t"]) if head.get("checkpoint_t") is not None else checkpoint_t,
                        checkpoint_sessions=int(head.get("checkpoint_sessions") or 252),
                        checkpoints_max=int(head.get("checkpoints_max") or 10),
                        t_hurdle=float(head.get("t_hurdle") or 2.0), proven=bool(item.get("proven", False)),
                        fingerprint=str(item["fingerprint"]) if item.get("fingerprint") else None)
        cards.append(spec)
        books.append(BookSpec(cid, cid, dict(card_params), True))
        for i, (_label, nbp) in enumerate(neighbors, start=1):
            books.append(BookSpec(f"{cid}.n{i}", cid, {**card_params, **nbp}, False))
    return OptionsBotConfig(stage, first, feed, tuple(books), tuple(cards), path, raw)


def load(path: Path | str | None = None) -> OptionsBotConfig:
    """The configuration; an empty one (no books: the bot is idle) when the file does not exist."""
    path = Path(path) if path is not None else config_file()
    if not path.exists():
        return OptionsBotConfig(path=path)
    try:
        raw = yaml.safe_load(path.read_text()) or {}
    except yaml.YAMLError as exc:
        raise OptionsBotConfigError(f"{path.name} is not valid YAML: {exc}") from None
    if not isinstance(raw, dict):
        raise OptionsBotConfigError(f"{path.name} is not a mapping")
    return parse(raw, path)
