"""The long-short stack noise test of card H043 (its section "Coin-flip twin (G3) and the stack noise test"; the build
contract, research/drafts/stack-2/BUILD-CONTRACT.md section 3). PAPER research only. `qlab noise-test --ls-stacks
[--n 200]`.

Why it exists. The card's twin generator (qlab/stocks/ls_twins.py) is new, so before the counted run the gates are
checked on stacks with no edge built exactly in the real stack's pattern (the H042 review's SHOULD FIX 1 and its
Resolution). The card's params.stack_noise_test fixes the setting: 200 chance stacks, 200 twins each, seeds [43, 1]
and [43, 2], at most 5% passing.

What it does.
  - The real stack: the card's baseline params (read from the committed card), its decisions on the one data set
    (LSData, 2016-01-04 to 2021-12-31), S* computed by the stack and equal to the card's first scored session.
  - Chance stack c (c = 0 .. n-1) is the real stack's spell structure filled by the twin generator with
    numpy.random.default_rng([43, 1, c]): the real stack's decision sessions, choice sets, cash periods, spell starts
    and lengths, leg sizes and beta-neutral sizing; random stocks. It reads the real stack's positions only, never a
    return.
  - Each chance stack is run through the stack's own held weights (R5, R7, R9) and the long-short engine at R8's costs
    (qlab/stocks/ls_engine.py), on S* to 2021-12-31, and judged with its own 200 twins (default_rng([43, 2, c, j]),
    drawn from its own spells) through the v2 stock gates that need no card (gates.pre_lockbox_stocks, gates_version
    "v2"): G1 (at least 60 trades from S* to 2021-12-31), G2 (mean after costs above 0), G3 (p of 0.05 or less against
    its twins), G4 (positive at double trading cost and borrow fee) and G5 (the fixed halves both positive, 55% of years
    up, no year above 40% of the profit). A chance stack passes when all five pass. G8 (alpha against SPY) is shown as
    v1 judges it and never counted. At most LIMIT (5%) may pass; otherwise the card waits for the owner.

Each finished chance stack is saved as it ends (research/reports/noise_test_ls_stacks_v2_runs/stack_###.json), so a
stopped run continues where it stopped; saved stacks of another code commit, data, seed or twin count are refused,
never mixed. The run refuses uncommitted research code. The costs use the spreads measured up to 2021 only (the cut
table is kept in the runs folder and is what the data fingerprint hashes). The result is written to
research/reports/noise_test_ls_stacks_v2.json and .md (`official` true only for the card's setting, n = 200), and the
official run records one ledger verdict row (hyp_id NOISE-LS-STACKS-V2, stage noise_test, PASS or FAIL, the summary as
its gates), never trials: chance stacks are not hypotheses. Any other n writes under another name
(noise_test_ls_stacks_v2_n<n>) and never to the ledger. A run that will write its verdict refuses, before any work, a
ledger that is new or holds no earlier trial (stock_runner.check_ledger).

`workers` > 1 scores chance stacks in that many processes at once (each stack's numbers do not depend on it). The
twins of one chance stack are drawn together (ls_twins.twin_decisions_many).
"""
from __future__ import annotations

import json
import os
import time
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .. import config
from ..stocks import ls_twins
from ..stocks.ls_engine import LSCosts, run_ls
from . import cards, gates, ledger, ls_runner, stock_runner
from .runner import PipelineError, _clean

HYP_ID = "NOISE-LS-STACKS-V2"
STAGE = "noise_test"
NAME = "noise_test_ls_stacks_v2"            # = ls_runner.LS_NOISE_REPORT
CARD_ID = "H043"
N_STACKS = 200
N_TWINS = 200
STACK_SEED = (43, 1)
TWIN_SEED = (43, 2)
LIMIT = 0.05
GATES_VERSION = "v2"
READ = ("G1", "G2", "G3", "G4", "G5")        # a chance stack passes when all five pass
REPORTED = ("G8",)                           # shown, never counted
SETTING = {"chance_stacks": N_STACKS, "twins_each": N_TWINS,
           "seeds": {"stacks": list(STACK_SEED), "twins": list(TWIN_SEED)}, "max_pass_share": LIMIT}


