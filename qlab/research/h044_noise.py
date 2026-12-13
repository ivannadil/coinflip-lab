"""The noise test of card H044 (its section "Coin-flip twin (G3) and this card's noise test"; the build contract,
research/drafts/stack-3/BUILD-CONTRACT.md section 2). PAPER research only. `qlab noise-test --h044 [--n 200]`.

Why it exists. The card holds five equity funds for the same six calendar months every year. Before its one counted
run, rules of exactly that shape with no edge (the same funds, window, costs and gates, at random phases of the year)
are pushed through the gates, to check that the gates are not too easy for this shape. If more than 5% of them pass,
the counted run does not happen and the owner is told (runner.check_h044_noise holds `qlab research run H044` until
this test's official result says ok).

What it does.
  - The setup is the card's own: its baseline strategy (runner.make_strategy) and window (runner.scored_panel with the
    card's benchmarks, cut at config.VALIDATION_END: 2001-08-27 to 2021-12-31 on the lab's data), costs CostModel(),
    and the lab's time-shift twins (stats.shift_twins with n_twins, seed 3: the twins runner.twins draws for the counted
    run).
  - Chance rule c (c = 0 .. n-1) is chance_weights(panel, funds, c). The years are cut into blocks of twelve calendar
    months running November to October; block 0 starts with the first November that has a session in the panel. One
    offset o_b a block, uniform on 0..6, comes from numpy.random.default_rng([44, c]) with rng.integers(0, 7), drawn in
    block order for every block that has a session in the panel (a last block cut at the window's end included). In
    block b the rule holds the funds (1/n each, night and day) on every session whose block month is o_b to o_b + 5
    (block month 0 is November, 6 is May, 11 is October), and nothing on any other session, nor before the first
    November. It reads the calendar only, never a return.
  - Each chance rule is judged as the fund runner judges a card. Its evidence is assembled with the runner's own
    helpers, called as run_prelock calls them (runner.evaluate for the metrics and sr_daily, the run at doubled costs,
    runner._slice_metrics for the development and validation periods, stats.dsr), and goes through
    gates.pre_lockbox_funds(ev, t_hurdle, gates_version="v2"). Six gates are read: G1 (60 trades and 10 years), G2 (v2:
    a mean above 0 after costs), G3 (twin p at most 0.05), G4 (a mean above 0 at doubled costs), G5 (the fund G5) and G9
    (deflated Sharpe ratio at least 0.95 in the card's family). G9 reads the ledger read-only: fam = the sr_daily of
    every non-lockbox trial in the card's family (calendar_behavioural), n_family = their count plus CARD_TRIALS (5: the
    card's baseline and four neighbours, which its counted run adds to the family before G9 is read). G0, G6, G7 and G8
    need the card itself or are not deciding under v2; they are not read.
  - A chance rule passes when all six pass. The test passes (ok) when the share that passes is at most LIMIT (5%).

Output. A dict (and research/reports/<name>.json and .md): n, n_twins, the share of chance rules passing each gate
(share_by_gate; pass_rate_by_gate holds the same, under the name the lab's other noise reports use), passed_all,
share_all (also as false_pass_rate), limit, ok, official, run_at, code_sha, data_fingerprint, name, the setup, and rows:
one row a chance rule, holding its offsets and its gate passes, never a gate's value or any other number of it (card
H044, Amendment 2 item 2: the values of 200 rules, one block in seven of which is the card's own months, would give away
the card's own result before its counted run; `judge` gives the full gate rows to tests). Official means n = 200 and
n_twins = 2,000 (N_RULES, N_TWINS) and a run that records (Amendment 1 item 5): name NAME and one ledger verdict row
(hyp_id NOISE-H044, stage noise_test, PASS or FAIL, the summary as its gates), recorded before the files are written
(Amendment 2 item 3), never a trial: chance rules are not hypotheses, so they must not change the trial counts G9 reads.
Running a finished official test again records nothing new. The official setting without recording writes
noise_test_h044_unrecorded; any other setting writes noise_test_h044_n<n>_t<n_twins>; neither writes to the ledger.

Refusals (runner.PipelineError, before any work): always, a card H044 that is missing, not in CARD status or not a
halloween_funds card; when the run would record, also an uncommitted card, uncommitted research code (as ls_noise
refuses it) or a ledger that is new or holds no earlier trial (stock_runner.check_ledger: run it from the lab's own
folder).

Stopping and resuming. On committed code, each finished chance rule is saved as it ends (<out_dir>/<name>_runs/
rule_###.json), so a stopped run continues where it stopped; a saved rule of another code commit, data, twin count,
ledger family or seed is refused, never mixed. Runs on uncommitted code save and reuse nothing.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .. import config
from ..backtest import stats
from ..backtest.engine import CostModel, run_backtest
from ..data import store
from ..data.panel import Panel
from ..strategies import stack3
from . import cards, gates, ledger, runner, stock_runner
from .runner import PipelineError

HYP_ID = "NOISE-H044"
STAGE = "noise_test"
NAME = "noise_test_h044"                # = runner.H044_NOISE_REPORT
CARD_ID = "H044"
UNRECORDED = f"{NAME}_unrecorded"      # the official setting run without its ledger row (Amendment 1 item 5)
N_RULES = 200
N_TWINS = 2000
LIMIT = 0.05
STRATEGY = "halloween_funds"            # = stack3.HalloweenFunds.name = runner.H044_STRATEGY
GATES_VERSION = "v2"
READ = ("G1", "G2", "G3", "G4", "G5", "G9")     # a chance rule passes when all six pass
SEED = 44                               # chance rule c: numpy.random.default_rng([SEED, c])
OFFSETS = 7                             # o_b uniform on 0..6: rng.integers(0, OFFSETS)
HOLD_MONTHS = 6                         # block months o_b .. o_b + 5
BLOCK_START_MONTH = 11                  # blocks run November to October
TWIN_SEED = 3                           # the card's twin (stats.shift_twins, seed 3), as runner.twins draws it
CARD_TRIALS = 5                         # the card's own trials at its counted run: the baseline and four neighbours


def report_name(n: int, n_twins: int) -> str:
    """NAME for the official setting (N_RULES chance rules, N_TWINS twins each); another name for any other."""
    n, n_twins = int(n), int(n_twins)
    return NAME if (n, n_twins) == (N_RULES, N_TWINS) else f"{NAME}_n{n}_t{n_twins}"


# ====================================================================================================== chance rules
def _dates(sessions) -> pd.DatetimeIndex:
    idx = pd.DatetimeIndex(sessions)
    return idx.tz_localize(None) if idx.tz is not None else idx     # wall dates, as stack3.session_months reads them


def blocks(sessions) -> tuple[np.ndarray, np.ndarray]:
    """For each session: its block (0, 1, ...) and its month in the block (0 = November, 1 = December, ..., 6 = May, ...,
    11 = October). Block 0 starts with the first November that has a session; a session before it (and every session
    of a panel with no November) gets -1 in both."""
    d = _dates(sessions)
    years, months = np.asarray(d.year, dtype=int), np.asarray(d.month, dtype=int)
    block = np.full(len(d), -1, dtype=int)
    month = np.full(len(d), -1, dtype=int)
    nov = months == BLOCK_START_MONTH
    if nov.any():
        k = (years - int(years[nov].min())) * 12 + (months - BLOCK_START_MONTH)    # months since block 0 began
        on = k >= 0
        block[on], month[on] = k[on] // 12, k[on] % 12
    return block, month


def _rule_index(c) -> int:
    if isinstance(c, (bool, np.bool_)) or not isinstance(c, (int, np.integer)) or c < 0:
        raise ValueError(f"a chance rule is a whole number from 0, not {c!r}")
    return int(c)


def chance_offsets(sessions, c) -> dict[int, int]:
    """Chance rule c's offset o_b for every block that has a session, in block order: rng =
    numpy.random.default_rng([44, c]), then o_b = rng.integers(0, 7) block by block (a cut last block included; a block
    with no session draws nothing)."""
    block, _ = blocks(sessions)
    rng = np.random.default_rng([SEED, _rule_index(c)])
    return {int(b): int(rng.integers(0, OFFSETS)) for b in np.unique(block[block >= 0])}


def chance_weights(panel: Panel, funds, c) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(w_night, w_day) of chance rule c, as HalloweenFunds gives them (frames indexed by panel.sessions, one column a
    fund): 1/n in every fund on each session whose block month is o_b to o_b + 5 in its block b, 0 on every other
    session and on every session before the first November (module docstring)."""
    funds = stack3.check_funds(funds)
    block, month = blocks(panel.sessions)
    held = np.zeros(len(block), dtype=bool)
    for b, o in chance_offsets(panel.sessions, c).items():
        held |= (block == b) & (month >= o) & (month <= o + HOLD_MONTHS - 1)
    return stack3.held_frames(panel.sessions, funds, held)


