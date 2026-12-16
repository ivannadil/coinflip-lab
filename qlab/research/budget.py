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

import math
import re
import sqlite3
from datetime import date, datetime, timezone
from pathlib import Path

import yaml

from .. import config

POWER_MIN = 0.50                 # the owner's number, 2026-12-16 (APPROVED.md)
FAMILY_CARDS_PER_MONTH = 2       # the owner's number, 2026-12-16 (APPROVED.md)
RULES_FROM = "2026-12-17"        # the first day a new card must meet these rules (a record: the rules apply by id,
                                 # GRANDFATHERED_IDS, so the code never reads this date)
FULL_CHECK_SIMS = 200            # a power: block from fewer simulations is a trial run (power.DEFAULT_SIMS)
MAX_EDGE_ANNUAL = 1.0            # an edge above 100% a year is a percent typed as a fraction (power.MAX_EDGE)
GRANDFATHERED_IDS = frozenset(f"H{i:03d}" for i in range(1, 45))   # H001 to H044: every card in research/hypotheses

FAMILIES_FILE = config.ROOT / "research" / "memory" / "families.yaml"
NOT_JUDGEABLE_FILE = config.ROOT / "research" / "memory" / "not-judgeable.yaml"
CHECKPOINTS_FILE = config.ROOT / "research" / "bank" / "checkpoints.yaml"


_PLAN = "research/drafts/loop-v2/PLAN.md"     # every refusal of a new card points here (BUILD-SPEC.md C2)
_SEE_POWER = f"a new card (any but H001 to H044) carries the result of `qlab power CARD`: see {_PLAN} item 2"
_SEE_FAMILY = f"a new card (any but H001 to H044) names one of the lab's families: see {_PLAN} item 3"
_VERDICTS = ("judgeable", "not_judgeable")    # power.check's two answers
_STOCK_ENGINES = ("stocks", "stocks_ls")      # a stock or long-short card (or a stock_swap twin) gives sharpe_annual
_FIRST_RUN_KINDS = ("baseline", "rerun")      # a card with a trial of these kinds has had its first run (the runners' `had`)
_DAY = re.compile(r"\d{4}-\d{2}-\d{2}")


# ------------------------------------------------------------------ the list of families
def _families_path(root) -> Path:
    if root is None:
        return Path(FAMILIES_FILE)
    path = Path(root)
    return path if path.suffix in (".yaml", ".yml") else path / "research" / "memory" / "families.yaml"


def families(root=None) -> dict[str, str]:
    """{family id: its one-line meaning} from FAMILIES_FILE (BUILD-SPEC.md C4).

    `root` reads another lab folder's research/memory/families.yaml instead (a path ending in .yaml is read as it is).
    FileNotFoundError when the file is missing; ValueError unless it holds `families:` as a list whose entries each
    have an id (with no spaces around it, never twice) and a non-empty `means`. Each meaning comes back on one line."""
    path = _families_path(root)
    try:
        data = yaml.safe_load(path.read_text())
    except yaml.YAMLError as exc:
        raise ValueError(f"{path} is not readable YAML ({exc})") from None
    rows = data.get("families") if isinstance(data, dict) else None
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"{path} must hold `families:`, a list of entries, each an id and what it means")
    out: dict[str, str] = {}
    for i, row in enumerate(rows, 1):
        fid, means = (row.get("id"), row.get("means")) if isinstance(row, dict) else (None, None)
        if not _text(fid) or fid != fid.strip() or not _text(means):
            raise ValueError(f"{path}: entry {i} needs an id (with no spaces around it) and a plain line under means")
        if fid in out:
            raise ValueError(f"{path}: the family {fid!r} is listed twice")
        out[fid] = " ".join(means.split())
    return out