def report_name(n: int) -> str:
    """NAME for the card's setting (N_STACKS chance stacks); another name for any other n."""
    return NAME if int(n) == N_STACKS else f"{NAME}_n{int(n)}"


def card_setup(card_id: str = CARD_ID) -> tuple[dict, float, str]:
    """The committed card's baseline params, t hurdle and first scored session. PipelineError if its
    params.stack_noise_test is not the setting this test runs."""
    meta = cards.find(card_id).meta
    params = dict(meta["params"])
    got = params.get("stack_noise_test")
    if not isinstance(got, Mapping) or _clean(dict(got)) != _clean(SETTING):
        raise PipelineError(f"{card_id}: params.stack_noise_test is {got!r}; this test runs {SETTING}")
    span = meta.get("scored_pre_lockbox") or [None]
    return params, float(meta["t_hurdle"]), str(gates._day(span[0]))


@dataclass
class Context:
    """Everything every chance stack shares (built once; sent to each worker)."""
    stack: object
    data: object
    decisions: dict
    plan: ls_twins.Plan
    start: int
    end: int
    first: str
    costs: LSCosts
    t_hurdle: float
    n_twins: int
    code_sha: str
    fingerprint: str


def evidence(res, stress, twins: dict, first: str) -> dict:
    """A chance stack's ev for gates.pre_lockbox_stocks: the gates that need no card (ls_runner.quick_evidence, the
    twins, doubled costs) and the card-only parts empty: no look-ahead test (G0 n/a), no post-publication slice (G6),
    no neighbours (G7), no deflated Sharpe (G9 not read)."""
    ev = ls_runner.quick_evidence(res, first)
    ev["twins"] = {k: v for k, v in twins.items() if k != "twin_means_annual"}
    ev["cost_stress"] = {"mean_excess_annual": float(stress.daily_excess.mean() * config.TRADING_DAYS)}
    ev["leak"] = {"ok": None, "dates_tested": 0, "failures": [], "note": "not run in the noise test"}
    ev["slices"]["post_publication"] = None
    ev["neighbours"] = []
    ev["dsr"] = {"family": float("nan"), "n_family": 0, "lab": float("nan"), "n_lab": 0}
    return ev


def score_stack(c: int, ctx: Context) -> dict:
    """Chance stack c through the gates that need no card: its row."""
    t0 = time.time()
    chance = ls_twins.twin_decisions(ctx.decisions, ctx.data, np.random.default_rng([*STACK_SEED, int(c)]),
                                     ctx.start, ctx.end, ctx.plan)
    nw, dw = ls_runner.held(ctx.stack, ctx.data, chance, ctx.start)
    res = run_ls(nw, dw, ctx.data, ctx.costs, ctx.start, ctx.end)
    stress = run_ls(nw, dw, ctx.data, ctx.costs.scaled(gates.COST_STRESS), ctx.start, ctx.end)
    twins = ls_runner.twin_test(ctx.stack, ctx.data, chance, ctx.start, ctx.end, ctx.costs, res.mean, n=ctx.n_twins,
                                seed=(*TWIN_SEED, int(c)))
    ev = evidence(res, stress, twins, ctx.first)
    g = {x["gate"]: x for x in gates.pre_lockbox_stocks(ev, ctx.t_hurdle, gates_version=GATES_VERSION)}
    shown = {x["gate"]: x for x in gates.pre_lockbox_stocks(ev, ctx.t_hurdle)}     # G8 as v1 judges it, shown only
    passed = {code: g[code]["passed"] is True for code in READ}
    passed.update({code: shown[code]["passed"] is True for code in REPORTED})
    m, sl = ev["metrics"], ev["slices"]
    return _clean({
        "i": int(c), "seed": [*STACK_SEED, int(c)], "twin_seeds": f"[{TWIN_SEED[0]}, {TWIN_SEED[1]}, {int(c)}, j]",
        "first": m["first"], "last": m["last"], "years": m["years"], "trades": m["trades"],
        "mean_excess_annual": m["mean_excess_annual"], "gross_mean_excess_annual": m["gross_mean_excess_annual"],
        "cost_annual": m["cost_annual"], "t_hac": m["t_hac"], "sharpe": m["sharpe"],
        "long_exposure": m["long_exposure"], "short_exposure": m["short_exposure"],
        "mean_at_double_cost": ev["cost_stress"]["mean_excess_annual"], "twin_p": twins["p_value"],
        "twin_mean_annual": twins["twin_mean_annual"], "twin_p95_annual": twins["twin_p95_annual"],
        "first_half": sl["first_half"]["mean_excess_annual"], "second_half": sl["second_half"]["mean_excess_annual"],
        "share_positive_years": m["share_positive_years"], "top_year_share_of_pnl": m["top_year_share_of_pnl"],
        "alpha_annual": m["alpha_annual"], "alpha_t": m["alpha_t"],
        "dropped_spells": int(chance.dropped), "fallback_spells": int(chance.fallback),
        "cash_from_drops": int(chance.cash_from_drops), "twins_dropped_spells": twins["dropped_spells_total"],
        "gates": passed, "gate_values": {code: (g[code] if code in READ else shown[code])["value"]
                                         for code in (*READ, *REPORTED)},
        "passed_all": all(passed[code] for code in READ), "n_twins": int(ctx.n_twins),
        "seconds": round(time.time() - t0, 2)})