class ChanceRule:
    """Chance rule c as a strategy for the runner's helpers (runner.evaluate reads weights(panel) only)."""

    near_close_proxy = False

    def __init__(self, funds, c):
        self.funds, self.c = stack3.check_funds(funds), _rule_index(c)
        self.name = f"h044_chance_rule_{self.c}"
        self.params = {"funds": list(self.funds), "seed": [SEED, self.c]}

    @property
    def symbols(self) -> list[str]:
        return list(self.funds)

    def weights(self, panel: Panel) -> tuple[pd.DataFrame, pd.DataFrame]:
        return chance_weights(panel, self.funds, self.c)


# ====================================================================================================== G9's family
@dataclass
class Family:
    """G9's inputs from the ledger: the sr_daily of every non-lockbox trial in the card's family, their count and the
    count of every non-lockbox trial in the lab, each before the card's own CARD_TRIALS are added."""
    name: str
    sharpes: list
    trials: int
    lab_trials: int
    ledger: str

    @property
    def n_family(self) -> int:
        return self.trials + CARD_TRIALS

    @property
    def n_lab(self) -> int:
        return self.lab_trials + CARD_TRIALS

    def describe(self) -> dict:
        digest = hashlib.sha256(json.dumps([float(x) for x in self.sharpes]).encode()).hexdigest()[:12]
        return {"family": self.name, "trials_in_ledger": self.trials, "with_sr_daily": len(self.sharpes),
                "card_trials": CARD_TRIALS, "n_family": self.n_family, "n_lab": self.n_lab,
                "sharpes_digest": digest, "ledger": self.ledger}


