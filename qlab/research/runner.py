"""Runs a hypothesis card through the pipeline and writes the evidence.

Order is enforced here, not left to discipline:
  - a card must be committed to git before its first run;
  - every run writes a trial row before its numbers are looked at;
  - pre-lockbox runs never load data after VALIDATION_END;
  - the lockbox is opened at most once per hypothesis, and the access is recorded
    before anything is computed;
  - a new card (any but H001 to H044) has its first run only with a judgeable power
    check and room in its family this month (loop v2, check_budget), and a refusal
    writes nothing.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from .. import config
from ..backtest import leak, metrics, stats
from ..backtest.engine import BacktestResult, CostModel, run_backtest
from ..data import store
from ..data.panel import Panel, build_panel
from ..strategies import incubator
from . import budget, cards, gates, ledger

N_TWINS_SHIFT = 2000
N_TWINS_CUSTOM = 500


class PipelineError(RuntimeError):
    pass


# ------------------------------------------------------------------ building blocks
def make_strategy(card: cards.Card, override: dict | None = None):
    return incubator.make(card.meta["strategy"], {**(card.meta.get("params") or {}), **(override or {})})


def panel_for(strategy, benchmarks: list[str], end: str | None) -> Panel:
    symbols = sorted(set(strategy.symbols) | set(benchmarks))
    panel = build_panel(symbols)
    if end:
        panel = panel.truncate(end)
    start = max(panel.first_valid(s) for s in strategy.symbols)
    return panel.window(start, panel.sessions[-1])


# ------------------------------------------------------------------ strategies that read history (opt-in)
# A strategy that sets `reads_history = True` (card H042, R2 and R9) reads every series from its first stored row,
# before the date panel_for would cut at, and is scored only on its own window. It gives score_start(panel), its first
# scored session S*, and accepts weights(panel, start=...): nothing held before `start`. Every other strategy takes the
# v1 path below unchanged (scored_panel returns it and panel_for's panel).
class HistoryView:
    """A history-reading strategy seen through a scored window. weights(p) runs the strategy on the stored history
    before p's first session joined to p, and returns p's sessions only: so the scramble test (G0) changes only data on
    or after each tested decision, never the history, and the engine, twins, costs, alpha and slices see the window
    alone. `hold_from` is the first session the strategy may hold (its S*, or its baseline's for a neighbour).
    Everything else (symbols, params, describe, ...) is the strategy's own."""

    def __init__(self, strategy, history: Panel, hold_from=None):
        self.strategy = strategy
        self.history = history
        self.hold_from = None if hold_from is None else pd.Timestamp(hold_from)

    def __getattr__(self, name):
        if name in ("strategy", "history", "hold_from") or name.startswith("__"):
            raise AttributeError(name)
        return getattr(self.strategy, name)

    def joined(self, panel: Panel) -> Panel:
        """The stored history before panel's first session, then panel."""
        h = self.history
        keep = h.sessions[h.sessions < panel.sessions[0]] if len(panel.sessions) else h.sessions
        if not len(keep):
            return panel
        fields = {k: pd.concat([h.fields[k].loc[keep], v]) for k, v in panel.fields.items()}
        aux = {k: pd.concat([h.aux[k].loc[keep], v]) if k in h.aux else v.reindex(keep.append(panel.sessions))
               for k, v in panel.aux.items()}
        return Panel(keep.append(panel.sessions), fields, aux)

    def _cut(self, out, panel: Panel):
        return tuple(df.reindex(panel.sessions) for df in out)

    def weights(self, panel: Panel):
        kw = {} if self.hold_from is None else {"start": self.hold_from}
        return self._cut(self.strategy.weights(self.joined(panel), **kw), panel)

    def null_weights(self, panel: Panel, rng: np.random.Generator):
        out = self.strategy.null_weights(self.joined(panel), rng)
        return None if out is None else self._cut(out, panel)


def scored_panel(strategy, benchmarks: list[str], end: str | None, hold_from=None, score_from=None):
    """(strategy, panel) for a run to evaluate.

    A v1 strategy: itself and panel_for(strategy, benchmarks, end), exactly as before (hold_from and score_from are
    not used). A strategy with reads_history: build_panel over its symbols and the benchmarks, from the earliest
    stored row, cut at `end`. It may hold from S* = its score_start on that panel (or from `hold_from` if later: a
    neighbour holds from its baseline's S*); the scored window runs from `score_from` (a
    neighbour: its baseline's first session) or else from where it may hold, to `end`. It comes back in a HistoryView
    that holds the stored history before the window."""
    if not getattr(strategy, "reads_history", False):
        return strategy, panel_for(strategy, benchmarks, end)
    full = build_panel(sorted(set(strategy.symbols) | set(benchmarks)))
    if end:
        full = full.truncate(end)
    hold = pd.Timestamp(strategy.score_start(full))
    if hold_from is not None:
        hold = max(hold, pd.Timestamp(hold_from))
    first = pd.Timestamp(score_from) if score_from is not None else hold
    window = full.window(first, full.sessions[-1])
    if not len(window.sessions):
        raise PipelineError(f"{strategy.name}: no session to score from {first.date()} to {full.sessions[-1].date()}")
    history = full.truncate(window.sessions[0] - pd.Timedelta(days=1))
    return HistoryView(strategy, history, hold_from=hold), window


def neighbour_panel(baseline, baseline_panel: Panel, strategy, benchmarks: list[str], end: str | None):
    """(strategy, panel) for a neighbour. A v1 card's neighbour: its own panel_for panel, as before. A history-reading
    card's neighbour: scored on the baseline's window and holding from the baseline's S* (card H042: every neighbour
    is scored on the baseline's window)."""
    if isinstance(baseline, HistoryView):
        return scored_panel(strategy, benchmarks, end, hold_from=baseline.hold_from,
                            score_from=baseline_panel.sessions[0])
    return strategy, panel_for(strategy, benchmarks, end)


def benchmark_excess(panel: Panel, symbols: list[str]) -> np.ndarray:
    """Daily excess return of simply holding each benchmark, no costs."""
    cols = []
    for s in symbols:
        w = pd.DataFrame({s: 1.0}, index=panel.sessions)
        cols.append(run_backtest(w, w, panel, CostModel(0.0, 0.0, {})).daily_excess.to_numpy())
    return np.column_stack(cols)


def twins(strategy, panel: Panel, res: BacktestResult, kind: str, costs: CostModel, seed: int = 3,
          start=None, end=None) -> dict:
    """Coin-flip twin test of the requested kind, optionally inside a date slice."""
    sl = res.slice(start, end)
    if kind == "paired_night_day":
        j = 0
        out = stats.paired_segment_test(sl.X[0::2, j], sl.X[1::2, j])
        actual, null_mean = sl.X[0::2, j].mean(), sl.X[1::2, j].mean()
        out.update({"kind": "held nights vs the days not held", "applicable": True,
                    "percentile": 100.0 * (1.0 - out["p_value"]) if np.isfinite(out["p_value"]) else float("nan"),
                    "night_bps": float(actual * 1e4), "day_bps": float(null_mean * 1e4)})
        return out
    if kind == "custom":
        rng = np.random.default_rng(seed)
        actual = float((sl.W * sl.X).sum(axis=1).mean() - sl.cost.mean())
        null = np.empty(N_TWINS_CUSTOM)
        for i in range(N_TWINS_CUSTOM):
            wn, wd = strategy.null_weights(panel, rng)
            r = run_backtest(wn, wd, panel, costs).slice(start, end)
            null[i] = float((r.W * r.X).sum(axis=1).mean() - r.cost.mean())
        per_year = 2 * config.TRADING_DAYS
        return {"applicable": True, "kind": "same timing, the choice made by coin flip",
                "actual_annual": actual * per_year, "twin_mean_annual": float(null.mean() * per_year),
                "twin_p95_annual": float(np.percentile(null, 95) * per_year),
                "p_value": float((1 + (null >= actual).sum()) / (1 + len(null))),
                "percentile": float((null < actual).mean() * 100.0), "n_twins": int(len(null))}
    out = stats.shift_twins(sl.W, sl.X, sl.cost, n=N_TWINS_SHIFT, seed=seed)
    out["kind"] = "same trades, shifted in time"
    if not out.get("applicable"):
        out.update({"p_value": float("nan"), "percentile": float("nan")})
    return out


def evaluate(strategy, panel: Panel, benchmarks: list[str], null_kind: str, costs: CostModel,
             full: bool = True) -> tuple[dict, BacktestResult]:
    wn, wd = strategy.weights(panel)
    res = run_backtest(wn, wd, panel, costs)
    m = metrics.summarize(res, costs)
    x = res.daily_excess.to_numpy()
    sd = x.std(ddof=1)
    m["sr_daily"] = float(x.mean() / sd) if sd > 0 else 0.0
    ev: dict = {"metrics": m, "zeroed_weights": res.zeroed_weights}
    if not full:
        return ev, res
    ev["leak"] = leak.check(strategy, panel)
    ev["twins"] = twins(strategy, panel, res, null_kind, costs)
    if null_kind != "shift":   # always report the generic twins too, when they apply
        ev["twins_shift"] = stats.shift_twins(res.W, res.X, res.cost, n=N_TWINS_SHIFT)
    stress = run_backtest(wn, wd, panel, costs.scaled(gates.COST_STRESS))
    ev["cost_stress"] = {"mean_excess_annual": float(stress.daily_excess.mean() * config.TRADING_DAYS),
                         "sharpe": stats.sharpe(stress.daily_excess.to_numpy())}
    ev["alpha"] = stats.alpha_regression(x, benchmark_excess(panel, benchmarks)) | {"benchmarks": benchmarks}
    ev["bootstrap"] = stats.bootstrap_ci(x)
    ev["drawdown_1y"] = stats.bootstrap_max_drawdown(x, horizon=config.TRADING_DAYS)
    ev["psr"] = stats.psr(x)
    return ev, res


def _slice_metrics(res: BacktestResult, costs: CostModel, start, end) -> dict:
    sl = res.slice(start, end)
    if len(sl.sessions) < 60:
        return {"sessions": int(len(sl.sessions))}
    m = metrics.summarize(sl, costs)
    return {k: m[k] for k in ("first", "last", "years", "mean_excess_annual", "sharpe", "t_hac", "max_drawdown",
                              "trades", "win_rate", "expectancy_per_trade", "exposure")}


def _is_stock_card(card: cards.Card) -> bool:
    return card.meta.get("engine") == "stocks"


def _refuse_stock_twin_on_a_fund_card(card: cards.Card) -> None:
    """The stock-swap twin exists only for stock cards; on a fund card twins() would quietly use time-shift twins."""
    if not _is_stock_card(card) and card.meta.get("null") == "stock_swap":
        raise PipelineError(f"{card.id}: the stock_swap twin is for stock cards (engine: stocks); this card's engine "
                            f"is {card.meta.get('engine')!r}")


# ------------------------------------------------------------------ gates v2 (2026-12-12; qlab/research/gates.py)
def card_gates_version(card: cards.Card) -> str:
    """The gate set the card is judged by ("v1" or "v2", from its `gates` field); PipelineError for any other value,
    raised before anything is recorded."""
    try:
        return cards.gates_version(card.meta)
    except ValueError as exc:
        raise PipelineError(f"{card.id}: {exc}") from exc


V2_NOISE_REPORTS = ("noise_test_v2", "noise_test_stocks_v2", "noise_test_stacks_v2")   # funds, stocks, stacks


def check_v2_in_force() -> None:
    """Gates v2 is in force only after its three noise tests (funds, stocks, stacks) have each passed at the approved
    setting, at most 5% of no-edge strategies (CLAUDE.md; research/drafts/stack-1/RULES-V2.md; card H042's
    Tombstone). Each official run writes research/reports/<name>.json under exactly that name (any other setting
    writes under another). PipelineError, raised before anything is recorded, unless all three exist and say ok. Both
    runners call it for a `gates: v2` card (the build review's SHOULD FIX 2: `qlab research run --all` must not spend
    a v2 card's one counted run early)."""
    missing = []
    for name in V2_NOISE_REPORTS:
        path = config.RESEARCH / "reports" / f"{name}.json"
        try:
            rep = json.loads(path.read_text())
        except (OSError, ValueError):
            missing.append(f"{name} (no result)")
            continue
        if rep.get("ok") is not True or rep.get("official") is False:
            missing.append(f"{name} (ok {rep.get('ok')!r}, official {rep.get('official', True)!r})")
    if missing:
        raise PipelineError("gates v2 is not in force yet: its three noise tests must each pass first (at most 5% of "
                            "no-edge strategies); not passed: " + ", ".join(missing))


# ------------------------------------------------------------------ card H044: its counted run waits for its noise test
H044_STRATEGY = "halloween_funds"           # qlab/strategies/stack3.py
H044_NOISE_REPORT = "noise_test_h044"       # research/reports/<this>.json, the official result of qlab/research/h044_noise.py


def check_h044_noise(card: cards.Card) -> None:
    """Card H044's Tombstone: its one counted run waits for the card's own noise test (`qlab noise-test --h044`: at most
    5% of 200 chance rules may pass). For a card whose strategy is halloween_funds: PipelineError, raised before anything
    is recorded, unless research/reports/noise_test_h044.json exists and says ok true and official not false (the
    official run alone writes that name). Every other card passes untouched."""
    if card.meta.get("strategy") != H044_STRATEGY:
        return
    where = f"research/reports/{H044_NOISE_REPORT}.json"
    try:
        rep = json.loads((config.RESEARCH / "reports" / f"{H044_NOISE_REPORT}.json").read_text())
    except (OSError, ValueError):
        raise PipelineError(f"{card.id}: the counted run waits for the card's noise test, and {where} has no result: "
                            "run `qlab noise-test --h044` first (at most 5% of 200 chance rules may pass)") from None
    got = rep if isinstance(rep, dict) else {}
    if got.get("ok") is not True or got.get("official") is False:
        raise PipelineError(f"{card.id}: the card's noise test has not passed: {where} says ok {got.get('ok')!r}, "
                            f"official {got.get('official', True)!r}; the counted run waits for the owner")


# ------------------------------------------------------------------ loop v2: a new card's power check and family budget
def check_budget(card: cards.Card, rerun: bool = False) -> None:
    """Loop v2 (qlab/research/budget.py; research/drafts/loop-v2/BUILD-SPEC.md C3). PipelineError with budget.refusal's
    plain reason when a card other than H001 to H044, on its first run, has a power check that is not judgeable or
    below budget.POWER_MIN, or a family that already has budget.FAMILY_CARDS_PER_MONTH other hypotheses first recorded
    in this calendar month (UTC). run_prelock calls it before the hand-off to the stock and long-short runners, and on
    the fund path after the card's own checks (runnable, committed, gate set) and right before ledger.connect(), so a
    refusal writes nothing: no ledger row and no file.

    H001 to H044 return at once, before anything is opened, and run exactly as before. For any other card the ledger
    is read through a read-only connection (mode=ro, which never creates a file). A ledger file that does not exist is
    not created: the card is refused, since its family's cards this month cannot be counted (and a run that would start
    a new, empty ledger beside a copy of the lab is the mistake build lesson 3 records)."""
    if card.id in budget.GRANDFATHERED_IDS:
        return
    path = Path(config.DB_PATH)
    con = None
    if path.exists():
        try:
            con = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True, timeout=10)
        except sqlite3.Error as exc:
            raise PipelineError(f"{card.id}: not run, and nothing recorded (loop v2): cannot open the ledger {path} "
                                f"read-only ({exc})") from exc
    try:
        reason = budget.refusal(card, con, rerun=rerun)
    finally:
        if con is not None:
            con.close()
    if reason:
        raise PipelineError(reason if con is not None else f"{reason} (looked for {path})")