_CTX: Context | None = None


def _worker_init(ctx: Context) -> None:
    global _CTX
    _CTX = ctx


def _worker_score(c: int) -> dict:
    return score_stack(c, _CTX)


def _write(path: Path, text: str) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text)
    tmp.replace(path)


def _progress(row: dict, n: int, saved: bool = False) -> str:
    done = [code for code in READ if row["gates"].get(code)]
    mean, p = row.get("mean_excess_annual"), row.get("twin_p")
    return (f"  [{row['i'] + 1}/{n}] chance stack {row['i']}: mean "
            f"{'n/a' if mean is None else format(mean, '+.2%')} a year, twin p {'n/a' if p is None else format(p, '.3f')}"
            f"; passed {', '.join(done) or 'none'}{' (ALL FIVE)' if row.get('passed_all') else ''} "
            f"({row.get('seconds', 0):.0f} s{', saved earlier' if saved else ''})")


def build_context(n_twins: int, parts: Path, code_sha: str) -> Context:
    """The real stack, its data, decisions and plan, the costs (the cut table written into the runs folder)."""
    params, t_hurdle, first = card_setup()
    stack = ls_runner.make_stack(params)
    costs = ls_runner.ls_costs(parts / stock_runner.SPREADS_SNAPSHOT)
    data = ls_runner.load_data(ls_runner.END)
    start, end = ls_runner.window(data, first, ls_runner.END)
    s_star = int(stack.score_start(data))
    if s_star != start:
        raise PipelineError(f"the stack's S* is session {s_star}, but the card's scored_pre_lockbox starts {first}")
    decisions = ls_runner.stack_decisions(stack, data, start)
    pl = ls_twins.plan(decisions, data, start, end)
    fp = ls_runner.data_fingerprint(data, parts / stock_runner.SPREADS_SNAPSHOT)
    return Context(stack, data, decisions, pl, start, end, first, costs, t_hurdle, int(n_twins), code_sha, fp)


