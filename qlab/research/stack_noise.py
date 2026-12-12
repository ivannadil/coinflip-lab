"""The stack noise test (research/drafts/stack-1/RULES-V2.md, item 9): rules v2's gates calibrated on stacks with no
edge, built exactly as Stack 1 (card H042) is built. Paper research only. `qlab noise-test --stacks [--n 200]`.

Every stack is H042's baseline (the card's params, read from the committed card): the same eleven sleeves, shares,
funds, decision dates, band, costs and scored window (S* to 2021-12-31, with the stored history before it), with
every sleeve's timing replaced by chance (CrossAssetStack.chance_stack):
  - each monthly sleeve (XA01, XA02, XA03, XA05, XA08, XA09, XA11, XA14, XA23) holds the card's own decisions,
    rolled in time by an independent random number of month-ends, at least 24 each way (stack1.shift_decisions);
  - each calendar sleeve (XA15, XA20) holds the card's pattern shifted by a random whole number of sessions (1 to
    252).
So each sleeve keeps the card's holding sizes, how much of the time it is invested, how long it keeps a choice and
how much it trades, and loses only its timing. (Changed on 2026-12-12, before the first official run, on the build
review's SHOULD FIX 1: the first version drew fresh coin flips and random scores every month, which held the timers
half the time and traded half as much again as the card, leaning the test toward passing.) The generator reads the
card's positions only, never a return. Stack i draws from settings()[i]["seed"]: numpy.random.default_rng(0),
integers(0, 10**9), stack by stack, fixed before the run.

Each stack is judged as H042's counted run judges the card, on one shared panel (runner.scored_panel): costs
CostModel() (R8), the generic time-shift twins (runner.twins, kind "shift", 2,000 twins, seed i), doubled costs,
alpha against the card's benchmarks (SPY, IEF), the development and validation slices. Its evidence goes through
gates v2 as the rules-v2 branch provides them (v2_gates: gates.pre_lockbox_funds(ev, t_hurdle, gates_version="v2"),
or gates.pre_lockbox with that keyword). A stack passes when G1, G2, G3, G4 and G5 all pass; G8 is reported, as v1
judges it (v2 makes it report-only), and never counted. No more than 5% may pass.

Each finished stack is saved as it ends (research/reports/noise_test_stacks_v2_runs/), so a stopped run continues
where it stopped; saved stacks of another code commit, seed or data are refused, never mixed. The run refuses
uncommitted research code and a gates module without gates_version. The result is written to
research/reports/noise_test_stacks_v2.json and .md and recorded in the ledger as one verdict row (hyp_id
NOISE-STACKS-V2, stage noise_test, PASS or FAIL, the summary as its gates), never as trials: these stacks are not
hypotheses, so they must not change the trial counts G9 uses. Any n other than 200 writes under another name
(noise_test_stacks_v2_n<n>) and never to the ledger. A run that will write its verdict refuses, before any work, a
ledger that is new or holds no earlier trial (stock_runner.check_ledger: run it from the lab's own folder).
"""
from __future__ import annotations

import inspect
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from .. import config
from ..backtest import metrics, stats
from ..backtest.engine import CostModel, run_backtest
from ..data import store
from ..strategies.stack1 import CARD_ID, CrossAssetStack
from . import cards, gates, ledger, runner
from .runner import PipelineError

HYP_ID = "NOISE-STACKS-V2"
STAGE = "noise_test"
NAME = "noise_test_stacks_v2"
N_STACKS = 200
SETTINGS_SEED = 0
GATES_VERSION = "v2"
READ = ("G1", "G2", "G3", "G4", "G5")        # a stack passes when all five pass
REPORTED = ("G8",)                           # reported, not read (v2)
LIMIT = 0.05


def report_name(n: int) -> str:
    """NAME for the approved setting (200 stacks); another name for any other n."""
    return NAME if int(n) == N_STACKS else f"{NAME}_n{int(n)}"


def settings(n: int = N_STACKS, seed: int = SETTINGS_SEED) -> list[dict]:
    """The stacks' chance seeds, fixed before the run. The first k of any n are the same."""
    rng = np.random.default_rng(seed)
    return [{"i": i, "seed": int(rng.integers(0, 10 ** 9))} for i in range(int(n))]


def card_setup(card_id: str = CARD_ID) -> tuple[dict, list[str], float]:
    """H042's baseline params, benchmarks and t hurdle, from the committed card."""
    meta = cards.find(card_id).meta
    return dict(meta["params"]), list(meta.get("benchmarks") or []), float(meta["t_hurdle"])