def family_trials(family: str) -> Family:
    """The card's family as the ledger holds it, read-only (it never creates or changes a ledger): the same rows
    run_prelock reads (ledger.family_trials, ledger.count_trials). A ledger that does not exist, or holds no trial
    table, reads as no trial."""
    path = Path(config.DB_PATH)
    if not path.exists():
        return Family(family, [], 0, 0, f"{path} (none: read as no trial)")
    try:
        con = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
        try:
            rows = ledger.family_trials(con, family)
            trials, lab = ledger.count_trials(con, family), ledger.count_trials(con)
        finally:
            con.close()
    except sqlite3.Error as exc:
        if "no such table" not in str(exc):          # locked, or not a ledger at all: say so, do not guess
            raise PipelineError(f"cannot read the ledger {path} for G9's family ({exc})") from exc
        rows, trials, lab = [], 0, 0
    sharpes = [float(t["sr_daily"]) for t in rows if t.get("sr_daily") is not None]
    return Family(family, sharpes, int(trials), int(lab), str(path))


# ====================================================================================================== one chance rule
@dataclass
class Context:
    """What every chance rule shares (built once)."""
    funds: list
    panel: Panel
    benchmarks: list
    costs: CostModel
    t_hurdle: float
    n_twins: int
    family: Family


def evidence(strategy, ctx: Context) -> dict:
    """A chance rule's ev for gates.pre_lockbox_funds, assembled as the fund runner assembles a card's (runner.evaluate
    and run_prelock): the metrics and sr_daily (runner.evaluate, full=False), the time-shift twins (stats.shift_twins,
    n_twins, seed 3, labelled and blanked as runner.twins does), the mean at doubled costs, the development and
    validation slices (runner._slice_metrics) and the deflated Sharpe ratio in the card's family (stats.dsr). The parts
    only a card has are empty: no look-ahead test (G0), no post-publication slice (G6), no neighbours (G7), no alpha (G8:
    reported only under v2); none of them is read."""
    ev, res = runner.evaluate(strategy, ctx.panel, ctx.benchmarks, "shift", ctx.costs, full=False)
    wn, wd = strategy.weights(ctx.panel)
    stress = run_backtest(wn, wd, ctx.panel, ctx.costs.scaled(gates.COST_STRESS))
    tw = stats.shift_twins(res.W, res.X, res.cost, n=ctx.n_twins, seed=TWIN_SEED)
    tw["kind"] = "same trades, shifted in time"
    if not tw.get("applicable"):
        tw.update({"p_value": float("nan"), "percentile": float("nan")})
    x = res.daily_excess.to_numpy()
    after_dev = pd.Timestamp(config.DISCOVERY_END) + pd.Timedelta(days=1)
    fam = ctx.family
    ev.update({
        "leak": {"ok": None, "dates_tested": 0, "failures": [], "note": "not read in the noise test (G0 is the card's)"},
        "twins": tw,
        "cost_stress": {"mean_excess_annual": float(stress.daily_excess.mean() * config.TRADING_DAYS),
                        "sharpe": stats.sharpe(stress.daily_excess.to_numpy())},
        "alpha": {"alpha_annual": float("nan"), "alpha_t": float("nan"), "betas": [],
                  "note": "not computed in the noise test (G8 is reported only under v2)"},
        "slices": {"development": runner._slice_metrics(res, ctx.costs, None, config.DISCOVERY_END),
                   "validation": runner._slice_metrics(res, ctx.costs, after_dev, config.VALIDATION_END),
                   "post_publication": None},
        "neighbours": [],
        "dsr": {"family": stats.dsr(x, fam.n_family, fam.sharpes), "n_family": fam.n_family,
                "lab": stats.dsr(x, fam.n_lab, None), "n_lab": fam.n_lab},
    })
    return ev