def gates_kwargs(gates_version: str) -> dict:
    """The keyword arguments that pass a gate set to a gate function: none for v1, so that a v1 card's call takes
    each function's default (v1) with the arguments it always had (gates.pre_lockbox_stocks(ev, t_hurdle) exactly)."""
    return {} if gates_version == "v1" else {"gates_version": gates_version}


def ledger_gates(gate_list: list[dict], gates_version: str) -> list[dict]:
    """A gate list as a ledger verdict row keeps it (its gates column, the row's one JSON field; no schema change).
    v1: the list exactly as judged, as every row before gates v2 (a row without the mark is v1). v2: each gate also
    carries "gates_version": "v2"."""
    return gate_list if gates_version == "v1" else [{**g, "gates_version": gates_version} for g in gate_list]


# ------------------------------------------------------------------ stage 1: pre-lockbox
def run_prelock(hyp_id: str, rerun: bool = False) -> dict:
    try:
        card = cards.find(hyp_id)
    except cards.IncompleteCard as exc:      # loop v2: a new card whose family or power: block is not in form yet
        raise PipelineError(f"{hyp_id}: not run, and nothing recorded (loop v2): {exc}") from None
    if card.meta.get("engine") == "stocks_ls":   # the long-short stock stack (card H043): its own counted runner
        check_budget(card, rerun=rerun)          # loop v2: refused before the hand-off (that runner writes)
        from . import ls_runner
        return ls_runner.run_prelock(hyp_id, rerun=rerun)
    if _is_stock_card(card):                     # stock cards: their own counted runner (stock-gates SPEC.md section 4)
        check_budget(card, rerun=rerun)          # loop v2: refused before the hand-off (that runner writes)
        from . import stock_runner
        return stock_runner.run_prelock(hyp_id, rerun=rerun)
    _refuse_stock_twin_on_a_fund_card(card)
    if not card.runnable:
        raise PipelineError(f"{hyp_id} is {card.meta['status']}: not runnable")
    if not cards.is_committed(card.path):
        raise PipelineError(f"{hyp_id}: commit the card before testing it (the commit proves the rules came first)")
    version = card_gates_version(card)
    if version == "v2":
        check_v2_in_force()                  # before anything is recorded
    check_h044_noise(card)                   # card H044: its own noise test first; any other card untouched
    check_budget(card, rerun=rerun)          # loop v2: a new card is refused here, before the ledger opens for writing
    con = ledger.connect()
    meta = card.meta
    ledger.upsert_hypothesis(con, hyp_id, meta["title"], meta["family"], str(card.path.relative_to(config.ROOT)))
    had = con.execute("SELECT COUNT(*) FROM trials WHERE hyp_id=? AND kind IN ('baseline','rerun')", (hyp_id,)).fetchone()[0]
    if had and not rerun:
        raise PipelineError(f"{hyp_id} already has a baseline run; see research/reports/{hyp_id}/")
    costs = CostModel()
    strategy = make_strategy(card)
    benchmarks = list(meta.get("benchmarks") or strategy.symbols)
    strategy, panel = scored_panel(strategy, benchmarks, config.VALIDATION_END)
    names = sorted(set(strategy.symbols) | set(benchmarks)) + ["VIX", "^IRX"]
    common = dict(hyp_id=hyp_id, family=meta["family"], strategy=meta["strategy"],
                  data_until=config.VALIDATION_END, data_fingerprint=store.dataset_fingerprint(names),
                  code_sha=cards.code_sha(), card_sha=card.sha())

    for i in range(int(meta.get("prior_trials") or 0) if not had else 0):
        ledger.record_trial(con, kind="smoke", label=f"smoke run {i + 1} before registration (same parameters)",
                            params=strategy.params, metrics={"note": "disclosed on the card"}, **common)

    ev, res = evaluate(strategy, panel, benchmarks, meta["null"], costs, full=True)
    ledger.record_trial(con, kind="rerun" if had else "baseline", label="baseline", params=strategy.params,
                        metrics={k: ev["metrics"][k] for k in ("mean_excess_annual", "sharpe", "t_hac", "sr_daily", "trades")},
                        **common)

    ev["slices"] = {
        "development": _slice_metrics(res, costs, None, config.DISCOVERY_END),
        "validation": _slice_metrics(res, costs, pd.Timestamp(config.DISCOVERY_END) + pd.Timedelta(days=1), config.VALIDATION_END),
    }
    ppf = meta.get("post_publication_from")
    ev["slices"]["post_publication"] = None
    if ppf and pd.Timestamp(str(ppf)) <= pd.Timestamp(config.VALIDATION_END) - pd.Timedelta(days=365):
        ev["slices"]["post_publication"] = _slice_metrics(res, costs, str(ppf), config.VALIDATION_END)

    ev["neighbours"] = []
    for nb in meta.get("neighbors") or []:
        s2 = make_strategy(card, nb["params"])
        b2 = list(meta.get("benchmarks") or s2.symbols)
        s2, p2 = neighbour_panel(strategy, panel, s2, b2, config.VALIDATION_END)
        e2, _ = evaluate(s2, p2, b2, meta["null"], costs, full=False)
        row = {"label": nb["label"], "params": nb["params"],
               **{k: e2["metrics"][k] for k in ("mean_excess_annual", "sharpe", "t_hac", "sr_daily", "trades", "years")}}
        ev["neighbours"].append(row)
        # a neighbour on another fund is recorded with the fingerprint of the data it really used
        names2 = sorted(set(s2.symbols) | set(b2)) + ["VIX", "^IRX"]
        ledger.record_trial(con, kind="neighbour", label=nb["label"], params=s2.params,
                            metrics={k: row[k] for k in ("mean_excess_annual", "sharpe", "t_hac", "sr_daily", "trades")},
                            **{**common, "data_fingerprint": store.dataset_fingerprint(names2)})

    fam = [t.get("sr_daily") for t in ledger.family_trials(con, meta["family"]) if t.get("sr_daily") is not None]
    n_family, n_lab = ledger.count_trials(con, meta["family"]), ledger.count_trials(con)
    x = res.daily_excess.to_numpy()
    ev["dsr"] = {"family": stats.dsr(x, n_family, fam), "n_family": n_family,
                 "lab": stats.dsr(x, n_lab, None), "n_lab": n_lab}

    g = gates.pre_lockbox_funds(ev, float(meta["t_hurdle"]), **gates_kwargs(version))     # v1: pre_lockbox's list
    verdict, failed = gates.verdict_pre_lockbox(g)
    ledger.record_verdict(con, hyp_id, "pre_lockbox", verdict, ledger_gates(g, version))
    ledger.set_status(con, hyp_id, verdict, "failed " + ", ".join(failed) if failed else "all pre-lockbox gates passed; batch false-discovery check pending")
    report = {"id": hyp_id, "title": meta["title"], "stage": "pre_lockbox", "tier": "T2/T3 backtest, pre-lockbox data only",
              "run_at": ledger.now(), "strategy": strategy.describe(), "data": {"first": str(panel.sessions[0].date()),
              "last": str(panel.sessions[-1].date()), "fingerprint": common["data_fingerprint"]},
              "code_sha": common["code_sha"], "card_sha": common["card_sha"], "costs_bps_per_side": costs.side_cost(strategy.symbols[0]) * 1e4,
              "verdict": verdict, "failed_gates": failed, "gates": g, "evidence": ev, "gates_version": version}
    _write_report(hyp_id, "prelock", report)
    con.close()
    return report


