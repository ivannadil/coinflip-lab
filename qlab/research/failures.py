"""Why each failed card failed, and the bar G9 sets for a new card in each family (loop v2, part A).

PAPER research only. Everything here reads a research ledger through a read-only connection and writes nothing to it.
No strategy is run: only numbers that the gates, the leagues and the bank already recorded are read.

classify(con): one row per card whose status is REJECTED or FAILED_FINAL, in the order of the card's created_at and
then its id. The rules are exactly those of research/drafts/loop-v2/classify_failures.py (2026-12-16, revised after an
independent recount of all 67 cards); this module is a port of that script, not a new method.

- Each card is judged on the numbers of the look where it failed, and that look is its `where`:
    backtest          the gates before the lockbox, or a league round;
    held-back years   the one lockbox look (2022 on), or a league's final;
    fresh stocks      R001's look at the stocks ranked 201 to 400.
  A card that passed every gate before the lockbox is judged on its lockbox numbers. One unit of costs is then taken
  from its own pre-lockbox run (net minus net at double costs).
- A card goes in the first group, in this fixed order, whose question it fails:
    1. no_edge  "no edge at all": not even a clear edge before costs (a loss before costs, or an estimated t before
                costs below 2 when costs leave nothing);
    2. costs    "costs ate a clear edge": a clear edge before costs that costs removed (net at or below 0, or net at
                double costs at or below 0);
    3. twins    "no better than its coin-flip twins": made money after costs, but twins p above 0.05 (at the lockbox:
                below its median twin, L2);
    4. power    "too little data to tell": beat its twins, but too few trades or years (G1), or t below its hurdle
                (G2, or the league's t);
    5. market   "mostly market exposure": beat its twins and its t hurdle, but alpha over the market has t below 2
                (G8; v1 cards only, since gates v2 only report G8);
    6. g9       "G9's trial count alone": everything else passed; the deflated Sharpe ratio for its family's trial
                count was below 0.95.
  A card that fits none of the six is "other", with a note saying what it failed.
- The t before costs is estimated as t after costs x (gross / net), since costs barely change volatility. It is an
  approximation, shown with ~.
- Cards judged by gates v2 (H042, H043, H044) have no t hurdle in G2's record. Their hurdle is the card's own
  `t_hurdle`, read from the card file.
- A card whose numbers cannot be read (a missing row, a value that is not a number) goes in "other" with a note
  saying why. One bad card never stops the others.

g9_bar and family_bars: the smallest yearly Sharpe ratio whose deflated Sharpe ratio reaches G9's 0.95 for a new card in
each family, with the lab's own statistics (research/drafts/loop-v2/g9_bars.py; normal returns assumed).

The commands `qlab memory failures`, `qlab memory families` and `qlab memory scorecard` (qlab/research/memory.py) print
what this module computes. `qlab research status` writes each failed card's group in words into the registry.
"""
from __future__ import annotations

import json
import math
import re
import sqlite3
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import yaml
from scipy import stats as sps

from .. import config
from ..backtest import stats
from . import budget, gates
from .memory import _ro, load_lessons

FAILED = ("REJECTED", "FAILED_FINAL")
GROUPS = ("no_edge", "costs", "twins", "power", "market", "g9", "other")      # the fixed order, then the rest
GROUP_WORDS = {
    "no_edge": "no edge at all",
    "costs": "costs ate a clear edge",
    "twins": "no better than its coin-flip twins",
    "power": "too little data to tell",
    "market": "mostly market exposure",
    "g9": "G9's trial count alone",
    "other": "other",
}
WHERE = ("backtest", "held-back years", "fresh stocks")

# The reference script's own numbers (the classification's, not a gate's; the gates' bars come from gates.py).
CLEAR_T = 2.0          # a clear edge before costs: an estimated t before costs of at least 2 (question 1)
NET_FLOOR = 0.02       # % a year: below this |net|, t before costs is not estimated (t x gross / net would explode)
NEAR_TWIN_P = 0.10     # near misses: twins p above gates.TWIN_P up to this,
NEAR_DSR = 0.94        # a deflated Sharpe ratio from this up to gates.DSR_MIN,
NEAR_T_SHARE = 0.9     # or a t from this share of its hurdle up to the hurdle
LEAGUE_HURDLE = 2.0    # a league card's t hurdle when its deciding reason names none ("t of at least 3" names one)
BANK_HURDLE = 3.0      # R001's bar: t of at least 3 (research/bank)

# The looks (the stage of the record a card is judged on).
PRE_LOOK = "pre-lockbox gates"
LOCKBOX_LOOK = "lockbox (2022 on)"
FINAL_LOOK = "league final (2022 on)"
ROUND2_LOOK = "league round 2 (2020-21)"
ROUND1_LOOK = "league round 1 (2016-19)"
BANK_LOOK = "bank bar, ranks 201-400"

