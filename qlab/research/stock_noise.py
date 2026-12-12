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

Gates v2 (2026-12-12; qlab/research/gates.py; `qlab noise-test --stocks --gates v2`): the same rules, judged by the
v2 set. G1, G2 (positive after costs, no t-hurdle), G3, G4 and G5 are counted; G8 is shown (as the v1 gate judges
it) and not counted; the limit is the same 5%. Everything goes under other names, so nothing of v1 is touched: the
result to research/reports/noise_test_stocks_v2.json and .md, the saved rules to noise_test_stocks_v2_runs/ (saved
rules of another gate set are refused), the ledger row to hyp_id NOISE-STOCKS-V2 (never a trial).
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
from .runner import PipelineError, gates_kwargs

HYP_ID = "NOISE-STOCKS"
HYP_ID_V2 = "NOISE-STOCKS-V2"                    # the ledger row of the noise test under gates v2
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


def report_name(n: int, n_twins: int, gates_version: str = "v1") -> str:
    """The name of a run's result files and saved rules: NAME for the approved setting, another name for any other.
    Under gates v2 the name carries "_v2" (noise_test_stocks_v2), so a v2 run never writes over a v1 file."""
    base = NAME if gates.check_gates_version(gates_version) == "v1" else f"{NAME}_{gates_version}"
    if (int(n), int(n_twins)) == (N_RULES, N_TWINS):
        return base
    return f"{base}_n{int(n)}_twins{int(n_twins)}"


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


def judge(ev: dict, gates_version: str = "v1") -> tuple[dict, dict, bool]:
    """A no-edge rule's evidence through gates.pre_lockbox_stocks with t_hurdle T_REPLICATION: (the gate dicts by code;
    for each of the six gates read, whether it passed; whether the rule passed every gate that counts). v1: the six
    count, exactly as this test has always judged them. v2 (gates v2): G2 is v2's; G8, which v2 only reports, is shown
    as the v1 gate judges it, and not counted (gates.deciding)."""
    version = gates.check_gates_version(gates_version)
    g = {x["gate"]: x for x in gates.pre_lockbox_stocks(ev, gates.T_REPLICATION, **gates_kwargs(version))}
    passed = {code: g[code]["passed"] is True for code in READ}
    counted = gates.deciding(READ, version)
    shown = [code for code in READ if code not in counted]
    if shown:
        as_gates = {x["gate"]: x for x in gates.pre_lockbox_stocks(ev, gates.T_REPLICATION)}
        passed.update({code: as_gates[code]["passed"] is True for code in shown})
    return g, passed, all(passed[code] for code in counted)


def score_rule(setting: dict, panel, costs, n_twins: int = N_TWINS, gates_version: str = "v1") -> dict:
    """One no-edge rule through the stock gates: its row (the six gates read, and the numbers behind them)."""
    i, scored_from = int(setting["i"]), setting["scored_from"]
    rule = RandomStockWindows(**setting["params"])
    t0 = time.time()
    e = league4.run_scored(rule, "stock_swap", panel, scored_from, costs, n_twins=n_twins, seed=i, check_leak=False,
                           twin_vol_history=True)
    ev = noise_evidence(e, scored_from)
    g, passed, passed_all = judge(ev, gates_version)
    m, tw, halves = ev["metrics"], ev["twins"], ev["slices"]
    row = {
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
        "passed_all": passed_all, "seconds": round(time.time() - t0, 1)}
    if gates_version != "v1":
        row["gates_version"] = gates_version
    return _clean(row)