def judge(c: int, ctx: Context) -> tuple[dict, int]:
    """Chance rule c's six gate rows as gates.pre_lockbox_funds gives them (values included) and the engine's count of
    zeroed weights. For tests and checks only: the noise test keeps only each gate's pass or fail (card H044,
    Amendment 2 item 2), because the values of 200 rules, one block in seven of which is the card's own months, would
    give away the card's own result before its counted run."""
    rule = ChanceRule(ctx.funds, c)
    ev = evidence(rule, ctx)
    g = {x["gate"]: x for x in gates.pre_lockbox_funds(ev, ctx.t_hurdle, gates_version=GATES_VERSION)}
    return {code: g[code] for code in READ}, int(ev["zeroed_weights"])


def score_rule(c: int, ctx: Context) -> dict:
    """Chance rule c through the six gates read: its row (offsets and gate passes; never a gate's value, Amendment 2)."""
    t0 = time.time()
    c = _rule_index(c)
    g, zeroed = judge(c, ctx)
    passed = {code: g[code]["passed"] is True for code in READ}
    return runner._clean({
        "c": c, "seed": [SEED, c], "offsets": list(chance_offsets(ctx.panel.sessions, c).values()),
        "gates": passed, "passed_all": all(passed.values()), "zeroed_weights": zeroed,
        "seconds": round(time.time() - t0, 2)})