NUMBERS = ("net", "gross", "t_gross", "net2x", "t", "hurdle", "twin_p", "twins_fail", "alpha_t", "dsr", "n_fam",
           "years", "years_needed", "g1_ok")

# G9's bar (A2).
WINDOWS = {"stocks 5y": 1259, "funds 20y": 5040, "funds 29y": 7270}   # sessions in each scored window
NEW_CARD_TRIALS = 5            # a new card adds its baseline and up to four neighbours (cards.parse) to the count
NEW_FAMILY = "(a new family)"
SCORECARD_WINDOWS = ("funds 20y", "stocks 5y")
CHECKPOINT_SOON = 10           # the scorecard flags a live checkpoint this many sessions away or fewer

_HYP_COLS = ("id", "family", "status", "card_path", "created_at")
_HIST_COLS = ("id", "hyp_id", "status", "reason", "at")
_VERDICT_COLS = ("id", "hyp_id", "stage", "gates")
_TRIAL_COLS = ("id", "hyp_id", "kind", "label", "metrics")


# ------------------------------------------------------------------ reading the ledger
def read_rows(con) -> dict:
    """Every ledger row classify reads, and nothing else.

    For each REJECTED or FAILED_FINAL card: its hypotheses row, its last status change, its last verdict at the
    pre-lockbox gates and at the lockbox, and, for a league or bank card (one with no pre-lockbox verdict), the trial
    its last status names. JSON columns stay text here: they are read card by card in classify, so one bad row cannot
    stop the others. The test fixture tests/fixtures/loop_v2_failed_cards.json is this, taken once from the ledger
    copy of 2026-12-16.
    """
    hyps = [dict(zip(_HYP_COLS, r)) for r in con.execute(
        f"SELECT {', '.join(_HYP_COLS)} FROM hypotheses WHERE status IN (?, ?) ORDER BY id", FAILED)]
    history, verdicts, trials = [], [], []
    for h in hyps:
        hid = h["id"]
        r = con.execute(f"SELECT {', '.join(_HIST_COLS)} FROM status_history WHERE hyp_id=? ORDER BY id DESC LIMIT 1",
                        (hid,)).fetchone()
        last = None if r is None else dict(zip(_HIST_COLS, r))
        if last is not None:
            history.append(last)
        has_pre = False
        for stage in ("pre_lockbox", "lockbox"):
            v = con.execute(f"SELECT {', '.join(_VERDICT_COLS)} FROM verdicts WHERE hyp_id=? AND stage=? "
                            "ORDER BY id DESC LIMIT 1", (hid, stage)).fetchone()
            if v is not None:
                verdicts.append(dict(zip(_VERDICT_COLS, v)))
                has_pre = has_pre or stage == "pre_lockbox"
        if not has_pre:                                  # a league or bank card: the trial that decided it
            _, op, kind, label = _league_look(hid, (last or {}).get("reason") or "")
            t = con.execute(f"SELECT {', '.join(_TRIAL_COLS)} FROM trials WHERE hyp_id=? AND kind {op} ? AND label=? "
                            "ORDER BY id DESC LIMIT 1", (hid, kind, label)).fetchone()
            if t is not None:
                trials.append(dict(zip(_TRIAL_COLS, t)))
    return {"hypotheses": hyps, "status_history": history, "verdicts": verdicts, "trials": trials}


def _league_look(hid: str, reason: str) -> tuple[str, str, str, str]:
    """(look, SQL operator, trial kind, trial label) of a league or bank card, from its last status reason."""
    if hid == "R001":
        return BANK_LOOK, "=", "bank_rule", "R001"
    if "final" in reason:
        return FINAL_LOOK, "=", "league4_final", "baseline"
    if "round 2" in reason:
        return ROUND2_LOOK, "LIKE", "%r2_baseline", "baseline"
    return ROUND1_LOOK, "LIKE", "%r1_baseline", "baseline"


# ------------------------------------------------------------------ the classification (A1)
def classify(con, root: Path | None = None) -> list[dict]:
    """One dict per REJECTED or FAILED_FINAL card, in the order of its created_at and then its id (module docstring).

    con is an open connection to a research ledger, read only; root is the lab's folder, where the v2 cards' files
    are read (default config.ROOT)."""
    rows = read_rows(con)
    last = {r["hyp_id"]: r for r in rows["status_history"]}
    verdicts = {(r["hyp_id"], r["stage"]): r["gates"] for r in rows["verdicts"]}
    trials = {r["hyp_id"]: r for r in rows["trials"]}
    out = [_judge(h, last.get(h["id"]), verdicts.get((h["id"], "pre_lockbox")), verdicts.get((h["id"], "lockbox")),
                  trials.get(h["id"]), Path(root) if root is not None else config.ROOT)
           for h in rows["hypotheses"]]
    return sorted(out, key=lambda r: (r["created_at"] or "", r["id"]))


