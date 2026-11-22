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
    return Card(path, meta, body.strip())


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
                 "qlab/research", "qlab/cal.py", "qlab/config.py") != ""
    return head + ("-dirty" if dirty else "")