def check_family(meta: dict) -> None:
    """ValueError unless meta's family is in the list, or meta carries new_family with a reason and a checker.

    The list is families() (research/memory/families.yaml). A family that is not on it is accepted only with
    `new_family: {reason: <text>, checked_by: <who>}`, both non-empty text; the reviewer checks the reason, and
    cards.new_family(card) returns it. Two readings are stricter than the plan's words, so that a relabel cannot quietly
    restart G9's count: a new_family block on a family that is already listed is refused, and so is a "new" family
    whose name is a listed one written differently ("Carry", "liquidity-provision"). A list that cannot be read
    refuses every new card's family."""
    family = meta.get("family")
    if not _text(family):
        raise ValueError(f"family must name one of the families in research/memory/families.yaml (the card says "
                         f"{family!r}); {_SEE_FAMILY}")
    try:
        known = families()
    except (OSError, ValueError) as exc:
        raise ValueError(f"family {family!r} cannot be checked, because the list of families cannot be read ({exc}); "
                         f"{_SEE_FAMILY}") from None
    block = meta.get("new_family")
    if family in known:
        if block is not None:
            raise ValueError(f"new_family is only for a family that is not on the list, and {family!r} is on it: "
                             f"remove new_family; {_SEE_FAMILY}")
        return
    same = sorted(k for k in known if _plain(k) == _plain(family))
    if same:
        raise ValueError(f"family {family!r} is the listed family {same[0]!r} written differently: write {same[0]!r} "
                         f"(a new name would restart G9's count for an old family); {_SEE_FAMILY}")
    if block is None:
        raise ValueError(f"family {family!r} is not in research/memory/families.yaml: use one of its {len(known)} "
                         "families, or, for a family that is really new, add new_family: {reason: <why no listed "
                         "family fits>, checked_by: <the reviewer>}; " + _SEE_FAMILY)
    if not isinstance(block, dict):
        raise ValueError(f"new_family must hold reason and checked_by (the card says {block!r}); {_SEE_FAMILY}")
    for key in ("reason", "checked_by"):
        if not _text(block.get(key)):
            raise ValueError(f"new_family.{key} must be non-empty text (the card says {block.get(key)!r}); "
                             f"{_SEE_FAMILY}")


# ------------------------------------------------------------------ the power: block
def is_stock_card(meta: dict) -> bool:
    """A stock or long-short card (engine stocks or stocks_ls, or a stock_swap twin): its power check is the analytic
    G9 answer from its published Sharpe ratio (power.py), so its block gives sharpe_annual; any other card is a fund
    card and gives edge_annual."""
    return meta.get("engine") in _STOCK_ENGINES or meta.get("null") == "stock_swap"


def check_power_block(meta: dict) -> None:
    """ValueError unless meta carries a complete power: block (BUILD-SPEC.md C2).

    The block holds the result of `qlab power CARD` (power.py): checked_on (a date, YYYY-MM-DD), sims, p_all (a number
    from 0 to 1), verdict (judgeable or not_judgeable) and source (the literature note the effect size comes from).
    A fund card adds edge_annual (a fraction a year, above 0 and at most MAX_EDGE_ANNUAL) and needs sims of at least
    FULL_CHECK_SIMS: a block from a trial run of a few simulations is refused, as `qlab power --refuse` ignores one. A
    stock card (is_stock_card) adds sharpe_annual (a number); nothing is simulated for it, so its sims may be 0. Only
    the form is checked here. Whether the verdict lets the card run is refusal()'s question, at its first run."""
    block = meta.get("power")
    if block is None:
        raise ValueError("power is missing: give power: {checked_on, sims, p_all, verdict, source} and "
                         f"{_size_field(meta)}; {_SEE_POWER}")
    if not isinstance(block, dict):
        raise ValueError(f"power must hold checked_on, sims, p_all, verdict and source (the card says {block!r}); "
                         f"{_SEE_POWER}")
    stock = is_stock_card(meta)
    if stock:      # nothing is simulated for a stock card: its answer is G9's, worked out from its Sharpe ratio
        sims = ("sims", lambda v: _is_int(v) and v >= 0, "a whole number (0 for a stock card's worked-out answer)")
        size = ("sharpe_annual", _is_number, "a number on a stock card: its published Sharpe ratio after costs")
    else:          # a fund card's block must come from a full check, never a trial run of a few simulations
        sims = ("sims", lambda v: _is_int(v) and v >= FULL_CHECK_SIMS,
                f"a whole number of at least {FULL_CHECK_SIMS}: the block of a full check, not a trial run")
        size = ("edge_annual", lambda v: _is_number(v) and 0 < v <= MAX_EDGE_ANNUAL,
                f"a number above 0 and at most {MAX_EDGE_ANNUAL:g} on a fund card: the edge as a fraction a year (0.02 "
                f"is 2%)")
    checks = (("checked_on", _is_day, "a date written YYYY-MM-DD"),
              sims,
              ("p_all", lambda v: _is_number(v) and 0 <= v <= 1, "a number from 0 to 1"),
              ("verdict", lambda v: isinstance(v, str) and v in _VERDICTS, "judgeable or not_judgeable"),
              ("source", _text, "the literature note the effect size comes from (non-empty text)"),
              size)
    for field, ok, want in checks:
        if field not in block:
            raise ValueError(f"power.{field} is missing: it must be {want}; {_SEE_POWER}")
        if not ok(block[field]):
            raise ValueError(f"power.{field} must be {want} (the card says {block[field]!r}); {_SEE_POWER}")