# ------------------------------------------------------------------ stage 2: batch false-discovery control
def run_fdr(hyp_ids: list[str]) -> dict:
    """Benjamini-Hochberg across the primary coin-flip-twin p-values of a batch. G10 is the same under both gate
    sets; each report keeps the gates_version its pre-lockbox run recorded (none, in a report written before gates
    v2: v1), and a v2 report's ledger row is marked as its pre-lockbox row is (ledger_gates)."""
    con = ledger.connect()
    reps = {h: _read_report(h, "prelock") for h in hyp_ids}
    reps = {h: r for h, r in reps.items() if r}
    ids = list(reps)
    pv = [float(r["evidence"]["twins"].get("p_value") if np.isfinite(r["evidence"]["twins"].get("p_value", float("nan"))) else 1.0)
          for r in reps.values()]
    q, hadj = stats.benjamini_hochberg(pv), stats.holm(pv)
    out = {}
    for h, p, qv, hv in zip(ids, pv, q, hadj):
        passed = qv <= gates.FDR_Q
        out[h] = {"p": p, "bh_q": qv, "holm_p": hv, "passes_fdr": passed, "batch_size": len(ids)}
        status = ledger.get_status(con, h)
        gate = {"gate": "G10", "name": "Batch false-discovery control", "passed": passed,
                "value": f"q = {qv:.3f} (Holm p = {hv:.3f}) across {len(ids)} hypotheses", "need": f"q <= {gates.FDR_Q}", "note": ""}
        if status == "PASSED_GATES_PENDING_FDR":
            new = "PASSED_PRE_LOCKBOX" if passed else "REJECTED"
            ledger.record_verdict(con, h, "fdr", new, ledger_gates([gate], reps[h].get("gates_version", "v1")))
            ledger.set_status(con, h, new, f"G10 {'passed' if passed else 'failed'}: BH q = {qv:.3f} in a batch of {len(ids)}")
        rep = reps[h]
        rep["fdr"] = out[h]
        rep["gates"] = [g for g in rep["gates"] if g["gate"] != "G10"] + [gate]
        if status == "PASSED_GATES_PENDING_FDR":
            rep["verdict"] = "PASSED_PRE_LOCKBOX" if passed else "REJECTED"
            if not passed:
                rep["failed_gates"] = ["G10"]
        _write_report(h, "prelock", rep)
    con.close()
    return out