def v2_gates():
    """The fund gates as gates v2 judges them, from the rules-v2 branch: gates.pre_lockbox_funds(ev, t_hurdle,
    gates_version=...) (its entry point), or gates.pre_lockbox if that is the function taking gates_version.
    PipelineError when neither does (this branch before it sits on rules-v2)."""
    for name in ("pre_lockbox_funds", "pre_lockbox"):
        fn = getattr(gates, name, None)
        if fn is not None and "gates_version" in inspect.signature(fn).parameters:
            return fn
    raise PipelineError("no gate function takes gates_version: the stack noise test judges by gates v2, which the "
                        "rules-v2 branch adds (rebase onto it first)")


def stack_evidence(view, window, benchmarks: list[str], bench_excess: np.ndarray, costs: CostModel,
                   twin_seed: int) -> dict:
    """A no-edge stack's ev for gates.pre_lockbox, assembled as runner.evaluate does for a card: metrics, the shift
    twins, doubled costs, alpha and the two slices. The card-only parts are empty: no look-ahead test (G0 n/a), no
    post-publication slice (G6 n/a), no neighbours (G7 n/a), no deflated Sharpe (G9 not read)."""
    wn, wd = view.weights(window)
    res = run_backtest(wn, wd, window, costs)
    m = metrics.summarize(res, costs)
    x = res.daily_excess.to_numpy()
    sd = x.std(ddof=1)
    m["sr_daily"] = float(x.mean() / sd) if sd > 0 else 0.0
    stress = run_backtest(wn, wd, window, costs.scaled(gates.COST_STRESS))
    after_dev = pd.Timestamp(config.DISCOVERY_END) + pd.Timedelta(days=1)
    return {
        "metrics": m,
        "leak": {"ok": None, "dates_tested": 0, "failures": [], "note": "not run in the noise test"},
        "twins": runner.twins(view, window, res, "shift", costs, seed=twin_seed),
        "cost_stress": {"mean_excess_annual": float(stress.daily_excess.mean() * config.TRADING_DAYS),
                        "sharpe": stats.sharpe(stress.daily_excess.to_numpy())},
        "alpha": stats.alpha_regression(x, bench_excess) | {"benchmarks": list(benchmarks)},
        "slices": {"development": runner._slice_metrics(res, costs, None, config.DISCOVERY_END),
                   "validation": runner._slice_metrics(res, costs, after_dev, config.VALIDATION_END),
                   "post_publication": None},
        "neighbours": [],
        "dsr": {"family": float("nan"), "n_family": 0, "lab": float("nan"), "n_lab": 0},
    }


def score_stack(setting: dict, base: CrossAssetStack, view, window, benchmarks: list[str], bench_excess: np.ndarray,
                costs: CostModel, t_hurdle: float) -> dict:
    """One no-edge stack through the v2 gates: its row (the gates read and reported, and the numbers behind them)."""
    i, seed = int(setting["i"]), int(setting["seed"])
    t0 = time.time()
    st = runner.HistoryView(base.chance_stack(seed), view.history, hold_from=view.hold_from)
    ev = stack_evidence(st, window, benchmarks, bench_excess, costs, twin_seed=i)
    g = {x["gate"]: x for x in v2_gates()(ev, t_hurdle, gates_version=GATES_VERSION)}
    shown = {x["gate"]: x for x in gates.pre_lockbox(ev, t_hurdle)}     # G8 as v1 judges it: reported, not counted
    g.update({code: shown[code] for code in REPORTED})
    passed = {code: g[code]["passed"] is True for code in (*READ, *REPORTED)}
    m, tw, sl = ev["metrics"], ev["twins"], ev["slices"]
    return runner._clean({
        "i": i, "seed": seed, "first": m.get("first"), "last": m.get("last"), "years": m.get("years"),
        "trades": m.get("trades"), "mean_excess_annual": m.get("mean_excess_annual"), "t_hac": m.get("t_hac"),
        "sharpe": m.get("sharpe"), "exposure": m.get("exposure"), "turnover_annual": m.get("turnover_annual"),
        "mean_at_double_cost": ev["cost_stress"]["mean_excess_annual"], "twin_p": tw.get("p_value"),
        "twin_mean_annual": tw.get("twin_mean_annual"), "alpha_annual": ev["alpha"].get("alpha_annual"),
        "alpha_t": ev["alpha"].get("alpha_t"),
        "development": sl["development"].get("mean_excess_annual"),
        "validation": sl["validation"].get("mean_excess_annual"),
        "share_positive_years": m.get("share_positive_years"), "top_year_share_of_pnl": m.get("top_year_share_of_pnl"),
        "gates": passed, "gate_values": {code: g[code]["value"] for code in (*READ, *REPORTED)},
        "passed_all": all(passed[code] for code in READ), "seconds": round(time.time() - t0, 1)})