def _size_field(meta: dict) -> str:
    return "sharpe_annual" if is_stock_card(meta) else "edge_annual"


# ------------------------------------------------------------------ the family's new cards this month
def cards_this_month(con, family: str, now=None, exclude=None) -> int:
    """Hypotheses of this family first recorded in the ledger in the same calendar month as now (UTC, as stored).

    Reads the hypotheses table's created_at (the ledger writes it once, in UTC, as 2026-12-16T05:12:33+00:00) with one
    SELECT; nothing is written. `now` defaults to the clock; a datetime with no time zone, or a date, is read as UTC.
    `exclude` leaves out one id or a list of ids (the card's own row: the CLI registers every card before it runs one).
    A created_at that cannot be read counts, since its month is unknown (fail closed)."""
    return len(_this_month(con, family, now, exclude))


def _this_month(con, family: str, now, exclude) -> list[tuple[str, str]]:
    month = _month(now)
    skip = {exclude} if isinstance(exclude, str) else set(exclude or ())
    out = []
    for hyp_id, created in con.execute("SELECT id, created_at FROM hypotheses WHERE family=? ORDER BY created_at, id",
                                       (family,)).fetchall():
        if hyp_id in skip:
            continue
        when = _stored_utc(created)
        if when is None or (when.year, when.month) == month:
            out.append((hyp_id, created))
    return out


def _first_run_done(con, hyp_id: str) -> bool:
    marks = ",".join("?" * len(_FIRST_RUN_KINDS))
    return con.execute(f"SELECT COUNT(*) FROM trials WHERE hyp_id=? AND kind IN ({marks})",
                       (hyp_id, *_FIRST_RUN_KINDS)).fetchone()[0] > 0


