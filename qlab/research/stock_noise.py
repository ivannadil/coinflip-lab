"""The stock noise test: the stock gates calibrated on rules with no edge (research/drafts/stock-gates/SPEC.md
section 5; APPROVED.md, reading 7). Paper research only. `qlab noise-test --stocks [--n 200] [--twins 100]`.

200 no-edge rules (qlab.stocks.noise_rules.RandomStockWindows), their settings drawn with numpy.random.default_rng(0)
before the run, rule by rule in this order: windows_per_year a whole number uniform in 60 to 600 (integers(60, 601)),
hold_max uniform in 1 to 20 (integers(1, 21)), places uniform among 10, 20 and 40 (choice), seed uniform below 10^9
(integers(0, 10**9)). Rule i is scored from 2016-04-01 when i is even and from 2017-01-03 when i is odd, so both
splits of the stock G5 are tested.

Each rule runs on one shared panel (history 2016-01-04 to 2021-12-31, the monthly top 200, 30-minute bars) through
league4.run_scored: measured costs, the double-cost run, 100 stock-swap twins matched on volatility measured with
history (seed i), no look-ahead test. Its evidence goes through gates.pre_lockbox_stocks with t_hurdle =
T_REPLICATION (2.0); the gates that need no card are read (G1, G2, G3, G4, G5 and G8), and a rule passes when all six
pass. No more than 5% may pass.

Each finished rule is saved as it ends (research/reports/noise_test_stocks_runs/), so a run stopped by a reboot
continues where it stopped; saved rules of another code commit, twin count, setting or data are refused, never mixed.
The run refuses uncommitted research code and records the code commit. Costs use the spreads measured up to 2021 only
(stock_runner.stock_costs; the cut table is kept in the runs folder and is what the data fingerprint hashes). The
result is written to research/reports/noise_test_stocks.json and .md and recorded in the ledger as one verdict row
(hyp_id NOISE-STOCKS, stage noise_test, PASS or FAIL, the summary as its gates), never as trials: these rules are not
hypotheses, so they must not change the trial counts G9 uses.

Only the approved setting (200 rules, 100 twins) is the calibration. Any other n or twin count, a smoke run for
instance, writes its result and saved rules under another name (noise_test_stocks_n<n>_twins<t>) and never writes to
the ledger. A run that will write its verdict refuses, before any work, a ledger that is new or holds no earlier trial
(stock_runner.check_ledger: run it from the lab's own folder).
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np

from .. import config
from ..stocks.noise_rules import RandomStockWindows
from . import cards, gates, league4, ledger, stock_runner
from .league import _clean
from .runner import PipelineError

HYP_ID = "NOISE-STOCKS"
STAGE = "noise_test"
NAME = "noise_test_stocks"
N_RULES = 200
N_TWINS = 100
SETTINGS_SEED = 0
SCORED_FROM = ("2016-04-01", "2017-01-03")       # rule i: SCORED_FROM[i % 2]
BAR_MINUTES = 30
READ = ("G1", "G2", "G3", "G4", "G5", "G8")      # the gates that need no card
LIMIT = 0.05
PLACES = (10, 20, 40)


def report_name(n: int, n_twins: int) -> str:
    """The name of a run's result files and saved rules: NAME for the approved setting, another name for any other."""
    if (int(n), int(n_twins)) == (N_RULES, N_TWINS):
        return NAME
    return f"{NAME}_n{int(n)}_twins{int(n_twins)}"


def settings(n: int = N_RULES, seed: int = SETTINGS_SEED) -> list[dict]:
    """The rules' settings, fixed before the run (module docstring). The first k of any n are the same."""
    rng = np.random.default_rng(seed)
    out = []
    for i in range(int(n)):
        windows_per_year = int(rng.integers(60, 601))
        hold_max = int(rng.integers(1, 21))
        places = int(rng.choice(PLACES))
        rule_seed = int(rng.integers(0, 10 ** 9))
        out.append({"i": i, "scored_from": SCORED_FROM[i % 2],
                    "params": {"bar_minutes": BAR_MINUTES, "seed": rule_seed, "windows_per_year": windows_per_year,
                               "hold_max": hold_max, "places": places}})
    return out


