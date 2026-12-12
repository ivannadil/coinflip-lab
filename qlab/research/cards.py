"""Hypothesis cards: Markdown files with a YAML header, committed to git before any
test is run. The commit is the proof that the rules were written first.
"""
from __future__ import annotations

import hashlib
import subprocess
from dataclasses import dataclass
from pathlib import Path

import yaml

from .. import config

REQUIRED = ["id", "title", "family", "status", "novelty", "strategy", "params", "null", "t_hurdle"]
NULL_KINDS = {"shift", "custom", "paired_night_day", "n/a", "stock_swap"}   # stock_swap: for engine: stocks only
GATES_FIELD = "gates"       # gates v2 (2026-12-12): `gates: v2` opts a card in; no field means v1 (gates.py)
CARD_DIR = config.RESEARCH / "hypotheses"


@dataclass
class Card:
    path: Path
    meta: dict
    body: str

    @property
    def id(self) -> str:
        return self.meta["id"]

    @property
    def runnable(self) -> bool:
        return self.meta.get("status") == "CARD"

    def sha(self) -> str:
        return hashlib.sha256(self.path.read_bytes()).hexdigest()[:12]


def parse(path: Path) -> Card:
    text = path.read_text()
    if not text.startswith("---"):
        raise ValueError(f"{path.name}: missing YAML header")
    _, header, body = text.split("---", 2)
    meta = yaml.safe_load(header)
    missing = [k for k in REQUIRED if k not in meta]
    if missing:
        raise ValueError(f"{path.name}: missing fields {missing}")
    if len(meta.get("neighbors") or []) > 4:
        raise ValueError(f"{path.name}: at most four pre-declared neighbours")
    if meta["null"] not in NULL_KINDS:      # a misspelt kind would otherwise fall back to the time-shift twins
        raise ValueError(f"{path.name}: unknown coin-flip twin {meta['null']!r}; known: {sorted(NULL_KINDS)}")
    try:
        gates_version(meta)                 # a misspelt gate set would otherwise be judged by v1 without a word
    except ValueError as exc:
        raise ValueError(f"{path.name}: {exc}") from None
    return Card(path, meta, body.strip())


def gates_version(meta: dict) -> str:
    """The gate set a card is judged by (qlab/research/gates.py, "Gates v2"): "v1" when its header has no `gates`
    field (every card written before 2026-12-12), "v2" for `gates: v2`. Any other value is refused with ValueError,
    "v1" written out included: a card opts in to v2 or says nothing."""
    if GATES_FIELD not in meta:
        return "v1"
    value = meta[GATES_FIELD]
    if isinstance(value, str) and value == "v2":
        return "v2"
    raise ValueError(f"gates: {value!r} is not a gate set a card can declare: write `gates: v2` to be judged by "
                     "gates v2, or leave the field out for v1")


def all_cards() -> list[Card]:
    return [parse(p) for p in sorted(CARD_DIR.glob("H*.md"))]


def find(hyp_id: str) -> Card:
    for c in all_cards():
        if c.id == hyp_id:
            return c
    raise KeyError(f"no card with id {hyp_id}")


def _git(*args: str) -> str:
    out = subprocess.run(["git", "-C", str(config.ROOT), *args], capture_output=True, text=True)
    return out.stdout.strip()


def is_committed(path: Path) -> bool:
    """True when the file is tracked and has no uncommitted changes."""
    rel = str(path.relative_to(config.ROOT))
    tracked = _git("ls-files", "--", rel) != ""
    dirty = _git("status", "--porcelain", "--", rel) != ""
    return tracked and not dirty


def code_sha() -> str:
    """Current commit, with a marker when research code has uncommitted changes."""
    head = _git("rev-parse", "--short", "HEAD") or "nogit"
    dirty = _git("status", "--porcelain", "--", "qlab/backtest", "qlab/data", "qlab/strategies",
                 "qlab/intraday", "qlab/stocks", "qlab/research", "qlab/cal.py", "qlab/config.py") != ""
    return head + ("-dirty" if dirty else "")