# ------------------------------------------------------------------ stage 3: the lockbox, once
def run_lockbox(hyp_id: str) -> dict:
    card = cards.find(hyp_id)
    if _is_stock_card(card):
        raise PipelineError(f"{hyp_id} is a stock card: no stock lockbox path exists yet (it waits for the owner's yes "
                            "to a lockbox look)")
    if card.meta.get("engine") == "stocks_ls":   # refused before the look is recorded (H043's build, builder B's note)
        raise PipelineError(f"{hyp_id} is a long-short stock card: no long-short lockbox path exists yet (it is built "
                            "only after an audit and the owner's yes to a lockbox look)")
    _refuse_stock_twin_on_a_fund_card(card)
    con = ledger.connect()
    if ledger.get_status(con, hyp_id) != "PASSED_PRE_LOCKBOX":
        raise PipelineError(f"{hyp_id} has not passed the pre-lockbox gates")
    if ledger.lockbox_used(con, hyp_id):
        raise PipelineError(f"{hyp_id}: the lockbox has already been opened for this hypothesis. No second look.")
    if not cards.is_committed(card.path):
        raise PipelineError(f"{hyp_id}: card has uncommitted changes")
    pre = _read_report(hyp_id, "prelock")
    if pre["card_sha"] != card.sha():
        raise PipelineError(f"{hyp_id}: card changed since the pre-lockbox run; that makes it a new hypothesis")
    meta = card.meta
    ledger.record_lockbox(con, hyp_id, card.sha(), cards.code_sha())   # recorded before anything is computed
    costs = CostModel()
    strategy = make_strategy(card)
    benchmarks = list(meta.get("benchmarks") or strategy.symbols)
    # One continuous run from the card's first scored session, sliced at the lockbox, as for every card (the build
    # review's NOTE 2): the lockbox's first night counts and only the change in weight pays. A history-reading card's
    # panel starts at S* (scored_panel), with its stored history before it.
    strategy, panel = scored_panel(strategy, benchmarks, None)
    wn, wd = strategy.weights(panel)
    res = run_backtest(wn, wd, panel, costs)
    lb = res.slice(config.LOCKBOX_START, None)
    m = metrics.summarize(lb, costs)
    ev = {"metrics": m,
          "twins": twins(strategy, panel, res, meta["null"], costs, start=config.LOCKBOX_START),
          "alpha": stats.alpha_regression(lb.daily_excess.to_numpy(),
                                          benchmark_excess(panel, benchmarks)[len(res.sessions) - len(lb.sessions):]),
          "bootstrap": stats.bootstrap_ci(lb.daily_excess.to_numpy()),
          "after_model_cutoff": _slice_metrics(res, costs, pd.Timestamp(config.MODEL_KNOWLEDGE_CUTOFF) + pd.Timedelta(days=1), None),
          "full_history": {k: v for k, v in metrics.summarize(res, costs).items() if k != "by_year"}}
    ppf = meta.get("post_publication_from")
    if ppf and pd.Timestamp(str(ppf)) > pd.Timestamp(config.VALIDATION_END) - pd.Timedelta(days=365):
        ev["post_publication"] = _slice_metrics(res, costs, str(ppf), None)
    g = gates.lockbox(ev, float(pre["evidence"]["metrics"]["max_drawdown"]))
    passed = all(x["passed"] for x in g)
    verdict = "PASSED_LOCKBOX" if passed else "REJECTED"
    ledger.record_trial(con, hyp_id=hyp_id, family=meta["family"], kind="lockbox", label="lockbox", strategy=meta["strategy"],
                        params=strategy.params, data_until=str(panel.sessions[-1].date()),
                        data_fingerprint=store.dataset_fingerprint(sorted(set(strategy.symbols) | set(benchmarks)) + ["VIX", "^IRX"]),
                        code_sha=cards.code_sha(), card_sha=card.sha(),
                        metrics={k: m[k] for k in ("mean_excess_annual", "sharpe", "t_hac", "trades")})
    ledger.record_verdict(con, hyp_id, "lockbox", verdict, g)
    ledger.set_status(con, hyp_id, verdict, "lockbox " + ("passed" if passed else "failed " + ", ".join(x["gate"] for x in g if not x["passed"])))
    report = {"id": hyp_id, "title": meta["title"], "stage": "lockbox", "tier": "T4 lockbox (one look), with T5 slice after the model's cutoff",
              "run_at": ledger.now(), "strategy": strategy.describe(),
              "data": {"first": str(lb.sessions[0].date()), "last": str(lb.sessions[-1].date())},
              "code_sha": cards.code_sha(), "card_sha": card.sha(), "verdict": verdict,
              "failed_gates": [x["gate"] for x in g if not x["passed"]], "gates": g, "evidence": ev}
    _write_report(hyp_id, "lockbox", report)
    con.close()
    return report