def noise_evidence(e: dict, scored_from: str) -> dict:
    """A no-edge rule's ev for gates.pre_lockbox_stocks: everything a rule without a card has (stock_runner's core
    evidence), and the card-only parts empty: no look-ahead test (G0 n/a), no post-publication slice, no neighbours,
    no deflated Sharpe (G0, G6, G7 and G9 are not read)."""
    ev = stock_runner.core_evidence(e, scored_from)
    ev["leak"] = {"ok": None, "dates_tested": 0, "failures": [], "note": "not run in the noise test"}
    ev["slices"]["post_publication"] = None
    ev["neighbours"] = []
    ev["dsr"] = {"family": float("nan"), "n_family": 0, "lab": float("nan"), "n_lab": 0}
    return ev


def score_rule(setting: dict, panel, costs, n_twins: int = N_TWINS) -> dict:
    """One no-edge rule through the stock gates: its row (the six gates read, and the numbers behind them)."""
    i, scored_from = int(setting["i"]), setting["scored_from"]
    rule = RandomStockWindows(**setting["params"])
    t0 = time.time()
    e = league4.run_scored(rule, "stock_swap", panel, scored_from, costs, n_twins=n_twins, seed=i, check_leak=False,
                           twin_vol_history=True)
    ev = noise_evidence(e, scored_from)
    g = {x["gate"]: x for x in gates.pre_lockbox_stocks(ev, gates.T_REPLICATION)}
    passed = {code: g[code]["passed"] is True for code in READ}
    m, tw, halves = ev["metrics"], ev["twins"], ev["slices"]
    return _clean({
        "i": i, "params": dict(setting["params"]), "scored_from": scored_from,
        "first": m.get("first"), "last": m.get("last"), "trades": m.get("trades"),
        "mean_excess_annual": m.get("mean_excess_annual"), "t_hac": m.get("t_hac"), "sharpe": m.get("sharpe"),
        "exposure": m.get("exposure"), "mean_at_double_cost": ev["cost_stress"]["mean_excess_annual"],
        "twin_p": tw.get("p_value"), "twin_mean_annual": tw.get("twin_mean_annual"),
        "twin_dropped_trades": tw.get("dropped_trades"), "beta_spy": m.get("beta_spy"),
        "alpha_annual": m.get("alpha_annual"), "alpha_t": m.get("alpha_t"),
        "first_half": halves["first_half"].get("mean_excess_annual"),
        "second_half": halves["second_half"].get("mean_excess_annual"),
        "share_positive_years": m.get("share_positive_years"), "top_year_share_of_pnl": m.get("top_year_share_of_pnl"),
        "gates": passed, "gate_values": {code: g[code]["value"] for code in READ},
        "passed_all": all(passed.values()), "seconds": round(time.time() - t0, 1)})


def _progress(row: dict, n: int, saved: bool = False) -> str:
    p = row["params"]
    passed = [code for code in READ if row["gates"].get(code)]
    t = row.get("t_hac")
    twin_p = row.get("twin_p")
    mean = row.get("mean_excess_annual")
    return (f"  [{row['i'] + 1}/{n}] rule {row['i']}: {p['windows_per_year']} windows a year, held 1 to "
            f"{p['hold_max']} sessions, {p['places']} places, seed {p['seed']}, from {row['scored_from']}: mean "
            f"{'n/a' if mean is None else format(mean, '+.2%')} a year, t {'n/a' if t is None else format(t, '.2f')}, "
            f"twin p {'n/a' if twin_p is None else format(twin_p, '.3f')}; passed {', '.join(passed) or 'none'}"
            f"{' (ALL SIX)' if row.get('passed_all') else ''} ({row.get('seconds', 0):.0f} s"
            f"{', saved earlier' if saved else ''})")


def _write(path: Path, text: str) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text)
    tmp.replace(path)