def run(n: int = N_STACKS, out_dir: Path | str | None = None, record: bool = True, verbose: bool = True,
        workers: int = 1) -> dict:
    """The long-short stack noise test (module docstring). out_dir (default research/reports) holds the result and the
    saved chance stacks."""
    if int(n) < 1:
        raise PipelineError("the noise test needs at least one chance stack")
    code_sha = cards.code_sha()
    if code_sha.endswith("-dirty") or code_sha.startswith("nogit"):
        raise PipelineError(f"research code has uncommitted changes (or no git): commit it before the noise test "
                            f"({code_sha})")
    name = report_name(n)
    official = name == NAME and N_TWINS == SETTING["twins_each"]
    record = bool(record) and official
    if record:
        stock_runner.check_ledger()              # the verdict must go to the lab's own ledger
    out_dir = Path(out_dir) if out_dir is not None else config.RESEARCH / "reports"
    parts = out_dir / f"{name}_runs"
    parts.mkdir(parents=True, exist_ok=True)
    started = time.time()
    ctx = build_context(N_TWINS, parts, code_sha)
    if verbose:
        print(f"  window {ctx.data.sessions[ctx.start].date()} to {ctx.data.sessions[ctx.end].date()} "
              f"({ctx.end - ctx.start + 1} sessions), {ctx.plan.Q} spells; {N_TWINS} twins a chance stack", flush=True)
    mine = (code_sha, ctx.fingerprint, int(N_TWINS))
    rows: dict[int, dict] = {}
    todo = []
    for c in range(int(n)):
        part = parts / f"stack_{c:03d}.json"
        if part.exists():
            row = json.loads(part.read_text())
            got = (row.get("code_sha"), row.get("data_fingerprint"), row.get("n_twins"))
            if got != mine or row.get("seed") != [*STACK_SEED, c]:
                raise PipelineError(f"{part} was saved under another code commit, data, seed or twin count ({got}): "
                                    f"move {parts} away to start again")
            rows[c] = row
            if verbose:
                print(_progress(row, int(n), saved=True), flush=True)
        else:
            todo.append(c)

    def keep(row: dict) -> None:
        row = {**row, "code_sha": code_sha, "data_fingerprint": ctx.fingerprint}
        _write(parts / f"stack_{int(row['i']):03d}.json", json.dumps(row))
        rows[int(row["i"])] = row
        if verbose:
            print(_progress(row, int(n)), flush=True)

    workers = max(1, int(workers or 1))
    if workers > 1 and len(todo) > 1:
        import multiprocessing as mp
        from concurrent.futures import ProcessPoolExecutor, as_completed
        with ProcessPoolExecutor(max_workers=min(workers, len(todo)), mp_context=mp.get_context("spawn"),
                                 initializer=_worker_init, initargs=(ctx,)) as pool:
            futures = [pool.submit(_worker_score, c) for c in todo]
            for fut in as_completed(futures):
                keep(fut.result())
    else:
        for c in todo:
            keep(score_stack(c, ctx))
    ordered = [rows[c] for c in range(int(n))]
    passed_all = sum(bool(r["passed_all"]) for r in ordered)
    seconds = [float(r.get("seconds") or 0.0) for r in ordered]
    summary = {
        "test": "long-short stack noise test (card H043, 'Coin-flip twin (G3) and the stack noise test')",
        "paper_trading": True, "name": name, "official": official, "card": CARD_ID, "gates_version": GATES_VERSION,
        "n": len(ordered), "n_twins": int(N_TWINS), "gates_read": list(READ), "gates_reported": list(REPORTED),
        "passed_all": int(passed_all), "false_pass_rate": passed_all / len(ordered),
        "pass_rate_by_gate": {code: sum(bool(r["gates"].get(code)) for r in ordered) / len(ordered)
                              for code in (*READ, *REPORTED)},
        "limit": LIMIT, "ok": passed_all / len(ordered) <= LIMIT, "run_at": ledger.now(), "code_sha": code_sha,
        "data_fingerprint": ctx.fingerprint, "t_hurdle": ctx.t_hurdle,
        "window": {"first": str(ctx.data.sessions[ctx.start].date()), "last": str(ctx.data.sessions[ctx.end].date()),
                   "sessions": int(ctx.end - ctx.start + 1)},
        "spells": int(ctx.plan.Q),
        "seeds": f"chance stack c: numpy.random.default_rng([{STACK_SEED[0]}, {STACK_SEED[1]}, c]); its twin j: "
                 f"default_rng([{TWIN_SEED[0]}, {TWIN_SEED[1]}, c, j])",
        "costs": ctx.costs.describe(), "workers": workers,
        "seconds": round(time.time() - started, 1),
        "seconds_per_stack": round(float(np.mean(seconds)), 2) if seconds else None}
    report = {**summary, "rows": ordered}
    out_dir.mkdir(parents=True, exist_ok=True)
    _write(out_dir / f"{name}.json", json.dumps(_clean(report), indent=1))
    _write(out_dir / f"{name}.md", markdown(_clean(report)))
    if record:
        verdict = "PASS" if summary["ok"] else "FAIL"
        con = ledger.connect()
        try:
            last = ledger.latest_verdict(con, HYP_ID, STAGE)
            before = (last or {}).get("gates")
            before = before[0] if isinstance(before, list) and before and isinstance(before[0], dict) else {}
            same = ("code_sha", "n", "data_fingerprint", "passed_all")
            done = last is not None and last["verdict"] == verdict and all(before.get(k) == summary[k] for k in same)
            if not done:                         # running a finished test again records nothing new
                ledger.record_verdict(con, HYP_ID, STAGE, verdict, [_clean(summary)])
        finally:
            con.close()
    return report