def refresh_derived(hyp_id: str, note: str) -> dict:
    """Recompute the descriptive, non-gate numbers of an existing pre-lockbox report
    (currently the one-year drawdown ranges) after a fix to how they are calculated.
    Same card, same data, same rules: no decision is revisited, so this is not a new
    trial. The report records that it was refreshed and why."""
    card = cards.find(hyp_id)
    if _is_stock_card(card) or card.meta.get("engine") == "stocks_ls":
        raise PipelineError(f"{hyp_id} is a stock card: refresh-derived recomputes fund reports only")
    _refuse_stock_twin_on_a_fund_card(card)
    rep = _read_report(hyp_id, "prelock")
    if rep is None:
        raise PipelineError(f"{hyp_id} has no pre-lockbox report")
    if rep["card_sha"] != card.sha():
        raise PipelineError(f"{hyp_id}: card changed since the run")
    strategy = make_strategy(card)
    benchmarks = list(card.meta.get("benchmarks") or strategy.symbols)
    strategy, panel = scored_panel(strategy, benchmarks, config.VALIDATION_END)
    wn, wd = strategy.weights(panel)
    res = run_backtest(wn, wd, panel, CostModel())
    x = res.daily_excess.to_numpy()
    if abs(float(x.mean() * config.TRADING_DAYS) - rep["evidence"]["metrics"]["mean_excess_annual"]) > 1e-9:
        raise PipelineError(f"{hyp_id}: recomputed mean differs from the report; data or code changed")
    rep["evidence"]["drawdown_1y"] = stats.bootstrap_max_drawdown(x, horizon=config.TRADING_DAYS)
    rep.setdefault("refreshed", []).append({"at": ledger.now(), "what": "drawdown_1y", "note": note})
    _write_report(hyp_id, "prelock", rep)
    return rep["evidence"]["drawdown_1y"]


