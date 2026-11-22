"""Paths and the constants that define the lab's evidence slices.

Changing any date below changes what counts as out-of-sample. Do not edit them to
make a result look better; a change needs a note in RESEARCH_LOG.md and re-runs.
"""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(os.environ.get("QLAB_HOME", Path(__file__).resolve().parents[1]))
DATA = ROOT / "data"
CACHE = DATA / "cache"
REFERENCE = DATA / "reference"
VAR = ROOT / "var"
LOGS = VAR / "logs"
DB_PATH = VAR / "lab.db"
RESEARCH = ROOT / "research"
REPORTS = ROOT / "reports"

# Evidence slices. Hypotheses are developed on data up to VALIDATION_END.
# Everything after is the lockbox: one look per hypothesis, recorded in the ledger.
DISCOVERY_END = "2015-12-31"
VALIDATION_END = "2021-12-31"
LOCKBOX_START = "2022-01-01"
# The model that wrote the first hypotheses has training data up to about here.
# Data after this date could not have shaped the ideas, so it is reported separately.
MODEL_KNOWLEDGE_CUTOFF = "2026-06-30"

TRADING_DAYS = 252

# The only execution mode this code supports. `qlab` refuses to start otherwise.
EXECUTION_MODE = "paper"


def ensure_dirs() -> None:
    for p in (CACHE, REFERENCE, VAR, LOGS, REPORTS):
        p.mkdir(parents=True, exist_ok=True)