def _pct(v, digits: int = 2) -> str:
    return "n/a" if v is None else f"{v:+.{digits}%}"


def _n(v, how: str) -> str:
    return "n/a" if v is None else format(v, how)


def markdown(r: dict) -> str:
    rate = r["false_pass_rate"]
    trial = ([] if r.get("official", True) else
             [f"**Not the calibration:** a trial setting ({r['n']} chance stacks, {r['n_twins']} twins each; the "
              f"calibration is {N_STACKS} and {N_TWINS}). Nothing from it is written to the ledger.", ""])
    w = r.get("window") or {}
    L = ["# The long-short stack noise test (card H043, gates v2)", "", *trial,
         "PAPER research: made-up stacks with no edge, scored on past prices. They check the card's new twin generator "
         "and the gate code before the one counted run; they are not hypotheses and are not counted as trials.", "",
         f"{r['n']} chance stacks, each the real stack's spell structure ({r.get('spells')} spells: its decision dates, "
         "choice sets, cash periods, holding lengths, leg sizes and beta-neutral sizing) filled with random stocks by "
         "the twin generator; each run through the stack's held weights and the long-short engine at the card's costs "
         f"(trading, borrow fee, no interest on short proceeds), scored {w.get('first', '?')} to {w.get('last', '?')}, "
         f"and judged against {r['n_twins']} twins of its own. Seeds: {r.get('seeds')}. Code {r['code_sha']}, data "
         f"{r['data_fingerprint']}.", "",
         "## Result", "",
         f"**{r['passed_all']} of {r['n']} chance stacks passed all five gates read ({rate:.1%}); the limit is "
         f"{r['limit']:.0%}: {'ok' if r['ok'] else 'NOT ok: the card waits for the owner'}.**", "",
         "| Gate | Share of chance stacks that passed it |", "|---|---|"]
    names = {"G1": "Enough trades (stocks)", "G2": "Positive after costs (v2)", "G3": "Beats its coin-flip twins",
             "G4": "Survives doubled trading costs and borrow fee", "G5": "Stable through time (stocks)",
             "G8": "Alpha against SPY (shown, not counted)"}
    for code in (*r["gates_read"], *r.get("gates_reported", [])):
        L.append(f"| {code} {names.get(code, '')} | {r['pass_rate_by_gate'][code]:.1%} |")
    L += ["", f"Time: {r.get('seconds')} s in all, {r.get('seconds_per_stack')} s a chance stack "
              f"({r.get('workers')} process(es)).", "",
          "## The chance stacks", "",
          "| Stack | Trades | After costs | Before costs | Double cost | Twin p | Halves | Years up | Top year | "
          "Gates passed |", "|---|---|---|---|---|---|---|---|---|---|"]
    for row in r["rows"]:
        done = [code for code in r["gates_read"] if row["gates"].get(code)]
        L.append(f"| {row['i']} | {row.get('trades')} | {_pct(row.get('mean_excess_annual'))} | "
                 f"{_pct(row.get('gross_mean_excess_annual'))} | {_pct(row.get('mean_at_double_cost'))} | "
                 f"{_n(row.get('twin_p'), '.3f')} | {_pct(row.get('first_half'))}, {_pct(row.get('second_half'))} | "
                 f"{_n(row.get('share_positive_years'), '.0%')} | {_n(row.get('top_year_share_of_pnl'), '.0%')} | "
                 f"{', '.join(done) or 'none'}{' (all five)' if row.get('passed_all') else ''} |")
    return "\n".join(L) + "\n"


def default_workers() -> int:
    """A suggestion for `workers` on this Mac: half its cores, at most four."""
    return max(1, min(4, (os.cpu_count() or 2) // 2))