def rerender(hyp_id: str) -> None:
    """Rewrite the Markdown reports from their stored JSON (wording changes only)."""
    for stage in ("prelock", "lockbox"):
        rep = _read_report(hyp_id, stage)
        if rep:
            (_report_dir(hyp_id) / f"{stage}.md").write_text(render_markdown(rep))


# ------------------------------------------------------------------ calibration: the noise test
NOISE_GATES = ("G1", "G2", "G3", "G4", "G5", "G8")      # the gates that do not need a card
NOISE_SETTING = (200, 0)                                # (n, seed): the calibration; for the v2 file names only
NOISE_SYMBOLS = ["SPY", "QQQ", "IWM", "TLT"]


def noise_gates(m: dict, tw: dict, stress, a: dict, dev, val, gates_version: str = "v1") -> dict:
    """One no-edge strategy's gates that do not need a card, code -> passed. v1: as the noise test has always judged
    them. v2 (gates v2, 2026-12-12): G2 is positive after costs, with no t-hurdle; G8 is judged as in v1, to be shown,
    and gates.deciding leaves it out of the count. `stress`, `dev` and `val` are daily means (doubled costs, the
    development and the validation periods)."""
    version = gates.check_gates_version(gates_version)
    top = m["top_year_share_of_pnl"]
    g = {
        "G1": m["trades"] >= gates.MIN_TRADES and m["years"] >= gates.MIN_YEARS,
        "G2": m["mean_excess_annual"] > 0 and m["t_hac"] >= gates.T_REPLICATION,
        "G3": tw.get("p_value", 1.0) <= gates.TWIN_P,
        "G4": stress > 0,
        "G5": dev > 0 and val > 0 and m["share_positive_years"] >= gates.MIN_POSITIVE_YEARS
              and np.isfinite(top) and top <= gates.MAX_TOP_YEAR_SHARE,
        "G8": a["alpha_annual"] > 0 and a["alpha_t"] >= gates.ALPHA_T,
    }
    if version == "v2":
        g["G2"] = m["mean_excess_annual"] > 0          # positive after costs; the t is not a hurdle in v2
    return g


def noise_test(n: int = 200, seed: int = 0, gates_version: str = "v1") -> dict:
    """Push n no-edge strategies through the gates that do not need a card
    (G1-G5 and G8). The share that passes all of them is the pipeline's
    false-positive rate before neighbours, deflation, FDR and the lockbox.

    gates_version "v2" (gates v2, 2026-12-12) judges the same strategies by the v2 set: G1, G2 (positive after costs,
    no t-hurdle), G3, G4 and G5 are counted; G8 is shown, not counted; the limit is the same 5%. Its result, with one
    row a strategy, goes to research/reports/noise_test_v2.json and .md (a setting other than 200 strategies from
    seed 0 writes under its own name), never to noise_test.json; nothing goes to the ledger, as for v1."""
    version = gates.check_gates_version(gates_version)
    rng = np.random.default_rng(seed)
    costs = CostModel()
    passed_all, per_gate = 0, {f"G{i}": 0 for i in (1, 2, 3, 4, 5, 8)}
    symbols = NOISE_SYMBOLS
    rows = []
    for i in range(n):
        st = incubator.make("random_windows", {"symbol": symbols[i % len(symbols)], "k": int(rng.integers(1, 11)),
                                               "seed": int(rng.integers(1, 10**9))})
        panel = panel_for(st, st.symbols, config.VALIDATION_END)
        wn, wd = st.weights(panel)
        res = run_backtest(wn, wd, panel, costs)
        m = metrics.summarize(res, costs)
        tw = stats.shift_twins(res.W, res.X, res.cost, n=400, seed=i)
        stress = run_backtest(wn, wd, panel, costs.scaled(gates.COST_STRESS)).daily_excess.mean()
        a = stats.alpha_regression(res.daily_excess.to_numpy(), benchmark_excess(panel, st.symbols))
        dev = res.slice(None, config.DISCOVERY_END).daily_excess.mean()
        val = res.slice(pd.Timestamp(config.DISCOVERY_END) + pd.Timedelta(days=1), None).daily_excess.mean()
        g = noise_gates(m, tw, stress, a, dev, val, version)
        for k, v in g.items():
            per_gate[k] += int(bool(v))
        passes = all(bool(g[k]) for k in gates.deciding(g, version))       # v1: all six
        passed_all += int(passes)
        if version != "v1":
            rows.append(_clean({
                "i": i, "symbol": st.params["symbol"], "k": st.params["k"], "seed": st.params["seed"],
                "trades": m["trades"], "years": m["years"], "mean_excess_annual": m["mean_excess_annual"],
                "t_hac": m["t_hac"], "twin_p": tw.get("p_value"),
                "mean_at_double_cost": float(stress) * config.TRADING_DAYS, "alpha_annual": a["alpha_annual"],
                "alpha_t": a["alpha_t"], "development": float(dev) * config.TRADING_DAYS,
                "validation": float(val) * config.TRADING_DAYS, "share_positive_years": m["share_positive_years"],
                "top_year_share_of_pnl": m["top_year_share_of_pnl"], "gates": {k: bool(v) for k, v in g.items()},
                "passed_all": passes}))
    out = {"n": n, "passed_all": passed_all, "false_pass_rate": passed_all / n,
           "pass_rate_by_gate": {k: v / n for k, v in per_gate.items()}, "limit": 0.05,
           "ok": passed_all / n <= 0.05, "run_at": ledger.now()}
    (config.RESEARCH / "reports").mkdir(parents=True, exist_ok=True)
    if version == "v1":
        (config.RESEARCH / "reports" / "noise_test.json").write_text(json.dumps(out, indent=1))
        return out
    name = f"noise_test_{version}"
    official = (int(n), int(seed)) == NOISE_SETTING
    if not official:
        name += f"_n{int(n)}_seed{int(seed)}"
    out.update({"test": f"fund noise test under gates {version} (research/drafts/stack-1/RULES-V2.md)",
                "paper_trading": True, "name": name, "official": official, "gates_version": version, "seed": seed,
                "gates_read": list(NOISE_GATES), "gates_counted": gates.deciding(NOISE_GATES, version),
                "gates_shown_not_counted": [c for c in NOISE_GATES if c in gates.GATES_REPORT_ONLY[version]],
                "twins": 400, "data_until": config.VALIDATION_END, "code_sha": cards.code_sha(), "rows": rows})
    (config.RESEARCH / "reports" / f"{name}.json").write_text(json.dumps(_clean(out), indent=1))
    (config.RESEARCH / "reports" / f"{name}.md").write_text(noise_markdown(_clean(out)))
    return out