# ====================================================================================================== the run
def _count(what: str, v) -> int:
    if isinstance(v, (bool, np.bool_)) or not isinstance(v, (int, np.integer)) or v < 1:
        raise PipelineError(f"the noise test needs {what} to be a whole number of at least 1, not {v!r}")
    return int(v)


def _write(path: Path, text: str) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text)
    tmp.replace(path)


def _progress(row: dict, n: int, saved: bool = False) -> str:
    done = [code for code in READ if row["gates"].get(code)]
    return (f"  [{row['c'] + 1}/{n}] chance rule {row['c']} (offsets {' '.join(str(o) for o in row['offsets'])}): "
            f"passed {', '.join(done) or 'none'}{' (ALL SIX)' if row.get('passed_all') else ''}"
            f"{' (saved earlier)' if saved else ''}")


def card_setup() -> cards.Card:
    """Card H044, refused (PipelineError) when it is missing, not in CARD status or not a halloween_funds card."""
    try:
        card = cards.find(CARD_ID)
    except KeyError as exc:
        raise PipelineError(f"no card {CARD_ID}: its noise test has nothing to test") from exc
    if not card.runnable:
        raise PipelineError(f"{CARD_ID} is {card.meta.get('status')}: its noise test runs only for a card in CARD "
                            "status")
    if card.meta.get("strategy") != STRATEGY:
        raise PipelineError(f"{CARD_ID}'s strategy is {card.meta.get('strategy')!r}: this noise test is built for "
                            f"{STRATEGY!r}")
    return card