def _judge(h: dict, last: dict | None, pre_text, lock_text, trial: dict | None, root: Path) -> dict:
    reason = (last or {}).get("reason") or ""
    rec = {"id": h["id"], "family": h["family"], "status": h["status"], "ledger_reason": reason,
           "created_at": h.get("created_at"), "decided_at": (last or {}).get("at"), "note": ""}
    rec.update(dict.fromkeys(NUMBERS))
    # where it was judged needs no numbers; if even that cannot be read, fall back on which record exists
    rec.update({"look": PRE_LOOK if pre_text is not None else _league_look(h["id"], reason)[0], "failed": [],
                "judged_by": "gates" if pre_text is not None else "league / bank"})
    try:
        look, failed, judged_by = _look(h["id"], reason, pre_text, lock_text)
        rec.update({"look": look, "failed": failed, "judged_by": judged_by})
        if judged_by == "gates":
            rec.update(_gate_numbers(json.loads(pre_text), None if lock_text is None else json.loads(lock_text),
                                     look, h.get("card_path"), root))
        else:
            rec.update(_league_numbers(h["id"], reason, trial))
        _check_numbers(rec)
        _derive(rec)
    except Exception as exc:  # noqa: BLE001 - a card whose numbers cannot be read is "other", never a crash
        rec.update(dict.fromkeys(NUMBERS))
        rec.update({"group": "other", "near_miss": "",
                    "note": f"its numbers could not be read ({type(exc).__name__}: {exc})"})
    rec["where"] = _where(rec["look"], rec["id"])
    rec["group_words"] = GROUP_WORDS[rec["group"]]
    return rec


def _look(hid: str, reason: str, pre_text, lock_text) -> tuple[str, list[str], str]:
    """The look a card is judged at, the tests it failed there, and who judged it ("gates" or "league / bank")."""
    if pre_text is not None:                      # an H card judged by the gates
        pre = json.loads(pre_text)
        failed = [g["gate"] for g in pre if g["passed"] is False]
        if not failed and lock_text is not None:  # passed every pre-lockbox gate: the lockbox decided it
            return LOCKBOX_LOOK, [g["gate"] for g in json.loads(lock_text) if g["passed"] is False], "gates"
        return PRE_LOOK, failed, "gates"
    look = _league_look(hid, reason)[0]           # a league or bank card: its deciding trial
    return look, [reason.split(": failed ")[-1]] if ": failed " in reason else [reason], "league / bank"


def _gate_numbers(pre: list, lock: list | None, look: str, card_path, root: Path) -> dict:
    g2, g3, g4, g8, g9, g1 = (_gate(pre, c) for c in ("G2", "G3", "G4", "G8", "G9", "G1"))
    net, t = _pct(g2["value"]), _num_after(g2["value"], "t")
    hurdle = _num_after(g2["need"], "t >=")
    if hurdle is None:                            # gates v2: G2 has no t hurdle; the card's own is in its header
        hurdle = _card_hurdle(card_path, root)
    twin_p = _num_after(g3["value"], "p")
    net2x = _pct(g4["value"])
    alpha_t = _num_after(g8["value"], "t")
    dsr = float(re.match(r"\s*(-?\d+\.\d+)", g9["value"]).group(1))
    n_fam = int(re.search(r"with (\d+) trials", g9["value"]).group(1))
    g1_ok = g1["passed"]
    m = re.search(r"([\d.]+) years", g1["value"])
    if m:
        years = float(m.group(1))
    else:
        d = re.findall(r"\d{4}-\d{2}-\d{2}", g1["value"])
        years = _years_of(d[0], d[1])
    cost = net - net2x                            # one unit of costs, % a year
    gross = net + cost
    twins_fail = None
    if look == LOCKBOX_LOOK:                      # the lockbox's own numbers; it asks only L1, L2 and L3
        l1, l2 = _gate(lock, "L1"), _gate(lock, "L2")
        net, t = _pct(l1["value"]), _num_after(l1["value"], "t")
        years = float(re.search(r"over ([\d.]+) years", l1["value"]).group(1))
        gross, net2x = net + cost, net - cost     # one unit of costs from the pre-lockbox run
        twin_p, twins_fail = None, l2["passed"] is False
        hurdle, alpha_t, dsr, n_fam = None, None, None, None
    return {"net": net, "gross": gross, "net2x": net2x, "t": t, "hurdle": hurdle, "twin_p": twin_p,
            "twins_fail": twins_fail, "alpha_t": alpha_t, "dsr": dsr, "n_fam": n_fam, "g1_ok": g1_ok, "years": years}