def _write(path: Path, text: str) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text)
    tmp.replace(path)


def _progress(row: dict, n: int, saved: bool = False) -> str:
    passed = [code for code in READ if row["gates"].get(code)]
    mean, t, p = row.get("mean_excess_annual"), row.get("t_hac"), row.get("twin_p")
    return (f"  [{row['i'] + 1}/{n}] stack {row['i']} (seed {row['seed']}): mean "
            f"{'n/a' if mean is None else format(mean, '+.2%')} a year, t {'n/a' if t is None else format(t, '.2f')}, "
            f"twin p {'n/a' if p is None else format(p, '.3f')}; passed {', '.join(passed) or 'none'}"
            f"{' (ALL FIVE)' if row.get('passed_all') else ''} ({row.get('seconds', 0):.0f} s"
            f"{', saved earlier' if saved else ''})")


def run(n: int = N_STACKS, out_dir: Path | str | None = None, record: bool = True, verbose: bool = True) -> dict:
    """The stack noise test (module docstring). out_dir (default research/reports) holds the result and the saved
    stacks. Only the approved setting (N_STACKS stacks) writes the official result and, unless record=False, the
    ledger's verdict row."""
    if int(n) < 1:
        raise PipelineError("the noise test needs at least one stack")
    v2_gates()                                   # refuse before any work without gates v2
    code_sha = cards.code_sha()
    if code_sha.endswith("-dirty") or code_sha.startswith("nogit"):
        raise PipelineError(f"research code has uncommitted changes (or no git): commit it before the noise test "
                            f"({code_sha})")
    name = report_name(n)
    official = name == NAME
    record = bool(record) and official
    if record:
        from .stock_runner import check_ledger
        check_ledger()                           # the verdict must go to the lab's own ledger
    params, benchmarks, t_hurdle = card_setup()
    base = CrossAssetStack(**params)
    costs = CostModel()
    fingerprint = store.dataset_fingerprint(sorted(set(base.symbols) | set(benchmarks)) + ["VIX", "^IRX"])
    out_dir = Path(out_dir) if out_dir is not None else config.RESEARCH / "reports"
    parts = out_dir / f"{name}_runs"
    parts.mkdir(parents=True, exist_ok=True)
    plan = settings(n)
    view = window = bench = None
    window_info = None
    rows: list[dict] = []
    started = time.time()
    for s in plan:
        part = parts / f"stack_{s['i']:03d}.json"
        if part.exists():
            row = json.loads(part.read_text())
            mine = (row.get("code_sha"), row.get("seed"), row.get("data_fingerprint"))
            if mine != (code_sha, s["seed"], fingerprint):
                raise PipelineError(f"{part} was saved under another code commit, seed or data ({mine}): move {parts} "
                                    "away to start again")
            saved = True
        else:
            if view is None:
                view, window = runner.scored_panel(base, benchmarks, config.VALIDATION_END)
                bench = runner.benchmark_excess(window, benchmarks)
                window_info = {"first": str(window.sessions[0].date()), "last": str(window.sessions[-1].date()),
                               "hold_from": str(pd.Timestamp(view.hold_from).date())}
                if verbose:
                    print(f"  window {window_info['first']} to {window_info['last']} ({len(window.sessions)} sessions), "
                          f"history from {view.history.sessions[0].date()}", flush=True)
            row = {**score_stack(s, base, view, window, benchmarks, bench, costs, t_hurdle), "code_sha": code_sha,
                   "data_fingerprint": fingerprint}
            _write(part, json.dumps(row))
            saved = False
        rows.append(row)
        if verbose:
            print(_progress(row, len(plan), saved), flush=True)
    passed_all = sum(bool(r["passed_all"]) for r in rows)
    summary = {
        "test": "stack noise test (research/drafts/stack-1/RULES-V2.md, item 9)", "paper_trading": True,
        "name": name, "official": official, "card": CARD_ID, "gates_version": GATES_VERSION, "n": len(rows),
        "n_twins": int(runner.N_TWINS_SHIFT), "t_hurdle": t_hurdle, "gates_read": list(READ),
        "gates_reported": list(REPORTED), "passed_all": int(passed_all), "false_pass_rate": passed_all / len(rows),
        "pass_rate_by_gate": {code: sum(bool(r["gates"].get(code)) for r in rows) / len(rows)
                              for code in (*READ, *REPORTED)},
        "limit": LIMIT, "ok": passed_all / len(rows) <= LIMIT, "run_at": ledger.now(), "code_sha": code_sha,
        "data_fingerprint": fingerprint, "window": window_info or {"first": rows[0].get("first"),
                                                                   "last": rows[0].get("last")},
        "benchmarks": list(benchmarks),
        "settings": f"numpy.random.default_rng({SETTINGS_SEED}), stack by stack: seed integers(0, 10**9); each "
                    "sleeve draws its shift from default_rng([seed, its position in the stack]): monthly sleeves "
                    "integers(24, n - 24 + 1) month-ends (n = month-ends from P0), calendar sleeves integers(1, 253) "
                    "sessions",
        "costs": "engine.CostModel(): 1.5 bp per side, 10 bp for USO, DBA, UUP, FXY, TIP and BWX (R8)",
        "seconds": round(time.time() - started, 1)}
    report = {**summary, "rows": rows}
    out_dir.mkdir(parents=True, exist_ok=True)
    _write(out_dir / f"{name}.json", json.dumps(runner._clean(report), indent=1))
    _write(out_dir / f"{name}.md", markdown(runner._clean(report)))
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
                # the gates column holds a list of dicts everywhere else; here it holds the summary
                ledger.record_verdict(con, HYP_ID, STAGE, verdict, [runner._clean(summary)])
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
             [f"**Not the calibration:** a trial setting ({r['n']} stacks; the calibration is {N_STACKS}). Nothing "
              "from it is written to the ledger.", ""])
    w = r.get("window") or {}
    L = ["# The stack noise test (rules v2)", "", *trial,
         "PAPER research: made-up stacks with no edge, scored on past prices. They calibrate rules v2's gates for "
         "stacks (research/drafts/stack-1/RULES-V2.md, item 9); they are not hypotheses and are not counted as "
         "trials.", "",
         f"{r['n']} stacks built exactly as Stack 1 (card {r['card']}): its eleven sleeves, shares, funds, decision "
         "dates, holding sizes, band, costs and window, with every sleeve's timing replaced by chance: each monthly "
         "sleeve holds the card's own decisions moved in time by a random 24 or more month-ends, each calendar "
         "sleeve the card's pattern moved by 1 to 252 sessions, so each keeps the card's exposure and turnover and "
         "loses its timing. "
         f"Scored {w.get('first', '?')} to {w.get('last', '?')}, each beside {r['n_twins']} time-shift twins; costs: "
         f"{r['costs']}, doubled for G4; gates {r['gates_version']}. Settings: {r['settings']}. Code {r['code_sha']}, "
         f"data {r['data_fingerprint']}.", "",
         "## Result", "",
         f"**{r['passed_all']} of {r['n']} stacks passed all five gates read ({rate:.1%}); the limit is "
         f"{r['limit']:.0%}: {'ok' if r['ok'] else 'NOT ok: rules v2 is not used for stacks until the owner decides'}.**",
         "", "| Gate | Share of stacks that passed it |", "|---|---|"]
    names = {"G1": "Enough history", "G2": "Positive after costs (v2)", "G3": "Beats its coin-flip twins",
             "G4": "Survives doubled costs", "G5": "Stable through time", "G8": "Alpha (reported only)"}
    for code in (*r["gates_read"], *r.get("gates_reported", [])):
        L.append(f"| {code} {names.get(code, '')} | {r['pass_rate_by_gate'][code]:.1%} |")
    L += ["", "## The stacks", "",
          "| Stack | Seed | Trades | After costs | t | Double cost | Twin p | Alpha t | Development, validation | "
          "Years up | Top year | Gates passed |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for row in r["rows"]:
        passed = [code for code in r["gates_read"] if row["gates"].get(code)]
        L.append(f"| {row['i']} | {row['seed']} | {row.get('trades')} | {_pct(row.get('mean_excess_annual'))} | "
                 f"{_n(row.get('t_hac'), '.2f')} | {_pct(row.get('mean_at_double_cost'))} | "
                 f"{_n(row.get('twin_p'), '.3f')} | {_n(row.get('alpha_t'), '.2f')} | "
                 f"{_pct(row.get('development'))}, {_pct(row.get('validation'))} | "
                 f"{_n(row.get('share_positive_years'), '.0%')} | {_n(row.get('top_year_share_of_pnl'), '.0%')} | "
                 f"{', '.join(passed) or 'none'}{' (all five)' if row.get('passed_all') else ''} |")
    return "\n".join(L) + "\n"