def run(n: int = N_RULES, n_twins: int = N_TWINS, record: bool = True, out_dir: Path | str | None = None,
        verbose: bool = True) -> dict:
    """The noise test of card H044 (module docstring): chance rules c = 0 .. n-1, each beside n_twins time-shift twins.
    out_dir (default research/reports) holds the result and, on committed code, the saved chance rules."""
    n, n_twins = _count("n", n), _count("n_twins", n_twins)
    name = report_name(n, n_twins)
    # Card H044, Amendment 1 item 5: only a run that records its ledger verdict row writes the official file
    # (noise_test_h044.json, the one the counted run waits for); the official setting without recording is named
    # UNRECORDED and is not official.
    official = name == NAME and bool(record)
    if name == NAME and not official:
        name = UNRECORDED
    record = official
    card = card_setup()
    code_sha = cards.code_sha()
    pinned = not (code_sha.endswith("-dirty") or code_sha.startswith("nogit"))
    if record:
        if not pinned:
            raise PipelineError(f"research code has uncommitted changes (or no git): commit it before the noise test "
                                f"({code_sha})")
        if not cards.is_committed(card.path):
            raise PipelineError(f"{CARD_ID}: commit the card before its noise test (the commit proves the rules came "
                                "first)")
        stock_runner.check_ledger()              # the verdict must go to the lab's own ledger
    started = time.time()
    meta = card.meta
    strategy = runner.make_strategy(card)
    benchmarks = list(meta.get("benchmarks") or strategy.symbols)
    strategy, panel = runner.scored_panel(strategy, benchmarks, config.VALIDATION_END)
    funds = list(strategy.symbols)
    t_hurdle = float(meta.get("t_hurdle") or gates.T_REPLICATION)    # shown in G2's value only: v2 has no t-hurdle
    fingerprint = store.dataset_fingerprint(sorted(set(strategy.symbols) | set(benchmarks)) + ["VIX", "^IRX"])
    family = family_trials(str(meta["family"]))
    ctx = Context(funds, panel, benchmarks, CostModel(), t_hurdle, n_twins, family)
    setup = {"code_sha": code_sha, "data_fingerprint": fingerprint, "n_twins": n_twins, "family": family.describe()}
    out_dir = Path(out_dir) if out_dir is not None else config.RESEARCH / "reports"
    parts = out_dir / f"{name}_runs"
    if verbose:
        print(f"  window {panel.sessions[0].date()} to {panel.sessions[-1].date()} ({len(panel.sessions)} sessions), "
              f"funds {', '.join(funds)}; {n_twins} twins a chance rule; G9 in {family.name} with "
              f"{family.n_family} trials", flush=True)
    rows: dict[int, dict] = {}
    todo = []
    for c in range(n):
        part = parts / f"rule_{c:03d}.json"
        if pinned and part.exists():
            row = json.loads(part.read_text())
            if row.get("setup") != runner._clean(setup) or row.get("seed") != [SEED, c]:
                raise PipelineError(f"{part} was saved under another code commit, data, twin count, ledger family or "
                                    f"seed: move {parts} away to start again")
            rows[c] = row
            if verbose:
                print(_progress(row, n, saved=True), flush=True)
        else:
            todo.append(c)
    if pinned and todo:
        parts.mkdir(parents=True, exist_ok=True)
    for c in todo:
        row = {**score_rule(c, ctx), "setup": runner._clean(setup)}
        if pinned:
            _write(parts / f"rule_{c:03d}.json", json.dumps(row))
        rows[c] = row
        if verbose:
            print(_progress(row, n), flush=True)
    ordered = [{k: v for k, v in rows[c].items() if k != "setup"} for c in range(n)]    # the setup is the summary's
    passed_all = sum(bool(r["passed_all"]) for r in ordered)
    share = {code: sum(bool(r["gates"].get(code)) for r in ordered) / n for code in READ}
    seconds = [float(r.get("seconds") or 0.0) for r in ordered]
    summary = {
        "test": "the noise test of card H044 (its section 'Coin-flip twin (G3) and this card's noise test')",
        "paper_trading": True, "name": name, "official": official, "card": CARD_ID, "hyp_id": HYP_ID,
        "gates_version": GATES_VERSION, "n": n, "n_twins": n_twins, "gates_read": list(READ),
        "share_by_gate": share, "pass_rate_by_gate": dict(share),
        "passed_all": int(passed_all), "share_all": passed_all / n, "false_pass_rate": passed_all / n,
        "limit": LIMIT, "ok": passed_all / n <= LIMIT, "run_at": ledger.now(), "code_sha": code_sha,
        "data_fingerprint": fingerprint, "t_hurdle": t_hurdle, "funds": funds, "benchmarks": benchmarks,
        "window": {"first": str(panel.sessions[0].date()), "last": str(panel.sessions[-1].date()),
                   "sessions": int(len(panel.sessions))},
        "g9_family": family.describe(),
        "seeds": f"chance rule c: numpy.random.default_rng([{SEED}, c]), then integers(0, {OFFSETS}) once a block in "
                 f"block order; twins: stats.shift_twins(n={n_twins}, seed={TWIN_SEED}) for every rule",
        "costs": "engine.CostModel(): 1.5 bp per side for each fund, doubled for G4",
        "zeroed_weights": int(sum(int(r.get("zeroed_weights") or 0) for r in ordered)),
        "seconds": round(time.time() - started, 1),
        "seconds_per_rule": round(float(np.mean(seconds)), 3) if seconds else None}
    report = {**summary, "rows": ordered}
    # Card H044, Amendment 2 item 3: the ledger verdict row is recorded before the files are written, so the file the
    # counted run waits for (noise_test_h044.json) never stands without its row.
    if record:
        verdict = "PASS" if summary["ok"] else "FAIL"
        con = ledger.connect()
        try:
            last = ledger.latest_verdict(con, HYP_ID, STAGE)
            before = (last or {}).get("gates")
            before = before[0] if isinstance(before, list) and before and isinstance(before[0], dict) else {}
            same = ("code_sha", "n", "n_twins", "data_fingerprint", "passed_all")
            done = last is not None and last["verdict"] == verdict and all(before.get(k) == summary[k] for k in same)
            if not done:                         # running a finished test again records nothing new
                ledger.record_verdict(con, HYP_ID, STAGE, verdict, [runner._clean(summary)])
        finally:
            con.close()
    out_dir.mkdir(parents=True, exist_ok=True)
    _write(out_dir / f"{name}.json", json.dumps(runner._clean(report), indent=1))
    _write(out_dir / f"{name}.md", markdown(runner._clean(report)))
    return report