def noise_markdown(r: dict) -> str:
    """The plain-words page of a fund noise test under gates v2 (noise_test with gates_version="v2")."""
    counted, shown = r["gates_counted"], r["gates_shown_not_counted"]
    names = {"G1": "Enough history", "G2": "Positive after costs (v2: no t-hurdle)", "G3": "Beats its coin-flip twins",
             "G4": "Survives doubled costs", "G5": "Stable through time", "G8": "More than a stake in the market"}
    trial = ([] if r["official"] else
             [f"**Not the calibration:** a trial setting ({r['n']} strategies from seed {r['seed']}; the calibration "
              f"is {NOISE_SETTING[0]} strategies from seed {NOISE_SETTING[1]}).", ""])
    L = [f"# The fund noise test, gates {r['gates_version']}", "", *trial,
         "PAPER research: made-up strategies with no edge, scored on past prices. They calibrate the fund gates under "
         "gates v2 (research/drafts/stack-1/RULES-V2.md); they are not hypotheses and are not counted as trials.", "",
         f"{r['n']} strategies that each hold one fund ({', '.join(NOISE_SYMBOLS)} in turn) for k sessions in a row a "
         f"month, placed at random (k from 1 to 10), up to {r['data_until']}; each beside {r['twins']} time-shift "
         f"twins, costs as the lab charges them, and doubled for G4. Settings from numpy.random.default_rng("
         f"{r['seed']}). Code {r['code_sha']}.", "",
         "## Result", "",
         f"**{r['passed_all']} of {r['n']} strategies passed all {len(counted)} gates counted ({', '.join(counted)}) "
         f"({r['false_pass_rate']:.1%}); the limit is {r['limit']:.0%}: "
         f"{'ok' if r['ok'] else 'NOT ok: gates v2 is not used until the owner decides again'}.**", "",
         "| Gate | Share of strategies that passed it |", "|---|---|"]
    for code in r["gates_read"]:
        tag = " (shown, not counted)" if code in shown else ""
        L.append(f"| {code} {names.get(code, '')}{tag} | {r['pass_rate_by_gate'][code]:.1%} |")
    L += ["", "## The strategies", "",
          "| Strategy | Fund | k | Trades | After costs | t | Double cost | Twin p | Alpha t | Development, validation "
          "| Years up | Top year | Gates passed |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for row in r["rows"]:
        passed = [code + (" (shown)" if code in shown else "") for code in r["gates_read"] if row["gates"].get(code)]
        L.append(f"| {row['i']} | {row['symbol']} | {row['k']} | {row['trades']} | {_pct(row['mean_excess_annual'])} | "
                 f"{_f(row['t_hac'])} | {_pct(row['mean_at_double_cost'])} | {_f(row['twin_p'], 3)} | "
                 f"{_f(row['alpha_t'])} | {_pct(row['development'])}, {_pct(row['validation'])} | "
                 f"{_pct(row['share_positive_years'], 0)} | {_pct(row['top_year_share_of_pnl'], 0)} | "
                 f"{', '.join(passed) or 'none'}{' (all counted)' if row['passed_all'] else ''} |")
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------ reports
def _report_dir(hyp_id: str):
    d = config.RESEARCH / "reports" / hyp_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def _clean(o):
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, (pd.Timestamp, datetime)):
        return str(o)
    return o


def _write_report(hyp_id: str, stage: str, report: dict) -> None:
    d = _report_dir(hyp_id)
    report = _clean(report)
    (d / f"{stage}.json").write_text(json.dumps(report, indent=1))
    (d / f"{stage}.md").write_text(render_markdown(report))


def _read_report(hyp_id: str, stage: str) -> dict | None:
    p = config.RESEARCH / "reports" / hyp_id / f"{stage}.json"
    return json.loads(p.read_text()) if p.exists() else None


def _pct(v, digits=2) -> str:
    return "n/a" if v is None else f"{v:.{digits}%}"


def _f(v, digits=2) -> str:
    return "n/a" if v is None else f"{v:.{digits}f}"


def gates_lines(r: dict) -> list[str]:
    """The report page's line naming the gate set that judged it, for a report that records one (every report written
    since gates v2, 2026-12-12); none for an older report, whose page stays exactly as it was."""
    if "gates_version" not in r:
        return []
    v = r["gates_version"]
    return [f"**Gates:** {gates.GATES_VERSION_NOTES.get(v, str(v))}."]


