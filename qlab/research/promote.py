"""Promotion: the only way a strategy enters the active bot list.

A bot entry is a frozen copy of a passed card (strategy name, version, parameters)
plus its kill rules, taken from the bootstrap drawdown ranges in its own report.
New bots start in shadow: decisions are logged and no orders are sent.

"Frozen" is checked, not assumed. Each entry carries a behaviour fingerprint: a hash
of the weights its code produces on a fixed, made-up price history. If someone later
edits the strategy code a listed bot uses, the fingerprint no longer matches, a test
fails and `qlab status` says so. A changed rule is a new hypothesis and a new bot,
never an edit to a promoted one.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from .. import config
from . import cards, ledger
from .runner import PipelineError, _read_report

BOTS_FILE = config.ROOT / "config" / "bots.yaml"
AUDITS = config.RESEARCH / "audits"
MAX_FRACTION = 0.25


def _fingerprint_panel(symbols: list[str]):
    """Three years of made-up prices on the real calendar. They exist only so that the same code
    always produces the same weights. They say nothing about markets."""
    from .. import cal
    from ..data.panel import Panel

    sess = cal.sessions("2019-01-02", "2021-12-31")
    i = np.arange(len(sess), dtype=float)
    opens, closes = {}, {}
    for k, sym in enumerate(symbols):
        r_night = 0.004 * np.sin(i * (0.37 + 0.11 * k)) + 0.002 * np.cos(i * 0.051 * (k + 1))
        r_day = 0.007 * np.sin(i * (0.23 + 0.07 * k) + k) + 0.003 * np.cos(i * 0.013 * (k + 2))
        o, c, prev = np.empty(len(sess)), np.empty(len(sess)), 100.0 * (k + 1)
        for j in range(len(sess)):
            o[j] = prev * (1.0 + r_night[j])
            c[j] = o[j] * (1.0 + r_day[j])
            prev = c[j]
        opens[sym], closes[sym] = o, c
    o, c = pd.DataFrame(opens, index=sess), pd.DataFrame(closes, index=sess)
    fields = {"o": o, "c": c, "h": np.maximum(o, c) * 1.001, "l": np.minimum(o, c) * 0.999,
              "v": pd.DataFrame(1e6, index=sess, columns=o.columns), "raw_o": o.copy(), "raw_c": c.copy()}
    aux = {"RF": pd.Series(0.02, index=sess), "VIX": pd.Series(15.0 + 10.0 * np.abs(np.sin(i / 50.0)), index=sess)}
    return Panel(sess, fields, aux)


def behaviour_sha(entry: dict) -> str:
    """Fingerprint of what a bot entry decides on the fixed made-up history. It changes when the code
    or the parameters behind the bot's weights change, and for no other reason."""
    from ..strategies import incubator

    strat = incubator.make(entry["strategy"], entry.get("params") or {})
    if isinstance(entry.get("control"), dict):
        from ..live.control import ControlTwin

        strat = ControlTwin(strat, seed=int(entry["control"].get("seed", 1)), mode=str(entry["control"].get("mode", "auto")))
    wn, wd = strat.weights(_fingerprint_panel(list(strat.symbols)))
    h = hashlib.sha256(json.dumps({"strategy": entry["strategy"], "params": entry.get("params") or {},
                                   "control": entry.get("control")}, sort_keys=True, default=str).encode())
    for w in (wn, wd):
        h.update(",".join(str(col) for col in w.columns).encode())
        # rounded so that noise in the last bits cannot change it; "+ 0.0" turns -0.0 into 0.0
        h.update((np.round(np.nan_to_num(w.to_numpy(dtype=float)), 6) + 0.0).tobytes())
    return h.hexdigest()[:16]


def frozen_report(bots_file: Path | str | None = None) -> dict[str, str]:
    """For each listed bot: 'unchanged', 'CHANGED' or 'not sealed' (promoted before fingerprints existed)."""
    path = Path(bots_file) if bots_file else config.ROOT / "config" / "bots.yaml"
    bots = (yaml.safe_load(path.read_text()) or {}).get("bots") or [] if path.exists() else []
    out: dict[str, str] = {}
    for b in bots:
        if not b.get("behaviour_sha"):
            out[b["id"]] = "not sealed"
        else:
            out[b["id"]] = "unchanged" if behaviour_sha(b) == b["behaviour_sha"] else "CHANGED"
    return out


def seal() -> list[str]:
    """Give a fingerprint to every listed bot that has none. It never replaces one, so it cannot be
    used to wave a changed rule through."""
    header, bots = _header_and_bots()
    sealed = []
    for b in bots:
        if not b.get("behaviour_sha"):
            b["behaviour_sha"] = behaviour_sha(b)
            sealed.append(b["id"])
    if sealed:
        _write(header, bots)
    return sealed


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


def _control_entry(entry: dict, seed: int) -> dict:
    """The coin-flip twin of a bot being promoted: same rules and sizing, the signal left to chance,
    listed at the same moment so `qlab monitor` scores both over the same sessions."""
    return {
        "id": entry["id"] + "_coin", "strategy": entry["strategy"], "params": dict(entry.get("params") or {}),
        "stage": "control", "control": {"mode": "auto", "seed": int(seed)},
        "capital_fraction": float(entry["capital_fraction"]), "card": entry["card"], "promoted": entry["promoted"],
    }


def _refuse_stock_card(hyp_id: str) -> None:
    """The replication rule for stock cards (research/drafts/stock-gates/APPROVED.md, reading 6; SPEC.md section 3).
    A card whose engine is "stocks" is never promoted on the top 200 alone: it needs the ledger status
    PASSED_REPLICATION and a PASSED_REPLICATION verdict of its one replication look on ranks 201 to 400. Even then it is
    refused for now: the stock bot's config changes only on the owner's yes, so a stock card has no promotion path
    yet. Anything that is not a stock card returns here untouched and goes through promote() as before."""
    try:
        card = cards.find(hyp_id)
    except Exception:  # noqa: BLE001 - no card, or one that does not parse: the steps below refuse it as before
        return
    if card.meta.get("engine") not in ("stocks", "stocks_ls"):     # stocks_ls: card H043's long-short stack
        return
    con = ledger.connect()
    try:
        status = ledger.get_status(con, hyp_id)
        look = ledger.latest_verdict(con, hyp_id, "replication")
    finally:
        con.close()
    verdict = look["verdict"] if look else None
    if status != "PASSED_REPLICATION" or verdict != "PASSED_REPLICATION":
        raise PipelineError(
            f"{hyp_id} is a stock card, and a stock card is never promoted on the top 200 alone: it needs a passed "
            f"replication look on ranks 201-400, recorded in the ledger (status {status}; replication verdict "
            f"{verdict or 'none'})")
    raise PipelineError(f"{hyp_id}: a stock card has no promotion path yet (the stock bot's config changes only on "
                        "the owner's yes)")


def promote(hyp_id: str, capital_fraction: float = 0.20, with_control: bool = True, control_seed: int = 11) -> list[dict]:
    """Add a hypothesis that passed its lockbox, audit and red team to the bot list, in shadow."""
    _refuse_stock_card(hyp_id)                   # before anything else is checked or written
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
        added.append(_control_entry(entry, control_seed))
    for e in added:
        e["behaviour_sha"] = behaviour_sha(e)
    _write(header, bots + added)
    ledger.set_status(con, hyp_id, "SHADOW",
                      f"promoted to shadow as {bot_id} ({capital_fraction:.0%} of virtual capital; halve at "
                      f"{dd['p95']:.1%} drawdown, suspend at {dd['p99']:.1%})")
    con.close()
    return added