# ====================================================================================================== the page
NAMES = {"G1": "Enough history (60 trades, 10 years)", "G2": "Positive after costs (v2)",
         "G3": "Beats its coin-flip twins", "G4": "Survives doubled costs", "G5": "Stable through time",
         "G9": "Deflated Sharpe ratio in the card's family"}


def markdown(r: dict) -> str:
    if r.get("official", True):
        trial = []
    elif r.get("name") == UNRECORDED:
        trial = [f"**Not the official run:** the official setting ({r['n']} chance rules, {r['n_twins']} twins each) "
                 "run without recording its ledger row, so the counted run does not accept it (card H044, Amendment "
                 "1). Nothing from it is written to the ledger.", ""]
    else:
        trial = [f"**Not the official run:** a trial setting ({r['n']} chance rules, {r['n_twins']} twins each; the "
                 f"official run is {N_RULES} and {N_TWINS}). Nothing from it is written to the ledger.", ""]
    w, fam = r.get("window") or {}, r.get("g9_family") or {}
    funds = r.get("funds") or []
    L = ["# The noise test of card H044 (gates v2)", "", *trial,
         "PAPER research: made-up rules with no edge, built in this card's shape and scored on past prices. They check "
         "that the gates are not too easy for a rule that holds the same funds for six calendar months a year, before "
         "the card's one counted run. They are not hypotheses and are not counted as trials; the card's own result is "
         "not computed here.", "",
         f"{r['n']} chance rules. Each cuts the years into twelve-month blocks running November to October (block 0 "
         f"starts at the window's first November) and in every block holds {', '.join(funds)} (1/{len(funds)} each, "
         "night and day) for six consecutive calendar months, starting at a month from November (0) to May (6) drawn "
         f"afresh for every block; nothing is held before the first November. Seeds: {r.get('seeds')}. Scored "
         f"{w.get('first', '?')} to {w.get('last', '?')} ({w.get('sessions', '?')} sessions) at the card's costs "
         f"({r.get('costs')}). G9 is counted in the card's family, {fam.get('family')}: {fam.get('trials_in_ledger')} "
         f"earlier trials in the ledger plus the card's {fam.get('card_trials')} = {fam.get('n_family')}. Gates "
         f"{r['gates_version']}. Code {r['code_sha']}, data {r['data_fingerprint']}.", "",
         "## Result", "",
         f"**{r['passed_all']} of {r['n']} chance rules passed all six gates read ({', '.join(r['gates_read'])}) "
         f"({r['share_all']:.1%}); the limit is {r['limit']:.0%}: "
         f"{'ok' if r['ok'] else 'NOT ok: the counted run does not happen, and the owner is told'}.**", "",
         "| Gate | Share of chance rules that passed it |", "|---|---|"]
    for code in r["gates_read"]:
        L.append(f"| {code} {NAMES.get(code, '')} | {r['share_by_gate'][code]:.1%} |")
    L += ["", f"Weights the engine had to zero for missing data, over every chance rule: {r.get('zeroed_weights')}.",
          f"Time: {r.get('seconds')} s in all, {r.get('seconds_per_rule')} s a chance rule.", "",
          "## The chance rules", "",
          "| Rule | Offsets, block by block (0 = November ... 6 = May) | Gates passed |", "|---|---|---|"]
    for row in r["rows"]:
        done = [code for code in r["gates_read"] if row["gates"].get(code)]
        L.append(f"| {row['c']} | {' '.join(str(o) for o in row['offsets'])} | "
                 f"{', '.join(done) or 'none'}{' (all six)' if row.get('passed_all') else ''} |")
    return "\n".join(L) + "\n"