def render_markdown(r: dict) -> str:
    if r.get("engine") == "stocks":              # a stock card's report: its own plain-words page (stock_runner.py)
        from .stock_runner import render_markdown as stock_markdown
        return stock_markdown(r)
    if r.get("engine") == "stocks_ls":           # the long-short stock stack's report (card H043; ls_runner.py)
        from .ls_runner import render_markdown as ls_markdown
        return ls_markdown(r)
    ev, m = r["evidence"], r["evidence"]["metrics"]
    L = [f"# {r['id']}: {r['title']}", "",
         f"**Stage:** {r['stage'].replace('_', ' ')}  |  **Verdict:** {r['verdict']}"
         + (f" (failed {', '.join(r['failed_gates'])})" if r["failed_gates"] else ""),
         f"**Evidence tier:** {r['tier']}. Backtest only: not paper or live results.",
         f"**Data:** {r['data']['first']} to {r['data']['last']}. **Rules:** `{r['strategy']['name']}` {json.dumps(r['strategy']['params'])}"
         f" (card {r['card_sha']}, code {r['code_sha']})."]
    L += gates_lines(r) + [""]
    L += ["## Gates", "", "| Gate | Question | Result | Needed | Pass |", "|---|---|---|---|---|"]
    for g in r["gates"]:
        mark = "n/a" if g["passed"] is None else ("yes" if g["passed"] else "**NO**")
        L.append(f"| {g['gate']} | {g['name']} | {g['value']} | {g['need']} | {mark} |")
    L += ["", "## Key numbers (after costs, in excess of the T-bill rate)", "",
          f"- Mean return {_pct(m['mean_excess_annual'])} a year (before costs {_pct(m['gross_mean_excess_annual'])}; costs {_pct(m['cost_annual'])} a year), "
          f"volatility {_pct(m['vol_annual'])}, Sharpe ratio {_f(m['sharpe'])}, t-statistic {_f(m['t_hac'])}.",
          f"- Average position {_pct(m['exposure'], 0)} of capital (averaged over all night and day segments; a strategy that holds every night and no day shows 50%). {m['trades']} trades, {_pct(m['win_rate'], 0)} winners, "
          f"average win {_pct(m['avg_win'])}, average loss {_pct(m['avg_loss'])}, expectancy {_pct(m['expectancy_per_trade'], 3)} per trade.",
          f"- Worst drawdown {_pct(m['max_drawdown'], 1)}; longest stretch under water {m['longest_underwater_sessions']} sessions.",
          f"- Average night held: {_f(m['bps_per_night_held'], 1)} bps. Average day held: {_f(m['bps_per_day_held'], 1)} bps (before costs)."]
    tw = ev.get("twins") or {}
    if tw.get("applicable"):
        if "actual_annual" in tw:
            L.append(f"- Coin-flip twins ({tw['kind']}): the strategy made {_pct(tw['actual_annual'])} a year; the average twin made "
                     f"{_pct(tw['twin_mean_annual'])} and the best 5% made {_pct(tw['twin_p95_annual'])} or more. "
                     f"It beat {_f(tw['percentile'], 1)}% of {tw['n_twins']} twins (p = {_f(tw['p_value'], 4)}).")
        else:
            L.append(f"- Paired test ({tw['kind']}): nights {_f(tw.get('night_bps'), 2)} bps vs days {_f(tw.get('day_bps'), 2)} bps, "
                     f"t = {_f(tw.get('t'))}, p = {_f(tw.get('p_value'), 4)}.")
    if ev.get("bootstrap"):
        b = ev["bootstrap"]
        L.append(f"- 95% range for the yearly mean from resampling: {_pct(b['mean_annual'][0])} to {_pct(b['mean_annual'][1])}; "
                 f"for the Sharpe ratio: {_f(b['sharpe'][0])} to {_f(b['sharpe'][1])}.")
    if ev.get("drawdown_1y"):
        d = ev["drawdown_1y"]
        L.append(f"- Drawdowns to expect in any one year, from resampling: typical {_pct(d['p50'], 1)}, bad (1 in 20) {_pct(d['p95'], 1)}, "
                 f"very bad (1 in 100) {_pct(d['p99'], 1)}. These set the kill rules if the bot ever runs.")
    for name, label in (("slices", None),):
        for key, sl in (ev.get(name) or {}).items():
            if sl and "mean_excess_annual" in sl:
                L.append(f"- {key.replace('_', ' ').capitalize()} ({sl['first']} to {sl['last']}): mean {_pct(sl['mean_excess_annual'])}, "
                         f"Sharpe {_f(sl['sharpe'])}, t {_f(sl['t_hac'])}, {sl['trades']} trades.")
    for key in ("post_publication", "after_model_cutoff"):
        sl = ev.get(key)
        if sl and "mean_excess_annual" in sl:
            L.append(f"- {key.replace('_', ' ').capitalize()} ({sl['first']} to {sl['last']}): mean {_pct(sl['mean_excess_annual'])}, "
                     f"Sharpe {_f(sl['sharpe'])}, t {_f(sl['t_hac'])}, {sl['trades']} trades.")
        elif sl:
            L.append(f"- {key.replace('_', ' ').capitalize()}: only {sl.get('sessions', 0)} sessions, too few to summarise.")
    if ev.get("neighbours"):
        L += ["", "## Neighbouring settings (declared on the card before the run)", "",
              "| Setting | Mean a year | Sharpe | t | Trades |", "|---|---|---|---|---|"]
        for n in ev["neighbours"]:
            L.append(f"| {n['label']} | {_pct(n['mean_excess_annual'])} | {_f(n['sharpe'])} | {_f(n['t_hac'])} | {n['trades']} |")
    if m.get("by_year"):
        L += ["", "## Year by year (net, excess)", "", " | ".join(f"{y}: {v:+.1%}" for y, v in m["by_year"].items())]
    for item in r.get("refreshed") or []:
        L += ["", f"Refreshed {item['at']}: {item['what']} recomputed. {item['note']}"]
    if r.get("fdr"):
        f = r["fdr"]
        L += ["", f"Batch check: p = {_f(f['p'], 4)}, Benjamini-Hochberg q = {_f(f['bh_q'], 3)}, Holm-adjusted p = {_f(f['holm_p'], 3)} across {f['batch_size']} hypotheses."]
    return "\n".join(L) + "\n"