def run(n: int = N_RULES, n_twins: int = N_TWINS, out_dir: Path | str | None = None, record: bool = True,
        verbose: bool = True) -> dict:
    """The stock noise test (module docstring). out_dir (default research/reports) holds the result and the saved
    rules. Only the approved setting (N_RULES rules, N_TWINS twins) writes the official result and, unless
    record=False, the ledger's verdict row; any other setting writes under report_name(n, n_twins) and never to the
    ledger."""
    if int(n) < 1 or int(n_twins) < 1:
        raise PipelineError("the noise test needs at least one rule and one twin")
    code_sha = cards.code_sha()
    if code_sha.endswith("-dirty") or code_sha.startswith("nogit"):
        raise PipelineError(f"research code has uncommitted changes (or no git): commit it before the noise test "
                            f"({code_sha})")
    name = report_name(n, n_twins)
    official = name == NAME
    record = bool(record) and official
    if record:
        stock_runner.check_ledger()              # hours of work must not end in a verdict written to a new ledger
    out_dir = Path(out_dir) if out_dir is not None else config.RESEARCH / "reports"
    parts = out_dir / f"{name}_runs"
    parts.mkdir(parents=True, exist_ok=True)
    plan = settings(n)
    panel = costs = None
    fingerprint = None
    panel_seconds = None
    rows = []
    started = time.time()
    for s in plan:
        part = parts / f"rule_{s['i']:03d}.json"
        if part.exists():
            row = json.loads(part.read_text())
            mine = (row.get("code_sha"), row.get("n_twins"), row.get("params"), row.get("scored_from"))
            if mine != (code_sha, int(n_twins), s["params"], s["scored_from"]):
                raise PipelineError(f"{part} was saved under another code commit, twin count or setting "
                                    f"({mine[0]}, {mine[1]} twins): move {parts} away to start again")
            saved = True
        else:
            if panel is None:
                t0 = time.time()
                panel = stock_runner.build_panel(SCORED_FROM[0], BAR_MINUTES, attach_news=False)
                snapshot = parts / stock_runner.SPREADS_SNAPSHOT
                costs = stock_runner.stock_costs(snapshot)
                fingerprint = stock_runner.data_fingerprint(panel, snapshot, sec_files=False)
                panel_seconds = round(time.time() - t0, 1)
                if verbose:
                    print(f"  panel: {len(panel.days)} sessions x {len(panel.keys)} stocks, "
                          f"{panel.days[0].date()} to {panel.days[-1].date()} ({panel_seconds:.0f} s)", flush=True)
                if rows and rows[0].get("data_fingerprint") != fingerprint:
                    raise PipelineError(f"the data changed since the saved rules were run ({fingerprint} against "
                                        f"{rows[0].get('data_fingerprint')}): move {parts} away to start again")
            row = {**score_rule(s, panel, costs, n_twins), "code_sha": code_sha, "n_twins": int(n_twins),
                   "data_fingerprint": fingerprint}
            _write(part, json.dumps(row))
            saved = False
        if rows and row.get("data_fingerprint") != rows[0].get("data_fingerprint"):
            raise PipelineError(f"{part.name} was run on other data than the rules before it: move {parts} away to "
                                "start again")
        rows.append(row)
        if verbose:
            print(_progress(row, len(plan), saved), flush=True)
    passed_all = sum(bool(r["passed_all"]) for r in rows)
    summary = {
        "test": "stock noise test (research/drafts/stock-gates/SPEC.md section 5)", "paper_trading": True,
        "name": name, "official": official, "n": len(rows), "n_twins": int(n_twins), "t_hurdle": gates.T_REPLICATION,
        "gates_read": list(READ),
        "passed_all": int(passed_all), "false_pass_rate": passed_all / len(rows),
        "pass_rate_by_gate": {code: sum(bool(r["gates"].get(code)) for r in rows) / len(rows) for code in READ},
        "limit": LIMIT, "ok": passed_all / len(rows) <= LIMIT, "run_at": ledger.now(), "code_sha": code_sha,
        "data_fingerprint": rows[0].get("data_fingerprint"), "history_from": stock_runner.HISTORY_FROM,
        "end": stock_runner.END, "scored_from": {"even rules": SCORED_FROM[0], "odd rules": SCORED_FROM[1]},
        "settings": f"numpy.random.default_rng({SETTINGS_SEED}), rule by rule: windows_per_year integers(60, 601), "
                    "hold_max integers(1, 21), places choice((10, 20, 40)), seed integers(0, 10**9)",
        "costs": f"measured spreads up to {stock_runner.SPREADS_LAST_YEAR} only ({stock_runner.SPREADS_SNAPSHOT})",
        "panel_seconds": panel_seconds, "seconds": round(time.time() - started, 1)}
    report = {**summary, "rows": rows}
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
            same = ("code_sha", "n", "n_twins", "data_fingerprint", "passed_all")
            done = last is not None and last["verdict"] == verdict and all(before.get(k) == summary[k] for k in same)
            if not done:                         # running a finished test again records nothing new
                # the gates column holds a list of dicts everywhere else; here it holds the summary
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
             [f"**Not the calibration:** a trial setting ({r['n']} rules, {r['n_twins']} twins; the calibration is "
              f"{N_RULES} rules with {N_TWINS} twins). Nothing from it is written to the ledger.", ""])
    L = ["# The stock noise test", "", *trial,
         "PAPER research: made-up rules with no edge, scored on past prices. They calibrate the stock gates "
         "(research/drafts/stock-gates/APPROVED.md); they are not hypotheses and are not counted as trials.", "",
         f"{r['n']} rules that hold random top-200 stocks over random windows, scored from "
         f"{r['scored_from']['even rules']} (even rules) or {r['scored_from']['odd rules']} (odd rules) to {r['end']}, "
         f"with history from {r['history_from']}. Each beside {r['n_twins']} stock-swap twins matched on volatility; "
         f"costs from the {r.get('costs', 'measured spreads')}, and doubled for G4; t hurdle {r['t_hurdle']:g}. "
         f"Settings: {r['settings']}. Code {r['code_sha']}, data {r['data_fingerprint']}.", "",
         "## Result", "",
         f"**{r['passed_all']} of {r['n']} rules passed all six gates read ({rate:.1%}); the limit is "
         f"{r['limit']:.0%}: {'ok' if r['ok'] else 'NOT ok: nothing runs until this is fixed'}.**", "",
         "| Gate | Share of rules that passed it |", "|---|---|"]
    names = {"G1": "Enough history (stocks)", "G2": "Positive after costs, beyond chance (t >= 2)",
             "G3": "Beats its coin-flip twins", "G4": "Survives doubled costs", "G5": "Stable through time (stocks)",
             "G8": "More than a stake in the market"}
    for code in r["gates_read"]:
        L.append(f"| {code} {names.get(code, '')} | {r['pass_rate_by_gate'][code]:.1%} |")
    L += ["", "## The rules", "",
          "| Rule | Windows a year | Held up to | Places | From | Trades | After costs | t | Double cost | Twin p | "
          "Alpha t | Halves | Years up | Top year | Gates passed |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for row in r["rows"]:
        p = row["params"]
        passed = [code for code in r["gates_read"] if row["gates"].get(code)]
        L.append(f"| {row['i']} | {p['windows_per_year']} | {p['hold_max']} | {p['places']} | {row['scored_from']} | "
                 f"{row.get('trades')} | {_pct(row.get('mean_excess_annual'))} | {_n(row.get('t_hac'), '.2f')} | "
                 f"{_pct(row.get('mean_at_double_cost'))} | {_n(row.get('twin_p'), '.3f')} | "
                 f"{_n(row.get('alpha_t'), '.2f')} | {_pct(row.get('first_half'))}, {_pct(row.get('second_half'))} | "
                 f"{_n(row.get('share_positive_years'), '.0%')} | {_n(row.get('top_year_share_of_pnl'), '.0%')} | "
                 f"{', '.join(passed) or 'none'}{' (all six)' if row.get('passed_all') else ''} |")
    return "\n".join(L) + "\n"