def _league_numbers(hid: str, reason: str, trial: dict | None) -> dict:
    if trial is None:
        raise LookupError("the trial its last status names is not in the ledger")
    m = json.loads(trial["metrics"])
    net, cost = 100 * m["mean_excess_annual"], 100 * m["cost_annual"]
    if hid == "R001":
        hurdle = BANK_HURDLE
    else:
        hm = re.search(r"t of at least (\d)", reason)
        hurdle = float(hm.group(1)) if hm else LEAGUE_HURDLE
    return {"net": net, "gross": net + cost, "net2x": 100 * m["mean_at_double_cost"], "t": m["t_hac"],
            "hurdle": hurdle, "twin_p": m["twin_p"], "twins_fail": None, "alpha_t": None, "dsr": None, "n_fam": None,
            "g1_ok": True, "years": _years_of(m["first"], m["last"])}


def _check_numbers(rec: dict) -> None:
    """A missing or non-finite number is unknown, never a value: the card is then "other" with a note."""
    for k in ("net", "gross", "net2x", "years"):
        if not _finite(rec[k]):
            raise ValueError(f"{k} is {rec[k]!r}, not a number")
    for k in ("t", "hurdle", "twin_p", "alpha_t", "dsr"):
        if rec[k] is not None and not _finite(rec[k]):
            raise ValueError(f"{k} is {rec[k]!r}, not a number")


def _derive(rec: dict) -> None:
    """The estimated t before costs, the group in the fixed order, the years needed and the near misses."""
    net, gross, t, net2x = rec["net"], rec["gross"], rec["t"], rec["net2x"]
    twin_p, hurdle, failed = rec["twin_p"], rec["hurdle"], rec["failed"]
    t_gross = t * gross / net if (abs(net) >= NET_FLOOR and t is not None) else None
    rec["t_gross"] = t_gross
    if gross <= 0 or (t_gross is not None and t_gross < CLEAR_T and (net <= 0 or net2x <= 0)):
        group = "no_edge"
    elif net <= 0 or net2x <= 0:
        group = "costs"
    elif (twin_p is not None and twin_p > gates.TWIN_P) or rec["twins_fail"]:
        group = "twins"
    elif rec["g1_ok"] is False or (t is not None and hurdle is not None and t < hurdle):
        group = "power"
    elif rec["alpha_t"] is not None and rec["alpha_t"] < gates.ALPHA_T and "G8" in failed:
        group = "market"
    elif "G9" in failed:
        group = "g9"
    else:
        group = "other"
        rec["note"] = ("none of the six questions fits: its record shows "
                       + (f"failed {', '.join(map(str, failed))}" if failed else "no failed test"))
    rec["group"] = group
    # years of this data the measured effect would need to reach its t hurdle, taken at face value
    rec["years_needed"] = rec["years"] * (hurdle / t) ** 2 if (t and t > 0 and net > 0 and hurdle) else None
    near = []
    if twin_p is not None and gates.TWIN_P < twin_p <= NEAR_TWIN_P:
        near.append(f"twins p {twin_p:.3f}")
    if rec["dsr"] is not None and NEAR_DSR <= rec["dsr"] < gates.DSR_MIN:
        near.append(f"DSR {rec['dsr']:.3f}")
    if t is not None and hurdle and NEAR_T_SHARE * hurdle <= t < hurdle:
        near.append(f"t {t:.2f} vs {hurdle:.1f}")
    rec["near_miss"] = "; ".join(near)


def _where(look: str, hid: str) -> str:
    if look.startswith("lockbox") or look.startswith("league final"):
        return "held-back years"
    if hid == "R001":
        return "fresh stocks"
    return "backtest"


def _gate(gs, code: str):
    for g in gs or []:
        if g["gate"] == code:
            return g
    return None


def _pct(s):
    m = re.search(r"(-?\d+\.\d+)%", "" if s is None else str(s))
    return None if m is None else float(m.group(1))


def _num_after(s, key: str):
    m = re.search(key + r"\s*=?\s*(-?\d+\.\d+)", "" if s is None else str(s))
    return None if m is None else float(m.group(1))


def _years_of(first: str, last: str) -> float:
    a, b = date.fromisoformat(str(first)[:10]), date.fromisoformat(str(last)[:10])
    return (b - a).days / 365.25


def _card_hurdle(card_path, root: Path) -> float:
    if not card_path:
        raise LookupError("a gates v2 card with no card path: its t hurdle cannot be read")
    path = root / card_path
    m = re.search(r"t_hurdle:\s*([\d.]+)", path.read_text())
    if m is None:
        raise LookupError(f"no t_hurdle in {card_path}")
    return float(m.group(1))


