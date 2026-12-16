"""Loop v2's budget for new cards (research/drafts/loop-v2/PLAN.md items 2 and 3; BUILD-SPEC.md part C).

The owner's yes of 2026-12-16 ("No, do it tonight after it is done", research/drafts/loop-v2/APPROVED.md) covers the
numbers below. Changing one needs his yes, a note in RESEARCH_LOG.md and a word in the weekly note.

Nothing here is a gate. gates.py is untouched: a card that runs is judged exactly as before. These rules can only stop
a NEW card from being run at all, before anything is written to the ledger:
- POWER_MIN: the power check (power.py) must give the card at least this chance of passing G2, G3 and G9 together if
  its published edge were real. Below it, the data cannot judge the idea, so no trial is spent on it.
- FAMILY_CARDS_PER_MONTH: at most this many new cards in one mechanism family per calendar month, so that G9's bar for
  the family stays reachable.
- The family must come from FAMILIES_FILE, or carry a written new_family reason that the reviewer checks.
Cards that existed before these rules (GRANDFATHERED_IDS) are judged and run exactly as before.
"""
from __future__ import annotations

from .. import config

POWER_MIN = 0.50                 # the owner's number, 2026-12-16 (APPROVED.md)
FAMILY_CARDS_PER_MONTH = 2       # the owner's number, 2026-12-16 (APPROVED.md)
RULES_FROM = "2026-12-17"        # the first day a new card must meet these rules
GRANDFATHERED_IDS = frozenset(f"H{i:03d}" for i in range(1, 45))   # H001 to H044: every card in research/hypotheses

FAMILIES_FILE = config.ROOT / "research" / "memory" / "families.yaml"
NOT_JUDGEABLE_FILE = config.ROOT / "research" / "memory" / "not-judgeable.yaml"
CHECKPOINTS_FILE = config.ROOT / "research" / "bank" / "checkpoints.yaml"


def families(root=None) -> dict[str, str]:
    """{family id: its one-line meaning} from FAMILIES_FILE (BUILD-SPEC.md C4)."""
    raise NotImplementedError("loop v2 part C")


def check_family(meta: dict) -> None:
    """ValueError unless meta's family is in the list, or meta carries new_family with a reason and a checker."""
    raise NotImplementedError("loop v2 part C")


def check_power_block(meta: dict) -> None:
    """ValueError unless meta carries a complete power: block (BUILD-SPEC.md C2)."""
    raise NotImplementedError("loop v2 part C")


def cards_this_month(con, family: str, now=None, exclude=None) -> int:
    """Hypotheses of this family first recorded in the ledger in the same calendar month as now (UTC, as stored)."""
    raise NotImplementedError("loop v2 part C")


def refusal(card, con, now=None, rerun: bool = False) -> str | None:
    """The plain reason a first run of a new card is refused, or None to go on (BUILD-SPEC.md C3)."""
    raise NotImplementedError("loop v2 part C")