def _progress(row: dict, n: int, saved: bool = False) -> str:
    p = row["params"]
    version = row.get("gates_version", "v1")
    shown = [code for code in READ if code not in gates.deciding(READ, version)]       # v1: none
    passed = [code + (" (shown)" if code in shown else "") for code in READ if row["gates"].get(code)]
    t = row.get("t_hac")
    twin_p = row.get("twin_p")
    mean = row.get("mean_excess_annual")
    return (f"  [{row['i'] + 1}/{n}] rule {row['i']}: {p['windows_per_year']} windows a year, held 1 to "
            f"{p['hold_max']} sessions, {p['places']} places, seed {p['seed']}, from {row['scored_from']}: mean "
            f"{'n/a' if mean is None else format(mean, '+.2%')} a year, t {'n/a' if t is None else format(t, '.2f')}, "
            f"twin p {'n/a' if twin_p is None else format(twin_p, '.3f')}; passed {', '.join(passed) or 'none'}"
            f"{(' (ALL COUNTED)' if shown else ' (ALL SIX)') if row.get('passed_all') else ''} "
            f"({row.get('seconds', 0):.0f} s{', saved earlier' if saved else ''})")


def _write(path: Path, text: str) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text)
    tmp.replace(path)


def run(n: int = N_RULES, n_twins: int = N_TWINS, out_dir: Path | str | None = None, record: bool = True,
        verbose: bool = True, gates_version: str = "v1") -> dict:
    """The stock noise test (module docstring). out_dir (default research/reports) holds the result and the saved
    rules. Only the approved setting (N_RULES rules, N_TWINS twins) writes the official result and, unless
    record=False, the ledger's verdict row; any other setting writes under report_name(n, n_twins) and never to the
    ledger. gates_version="v2" judges the rules by gates v2 and writes only under v2 names (module docstring)."""
    if int(n) < 1 or int(n_twins) < 1:
        raise PipelineError("the noise test needs at least one rule and one twin")
    version = gates.check_gates_version(gates_version)
    code_sha = cards.code_sha()
    if code_sha.endswith("-dirty") or code_sha.startswith("nogit"):
        raise PipelineError(f"research code has uncommitted changes (or no git): commit it before the noise test "
                            f"({code_sha})")
    name = report_name(n, n_twins, version)
    official = name == report_name(N_RULES, N_TWINS, version)
    hyp_id = HYP_ID if version == "v1" else HYP_ID_V2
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
            if row.get("gates_version", "v1") != version:
                raise PipelineError(f"{part} was judged by gates {row.get('gates_version', 'v1')}, not {version}: "
                                    f"move {parts} away to start again")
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
            row = {**score_rule(s, panel, costs, n_twins, version), "code_sha": code_sha, "n_twins": int(n_twins),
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
    if version != "v1":
        counted = gates.deciding(READ, version)
        summary.update({"test": f"stock noise test under gates {version} (research/drafts/stack-1/RULES-V2.md; "
                                "research/drafts/stock-gates/SPEC.md section 5)",
                        "gates_version": version, "gates_counted": counted,
                        "gates_shown_not_counted": [code for code in READ if code not in counted]})
    report = {**summary, "rows": rows}
    out_dir.mkdir(parents=True, exist_ok=True)
    _write(out_dir / f"{name}.json", json.dumps(_clean(report), indent=1))
    _write(out_dir / f"{name}.md", markdown(_clean(report)))
    if record:
        verdict = "PASS" if summary["ok"] else "FAIL"
        con = ledger.connect()
        try:
            last = ledger.latest_verdict(con, hyp_id, STAGE)
            before = (last or {}).get("gates")
            before = before[0] if isinstance(before, list) and before and isinstance(before[0], dict) else {}
            same = ("code_sha", "n", "n_twins", "data_fingerprint", "passed_all")
            done = last is not None and last["verdict"] == verdict and all(before.get(k) == summary[k] for k in same)
            if not done:                         # running a finished test again records nothing new
                # the gates column holds a list of dicts everywhere else; here it holds the summary
                ledger.record_verdict(con, hyp_id, STAGE, verdict, [_clean(summary)])
        finally:
            con.close()
    return report


def _pct(v, digits: int = 2) -> str:
    return "n/a" if v is None else f"{v:+.{digits}%}"


def _n(v, how: str) -> str:
    return "n/a" if v is None else format(v, how)


def markdown(r: dict) -> str:
    rate = r["false_pass_rate"]
    version = r.get("gates_version", "v1")
    v1 = version == "v1"
    counted = r.get("gates_counted", list(r["gates_read"]))
    shown = [code for code in r["gates_read"] if code not in counted]          # v1: none
    trial = ([] if r.get("official", True) else
             [f"**Not the calibration:** a trial setting ({r['n']} rules, {r['n_twins']} twins; the calibration is "
              f"{N_RULES} rules with {N_TWINS} twins). Nothing from it is written to the ledger.", ""])
    calibrates = ("They calibrate the stock gates (research/drafts/stock-gates/APPROVED.md)" if v1 else
                  f"They calibrate the stock gates under gates {version} (research/drafts/stack-1/RULES-V2.md: G2 "
                  "with no t-hurdle, G8 shown and not counted)")
    hurdle = f"t hurdle {r['t_hurdle']:g}" if v1 else "G2 with no t-hurdle"
    result = (f"passed all six gates read ({rate:.1%})" if v1 else
              f"passed all {len(counted)} gates counted, {', '.join(counted)} ({rate:.1%})")
    not_ok = "nothing runs until this is fixed" if v1 else f"gates {version} is not used until the owner decides again"
    L = ["# The stock noise test" + ("" if v1 else f", gates {version}"), "", *trial,
         f"PAPER research: made-up rules with no edge, scored on past prices. {calibrates}; they are not hypotheses "
         "and are not counted as trials.", "",
         f"{r['n']} rules that hold random top-200 stocks over random windows, scored from "
         f"{r['scored_from']['even rules']} (even rules) or {r['scored_from']['odd rules']} (odd rules) to {r['end']}, "
         f"with history from {r['history_from']}. Each beside {r['n_twins']} stock-swap twins matched on volatility; "
         f"costs from the {r.get('costs', 'measured spreads')}, and doubled for G4; {hurdle}. "
         f"Settings: {r['settings']}. Code {r['code_sha']}, data {r['data_fingerprint']}.", "",
         "## Result", "",
         f"**{r['passed_all']} of {r['n']} rules {result}; the limit is "
         f"{r['limit']:.0%}: {'ok' if r['ok'] else 'NOT ok: ' + not_ok}.**", "",
         "| Gate | Share of rules that passed it |", "|---|---|"]
    names = {"G1": "Enough history (stocks)", "G2": "Positive after costs, beyond chance (t >= 2)",
             "G3": "Beats its coin-flip twins", "G4": "Survives doubled costs", "G5": "Stable through time (stocks)",
             "G8": "More than a stake in the market"}
    if not v1:
        names["G2"] = "Positive after costs (v2: no t-hurdle)"
    for code in r["gates_read"]:
        tag = " (shown, not counted)" if code in shown else ""
        L.append(f"| {code} {names.get(code, '')}{tag} | {r['pass_rate_by_gate'][code]:.1%} |")
    L += ["", "## The rules", "",
          "| Rule | Windows a year | Held up to | Places | From | Trades | After costs | t | Double cost | Twin p | "
          "Alpha t | Halves | Years up | Top year | Gates passed |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for row in r["rows"]:
        p = row["params"]
        passed = [code + (" (shown)" if code in shown else "") for code in r["gates_read"] if row["gates"].get(code)]
        L.append(f"| {row['i']} | {p['windows_per_year']} | {p['hold_max']} | {p['places']} | {row['scored_from']} | "
                 f"{row.get('trades')} | {_pct(row.get('mean_excess_annual'))} | {_n(row.get('t_hac'), '.2f')} | "
                 f"{_pct(row.get('mean_at_double_cost'))} | {_n(row.get('twin_p'), '.3f')} | "
                 f"{_n(row.get('alpha_t'), '.2f')} | {_pct(row.get('first_half'))}, {_pct(row.get('second_half'))} | "
                 f"{_n(row.get('share_positive_years'), '.0%')} | {_n(row.get('top_year_share_of_pnl'), '.0%')} | "
                 f"{', '.join(passed) or 'none'}"
                 f"{(' (all six)' if v1 else ' (all counted)') if row.get('passed_all') else ''} |")
    return "\n".join(L) + "\n"