# ------------------------------------------------------------------ the refusal
def refusal(card, con, now=None, rerun: bool = False) -> str | None:
    """The plain reason a first run of a new card is refused, or None to go on (BUILD-SPEC.md C3).

    None at once for H001 to H044 (GRANDFATHERED_IDS), without reading the ledger: they run exactly as before. For any
    other card, None when the ledger already holds its first run (a baseline or rerun trial, the runners' own test): a
    rerun with rerun=True is never refused here, and a second run without it meets the runner's own refusal. The flag
    alone never skips these rules: a card with no run yet is on its first run whatever `rerun` says (and the CLI
    registers every card before running one, so a row in the hypotheses table proves no earlier run). Otherwise the
    reason, checked in this order:
    - its family or its power: block is not in form (check_family, check_power_block);
    - its power check's verdict is not judgeable, or its p_all is below POWER_MIN;
    - there is no ledger to count in (con is None: the file does not exist), it cannot be read (fail closed), or it
      holds no earlier trial (not the lab's own ledger: build lesson 3);
    - its family already has FAMILY_CARDS_PER_MONTH or more other hypotheses first recorded in this calendar month
      (cards_this_month: UTC, the ledger's own created_at, the card's own row left out).
    `con` is a read-only connection the caller opened, or None when the ledger file does not exist (then no run can be
    in it, and the power check is still reported first). Nothing here writes. `now` defaults to the clock (UTC)."""
    meta = getattr(card, "meta", card)
    hyp_id = meta.get("id")
    if hyp_id in GRANDFATHERED_IDS:
        return None
    head = f"{hyp_id}: not run, and nothing recorded (loop v2)"
    if con is not None:
        try:
            if _first_run_done(con, hyp_id):
                return None
        except sqlite3.Error as exc:
            return f"{head}: the ledger cannot be read to see whether this card has run before ({exc})"
    try:
        check_family(meta)
        check_power_block(meta)
    except ValueError as exc:
        return f"{head}: {exc}"
    power = meta["power"]
    p_all = float(power["p_all"])
    if power["verdict"] != "judgeable" or p_all < POWER_MIN:
        return (f"{head}: its power check says the lab's data cannot judge it (verdict {power['verdict']}, p_all "
                f"{p_all:g}: the chance of passing G2, G3 and G9 together if the published edge were real). A new card "
                f"needs verdict judgeable and p_all of at least {POWER_MIN:g}. It stays an idea, not a trial: record it "
                f"with `qlab power CARD --refuse`; see {_PLAN} item 2")
    family = meta["family"]
    if con is None:
        return (f"{head}: the ledger does not exist, so the family's new cards this month cannot be counted; run from "
                "the lab's own folder, whose var/lab.db holds every card so far")
    try:
        earlier = con.execute("SELECT COUNT(*) FROM trials WHERE kind!='lockbox'").fetchone()[0]
    except sqlite3.Error as exc:
        return f"{head}: the ledger cannot be read to count its trials ({exc})"
    if not earlier:      # build lesson 3, as stock_runner.check_ledger and power.ledger_family refuse it
        return (f"{head}: the ledger holds no earlier trial, so it is not the lab's own (a worktree's or a fresh "
                "copy's): G9 would count none of the family's trials. Run from the lab's own folder, whose var/lab.db "
                "holds every trial so far")
    at = _as_utc(_now() if now is None else now)       # one reading of the clock, for the count and its message
    try:
        rows = _this_month(con, family, at, exclude=hyp_id)
    except sqlite3.Error as exc:
        return f"{head}: the ledger cannot be read to count the family's new cards this month ({exc})"
    if len(rows) >= FAMILY_CARDS_PER_MONTH:
        year, month = at.year, at.month
        later = f"{year + month // 12}-{month % 12 + 1:02d}-01"
        found = ", ".join(f"{i} ({c})" for i, c in rows)
        return (f"{head}: the family {family} already has {len(rows)} other new cards first recorded in "
                f"{year}-{month:02d} (UTC, the ledger's created_at): {found}. At most {FAMILY_CARDS_PER_MONTH} new cards "
                f"a family a calendar month, so that G9's bar for the family stays reachable; the next month starts "
                f"{later} UTC. See {_PLAN} item 3")
    return None


# ------------------------------------------------------------------ small helpers
def _now() -> datetime:
    return datetime.now(timezone.utc)


def _as_utc(value) -> datetime:
    """A datetime in UTC from a datetime, a date or ISO text; no time zone means UTC (the ledger's convention)."""
    if isinstance(value, str):
        value = datetime.fromisoformat(value.strip())
    if not isinstance(value, datetime):
        if isinstance(value, date):
            return datetime(value.year, value.month, value.day, tzinfo=timezone.utc)
        raise TypeError(f"not a time: {value!r}")
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def _month(now) -> tuple[int, int]:
    when = _as_utc(_now() if now is None else now)
    return when.year, when.month


def _stored_utc(value) -> datetime | None:
    try:
        return _as_utc(value)
    except (TypeError, ValueError):
        return None


def _text(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _plain(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _is_day(value) -> bool:
    if isinstance(value, date):                  # YAML reads an unquoted 2026-12-20 as a date
        return True
    if not isinstance(value, str) or not _DAY.fullmatch(value.strip()):
        return False
    try:
        date.fromisoformat(value.strip())
    except ValueError:
        return False
    return True
