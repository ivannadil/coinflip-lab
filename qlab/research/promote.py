"""Promotion: the only way a strategy enters the active bot list.

A bot entry is a frozen copy of a passed card (strategy name, version, parameters)
plus its kill rules, taken from the bootstrap drawdown ranges in its own report.
New bots start in shadow: decisions are logged and no orders are sent.
"""
from __future__ import annotations

import re

import yaml

from .. import config
from . import cards, ledger
from .runner import PipelineError, _read_report

BOTS_FILE = config.ROOT / "config" / "bots.yaml"
AUDITS = config.RESEARCH / "audits"
MAX_FRACTION = 0.25


def _header_and_bots() -> tuple[str, list]:
    text = BOTS_FILE.read_text() if BOTS_FILE.exists() else "bots: []\n"
    lines = text.splitlines()
    cut = next((i for i, ln in enumerate(lines) if ln.startswith("bots:")), len(lines))
    data = yaml.safe_load("\n".join(lines[cut:])) or {}
    return "\n".join(lines[:cut]), list(data.get("bots") or [])


def _write(header: str, bots: list) -> None:
    body = yaml.safe_dump({"bots": bots}, sort_keys=False, width=110)
    BOTS_FILE.write_text((header.rstrip() + "\n" if header.strip() else "") + body)


def _check_evidence(hyp_id: str) -> None:
    clean = [p for p in AUDITS.glob("*cleanroom*.md") if hyp_id in p.read_text()]
    if not clean:
        raise PipelineError(f"{hyp_id}: no clean-room audit mentions it (research/audits/)")
    memo = AUDITS / f"{hyp_id}-redteam.md"
    if not memo.exists():
        raise PipelineError(f"{hyp_id}: no red-team memo at {memo.relative_to(config.ROOT)}")
    verdicts = re.findall(r"(?im)^.*verdict.*$", memo.read_text())
    if any("BROKEN" in v for v in verdicts):
        raise PipelineError(f"{hyp_id}: the red team's verdict is BROKEN")


def promote(hyp_id: str, capital_fraction: float = 0.20, with_control: bool = True, control_seed: int = 11) -> list[dict]:
    """Add a hypothesis that passed its lockbox, audit and red team to the bot list, in shadow."""
    con = ledger.connect()
    status = ledger.get_status(con, hyp_id)
    if status != "PASSED_LOCKBOX":
        raise PipelineError(f"{hyp_id} is {status}; only PASSED_LOCKBOX can be promoted")
    _check_evidence(hyp_id)
    card = cards.find(hyp_id)
    pre = _read_report(hyp_id, "prelock")
    if pre["card_sha"] != card.sha():
        raise PipelineError(f"{hyp_id}: card changed since it was tested")
    if not 0 < capital_fraction <= MAX_FRACTION:
        raise PipelineError(f"capital fraction must be in (0, {MAX_FRACTION}]")
    dd = pre["evidence"]["drawdown_1y"]
    slug = re.sub(r"^H\d+-", "", card.path.stem).replace("-", "_")
    bot_id = f"{hyp_id.lower()}_{slug}_v1"
    header, bots = _header_and_bots()
    if any(b["id"] == bot_id for b in bots):
        raise PipelineError(f"{bot_id} is already in the bot list")
    entry = {
        "id": bot_id, "strategy": card.meta["strategy"], "params": dict(card.meta.get("params") or {}),
        "stage": "shadow", "capital_fraction": float(capital_fraction),
        "dd_halve": round(float(dd["p95"]), 4), "dd_suspend": round(float(dd["p99"]), 4),
        "card": str(card.path.relative_to(config.ROOT)), "card_sha": card.sha(), "code_sha": cards.code_sha(),
        "promoted": ledger.now(),
    }
    added = [entry]
    if with_control:
        added.append({
            "id": bot_id + "_coin", "strategy": card.meta["strategy"], "params": dict(card.meta.get("params") or {}),
            "stage": "control", "control": {"mode": "auto", "seed": int(control_seed)},
            "capital_fraction": float(capital_fraction), "card": str(card.path.relative_to(config.ROOT)),
        })
    _write(header, bots + added)
    ledger.set_status(con, hyp_id, "SHADOW",
                      f"promoted to shadow as {bot_id} ({capital_fraction:.0%} of virtual capital; halve at "
                      f"{dd['p95']:.1%} drawdown, suspend at {dd['p99']:.1%})")
    con.close()
    return added