def _finite(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def counts(cards: list[dict]) -> dict:
    """Counts by status, by group (in the fixed order) and by where."""
    return {"total": len(cards), "status": {s: sum(r["status"] == s for r in cards) for s in FAILED},
            "group": {g: sum(r["group"] == g for r in cards) for g in GROUPS},
            "where": {w: sum(r["where"] == w for r in cards) for w in WHERE}}


def words_by_id(db: Path | None = None, root: Path | None = None) -> dict[str, str]:
    """{card id: its group in words} for every failed card, through a read-only connection to the ledger at db
    (default config.DB_PATH). The registry's Why (group) column (`qlab research status`)."""
    con = _ro(db)
    try:
        return {r["id"]: r["group_words"] for r in classify(con, root)}
    finally:
        con.close()


# ------------------------------------------------------------------ G9's bar per family (A2)
def g9_bar(sessions: int, n_trials: int, family_sharpes) -> float:
    """The smallest yearly Sharpe ratio whose deflated Sharpe ratio reaches G9's bar (gates.DSR_MIN, 0.95) after
    n_trials trials in the family, for normal returns over `sessions` daily returns.

    The lab's own stats.expected_max_sharpe, with the variance of trial Sharpes equal to the larger of 1/(sessions-1)
    and the sample variance of family_sharpes (per-session Sharpe ratios), as stats.dsr does. The bar is
    (emax + Phi^-1(0.95) / sqrt(sessions - 1)) x sqrt(252). Same method as research/drafts/loop-v2/g9_bars.py."""
    if sessions < 2:
        raise ValueError(f"G9's bar needs at least 2 sessions, not {sessions}")
    var_null, var_obs = _variances(sessions, family_sharpes)
    emax = stats.expected_max_sharpe(n_trials, max(var_null, var_obs))
    return float((emax + sps.norm.ppf(gates.DSR_MIN) / math.sqrt(sessions - 1)) * math.sqrt(config.TRADING_DAYS))


def _variances(sessions: int, family_sharpes) -> tuple[float, float]:
    srs = [] if family_sharpes is None else list(family_sharpes)
    var_obs = float(np.var(srs, ddof=1)) if len(srs) > 1 else 0.0
    return 1.0 / (sessions - 1), var_obs


def family_bars(con, windows: dict | None = None) -> list[dict]:
    """One row per family that has trials in the ledger, plus "(a new family)": the trials so far (lockbox looks
    excluded, as G9 counts them), the number of cards, and G9's bar for a new card (its own NEW_CARD_TRIALS trials
    added) on each window ({name: sessions}; default WINDOWS). `set_by_spread` is True when on some window the
    family's own trial Sharpes vary more than chance alone would make them, which raises the bar."""
    windows = dict(WINDOWS if windows is None else windows)
    fams = [r[0] for r in con.execute("SELECT DISTINCT family FROM trials WHERE kind!='lockbox' AND family IS NOT NULL "
                                      "ORDER BY family")]
    rows = []
    for fam in fams + [NEW_FAMILY]:
        if fam == NEW_FAMILY:
            n0, srs, n_cards = 0, [], 0
        else:
            metrics = [m for (m,) in con.execute("SELECT metrics FROM trials WHERE family=? AND kind!='lockbox' "
                                                 "ORDER BY id", (fam,))]
            n0, srs = len(metrics), []
            for m in metrics:
                v = json.loads(m or "{}").get("sr_daily")
                if v is not None:
                    srs.append(v)
            n_cards = int(con.execute("SELECT COUNT(*) FROM hypotheses WHERE family=?", (fam,)).fetchone()[0])
        bars = {name: g9_bar(T, n0 + NEW_CARD_TRIALS, srs) for name, T in windows.items()}
        spread = any(obs > null for null, obs in (_variances(T, srs) for T in windows.values()))
        rows.append({"family": fam, "trials": n0, "cards": n_cards, "bars": bars, "set_by_spread": spread})
    return rows


# ------------------------------------------------------------------ the memory's shared files
_HOME_AT_IMPORT = config.ROOT


def _shared_file(name: str, root: Path | None = None) -> Path:
    """budget's path for FAMILIES_FILE, NOT_JUDGEABLE_FILE or CHECKPOINTS_FILE, under root (default config.ROOT as it
    is now). A constant that a caller pointed outside the lab's folder is used as it is."""
    path = Path(getattr(budget, name))
    try:
        rel = path.relative_to(_HOME_AT_IMPORT)
    except ValueError:
        return path
    return (Path(root) if root is not None else config.ROOT) / rel


def _shown(path: Path, root: Path | None) -> str:
    base = Path(root) if root is not None else config.ROOT
    try:
        return str(path.relative_to(base))
    except ValueError:
        return str(path)


def _entries(path: Path, key: str) -> list[dict]:
    """The entries under `key:` in a YAML file; ValueError when the file holds something else."""
    data = yaml.safe_load(path.read_text())
    if data is None:
        return []
    if not isinstance(data, dict) or not isinstance(data.get(key) or [], list):
        raise ValueError(f"{path.name} does not hold a `{key}:` list")
    return [e for e in (data.get(key) or []) if isinstance(e, dict)]


def family_meanings(root: Path | None = None) -> dict[str, str] | None:
    """{family: its one-line meaning} from research/memory/families.yaml (part C's file), or None when it is absent."""
    path = _shared_file("FAMILIES_FILE", root)
    if not path.exists():
        return None
    return {str(e["id"]): " ".join(str(e.get("means") or "").split())
            for e in _entries(path, "families") if e.get("id")}


def refused_ideas(root: Path | None = None) -> list[dict] | None:
    """The entries of research/memory/not-judgeable.yaml (part B's register), or None when the file is absent."""
    path = _shared_file("NOT_JUDGEABLE_FILE", root)
    if not path.exists():
        return None
    return _entries(path, "refused")


def checkpoint_rows(today: date | None = None, root: Path | None = None) -> list[dict] | None:
    """Each bot in research/bank/checkpoints.yaml (part D's file) with its sessions so far and its next checkpoint (or
    the one reached today, or one reached earlier that still asks the owner: due_in below 0), or None when the file is
    absent. The schedule is the critic's own (critic.checkpoints), so
    the scorecard and the weekly critic always give the same sessions and dates: the first live session is session 1,
    today counts when it is a session, checkpoint k is session k x look_every, at most ten, and dates past qlab.cal's
    year ahead come from the same exchange calendar built further out. A checkpoint only asks the owner to decide;
    nothing here changes a label, a stage or a bot."""
    path = _shared_file("CHECKPOINTS_FILE", root)
    if not path.exists():
        return None
    from . import critic
    rows = []
    for c in critic.checkpoints(today=today or date.today(), root=root, path=path):
        row = {"id": str(c["id"]), "plan": c.get("plan"), "sessions_so_far": None, "next_checkpoint": None,
               "checkpoint_no": None, "date": None, "due_in": None, "soon": False, "note": ""}
        if c.get("first_live_session") is None:
            row["note"] = "its checkpoints are in its own plan" + (f" ({c.get('plan')})" if c.get("plan") else "")
            rows.append(row)
            continue
        n = c["sessions"]
        if c["reached"] and (c["reached_session"] == n or c.get("asks_owner")):
            # reached today, or reached earlier with no `Answer:` lesson dated on or after it: it still asks the owner
            k, nxt, when = c["reached"], c["reached_session"], c["reached_date"]
        elif c["next"] is None:
            row.update({"sessions_so_far": n, "note": f"all {critic.LOOKS_MAX} of its checkpoints are past"})
            rows.append(row)
            continue
        else:
            k, nxt, when = c["next"], c["next_session"], c["next_date"]
        row.update({"sessions_so_far": n, "next_checkpoint": nxt, "checkpoint_no": k, "date": when,
                    "due_in": nxt - n, "soon": nxt - n <= CHECKPOINT_SOON})
        rows.append(row)
    return rows


def unanswered_flags(root: Path | None = None) -> list[dict]:
    """Every lesson whose text starts with "Weekly critic:" and that no later lesson for the same id answers (a lesson
    whose text starts with "Answer:"). Later means further down research/memory/lessons.yaml, which is append only."""
    out = []
    for idea, rows in load_lessons(root).items():
        for i, x in enumerate(rows):
            if str(x.get("text") or "").strip().startswith("Weekly critic:") and not any(
                    str(y.get("text") or "").strip().startswith("Answer:") for y in rows[i + 1:]):
                out.append({"id": idea, **x})
    return out


# ------------------------------------------------------------------ what the commands print (A3)
def _f(x, fmt: str) -> str:
    return "n/a" if x is None else format(x, fmt)


def _key_numbers(r: dict) -> str:
    if r["note"] and r["net"] is None:
        return r["note"]
    parts = [f"net {_f(r['net'], '+.2f')}%/yr",
             f"gross ~{_f(r['gross'], '+.2f')}" + (f" (t ~{r['t_gross']:.1f})" if r["t_gross"] is not None else ""),
             f"at 2x costs {_f(r['net2x'], '+.2f')}",
             f"t {_f(r['t'], '+.2f')}" + (f" vs {r['hurdle']:.1f}" if r["hurdle"] is not None else "")]
    if r["twin_p"] is not None:
        parts.append(f"twins p {r['twin_p']:.3f}")
    elif r["twins_fail"] is not None:
        parts.append("below its median twin" if r["twins_fail"] else "at or above its median twin")
    if r["alpha_t"] is not None:
        parts.append(f"alpha t {r['alpha_t']:+.2f}")
    if r["dsr"] is not None:
        parts.append(f"DSR {r['dsr']:.3f} ({r['n_fam']} trials)")
    parts.append(f"{_f(r['years'], '.1f')} years")
    text = ", ".join(parts)
    if r["near_miss"]:
        text += f"; near miss: {r['near_miss']}"
    if r["note"]:
        text += f" ({r['note']})"
    return text


def _day(stamp) -> str:
    return str(stamp or "")[:10]


def failures_text(cards: list[dict], since: date | None = None, source: str = "") -> str:
    """`qlab memory failures`: the counts (all time), then one line per card (only those decided on or after since)."""
    c = counts(cards)
    lines = [f"PAPER research. Why each failed card failed, read from the research ledger{source} (read only).",
             f"{c['total']} failed cards (REJECTED {c['status']['REJECTED']}, FAILED_FINAL "
             f"{c['status']['FAILED_FINAL']}). Each is judged at the look where it failed and put in the first group, "
             "in a fixed order, whose question it fails.", "",
             "Why they failed (all cards, all time):"]
    lines += [f"  {GROUP_WORDS[g]:38s} {n:3d}" for g, n in c["group"].items()]
    lines += ["Where they failed (all cards, all time):"]
    lines += [f"  {w:38s} {n:3d}" for w, n in c["where"].items()]
    shown = cards if since is None else [r for r in cards if _day(r["decided_at"]) >= since.isoformat()]
    lines.append("")
    if since is None:
        lines.append("Every failed card (% a year over cash; net is after costs, gross before; ~ marks an estimate):")
    else:
        lines.append(f"Cards whose last status change is on or after {since.isoformat()}: {len(shown)} of "
                     f"{c['total']}. The counts above stay all-time.")
    if not shown:
        lines.append("  none")
    for r in shown:
        lines.append(f"  {r['id']:5s} {str(r['family'])[:26]:26s} {r['where']:16s} {r['group_words']:35s} "
                     f"{_key_numbers(r)}")
    return "\n".join(lines) + "\n"


def families_text(rows: list[dict], meanings: dict[str, str] | None, source: str = "") -> str:
    """`qlab memory families`: A2's table, with each family's one-line meaning when families.yaml exists (meanings
    None: the file is not there)."""
    names = list(rows[0]["bars"]) if rows else list(WINDOWS)
    lines = [f"PAPER research. G9's bar for a new card in each family, from the research ledger{source} (read only).",
             f"The smallest yearly Sharpe ratio after costs whose deflated Sharpe ratio reaches "
             f"{gates.DSR_MIN:.2f} once a new card adds its own {NEW_CARD_TRIALS} trials (a baseline and four "
             "neighbours) to its family's count. Normal returns assumed; a longer window lowers the bar.", "",
             f"{'family':26s} {'trials':>6s} {'cards':>5s} | " + " | ".join(f"{n:>10s}" for n in names)
             + " | set by the spread?"]
    for r in rows:
        lines.append(f"{r['family']:26s} {r['trials']:6d} {r['cards']:5d} | "
                     + " | ".join(f"{r['bars'][n]:10.2f}" for n in names)
                     + f" | {'yes' if r['set_by_spread'] else 'no'}")
        if meanings and r["family"] in meanings:
            lines.append(f"    means: {meanings[r['family']]}")
    lines += ["", "\"Set by the spread\": the family's own trials differ more than chance would make them, which "
              "raises its bar above the one its trial count alone would set."]
    if meanings is None:
        lines.append(f"The families' one-line meanings are not shown: {_shown(_shared_file('FAMILIES_FILE'), None)} "
                     "is not there.")
    return "\n".join(lines) + "\n"


def scorecard(con, since: date | None = None, today: date | None = None, root: Path | None = None) -> str:
    """`qlab memory scorecard`: one page of Markdown, in the six sections of BUILD-SPEC.md A3. Each says "none" when
    it is empty. It runs on a ledger with no failed cards and with any of its three files missing."""
    today = today or date.today()
    since = since or today - timedelta(days=7)
    cards = classify(con, root)
    c = counts(cards)
    out = [f"# Scorecard, {today.isoformat()} (PAPER research)", "",
           "Read before choosing what to test. Computed from the research ledger (read only) and the memory's files; "
           "it changes nothing. Numbers are backtest, lockbox or bank results after costs, over cash.", ""]

    out += [f"## Since {since.isoformat()}", ""]
    recent = [r for r in cards if _day(r["decided_at"]) >= since.isoformat()]
    if not recent:
        out.append("none")
    for r in recent:
        out.append(f"- {r['id']} ({r['family']}, {r['status']} {_day(r['decided_at'])}): {r['group_words']}; "
                   f"failed at: {r['where']} ({r['look']})"
                   + (f"; near miss: {r['near_miss']}" if r["near_miss"] else "")
                   + (f"; note: {r['note']}" if r["note"] else ""))

    out += ["", "## All weeks", ""]
    if not cards:
        out.append("none")
    else:
        out += [f"{c['total']} failed cards (REJECTED {c['status']['REJECTED']}, FAILED_FINAL "
                f"{c['status']['FAILED_FINAL']}).", "", "| Why it failed | Cards |", "|---|---|"]
        out += [f"| {GROUP_WORDS[g]} | {n} |" for g, n in c["group"].items()]
        out += ["", "| Where it failed | Cards |", "|---|---|"]
        out += [f"| {w} | {n} |" for w, n in c["where"].items()]

    out += ["", "## G9's bar for a new card", "",
            f"The smallest yearly Sharpe ratio after costs that reaches G9's {gates.DSR_MIN:.2f} once a new card adds "
            f"its {NEW_CARD_TRIALS} trials to its family (normal returns assumed).", "",
            "| Family | Trials | Cards | " + " | ".join(SCORECARD_WINDOWS) + " |",
            "|---|---|---|" + "---|" * len(SCORECARD_WINDOWS)]
    for r in family_bars(con, {n: WINDOWS[n] for n in SCORECARD_WINDOWS}):
        out.append(f"| {r['family']} | {r['trials']} | {r['cards']} | "
                   + " | ".join(f"{r['bars'][n]:.2f}" for n in SCORECARD_WINDOWS) + " |")

    out += ["", "## Ideas the power check refused", ""]
    nj = _shared_file("NOT_JUDGEABLE_FILE", root)
    try:
        refused = refused_ideas(root)
    except Exception as exc:  # noqa: BLE001 - the rest of the page still matters
        refused, out = None, out + [f"{_shown(nj, root)} could not be read ({type(exc).__name__}: {exc})."]
    else:
        if refused is None:
            out.append(f"{_shown(nj, root)} is missing, so no refusals can be shown.")
    if refused is not None:
        new = [e for e in refused if _day(e.get("date")) >= since.isoformat()]
        if not new:
            out.append("none")
        for e in new:
            out.append(f"- {_day(e.get('date'))} {e.get('card')} ({e.get('family')}): p_all {e.get('p_all')}; "
                       f"{e.get('reason')}")
        out += ["", f"{len(new)} since {since.isoformat()}, {len(refused)} in the register in all."]

    out += ["", "## Live checkpoints", ""]
    cp = _shared_file("CHECKPOINTS_FILE", root)
    try:
        bots = checkpoint_rows(today, root)
    except Exception as exc:  # noqa: BLE001 - the rest of the page still matters
        bots, out = None, out + [f"{_shown(cp, root)} could not be read ({type(exc).__name__}: {exc})."]
    else:
        if bots is None:
            out.append(f"{_shown(cp, root)} is missing, so no checkpoint can be shown.")
    if bots is not None:
        if not bots:
            out.append("none")
        else:
            out += [f"A checkpoint only asks the owner to decide; nothing changes by itself. Flagged: within the next "
                    f"{CHECKPOINT_SOON} sessions.", ""]
        for b in bots:
            if b["next_checkpoint"] is None:
                out.append(f"- {b['id']}: {b['note']}")
                continue
            when = b["date"] or "date not known yet"
            if b["due_in"] == 0:
                state = "REACHED today"
            elif b["due_in"] < 0:
                state = (f"REACHED {-b['due_in']} sessions ago; it asks the owner until an `Answer:` lesson for "
                         f"{b['id']} records the decision")
            else:
                state = f"in {b['due_in']} sessions"
            out.append(f"- {b['id']}: {b['sessions_so_far']} sessions so far; checkpoint {b['checkpoint_no']} at "
                       f"session {b['next_checkpoint']}, {when} ({state})" + (" **SOON**" if b["soon"] else "")
                       + (f"; {b['note']}" if b["note"] else ""))

    out += ["", "## Critic flags without an answer", ""]
    flags = unanswered_flags(root)
    if not flags:
        out.append("none")
    for x in flags:
        out.append(f"- {x['id']} ({x.get('date')}, {x.get('source')}): {' '.join(str(x.get('text')).split())}")
    out += ["", 'Answer a flag with `qlab memory lesson ID "Answer: ..." --source ...`.']
    return "\n".join(out) + "\n"


def run_action(args) -> int:
    """`qlab memory failures | families | scorecard` (BUILD-SPEC.md A3). Read only: the ledger is opened with
    mode=ro, and a ledger that is not there is refused without creating anything."""
    path = Path(args.ledger) if getattr(args, "ledger", None) else config.DB_PATH
    source = "" if path == config.DB_PATH else f" at {path}"
    try:
        con = _ro(path)
    except FileNotFoundError as exc:
        print(f"refused: {exc}; nothing was created")
        return 1
    try:
        if args.action == "failures":
            print(failures_text(classify(con), getattr(args, "since", None), source), end="")
        elif args.action == "families":
            try:
                meanings = family_meanings()
            except Exception as exc:  # noqa: BLE001 - the table is still shown
                print(f"{_shown(_shared_file('FAMILIES_FILE'), None)} could not be read ({type(exc).__name__}: {exc})")
                meanings = {}
            print(families_text(family_bars(con), meanings, source), end="")
        else:
            page = scorecard(con, getattr(args, "since", None))
            if getattr(args, "write", None):
                target = Path(args.write)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(page)
                print(f"scorecard written to {target}")
            else:
                print(page, end="")
    except sqlite3.Error as exc:
        print(f"refused: the research ledger at {path} could not be read ({type(exc).__name__}: {exc})")
        return 1
    finally:
        con.close()
    return 0
